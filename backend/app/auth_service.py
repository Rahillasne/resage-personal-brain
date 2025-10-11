import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import secrets
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

class GoogleAuthService:
    def __init__(self):
        self.credentials_file = os.getenv("GOOGLE_CREDENTIALS_FILE", "backend/google_credentials.json")
        self.token_file = os.getenv("GOOGLE_TOKEN_FILE", "backend/google_token.json")
        self.scopes = [
            'https://www.googleapis.com/auth/gmail.readonly',
            'https://www.googleapis.com/auth/gmail.modify',
            'https://www.googleapis.com/auth/calendar',
            'https://www.googleapis.com/auth/calendar.events',
            'https://www.googleapis.com/auth/userinfo.email',
            'https://www.googleapis.com/auth/userinfo.profile'
        ]
        self.redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
        self.client_config = None
        self.active_sessions = {}  # Store active auth sessions
        
    def _load_client_config(self) -> bool:
        """Load Google OAuth client configuration"""
        try:
            if os.path.exists(self.credentials_file):
                with open(self.credentials_file, 'r') as f:
                    self.client_config = json.load(f)
                return True
            else:
                print("⚠️ Google credentials file not found. Creating demo configuration.")
                self._create_demo_config()
                return False
        except Exception as e:
            print(f"❌ Error loading Google credentials: {e}")
            return False
    
    def _create_demo_config(self):
        """Create a demo configuration file"""
        demo_config = {
            "web": {
                "client_id": "your-client-id.googleusercontent.com",
                "client_secret": "your-client-secret",
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [self.redirect_uri]
            }
        }
        
        os.makedirs("backend", exist_ok=True)
        with open(self.credentials_file, 'w') as f:
            json.dump(demo_config, f, indent=2)
        
        print(f"📝 Created demo credentials file at {self.credentials_file}")
        print("💡 Please update with your actual Google OAuth credentials")
    
    def get_authorization_url(self, user_id: str = "default") -> Dict[str, str]:
        """Generate Google OAuth authorization URL"""
        try:
            if not self._load_client_config():
                return {
                    "error": "Google credentials not configured",
                    "setup_url": "https://console.cloud.google.com/apis/credentials"
                }
            
            # Create flow
            flow = Flow.from_client_config(
                self.client_config,
                scopes=self.scopes
            )
            flow.redirect_uri = self.redirect_uri
            
            # Generate state for security
            state = secrets.token_urlsafe(32)
            
            # Store session info
            self.active_sessions[state] = {
                "user_id": user_id,
                "created_at": datetime.now(),
                "flow": flow
            }
            
            # Generate authorization URL
            auth_url, _ = flow.authorization_url(
                access_type='offline',
                include_granted_scopes='true',
                state=state,
                prompt='consent'  # Force consent to get refresh token
            )
            
            return {
                "auth_url": auth_url,
                "state": state,
                "message": "Please visit the auth_url to authorize the application"
            }
            
        except Exception as e:
            print(f"❌ Error generating auth URL: {e}")
            return {"error": str(e)}
    
    def handle_callback(self, code: str, state: str) -> Dict[str, Any]:
        """Handle OAuth callback and exchange code for tokens"""
        try:
            # Verify state
            if state not in self.active_sessions:
                return {"error": "Invalid or expired state parameter"}
            
            session = self.active_sessions[state]
            flow = session["flow"]
            user_id = session["user_id"]
            
            # Exchange code for credentials
            flow.fetch_token(code=code)
            credentials = flow.credentials
            
            # Save credentials
            self._save_credentials(credentials, user_id)
            
            # Clean up session
            del self.active_sessions[state]
            
            # Get user info
            user_info = self._get_user_info(credentials)
            
            return {
                "success": True,
                "user_info": user_info,
                "message": "Successfully authenticated with Google",
                "services_available": ["gmail", "calendar"]
            }
            
        except Exception as e:
            print(f"❌ Error handling OAuth callback: {e}")
            return {"error": str(e)}
    
    def _save_credentials(self, credentials: Credentials, user_id: str = "default"):
        """Save credentials to file"""
        try:
            token_data = {
                "user_id": user_id,
                "token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "token_uri": credentials.token_uri,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret,
                "scopes": credentials.scopes,
                "created_at": datetime.now().isoformat()
            }
            
            os.makedirs("backend", exist_ok=True)
            with open(self.token_file, 'w') as f:
                json.dump(token_data, f, indent=2)
            
            print(f"✅ Saved Google credentials for user: {user_id}")
            
        except Exception as e:
            print(f"❌ Error saving credentials: {e}")
    
    def get_credentials(self, user_id: str = "default") -> Optional[Credentials]:
        """Load and refresh credentials if needed"""
        try:
            if not os.path.exists(self.token_file):
                return None
            
            with open(self.token_file, 'r') as f:
                token_data = json.load(f)
            
            # Create credentials object
            credentials = Credentials(
                token=token_data.get("token"),
                refresh_token=token_data.get("refresh_token"),
                token_uri=token_data.get("token_uri"),
                client_id=token_data.get("client_id"),
                client_secret=token_data.get("client_secret"),
                scopes=token_data.get("scopes")
            )
            
            # Refresh if expired
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
                self._save_credentials(credentials, user_id)
            
            return credentials
            
        except Exception as e:
            print(f"❌ Error loading credentials: {e}")
            return None
    
    def _get_user_info(self, credentials: Credentials) -> Dict[str, Any]:
        """Get user information from Google"""
        try:
            service = build('oauth2', 'v2', credentials=credentials)
            user_info = service.userinfo().get().execute()
            
            return {
                "id": user_info.get("id"),
                "email": user_info.get("email"),
                "name": user_info.get("name"),
                "picture": user_info.get("picture"),
                "verified_email": user_info.get("verified_email")
            }
            
        except Exception as e:
            print(f"❌ Error getting user info: {e}")
            return {}
    
    def is_authenticated(self, user_id: str = "default") -> bool:
        """Check if user is authenticated"""
        credentials = self.get_credentials(user_id)
        return credentials is not None and credentials.valid
    
    def revoke_access(self, user_id: str = "default") -> bool:
        """Revoke user access and delete stored credentials"""
        try:
            credentials = self.get_credentials(user_id)
            if credentials:
                # Revoke the token
                requests.post('https://oauth2.googleapis.com/revoke',
                             params={'token': credentials.token},
                             headers={'content-type': 'application/x-www-form-urlencoded'})
            
            # Delete token file
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
            
            print(f"✅ Revoked access for user: {user_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error revoking access: {e}")
            return False
    
    def get_auth_status(self, user_id: str = "default") -> Dict[str, Any]:
        """Get current authentication status"""
        try:
            credentials = self.get_credentials(user_id)
            
            if not credentials:
                return {
                    "authenticated": False,
                    "message": "Not authenticated with Google"
                }
            
            if not credentials.valid:
                return {
                    "authenticated": False,
                    "message": "Google credentials expired"
                }
            
            user_info = self._get_user_info(credentials)
            
            return {
                "authenticated": True,
                "user_info": user_info,
                "scopes": credentials.scopes,
                "message": "Successfully authenticated with Google"
            }
            
        except Exception as e:
            return {
                "authenticated": False,
                "error": str(e)
            }
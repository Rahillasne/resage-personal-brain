import os
import json
import base64
import email
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import google.generativeai as genai
from dotenv import load_dotenv
import re
from .auth_service import GoogleAuthService

# Load environment variables
load_dotenv("backend/.env")

class GmailService:
    def __init__(self):
        self.auth_service = GoogleAuthService()
        self.service = None
        self.ai_model = None
        self._initialize_ai()
        
    def _initialize_ai(self):
        """Initialize AI model for email processing"""
        try:
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if google_api_key:
                genai.configure(api_key=google_api_key)
                self.ai_model = genai.GenerativeModel('gemini-2.0-flash')
                print("✅ Gmail AI model initialized")
            else:
                print("⚠️ No Google API key found for Gmail AI processing")
        except Exception as e:
            print(f"⚠️ Failed to initialize Gmail AI: {e}")
    
    async def initialize(self, user_id: str = "default") -> bool:
        """Initialize Gmail service with authenticated credentials"""
        try:
            credentials = self.auth_service.get_credentials(user_id)
            
            if not credentials:
                print("⚠️ No Gmail credentials found. User needs to authenticate.")
                return False
            
            self.service = build('gmail', 'v1', credentials=credentials)
            print("✅ Gmail service initialized successfully")
            return True
            
        except Exception as e:
            print(f"❌ Gmail service initialization failed: {e}")
            return False
    
    async def get_recent_emails(self, max_results: int = 20, days_back: int = 7) -> List[Dict[str, Any]]:
        """Get recent emails from inbox"""
        try:
            if not self.service:
                return []
            
            # Calculate date filter
            date_filter = (datetime.now() - timedelta(days=days_back)).strftime('%Y/%m/%d')
            query = f'in:inbox after:{date_filter}'
            
            # Get message list
            result = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = result.get('messages', [])
            emails = []
            
            for message in messages:
                email_data = await self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except HttpError as error:
            print(f"❌ Gmail API error: {error}")
            return []
    
    async def _get_email_details(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about an email"""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()
            
            headers = message['payload'].get('headers', [])
            
            # Extract header information
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), 'Unknown Sender')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), '')
            to = next((h['value'] for h in headers if h['name'] == 'To'), '')
            
            # Extract body
            body = self._extract_body(message['payload'])
            
            # Parse date
            try:
                email_date = datetime.strptime(date[:25], '%a, %d %b %Y %H:%M:%S') if date else datetime.now()
            except:
                email_date = datetime.now()
            
            return {
                'id': message_id,
                'subject': subject,
                'sender': sender,
                'to': to,
                'date': email_date.isoformat(),
                'body': body,
                'snippet': message.get('snippet', ''),
                'thread_id': message.get('threadId', ''),
                'labels': message.get('labelIds', [])
            }
            
        except Exception as e:
            print(f"❌ Error getting email details: {e}")
            return None
    
    def _extract_body(self, payload) -> str:
        """Extract email body from payload"""
        try:
            body = ""
            
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain':
                        data = part['body']['data']
                        body = base64.urlsafe_b64decode(data).decode('utf-8')
                        break
                    elif part['mimeType'] == 'text/html' and not body:
                        data = part['body']['data']
                        html_body = base64.urlsafe_b64decode(data).decode('utf-8')
                        # Simple HTML to text conversion
                        body = re.sub('<[^<]+?>', '', html_body)
            else:
                if payload['mimeType'] == 'text/plain':
                    data = payload['body']['data']
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                elif payload['mimeType'] == 'text/html':
                    data = payload['body']['data']
                    html_body = base64.urlsafe_b64decode(data).decode('utf-8')
                    body = re.sub('<[^<]+?>', '', html_body)
            
            return body.strip()
            
        except Exception as e:
            print(f"❌ Error extracting email body: {e}")
            return ""
    
    async def extract_tasks_from_emails(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract tasks, deadlines, and action items from emails using AI"""
        try:
            if not self.ai_model or not emails:
                return {"tasks": [], "deadlines": [], "action_items": []}
            
            # Prepare email content for AI analysis
            email_content = []
            for email in emails[:10]:  # Limit to 10 most recent emails
                content = f"""
                Subject: {email['subject']}
                From: {email['sender']}
                Date: {email['date']}
                Body: {email['body'][:1000]}...
                ---
                """
                email_content.append(content)
            
            prompt = f"""
            Analyze the following emails and extract:
            1. Tasks that need to be done
            2. Deadlines mentioned
            3. Action items requiring follow-up
            
            Emails:
            {chr(10).join(email_content)}
            
            Return a JSON response with:
            {{
                "tasks": [
                    {{
                        "title": "task title",
                        "description": "task description",
                        "priority": "high/medium/low",
                        "source_email": "email subject",
                        "sender": "sender email"
                    }}
                ],
                "deadlines": [
                    {{
                        "task": "what needs to be done",
                        "deadline": "2024-01-01T12:00:00Z",
                        "priority": "high/medium/low",
                        "source_email": "email subject"
                    }}
                ],
                "action_items": [
                    "reply to John about project status",
                    "schedule meeting with team",
                    "review and approve budget proposal"
                ]
            }}
            
            Focus on concrete, actionable items. Ignore promotional emails and notifications.
            """
            
            response = self.ai_model.generate_content(prompt)
            
            try:
                extracted_data = json.loads(response.text.strip())
                print(f"✅ Extracted {len(extracted_data.get('tasks', []))} tasks from emails")
                return extracted_data
            except json.JSONDecodeError:
                print("⚠️ Could not parse AI response, returning empty results")
                return {"tasks": [], "deadlines": [], "action_items": []}
                
        except Exception as e:
            print(f"❌ Error extracting tasks from emails: {e}")
            return {"tasks": [], "deadlines": [], "action_items": []}
    
    async def analyze_email_sentiment(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the sentiment and urgency of emails"""
        try:
            if not self.ai_model or not emails:
                return {"analysis": "No emails to analyze"}
            
            urgent_emails = []
            important_senders = []
            
            for email in emails[:20]:
                # Simple urgency detection
                subject_lower = email['subject'].lower()
                body_lower = email['body'].lower()
                
                urgency_keywords = ['urgent', 'asap', 'immediate', 'emergency', 'deadline', 'today']
                if any(keyword in subject_lower or keyword in body_lower for keyword in urgency_keywords):
                    urgent_emails.append({
                        'subject': email['subject'],
                        'sender': email['sender'],
                        'date': email['date']
                    })
                
                # Track important senders (those who email frequently)
                sender_email = email['sender'].split('<')[-1].rstrip('>')
                important_senders.append(sender_email)
            
            # Count sender frequency
            from collections import Counter
            sender_counts = Counter(important_senders)
            frequent_senders = [sender for sender, count in sender_counts.most_common(5) if count > 1]
            
            return {
                "urgent_emails": urgent_emails,
                "frequent_senders": frequent_senders,
                "total_analyzed": len(emails),
                "urgency_count": len(urgent_emails)
            }
            
        except Exception as e:
            print(f"❌ Error analyzing email sentiment: {e}")
            return {"analysis": f"Error: {str(e)}"}
    
    async def search_emails(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search emails by query"""
        try:
            if not self.service:
                return []
            
            result = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = result.get('messages', [])
            emails = []
            
            for message in messages:
                email_data = await self._get_email_details(message['id'])
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except Exception as e:
            print(f"❌ Error searching emails: {e}")
            return []
    
    async def mark_as_read(self, message_id: str) -> bool:
        """Mark an email as read"""
        try:
            if not self.service:
                return False
            
            self.service.users().messages().modify(
                userId='me',
                id=message_id,
                body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
            return True
            
        except Exception as e:
            print(f"❌ Error marking email as read: {e}")
            return False
    
    async def create_draft_reply(self, message_id: str, reply_content: str) -> Optional[str]:
        """Create a draft reply to an email"""
        try:
            if not self.service:
                return None
            
            # Get original message
            original = self.service.users().messages().get(
                userId='me',
                id=message_id
            ).execute()
            
            headers = original['payload'].get('headers', [])
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
            
            # Create reply
            if not subject.startswith('Re:'):
                subject = f"Re: {subject}"
            
            message = email.message.EmailMessage()
            message['To'] = sender
            message['Subject'] = subject
            message['In-Reply-To'] = message_id
            message['References'] = message_id
            message.set_content(reply_content)
            
            # Create draft
            draft = {
                'message': {
                    'raw': base64.urlsafe_b64encode(message.as_bytes()).decode(),
                    'threadId': original['threadId']
                }
            }
            
            draft_result = self.service.users().drafts().create(
                userId='me',
                body=draft
            ).execute()
            
            print(f"✅ Created draft reply for email: {subject}")
            return draft_result['id']
            
        except Exception as e:
            print(f"❌ Error creating draft reply: {e}")
            return None
    
    async def get_email_stats(self) -> Dict[str, Any]:
        """Get email statistics"""
        try:
            if not self.service:
                return {"error": "Gmail service not initialized"}
            
            # Get label information
            labels_result = self.service.users().labels().list(userId='me').execute()
            labels = labels_result.get('labels', [])
            
            inbox_label = next((l for l in labels if l['id'] == 'INBOX'), None)
            unread_label = next((l for l in labels if l['id'] == 'UNREAD'), None)
            
            return {
                "total_labels": len(labels),
                "inbox_messages": inbox_label.get('messagesTotal', 0) if inbox_label else 0,
                "unread_messages": unread_label.get('messagesTotal', 0) if unread_label else 0,
                "inbox_threads": inbox_label.get('threadsTotal', 0) if inbox_label else 0
            }
            
        except Exception as e:
            print(f"❌ Error getting email stats: {e}")
            return {"error": str(e)}
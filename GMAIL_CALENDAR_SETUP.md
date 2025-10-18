# Gmail & Google Calendar SSO Integration Setup Guide

## Complete Google SSO Setup with Gmail & Calendar Access

### 1. MongoDB Atlas Setup
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create a free account
3. Create a new cluster
4. Get your connection string
5. Update `backend/.env` with your MongoDB URI:
   ```
   MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/resage?retryWrites=true&w=majority
   ```

### 2. Google Cloud Console Setup
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Go to "APIs & Services" > "Dashboard"
4. Click "Enable APIs and Services"

### 3. Enable Required APIs
Enable the following APIs in your Google Cloud project:
- **Gmail API** - For reading and processing emails
- **Google Calendar API** - For calendar integration
- **Google+ API** - For user profile information

### 4. Create OAuth 2.0 Credentials
1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth 2.0 Client IDs"
3. Configure the OAuth consent screen first if prompted:
   - Application type: External
   - App name: ReSage Personal Brain
   - User support email: Your email
   - Authorized domains: localhost (for development)
   - Developer contact: Your email
4. For OAuth 2.0 Client ID:
   - Application type: Web application
   - Name: ReSage Web Client
   - Authorized redirect URIs: `http://localhost:8000/auth/google/callback`
5. Download the credentials JSON file
6. Save as `backend/google_credentials.json`

### 5. Environment Variables Setup
Create/update `backend/.env` with the following variables:

```env
# MongoDB
MONGODB_URI=your_mongodb_atlas_connection_string

# Google AI API (for Gemini)
GOOGLE_API_KEY=your_gemini_api_key

# Google OAuth Credentials
GOOGLE_CREDENTIALS_FILE=google_credentials.json
GOOGLE_TOKEN_FILE=google_token.json
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
```

### 6. Install Dependencies
```bash
pip install -r backend/requirements.txt
```

### 7. Running the Application

#### Start the server:
```bash
python3 run.py
```

#### Open browser:
```
http://localhost:8000
```

### 8. Using the Google SSO Integration

1. **Connect Google Account**:
   - Click the "Connect Google" button in the header
   - A popup window will open for Google OAuth
   - Sign in with your Google account
   - Grant permissions for Gmail and Calendar access
   - The popup will close and you'll see your profile info

2. **Gmail Integration**:
   - Navigate to the "Gmail" tab
   - Use "Load Recent Emails" to fetch your recent emails
   - Use "Extract Tasks" to automatically extract tasks and deadlines from emails using AI
   - Use "Analyze Emails" to identify urgent emails and frequent senders

3. **Calendar Integration**:
   - Navigate to the "Calendar" tab
   - Use "Load Events" to view your upcoming calendar events
   - Use "Smart Reminders" to create intelligent reminders based on your emails
   - Use "Find Free Time" to identify available time slots

### 9. Features Available

#### With Google SSO Connected:
- ✅ **Email Task Extraction**: AI automatically extracts tasks, deadlines, and action items from your emails
- ✅ **Intelligent Calendar Reminders**: Creates smart reminders based on email content
- ✅ **Email Sentiment Analysis**: Identifies urgent emails and important senders
- ✅ **Calendar Event Management**: View, create, and manage calendar events
- ✅ **Free Time Finding**: Automatically finds available time slots in your calendar
- ✅ **Focus Time Blocks**: Creates dedicated focus time for important tasks
- ✅ **Cross-Platform Integration**: Gmail tasks automatically become calendar reminders

#### Core Personal Brain Features (Always Available):
- ✅ **Personal Memory Management**: Store and retrieve thoughts, ideas, experiences
- ✅ **Goal Tracking**: Set and monitor personal goals with AI insights
- ✅ **Task Management**: Priority-based task organization
- ✅ **AI Chat Interface**: Conversational access to your personal data
- ✅ **Smart Search**: Find anything in your personal memory system

### 10. Security & Privacy

- **OAuth 2.0**: Industry-standard secure authentication
- **Local Token Storage**: Authentication tokens stored locally on your machine
- **No Data Persistence**: Your Google data is processed in real-time, not stored permanently
- **Revocable Access**: You can disconnect Google access at any time
- **Scoped Permissions**: Only requests necessary permissions (read-only for Gmail, calendar management)

### 11. Troubleshooting

#### Authentication Issues:
- **"Google credentials not found"**: Ensure `google_credentials.json` is in the `backend/` directory
- **"Invalid redirect URI"**: Check that your OAuth client has `http://localhost:8000/auth/google/callback` as an authorized redirect URI
- **"Access blocked"**: Your app may need to be verified by Google for external users

#### API Errors:
- **"Gmail API not enabled"**: Enable Gmail API in Google Cloud Console
- **"Calendar API not enabled"**: Enable Calendar API in Google Cloud Console
- **"Quota exceeded"**: Check API quotas in Google Cloud Console

#### Connection Issues:
- **"Failed to connect to Google"**: Check your internet connection and firewall settings
- **"Token expired"**: The system will automatically refresh tokens, but you may need to reconnect if refresh fails

### 12. Development & Production

#### For Development:
- Use `http://localhost:8000/auth/google/callback` as redirect URI
- Set OAuth consent screen to "Testing" mode
- Add test users to the OAuth consent screen

#### For Production:
- Use your actual domain for redirect URI (e.g., `https://yourdomain.com/auth/google/callback`)
- Verify your app with Google
- Update OAuth consent screen with production details
- Use environment variables for all sensitive configuration

### 13. API Endpoints

The integration adds the following API endpoints:

#### Authentication:
- `GET /auth/google/login` - Initiate Google OAuth flow
- `GET /auth/google/callback` - Handle OAuth callback
- `GET /auth/status` - Check authentication status
- `POST /auth/revoke` - Revoke Google access

#### Gmail:
- `GET /api/gmail/emails` - Get recent emails
- `POST /api/gmail/extract-tasks` - Extract tasks from emails
- `POST /api/gmail/analyze-sentiment` - Analyze email sentiment
- `GET /api/gmail/search` - Search emails
- `GET /api/gmail/stats` - Get email statistics

#### Calendar:
- `GET /api/calendar/events` - Get upcoming events
- `POST /api/calendar/create-reminder` - Create calendar reminder
- `POST /api/calendar/intelligent-reminders` - Create AI-powered reminders
- `GET /api/calendar/free-time` - Find free time slots
- `POST /api/calendar/focus-time` - Create focus time blocks

### 14. Demo Flow for Presentations

1. **Show the Personal Brain**: Add memories, goals, tasks manually
2. **Connect Google**: Demonstrate the OAuth flow
3. **Gmail Integration**: 
   - Load real emails
   - Extract tasks using AI
   - Show extracted tasks and deadlines
4. **Calendar Integration**:
   - Show upcoming events
   - Create intelligent reminders from email tasks
   - Find free time slots
5. **AI Integration**: Chat with the system using both personal data and email context

This complete setup transforms ReSage from a personal memory system into a comprehensive personal productivity assistant that can read your emails, understand your calendar, and proactively help manage your digital life!
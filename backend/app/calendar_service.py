import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import google.generativeai as genai
from dotenv import load_dotenv
from .auth_service import GoogleAuthService

# Load environment variables
load_dotenv("backend/.env")

class GoogleCalendarService:
    def __init__(self):
        self.auth_service = GoogleAuthService()
        self.service = None
        self.ai_model = None
        self._initialize_ai()
    
    def _initialize_ai(self):
        """Initialize AI model for calendar processing"""
        try:
            google_api_key = os.getenv("GOOGLE_API_KEY")
            if google_api_key:
                genai.configure(api_key=google_api_key)
                self.ai_model = genai.GenerativeModel('gemini-2.0-flash')
                print("✅ Calendar AI model initialized")
            else:
                print("⚠️ No Google API key found for Calendar AI processing")
        except Exception as e:
            print(f"⚠️ Failed to initialize Calendar AI: {e}")
    
    async def initialize(self, user_id: str = "default") -> bool:
        """Initialize Google Calendar service with authenticated credentials"""
        try:
            credentials = self.auth_service.get_credentials(user_id)
            
            if not credentials:
                print("⚠️ No Calendar credentials found. User needs to authenticate.")
                return False
            
            self.service = build('calendar', 'v3', credentials=credentials)
            print("✅ Google Calendar service initialized successfully")
            return True
            
        except Exception as e:
            print(f"❌ Calendar service initialization failed: {e}")
            return False
    
    async def create_reminder_event(self, title: str, description: str, 
                                  start_time: datetime, end_time: datetime = None,
                                  reminder_minutes: int = 15) -> Optional[str]:
        """Create a reminder event in Google Calendar"""
        try:
            if not self.service:
                return None
                
            if not end_time:
                end_time = start_time + timedelta(minutes=30)
            
            event = {
                'summary': title,
                'description': description,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'UTC',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': reminder_minutes},
                        {'method': 'email', 'minutes': reminder_minutes},
                    ],
                },
                'colorId': '11',  # Red color for reminders
            }
            
            created_event = self.service.events().insert(
                calendarId='primary', 
                body=event
            ).execute()
            
            print(f"✅ Created calendar reminder: {title}")
            return created_event.get('id')
            
        except HttpError as error:
            print(f"❌ Calendar API error: {error}")
            return None
    
    async def create_task_reminder(self, task_title: str, due_date: datetime, 
                                 email_context: str = "", priority: str = "medium") -> Optional[str]:
        """Create a task reminder from email context"""
        try:
            description = f"Task: {task_title}\nPriority: {priority}"
            if email_context:
                description += f"\n\nContext from email: {email_context}"
            
            # Set reminder time based on priority
            reminder_hours = {"high": 24, "medium": 12, "low": 6}.get(priority, 12)
            reminder_time = due_date - timedelta(hours=reminder_hours)
            
            return await self.create_reminder_event(
                title=f"📧 Task Due: {task_title}",
                description=description,
                start_time=reminder_time,
                end_time=due_date,
                reminder_minutes=reminder_hours * 60
            )
            
        except Exception as e:
            print(f"❌ Error creating task reminder: {e}")
            return None
    
    async def create_reply_reminder(self, email_subject: str, sender: str, 
                                   reminder_date: datetime) -> Optional[str]:
        """Create a reminder to reply to an email"""
        try:
            title = f"📧 Reply to: {email_subject}"
            description = f"Remember to reply to email from: {sender}\nSubject: {email_subject}"
            
            return await self.create_reminder_event(
                title=title,
                description=description,
                start_time=reminder_date,
                end_time=reminder_date + timedelta(minutes=15),
                reminder_minutes=30
            )
            
        except Exception as e:
            print(f"❌ Error creating reply reminder: {e}")
            return None
    
    async def get_upcoming_events(self, days_ahead: int = 7) -> List[Dict]:
        """Get upcoming events from calendar"""
        try:
            if not self.service:
                # Return demo events when service is not available
                return [
                    {
                        'id': 'demo-1',
                        'title': 'Team Meeting',
                        'start': (datetime.now() + timedelta(hours=2)).isoformat(),
                        'description': 'Weekly team standup',
                        'location': 'Conference Room A'
                    },
                    {
                        'id': 'demo-2', 
                        'title': 'Project Deadline',
                        'start': (datetime.now() + timedelta(days=3)).isoformat(),
                        'description': 'Submit final project deliverables',
                        'location': ''
                    }
                ]
            
            now = datetime.utcnow()
            time_max = now + timedelta(days=days_ahead)
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=now.isoformat() + 'Z',
                timeMax=time_max.isoformat() + 'Z',
                maxResults=20,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            formatted_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                formatted_events.append({
                    'id': event['id'],
                    'title': event.get('summary', 'No Title'),
                    'start': start,
                    'description': event.get('description', ''),
                    'location': event.get('location', ''),
                    'reminders': event.get('reminders', {}),
                    'creator': event.get('creator', {}),
                    'attendees': event.get('attendees', [])
                })
            
            return formatted_events
            
        except HttpError as error:
            print(f"❌ Calendar API error: {error}")
            return []
    
    async def delete_event(self, event_id: str) -> bool:
        """Delete an event from calendar"""
        try:
            if not self.service:
                return False
                
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            print(f"✅ Deleted calendar event: {event_id}")
            return True
            
        except HttpError as error:
            print(f"❌ Error deleting event: {error}")
            return False
    
    async def create_intelligent_reminders(self, tasks_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create intelligent reminders and events based on tasks and deadlines"""
        try:
            if not self.service:
                return {"error": "Calendar service not available", "demo": True}
            
            created_events = []
            suggestions = []
            
            # Process deadlines
            deadlines = tasks_data.get('deadlines', [])
            for deadline in deadlines:
                try:
                    event = await self._create_deadline_event(deadline)
                    if event:
                        created_events.append(event)
                except Exception as e:
                    print(f"⚠️ Error creating deadline event: {e}")
                    continue
            
            # Process action items
            action_items = tasks_data.get('action_items', [])
            for item in action_items:
                try:
                    suggestion = await self._suggest_work_time(item)
                    if suggestion:
                        suggestions.append(suggestion)
                except Exception as e:
                    print(f"⚠️ Error suggesting work time: {e}")
                    continue
            
            # Generate evening work suggestions
            evening_suggestions = await self._generate_evening_suggestions(tasks_data)
            
            return {
                "created_events": created_events,
                "work_suggestions": suggestions,
                "evening_suggestions": evening_suggestions,
                "summary": f"Created {len(created_events)} events and {len(suggestions)} work suggestions"
            }
            
        except Exception as e:
            print(f"❌ Error creating intelligent reminders: {e}")
            return {"error": str(e)}
    
    async def _create_deadline_event(self, deadline: Dict) -> Optional[Dict]:
        """Create a calendar event for a deadline"""
        try:
            task = deadline.get('task', 'Unknown task')
            deadline_date = deadline.get('deadline', '')
            priority = deadline.get('priority', 'medium')
            
            if not deadline_date:
                return None
            
            # Parse deadline date
            try:
                if isinstance(deadline_date, str):
                    deadline_dt = datetime.fromisoformat(deadline_date.replace('Z', '+00:00'))
                else:
                    deadline_dt = deadline_date
            except:
                # If parsing fails, assume it's today + 1 day
                deadline_dt = datetime.now() + timedelta(days=1)
            
            # Set reminder time based on priority
            reminder_hours = {"high": 24, "medium": 12, "low": 6}.get(priority, 12)
            reminder_time = deadline_dt - timedelta(hours=reminder_hours)
            
            # Create event
            event = {
                'summary': f"📅 Deadline: {task}",
                'description': f"Task: {task}\nPriority: {priority}\nDeadline: {deadline_dt.strftime('%Y-%m-%d %H:%M')}",
                'start': {
                    'dateTime': deadline_dt.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': (deadline_dt + timedelta(hours=1)).isoformat(),
                    'timeZone': 'UTC',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': reminder_hours * 60},
                        {'method': 'email', 'minutes': reminder_hours * 60},
                    ],
                },
                'colorId': '11' if priority == 'high' else '10' if priority == 'medium' else '9'
            }
            
            created_event = self.service.events().insert(
                calendarId='primary',
                body=event
            ).execute()
            
            print(f"✅ Created deadline event: {task}")
            return {
                "id": created_event['id'],
                "title": event['summary'],
                "deadline": deadline_dt.isoformat(),
                "priority": priority
            }
            
        except Exception as e:
            print(f"❌ Error creating deadline event: {e}")
            return None
    
    async def _suggest_work_time(self, action_item: str) -> Optional[Dict]:
        """Suggest optimal work time for an action item"""
        try:
            if not self.ai_model:
                return {
                    "action_item": action_item,
                    "suggested_time": "afternoon",
                    "duration_minutes": 30,
                    "reasoning": "General work time",
                    "priority": "medium"
                }
            
            prompt = f"""
            Analyze this action item and suggest the best time to work on it:
            
            Action Item: {action_item}
            
            Consider:
            - Time of day (morning, afternoon, evening)
            - Duration needed
            - Energy level required
            - Priority level
            
            Return a JSON response:
            {{
                "suggested_time": "morning/afternoon/evening",
                "duration_minutes": 30,
                "reasoning": "brief explanation",
                "priority": "high/medium/low"
            }}
            """
            
            response = self.ai_model.generate_content(prompt)
            
            try:
                suggestion = json.loads(response.text.strip())
                suggestion['action_item'] = action_item
                return suggestion
            except json.JSONDecodeError:
                return {
                    "action_item": action_item,
                    "suggested_time": "afternoon",
                    "duration_minutes": 30,
                    "reasoning": "General work time",
                    "priority": "medium"
                }
                
        except Exception as e:
            print(f"❌ Error suggesting work time: {e}")
            return None
    
    async def _generate_evening_suggestions(self, tasks_data: Dict[str, Any]) -> List[Dict]:
        """Generate suggestions for evening work based on tasks"""
        try:
            if not self.ai_model:
                return [{
                    "task": "Review tomorrow's priorities",
                    "estimated_time": "15 minutes",
                    "reason": "Good preparation for tomorrow",
                    "priority": "medium"
                }]
            
            tasks = tasks_data.get('tasks', [])
            action_items = tasks_data.get('action_items', [])
            
            prompt = f"""
            Based on these tasks and action items, suggest what the user should work on this evening:
            
            Tasks: {tasks[:5]}
            Action Items: {action_items[:5]}
            
            Consider:
            - What can be done in 1-2 hours
            - Priority and urgency
            - Energy level in the evening
            - Preparation for tomorrow
            
            Return a JSON array of suggestions:
            [
                {{
                    "task": "specific task",
                    "estimated_time": "30-60 minutes",
                    "reason": "why this is good for evening",
                    "priority": "high/medium/low"
                }}
            ]
            """
            
            response = self.ai_model.generate_content(prompt)
            
            try:
                suggestions = json.loads(response.text.strip())
                return suggestions if isinstance(suggestions, list) else []
            except json.JSONDecodeError:
                return [{
                    "task": "Review tomorrow's priorities",
                    "estimated_time": "15 minutes",
                    "reason": "Good preparation for tomorrow",
                    "priority": "medium"
                }]
                
        except Exception as e:
            print(f"❌ Error generating evening suggestions: {e}")
            return []
    
    async def find_free_time(self, duration_minutes: int = 60, days_ahead: int = 7) -> List[Dict]:
        """Find free time slots in the calendar"""
        try:
            if not self.service:
                return []
            
            now = datetime.utcnow()
            time_max = now + timedelta(days=days_ahead)
            
            # Get busy times
            freebusy = self.service.freebusy().query(
                body={
                    'timeMin': now.isoformat() + 'Z',
                    'timeMax': time_max.isoformat() + 'Z',
                    'items': [{'id': 'primary'}]
                }
            ).execute()
            
            busy_times = freebusy['calendars']['primary']['busy']
            
            # Find free slots
            free_slots = []
            current_time = now.replace(hour=9, minute=0, second=0, microsecond=0)  # Start at 9 AM
            
            for day in range(days_ahead):
                day_start = current_time + timedelta(days=day)
                day_end = day_start.replace(hour=17)  # End at 5 PM
                
                # Check for free slots during work hours
                slot_start = day_start
                while slot_start + timedelta(minutes=duration_minutes) <= day_end:
                    slot_end = slot_start + timedelta(minutes=duration_minutes)
                    
                    # Check if this slot conflicts with busy times
                    is_free = True
                    for busy_time in busy_times:
                        busy_start = datetime.fromisoformat(busy_time['start'].replace('Z', '+00:00'))
                        busy_end = datetime.fromisoformat(busy_time['end'].replace('Z', '+00:00'))
                        
                        if (slot_start < busy_end and slot_end > busy_start):
                            is_free = False
                            break
                    
                    if is_free:
                        free_slots.append({
                            'start': slot_start.isoformat(),
                            'end': slot_end.isoformat(),
                            'duration_minutes': duration_minutes
                        })
                    
                    slot_start += timedelta(minutes=30)  # Check every 30 minutes
            
            return free_slots[:10]  # Return first 10 free slots
            
        except Exception as e:
            print(f"❌ Error finding free time: {e}")
            return []
    
    async def create_focus_time_block(self, task_title: str, duration_minutes: int = 60) -> Optional[str]:
        """Create a focus time block for a specific task"""
        try:
            # Find next available free time
            free_slots = await self.find_free_time(duration_minutes, 3)
            
            if not free_slots:
                return None
            
            # Use the first available slot
            next_slot = free_slots[0]
            start_time = datetime.fromisoformat(next_slot['start'])
            end_time = datetime.fromisoformat(next_slot['end'])
            
            return await self.create_reminder_event(
                title=f"🎯 Focus Time: {task_title}",
                description=f"Dedicated focus time for: {task_title}\nMinimize distractions and work on this task.",
                start_time=start_time,
                end_time=end_time,
                reminder_minutes=10
            )
            
        except Exception as e:
            print(f"❌ Error creating focus time block: {e}")
            return None
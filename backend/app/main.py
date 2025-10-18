from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime
import uuid

from .database import get_database
from .memory_service import PersonalMemoryService
from .auth_service import GoogleAuthService
from .gmail_service import GmailService
from .calendar_service import GoogleCalendarService
from .models import (
    PersonalMemory, PersonalGoal, PersonalTask, MemoryQuery, 
    MemoryType, Priority, GoalStatus, PersonalDashboard
)

# Load environment variables
load_dotenv()

app = FastAPI(
    title="ReSage - Personal Life Second Brain",
    description="A memory-informed personal productivity assistant that remembers everything about your life",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
memory_service = PersonalMemoryService()
auth_service = GoogleAuthService()
gmail_service = GmailService()
calendar_service = GoogleCalendarService()

@app.on_event("startup")
async def startup_event():
    """Initialize database connection and services"""
    try:
        db = await get_database()
        await memory_service.initialize()
        print("✅ ReSage Personal Memory Assistant initialized successfully!")
    except Exception as e:
        print(f"❌ Failed to initialize ReSage: {e}")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main application"""
    return FileResponse("../frontend/static/index.html")

@app.post("/api/memory")
async def add_memory(
    content: str = Form(...),
    title: str = Form(None),
    memory_type: str = Form("note"),
    tags: str = Form(""),
    priority: str = Form("medium")
):
    """Add a personal memory"""
    try:
        memory = PersonalMemory(
            id=str(uuid.uuid4()),
            type=MemoryType(memory_type),
            content=content,
            title=title,
            tags=[tag.strip() for tag in tags.split(",") if tag.strip()],
            priority=Priority(priority),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        memory_id = await memory_service.add_memory(memory)
        
        return {
            "message": "Memory added successfully",
            "memory_id": memory_id,
            "memory": memory.dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/goal")
async def add_goal(
    title: str = Form(...),
    description: str = Form(...),
    target_date: str = Form(None),
    priority: str = Form("medium")
):
    """Add a personal goal"""
    try:
        goal = PersonalGoal(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
            target_date=datetime.fromisoformat(target_date) if target_date else None,
            priority=Priority(priority),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        goal_id = await memory_service.add_goal(goal)
        
        return {
            "message": "Goal added successfully",
            "goal_id": goal_id,
            "goal": goal.dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/task")
async def add_task(
    title: str = Form(...),
    description: str = Form(...),
    due_date: str = Form(None),
    priority: str = Form("medium")
):
    """Add a personal task"""
    try:
        task = PersonalTask(
            id=str(uuid.uuid4()),
            title=title,
            description=description,
            due_date=datetime.fromisoformat(due_date) if due_date else None,
            priority=Priority(priority),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        task_id = await memory_service.add_task(task)
        
        return {
            "message": "Task added successfully",
            "task_id": task_id,
            "task": task.dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def chat_with_memory(message: str = Form(...)):
    """Chat with your personal memory"""
    try:
        response = await memory_service.chat_with_memory(message)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search")
async def search_memories(
    query: str = Form(...),
    memory_types: str = Form(""),
    limit: int = Form(10)
):
    """Search through personal memories"""
    try:
        memory_types_list = [MemoryType(t.strip()) for t in memory_types.split(",") if t.strip()] if memory_types else None
        
        search_query = MemoryQuery(
            query=query,
            memory_types=memory_types_list,
            limit=limit
        )
        
        memories = await memory_service.query_memories(search_query)
        
        return {
            "memories": [memory.dict() for memory in memories],
            "query": query,
            "count": len(memories)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard")
async def get_dashboard():
    """Get personal dashboard data"""
    try:
        dashboard = await memory_service.get_dashboard_data()
        return dashboard.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/memories")
async def get_memories(limit: int = 20):
    """Get recent memories"""
    try:
        db = await get_database()
        memories = []
        for doc in await db.personal_memories.find().sort("created_at", -1).limit(limit).to_list(length=None):
            memories.append(PersonalMemory(**doc).dict())
        
        return {"memories": memories}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/goals")
async def get_goals():
    """Get all goals"""
    try:
        db = await get_database()
        goals = []
        for doc in await db.personal_goals.find().to_list(length=None):
            goals.append(PersonalGoal(**doc).dict())
        
        return {"goals": goals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/tasks")
async def get_tasks():
    """Get all tasks"""
    try:
        db = await get_database()
        tasks = []
        for doc in await db.personal_tasks.find().to_list(length=None):
            tasks.append(PersonalTask(**doc).dict())
        
        return {"tasks": tasks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/task/{task_id}/complete")
async def complete_task(task_id: str):
    """Mark a task as completed"""
    try:
        db = await get_database()
        result = await db.personal_tasks.update_one(
            {"id": task_id},
            {"$set": {"completed": True, "updated_at": datetime.now()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return {"message": "Task completed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/goal/{goal_id}/status")
async def update_goal_status(goal_id: str, status: str = Form(...)):
    """Update goal status"""
    try:
        db = await get_database()
        result = await db.personal_goals.update_one(
            {"id": goal_id},
            {"$set": {"status": status, "updated_at": datetime.now()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Goal not found")
        
        return {"message": "Goal status updated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Google Authentication endpoints
@app.get("/auth/google/login")
async def google_login(user_id: str = "default"):
    """Initiate Google OAuth login"""
    try:
        auth_result = auth_service.get_authorization_url(user_id)
        return auth_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/auth/google/callback")
async def google_callback(code: str, state: str):
    """Handle Google OAuth callback"""
    try:
        result = auth_service.handle_callback(code, state)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/auth/status")
async def get_auth_status(user_id: str = "default"):
    """Get current authentication status"""
    try:
        return auth_service.get_auth_status(user_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/auth/revoke")
async def revoke_access(user_id: str = "default"):
    """Revoke Google access"""
    try:
        success = auth_service.revoke_access(user_id)
        return {"success": success, "message": "Access revoked successfully" if success else "Failed to revoke access"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Gmail endpoints
@app.get("/api/gmail/emails")
async def get_recent_emails(max_results: int = 20, days_back: int = 7, user_id: str = "default"):
    """Get recent emails from Gmail"""
    try:
        await gmail_service.initialize(user_id)
        emails = await gmail_service.get_recent_emails(max_results, days_back)
        return {"emails": emails, "count": len(emails)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/gmail/extract-tasks")
async def extract_tasks_from_emails(max_results: int = 20, days_back: int = 7, user_id: str = "default"):
    """Extract tasks and deadlines from recent emails"""
    try:
        await gmail_service.initialize(user_id)
        emails = await gmail_service.get_recent_emails(max_results, days_back)
        extracted_data = await gmail_service.extract_tasks_from_emails(emails)
        return extracted_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/gmail/analyze-sentiment")
async def analyze_email_sentiment(max_results: int = 20, days_back: int = 7, user_id: str = "default"):
    """Analyze sentiment and urgency of recent emails"""
    try:
        await gmail_service.initialize(user_id)
        emails = await gmail_service.get_recent_emails(max_results, days_back)
        analysis = await gmail_service.analyze_email_sentiment(emails)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/gmail/search")
async def search_emails(query: str, max_results: int = 10, user_id: str = "default"):
    """Search emails by query"""
    try:
        await gmail_service.initialize(user_id)
        emails = await gmail_service.search_emails(query, max_results)
        return {"emails": emails, "query": query, "count": len(emails)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/gmail/stats")
async def get_email_stats(user_id: str = "default"):
    """Get email statistics"""
    try:
        await gmail_service.initialize(user_id)
        stats = await gmail_service.get_email_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/gmail/mark-read/{message_id}")
async def mark_email_as_read(message_id: str, user_id: str = "default"):
    """Mark an email as read"""
    try:
        await gmail_service.initialize(user_id)
        success = await gmail_service.mark_as_read(message_id)
        return {"success": success, "message": "Email marked as read" if success else "Failed to mark email as read"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/gmail/create-draft-reply")
async def create_draft_reply(message_id: str = Form(...), reply_content: str = Form(...), user_id: str = "default"):
    """Create a draft reply to an email"""
    try:
        await gmail_service.initialize(user_id)
        draft_id = await gmail_service.create_draft_reply(message_id, reply_content)
        return {"draft_id": draft_id, "message": "Draft reply created successfully" if draft_id else "Failed to create draft reply"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Calendar endpoints
@app.get("/api/calendar/events")
async def get_upcoming_events(days_ahead: int = 7, user_id: str = "default"):
    """Get upcoming calendar events"""
    try:
        await calendar_service.initialize(user_id)
        events = await calendar_service.get_upcoming_events(days_ahead)
        return {"events": events, "count": len(events)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calendar/create-reminder")
async def create_calendar_reminder(
    title: str = Form(...),
    description: str = Form(...),
    start_time: str = Form(...),
    reminder_minutes: int = Form(15),
    user_id: str = "default"
):
    """Create a calendar reminder"""
    try:
        await calendar_service.initialize(user_id)
        start_dt = datetime.fromisoformat(start_time)
        event_id = await calendar_service.create_reminder_event(title, description, start_dt, None, reminder_minutes)
        return {"event_id": event_id, "message": "Reminder created successfully" if event_id else "Failed to create reminder"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calendar/create-task-reminder")
async def create_task_reminder(
    task_title: str = Form(...),
    due_date: str = Form(...),
    email_context: str = Form(""),
    priority: str = Form("medium"),
    user_id: str = "default"
):
    """Create a task reminder in calendar"""
    try:
        await calendar_service.initialize(user_id)
        due_dt = datetime.fromisoformat(due_date)
        event_id = await calendar_service.create_task_reminder(task_title, due_dt, email_context, priority)
        return {"event_id": event_id, "message": "Task reminder created successfully" if event_id else "Failed to create task reminder"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calendar/intelligent-reminders")
async def create_intelligent_reminders(user_id: str = "default"):
    """Create intelligent reminders based on recent emails"""
    try:
        # First get tasks from emails
        await gmail_service.initialize(user_id)
        emails = await gmail_service.get_recent_emails(20, 7)
        tasks_data = await gmail_service.extract_tasks_from_emails(emails)
        
        # Then create calendar reminders
        await calendar_service.initialize(user_id)
        calendar_result = await calendar_service.create_intelligent_reminders(tasks_data)
        
        return {
            "email_analysis": tasks_data,
            "calendar_result": calendar_result,
            "message": "Intelligent reminders created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/calendar/events/{event_id}")
async def delete_calendar_event(event_id: str, user_id: str = "default"):
    """Delete a calendar event"""
    try:
        await calendar_service.initialize(user_id)
        success = await calendar_service.delete_event(event_id)
        return {"success": success, "message": "Event deleted successfully" if success else "Failed to delete event"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/calendar/free-time")
async def find_free_time(duration_minutes: int = 60, days_ahead: int = 7, user_id: str = "default"):
    """Find free time slots in calendar"""
    try:
        await calendar_service.initialize(user_id)
        free_slots = await calendar_service.find_free_time(duration_minutes, days_ahead)
        return {"free_slots": free_slots, "count": len(free_slots)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/calendar/focus-time")
async def create_focus_time_block(
    task_title: str = Form(...),
    duration_minutes: int = Form(60),
    user_id: str = "default"
):
    """Create a focus time block for a task"""
    try:
        await calendar_service.initialize(user_id)
        event_id = await calendar_service.create_focus_time_block(task_title, duration_minutes)
        return {"event_id": event_id, "message": "Focus time block created successfully" if event_id else "Failed to create focus time block"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount static files
app.mount("/static", StaticFiles(directory="../frontend/static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

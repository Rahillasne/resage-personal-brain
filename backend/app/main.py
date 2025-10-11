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

# Mount static files
app.mount("/static", StaticFiles(directory="../frontend/static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

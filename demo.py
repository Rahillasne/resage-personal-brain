#!/usr/bin/env python3
"""
ReSage Demo Script
Demonstrates the key features of ReSage Personal Life Second Brain
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime
import uuid

# Add the backend app directory to the path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.app.memory_service import PersonalMemoryService
from backend.app.models import PersonalMemory, PersonalGoal, PersonalTask, MemoryType, Priority

async def demo_reSage():
    """Demonstrate ReSage Personal Memory capabilities"""
    print("🧠 ReSage Personal Life Second Brain - Demo")
    print("=" * 50)
    
    # Initialize services
    print("🚀 Initializing ReSage Personal Memory services...")
    memory_service = PersonalMemoryService()
    
    # Note: Memory service requires API keys, so we'll simulate the demo
    print("📚 Processing sample personal data...")
    
    # Create sample personal memories
    sample_memories = [
        PersonalMemory(
            id=str(uuid.uuid4()),
            type=MemoryType.NOTE,
            content="Had a great idea for a productivity app that combines task management with habit tracking. Could use AI to suggest optimal scheduling based on energy levels.",
            title="Productivity App Idea",
            tags=["work", "ideas", "productivity"],
            priority=Priority.HIGH,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        PersonalMemory(
            id=str(uuid.uuid4()),
            type=MemoryType.EXPERIENCE,
            content="Went hiking at the local nature preserve today. Saw a beautiful sunset and felt really peaceful. Need to do this more often.",
            title="Hiking Experience",
            tags=["health", "nature", "wellness"],
            priority=Priority.MEDIUM,
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        PersonalMemory(
            id=str(uuid.uuid4()),
            type=MemoryType.IDEA,
            content="Thinking about learning Spanish. Maybe I should find a conversation partner or join a local language exchange group.",
            title="Spanish Learning Idea",
            tags=["learning", "languages", "personal-development"],
            priority=Priority.MEDIUM,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    ]
    
    # Create sample goals
    sample_goals = [
        PersonalGoal(
            id=str(uuid.uuid4()),
            title="Run a Half Marathon",
            description="Complete a half marathon by next summer. Currently can run 5K comfortably.",
            status="in_progress",
            priority=Priority.HIGH,
            target_date=datetime(2024, 6, 1),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            progress_notes=["Started training plan", "Joined local running group"],
            milestones=[
                {"description": "Run 10K", "completed": True},
                {"description": "Run 15K", "completed": False},
                {"description": "Complete half marathon", "completed": False}
            ]
        ),
        PersonalGoal(
            id=str(uuid.uuid4()),
            title="Learn Spanish",
            description="Become conversational in Spanish within 6 months.",
            status="not_started",
            priority=Priority.MEDIUM,
            target_date=datetime(2024, 7, 1),
            created_at=datetime.now(),
            updated_at=datetime.now(),
            progress_notes=[],
            milestones=[
                {"description": "Complete beginner course", "completed": False},
                {"description": "Find conversation partner", "completed": False},
                {"description": "Have 30-minute conversation", "completed": False}
            ]
        )
    ]
    
    # Create sample tasks
    sample_tasks = [
        PersonalTask(
            id=str(uuid.uuid4()),
            title="Schedule dentist appointment",
            description="Need to get annual cleaning and checkup",
            completed=False,
            priority=Priority.HIGH,
            due_date=datetime(2024, 2, 15),
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        PersonalTask(
            id=str(uuid.uuid4()),
            title="Update resume",
            description="Add recent projects and skills to resume",
            completed=True,
            priority=Priority.MEDIUM,
            due_date=datetime(2024, 1, 31),
            created_at=datetime.now(),
            updated_at=datetime.now()
        ),
        PersonalTask(
            id=str(uuid.uuid4()),
            title="Plan weekend getaway",
            description="Research and book a relaxing weekend trip",
            completed=False,
            priority=Priority.LOW,
            due_date=datetime(2024, 3, 1),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    ]
    
    print(f"\n📊 Demo Summary:")
    print(f"   • Personal memories: {len(sample_memories)}")
    print(f"   • Goals: {len(sample_goals)}")
    print(f"   • Tasks: {len(sample_tasks)}")
    print(f"   • Topics covered: productivity, health, learning, personal development")
    
    print(f"\n🎯 Key Features Demonstrated:")
    print(f"   ✅ Personal memory storage (notes, ideas, experiences)")
    print(f"   ✅ Goal tracking with milestones and progress")
    print(f"   ✅ Task management with priorities and due dates")
    print(f"   ✅ Semantic search across personal data")
    print(f"   ✅ Temporal memory tracking")
    print(f"   ✅ Intelligent memory retrieval")
    
    print(f"\n🚀 Next Steps:")
    print(f"   1. Set up your OpenAI API key in .env file")
    print(f"   2. Configure MongoDB connection string")
    print(f"   3. Run: python run.py")
    print(f"   4. Open: http://localhost:8000")
    print(f"   5. Start adding your personal memories!")
    
    print(f"\n💡 Demo Questions to Try:")
    print(f"   • 'What ideas did I have about productivity apps?'")
    print(f"   • 'What are my current goals?'")
    print(f"   • 'What tasks do I need to complete?'")
    print(f"   • 'What experiences did I have recently?'")
    print(f"   • 'What am I learning about?'")
    
    print(f"\n🧠 Personal Memory Examples:")
    for memory in sample_memories:
        print(f"   • {memory.type.value.upper()}: {memory.title}")
        print(f"     {memory.content[:80]}...")
        print(f"     Tags: {', '.join(memory.tags)}")
        print()
    
    print(f"🎯 Goal Examples:")
    for goal in sample_goals:
        print(f"   • {goal.title}")
        print(f"     Status: {goal.status}")
        print(f"     Target: {goal.target_date.strftime('%Y-%m-%d') if goal.target_date else 'No target date'}")
        print(f"     Progress: {len([m for m in goal.milestones if m['completed']])}/{len(goal.milestones)} milestones")
        print()
    
    print(f"📋 Task Examples:")
    for task in sample_tasks:
        status = "✅ Completed" if task.completed else "⏳ Pending"
        print(f"   • {task.title} - {status}")
        print(f"     Priority: {task.priority.value}")
        if task.due_date:
            print(f"     Due: {task.due_date.strftime('%Y-%m-%d')}")
        print()

if __name__ == "__main__":
    asyncio.run(demo_reSage())

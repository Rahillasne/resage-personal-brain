from pydantic import BaseModel
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum

class MemoryType(str, Enum):
    NOTE = "note"
    IDEA = "idea"
    TASK = "task"
    GOAL = "goal"
    CONVERSATION = "conversation"
    REMINDER = "reminder"
    EXPERIENCE = "experience"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class GoalStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    PAUSED = "paused"
    CANCELLED = "cancelled"

class PersonalMemory(BaseModel):
    id: str
    type: MemoryType
    content: str
    title: Optional[str] = None
    tags: List[str] = []
    priority: Priority = Priority.MEDIUM
    created_at: datetime
    updated_at: datetime
    context: Dict[str, Any] = {}  # Additional context like location, mood, etc.
    related_memories: List[str] = []  # IDs of related memories
    embeddings: Optional[List[float]] = None
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    predicted_score: float = 0.0

class PersonalGoal(BaseModel):
    id: str
    title: str
    description: str
    status: GoalStatus = GoalStatus.NOT_STARTED
    priority: Priority = Priority.MEDIUM
    target_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    progress_notes: List[str] = []
    milestones: List[Dict[str, Any]] = []
    related_memories: List[str] = []

class PersonalTask(BaseModel):
    id: str
    title: str
    description: str
    completed: bool = False
    priority: Priority = Priority.MEDIUM
    due_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    context: Dict[str, Any] = {}
    related_goal_id: Optional[str] = None

class ConversationMemory(BaseModel):
    id: str
    user_message: str
    ai_response: str
    timestamp: datetime
    context_summary: str
    topics_discussed: List[str] = []
    insights_extracted: List[str] = []
    follow_up_items: List[str] = []

class MemoryQuery(BaseModel):
    query: str
    memory_types: Optional[List[MemoryType]] = None
    date_range: Optional[Dict[str, datetime]] = None
    tags: Optional[List[str]] = None
    limit: int = 10

class MemoryInsight(BaseModel):
    id: str
    insight_type: str  # "pattern", "goal_progress", "memory_cluster", etc.
    content: str
    confidence: float
    related_memories: List[str]
    created_at: datetime

class PersonalDashboard(BaseModel):
    recent_memories: List[PersonalMemory]
    active_goals: List[PersonalGoal]
    pending_tasks: List[PersonalTask]
    insights: List[MemoryInsight]
    memory_stats: Dict[str, Any]
    goal_progress: Dict[str, float]


class ContextLogEntry(BaseModel):
    id: str
    user_id: str
    query: str
    timestamp: datetime
    response_time: float
    memory_ids: List[str] = []
    query_topic: Optional[str] = None


class CachePerformanceMetric(BaseModel):
    id: str
    user_id: str
    timestamp: datetime
    cache_level: str
    hit: bool
    response_time: float
    traditional_response_time: Optional[float] = None
    savings: Optional[float] = None


class PredictedContext(BaseModel):
    memory_id: str
    score: float
    explanation: Optional[str] = None
    confidence: Optional[float] = None
    matched: bool = False


class ContextFingerprint(BaseModel):
    user_id: str
    timestamp: datetime
    time_of_day: str
    recent_topics: List[str]
    mood: Optional[str] = None
    matching_sessions: int = 0

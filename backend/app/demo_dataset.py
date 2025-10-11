"""Generate a realistic dataset for demo purposes."""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta
from typing import List

from .database import get_database
from .models import ContextLogEntry, MemoryType, PersonalMemory, Priority

MORNING_TOPICS = ["work goals", "planning", "strategy", "OKRs"]
EVENING_TOPICS = ["reflection", "gratitude", "personal growth", "wellness"]


def _random_datetime(start: datetime, end: datetime) -> datetime:
    delta = end - start
    seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=seconds)


async def create_demo_dataset(user_id: str = "demo-user") -> None:
    db = await get_database()
    now = datetime.utcnow()
    start = now - timedelta(days=14)

    memories: List[dict] = []
    for idx in range(100):
        is_morning = idx % 2 == 0
        created_at = _random_datetime(start, now)
        topic = random.choice(MORNING_TOPICS if is_morning else EVENING_TOPICS)
        memory = PersonalMemory(
            id=str(uuid.uuid4()),
            type=MemoryType.NOTE,
            content=f"Memory #{idx} about {topic}",
            title=f"{topic.title()} #{idx}",
            tags=[topic.split()[0], "morning" if is_morning else "evening"],
            priority=Priority.MEDIUM,
            created_at=created_at,
            updated_at=created_at,
            context={"time_of_day": "morning" if is_morning else "evening"},
            access_count=random.randint(0, 20),
            last_accessed=_random_datetime(created_at, now),
            predicted_score=0.0,
        )
        memories.append(memory.model_dump() | {"user_id": user_id})

    await db.personal_memories.insert_many(memories)

    logs = []
    for idx in range(50):
        timestamp = _random_datetime(start, now)
        topic = random.choice(MORNING_TOPICS if timestamp.hour < 12 else EVENING_TOPICS)
        logs.append(
            ContextLogEntry(
                id=str(uuid.uuid4()),
                user_id=user_id,
                query=f"Tell me about {topic}",
                timestamp=timestamp,
                response_time=random.uniform(50, 150),
                memory_ids=[random.choice(memories)["id"] for _ in range(2)],
                query_topic=topic,
            ).model_dump()
        )
    await db.context_logs.insert_many(logs)

    for memory in memories:
        await db.personal_memories.update_one(
            {"id": memory["id"]},
            {"$set": {"predicted_score": random.random(), "access_count": random.randint(0, 30)}},
        )

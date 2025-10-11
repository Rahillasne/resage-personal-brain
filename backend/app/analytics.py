"""MongoDB helpers that showcase Atlas Vector Search and temporal analytics."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Iterable, List

from .database import get_database


async def vector_search_memories(user_id: str, embedding: Iterable[float], limit: int = 10) -> List[Dict[str, Any]]:
    """Demonstrate how Atlas Vector Search can be used to retrieve similar memories."""
    db = await get_database()
    pipeline = [
        {
            "$vectorSearch": {
                "index": "personal_memory_embeddings",
                "path": "embeddings",
                "queryVector": list(embedding),
                "numCandidates": 200,
                "limit": limit,
                "filter": {"user_id": user_id},
            }
        },
        {"$project": {"id": 1, "content": 1, "score": {"$meta": "vectorSearchScore"}}},
    ]
    return [doc async for doc in db.personal_memories.aggregate(pipeline)]


async def hourly_usage_breakdown(user_id: str) -> List[Dict[str, Any]]:
    """Run the aggregation pipeline that powers the heatmap visualisation."""
    db = await get_database()
    pipeline = [
        {"$match": {"user_id": user_id}},
        {
            "$group": {
                "_id": {"hour": {"$hour": "$timestamp"}},
                "common_topics": {"$push": "$query_topic"},
                "avg_response_time": {"$avg": "$response_time"},
            }
        },
        {"$sort": {"_id": 1}},
    ]
    return [doc async for doc in db.context_logs.aggregate(pipeline)]


async def append_cache_metric(user_id: str, hit_rate: float, cache_hit: bool, response_time: float) -> None:
    """Store a data point inside the cache_metrics time series collection."""
    db = await get_database()
    await db.cache_metrics.insert_one(
        {
            "user_id": user_id,
            "timestamp": datetime.utcnow(),
            "hit_rate": hit_rate,
            "cache_hit": cache_hit,
            "response_time": response_time,
        }
    )

"""Utilities for logging cache performance metrics."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable

from .analytics import append_cache_metric
from .database import get_database


async def log_query_metrics(
    user_id: str,
    query: str,
    memory_ids: Iterable[str],
    response_time: float,
    cache_hit: bool,
    contexts_used: Iterable[str],
    traditional_response_time: float | None = None,
    cost_savings: float | None = None,
) -> None:
    db = await get_database()
    log_entry = {
        "user_id": user_id,
        "query": query,
        "timestamp": datetime.utcnow(),
        "memory_ids": list(memory_ids),
        "response_time": response_time,
        "cache_hit": cache_hit,
        "contexts_used": list(contexts_used),
        "traditional_response_time": traditional_response_time,
        "cost_savings": cost_savings,
    }
    await db.cache_performance.insert_one(log_entry)

    hit_rate = 1.0 if cache_hit else 0.0
    await append_cache_metric(user_id, hit_rate, cache_hit, response_time)

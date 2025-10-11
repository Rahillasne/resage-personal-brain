"""Prediction engine for proactively loading user contexts."""
from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Tuple

import numpy as np

from .database import get_database
from .models import ContextLogEntry, PersonalMemory, PredictedContext

DECAY_HALF_LIFE_HOURS = 12


def _exponential_decay(delta: timedelta) -> float:
    hours = max(delta.total_seconds() / 3600, 0)
    if hours == 0:
        return 1.0
    return math.exp(-math.log(2) * hours / DECAY_HALF_LIFE_HOURS)


def _time_bucket(dt: datetime) -> str:
    hour = dt.hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 21:
        return "evening"
    return "late-night"


async def analyze_temporal_patterns(user_id: str) -> Dict[str, Any]:
    """Return a summary of the user's activity patterns over the last week."""
    db = await get_database()
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    cursor = db.context_logs.find({"user_id": user_id, "timestamp": {"$gte": seven_days_ago}})
    logs = [ContextLogEntry(**log) async for log in cursor]
    if not logs:
        return {"time_buckets": {}, "topics": Counter(), "frequency": Counter()}

    bucket_counts = Counter()
    topic_counts = Counter()
    memory_frequency = Counter()
    for log in logs:
        bucket_counts[_time_bucket(log.timestamp)] += 1
        if log.query_topic:
            topic_counts[log.query_topic] += 1
        for memory_id in log.memory_ids:
            memory_frequency[memory_id] += 1

    dominant_bucket = bucket_counts.most_common(1)[0][0] if bucket_counts else None
    return {
        "time_buckets": dict(bucket_counts),
        "dominant_bucket": dominant_bucket,
        "topics": dict(topic_counts),
        "frequency": dict(memory_frequency),
    }


def _semantic_similarity(embedding_a: Iterable[float], embedding_b: Iterable[float]) -> float:
    a = np.array(list(embedding_a), dtype=float)
    b = np.array(list(embedding_b), dtype=float)
    if not a.size or not b.size:
        return 0.0
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


async def calculate_context_scores(
    memories: List[PersonalMemory],
    current_time: datetime,
    user_patterns: Dict[str, Any],
    recent_query_embedding: Iterable[float] | None = None,
) -> List[Tuple[PersonalMemory, float, Dict[str, float]]]:
    """Calculate context scores using multiple factors."""
    freq_map = Counter(user_patterns.get("frequency", {}))
    bucket = _time_bucket(current_time)
    breakdown: List[Tuple[PersonalMemory, float, Dict[str, float]]] = []

    for memory in memories:
        recency = _exponential_decay(current_time - (memory.last_accessed or memory.updated_at))
        frequency = 1 + freq_map.get(memory.id, 0)
        temporal_score = 1.5 if user_patterns.get("dominant_bucket") == bucket else 1.0
        semantic_score = 0.0
        if recent_query_embedding and memory.embeddings:
            semantic_score = _semantic_similarity(recent_query_embedding, memory.embeddings)

        score_components = {
            "recency": recency,
            "frequency": float(frequency),
            "temporal": float(temporal_score),
            "semantic": float(semantic_score),
        }
        total = recency * 0.4 + frequency * 0.2 + temporal_score * 0.2 + semantic_score * 0.2
        breakdown.append((memory, float(total), score_components))

    breakdown.sort(key=lambda item: item[1], reverse=True)
    return breakdown


async def predict_next_contexts(user_id: str, n: int = 20) -> List[PredictedContext]:
    """Return the top N predicted contexts for the given user."""
    db = await get_database()
    user_patterns = await analyze_temporal_patterns(user_id)
    current_time = datetime.utcnow()

    # Use the last warm cache refresh as a proxy for the latest embedding.
    last_log = await db.context_logs.find_one({"user_id": user_id}, sort=[("timestamp", -1)])
    recent_embedding = last_log.get("query_embedding") if last_log else None

    memory_cursor = db.personal_memories.find({"user_id": user_id}).sort("last_accessed", -1).limit(200)
    memories = [PersonalMemory(**memory) async for memory in memory_cursor]
    scored = await calculate_context_scores(memories, current_time, user_patterns, recent_embedding)

    predictions: List[PredictedContext] = []
    for memory, score, components in scored[:n]:
        explanation = (
            f"recency={components['recency']:.2f}, freq={components['frequency']}, "
            f"temporal={components['temporal']:.2f}, semantic={components['semantic']:.2f}"
        )
        predictions.append(
            PredictedContext(
                memory_id=memory.id,
                score=score,
                explanation=explanation,
                confidence=min(0.99, score / 5),
            )
        )
        await db.personal_memories.update_one(
            {"id": memory.id},
            {"$set": {"predicted_score": score, "last_accessed": memory.last_accessed}},
        )
    return predictions


async def log_prediction_performance(
    user_id: str,
    predictions: List[PredictedContext],
    actual_memory_ids: Iterable[str],
    response_time: float,
    cache_hit: bool,
) -> None:
    """Persist metrics to MongoDB for analysis."""
    db = await get_database()
    matched = set(actual_memory_ids)
    matched_predictions = sum(1 for prediction in predictions if prediction.memory_id in matched)
    accuracy = matched_predictions / max(len(predictions), 1)

    await db.cache_performance.insert_one(
        {
            "user_id": user_id,
            "timestamp": datetime.utcnow(),
            "predicted": [prediction.model_dump() for prediction in predictions],
            "actual": list(actual_memory_ids),
            "hit_rate": accuracy,
            "cache_hit": cache_hit,
            "response_time": response_time,
        }
    )

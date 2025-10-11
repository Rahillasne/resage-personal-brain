"""Generate a context fingerprint for the active session."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Dict, Iterable, List

from .models import ContextFingerprint


def _time_of_day_label(timestamp: datetime) -> str:
    hour = timestamp.hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 21:
        return "evening"
    return "late-night"


def build_context_fingerprint(
    user_id: str,
    recent_topics: Iterable[str],
    mood: str | None,
    historical_fingerprints: List[ContextFingerprint],
    timestamp: datetime | None = None,
) -> ContextFingerprint:
    timestamp = timestamp or datetime.utcnow()
    topic_counter = Counter(recent_topics)
    label = _time_of_day_label(timestamp)
    matches = sum(1 for fingerprint in historical_fingerprints if fingerprint.time_of_day == label)
    return ContextFingerprint(
        user_id=user_id,
        timestamp=timestamp,
        time_of_day=label,
        recent_topics=list(topic_counter.keys()),
        mood=mood,
        matching_sessions=matches,
    )

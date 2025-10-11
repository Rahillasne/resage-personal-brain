"""In-memory cache for predicted contexts.

The cache keeps two tiers per user:
- A hot cache containing the last interactions (recent memories actually used)
- A warm cache containing predictions for the next interactions

Both caches store rich metadata so we can analyse performance later.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from threading import Lock
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .models import PredictedContext


@dataclass
class CacheEntry:
    """Represents a cached context."""

    memory_id: str
    payload: Dict[str, Any]
    score: float = 0.0
    cache_level: str = "hot"
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_accessed: datetime = field(default_factory=datetime.utcnow)
    access_count: int = 0
    explanation: Optional[str] = None
    confidence: Optional[float] = None

    def touch(self) -> None:
        self.last_accessed = datetime.utcnow()
        self.access_count += 1


class MemoryCache:
    """Cache that maintains hot and warm tiers for each user."""

    def __init__(self, hot_limit: int = 50, warm_limit: int = 20) -> None:
        self.hot_limit = hot_limit
        self.warm_limit = warm_limit
        self._hot_cache: Dict[str, OrderedDict[str, CacheEntry]] = {}
        self._warm_cache: Dict[str, OrderedDict[str, CacheEntry]] = {}
        self._lock = Lock()
        self._metrics: Dict[str, Dict[str, int]] = {}

    def _get_cache(self, cache: Dict[str, OrderedDict[str, CacheEntry]], user_id: str) -> OrderedDict[str, CacheEntry]:
        if user_id not in cache:
            cache[user_id] = OrderedDict()
        return cache[user_id]

    def record_interaction(self, user_id: str, memory_id: str, payload: Dict[str, Any]) -> CacheEntry:
        """Add an entry to the hot cache for a user."""
        with self._lock:
            hot_cache = self._get_cache(self._hot_cache, user_id)
            entry = hot_cache.get(memory_id)
            if entry:
                entry.payload.update(payload)
                entry.touch()
            else:
                entry = CacheEntry(memory_id=memory_id, payload=payload, cache_level="hot")
                hot_cache[memory_id] = entry
                if len(hot_cache) > self.hot_limit:
                    hot_cache.popitem(last=False)
            self._track_metric(user_id, "interactions")
            return entry

    def prime_warm_cache(self, user_id: str, predictions: Iterable[PredictedContext], memory_lookup: Dict[str, Dict[str, Any]]) -> None:
        """Replace the warm cache for a user with the provided predictions."""
        with self._lock:
            warm_cache = self._get_cache(self._warm_cache, user_id)
            warm_cache.clear()
            for predicted in list(predictions)[: self.warm_limit]:
                payload = memory_lookup.get(predicted.memory_id, {}).copy()
                entry = CacheEntry(
                    memory_id=predicted.memory_id,
                    payload=payload,
                    score=predicted.score,
                    cache_level="warm",
                    explanation=predicted.explanation,
                    confidence=predicted.confidence,
                )
                warm_cache[predicted.memory_id] = entry
            self._track_metric(user_id, "warm_refreshes")

    def get(self, user_id: str, memory_id: str) -> Optional[CacheEntry]:
        """Retrieve an entry from either cache."""
        with self._lock:
            hot_cache = self._get_cache(self._hot_cache, user_id)
            warm_cache = self._get_cache(self._warm_cache, user_id)
            if memory_id in hot_cache:
                entry = hot_cache[memory_id]
                entry.touch()
                self._track_metric(user_id, "hot_hits")
                return entry
            if memory_id in warm_cache:
                entry = warm_cache[memory_id]
                entry.touch()
                self._track_metric(user_id, "warm_hits")
                return entry
            self._track_metric(user_id, "misses")
            return None

    def snapshot(self, user_id: str) -> Dict[str, List[CacheEntry]]:
        """Return copies of the caches for inspection."""
        with self._lock:
            hot_cache = list(self._get_cache(self._hot_cache, user_id).values())
            warm_cache = list(self._get_cache(self._warm_cache, user_id).values())
            return {
                "hot": [CacheEntry(**entry.__dict__) for entry in hot_cache],
                "warm": [CacheEntry(**entry.__dict__) for entry in warm_cache],
            }

    def metrics(self, user_id: str) -> Dict[str, int]:
        with self._lock:
            return self._metrics.get(user_id, {}).copy()

    def active_users(self) -> List[str]:
        with self._lock:
            users = set(self._hot_cache.keys()) | set(self._warm_cache.keys())
            return list(users)

    def _track_metric(self, user_id: str, metric: str) -> None:
        metrics = self._metrics.setdefault(user_id, {})
        metrics[metric] = metrics.get(metric, 0) + 1


memory_cache = MemoryCache()
"""Module level cache instance used by the API and background tasks."""

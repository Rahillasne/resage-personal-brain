"""Background worker that keeps the warm cache populated."""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Iterable, Optional

from .cache_engine import memory_cache
from .database import get_database
from .models import PredictedContext
from .predictor import log_prediction_performance, predict_next_contexts


class PreloadingService:
    def __init__(self, interval_seconds: int = 30) -> None:
        self.interval_seconds = interval_seconds
        self._task: Optional[asyncio.Task[None]] = None
        self._running = asyncio.Event()

    async def start(self) -> None:
        if self._task is None:
            self._running.set()
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task:
            self._running.clear()
            await self._task
            self._task = None

    async def _run(self) -> None:
        while self._running.is_set():
            await self.refresh_active_users()
            await asyncio.sleep(self.interval_seconds)

    async def refresh_active_users(self) -> None:
        db = await get_database()
        for user_id in memory_cache.active_users():
            predictions = await predict_next_contexts(user_id)
            memory_lookup = {memory["id"]: memory async for memory in db.personal_memories.find({"user_id": user_id})}
            memory_cache.prime_warm_cache(user_id, predictions, memory_lookup)
            await self._log_refresh(user_id, predictions)

    async def _log_refresh(self, user_id: str, predictions: Iterable[PredictedContext]) -> None:
        db = await get_database()
        await db.cache_performance.insert_one(
            {
                "user_id": user_id,
                "timestamp": datetime.utcnow(),
                "event": "warm_cache_refresh",
                "predictions": [prediction.model_dump() for prediction in predictions],
            }
        )

    async def log_usage(self, user_id: str, memory_ids: Iterable[str], response_time: float, cache_hit: bool) -> None:
        predictions = memory_cache.snapshot(user_id)["warm"]
        await log_prediction_performance(
            user_id,
            [PredictedContext(memory_id=entry.memory_id, score=entry.score, explanation=entry.explanation, confidence=entry.confidence) for entry in predictions],
            memory_ids,
            response_time,
            cache_hit,
        )


preloader = PreloadingService()

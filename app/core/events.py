from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from collections.abc import Callable, Coroutine
from typing import Any

logger = logging.getLogger(__name__)

EventHandler = Callable[..., Coroutine[Any, Any, None]]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def on(self, event_name: str, handler: EventHandler) -> None:
        self._handlers[event_name].append(handler)

    def off(self, event_name: str, handler: EventHandler) -> None:
        self._handlers[event_name].remove(handler)

    async def emit(self, event_name: str, **kwargs: Any) -> None:
        handlers = self._handlers.get(event_name, [])
        for handler in handlers:
            try:
                await handler(**kwargs)
            except Exception:
                logger.exception("Error in event handler for '%s'", event_name)

    def emit_background(self, event_name: str, **kwargs: Any) -> None:
        handlers = self._handlers.get(event_name, [])
        for handler in handlers:
            asyncio.create_task(self._safe_call(handler, event_name, **kwargs))

    @staticmethod
    async def _safe_call(handler: EventHandler, event_name: str, **kwargs: Any) -> None:
        try:
            await handler(**kwargs)
        except Exception:
            logger.exception("Error in background event handler for '%s'", event_name)


event_bus = EventBus()

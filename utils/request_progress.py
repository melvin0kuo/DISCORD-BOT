"""Per-member/per-channel cancellation and delayed chat progress."""

import asyncio
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class _ActiveRequest:
    key: tuple[str, str]
    task: asyncio.Task
    cancel_requested: bool = False


class ActiveRequests:
    """Use Discord IDs, not display names or model-supplied targets."""

    def __init__(self):
        self.active = {}

    def begin(self, channel_id, user_id):
        task = asyncio.current_task()
        if task is None:
            raise RuntimeError("A running task is required")
        key = (str(channel_id), str(user_id))
        entry = _ActiveRequest(key, task)
        self.active.setdefault(key, {})[task] = entry
        return entry

    def end(self, entry):
        bucket = self.active.get(entry.key)
        if bucket is not None and bucket.get(entry.task) is entry:
            bucket.pop(entry.task)
            if not bucket:
                del self.active[entry.key]

    def cancel(self, channel_id, user_id):
        bucket = self.active.get((str(channel_id), str(user_id)), {})
        count = 0
        for entry in list(bucket.values()):
            if entry.task is asyncio.current_task() or entry.task.done() or entry.cancel_requested:
                continue
            entry.cancel_requested = entry.task.cancel()
            count += int(entry.cancel_requested)
        return count


class RequestProgress:
    """Don't edit for short phases or overwrite streaming text with status."""

    def __init__(self, edit, delay=4):
        self.edit = edit
        self.delay = delay
        self.answer_started = False
        self._closed = False
        self._pending = None
        self._phase = None

    async def _stop_pending(self):
        previous, self._pending = self._pending, None
        if previous is not None:
            previous.cancel()
            await asyncio.gather(previous, return_exceptions=True)

    async def phase(self, text):
        if self._closed or self.answer_started or self._phase == text:
            return
        self._phase = text
        await self._stop_pending()
        self._pending = asyncio.create_task(self._show_later(text))

    async def _show_later(self, text):
        await asyncio.sleep(self.delay)
        try:
            await self.edit(text)
        except Exception:
            logger.debug("Could not update request progress", exc_info=True)

    async def start_answer(self):
        self.answer_started = True
        await self.close()

    async def close(self):
        self._closed = True
        await self._stop_pending()

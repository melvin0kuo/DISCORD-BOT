import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


def test_cancel_is_person_and_channel_scoped_and_cleans_up():
    from utils.request_progress import ActiveRequests

    async def run():
        requests = ActiveRequests()
        started = asyncio.Queue()
        hold = asyncio.Event()

        async def worker(channel, user):
            entry = requests.begin(channel, user)
            await started.put(entry)
            try:
                await hold.wait()
            finally:
                requests.end(entry)

        target = asyncio.create_task(worker(10, 1))
        other_user = asyncio.create_task(worker(10, 2))
        other_channel = asyncio.create_task(worker(11, 1))
        entries = [await started.get() for _ in range(3)]
        assert requests.cancel(11, 2) == 0
        assert requests.cancel(10, 1) == 1
        assert requests.cancel(10, 1) == 0
        with pytest.raises(asyncio.CancelledError):
            await target
        assert entries[0].cancel_requested
        assert not other_user.done() and not other_channel.done()
        hold.set()
        await asyncio.gather(other_user, other_channel)
        assert not requests.active

    asyncio.run(run())


def test_delayed_progress_keeps_latest_phase_and_never_overwrites_reply():
    from utils.request_progress import RequestProgress

    async def run():
        edit = AsyncMock()
        progress = RequestProgress(edit, delay=0)
        await progress.phase("記憶查詢中")
        await progress.phase("讀取附件中")
        assert edit.await_count == 0
        for _ in range(3):
            await asyncio.sleep(0)
        edit.assert_awaited_once_with("讀取附件中")

        await progress.phase("整理中")
        await progress.start_answer()
        await progress.phase("不能覆蓋已送出的文字")
        for _ in range(3):
            await asyncio.sleep(0)
        edit.assert_awaited_once_with("讀取附件中")
        await progress.close()

    asyncio.run(run())


def test_cancel_command_targets_callers_own_channel(memory_db):
    from cogs.conversation import Conversation

    async def run():
        cog = object.__new__(Conversation)
        cog.active_requests = SimpleNamespace(cancel=lambda channel, user: int((channel, user) == (10, 1)))
        ctx = SimpleNamespace(channel=SimpleNamespace(id=10), author=SimpleNamespace(id=1), send=AsyncMock())
        await Conversation.cancel_request.callback(cog, ctx)
        assert "已要求停止 1 個" in ctx.send.await_args.args[0]
        ctx.channel.id = 11
        await Conversation.cancel_request.callback(cog, ctx)
        assert "沒有" in ctx.send.await_args.args[0]

    asyncio.run(run())


@pytest.mark.parametrize("partial", [False, True])
def test_cancel_closes_chat_stream_without_overwriting_partial_reply(memory_db, monkeypatch, partial):
    from contextlib import asynccontextmanager

    from cogs import conversation
    from utils.request_progress import ActiveRequests

    async def run():
        monkeypatch.setattr(conversation, "user_db", memory_db[0])
        Conversation = conversation.Conversation
        cog = object.__new__(Conversation)
        cog.active_requests = ActiveRequests()
        entered, closed = asyncio.Event(), asyncio.Event()
        next_chunk = asyncio.Event()
        sent = SimpleNamespace(content=None)

        async def edit(content, **kwargs):
            sent.content = content

        async def send(content, **kwargs):
            sent.content = content
            return sent

        @asynccontextmanager
        async def typing():
            yield

        async def model_stream(*args, **kwargs):
            try:
                if partial:
                    yield "精簡的部分回覆"
                entered.set()
                await next_chunk.wait()
                yield "這一段不應送達"
            finally:
                closed.set()

        cog.llm_handler = SimpleNamespace(
            is_prompt_injection_attack=AsyncMock(return_value=False),
            get_user_full_context=lambda *args: "",
            get_llm_response_stream=model_stream,
        )
        channel = SimpleNamespace(id=10, send=send)
        author = SimpleNamespace(id=1, name="Alice", display_name="Alice")
        ctx = SimpleNamespace(channel=channel, author=author, guild=None, send=send, typing=typing)
        sent.edit = edit
        task = asyncio.create_task(Conversation.chat.callback(cog, ctx, message="測試"))
        await asyncio.wait_for(entered.wait(), 2)
        assert cog.active_requests.cancel(10, 1) == 1
        await asyncio.wait_for(task, 2)
        assert closed.is_set() and not cog.active_requests.active
        assert sent.content == ("精簡的部分回覆" if partial else "⏹️ 已停止這則請求。")

    asyncio.run(run())

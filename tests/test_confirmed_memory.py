import asyncio
import numpy as np
import pytest

from utils.context_budget import count_if_needed
from utils.confirmed_memory import ConfirmedMemory, MemoryScope
from utils.vector_db import VectorDB

def test_correction_source_and_isolation(tmp_path):
    db = ConfirmedMemory(tmp_path / "memory.db")
    here = MemoryScope("guild", "room", "alice")
    others = [MemoryScope("guild", "other-room", "alice"),
              MemoryScope("guild", "room", "bob"),
              MemoryScope("other-guild", "room", "alice")]
    db.set(here, "首選", "A", "101")
    db.set(here, "  首選  ", "B", "102")
    assert [(m.title, m.value, m.source_id) for m in db.list(here)] == [("首選", "B", "102")]
    for scope in others:
        assert db.list(scope) == []
    assert db.forget(here, "首選")
    assert not db.forget(here, "首選")
    assert ConfirmedMemory(tmp_path / "memory.db").list(here) == []

def test_saved_fact_is_bounded_and_serialized_as_data(tmp_path):
    db = ConfirmedMemory(tmp_path / "memory.db")
    scope = MemoryScope("guild", "room", "alice")
    with pytest.raises(ValueError):
        db.set(scope, "", "anything")
    with pytest.raises(ValueError):
        db.set(scope, "key", "a" * 601)
    db.set(scope, "偏好", "不要跨頻道\n保留來源")
    assert "偏好" in db.context_for_channel("alice", "room")
    assert db.context_for_channel("alice", "other-room") == ""

def test_vector_clear_is_persistent_and_relevance_filtered(tmp_path):
    p = str(tmp_path / "vectors")
    db = VectorDB(p)
    a = np.zeros(768, dtype=np.float32)
    b = a.copy()
    a[0] = b[1] = 1
    db.add("alice", "room", "selected", a)
    db.add("alice", "room", "unrelated", b)
    db.add("alice", "other", "keep other room", a)
    db.add("bob", "room", "keep other user", a)
    assert [x["text"] for x in db.search("alice", "room", a, min_similarity=.65)] == ["selected"]
    assert db.delete_scope("alice", "room") == 2
    reopened = VectorDB(p)
    assert reopened.search("alice", "room", a) == []
    assert len(reopened.search("alice", "other", a)) == 1
    assert len(reopened.search("bob", "room", a)) == 1

def test_scope_clear_removes_conversations_and_summary_only(memory_db):
    db, _ = memory_db
    for room in ("room", "other"):
        db.log_interaction("1", "conversation_turn", "x", {"channel_id":room})
        db.set_user_data("1", f"conversation_summary_{room}", room)
    db.log_interaction("1", "ai_response", "x", {"channel_id":"room"})
    db.set_user_data("1", "personal_memory", "not scoped")
    assert db.clear_channel_conversation("1", "room") == 3
    assert db.get_user_data("1", "conversation_summary_room") is None
    assert db.get_user_data("1", "conversation_summary_other") == "other"
    assert db.get_user_data("1", "personal_memory") == "not scoped"
    assert [x["metadata"]["channel_id"] for x in db.get_user_interactions("1")] == ["other"]

def test_small_text_skips_generation_but_large_or_image_does_not():
    calls = []
    async def count(messages):
        calls.append(messages)
        return 123
    small = [{"role":"user", "content":"測試小問題"}]
    big = [{"role":"user", "content":"大" * 60000}]
    image = [{"role":"user", "content":[{"type":"image_url","image_url":{"url":"data:..."}}]}]
    assert asyncio.run(count_if_needed(small, [], count, 196608)) < 196608
    assert calls == []
    assert asyncio.run(count_if_needed(big, [], count, 196608)) == 123
    assert asyncio.run(count_if_needed(image, [], count, 196608)) == 123
    assert calls == [big, image]


def test_discord_memory_commands_use_exact_actor_channel_and_ephemeral(tmp_path):
    async def run():
        from types import SimpleNamespace as NS
        from unittest.mock import AsyncMock
        from cogs.conversation_memory_commands import ConversationMemoryCommands

        store = ConfirmedMemory(tmp_path / "facts.sqlite3")
        scope = MemoryScope("3","2","1")
        other = MemoryScope("3","2","4")
        store.set(other, "first", "private")
        chat = NS(llm_handler=NS(confirmed_memory=store))
        cog = ConversationMemoryCommands(NS(get_cog=lambda name: chat if name=="Conversation" else None))
        response = NS(send_message=AsyncMock(), defer=AsyncMock())
        followup = NS(send=AsyncMock())
        channel = NS(id=2,fetch_message=AsyncMock(return_value=NS(author=NS(id=4), channel=NS(id=2))))
        actor = NS(user=NS(id=1), guild_id=3, channel_id=2, channel=channel, response=response, followup=followup)
        await cog.set_confirmed_memory.callback(cog,actor,"first","mine","123")
        assert store.list(scope) == []
        channel.fetch_message.return_value=NS(author=NS(id=1),channel=NS(id=2))
        await cog.set_confirmed_memory.callback(cog,actor,"first","mine","123")
        assert store.list(scope)[0].source_id == "123"
        await cog.list_confirmed_memory.callback(cog,actor,1)
        msg = response.send_message.await_args
        assert "private" not in msg.args[0] and "mine" in msg.args[0] and msg.kwargs["ephemeral"]
        await cog.forget_confirmed_memory.callback(cog,actor,"first")
        assert store.list(scope) == []
        assert [x.value for x in store.list(other)] == ["private"]
    asyncio.run(run())

def test_clear_runtime_restores_no_old_turns_or_vectors(handler,memory_db):
    async def run():
        db, _ = memory_db
        from utils import llm_handler as module
        module.conversation_memory.add_conversation_turn("1","room","old","answer")
        module.conversation_memory.add_conversation_turn("1","other","keep","answer")
        handler.add_to_history("1","room","user","old")
        handler._local_vector_store = VectorDB("test-vectors")
        vec = np.ones(768,dtype=np.float32)
        handler._local_vector_store.add("1","room","old",vec)
        handler._local_vector_store.add("1","other","keep",vec)
        assert await handler.clear_scoped_chat_memory("1","room") == (1,1)
        assert handler._get_user_history("1","room") == []
        assert module.conversation_memory._get_recent_conversations("1","room",10) == []
        assert len(module.conversation_memory._get_recent_conversations("1","other",10)) == 1
        assert VectorDB("test-vectors").search("1","room",vec) == []
    asyncio.run(run())

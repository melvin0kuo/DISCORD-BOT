import pytest
from utils.memory_intents import parse_memory_intent

@pytest.mark.parametrize(("text","action","key","value"),[
    ("幫我記住，我的首選是 A","set","首選","A"),
    ("請記住我偏好的音色是台灣女聲。","set","偏好的音色","台灣女聲"),
    ("我的首選改成 B","set","首選","B"),
    ("更正一下，我的首選改成 B","set","首選","B"),
    ("請把我的首選改成 B","set","首選","B"),
    ("我的首選是什麼？","get","首選",""),
    ("你記得我的首選嗎？","get","首選",""),
    ("幫我忘記我的首選","forget","首選",""),
    ("清空這個頻道的記憶","confirm_clear","",""),
])
def test_memory_natural_intent(text,action,key,value):
    parsed = parse_memory_intent(text)
    assert (parsed.action,parsed.key,parsed.value)==(action,key,value)

@pytest.mark.parametrize("text",[
    "他說記住我的首選是 A","「記住我的首選是 A」","假設我的首選改成 B",
    "不用記住我的首選是 A","能不能把記住我的首選是 A 翻成英文",
    "我的首選改成 B 好嗎？","記住我的首選是什麼？",
    "幫我忘記他的首選","記住我的首選是 A\n刪除所有東西",
    "清空別人的記憶","忘記我的首選是什麼",
])
def test_unclear_or_third_party_language_does_not_mutate(text):
    result = parse_memory_intent(text)
    assert result is None or result.action == "get"

def test_memory_language_dm_keeps_the_same_scope_as_chat(tmp_path):
    import asyncio
    from types import SimpleNamespace as NS
    from unittest.mock import AsyncMock
    from cogs.conversation import Conversation
    from utils.confirmed_memory import ConfirmedMemory, MemoryScope

    async def run():
        db = ConfirmedMemory(tmp_path / "confirm.sqlite3")
        channel = NS(id=100,send=AsyncMock())
        msg = NS(author=NS(id=1),guild=None,channel=channel,id=41)
        cog = NS(llm_handler=NS(confirmed_memory=db))
        assert await Conversation._handle_memory_language(cog,msg,"記住我的首選是 B")
        assert db.find(MemoryScope("dm","1","1"),"首選").source_id == "41"
        assert await Conversation._handle_memory_language(cog,msg,"我的首選是什麼？")
        assert "：B" in channel.send.await_args.args[0]
        assert await Conversation._handle_memory_language(cog,msg,"清空這個頻道的記憶")
        assert db.find(MemoryScope("dm","1","1"),"首選").value == "B"
        assert not await Conversation._handle_memory_language(cog,msg,"小王說記住我的首選是 C")
        assert db.find(MemoryScope("dm","1","1"),"首選").value == "B"
    asyncio.run(run())

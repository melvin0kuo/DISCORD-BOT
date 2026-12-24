import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cogs.tts import TextToSpeech


def test_explicit_mention_does_not_intercept_conversation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bot = SimpleNamespace(user=SimpleNamespace(id=10))
    cog = TextToSpeech(bot)
    guild = SimpleNamespace(id=20)
    cog.settings_for(guild)["mention"] = True
    cog.enqueue = AsyncMock(return_value=None)
    message = SimpleNamespace(guild=guild, mentions=[bot.user], author=object(),
                              channel=object(), content="<@10> 播放音樂")

    async def check():
        assert not await cog.route_mention(message)
        cog.enqueue.assert_not_called()
        message.content = "<@10> 朗讀測試"
        assert not await cog.route_mention(message)
        message.content = "<@10> 朗讀 測試"
        assert await cog.route_mention(message)
        cog.enqueue.assert_awaited_once_with(guild, message.author, "測試", message.channel)

    asyncio.run(check())


def test_tts_cannot_take_over_music_connection(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cog = TextToSpeech(SimpleNamespace())
    channel = SimpleNamespace(id=30)
    member = SimpleNamespace(voice=SimpleNamespace(channel=channel))
    guild = SimpleNamespace(id=20, voice_client=SimpleNamespace(channel=channel))
    result = asyncio.run(cog.enqueue(guild, member, "測試", object()))
    assert "另一個語音連線" in result
    assert not cog.workers

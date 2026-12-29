import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from cogs.tts import TextToSpeech


def test_toggle_plays_greetings_on_connect_and_disconnect(tmp_path, monkeypatch):
    from cogs.tts import JOIN_GREETING, LEAVE_GREETING

    monkeypatch.chdir(tmp_path)
    cog = TextToSpeech(SimpleNamespace(get_cog=lambda name: None))
    guild = SimpleNamespace(id=20, voice_client=None)
    channel = SimpleNamespace(id=30)
    client = SimpleNamespace(disconnect=AsyncMock())
    member = SimpleNamespace(voice=SimpleNamespace(channel=channel))
    ctx = SimpleNamespace(guild=guild, author=member, channel=object(),
                          send=AsyncMock(), interaction=None)

    async def connect(**kwargs):
        guild.voice_client = client
        return client

    channel.connect = AsyncMock(side_effect=connect)

    async def check():
        greeted = asyncio.Event()

        async def greet(voice, server, text):
            greeted.set()

        cog.greet = AsyncMock(side_effect=greet)
        await cog.toggle.callback(cog, ctx, True)
        await asyncio.wait_for(greeted.wait(), 1)
        await cog.toggle.callback(cog, ctx, False)
        assert [call.args[2] for call in cog.greet.await_args_list] == [JOIN_GREETING, LEAVE_GREETING]
        client.disconnect.assert_awaited_once_with(force=True)

    asyncio.run(check())


def test_server_switch_stops_queue_and_persists_by_guild(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cog = TextToSpeech(SimpleNamespace())
    guild = SimpleNamespace(id=20, voice_client=None)
    other_guild = SimpleNamespace(id=21, voice_client=None)
    member = SimpleNamespace(voice=SimpleNamespace(channel=SimpleNamespace(id=30)))
    ctx = SimpleNamespace(guild=guild, send=AsyncMock(), interaction=None,
                          author=SimpleNamespace(voice=None))
    cog.settings_for(guild)["watch"] = [40]

    async def check():
        assert await cog.enqueue(guild, member, "測試", None) is None
        task = cog.workers[guild.id]
        await cog.toggle.callback(cog, ctx, False)
        assert task.cancelled()
        assert guild.id not in cog.queues and guild.id not in cog.workers
        assert "已關閉" in await cog.enqueue(guild, member, "測試", None)
        reloaded = TextToSpeech(SimpleNamespace())
        assert reloaded.settings_for(guild) == {"watch": [40], "enabled": False}
        assert "enabled" not in reloaded.settings_for(other_guild)
        await cog.toggle.callback(cog, ctx, True)
        assert await cog.enqueue(guild, member, "測試", None) is None
        await cog.cog_unload()

    asyncio.run(check())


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


def test_watched_message_is_reacted_to_before_synthesis(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    bot = SimpleNamespace(user=object(), get_prefix=AsyncMock(return_value="!"))
    cog = TextToSpeech(bot)
    voice = SimpleNamespace(id=30)
    guild = SimpleNamespace(id=20, voice_client=None)
    member = SimpleNamespace(bot=False, voice=SimpleNamespace(channel=voice))
    channel = SimpleNamespace(id=40)
    message = SimpleNamespace(guild=guild, author=member, channel=channel,
                              mentions=[], content="測試", add_reaction=AsyncMock())
    cog.settings_for(guild)["watch"] = [channel.id]
    synthesis_started = asyncio.Event()

    async def synthesize(text, output):
        synthesis_started.set()
        await asyncio.Future()

    cog.synthesize = synthesize

    async def check():
        await cog.on_message(message)
        try:
            await asyncio.wait_for(synthesis_started.wait(), 1)
            message.add_reaction.assert_awaited_once_with("✅")
        finally:
            await cog.cog_unload()

    asyncio.run(check())

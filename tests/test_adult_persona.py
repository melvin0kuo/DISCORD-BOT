import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock
import discord
import pytest

from cogs.adult_persona import AdultPersona, approved_channel, local_completion_url

@pytest.mark.parametrize("value,expected", [
    ("http://127.0.0.1:1234", "http://127.0.0.1:1234/v1/chat/completions"),
    ("http://localhost:1234", "http://localhost:1234/v1/chat/completions"),
    ("https://example.org", None), ("http://localhost@elsewhere:1234", None),
    ("http://127.0.0.1:1234/redirect", None),
])
def test_local_only(value, expected):
    assert local_completion_url(value) == expected

def channel(nsfw=True, cid=7, gid=8):
    ch=Mock(spec=discord.TextChannel)
    ch.id, ch.guild, ch.is_nsfw = cid, SimpleNamespace(id=gid), Mock(return_value=nsfw)
    ch.typing=Mock(return_value=MagicMock())
    return ch

def test_check_requires_matching_age_restricted_text_channel():
    assert approved_channel(channel(), 7, 8)
    assert not approved_channel(channel(False), 7, 8)
    assert not approved_channel(channel(gid=9), 7, 8)
    assert not approved_channel(channel(cid=9), 7, 8)
    assert not approved_channel(Mock(spec=discord.Thread), 7, 8)

@pytest.mark.parametrize("owner,guild,flags,generated", [
    (False, 8, [True], False), (True, None, [True], False),
    (True, 8, [False], False), (True, 8, [True, False], True),
    (True, 8, [True, True], True),
])
def test_command_respects_boundaries(owner,guild,flags,generated):
    bot=SimpleNamespace(is_owner=AsyncMock(return_value=owner),
                        fetch_channel=AsyncMock(side_effect=[channel(x) for x in flags]))
    cog=AdultPersona(bot)
    cog.generate=AsyncMock(return_value="SYNTHETIC_OUTPUT")
    i=SimpleNamespace(guild_id=guild,channel_id=7,user=object(),
                      response=SimpleNamespace(send_message=AsyncMock(),defer=AsyncMock()),
                      followup=SimpleNamespace(send=AsyncMock()))
    asyncio.run(cog.adult_roleplay.callback(cog,i,"SYNTHETIC_INPUT"))
    assert bool(cog.generate.await_count)==generated
    if i.followup.send.await_count:
        assert i.followup.send.await_args.kwargs["ephemeral"] is True
        assert (i.followup.send.await_args.args[0]=="SYNTHETIC_OUTPUT") == (flags==[True,True])
    else:
        assert i.response.send_message.await_args.kwargs["ephemeral"] is True

def test_discord_marks_command_nsfw_and_guild_only():
    cmd=AdultPersona.adult_roleplay
    assert cmd.nsfw and cmd.guild_only



def test_adult_mode_is_age_restricted_and_off_by_default():
    assert AdultPersona.adult_mode.nsfw and AdultPersona.adult_mode.guild_only
    assert AdultPersona(SimpleNamespace()).sessions == {}

@pytest.mark.parametrize("owner,role,age,expected",[(False,True,True,False),(True,False,True,False),
                                                     (True,True,False,False),(True,True,True,True)])
def test_toggle_checks_owner_channel_and_permissions(owner,role,age,expected):
    bot=SimpleNamespace(is_owner=AsyncMock(return_value=owner),fetch_channel=AsyncMock(return_value=channel(age)))
    cog=AdultPersona(bot)
    i=SimpleNamespace(guild_id=8,channel_id=7,user=SimpleNamespace(id=9),permissions=SimpleNamespace(manage_channels=role),
                      response=SimpleNamespace(send_message=AsyncMock(),defer=AsyncMock()),
                      followup=SimpleNamespace(send=AsyncMock()))
    async def run():
        await cog.adult_mode.callback(cog,i,'on')
        assert bool(cog.sessions)==expected
        await cog.adult_mode.callback(cog,i,'off')
        assert not cog.sessions
    asyncio.run(run())

@pytest.mark.parametrize("active,author,cid,mention,before,after,called,sent",[
    (False,9,7,True,True,True,False,False),(True,10,7,True,True,True,False,False),
    (True,9,6,True,True,True,False,False),(True,9,7,False,True,True,False,False),
    (True,9,7,True,False,True,False,False),(True,9,7,True,True,False,True,False),
    (True,9,7,True,True,True,True,True),
])
def test_public_route_gates_and_rechecks(active,author,cid,mention,before,after,called,sent):
    user=SimpleNamespace(id=10)
    response=channel()
    response.send=AsyncMock()
    bot=SimpleNamespace(user=user, is_owner=AsyncMock(return_value=author==9),
                        fetch_channel=AsyncMock(side_effect=[channel(before),response if after else channel(False)]))
    cog=AdultPersona(bot)
    if active: cog.sessions[(8,7,9)]=[]
    cog.generate=AsyncMock(return_value='SYNTHETIC')
    m=SimpleNamespace(author=SimpleNamespace(id=author),guild=SimpleNamespace(id=8),
                      channel=SimpleNamespace(id=cid),mentions=[user] if mention else [],
                      content='<@10> SYNTHETIC',type=discord.MessageType.default)
    asyncio.run(cog.route_mention(m))
    assert bool(cog.generate.await_count)==called
    assert bool(response.send.await_count)==sent

def test_switch_off_during_generation_drops_result():
    user=SimpleNamespace(id=10)
    ch=channel()
    ch.send=AsyncMock()
    bot=SimpleNamespace(user=user,is_owner=AsyncMock(return_value=True),fetch_channel=AsyncMock(return_value=ch))
    cog=AdultPersona(bot)
    cog.sessions[(8,7,9)]=[]
    async def generate(*_):
        cog.sessions.clear()
        return 'SYNTHETIC'
    cog.generate=generate
    m=SimpleNamespace(author=SimpleNamespace(id=9),guild=SimpleNamespace(id=8),channel=SimpleNamespace(id=7),
                      mentions=[user],content='<@10> SYNTHETIC',type=discord.MessageType.default)
    assert asyncio.run(cog.route_mention(m))
    ch.send.assert_not_awaited()



def test_public_route_shows_typing_and_reports_model_failure():
    user=SimpleNamespace(id=10)
    ch=channel()
    ch.typing=Mock(return_value=MagicMock())
    ch.send=AsyncMock()
    bot=SimpleNamespace(user=user,is_owner=AsyncMock(return_value=True),fetch_channel=AsyncMock(return_value=ch))
    cog=AdultPersona(bot)
    cog.sessions[(8,7,9)]=[]
    async def fail(*_):
        ch.typing.return_value.__aenter__.assert_awaited_once()
        raise ValueError('synthetic model failure')
    cog.generate=fail
    m=SimpleNamespace(author=SimpleNamespace(id=9),guild=SimpleNamespace(id=8),channel=SimpleNamespace(id=7),
                      mentions=[user],content='<@10> SYNTHETIC',type=discord.MessageType.default)
    assert asyncio.run(cog.route_mention(m))
    ch.send.assert_awaited_once()
    assert '本機模型' in ch.send.await_args.args[0]


@pytest.mark.parametrize("question",["你叫什麼名字？","你是誰","自我介紹一下"])
def test_identity_questions_do_not_invent_new_persona(monkeypatch, question):
    from cogs import adult_persona
    monkeypatch.setattr(adult_persona.config,'LMSTUDIO_API_URL','https://invalid.example')
    text=asyncio.run(AdultPersona(None).generate(question))
    assert '我是祀' in text and '墨漪' not in text

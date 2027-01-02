import asyncio
from types import SimpleNamespace
import pytest
from utils.persona_profiles import ProfileStore, PersonaError

class Asset:
    async def read(self):
        return b'\xff\xd8\xfforiginal'

class User:
    name='呱呱'
    avatar=Asset()
    def __init__(self, fail=False): self.fail, self.calls = fail, []
    async def edit(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail: raise RuntimeError('synthetic API failure')
        self.name=kwargs['username']
        self.avatar=Asset() if kwargs['avatar'] is not None else None
        return self

def fixture(tmp_path):
    (tmp_path/'si.txt').write_text('祀的獨立人設',encoding='utf-8')
    (tmp_path/'si.jpg').write_bytes(b'\xff\xd8\xffsynthetic')
    return ProfileStore(tmp_path)

def test_roundtrip_is_durable(tmp_path):
    s=fixture(tmp_path); user=User()
    assert s.prompt('duck')=='duck'
    async def run():
        await s.switch(user,'si',0)
        assert s.state()['active']=='si'
        assert s.prompt('duck')=='祀的獨立人設'
        await ProfileStore(tmp_path).switch(user,'duck',1)
    asyncio.run(run())
    assert [c['username'] for c in user.calls] == ['祀・緣緣莊','呱呱']
    assert user.calls[-1]['avatar']==b'\xff\xd8\xfforiginal'
    assert s.state()['active']=='duck'
    assert s.prompt('duck')=='duck'

def test_failure_stale_and_unknown_target_do_not_switch(tmp_path):
    s=fixture(tmp_path); user=User(fail=True)
    async def run():
        for target, revision in [('si',9),('unsupported',0)]:
            with pytest.raises(PersonaError): await s.switch(user,target,revision)
        assert not user.calls
        with pytest.raises(PersonaError): await s.switch(user,'si',0)
        assert s.state()['active']=='duck'
        assert s.state()['pending']=='si'
        assert s.prompt('duck')=='duck'
        assert len(user.calls)==1
        with pytest.raises(PersonaError): await s.switch(user,'si',0)
        assert len(user.calls)==1
    asyncio.run(run())

def test_default_avatar_restores_none(tmp_path):
    s=fixture(tmp_path); user=User(); user.avatar=None
    async def run():
        await s.switch(user,'si',0)
        await s.switch(user,'duck',1)
    asyncio.run(run())
    assert user.calls[-1]['avatar'] is None

def test_missing_assets_never_edits_profile(tmp_path):
    s=ProfileStore(tmp_path); user=User()
    async def run():
        with pytest.raises(PersonaError): await s.switch(user,'si',0)
    asyncio.run(run())
    assert not user.calls and s.state()['active']=='duck'



def test_discord_owner_scope_and_preview_never_mutates(tmp_path, monkeypatch):
    from unittest.mock import AsyncMock
    import discord
    import cogs.persona_profiles as module
    s=fixture(tmp_path)
    monkeypatch.setattr(module,'profiles',s)
    async def run():
        user=User()
        bot=SimpleNamespace(user=user,is_owner=AsyncMock(return_value=False))
        cog=module.PersonaCog(bot)
        reply=AsyncMock()
        ix=SimpleNamespace(user=SimpleNamespace(id=42),response=SimpleNamespace(send_message=reply))
        choice=discord.app_commands.Choice(name='祀',value='si')
        await cog.persona.callback(cog, ix, choice)
        assert '只有' in reply.await_args.args[0]
        assert not user.calls
        bot.is_owner.return_value=True
        await cog.persona.callback(cog, ix, choice)
        view=reply.await_args.kwargs['view']
        assert reply.await_args.kwargs['ephemeral']
        assert not user.calls and s.state()['active']=='duck'
        ix.user.id=91
        assert not await view.interaction_check(ix)
        assert not user.calls
        ix.user.id=42
        assert await view.interaction_check(ix)
        ix.response.defer=AsyncMock()
        ix.followup=SimpleNamespace(send=AsyncMock())
        await view.confirm.callback(ix)
        assert s.state()['active']=='si'
        assert len(user.calls)==1
        assert '已切換' in ix.followup.send.await_args.args[0]
    asyncio.run(run())

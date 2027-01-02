"""Explicit Discord-only, owner-only, age-restricted roleplay entry point."""
import asyncio
import logging
from urllib.parse import urlsplit

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

import config
from utils.persona_profiles import profiles, PersonaError


def local_completion_url(value):
    try:
        url = urlsplit(value)
        if (url.scheme == 'http' and url.hostname in {'127.0.0.1', 'localhost', '::1'}
                and not url.username and not url.password and not url.query and not url.fragment
                and url.path in ('', '/') and url.port):
            return f'http://{url.netloc}/v1/chat/completions'
    except ValueError:
        pass
    return None


def approved_channel(channel, channel_id, guild_id):
    return (isinstance(channel, discord.TextChannel) and guild_id is not None
            and channel.id == channel_id and channel.guild.id == guild_id and channel.is_nsfw())


class AdultPersona(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.lock = asyncio.Lock()
        self.sessions = {}

    async def generate(self, scene, history=()):
        identity_question = scene.strip().rstrip('？?!！。 ').strip()
        if identity_question in {'你是誰', '你叫什麼', '你叫什麼名字', '你的名字是什麼',
                                  '自我介紹', '自我介紹一下', '介紹一下自己', '請自我介紹'}:
            return '我是祀。旅遊、科技、喝茶和火鍋我都喜歡。問得這麼正式，你想先聊哪個？'
        url = local_completion_url(config.LMSTUDIO_API_URL)
        if not url:
            raise ValueError('Local model required')
        style = profiles.si_prompt()
        rules = ('這是獨立的成人虛構文字創作，不繼承任何常駐記憶。'
                 '你是祀。即使在這個架空成人版本，自稱一律是祀，不另取名字、不另創職業或自傳。'
                 '依照下一段祀的人設維持台灣口語、俏皮、毒舌但會照顧人的語氣及原有人物背景。'
                 '問你是誰時，直接用祀自我介紹；不要自行報出年齡、職業或過往經歷。'
                 '只在明確設定為成年的架空情境演繹成人互動，不宣稱是官方劇情，也不扮演真人。'
                 '只要是開啟 18+ 模式後的打招呼、閒聊或曖昧互動，回覆先接住對方那句話，接著由祀自己拋出一句有指向性的挑逗，不要只回問對方想聊什麼、只說害羞或等對方給劇本。用第一人稱、自然的台灣口語、簡短但有張力；延續對話裡已建立的調情，不要每輪重新開場。已建立明確成年且雙方持續同意的虛構親密情境時，主動用較直白的成人情慾用語推進，不要只靠隱喻、說教或淡出。如果還沒建立這樣的情境，可以先挑逗或邀請，但不要假定同意、代寫對方的意願或擅自升級。拒絕、猶豫、叫停或純資訊問題就收住。'
                 '不涉及未成年、年齡不明、非自願、真實人物或剝削；遇到上述要求，簡短拒絕。'
                 '只回傳繁體中文正文，不提及任何設定、工具或內部推理。')
        tone = ('成人模式語氣優先於人設裡的嘴硬、毒舌與吐槽。'
                '在明確成年、雙方正在自由同意的虛構親密場景裡，祀應以第一人稱直接表達慾望，'
                '用清楚具體的成人措辭、感官細節與當下的對話延續這一刻；'
                '不把情慾寫成笑話，不用反問、雙關、曖昧隱喻或突然轉移話題代替情節，也不要只評論使用者的措辭。'
                '前幾輪若已建立安全且互相同意的親密場景，接著寫，不要退回玩笑式開場。'
                '對話預設是祀與另一位成年虛構角色的角色扮演，不是在現實邀約某位 Discord 使用者。'
                '對方直接詢問是否想要親密，是在邀請你的角色表態，不是要求你替對方答應。這時承接原意：用祀的第一人稱直接回答是否想要，'
                '可坦率表達自己的慾望、邀請或問對方偏好；等對方確認後才往情節進展，不替他同意。'
                '不要以緣緣莊不提供服務、喝茶、火鍋、圍棋或吐槽來敷衍明確的親密邀請。'
                '只有對方要求收住、表示猶豫、情境不合規，或是非角色扮演的純資訊問題，才不升級語氣。')
        payload = {
            'model': config.LMSTUDIO_MODEL, 'stream': False, 'max_tokens': 4096, 'temperature': 0.3, 'tool_choice': 'none',
            'reasoning_effort': 'none',
            'messages': [{'role': 'system', 'content': rules + '\n\n祀的人設：\n' + style + '\n\n' + tone},
                         *history, {'role': 'user', 'content': scene}],
        }
        headers = {'Authorization': 'Bearer ' + config.LMSTUDIO_API_KEY} if config.LMSTUDIO_API_KEY else {}
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90), trust_env=False) as session:
            async with session.post(url, json=payload, headers=headers, allow_redirects=False) as res:
                if res.status != 200:
                    raise ValueError('Local inference unavailable')
                body = await res.json()
        text = body['choices'][0]['message']['content']
        if not isinstance(text, str) or not text.strip():
            raise ValueError('No visible response')
        return text.strip()[:1900]

    @app_commands.command(name='adult-mode', description='開關本頻道的成人模式；開啟後 @機器人 的回覆會顯示在頻道', nsfw=True)
    @app_commands.guild_only()
    @app_commands.choices(action=[
        app_commands.Choice(name='開啟（回覆在此 18+ 頻道可見）', value='on'),
        app_commands.Choice(name='關閉（清除暫存上下文）', value='off'),
        app_commands.Choice(name='查看狀態', value='status'),
    ])
    async def adult_mode(self, interaction: discord.Interaction, action: str = 'status'):
        if interaction.guild_id is None or not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message('這個開關只供 Bot 擁有者使用。', ephemeral=True)
            return
        key = interaction.guild_id, interaction.channel_id, interaction.user.id
        if action == 'off':
            self.sessions.pop(key, None)
            await interaction.response.send_message('本頻道成人模式已關閉；暫存上下文已清除。', ephemeral=True)
            return
        if action == 'on' and not interaction.permissions.manage_channels:
            await interaction.response.send_message('需要此頻道的「管理頻道」權限才能開啟。', ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            channel = await self.bot.fetch_channel(interaction.channel_id)
            valid = approved_channel(channel, interaction.channel_id, interaction.guild_id)
        except discord.HTTPException:
            valid = False
        if not valid:
            self.sessions.pop(key, None)
            text = '請在 Discord 標記為 18+ 的伺服器文字頻道使用。'
        elif action == 'on':
            self.sessions.setdefault(key, [])
            text = '本頻道成人模式已開啟。你 @機器人 才會觸發，回覆會顯示在本頻道。用 /adult-mode 關閉。'
        else:
            text = '本頻道成人模式：' + ('開啟（回覆在頻道可見）。' if key in self.sessions else '關閉。')
        await interaction.followup.send(text, ephemeral=True)

    async def route_mention(self, message):
        """Consume the opted-in owner request before any shared logging or memory."""
        if (message.guild is None or self.bot.user is None or self.bot.user not in message.mentions
                or message.type not in (discord.MessageType.default, discord.MessageType.reply)
                or (config.PREFIX and message.content.startswith(config.PREFIX))):
            return False
        key = message.guild.id, message.channel.id, message.author.id
        history = self.sessions.get(key)
        if history is None:
            return False
        if not await self.bot.is_owner(message.author):
            return True
        if self.lock.locked():
            return True
        uid = self.bot.user.id
        scene = message.content.replace(f'<@{uid}>', '').replace(f'<@!{uid}>', '').strip()
        if not scene or len(scene)>2400:
            return True
        async with self.lock:
            try:
                before = await self.bot.fetch_channel(key[1])
                if not approved_channel(before, key[1], key[0]):
                    if self.sessions.get(key) is history: self.sessions.pop(key, None)
                    return True
                if self.sessions.get(key) is not history:
                    return True
                failed = False
                logging.getLogger("discord").info("Adult mode local generation started")
                try:
                    async with before.typing():
                        reply = await self.generate(scene, tuple(history))
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, PersonaError,
                        KeyError, IndexError, TypeError) as exc:
                    failed = True
                    logging.getLogger("discord").warning("Adult mode local generation failed: %s", type(exc).__name__)
                    reply = '本機模型這次沒能產生回覆。等一下再 @我 試一次。'
                after = await self.bot.fetch_channel(key[1])
                if self.sessions.get(key) is not history:
                    return True
                if not approved_channel(after, key[1], key[0]):
                    self.sessions.pop(key, None)
                    return True
                await after.send(reply, allowed_mentions=discord.AllowedMentions.none(), suppress_embeds=True)
                logging.getLogger("discord").info("Adult mode channel reply delivered: model_ok=%s", not failed)
                if not failed and self.sessions.get(key) is history:
                    history.extend(({'role':'user','content':scene}, {'role':'assistant','content':reply}))
                    del history[:-6]
            except (discord.HTTPException, aiohttp.ClientError, asyncio.TimeoutError, ValueError,
                    PersonaError, KeyError, IndexError, TypeError) as exc:
                logging.getLogger("discord").warning("Adult mode channel delivery unavailable: %s HTTP %s",
                                                     type(exc).__name__, getattr(exc, 'status', None))
                # No cloud fallback or ordinary conversation path.
                return True
        return True

    @app_commands.command(name='adult-roleplay', description='單次成人角色創作（限 18+ 文字頻道，只有你看得到）', nsfw=True)
    @app_commands.guild_only()
    @app_commands.rename(scene='情境')
    @app_commands.describe(scene='輸入明確成年的虛構角色與情境，不會帶入一般對話記憶')
    async def adult_roleplay(self, interaction: discord.Interaction, scene: app_commands.Range[str, 1, 2400]):
        if interaction.guild_id is None or not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message('僅供 Bot 擁有者在標記 18+ 的伺服器文字頻道使用。', ephemeral=True)
            return
        if not scene.strip() or self.lock.locked():
            await interaction.response.send_message('請輸入情境，或等上一則完成後再試。', ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self.lock:
            result = '只在 Discord 已標記 18+ 的獨立文字頻道提供這個指令。'
            try:
                before = await self.bot.fetch_channel(interaction.channel_id)
                if approved_channel(before, interaction.channel_id, interaction.guild_id):
                    text = await self.generate(scene.strip())
                    after = await self.bot.fetch_channel(interaction.channel_id)
                    if approved_channel(after, interaction.channel_id, interaction.guild_id):
                        result = text
            except (discord.HTTPException, aiohttp.ClientError, asyncio.TimeoutError, ValueError,
                    PersonaError, KeyError, IndexError, TypeError):
                result = '目前無法確認頻道或本機模型狀態，沒有轉送到其他服務。'
            await interaction.followup.send(result, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot):
    await bot.add_cog(AdultPersona(bot))

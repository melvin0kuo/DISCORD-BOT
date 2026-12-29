"""Read Discord text in voice without taking over the music player's connection."""
import asyncio
import json
import logging
import os
from pathlib import Path
import re
import tempfile

import aiohttp
import discord
from discord.ext import commands

logger = logging.getLogger(__name__)
JOIN_GREETING = "大家好，我來朗讀了。"
LEAVE_GREETING = "我先離開囉，下次見。"


class TextToSpeech(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.settings_file = Path("data/tts_guilds.json")
        self.settings = (json.loads(self.settings_file.read_text(encoding="utf-8"))
                         if self.settings_file.exists() else {})
        self.queues = {}
        self.workers = {}
        self.clients = {}
        self.toggle_locks = {}
        self.departing = set()

    def settings_for(self, guild):
        return self.settings.setdefault(str(guild.id), {})

    def save(self):
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.settings_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.settings, indent=2), encoding="utf-8")
        temporary.replace(self.settings_file)

    async def synthesize(self, text, output):
        language = ("ja" if re.search(r"[ぁ-ヿ]", text) else
                    "zh" if re.search(r"[一-鿿]", text) else "en")
        reference = os.getenv("TTS_REF_AUDIO", "")
        transcript = os.getenv("TTS_PROMPT_TEXT", "")
        if reference and transcript:
            payload = {
                "text": text, "text_lang": language, "ref_audio_path": reference,
                "prompt_text": transcript, "prompt_lang": os.getenv("TTS_PROMPT_LANG", "ja"),
                "media_type": "wav", "streaming_mode": False,
            }
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=35)) as session:
                    async with session.post("http://127.0.0.1:9880/tts", json=payload,
                                            allow_redirects=False) as response:
                        response.raise_for_status()
                        with output.open("wb") as file:
                            async for chunk in response.content.iter_chunked(65536):
                                if file.tell() + len(chunk) > 20_000_000:
                                    raise ValueError("TTS audio exceeds limit")
                                file.write(chunk)
                        with output.open("rb") as file:
                            if file.read(4) != b"RIFF":
                                raise ValueError("TTS did not return a WAV file")
                return
            except (aiohttp.ClientError, TimeoutError, ValueError):
                logger.warning("GPT-SoVITS 合成失敗，切換至備援語音")
        import edge_tts

        voice = {"zh": "zh-TW-HsiaoChenNeural", "ja": "ja-JP-NanamiNeural",
                 "en": "en-US-JennyNeural"}[language]
        await asyncio.wait_for(edge_tts.Communicate(text, voice).save(str(output)), 25)

    async def enqueue(self, guild, member, text, origin, *, watched_message=None):
        settings = self.settings_for(guild)
        if not settings.get("enabled", True):
            return "此伺服器的朗讀功能已關閉。"
        if (settings.get("scope", "everyone") == "allowlist"
                and member.id not in settings.get("allowed", [])
                and not member.guild_permissions.manage_guild
                and not await self.bot.is_owner(member)):
            return "你不在這台伺服器的朗讀白名單。"
        # A server switch may change while the owner check awaits Discord.
        if not settings.get("enabled", True):
            return "此伺服器的朗讀功能已關閉。"
        if guild.id in self.departing:
            return "Bot 正在離開語音頻道，請稍後再試。"
        source = getattr(member.voice, "channel", None)
        if source is None or source.id != settings.get("voice", source.id):
            return "請先加入指定的語音頻道。"
        client = guild.voice_client
        if client and (not isinstance(client, discord.VoiceClient) or client.channel != source):
            return "Bot 正在使用另一個語音連線。請先讓該服務離開。"
        if text is not None:
            text = re.sub(r"https?://\S+|<[@#:][^>]*>", "", text).strip()
            if not text or len(text) > settings.get("max_chars", 120):
                return f"請輸入 1 到 {settings.get('max_chars', 120)} 字的朗讀內容。"
            if settings.get("read_name", False):
                text = f"{member.display_name}說，{text}"
        queue = self.queues.setdefault(guild.id, asyncio.Queue(maxsize=8))
        if queue.full():
            return "朗讀佇列已滿，請稍後再試。"
        queue.put_nowait((member, source, text, origin, watched_message))
        if guild.id not in self.workers:
            self.workers[guild.id] = asyncio.create_task(self.worker(guild, queue))
        return None

    @staticmethod
    async def wait_for_voice_audio(client, guild):
        voice = guild.me.voice if guild.me else None
        if voice and (voice.mute or voice.self_mute or voice.suppress):
            raise discord.ClientException("Bot 在語音頻道被靜音或禁止發言。")
        if not client.channel.permissions_for(guild.me).speak:
            raise discord.ClientException("Bot 在目前頻道沒有發言權限。")
        state = client._connection
        deadline = asyncio.get_running_loop().time() + 8
        while state.dave_protocol_version and not state.can_encrypt:
            if asyncio.get_running_loop().time() >= deadline:
                raise discord.ClientException("Discord 語音加密尚未就緒，請重新連線。")
            await asyncio.sleep(0.1)

    async def play_audio(self, client, guild, output):
        await self.wait_for_voice_audio(client, guild)
        loop = asyncio.get_running_loop()
        completed = loop.create_future()

        def resolve(error):
            if not completed.done():
                if error:
                    completed.set_exception(error)
                else:
                    completed.set_result(None)

        executable = os.getenv("TTS_FFMPEG")
        if not executable:
            from imageio_ffmpeg import get_ffmpeg_exe
            executable = get_ffmpeg_exe()
        audio = discord.FFmpegPCMAudio(str(output), executable=executable)
        starting_sequence = client.sequence
        try:
            client.play(audio, after=lambda error: loop.call_soon_threadsafe(resolve, error))
        except Exception:
            audio.cleanup()
            raise
        try:
            await asyncio.wait_for(completed, 90)
            logger.info("朗讀完成 guild=%s channel=%s packets=%s dave=%s ready=%s",
                        guild.id, client.channel.id, (client.sequence - starting_sequence) % 65536,
                        client._connection.dave_protocol_version, client._connection.can_encrypt)
        finally:
            client.stop()

    async def greet(self, client, guild, text):
        async def speak():
            with tempfile.TemporaryDirectory(prefix="discord-tts-greeting-") as directory:
                output = Path(directory) / "greeting.audio"
                await self.synthesize(text, output)
                await self.play_audio(client, guild, output)

        try:
            await asyncio.wait_for(speak(), 12)
        except Exception:
            logger.warning("無法播放語音問候 guild=%s", guild.id, exc_info=True)

    async def worker(self, guild, queue):
        client = None
        say_goodbye = False
        try:
            while True:
                try:
                    member, channel, text, origin, watched_message = await asyncio.wait_for(queue.get(), 300)
                except TimeoutError:
                    say_goodbye = True
                    break
                try:
                    if getattr(member.voice, "channel", None) != channel:
                        continue
                    if watched_message is not None:
                        try:
                            await asyncio.wait_for(watched_message.add_reaction("✅"), 3)
                        except (discord.HTTPException, TimeoutError):
                            logger.debug("無法對監聽訊息加上朗讀確認，繼續朗讀")
                    with tempfile.TemporaryDirectory(prefix="discord-tts-") as directory:
                        output = Path(directory) / "speech.audio"
                        if text is not None:
                            await self.synthesize(text, output)
                        if getattr(member.voice, "channel", None) != channel:
                            continue
                        current = guild.voice_client
                        if current is not None and (current is not client or current.channel != channel):
                            await origin.send("語音頻道正在使用，已略過這段朗讀。")
                            continue
                        if current is None:
                            music = self.bot.get_cog("EnhancedMusic")
                            if music is None:
                                client = await channel.connect(timeout=15, self_deaf=True)
                            else:
                                lock = music._voice_locks.setdefault(guild.id, asyncio.Lock())
                                async with lock:
                                    if guild.voice_client is not None:
                                        continue
                                    client = await channel.connect(timeout=15, self_deaf=True)
                            self.clients[guild.id] = client
                            await self.greet(client, guild, JOIN_GREETING)
                        if text is not None:
                            await self.play_audio(client, guild, output)
                except discord.ClientException as error:
                    logger.warning("語音朗讀未完成 guild=%s: %s", guild.id, error)
                    if client and guild.voice_client is client:
                        await client.disconnect(force=True)
                        client = None
                    try:
                        await origin.send(f"朗讀失敗：{error}")
                    except discord.HTTPException:
                        logger.warning("無法傳送朗讀失敗通知")
                except Exception:
                    logger.exception("朗讀失敗")
                    try:
                        await origin.send("朗讀失敗，請確認 Bot 的語音權限或稍後再試。")
                    except discord.HTTPException:
                        logger.warning("無法傳送朗讀失敗通知")
        except asyncio.CancelledError as error:
            say_goodbye = error.args == ("tts-goodbye",)
            raise
        finally:
            self.departing.add(guild.id)
            try:
                if client and guild.voice_client is client:
                    try:
                        if say_goodbye:
                            await self.greet(client, guild, LEAVE_GREETING)
                    finally:
                        await client.disconnect(force=True)
            finally:
                self.departing.discard(guild.id)
                self.clients.pop(guild.id, None)
                self.queues.pop(guild.id, None)
                self.workers.pop(guild.id, None)

    async def cog_unload(self):
        tasks = list(self.workers.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    @commands.Cog.listener()
    async def on_message(self, message):
        if not message.guild or message.author.bot:
            return
        settings = self.settings_for(message.guild)
        if not settings.get("enabled", True) or message.channel.id not in settings.get("watch", []):
            return
        prefixes = await self.bot.get_prefix(message)
        if isinstance(prefixes, str):
            prefixes = (prefixes,)
        if self.bot.user in message.mentions or message.content.startswith(tuple(prefixes)):
            return
        await self.enqueue(message.guild, message.author, message.content, message.channel,
                           watched_message=message)

    async def route_mention(self, message):
        if (not message.guild or self.bot.user not in message.mentions
                or not self.settings_for(message.guild).get("mention", False)):
            return False
        match = re.fullmatch(rf"<@!?{self.bot.user.id}>\s+(?:朗讀|朗读|say)\s+(.+)",
                             message.content.strip(), re.S)
        if not match:
            return False
        error = await self.enqueue(message.guild, message.author, match[1], message.channel)
        if error:
            await message.channel.send(error)
        return True

    @commands.hybrid_command(name="say", description="在語音頻道朗讀文字")
    @commands.guild_only()
    async def say(self, ctx, *, text: str):
        error = await self.enqueue(ctx.guild, ctx.author, text, ctx.channel)
        await ctx.send(error or "已加入朗讀佇列。", ephemeral=True)

    @commands.hybrid_group(name="tts", description="管理朗讀及控制朗讀播放", fallback="show")
    @commands.guild_only()
    async def tts(self, ctx):
        settings = self.settings_for(ctx.guild)
        watched = ", ".join(f"<#{channel}>" for channel in settings.get("watch", [])) or "未設定"
        status = "開啟" if settings.get("enabled", True) else "關閉"
        await ctx.send(f"伺服器朗讀 {status}\n朗讀監聽 {watched}\n單則上限 {settings.get('max_chars', 120)} 字",
                       allowed_mentions=discord.AllowedMentions.none(), ephemeral=True)

    @tts.command(name="toggle", description="開啟或關閉本伺服器所有朗讀")
    @discord.app_commands.describe(enabled="True 開啟，False 關閉並停止目前朗讀")
    @commands.guild_only()
    @commands.has_guild_permissions(manage_guild=True)
    async def toggle(self, ctx, enabled: bool):
        if ctx.interaction is not None:
            await ctx.defer(ephemeral=True)
        guild_id = ctx.guild.id
        join_error = None
        async with self.toggle_locks.setdefault(guild_id, asyncio.Lock()):
            settings = self.settings_for(ctx.guild)
            previous = settings.get("enabled")
            settings["enabled"] = enabled
            try:
                self.save()
            except OSError:
                if previous is None:
                    settings.pop("enabled", None)
                else:
                    settings["enabled"] = previous
                logger.exception("無法儲存伺服器朗讀開關")
                await ctx.send("無法儲存朗讀開關，請稍後再試。", ephemeral=True)
                return
            if not enabled:
                task = self.workers.get(guild_id)
                if task is not None:
                    if not task.cancelling():
                        task.cancel("tts-goodbye")
                    await asyncio.gather(task, return_exceptions=True)
                # A task cancelled before it starts never enters its cleanup.
                self.workers.pop(guild_id, None)
                self.queues.pop(guild_id, None)
            elif guild_id not in self.workers and getattr(getattr(ctx.author, "voice", None), "channel", None):
                join_error = await self.enqueue(ctx.guild, ctx.author, None, ctx.channel)
        reply = ("✅ 已開啟本伺服器的朗讀。" if enabled else
                 "⏹️ 已關閉本伺服器的朗讀並清空佇列。")
        await ctx.send(f"{reply}\n{join_error}" if join_error else reply, ephemeral=True)

    @tts.command(name="configure", description="更改本伺服器朗讀設定")
    @commands.has_guild_permissions(manage_guild=True)
    async def configure(self, ctx, watch: bool | None = None, max_chars: int | None = None,
                        read_name: bool | None = None, restricted: bool | None = None,
                        member: discord.Member | None = None, allow: bool = True,
                        voice: discord.VoiceChannel | None = None, follow: bool = False,
                        mention: bool | None = None):
        if max_chars is not None and not 10 <= max_chars <= 1000:
            await ctx.send("字數上限必須介於 10 到 1000。", ephemeral=True)
            return
        settings = self.settings_for(ctx.guild)
        if watch is not None:
            channels = set(settings.get("watch", []))
            (channels.add if watch else channels.discard)(ctx.channel.id)
            settings["watch"] = sorted(channels)
        if max_chars is not None:
            settings["max_chars"] = max_chars
        if read_name is not None:
            settings["read_name"] = read_name
        if mention is not None:
            settings["mention"] = mention
        if restricted is not None:
            settings["scope"] = "allowlist" if restricted else "everyone"
        if member is not None:
            allowed = set(settings.get("allowed", []))
            (allowed.add if allow else allowed.discard)(member.id)
            settings["allowed"] = sorted(allowed)
        if follow:
            settings.pop("voice", None)
        elif voice is not None:
            settings["voice"] = voice.id
        self.save()
        await ctx.send("朗讀設定已更新。", ephemeral=True)

    @tts.command(name="skip", description="跳過目前正在朗讀的句子")
    async def skip(self, ctx):
        client = ctx.guild.voice_client
        if client and self.clients.get(ctx.guild.id) is client and getattr(ctx.author.voice, "channel", None) == client.channel:
            client.stop()
            await ctx.send("已跳過。", ephemeral=True)
        else:
            await ctx.send("目前沒有同頻道的朗讀。", ephemeral=True)

    @tts.command(name="leave", description="停止朗讀並離開語音頻道")
    async def leave(self, ctx):
        client = ctx.guild.voice_client
        task = self.workers.get(ctx.guild.id)
        if task and client and self.clients.get(ctx.guild.id) is client and getattr(ctx.author.voice, "channel", None) == client.channel:
            if ctx.interaction is not None:
                await ctx.defer(ephemeral=True)
            if not task.cancelling():
                task.cancel("tts-goodbye")
            await asyncio.gather(task, return_exceptions=True)
            await ctx.send("已停止朗讀並離開。", ephemeral=True)
        else:
            await ctx.send("目前沒有同頻道的朗讀。", ephemeral=True)


async def setup(bot):
    await bot.add_cog(TextToSpeech(bot))

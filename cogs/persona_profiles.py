"""Owner-only confirmation for switching the bot's global persona."""
import io

import discord
from discord import app_commands
from discord.ext import commands

from utils.persona_profiles import NAMES, SI_NAME, PersonaError, profiles


class ConfirmPersona(discord.ui.View):
    def __init__(self, bot, target, requester, revision):
        super().__init__(timeout=90)
        self.bot, self.target = bot, target
        self.requester, self.revision = requester, revision

    async def interaction_check(self, interaction: discord.Interaction):
        if interaction.user.id != self.requester or not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message('只有提出預覽的機器人擁有者可以確認。', ephemeral=True)
            return False
        return True

    @discord.ui.button(label='確認全域切換', style=discord.ButtonStyle.primary)
    async def confirm(self, interaction: discord.Interaction, _: discord.ui.Button):
        self.stop()
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            result = await profiles.switch(self.bot.user, self.target, self.revision)
        except PersonaError as exc:
            await interaction.followup.send(str(exc), ephemeral=True)
            return
        await interaction.followup.send(
            f'已切換為「{NAMES[self.target]}」，全域名稱與頭貼已更新。' if result else '已經是這個人設。',
            ephemeral=True,
        )


class PersonaCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='persona', description='查看或切換 DCBot 的人設、名稱與頭貼（限擁有者）')
    @app_commands.describe(character='不選會顯示目前人設；選擇後先預覽再確認')
    @app_commands.choices(character=[
        app_commands.Choice(name='呱呱', value='duck'),
        app_commands.Choice(name='祀', value='si'),
    ])
    async def persona(self, interaction: discord.Interaction, character: app_commands.Choice[str] | None = None):
        if not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message('只有機器人擁有者能切換全域人設。', ephemeral=True)
            return
        try:
            state = profiles.state()
            active = NAMES[state['active']]
            pending = state.get('pending')
            if character is None:
                note = '（上次外觀未確認，可重新選擇套用或復原。）' if pending else ''
                await interaction.response.send_message(f'目前人設：{active}。{note}', ephemeral=True)
                return
            target = character.value
            if target not in NAMES:
                raise PersonaError('未知人設。')
            if target == state['active'] and not pending:
                await interaction.response.send_message(f'目前已經是「{active}」。', ephemeral=True)
                return
            view = ConfirmPersona(self.bot, target, interaction.user.id, state['revision'])
            if target == 'si':
                profiles.si_prompt()
                file = discord.File(io.BytesIO(profiles.si_avatar()), filename='si-preview.jpg')
                embed = discord.Embed(title=f'{active} → {SI_NAME}', description='會改這個 Bot 的全域名稱與頭貼，影響所有伺服器。不改各伺服器暱稱。按確認才會套用。')
                embed.set_thumbnail(url='attachment://si-preview.jpg')
                await interaction.response.send_message(embed=embed, file=file, view=view, ephemeral=True)
            else:
                restored = (state.get('original') or {}).get('username', '原始名稱')
                await interaction.response.send_message(
                    f'切回呱呱會恢復原本的全域名稱「{restored}」和頭貼。按確認才會套用。',
                    view=view, ephemeral=True,
                )
        except PersonaError as exc:
            await interaction.response.send_message(str(exc), ephemeral=True)


async def setup(bot):
    await bot.add_cog(PersonaCog(bot))

"""ObungBot interactive server settings panel."""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from utils import settings_manager as db


FEATURES = {
    "welcome": ("参加メッセージ", "メンバー参加時の歓迎メッセージ"),
    "logs": ("ログ機能", "サーバーのログ機能"),
    "points": ("ポイント機能", "ポイントの獲得・確認"),
    "levels": ("レベル機能", "経験値とレベルアップ"),
}

COMMANDS = {
    "point_show": "/point show",
    "leaderboard": "/leaderboard",
}


def make_embed(guild: discord.Guild, category: str) -> discord.Embed:
    embed = discord.Embed(
        title="ObungBot｜サーバー設定",
        description=f"**{guild.name}**\n設定カテゴリーを選択してください。",
        color=discord.Color.blurple(),
    )

    if category == "features":
        lines = []

        for key, (name, desc) in FEATURES.items():
            state = "🟢 ON" if db.get_feature(guild.id, key) else "⚪ OFF"
            lines.append(f"**{name}** — {state}\n{desc}")

        embed.add_field(
            name="機能のON/OFF",
            value="\n\n".join(lines),
            inline=False,
        )

    elif category == "commands":
        lines = []

        for key, name in COMMANDS.items():
            cfg = db.get_command_setting(guild.id, key)
            state = "ON" if cfg["enabled"] else "OFF"
            audience = "全員" if cfg["everyone"] else "管理者・許可ロール"

            lines.append(
                f"**{name}** — {state}\n使用できる人：{audience}"
            )

        embed.add_field(
            name="コマンド権限",
            value="\n\n".join(lines),
            inline=False,
        )

    elif category in ("channels", "welcome_channel", "logs_channel"):
        welcome_id = db.get_channel(guild.id, "welcome")
        logs_id = db.get_channel(guild.id, "logs")

        welcome_text = f"<#{welcome_id}>" if welcome_id else "未設定"
        logs_text = f"<#{logs_id}>" if logs_id else "未設定"

        embed.add_field(
            name="投稿先チャンネル",
            value=(
                f"参加メッセージ：{welcome_text}\n"
                f"ログ：{logs_text}"
            ),
            inline=False,
        )

        if category == "welcome_channel":
            embed.add_field(
                name="設定対象",
                value="参加メッセージの投稿先を選択してください。",
                inline=False,
            )
        elif category == "logs_channel":
            embed.add_field(
                name="設定対象",
                value="ログの投稿先を選択してください。",
                inline=False,
            )

    elif category == "history":
        history = db.get_recent_history(guild.id, 8)

        if history:
            lines = [
                f"`{row['changed_at']}` <@{row['actor_id']}> "
                f"— `{row['setting_key']}`"
                for row in history
            ]
            value = "\n".join(lines)
        else:
            value = "まだ設定変更履歴はありません。"

        embed.add_field(
            name="最近の変更",
            value=value,
            inline=False,
        )

    embed.set_footer(text="ObungBot｜設定は自動保存されます")
    return embed


class CategorySelect(discord.ui.Select):
    def __init__(self, panel: "SettingsPanelView"):
        options = [
            discord.SelectOption(
                label="機能のON/OFF",
                value="features",
                emoji="⚙️",
            ),
            discord.SelectOption(
                label="コマンド権限",
                value="commands",
                emoji="⌨️",
            ),
            discord.SelectOption(
                label="チャンネル設定",
                value="channels",
                emoji="🗂️",
            ),
            discord.SelectOption(
                label="参加メッセージの投稿先",
                value="welcome_channel",
                emoji="👋",
            ),
            discord.SelectOption(
                label="ログの投稿先",
                value="logs_channel",
                emoji="📋",
            ),
            discord.SelectOption(
                label="変更履歴",
                value="history",
                emoji="📜",
            ),
        ]

        super().__init__(
            placeholder="設定カテゴリーを選択",
            options=options,
            row=0,
        )

        self.panel = panel

    async def callback(self, interaction: discord.Interaction):
        self.panel.category = self.values[0]

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, self.panel.category),
            view=self.panel,
        )


class ChannelSelectMenu(discord.ui.ChannelSelect):
    def __init__(self):
        super().__init__(
            placeholder="設定するテキストチャンネルを選択",
            channel_types=[discord.ChannelType.text],
            min_values=1,
            max_values=1,
            row=4,
        )

    async def callback(self, interaction: discord.Interaction):
        view: SettingsPanelView = self.view
        channel = self.values[0]

        if view.category == "welcome_channel":
            db.set_channel(
                view.guild_id,
                "welcome",
                channel.id,
                interaction.user.id,
            )

        elif view.category == "logs_channel":
            db.set_channel(
                view.guild_id,
                "logs",
                channel.id,
                interaction.user.id,
            )

        else:
            await interaction.response.send_message(
                "先に参加メッセージまたはログの投稿先を選択してください。",
                ephemeral=True,
            )
            return

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, view.category),
            view=view,
        )


class SettingsPanelView(discord.ui.View):
    def __init__(self, guild_id: int, actor_id: int):
        super().__init__(timeout=900)

        self.guild_id = guild_id
        self.actor_id = actor_id
        self.category = "features"

        self.add_item(CategorySelect(self))
        self.add_item(ChannelSelectMenu())

    async def interaction_check(
        self,
        interaction: discord.Interaction,
    ) -> bool:

        if interaction.guild_id != self.guild_id:
            await interaction.response.send_message(
                "この設定画面は別のサーバーでは使えません。",
                ephemeral=True,
            )
            return False

        if not isinstance(interaction.user, discord.Member):
            return False

        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "設定変更には管理者権限が必要です。",
                ephemeral=True,
            )
            return False

        if interaction.user.id != self.actor_id:
            await interaction.response.send_message(
                "この設定画面を操作できるのは、最初に開いた管理者です。",
                ephemeral=True,
            )
            return False

        return True

    @discord.ui.button(
        label="参加メッセージ ON/OFF",
        style=discord.ButtonStyle.secondary,
        row=1,
    )
    async def welcome_toggle(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        value = not db.get_feature(self.guild_id, "welcome")

        db.set_feature(
            self.guild_id,
            "welcome",
            value,
            interaction.user.id,
        )

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, self.category),
            view=self,
        )

    @discord.ui.button(
        label="ログ ON/OFF",
        style=discord.ButtonStyle.secondary,
        row=1,
    )
    async def logs_toggle(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        value = not db.get_feature(self.guild_id, "logs")

        db.set_feature(
            self.guild_id,
            "logs",
            value,
            interaction.user.id,
        )

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, self.category),
            view=self,
        )

    @discord.ui.button(
        label="ポイント ON/OFF",
        style=discord.ButtonStyle.secondary,
        row=2,
    )
    async def points_toggle(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        value = not db.get_feature(self.guild_id, "points")

        db.set_feature(
            self.guild_id,
            "points",
            value,
            interaction.user.id,
        )

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, self.category),
            view=self,
        )

    @discord.ui.button(
        label="レベル ON/OFF",
        style=discord.ButtonStyle.secondary,
        row=2,
    )
    async def levels_toggle(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        value = not db.get_feature(self.guild_id, "levels")

        db.set_feature(
            self.guild_id,
            "levels",
            value,
            interaction.user.id,
        )

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, self.category),
            view=self,
        )

    @discord.ui.button(
        label="/point show 全員許可切替",
        style=discord.ButtonStyle.primary,
        row=3,
    )
    async def point_everyone(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        cfg = db.get_command_setting(
            self.guild_id,
            "point_show",
        )

        db.set_command_setting(
            self.guild_id,
            "point_show",
            everyone=not cfg["everyone"],
            actor_id=interaction.user.id,
        )

        self.category = "commands"

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, "commands"),
            view=self,
        )

    @discord.ui.button(
        label="/leaderboard 全員許可切替",
        style=discord.ButtonStyle.primary,
        row=3,
    )
    async def leaderboard_everyone(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        cfg = db.get_command_setting(
            self.guild_id,
            "leaderboard",
        )

        db.set_command_setting(
            self.guild_id,
            "leaderboard",
            everyone=not cfg["everyone"],
            actor_id=interaction.user.id,
        )

        self.category = "commands"

        await interaction.response.edit_message(
            embed=make_embed(interaction.guild, "commands"),
            view=self,
        )


class ControlPanel(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        db.initialize_settings()

    @app_commands.command(
        name="settings-panel",
        description="ObungBotのサーバー設定パネルを開きます",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def settings_panel(
        self,
        interaction: discord.Interaction,
    ):
        if (
            not isinstance(interaction.user, discord.Member)
            or not interaction.user.guild_permissions.administrator
        ):
            await interaction.response.send_message(
                "このコマンドは管理者のみ使用できます。",
                ephemeral=True,
            )
            return

        view = SettingsPanelView(
            interaction.guild_id,
            interaction.user.id,
        )

        await interaction.response.send_message(
            embed=make_embed(interaction.guild, "features"),
            view=view,
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(ControlPanel(bot))

"""Runtime permission checks for commands controlled by the settings panel."""
from __future__ import annotations

import discord
from . import settings_manager as settings


async def check_configured_command(
    interaction: discord.Interaction,
    command_key: str,
    *,
    owner_only: bool = False,
    admin_only: bool = False,
) -> tuple[bool, str | None]:
    """
    Check a command against the current guild's settings.
    Always keep owner/admin-only operations protected in code.
    """
    if interaction.guild is None or not isinstance(interaction.user, discord.Member):
        return False, "このコマンドはサーバー内でのみ使用できます。"

    if owner_only:
        if interaction.guild.owner_id != interaction.user.id:
            return False, "この操作はサーバーオーナーのみ使用できます。"
        return True, None

    if admin_only:
        if not interaction.user.guild_permissions.administrator:
            return False, "この操作には管理者権限が必要です。"
        return True, None

    config = settings.get_command_setting(interaction.guild.id, command_key)
    if not config["enabled"]:
        return False, "このコマンドは現在無効になっています。"

    member = interaction.user
    if member.guild_permissions.administrator:
        return True, None

    # Explicit role allow-list takes priority over the everyone toggle.
    allowed_roles = settings.get_command_roles(interaction.guild.id, command_key)
    if allowed_roles and any(role.id in allowed_roles for role in member.roles):
        return True, None

    if config["everyone"]:
        return True, None

    return False, "このコマンドを使用する権限がありません。"


async def configured_command_check(interaction: discord.Interaction, command_key: str) -> bool:
    allowed, reason = await check_configured_command(interaction, command_key)
    if not allowed:
        message = reason or "使用できません。"
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    return allowed

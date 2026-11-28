import logging
import discord
from discord.ext import commands
import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

class ObungBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(
            command_prefix=config.DEFAULT_PREFIX,
            intents=intents,
            application_id=config.APPLICATION_ID or None,
        )

    async def setup_hook(self):
        # Load the settings panel add-on.
        await self.load_extension("cogs.control_panel")

        # Register slash commands with Discord.
        if config.SYNC_COMMANDS:
            if config.GUILD_ID:
                guild = discord.Object(id=config.GUILD_ID)
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
                logging.info("Synced commands to test guild %s", config.GUILD_ID)
            else:
                await self.tree.sync()
                logging.info("Synced global slash commands")

    async def on_ready(self):
        logging.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        logging.info("ObungBot is ready.")

def main():
    if not config.DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is missing. Add it in FadeHost Environment variables."
        )
    bot = ObungBot()
    bot.run(config.DISCORD_TOKEN)

if __name__ == "__main__":
    main()

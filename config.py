import os

# Set DISCORD_TOKEN in FadeHost Environment variables. Never put your token here.
DISCORD_TOKEN = (
    os.getenv("DISCORD_TOKEN")
    or os.getenv("DISCORD_BOT_TOKEN")
    or os.getenv("BOT_TOKEN")
    or os.getenv("TOKEN")
)

# The Discord application's Application ID. Optional if not supplied by environment.
APPLICATION_ID = int(os.getenv("APPLICATION_ID", "1574423615556944003"))

# Optional: set GUILD_ID for faster slash-command updates in one test server.
GUILD_ID = int(os.getenv("GUILD_ID", "0")) or None

DEFAULT_PREFIX = "!"
SYNC_COMMANDS = True

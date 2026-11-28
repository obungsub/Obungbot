"""Small SQLite initialization helper for ObungBot.

The settings panel currently manages its own settings tables. This module provides
a shared database file and a safe initialization point for future features.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path("obungbot.db")

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS obungbot_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )

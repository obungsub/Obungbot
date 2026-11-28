"""SQLite-backed, per-guild settings for ObungBot."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path("obungbot.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_settings() -> None:
    """Create settings tables without changing existing ObungBot tables."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_feature_settings (
                guild_id INTEGER NOT NULL,
                feature_key TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (guild_id, feature_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_command_settings (
                guild_id INTEGER NOT NULL,
                command_key TEXT NOT NULL,
                enabled INTEGER NOT NULL DEFAULT 1,
                everyone INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, command_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_command_roles (
                guild_id INTEGER NOT NULL,
                command_key TEXT NOT NULL,
                role_id INTEGER NOT NULL,
                PRIMARY KEY (guild_id, command_key, role_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_channel_settings (
                guild_id INTEGER NOT NULL,
                setting_key TEXT NOT NULL,
                channel_id INTEGER,
                PRIMARY KEY (guild_id, setting_key)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS obungbot_settings_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER NOT NULL,
                actor_id INTEGER NOT NULL,
                setting_key TEXT NOT NULL,
                old_value TEXT,
                new_value TEXT,
                changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)


def _history(conn: sqlite3.Connection, guild_id: int, actor_id: int,
             key: str, old: Any, new: Any) -> None:
    conn.execute(
        """INSERT INTO obungbot_settings_history
           (guild_id, actor_id, setting_key, old_value, new_value)
           VALUES (?, ?, ?, ?, ?)""",
        (guild_id, actor_id, key, json.dumps(old), json.dumps(new)),
    )


def get_feature(guild_id: int, key: str, default: bool = True) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT enabled FROM obungbot_feature_settings WHERE guild_id=? AND feature_key=?",
            (guild_id, key),
        ).fetchone()
    return bool(row["enabled"]) if row else default


def set_feature(guild_id: int, key: str, enabled: bool, actor_id: int) -> None:
    with _connect() as conn:
        old_row = conn.execute(
            "SELECT enabled FROM obungbot_feature_settings WHERE guild_id=? AND feature_key=?",
            (guild_id, key),
        ).fetchone()
        old = bool(old_row["enabled"]) if old_row else None
        conn.execute(
            """INSERT INTO obungbot_feature_settings (guild_id, feature_key, enabled)
               VALUES (?, ?, ?)
               ON CONFLICT(guild_id, feature_key) DO UPDATE SET enabled=excluded.enabled""",
            (guild_id, key, int(enabled)),
        )
        _history(conn, guild_id, actor_id, f"feature:{key}", old, enabled)


def get_command_setting(guild_id: int, key: str) -> dict[str, bool]:
    with _connect() as conn:
        row = conn.execute(
            """SELECT enabled, everyone FROM obungbot_command_settings
               WHERE guild_id=? AND command_key=?""",
            (guild_id, key),
        ).fetchone()
    if row:
        return {"enabled": bool(row["enabled"]), "everyone": bool(row["everyone"])}
    return {"enabled": True, "everyone": False}


def set_command_setting(guild_id: int, key: str, *, enabled: bool | None = None,
                        everyone: bool | None = None, actor_id: int) -> None:
    current = get_command_setting(guild_id, key)
    new_enabled = current["enabled"] if enabled is None else enabled
    new_everyone = current["everyone"] if everyone is None else everyone
    with _connect() as conn:
        conn.execute(
            """INSERT INTO obungbot_command_settings (guild_id, command_key, enabled, everyone)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(guild_id, command_key) DO UPDATE SET
                 enabled=excluded.enabled, everyone=excluded.everyone""",
            (guild_id, key, int(new_enabled), int(new_everyone)),
        )
        if enabled is not None:
            _history(conn, guild_id, actor_id, f"command:{key}:enabled",
                     current["enabled"], new_enabled)
        if everyone is not None:
            _history(conn, guild_id, actor_id, f"command:{key}:everyone",
                     current["everyone"], new_everyone)


def get_command_roles(guild_id: int, key: str) -> set[int]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT role_id FROM obungbot_command_roles WHERE guild_id=? AND command_key=?",
            (guild_id, key),
        ).fetchall()
    return {int(row["role_id"]) for row in rows}


def add_command_role(guild_id: int, key: str, role_id: int, actor_id: int) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO obungbot_command_roles (guild_id, command_key, role_id) VALUES (?, ?, ?)",
            (guild_id, key, role_id),
        )
        _history(conn, guild_id, actor_id, f"command:{key}:role_added", None, role_id)


def remove_command_role(guild_id: int, key: str, role_id: int, actor_id: int) -> None:
    with _connect() as conn:
        conn.execute(
            "DELETE FROM obungbot_command_roles WHERE guild_id=? AND command_key=? AND role_id=?",
            (guild_id, key, role_id),
        )
        _history(conn, guild_id, actor_id, f"command:{key}:role_removed", role_id, None)


def get_channel(guild_id: int, key: str) -> int | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT channel_id FROM obungbot_channel_settings WHERE guild_id=? AND setting_key=?",
            (guild_id, key),
        ).fetchone()
    return int(row["channel_id"]) if row and row["channel_id"] is not None else None


def set_channel(guild_id: int, key: str, channel_id: int, actor_id: int) -> None:
    old = get_channel(guild_id, key)
    with _connect() as conn:
        conn.execute(
            """INSERT INTO obungbot_channel_settings (guild_id, setting_key, channel_id)
               VALUES (?, ?, ?)
               ON CONFLICT(guild_id, setting_key) DO UPDATE SET channel_id=excluded.channel_id""",
            (guild_id, key, channel_id),
        )
        _history(conn, guild_id, actor_id, f"channel:{key}", old, channel_id)


def get_recent_history(guild_id: int, limit: int = 10) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            """SELECT actor_id, setting_key, old_value, new_value, changed_at
               FROM obungbot_settings_history WHERE guild_id=?
               ORDER BY id DESC LIMIT ?""",
            (guild_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]

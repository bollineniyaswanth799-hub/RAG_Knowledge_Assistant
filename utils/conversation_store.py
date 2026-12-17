"""SQLite persistence for conversation history."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config.settings import settings


def _connect(database_path: Path | None = None) -> sqlite3.Connection:
    path = database_path or settings.sqlite_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            messages_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    return connection


def load_messages(conversation_id: str) -> list[dict]:
    with _connect() as connection:
        row = connection.execute(
            "SELECT messages_json FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    return json.loads(row["messages_json"]) if row else []


def save_messages(conversation_id: str, messages: list[dict]) -> None:
    title = next(
        (
            str(message.get("content", "")).strip()[:80]
            for message in messages
            if message.get("role") == "user" and message.get("content")
        ),
        "New conversation",
    )
    updated_at = datetime.now(timezone.utc).isoformat()
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO conversations (id, title, messages_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                messages_json = excluded.messages_json,
                updated_at = excluded.updated_at
            """,
            (conversation_id, title, json.dumps(messages, ensure_ascii=False), updated_at),
        )


def list_conversations(
    limit: int = 20,
    *,
    include_archived: bool = False,
    project_id: str | None = None,
) -> list[dict]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT id, title, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    from utils.workspace_store import get_conversation_preferences

    preferences = get_conversation_preferences(
        [row["id"] for row in rows],
        settings.sqlite_path.with_name("workspace.sqlite3"),
    )
    conversations = []
    for row in rows:
        conversation = dict(row)
        preference = preferences.get(conversation["id"], {})
        archived = bool(preference.get("archived", False))
        attached_project = preference.get("project_id")
        if archived and not include_archived:
            continue
        if project_id is not None and attached_project != project_id:
            continue
        conversation["title"] = preference.get("title") or conversation["title"]
        conversation["archived"] = archived
        conversation["project_id"] = attached_project
        conversations.append(conversation)
    return conversations


def delete_conversation(conversation_id: str) -> None:
    with _connect() as connection:
        connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,),
        )
    from utils.workspace_store import clear_conversation_preferences

    clear_conversation_preferences(
        [conversation_id],
        settings.sqlite_path.with_name("workspace.sqlite3"),
    )


def delete_all_conversations() -> int:
    with _connect() as connection:
        count = connection.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        connection.execute("DELETE FROM conversations")
    from utils.workspace_store import clear_all_conversation_preferences

    clear_all_conversation_preferences(
        settings.sqlite_path.with_name("workspace.sqlite3")
    )
    return count

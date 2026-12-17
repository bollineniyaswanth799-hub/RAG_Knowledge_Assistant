"""Persistence for projects and conversation preferences, separate from RAG data."""

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

from config.settings import settings


def _database_path(database_path: Path | None = None) -> Path:
    if database_path is not None:
        return database_path
    return settings.sqlite_path.with_name("workspace.sqlite3")


def _connect(database_path: Path | None = None) -> sqlite3.Connection:
    path = _database_path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS project_sources (
            project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            document_id TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (project_id, document_id)
        );
        CREATE TABLE IF NOT EXISTS project_conversations (
            project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            conversation_id TEXT NOT NULL,
            added_at TEXT NOT NULL,
            PRIMARY KEY (project_id, conversation_id)
        );
        CREATE TABLE IF NOT EXISTS conversation_preferences (
            conversation_id TEXT PRIMARY KEY,
            title TEXT,
            archived INTEGER NOT NULL DEFAULT 0,
            project_id TEXT
        );
        """
    )
    return connection


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_project(name: str) -> dict[str, str]:
    project_id = uuid.uuid4().hex
    now = _now()
    with _connect() as connection:
        connection.execute(
            "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (project_id, name, now, now),
        )
    return {"id": project_id, "name": name, "created_at": now, "updated_at": now}


def list_projects() -> list[dict]:
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT projects.id, projects.name, projects.created_at,
                   projects.updated_at,
                   (SELECT COUNT(*) FROM project_sources
                    WHERE project_sources.project_id = projects.id) AS source_count,
                   (SELECT COUNT(*) FROM project_conversations
                    WHERE project_conversations.project_id = projects.id) AS conversation_count
            FROM projects
            ORDER BY projects.updated_at DESC, projects.name COLLATE NOCASE
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_project(project_id: str) -> dict | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, name, created_at, updated_at FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
    return dict(row) if row else None


def rename_project(project_id: str, name: str) -> dict | None:
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE projects SET name = ?, updated_at = ? WHERE id = ?",
            (name, _now(), project_id),
        )
        if not cursor.rowcount:
            return None
        row = connection.execute(
            "SELECT id, name, created_at, updated_at FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
    return dict(row)


def delete_project(project_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        if cursor.rowcount:
            connection.execute(
                "UPDATE conversation_preferences SET project_id = NULL WHERE project_id = ?",
                (project_id,),
            )
    return bool(cursor.rowcount)


def list_project_source_ids(project_id: str) -> list[str]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT document_id FROM project_sources WHERE project_id = ? ORDER BY added_at",
            (project_id,),
        ).fetchall()
    return [row["document_id"] for row in rows]


def add_project_source(project_id: str, document_id: str) -> bool:
    with _connect() as connection:
        if not connection.execute(
            "SELECT 1 FROM projects WHERE id = ?", (project_id,)
        ).fetchone():
            return False
        connection.execute(
            """
            INSERT INTO project_sources (project_id, document_id, added_at)
            VALUES (?, ?, ?)
            ON CONFLICT(project_id, document_id) DO NOTHING
            """,
            (project_id, document_id, _now()),
        )
        connection.execute(
            "UPDATE projects SET updated_at = ? WHERE id = ?",
            (_now(), project_id),
        )
    return True


def remove_project_source(project_id: str, document_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM project_sources WHERE project_id = ? AND document_id = ?",
            (project_id, document_id),
        )
        if cursor.rowcount:
            connection.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (_now(), project_id),
            )
    return bool(cursor.rowcount)


def remove_source_from_all_projects(document_id: str) -> int:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT project_id FROM project_sources WHERE document_id = ?",
            (document_id,),
        ).fetchall()
        connection.execute(
            "DELETE FROM project_sources WHERE document_id = ?",
            (document_id,),
        )
        for row in rows:
            connection.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (_now(), row["project_id"]),
            )
    return len(rows)


def set_conversation_preferences(
    conversation_id: str,
    *,
    title: str | None = None,
    archived: bool | None = None,
    project_id: str | None = None,
) -> None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT title, archived, project_id FROM conversation_preferences WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()
        current = dict(row) if row else {
            "title": None,
            "archived": 0,
            "project_id": None,
        }
        connection.execute(
            """
            INSERT INTO conversation_preferences
                (conversation_id, title, archived, project_id)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(conversation_id) DO UPDATE SET
                title = excluded.title,
                archived = excluded.archived,
                project_id = excluded.project_id
            """,
            (
                conversation_id,
                title if title is not None else current["title"],
                int(archived) if archived is not None else current["archived"],
                project_id if project_id is not None else current["project_id"],
            ),
        )
        if project_id is not None:
            connection.execute(
                """
                INSERT INTO project_conversations (project_id, conversation_id, added_at)
                VALUES (?, ?, ?)
                ON CONFLICT(project_id, conversation_id) DO NOTHING
                """,
                (project_id, conversation_id, _now()),
            )
            connection.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (_now(), project_id),
            )


def get_conversation_preferences(
    conversation_ids: list[str],
    database_path: Path | None = None,
) -> dict[str, dict]:
    if not conversation_ids:
        return {}
    placeholders = ",".join("?" for _ in conversation_ids)
    with _connect(database_path) as connection:
        rows = connection.execute(
            f"""
            SELECT conversation_id, title, archived, project_id
            FROM conversation_preferences
            WHERE conversation_id IN ({placeholders})
            """,
            conversation_ids,
        ).fetchall()
    return {row["conversation_id"]: dict(row) for row in rows}


def clear_conversation_preferences(
    conversation_ids: list[str],
    database_path: Path | None = None,
) -> None:
    if not conversation_ids:
        return
    placeholders = ",".join("?" for _ in conversation_ids)
    with _connect(database_path) as connection:
        connection.execute(
            f"DELETE FROM project_conversations WHERE conversation_id IN ({placeholders})",
            conversation_ids,
        )
        connection.execute(
            f"DELETE FROM conversation_preferences WHERE conversation_id IN ({placeholders})",
            conversation_ids,
        )


def clear_all_conversation_preferences(database_path: Path | None = None) -> None:
    with _connect(database_path) as connection:
        connection.execute("DELETE FROM project_conversations")
        connection.execute("DELETE FROM conversation_preferences")

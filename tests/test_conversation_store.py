from types import SimpleNamespace

from utils import conversation_store


def test_delete_conversation_removes_saved_history(tmp_path, monkeypatch):
    monkeypatch.setattr(
        conversation_store,
        "settings",
        SimpleNamespace(sqlite_path=tmp_path / "conversations.sqlite3"),
    )
    conversation_store.save_messages(
        "conversation-1",
        [{"role": "user", "content": "Question"}],
    )

    conversation_store.delete_conversation("conversation-1")

    assert conversation_store.load_messages("conversation-1") == []
    assert conversation_store.list_conversations() == []

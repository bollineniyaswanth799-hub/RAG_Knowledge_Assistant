"""Routes for the existing SQLite-backed conversation history."""

import uuid

from fastapi import APIRouter, HTTPException, Query

from api.schemas import (
    ConversationListResponse,
    ConversationResponse,
    ConversationUpdate,
)
from utils.conversation_store import (
    delete_conversation,
    delete_all_conversations,
    list_conversations,
    load_messages,
)
from utils.workspace_store import (
    get_conversation_preferences,
    set_conversation_preferences,
)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _validated_id(conversation_id: str) -> str:
    try:
        return uuid.UUID(conversation_id).hex
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=422,
            detail="conversation_id must be a valid UUID.",
        ) from exc


@router.get("", response_model=ConversationListResponse)
def conversations(
    limit: int = Query(default=100, ge=1, le=500),
    include_archived: bool = False,
    project_id: str | None = None,
) -> ConversationListResponse:
    validated_project_id = (
        _validated_id(project_id) if project_id is not None else None
    )
    return ConversationListResponse(
        conversations=list_conversations(
            limit=limit,
            include_archived=include_archived,
            project_id=validated_project_id,
        )
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str) -> ConversationResponse:
    validated_id = _validated_id(conversation_id)
    messages = load_messages(validated_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation was not found.")
    preference = get_conversation_preferences([validated_id]).get(validated_id, {})
    return ConversationResponse(
        id=validated_id,
        messages=messages,
        title=preference.get("title"),
        archived=bool(preference.get("archived", False)),
        project_id=preference.get("project_id"),
    )


@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(
    conversation_id: str,
    payload: ConversationUpdate,
) -> ConversationResponse:
    validated_id = _validated_id(conversation_id)
    messages = load_messages(validated_id)
    if not messages:
        raise HTTPException(status_code=404, detail="Conversation was not found.")
    if payload.title is None and payload.archived is None:
        raise HTTPException(
            status_code=422,
            detail="Provide a title or archived value to update.",
        )
    title = payload.title.strip() if payload.title is not None else None
    if payload.title is not None and not title:
        raise HTTPException(status_code=422, detail="Title must not be empty.")
    set_conversation_preferences(
        validated_id,
        title=title,
        archived=payload.archived,
    )
    preference = get_conversation_preferences([validated_id])[validated_id]
    return ConversationResponse(
        id=validated_id,
        messages=messages,
        title=preference.get("title"),
        archived=bool(preference.get("archived", False)),
        project_id=preference.get("project_id"),
    )


@router.delete("")
def remove_all_conversations() -> dict[str, int | str]:
    return {"status": "deleted", "conversations_deleted": delete_all_conversations()}


@router.delete("/{conversation_id}")
def remove_conversation(conversation_id: str) -> dict[str, str]:
    validated_id = _validated_id(conversation_id)
    if not load_messages(validated_id):
        raise HTTPException(status_code=404, detail="Conversation was not found.")
    delete_conversation(validated_id)
    return {"conversation_id": validated_id, "status": "deleted"}

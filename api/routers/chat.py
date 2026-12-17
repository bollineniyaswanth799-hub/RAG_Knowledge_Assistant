"""Grounded chat endpoint backed by the existing RAG pipeline."""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from api.dependencies import get_api_vector_store
from api.schemas import ChatRequest, ChatResponse
from config.settings import settings
from generation.answer import GenerationError
from generation.pipeline import answer_question
from retrieval.tavily import WebSearchError
from utils.conversation_store import load_messages, save_messages
from utils.workspace_store import (
    get_conversation_preferences,
    get_project,
    list_project_source_ids,
    set_conversation_preferences,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])


def _conversation_id(value: str | None) -> str:
    if value is None:
        return uuid.uuid4().hex
    try:
        return uuid.UUID(value).hex
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=422,
            detail="conversation_id must be a valid UUID.",
        ) from exc


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    request: Request,
    vector_store=Depends(get_api_vector_store),
) -> ChatResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question must not be empty.")

    conversation_id = _conversation_id(payload.conversation_id)
    history = load_messages(conversation_id)
    existing_preferences = get_conversation_preferences([conversation_id]).get(
        conversation_id,
        {},
    )
    project_id = payload.project_id
    if project_id is not None:
        try:
            project_id = uuid.UUID(project_id).hex
        except (ValueError, AttributeError) as exc:
            raise HTTPException(
                status_code=422,
                detail="project_id must be a valid UUID.",
            ) from exc
        if get_project(project_id) is None:
            raise HTTPException(status_code=404, detail="Project was not found.")
        if history and existing_preferences.get("project_id") != project_id:
            raise HTTPException(
                status_code=409,
                detail="This conversation does not belong to the selected project.",
            )
        project_source_ids = list_project_source_ids(project_id)
        if payload.source_ids:
            project_source_ids = [
                source_id
                for source_id in project_source_ids
                if source_id in payload.source_ids
            ]
        set_conversation_preferences(conversation_id, project_id=project_id)
    elif history and existing_preferences.get("project_id"):
        raise HTTPException(
            status_code=409,
            detail="This is a project conversation; reopen it from its project.",
        )

    if payload.regenerate:
        if (
            len(history) < 2
            or history[-1].get("role") != "assistant"
            or history[-2].get("role") != "user"
            or history[-2].get("content", "").strip() != question
        ):
            raise HTTPException(
                status_code=409,
                detail="Only the latest question in this conversation can be regenerated.",
            )
        generation_history = history[:-2]
    else:
        history.append({"role": "user", "content": question})
        save_messages(conversation_id, history)
        generation_history = history[:-1]

    if project_id is not None:
        metadata_filter = {"document_id": {"$in": project_source_ids}}
    else:
        metadata_filter = (
            {"document_id": {"$in": payload.source_ids}}
            if payload.source_ids
            else None
        )
    try:
        result = answer_question(
            question,
            generation_history,
            vector_store,
            metadata_filter=metadata_filter,
            web_search=payload.web_search,
        )
    except WebSearchError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except GenerationError as exc:
        if settings.gemini_api_key:
            request.app.state.gemini_status = "request_failed"
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected RAG chat failure.")
        raise HTTPException(
            status_code=500,
            detail="The question could not be processed. Check backend logs.",
        ) from exc

    request.app.state.gemini_status = "verified"

    assistant_message = {
        "role": "assistant",
        "content": result.answer,
        "citations": result.citations,
        "sources": result.sources,
        "citation_warning": result.citation_warning,
        "web_search_warning": result.web_search_warning,
        "web_sources": result.web_sources,
        "document_citations": result.document_citations,
        "web_citations": result.web_citations,
        "answer_origin": result.answer_origin,
    }
    if payload.regenerate:
        history[-1] = assistant_message
    else:
        history.append(assistant_message)
    save_messages(conversation_id, history)
    return ChatResponse(
        conversation_id=conversation_id,
        answer=result.answer,
        citations=result.citations,
        sources=result.sources,
        citation_warning=result.citation_warning,
        web_search_warning=result.web_search_warning,
        web_sources=result.web_sources,
        document_citations=result.document_citations,
        web_citations=result.web_citations,
        answer_origin=result.answer_origin,
    )

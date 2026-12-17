"""Project organization over existing indexed sources and chat history."""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_api_vector_store
from api.schemas import (
    ConversationSummary,
    ProjectCreate,
    ProjectDetail,
    ProjectSummary,
)
from utils.conversation_store import list_conversations
from utils.workspace_store import (
    add_project_source,
    create_project,
    delete_project,
    get_project,
    list_project_source_ids,
    list_projects,
    remove_project_source,
    rename_project,
)
from vectorstore.chroma_store import get_index_statistics

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/projects", tags=["projects"])


def _validated_id(value: str) -> str:
    try:
        return uuid.UUID(value).hex
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=422,
            detail="Project ID must be a valid UUID.",
        ) from exc


def _indexed_sources(vector_store) -> list[dict]:
    try:
        return get_index_statistics(vector_store)["sources"]
    except Exception as exc:
        logger.exception("Could not read indexed sources for project workspace.")
        raise HTTPException(
            status_code=503,
            detail="Indexed sources are temporarily unavailable.",
        ) from exc


@router.get("", response_model=list[ProjectSummary])
def projects() -> list[ProjectSummary]:
    return [ProjectSummary(**project) for project in list_projects()]


@router.post("", response_model=ProjectSummary, status_code=201)
def create_new_project(
    payload: ProjectCreate,
) -> ProjectSummary:
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Project name must not be empty.")
    project = create_project(name)
    return ProjectSummary(
        **project,
        source_count=0,
        conversation_count=0,
    )


@router.get("/{project_id}", response_model=ProjectDetail)
def project_detail(
    project_id: str,
    vector_store=Depends(get_api_vector_store),
) -> ProjectDetail:
    validated_id = _validated_id(project_id)
    project = get_project(validated_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project was not found.")
    source_ids = set(list_project_source_ids(validated_id))
    sources = [
        source
        for source in _indexed_sources(vector_store)
        if source["document_id"] in source_ids
    ]
    conversations = list_conversations(
        limit=500,
        include_archived=True,
        project_id=validated_id,
    )
    return ProjectDetail(
        **project,
        sources=sources,
        conversations=[
            ConversationSummary(**conversation) for conversation in conversations
        ],
    )


@router.patch("/{project_id}", response_model=ProjectSummary)
def rename_existing_project(
    project_id: str,
    payload: ProjectCreate,
) -> ProjectSummary:
    validated_id = _validated_id(project_id)
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Project name must not be empty.")
    project = rename_project(validated_id, name)
    if project is None:
        raise HTTPException(status_code=404, detail="Project was not found.")
    summary = next(item for item in list_projects() if item["id"] == validated_id)
    return ProjectSummary(**summary)


@router.delete("/{project_id}")
def remove_project(project_id: str) -> dict[str, str]:
    validated_id = _validated_id(project_id)
    if not delete_project(validated_id):
        raise HTTPException(status_code=404, detail="Project was not found.")
    return {"project_id": validated_id, "status": "deleted"}


@router.post("/{project_id}/sources/{document_id}")
def attach_indexed_source(
    project_id: str,
    document_id: str,
    vector_store=Depends(get_api_vector_store),
) -> dict[str, str]:
    validated_id = _validated_id(project_id)
    if not any(
        source["document_id"] == document_id
        for source in _indexed_sources(vector_store)
    ):
        raise HTTPException(status_code=404, detail="Indexed source was not found.")
    if not add_project_source(validated_id, document_id):
        raise HTTPException(status_code=404, detail="Project was not found.")
    return {"project_id": validated_id, "document_id": document_id, "status": "added"}


@router.delete("/{project_id}/sources/{document_id}")
def detach_project_source(
    project_id: str,
    document_id: str,
) -> dict[str, str]:
    validated_id = _validated_id(project_id)
    if not remove_project_source(validated_id, document_id):
        if get_project(validated_id) is None:
            raise HTTPException(status_code=404, detail="Project was not found.")
        raise HTTPException(status_code=404, detail="Source is not in this project.")
    return {
        "project_id": validated_id,
        "document_id": document_id,
        "status": "removed_from_project",
    }

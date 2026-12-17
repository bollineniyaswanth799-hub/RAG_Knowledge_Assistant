"""Document and website source endpoints."""

import logging
import uuid
from pathlib import Path

import requests
from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile

from api.dependencies import get_api_vector_store
from api.schemas import (
    IndexRequest,
    IndexResponse,
    SourceListResponse,
    SourceResult,
    UploadItem,
    UploadResponse,
    UrlIndexRequest,
)
from api.services.uploads import indexing_lock, upload_registry
from config.settings import settings
from ingestion.pipeline import ingest_file, ingest_website
from vectorstore.chroma_store import (
    delete_document,
    get_index_statistics,
)
from utils.workspace_store import remove_source_from_all_projects

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["sources"])


def _client_id(value: str) -> str:
    try:
        return uuid.UUID(value).hex
    except (ValueError, AttributeError) as exc:
        raise HTTPException(
            status_code=400,
            detail="X-Client-Session must be a valid UUID.",
        ) from exc


@router.post("/documents/upload", response_model=UploadResponse)
async def upload_documents(
    files: list[UploadFile] = File(...),
    client_session: str = Header(alias="X-Client-Session"),
) -> UploadResponse:
    client_id = _client_id(client_session)
    if not files:
        raise HTTPException(status_code=422, detail="Choose at least one file.")

    uploads = []
    for uploaded_file in files:
        name = Path((uploaded_file.filename or "").replace("\\", "/")).name
        try:
            record = await upload_registry.stage(client_id, uploaded_file)
        except ValueError as exc:
            uploads.append(
                UploadItem(
                    name=name or "Unnamed file",
                    status="Failed",
                    error=str(exc),
                )
            )
        except OSError as exc:
            logger.exception("Could not stage an uploaded file.")
            uploads.append(
                UploadItem(
                    name=name or "Unnamed file",
                    status="Failed",
                    error="The file could not be staged. Check backend storage access.",
                )
            )
        else:
            uploads.append(UploadItem(**record.as_response()))
    return UploadResponse(uploads=uploads)


@router.get("/sources", response_model=SourceListResponse)
def list_sources(
    client_session: str = Header(alias="X-Client-Session"),
    vector_store=Depends(get_api_vector_store),
) -> SourceListResponse:
    client_id = _client_id(client_session)
    try:
        stats = get_index_statistics(vector_store)
    except Exception as exc:
        logger.exception("Could not list indexed sources.")
        raise HTTPException(
            status_code=503,
            detail="Indexed sources are temporarily unavailable.",
        ) from exc
    return SourceListResponse(
        document_count=stats["document_count"],
        chunk_count=stats["chunk_count"],
        indexed=stats["sources"],
        uploads=[UploadItem(**item) for item in upload_registry.list_owned(client_id)],
    )


@router.post("/sources/index", response_model=IndexResponse)
def index_uploaded_sources(
    payload: IndexRequest,
    client_session: str = Header(alias="X-Client-Session"),
    vector_store=Depends(get_api_vector_store),
) -> IndexResponse:
    client_id = _client_id(client_session)
    if len(set(payload.upload_ids)) != len(payload.upload_ids):
        raise HTTPException(
            status_code=422,
            detail="An upload may only be selected once per indexing request.",
        )

    records = []
    results = []
    with indexing_lock:
        for upload_id in payload.upload_ids:
            record = upload_registry.get_owned(client_id, upload_id)
            if record is None:
                raise HTTPException(
                    status_code=404,
                    detail="One or more uploads were not found for this browser session.",
                )
            if record.status != "Uploaded":
                raise HTTPException(
                    status_code=409,
                    detail=f"{record.name} is not waiting to be indexed.",
                )
            if not record.path.is_file():
                raise HTTPException(
                    status_code=410,
                    detail=f"The staged upload for {record.name} is no longer available.",
                )
            records.append(record)

        for record in records:
            upload_registry.update(record, status="Processing")
            try:
                count = ingest_file(
                    vector_store,
                    record.name,
                    record.path.read_bytes(),
                )
            except (OSError, RuntimeError, UnicodeError, ValueError) as exc:
                error = str(exc)
                upload_registry.update(
                    record,
                    status="Failed",
                    error=error,
                    remove_file=True,
                )
                results.append(
                    SourceResult(
                        source_id=record.upload_id,
                        source_name=record.name,
                        status="Failed",
                        error=error,
                    )
                )
            except Exception:
                logger.exception("Unexpected document indexing failure.")
                error = "Indexing failed unexpectedly. Check the backend logs."
                upload_registry.update(
                    record,
                    status="Failed",
                    error=error,
                    remove_file=True,
                )
                results.append(
                    SourceResult(
                        source_id=record.upload_id,
                        source_name=record.name,
                        status="Failed",
                        error=error,
                    )
                )
            else:
                upload_registry.update(
                    record,
                    status="Indexed",
                    chunks_added=count,
                    remove_file=True,
                )
                results.append(
                    SourceResult(
                        source_id=record.upload_id,
                        source_name=record.name,
                        status="Indexed",
                        chunks_added=count,
                    )
                )
    return IndexResponse(results=results)


@router.post("/sources/url", response_model=IndexResponse)
def index_websites(
    payload: UrlIndexRequest,
    vector_store=Depends(get_api_vector_store),
) -> IndexResponse:
    if payload.max_pages > settings.max_crawl_pages:
        raise HTTPException(
            status_code=422,
            detail=f"max_pages must be between 1 and {settings.max_crawl_pages}.",
        )
    results = []
    with indexing_lock:
        for url in payload.urls:
            try:
                count = ingest_website(
                    vector_store,
                    url,
                    crawl_same_domain=payload.crawl_same_host,
                    max_pages=payload.max_pages,
                )
            except (OSError, requests.RequestException, RuntimeError, ValueError) as exc:
                results.append(
                    SourceResult(
                        source_name=url,
                        status="Failed",
                        error=str(exc),
                    )
                )
            except Exception:
                logger.exception("Unexpected website indexing failure.")
                results.append(
                    SourceResult(
                        source_name=url,
                        status="Failed",
                        error="Website indexing failed unexpectedly. Check backend logs.",
                    )
                )
            else:
                results.append(
                    SourceResult(
                        source_name=url,
                        status="Indexed",
                        chunks_added=count,
                    )
                )
    return IndexResponse(results=results)


@router.delete("/sources/{source_id}")
def remove_indexed_source(
    source_id: str,
    vector_store=Depends(get_api_vector_store),
) -> dict[str, int | str]:
    try:
        stats = get_index_statistics(vector_store)
    except Exception as exc:
        logger.exception("Could not validate a source deletion.")
        raise HTTPException(
            status_code=503,
            detail="Indexed sources are temporarily unavailable.",
        ) from exc
    if not any(item["document_id"] == source_id for item in stats["sources"]):
        raise HTTPException(status_code=404, detail="Indexed source was not found.")
    deleted = delete_document(vector_store, source_id)
    try:
        remove_source_from_all_projects(source_id)
    except Exception as exc:
        logger.exception("Indexed source was deleted but project links were not cleaned.")
        raise HTTPException(
            status_code=503,
            detail=(
                "The indexed source was deleted, but its project links could not "
                "be cleaned up. Check backend storage access."
            ),
        ) from exc
    return {"document_id": source_id, "chunks_deleted": deleted}

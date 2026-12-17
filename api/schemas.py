"""Validated API request and response models."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"


class StatusResponse(BaseModel):
    gemini_configured: bool
    gemini_status: Literal[
        "needs_setup", "configured", "verified", "request_failed"
    ]
    tavily_configured: bool = False
    vector_database_status: Literal["ready", "unavailable"]


class StatsResponse(BaseModel):
    document_count: int
    chunk_count: int
    sources: list[dict[str, Any]]


class UploadItem(BaseModel):
    upload_id: str | None = None
    name: str
    status: Literal["Uploaded", "Processing", "Indexed", "Failed"]
    error: str | None = None
    chunks_added: int | None = None


class UploadResponse(BaseModel):
    uploads: list[UploadItem]


class SourceListResponse(BaseModel):
    document_count: int
    chunk_count: int
    indexed: list[dict[str, Any]]
    uploads: list[UploadItem]


class IndexRequest(BaseModel):
    upload_ids: list[str] = Field(min_length=1)


class UrlIndexRequest(BaseModel):
    urls: list[str] = Field(min_length=1)
    crawl_same_host: bool = False
    max_pages: int = Field(default=20, ge=1, le=20)


class SourceResult(BaseModel):
    source_id: str | None = None
    source_name: str
    status: Literal["Indexed", "Failed"]
    chunks_added: int | None = None
    error: str | None = None


class IndexResponse(BaseModel):
    results: list[SourceResult]


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10_000)
    conversation_id: str | None = None
    source_ids: list[str] | None = None
    project_id: str | None = None
    regenerate: bool = False
    web_search: bool = False


class ChatResponse(BaseModel):
    conversation_id: str
    answer: str
    citations: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    citation_warning: str | None = None
    web_search_warning: str | None = None
    web_sources: list[dict[str, Any]] = Field(default_factory=list)
    document_citations: list[dict[str, Any]] = Field(default_factory=list)
    web_citations: list[dict[str, Any]] = Field(default_factory=list)
    answer_origin: Literal[
        "uploaded_knowledge",
        "web_search",
        "mixed",
        "general_knowledge",
        "uncertain",
    ] = "general_knowledge"


class ConversationSummary(BaseModel):
    id: str
    title: str
    updated_at: str
    archived: bool = False
    project_id: str | None = None


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]


class ConversationResponse(BaseModel):
    id: str
    messages: list[dict[str, Any]]
    title: str | None = None
    archived: bool = False
    project_id: str | None = None


class ConversationUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    archived: bool | None = None


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class ProjectSummary(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str
    source_count: int
    conversation_count: int


class ProjectDetail(BaseModel):
    id: str
    name: str
    created_at: str
    updated_at: str
    sources: list[dict[str, Any]]
    conversations: list[ConversationSummary]


class ImageGenerationStatus(BaseModel):
    configured: bool
    provider: str | None = None
    available_models: list[str] = Field(default_factory=list)
    message: str

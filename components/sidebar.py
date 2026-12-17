"""Source ingestion, index statistics, filtering, and deletion controls."""

import html

import requests
import streamlit as st

from components.chrome import BRAIN_ICON
from config.settings import settings
from ingestion.pipeline import ingest_file, ingest_website
from vectorstore.chroma_store import delete_document, get_index_statistics


def _source_label(source: dict) -> str:
    label = source["source_name"]
    if source.get("file_type"):
        label += f" · {source['file_type'].upper()}"
    label += f" · {source['chunk_count']} chunks"
    return label


@st.dialog("Delete indexed document")
def _confirm_delete(vector_store, source: dict) -> None:
    st.warning(
        f"Delete **{source['source_name']}** and all "
        f"{source['chunk_count']} indexed chunks?"
    )
    confirm, cancel = st.columns(2)
    if confirm.button("Delete document", type="primary", use_container_width=True):
        try:
            deleted = delete_document(vector_store, source["document_id"])
        except (OSError, RuntimeError, ValueError) as exc:
            st.error(f"Could not delete the document: {exc}")
            return
        st.session_state["source_notice"] = (
            f"Removed {deleted} chunks from {source['source_name']}."
        )
        st.rerun()
    if cancel.button("Cancel", use_container_width=True):
        st.rerun()


def _render_source_card(source: dict) -> None:
    icon = ":material/language:" if source.get("url") else ":material/description:"
    source_name = html.escape(str(source["source_name"]))
    detail_parts = [f"{source['chunk_count']} chunks"]
    if source.get("file_type"):
        detail_parts.append(str(source["file_type"]).upper())
    if source.get("page_numbers"):
        detail_parts.append(f"{len(source['page_numbers'])} pages")
    details = html.escape(" · ".join(detail_parts))
    with st.container(border=True):
        icon_col, detail_col = st.columns([0.18, 0.82], vertical_alignment="center")
        with icon_col:
            st.markdown(icon)
        with detail_col:
            st.markdown(
                f'<div class="source-card-name">{source_name}</div>'
                f'<div class="source-card-meta">{details}</div>',
                unsafe_allow_html=True,
            )
            st.caption("Indexed")
            if source.get("url"):
                st.markdown(
                    f'<div class="source-card-meta">{html.escape(str(source["url"]))}</div>',
                    unsafe_allow_html=True,
                )


def _render_ready_card() -> None:
    st.markdown(
        """
        <div class="sidebar-ready-card">
            <span class="sidebar-ready-icon" aria-hidden="true">✦</span>
            <div>
                <p class="sidebar-ready-title">Ready to answer your questions</p>
                <p class="sidebar-ready-copy">Index a source, then ask about its content.</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_source_sidebar(vector_store) -> tuple[dict | None, dict]:
    with st.sidebar:
        with st.container(key="source_sidebar"):
            notice = st.session_state.pop("source_notice", None)
            if notice:
                st.success(notice)
            st.markdown(
                f"""
                <div class="brand-lockup">
                    <div class="brand-mark">{BRAIN_ICON}</div>
                    <div>
                        <div class="brand-name">AI Knowledge Assistant</div>
                        <div class="brand-caption">Your private knowledge workspace</div>
                    </div>
                </div>
                <div class="section-kicker">Add sources</div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander("Upload files or add websites", expanded=True):
                uploads = st.file_uploader(
                    "Upload documents",
                    type=["pdf", "docx", "txt", "md", "csv"],
                    accept_multiple_files=True,
                    help=f"Maximum {settings.max_upload_mb} MB per file.",
                    key="source_uploads",
                )
                st.caption(
                    "PDF · DOCX · TXT · MD · CSV · "
                    f"Maximum {settings.max_upload_mb} MB per file"
                )
                if uploads:
                    st.caption(
                        f"{len(uploads)} document(s) selected. "
                        "Click Index selected sources to make them searchable."
                    )
                    for upload in uploads:
                        st.caption(f"Uploaded · {upload.name}")
                urls = st.text_area(
                    "Website URLs",
                    placeholder="Paste one URL per line",
                    help=(
                        "Enter public HTTP(S) URLs. robots.txt is checked and requests "
                        "are rate-limited per host. Only index sites where permitted."
                    ),
                    key="source_urls",
                    height=78,
                )
                crawl_same_domain = st.checkbox(
                    "Crawl same-host links",
                    help="Crawling is bounded by the maximum page count below and robots.txt.",
                )
                crawl_page_limit = st.number_input(
                    "Maximum pages per URL",
                    min_value=1,
                    max_value=settings.max_crawl_pages,
                    value=settings.max_crawl_pages,
                    disabled=not crawl_same_domain,
                )
                if st.button(
                    "Index selected sources",
                    type="primary",
                    use_container_width=True,
                ):
                    submitted_urls = [
                        line.strip() for line in urls.splitlines() if line.strip()
                    ]
                    total_sources = len(uploads or []) + len(submitted_urls)
                    if total_sources == 0:
                        st.info("Select at least one document or enter a website URL.")
                    else:
                        has_errors = False
                        failed_sources = 0
                        processed_sources = 0
                        indexed_sources = 0
                        indexed_chunks = 0
                        with st.status("Indexing sources...", expanded=True) as status:
                            progress = st.progress(
                                0.0,
                                text=f"Processed 0 of {total_sources} sources",
                            )
                            for upload in uploads or []:
                                try:
                                    count = ingest_file(
                                        vector_store,
                                        upload.name,
                                        upload.getvalue(),
                                    )
                                    if count:
                                        indexed_sources += 1
                                        indexed_chunks += count
                                        st.write(
                                            f"✓ {upload.name}: indexed {count} chunks."
                                        )
                                    else:
                                        st.write(
                                            f"↷ {upload.name}: already indexed."
                                        )
                                except (
                                    OSError,
                                    RuntimeError,
                                    UnicodeError,
                                    ValueError,
                                ) as exc:
                                    has_errors = True
                                    failed_sources += 1
                                    st.error(f"{upload.name}: {exc}")
                                finally:
                                    processed_sources += 1
                                    progress.progress(
                                        processed_sources / total_sources,
                                        text=(
                                            f"Processed {processed_sources} "
                                            f"of {total_sources} sources"
                                        ),
                                    )

                            for url in submitted_urls:
                                try:
                                    count = ingest_website(
                                        vector_store,
                                        url,
                                        crawl_same_domain=crawl_same_domain,
                                        max_pages=int(crawl_page_limit),
                                    )
                                    if count:
                                        indexed_sources += 1
                                        indexed_chunks += count
                                        st.write(f"✓ {url}: indexed {count} chunks.")
                                    else:
                                        st.write(f"↷ {url}: already indexed.")
                                except (
                                    OSError,
                                    requests.RequestException,
                                    RuntimeError,
                                    ValueError,
                                ) as exc:
                                    has_errors = True
                                    failed_sources += 1
                                    st.error(f"{url}: {exc}")
                                finally:
                                    processed_sources += 1
                                    progress.progress(
                                        processed_sources / total_sources,
                                        text=(
                                            f"Processed {processed_sources} "
                                            f"of {total_sources} sources"
                                        ),
                                    )
                            status.update(
                                label=(
                                    "Ingestion finished with errors"
                                    if has_errors
                                    else "Ingestion complete"
                                ),
                                state="complete",
                                expanded=has_errors,
                            )
                        if has_errors:
                            st.warning(
                                f"Indexing finished with {failed_sources} error(s); "
                                f"added {indexed_chunks} chunks from "
                                f"{indexed_sources} source(s). See the details above."
                            )
                        elif indexed_chunks:
                            st.success(
                                f"Indexing complete: added {indexed_chunks} chunks "
                                f"from {indexed_sources} source(s)."
                            )
                        else:
                            st.success(
                                "Indexing complete. No new chunks were added; "
                                "the selected sources were already indexed."
                            )

            stats = get_index_statistics(vector_store)
            st.session_state["indexed_document_count"] = stats["document_count"]
            st.session_state["indexed_chunk_count"] = stats["chunk_count"]
            st.markdown(
                '<div class="section-kicker">Your index</div>',
                unsafe_allow_html=True,
            )
            st.caption(
                f'{stats["document_count"]} indexed documents · '
                f'{stats["chunk_count"]} chunks'
            )

            indexed_sources = stats["sources"]
            metadata_filter = None
            if not indexed_sources:
                st.info("Your index is empty. Add sources above to get started.")
            else:
                by_id = {
                    source["document_id"]: source for source in indexed_sources
                }
                for source in indexed_sources[:3]:
                    _render_source_card(source)
                if len(indexed_sources) > 3:
                    st.caption(
                        f"Showing 3 of {len(indexed_sources)} sources. "
                        "Open the indexed documents list to see all sources."
                    )

                with st.expander(
                    f"Indexed documents ({len(indexed_sources)})",
                    expanded=False,
                ):
                    for source in indexed_sources:
                        st.markdown(f"**{html.escape(source['source_name'])}**")
                        detail = f"{source['chunk_count']} chunks"
                        if source.get("page_numbers"):
                            detail += f" · {len(source['page_numbers'])} pages"
                        st.caption(detail)
                        if source.get("url"):
                            st.caption(source["url"])

                previous_selection = st.session_state.get("source_filter", [])
                valid_source_ids = set(by_id)
                if any(
                    document_id not in valid_source_ids
                    for document_id in previous_selection
                ):
                    st.session_state["source_filter"] = [
                        document_id
                        for document_id in previous_selection
                        if document_id in valid_source_ids
                    ]
                with st.expander("Search scope", expanded=False):
                    selected_ids = st.multiselect(
                        "Limit answers to",
                        options=list(by_id),
                        format_func=lambda document_id: _source_label(
                            by_id[document_id]
                        ),
                        help="Leave empty to search every indexed source.",
                        key="source_filter",
                    )
                metadata_filter = (
                    {"document_id": {"$in": selected_ids}}
                    if selected_ids
                    else None
                )

                with st.expander("Manage documents", expanded=False):
                    selected_document = st.selectbox(
                        "Select a document to remove",
                        options=list(by_id),
                        format_func=lambda document_id: _source_label(
                            by_id[document_id]
                        ),
                        label_visibility="collapsed",
                    )
                    if st.button(
                        "Delete document and chunks",
                        use_container_width=True,
                    ):
                        _confirm_delete(vector_store, by_id[selected_document])

            _render_ready_card()
            return metadata_filter, stats

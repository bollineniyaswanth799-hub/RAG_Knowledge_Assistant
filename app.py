"""Streamlit UI orchestration for AI Knowledge Assistant."""

import requests
import streamlit as st

from components.chat import (
    render_chat_history,
    render_empty_state,
    render_user_message,
)
from components.chrome import (
    render_hero,
    render_summary_cards,
    render_suggestion_cards,
    render_topbar,
)
from components.conversations import (
    initialize_conversation_state,
    render_conversation_controls,
)
from components.citations import render_citations
from components.resources import get_shared_vector_store
from components.sidebar import render_source_sidebar
from components.styles import apply_styles
from config.settings import settings
from generation.answer import GenerationError
from generation.pipeline import answer_question
from utils.conversation_store import save_messages

st.set_page_config(
    page_title="AI Knowledge Assistant",
    page_icon=":material/psychology:",
    layout="wide",
    initial_sidebar_state="auto",
)
apply_styles()
initialize_conversation_state()
gemini_status = (
    "needs_setup"
    if not settings.gemini_api_key
    else st.session_state.get("gemini_status", "configured")
)
topbar_placeholder = st.empty()
render_topbar(gemini_status, topbar_placeholder)
try:
    vector_store = get_shared_vector_store()
except (OSError, requests.RequestException, RuntimeError, ValueError) as exc:
    st.error(f"Unable to load the embedding model or knowledge index: {exc}")
    st.stop()

render_hero()
source_filter, index_stats = render_source_sidebar(vector_store)
render_summary_cards(index_stats, "Ready")
if not st.session_state.get("indexed_chunk_count", 0):
    has_pending_sources = bool(
        st.session_state.get("source_uploads")
        or st.session_state.get("source_urls", "").strip()
    )
    if has_pending_sources:
        body = (
            "Uploaded files and URLs are not searchable until indexed. "
            "Click **Index selected sources** in the sidebar before asking a question."
        )
    else:
        body = (
            "There are no indexed source chunks yet. Add a document or website in "
            "the sidebar, then click **Index selected sources**."
        )
    st.warning(body, title="No indexed content")
if not settings.gemini_api_key:
    st.warning(
        "Gemini is not configured. Add your key to the project's local `.env` file "
        "as `GEMINI_API_KEY`, then restart Streamlit. Do not paste it into chat.",
        title="Gemini setup required",
    )
render_conversation_controls()
suggested_question = None
if not st.session_state.messages:
    suggested_question = render_suggestion_cards()
    render_empty_state()
render_chat_history(
    st.session_state.messages,
    st.session_state.conversation_id,
)

question = st.chat_input(
    "Ask a question about your knowledge sources...",
    key="knowledge_question",
)
if question is None:
    question = suggested_question
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    save_messages(st.session_state.conversation_id, st.session_state.messages)
    message_index = len(st.session_state.messages) - 1
    render_user_message(
        question,
        f"{st.session_state.conversation_id}_{message_index}",
    )

    try:
        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            with st.spinner("Searching sources and preparing a grounded answer..."):
                result = answer_question(
                    question,
                    st.session_state.messages[:-1],
                    vector_store,
                    metadata_filter=source_filter,
                )
            if result.sources:
                st.session_state["gemini_status"] = "verified"
                render_topbar("verified", topbar_placeholder)
            response_key = (
                f"{st.session_state.conversation_id}_{message_index + 1}"
            )
            with st.container(key=f"assistant_response_{response_key}"):
                st.markdown(result.answer)
                if result.citation_warning:
                    st.warning(result.citation_warning, title="Citation note")
                render_citations(result.citations, response_key)
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": result.answer,
                "citations": result.citations,
                "sources": result.sources,
                "citation_warning": result.citation_warning,
            }
        )
        save_messages(st.session_state.conversation_id, st.session_state.messages)
    except (GenerationError, OSError, RuntimeError, ValueError) as exc:
        if isinstance(exc, GenerationError) and settings.gemini_api_key:
            st.session_state["gemini_status"] = "request_failed"
            render_topbar("request_failed", topbar_placeholder)
        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            st.error(str(exc))

"""Branded application header and workspace hero."""

from typing import Any

import streamlit as st


BRAIN_ICON = """
<svg viewBox="0 0 64 64" aria-hidden="true" focusable="false">
  <path d="M31.8 11.5c-2.4-5.3-10.2-5.1-12.1.5-5.7-.4-9.3 5.2-7.2 10.1-5.2 3.4-4.1 11.3.8 13.1-2.4 5.4 1.5 11.3 7 11.3.8 5.7 7.5 8.5 11.5 4.1V11.5Z"/>
  <path d="M32.2 11.5c2.4-5.3 10.2-5.1 12.1.5 5.7-.4 9.3 5.2 7.2 10.1 5.2 3.4 4.1 11.3-.8 13.1 2.4 5.4-1.5 11.3-7 11.3-.8 5.7-7.5 8.5-11.5 4.1V11.5Z"/>
  <path d="M22 17.5c4.3 0 5.3 3.4 5.3 6.4 0 2.6-2 4.5-4.8 4.5-3.1 0-5.1 2.1-5.1 5.2M20.2 45.7c.5-4.4 3.5-6 7.2-6 3.4 0 4.6-2.7 4.6-5.2M42 17.5c-4.3 0-5.3 3.4-5.3 6.4 0 2.6 2 4.5 4.8 4.5 3.1 0 5.1 2.1 5.1 5.2M43.8 45.7c-.5-4.4-3.5-6-7.2-6-3.4 0-4.6-2.7-4.6-5.2"/>
</svg>
"""


SUGGESTIONS = (
    (
        "explain",
        "Explain a concept",
        "Clarify an idea from your sources",
        "Explain the key concepts in my knowledge sources.",
    ),
    (
        "compare",
        "Compare topics",
        "Find similarities and differences",
        "Compare the main topics covered in my knowledge sources.",
    ),
    (
        "summarize",
        "Summarize documents",
        "Get the important points",
        "Summarize the key points across my knowledge sources.",
    ),
    (
        "practice",
        "Generate practice questions",
        "Test your understanding",
        "Generate practice questions from my knowledge sources.",
    ),
)


def render_topbar(gemini_status: str, container: Any | None = None) -> None:
    """Render the full-width product bar without changing Streamlit navigation."""
    status_text, status_class = {
        "verified": ("Gemini connected", "is-ready"),
        "request_failed": ("Gemini request failed", "is-unavailable"),
        "configured": ("Gemini key configured", "is-configured"),
        "needs_setup": ("Gemini setup required", "needs-setup"),
    }.get(gemini_status, ("Gemini setup required", "needs-setup"))
    render = container.markdown if container is not None else st.markdown
    render(
        f"""
        <header class="assistant-topbar">
            <div class="topbar-brand">
                <span class="topbar-mark">{BRAIN_ICON}</span>
                <strong>AI Knowledge Assistant</strong>
            </div>
            <span class="topbar-divider" aria-hidden="true"></span>
            <p class="topbar-description">Your intelligent assistant for documents and knowledge sources</p>
            <div class="topbar-account">
                <span class="gemini-status {status_class}">
                    <span class="status-dot" aria-hidden="true"></span>{status_text}
                </span>
                <span class="account-mark" aria-label="Account">
                    <span class="account-head" aria-hidden="true"></span>
                    <span class="account-shoulders" aria-hidden="true"></span>
                </span>
            </div>
        </header>
        <div class="assistant-topbar-spacer" aria-hidden="true"></div>
        """,
        unsafe_allow_html=True,
    )


def render_hero() -> None:
    """Show a compact welcome banner above the knowledge workspace."""
    st.markdown(
        f"""
        <section class="assistant-hero" aria-labelledby="assistant-hero-title">
            <div class="hero-copy">
                <h1 id="assistant-hero-title">What would you like to explore?</h1>
                <p>Ask questions across your documents and connected knowledge sources.</p>
            </div>
            <span class="hero-accent" aria-hidden="true"></span>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_summary_cards(index_stats: dict, vector_status: str) -> None:
    """Display counts from the live index and its most recent successful read."""
    documents, chunks, database = st.columns(3)
    with documents:
        st.metric(
            "Documents indexed",
            index_stats["document_count"],
            border=True,
        )
    with chunks:
        st.metric(
            "Total chunks",
            index_stats["chunk_count"],
            border=True,
        )
    with database:
        st.metric(
            "Vector database",
            vector_status,
            border=True,
            help="Status reflects whether ChromaDB statistics were read successfully.",
        )


def render_suggestion_cards() -> str | None:
    """Render clickable starter questions and return the selected real prompt."""
    selected_question = None
    columns = st.columns(4)
    for column, (key, title, description, question) in zip(columns, SUGGESTIONS):
        if column.button(
            f"**{title}**\n\n{description}",
            key=f"suggestion_{key}",
            help=f"Ask: {question}",
            width="stretch",
            wrap=True,
        ):
            selected_question = question
    return selected_question

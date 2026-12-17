"""Chat history presentation."""

import streamlit as st

from components.citations import render_citations


def render_empty_state() -> None:
    st.markdown(
        """
        <div class="empty-chat-card">
            <span class="empty-chat-mark" aria-hidden="true">✦</span>
            <div>
                <p class="empty-chat-title">Ask your knowledge sources</p>
                <p class="empty-chat-copy">
                    Add documents or public websites in the sidebar, then ask a question.
                    Answers will be grounded in your indexed content.
                </p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_user_message(content: str, message_key: str) -> None:
    with st.chat_message("user", avatar=":material/person:"):
        with st.container(key=f"user_bubble_{message_key}"):
            st.markdown(content)


def render_assistant_message(
    content: str,
    citations: list[dict],
    message_key: str,
    citation_warning: str | None = None,
) -> None:
    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
        with st.container(key=f"assistant_response_{message_key}"):
            st.markdown(content)
            if citation_warning:
                st.warning(citation_warning, title="Citation note")
            render_citations(citations, message_key)


def render_chat_history(messages: list[dict], conversation_id: str) -> None:
    if not messages:
        return
    for message_index, message in enumerate(messages):
        role = message.get("role")
        if role not in {"user", "assistant"}:
            continue
        message_key = f"{conversation_id}_{message_index}"
        if role == "user":
            render_user_message(str(message.get("content", "")), message_key)
        else:
            render_assistant_message(
                str(message.get("content", "")),
                message.get("citations", []),
                message_key,
                message.get("citation_warning"),
            )

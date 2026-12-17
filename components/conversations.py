"""Conversation selection and history controls."""

from uuid import uuid4

import streamlit as st

from utils.conversation_store import (
    delete_conversation,
    list_conversations,
    load_messages,
)


def initialize_conversation_state() -> None:
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = uuid4().hex
        st.session_state.messages = []


def render_conversation_controls() -> None:
    with st.sidebar:
        st.divider()
        st.markdown('<div class="section-kicker">Conversations</div>', unsafe_allow_html=True)
        conversations = list_conversations(limit=100)
        titles = {
            item["id"]: f'{item["title"]} · {item["updated_at"][:16]}'
            for item in conversations
        }
        saved_ids = [item["id"] for item in conversations]
        options = [None] + saved_ids
        current_id = st.session_state.conversation_id
        selected_index = options.index(current_id) if current_id in options else 0

        selected = st.selectbox(
            "Recent conversations",
            options=options,
            index=selected_index,
            format_func=lambda value: (
                "New conversation" if value is None else titles.get(value, "Saved conversation")
            ),
            label_visibility="collapsed",
        )
        if selected is None and current_id in saved_ids:
            st.session_state.conversation_id = uuid4().hex
            st.session_state.messages = []
        elif selected is not None and selected != current_id:
            st.session_state.conversation_id = selected
            st.session_state.messages = load_messages(selected)

        left, right = st.columns(2)
        if left.button("New chat", use_container_width=True):
            st.session_state.conversation_id = uuid4().hex
            st.session_state.messages = []
            st.rerun()
        if right.button(
            "Clear chat",
            use_container_width=True,
            disabled=not st.session_state.messages,
        ):
            delete_conversation(st.session_state.conversation_id)
            st.session_state.conversation_id = uuid4().hex
            st.session_state.messages = []
            st.rerun()

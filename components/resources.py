"""Cached application resources for Streamlit reruns."""

import streamlit as st

from embeddings.provider import get_embedding_model
from vectorstore.chroma_store import get_vector_store


@st.cache_resource(show_spinner="Loading the embedding model and knowledge index...")
def get_shared_vector_store():
    return get_vector_store(get_embedding_model())

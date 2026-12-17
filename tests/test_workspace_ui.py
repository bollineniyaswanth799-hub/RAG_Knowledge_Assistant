from streamlit.testing.v1 import AppTest


def test_summary_cards_display_values_from_live_index_statistics():
    source = """
from components.chrome import render_summary_cards

render_summary_cards(
    {"document_count": 7, "chunk_count": 214, "sources": []},
    "Ready",
)
"""
    app = AppTest.from_string(source).run()

    assert not app.exception
    assert [metric.value for metric in app.metric] == ["7", "214", "Ready"]


def test_suggestion_card_returns_real_question_for_existing_chat_flow():
    source = """
import streamlit as st
from components.chrome import render_suggestion_cards

suggested_question = render_suggestion_cards()
question = st.chat_input("Ask a question")
if question is None:
    question = suggested_question
st.write(question or "")
"""
    app = AppTest.from_string(source).run()
    assert not app.exception

    app.button(key="suggestion_compare").click().run()

    assert not app.exception
    assert app.markdown[-1].value == (
        "Compare the main topics covered in my knowledge sources."
    )


def test_gemini_status_does_not_claim_connection_before_a_successful_request():
    source = """
from components.chrome import render_topbar

render_topbar("configured")
"""
    app = AppTest.from_string(source).run()

    assert not app.exception
    rendered_header = "\n".join(element.value for element in app.markdown)
    assert "Gemini key configured" in rendered_header
    assert "Gemini connected" not in rendered_header

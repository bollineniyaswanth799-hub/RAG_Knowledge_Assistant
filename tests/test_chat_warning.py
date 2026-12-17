from streamlit.testing.v1 import AppTest


def test_citation_warning_is_rendered_again_from_conversation_history():
    source = """
from components.chat import render_chat_history

render_chat_history(
    [{
        "role": "assistant",
        "content": "A source-grounded answer.",
        "citations": [],
        "citation_warning": "Some citations could not be verified.",
    }],
    "conversation",
)
"""
    app = AppTest.from_string(source).run()

    assert not app.exception
    assert app.warning[0].value == "Some citations could not be verified."

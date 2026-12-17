"""Structured answer schema shared by generation logic and provider adapters."""

ANSWER_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {
            "type": "string",
            "description": "A grounded Markdown answer with inline citations when evidence is available.",
        },
        "insufficient_evidence": {"type": "boolean"},
    },
    "required": ["answer", "insufficient_evidence"],
}

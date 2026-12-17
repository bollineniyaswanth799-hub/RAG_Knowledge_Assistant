"""Citation and expandable evidence rendering."""

import html

import streamlit as st


def render_citations(
    citations: list[dict],
    key_prefix: str,
) -> None:
    if not citations:
        return

    with st.expander(
        f"Sources & citations · {len(citations)}",
        expanded=False,
    ):
        for citation_index, citation in enumerate(citations):
            source_id = citation.get("id", "Source")
            label = (
                citation.get("label")
                or citation.get("source_name")
                or citation.get("source")
                or "Unknown source"
            )
            details = []
            if citation.get("file_type"):
                details.append(str(citation["file_type"]).upper())
            if citation.get("page_number") is not None:
                details.append(f"Page {citation['page_number']}")
            if citation.get("row_number") is not None:
                details.append(f"Row {citation['row_number']}")

            with st.container(border=True):
                st.markdown(
                    f'<div class="source-reference-title">'
                    f'[{html.escape(str(source_id))}] {html.escape(str(label))}'
                    "</div>",
                    unsafe_allow_html=True,
                )
                if details:
                    st.markdown(
                        f'<div class="source-reference-meta">'
                        f'{html.escape(" · ".join(details))}</div>',
                        unsafe_allow_html=True,
                    )

                if citation.get("url"):
                    st.link_button(
                        "Open website",
                        citation["url"],
                        key=f"{key_prefix}-source-{citation_index}",
                    )
                elif citation.get("source"):
                    st.markdown(
                        f'<div class="source-reference-meta">'
                        f'{html.escape(str(citation["source"]))}</div>',
                        unsafe_allow_html=True,
                    )

                passages = citation.get("supporting_passages", [])
                for passage in passages:
                    st.markdown(
                        '<div class="source-reference-meta">Supporting passage</div>'
                        f'<div class="supporting-passage">'
                        f'{html.escape(str(passage))}</div>',
                        unsafe_allow_html=True,
                    )

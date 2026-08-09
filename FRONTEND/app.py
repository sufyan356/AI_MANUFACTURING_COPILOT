"""
AI Manufacturing Decision Copilot
Streamlit Frontend
"""

import streamlit as st

from api import (
    check_backend_health,
    query_manufacturing,
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI Manufacturing Decision Copilot",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(
    """
<style>

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.main-title {
    font-size: 2.2rem;
    font-weight: 700;
    margin-bottom: 0.3rem;
}

.subtitle {
    font-size: 1rem;
    opacity: 0.7;
    margin-bottom: 1.8rem;
}

.section-title {
    font-size: 1.35rem;
    font-weight: 650;
    margin-top: 1.4rem;
    margin-bottom: 0.8rem;
}

.query-box {
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid rgba(128, 128, 128, 0.25);
    margin-bottom: 1rem;
}

.source-card {
    padding: 1rem;
    border-radius: 10px;
    border: 1px solid rgba(128, 128, 128, 0.25);
    margin-bottom: 1rem;
}

</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# SESSION STATE
# ============================================================

if "query" not in st.session_state:
    st.session_state.query = ""

if "response" not in st.session_state:
    st.session_state.response = None


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🏭 Manufacturing Copilot")

    st.caption(
        "Evidence-grounded AI assistant for "
        "manufacturing and supplier analysis."
    )

    st.divider()

    # --------------------------------------------------------
    # BACKEND STATUS
    # --------------------------------------------------------

    st.subheader("System Status")

    backend_status = check_backend_health()

    if backend_status:

        st.success(
            "Backend Online",
            icon="🟢",
        )

    else:

        st.error(
            "Backend Offline",
            icon="🔴",
        )

    st.caption(
        "FastAPI: http://127.0.0.1:8000"
    )

    st.divider()

    # --------------------------------------------------------
    # EXAMPLE QUESTIONS
    # --------------------------------------------------------

    st.subheader("Example Questions")

    example_questions = [
        "Which suppliers have ISO certification?",
        "Which suppliers have low defect rates?",
        "Which suppliers have certification gaps?",
        "Compare the strongest suppliers.",
    ]

    for example in example_questions:

        if st.button(
            example,
            use_container_width=True,
        ):

            st.session_state.query = example
            st.session_state.response = None

            st.rerun()


# ============================================================
# MAIN HEADER
# ============================================================

st.markdown(
    '<div class="main-title">🏭 AI Manufacturing Decision Copilot</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
<div class="subtitle">
Ask natural-language questions about suppliers,
certifications, quality, and manufacturing evidence.
</div>
""",
    unsafe_allow_html=True,
)


# ============================================================
# QUERY INPUT
# ============================================================

st.markdown(
    '<div class="section-title">Ask your manufacturing question</div>',
    unsafe_allow_html=True,
)

query = st.text_area(
    "Manufacturing query",
    value=st.session_state.query,
    placeholder=(
        "Example: Which suppliers have ISO certification "
        "and low defect rates?"
    ),
    height=120,
    label_visibility="collapsed",
)


# ============================================================
# BUTTONS
# ============================================================

button_col1, button_col2, button_col3 = st.columns(
    [1.2, 1.2, 5]
)


with button_col1:

    analyze_clicked = st.button(
        "🔍 Analyze",
        type="primary",
        use_container_width=True,
    )


with button_col2:

    clear_clicked = st.button(
        "Clear",
        use_container_width=True,
    )


# ============================================================
# CLEAR BUTTON
# ============================================================

if clear_clicked:

    st.session_state.query = ""
    st.session_state.response = None

    st.rerun()


# ============================================================
# ANALYZE QUERY
# ============================================================

if analyze_clicked:

    cleaned_query = query.strip()

    if not cleaned_query:

        st.warning(
            "Please enter a manufacturing question."
        )

    else:

        st.session_state.query = cleaned_query

        with st.spinner(
            "Retrieving evidence and generating grounded answer..."
        ):

            try:

                result = query_manufacturing(
                    cleaned_query
                )

                st.session_state.response = result

            except RuntimeError as exc:

                st.error(
                    str(exc)
                )


# ============================================================
# RESPONSE
# ============================================================

result = st.session_state.response


if result:

    st.divider()

    # ========================================================
    # QUERY
    # ========================================================

    st.markdown(
        '<div class="section-title">🔎 Query</div>',
        unsafe_allow_html=True,
    )

    user_query = result.get(
        "query",
        st.session_state.query,
    )

    with st.container(border=True):

        st.markdown(user_query)


    # ========================================================
    # AI ANSWER
    # ========================================================

    st.markdown(
        '<div class="section-title">🤖 Answer</div>',
        unsafe_allow_html=True,
    )

    answer = result.get(
        "answer",
        "No answer returned.",
    )

    with st.container(border=True):

        st.markdown(answer)


    # ========================================================
    # SUPPLIERS / SOURCES
    # ========================================================

    st.markdown(
        '<div class="section-title">📚 Sources</div>',
        unsafe_allow_html=True,
    )

    sources = result.get(
        "sources",
        [],
    )


    if sources:

        for source in sources:

            supplier_name = source.get(
                "supplier_name",
                "Unknown Supplier",
            )

            file_name = source.get(
                "file_name",
                "Unknown file",
            )

            page = source.get(
                "page",
                "N/A",
            )

            # ------------------------------------------------
            # SOURCE CARD
            # ------------------------------------------------

            with st.container(border=True):

                st.markdown(
                    f"### 🏭 {supplier_name}"
                )

                st.markdown(
                    "**📄 File Name**"
                )

                st.code(
                    file_name,
                    language="text",
                )

                st.markdown(
                    f"**📑 Page:** {page}"
                )

    else:

        st.info(
            "No evidence sources were returned by the backend."
        )


# ============================================================
# EMPTY STATE
# ============================================================

else:

    st.divider()

    st.markdown(
        '<div class="section-title">💡 What can I ask?</div>',
        unsafe_allow_html=True,
    )

    example_col1, example_col2 = st.columns(2)

    with example_col1:

        st.info(
            "🏆 **Supplier Analysis**\n\n"
            "Which suppliers have ISO certification?"
        )

        st.info(
            "📉 **Quality Analysis**\n\n"
            "Which suppliers have low defect rates?"
        )

    with example_col2:

        st.info(
            "⚠️ **Risk Analysis**\n\n"
            "Which suppliers have certification gaps?"
        )

        st.info(
            "⚖️ **Supplier Comparison**\n\n"
            "Compare the strongest suppliers."
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "AI Manufacturing Decision Copilot • "
    "Hybrid RAG • BM25 • Pinecone • "
    "Cross-Encoder • Groq"
)
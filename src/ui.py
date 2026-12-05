"""Streamlit workspace view. Domain state lives in src.workspace."""
import logging
from pathlib import Path

import streamlit as st

from config import GROQ_API_KEY, MAX_DOCUMENTS, MAX_FILE_SIZE_MB, SAMPLE_DOCS_DIR, SUPPORTED_TYPES
from src.document_loader import NoExtractableTextError
from src.presentation import evidence_report, source_label
from src.workspace import Exchange, Mode, Request, Upload, Workspace

logger = logging.getLogger(__name__)


def hero(workspace: Workspace) -> None:
    stylesheet = Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")
    st.html(f"<style>{stylesheet}</style>")
    status = "WORKSPACE READY" if workspace.index else "DOCUMENT INTELLIGENCE"
    st.html(f'<div class="dq-hero"><div class="dq-kicker">{status}</div>'
            '<h1>DocuQuery</h1><p>Find the answer. See the evidence.</p></div>')


def error_message(exc: Exception, *, phase: str) -> None:
    if isinstance(exc, (ValueError, NoExtractableTextError)):
        message = str(exc) if isinstance(exc, NoExtractableTextError) or phase == "upload" else (
            "Check the selection and try again."
        )
        st.warning(message)
    else:
        logger.warning("%s failed (%s)", phase, type(exc).__name__)
        st.error("Could not complete this step. Check the files or try again in local evidence mode.")


def source_controls(workspace: Workspace) -> None:
    with st.sidebar:
        st.subheader("Source library")
        st.caption(f"Up to {MAX_DOCUMENTS} files · {MAX_FILE_SIZE_MB} MB each · PDF, DOCX, TXT, MD")
        uploaded = st.file_uploader("Source documents", type=SUPPORTED_TYPES, accept_multiple_files=True)
        offline = st.checkbox("Use offline word matching", value=True,
                              help="Turn off to use MiniLM semantic matching. It requires optional dependencies and a model download.")
        if st.button("Index workspace", type="primary", disabled=not uploaded, use_container_width=True):
            try:
                if len(uploaded) > MAX_DOCUMENTS or any(f.size > MAX_FILE_SIZE_MB * 1024 * 1024 for f in uploaded):
                    st.warning("The selection exceeds the workspace file or size limit.")
                else:
                    with st.spinner("Indexing your documents…"):
                        workspace.load_uploads((Upload(f.name, f.getvalue()) for f in uploaded), offline=offline)
                    st.success("Workspace indexed.")
            except Exception as exc:
                error_message(exc, phase="upload")
        if st.button("Load comparison demo", use_container_width=True):
            try:
                with st.spinner("Loading the sample documents…"):
                    workspace.replace(sorted((SAMPLE_DOCS_DIR / "compare").glob("*.txt")), offline=True)
            except Exception as exc:
                error_message(exc, phase="demo")
        if st.button("Clear workspace and chat", disabled=workspace.index is None, use_container_width=True):
            workspace.clear()
        if workspace.documents:
            st.divider()
            st.caption("INDEXED FILES")
            for name in workspace.documents:
                st.text(name)
        st.divider()
        st.caption("Evidence search stays local. Groq receives your question and retrieved excerpts only when you choose Groq answer. Use non-sensitive files.")


def render_exchange(exchange: Exchange) -> None:
    with st.chat_message("user"):
        st.text(exchange.request.question)
    with st.chat_message("assistant"):
        st.caption(exchange.request.mode.value)
        if exchange.request.mode is Mode.GENERATE:
            st.write(exchange.answer)
        else:
            st.text(exchange.answer)
        if exchange.sources:
            with st.expander(f"Retrieved passages ({len(exchange.sources)})", expanded=exchange.request.mode is not Mode.GENERATE):
                st.caption("Check whether the passages support the answer.")
                cols = st.columns(2) if exchange.request.mode is Mode.COMPARE else None
                for rank, source in enumerate(exchange.sources, 1):
                    host = cols[(rank - 1) % 2] if cols else st
                    with host.container(border=True):
                        st.caption(f"SOURCE {rank}")
                        st.text(source_label(source))
                        st.text(source["content"])


def render() -> None:
    if "workspace" not in st.session_state:
        st.session_state.workspace = Workspace()
    workspace: Workspace = st.session_state.workspace
    source_controls(workspace)
    hero(workspace)
    if workspace.index is None:
        with st.container(border=True):
            st.subheader("Start with a document")
            st.write("Upload files in the sidebar, or load the sample workspace to compare two rollout plans.")
            st.caption("Example question: When does each rollout launch?")
        return

    info = workspace.index.info
    columns = st.columns(4)
    for column, label, value in zip(columns, ("Indexed chunks", "Documents", "Characters", "Index time"),
                                    (info["total_chunks"], len(workspace.documents), f"{info['total_characters']:,}",
                                     f"{workspace.index.elapsed_seconds:.2f}s")):
        column.metric(label, value, border=True)
    st.caption(f"Retrieval engine: {workspace.retrieval_label}")
    query_tab, about_tab = st.tabs(["Ask & compare", "How it works"])
    with about_tab:
        st.subheader("From document to evidence")
        st.write("DocuQuery extracts text, splits it into chunks, and stores their representations in an in-memory Chroma collection. Your question retrieves matching chunks. Optional Groq generation uses those chunks as context.")
        st.caption("Scanned PDFs need OCR before upload. Answers or retrieved passages can still be incomplete or wrong.")
    with query_tab:
        source = None
        comparison = ()
        with st.container(border=True):
            st.subheader("Query settings")
            options = [Mode.EVIDENCE]
            if len(workspace.documents) >= 2:
                options.append(Mode.COMPARE)
            if GROQ_API_KEY:
                options.append(Mode.GENERATE)
            mode = st.radio("Mode", options, format_func=lambda item: item.value, horizontal=True)
            if mode is Mode.COMPARE:
                comparison = tuple(st.multiselect("Choose two files", workspace.documents, max_selections=2))
                st.caption("One passage per selected file. No generated answer.")
            else:
                source = st.selectbox("Search scope", [None, *workspace.documents],
                                      format_func=lambda name: name or "All indexed documents")
                if mode is Mode.GENERATE:
                    st.warning("Your question and retrieved excerpts will be sent to Groq.")
        for exchange in workspace.history:
            render_exchange(exchange)
        if not workspace.history:
            st.caption("Ask a question below. Each result shows the passages it retrieved.")
        question = st.chat_input("Ask a question about your documents",
                                 disabled=mode is Mode.COMPARE and len(comparison) != 2)
        if question and question.strip():
            try:
                with st.spinner("Retrieving relevant passages…"):
                    exchange = workspace.run(Request(question.strip(), mode, source, comparison),
                                             allow_generation=mode is Mode.GENERATE and bool(GROQ_API_KEY))
                render_exchange(exchange)
            except Exception as exc:
                error_message(exc, phase="query")
        if workspace.history:
            st.download_button("Download evidence report", evidence_report(workspace.history),
                               file_name="docuquery-evidence.txt", mime="text/plain",
                               help="Includes questions and retrieved text. Review before sharing.")

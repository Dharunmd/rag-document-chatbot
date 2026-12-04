import logging
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st

from config import APP_NAME, APP_TAGLINE, GROQ_API_KEY, MAX_DOCUMENTS, MAX_FILE_SIZE_MB, SAMPLE_DOCS_DIR, SUPPORTED_TYPES
from src.document_loader import NoExtractableTextError
from src.lexical_embeddings import LexicalEmbeddings
from src.pipeline import ask_document, compare_document_evidence, index_documents, search_documents

logger = logging.getLogger(__name__)
st.set_page_config(page_title=APP_NAME, page_icon="📄", layout="wide")
st.title(APP_NAME)
st.caption(APP_TAGLINE)
st.write("Ask questions across documents and inspect the passages sent to the model.")

for key, value in {"messages": [], "index": None}.items():
    if key not in st.session_state:
        st.session_state[key] = value


def set_documents(paths, *, offline):
    embeddings = LexicalEmbeddings() if offline else None
    new_index = index_documents([str(path) for path in paths], embeddings=embeddings)
    new_index.info["retrieval_mode"] = "Offline word matching" if offline else "MiniLM semantic search"
    old_index = st.session_state.index
    st.session_state.index = new_index
    st.session_state.messages = []
    if old_index is not None:
        old_index.close()


def render_sources(sources, *, expanded=False):
    if not sources:
        return
    with st.expander("Retrieved passages", expanded=expanded):
        st.caption("These passages came from retrieval. If an answer was generated, check that they support it.")
        for source in sources:
            metadata = source["metadata"]
            label = str(metadata.get("source", "Document"))
            page = metadata.get("page")
            if isinstance(page, int):
                label += f" · page {page + 1}"
            if metadata.get("chunk_id") is not None:
                label += f" · chunk {metadata['chunk_id']}"
            st.text(label)
            st.text(source["content"])


with st.sidebar:
    st.caption("Use non-sensitive documents. Retrieved excerpts and your question are sent to Groq.")
    offline = st.checkbox("Use offline word matching", value=True,
                          help="Uncheck to use MiniLM semantic embeddings; first use downloads the model.")
    uploaded = st.file_uploader(
        f"Upload up to {MAX_DOCUMENTS} documents", type=SUPPORTED_TYPES, accept_multiple_files=True
    )
    if st.button("Index workspace", disabled=not uploaded):
        names = [Path(file.name).name for file in uploaded]
        if len(uploaded) > MAX_DOCUMENTS:
            st.error(f"Select at most {MAX_DOCUMENTS} documents.")
        elif len({name.casefold() for name in names}) != len(names):
            st.error("Rename files with duplicate names before uploading.")
        elif any(file.size > MAX_FILE_SIZE_MB * 1024 * 1024 for file in uploaded):
            st.error(f"Each file must be at most {MAX_FILE_SIZE_MB} MB.")
        else:
            try:
                with TemporaryDirectory() as temp:
                    paths = []
                    for submission, name in zip(uploaded, names):
                        path = Path(temp) / name
                        path.write_bytes(submission.getbuffer())
                        paths.append(path)
                    with st.spinner("Indexing workspace..."):
                        set_documents(paths, offline=offline)
            except NoExtractableTextError as exc:
                st.warning(str(exc))
            except Exception as exc:
                logger.warning("Indexing failed: %s", type(exc).__name__)
                st.error("Could not index the workspace. Check that every file contains readable text.")

    if st.button("Load comparison demo"):
        try:
            with st.spinner("Indexing demo..."):
                set_documents(sorted((SAMPLE_DOCS_DIR / "compare").glob("*.txt")), offline=offline)
        except Exception as exc:
            logger.warning("Demo indexing failed: %s", type(exc).__name__)
            st.error("Could not index the demo. Check model download access, then retry.")

    if st.button("Clear workspace and chat", disabled=st.session_state.index is None):
        st.session_state.index.close()
        st.session_state.index = None
        st.session_state.messages = []

    if not GROQ_API_KEY:
        st.info("Evidence search works without an API key. Set GROQ_API_KEY to enable generated answers.")

index = st.session_state.index
if index is not None:
    info = index.info
    st.caption("Workspace: " + ", ".join(info["documents"]))
    st.caption("Retrieval: " + info["retrieval_mode"])
    cols = st.columns(3)
    cols[0].metric("Chunks", info["total_chunks"])
    cols[1].metric("Indexed characters", f"{info['total_characters']:,}")
    cols[2].metric("Index time", f"{index.elapsed_seconds:.2f}s")

source = None
comparison = []
compare = False
generate = False
if index is not None:
    compare = len(info["documents"]) >= 2 and st.checkbox("Compare exactly two files")
    if compare:
        comparison = st.multiselect("Choose two files", info["documents"], max_selections=2)
        st.caption("Comparison mode returns the top passage from each selected file without generating an answer.")
    else:
        source = st.selectbox(
            "Search scope",
            [None, *index.info["documents"]],
            format_func=lambda name: "All indexed documents" if name is None else name,
        )
        generate = st.checkbox("Generate a Groq answer", value=bool(GROQ_API_KEY), disabled=not GROQ_API_KEY)
    if not generate and not compare:
        st.caption("Evidence mode ranks passages locally. It does not generate an answer.")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        render_sources(message.get("sources", []), expanded=message.get("evidence_only", False))

question = st.chat_input(
    "Ask a question about the document",
    disabled=index is None or (compare and len(comparison) != 2),
)
if question and question.strip():
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Looking up passages..."):
                if generate:
                    result = ask_document(question, index, source)
                    answer, sources = result.answer, result.sources
                else:
                    if compare:
                        sources = compare_document_evidence(question, index, *comparison)
                        answer = "Comparison evidence: top passage from each selected file."
                    else:
                        sources = search_documents(question, index, source)
                        answer = (
                            "Ranked passages (not a generated answer)."
                            if sources else "No passages were returned."
                        )
        except Exception as exc:
            logger.warning("Question failed: %s", type(exc).__name__)
            st.error(
                "Could not answer. Check your Groq key and network."
                if generate else "Could not retrieve passages. Try clearing and re-indexing the workspace."
            )
        else:
            st.markdown(answer)
            render_sources(sources, expanded=not generate)
            st.session_state.messages.append(
                {"role": "assistant", "content": answer, "sources": sources, "evidence_only": not generate}
            )

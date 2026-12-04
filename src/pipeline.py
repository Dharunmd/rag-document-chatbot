"""Coordinate document loading, retrieval, and answer generation."""
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING

from config import MAX_DOCUMENTS
from src.document_loader import get_document_info, load_document

if TYPE_CHECKING:
    from langchain_chroma import Chroma


@dataclass
class IndexResult:
    info: dict
    elapsed_seconds: float
    _store: "Chroma | None" = field(repr=False)

    def close(self) -> None:
        """Release this index. Closing twice is safe."""
        if self._store is not None:
            self._store.delete_collection()
            self._store = None


@dataclass
class QueryResult:
    answer: str
    sources: list[dict] = field(default_factory=list)
    elapsed_seconds: float = 0.0


def index_document(file_path: str, *, embeddings=None) -> IndexResult:
    """Compatibility helper for indexing a single document."""
    return index_documents([file_path], embeddings=embeddings)


def index_documents(file_paths: list[str], *, embeddings=None) -> IndexResult:
    """Index a bounded workspace of documents, each with its own source metadata."""
    from src.vector_store import create_vector_store

    if not 1 <= len(file_paths) <= MAX_DOCUMENTS:
        raise ValueError(f"Choose between 1 and {MAX_DOCUMENTS} documents.")
    names = [Path(path).name for path in file_paths]
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError("Rename duplicate filenames before indexing.")
    start = perf_counter()
    chunks = []
    for path, name in zip(file_paths, names):
        for chunk in load_document(path):
            chunk.metadata["source"] = name
            chunks.append(chunk)
    info = get_document_info(chunks)
    info["documents"] = names
    store = create_vector_store(chunks, embeddings=embeddings)
    return IndexResult(info, perf_counter() - start, store)


def _require_index(question: str, index: IndexResult) -> None:
    if not question.strip():
        raise ValueError("Enter a question first.")
    if index._store is None:
        raise ValueError("This index was cleared. Load documents first.")


def _sources(docs: list) -> list[dict]:
    return [
        {"content": doc.page_content, "metadata": doc.metadata}
        for doc in docs
    ]


def search_documents(question: str, index: IndexResult, source: str | None = None) -> list[dict]:
    """Return ranked evidence without contacting the generation provider."""
    from src.retriever import get_retriever

    _require_index(question, index)
    if source is not None and source not in index.info["documents"]:
        raise ValueError("Choose a source from the active workspace.")
    return _sources(get_retriever(index._store, source).invoke(question))


def compare_document_evidence(
    question: str, index: IndexResult, first: str, second: str
) -> list[dict]:
    """Retrieve a passage per selected file so one cannot crowd out the other."""
    if first == second:
        raise ValueError("Select two different files to compare.")
    matches = []
    for source in (first, second):
        passages = search_documents(question, index, source)
        if passages:
            matches.append(passages[0])
    return matches


def ask_document(question: str, index: IndexResult, source: str | None = None) -> QueryResult:
    """Ask a question using only the caller's active document."""
    from src.llm_chain import create_qa_chain
    from src.retriever import get_retriever

    _require_index(question, index)
    if source is not None and source not in index.info["documents"]:
        raise ValueError("Choose a source from the active workspace.")
    start = perf_counter()
    chain = create_qa_chain(get_retriever(index._store, source))
    response = chain.invoke({"query": question})
    sources = _sources(response.get("source_documents", []))
    return QueryResult(response["result"], sources, perf_counter() - start)

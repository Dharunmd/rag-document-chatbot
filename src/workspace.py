"""Session-scoped use cases. No Streamlit dependency."""
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable

from config import MAX_DOCUMENTS, MAX_FILE_SIZE_MB, SUPPORTED_TYPES
from src.lexical_embeddings import LexicalEmbeddings
from src.pipeline import IndexResult, ask_document, compare_document_evidence, index_documents, search_documents


class Mode(str, Enum):
    EVIDENCE = "Evidence search"
    COMPARE = "Compare two files"
    GENERATE = "Groq answer"


@dataclass(frozen=True)
class Request:
    question: str
    mode: Mode = Mode.EVIDENCE
    source: str | None = None
    comparison: tuple[str, ...] = ()


@dataclass(frozen=True)
class Exchange:
    request: Request
    answer: str
    sources: list[dict]


@dataclass(frozen=True)
class Upload:
    name: str
    data: bytes


@dataclass
class Workspace:
    index: IndexResult | None = None
    retrieval_label: str = ""
    history: list[Exchange] = field(default_factory=list)

    @property
    def documents(self) -> list[str]:
        return list(self.index.info["documents"]) if self.index else []

    def replace(self, paths: Iterable[Path], *, offline: bool) -> None:
        # Build first. An invalid replacement must leave the current workspace intact.
        new = index_documents([str(path) for path in paths], embeddings=LexicalEmbeddings() if offline else None)
        previous = self.index
        self.index = new
        self.retrieval_label = "Local word matching" if offline else "MiniLM semantic search"
        self.history.clear()
        if previous is not None:
            previous.close()

    def load_uploads(self, files: Iterable[Upload], *, offline: bool) -> None:
        items = list(files)
        if not 1 <= len(items) <= MAX_DOCUMENTS:
            raise ValueError(f"Select between 1 and {MAX_DOCUMENTS} documents.")
        names = []
        for item in items:
            name = item.name.replace(chr(92), "/").split("/")[-1].strip()
            if not name or Path(name).suffix.lower().lstrip(".") not in SUPPORTED_TYPES:
                raise ValueError("Choose a supported PDF, DOCX, TXT or MD file.")
            if not item.data or len(item.data) > MAX_FILE_SIZE_MB * 1024 * 1024:
                raise ValueError(f"Each file must be nonempty and at most {MAX_FILE_SIZE_MB} MB.")
            names.append(name)
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("Rename files with duplicate names before uploading.")
        with TemporaryDirectory(prefix="docuquery-") as folder:
            paths = []
            for item, name in zip(items, names):
                path = Path(folder) / name
                path.write_bytes(item.data)
                paths.append(path)
            self.replace(paths, offline=offline)

    def clear(self) -> None:
        if self.index is not None:
            self.index.close()
        self.index = None
        self.retrieval_label = ""
        self.history.clear()

    def run(self, request: Request, *, allow_generation: bool = False) -> Exchange:
        if self.index is None:
            raise ValueError("Index documents before asking a question.")
        if not request.question.strip():
            raise ValueError("Enter a question first.")
        if request.mode is Mode.COMPARE:
            if len(request.comparison) != 2:
                raise ValueError("Choose exactly two files.")
            sources = compare_document_evidence(request.question, self.index, *request.comparison)
            answer = "Top retrieved passage from each selected file."
        elif request.mode is Mode.GENERATE:
            if not allow_generation:
                raise ValueError("Enable Groq generation explicitly before sending excerpts.")
            result = ask_document(request.question, self.index, request.source)
            sources, answer = result.sources, result.answer
        else:
            sources = search_documents(request.question, self.index, request.source)
            answer = "Ranked passages, not a generated answer." if sources else "No passages were returned."
        exchange = Exchange(request, answer, sources)
        self.history.append(exchange)
        return exchange

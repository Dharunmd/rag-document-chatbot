"""Exercise real Chroma retrieval with deterministic embeddings and no API key."""

import os

import pytest
from langchain_core.embeddings import Embeddings

from config import GROQ_API_KEY, SAMPLE_DOCS_DIR
from src import llm_chain
from src.pipeline import ask_document, index_document


class ConstantEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [[1.0, 0.0, 0.0] for _ in texts]

    def embed_query(self, text):
        return [1.0, 0.0, 0.0]


def test_document_indexes_are_independent(tmp_path, monkeypatch):
    class EchoChain:
        def __init__(self, retriever):
            self.retriever = retriever

        def invoke(self, request):
            docs = self.retriever.invoke(request["query"])
            return {"result": docs[0].page_content, "source_documents": docs}

    monkeypatch.setattr(llm_chain, "create_qa_chain", EchoChain)
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    first.write_text("The launch is on Monday.", encoding="utf-8")
    second.write_text("The launch is on Friday.", encoding="utf-8")
    a = index_document(str(first), embeddings=ConstantEmbeddings())
    b = index_document(str(second), embeddings=ConstantEmbeddings())
    try:
        question = "When is the launch?"
        result = ask_document(question, a)
        assert result.answer == "The launch is on Monday."
        assert result.sources[0]["metadata"]["source"] == "first.txt"
        assert ask_document(question, b).answer == "The launch is on Friday."
        a.close()
        with pytest.raises(ValueError, match="cleared"):
            ask_document(question, a)
        assert ask_document(question, b).answer == "The launch is on Friday."
    finally:
        a.close()
        b.close()


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1" or not GROQ_API_KEY,
    reason="Set RUN_LIVE_TESTS=1 and GROQ_API_KEY for the live smoke test",
)
def test_index_and_ask_sample_document():
    index = index_document(str(SAMPLE_DOCS_DIR / "project_report_sample.txt"))
    try:
        result = ask_document("What embedding model is used in this project?", index)
        assert result.answer.strip()
        assert result.sources
    finally:
        index.close()


def test_scope_filters_multi_document_workspace(tmp_path):
    from src.lexical_embeddings import LexicalEmbeddings
    from src.pipeline import index_documents, search_documents

    a = tmp_path / "april.txt"
    b = tmp_path / "may.txt"
    a.write_text("April launch: April 18.", encoding="utf-8")
    b.write_text("May launch: May 6.", encoding="utf-8")
    index = index_documents([str(a), str(b)], embeddings=LexicalEmbeddings())
    try:
        all_results = search_documents("What are the launch dates?", index)
        assert {r["metadata"]["source"] for r in all_results} == {"april.txt", "may.txt"}
        scoped = search_documents("What are the launch dates?", index, "may.txt")
        assert [r["metadata"]["source"] for r in scoped] == ["may.txt"]
        with pytest.raises(ValueError, match="active workspace"):
            search_documents("What are the launch dates?", index, "unknown.txt")
    finally:
        index.close()


def test_duplicate_filenames_are_rejected(tmp_path):
    from src.pipeline import index_documents

    with pytest.raises(ValueError, match="duplicate filenames"):
        index_documents([str(tmp_path / "a" / "spec.txt"), str(tmp_path / "b" / "SPEC.txt")])


def test_generated_answer_chain_labels_retrieved_excerpts(monkeypatch):
    from langchain_core.documents import Document
    from langchain_core.language_models.fake import FakeListLLM
    from langchain_core.retrievers import BaseRetriever

    prompts = []

    class RecordingLLM(FakeListLLM):
        def _call(self, prompt, **kwargs):
            prompts.append(prompt)
            return super()._call(prompt, **kwargs)

    class DemoRetriever(BaseRetriever):
        def _get_relevant_documents(self, query, *, run_manager):
            return [Document(page_content="Launch May 6.",
                             metadata={"source": "may.txt", "chunk_id": 1})]

    import langchain_groq

    monkeypatch.setattr(llm_chain, "GROQ_API_KEY", "unused-in-test")
    monkeypatch.setattr(langchain_groq, "ChatGroq", lambda **kwargs: RecordingLLM(responses=["May 6 [may.txt#1]"]))
    result = llm_chain.create_qa_chain(DemoRetriever()).invoke({"query": "When?"})
    assert "[may.txt#1]\nLaunch May 6." in prompts[0]
    assert result["result"] == "May 6 [may.txt#1]"
    assert result["source_documents"][0].metadata["source"] == "may.txt"

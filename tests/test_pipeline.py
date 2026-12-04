"""Basic checks for the RAG pipeline modules."""

import os

import pytest

from config import SAMPLE_DOCS_DIR


def test_sample_document_exists():
    sample = SAMPLE_DOCS_DIR / "project_report_sample.txt"
    assert sample.exists(), "Sample document missing for demo mode"


def test_document_loader_splits_text():
    from src.document_loader import get_document_info, load_document

    sample = SAMPLE_DOCS_DIR / "project_report_sample.txt"
    chunks = load_document(str(sample))
    info = get_document_info(chunks)

    assert len(chunks) > 0
    assert info["total_chunks"] == len(chunks)
    assert info["total_characters"] > 0
    assert chunks[0].metadata.get("chunk_id") == 1


@pytest.mark.skipif(
    os.getenv("RUN_SLOW_TESTS") != "1",
    reason="Embedding model download is slow; set RUN_SLOW_TESTS=1 to run",
)
def test_embedding_model_loads():
    from src.embeddings import load_embedding_model

    model = load_embedding_model()
    vector = model.embed_query("retrieval augmented generation")
    assert len(vector) > 0


def test_empty_text_has_actionable_error(tmp_path):
    from src.document_loader import NoExtractableTextError, load_document

    document = tmp_path / "blank.txt"
    document.write_text("  \n", encoding="utf-8")
    with pytest.raises(NoExtractableTextError, match="No readable text"):
        load_document(str(document))


def test_image_only_pdf_has_actionable_error(tmp_path):
    from pypdf import PdfWriter
    from src.document_loader import NoExtractableTextError, load_document

    document = tmp_path / "no-text-layer.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(document)
    with pytest.raises(NoExtractableTextError, match="OCR"):
        load_document(str(document))

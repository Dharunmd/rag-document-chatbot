from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.presentation import evidence_report, source_label
from src.workspace import Mode, Request, Upload, Workspace


def test_failed_replacement_preserves_index_and_history(monkeypatch, tmp_path):
    old = SimpleNamespace(info={"documents": ["old.txt"]}, close=Mock())
    workspace = Workspace(index=old)
    evidence = [{"metadata": {"source": "old.txt"}, "content": "Evidence"}]
    monkeypatch.setattr("src.workspace.search_documents", Mock(return_value=evidence))
    result = workspace.run(Request("Question"))
    monkeypatch.setattr("src.workspace.index_documents", Mock(side_effect=ValueError("bad source")))
    with pytest.raises(ValueError):
        workspace.replace([tmp_path / "new.txt"], offline=True)
    assert workspace.index is old
    assert workspace.history == [result]
    old.close.assert_not_called()


def test_duplicate_upload_rejected_before_indexing(monkeypatch):
    build = Mock()
    monkeypatch.setattr("src.workspace.index_documents", build)
    with pytest.raises(ValueError, match="duplicate"):
        Workspace().load_uploads([Upload("notes.txt", b"a"), Upload("NOTES.txt", b"b")], offline=True)
    build.assert_not_called()


def test_generation_requires_explicit_permission(monkeypatch):
    generate = Mock()
    monkeypatch.setattr("src.workspace.ask_document", generate)
    workspace = Workspace(index=Mock())
    with pytest.raises(ValueError, match="explicitly"):
        workspace.run(Request("Question", Mode.GENERATE))
    assert not workspace.history
    generate.assert_not_called()


def test_evidence_export_preserves_scope_and_source():
    from src.workspace import Exchange

    evidence = {"metadata": {"source": "policy.pdf", "page": 1, "chunk_id": 3}, "content": "May 6"}
    exchange = Exchange(Request("When?", source="policy.pdf"), "Evidence", [evidence])
    assert source_label(evidence) == "policy.pdf · page 2 · chunk 3"
    output = evidence_report([exchange])
    assert "Scope: policy.pdf" in output and "May 6" in output

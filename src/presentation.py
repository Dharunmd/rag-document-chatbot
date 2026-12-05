"""Report formatting shared by the UI and local tools."""
from src.workspace import Exchange


def source_label(source: dict) -> str:
    meta = source.get("metadata", {})
    parts = [str(meta.get("source", "Document"))]
    if isinstance(meta.get("page"), int):
        parts.append(f"page {meta['page'] + 1}")
    if meta.get("chunk_id") is not None:
        parts.append(f"chunk {meta['chunk_id']}")
    return " · ".join(parts)


def evidence_report(exchanges: list[Exchange]) -> str:
    lines = ["DocuQuery | Workspace report", "", "Retrieved excerpts are evidence, not verified answers."]
    for exchange in exchanges:
        request = exchange.request
        scope = ", ".join(request.comparison) or request.source or "All indexed documents"
        lines.extend(("", f"Question: {request.question}", f"Mode: {request.mode.value}", f"Scope: {scope}", exchange.answer))
        for source in exchange.sources:
            lines.extend(("", source_label(source), source["content"]))
    return "\n".join(lines) + "\n"

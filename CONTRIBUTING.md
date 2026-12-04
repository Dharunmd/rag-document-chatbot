# Contributing to DocuQuery

Small fixes and reproducible bug reports are welcome. Do not submit API keys, user documents, screenshots with private data, or vector stores. Use a synthetic sample to demonstrate an issue.

1. Fork and clone the repo. Follow the [README setup](README.md#start-here).
2. Create a branch, e.g. `git switch -c feature/docx-tables`.
3. Install test dependencies: `python -m pip install -r requirements-dev.txt`.
4. Run `python -m pytest -q`. Add a regression test if behavior changes.
5. In your pull request, describe the problem, what changed, how you tested it, and any known limitations.

The default suite uses fake model components where appropriate. To run the optional API smoke test with your own key, first install `requirements-semantic.txt`, then use `RUN_LIVE_TESTS=1 python -m pytest tests/test_integration.py -q` from the repo root. The test sends only the bundled bundled sample passages. To check just the configured Groq model, run `python -m scripts.check_groq_api`.

## Starter tasks

- **DOCX tables:** Preserve table-cell text alongside paragraphs. Add a synthetic DOCX fixture and test that the table content is retrievable.
- **Demo questions:** Add a second synthetic sample with known answers and out-of-scope questions. Document the expected evidence for each question.
- **Retrieval evaluation:** Extend the bundled retrieval benchmark with multi-page and unanswerable cases. Keep retrieval scores separate from answer correctness.

When reporting a bug, include Python and OS versions, file type, expected versus actual behavior, and repro steps using non-sensitive data.

# Contributing to DocuQuery

Small, tested changes are welcome. You don't need an API key to get started.

1. Pick a [starter task](docs/first-contributions.md) or open an issue first for a larger change.
2. Fork the repo and follow [local setup](README.md#run-locally).
3. Create a branch, for example `git switch -c feature/docx-tables`.
4. Run `python -m pip install -r requirements-dev.txt` and `python -m pytest -q`.
5. Add a regression test for behavior changes. For UI changes, test the bundled demo and include a screenshot using synthetic data.
6. Open a PR against `main` with the problem, your approach, what you tested, and anything you couldn't verify.

Use synthetic files and never commit keys, private documents, vector stores, or exports. Keep the default demo runnable without a provider key or model download. The [architecture map](docs/architecture.md) shows where to put changes.

Optional API smoke test: install `requirements-semantic.txt`, configure your own key, then run `RUN_LIVE_TESTS=1 python -m pytest tests/test_integration.py -q`. This uses bundled sample text. It is not required for a documentation or local retrieval PR.

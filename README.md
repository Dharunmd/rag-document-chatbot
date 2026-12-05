# DocuQuery

**Ask your documents. See the evidence.** DocuQuery is an MIT-licensed document Q&A workspace that lets you search up to five files, compare two sources side by side, and export the passages behind a result. The default evidence mode runs without an API key.

[Try the live demo](https://rag-document-chatbot-mtkgf2ug7veksbd8mcsf2s.streamlit.app/) · [Find a first contribution](docs/first-contributions.md) · [Read the architecture](docs/architecture.md)

[![CI](https://github.com/Dharunmd/rag-document-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Dharunmd/rag-document-chatbot/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-0e8074)](LICENSE)
![Python 3.11](https://img.shields.io/badge/python-3.11-245d93)

![DocuQuery workflow: load documents, search passages, inspect evidence](docs/workflow.svg)

## Try it in 30 seconds

1. Open the [live demo](https://rag-document-chatbot-mtkgf2ug7veksbd8mcsf2s.streamlit.app/) and click **Load comparison demo**. If the app is asleep, use the wake button.
2. Choose **Compare two files**, then select `april_pilot.txt` and `may_rollout.txt`.
3. Ask **“When did each launch?”** Check the passages for **April 18** and **May 6**, then try **Download evidence report**.

The sample data is synthetic. Comparison returns one retrieved passage per file; it does not generate an answer. Use **Evidence search** for one file or the full workspace. Optional **Groq answer** mode generates text using retrieved passages.

## Run locally

Use Python 3.11. After installation, evidence search requires neither a model download nor a key.

```sh
git clone https://github.com/Dharunmd/rag-document-chatbot.git
cd rag-document-chatbot
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). On Windows PowerShell, create the environment with `py -3.11 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`.

- **Semantic retrieval:** Install `requirements-semantic.txt`, turn off **Use offline word matching**, and re-index uploaded files. MiniLM downloads its model on first use. The bundled demo always uses word matching.
- **Generated answers:** Copy `.env.example` to `.env` and set your own `GROQ_API_KEY`. Generation remains opt-in.
- **Docker:** Copy `.env.example` to `.env` and run `docker compose up --build`. Compose binds to localhost. The default image does not install optional MiniLM dependencies.

## What is tested

The default suite covers source filtering, workspace isolation, replacement behavior, and the Streamlit demo. No live API key is needed.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.evaluate_retrieval
```

On **10 synthetic cases**, the offline baseline retrieved a relevant source first in **7/10** and returned every expected source in the top three in **7/10** (MRR **0.80**). This measures **retrieval**, not answer accuracy. Try adding a harder case in the [starter tasks](docs/first-contributions.md).

## Limits and privacy

- Upload text-layer PDF, DOCX, TXT or Markdown, up to five files of 10 MB each. Scanned PDFs need OCR first. DOCX tables are not extracted yet.
- Files are staged temporarily for indexing. Indexes are in memory and can be cleared from the workspace. The hosted instance is not designed for confidential documents.
- **Evidence search does not send excerpts to Groq.** If you choose Groq generation, your question and selected passages are sent to that provider. Always inspect the evidence before relying on an answer.

## Contribute

Try the demo, pick a [small first task](docs/first-contributions.md), or [report a reproducible bug](https://github.com/Dharunmd/rag-document-chatbot/issues/new?template=bug_report.md). Start with the [contributor guide](CONTRIBUTING.md) for setup and review expectations.

If the evidence view is useful to you, a star helps other people find the project. Code is available under the [MIT License](LICENSE).

# DocuQuery

[Try the hosted demo](https://rag-document-chatbot-mtkgf2ug7veksbd8mcsf2s.streamlit.app/). Use the bundled examples or non-sensitive files.


DocuQuery lets you ask questions about a long document and inspect the passages sent to the language model. It supports text-layer PDF, DOCX, TXT and Markdown. It compares up to five documents per workspace and runs evidence search without an API key. It is a RAG prototype, not a guarantee of correct answers.

[Screenshot of the original single-document interface](docs/screenshot-main.png)

## Start here

Use **Python 3.11**. Evidence mode defaults to offline word matching; it needs neither an API key nor a model download after installation. Generated answers require your own [Groq API key](https://console.groq.com/keys).

```sh
git clone https://github.com/Dharunmd/rag-document-chatbot.git
cd rag-document-chatbot
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Optional for generated answers: cp .env.example .env, then set GROQ_API_KEY.
# Optional for semantic search: python -m pip install -r requirements-semantic.txt.
streamlit run app.py
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` and use `Copy-Item .env.example .env`. Use `py -3.11 -m venv .venv` if `python3.11` isn't on your PATH.

Open `http://localhost:8501` and click **Load comparison demo**. Check **Compare exactly two files**, choose the April pilot and May rollout, and ask **“What were the Atlas launch dates in April and May?”**. Inspect one passage from each source. Turn comparison off to try ordinary search. Select `may_rollout.txt` in **Search scope** and ask again; only May evidence should appear. With a Groq key, toggle generation and ask the model to compare the dates. To try semantic retrieval, install `requirements-semantic.txt`, uncheck **Use offline word matching**, and re-index. First use downloads the MiniLM model.

Alternatively, for offline retrieval in Docker, create a blank `.env` using the example and run `docker compose up --build`. The included Compose setup binds to localhost. The default image does not install the optional MiniLM dependencies.

## How it works

1. **Load and split:** The loader extracts text, adds file/page information where available, and creates overlapping chunks (1,000 characters with 200 overlap by default).
2. **Embed and index:** The offline baseline embeds word counts; optional MiniLM embeds semantic similarity locally. Chroma keeps one in-memory collection per workspace.
3. **Retrieve:** The question is embedded in the same space. Maximal marginal relevance (MMR) favors relevant passages without simply returning near-duplicates. Defaults: 4 returned chunks from 12 candidates.
4. **Inspect or generate:** Evidence mode shows ranked passages without contacting a model. Optional Groq generation receives labeled excerpts and is prompted to cite them. The labels and excerpts make answers inspectable; they do not verify correctness.

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit UI and active-document state |
| `src/document_loader.py` | Text extraction, chunking and metadata |
| `src/embeddings.py`, `src/vector_store.py` | Cached local embeddings and per-document collections |
| `src/retriever.py`, `src/llm_chain.py` | MMR retrieval and Groq generation |
| `src/pipeline.py` | Combines indexing, querying, and lifecycle operations |

## Limits and data handling

- No OCR: image-only PDFs need OCR before upload. DOCX loading reads paragraphs, not table cells. Each session has one workspace of up to five documents. Previous chat turns are not sent as model context.
- Uploads are staged in a temporary directory for parsing. Collections are in process memory and removed on explicit clear or replacement. Closing a browser tab does not guarantee immediate cleanup; remaining collections disappear at process restart.
- Embeddings are generated locally. Only if you enable Groq generation are the selected excerpts and your question sent to Groq. Use only non-sensitive documents. This is not a hardened multi-tenant service.
- Retrieval can miss evidence and the model can still generate unsupported claims. Inspect returned passages before relying on the answer.

## Measure retrieval

```sh
python -m scripts.evaluate_retrieval --csv retrieval-results.csv
# With the optional semantic dependencies installed:
python -m scripts.evaluate_retrieval --semantic
```

The benchmark reports first-result hit rate, whether all expected files are among the top three unique returned sources, and mean reciprocal rank (how early the first relevant file appears). It uses a small synthetic corpus with distractors and multi-source questions. It tests retrieval only, **not answer accuracy or abstention**.

## Test and contribute

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The default suite runs without a paid API key or embedding model download. It checks loaders, separate Chroma indexes with deterministic embeddings, and the Streamlit demo, source-filtered search and clear flow. See [CONTRIBUTING.md](CONTRIBUTING.md) for the live smoke test and starter tasks.

Licensed under the [MIT License](LICENSE).

## Architecture

See [architecture and privacy notes](docs/architecture.md). The workspace supports evidence search, side-by-side comparison, and a downloadable evidence report. Groq is optional and off by default.

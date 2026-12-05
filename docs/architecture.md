# DocuQuery architecture

```mermaid
flowchart LR
    A[Streamlit entry point] --> B[Workspace UI]
    B --> C[Per-session workspace]
    C --> D[Document and query pipeline]
    D --> E[Loader and chunking]
    D --> F[Chroma and retriever]
    D -. explicit Groq mode .-> G[Optional generation provider]
    B --> H[Plain-text evidence export]
```

| Boundary | Contract |
|---|---|
| `app.py` / `src/ui.py` | Renders workspace, collects inputs and shows evidence. No direct vector-store calls. |
| `src/workspace.py` | Owns the active index and exchanges; validates uploads and routes explicit query modes. No Streamlit dependency. |
| `src/pipeline.py` | Loads, indexes and retrieves. Source filters constrain retrieval; comparison runs one query per source. |
| `src/presentation.py` | Formats source provenance and produces the portable plain-text evidence report. |

## Lifecycle and privacy

Upload validation runs before temporary files are written. A replacement index must build successfully before it replaces the active one. Successful replacement and explicit clear release the old collection and reset the conversation. The session has no durable history. The app does not guarantee isolation for sensitive data in a public deployment; add authentication and a storage/retention policy before deploying for multiple users.

The bundled demo always uses local word matching. The optional MiniLM engine may download model files. Local evidence does not use a generation provider. Selecting Groq answer sends the question and retrieved excerpts to Groq; it is never the default. Downloaded reports include document excerpts and should be reviewed before sharing.

## Contributing

Run `python -m pytest` after installing requirements and requirements-dev. Test workflow behavior at the workspace boundary first; use the Streamlit tests to cover widget integration. See CONTRIBUTING.md for setup.

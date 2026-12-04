"""Create an isolated in-memory collection for each indexed document."""
from uuid import uuid4


def create_vector_store(chunks, embeddings=None):
    from langchain_chroma import Chroma

    if embeddings is None:
        from src.embeddings import load_embedding_model

        embeddings = load_embedding_model()

    store = Chroma(
        collection_name=f"docuquery-{uuid4().hex}",
        embedding_function=embeddings,
    )
    try:
        store.add_documents(chunks)
    except Exception:
        store.delete_collection()
        raise
    return store

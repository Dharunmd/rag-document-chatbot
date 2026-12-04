from config import RETRIEVER_FETCH_K, RETRIEVER_K


def get_retriever(vector_store, source: str | None = None):
    """Choose relevant, diverse passages from the active workspace."""
    search_kwargs = {"k": RETRIEVER_K, "fetch_k": RETRIEVER_FETCH_K}
    if source is not None:
        search_kwargs["filter"] = {"source": source}
    return vector_store.as_retriever(
        search_type="mmr",
        search_kwargs=search_kwargs,
    )

"""A small offline lexical baseline, not a semantic embedding model."""

import hashlib
import math
import re

from langchain_core.embeddings import Embeddings


class LexicalEmbeddings(Embeddings):
    """Hash word counts to a fixed vector and normalize its length."""

    dimensions = 512

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for word in re.findall(r"\w+", text.casefold()):
            digest = hashlib.blake2b(word.encode(), digest_size=4).digest()
            bucket = int.from_bytes(digest, "big") % self.dimensions
            vector[bucket] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

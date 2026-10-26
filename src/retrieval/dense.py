"""Dense (embedding) retrieval: sentence-transformers embeddings + an exact FAISS index.

Embeddings are L2-normalized, so the inner product used by IndexFlatIP equals cosine similarity.
Vectors are cached per chunk text (see emb_cache.py), so a rebuild only embeds new or changed chunks.
IndexFlatIP compares the query with every chunk (exact search); with ~50k chunks this still
takes only milliseconds, so an approximate index is not needed.
"""
import json
from pathlib import Path

import faiss
import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from .emb_cache import EmbeddingCache

# Some models expect an instruction in front of queries (not in front of passages).
QUERY_PREFIX = {
    "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
    "BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: ",
    "BAAI/bge-large-en-v1.5": "Represent this sentence for searching relevant passages: ",
}
DEVICE = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")


class DenseRetriever:
    def __init__(self, model_name, index=None):
        self.model_name = model_name
        self.encoder = SentenceTransformer(model_name, device=DEVICE)
        self.index = index

    def embed(self, texts, batch_size=32, show_progress=False):
        vecs = self.encoder.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                   convert_to_numpy=True, show_progress_bar=show_progress)
        return vecs.astype(np.float32)

    @classmethod
    def build(cls, model_name, texts, batch_size=32):
        """Embed `texts` (reusing cached vectors for unchanged chunks) and build an exact FAISS index."""
        self = cls(model_name)
        cache = EmbeddingCache(model_name)
        vecs, n_new = cache.get_or_embed(texts, lambda t: self.embed(t, batch_size=batch_size, show_progress=True))
        if n_new:
            cache.save()
        self.index = faiss.IndexFlatIP(vecs.shape[1])
        self.index.add(vecs)
        return self

    def save(self, path):
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(path / "index.faiss"))
        json.dump({"model_name": self.model_name, "size": self.index.ntotal}, open(path / "meta.json", "w"))

    @classmethod
    def load(cls, path):
        path = Path(path)
        meta = json.load(open(path / "meta.json"))
        return cls(meta["model_name"], faiss.read_index(str(path / "index.faiss")))

    def search(self, query, k=10):
        """Return [(chunk_index, cosine_similarity), ...], best first."""
        q = self.embed([QUERY_PREFIX.get(self.model_name, "") + query])
        scores, ids = self.index.search(q, k)
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]

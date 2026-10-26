"""Embedding cache, so rebuilding a dense index only embeds new or changed chunks.

Vectors are stored per embedding model in data/index/emb_cache/<model-slug>.npz, keyed by the
MD5 hash of the exact chunk text. A chunk whose text did not change reuses its stored vector; the
same text appearing in several chunk sets (e.g. a short artwork record) is embedded only once.
"""
import hashlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "data" / "index" / "emb_cache"


def text_key(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()


class EmbeddingCache:
    def __init__(self, model_name):
        self.path = CACHE_DIR / f"{model_name.split('/')[-1]}.npz"
        self.vectors = {}
        if self.path.exists():
            data = np.load(self.path)
            self.vectors = dict(zip(data["keys"].tolist(), data["vectors"]))

    def get_or_embed(self, texts, embed_fn):
        """Return an (n, dim) array for `texts`, embedding only those not in the cache."""
        keys = [text_key(t) for t in texts]
        missing = {k: t for k, t in zip(keys, texts) if k not in self.vectors}
        if missing:
            new_vecs = embed_fn(list(missing.values()))
            self.vectors.update(zip(missing.keys(), new_vecs))
        print(f"embedding cache: reused {len(keys) - len(missing)}, embedded {len(missing)} new", flush=True)
        return np.stack([self.vectors[k] for k in keys]).astype(np.float32), len(missing)

    def add(self, texts, vectors):
        for t, v in zip(texts, vectors):
            self.vectors.setdefault(text_key(t), v)

    def save(self):
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        keys = list(self.vectors)
        np.savez(self.path, keys=np.array(keys), vectors=np.stack([self.vectors[k] for k in keys]))

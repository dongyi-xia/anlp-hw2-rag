"""Sparse (keyword) retrieval with BM25, using the bm25s library.

Text is lowercased, English stopwords are removed and words are stemmed (PyStemmer), so
"museums" matches "museum". The same tokenization is applied to chunks and queries.
"""
from pathlib import Path

import bm25s
import Stemmer

STEMMER = Stemmer.Stemmer("english")


def tokenize(texts):
    return bm25s.tokenize(texts, stopwords="en", stemmer=STEMMER, show_progress=False)


class BM25Retriever:
    def __init__(self, model=None):
        self.model = model

    @classmethod
    def build(cls, texts, k1=1.5, b=0.75):
        model = bm25s.BM25(k1=k1, b=b)
        model.index(tokenize(texts), show_progress=False)
        return cls(model)

    def save(self, path):
        self.model.save(str(path))

    @classmethod
    def load(cls, path):
        return cls(bm25s.BM25.load(str(Path(path))))

    def search(self, query, k=10):
        """Return [(chunk_index, score), ...], best first."""
        ids, scores = self.model.retrieve(tokenize([query]), k=k, show_progress=False)
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if s > 0]

"""BM25, vector, hybrid (RRF) and hybrid + cross-encoder rerank over the same chunks."""
import json
import re

import numpy as np

from config import INDEX_DIR, RERANK_MODEL

CHUNKS_FILE = INDEX_DIR / "chunks.json"
TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")  # keeps codes like hr-204 intact


def tokenize(text):
    return TOKEN.findall(text.lower())


class Retriever:
    def __init__(self):
        from rank_bm25 import BM25Okapi
        from retrieval.embedder import embed
        self.chunks = json.loads(CHUNKS_FILE.read_text())
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in self.chunks])
        self.emb = np.array([c["embedding"] for c in self.chunks], dtype=np.float32)
        self._embed = embed
        self._reranker = None

    def _allowed(self, role):
        # role filter is applied BEFORE ranking: restricted chunks are never candidates
        return [i for i, c in enumerate(self.chunks) if role in c["allowed_roles"]]

    @staticmethod
    def _top(scores, allowed, k):
        return sorted(allowed, key=lambda i: scores[i], reverse=True)[:k]

    def bm25_search(self, q, role, k=20):
        return self._top(self.bm25.get_scores(tokenize(q)), self._allowed(role), k)

    def vector_search(self, q, role, k=20):
        qv = self._embed([q])[0]
        return self._top(self.emb @ qv, self._allowed(role), k)

    def hybrid_search(self, q, role, k=20, rrf_k=60):
        fused = {}
        for ranked in (self.bm25_search(q, role, k), self.vector_search(q, role, k)):
            for rank, idx in enumerate(ranked):
                fused[idx] = fused.get(idx, 0.0) + 1.0 / (rrf_k + rank + 1)
        return sorted(fused, key=fused.get, reverse=True)[:k]

    def rerank(self, q, candidates, keep=5):
        if self._reranker is None:
            from sentence_transformers import CrossEncoder
            self._reranker = CrossEncoder(RERANK_MODEL)
        scores = self._reranker.predict([(q, self.chunks[i]["text"]) for i in candidates])
        ranked = sorted(zip(scores, candidates), reverse=True)[:keep]
        return [(self.chunks[i], float(s)) for s, i in ranked]

    def search(self, q, role, mode="hybrid_rerank", top_k=5):
        """Returns list of (chunk, score). score is a rerank logit or None for non-rerank modes."""
        if mode == "bm25":
            ids = self.bm25_search(q, role)
        elif mode == "vector":
            ids = self.vector_search(q, role)
        elif mode == "hybrid":
            ids = self.hybrid_search(q, role)
        elif mode == "hybrid_rerank":
            return self.rerank(q, self.hybrid_search(q, role, k=20), keep=top_k)
        else:
            raise ValueError(mode)
        return [(self.chunks[i], None) for i in ids[:top_k]]

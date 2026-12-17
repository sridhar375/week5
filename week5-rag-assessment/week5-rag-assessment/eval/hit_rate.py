"""Hit rate @3 for BM25, vector, hybrid and hybrid + reranker, plus abstention check for unanswerable items."""
import json
from pathlib import Path

from answer import DONT_KNOW, get_retriever, run_pipeline

GOLDEN = json.loads((Path(__file__).parent / "golden_dataset.json").read_text())
answerable = [g for g in GOLDEN if g["answerable"] and g["must_contain"]]
unanswerable = [g for g in GOLDEN if not g["answerable"]]
r = get_retriever()

for mode in ["bm25", "vector", "hybrid", "hybrid_rerank"]:
    hits = 0
    for g in answerable:
        top3 = [c["text"] for c, _ in r.search(g["question"], g["role"], mode=mode, top_k=3)]
        hits += any(g["must_contain"].lower() in t.lower() for t in top3)
    print(f"Hit rate @3 {mode:14s}: {hits}/{len(answerable)}")

abstained = sum(run_pipeline(g["question"], g["role"])[0] == DONT_KNOW for g in unanswerable)
print(f"Abstention on unanswerable: {abstained}/{len(unanswerable)}")

"""RAGAS evaluation over answerable golden items. Results are saved to eval/results/<name>.json."""
import argparse
import json
from pathlib import Path

from datasets import Dataset
from ragas import evaluate
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

from answer import run_pipeline

parser = argparse.ArgumentParser()
parser.add_argument("--name", required=True)
parser.add_argument("--rerank", action="store_true")
args = parser.parse_args()

golden = [g for g in json.loads((Path(__file__).parent / "golden_dataset.json").read_text()) if g["answerable"]]
rows = {"question": [], "answer": [], "contexts": [], "ground_truth": []}
for g in golden:
    answer, contexts = run_pipeline(g["question"], g["role"], rerank=args.rerank)
    rows["question"].append(g["question"])
    rows["answer"].append(answer)
    rows["contexts"].append(contexts or [""])
    rows["ground_truth"].append(g["expected_answer"])

result = evaluate(Dataset.from_dict(rows),
                  metrics=[faithfulness, answer_relevancy, context_precision, context_recall])
scores = {k: round(float(v), 3) for k, v in dict(result).items()}
out = Path(__file__).parent / "results" / f"{args.name}.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({"config": args.name, "rerank": args.rerank, "scores": scores}, indent=2))
print(json.dumps(scores, indent=2))

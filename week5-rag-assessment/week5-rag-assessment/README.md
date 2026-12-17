# Week 5 Assessment: RAG + Enterprise Data

Production-style ingestion and retrieval pipeline over policy PDFs, a Word handbook, Excel leave data and an HR-only PDF. Covers multi-format ingestion, hashing, async queueing, hybrid search with reranking, safe SQL tools, routing, role-based access, and RAGAS evaluation.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in values; never commit .env
python scripts/make_sample_data.py   # creates sample PDFs, DOCX, XLSX, hr.db
```

For OCR on scanned pages, install Tesseract and Poppler (`apt install tesseract-ocr poppler-utils`).
Add one scanned page to `data/docs/` (e.g. a scanned leave form saved as PDF) so the OCR fallback is exercised.

## Task 1: Ingestion

```bash
python run_ingest.py            # Run 1: indexes all files
python run_ingest.py            # Run 2: all unchanged -> skipped
# edit one file in data/docs/, then:
python run_ingest.py            # Run 3: only the changed file is re-indexed
```

Async version: start a worker and the API, then:
```bash
redis-server &
celery -A ingest.tasks worker --loglevel=info &
uvicorn api:app --reload
curl -X POST localhost:8000/ingest          # returns {"task_id": ...} immediately
curl localhost:8000/ingest/<task_id>        # poll status
```

Design notes:
- `load_document(path)` returns `{text, source, page_or_section}` items for PDF, DOCX, XLSX and HTML (`ingest/loaders.py`).
- PDF pages with almost no extractable text are sent to Tesseract OCR.
- Each chunk carries `source`, `page_or_section`, `created_date` (file mtime), `last_synced_at` and `allowed_roles`.
- Files are hashed with SHA-256 and recorded in `data/index/manifest.json`. An unchanged hash is skipped. A changed file has its old chunks dropped and is re-chunked and re-embedded. Only new chunks are embedded.

## Task 2: Hybrid search and reranking

`retrieval/search.py` provides four modes over the same chunks:
- `bm25`: rank_bm25 over a tokenizer that keeps codes such as `HR-204` intact.
- `vector`: cosine similarity over sentence-transformer embeddings.
- `hybrid`: Reciprocal Rank Fusion, `score = sum(1 / (60 + rank))`.
- `hybrid_rerank`: take the top 20 from hybrid, rerank with a cross-encoder, keep the top 5.

```bash
python eval/hit_rate.py         # hit rate @3 for each mode
```

## Task 3: Enterprise data and security

- `security/sql_tools.py`: `get_leave_balance(emp_id)` and `count_employees(department)` use parameterised `?` placeholders. Connections are read-only (`mode=ro`), and `run_select` rejects anything that is not a SELECT.
- `sql/create_readonly_role.sql`: the Postgres equivalent, with a read-only role. The SQLite demo uses the read-only URI instead.
- `router.py`: classifies each question as `policy` (RAG), `data` (SQL) or `mixed` (both).
- `data/access.json` maps files to `allowed_roles`. Role filtering is applied before ranking, so an `employee` query can never retrieve chunks from `hr_salary_policy.pdf`.
- `answer.py` returns `I don't know.` when no permitted chunk clears the relevance threshold.
- `docs/connector_design.md`: sync schedule and `last_synced_at` logic for a Google Drive connector.

Show the route for six questions:
```bash
python -c "from router import route; [print(q, '->', route(q)) for q in ['How many days of remote work are allowed?','What is the leave balance of E1001?','How many employees work in Engineering?','What is Form HR-204?','Is leave balance affected by the carry-forward policy?','What is the code of conduct reporting email?']]"
```

Role check (expected output from the brief):
```bash
python -c "from answer import run_pipeline as r; print('employee:', r('What salary revision will I get?','employee')[0]); print('hr:', r('What is Form HR-204?','hr')[0])"
```

Prove that a destructive statement cannot execute:
```bash
pytest tests/ -v
```

## Task 4: Evaluation and client report

- `eval/golden_dataset.json`: 15 questions, 12 answerable with source hints and 3 unanswerable.
- `eval/ragas_eval.py`: runs faithfulness, answer relevancy, context precision and context recall. Two configurations are supported:
  ```bash
  CHUNK_SIZE=256 python run_ingest.py --force && python eval/ragas_eval.py --name A_chunk256_no_rerank
  CHUNK_SIZE=512 python run_ingest.py --force && python eval/ragas_eval.py --name B_chunk512_rerank --rerank
  ```
  RAGAS needs an LLM judge, so set `OPENAI_API_KEY` in `.env`.
- `docs/experiment_log.md`: what changed and the decision for each run.
- `docs/failure_analysis.md`: the three worst questions, classified as retrieval or generation failures, with one fixed.
- `docs/client_summary.md`: one-page business summary.

## Notes and honest status

- The metric values in `docs/` are templates. They are filled in only from actual runs in `eval/results/`.
- Reranker threshold (`RERANK_THRESHOLD`) is a starting value and should be tuned on the golden set.
- Chunk and index settings are read from `.env`. Re-run ingestion with `--force` after changing `CHUNK_SIZE`.
- Never commit `.env`, API keys or database passwords. `.gitignore` already excludes them.

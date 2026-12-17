from fastapi import FastAPI
from celery.result import AsyncResult

from ingest.tasks import ingest_task, celery_app
from answer import run_pipeline

app = FastAPI(title="Enterprise RAG")


@app.post("/ingest")
def start_ingest(force: bool = False):
    job = ingest_task.delay(force)
    return {"task_id": job.id, "status": "queued"}


@app.get("/ingest/{task_id}")
def ingest_status(task_id: str):
    result = AsyncResult(task_id, app=celery_app)
    return {"state": result.state, "result": result.result if result.ready() else None}


@app.get("/ask")
def ask(q: str, role: str = "employee"):
    answer, contexts = run_pipeline(q, role)
    return {"answer": answer, "contexts": contexts}

from celery import Celery
from config import REDIS_URL

celery_app = Celery("ingest", broker=REDIS_URL, backend=REDIS_URL)


@celery_app.task(name="ingest.run")
def ingest_task(force=False):
    from ingest.pipeline import ingest_all
    return ingest_all(force=force)

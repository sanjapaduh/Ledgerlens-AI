from celery import Celery

from docuflow.core.config import get_settings

PROCESS_DOCUMENT_TASK = "docuflow.process_document"

_settings = get_settings()

celery_app = Celery(
    "docuflow",
    broker=_settings.redis_url,
    backend=_settings.redis_url,
    include=["docuflow.worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    task_track_started=True,
    task_acks_late=True,  # acknowledge only after the task finished
    worker_prefetch_multiplier=1,  # one task at a time: fair for long jobs
)


def enqueue_document_processing(document_id: str) -> None:
    """Producer side: send by name so the API does not import the task module."""
    celery_app.send_task(PROCESS_DOCUMENT_TASK, args=[document_id])

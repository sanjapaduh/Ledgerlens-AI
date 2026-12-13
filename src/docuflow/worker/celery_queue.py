import asyncio
import uuid
from functools import partial

from docuflow.worker.celery_app import PROCESS_DOCUMENT_TASK, celery_app


class CeleryTaskQueue:
    async def enqueue_document_processing(self, document_id: uuid.UUID) -> None:
        # send_task is blocking (talks to Redis), so run it off the event loop
        send = partial(celery_app.send_task, PROCESS_DOCUMENT_TASK, args=[str(document_id)])
        await asyncio.to_thread(send)

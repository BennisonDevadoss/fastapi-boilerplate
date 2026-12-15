from celery import Celery

from app.config.constants import QUEUES
from app.config.settings import SETTINGS

celery_app = Celery(
    "worker",
    broker=str(SETTINGS.REDIS_BASE_URL),
    backend=str(SETTINGS.REDIS_BASE_URL),
    include=["app.queues.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    result_expires=3600,
    timezone="UTC",
    enable_utc=True,
    task_default_queue=QUEUES.DEFAULT.value,
    # Queues listed here must also be passed to the worker's -Q option
    # (Makefile and scripts/entrypoint.sh).
    task_routes={
        "tasks.send_welcome_email_task": {"queue": QUEUES.EMAIL.value},
    },
)

import asyncio
from collections.abc import Coroutine
from typing import Any
from uuid import UUID

from celery import Task

from app.config.database import engine, new_session
from app.config.logger import logger, trace_id_context
from app.config.settings import SETTINGS
from app.repositories import UserRepository

from .worker import celery_app


class BaseTask(Task):
    autoretry_for = (Exception,)  # Retry for all unhandled exceptions
    max_retries = SETTINGS.MAX_RETRIES
    retry_backoff = True  # Exponential backoff
    retry_jitter = True  # Add random jitter to avoid thundering herd

    def before_start(self, task_id, args, kwargs) -> None:
        trace_id_context.set(task_id)

    def on_success(self, retval, task_id, args, kwargs) -> None:
        logger.info(f"{self.name} completed successfully")

    def on_failure(self, exc, task_id, args, kwargs, einfo) -> None:
        logger.error(f"{self.name} failed with error: {exc!r}")

    def on_retry(self, exc, task_id, args, kwargs, einfo) -> None:
        logger.warning(f"{self.name} is being retried due to: {exc!r}")


def run_async[T](coro: Coroutine[Any, Any, T]) -> T:
    """Run async code from a (sync) Celery task.

    Pooled database connections belong to the event loop that opened them, and
    every call gets a new loop, so the pool is emptied before the loop closes.
    """

    async def runner() -> T:
        try:
            return await coro
        finally:
            await engine.dispose()

    return asyncio.run(runner())


async def send_welcome_email(user_public_id: UUID) -> None:
    async with new_session() as session:
        user = await UserRepository(session).get_by_public_id(user_public_id)
    if not user:
        logger.warning(f"Welcome email skipped, user not found: {user_public_id}")
        return
    # TODO: call your email provider here
    logger.info(f"Welcome email would be sent to user {user.id}")


# Example task. Enqueue it with: send_welcome_email_task.delay(str(user.public_id))
@celery_app.task(base=BaseTask, name="tasks.send_welcome_email_task")
def send_welcome_email_task(user_public_id: str) -> None:
    run_async(send_welcome_email(UUID(user_public_id)))

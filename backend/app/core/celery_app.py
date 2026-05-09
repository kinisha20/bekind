from __future__ import annotations

from celery import Celery

from app.core.settings import get_settings


def create_celery_app() -> Celery:
    s = get_settings()
    celery_app = Celery(
        "bekind",
        broker=s.redis_url,
        backend=s.redis_url,
        include=[
            "app.tasks.anonymize_deleted_user",
            "app.modules.m6_notifications.tasks",
        ],
    )
    # Keep celery config minimal for phase 0.
    celery_app.conf.update(
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
    )
    return celery_app


celery_app = create_celery_app()


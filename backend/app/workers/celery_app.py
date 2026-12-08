from celery import Celery

from app.config import get_settings

redis_url = get_settings().redis_url.get_secret_value()
app = Celery("alter", broker=redis_url, backend=redis_url)
app.conf.update(
    accept_content=["json"],
    task_serializer="json",
    result_serializer="json",
    timezone="UTC",
    broker_connection_retry_on_startup=True,
    result_expires=600,
    beat_schedule={},
)


@app.task(name="alter.infrastructure.verify")
def verify():
    return {"status": "ok"}


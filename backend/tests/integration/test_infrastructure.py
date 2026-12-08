from fastapi.testclient import TestClient

from app.main import app
from app.workers.celery_app import verify


def test_database_pgvector_and_redis_readiness():
    with TestClient(app) as client:
        response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["services"] == {"database": True, "redis": True}


def test_celery_round_trip():
    assert verify.delay().get(timeout=20) == {"status": "ok"}


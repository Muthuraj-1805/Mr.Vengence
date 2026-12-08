import pytest
from fastapi import Response
from fastapi.testclient import TestClient
from pydantic import ValidationError
from redis.exceptions import ConnectionError
from sqlalchemy.exc import OperationalError

from app.config import Settings
from app.api.v1 import owner
from app.dependencies import get_dependencies
from app.main import app


def test_liveness_and_metadata():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        info = client.get("/api/v1/system/info").json()
        assert info["name"] == "ALTER"
        assert info["phase"] == 1
        assert "postgres_password" not in info


def test_config_hides_invalid_secrets():
    invalid_password = "secret-probe"
    with pytest.raises(ValidationError) as error:
        Settings(postgres_password=invalid_password)
    assert invalid_password not in str(error.value)


def test_readiness_reports_dependency_failures():
    class OfflineDatabase:
        def connect(self):
            raise OperationalError(None, None, Exception())

    class OfflineRedis:
        def ping(self):
            raise ConnectionError()

    app.dependency_overrides[get_dependencies] = lambda: (OfflineDatabase(), OfflineRedis())
    try:
        with TestClient(app) as client:
            response = client.get("/ready")
        assert response.status_code == 503
        assert response.json()["services"] == {"database": False, "redis": False}
    finally:
        app.dependency_overrides.clear()


def test_https_cookie_flags(monkeypatch):
    settings = Settings(
        postgres_password="test-only-placeholder",
        alter_web_origin="https://alter.example",
        alter_secure_cookies=False,
    )
    monkeypatch.setattr(owner, "get_settings", lambda: settings)
    response = Response()
    owner.set_cookie(response, "test-token")
    assert "Secure" in response.headers["set-cookie"]
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=strict" in response.headers["set-cookie"]


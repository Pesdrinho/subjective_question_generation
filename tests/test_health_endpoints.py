from fastapi.testclient import TestClient

from src.subjective_question_generation.api import (
    REQUIRED_ENVIRONMENT_VARIABLES,
    app,
)


client = TestClient(app)


def test_health_endpoint_reports_liveness() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint_reports_ready(monkeypatch) -> None:
    for variable in REQUIRED_ENVIRONMENT_VARIABLES:
        monkeypatch.setenv(variable, "test-value")
    monkeypatch.setenv("APP_REVISION", "test-revision")

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["revision"] == "test-revision"


def test_readiness_endpoint_reports_missing_configuration(monkeypatch) -> None:
    for variable in REQUIRED_ENVIRONMENT_VARIABLES:
        monkeypatch.delenv(variable, raising=False)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "unready"
    assert response.json()["missing_environment_variables"] == list(
        REQUIRED_ENVIRONMENT_VARIABLES
    )

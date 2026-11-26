from app import app


def test_index_returns_default_metadata(monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    client = app.test_client()

    response = client.get("/")
    data = response.get_json()

    assert response.status_code == 200
    assert data["app"] == "devsecops-demo"
    assert data["version"] == "v1.0.0"
    assert isinstance(data["hostname"], str) and len(data["hostname"]) > 0


def test_index_respects_app_version_env(monkeypatch):
    monkeypatch.setenv("APP_VERSION", "v1.2.3")
    client = app.test_client()

    response = client.get("/")
    data = response.get_json()

    assert response.status_code == 200
    assert data["version"] == "v1.2.3"


def test_health_endpoint():
    client = app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_metrics_endpoint_exposes_prometheus_metrics():
    client = app.test_client()

    # Gera trafego real antes de consultar /metrics
    client.get("/")
    client.get("/health")

    response = client.get("/metrics")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "text/plain" in response.content_type
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert 'endpoint="/"' in body
    assert 'endpoint="/health"' in body

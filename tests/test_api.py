"""FastAPI endpoint smoke tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_endpoint() -> None:
    response = client.get("/api/analytics/dashboard", params={"year": 2026, "month": 6})
    assert response.status_code == 200
    data = response.json()
    assert "kpis" in data
    assert "cash_flow" in data


def test_health_score_endpoint() -> None:
    response = client.get("/api/ai/health-score")
    assert response.status_code == 200
    data = response.json()
    assert "health_score" in data
    assert "insights" in data


def test_agent_context_endpoint() -> None:
    response = client.get("/api/ai/context")
    assert response.status_code == 200
    data = response.json()
    assert "overview" in data
    assert "categories" in data
    assert "risks" in data


def test_transactions_list() -> None:
    response = client.get("/api/transactions", params={"page": 1, "page_size": 10})
    assert response.status_code == 200
    assert "items" in response.json()


def test_latest_period_endpoint() -> None:
    response = client.get("/api/analytics/latest-period")
    assert response.status_code == 200
    data = response.json()
    assert "year" in data
    assert "month" in data


def test_pdf_export_endpoint() -> None:
    response = client.get("/api/reports/pdf", params={"year": 2026, "month": 6})
    assert response.status_code == 200
    assert response.headers.get("content-type", "").startswith("application/pdf")

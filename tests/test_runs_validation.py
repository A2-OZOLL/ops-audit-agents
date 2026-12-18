from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app import db, main
from app.audit_log import MemoryAuditStore


OPERATOR_HEADERS = {
    "x-api-key": "dev-operator-key",
    "x-user": "olivia",
}


@pytest.mark.parametrize("blank_task", ["", " ", "   \t\n  "])
def test_post_runs_rejects_empty_or_whitespace_task(blank_task: str):
    client = TestClient(main.app)
    resp = client.post("/runs", json={"task": blank_task}, headers=OPERATOR_HEADERS)
    assert resp.status_code == 422


def test_post_runs_accepts_non_empty_task(monkeypatch: pytest.MonkeyPatch):
    create_run_mock = AsyncMock()
    drive_mock = AsyncMock()
    audit = MemoryAuditStore()
    monkeypatch.setattr(db, "create_run", create_run_mock)
    monkeypatch.setattr(main, "_drive", drive_mock)
    main.app.state.pool = object()
    main.app.state.audit = audit

    client = TestClient(main.app)
    resp = client.post(
        "/runs",
        json={"task": "Investigate payments error spike"},
        headers=OPERATOR_HEADERS,
    )
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "running"
    assert body["run_id"]
    create_run_mock.assert_awaited_once()
    drive_mock.assert_awaited_once()

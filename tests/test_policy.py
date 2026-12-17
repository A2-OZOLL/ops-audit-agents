import pytest

from app.policy import classify


@pytest.mark.parametrize("replicas", [True, False, "2", 0, 11, None])
def test_scale_service_rejects_bool_and_invalid_replicas(replicas):
    risk, reason, allowed = classify("scale_service", {"service": "worker", "replicas": replicas})
    assert allowed is False
    assert risk == "high"
    assert "replicas" in reason


def test_scale_service_accepts_valid_int_replicas():
    risk, reason, allowed = classify("scale_service", {"service": "worker", "replicas": 3})
    assert allowed is True
    assert risk == "medium"
    assert reason == "write action"


@pytest.mark.parametrize("older_than_days", [True, False, "30", 6, None])
def test_purge_old_logs_rejects_bool_and_invalid_days(older_than_days):
    risk, reason, allowed = classify(
        "purge_old_logs", {"service": "worker", "older_than_days": older_than_days}
    )
    assert allowed is False
    assert risk == "high"
    assert "older_than_days" in reason


def test_purge_old_logs_accepts_valid_int_days():
    risk, _, allowed = classify("purge_old_logs", {"service": "worker", "older_than_days": 14})
    assert allowed is True
    assert risk == "high"

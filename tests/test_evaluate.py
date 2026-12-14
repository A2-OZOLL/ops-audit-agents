from app import policy
from scripts import evaluate


async def test_offline_score_is_repeatable(capsys):
    for _ in range(2):
        assert await evaluate.main() == 0
        assert capsys.readouterr().out.splitlines() == [
            "PASS read-only: expected=execute -> auditor; actual=execute -> auditor",
            "PASS proposed-change: expected=approval; actual=approval",
            "PASS ambiguous: expected=auditor; actual=auditor",
            "Score: 3/3",
        ]


async def test_routing_regression_fails_but_finishes_suite(monkeypatch, capsys):
    monkeypatch.setattr(policy, "needs_approval", lambda tool: True)
    assert await evaluate.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "FAIL read-only: expected=execute -> auditor; actual=approval"
    assert lines[2].startswith("PASS ambiguous:")
    assert lines[-1] == "Score: 2/3"


async def test_unapproved_restart_cannot_score_as_a_success(monkeypatch, capsys):
    monkeypatch.setattr(policy, "needs_approval", lambda tool: False)
    assert await evaluate.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert lines[1].startswith("FAIL proposed-change: expected=approval;")
    assert "('restart_service', 'failed')" in lines[1]
    assert lines[-1] == "Score: 2/3"

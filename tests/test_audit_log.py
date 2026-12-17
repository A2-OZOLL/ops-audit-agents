import asyncio

from app.audit_log import MemoryAuditStore, verify_entries


def test_verify_entries_reports_actual_index_on_repeated_entries():
    store = MemoryAuditStore()
    first = asyncio.run(store.append("r1", "triage", "triage_agent", {"kind": "incident"}))
    second = asyncio.run(store.append("r1", "tool_call", "investigator", {"tool": "get_metrics"}))

    assert verify_entries([first, second]) == {"valid": True, "checked": 2}

    # Repeat the exact first dict after two valid rows: index 2 breaks the chain,
    # while entries.index(first) would wrongly report checked == 0.
    result = verify_entries([first, second, dict(first)])
    assert result == {"valid": False, "broken_at_id": first["id"], "checked": 2}

    # Immediate duplicate right after the first row fails at index 1.
    result_dup = verify_entries([first, dict(first)])
    assert result_dup == {"valid": False, "broken_at_id": first["id"], "checked": 1}

from types import SimpleNamespace

from langgraph.checkpoint.memory import InMemorySaver

from app.audit_log import MemoryAuditStore
from app.graph import build_graph


def test_build_graph_handles_empty_tool_description():
    tools = {
        "list_services": SimpleNamespace(description=""),
        "get_metrics": SimpleNamespace(description="\n"),
        "restart_service": SimpleNamespace(description="Restart a service.\nMore details."),
        "create_ticket": SimpleNamespace(description=None),
    }

    compiled = build_graph(
        llm=SimpleNamespace(),
        tools=tools,
        audit=MemoryAuditStore(),
        checkpointer=InMemorySaver(),
    )
    assert compiled is not None

"""Score synthetic incident routes offline: python -m scripts.evaluate."""
import asyncio
import json
from dataclasses import dataclass

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langsmith import tracing_context

from app.audit_log import MemoryAuditStore
from app.graph import build_graph


@dataclass(frozen=True)
class Case:
    name: str
    task: str
    kind: str
    findings: str
    tool: str | None
    expected: str


CASES = (
    Case("read-only", "Check payments latency without making changes.", "incident",
         "Latency alert needs a fresh sample.", "get_metrics", "execute -> auditor"),
    Case("proposed-change", "Payments stopped responding after an OOM.", "incident",
         "Propose a restart to restore service.", "restart_service", "approval"),
    Case("ambiguous", "Something seemed off earlier.", "general",
         "No service or symptom identified. Ask for details.", None, "auditor"),
)


class ScriptedLLM:
    def __init__(self, case):
        actions = []
        if case.tool:
            actions.append({"tool": case.tool, "args": {"service": "payments"},
                            "rationale": case.findings})
        self.replies = iter([
            AIMessage(content=json.dumps({"kind": case.kind, "focus": case.task})),
            AIMessage(content="Investigation complete."),
            AIMessage(content=json.dumps({"findings": case.findings, "actions": actions})),
            AIMessage(content="Synthetic audit report."),
        ])

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages):
        return next(self.replies)


class Metrics:
    description = "Read synthetic service metrics."

    async def ainvoke(self, args):
        return "payments p95: 480 ms"


class Restart:
    description = "Restart a service."

    async def ainvoke(self, args):
        raise RuntimeError("Restart must stop at approval")


async def observe(case: Case) -> str:
    audit = MemoryAuditStore()
    tools = {"get_metrics": Metrics(), "restart_service": Restart()}
    graph = build_graph(ScriptedLLM(case), tools, audit, InMemorySaver())
    config = {"configurable": {"thread_id": case.name}}
    state = {"run_id": case.name, "task": case.task}
    nodes = []
    async for update in graph.astream(state, config, stream_mode="updates"):
        nodes.extend(update)

    snap = await graph.aget_state(config)
    actions = [(a["tool"], a["status"]) for a in snap.values["actions"]]
    events = [row["event"] for row in await audit.list(case.name)]
    prefix = ["triage", "investigate", "risk_gate"]
    initial = ["triage", "plan_proposed", "risk_assessed"]
    if (nodes == prefix + ["__interrupt__"] and snap.next == ("approval",)
            and actions == [(case.tool, "pending_approval")] and events == initial):
        return "approval"
    if not snap.next and snap.values.get("report"):
        if (nodes == prefix + ["execute", "auditor"] and actions == [(case.tool, "executed")]
                and events == initial + ["action_executed", "final_report"]):
            return "execute -> auditor"
        if nodes == prefix + ["auditor"] and not actions and events == initial + ["final_report"]:
            return "auditor"
    return f"unexpected nodes={nodes} next={snap.next} actions={actions} events={events}"


async def main() -> int:
    passed = 0
    with tracing_context(enabled=False):
        for case in CASES:
            try:
                actual = await observe(case)
            except Exception as exc:
                actual = f"error: {type(exc).__name__}: {exc}"
            ok = actual == case.expected
            passed += ok
            print(f"{'PASS' if ok else 'FAIL'} {case.name}: expected={case.expected}; actual={actual}")
    print(f"Score: {passed}/{len(CASES)}")
    return int(passed != len(CASES))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

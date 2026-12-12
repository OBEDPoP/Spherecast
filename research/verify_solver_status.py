"""Focused regression for solver UNKNOWN vs proven INFEASIBLE behavior."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", encoding="utf-8-sig", override=True)
sys.path.insert(0, str(ROOT / "planner"))
sys.path.insert(0, str(ROOT / "service_skeleton"))

import planner  # noqa: E402
import server  # noqa: E402
from interpretation import Constraint, Evidence, RuleInterpretation, Scope  # noqa: E402


def fake_candidate(decision: str = "proposal") -> RuleInterpretation:
    return RuleInterpretation(
        decision=decision,
        operation="add",
        name="500 unit Olive Oil floor",
        description="Keep 500 units of Olive Oil at each warehouse at week end.",
        response_text="Propose a 500 unit week-end floor.",
        constraints=[Constraint(
            kind="end_stock_min",
            scope=Scope(product_ids=[17], warehouse_ids=[1, 2]),
            value=500,
            unit="units",
            operator=">=",
            explanation="Test fixture",
        )],
        evidence=[Evidence(quote="Keep at least 500 units.", source="Planner message")],
    )


def exercise_message(statuses: list[str]) -> tuple[dict, list[str], server.State]:
    state = server.State()
    state.plan = {"orders": [{"sentinel": 1}], "metrics": {"cost": 123}}
    data = planner.load_data(str(server.DB_PATH))
    seen: list[str] = []

    def fake_interpret(*args, **kwargs):
        return fake_candidate(), [], {"test": "solver-status-regression"}

    def fake_solve(*args, **kwargs):
        status = statuses[len(seen)]
        seen.append(status)
        if status in {"OPTIMAL", "FEASIBLE"}:
            return {"orders": [], "metrics": {}, "status": status}, data, {}, status
        return None, data, {}, status

    with patch.object(server, "interpret_request", fake_interpret), patch.object(server, "solve_rules", fake_solve):
        response = server._message_result(state, "Keep at least 500 units of Olive Oil.", [])
    return response, seen, state


def main() -> None:
    langfuse_configured = server.LANGFUSE is not None
    server.LANGFUSE = None  # avoid exporting synthetic test requests
    planner.LANGFUSE = None

    class UnknownSolver:
        def __init__(self):
            self.parameters = SimpleNamespace()

        def solve(self, model):
            return planner.cp_model.UNKNOWN

        @staticmethod
        def status_name(status):
            return "UNKNOWN"

    model = planner.Model(
        cp_model=planner.cp_model.CpModel(),
        quantity={},
        line_ordered={},
        order_placed={},
        start_stock={},
        end_stock={},
        lost_sales={},
        cost_terms=[],
    )
    with patch.object(planner.cp_model, "CpSolver", UnknownSolver):
        no_plan = planner.solve(model, deterministic_time=0.01)
    assert no_plan is None
    assert model.solver_status == "UNKNOWN"

    unknown_reply, unknown_calls, unknown_state = exercise_message(["UNKNOWN"])
    assert unknown_reply["type"] == "decline"
    assert "not proof" in unknown_reply["text"]
    assert "not proof the rule is impossible" in unknown_reply["text"]
    assert unknown_calls == ["UNKNOWN"], "UNKNOWN must not trigger a misleading standalone conflict solve"
    assert unknown_state.pending_proposal is None
    assert unknown_state.plan == {"orders": [{"sentinel": 1}], "metrics": {"cost": 123}}

    unresolved_standalone, standalone_calls, _ = exercise_message(["INFEASIBLE", "UNKNOWN"])
    assert unresolved_standalone["type"] == "decline"
    assert "not proof the rule is impossible" in unresolved_standalone["text"]
    assert standalone_calls == ["INFEASIBLE", "UNKNOWN"]

    impossible_reply, impossible_calls, _ = exercise_message(["INFEASIBLE", "INFEASIBLE"])
    assert impossible_reply["type"] == "decline"
    assert "no feasible plan" in impossible_reply["text"]
    assert impossible_calls == ["INFEASIBLE", "INFEASIBLE"]

    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "tests_passed": 3,
        "langfuse_env_loaded": langfuse_configured,
        "planner_unknown_status_preserved": model.solver_status,
        "unknown_candidate_response": unknown_reply,
        "unknown_candidate_solver_calls": unknown_calls,
        "unknown_standalone_response": unresolved_standalone,
        "unknown_standalone_solver_calls": standalone_calls,
        "proven_infeasibility_response": impossible_reply,
        "proven_infeasibility_solver_calls": impossible_calls,
    }
    json_path = ROOT / "research" / "solver-status-regression.json"
    md_path = ROOT / "research" / "solver-status-regression.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(
        "# Solver status regression\n\n"
        "Focused checks use a synthetic solver status and do not call OpenAI.\n\n"
        f"- Assertions passed: {report['tests_passed']}\n"
        f"- `.env` Langfuse credentials loaded after BOM-safe parsing: {report['langfuse_env_loaded']}\n"
        f"- Planner preserves no-incumbent status: `{report['planner_unknown_status_preserved']}`\n"
        f"- UNKNOWN candidate message: {unknown_reply['text']}\n"
        f"- Candidate solver calls: {unknown_calls} (no standalone diagnosis on UNKNOWN)\n"
        f"- UNKNOWN standalone message: {unresolved_standalone['text']}\n"
        f"- Proven INFEASIBLE message: {impossible_reply['text']}\n\n"
        "No rule or plan was activated by any no-plan result. Full assertions and outputs are in [solver-status-regression.json](solver-status-regression.json).\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "tests_passed": report["tests_passed"],
        "langfuse_env_loaded": report["langfuse_env_loaded"],
        "planner_unknown_status": model.solver_status,
        "unknown_candidate": unknown_reply["text"],
        "unknown_standalone": unresolved_standalone["text"],
        "infeasible": impossible_reply["text"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

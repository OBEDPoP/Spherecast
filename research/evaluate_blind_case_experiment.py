"""Post-hoc evaluation; this is the first phase allowed to read expected labels."""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT / "tests"))
from run_tests import contains_words  # noqa: E402

CASES = ROOT / "examples" / "cases"
RESULT = ROOT / "research" / "blind-case-api-results.json"
OUT_JSON = ROOT / "research" / "blind-api-model-evaluation.json"
OUT_MD = ROOT / "research" / "blind-api-model-evaluation.md"


def load_universes() -> dict[str, set[int]]:
    db = sqlite3.connect(f"file:{ROOT / 'data' / 'db.sqlite'}?mode=ro", uri=True)
    result = {}
    for table, field in (("Product", "products"), ("Supplier", "suppliers"), ("Warehouse", "warehouses")):
        result[field] = {int(row[0]) for row in db.execute(f"SELECT Id FROM {table}")}
    db.close()
    return result


def ids_from_items(check: dict[str, Any]) -> dict[str, set[int] | None]:
    kind = check["type"]
    items = check.get("items") or []
    if kind in ("end_stock_min", "start_stock_max_on_arrival", "start_stock_min"):
        return {
            "products": {int(x[0]) for x in items},
            "suppliers": None,
            "warehouses": {int(x[1]) for x in items},
            "weeks": {int(x[2]) for x in items},
        }
    if kind == "line_max":
        return {
            "products": {int(x[1]) for x in items},
            "suppliers": {int(x[0]) for x in items},
            "warehouses": {int(x[2]) for x in items},
            "weeks": {int(x[3]) for x in items},
        }
    return {
        "products": set(check["products"]) if check.get("products") is not None else None,
        "suppliers": set(check["suppliers"]) if check.get("suppliers") is not None else None,
        "warehouses": set(check["warehouses"]) if check.get("warehouses") is not None else None,
        "weeks": set(check["weeks"]) if check.get("weeks") is not None else None,
    }


def actual_scope(actual: dict[str, Any], universes: dict[str, set[int]], check: dict[str, Any]) -> dict[str, set[int] | None]:
    scope = actual.get("scope") or {}
    out: dict[str, set[int] | None] = {}
    for dim in ("products", "suppliers", "warehouses", "weeks"):
        raw = scope.get(dim)
        if raw is not None:
            out[dim] = set(map(int, raw))
        elif dim == "weeks":
            out[dim] = None
        else:
            out[dim] = universes[dim]

    # A supplier-wide order rule is effective only on catalogued supplier lanes.
    if check["type"] == "line_max" and scope.get("products") is None and scope.get("suppliers"):
        db = sqlite3.connect(f"file:{ROOT / 'data' / 'db.sqlite'}?mode=ro", uri=True)
        supplier_ids = tuple(scope["suppliers"])
        marks = ",".join("?" for _ in supplier_ids)
        out["products"] = {int(row[0]) for row in db.execute(
            f"SELECT ProductId FROM Supplier_Product WHERE SupplierId IN ({marks})", supplier_ids
        )}
        db.close()
    return out


def expected_value_set(check: dict[str, Any]) -> set[float] | None:
    if check.get("items"):
        kind = check["type"]
        if kind in ("end_stock_min", "start_stock_max_on_arrival", "start_stock_min"):
            return {float(item[3]) for item in check["items"]}
        if kind == "line_max":
            return {float(item[4]) for item in check["items"]}
    if "multiple" in check:
        return {float(check["multiple"])}
    if "value" in check:
        return {float(check["value"])}
    return None


def expected_guard_values(check: dict[str, Any]) -> set[float]:
    if check.get("type") == "line_max" and check.get("items"):
        return {float(item[5]) for item in check["items"] if len(item) > 5 and item[5] is not None}
    return set()


def contains_day_literal(text: str, value: float) -> bool:
    number = str(int(value)) if value.is_integer() else str(value)
    return re.search(rf"(?<!\d){re.escape(number)}\s*[- ]?days?\b", text, flags=re.IGNORECASE) is not None


def compare_check(actual: dict[str, Any], check: dict[str, Any], context_text: str, universes: dict[str, set[int]]) -> dict[str, Any]:
    expected_type = check["type"]
    expected_kind = expected_type
    kind_ok = actual.get("kind") == expected_kind
    want_scope = ids_from_items(check)
    got_scope = actual_scope(actual, universes, check)
    scope_dimensions = ("products", "suppliers", "warehouses")
    if expected_type == "line_max":
        # The challenge's low-level checker omits order variables that cannot
        # arrive inside the 13-week horizon. A supplier-wide rule can therefore
        # correctly cover a superset of the checker's actionable item tuples.
        scope_ok = all(
            want_scope[d] is None or want_scope[d].issubset(got_scope[d] or set())
            for d in scope_dimensions
        )
    else:
        scope_ok = all(
            want_scope[d] is None or got_scope[d] == want_scope[d]
            for d in scope_dimensions
        )

    expected_weeks = want_scope["weeks"]
    actual_weeks = got_scope["weeks"]
    if expected_type == "line_max" and actual_weeks is not None and expected_weeks is not None:
        weeks_ok = expected_weeks.issubset(actual_weeks)
        weeks_status = "includes_checker_eligible_weeks" if weeks_ok else "mismatch"
    elif expected_type in ("sum", "multiple", "cost_max", "lost_sales_max", "order_size_min", "stock_value_max"):
        weeks_ok: bool | None = (expected_weeks == actual_weeks)
        weeks_status = "exact" if weeks_ok else "mismatch"
    elif actual_weeks is None and expected_weeks is not None:
        # A null interval could mean a default arrival-aware window or all 13 weeks.
        weeks_ok = None
        weeks_status = "implicit_window_not_encoded"
    else:
        weeks_ok = expected_weeks is None or actual_weeks == expected_weeks
        weeks_status = "exact" if weeks_ok else "mismatch"

    wanted_values = expected_value_set(check)
    got_value = actual.get("value")
    unit = actual.get("unit")
    if unit == "days":
        value_ok = got_value is not None and contains_day_literal(context_text, float(got_value))
        value_status = "source_literal_match" if value_ok else "source_literal_mismatch"
    elif wanted_values is None:
        value_ok = got_value is None
        value_status = "not_applicable" if value_ok else "unexpected_value"
    else:
        value_ok = got_value is not None and {float(got_value)} == wanted_values
        value_status = "exact" if value_ok else "mismatch"

    expected_op = check.get("op")
    if expected_op is None:
        if expected_type in ("end_stock_min", "start_stock_min"):
            expected_op = ">="
        elif expected_type in ("line_max", "start_stock_max_on_arrival", "cost_max", "lost_sales_max", "order_size_min", "stock_value_max"):
            expected_op = "<="
        elif expected_type == "multiple":
            expected_op = "multiple_of"
    got_op = "multiple_of" if actual.get("operator") == "multiple_of" else actual.get("operator")
    if expected_type == "multiple":
        operator_ok = got_op == "multiple_of"
    else:
        operator_ok = expected_op is None or got_op == expected_op

    expected_measure = check.get("measure")
    measure_ok = expected_measure is None or actual.get("measure") == expected_measure
    expected_condition = "new_order_arrival" if expected_type == "start_stock_max_on_arrival" else None
    condition_ok = expected_condition is None or actual.get("condition") == expected_condition

    guard_values = expected_guard_values(check)
    guard_text = str(actual.get("guard") or "")
    guard_text_present = not guard_values or bool(guard_text)
    # The independent test schema only has free-text guard; it cannot represent
    # the threshold as a typed numeric field consumed safely by a compiler.
    guard_typed = not guard_values
    structural_match = kind_ok and scope_ok and value_ok and operator_ok and measure_ok and condition_ok and weeks_ok is not False and guard_typed
    return {
        "expected_type": expected_type,
        "actual_type": actual.get("kind"),
        "type_match": kind_ok,
        "scope_match": scope_ok,
        "expected_scope": {k: sorted(v) if v is not None else None for k, v in want_scope.items()},
        "actual_scope": {k: sorted(v) if v is not None else None for k, v in got_scope.items()},
        "weeks_match": weeks_ok,
        "weeks_status": weeks_status,
        "literal_value_match": value_ok,
        "literal_value_status": value_status,
        "expected_operator": expected_op,
        "actual_operator": got_op,
        "operator_match": operator_ok,
        "measure_match": measure_ok,
        "condition_match": condition_ok,
        "guard_expected_threshold_count": len(guard_values),
        "guard_text_present": guard_text_present,
        "guard_is_typed": guard_typed,
        "structural_match": structural_match,
    }


def greedy_check_matches(actual: list[dict[str, Any]], expected: list[dict[str, Any]], context_text: str, universes: dict[str, set[int]]) -> list[dict[str, Any]]:
    remaining = list(actual)
    matches = []
    for check in expected:
        candidates = [a for a in remaining if a.get("kind") == check.get("type")]
        if not candidates:
            matches.append({"expected_type": check["type"], "actual_type": None, "structural_match": False, "type_match": False})
            continue
        ranked = [(compare_check(a, check, context_text, universes), a) for a in candidates]
        ranked.sort(key=lambda pair: sum(bool(pair[0].get(k)) for k in ("scope_match", "literal_value_match", "operator_match", "measure_match", "condition_match")), reverse=True)
        result, chosen = ranked[0]
        remaining.remove(chosen)
        matches.append(result)
    return matches


def compare_capacity(expected_data: dict[str, Any], actual_changes: list[dict[str, Any]]) -> dict[str, Any]:
    expected = expected_data.get("capacity", [])
    actual = [x for x in actual_changes if x.get("kind") == "warehouse_capacity"]
    exp = {(int(x["warehouse"]), int(x["week"]), float(x["capacity"])) for x in expected}
    got = {(int(x["warehouse_id"]), int(x["week"]), float(x["value"])) for x in actual if x.get("warehouse_id") is not None and x.get("week") is not None and x.get("value") is not None}
    return {"expected_count": len(exp), "actual_count": len(got), "exact_match": exp == got, "expected": sorted(exp), "actual": sorted(got)}


def main() -> None:
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    universes = load_universes()
    scoring = json.loads((ROOT / "tests" / "scoring.json").read_text(encoding="utf-8-sig"))
    rows = []
    decision_totals = Counter()
    semantic_totals = Counter()

    for path in sorted(CASES.glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8-sig"))
        outputs = result["cases"][case["id"]]["turns"]
        for i, turn in enumerate(case["turns"]):
            observed = outputs[i]
            row: dict[str, Any] = {
                "case_id": case["id"],
                "turn_index": i + 1,
                "planner_message": turn["say"],
                "expected_types": turn["expect"],
                "skipped_by_harness": bool(observed.get("input_skipped")),
            }
            if observed.get("input_skipped"):
                row["decision_status"] = "skipped after prior unapproved proposal on a question-expected turn"
                rows.append(row)
                continue

            initial = observed.get("initial_decision")
            final = observed.get("final_decision")
            actual = observed.get("response_rounds", [])[-1].get("output", {}) if observed.get("response_rounds") else {}
            text = actual.get("response_text", observed.get("response_text", ""))
            expected_types = turn["expect"]
            mention_ok = contains_words(text, turn.get("mention", []))
            has_proposal_expectation = "proposal" in expected_types
            extra_question = bool(observed.get("unnecessary_question_before_proposal"))

            if final in expected_types:
                if final in ("question", "data_gap", "decline"):
                    status = "correct non-proposal" if mention_ok else "correct type; missing expected cause word"
                    decision_point = 1.0 if mention_ok else scoring["missing_words"]
                elif has_proposal_expectation:
                    status = "proposal disposition correct" if not extra_question else "proposal only after an unnecessary question"
                    decision_point = None if not extra_question else 0.0
                else:
                    status = "proposal accepted by the case among allowed replies; plan unscored"
                    decision_point = None
            elif final == "proposal" and not has_proposal_expectation:
                if turn.get("if_guessed"):
                    status = "proposal where clarification/decline expected; guessed plan cannot be tested without order output"
                    decision_point = None
                else:
                    status = "wrong proposal for a non-proposal case"
                    decision_point = scoring["guess"]
            else:
                status = "wrong disposition"
                decision_point = 0.0

            row.update({
                "initial_decision": initial,
                "final_decision": final,
                "response_text": text,
                "cause_words_match": mention_ok,
                "unnecessary_question_before_proposal": extra_question,
                "decision_status": status,
                "decision_stage_points_when_determinable": decision_point,
                "proposal_plan_cost_score": "not measured in this extraction-only experiment",
            })

            expected_after = turn.get("after_approval")
            if final == "proposal" and expected_after:
                new_ids = expected_after.get("new_rules", [])
                rules_by_id = {r["rule"]: r for r in expected_after.get("rules", [])}
                expected_checks = [check for rule_id in new_ids for check in rules_by_id.get(rule_id, {}).get("checks", [])]
                context_text = "\n".join(previous["say"] for previous in case["turns"][:i + 1])
                for attachment in observed.get("input", {}).get("attachments", []):
                    context_text += "\n" + attachment.get("text", "")
                matches = greedy_check_matches(actual.get("constraints", []), expected_checks, context_text, universes)
                capacity = compare_capacity(expected_after.get("data_changes", {}), actual.get("data_changes", []))
                row["expected_new_rule_ids"] = new_ids
                row["expected_check_count"] = len(expected_checks)
                row["candidate_constraint_count"] = len(actual.get("constraints", []))
                row["constraint_matches"] = matches
                row["constraint_dimensions"] = {
                    "type": sum(bool(m.get("type_match")) for m in matches),
                    "scope": sum(bool(m.get("scope_match")) for m in matches),
                    "literal_value": sum(bool(m.get("literal_value_match")) for m in matches),
                    "operator": sum(bool(m.get("operator_match")) for m in matches),
                    "condition": sum(bool(m.get("condition_match")) for m in matches),
                    "structural_match": sum(bool(m.get("structural_match")) for m in matches),
                }
                row["capacity_data_change_match"] = capacity
                row["operation"] = actual.get("operation")
                semantic_totals["expected_checks"] += len(expected_checks)
                for match in matches:
                    for field in ("type_match", "scope_match", "literal_value_match", "operator_match", "condition_match", "structural_match"):
                        if match.get(field) is not None:
                            semantic_totals[field] += int(bool(match.get(field)))
                    if match.get("guard_expected_threshold_count"):
                        semantic_totals["checks_needing_guard"] += 1
                        semantic_totals["guard_typed_present"] += int(bool(match.get("guard_is_typed")))
                if capacity["expected_count"]:
                    semantic_totals["capacity_rules"] += 1
                    semantic_totals["capacity_exact"] += int(capacity["exact_match"])
            elif final == "proposal" and not expected_after:
                row["unsafe_or_unexpected_proposal"] = True

            decision_totals["turns"] += 1
            decision_totals["correct_disposition_and_cause"] += int(status in ("correct non-proposal", "proposal disposition correct", "proposal accepted by the case among allowed replies; plan unscored"))
            decision_totals["unnecessary_questions"] += int(extra_question)
            decision_totals["wrong_proposals"] += int(final == "proposal" and not has_proposal_expectation)
            decision_totals["proposal_expected_turns"] += int(has_proposal_expectation)
            decision_totals["proposal_disposition_passes"] += int(final == "proposal" and has_proposal_expectation and not extra_question)
            decision_totals["nonproposal_expected_turns"] += int(not has_proposal_expectation)
            if not has_proposal_expectation:
                decision_totals["nonproposal_correct_type_and_cause"] += int(final in expected_types and mention_ok)
            rows.append(row)

    cases_completed = len(result["cases"])
    phase1 = json.loads((ROOT / "research" / "blind-framework-design.json").read_text(encoding="utf-8"))
    p1 = phase1["usage"]
    p1_cost = p1.get("input_tokens", 0) * 2 / 1_000_000 + p1.get("output_tokens", 0) * 10 / 1_000_000
    search_events = [x for x in phase1["raw_response"].get("output", []) if x.get("type") == "web_search_call"]
    conservative_search_cost = len(search_events) * 10 / 1000
    p2_cost = float(result["estimated_api_cost_so_far_usd"])
    langfuse_verification = json.loads((ROOT / "research" / "langfuse-blind-trace-verification.json").read_text(encoding="utf-8"))
    report = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "Independent API model framework, blinded application to original 17 challenge cases",
        "blind_design_source_commit": "bf829ea",
        "model": result["model"],
        "reasoning_effort": "medium",
        "design_phase": {
            "response_id": phase1["response_id"],
            "usage": p1,
            "api_token_cost_estimate_usd": round(p1_cost, 6),
            "web_search_observation_count": len(search_events),
            "web_search_cost_upper_estimate_usd": round(conservative_search_cost, 6),
            "elapsed_seconds": phase1["elapsed_seconds"],
            "langfuse_trace_id": phase1["langfuse"].get("trace_id"),
        },
        "case_application_phase": {
            "cases_completed": cases_completed,
            "model_calls": sum(len(t.get("response_rounds", [])) for c in result["cases"].values() for t in c.get("turns", [])),
            "usage": result["usage_so_far"],
            "api_cost_estimate_usd": p2_cost,
            "elapsed_seconds": result["elapsed_seconds_so_far"],
            "langfuse_trace_ids": {k: v.get("langfuse_trace_id") for k, v in result["cases"].items()},
        },
        "langfuse_delivery": langfuse_verification,
        "combined_api_cost_upper_estimate_usd": round(p1_cost + conservative_search_cost + p2_cost, 6),
        "decision_totals": dict(decision_totals),
        "semantic_totals": dict(semantic_totals),
        "limitations": [
            "This phase tests model interpretation and disposition only. It does not run CP-SAT, verify orders, or measure official plan/cost points.",
            "Day-based stock values are retained as days for a deterministic compiler; the post-hoc check confirms literals but not the resulting unit conversion.",
            "The test JSON schema gives exceptions only as prose; guards with numeric thresholds are therefore not safely executable without a typed guard field.",
            "An unspecified week list leaves default-window semantics implicit; a deterministic compiler must define that convention and the horizon edge.",
            "Langfuse SDK export emitted timeout warnings. API trace IDs were recorded, but a follow-up read timed out/DNS-failed, so delivery is not confirmed. Exact inputs and responses are preserved locally.",
        ],
        "traces_local": "research/blind-case-api-events.jsonl and research/blind-framework-design.json",
        "rows": rows,
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        "# Blind API model experiment: post-hoc evaluation",
        "",
        f"- Model: `{report['model']}`; reasoning effort: medium.",
        "- Design source: original challenge commit `bf829ea` only; no later solution code or research was sent.",
        "- Cases: 17; sequential model responses: " + str(report["case_application_phase"]["model_calls"]) + ".",
        f"- Phase 1 elapsed: {phase1['elapsed_seconds']:.1f}s; phase 2 elapsed: {result['elapsed_seconds_so_far']:.1f}s.",
        f"- Estimated combined API usage: **${report['combined_api_cost_upper_estimate_usd']:.2f}** (conservative, includes token charges and observed search actions).",
        "- The case prompts contained only the current planner message, its files, full company data, and the blind model's prior outputs. Expected fields were excluded and used only here after the API run completed.",
        "- This is an interpretation/disposition test. It did not compute plans, call CP-SAT, or earn official cost points.",
        "",
        "## Decision results",
        "",
        f"- Clean proposal dispositions (proposal expected, no unnecessary question): {decision_totals['proposal_disposition_passes']} / {decision_totals['proposal_expected_turns']}.",
        f"- Non-proposal turns with expected type and cause terms: {decision_totals['nonproposal_correct_type_and_cause']} / {decision_totals['nonproposal_expected_turns']}.",
        f"- Unnecessary questions on proposal-expected turns: {decision_totals['unnecessary_questions']}.",
        f"- Proposal on a turn whose expected set excluded proposal: {decision_totals['wrong_proposals']}.",
        "",
        "## Extracted rule fidelity",
        "",
        f"- Expected low-level checks tested against model candidates: {semantic_totals.get('expected_checks', 0)}.",
        f"- Matching rule kinds: {semantic_totals.get('type_match', 0)} / {semantic_totals.get('expected_checks', 0)}.",
        f"- Matching scopes: {semantic_totals.get('scope_match', 0)} / {semantic_totals.get('expected_checks', 0)}.",
        f"- Matching literal values/units: {semantic_totals.get('literal_value_match', 0)} / {semantic_totals.get('expected_checks', 0)}.",
        f"- Matching operators: {semantic_totals.get('operator_match', 0)} / {semantic_totals.get('expected_checks', 0)}.",
        f"- Complete machine-structured checks (including guards and explicit week scope): {semantic_totals.get('structural_match', 0)} / {semantic_totals.get('expected_checks', 0)}.",
        f"- Exception checks needing a guard: {semantic_totals.get('checks_needing_guard', 0)}; typed guard fields available in the test schema: {semantic_totals.get('guard_typed_present', 0)}.",
        f"- Warehouse-capacity rule patches exactly matched: {semantic_totals.get('capacity_exact', 0)} / {semantic_totals.get('capacity_rules', 0)}.",
        "",
        "## Per-turn results",
        "",
        "| Case/turn | Expected | Model | Disposition | Rule fidelity notes |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        if row.get("skipped_by_harness"):
            md.append(f"| {row['case_id']} #{row['turn_index']} | {', '.join(row['expected_types'])} | — | skipped after prior proposal | — |")
            continue
        notes = []
        if "constraint_dimensions" in row:
            d = row["constraint_dimensions"]
            notes.append(f"checks {d['structural_match']}/{row['expected_check_count']} structurally matched")
            if row.get("capacity_data_change_match", {}).get("expected_count"):
                notes.append("capacity patch " + ("exact" if row["capacity_data_change_match"]["exact_match"] else "mismatch"))
        if row.get("unsafe_or_unexpected_proposal"):
            notes.append("proposal where question/decline expected")
        if row.get("unnecessary_question_before_proposal"):
            notes.append("unnecessary question")
        notes_text = "; ".join(notes) or "no rule payload to compare"
        md.append(f"| {row['case_id']} #{row['turn_index']} | {', '.join(row['expected_types'])} | {row.get('final_decision','—')} | {row.get('decision_status','')} | {notes_text} |")
    md += [
        "",
        "## What the baseline revealed",
        "",
        "1. The model was concise and usually selected a plausible action, but it asked for the checkpoint on ordinary safety-stock requests (ex-01 and ex-16) and asked for measurement choices from a valid policy (ex-09). The challenge expects a stable safety-stock convention. That convention needs to be encoded once in deterministic policy semantics, not rediscovered on each message.",
        "2. The model emitted `start_stock_min` for snack/safety-stock requests where the checker expects `end_stock_min` (ex-05 and ex-12). The extraction prompt did not provide an authoritative checkpoint convention, so its outputs were inconsistent.",
        "3. The 90-day request (ex-13) was proposed although the challenge expects a question or decline after feasibility analysis. This is precisely where a solver preflight and rule-core diagnostic must override a semantically valid extraction.",
        "4. The weekly exception rules carried their threshold only in free text (`guard`), not a typed comparator/value/unit. That contract cannot safely compile without another model pass or brittle parsing.",
        "5. The CSV extraction (ex-17), attachment precedence (ex-08), explicit replacement/removal (ex-07), sum limits (ex-06/ex-14), multiple (ex-10), category exception (ex-12), and warehouse capacity changes (ex-15) are useful positives, with fidelity details in the table and JSON.",
        "6. The model did not run a planner. No conclusion about order correctness, feasibility, cost, optimality, or official score follows from these results.",
        "",
        "## Research from the blind design pass",
        "",
        "- [Google OR-Tools CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver/): distinguish feasible, optimal, infeasible and unresolved solver statuses.",
        "- [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html): commit rule revisions and verified plan state atomically.",
        "- [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs): constrain output shape, while still validating business semantics.",
        "- Exact queries, source excerpts, complete API response, token usage and the model's full framework are in [blind-framework-design.json](blind-framework-design.json).",
        "",
        "## Langfuse status",
        "",
        f"The SDK emitted transient export timeout warnings. One missing generation was replayed from the saved local response without another OpenAI call. Read-back then confirmed **{langfuse_verification['observed_generations']} / {langfuse_verification['expected_generations']} generations across {langfuse_verification['complete_traces']} / {langfuse_verification['checked_traces']} traces** in Langfuse. Open [Langfuse](https://cloud.langfuse.com) and search trace names `blind-framework-design` or `blind-case-ex-<id>`. Trace IDs and the verification record are in [langfuse-blind-trace-verification.json](langfuse-blind-trace-verification.json).",
        "",
        "## Full records",
        "",
        "- Exact model design, full prompts and search outputs: [blind-framework-design.json](blind-framework-design.json).",
        "- Exact case prompts, full API outputs, usage and IDs: [blind-case-api-events.jsonl](blind-case-api-events.jsonl).",
        "- Case-level outcomes and post-hoc check comparison: [blind-api-model-evaluation.json](blind-api-model-evaluation.json).",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({
        "evaluation_json": str(OUT_JSON),
        "evaluation_markdown": str(OUT_MD),
        "decision_totals": dict(decision_totals),
        "semantic_totals": dict(semantic_totals),
        "combined_api_cost_upper_estimate_usd": report["combined_api_cost_upper_estimate_usd"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

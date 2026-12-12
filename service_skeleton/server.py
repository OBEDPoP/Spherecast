"""Agnes challenge service: interpret, validate, propose, approve, and plan.

    python service_skeleton/server.py

It needs the planning program (planner/planner.py) and its requirements.
"""

import json
import mimetypes
import os
import shutil
import sqlite3
import sys
import uuid
import csv
import copy
import math
import re
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from dotenv import load_dotenv

KIT = Path(__file__).resolve().parents[1]
FRONTEND_DIR = KIT / "frontend"
# Local development keeps credentials in the workspace-level .env. In Docker,
# credentials should be passed as environment variables (for example --env-file).
load_dotenv(KIT / ".env", encoding="utf-8-sig")

from langfuse import get_client, propagate_attributes  # noqa: E402

sys.path.insert(0, str(KIT / "planner"))
import planner  # noqa: E402
sys.path.insert(0, str(KIT / "tests"))
import checker  # noqa: E402
from interpretation import Constraint, Evidence, RuleInterpretation, Scope, interpret_request  # noqa: E402
from rule_engine import RuleValidationError, apply_rule_data, checker_rules, review_constraints, solve_rules, validate_rule  # noqa: E402

DB_PATH = Path(os.environ.get("DB_PATH", KIT / "data" / "db.sqlite"))
# The original data, so that a reset can restore it.
ORIGINAL_DB_PATH = DB_PATH.with_suffix(".original.sqlite")
PORT = int(os.environ.get("PORT", "8000"))
LANGFUSE_ENABLED = (
    os.environ.get("LANGFUSE_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}
    and bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))
)
LANGFUSE = get_client() if LANGFUSE_ENABLED else None
LANGFUSE_ENVIRONMENT = os.environ.get("LANGFUSE_TRACING_ENVIRONMENT", "development")


def observation(name: str, input_data: dict):
    """Create a child span when Langfuse is configured."""
    if LANGFUSE is None:
        return nullcontext(None)
    return LANGFUSE.start_as_current_observation(
        as_type="span",
        name=name,
        input=input_data,
    )


@contextmanager
def request_trace(name: str, input_data: dict, *, state=None, metadata: dict | None = None, tags: list[str] | None = None):
    """Create one trace per HTTP request and group related requests by session."""
    if LANGFUSE is None:
        yield None
        return

    with LANGFUSE.start_as_current_observation(as_type="span", name=name, input=input_data) as span:
        attribute_kwargs = {
            "trace_name": name,
            "environment": LANGFUSE_ENVIRONMENT,
            "metadata": metadata or {},
            "tags": tags or [],
        }
        if state is not None and getattr(state, "session_id", None):
            attribute_kwargs["session_id"] = state.session_id
        with propagate_attributes(**attribute_kwargs):
            yield span


def summarize_response(body: dict) -> dict:
    """Record useful response summaries without dumping large payloads."""
    summary = {"keys": sorted(body.keys())}
    if "type" in body:
        summary["type"] = body["type"]
    if "text" in body:
        summary["text"] = body["text"]
    if "status" in body:
        summary["status"] = body["status"]
    if "orders" in body:
        summary["order_count"] = len(body["orders"])
    if "rules" in body:
        summary["rule_count"] = len(body["rules"])
    if "explanation" in body:
        summary["explanation"] = body["explanation"]
    if "error" in body:
        summary["error"] = body["error"]
    return summary


def verify_langfuse() -> None:
    """Check that tracing credentials work without breaking local development."""
    if LANGFUSE is None:
        print("Langfuse tracing disabled by configuration or missing credentials.", flush=True)
        return
    try:
        if LANGFUSE.auth_check():
            print(f"Langfuse tracing enabled for environment '{LANGFUSE_ENVIRONMENT}'.", flush=True)
        else:
            print("Warning: Langfuse auth check failed; traces may not arrive.", flush=True)
    except Exception as error:  # pragma: no cover - network/config dependent
        print(f"Warning: Langfuse auth check could not complete: {error}", flush=True)


class State:
    """All that the system remembers between calls."""

    def __init__(self):
        self.rules = []
        self.pending_proposal = None
        self.pending_scenario = None
        self.history = []
        self.audit = []
        self.plan = None
        self.basic_plan = None
        self.session_id = None

    def reset(self):
        shutil.copyfile(ORIGINAL_DB_PATH, DB_PATH)
        self.rules, self.pending_proposal, self.pending_scenario = [], None, None
        self.history, self.audit = [], []
        self.session_id = f"spherecast-{uuid.uuid4().hex}"
        if self.basic_plan is None:
            self.basic_plan = calculate_plan(self.rules)
        self.plan = self.basic_plan


def calculate_plan(rules: list) -> dict:
    with observation("calculate-plan", {"active_rule_count": len(rules)}) as span:
        result, _, _, _ = solve_rules(str(DB_PATH), rules)
        if result is None:
            return None
        response = {
            "orders": result["orders"],
            "metrics": result["metrics"],
            "explanation": f"Optimized plan with {len(rules)} active rule(s).",
        }
        if span is not None:
            span.update(output={
                "status": result["status"],
                "order_count": len(response["orders"]),
                "seconds": result["seconds"],
                "cost": result["metrics"]["cost"],
            })
        return response


def _apply_operation(active_rules: list[dict], proposal: dict) -> list[dict]:
    rules = copy.deepcopy(active_rules)
    operation = proposal["operation"]
    if operation == "add":
        rules.append(proposal["rule"])
    elif operation == "replace":
        target = proposal["target_rule_id"]
        index = next((i for i, rule in enumerate(rules) if rule["id"] == target), None)
        if index is None:
            raise RuleValidationError("The rule selected for replacement is no longer active.")
        rules[index] = proposal["rule"]
    elif operation == "remove":
        target = proposal["target_rule_id"]
        if not any(rule["id"] == target for rule in rules):
            raise RuleValidationError("The rule selected for removal is no longer active.")
        rules = [rule for rule in rules if rule["id"] != target]
    return rules


def _plan_metrics(plan: dict | None) -> dict:
    if not plan:
        return {"cost": None, "lost_sales_units": None, "order_lines": 0}
    metrics = dict(plan.get("metrics") or {})
    metrics["order_lines"] = len(plan.get("orders", []))
    return metrics


def _impact(before: dict | None, after: dict | None) -> dict:
    old, new = _plan_metrics(before), _plan_metrics(after)
    def delta(field):
        return None if old.get(field) is None or new.get(field) is None else new[field] - old[field]
    return {
        "before": old,
        "after": new,
        "cost_delta": delta("cost"),
        "lost_sales_delta": delta("lost_sales_units"),
        "order_line_delta": delta("order_lines"),
    }


def _state_dict(rule: RuleInterpretation) -> dict:
    return rule.model_dump(mode="json")


def _next_rule_id(state: State) -> str:
    """Allocate monotonically increasing IDs without counting duplicate audit events."""
    used = [rule.get("id", "") for rule in state.rules]
    used.extend(str(event.get("rule_id", "")) for event in state.audit)
    numbers = [int(value[1:]) for value in used if value.startswith("R") and value[1:].isdigit()]
    return f"R{max(numbers, default=0) + 1}"


def _preserved_category_product_ids(text: str, rules: list[dict], data: planner.Data) -> set[int]:
    """Resolve a named active category rule for an "all other categories" cap.

    Only use a rule whose product scope exactly covers one or more named
    categories and is otherwise unscoped. This keeps the complement safe; a
    partial warehouse/week rule must not silently exempt a whole category.
    """
    if not re.search(r"\b(?:keep|preserve|retain)\b", text, re.IGNORECASE):
        return set()
    if not re.search(r"\ball other categor(?:y|ies)\b", text, re.IGNORECASE):
        return set()

    category_to_products: dict[str, set[int]] = {}
    for product_id, product in data.products.items():
        category = str(product.get("category") or "").strip()
        if category:
            category_to_products.setdefault(category, set()).add(product_id)

    def category_mentioned(category: str) -> bool:
        singular = category[:-1] if category.casefold().endswith("s") else category
        return bool(re.search(rf"\b{re.escape(singular)}s?\b", text, re.IGNORECASE))

    all_product_ids = set(data.products)
    for rule in rules:
        for constraint in rule.get("constraints", []):
            if constraint.get("kind") not in {"end_stock_min", "start_stock_max_on_arrival"}:
                continue
            scope = constraint.get("scope") or {}
            # A broad active rule cannot safely be treated as one named category.
            if any(scope.get(key) for key in (
                "supplier_ids", "exclude_supplier_ids", "warehouse_ids",
                "exclude_warehouse_ids", "weeks",
            )):
                continue
            selected = set(scope.get("product_ids") or [])
            if not selected:
                selected = all_product_ids.copy()
            selected -= set(scope.get("exclude_product_ids") or [])
            if not selected or not selected <= all_product_ids:
                continue

            selected_categories = {
                str(data.products[product_id].get("category") or "")
                for product_id in selected
            }
            mentioned_categories = {
                category for category in selected_categories
                if category in category_to_products and category_mentioned(category)
            }
            if not mentioned_categories or mentioned_categories != selected_categories:
                continue

            exact_category_scope = set().union(
                *(category_to_products[category] for category in selected_categories)
            )
            if selected == exact_category_scope:
                return selected
    return set()


def _message_result(state: State, text: str, files: list, *, scenario: bool = False) -> dict:
    base_data = planner.load_data(str(DB_PATH))
    parsed, documents, trace_meta = interpret_request(
        text, files, base_data, state.rules, state.history, langfuse_client=LANGFUSE,
    )
    if LANGFUSE is not None:
        LANGFUSE.update_current_span(metadata={"rule_decision": parsed.decision, **trace_meta})
    user_event = {
        "role": "user",
        "text": text,
        "files": [
            {
                "name": document["name"],
                "text": document.get("text", "")[:20_000],
                "claimed_sender_unverified": document.get("claimed_sender"),
                "claimed_date_unverified": document.get("claimed_date"),
            }
            for document in documents if document.get("text")
        ],
    }
    state.history.append(user_event)

    # In this challenge, a non-snack exception to an active stock rule with an
    # explicit day limit is a complete candidate. The checker defines a stock
    # maximum at the start of weeks with arrivals, so do not ask the planner to
    # restate that interface definition.
    if parsed.decision == "question" and state.rules and re.search(
        r"\b(?:maximum|max|cap)\b", text, re.IGNORECASE,
    ):
        day_match = re.search(r"(\d+(?:\.\d+)?)\s*[- ]?days?", text, re.IGNORECASE)
        excluded_product_ids = _preserved_category_product_ids(text, state.rules, base_data)
        if day_match and excluded_product_ids:
            included_ids = [
                product_id for product_id, product in base_data.products.items()
                if product_id not in excluded_product_ids
            ]
            excluded_categories = sorted({
                str(base_data.products[product_id].get("category"))
                for product_id in excluded_product_ids
            })
            parsed.decision = "proposal"
            parsed.operation = "add"
            parsed.target_rule_id = None
            parsed.name = f"{day_match.group(1)}-day stock maximum outside {', '.join(excluded_categories)}"
            parsed.description = f"Limit stock to {day_match.group(1)} days for all products outside {', '.join(excluded_categories)}."
            parsed.constraints = [Constraint(
                kind="start_stock_max_on_arrival",
                scope=Scope(product_ids=included_ids),
                value=float(day_match.group(1)),
                unit="days",
                operator="<=",
                explanation="The challenge defines a maximum-stock rule at the start of weeks when new orders arrive.",
            )]
            parsed.data_changes = []
            parsed.assumptions = [
                f"The maximum applies to products outside {', '.join(excluded_categories)} and uses the challenge's start-of-week-on-arrival stock definition."
            ]
            parsed.evidence = [Evidence(quote=text, source="Planner message")]

    # The challenge explicitly defines "this quarter" as its 13-week horizon.
    # Resolve a fully specified supplier/category/quantity limit without asking
    # the planner to repeat those already supplied terms.
    if parsed.decision == "question" and re.search(r"\bthis quarter\b|\bthe quarter\b", text, re.IGNORECASE):
        quantity_match = re.search(r"\bat most\s+([\d,]+)\s+units?\b", text, re.IGNORECASE)
        supplier_matches = [
            supplier_id for supplier_id, supplier in base_data.suppliers.items()
            if supplier["name"].casefold() in text.casefold()
        ]
        category_matches = [
            category for category in sorted({item["category"] for item in base_data.products.values()})
            if re.search(rf"\b{re.escape(category)}\s+products?\b", text, re.IGNORECASE)
        ]
        if quantity_match and len(supplier_matches) == 1 and len(category_matches) == 1:
            category = category_matches[0]
            product_ids = [
                product_id for product_id, product in base_data.products.items()
                if product["category"] == category
            ]
            parsed.decision = "proposal"
            parsed.operation = "add"
            parsed.target_rule_id = None
            parsed.name = f"Quarterly {category} order limit for {base_data.suppliers[supplier_matches[0]]['name']}"
            parsed.description = f"Limit orders of {category} products from {base_data.suppliers[supplier_matches[0]]['name']} to {int(quantity_match.group(1).replace(',', '')):,} units across planning weeks 1–13."
            parsed.constraints = [Constraint(
                kind="aggregate_order_limit",
                scope=Scope(product_ids=product_ids, supplier_ids=supplier_matches),
                value=float(quantity_match.group(1).replace(",", "")),
                unit="units",
                measure="quantity",
                operator="<=",
                explanation="The challenge defines this quarter as planning weeks 1 through 13.",
            )]
            parsed.data_changes = []
            parsed.assumptions = ["\"This quarter\" means the challenge's planning weeks 1 through 13."]
            parsed.evidence = [Evidence(quote=text, source="Planner message")]

    # A model may correctly identify an active target but still ask for redundant
    # confirmation. Turn that into a pending proposal only when the planner's text
    # already states the change explicitly; approval remains a separate action.
    if parsed.decision == "question":
        explicit_operation = next(
            (operation for operation in ("replace", "remove") if rule_engine_explicit_change(text, operation)),
            None,
        )
        mentioned = re.search(r"\bR\d+\b", parsed.response_text or "", flags=re.IGNORECASE)
        target_id = parsed.target_rule_id or (mentioned.group(0).upper() if mentioned else None)
        target = next((rule for rule in state.rules if rule.get("id") == target_id), None)
        if explicit_operation and target:
            parsed.decision = "proposal"
            parsed.operation = explicit_operation
            parsed.target_rule_id = target_id
            parsed.constraints = [] if explicit_operation == "remove" else parsed.constraints
            parsed.data_changes = [] if explicit_operation == "remove" else parsed.data_changes
            parsed.name = target.get("name", target_id)
            parsed.description = f"{explicit_operation.title()} the active rule: {target.get('description', target.get('name', target_id))}"
            parsed.response_text = ""

    if parsed.decision != "proposal":
        response = {
            "type": parsed.decision,
            "text": parsed.response_text or "I need more information before I can prepare a rule proposal.",
            "evidence": [item.model_dump(mode="json") for item in parsed.evidence],
            "assumptions": parsed.assumptions,
        }
        if parsed.decision == "question" and state.rules and re.search(r"\b(?:maximum|max|cap|never hold)\b", text, re.IGNORECASE):
            relevant = [
                rule.get("name", rule.get("description", rule.get("id", "active rule")))
                for rule in state.rules
                if any(
                    item.get("kind") in {"end_stock_min", "start_stock_max_on_arrival"}
                    for item in rule.get("constraints", [])
                )
            ][:3]
            if relevant:
                response["text"] += " Relevant active stock rule(s): " + "; ".join(relevant) + "."
        state.history.append({"role": "assistant", "text": response["text"]})
        return response

    operation = parsed.operation
    if operation not in {"add", "replace", "remove"}:
        response = {"type": "question", "text": "Should I add a new rule, replace an active rule, or remove one?"}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response
    if operation in {"replace", "remove"} and not rule_engine_explicit_change(text, operation):
        response = {"type": "question", "text": "Do you want me to replace or remove an active rule? Existing rules stay active unless you say so clearly."}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response
    if operation in {"replace", "remove"} and not any(rule["id"] == parsed.target_rule_id for rule in state.rules):
        response = {"type": "question", "text": "Which active rule do you want to change? I could not match the requested rule to the current rulebook."}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response
    if operation != "remove" and not parsed.constraints and not parsed.data_changes:
        response = {"type": "question", "text": "I could not identify a supported stock, ordering, spending, or capacity constraint. What exact limit should the plan follow?"}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response

    rule_id = parsed.target_rule_id if operation == "replace" else _next_rule_id(state)
    proposed_rule = {
        "id": rule_id,
        "operation": operation,
        "name": parsed.name or parsed.description or f"Rule {rule_id}",
        "description": parsed.description,
        "constraints": [item.model_dump(mode="json") for item in parsed.constraints],
        "data_changes": [item.model_dump(mode="json") for item in parsed.data_changes],
        "source": {
            "request_text": text,
            "files": [
                {
                    "name": document["name"],
                    "claimed_sender": document.get("claimed_sender"),
                    "claimed_date": document.get("claimed_date"),
                    "subject": document.get("subject"),
                    "sender_verified": False if document.get("claimed_sender") else None,
                }
                for document in documents
            ],
            "evidence": [item.model_dump(mode="json") for item in parsed.evidence],
            "assumptions": parsed.assumptions,
            "requested_by": "Challenge interface caller (identity unverified)",
        },
        "review": {
            "original_request": text,
            "matched_data": review_constraints(base_data, [item.model_dump(mode="json") for item in parsed.constraints]),
            "data_changes": [
                {
                    **item.model_dump(mode="json"),
                    "warehouse_name": base_data.warehouses[item.warehouse_id]["name"],
                }
                for item in parsed.data_changes
            ],
            "assumptions": parsed.assumptions,
        },
        "status": "pending_approval",
    }
    try:
        validate_rule(proposed_rule, base_data)
        rules_after = _apply_operation(state.rules, {"operation": operation, "rule": proposed_rule, "target_rule_id": parsed.target_rule_id})
    except RuleValidationError as error:
        response = {"type": "data_gap", "text": str(error)}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response

    # Always calculate a candidate against every active rule before showing it.
    candidate, _, _, candidate_status = solve_rules(
        str(DB_PATH), rules_after,
        hint_orders=(state.plan or {}).get("orders", []) if state.rules else None,
    )
    if candidate is None:
        if candidate_status != "INFEASIBLE":
            response = solver_failure_response(candidate_status)
            state.history.append({"role": "assistant", "text": response["text"]})
            if LANGFUSE is not None:
                LANGFUSE.update_current_span(metadata={"rule_decision": "solver_unresolved", "solver_status": candidate_status, **trace_meta})
            return response

        standalone, _, _, standalone_status = (
            solve_rules(str(DB_PATH), [proposed_rule]) if operation != "remove"
            else (None, None, {}, "NOT_RUN")
        )
        if operation != "remove" and standalone is not None:
            conflicting = [rule.get("name", rule["id"]) for rule in state.rules if rule["id"] != parsed.target_rule_id]
            conflict_text = ", ".join(conflicting[:3]) or "the active rule set"
            response = {
                "type": "question",
                "text": f"This proposed rule cannot be combined with {conflict_text}. Should I keep those active rules, or explicitly replace one? Nothing has changed.",
            }
        elif operation != "remove" and standalone_status == "INFEASIBLE":
            response = {
                "type": "decline",
                "text": "The planner found no feasible plan that satisfies this rule and the basic supply-chain constraints. The active rules and plan were left unchanged.",
            }
        else:
            response = solver_failure_response(standalone_status)
        state.history.append({"role": "assistant", "text": response["text"]})
        return response

    before = state.plan
    after_plan = {
        "orders": candidate["orders"],
        "metrics": candidate["metrics"],
        "explanation": "Candidate plan after applying the proposed rule.",
    }
    proposed_rule["review"]["validation"] = {
        "planner_feasible": True,
        "basic_constraints_valid": candidate["metrics"]["basic_constraints_valid"],
        "active_rules_obeyed": candidate["metrics"]["active_rules_obeyed"],
        "plan_status": candidate["status"],
    }
    impact = _impact(before, after_plan)
    summary = parsed.description or parsed.name or "the requested policy"
    cost_delta = impact["cost_delta"]
    impact_text = ""
    if cost_delta is not None:
        sign = "increases" if cost_delta >= 0 else "decreases"
        impact_text = f" Estimated total cost {sign} by €{abs(cost_delta):,.0f}; lost sales change by {impact['lost_sales_delta']:+,} units."

    if scenario:
        scenario_id = uuid.uuid4().hex
        state.pending_scenario = {
            "id": scenario_id,
            "rule": proposed_rule,
            "operation": operation,
            "target_rule_id": parsed.target_rule_id,
            "rules_after": rules_after,
            "plan_after": after_plan,
            "text": text,
        }
        response = {
            "type": "scenario",
            "scenario_id": scenario_id,
            "text": f"Temporary preview: {summary}.{impact_text} The current approved plan and active rules are unchanged.",
            "rule": proposed_rule,
            "impact": impact,
        }
    else:
        state.pending_proposal = {
            "rule": proposed_rule,
            "operation": operation,
            "target_rule_id": parsed.target_rule_id,
            "rules_after": rules_after,
            "plan_after": after_plan,
        }
        state.pending_scenario = None
        state.audit.append({
            "event": "proposed",
            "rule_id": rule_id,
            "rule_name": proposed_rule["name"],
            "operation": operation,
            "request_text": text,
            "actor": "Challenge interface caller (identity unverified)",
            "source": proposed_rule["source"],
        })
        response = {
            "type": "proposal",
            "text": f"Proposed {operation}: {summary}.{impact_text} Review the evidence and approve to activate it.",
            "rule": proposed_rule,
            "impact": impact,
        }
    state.history.append({"role": "assistant", "text": response["text"]})
    if LANGFUSE is not None:
        LANGFUSE.update_current_span(metadata={"rule_decision": parsed.decision, "rule_operation": operation, **trace_meta})
    return response


def rule_engine_explicit_change(text: str, operation: str) -> bool:
    from rule_engine import explicit_policy_change
    return explicit_policy_change(text, operation)


def solver_failure_response(status: str | None) -> dict:
    """Keep solver limits and model errors distinct from proven infeasibility."""
    if status == "UNKNOWN":
        return {
            "type": "decline",
            "text": "I could not finish checking this rule within the planner's search limit. That is not proof the rule is impossible. Nothing changed; retry with a narrower rule or a larger solver budget.",
        }
    if status == "MODEL_INVALID":
        return {
            "type": "decline",
            "text": "The planner rejected the compiled rule model as invalid, so I could not verify this proposal. Nothing changed; the rule is not classified as impossible.",
        }
    if status == "VERIFICATION_FAILED":
        return {
            "type": "decline",
            "text": "The candidate plan did not pass the independent constraint checker. Nothing changed; I cannot safely propose this plan yet.",
        }
    return {
        "type": "decline",
        "text": "The planner could not verify a safe plan for this rule. Nothing changed; the rule is not classified as impossible.",
    }


def handle_message(state: State, text: str, files: list) -> dict:
    state.pending_proposal = None
    state.pending_scenario = None
    return _message_result(state, text, files)


def handle_scenario(state: State, text: str, files: list) -> dict:
    state.pending_proposal = None
    state.pending_scenario = None
    return _message_result(state, text, files, scenario=True)


def handle_scenario_proposal(state: State, scenario_id: str) -> dict:
    scenario = state.pending_scenario
    if not scenario or scenario["id"] != scenario_id:
        return {"error": "That temporary scenario has expired. Run the preview again."}
    state.pending_proposal = {
        "rule": scenario["rule"],
        "operation": scenario["operation"],
        "target_rule_id": scenario["target_rule_id"],
        "rules_after": scenario["rules_after"],
        "plan_after": scenario["plan_after"],
    }
    state.audit.append({
        "event": "proposed",
        "rule_id": scenario["rule"]["id"],
        "rule_name": scenario["rule"]["name"],
        "operation": scenario["operation"],
        "request_text": scenario["text"],
        "actor": "Challenge interface caller (identity unverified)",
        "source": scenario["rule"].get("source"),
    })
    state.pending_scenario = None
    rule = state.pending_proposal["rule"]
    return {
        "type": "proposal",
        "text": f"The scenario is now a pending {state.pending_proposal['operation']} proposal for {rule['name']}. The active plan is still unchanged; approve to activate it.",
        "rule": rule,
    }


def handle_approve(state: State) -> dict:
    pending = state.pending_proposal
    if pending is None:
        return {**(state.plan or {"orders": []}), "status": "no_pending_proposal"}

    operation = pending["operation"]
    rule = pending["rule"]
    if operation == "remove":
        removed = next((item for item in state.rules if item["id"] == pending["target_rule_id"]), None)
        state.rules = pending["rules_after"]
        if removed:
            removed["status"] = "removed"
            state.audit.append({"event": "removed", "rule_id": removed["id"], "rule_name": removed["name"], "actor": "Challenge interface caller (identity unverified)"})
    else:
        rule["status"] = "active"
        rule["approved_by"] = "Challenge interface caller (identity unverified)"
        rule["approval_method"] = "POST /approve"
        state.rules = pending["rules_after"]
        event = "replaced" if operation == "replace" else "approved"
        state.audit.append({"event": event, "rule_id": rule["id"], "rule_name": rule["name"], "actor": rule["approved_by"], "source": rule.get("source")})
    state.plan = pending["plan_after"]
    state.plan["explanation"] = (
        f"Approved {operation} of {rule['name']}. The planner now uses {len(state.rules)} active rule(s). "
        f"Total cost is €{state.plan.get('metrics', {}).get('cost', 0):,.0f}; lost sales are "
        f"{state.plan.get('metrics', {}).get('lost_sales_units', 0):,} units."
    )
    state.pending_proposal = None
    return state.plan


STATE = State()


class Handler(BaseHTTPRequestHandler):
    def reply(self, body: dict, status: int = 200, trace_output: bool = False) -> None:
        if LANGFUSE is not None and trace_output:
            LANGFUSE.update_current_span(
                output={"status_code": status, **summarize_response(body)}
            )
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        route = urlsplit(self.path).path
        if route in {"/", "/index.html", "/app.css", "/app.js"}:
            self.serve_frontend(route)
            return
        span_name = {
            "/health": "health-check",
            "/plan": "get-plan",
            "/rules": "get-rules",
            "/data/overview": "get-data-overview",
            "/data/table": "get-data-table",
            "/cases": "get-example-cases",
            "/documents": "get-example-documents",
        }.get(route, "unknown-get")
        request_input = {"method": "GET", "route": route}
        request_metadata = {"route": route, "method": "GET", "active_rule_count": len(STATE.rules)}
        request_tags = ["http", route.strip("/") or "root"]
        with request_trace(span_name, request_input, state=STATE, metadata=request_metadata, tags=request_tags):
            try:
                if route == "/health":
                    self.reply({"status": "ok"}, trace_output=True)
                elif route == "/plan":
                    self.reply(STATE.plan, trace_output=True)
                elif route == "/rules":
                    self.reply({"rules": STATE.rules, "audit": STATE.audit}, trace_output=True)
                elif route == "/data/overview":
                    self.reply(data_overview(), trace_output=True)
                elif route == "/data/table":
                    query = parse_qs(urlsplit(self.path).query)
                    table = (query.get("name") or [""])[0]
                    offset = (query.get("offset") or ["0"])[0]
                    limit = (query.get("limit") or ["100"])[0]
                    self.reply(read_data_table(table, offset, limit), trace_output=True)
                elif route == "/cases":
                    self.reply(example_cases(), trace_output=True)
                elif route == "/documents":
                    self.reply(example_documents(), trace_output=True)
                else:
                    self.reply({"error": "unknown path"}, 404, trace_output=True)
            except Exception as error:  # pragma: no cover - defensive HTTP handling
                print(f"GET {route} failed: {type(error).__name__}: {error}", flush=True)
                if LANGFUSE is not None:
                    LANGFUSE.update_current_span(output={"error": str(error)})
                self.reply({"error": "internal server error"}, 500)

    def do_POST(self) -> None:
        route = urlsplit(self.path).path
        span_name = {
            "/reset": "reset-session",
            "/message": "handle-message",
            "/scenario": "preview-rule-scenario",
            "/scenario/propose": "propose-previewed-rule",
            "/approve": "approve-rule",
        }.get(route, "handle-request")
        length = int(self.headers.get("Content-Length") or 0)
        request_body = self.rfile.read(length) or b"{}"
        request_input = {"method": "POST", "route": route, "body_bytes": length}
        request_metadata = {"route": route, "method": "POST", "active_rule_count": len(STATE.rules)}
        request_tags = ["http", route.strip("/") or "root"]
        with request_trace(span_name, request_input, state=STATE, metadata=request_metadata, tags=request_tags) as span:
            try:
                body = json.loads(request_body)
            except json.JSONDecodeError:
                self.reply({"error": "invalid json"}, 400, trace_output=True)
                return

            try:
                if route == "/reset":
                    STATE.reset()
                    if span is not None:
                        span.update(output={"status": "ok", "session_id": STATE.session_id})
                    response = {"status": "ok"}
                elif route == "/message":
                    text = body.get("text", "")
                    files = body.get("files", [])
                    message_input = {
                        **request_input,
                        "text": text,
                        "file_names": [file.get("name", "") for file in files],
                    }
                    if span is not None:
                        span.update(input=message_input)
                    response = handle_message(STATE, text, files)
                elif route == "/scenario":
                    text = body.get("text", "")
                    files = body.get("files", [])
                    if span is not None:
                        span.update(input={
                            "method": "POST", "route": route, "text": text,
                            "file_names": [file.get("name", "") for file in files],
                        })
                    response = handle_scenario(STATE, text, files)
                elif route == "/scenario/propose":
                    response = handle_scenario_proposal(STATE, str(body.get("scenario_id", "")))
                elif route == "/approve":
                    if span is not None:
                        span.update(input={
                            **request_input,
                            "pending_proposal": bool(STATE.pending_proposal),
                            "active_rule_count": len(STATE.rules),
                        })
                    response = handle_approve(STATE)
                else:
                    self.reply({"error": "unknown path"}, 404, trace_output=True)
                    return
                self.reply(response, trace_output=True)
            except Exception as error:  # pragma: no cover - defensive HTTP handling
                print(f"POST {route} failed: {type(error).__name__}: {error}", flush=True)
                if LANGFUSE is not None:
                    LANGFUSE.update_current_span(output={"error": str(error)})
                self.reply({"error": "internal server error"}, 500)

    def log_message(self, format: str, *arguments) -> None:
        print(f"{self.command} {self.path}", flush=True)

    def serve_frontend(self, route: str) -> None:
        filename = "index.html" if route in {"/", "/index.html"} else route.lstrip("/")
        target = (FRONTEND_DIR / filename).resolve()
        try:
            target.relative_to(FRONTEND_DIR.resolve())
        except ValueError:
            self.send_error(404)
            return
        if not target.is_file():
            self.send_error(404)
            return
        content = target.read_bytes()
        content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") or content_type == "application/javascript" else content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)


DATA_TABLES = {
    "Product", "Supplier", "Supplier_Product", "Warehouse", "Retailer",
    "Stock", "Purchase_Order", "Forecast", "Settings",
}


def data_overview() -> dict:
    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    counts = {
        row["name"]: connection.execute(f'SELECT COUNT(*) FROM "{row["name"]}"').fetchone()[0]
        for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    }
    categories = [dict(row) for row in connection.execute(
        "SELECT Category AS category, COUNT(*) AS products FROM Product GROUP BY Category ORDER BY Category"
    )]
    missing_country = [dict(row) for row in connection.execute(
        "SELECT Id AS id, Name AS name FROM Supplier WHERE Country IS NULL OR TRIM(Country) = '' ORDER BY Id"
    )]
    countries = [dict(row) for row in connection.execute(
        "SELECT Country AS country, COUNT(*) AS suppliers FROM Supplier GROUP BY Country ORDER BY Country"
    )]
    weekly_demand = [dict(row) for row in connection.execute(
        "SELECT Week AS week, SUM(Quantity) AS units FROM Forecast GROUP BY Week ORDER BY Week"
    )]
    stock_units = connection.execute("SELECT COALESCE(SUM(Quantity), 0) FROM Stock").fetchone()[0]
    connection.close()

    plan = STATE.plan or {"orders": []}
    effective_data, changes = apply_rule_data(planner.load_data(str(DB_PATH)), STATE.rules)
    checked = checker.check_plan(
        checker.load_data(str(DB_PATH)), plan.get("orders", []),
        rules=checker_rules(effective_data, STATE.rules), data_changes=changes,
    )
    return {
        "dataset": "Synthetic CPG planning dataset",
        "source": "Local SQLite file; no live supply-chain API",
        "tables": counts,
        "product_categories": categories,
        "supplier_countries": countries,
        "suppliers_missing_country": missing_country,
        "stock_units": stock_units,
        "weekly_demand": weekly_demand,
        "bonus_assets": bonus_asset_summary(),
        "plan": {
            "order_lines": len(plan.get("orders", [])),
            "cost": checked["cost"],
            "lost_sales_units": checked["lost_sales_units"],
            "basic_constraints_valid": checked["valid"],
            "basic_violation_count": checked["basic_violation_count"],
        },
        "application": {
            "rule_learning_implemented": True,
            "ai_model_configured": bool(os.environ.get("OPENAI_API_KEY")),
            "ai_model": os.environ.get("OPENAI_MODEL", "gpt-6-luna"),
            "active_rule_count": len(STATE.rules),
            "note": "AI interprets rule requests into typed data; deterministic validation and the CP-SAT planner apply approved rules.",
        },
    }


def bonus_asset_summary() -> dict:
    log_path = KIT / "bonus" / "a_planner_changes" / "suggestion_log.csv"
    try:
        with log_path.open(encoding="utf-8-sig", newline="") as handle:
            change_rows = sum(1 for _ in csv.DictReader(handle))
    except OSError:
        change_rows = 0
    news = list((KIT / "bonus" / "b_external_signal" / "news").glob("*"))
    replies = list((KIT / "bonus" / "b_external_signal" / "supplier_replies").glob("*"))
    return {
        "planner_change_rows": change_rows,
        "news_items": sum(path.is_file() for path in news),
        "supplier_replies": sum(path.is_file() for path in replies),
        "connected_to_core": False,
    }


def read_data_table(name: str, offset_value: str, limit_value: str) -> dict:
    if name not in DATA_TABLES:
        return {"error": "Choose a table from the supplied dataset."}
    try:
        offset = max(0, int(offset_value))
        limit = min(250, max(1, int(limit_value)))
    except ValueError:
        return {"error": "offset and limit must be whole numbers."}

    connection = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    total = connection.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    cursor = connection.execute(f'SELECT * FROM "{name}" LIMIT ? OFFSET ?', (limit, offset))
    columns = [column[0] for column in cursor.description]
    rows = [dict(row) for row in cursor.fetchall()]
    connection.close()
    return {"name": name, "columns": columns, "rows": rows, "total": total, "offset": offset, "limit": limit}


def example_cases() -> dict:
    cases = []
    for path in sorted((KIT / "examples" / "cases").glob("ex-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        turns = payload.get("turns", [])
        cases.append({
            "id": payload.get("id", path.stem),
            "level": payload.get("level"),
            "title": payload.get("title", path.stem),
            "turn_count": len(turns),
            "first_message": turns[0].get("say", "") if turns else "",
            "files": [
                file.get("name", "") if isinstance(file, dict) else Path(str(file)).name
                for turn in turns for file in turn.get("files", [])
            ],
        })
    return {"cases": cases}


def example_documents() -> dict:
    documents = []
    root = KIT / "examples" / "documents"
    for path in sorted(root.iterdir()) if root.exists() else []:
        if path.is_file():
            documents.append({"name": path.name, "extension": path.suffix.lower(), "bytes": path.stat().st_size})
    return {"documents": documents}


def main() -> None:
    if not ORIGINAL_DB_PATH.exists():
        shutil.copyfile(DB_PATH, ORIGINAL_DB_PATH)
    verify_langfuse()
    print("Calculating the basic plan ...", flush=True)
    STATE.reset()
    print(f"Ready on port {PORT}.", flush=True)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if LANGFUSE is not None:
            LANGFUSE.flush()


if __name__ == "__main__":
    main()

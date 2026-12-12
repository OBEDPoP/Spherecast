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
import tempfile
import threading
import uuid
import csv
import copy
import math
import re
from contextlib import closing, contextmanager, nullcontext
from datetime import datetime, timedelta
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
from rule_engine import RuleValidationError, apply_rule_data, checker_rules, evaluate_plan, review_constraints, solve_rules, validate_rule  # noqa: E402
import insights  # noqa: E402

DB_PATH = Path(os.environ.get("DB_PATH", KIT / "data" / "db.sqlite"))
# The original data, so that a reset can restore it.
ORIGINAL_DB_PATH = DB_PATH.with_suffix(".original.sqlite")
# Rules, audit trail and user-submitted data gaps live next to the database so
# that /reset can clear them without touching the (restored) dataset.
STATE_FILE = DB_PATH.with_name(".agnes_state.json")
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
        self.insights_overrides = []
        self.insights_drafts = []
        self.insight_scope = (None, None)
        self.insight_followup = ""
        self.shelf_spot_sizes = {}
        self.nightly_review = None
        self._lock = threading.RLock()

    def reset(self):
        shutil.copyfile(ORIGINAL_DB_PATH, DB_PATH)
        self.rules, self.pending_proposal, self.pending_scenario = [], None, None
        self.history, self.audit = [], []
        self.insights_overrides = []
        self.insights_drafts = []
        self.insight_scope = (None, None)
        self.insight_followup = ""
        self.shelf_spot_sizes = {}
        self.nightly_review = None
        self.session_id = f"spherecast-{uuid.uuid4().hex}"
        if self.basic_plan is None:
            self.basic_plan = _initial_plan(self.rules)
        if self.basic_plan is None:
            raise RuntimeError("Could not calculate the basic plan.")
        self.plan = self.basic_plan
        _delete_state_file()

    def boot(self):
        """Restore persisted rules/audit, or start from a clean dataset."""
        saved = _read_state_file()
        if saved is None:
            self.reset()
            return
        with self._lock:
            self.insights_overrides = list(saved.get("overrides") or [])
            self.insights_drafts = list(saved.get("drafts") or [])
            for override in self.insights_overrides:
                _apply_override_to_db(override)
            self.rules = list(saved.get("rules") or [])
            self.audit = list(saved.get("audit") or [])
            self.session_id = f"spherecast-{uuid.uuid4().hex}"
            self.plan = _initial_plan(self.rules)
            if self.plan is None:
                raise RuntimeError("Could not restore a plan for the saved rules and data.")
            self.basic_plan = self.plan if not self.rules and not self.insights_overrides else None


def _read_state_file() -> dict | None:
    try:
        saved = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            raise ValueError("Saved state must be an object.")
        return saved
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        raise RuntimeError("Cannot read saved state; the database was left unchanged.") from error


def _save_state_file(*, strict: bool = False) -> None:
    with STATE._lock:
        payload = {
            "rules": STATE.rules,
            "audit": STATE.audit,
            "overrides": STATE.insights_overrides,
            "drafts": STATE.insights_drafts,
        }
        temporary = STATE_FILE.with_suffix(".json.tmp")
        try:
            temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            temporary.replace(STATE_FILE)
        except OSError as error:  # pragma: no cover - disk protection
            if strict:
                raise
            print(f"Could not persist state: {error}", flush=True)


def _delete_state_file() -> None:
    try:
        STATE_FILE.unlink()
    except FileNotFoundError:
        pass
    except OSError:  # pragma: no cover - disk protection
        pass


def _apply_override_to_db(override: dict, db_path: Path | None = None, *, connection=None) -> None:
    field = override.get("field")
    value = override.get("value")
    own_connection = connection is None
    connection = connection or sqlite3.connect(db_path or DB_PATH)
    try:
        if field == "shelf_life_days":
            cursor = connection.execute(
                "UPDATE Product SET ShelfLifeDays = ? WHERE Id = ?",
                (int(value), int(override["product_id"])),
            )
        elif field == "lead_time_weeks":
            cursor = connection.execute(
                "UPDATE Supplier_Product SET LeadTimeWeeks = ? WHERE SupplierId = ? AND ProductId = ?",
                (int(value), int(override["supplier_id"]), int(override["product_id"])),
            )
        elif field == "min_order_quantity":
            cursor = connection.execute(
                "UPDATE Supplier_Product SET MinOrderQuantity = ? WHERE SupplierId = ? AND ProductId = ?",
                (int(value), int(override["supplier_id"]), int(override["product_id"])),
            )
        elif field == "stock":
            if not connection.execute("SELECT 1 FROM Product WHERE Id = ?", (int(override["product_id"]),)).fetchone():
                raise ValueError("Unknown product.")
            if not connection.execute("SELECT 1 FROM Warehouse WHERE Id = ?", (int(override["warehouse_id"]),)).fetchone():
                raise ValueError("Unknown warehouse.")
            cursor = connection.execute(
                "INSERT INTO Stock (ProductId, WarehouseId, Quantity) VALUES (?, ?, ?) "
                "ON CONFLICT(ProductId, WarehouseId) DO UPDATE SET Quantity = excluded.Quantity",
                (int(override["product_id"]), int(override["warehouse_id"]), int(value)),
            )
        elif field == "forecast":
            product_id = int(override["product_id"])
            retailer_id = int(override["retailer_id"])
            week = int(override["week"])
            if not connection.execute("SELECT 1 FROM Product WHERE Id = ?", (product_id,)).fetchone():
                raise ValueError("Unknown product.")
            if not connection.execute(
                "SELECT 1 FROM Retailer WHERE Id = ? AND WarehouseId = ?",
                (retailer_id, int(override["warehouse_id"])),
            ).fetchone():
                raise ValueError("The retailer does not belong to that warehouse.")
            settings = connection.execute("SELECT PlanningWeeks FROM Settings").fetchone()
            if not settings or week < 1 or week > settings[0]:
                raise ValueError("Forecast week must be within the planning horizon.")
            existing = connection.execute(
                "SELECT Quantity FROM Forecast WHERE ProductId = ? AND RetailerId = ? AND Week = ?",
                (product_id, retailer_id, week),
            ).fetchone()
            if existing:
                if existing[0] != value:
                    raise ValueError("A forecast already exists for this retailer and week; it was not overwritten.")
                return
            cursor = connection.execute(
                "INSERT INTO Forecast (ProductId, RetailerId, Week, Quantity) VALUES (?, ?, ?, ?)",
                (product_id, retailer_id, week, value),
            )
        elif field == "offers":
            product_id, supplier_id = int(override["product_id"]), int(override["supplier_id"])
            if not connection.execute("SELECT 1 FROM Product WHERE Id = ?", (product_id,)).fetchone():
                raise ValueError("Unknown product.")
            if not connection.execute("SELECT 1 FROM Supplier WHERE Id = ?", (supplier_id,)).fetchone():
                raise ValueError("Unknown supplier; add the supplier to the source data first.")
            values = (override["price"], override["lead_time_weeks"], override["min_order_quantity"])
            existing = connection.execute(
                "SELECT Price, LeadTimeWeeks, MinOrderQuantity FROM Supplier_Product WHERE SupplierId = ? AND ProductId = ?",
                (supplier_id, product_id),
            ).fetchone()
            if existing:
                if existing != values:
                    raise ValueError("A supplier offer already exists for this product; it was not overwritten.")
                return
            cursor = connection.execute(
                "INSERT INTO Supplier_Product (SupplierId, ProductId, Price, LeadTimeWeeks, MinOrderQuantity) VALUES (?, ?, ?, ?, ?)",
                (supplier_id, product_id, *values),
            )
        else:
            raise ValueError("Unknown data field.")
        if cursor.rowcount != 1:
            raise ValueError("No matching product or supplier offer was found.")
        if own_connection:
            connection.commit()
    finally:
        if own_connection:
            connection.close()


def calculate_plan(rules: list, db_path: Path | None = None) -> dict:
    with observation("calculate-plan", {"active_rule_count": len(rules)}) as span:
        result, _, _, _ = solve_rules(str(db_path or DB_PATH), rules)
        if result is None:
            return None
        response = {
            "orders": result["orders"],
            "metrics": result["metrics"],
            "explanation": f"Optimized plan with {len(rules)} active rule(s).",
        }
        if _planning_data_incomplete(Path(db_path or DB_PATH)):
            response["explanation"] += (
                " Some source data is incomplete; forecasts use only recorded retailer entries."
            )
        if span is not None:
            span.update(output={
                "status": result["status"],
                "order_count": len(response["orders"]),
                "seconds": result["seconds"],
                "cost": result["metrics"]["cost"],
            })
        return response


def _initial_plan(rules: list) -> dict | None:
    gap = _planner_input_gap(planner.load_data(str(DB_PATH)))
    if gap:
        return {
            "orders": [],
            "status": "unavailable",
            "explanation": gap + " No verified plan is available; no missing input was estimated.",
        }
    return calculate_plan(rules)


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


# ---------------------------------------------------------------------------
# Stock & usage analysis (deterministic; no language model involved)
# ---------------------------------------------------------------------------

@contextmanager
def _insights_database(*, include_drafts=True):
    if not include_drafts or not STATE.insights_drafts:
        yield DB_PATH
        return
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "draft.sqlite"
        with closing(sqlite3.connect(DB_PATH)) as source, closing(sqlite3.connect(candidate)) as destination:
            source.backup(destination)
        for draft in STATE.insights_drafts:
            _apply_override_to_db(draft, candidate)
        yield candidate


def _load_insights_inputs(path):
    data, _ = apply_rule_data(planner.load_data(str(path)), STATE.rules)
    offers = insights.load_offers(str(path))
    history = insights.load_order_history(str(path))
    data.insight_retailers, data.insight_forecast_keys = insights.load_forecast_context(str(path))
    for offer in offers:
        lane = data.lanes.get((offer["SupplierId"], offer["ProductId"]))
        if lane:
            offer["Price"] = lane["price"]
            offer["LeadTimeWeeks"] = lane["lead_time_weeks"]
            offer["MinOrderQuantity"] = lane["min_order_quantity"]
    return data, offers, history


def _insights_inputs(*, include_drafts=True):
    with _insights_database(include_drafts=include_drafts) as path:
        return _load_insights_inputs(path)


def _draft_affects(product_id: int, warehouse_id: int) -> bool:
    return any(
        draft["product_id"] == product_id
        and (draft["field"] not in {"stock", "forecast"} or draft.get("warehouse_id") == warehouse_id)
        for draft in STATE.insights_drafts
    )


def _insights_plan_orders() -> list[dict]:
    return [
        order for order in (STATE.plan or {}).get("orders", [])
        if not _draft_affects(order["ProductId"], order["WarehouseId"])
    ]


def _mark_draft(row: dict) -> None:
    has_draft = _draft_affects(row["product"]["id"], row["warehouse"]["id"])
    plan_available = bool(STATE.plan) and STATE.plan.get("status") != "unavailable"
    row["methodology"]["draft_pending"] = has_draft
    row["methodology"]["current_plan_available"] = plan_available and not has_draft
    if (STATE.plan or {}).get("status") == "unavailable":
        row["methodology"]["data_status"] = "No verified plan is available; projections exclude new orders."
    if has_draft:
        row["methodology"]["data_status"] = "Includes unverified submitted data; no approved plan is projected for this row."


def _analysis_rows() -> list[dict]:
    data, offers, history = _insights_inputs()
    rows = insights.analyze_all(data, offers, history, STATE.rules, _insights_plan_orders())
    for row in rows:
        _mark_draft(row)
    return rows


def insights_overview() -> dict:
    rows = _analysis_rows()
    review = STATE.nightly_review
    if review:
        review = {
            **review,
            "opportunities": {
                key: {**item, "units_per_shelf_spot": STATE.shelf_spot_sizes.get(tuple(map(int, key.split(":"))))}
                for key, item in review["opportunities"].items()
            },
        }
    return {
        "summary": insights.summarize(rows),
        "suggestions": insights.suggested_rules(rows),
        "products": rows,
        "rules": [
            {"id": rule.get("id"), "name": rule.get("name"), "description": rule.get("description")}
            for rule in STATE.rules
        ],
        "plan_metrics": _plan_metrics(STATE.plan),
        "plan_status": (
            "unavailable" if (STATE.plan or {}).get("status") == "unavailable"
            else "approved" if STATE.plan else "none"
        ),
        "has_pending_data": bool(STATE.insights_drafts),
        "nightly_review": review,
    }


def _storage_saving(before: dict, after: dict) -> int:
    if any(item.get(key) is None for item in (before, after) for key in ("avg_stock", "lost_units")):
        return 0
    if after["lost_units"] > before["lost_units"]:
        return 0
    return max(0, math.floor(before["avg_stock"] - after["avg_stock"]))


def _checked_trim_plan(analysis: dict, data: planner.Data, rules: list[dict]) -> dict | None:
    quantities = analysis["trim_estimate"]["quantities"]
    orders = []
    for index, order in enumerate(STATE.plan["orders"]):
        quantity = quantities.get(index, order["Quantity"])
        if quantity:
            orders.append({**order, "Quantity": quantity})
    checked = evaluate_plan(str(DB_PATH), data, orders, rules)
    if not checked["valid"] or not checked["all_rules_obeyed"]:
        return None
    return {
        "orders": orders, "status": "CHECKED",
        "metrics": {
            "cost": checked["cost"], "lost_sales_units": checked["lost_sales_units"],
            "basic_constraints_valid": True, "active_rules_obeyed": True,
        },
    }


def run_stock_review() -> dict:
    with STATE._lock:
        opportunities = {}
        existing = [rule.get("constraints") for rule in STATE.rules if rule.get("source", {}).get("origin") == "buying_plan"]
        effective = None
        # Trim entries store order indices, so their source must be the full approved order list.
        draft_orders_excluded = bool(STATE.insights_drafts)
        for row in _analysis_rows():
            if row["missing"] or not row["methodology"].get("current_plan_available"):
                continue
            simulation = row.get("simulation") or {}
            current, suggested = simulation.get("current") or {}, simulation.get("improved") or {}
            trim = row.get("trim_estimate") or {}
            caps = trim.get("arrival_caps") if not draft_orders_excluded and _storage_saving(current, trim) else None
            if caps:
                rule = insights.build_arrival_cap_rule(row, caps)
                if effective is None:
                    effective, _, _ = _insights_inputs(include_drafts=False)
                if _checked_trim_plan(row, effective, STATE.rules + [{**rule, "id": _next_rule_id(STATE)}]) is None:
                    caps = None
            if caps:
                suggested = trim
            saving = _storage_saving(current, suggested)
            if not saving:
                continue
            rule = insights.build_arrival_cap_rule(row, caps) if caps else insights.build_improvement_rule(row)
            if rule["constraints"] in existing:
                continue
            product_id, warehouse_id = row["product"]["id"], row["warehouse"]["id"]
            previous = simulation.get("baseline") or {}
            opportunities[f"{product_id}:{warehouse_id}"] = {
                "storage_units": saving,
                "previous_cycle_delta": round(previous["avg_stock"] - suggested["avg_stock"])
                    if previous.get("avg_stock") is not None and row["parameters"]["inferred_cycle_days"] is not None else None,
                "current_lost_units": current["lost_units"],
                "estimated_lost_units": suggested["lost_units"],
                "arrival_caps": caps,
            }
        STATE.nightly_review = {
            "id": uuid.uuid4().hex,
            "reviewed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "opportunities": opportunities,
        }
        return STATE.nightly_review


def next_stock_review(now: datetime) -> datetime:
    tonight = now.replace(hour=2, minute=0, second=0, microsecond=0)
    return tonight if now < tonight else tonight + timedelta(days=1)


def nightly_stock_review(stop: threading.Event) -> None:
    while not stop.is_set():
        try:
            run_stock_review()
        except Exception as error:
            print(f"Nightly stock review failed: {type(error).__name__}: {error}", flush=True)
        now = datetime.now()
        if stop.wait(next_stock_review(now).timestamp() - now.timestamp()):
            return


def insights_product(
    product_id: int, warehouse_id: int | None, *, database_path=None, plan_orders=None, pending_data=False,
) -> dict:
    data, offers, history = (
        _load_insights_inputs(database_path) if database_path is not None else _insights_inputs()
    )
    if product_id not in data.products:
        raise KeyError("Unknown product")
    if plan_orders is None:
        plan_orders = _insights_plan_orders()
    if warehouse_id is None:
        candidates = [
            insights.analyze_product(data, product_id, warehouse, offers, history, STATE.rules, plan_orders)
            for warehouse in data.warehouses
        ]
        candidates = [row for row in candidates if row]
        for row in candidates:
            if database_path is None:
                _mark_draft(row)
            elif pending_data:
                row["methodology"]["data_status"] = "Includes unverified submitted data; no approved plan is projected for this row."
        return {
            "products": candidates,
            "next_question": next((row["missing"][0] for row in candidates if row["missing"]), None),
        }
    analysis = insights.analyze_product(
        data, product_id, warehouse_id, offers, history, STATE.rules, plan_orders,
    )
    if analysis is None:
        raise KeyError("Unknown product or warehouse")
    if database_path is None:
        _mark_draft(analysis)
    elif pending_data:
        analysis["methodology"]["data_status"] = "Includes unverified submitted data; no approved plan is projected for this row."
    next_question = analysis["missing"][0] if analysis["missing"] else None
    return {"products": [analysis], "next_question": next_question}


def _whole_number(value, label: str, *, positive: bool = False) -> int:
    try:
        number = float(value)
        if isinstance(value, bool) or not math.isfinite(number) or not number.is_integer():
            raise ValueError
        result = int(number)
        if result > 2**63 - 1 or result < 0:
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label} must be a non-negative whole number.")
    if positive and result == 0:
        raise ValueError(f"{label} must be greater than zero.")
    return result


def _planning_data_incomplete(path: Path) -> bool:
    with closing(sqlite3.connect(path)) as connection:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"Product", "Warehouse", "Stock", "Supplier_Product", "Retailer", "Forecast", "Settings"} <= tables:
            return False
        if connection.execute(
            "SELECT 1 FROM Product p CROSS JOIN Warehouse w "
            "LEFT JOIN Stock s ON s.ProductId=p.Id AND s.WarehouseId=w.Id "
            "WHERE s.ProductId IS NULL LIMIT 1"
        ).fetchone():
            return True
        if connection.execute(
            "SELECT 1 FROM Product p WHERE NOT EXISTS "
            "(SELECT 1 FROM Supplier_Product sp WHERE sp.ProductId=p.Id) LIMIT 1"
        ).fetchone():
            return True
        if connection.execute(
            "SELECT 1 FROM Warehouse w WHERE NOT EXISTS "
            "(SELECT 1 FROM Retailer r WHERE r.WarehouseId=w.Id) LIMIT 1"
        ).fetchone():
            return True
        weeks = connection.execute("SELECT PlanningWeeks FROM Settings").fetchone()[0]
        for week in range(1, weeks + 1):
            if connection.execute(
                "SELECT 1 FROM Product p CROSS JOIN Retailer r "
                "LEFT JOIN Forecast f ON f.ProductId=p.Id AND f.RetailerId=r.Id AND f.Week=? "
                "WHERE f.ProductId IS NULL LIMIT 1", (week,)
            ).fetchone():
                return True
    return False


def _planner_input_gap(data: planner.Data) -> str | None:
    for product_id, product in data.products.items():
        if product_id not in data.lowest_price:
            return f"No supplier price is available for {product['name']}."
        for warehouse_id, warehouse in data.warehouses.items():
            if (product_id, warehouse_id) not in data.stock:
                return f"Stock is missing for {product['name']} in {warehouse['name']}."
            for week in data.weeks:
                if (product_id, warehouse_id, week) not in data.demand:
                    return f"Forecast is missing for {product['name']} in {warehouse['name']}, week {week}."
    return None


def _drafts_ready(path: Path, drafts: list[dict]) -> bool:
    data = planner.load_data(str(path))
    retailers, forecast_keys = insights.load_forecast_context(str(path))
    product_id = drafts[0]["product_id"]
    warehouses = (
        data.warehouses if any(item["field"] not in {"stock", "forecast"} for item in drafts)
        else {item["warehouse_id"] for item in drafts}
    )
    if product_id not in data.lowest_price:
        return False
    for warehouse_id in warehouses:
        if (product_id, warehouse_id) not in data.stock or not retailers.get(warehouse_id):
            return False
        if any(
            (product_id, retailer["id"], week) not in forecast_keys
            for retailer in retailers[warehouse_id] for week in data.weeks
        ):
            return False
    return True


def _override_key(item: dict) -> tuple:
    return tuple(item.get(key) for key in ("field", "product_id", "warehouse_id", "supplier_id", "retailer_id", "week"))


def submit_insight_data(payload: dict) -> dict:
    field = str(payload.get("field", "")).strip()
    product_id = _whole_number(payload.get("product_id"), "Product ID", positive=True)
    warehouse_id = payload.get("warehouse_id")
    supplier_id = payload.get("supplier_id")
    if field not in {"shelf_life_days", "lead_time_weeks", "min_order_quantity", "stock", "forecast", "offers"}:
        raise ValueError("This field cannot be submitted from the dashboard.")
    if warehouse_id not in (None, ""):
        warehouse_id = _whole_number(warehouse_id, "Warehouse ID", positive=True)

    override = {"field": field, "product_id": product_id}
    if field != "offers":
        override["value"] = _whole_number(
            payload.get("value"), "The submitted value",
            positive=field in {"shelf_life_days", "lead_time_weeks", "min_order_quantity"},
        )
    if field in {"lead_time_weeks", "min_order_quantity"}:
        if supplier_id in (None, ""):
            raise ValueError("Choose the supplier that provides this value.")
        override["supplier_id"] = _whole_number(supplier_id, "Supplier ID", positive=True)
    elif field in {"stock", "forecast", "offers"}:
        if warehouse_id in (None, ""):
            raise ValueError("Choose the warehouse.")
        if field != "offers":
            override["warehouse_id"] = warehouse_id
    if field == "forecast":
        override["retailer_id"] = _whole_number(payload.get("retailer_id"), "Retailer ID", positive=True)
        override["week"] = _whole_number(payload.get("week"), "Week", positive=True)
    elif field == "offers":
        override["supplier_id"] = _whole_number(supplier_id, "Supplier ID", positive=True)
        try:
            price = float(payload.get("price"))
            if isinstance(payload.get("price"), bool) or not math.isfinite(price) or price <= 0:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            raise ValueError("Price must be a positive finite number.")
        override["price"] = price
        override["lead_time_weeks"] = _whole_number(payload.get("lead_time_weeks"), "Lead time", positive=True)
        override["min_order_quantity"] = _whole_number(payload.get("min_order_quantity"), "Minimum order quantity", positive=True)

    with STATE._lock:
        with tempfile.TemporaryDirectory() as directory:
            candidate_db = Path(directory) / "candidate.sqlite"
            with closing(sqlite3.connect(DB_PATH)) as source, closing(sqlite3.connect(candidate_db)) as destination:
                source.backup(destination)
            if warehouse_id not in (None, ""):
                with closing(sqlite3.connect(candidate_db)) as connection:
                    if not connection.execute("SELECT 1 FROM Warehouse WHERE Id = ?", (int(warehouse_id),)).fetchone():
                        raise ValueError("Unknown warehouse.")
            remaining_drafts = [item for item in STATE.insights_drafts if item["product_id"] != product_id]
            drafts = [
                item for item in STATE.insights_drafts
                if item["product_id"] == product_id and _override_key(item) != _override_key(override)
            ]
            drafts.append(override)
            for item in drafts:
                _apply_override_to_db(item, candidate_db)
            if remaining_drafts and _planner_input_gap(planner.load_data(str(candidate_db))):
                # A plan can depend on missing inputs from more than one product.
                # Try the full repair together, while keeping independent drafts staged.
                combined_db = Path(directory) / "combined.sqlite"
                shutil.copyfile(candidate_db, combined_db)
                for item in remaining_drafts:
                    _apply_override_to_db(item, combined_db)
                combined = drafts + remaining_drafts
                groups = {
                    key: [item for item in combined if item["product_id"] == key]
                    for key in {item["product_id"] for item in combined}
                }
                if not _planner_input_gap(planner.load_data(str(combined_db))) and all(
                    _drafts_ready(combined_db, group) for group in groups.values()
                ):
                    candidate_db, drafts, remaining_drafts = combined_db, combined, []
            incomplete = _planning_data_incomplete(candidate_db) and (
                not _drafts_ready(candidate_db, drafts) or bool(_planner_input_gap(planner.load_data(str(candidate_db))))
            )
            candidate_plan = None if incomplete else calculate_plan(STATE.rules, candidate_db)
            if not incomplete and candidate_plan is None:
                raise ValueError("The updated data could not be verified with the active rules; nothing changed.")
            analysis = insights_product(
                product_id, warehouse_id, database_path=candidate_db,
                plan_orders=[] if incomplete else candidate_plan.get("orders", []),
                pending_data=incomplete,
            )
            if warehouse_id not in (None, ""):
                product_row = next(
                    row for row in analysis["products"]
                    if int(row["warehouse"]["id"]) == warehouse_id
                )
            else:
                product_row = analysis["products"][0]

        old_overrides, old_drafts = STATE.insights_overrides, STATE.insights_drafts
        if incomplete:
            STATE.insights_drafts = remaining_drafts + drafts
        else:
            keys = {_override_key(item) for item in drafts}
            STATE.insights_overrides = [item for item in STATE.insights_overrides if _override_key(item) not in keys] + drafts
            STATE.insights_drafts = remaining_drafts
        saved = False
        try:
            _save_state_file(strict=True)
            saved = True
            if not incomplete:
                if len(drafts) == 1:
                    _apply_override_to_db(override)
                else:
                    with closing(sqlite3.connect(DB_PATH)) as connection:
                        try:
                            for item in drafts:
                                _apply_override_to_db(item, connection=connection)
                            connection.commit()
                        except Exception:
                            connection.rollback()
                            raise
        except Exception:
            STATE.insights_overrides, STATE.insights_drafts = old_overrides, old_drafts
            if saved:
                _save_state_file(strict=True)
            raise
        if not incomplete:
            STATE.plan = candidate_plan
            STATE.pending_proposal = None
            STATE.pending_scenario = None
        STATE.nightly_review = None

    return {
        "status": "pending_verification" if incomplete else "ok",
        "field": field,
        "analysis": product_row,
        "next_question": product_row["missing"][0] if product_row["missing"] else None,
    }


def propose_improvement(
    product_id: int, warehouse_id: int, *, request_text: str | None = None, review_id: str | None = None,
) -> dict:
    with STATE._lock:
        return _propose_improvement_locked(product_id, warehouse_id, request_text=request_text, review_id=review_id)


def _propose_improvement_locked(
    product_id: int, warehouse_id: int, *, request_text: str | None = None, review_id: str | None = None,
) -> dict:
    """Create a pending rule from the deterministic buying-plan analysis."""
    caps = None
    if review_id is not None:
        review = STATE.nightly_review or {}
        if review.get("id") != review_id or f"{product_id}:{warehouse_id}" not in review["opportunities"]:
            return {"type": "decline", "text": "This opportunity is no longer current. Run the stock review again."}
        caps = review["opportunities"][f"{product_id}:{warehouse_id}"].get("arrival_caps")
    STATE.pending_proposal = None
    STATE.pending_scenario = None
    has_draft = _draft_affects(product_id, warehouse_id)
    data, offers, history = _insights_inputs(include_drafts=has_draft)
    plan_orders = [] if has_draft else (STATE.plan or {}).get("orders", []) or []
    analysis = insights.analyze_product(
        data, product_id, warehouse_id, offers, history, STATE.rules, plan_orders,
    )
    if analysis is None:
        return {"type": "error", "text": "I could not find that product in that warehouse."}
    if analysis["missing"]:
        question = analysis["missing"][0]
        return {
            "type": "data_gap",
            "text": question["question"],
            "missing": question,
            "analysis": analysis,
        }
    if has_draft:
        return {
            "type": "data_gap",
            "text": "This product has submitted data awaiting plan verification. The active plan is unchanged.",
            "analysis": analysis,
        }
    if _planning_data_incomplete(DB_PATH):
        gap = _planner_input_gap(planner.load_data(str(DB_PATH)))
        if gap:
            return {"type": "data_gap", "text": gap + " The planner cannot verify a candidate without it.", "analysis": analysis}
    rule = insights.build_arrival_cap_rule(analysis, caps) if caps else insights.build_improvement_rule(analysis)
    proposed_rule = {
        **rule,
        "id": _next_rule_id(STATE),
        "operation": "add",
        "source": {
            **rule["source"],
            "request_text": request_text or rule["source"]["request_text"],
        },
        "review": {
            **rule["review"],
            "original_request": request_text or rule["review"]["original_request"],
        },
    }
    try:
        validate_rule(proposed_rule, data)
        rules_after = _apply_operation(STATE.rules, {"operation": "add", "rule": proposed_rule, "target_rule_id": None})
    except RuleValidationError as error:
        return {"type": "data_gap", "text": str(error), "analysis": analysis}

    if caps:
        trim = analysis.get("trim_estimate") or {}
        candidate = _checked_trim_plan(analysis, data, rules_after) if trim.get("arrival_caps") == caps else None
        candidate_status = "CHECKED" if candidate else "VERIFICATION_FAILED"
    else:
        candidate, _, _, candidate_status = solve_rules(
            str(DB_PATH), rules_after,
            hint_orders=(STATE.plan or {}).get("orders", []) if STATE.rules else None,
        )
    if candidate is None:
        if candidate_status != "INFEASIBLE":
            return {**solver_failure_response(candidate_status), "analysis": analysis}
        return {
            "type": "decline",
            "text": (
                "The planner could not build a feasible plan with this stock band, "
                f"so nothing changed ({candidate_status})."
            ),
            "analysis": analysis,
        }
    after_plan = {
        "orders": candidate["orders"],
        "metrics": candidate["metrics"],
        "explanation": "Candidate plan after applying the proposed inventory rule.",
    }
    proposed_rule["review"]["validation"] = {
        "planner_feasible": True,
        "basic_constraints_valid": candidate["metrics"]["basic_constraints_valid"],
        "active_rules_obeyed": candidate["metrics"]["active_rules_obeyed"],
        "plan_status": candidate["status"],
    }
    impact = _impact(STATE.plan, after_plan)
    candidate_analysis = insights.analyze_product(
        data, product_id, warehouse_id, offers, history, STATE.rules, after_plan["orders"],
    )
    before_stock = (analysis.get("simulation") or {}).get("current")
    after_stock = (candidate_analysis.get("simulation") or {}).get("current")
    if review_id is not None and (
        not _storage_saving(before_stock or {}, after_stock or {}) or impact["lost_sales_delta"] is None
        or impact["lost_sales_delta"] > 0
    ):
        return {
            "type": "decline",
            "text": "The candidate did not confirm lower storage use without increasing forecast shortages. The approved plan is unchanged.",
            "analysis": analysis,
        }
    spot_size = STATE.shelf_spot_sizes.get((product_id, warehouse_id))
    space_change = {
        "before": before_stock, "after": after_stock,
        "reference": "the approved plan", "scope": (product_id, warehouse_id),
    }
    proposal_id = uuid.uuid4().hex
    with STATE._lock:
        STATE.pending_proposal = {
            "proposal_id": proposal_id,
            "stock_space_comparison": space_change,
            "rule": proposed_rule,
            "operation": "add",
            "target_rule_id": None,
            "rules_after": rules_after,
            "plan_after": after_plan,
        }
        STATE.pending_scenario = None
        STATE.audit.append({
            "event": "proposed",
            "rule_id": proposed_rule["id"],
            "rule_name": proposed_rule["name"],
            "operation": "add",
            "request_text": proposed_rule["review"]["original_request"],
            "actor": proposed_rule["source"]["requested_by"],
            "source": proposed_rule["source"],
        })
        _save_state_file()
    return {
        "type": "proposal",
        "proposal_id": proposal_id,
        "text": (
            "Proposed rule: "
            f"{proposed_rule['description']} This is shared stock across suppliers. "
            + ("I estimated the limits by reducing surplus on planned arrivals without reducing forecast sales.\n\n"
               if caps else f"I used {analysis['parameters']['daily_use']:g} forecast units/day and "
               f"{analysis['parameters']['supplier']}'s {analysis['parameters']['lead_time_days']:g}-day lead time. "
               "The safety floor includes a two-day delay reserve before the shelf-life cap.\n\n")
            + _warehouse_space_text(before_stock, after_stock, reference="the approved plan",
                                    units_per_spot=spot_size)
            + "\n\nApprove to use this rule in the plan."
        ),
        "rule": proposed_rule,
        "impact": impact,
        "analysis": analysis,
        "comparison": analysis["comparison"],
        "candidate_analysis": candidate_analysis,
        "needs_shelf_spot_size": _needs_shelf_spot_size(before_stock, after_stock, spot_size),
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
                    "warehouse_name": base_data.warehouses.get(item.warehouse_id, {}).get("name"),
                    "supplier_name": base_data.suppliers.get(item.supplier_id, {}).get("name"),
                    "product_name": base_data.products.get(item.product_id, {}).get("name"),
                }
                for item in parsed.data_changes
            ],
            "assumptions": parsed.assumptions,
        },
        "status": "pending_approval",
    }
    try:
        rules_after = _apply_operation(state.rules, {"operation": operation, "rule": proposed_rule, "target_rule_id": parsed.target_rule_id})
        # Always calculate a candidate against every active rule before showing it.
        candidate, _, _, candidate_status = solve_rules(
            str(DB_PATH), rules_after,
            hint_orders=(state.plan or {}).get("orders", []) if state.rules else None,
        )
    except RuleValidationError as error:
        response = {"type": "data_gap", "text": str(error)}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response
    except KeyError:
        gap = _planner_input_gap(planner.load_data(str(DB_PATH)))
        if not gap:
            raise
        response = {"type": "data_gap", "text": gap + " The planner cannot verify a candidate without it."}
        state.history.append({"role": "assistant", "text": response["text"]})
        return response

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
        _save_state_file()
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


def _match_products(text: str, data: planner.Data) -> list[tuple[int, dict]]:
    lowered = text.casefold()
    matches = [
        (product_id, product)
        for product_id, product in data.products.items()
        if product["name"].casefold() in lowered
        or (product.get("sku") and str(product["sku"]).casefold() in lowered)
    ]
    if matches:
        return matches
    for product_id, product in data.products.items():
        name = re.sub(r"\s+\d+(?:[.,]\d+)?\s*(?:ml|l|kg|g|-pack)$", "", product["name"].casefold())
        if re.search(rf"\b{re.escape(name)}\b", lowered):
            matches.append((product_id, product))
    return matches


def _needs_shelf_spot_size(before: dict | None, after: dict | None, units_per_spot: int | None) -> bool:
    return bool(not units_per_spot and before and after and before.get("avg_stock") is not None
                and after.get("avg_stock") is not None and round(before["avg_stock"] - after["avg_stock"]))


def _warehouse_space_text(
    before: dict | None, after: dict | None, *, reference: str, units_per_spot: int | None = None,
) -> str:
    if not before or not after or before.get("avg_stock") is None or after.get("avg_stock") is None:
        return ""
    change = round(before["avg_stock"] - after["avg_stock"])
    if change == 0:
        space = "Average end-of-week stock is about the same"
    elif change > 0:
        space = f"This could free about {change:,} units of warehouse capacity on average at week-end"
    else:
        space = f"This would use about {-change:,} more units of warehouse capacity on average at week-end"
    warning = ""
    lost_change = (after.get("lost_units") or 0) - (before.get("lost_units") or 0)
    if lost_change > 0:
        warning = f" It also projects {lost_change:,} more units of unmet demand."
    if units_per_spot and change:
        spots = (before["avg_stock"] - after["avg_stock"]) / units_per_spot
        conversion = (
            f" At {units_per_spot:,} units per shelf spot, that’s about {abs(spots):,.1f} "
            f"shelf-spot equivalents {'freed' if spots > 0 else 'used'} on average."
        )
    elif change:
        conversion = " How many units of this item fit in one shelf spot? I can use that to estimate spots freed or used."
    else:
        conversion = ""
    return f"{space} compared with {reference}.{warning}{conversion}"


def _restock_answer(row: dict, units_per_spot: int | None) -> str:
    p = row["parameters"]
    timing = p.get("buffered_restock")
    if not timing:
        return ""
    lead = p["lead_time_days"]
    shelf = p["shelf_life_days"]
    shelf_note = (f"Recorded shelf life is {shelf:g} days; remaining shelf life by batch isn’t recorded."
                  if shelf and shelf > 0 else "Shelf life isn’t recorded, so I can estimate timing but not a shelf-life-aware order quantity or stock cap.")
    lines = [f"{p['supplier']} has a recorded lead time of {lead:g} days. {shelf_note}"]
    if timing["too_late"]:
        lines.append(
            f"The forecast first falls short on {timing['shortage_date']} without a new order. "
            f"Even ordering at the planning start wouldn’t cover that date with a {timing['buffer_days']}-day delay allowance. "
            "I’d check for an earlier delivery before relying on this supplier."
        )
    elif timing["order_by"]:
        lines.append(
            f"I’d order by {timing['order_by']}. That allows {lead:g} days in transit plus "
            f"{timing['buffer_days']} extra days before the estimated shortage on {timing['shortage_date']}. "
            "This is a daily estimate using forecast demand and open deliveries, not a change to the weekly plan."
        )
    else:
        lines.append(
            "Recorded stock and open deliveries cover the forecast through the planning horizon; "
            "I don’t see a need for a new order in that window."
        )
    simulation = row.get("simulation") or {}
    space = _warehouse_space_text(simulation.get("baseline"), simulation.get("improved"),
                                  reference="the simulated previous ordering cycle", units_per_spot=units_per_spot)
    if space:
        lines.append(f"In a separate stock-policy simulation: {space}")
    return "\n\n".join(lines)


def _insight_chat_response(text: str, state: State) -> dict | None:
    lowered = text.casefold()
    data = planner.load_data(str(DB_PATH))
    matches = _match_products(text, data)
    warehouses = [
        key for key, warehouse in data.warehouses.items()
        if re.search(rf"\b{re.escape(warehouse['name'].casefold())}\b", lowered)
    ]
    previous_product, previous_warehouse = state.insight_scope
    spot_size = re.search(r"\b(\d{1,8})\s+units?\s+(?:per|in (?:a|one))\s+(?:shelf\s+)?spots?\b|\b(?:shelf\s+)?spots?\s+holds?\s+(\d{1,8})\b", lowered)
    bare_spot_size = re.fullmatch(r"(\d{1,8})(?:\s+units?)?[.!]?", lowered.strip()) if state.insight_followup == "space" else None
    if spot_size or bare_spot_size or re.search(r"\b(shelf spots?|space|capacity)\b", lowered):
        intent = "space"
    elif re.search(r"\b(improve|fix|optimise|optimize)\b", lowered):
        intent = "improve"
    elif re.search(r"\b(missing|submit data|add details)\b", lowered):
        intent = "missing"
    elif re.search(r"\b(buy|restock|reorder|order|delivery|lead time|shelf life|space|delay|next|when)\b", lowered):
        intent = "restock"
    elif re.search(r"\b(stock|usage|consumption|cover|forecast|on hand|have)\b", lowered):
        intent = "stock"
    else:
        intent = state.insight_followup or ("stock" if matches or warehouses else "")
    if not intent:
        return None
    state.insight_followup = intent
    if len(matches) > 1:
        return {"type": "question", "text": "Which product should I use: " + ", ".join(item["name"] for _, item in matches) + "?"}
    if not matches and not warehouses and re.search(
        r"\b(?:stock of|buy|restock)\s+(?!(?:next|it|this|that|them|more|again|in|now)\b)[a-z]", lowered,
    ):
        return {"type": "question", "text": "I couldn’t match that product. What product name should I look up?"}
    product_id = matches[0][0] if matches else previous_product
    warehouse_id = warehouses[0] if len(warehouses) == 1 else None
    if not warehouses and product_id == previous_product:
        warehouse_id = previous_warehouse
    state.insight_scope = (product_id, warehouse_id)
    if product_id is None:
        return {"type": "question", "text": "Which product should I check? For example, “When should I buy Olive Oil 500 ml in Hamburg?”"}
    if warehouse_id is None and len(data.warehouses) > 1 and intent in {"improve", "restock", "missing", "space"}:
        return {
            "type": "question",
            "text": f"Which warehouse for {data.products[product_id]['name']}: "
            + " or ".join(item["name"] for item in data.warehouses.values()) + "?",
        }
    named_suppliers = [key for key, supplier in data.suppliers.items() if supplier["name"].casefold() in lowered]
    if intent == "improve":
        if named_suppliers:
            return {"type": "question", "text": "A warehouse stock band applies to stock from every supplier. "
                    "Should I improve the shared stock band, or do you want to set a rule on orders from that supplier?"}
        return propose_improvement(product_id, warehouse_id or next(iter(data.warehouses)), request_text=text)
    rows = insights_product(product_id, warehouse_id)["products"]
    if intent == "space" and len(rows) == 1:
        row = rows[0]
        scope = (product_id, row["warehouse"]["id"])
        if spot_size or bare_spot_size:
            quantity = int((spot_size.group(1) or spot_size.group(2)) if spot_size else bare_spot_size.group(1))
            if quantity < 1:
                return {"type": "question", "text": "A shelf spot needs to hold at least one unit. How many units fit?"}
            state.shelf_spot_sizes[scope] = quantity
        pending = (state.pending_proposal or {}).get("stock_space_comparison") or {}
        if pending.get("scope") != scope:
            active_comparison = next((rule["review"]["space_comparison"] for rule in reversed(state.rules)
                                      if rule.get("source", {}).get("analysis_key") == f"{scope[0]}:{scope[1]}"
                                      and rule.get("review", {}).get("space_comparison")), None)
            if active_comparison:
                pending = {**active_comparison, "scope": scope}
        simulation = row.get("simulation") or {}
        before, after, reference = (
            (pending["before"], pending["after"], pending["reference"]) if pending.get("scope") == scope
            else (simulation.get("baseline"), simulation.get("improved"), "the simulated previous ordering cycle")
        )
        explanation = _warehouse_space_text(before, after, reference=reference, units_per_spot=state.shelf_spot_sizes.get(scope))
        return {"type": "answer", "text": explanation or "I don’t have enough information to compare warehouse capacity yet.",
                "insight_products": rows, "needs_shelf_spot_size": _needs_shelf_spot_size(before, after, state.shelf_spot_sizes.get(scope))}
    first_missing = next((row["missing"][0] for row in rows if row["missing"]), None)
    lines = []
    for row in rows:
        p = row["parameters"]
        stock = f"{p['stock_now']:,} units recorded at planning start" if p["stock_now"] is not None else "stock not recorded"
        usage = f"{p['daily_use']:g} units/day forecast" if p["daily_use"] is not None else "forecast incomplete"
        lines.append(f"{row['product']['name']} in {row['warehouse']['name']}: {stock}; {usage}.")
        if intent == "restock":
            target_warehouse = row["warehouse"]["id"]
            if len(named_suppliers) == 1:
                supplier_id = named_suppliers[0]
                effective, _, _ = _insights_inputs()
                lane = effective.lanes.get((supplier_id, product_id))
                supplier = data.suppliers[supplier_id]["name"]
                if lane is None:
                    lines.append(f"I don’t have a usable lead time from {supplier} for this product. Is there a confirmed offer with a delivery lead time?")
                elif p["stock_now"] is not None and p["daily_use"] is not None:
                    lead = lane["lead_time_weeks"] * 7
                    demand = [effective.demand.get((product_id, target_warehouse, week), 0) for week in data.weeks]
                    inbound = {week: effective.open_arrivals.get((product_id, target_warehouse, week), 0) for week in data.weeks}
                    supplier_row = {"parameters": {
                        **p, "supplier": supplier, "lead_time_days": lead,
                        "buffered_restock": insights.buffered_restock(data.planning_start, demand, p["stock_now"], inbound, lead),
                    }}
                    lines.append(_restock_answer(supplier_row, None))
            elif named_suppliers:
                lines.append("Which supplier’s delivery should I check first?")
            else:
                lines.append(_restock_answer(row, state.shelf_spot_sizes.get((product_id, target_warehouse))))
    if first_missing and intent != "stock":
        lines.append(first_missing["question"])
    if not first_missing and intent == "missing":
        lines.append("The required inputs are available. I can check an improvement for you.")
    simulation = (rows[0].get("simulation") or {}) if len(rows) == 1 else {}
    return {
        "type": "data_gap" if first_missing and intent != "stock" else "answer",
        "text": "\n\n".join(filter(None, lines)),
        "insight_products": rows,
        "next_question": first_missing if intent != "stock" else None,
        "needs_shelf_spot_size": intent == "restock" and not named_suppliers and not first_missing and
            _needs_shelf_spot_size(simulation.get("baseline"), simulation.get("improved"), state.shelf_spot_sizes.get((product_id, warehouse_id))),
    }


def handle_message(state: State, text: str, files: list) -> dict:
    state.pending_proposal = None
    state.pending_scenario = None
    return _message_result(state, text, files)


def handle_insight_chat(state: State, text: str, *, opportunity: dict | None = None) -> dict:
    if opportunity is not None:
        try:
            product_id = int(opportunity["product_id"])
            warehouse_id = int(opportunity["warehouse_id"])
            review_id = opportunity["review_id"]
            if not isinstance(review_id, str) or not review_id:
                raise ValueError
        except (KeyError, TypeError, ValueError):
            return {"type": "decline", "text": "Choose a current nightly stock opportunity first."}
        state.insight_scope = (product_id, warehouse_id)
        response = propose_improvement(product_id, warehouse_id, request_text=text, review_id=review_id)
    else:
        response = _insight_chat_response(text, state)
    response = response or {
        "type": "question",
        "text": "Ask about stock, usage, forecasts, or improving a product's buying plan.",
    }
    if response.get("needs_shelf_spot_size"):
        state.insight_followup = "space"
    state.history.append({"role": "user", "text": text})
    state.history.append({"role": "assistant", "text": response["text"]})
    return response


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
        space = pending.get("stock_space_comparison")
        if space and space["before"] and space["after"]:
            rule["review"]["space_comparison"] = {
                "before": {key: space["before"].get(key) for key in ("avg_stock", "lost_units")},
                "after": {key: space["after"].get(key) for key in ("avg_stock", "lost_units")},
                "reference": "the plan before this rule was approved",
            }
        state.rules = pending["rules_after"]
        event = "replaced" if operation == "replace" else "approved"
        state.audit.append({"event": event, "rule_id": rule["id"], "rule_name": rule["name"], "actor": rule["approved_by"], "source": rule.get("source")})
    state.plan = pending["plan_after"]
    state.nightly_review = None
    state.plan["explanation"] = (
        f"Approved {operation} of {rule['name']}. The planner now uses {len(state.rules)} active rule(s). "
        f"Total cost is €{state.plan.get('metrics', {}).get('cost', 0):,.0f}; lost sales are "
        f"{state.plan.get('metrics', {}).get('lost_sales_units', 0):,} units."
    )
    state.pending_proposal = None
    _save_state_file()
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
            "/insights": "get-insights",
            "/insights/product": "get-insight-product",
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
                elif route == "/insights":
                    self.reply(insights_overview(), trace_output=True)
                elif route == "/insights/product":
                    query = parse_qs(urlsplit(self.path).query)
                    product_value = (query.get("id") or [""])[0]
                    warehouse_value = (query.get("warehouse") or [""])[0]
                    if not product_value.isdigit():
                        self.reply({"error": "a numeric product id is required"}, 400, trace_output=True)
                        return
                    if warehouse_value and not warehouse_value.isdigit():
                        self.reply({"error": "warehouse must be a numeric id"}, 400, trace_output=True)
                        return
                    self.reply(
                        insights_product(
                            int(product_value),
                            int(warehouse_value) if warehouse_value.isdigit() else None,
                        ),
                        trace_output=True,
                    )
                elif route == "/cases":
                    self.reply(example_cases(), trace_output=True)
                elif route == "/documents":
                    self.reply(example_documents(), trace_output=True)
                else:
                    self.reply({"error": "unknown path"}, 404, trace_output=True)
            except KeyError:
                self.reply({"error": "Unknown product or warehouse"}, 404, trace_output=True)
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
            "/insights/data": "submit-insight-data",
            "/insights/improve": "improve-stock-band",
            "/insights/review": "review-stock-opportunities",
            "/insights/chat": "insight-chat",
        }.get(route, "handle-request")
        length = int(self.headers.get("Content-Length") or 0)
        request_body = self.rfile.read(length) or b"{}"
        request_input = {"method": "POST", "route": route, "body_bytes": length}
        request_metadata = {"route": route, "method": "POST", "active_rule_count": len(STATE.rules)}
        request_tags = ["http", route.strip("/") or "root"]
        with STATE._lock, request_trace(span_name, request_input, state=STATE, metadata=request_metadata, tags=request_tags) as span:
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
                elif route == "/insights/chat":
                    if body.get("files"):
                        self.reply({"error": "Attachments are supported in rule and preview modes."}, 400, trace_output=True)
                        return
                    response = handle_insight_chat(STATE, body.get("text", ""), opportunity=body.get("opportunity"))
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
                    if "proposal_id" in body and (
                        not body["proposal_id"]
                        or body["proposal_id"] != (STATE.pending_proposal or {}).get("proposal_id")
                    ):
                        self.reply({"error": "This proposal is no longer pending. Request a new improvement."}, 409, trace_output=True)
                        return
                    if span is not None:
                        span.update(input={
                            **request_input,
                            "pending_proposal": bool(STATE.pending_proposal),
                            "active_rule_count": len(STATE.rules),
                        })
                    response = handle_approve(STATE)
                elif route == "/insights/data":
                    try:
                        response = submit_insight_data(body)
                    except (KeyError, TypeError, ValueError) as error:
                        self.reply({"error": str(error)}, 400, trace_output=True)
                        return
                elif route == "/insights/improve":
                    try:
                        product_id = int(body.get("product_id"))
                        warehouse_id = int(body.get("warehouse_id"))
                    except (TypeError, ValueError):
                        self.reply({"error": "product_id and warehouse_id are required"}, 400, trace_output=True)
                        return
                    if span is not None:
                        span.update(input={
                            **request_input,
                            "product_id": product_id,
                            "warehouse_id": warehouse_id,
                        })
                    response = propose_improvement(
                        product_id, warehouse_id,
                        request_text=str(body.get("text") or "").strip() or None,
                        review_id=body.get("review_id"),
                    )
                elif route == "/insights/review":
                    response = run_stock_review()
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
    STATE.boot()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    stop_review = threading.Event()
    threading.Thread(target=nightly_stock_review, args=(stop_review,), daemon=True).start()
    print(f"Ready on port {PORT}.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_review.set()
        server.server_close()
        if LANGFUSE is not None:
            LANGFUSE.flush()


if __name__ == "__main__":
    main()

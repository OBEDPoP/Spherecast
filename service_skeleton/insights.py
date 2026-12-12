"""Deterministic stock-usage analysis and restock recommendations.

Nothing in this module calls a language model. Every number is calculated from
the supplied SQLite data, so the dashboard can explain exactly where it came
from and the same data always produces the same recommendation.
"""

from __future__ import annotations

import math
import sqlite3
import statistics
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

import planner
from rule_engine import checker_rules

SAFETY_Z = 1.65
DELIVERY_BUFFER_DAYS = 2
MAX_TARGET_COVER_DAYS = 45.0
DEFAULT_CYCLE_DAYS = 28.0
REMAINING_STOCK_VALUE = 0.8

STOCK_RULE_KINDS = {"end_stock_min", "start_stock_max_on_arrival"}


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_offers(database_path: str) -> list[dict]:
    with closing(sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        return [
            dict(row) for row in connection.execute(
                "SELECT sp.SupplierId, sp.ProductId, sp.Price, sp.LeadTimeWeeks, "
                "sp.MinOrderQuantity, s.Name AS SupplierName, s.Country, s.OrderCost "
                "FROM Supplier_Product sp JOIN Supplier s ON s.Id = sp.SupplierId "
                "ORDER BY sp.ProductId, sp.Price"
            )
        ]


def load_order_history(database_path: str) -> list[dict]:
    with closing(sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)) as connection:
        connection.row_factory = sqlite3.Row
        return [
            dict(row) for row in connection.execute(
                "SELECT OrderNumber, SupplierId, ProductId, WarehouseId, Quantity, "
                "OrderDate, DeliveryDate, Status FROM Purchase_Order ORDER BY OrderDate"
            )
        ]


def load_forecast_context(database_path: str) -> tuple[dict[int, list[dict]], set[tuple[int, int, int]]]:
    connection = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
    try:
        retailers: dict[int, list[dict]] = {}
        for retailer_id, name, warehouse_id in connection.execute(
            "SELECT Id, Name, WarehouseId FROM Retailer ORDER BY Id"
        ):
            retailers.setdefault(warehouse_id, []).append({"id": retailer_id, "name": name})
        keys = set(connection.execute("SELECT ProductId, RetailerId, Week FROM Forecast"))
        return retailers, keys
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _median(values: list[float], default: float = 0.0) -> float:
    clean = [float(value) for value in values if value is not None]
    return float(statistics.median(clean)) if clean else default


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _week_date(start: date, week: int | None) -> str | None:
    if not week:
        return None
    return (start + timedelta(days=(week - 1) * 7)).isoformat()


def _offers_for(product_id: int, offers: list[dict]) -> list[dict]:
    return [offer for offer in offers if offer["ProductId"] == product_id]


def _usable_offers(offers: list[dict]) -> list[dict]:
    return [
        offer for offer in offers
        if offer.get("LeadTimeWeeks") is not None and offer.get("LeadTimeWeeks") > 0
    ]


def _primary_offer(offers: list[dict]) -> dict | None:
    usable = _usable_offers(offers)
    if not usable:
        return None
    return min(usable, key=lambda offer: (offer["Price"], offer["LeadTimeWeeks"]))


def _fast_offer(offers: list[dict]) -> dict | None:
    usable = _usable_offers(offers)
    if not usable:
        return None
    return min(usable, key=lambda offer: (offer["LeadTimeWeeks"], offer["Price"]))


def _history_for(history: list[dict], product_id: int, warehouse_id: int) -> dict:
    by_number: dict[str, dict] = {}
    for row in history:
        if row["ProductId"] != product_id or row["WarehouseId"] != warehouse_id:
            continue
        if str(row["Status"]).casefold() != "received":
            continue
        entry = by_number.setdefault(
            row["OrderNumber"],
            {"date": row["OrderDate"], "quantity": 0, "supplier_id": row["SupplierId"]},
        )
        entry["quantity"] += int(row["Quantity"])
    orders = sorted(by_number.values(), key=lambda item: item["date"] or "")
    gaps = []
    for previous, current in zip(orders, orders[1:]):
        try:
            gap = (date.fromisoformat(current["date"]) - date.fromisoformat(previous["date"])).days
        except (TypeError, ValueError):
            continue
        if gap > 0:
            gaps.append(gap)
    cycle_days = _median(gaps, DEFAULT_CYCLE_DAYS)
    typical_qty = _median([order["quantity"] for order in orders], 0.0)
    return {
        "orders": len(orders),
        "cycle_days": cycle_days,
        "typical_qty": typical_qty,
        "last_order_date": orders[-1]["date"] if orders else None,
        "gap_count": len(gaps),
    }


def _scope_matches(scope: dict, product_id: int, warehouse_id: int) -> bool:
    products = list(scope.get("product_ids") or [])
    excluded_products = list(scope.get("exclude_product_ids") or [])
    warehouses = list(scope.get("warehouse_ids") or [])
    excluded_warehouses = list(scope.get("exclude_warehouse_ids") or [])
    if product_id in excluded_products:
        return False
    if products and product_id not in products:
        return False
    if warehouse_id in excluded_warehouses:
        return False
    if warehouses and warehouse_id not in warehouses:
        return False
    return True


def matching_rule_names(rules: list[dict], product_id: int, warehouse_id: int) -> list[str]:
    names = []
    for rule in rules:
        for constraint in rule.get("constraints", []):
            if constraint.get("kind") not in STOCK_RULE_KINDS:
                continue
            if _scope_matches(constraint.get("scope") or {}, product_id, warehouse_id):
                names.append(rule.get("name") or rule.get("description") or rule.get("id", "rule"))
                break
    return names


# ---------------------------------------------------------------------------
# Projection and simulation
# ---------------------------------------------------------------------------

def _project_no_new_orders(demand: list[int], stock: int, open_arrivals: dict[int, int]) -> dict:
    end, lost_series, arrivals_series = [], [], []
    short_week = None
    running = stock
    for index, units in enumerate(demand, start=1):
        arrivals = int(open_arrivals.get(index, 0))
        available = running + arrivals
        sales = min(available, units)
        lost = units - sales
        running = available - sales
        if lost > 0 and short_week is None:
            short_week = index
        end.append(running)
        lost_series.append(lost)
        arrivals_series.append(arrivals)
    return {
        "end": end,
        "lost": lost_series,
        "arrivals": arrivals_series,
        "short_week": short_week,
        "lost_units": sum(lost_series),
    }


def buffered_restock(start: date, demand: list[int], stock: int, inbound: dict[int, int], lead_days: int) -> dict:
    """Estimate the first shortage day with committed receipts and evenly spread weekly demand."""
    buffer_days = DELIVERY_BUFFER_DAYS
    # Work in sevenths of a unit so a zero balance is not rounded into a shortage.
    balance = stock * 7
    for week, units in enumerate(demand):
        balance += inbound.get(week + 1, 0) * 7
        for day in range(7):
            balance -= units
            if balance < 0:
                offset = week * 7 + day
                order_offset = offset - lead_days - buffer_days
                return {
                    "buffer_days": buffer_days,
                    "shortage_date": (start + timedelta(days=offset)).isoformat(),
                    "order_by": (start + timedelta(days=order_offset)).isoformat() if order_offset >= 0 else None,
                    "too_late": order_offset < 0,
                }
    return {"buffer_days": buffer_days, "shortage_date": None, "order_by": None, "too_late": False}


def trim_arrival_estimate(
    orders: list[tuple[int, int, int, int]], projection: dict, demand: list[int], floors: dict[int, int] | None = None,
) -> dict | None:
    """Trim arrivals from the end of the horizon without changing any week's forecast sales."""
    floors = floors or {}
    ending = projection["end"].copy()
    reduced_weeks = set()
    quantities = {}
    for week, quantity, minimum, order_index in sorted(orders, reverse=True):
        available = max(0, min(ending[index] - floors.get(index + 1, 0) for index in range(week - 1, len(ending))))
        reduction = quantity if available >= quantity else min(available, max(0, quantity - minimum))
        if reduction:
            reduced_weeks.add(week)
            quantities[order_index] = quantity - reduction
            for index in range(week - 1, len(ending)):
                ending[index] -= reduction
    if not reduced_weeks:
        return None
    return {
        "avg_stock": sum(ending) / len(ending),
        "lost_units": projection["lost_units"],
        "quantities": quantities,
        "arrival_caps": {
            week: ending[week - 1] + demand[week - 1] - projection["lost"][week - 1]
            for week in sorted(reduced_weeks)
        },
    }


def _simulate(
    demand: list[int],
    initial_stock: int,
    open_arrivals: dict[int, int],
    lead_weeks: int,
    moq: int,
    order_qty: int,
    *,
    mode: str,
    cycle_days: float = DEFAULT_CYCLE_DAYS,
    reorder_point: int = 0,
    safety_units: int = 0,
    target_units: int = 0,
) -> dict:
    """Simulate a simple ordering policy over the planning horizon.

    mode="cycle" orders a fixed quantity every N weeks (the observed rhythm).
    mode="rop" reviews weekly and orders when the inventory position reaches
    the reorder point (the recommended rhythm).
    """
    horizon = len(demand)
    running = initial_stock
    pipeline: dict[int, int] = {}
    open_remaining = {week: int(units) for week, units in open_arrivals.items() if units}
    series, orders = [], []
    step = max(1, round(cycle_days / 7.0))
    order_weeks = set(range(1, horizon + 1, step)) if mode == "cycle" else set()

    for week in range(1, horizon + 1):
        opening = running
        arrivals = int(open_remaining.pop(week, 0)) + int(pipeline.pop(week, 0))
        available = opening + arrivals
        units = demand[week - 1]
        sales = min(available, units)
        lost = units - sales
        running = available - sales

        order_units = 0
        if mode == "cycle":
            if week in order_weeks:
                order_units = max(moq, int(order_qty))
        elif mode == "rop":
            on_order = sum(pipeline.values()) + sum(open_remaining.values())
            position = running + on_order
            if position <= reorder_point and target_units > position:
                need = target_units - position
                order_units = max(moq, math.ceil(need))
        if order_units > 0:
            arrival_week = week + lead_weeks
            pipeline[arrival_week] = pipeline.get(arrival_week, 0) + order_units
            orders.append({"week": week, "arrival_week": arrival_week, "units": order_units})

        series.append({
            "week": week,
            "demand": units,
            "opening": opening,
            "arrivals": arrivals,
            "sales": sales,
            "lost": lost,
            "ending": running,
            "order": order_units,
            "stagnant": max(0, running - target_units) if target_units else 0,
        })

    sold = sum(point["sales"] for point in series)
    available_total = initial_stock + sum(point["arrivals"] for point in series)
    total_ordered = sum(order["units"] for order in orders)
    lost_units = sum(point["lost"] for point in series)
    ending = series[-1]["ending"] if series else initial_stock
    return {
        "series": series,
        "orders": orders,
        "order_count": len(orders),
        "units_ordered": total_ordered,
        "lost_units": lost_units,
        "stockout_weeks": sum(1 for point in series if point["lost"] > 0),
        "sold_units": sold,
        "available_units": available_total,
        "clearance_rate": (sold / available_total) if available_total else 0.0,
        "avg_stock": (sum(point["ending"] for point in series) / len(series)) if series else 0.0,
        "max_stock": max((point["ending"] for point in series), default=initial_stock),
        "stagnant_units": max((point["stagnant"] for point in series), default=0),
        "avg_stagnant_units": (sum(point["stagnant"] for point in series) / len(series)) if series else 0.0,
        "ending_stock": ending,
    }


def _cost_metrics(result: dict, price: float, storage_cost: float, shortage_cost: float) -> dict:
    purchase = result["units_ordered"] * price
    holding = sum(point["ending"] for point in result["series"]) * storage_cost
    lost_cost = result["lost_units"] * shortage_cost
    ending_value = result["ending_stock"] * price * REMAINING_STOCK_VALUE
    return {
        "purchase_value": round(purchase, 2),
        "holding_cost": round(holding, 2),
        "lost_value": round(lost_cost, 2),
        "ending_value": round(ending_value, 2),
        "relevant_cost": round(purchase + holding + lost_cost - ending_value, 2),
    }


# ---------------------------------------------------------------------------
# Product analysis
# ---------------------------------------------------------------------------

def _requirements(
    product: dict,
    stock_known: bool,
    demand: list[int],
    offers: list[dict],
    primary: dict | None,
    history: dict,
    missing_forecast_weeks: list[int],
    missing_forecasts: list[tuple[dict, int]] | None,
    suppliers: dict,
    retailers: list[dict],
) -> list[dict]:
    shelf_life = product.get("shelf_life_days") or 0
    usable = _usable_offers(offers)
    missing_lead = [offer for offer in offers if (offer.get("LeadTimeWeeks") or 0) <= 0]
    items = [
        {
            "field": "shelf_life_days",
            "label": "Shelf life",
            "value": shelf_life,
            "ok": shelf_life > 0,
            "blocking": True,
            "question": (
                f"What is the shelf life of {product['name']} in days? "
                "The dataset stores 0, which cannot be used for a stock band."
            ),
        },
        {
            "field": "offers",
            "label": "Supplier offer",
            "value": len(offers),
            "ok": len(offers) > 0,
            "blocking": True,
            "question": (
                f"Which existing supplier offers {product['name']}, at what unit price, lead time in weeks, and minimum order quantity?"
                if suppliers else "Add a supplier to the source data before submitting an offer."
            ),
            "submittable": bool(suppliers),
            "required_fields": ["warehouse_id", "supplier_id", "price", "lead_time_weeks", "min_order_quantity"],
            "suppliers": [{"id": key, "name": value["name"]} for key, value in suppliers.items()],
        },
        {
            "field": "lead_time_weeks",
            "label": "Lead time",
            "value": primary["LeadTimeWeeks"] if primary else None,
            "ok": bool(usable) and primary is not None,
            "blocking": True,
            "question": (
                f"How many weeks does it take to deliver {product['name']}? "
                "The supplier offer has no lead time."
            ),
            "supplier_id": (missing_lead[0]["SupplierId"] if missing_lead else None),
            "supplier_name": (missing_lead[0]["SupplierName"] if missing_lead else None),
        },
        {
            "field": "forecast",
            "label": "Forecast",
            "value": sum(demand) if not missing_forecast_weeks and not missing_forecasts else None,
            "ok": bool(demand) and not missing_forecast_weeks and not missing_forecasts and sum(demand) > 0,
            "blocking": True,
            "question": (
                f"What is the forecast for {product['name']} for {missing_forecasts[0][0]['name']} in week {missing_forecasts[0][1]}?"
                if missing_forecasts else
                (f"The forecast for {product['name']} is missing for week {missing_forecast_weeks[0]}; "
                + ("select a retailer in this warehouse." if retailers else "add a retailer for this warehouse in the source data first.")
                if missing_forecast_weeks else
                f"The forecast for {product['name']} is zero throughout the horizon; a stock band cannot be derived from it."
                )
            ),
            "submittable": bool(missing_forecasts),
            "required_fields": ["warehouse_id", "retailer_id", "week", "value"],
            "retailer_id": missing_forecasts[0][0]["id"] if missing_forecasts else None,
            "retailer_name": missing_forecasts[0][0]["name"] if missing_forecasts else None,
            "week": missing_forecasts[0][1] if missing_forecasts else (missing_forecast_weeks[0] if missing_forecast_weeks else None),
        },
        {
            "field": "stock",
            "label": "Current stock",
            "value": None,
            "ok": stock_known,
            "blocking": True,
            "question": f"How many units of {product['name']} were in stock at the planning start?",
        },
        {
            "field": "min_order_quantity",
            "label": "Minimum order quantity",
            "value": primary["MinOrderQuantity"] if primary else None,
            "ok": bool(primary) and (primary.get("MinOrderQuantity") or 0) > 0,
            "blocking": True,
            "question": f"What is the minimum order quantity for {product['name']}?",
            "supplier_id": primary["SupplierId"] if primary else None,
            "supplier_name": primary["SupplierName"] if primary else None,
        },
        {
            "field": "order_history",
            "label": "Order history",
            "value": history["orders"],
            "ok": history["gap_count"] > 0,
            "blocking": False,
            "question": (
                f"How often do you order {product['name']}? "
                "There are not enough past orders to infer the current cycle."
            ),
        },
    ]
    return items


def analyze_product(
    data: planner.Data,
    product_id: int,
    warehouse_id: int,
    offers: list[dict],
    history: list[dict],
    rules: list[dict] | None = None,
    plan_orders: list[dict] | None = None,
) -> dict | None:
    product = data.products.get(product_id)
    warehouse = data.warehouses.get(warehouse_id)
    if product is None or warehouse is None:
        return None

    missing_forecast_weeks = [
        week for week in data.weeks if (product_id, warehouse_id, week) not in data.demand
    ]
    retailers = getattr(data, "insight_retailers", {}).get(warehouse_id, [])
    forecast_keys = getattr(data, "insight_forecast_keys", None)
    missing_forecasts = (
        [(retailer, week) for week in data.weeks for retailer in retailers
         if (product_id, retailer["id"], week) not in forecast_keys]
        if forecast_keys is not None else None
    )
    forecast_incomplete = bool(missing_forecast_weeks or missing_forecasts)
    demand = [int(data.demand.get((product_id, warehouse_id, week), 0)) for week in data.weeks]
    total_demand = sum(demand)
    days = len(data.weeks) * 7
    daily_use = total_demand / max(1, days)
    weekly_use = total_demand / max(1, len(data.weeks))
    stock_known = (product_id, warehouse_id) in data.stock
    stock_now = int(data.stock.get((product_id, warehouse_id), 0))
    open_arrivals = {
        week: int(data.open_arrivals.get((product_id, warehouse_id, week), 0))
        for week in data.weeks
        if data.open_arrivals.get((product_id, warehouse_id, week), 0)
    }
    open_inbound = sum(open_arrivals.values())
    plan_arrivals: dict[int, int] = {}
    planned_lines = []
    plan_lines = 0
    plan_units = 0
    next_plan_order = None
    for order_index, order in enumerate(plan_orders or []):
        if order.get("ProductId") != product_id or order.get("WarehouseId") != warehouse_id:
            continue
        supplier_id = order.get("SupplierId")
        lane = data.lanes.get((supplier_id, product_id)) or {}
        lead = lane.get("lead_time_weeks")
        order_week = int(order.get("OrderWeek", 0))
        arrival = order_week + int(lead) if lead is not None else None
        plan_lines += 1
        plan_units += int(order.get("Quantity", 0))
        if next_plan_order is None or order_week < next_plan_order["order_week"]:
            next_plan_order = {"order_week": order_week, "arrival_week": arrival, "units": int(order.get("Quantity", 0))}
        if arrival is not None and 1 <= arrival <= len(data.weeks):
            plan_arrivals[arrival] = plan_arrivals.get(arrival, 0) + int(order.get("Quantity", 0))
            planned_lines.append((arrival, order["Quantity"], lane["min_order_quantity"], order_index))
    scheduled_weeks = sorted(set(open_arrivals) | set(plan_arrivals))
    product_offers = _offers_for(product_id, offers)
    primary = _primary_offer(product_offers)
    fast = _fast_offer(product_offers)
    history_stats = _history_for(history, product_id, warehouse_id)
    shelf_life = float(product.get("shelf_life_days") or 0)
    requirements = _requirements(
        {**product, "name": product["name"]}, stock_known, demand, product_offers, primary, history_stats,
        missing_forecast_weeks, missing_forecasts, data.suppliers, retailers,
    )
    missing = [item for item in requirements if item["blocking"] and not item["ok"]]
    warnings = [item for item in requirements if not item["blocking"] and not item["ok"]]
    warnings.extend(
        {
            "field": "lead_time_weeks",
            "label": "Lead time (optional lane)",
            "value": None,
            "ok": False,
            "blocking": False,
            "question": (
                f"{offer['SupplierName']} has no lead time for {product['name']}. "
                "Add it to use that supplier in the comparison."
            ),
            "supplier_id": offer["SupplierId"],
            "supplier_name": offer["SupplierName"],
        }
        for offer in product_offers
        if (offer.get("LeadTimeWeeks") or 0) <= 0 and primary is not None
    )

    base = {
        "product": {
            "id": product_id,
            "name": product["name"],
            "category": product.get("category"),
            "shelf_life_days": shelf_life,
        },
        "warehouse": {"id": warehouse_id, "name": warehouse["name"]},
        "requirements": requirements,
        "missing": missing,
        "warnings": warnings,
        "active_rule_names": matching_rule_names(rules or [], product_id, warehouse_id),
        "parameters": {
            "daily_use": round(daily_use, 2) if not forecast_incomplete else None,
            "weekly_use": round(weekly_use, 1) if not forecast_incomplete else None,
            "total_demand": total_demand if not forecast_incomplete else None,
            "stock_now": stock_now if stock_known else None,
            "open_inbound": open_inbound,
            "cover_days": round(stock_now / daily_use, 1) if stock_known and not forecast_incomplete and daily_use else None,
            "shelf_life_days": shelf_life,
            "lead_time_weeks": primary["LeadTimeWeeks"] if primary else None,
            "lead_time_days": (primary["LeadTimeWeeks"] * 7) if primary else None,
            "buffered_restock": (
                buffered_restock(data.planning_start, demand, stock_now, open_arrivals, primary["LeadTimeWeeks"] * 7)
                if primary and stock_known and not forecast_incomplete else None
            ),
            "minimum_order_quantity": primary["MinOrderQuantity"] if primary else None,
            "price": primary["Price"] if primary else None,
            "supplier": primary["SupplierName"] if primary else None,
            "fast_supplier": fast["SupplierName"] if fast else None,
            "fast_lead_time_weeks": fast["LeadTimeWeeks"] if fast else None,
            "order_history_orders": history_stats["orders"],
            "inferred_cycle_days": round(history_stats["cycle_days"], 1) if history_stats["gap_count"] else None,
            "typical_order_qty": int(round(history_stats["typical_qty"])) if history_stats["orders"] else None,
            "last_order_date": history_stats["last_order_date"],
            "safety_days": None,
            "safety_units": None,
            "reorder_point_units": None,
            "target_cover_days": None,
            "target_units": None,
            "max_stock_days": None,
            "suggested_order_qty": None,
            "next_order_week": None,
            "next_order_date": None,
            "next_arrival_week": None,
            "next_arrival_date": None,
            "stockout_week": None,
            "stockout_date": None,
            "stagnant_units": 0,
            "stagnant_value": 0.0,
            "lost_sales_units": 0,
            "lost_sales_value": 0.0,
            "value_at_risk": 0.0,
            "clearance_rate": 0.0,
            "order_frequency_13w": None,
            "current_plan_order_lines": plan_lines,
            "current_plan_units": plan_units,
            "current_plan_next_order": next_plan_order,
            "current_plan_next_arrival_date": _week_date(data.planning_start, next_plan_order["arrival_week"]) if next_plan_order else None,
            "next_scheduled_restock_week": scheduled_weeks[0] if scheduled_weeks else None,
            "next_scheduled_restock_date": _week_date(data.planning_start, scheduled_weeks[0]) if scheduled_weeks else None,
            "next_scheduled_restock_units": (
                open_arrivals.get(scheduled_weeks[0], 0) + plan_arrivals.get(scheduled_weeks[0], 0)
                if scheduled_weeks else None
            ),
        },
        "status": "incomplete" if missing else "healthy",
        "status_reason": "",
        "simulation": None,
        "comparison": None,
        "recommendation": "",
        "rule_text": "",
        "methodology": {
            "planning_start": data.planning_start.isoformat(),
            "horizon_weeks": len(data.weeks),
            "stock": "Recorded stock at planning start, not a live inventory feed.",
            "demand": "Forecast average, not measured consumption.",
            "simulation": "Baseline and improved are hypothetical weekly policies, not the optimizer's candidate rule. Excess above target is not measured stock age. Order decisions are simulated after weekly demand; dates denote week starts.",
            "cost": "Estimated from the selected supplier's base price and product storage/shortage costs; excludes order costs and time-varying prices.",
            "clearance": "Forecast units sold divided by stock and arrivals within the horizon; not observed shelf clearance or expiry.",
            "value_at_risk": "Estimated maximum of shortage penalty and end-of-horizon surplus value, not measured loss.",
            "baseline_cycle_days": history_stats["cycle_days"],
            "baseline_cycle_source": "median received-order gap" if history_stats["gap_count"] else "assumed 28 days; insufficient order history",
        },
    }

    if not stock_known or forecast_incomplete:
        base["status_reason"] = "Stock or forecast is missing; no stock projection can be calculated."
        base["recommendation"] = missing[0]["question"]
        for field in ("clearance_rate", "lost_sales_units", "lost_sales_value", "stagnant_units",
                      "stagnant_value", "value_at_risk"):
            base["parameters"][field] = None
        return base

    # The default projection is what the currently approved plan does, not a
    # hypothetical "order nothing" world. This is what the planner sees today.
    committed_arrivals = dict(open_arrivals)
    for week, units in plan_arrivals.items():
        committed_arrivals[week] = committed_arrivals.get(week, 0) + units
    projection = _project_no_new_orders(demand, stock_now, committed_arrivals)
    base["parameters"]["clearance_rate"] = round(
        ((total_demand - projection["lost_units"]) / (stock_now + open_inbound + sum(plan_arrivals.values())))
        if (stock_now + open_inbound + sum(plan_arrivals.values())) else 0.0,
        3,
    )
    base["parameters"]["lost_sales_units"] = projection["lost_units"]
    base["parameters"]["lost_sales_value"] = round(
        projection["lost_units"] * float(product.get("shortage_cost") or 0), 2,
    )
    base["parameters"]["stagnant_units"] = max(
        0, projection["end"][-1] if projection["end"] else stock_now,
    )
    if primary:
        base["parameters"]["stagnant_value"] = round(
            base["parameters"]["stagnant_units"]
            * (float(primary["Price"]) + float(product.get("storage_cost") or 0) * len(data.weeks)),
            2,
        )
        base["parameters"]["value_at_risk"] = round(
            max(base["parameters"]["lost_sales_value"], base["parameters"]["stagnant_value"]), 2,
        )
    else:
        base["parameters"]["stagnant_value"] = None
        base["parameters"]["value_at_risk"] = None
    base["parameters"]["stockout_week"] = projection["short_week"]
    base["parameters"]["stockout_date"] = _week_date(data.planning_start, projection["short_week"])

    if missing or primary is None:
        base["status_reason"] = "Some required values are missing. Submit them to unlock the improvement."
        base["simulation"] = {
            "series": [
                {
                    "week": index,
                    "demand": demand[index - 1],
                    "current_ending": ending,
                    "current_arrivals": projection["arrivals"][index - 1],
                    "baseline_ending": None,
                    "improved_ending": None,
                    "baseline_order": None,
                    "improved_order": None,
                    "baseline_arrivals": None,
                    "improved_arrivals": None,
                }
                for index, ending in enumerate(projection["end"], start=1)
            ],
            "current": {
                "order_count": plan_lines,
                "units_ordered": plan_units,
                "lost_units": projection["lost_units"],
                "ending_stock": projection["end"][-1] if projection["end"] else stock_now,
            },
            "baseline": None,
            "improved": None,
        }
        if missing:
            base["recommendation"] = missing[0]["question"]
            base["rule_text"] = ""
        return base

    lead_weeks = int(primary["LeadTimeWeeks"])
    lead_days = lead_weeks * 7
    price = float(primary["Price"])
    moq = int(primary["MinOrderQuantity"])
    storage_cost = float(product.get("storage_cost") or 0)
    shortage_cost = float(product.get("shortage_cost") or 0)
    sigma = statistics.pstdev(demand) if len(demand) > 1 else 0.0
    floor_safety_days = _clamp(math.ceil(lead_days * 0.5), 3, 14)
    forecast_reserve = max(
        math.ceil(floor_safety_days * daily_use),
        math.ceil(SAFETY_Z * sigma * math.sqrt(max(1, lead_weeks))),
    )
    delay_reserve = math.ceil(DELIVERY_BUFFER_DAYS * daily_use)
    safety_units = forecast_reserve + delay_reserve
    if shelf_life > 0:
        safety_units = min(safety_units, math.ceil(shelf_life * 0.2 * daily_use))
    safety_days = (safety_units / daily_use) if daily_use else 0.0
    reorder_point = math.ceil(lead_days * daily_use) + safety_units

    review_days = _clamp(history_stats["cycle_days"], 7, 28)
    target_cover = lead_days + review_days + safety_days
    if shelf_life > 0:
        target_cover = min(target_cover, max(3.0, shelf_life * 0.75))
    # The target must sit above the reorder point by at least a week; otherwise
    # every weekly review would order again and the recommendation would be
    # noisy rather than useful.
    target_cover = max(target_cover, lead_days + safety_days + 7)
    target_units = math.ceil(target_cover * daily_use)
    max_stock_days = target_cover + 7
    if shelf_life > 0:
        max_stock_days = min(max_stock_days, shelf_life * 0.8)
    max_stock_days = max(max_stock_days, safety_days + 1)

    cycle_qty = int(round(history_stats["typical_qty"])) or max(moq, math.ceil(daily_use * history_stats["cycle_days"]))
    baseline = _simulate(
        demand, stock_now, open_arrivals, lead_weeks, moq, cycle_qty,
        mode="cycle", cycle_days=history_stats["cycle_days"], target_units=target_units,
    )
    improved = _simulate(
        demand, stock_now, open_arrivals, lead_weeks, moq, 0,
        mode="rop", reorder_point=reorder_point, safety_units=safety_units, target_units=target_units,
    )
    baseline.update(_cost_metrics(baseline, price, storage_cost, shortage_cost))
    improved.update(_cost_metrics(improved, price, storage_cost, shortage_cost))
    first_order = improved["orders"][0] if improved["orders"] else None
    order_week = first_order["week"] if first_order else None
    arrival_week = first_order["arrival_week"] if first_order else None
    recommended_qty = first_order["units"] if first_order else 0

    current_series = [
        {
            "week": index,
            "demand": demand[index - 1],
            "arrivals": projection["arrivals"][index - 1],
            "ending": ending,
            "lost": projection["lost"][index - 1],
        }
        for index, ending in enumerate(projection["end"], start=1)
    ]
    current = {
        "series": current_series,
        "order_count": plan_lines,
        "units_ordered": plan_units,
        "lost_units": projection["lost_units"],
        "stockout_weeks": sum(1 for lost in projection["lost"] if lost > 0),
        "sold_units": total_demand - projection["lost_units"],
        "available_units": stock_now + open_inbound + sum(plan_arrivals.values()),
        "clearance_rate": (
            (total_demand - projection["lost_units"]) / (stock_now + open_inbound + sum(plan_arrivals.values()))
            if (stock_now + open_inbound + sum(plan_arrivals.values())) else 0.0
        ),
        "avg_stock": sum(projection["end"]) / len(projection["end"]) if projection["end"] else stock_now,
        "max_stock": max(projection["end"], default=stock_now),
        "stagnant_units": max((max(0, value - target_units) for value in projection["end"]), default=0),
        "avg_stagnant_units": (
            sum(max(0, value - target_units) for value in projection["end"]) / len(projection["end"])
            if projection["end"] else 0
        ),
        "ending_stock": projection["end"][-1] if projection["end"] else stock_now,
    }
    current.update(_cost_metrics(current, price, storage_cost, shortage_cost))

    series = [
        {
            "week": base_point["week"],
            "demand": base_point["demand"],
            "current_ending": current_point["ending"],
            "current_arrivals": current_point["arrivals"],
            "baseline_ending": base_point["ending"],
            "improved_ending": improved_point["ending"],
            "baseline_order": base_point["order"],
            "improved_order": improved_point["order"],
            "baseline_arrivals": base_point["arrivals"],
            "improved_arrivals": improved_point["arrivals"],
        }
        for base_point, current_point, improved_point in zip(
            baseline["series"], current["series"], improved["series"],
        )
    ]

    cover_days = (stock_now / daily_use) if daily_use else 0.0
    stagnant_units = base["parameters"]["stagnant_units"]
    if projection["short_week"] and max(1, projection["short_week"] - lead_weeks) <= 1:
        status = "stockout"
        reason = (
            f"Forecast stockout in week {projection['short_week']} "
            f"({_week_date(data.planning_start, projection['short_week'])}), "
            f"and the lead time is {lead_weeks} weeks from the planning start."
        )
    elif cover_days < lead_days + safety_days:
        status = "low"
        reason = f"Estimated {cover_days:.1f} days of cover against a {lead_days}-day lead time."
    elif stagnant_units > max(10, 0.15 * (stock_now + open_inbound)) or cover_days > target_cover + 14:
        status = "excess"
        reason = (
            f"An estimated {stagnant_units:,} units remain after the forecast horizon; "
            f"target cover is {target_cover:.0f} days."
        )
    else:
        status = "healthy"
        reason = f"Estimated {cover_days:.1f} days of cover under the forecast."

    base["status"] = status
    base["status_reason"] = reason
    base["parameters"].update({
        "safety_days": round(safety_days, 1),
        "safety_units": int(safety_units),
        "forecast_reserve_units": forecast_reserve,
        "delay_reserve_units": delay_reserve,
        "reorder_point_units": int(reorder_point),
        "target_cover_days": round(target_cover, 1),
        "target_units": int(target_units),
        "max_stock_days": round(max_stock_days, 1),
        "suggested_order_qty": int(recommended_qty),
        "next_order_week": order_week,
        "next_order_date": _week_date(data.planning_start, order_week),
        "next_arrival_week": arrival_week,
        "next_arrival_date": _week_date(data.planning_start, arrival_week),
        "order_frequency_13w": improved["order_count"],
    })
    base["simulation"] = {
        "series": series,
        "current": {key: value for key, value in current.items() if key != "series"},
        "baseline": {key: value for key, value in baseline.items() if key != "series"},
        "improved": {key: value for key, value in improved.items() if key != "series"},
    }
    base["comparison"] = {
        "order_count": {"before": baseline["order_count"], "after": improved["order_count"]},
        "avg_stock": {"before": round(baseline["avg_stock"], 0), "after": round(improved["avg_stock"], 0)},
        "stagnant_units": {"before": baseline["stagnant_units"], "after": improved["stagnant_units"]},
        "clearance_rate": {
            "before": round(baseline["clearance_rate"], 3),
            "after": round(improved["clearance_rate"], 3),
        },
        "stockout_weeks": {"before": baseline["stockout_weeks"], "after": improved["stockout_weeks"]},
        "lost_units": {"before": baseline["lost_units"], "after": improved["lost_units"]},
        "relevant_cost": {
            "before": round(baseline["relevant_cost"], 0),
            "after": round(improved["relevant_cost"], 0),
        },
    }
    floors = {}
    if planned_lines and rules:
        for rule in checker_rules(data, rules):
            for check in rule["checks"]:
                if check["type"] == "end_stock_min":
                    for pid, wid, week, minimum in check["items"]:
                        if (pid, wid) == (product_id, warehouse_id):
                            floors[week] = max(floors.get(week, 0), minimum)
    base["trim_estimate"] = trim_arrival_estimate(planned_lines, projection, demand, floors)
    base["recommendation"] = (
        f"Keep about {safety_days:.0f} days of safety stock (reorder at {int(reorder_point):,} units) "
        f"and cap stock at {max_stock_days:.0f} days when a delivery arrives. "
        f"Hypothetical policy's next order: week {order_week} ({base['parameters']['next_order_date']}), "
        f"arriving {base['parameters']['next_arrival_date']}, about {recommended_qty:,} units."
        if order_week else
        f"The hypothetical policy places no order during the forecast horizon. "
        f"Safety stock target is {safety_days:.0f} days and the arrival cap is {max_stock_days:.0f} days."
    )
    base["rule_text"] = (
        f"Keep at least {safety_days:.0f} days of safety stock for {product['name']} in {warehouse['name']}, "
        f"and cap stock at {max_stock_days:.0f} days in a week when a new order arrives."
    )
    return base


def analyze_all(
    data: planner.Data,
    offers: list[dict],
    history: list[dict],
    rules: list[dict] | None = None,
    plan_orders: list[dict] | None = None,
) -> list[dict]:
    rows = []
    for product_id in data.products:
        for warehouse_id in data.warehouses:
            analysis = analyze_product(
                data, product_id, warehouse_id, offers, history, rules, plan_orders,
            )
            if analysis:
                rows.append(analysis)
    rows.sort(
        key=lambda row: (
            {"stockout": 0, "low": 1, "incomplete": 2, "excess": 3, "healthy": 4}.get(row["status"], 5),
            -float(row["parameters"].get("value_at_risk") or 0),
        )
    )
    return rows


def summarize(rows: list[dict]) -> dict:
    return {
        "products": len(rows),
        "stockout_risk": sum(1 for row in rows if row["status"] in {"stockout", "low"}),
        "excess": sum(1 for row in rows if row["status"] == "excess"),
        "incomplete": sum(1 for row in rows if row["status"] == "incomplete"),
        "healthy": sum(1 for row in rows if row["status"] == "healthy"),
        "value_at_risk": round(sum(float(row["parameters"].get("value_at_risk") or 0) for row in rows), 0),
        "with_rules": sum(1 for row in rows if row["active_rule_names"]),
    }


def suggested_rules(rows: list[dict], limit: int = 4) -> list[dict]:
    suggestions = []
    for row in rows:
        if row["status"] not in {"stockout", "low", "excess"}:
            continue
        parameters = row["parameters"]
        text = row["rule_text"]
        if not text:
            continue
        suggestions.append({
            "product_id": row["product"]["id"],
            "warehouse_id": row["warehouse"]["id"],
            "title": f"{row['product']['name']} · {row['warehouse']['name']}",
            "text": text,
            "reason": row["status_reason"],
            "status": row["status"],
            "value_at_risk": parameters.get("value_at_risk", 0),
            "safety_days": parameters.get("safety_days"),
            "max_stock_days": parameters.get("max_stock_days"),
        })
        if len(suggestions) >= limit:
            break
    return suggestions


def build_improvement_rule(analysis: dict) -> dict:
    product = analysis["product"]
    warehouse = analysis["warehouse"]
    parameters = analysis["parameters"]
    safety_days = max(1.0, round(float(parameters["safety_days"]), 1))
    max_stock_days = max(safety_days + 1, round(float(parameters["max_stock_days"]), 1))
    scope = {"product_ids": [product["id"]], "warehouse_ids": [warehouse["id"]]}
    name = f"Stock band for {product['name']} in {warehouse['name']}"
    description = (
        f"Keep at least {safety_days:g} days of safety stock and, in a week when a new order arrives, "
        f"never hold more than {max_stock_days:g} days of stock for {product['name']} in {warehouse['name']}."
    )
    assumptions = [
        f"Demand uses the {analysis['methodology']['horizon_weeks']}-week forecast: {parameters['total_demand']:,} units, "
        f"{parameters['daily_use']:g} units per day.",
        f"Lead time is {parameters['lead_time_weeks']} weeks from {parameters['supplier']}, "
        f"with a minimum order quantity of {parameters['minimum_order_quantity']:,} units.",
        (
            f"The historical median order gap is {parameters['inferred_cycle_days']:g} days "
            f"({parameters['order_history_orders']} received orders)."
            if parameters["inferred_cycle_days"] is not None else
            "The hypothetical baseline assumes a 28-day order cycle because order history is insufficient."
        ),
        f"Shelf life is {parameters['shelf_life_days']:g} days; the proposed cap is {max_stock_days:g} days.",
        "The stock rule applies to this product in this warehouse across suppliers. "
        "The reference supplier informs the calculation, but the rule does not require buying from it.",
    ]
    evidence = [
        {
            "source": "Forecast",
            "quote": (
                f"{parameters['total_demand']:,} units over {analysis['methodology']['horizon_weeks']} weeks "
                f"({parameters['daily_use']:g} units/day, {parameters['weekly_use']:g} units/week)."
            ),
        },
        {
            "source": "Stock",
            "quote": (
                f"{parameters['stock_now']:,} units on hand plus {parameters['open_inbound']:,} inbound, "
                f"{parameters['cover_days']:g} days of cover."
            ),
        },
        {
            "source": "Supplier_Product",
            "quote": (
                f"{parameters['supplier']} · €{parameters['price']:g}/unit · "
                f"{parameters['lead_time_weeks']} weeks · MOQ {parameters['minimum_order_quantity']:,}."
            ),
        },
        {
            "source": "Purchase_Order",
            "quote": (
                f"{parameters['order_history_orders']} received orders; "
                + (f"median gap {parameters['inferred_cycle_days']:g} days."
                   if parameters["inferred_cycle_days"] is not None else "not enough dated orders to infer a cycle.")
            ),
        },
    ]
    return {
        "operation": "add",
        "name": name,
        "description": description,
        "constraints": [
            {
                "kind": "end_stock_min",
                "scope": scope,
                "value": safety_days,
                "unit": "days",
                "measure": "quantity",
                "operator": ">=",
                "exception_stock_below_days": None,
                "explanation": (
                    "Safety stock adds a two-day delivery reserve to forecast variability before applying the shelf-life cap."
                ),
            },
            {
                "kind": "start_stock_max_on_arrival",
                "scope": scope,
                "value": max_stock_days,
                "unit": "days",
                "measure": "quantity",
                "operator": "<=",
                "exception_stock_below_days": None,
                "explanation": (
                    "The arrival cap limits stock when a new order arrives."
                ),
            },
        ],
        "data_changes": [],
        "source": {
            "request_text": f"Improve stock usage for {product['name']} in {warehouse['name']}.",
            "files": [],
            "evidence": evidence,
            "assumptions": assumptions,
            "requested_by": "Agnes buying-plan analysis (identity unverified)",
            "origin": "buying_plan",
            "analysis_key": f"{product['id']}:{warehouse['id']}",
        },
        "review": {
            "original_request": f"Improve stock usage for {product['name']} in {warehouse['name']}.",
            "matched_data": [
                {
                    "rule": "Safety stock",
                    "value": safety_days,
                    "unit": "days",
                    "products": [product["name"]],
                    "warehouses": [warehouse["name"]],
                    "suppliers": ["All suppliers for this warehouse stock pool"],
                    "weeks": [],
                    "source_explanation": (
                        f"Forecast reserve {parameters['forecast_reserve_units']:,} units + "
                        f"two-day delivery reserve {parameters['delay_reserve_units']:,} units, "
                        f"capped at 20% of shelf-life demand; target {parameters['safety_units']:,} units."
                        if "forecast_reserve_units" in parameters else analysis["recommendation"]
                    ),
                },
                {
                    "rule": "Maximum stock on arrival",
                    "value": max_stock_days,
                    "unit": "days",
                    "products": [product["name"]],
                    "warehouses": [warehouse["name"]],
                    "suppliers": ["All suppliers for this warehouse stock pool"],
                    "weeks": [],
                    "source_explanation": (
                        f"Target cover {parameters['target_cover_days']:g} days plus one week, capped at 80% "
                        "of shelf life, with a minimum of safety stock plus one day."
                    ),
                },
            ],
            "data_changes": [],
            "assumptions": assumptions,
        },
        "status": "pending_approval",
    }


def build_arrival_cap_rule(analysis: dict, caps: dict[int, int]) -> dict:
    rule = build_improvement_rule(analysis)
    product = analysis["product"]
    warehouse = analysis["warehouse"]
    rule["name"] = f"Arrival stock limits for {product['name']} in {warehouse['name']}"
    limits = ", ".join(f"{quantity:,} units in week {week}" for week, quantity in caps.items())
    rule["description"] = (
        f"For {product['name']} in {warehouse['name']}, limit stock after new deliveries to {limits}. "
        "No new cap applies in other weeks, and existing open orders remain fixed."
    )
    rule["constraints"] = [
        {
            **rule["constraints"][1], "unit": "units", "value": quantity,
            "scope": {"product_ids": [product["id"]], "warehouse_ids": [warehouse["id"]], "weeks": [week]},
            "explanation": "A trial reduction of new orders retained the same weekly forecast sales; open deliveries stayed fixed.",
        }
        for week, quantity in caps.items()
    ]
    rule["source"]["assumptions"] = rule["review"]["assumptions"] = [
        "The review trims projected surplus while preserving weekly forecast sales, active stock floors, and supplier minimum order quantities.",
        "The cap is on shared warehouse stock immediately after deliveries, in just the weeks shown. Other active rules still apply.",
    ]
    rule["review"]["matched_data"] = [
        {
            "rule": "Maximum stock on arrival", "value": quantity, "unit": "units",
            "products": [product["name"]], "warehouses": [warehouse["name"]],
            "suppliers": ["All suppliers for this warehouse stock pool"], "weeks": [week],
            "source_explanation": rule["constraints"][index]["explanation"],
        }
        for index, (week, quantity) in enumerate(caps.items())
    ]
    return rule

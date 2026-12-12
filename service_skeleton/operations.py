"""Inventory observations and month-level estimates for the planning workspace."""

import csv
import hmac
import io
from datetime import date, timedelta

import checker


def connector_authorized(token: str, authorization: str) -> bool:
    return bool(token) and hmac.compare_digest(
        authorization.encode("utf-8"), f"Bearer {token}".encode("utf-8")
    )


def inventory_rows(payload, data) -> list[dict]:
    rows = payload.get("rows")
    if "csv" in payload:
        content = payload["csv"]
        if not isinstance(content, str):
            raise ValueError("Upload a CSV file.")
        rows = list(csv.DictReader(io.StringIO(content.lstrip("\ufeff"))))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5000:
        raise ValueError("Provide between 1 and 5,000 inventory rows.")
    normalized = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Each inventory row must be an object.")
        values = {}
        for field in ("product_id", "warehouse_id", "on_hand", "reorder_at"):
            value = row.get(field)
            if field == "reorder_at" and value in (None, ""):
                values[field] = None
                continue
            if not str(value).isascii() or not str(value).isdigit() or len(str(value)) > 10 or int(value) > 10**9:
                raise ValueError(f"{field} must be a whole number between 0 and 1 billion.")
            values[field] = int(value)
        pid, wid = values["product_id"], values["warehouse_id"]
        if pid not in data.products or wid not in data.warehouses:
            raise ValueError(f"Unknown product #{pid} or warehouse #{wid}.")
        if (pid, wid) in normalized:
            raise ValueError(f"Product #{pid} and warehouse #{wid} occur more than once.")
        normalized[pid, wid] = values
    return list(normalized.values())


def inventory_report(feed, data, plan, rules) -> dict:
    if not feed:
        return {"received_at": None, "signals": [], "drafts": []}
    previous = {(row["product_id"], row["warehouse_id"]): row["on_hand"] for row in feed["previous"]}
    signals, drafts = [], []
    for row in feed["rows"]:
        pid, wid = row["product_id"], row["warehouse_id"]
        key = (pid, wid)
        before = previous.get(key)
        threshold = row["reorder_at"]
        low = threshold is not None and row["on_hand"] <= threshold
        detail = {
            **row, "product": data.products[pid]["name"], "warehouse": data.warehouses[wid]["name"],
            "previous_on_hand": before, "low": low,
        }
        signals.append(detail)
        if low:
            orders = [
                order for order in (plan or {}).get("orders", [])
                if (order["ProductId"], order["WarehouseId"]) == key
            ]
            drafts.append({
                **detail, "id": f"{feed['id']}:{pid}:{wid}",
                "approved_rules": [
                    {"id": rule["id"], "name": rule.get("name", rule["id"]), "description": rule.get("description", "")}
                    for rule in rules if applies_to_stock(rule, pid, wid, data.lanes)
                ],
                "planned_orders": orders,
            })
    return {"received_at": feed["received_at"], "snapshot_id": feed["id"], "signals": signals, "drafts": drafts}


def applies_to_stock(rule, pid, wid, lanes) -> bool:
    for item in rule.get("constraints", []):
        scope = item.get("scope") or {}
        if any((scope.get(key) and value not in scope[key]) or value in (scope.get(f"exclude_{key}") or [])
               for key, value in (("product_ids", pid), ("warehouse_ids", wid))):
            continue
        suppliers = scope.get("supplier_ids") or []
        excluded = scope.get("exclude_supplier_ids") or []
        if not suppliers and not excluded or any(
            product == pid and (not suppliers or sid in suppliers) and sid not in excluded for sid, product in lanes
        ):
            return True
    return any((item.get("product_id") in (None, pid)) and (item.get("warehouse_id") in (None, wid))
               for item in rule.get("data_changes", []))


def next_month_cost(data: dict, orders: list, today: date) -> dict:
    first = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
    following = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    start = data["planning_start"]
    weeks = {
        week for week in data["weeks"]
        if first <= start + timedelta(weeks=week - 1) < following
    }
    result = {"month": first.strftime("%B %Y"), "weeks": len(weeks), "total": None}
    if not weeks:
        return result
    lines, errors = checker.read_orders(data, orders)
    if errors:
        return result
    simulation = checker.simulate(data, lines)
    purchase = sum(qty * checker.price_in_week(data["lanes"][sid, pid], week)
                   for (sid, pid, _, week), qty in lines.items() if week in weeks)
    fees = sum(data["suppliers"][sid]["order_cost"]
               for sid, _, _ in {(sid, wid, week) for sid, _, wid, week in lines if week in weeks})
    storage = sum(qty * data["products"][pid]["storage_cost"]
                  for (pid, _, week), qty in simulation["end_stock"].items() if week in weeks)
    shortage = sum(qty * data["products"][pid]["shortage_cost"]
                   for (pid, _, week), qty in simulation["lost_sales"].items() if week in weeks)
    return {**result, "purchase": purchase, "order_fees": fees, "storage": storage,
            "shortage": shortage, "total": purchase + fees + storage + shortage}

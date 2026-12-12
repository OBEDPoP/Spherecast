"""Compile typed policy rules into CP-SAT constraints and checker rules."""

from __future__ import annotations

import copy
import math
from collections import defaultdict

import checker
import planner
from interpretation import Constraint, DataChange, Scope


class RuleValidationError(ValueError):
    pass


def _selected(value: int, chosen: list[int], excluded: list[int], all_values: list[int]) -> bool:
    include = set(chosen) if chosen else set(all_values)
    return value in include and value not in set(excluded)


def matching_products(scope: Scope, data: planner.Data) -> list[int]:
    return [
        product_id for product_id in data.products
        if _selected(product_id, scope.product_ids, scope.exclude_product_ids, list(data.products))
    ]


def matching_suppliers(scope: Scope, data: planner.Data) -> list[int]:
    return [
        supplier_id for supplier_id in data.suppliers
        if _selected(supplier_id, scope.supplier_ids, scope.exclude_supplier_ids, list(data.suppliers))
    ]


def matching_warehouses(scope: Scope, data: planner.Data) -> list[int]:
    return [
        warehouse_id for warehouse_id in data.warehouses
        if _selected(warehouse_id, scope.warehouse_ids, scope.exclude_warehouse_ids, list(data.warehouses))
    ]


def matching_weeks(scope: Scope, data: planner.Data) -> list[int]:
    weeks = scope.weeks or list(data.weeks)
    return [week for week in weeks if week in data.weeks]


def _effective_price(lane: dict, week: int | None = None) -> float:
    if week is None:
        return lane["price"]
    return lane.get("price_by_week", {}).get(week, lane["price"])


def _price_after_change(change: DataChange, lane: dict, week: int | None = None) -> float:
    current = _effective_price(lane, week)
    if change.unit == "euros":
        if change.operation == "set":
            return change.value
        if change.operation == "increase_by":
            return current + change.value
        if change.operation == "decrease_by":
            return current - change.value
        raise RuleValidationError("A relative price operation must use the percent unit.")
    if change.unit == "percent":
        if change.operation == "decrease_by":
            factor = 1 - change.value / 100
        elif change.operation in {"increase_by", "percent_change"}:
            factor = 1 + change.value / 100
        else:
            raise RuleValidationError("A percentage price change must specify an increase or decrease.")
        return current * factor
    raise RuleValidationError("A supplier price change must use euros or percent.")


def _lead_time_after_change(change: DataChange, lane: dict) -> int:
    if change.unit != "weeks":
        raise RuleValidationError("A supplier lead-time change must use the weeks unit.")
    current = lane["lead_time_weeks"]
    if current is None:
        raise RuleValidationError("The supplier-and-product lane has no lead time to change.")
    if change.value < 0:
        raise RuleValidationError("A lead time change must use a non-negative whole number of weeks.")
    if change.operation == "set":
        updated = change.value
    elif change.operation == "increase_by":
        updated = current + change.value
    elif change.operation == "decrease_by":
        updated = current - change.value
    else:
        raise RuleValidationError("A lead-time change must set, increase, or decrease whole weeks.")
    if updated < 0 or int(updated) != updated:
        raise RuleValidationError("A lead time must be a non-negative whole number of weeks.")
    return int(updated)


def _refresh_lowest_prices(data: planner.Data, product_ids: set[int]) -> None:
    """Keep the planner's terminal-stock valuation aligned with changed prices."""
    last_week = data.weeks[-1]
    for product_id in product_ids:
        prices = [
            _effective_price(lane, last_week)
            for (_, lane_product_id), lane in data.lanes.items()
            if lane_product_id == product_id
        ]
        prices.extend(
            lane["price"] for lane in data.skipped_lanes
            if lane["ProductId"] == product_id and lane.get("price") is not None
        )
        if prices:
            data.lowest_price[product_id] = min(prices)


def _validated_lane(change: DataChange, data: planner.Data) -> dict:
    if change.supplier_id is None or change.product_id is None:
        raise RuleValidationError("A supplier price or lead-time change needs a supplier ID and a product ID.")
    lane = data.lanes.get((change.supplier_id, change.product_id))
    if lane is None:
        raise RuleValidationError(
            "The supplier and product lane is not available in the planning data. "
            "Check the supplier, product, and stored lead time."
        )
    return lane


def validate_rule(rule: dict, data: planner.Data) -> None:
    product_ids = set(data.products)
    supplier_ids = set(data.suppliers)
    warehouse_ids = set(data.warehouses)
    weeks = set(data.weeks)
    for constraint in rule.get("constraints", []):
        scope = Constraint.model_validate(constraint).scope
        if not set(scope.product_ids + scope.exclude_product_ids) <= product_ids:
            raise RuleValidationError("The rule names a product ID that is not in the supplied data.")
        if not set(scope.supplier_ids + scope.exclude_supplier_ids) <= supplier_ids:
            raise RuleValidationError("The rule names a supplier ID that is not in the supplied data.")
        if not set(scope.warehouse_ids + scope.exclude_warehouse_ids) <= warehouse_ids:
            raise RuleValidationError("The rule names a warehouse ID that is not in the supplied data.")
        if not set(scope.weeks) <= weeks:
            raise RuleValidationError("The rule names a planning week outside the supplied horizon.")
        constraint = Constraint.model_validate(constraint)
        if constraint.value < 0:
            raise RuleValidationError("Rule quantities, limits, and prices cannot be negative.")
        if constraint.kind == "order_multiple" and (constraint.value < 1 or int(constraint.value) != constraint.value):
            raise RuleValidationError("An order multiple must be a positive whole number.")
        if constraint.exception_stock_below_days is not None and constraint.kind != "order_line_max":
            raise RuleValidationError("A low-stock exception is only supported for an order-line limit.")
    working_data = data
    for raw_change in rule.get("data_changes", []):
        change = DataChange.model_validate(raw_change)
        if not math.isfinite(change.value):
            raise RuleValidationError("A data change needs a finite value.")
        if not set(change.weeks) <= weeks:
            raise RuleValidationError("The data change names a planning week outside the supplied horizon.")
        if change.kind == "warehouse_capacity":
            if change.warehouse_id not in warehouse_ids:
                raise RuleValidationError("The capacity change names an unknown warehouse.")
            if change.unit not in {"units", "percent"}:
                raise RuleValidationError("Warehouse capacity must use absolute units or a percentage.")
            if change.operation != "set":
                raise RuleValidationError("Warehouse capacity changes must specify the resulting value.")
            if change.value < 0 or (change.unit == "percent" and change.value > 100):
                raise RuleValidationError("Warehouse capacity must be a non-negative value of at most 100 percent.")
            continue

        if change.supplier_id not in supplier_ids:
            raise RuleValidationError("The data change names an unknown supplier.")
        if change.product_id not in product_ids:
            raise RuleValidationError("The data change names an unknown product.")
        lane = _validated_lane(change, working_data)
        if change.kind == "supplier_price":
            if change.unit not in {"euros", "percent"}:
                raise RuleValidationError("A supplier price change must use euros or percent.")
            if change.operation != "percent_change" and change.value < 0:
                raise RuleValidationError("Use percent_change with a signed value for a price decrease.")
            target_weeks = change.weeks or [None, *lane.get("price_by_week", {})]
            for week in target_weeks:
                price = _price_after_change(change, lane, week)
                if not math.isfinite(price) or price < 0:
                    raise RuleValidationError("A supplier price must be finite and cannot become negative.")
        else:
            if change.weeks:
                raise RuleValidationError("A lead-time change applies to the whole supplier-product lane, not single weeks.")
            _lead_time_after_change(change, lane)
        working_data, _ = apply_rule_data(working_data, [{"data_changes": [raw_change]}])


def explicit_policy_change(text: str, operation: str) -> bool:
    lowered = text.casefold()
    if operation == "replace":
        return any(word in lowered for word in ("replace", "supersede", "change of plan", "instead of", "not in weeks", "update the rule"))
    if operation == "remove":
        return any(word in lowered for word in ("remove", "cancel", "withdraw", "delete", "no longer apply", "found a solution"))
    return True


def apply_rule_data(base_data: planner.Data, rules: list[dict]) -> tuple[planner.Data, dict]:
    data = copy.deepcopy(base_data)
    checker_changes: dict[str, list[dict]] = {"capacity": [], "price": [], "lead_time": []}
    priced_products: set[int] = set()
    for rule in rules:
        for raw_change in rule.get("data_changes", []):
            change = DataChange.model_validate(raw_change)
            if change.kind == "warehouse_capacity":
                warehouse = data.warehouses[change.warehouse_id]
                for week in dict.fromkeys(change.weeks or data.weeks):
                    capacity = (
                        int(math.floor(warehouse["capacity"] * change.value / 100))
                        if change.unit == "percent" else int(change.value)
                    )
                    warehouse.setdefault("capacity_by_week", {})[week] = capacity
                    checker_changes["capacity"].append({
                        "warehouse": change.warehouse_id,
                        "week": week,
                        "capacity": capacity,
                    })
                continue

            lane = _validated_lane(change, data)
            if change.kind == "supplier_price":
                priced_products.add(change.product_id)
                if change.weeks:
                    for week in dict.fromkeys(change.weeks):
                        price = _price_after_change(change, lane, week)
                        if price < 0:
                            raise RuleValidationError("A supplier price cannot become negative.")
                        lane.setdefault("price_by_week", {})[week] = price
                        checker_changes["price"].append({
                            "supplier": change.supplier_id,
                            "product": change.product_id,
                            "price": price,
                            "weeks": [week],
                        })
                else:
                    price = _price_after_change(change, lane)
                    if price < 0:
                        raise RuleValidationError("A supplier price cannot become negative.")
                    week_prices = {
                        week: _price_after_change(change, lane, week)
                        for week in lane.get("price_by_week", {})
                    }
                    lane["price"] = price
                    checker_changes["price"].append({
                        "supplier": change.supplier_id,
                        "product": change.product_id,
                        "price": price,
                    })
                    for week, week_price in week_prices.items():
                        lane["price_by_week"][week] = week_price
                        checker_changes["price"].append({
                            "supplier": change.supplier_id,
                            "product": change.product_id,
                            "price": week_price,
                            "weeks": [week],
                        })
            else:
                lead_time = _lead_time_after_change(change, lane)
                lane["lead_time_weeks"] = lead_time
                checker_changes["lead_time"].append({
                    "supplier": change.supplier_id,
                    "product": change.product_id,
                    "lead_time_weeks": lead_time,
                })
    _refresh_lowest_prices(data, priced_products)
    return data, checker_changes


def _days_as_units(days: float, data: planner.Data, product_id: int, warehouse_id: int) -> int:
    total_demand = sum(data.demand.get((product_id, warehouse_id, week), 0) for week in data.weeks)
    return int(math.ceil(days * total_demand / 91 - 1e-10))


def _max_days_as_units(days: float, data: planner.Data, product_id: int, warehouse_id: int) -> int:
    """Largest whole-unit stock that is still at most the requested number of days."""
    total_demand = sum(data.demand.get((product_id, warehouse_id, week), 0) for week in data.weeks)
    return int(math.floor(days * total_demand / 91 + 1e-10))


def _first_arrival(data: planner.Data, product_id: int) -> int:
    arrivals = [1 + lane["lead_time_weeks"] for (supplier_id, pid), lane in data.lanes.items() if pid == product_id]
    return min(arrivals, default=data.weeks[0])


def _constraint_weeks(raw: dict, data: planner.Data, product_id: int | None = None) -> list[int]:
    constraint = Constraint.model_validate(raw)
    weeks = matching_weeks(constraint.scope, data)
    # A safety-stock floor can only be replenished from the first week in
    # which a new order can arrive. Apply this calendar boundary even when
    # the interpreter expands an unqualified "each week" request into an
    # explicit full-horizon week list.
    if product_id is not None and constraint.kind == "end_stock_min":
        weeks = [week for week in weeks if week >= _first_arrival(data, product_id)]
    return weeks


def checker_rules(data: planner.Data, rules: list[dict]) -> list[dict]:
    compiled = []
    for rule in rules:
        checks = []
        for raw in rule.get("constraints", []):
            constraint = Constraint.model_validate(raw)
            scope = constraint.scope
            products = matching_products(scope, data)
            suppliers = matching_suppliers(scope, data)
            warehouses = matching_warehouses(scope, data)
            weeks = matching_weeks(scope, data)
            if constraint.kind == "end_stock_min":
                items = []
                for product_id in products:
                    for warehouse_id in warehouses:
                        for week in _constraint_weeks(raw, data, product_id):
                            units = int(constraint.value) if constraint.unit == "units" else _days_as_units(constraint.value, data, product_id, warehouse_id)
                            items.append([product_id, warehouse_id, week, units])
                checks.append({"type": "end_stock_min", "items": items})
            elif constraint.kind == "start_stock_max_on_arrival":
                items = []
                for product_id in products:
                    for warehouse_id in warehouses:
                        for week in weeks:
                            units = int(constraint.value) if constraint.unit == "units" else _max_days_as_units(constraint.value, data, product_id, warehouse_id)
                            items.append([product_id, warehouse_id, week, units])
                checks.append({"type": "start_stock_max_on_arrival", "items": items})
            elif constraint.kind == "order_line_max":
                items = []
                for supplier_id in suppliers:
                    for product_id in products:
                        for warehouse_id in warehouses:
                            for week in weeks:
                                threshold = None
                                if constraint.exception_stock_below_days is not None:
                                    threshold = _days_as_units(constraint.exception_stock_below_days, data, product_id, warehouse_id)
                                items.append([supplier_id, product_id, warehouse_id, week, int(constraint.value), threshold])
                checks.append({"type": "line_max", "items": items})
            elif constraint.kind == "aggregate_order_limit":
                checks.append({
                    "type": "sum",
                    "suppliers": suppliers or None,
                    "products": products or None,
                    "warehouses": warehouses or None,
                    "weeks": weeks or None,
                    "measure": constraint.measure,
                    "op": constraint.operator,
                    "value": constraint.value,
                })
            elif constraint.kind == "order_multiple":
                checks.append({
                    "type": "multiple",
                    "suppliers": suppliers or None,
                    "products": products or None,
                    "warehouses": warehouses or None,
                    "weeks": weeks or None,
                    "multiple": int(constraint.value),
                })
        compiled.append({"rule": rule["id"], "description": rule.get("description", ""), "checks": checks})
    return compiled


def review_constraints(data: planner.Data, constraints: list[dict]) -> list[dict]:
    """Produce human-readable scope rows without asking the model to invent data labels."""
    rows = []
    for raw in constraints:
        constraint = Constraint.model_validate(raw)
        scope = constraint.scope
        products = matching_products(scope, data)
        suppliers = matching_suppliers(scope, data)
        warehouses = matching_warehouses(scope, data)
        weeks = matching_weeks(scope, data)
        labels = {
            "end_stock_min": "Minimum stock at week end",
            "start_stock_max_on_arrival": "Maximum stock when an order arrives",
            "order_line_max": "Maximum per order line",
            "aggregate_order_limit": f"Aggregate {constraint.measure} {constraint.operator} limit",
            "order_multiple": "Order quantity multiple",
        }
        unit = "days" if constraint.unit == "days" else ("EUR" if constraint.unit == "euros" else "units")
        row = {
            "rule": labels[constraint.kind],
            "value": int(constraint.value) if constraint.value.is_integer() else constraint.value,
            "unit": f"multiple of {int(constraint.value)}" if constraint.kind == "order_multiple" else unit,
            "products": [data.products[item]["name"] for item in products[:12]],
            "product_count": len(products),
            "suppliers": [data.suppliers[item]["name"] for item in suppliers[:12]],
            "supplier_count": len(suppliers),
            "warehouses": [data.warehouses[item]["name"] for item in warehouses],
            "weeks": weeks,
            "exception": f"No cap when start stock is below {constraint.exception_stock_below_days:g} days" if constraint.exception_stock_below_days is not None else None,
            "source_explanation": constraint.explanation,
        }
        rows.append(row)
    return rows


def _scope_matches_key(scope: Scope, key: tuple[int, ...], data: planner.Data, *, with_week: bool = True) -> bool:
    supplier_id, product_id, warehouse_id, week = key
    return (
        product_id in matching_products(scope, data)
        and supplier_id in matching_suppliers(scope, data)
        and warehouse_id in matching_warehouses(scope, data)
        and (not with_week or week in matching_weeks(scope, data))
    )


def add_constraints(planning_model: planner.Model, data: planner.Data, rules: list[dict]) -> None:
    """Compile validated semantic constraints into the CP-SAT model."""
    cp = planning_model.cp_model
    for rule in rules:
        for raw in rule.get("constraints", []):
            constraint = Constraint.model_validate(raw)
            scope = constraint.scope
            products = matching_products(scope, data)
            suppliers = matching_suppliers(scope, data)
            warehouses = matching_warehouses(scope, data)
            weeks = matching_weeks(scope, data)

            if constraint.kind == "end_stock_min":
                for product_id in products:
                    for warehouse_id in warehouses:
                        threshold = int(constraint.value) if constraint.unit == "units" else _days_as_units(constraint.value, data, product_id, warehouse_id)
                        for week in _constraint_weeks(raw, data, product_id):
                            variable = planning_model.end_stock.get((product_id, warehouse_id, week))
                            if variable is None:
                                raise RuleValidationError("The stock rule refers to a planning week without a planner variable.")
                            cp.add(variable >= threshold)

            elif constraint.kind == "start_stock_max_on_arrival":
                for product_id in products:
                    for warehouse_id in warehouses:
                        threshold = int(constraint.value) if constraint.unit == "units" else _max_days_as_units(constraint.value, data, product_id, warehouse_id)
                        for week in weeks:
                            start = planning_model.start_stock.get((product_id, warehouse_id, week))
                            if start is None:
                                continue
                            arrivals = [
                                planning_model.quantity[(supplier_id, product_id, warehouse_id, order_week)]
                                for supplier_id in data.suppliers
                                for order_week in data.weeks
                                if (supplier_id, product_id, warehouse_id, order_week) in planning_model.quantity
                                and order_week + data.lanes[supplier_id, product_id]["lead_time_weeks"] == week
                            ]
                            if not arrivals:
                                continue
                            arrived = cp.new_bool_var(f"rule_{rule['id']}_arrival_{product_id}_{warehouse_id}_{week}")
                            total_arrivals = sum(arrivals)
                            cp.add(total_arrivals >= 1).only_enforce_if(arrived)
                            cp.add(total_arrivals == 0).only_enforce_if(arrived.Not())
                            cp.add(start <= threshold).only_enforce_if(arrived)

            elif constraint.kind == "order_line_max":
                for key, quantity in planning_model.quantity.items():
                    if not _scope_matches_key(scope, key, data):
                        continue
                    if constraint.exception_stock_below_days is None:
                        cp.add(quantity <= int(constraint.value))
                        continue
                    threshold = _days_as_units(constraint.exception_stock_below_days, data, key[1], key[2])
                    start = planning_model.start_stock[(key[1], key[2], key[3])]
                    low_stock = cp.new_bool_var(f"rule_{rule['id']}_low_stock_{'_'.join(map(str, key))}")
                    cp.add(start <= threshold - 1).only_enforce_if(low_stock)
                    cp.add(start >= threshold).only_enforce_if(low_stock.Not())
                    cp.add(quantity <= int(constraint.value)).only_enforce_if(low_stock.Not())

            elif constraint.kind == "aggregate_order_limit":
                matching_lines = [
                    (key, variable) for key, variable in planning_model.quantity.items()
                    if _scope_matches_key(scope, key, data)
                ]
                if constraint.measure == "quantity":
                    total = sum(variable for _, variable in matching_lines)
                elif constraint.measure == "spend":
                    total = sum(
                        round(data.lanes[key[0], key[1]].get("price_by_week", {}).get(key[3], data.lanes[key[0], key[1]]["price"]) * planner.MONEY_SCALE) * variable
                        for key, variable in matching_lines
                    )
                else:
                    groups = defaultdict(list)
                    for key, _ in matching_lines:
                        groups[key[0], key[2], key[3]].append(planning_model.line_ordered[key])
                    indicators = []
                    for group, line_vars in groups.items():
                        indicator = cp.new_bool_var(f"rule_{rule['id']}_order_count_{'_'.join(map(str, group))}")
                        cp.add_max_equality(indicator, line_vars)
                        indicators.append(indicator)
                    total = sum(indicators)
                limit = int(round(constraint.value * planner.MONEY_SCALE)) if constraint.measure == "spend" else int(constraint.value)
                if constraint.operator == "<=":
                    cp.add(total <= limit)
                else:
                    cp.add(total >= limit)

            elif constraint.kind == "order_multiple":
                multiple = int(constraint.value)
                for key, quantity in planning_model.quantity.items():
                    if not _scope_matches_key(scope, key, data):
                        continue
                    upper = int(quantity.proto.domain[-1])
                    quotient = cp.new_int_var(0, upper // multiple, f"rule_{rule['id']}_multiple_{'_'.join(map(str, key))}")
                    cp.add(quantity == multiple * quotient)


def evaluate_plan(database_path: str, data: planner.Data, orders: list[dict], rules: list[dict]) -> dict:
    compiled = checker_rules(data, rules)
    _, changes = apply_rule_data(planner.load_data(database_path), rules)
    return checker.check_plan(
        checker.load_data(database_path), orders, rules=compiled, data_changes=changes,
    )


def compare_replenishment_weeks(
    database_path: str, rules: list[dict], rule: dict, orders: list[dict], preferred_week: int | None = None,
) -> dict | None:
    """Check adjacent order weeks, protecting availability before comparing receiving loads."""
    bans = [Constraint.model_validate(item) for item in rule.get("constraints", [])
            if item["kind"] == "order_line_max" and item["value"] == 0 and item.get("exception_stock_below_days") is None]
    if len(bans) != 1 or len(bans[0].scope.weeks) != 1 or len(bans[0].scope.product_ids) != 1:
        return None
    scope = bans[0].scope
    week = scope.weeks[0]
    data, changes = apply_rule_data(planner.load_data(database_path), rules)
    check_data = checker.apply_changes(checker.load_data(database_path), changes)
    compiled = checker_rules(data, rules)
    lines, errors = checker.read_orders(check_data, orders)
    if errors or checker.basic_violations(check_data, lines):
        return None
    pid = scope.product_ids[0]
    warehouses, suppliers = matching_warehouses(scope, data), matching_suppliers(scope, data)
    moved = {key: quantity for key, quantity in lines.items()
             if key[1] == pid and key[2] in warehouses and key[0] in suppliers and key[3] == week}
    before = checker.simulate(check_data, lines)
    limits = {key: lost for key, lost in before["lost_sales"].items() if key[0] == pid and key[1] in warehouses}
    advice = {"skip_week": week, "options": [], "recommended_week": None, "had_orders": bool(moved)}
    result = {
        "availability_limits": limits, "total_lost_limit": sum(before["lost_sales"].values()),
        "product_id": pid, "warehouses": warehouses, "suppliers": suppliers, "advice": advice, "candidate": None,
    }
    if not moved:
        return result

    unchanged = {key: quantity for key, quantity in lines.items() if key not in moved}
    existing_inbound = {}
    for source in (check_data["open_arrivals"], checker.simulate(check_data, unchanged)["new_arrivals"]):
        for (_, warehouse, receipt_week), quantity in source.items():
            key = warehouse, receipt_week
            existing_inbound[key] = existing_inbound.get(key, 0) + quantity
    ranked = []
    order_fields = ("SupplierId", "ProductId", "WarehouseId", "OrderWeek", "Quantity")
    for target in (week - 1, week + 1):
        if target not in data.weeks:
            continue
        option = {"week": target, "safe": False}
        advice["options"].append(option)
        shifted, added = unchanged.copy(), {}
        for (sid, product, warehouse, _), quantity in moved.items():
            key = sid, product, warehouse, target
            shifted[key] = shifted.get(key, 0) + quantity
            receipt = warehouse, target + data.lanes[sid, product]["lead_time_weeks"]
            added[receipt] = added.get(receipt, 0) + quantity
        if any(receipt_week not in data.weeks for _, receipt_week in added):
            option["reason"] = "Delivery would fall outside the planning horizon."
            continue
        receiving = [{"warehouse": data.warehouses[warehouse]["name"], "week": receipt_week,
                      "already_scheduled": existing_inbound.get((warehouse, receipt_week), 0), "added": quantity}
                     for (warehouse, receipt_week), quantity in sorted(added.items())]
        option["receiving"] = receiving
        after = checker.simulate(check_data, shifted)
        shortage_week = min((key[2] for key, limit in limits.items() if after["lost_sales"][key] > limit), default=None)
        candidate_orders = [dict(zip(order_fields, (*key, qty))) for key, qty in sorted(shifted.items())]
        checked = checker.check_plan(check_data, candidate_orders, rules=compiled)
        if shortage_week is not None:
            option["reason"] = f"Would increase projected unmet demand in week {shortage_week}."
        elif not checked["valid"] or not checked["all_rules_obeyed"]:
            option["reason"] = "Would break a planning constraint or approved rule."
        else:
            peak = max(item["already_scheduled"] + item["added"] for item in receiving)
            option.update(safe=True, peak_receipt_units=peak, reason="Preserves forecast availability and passes the rule checks.")
            ranked.append((peak, checked["cost"], target, {
                "orders": candidate_orders, "status": "CHECKED",
                "metrics": {"cost": checked["cost"], "lost_sales_units": checked["lost_sales_units"],
                            "basic_constraints_valid": True, "active_rules_obeyed": True},
            }))
    if ranked:
        _, _, advice["recommended_week"], result["candidate"] = min(ranked)
        if preferred_week is not None:
            result["candidate"] = next((plan for _, _, target, plan in ranked if target == preferred_week), None)
            advice["selected_week"] = preferred_week if result["candidate"] else None
    return result


def solve_rules(
    database_path: str,
    rules: list[dict],
    deterministic_time: float = 60.0,
    hint_orders: list[dict] | None = None,
    availability_limits: dict | None = None,
    total_lost_limit: int | None = None,
    wall_time: float | None = None,
) -> tuple[dict | None, planner.Data, dict, str]:
    base_data = planner.load_data(database_path)
    validation_data = base_data
    for rule in rules:
        validate_rule(rule, validation_data)
        validation_data, _ = apply_rule_data(validation_data, [rule])
    data, changes = apply_rule_data(base_data, rules)
    model = planner.build_model(data)
    add_constraints(model, data, rules)
    for key, limit in (availability_limits or {}).items():
        model.cp_model.add(model.lost_sales[key] <= limit)
    if total_lost_limit is not None:
        model.cp_model.add(sum(model.lost_sales.values()) <= total_lost_limit)
    # Divisibility constraints sharply increase search difficulty. Give those
    # plans a longer deterministic search so the returned plan is cost-competitive.
    has_order_multiple = any(
        raw.get("kind") == "order_multiple"
        for rule in rules for raw in rule.get("constraints", [])
    )
    solve_budget = max(deterministic_time, 180.0 if has_order_multiple else 60.0)
    time_limit = {"wall_time": wall_time} if wall_time is not None else {}
    result = planner.solve(model, deterministic_time=solve_budget, hint_orders=hint_orders, **time_limit)
    if result is None:
        return None, data, changes, model.solver_status or "UNKNOWN"
    checked = checker.check_plan(
        checker.load_data(database_path), result["orders"],
        rules=checker_rules(data, rules), data_changes=changes,
    )
    if not checked["valid"] or not checked["all_rules_obeyed"]:
        return None, data, changes, "VERIFICATION_FAILED"
    if availability_limits or total_lost_limit is not None:
        check_data = checker.apply_changes(checker.load_data(database_path), changes)
        lines, _ = checker.read_orders(check_data, result["orders"])
        lost = checker.simulate(check_data, lines)["lost_sales"]
        if any(lost[key] > limit for key, limit in (availability_limits or {}).items()) or (
            total_lost_limit is not None and sum(lost.values()) > total_lost_limit
        ):
            return None, data, changes, "VERIFICATION_FAILED"
    result["metrics"] = {
        "cost": checked["cost"],
        "lost_sales_units": checked["lost_sales_units"],
        "basic_constraints_valid": checked["valid"],
        "active_rules_obeyed": checked["all_rules_obeyed"],
    }
    return result, data, changes, result["status"]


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
    for change in rule.get("data_changes", []):
        change = DataChange.model_validate(change)
        if change.warehouse_id not in warehouse_ids or not set(change.weeks) <= weeks:
            raise RuleValidationError("The capacity change names an unknown warehouse or planning week.")
        if change.value < 0 or (change.unit == "percent" and change.value > 100):
            raise RuleValidationError("Warehouse capacity must be a non-negative value of at most 100 percent.")


def explicit_policy_change(text: str, operation: str) -> bool:
    lowered = text.casefold()
    if operation == "replace":
        return any(word in lowered for word in ("replace", "supersede", "change of plan", "instead of", "not in weeks", "update the rule"))
    if operation == "remove":
        return any(word in lowered for word in ("remove", "cancel", "withdraw", "delete", "no longer apply", "found a solution"))
    return True


def apply_rule_data(base_data: planner.Data, rules: list[dict]) -> tuple[planner.Data, dict]:
    data = copy.deepcopy(base_data)
    checker_changes: dict[str, list[dict]] = {"capacity": []}
    for rule in rules:
        for raw_change in rule.get("data_changes", []):
            change = DataChange.model_validate(raw_change)
            warehouse = data.warehouses[change.warehouse_id]
            for week in change.weeks or data.weeks:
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


def solve_rules(
    database_path: str,
    rules: list[dict],
    deterministic_time: float = 60.0,
    hint_orders: list[dict] | None = None,
) -> tuple[dict | None, planner.Data, dict, str]:
    base_data = planner.load_data(database_path)
    for rule in rules:
        validate_rule(rule, base_data)
    data, changes = apply_rule_data(base_data, rules)
    model = planner.build_model(data)
    add_constraints(model, data, rules)
    # Divisibility constraints sharply increase search difficulty. Give those
    # plans a longer deterministic search so the returned plan is cost-competitive.
    has_order_multiple = any(
        raw.get("kind") == "order_multiple"
        for rule in rules for raw in rule.get("constraints", [])
    )
    solve_budget = max(deterministic_time, 180.0 if has_order_multiple else 60.0)
    result = planner.solve(model, deterministic_time=solve_budget, hint_orders=hint_orders)
    if result is None:
        return None, data, changes, model.solver_status or "UNKNOWN"
    checked = checker.check_plan(
        checker.load_data(database_path), result["orders"],
        rules=checker_rules(data, rules), data_changes=changes,
    )
    if not checked["valid"] or not checked["all_rules_obeyed"]:
        return None, data, changes, "VERIFICATION_FAILED"
    result["metrics"] = {
        "cost": checked["cost"],
        "lost_sales_units": checked["lost_sales_units"],
        "basic_constraints_valid": checked["valid"],
        "active_rules_obeyed": checked["all_rules_obeyed"],
    }
    return result, data, changes, result["status"]


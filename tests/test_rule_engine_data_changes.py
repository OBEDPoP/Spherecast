"""Regression tests for supplier price and lead-time data changes.

These tests are deterministic and do not call the language model or the API.
"""

from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "service_skeleton"))
sys.path.insert(0, str(ROOT / "planner"))
sys.path.insert(0, str(ROOT / "tests"))

import checker  # noqa: E402
import planner  # noqa: E402
import rule_engine  # noqa: E402
import server  # noqa: E402
from interpretation import DataChange, RuleInterpretation  # noqa: E402


def tiny_planner_data(lead_time: int = 2, price: float = 5.0) -> planner.Data:
    return planner.Data(
        weeks=[1, 2, 3],
        planning_start=date(2027, 1, 4),
        products={
            1: {
                "name": "Test Product",
                "category": "Test",
                "shelf_life_days": 365,
                "storage_cost": 0.0,
                "shortage_cost": 100.0,
            }
        },
        suppliers={1: {"name": "Test Supplier", "country": "DE", "order_cost": 0.0}},
        lanes={(1, 1): {
            "price": price,
            "price_by_week": {},
            "lead_time_weeks": lead_time,
            "min_order_quantity": 1,
        }},
        warehouses={1: {"name": "Test Warehouse", "capacity": 100_000, "capacity_by_week": {}}},
        demand={(1, 1, week): 100 for week in (1, 2, 3)},
        stock={(1, 1): 0},
        open_arrivals={},
        lowest_price={1: price},
    )


def tiny_checker_data(lead_time: int = 2, price: float = 5.0) -> dict:
    return {
        "weeks": [1, 2, 3],
        "planning_start": date(2027, 1, 4),
        "products": {
            1: {
                "name": "Test Product",
                "category": "Test",
                "shelf_life_days": 365,
                "storage_cost": 0.0,
                "shortage_cost": 100.0,
            }
        },
        "suppliers": {1: {"name": "Test Supplier", "country": "DE", "order_cost": 0.0}},
        "lanes": {(1, 1): {
            "price": price,
            "price_by_week": {},
            "lead_time_weeks": lead_time,
            "min_order_quantity": 1,
        }},
        "warehouses": {1: {"name": "Test Warehouse", "capacity": 100_000, "capacity_by_week": {}}},
        "demand": {(1, 1, week): 100 for week in (1, 2, 3)},
        "stock": {(1, 1): 0},
        "open_arrivals": {},
    }


def write_tiny_database(path: str) -> None:
    """Create a two-supplier database for end-to-end planner tests."""
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE Settings (PlanningStart TEXT, PlanningWeeks INTEGER);
        CREATE TABLE Product (
            Id INTEGER PRIMARY KEY, Name TEXT, Category TEXT, ShelfLifeDays INTEGER,
            StorageCost REAL, ShortageCost REAL
        );
        CREATE TABLE Supplier (Id INTEGER PRIMARY KEY, Name TEXT, Country TEXT, OrderCost REAL);
        CREATE TABLE Supplier_Product (
            SupplierId INTEGER, ProductId INTEGER, Price REAL,
            LeadTimeWeeks INTEGER, MinOrderQuantity INTEGER
        );
        CREATE TABLE Warehouse (Id INTEGER PRIMARY KEY, Name TEXT, Capacity INTEGER);
        CREATE TABLE Retailer (Id INTEGER PRIMARY KEY, WarehouseId INTEGER);
        CREATE TABLE Forecast (RetailerId INTEGER, ProductId INTEGER, Week INTEGER, Quantity INTEGER);
        CREATE TABLE Stock (ProductId INTEGER, WarehouseId INTEGER, Quantity INTEGER);
        CREATE TABLE Purchase_Order (
            OrderNumber TEXT, SupplierId INTEGER, ProductId INTEGER, WarehouseId INTEGER,
            DeliveryDate TEXT, Quantity INTEGER, Status TEXT
        );
        """
    )
    connection.execute("INSERT INTO Settings VALUES ('2027-01-04', 3)")
    connection.execute("INSERT INTO Product VALUES (1, 'Test Product', 'Test', 365, 0, 1000)")
    connection.execute("INSERT INTO Supplier VALUES (1, 'Expensive Supplier', 'DE', 0)")
    connection.execute("INSERT INTO Supplier VALUES (2, 'Cheap Supplier', 'DE', 0)")
    connection.execute("INSERT INTO Supplier_Product VALUES (1, 1, 5.0, 1, 1)")
    connection.execute("INSERT INTO Supplier_Product VALUES (2, 1, 4.0, 1, 1)")
    connection.execute("INSERT INTO Warehouse VALUES (1, 'Test Warehouse', 100000)")
    connection.execute("INSERT INTO Retailer VALUES (1, 1)")
    for week in (1, 2, 3):
        connection.execute(
            "INSERT INTO Forecast VALUES (1, 1, ?, 100)", (week,),
        )
    connection.execute("INSERT INTO Stock VALUES (1, 1, 0)")
    connection.commit()
    connection.close()


def rule(*data_changes: dict) -> dict:
    return {"id": "R1", "constraints": [], "data_changes": list(data_changes)}


def price_change(**overrides) -> dict:
    return {
        "kind": "supplier_price",
        "supplier_id": 1,
        "product_id": 1,
        "value": 7.5,
        "unit": "euros",
        "operation": "set",
        **overrides,
    }


def lead_time_change(**overrides) -> dict:
    return {
        "kind": "supplier_lead_time",
        "supplier_id": 1,
        "product_id": 1,
        "value": 1,
        "unit": "weeks",
        "operation": "set",
        **overrides,
    }


class DataChangeModelTests(unittest.TestCase):
    def test_supplier_price_and_lead_time_are_typed_data_changes(self):
        price = DataChange.model_validate(price_change())
        lead = DataChange.model_validate(lead_time_change())
        self.assertEqual(price.kind, "supplier_price")
        self.assertEqual((price.supplier_id, price.product_id), (1, 1))
        self.assertEqual(price.unit, "euros")
        self.assertEqual(lead.kind, "supplier_lead_time")
        self.assertEqual(lead.unit, "weeks")

    def test_existing_capacity_change_keeps_its_defaults(self):
        capacity = DataChange.model_validate({
            "kind": "warehouse_capacity",
            "warehouse_id": 1,
            "weeks": [2],
            "value": 40,
            "unit": "percent",
        })
        self.assertEqual(capacity.weeks, [2])
        self.assertEqual(capacity.operation, "set")
        self.assertIsNone(capacity.supplier_id)


class ValidationTests(unittest.TestCase):
    def test_valid_price_and_lead_time_changes_pass(self):
        data = tiny_planner_data()
        rule_engine.validate_rule(rule(price_change()), data)
        rule_engine.validate_rule(rule(lead_time_change()), data)
        rule_engine.validate_rule(
            rule(price_change(value=10, unit="percent", operation="increase_by")),
            data,
        )
        rule_engine.validate_rule(
            rule(price_change(value=10, unit="percent", operation="percent_change")),
            data,
        )

    def test_unknown_lane_is_rejected(self):
        data = tiny_planner_data()
        data.products[2] = dict(data.products[1])
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "lane is not available"):
            rule_engine.validate_rule(
                rule(price_change(product_id=2)),
                data,
            )
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "unknown supplier"):
            rule_engine.validate_rule(
                rule(price_change(supplier_id=2)),
                data,
            )

    def test_missing_supplier_or_product_is_rejected(self):
        data = tiny_planner_data()
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "unknown product"):
            rule_engine.validate_rule(rule(lead_time_change(product_id=99)), data)

    def test_non_whole_and_negative_lead_times_are_rejected(self):
        data = tiny_planner_data()
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "whole number"):
            rule_engine.validate_rule(rule(lead_time_change(value=1.5)), data)
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "whole number"):
            rule_engine.validate_rule(rule(lead_time_change(value=-1)), data)

    def test_lane_wide_lead_time_rejects_week_scoping(self):
        data = tiny_planner_data()
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "whole supplier-product lane"):
            rule_engine.validate_rule(
                rule(lead_time_change(weeks=[2])),
                data,
            )

    def test_price_cannot_become_negative(self):
        data = tiny_planner_data(price=5.0)
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "cannot become negative"):
            rule_engine.validate_rule(
                rule(price_change(value=6, operation="decrease_by")),
                data,
            )
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "signed value"):
            rule_engine.validate_rule(
                rule(price_change(value=-1.0, operation="decrease_by")),
                data,
            )

    def test_out_of_horizon_week_is_rejected(self):
        data = tiny_planner_data()
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "outside the supplied horizon"):
            rule_engine.validate_rule(rule(price_change(weeks=[4])), data)

    def test_capacity_validation_still_works(self):
        data = tiny_planner_data()
        rule_engine.validate_rule(rule({
            "kind": "warehouse_capacity",
            "warehouse_id": 1,
            "weeks": [2, 3],
            "value": 40,
            "unit": "percent",
        }), data)
        with self.assertRaisesRegex(rule_engine.RuleValidationError, "unknown warehouse"):
            rule_engine.validate_rule(rule({
                "kind": "warehouse_capacity",
                "warehouse_id": 99,
                "weeks": [2],
                "value": 40,
                "unit": "percent",
            }), data)


class ApplyRuleDataTests(unittest.TestCase):
    def test_base_price_change_updates_data_and_checker_changes(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(), [rule(price_change(value=7.5))],
        )
        self.assertEqual(data.lanes[(1, 1)]["price"], 7.5)
        self.assertEqual(changes["price"], [
            {"supplier": 1, "product": 1, "price": 7.5},
        ])
        self.assertEqual(changes["capacity"], [])
        self.assertEqual(changes["lead_time"], [])

    def test_week_scoped_price_change_only_affects_listed_weeks(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(), [rule(price_change(value=6.0, weeks=[2, 3]))],
        )
        lane = data.lanes[(1, 1)]
        self.assertEqual(lane["price"], 5.0)
        self.assertEqual(lane["price_by_week"], {2: 6.0, 3: 6.0})
        self.assertEqual(changes["price"], [
            {"supplier": 1, "product": 1, "price": 6.0, "weeks": [2]},
            {"supplier": 1, "product": 1, "price": 6.0, "weeks": [3]},
        ])

    def test_relative_changes_are_applied_in_order(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(),
            [rule(
                price_change(value=10, unit="percent", operation="increase_by"),
                price_change(value=1, unit="euros", operation="decrease_by"),
            )],
        )
        self.assertAlmostEqual(data.lanes[(1, 1)]["price"], 4.5)
        self.assertEqual([item["price"] for item in changes["price"]], [5.5, 4.5])

    def test_global_change_updates_prior_week_overrides(self):
        rules = [
            rule(price_change(value=8, weeks=[2])),
            rule(price_change(value=10, unit="percent", operation="increase_by")),
        ]
        data, changes = rule_engine.apply_rule_data(tiny_planner_data(), rules)
        self.assertAlmostEqual(data.lanes[(1, 1)]["price"], 5.5)
        self.assertAlmostEqual(data.lanes[(1, 1)]["price_by_week"][2], 8.8)
        checked = checker.apply_changes(tiny_checker_data(), changes)["lanes"][(1, 1)]
        self.assertAlmostEqual(checker.price_in_week(checked, 2), 8.8)

    def test_duplicate_weeks_do_not_apply_a_relative_change_twice(self):
        data, _ = rule_engine.apply_rule_data(
            tiny_planner_data(),
            [rule(price_change(value=10, unit="percent", operation="increase_by", weeks=[2, 2]))],
        )
        self.assertAlmostEqual(data.lanes[(1, 1)]["price_by_week"][2], 5.5)

    def test_missing_lead_time_lane_still_counts_for_stock_value(self):
        data = tiny_planner_data()
        data.skipped_lanes = [{"SupplierId": 2, "ProductId": 1, "price": 2.0}]
        changed, _ = rule_engine.apply_rule_data(data, [rule(price_change(value=7))])
        self.assertEqual(changed.lowest_price[1], 2.0)

    def test_changes_are_validated_in_sequence(self):
        rule_engine.validate_rule(
            rule(price_change(value=10), price_change(value=6, operation="decrease_by")),
            tiny_planner_data(),
        )

    def test_percent_change_accepts_a_signed_decrease(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(),
            [rule(price_change(value=-20, unit="percent", operation="percent_change"))],
        )
        self.assertAlmostEqual(data.lanes[(1, 1)]["price"], 4.0)
        self.assertAlmostEqual(changes["price"][0]["price"], 4.0)

    def test_lead_time_change_updates_lane_and_checker_changes(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(lead_time=2), [rule(lead_time_change(value=1))],
        )
        self.assertEqual(data.lanes[(1, 1)]["lead_time_weeks"], 1)
        self.assertEqual(changes["lead_time"], [
            {"supplier": 1, "product": 1, "lead_time_weeks": 1},
        ])

    def test_lead_time_can_be_increased_or_decreased_relatively(self):
        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(lead_time=2),
            [rule(lead_time_change(value=1, operation="increase_by"))],
        )
        self.assertEqual(data.lanes[(1, 1)]["lead_time_weeks"], 3)
        self.assertEqual(changes["lead_time"][0]["lead_time_weeks"], 3)

        data, changes = rule_engine.apply_rule_data(
            tiny_planner_data(lead_time=2),
            [rule(lead_time_change(value=1, operation="decrease_by"))],
        )
        self.assertEqual(data.lanes[(1, 1)]["lead_time_weeks"], 1)

    def test_price_change_refreshes_the_planner_terminal_valuation(self):
        data = tiny_planner_data(price=5.0)
        data.suppliers[2] = {"name": "Second Supplier", "country": "DE", "order_cost": 0.0}
        data.lanes[(2, 1)] = {
            "price": 4.0,
            "price_by_week": {},
            "lead_time_weeks": 2,
            "min_order_quantity": 1,
        }
        data.lowest_price[1] = 4.0

        changed, _ = rule_engine.apply_rule_data(
            data, [rule(price_change(value=3.5))],
        )
        self.assertEqual(changed.lowest_price[1], 3.5)

        changed, _ = rule_engine.apply_rule_data(
            data, [rule(price_change(value=6.0))],
        )
        self.assertEqual(changed.lowest_price[1], 4.0)

    def test_changes_feed_the_planner_model(self):
        base = tiny_planner_data(lead_time=2)
        baseline_model = planner.build_model(base)
        baseline_weeks = {
            key[3] for key in baseline_model.quantity if key[0:2] == (1, 1)
        }
        self.assertEqual(baseline_weeks, {1})

        changed, _ = rule_engine.apply_rule_data(base, [rule(lead_time_change(value=1))])
        changed_model = planner.build_model(changed)
        changed_weeks = {
            key[3] for key in changed_model.quantity if key[0:2] == (1, 1)
        }
        self.assertEqual(changed_weeks, {1, 2})


class CheckerCompatibilityTests(unittest.TestCase):
    def test_price_change_changes_checker_spend(self):
        orders = [{
            "SupplierId": 1, "ProductId": 1, "WarehouseId": 1,
            "OrderWeek": 1, "Quantity": 100,
        }]
        _, changes = rule_engine.apply_rule_data(
            tiny_planner_data(), [rule(price_change(value=7.0))],
        )
        result = checker.check_plan(
            tiny_checker_data(), orders, data_changes=changes,
        )
        self.assertTrue(result["valid"], result["basic_violations"])
        self.assertEqual(result["cost_parts"]["purchase"], 700)

    def test_week_price_change_uses_order_week(self):
        _, changes = rule_engine.apply_rule_data(
            tiny_planner_data(), [rule(price_change(value=6.0, weeks=[1]))],
        )
        changed_lane = checker.apply_changes(tiny_checker_data(), changes)["lanes"][(1, 1)]
        self.assertEqual(checker.price_in_week(changed_lane, 1), 6.0)
        self.assertEqual(checker.price_in_week(changed_lane, 2), 5.0)

    def test_lead_time_change_is_visible_to_checker_basic_constraints(self):
        orders = [{
            "SupplierId": 1, "ProductId": 1, "WarehouseId": 1,
            "OrderWeek": 2, "Quantity": 100,
        }]
        base_result = checker.check_plan(tiny_checker_data(lead_time=2), orders)
        self.assertFalse(base_result["valid"])
        self.assertTrue(any("arrives after week 3" in item for item in base_result["basic_violations"]))

        _, changes = rule_engine.apply_rule_data(
            tiny_planner_data(lead_time=2), [rule(lead_time_change(value=1))],
        )
        changed_result = checker.check_plan(
            tiny_checker_data(lead_time=2), orders, data_changes=changes,
        )
        self.assertTrue(changed_result["valid"], changed_result["basic_violations"])


class SolveRulesIntegrationTests(unittest.TestCase):
    def test_solve_rules_uses_price_and_lead_time_changes(self):
        real_solve = planner.solve

        def quick_solve(model, deterministic_time=60.0, hint_orders=None):
            return real_solve(model, deterministic_time=2.0, hint_orders=hint_orders)

        price_rule = rule(price_change(supplier_id=2, value=10.0))
        lead_rule = rule(lead_time_change(supplier_id=2, value=3))
        with tempfile.TemporaryDirectory() as folder:
            database = os.path.join(folder, "tiny.sqlite")
            write_tiny_database(database)
            with patch.object(rule_engine.planner, "solve", side_effect=quick_solve):
                baseline, _, _, baseline_status = rule_engine.solve_rules(database, [])
                priced, _, _, price_status = rule_engine.solve_rules(database, [price_rule])
                led, _, _, lead_status = rule_engine.solve_rules(database, [lead_rule])

        for status in (baseline_status, price_status, lead_status):
            self.assertIn(status, {"OPTIMAL", "FEASIBLE"})
        for result in (baseline, priced, led):
            self.assertIsNotNone(result)
            self.assertTrue(result["metrics"]["basic_constraints_valid"])
            self.assertTrue(result["metrics"]["active_rules_obeyed"])

        self.assertEqual({order["SupplierId"] for order in baseline["orders"]}, {2})
        self.assertEqual({order["SupplierId"] for order in priced["orders"]}, {1})
        self.assertEqual({order["SupplierId"] for order in led["orders"]}, {1})

    def test_supplier_data_change_reaches_proposal_review(self):
        data = tiny_planner_data()
        parsed = RuleInterpretation(
            decision="proposal", operation="add", name="New price",
            data_changes=[DataChange.model_validate(price_change())],
        )
        candidate = {
            "orders": [], "status": "OPTIMAL",
            "metrics": {"cost": 0, "lost_sales_units": 0,
                        "basic_constraints_valid": True, "active_rules_obeyed": True},
        }
        state = server.State()
        with patch.object(server.planner, "load_data", return_value=data), \
             patch.object(server, "interpret_request", return_value=(parsed, [], {})), \
             patch.object(server, "solve_rules", return_value=(candidate, data, {}, "OPTIMAL")), \
             patch.object(server, "_save_state_file"):
            response = server.handle_message(state, "Set the supplier price to 7.5 euros", [])
        self.assertEqual(response["type"], "proposal")
        change = response["rule"]["review"]["data_changes"][0]
        self.assertEqual(change["supplier_name"], "Test Supplier")
        self.assertEqual(change["product_name"], "Test Product")

    def test_invalid_supplier_change_returns_data_gap(self):
        data = tiny_planner_data()
        parsed = RuleInterpretation(
            decision="proposal", operation="add",
            data_changes=[DataChange.model_validate(price_change(supplier_id=99))],
        )
        with patch.object(server.planner, "load_data", return_value=data), \
             patch.object(server, "interpret_request", return_value=(parsed, [], {})), \
             patch.object(server, "solve_rules", side_effect=rule_engine.RuleValidationError("Unknown supplier")):
            response = server.handle_message(server.State(), "Update supplier price", [])
        self.assertEqual(response["type"], "data_gap")
        self.assertIn("supplier", response["text"])


if __name__ == "__main__":
    unittest.main()

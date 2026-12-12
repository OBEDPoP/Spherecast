import sys
import unittest
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "service_skeleton")]

import operations
from test_rule_engine_data_changes import tiny_planner_data, tiny_checker_data


class OperationsTests(unittest.TestCase):
    def test_feed_checks_ids_and_threshold_without_changing_stock(self):
        data = tiny_planner_data()
        rows = operations.inventory_rows({"csv": "product_id,warehouse_id,on_hand,reorder_at\n1,1,30,40\n"}, data)
        feed = {"id": "snapshot", "received_at": "2027-01-01", "rows": rows,
                "previous": [{**rows[0], "on_hand": 55}]}
        plan = {"orders": [{"SupplierId": 1, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 1, "Quantity": 100}]}
        rules = [
            {"id": "a", "constraints": [{"scope": {"product_ids": [1]}}]},
            {"id": "b", "constraints": [{"scope": {"product_ids": [2]}}]},
        ]
        report = operations.inventory_report(feed, data, plan, rules)
        self.assertEqual(report["signals"][0]["previous_on_hand"], 55)
        self.assertEqual(report["drafts"][0]["planned_orders"], plan["orders"])
        self.assertEqual([rule["id"] for rule in report["drafts"][0]["approved_rules"]], ["a"])
        self.assertNotEqual(data.stock[1, 1], 30)
        with self.assertRaisesRegex(ValueError, "more than once"):
            operations.inventory_rows({"rows": rows * 2}, data)

    def test_month_estimate_uses_week_price_and_fixed_fee_once(self):
        data = tiny_checker_data(lead_time=1)
        data["lanes"][(1, 1)]["price_by_week"][1] = 7
        data["suppliers"][1]["order_cost"] = 10
        orders = [{"SupplierId": 1, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 1, "Quantity": 100}]
        results = operations.next_month_cost(data, orders, date(2026, 12, 12))
        self.assertEqual(results["month"], "January 2027")
        self.assertEqual(results["purchase"], 700)
        self.assertEqual(results["order_fees"], 10)
        self.assertEqual(results["shortage"], 20000)
        self.assertIsNone(operations.next_month_cost(data, orders, date(2027, 1, 1))["total"])

    def test_connector_requires_a_configured_matching_secret(self):
        self.assertFalse(operations.connector_authorized("", "Bearer "))
        self.assertFalse(operations.connector_authorized("secret", "Bearer mismatched"))
        self.assertTrue(operations.connector_authorized("secret", "Bearer secret"))

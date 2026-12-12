import sys
import sqlite3
import tempfile
import threading
import unittest
import json
from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "service_skeleton"), str(ROOT / "planner"), str(ROOT / "tests")]

import insights
import planner
import server
from test_rule_engine_data_changes import tiny_planner_data, write_tiny_database


def offer():
    return {
        "SupplierId": 1, "ProductId": 1, "Price": 5.0, "LeadTimeWeeks": 1,
        "MinOrderQuantity": 30, "SupplierName": "Test Supplier",
    }


class InsightsTests(unittest.TestCase):
    def test_cancel_planned_order_offers_checked_proposal_before_applying(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cancel.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer';
                    UPDATE Product SET Name='Banana Chips 120 g';
                    UPDATE Stock SET Quantity=200;
                """)
            state = server.State()
            state.plan = {"orders": [{
                "SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 2, "Quantity": 100,
            }], "metrics": {"cost": 400, "lost_sales_units": 0}}
            with patch.object(server, "STATE", state), patch.object(server, "DB_PATH", path), patch.object(server, "_save_state_file"):
                proposed = server.handle_insight_chat(state, "Cancel the order for banana in week 2")
                self.assertEqual(proposed["type"], "proposal", proposed["text"])
                self.assertTrue(proposed["proposal_id"])
                self.assertEqual(state.plan["orders"][0]["OrderWeek"], 2)
                self.assertEqual(state.rules, [])
                result = server.handle_approve(state)
            self.assertEqual(result["orders"][0]["OrderWeek"], 1)
            self.assertEqual(len(state.rules), 1)

    def test_stock_lookup_is_not_blocked_by_an_in_progress_planning_request(self):
        data = tiny_planner_data()
        data.products[1]["name"] = "Banana Chips 120 g"
        data.stock[1, 1] = 52
        state = server.State()
        with patch.object(server, "STATE", state), patch.object(server.planner, "load_data", return_value=data):
            http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
            worker = threading.Thread(target=http.serve_forever, daemon=True)
            worker.start()
            try:
                with state._lock:
                    req = Request(f"http://127.0.0.1:{http.server_port}/insights/chat",
                                  data=json.dumps({"text": "What is the current stock of banana chips?"}).encode(),
                                  headers={"Content-Type": "application/json"})
                    with urlopen(req, timeout=3) as response:
                        self.assertIn("52 units", json.load(response)["text"])
            finally:
                http.shutdown()
                http.server_close()
                worker.join()

    def test_three_week_banana_cadence_is_previewed_without_forcing_every_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cadence.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer';
                    UPDATE Settings SET PlanningWeeks=5;
                    UPDATE Product SET Name='Banana Chips 120 g';
                    UPDATE Stock SET Quantity=200;
                    INSERT INTO Forecast VALUES (1, 1, 4, 100), (1, 1, 5, 100);
                """)
            state = server.State()
            state.plan = {"orders": [{
                "SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 2, "Quantity": 300
            }], "metrics": {"cost": 1200, "lost_sales_units": 0}}
            with patch.object(server, "STATE", state), patch.object(server, "DB_PATH", path):
                first = server.handle_insight_chat(state, "can we buy banana every 3 weeks")
                self.assertIn("Banana Chips 120 g (#1)", first["text"])
                self.assertIn("3-week", first["text"])
                self.assertEqual(first["choices"][0]["text"], "Preview")
                self.assertEqual(server.handle_insight_chat(state, "Preview")["choices"][0]["text"], "Test Warehouse")
                starts = server.handle_insight_chat(state, "Test Warehouse")
                self.assertEqual([item["text"] for item in starts["choices"]], ["Week 1", "Week 2", "Week 3"])
                preview = server.handle_insight_chat(state, "Week 1")
            self.assertEqual(preview["type"], "scenario", preview["text"])
            self.assertIn("Orders are allowed in weeks 1, 4", preview["text"])
            self.assertEqual(preview["rule"]["constraints"][0]["scope"]["weeks"], [2, 3, 5])
            self.assertTrue(all(order["order_week"] in {1, 4} for order in preview["scheduled_orders"]))
            self.assertEqual(state.plan["orders"][0]["OrderWeek"], 2)
            self.assertEqual(preview["impact"]["lost_sales_delta"], 0)

    def test_guided_move_retains_scope_offers_choices_and_previews_exact_order(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "guided.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer';
                    UPDATE Stock SET Quantity=200;
                """)
            state = server.State()
            state.insight_scope = (1, 1)
            order = {"SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 2, "Quantity": 100}
            state.plan = {"orders": [order], "metrics": {"cost": 400, "lost_sales_units": 0}}
            with patch.object(server, "STATE", state), patch.object(server, "DB_PATH", path):
                mode = server.handle_insight_chat(state, "Could I move the purchase to 1st week?")
                self.assertEqual(mode["choices"][0]["label"], "Preview the plan")
                supplier = server.handle_insight_chat(state, "Preview")
                self.assertIn("Cheap Supplier", [item["label"] for item in supplier["choices"]])
                quantity = server.handle_insight_chat(state, "Cheap Supplier")
                self.assertIn("Enter quantity", [item["label"] for item in quantity["choices"]])
                result = server.handle_insight_chat(state, "Let Agnes select quantity")
            self.assertEqual(result["type"], "scenario", result["text"])
            self.assertEqual(result["scheduled_orders"], [{
                "supplier": "Cheap Supplier", "warehouse": "Test Warehouse",
                "order_week": 1, "delivery_week": 2, "quantity": 100,
            }])
            self.assertEqual(state.plan["orders"], [order])

    def test_partial_name_resolves_uniquely_or_returns_product_id_choices(self):
        data = tiny_planner_data()
        data.products[1]["name"] = "Banana Chips 120 g"
        self.assertEqual([pid for pid, _ in server._match_products("What is the current stock of banana?", data)], [1])
        data.products[2] = {**data.products[1], "name": "Banana Flour"}
        with patch.object(server.planner, "load_data", return_value=data):
            response = server.handle_insight_chat(server.State(), "What is the current stock of banana?")
        self.assertEqual([item["text"] for item in response["choices"]], ["#1", "#2"])

    def test_combined_skip_and_buy_asks_whether_to_preview_or_propose(self):
        data = tiny_planner_data()
        data.weeks = list(range(1, 14))
        data.products[1]["name"] = "Coconut Milk 400 ml"
        state = server.State()
        with patch.object(server.planner, "load_data", return_value=data):
            result = server.handle_insight_chat(state, "Do not order Coconut Milk in week 4, but place an order in week 6")
        self.assertEqual(state.replenishment_dialogue["skip"], 4)
        self.assertEqual(state.replenishment_dialogue["target"], 6)
        self.assertEqual([choice["label"] for choice in result["choices"]], ["Preview the plan", "Propose a rule", "Something else"])

    def test_skipping_order_week_replans_without_changing_approved_orders(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer';
                    UPDATE Stock SET Quantity=200;
                """)
            state = server.State()
            order = {"SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 2, "Quantity": 100}
            state.plan = {"orders": [order], "metrics": {"cost": 400, "lost_sales_units": 0}}
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state):
                result = server.preview_replenishment({"product_id": 1, "warehouse_id": 1, "skip_week": 2, "days": ""})
            self.assertEqual(result["type"], "scenario", result["text"])
            self.assertEqual(state.plan["orders"], [order])
            self.assertEqual(result["rule"]["constraints"][0]["scope"]["weeks"], [2])
            self.assertEqual([item["OrderWeek"] for item in result["replenishment"]["orders"]], [1])
            self.assertEqual(result["replenishment"]["candidate"]["lost_units"], 0)

    def test_adjacent_options_prioritize_availability_then_receiving_load(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer';
                    UPDATE Settings SET PlanningWeeks=5;
                    INSERT INTO Forecast VALUES (1, 1, 4, 100), (1, 1, 5, 100);
                    INSERT INTO Purchase_Order (OrderNumber, SupplierId, ProductId, WarehouseId, DeliveryDate, Quantity, Status)
                    VALUES ('open-1', 2, 1, 1, '2027-01-11', 100, 'open');
                    UPDATE Stock SET Quantity=300;
                """)
            state = server.State()
            state.plan = {"orders": [{"SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 2, "Quantity": 100}],
                          "metrics": {"cost": 400, "lost_sales_units": 0}}
            payload = {"product_id": 1, "warehouse_id": 1, "skip_week": 2}
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state):
                result = server.preview_replenishment(payload)
                advice = result["schedule_advice"]
                self.assertEqual(advice["recommended_week"], 3)
                self.assertEqual([option["peak_receipt_units"] for option in advice["options"]], [200, 100])
                self.assertEqual([item["OrderWeek"] for item in result["replenishment"]["orders"]], [3])
                preferred = server.preview_replenishment({**payload, "preferred_week": 1})
                self.assertEqual(preferred["schedule_advice"]["selected_week"], 1)
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("UPDATE Stock SET Quantity=100")
                urgent = server.preview_replenishment(payload)["schedule_advice"]
                self.assertEqual(urgent["recommended_week"], 1)
                self.assertIn("unmet demand in week 3", urgent["options"][1]["reason"])
                self.assertEqual(server.preview_replenishment({**payload, "preferred_week": 3})["type"], "question")

    def test_nightly_schedule_uses_the_next_local_two_am(self):
        morning = server.datetime(2027, 1, 4, 1, 59)
        self.assertEqual(server.next_stock_review(morning), server.datetime(2027, 1, 4, 2))
        self.assertEqual(server.next_stock_review(morning.replace(hour=2)), server.datetime(2027, 1, 5, 2))

    def test_nightly_review_requires_no_increase_in_forecast_shortages(self):
        before = {"avg_stock": 50, "lost_units": 2}
        self.assertEqual(server._storage_saving(before, {"avg_stock": 30.5, "lost_units": 2}), 19)
        self.assertEqual(server._storage_saving(before, {"avg_stock": 20, "lost_units": 3}), 0)
        self.assertEqual(server._storage_saving(before, {"avg_stock": None, "lost_units": 0}), 0)

    def test_arrival_trim_preserves_minimum_order_and_weekly_sales(self):
        projection = {"end": [0, 110, 10], "lost": [20, 0, 0], "lost_units": 20}
        result = insights.trim_arrival_estimate([(2, 200, 195, 0)], projection, [20, 90, 100])
        self.assertEqual(result["arrival_caps"], {2: 195})
        self.assertEqual(result["quantities"], {0: 195})
        self.assertEqual(result["lost_units"], 20)
        self.assertEqual(result["avg_stock"], (105 + 5) / 3)
        self.assertEqual(projection["end"], [0, 110, 10])
        with_floor = insights.trim_arrival_estimate([(2, 200, 195, 0)], projection, [20, 90, 100], {3: 8})
        self.assertEqual(with_floor["quantities"], {0: 198})
        self.assertIsNone(insights.trim_arrival_estimate([(2, 200, 195, 0)], projection, [20, 90, 100], {3: 10}))

    def test_nightly_review_and_apply_recheck_real_plans(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as connection:
                connection.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name = 'Retailer';
                """)
            state = server.State()
            state.plan = {
                "orders": [{"SupplierId": 2, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 1, "Quantity": 800}],
                "metrics": {"lost_sales_units": 100, "cost": 1000},
            }
            original_plan = state.plan
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state), \
                 patch.object(server, "_save_state_file"):
                review = server.run_stock_review()
                self.assertGreater(review["opportunities"]["1:1"]["storage_units"], 0)
                self.assertIs(state.plan, original_plan)
                self.assertIsNone(state.pending_proposal)
                self.assertEqual(server.propose_improvement(1, 1, review_id="stale")["type"], "decline")
                response = server.handle_insight_chat(state, "Check this storage opportunity", opportunity={
                    "product_id": 1, "warehouse_id": 1, "review_id": review["id"],
                })
                self.assertEqual(response["type"], "proposal", response["text"])
                self.assertEqual(response["rule"]["constraints"][0]["kind"], "start_stock_max_on_arrival")
                self.assertIs(state.plan, original_plan)
                server.handle_approve(state)
                self.assertIsNone(state.nightly_review)
                self.assertTrue(state.plan["metrics"]["basic_constraints_valid"])

    def test_buffered_restock_counts_open_deliveries_and_does_not_backdate_orders(self):
        start = planner.date(2027, 1, 4)
        estimate = insights.buffered_restock(start, [70, 70, 70], 100, {2: 30}, 7)
        self.assertEqual(estimate, {
            "buffer_days": 2, "shortage_date": "2027-01-17",
            "order_by": "2027-01-08", "too_late": False,
        })
        urgent = insights.buffered_restock(start, [70, 70], 40, {}, 7)
        self.assertTrue(urgent["too_late"])
        self.assertIsNone(urgent["order_by"])
        self.assertIsNone(insights.buffered_restock(start, [70], 70, {}, 7)["shortage_date"])

    def test_restock_conversation_remembers_scope_and_uses_supplied_shelf_capacity(self):
        data = tiny_planner_data()
        data.products[1]["name"] = "Olive Oil 500 ml"
        data.warehouses[2] = {"name": "Other Warehouse", "capacity": 1000}
        data.stock[1, 1] = 160
        row = insights.analyze_product(data, 1, 1, [offer()], [])
        row["simulation"]["baseline"]["avg_stock"] = 120
        row["simulation"]["improved"]["avg_stock"] = 90
        state = server.State()
        with patch.object(server.planner, "load_data", return_value=data), \
             patch.object(server, "insights_product", return_value={"products": [row]}):
            first = server.handle_insight_chat(state, "When should I buy Olive Oil?")
            self.assertEqual(first["type"], "question")
            response = server.handle_insight_chat(state, "Test Warehouse")
            self.assertIn("Test Supplier", response["text"])
            self.assertIn("2 extra days", response["text"])
            self.assertIn("365 days", response["text"])
            self.assertTrue(response["needs_shelf_spot_size"])
            converted = server.handle_insight_chat(state, "10")
            self.assertIn("3.0 shelf-spot equivalents freed", converted["text"])
            self.assertFalse(converted["needs_shelf_spot_size"])

    def test_all_product_warehouse_pairs_and_missing_values(self):
        data = tiny_planner_data()
        data.warehouses[2] = {"name": "Other", "capacity": 1000, "capacity_by_week": {}}
        rows = insights.analyze_all(data, [offer()], [])
        self.assertEqual(len(rows), 2)
        unknown = next(row for row in rows if row["warehouse"]["id"] == 2)
        self.assertIsNone(unknown["parameters"]["stock_now"])
        self.assertIsNone(unknown["parameters"]["daily_use"])
        self.assertIsNone(unknown["parameters"]["lost_sales_units"])
        self.assertFalse(next(x for x in unknown["missing"] if x["field"] == "forecast")["submittable"])
        self.assertIn("at the planning start", next(x for x in unknown["missing"] if x["field"] == "stock")["question"])

    def test_missing_one_forecast_week_is_not_treated_as_zero(self):
        data = tiny_planner_data()
        del data.demand[1, 1, 2]
        row = insights.analyze_product(data, 1, 1, [offer()], [])
        self.assertIsNone(row["parameters"]["total_demand"])
        self.assertIn("week 2", row["missing"][0]["question"])
        self.assertIsNone(row["simulation"])

    def test_incomplete_shelf_life_keeps_current_projection(self):
        data = tiny_planner_data()
        data.products[1]["shelf_life_days"] = 0
        data.open_arrivals[1, 1, 2] = 75
        row = insights.analyze_product(data, 1, 1, [offer()], [])
        self.assertEqual(row["parameters"]["next_scheduled_restock_units"], 75)
        self.assertEqual(row["parameters"]["next_scheduled_restock_week"], 2)
        self.assertEqual(row["simulation"]["series"][1]["current_ending"], 0)
        self.assertIsNone(row["simulation"]["series"][1]["improved_ending"])
        self.assertIsNone(row["simulation"]["improved"])

    def test_missing_supplier_does_not_invent_a_surplus_value(self):
        row = insights.analyze_product(tiny_planner_data(), 1, 1, [], [])
        self.assertIsNone(row["parameters"]["stagnant_value"])
        self.assertIsNone(row["parameters"]["value_at_risk"])
        self.assertGreater(row["parameters"]["lost_sales_value"], 0)

    def test_active_supplier_data_changes_flow_into_offers(self):
        data = tiny_planner_data()
        state = server.State()
        state.rules = [{"id": "R1", "constraints": [], "data_changes": [{
            "kind": "supplier_lead_time", "supplier_id": 1, "product_id": 1,
            "value": 1, "unit": "weeks", "operation": "set",
        }]}]
        with patch.object(server, "STATE", state), \
             patch.object(server.planner, "load_data", return_value=data), \
             patch.object(server.insights, "load_offers", return_value=[offer()]), \
             patch.object(server.insights, "load_order_history", return_value=[]):
            effective, offers, _ = server._insights_inputs()
        self.assertEqual(effective.lanes[1, 1]["lead_time_weeks"], 1)
        self.assertEqual(offers[0]["LeadTimeWeeks"], 1)

    def test_simulation_does_not_treat_minimum_as_order_multiple(self):
        result = insights._simulate([10, 35], 0, {}, 1, 30, 0, mode="rop", reorder_point=10, target_units=35)
        self.assertEqual(result["orders"][0]["units"], 35)
        self.assertEqual(result["series"][1]["opening"], 0)
        self.assertEqual(result["order_count"], 2)
        self.assertEqual(result["orders"][-1]["arrival_week"], 3)

    def test_proposal_evidence_discloses_assumed_cycle_and_real_review(self):
        data = tiny_planner_data()
        row = insights.analyze_product(data, 1, 1, [offer()], [])
        self.assertIsNone(row["parameters"]["inferred_cycle_days"])
        self.assertIn("assumed", row["methodology"]["baseline_cycle_source"])
        rule = insights.build_improvement_rule(row)
        self.assertEqual(rule["status"], "pending_approval")
        self.assertIn("assumes a 28-day", " ".join(rule["source"]["assumptions"]))
        self.assertIn("two-day delivery reserve", rule["review"]["matched_data"][0]["source_explanation"])
        self.assertEqual(row["parameters"]["suggested_order_qty"], row["simulation"]["improved"]["orders"][0]["units"])

    def test_improvement_is_pending_and_candidate_chart_uses_candidate_orders(self):
        data = tiny_planner_data()
        state = server.State()
        state.plan = {"orders": [], "metrics": {}}
        candidate = {
            "orders": [{"SupplierId": 1, "ProductId": 1, "WarehouseId": 1, "OrderWeek": 1, "Quantity": 200}],
            "metrics": {"basic_constraints_valid": True, "active_rules_obeyed": True},
            "status": "FEASIBLE",
        }
        with patch.object(server, "STATE", state), \
             patch.object(server, "_insights_inputs", return_value=(data, [offer()], [])), \
             patch.object(server, "validate_rule"), \
             patch.object(server, "solve_rules", return_value=(candidate, None, None, "FEASIBLE")), \
             patch.object(server, "_save_state_file"):
            result = server.propose_improvement(1, 1)
        self.assertEqual(result["type"], "proposal")
        self.assertEqual(state.rules, [])
        self.assertEqual(state.plan["orders"], [])
        self.assertEqual(result["candidate_analysis"]["parameters"]["current_plan_units"], 200)
        self.assertEqual(result["candidate_analysis"]["simulation"]["series"][2]["current_ending"], 100)
        self.assertEqual(state.pending_proposal["rule"]["status"], "pending_approval")

    def test_forecast_and_offer_fields_require_explicit_identifiers(self):
        for field in ("forecast", "offers"):
            with self.assertRaisesRegex(ValueError, "warehouse"):
                server.submit_insight_data({"field": field, "product_id": 1, "value": 10})

    def test_real_solver_proposal_needs_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as connection:
                connection.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                connection.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                connection.execute("UPDATE Retailer SET Name = 'Retailer'")
                connection.commit()
            state = server.State()
            state.plan = {"orders": [], "metrics": {}}
            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE", state), \
                 patch.object(server, "_save_state_file"):
                response = server.propose_improvement(1, 1)
                self.assertEqual(response["type"], "proposal", response)
                self.assertEqual(state.rules, [])
                self.assertEqual(state.plan["orders"], [])
                server.handle_approve(state)
                self.assertEqual(state.rules[0]["status"], "active")
                self.assertTrue(state.plan["metrics"]["active_rules_obeyed"])

    def test_missing_fields_progress_in_drafts_then_commit_and_propose(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            state_file = Path(directory) / "state.json"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as connection:
                connection.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name = 'Retailer One' WHERE Id = 1;
                    INSERT INTO Retailer (Id, WarehouseId, Name) VALUES (2, 1, 'Retailer Two');
                    INSERT INTO Forecast VALUES (2, 1, 1, 50);
                    INSERT INTO Forecast VALUES (2, 1, 3, 50);
                    DELETE FROM Forecast WHERE RetailerId = 1 AND Week = 2;
                    DELETE FROM Supplier_Product;
                    UPDATE Product SET ShelfLifeDays = 0;
                """)
                connection.commit()
            state = server.State()
            state.plan = {"orders": [], "metrics": {}}
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE_FILE", state_file), \
                 patch.object(server, "STATE", state):
                self.assertEqual(server.insights_product(1, 1)["next_question"]["field"], "shelf_life_days")
                response = server.submit_insight_data({
                    "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 365,
                })
                self.assertEqual(response["status"], "pending_verification")
                self.assertEqual(response["next_question"]["field"], "offers")
                self.assertEqual(response["next_question"]["required_fields"], [
                    "warehouse_id", "supplier_id", "price", "lead_time_weeks", "min_order_quantity",
                ])
                response = server.submit_insight_data({
                    "field": "offers", "product_id": 1, "warehouse_id": 1, "supplier_id": 1,
                    "price": 5.25, "lead_time_weeks": 1, "min_order_quantity": 1,
                })
                question = response["next_question"]
                self.assertEqual((question["field"], question["retailer_id"], question["week"]), ("forecast", 1, 2))
                self.assertTrue(question["submittable"])
                self.assertIsNone(response["analysis"]["parameters"]["daily_use"])
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 0)
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM Supplier_Product").fetchone()[0], 0)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    server.submit_insight_data({
                        "field": "forecast", "product_id": 1, "warehouse_id": 1,
                        "retailer_id": 1, "week": 1, "value": 999,
                    })
                response = server.submit_insight_data({
                    "field": "forecast", "product_id": 1, "warehouse_id": 1,
                    "retailer_id": 1, "week": 2, "value": 100,
                })
                self.assertEqual(response["status"], "pending_verification")
                self.assertEqual(response["next_question"]["retailer_id"], 2)
                self.assertIsNone(response["analysis"]["parameters"]["total_demand"])
                self.assertEqual(len(json.loads(state_file.read_text())["drafts"]), 3)
                restored = server.State()
                with patch.object(server, "STATE", restored):
                    restored.boot()
                    self.assertEqual(len(restored.insights_drafts), 3)
                    self.assertEqual(restored.plan["status"], "unavailable")
                    self.assertEqual(restored.plan["orders"], [])
                    self.assertEqual(server.insights_product(1, 1)["next_question"]["retailer_id"], 2)
                last = {
                    "field": "forecast", "product_id": 1, "warehouse_id": 1,
                    "retailer_id": 2, "week": 2, "value": 0,
                }
                with patch.object(server, "calculate_plan", return_value=None):
                    with self.assertRaisesRegex(ValueError, "nothing changed"):
                        server.submit_insight_data(last)
                self.assertEqual(len(state.insights_drafts), 3)
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM Supplier_Product").fetchone()[0], 0)
                response = server.submit_insight_data({
                    "field": "forecast", "product_id": 1, "warehouse_id": 1,
                    "retailer_id": 2, "week": 2, "value": 0,
                })
                self.assertEqual(response["status"], "ok")
                self.assertIsNone(response["next_question"])
                self.assertEqual(state.insights_drafts, [])
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT Price FROM Supplier_Product").fetchone()[0], 5.25)
                    self.assertEqual(db.execute("SELECT Quantity FROM Forecast WHERE RetailerId=2 AND Week=2").fetchone()[0], 0)
                self.assertEqual(server.propose_improvement(1, 1)["type"], "proposal")
                rebooted = server.State()
                with patch.object(server, "STATE", rebooted):
                    rebooted.boot()
                    self.assertEqual(len(rebooted.insights_overrides), 4)
                    self.assertEqual(rebooted.insights_drafts, [])
                    self.assertIsNotNone(rebooted.plan)

    def test_forecast_and_offer_validation_does_not_change_source(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                db.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                db.commit()
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", server.State()):
                base = {"field": "forecast", "product_id": 1, "warehouse_id": 1, "retailer_id": 2, "week": 1, "value": 3}
                with self.assertRaisesRegex(ValueError, "retailer"):
                    server.submit_insight_data(base)
                with self.assertRaisesRegex(ValueError, "horizon"):
                    server.submit_insight_data({**base, "retailer_id": 1, "week": 4})
                offer_payload = {"field": "offers", "product_id": 1, "warehouse_id": 1, "supplier_id": 1,
                                 "price": float("nan"), "lead_time_weeks": 1, "min_order_quantity": 1}
                with self.assertRaisesRegex(ValueError, "Price"):
                    server.submit_insight_data(offer_payload)
                with self.assertRaisesRegex(ValueError, "already exists"):
                    server.submit_insight_data({**offer_payload, "price": 99})
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM Forecast").fetchone()[0], 3)
                self.assertEqual(db.execute("SELECT Price FROM Supplier_Product WHERE SupplierId=1").fetchone()[0], 5.0)

    def test_incomplete_retailer_forecasts_still_generate_a_basic_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("INSERT INTO Retailer VALUES (2, 1)")
                db.commit()
            state = server.State()
            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "_read_state_file", return_value={"rules": []}):
                state.boot()
            self.assertIsInstance(state.plan["orders"], list)
            self.assertNotEqual(state.plan.get("status"), "unavailable")
            self.assertIn("incomplete", state.plan["explanation"])

    def test_health_reset_and_plan_with_missing_aggregate_week(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            original = Path(directory) / "original.sqlite"
            write_tiny_database(str(original))
            with closing(sqlite3.connect(original)) as db:
                db.execute("DELETE FROM Forecast WHERE Week = 2")
                db.commit()
            state = server.State()
            with patch.object(server, "DB_PATH", path), patch.object(server, "ORIGINAL_DB_PATH", original), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), patch.object(server, "LANGFUSE", None):
                state.boot()
                httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    base = f"http://127.0.0.1:{httpd.server_port}"
                    with urlopen(base + "/health") as response:
                        self.assertEqual(json.load(response)["status"], "ok")
                    for reset in (False, True):
                        if reset:
                            request = Request(base + "/reset", data=b"{}", method="POST")
                            with urlopen(request) as response:
                                self.assertEqual(json.load(response)["status"], "ok")
                        with urlopen(base + "/plan") as response:
                            plan = json.load(response)
                        self.assertEqual(plan["orders"], [])
                        self.assertEqual(plan["status"], "unavailable")
                        self.assertIn("week 2", plan["explanation"])
                    with closing(sqlite3.connect(path)) as db:
                        self.assertEqual(db.execute("SELECT COUNT(*) FROM Forecast WHERE Week=2").fetchone()[0], 0)
                finally:
                    httpd.shutdown()
                    httpd.server_close()
                    thread.join()

    def test_health_reset_and_basic_plan_with_unrelated_retailer_gap(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            original = Path(directory) / "original.sqlite"
            write_tiny_database(str(original))
            with closing(sqlite3.connect(original)) as db:
                db.execute("INSERT INTO Retailer VALUES (2, 1)")
                db.commit()
            state = server.State()
            with patch.object(server, "DB_PATH", path), patch.object(server, "ORIGINAL_DB_PATH", original), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), patch.object(server, "LANGFUSE", None):
                state.boot()
                httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    base = f"http://127.0.0.1:{httpd.server_port}"
                    with urlopen(base + "/health") as response:
                        self.assertEqual(json.load(response)["status"], "ok")
                    with urlopen(base + "/plan") as response:
                        basic = json.load(response)
                    self.assertTrue(basic["orders"])
                    self.assertNotEqual(basic.get("status"), "unavailable")
                    self.assertIn("incomplete", basic["explanation"])
                    with urlopen(Request(base + "/reset", data=b"{}", method="POST")) as response:
                        self.assertEqual(json.load(response)["status"], "ok")
                    with urlopen(base + "/plan") as response:
                        self.assertEqual(json.load(response), basic)
                    with closing(sqlite3.connect(path)) as db:
                        self.assertEqual(db.execute("SELECT COUNT(*) FROM Forecast WHERE RetailerId=2").fetchone()[0], 0)
                finally:
                    httpd.shutdown()
                    httpd.server_close()
                    thread.join()

    def test_unrelated_draft_does_not_hide_plan_or_block_improvement(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer One';
                    INSERT INTO Retailer VALUES (2, 1, 'Retailer Two');
                    INSERT INTO Product VALUES (2, 'Other Product', 'Test', 365, 0, 1000);
                    INSERT INTO Stock VALUES (2, 1, 0);
                    INSERT INTO Supplier_Product VALUES (1, 2, 5.0, 1, 1);
                    INSERT INTO Forecast VALUES (1, 2, 1, 100);
                    INSERT INTO Forecast VALUES (1, 2, 2, 100);
                    INSERT INTO Forecast VALUES (1, 2, 3, 100);
                    INSERT INTO Forecast VALUES (2, 1, 1, 50);
                    INSERT INTO Forecast VALUES (2, 1, 2, 50);
                    INSERT INTO Forecast VALUES (2, 1, 3, 50);
                    INSERT INTO Forecast VALUES (2, 2, 1, 50);
                """)
                db.commit()
            state = server.State()
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"):
                state.plan = server.calculate_plan([])
                self.assertIsInstance(state.plan["orders"], list)
                original_plan = json.loads(json.dumps(state.plan))
                response = server.submit_insight_data({
                    "field": "forecast", "product_id": 2, "warehouse_id": 1,
                    "retailer_id": 2, "week": 2, "value": 40,
                })
                self.assertEqual(response["status"], "pending_verification")
                self.assertEqual(state.plan, original_plan)
                self.assertEqual(server.insights_overview()["plan_status"], "approved")
                product = server.insights_product(1, 1)["products"][0]
                self.assertNotIn("data_status", product["methodology"])
                self.assertTrue(product["methodology"]["current_plan_available"])
                draft_product = server.insights_product(2, 1)["products"][0]
                self.assertTrue(draft_product["methodology"]["draft_pending"])
                self.assertFalse(draft_product["methodology"]["current_plan_available"])
                self.assertEqual(
                    product["parameters"]["current_plan_units"],
                    sum(order["Quantity"] for order in original_plan["orders"] if order["ProductId"] == 1),
                )
                result = server.propose_improvement(1, 1)
                self.assertEqual(result["type"], "proposal", result)
                self.assertEqual(state.plan, original_plan)
                with closing(sqlite3.connect(path)) as db:
                    self.assertIsNone(db.execute(
                        "SELECT Quantity FROM Forecast WHERE ProductId=2 AND RetailerId=2 AND Week=2"
                    ).fetchone())

    def test_missing_stock_across_products_is_verified_together(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.executescript("""
                    ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT;
                    ALTER TABLE Retailer ADD COLUMN Name TEXT;
                    UPDATE Retailer SET Name='Retailer One';
                    INSERT INTO Product VALUES (2, 'Other Product', 'Test', 365, 0, 1000);
                    INSERT INTO Supplier_Product VALUES (1, 2, 5.0, 1, 1);
                    INSERT INTO Forecast SELECT RetailerId, 2, Week, Quantity FROM Forecast;
                    CREATE UNIQUE INDEX stock_key ON Stock (ProductId, WarehouseId);
                    DELETE FROM Stock;
                """)
            state = server.State()
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"):
                payload = {"field": "stock", "warehouse_id": 1, "value": 10}
                first = server.submit_insight_data({**payload, "product_id": 1})
                self.assertEqual(first["status"], "pending_verification")
                second = server.submit_insight_data({**payload, "product_id": 2})
                self.assertEqual(second["status"], "ok")
                self.assertEqual(state.insights_drafts, [])
                self.assertTrue(state.plan["metrics"]["basic_constraints_valid"])
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM Stock").fetchone()[0], 2)

    def test_corrupt_saved_state_does_not_reset_database(self):
        with tempfile.TemporaryDirectory() as directory:
            state_file = Path(directory) / "state.json"
            state_file.write_text("{invalid", encoding="utf-8")
            with patch.object(server, "STATE_FILE", state_file), patch.object(server.State, "reset") as reset:
                with self.assertRaisesRegex(RuntimeError, "database was left unchanged"):
                    server.State().boot()
            reset.assert_not_called()

    def test_failed_state_write_leaves_source_and_plan_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tiny.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                db.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                db.commit()
            state = server.State()
            state.plan = {"orders": []}
            with patch.object(server, "DB_PATH", path), patch.object(server, "STATE", state), \
                 patch.object(server, "calculate_plan", return_value={"orders": [{"Quantity": 5}]}), \
                 patch.object(server, "_save_state_file", side_effect=OSError("disk full")):
                with self.assertRaisesRegex(OSError, "disk full"):
                    server.submit_insight_data({
                        "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                    })
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)
            self.assertEqual(state.plan, {"orders": []})
            self.assertEqual(state.insights_overrides, [])

    def test_supplied_dataset_rows_can_be_analyzed_without_planning(self):
        path = ROOT / "data" / "db.sqlite"
        data = planner.load_data(str(path))
        rows = insights.analyze_all(data, insights.load_offers(str(path)), insights.load_order_history(str(path)))
        self.assertEqual(len(rows), len(data.products) * len(data.warehouses))
        complete = next(row for row in rows if not row["missing"])
        self.assertTrue(insights.build_improvement_rule(complete)["constraints"])


if __name__ == "__main__":
    unittest.main()

import sys
import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "service_skeleton"))
import server


class MessageRoutingTests(unittest.TestCase):
    def test_stock_rules_always_go_to_rule_interpreter(self):
        state = server.State()
        expected = {"type": "proposal", "text": "Rule proposal"}
        with patch.object(server, "_message_result", return_value=expected) as interpret, \
             patch.object(server, "_insight_chat_response") as insights:
            for text in (
                "Keep 30 days of safety stock for all drinks.",
                "Improve the stock of Jasmine Rice by keeping 20 days.",
                "Order every second week except for products with less than 10 days of stock.",
            ):
                self.assertEqual(server.handle_message(state, text, []), expected)
                interpret.assert_called_with(state, text, [])
            insights.assert_not_called()

    def test_insights_are_available_on_separate_route(self):
        state = server.State()
        answer = {"type": "answer", "text": "Stock information"}
        with patch.object(server, "_insight_chat_response", return_value=answer):
            self.assertEqual(server.handle_insight_chat(state, "Show stock"), answer)
        self.assertEqual([entry["role"] for entry in state.history], ["user", "assistant"])

    def test_insight_chat_explains_supported_requests(self):
        with patch.object(server, "_insight_chat_response", return_value=None):
            self.assertEqual(server.handle_insight_chat(server.State(), "Hello")["type"], "question")

    def test_reset_after_restart_recalculates_original_baseline(self):
        state = server.State()
        saved = {"rules": [], "overrides": [{"field": "stock"}]}
        restored_plan = {"orders": [{"Quantity": 1}]}
        original_plan = {"orders": [{"Quantity": 2}]}
        with patch.object(server, "_read_state_file", return_value=saved), \
             patch.object(server, "_apply_override_to_db"), \
             patch.object(server, "calculate_plan", side_effect=[restored_plan, original_plan]) as calculate, \
             patch.object(server.shutil, "copyfile"), \
             patch.object(server, "_delete_state_file"):
            state.boot()
            self.assertEqual(state.plan, restored_plan)
            state.reset()
            self.assertEqual(state.plan, original_plan)
            self.assertEqual(calculate.call_count, 2)

    def test_boot_does_not_discard_unrestorable_active_rules(self):
        state = server.State()
        with patch.object(server, "_read_state_file", return_value={"rules": [{"id": "R1"}]}), \
             patch.object(server, "calculate_plan", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "Could not restore"):
                state.boot()

    def test_reset_does_not_report_success_without_a_basic_plan(self):
        state = server.State()
        with patch.object(server.shutil, "copyfile"), \
             patch.object(server, "calculate_plan", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "basic plan"):
                state.reset()

    def test_stock_submission_rejects_fractional_values_and_accepts_zero(self):
        payload = {"field": "stock", "product_id": 1, "warehouse_id": 1, "value": 1.5}
        with self.assertRaisesRegex(ValueError, "whole number"):
            server.submit_insight_data(payload)
        payload["value"] = 0
        analysis = {"products": [{"warehouse": {"id": 1}, "missing": []}]}
        with patch.object(server, "STATE", server.State()), \
             patch.object(server, "_apply_override_to_db") as apply, \
             patch.object(server, "calculate_plan", return_value={"orders": []}), \
             patch.object(server, "_save_state_file"), \
             patch.object(server, "insights_product", return_value=analysis):
            self.assertEqual(server.submit_insight_data(payload)["status"], "ok")
            self.assertEqual(apply.call_args.args[0]["value"], 0)

    def test_unverified_data_update_leaves_current_plan_unchanged(self):
        state = server.State()
        state.plan = {"orders": [{"Quantity": 5}]}
        state.pending_proposal = {"rule": "existing"}
        payload = {"field": "stock", "product_id": 1, "warehouse_id": 1, "value": 0}
        with patch.object(server, "STATE", state), \
             patch.object(server, "_apply_override_to_db") as apply, \
             patch.object(server, "calculate_plan", return_value=None), \
             patch.object(server, "_save_state_file") as save:
            with self.assertRaisesRegex(ValueError, "nothing changed"):
                server.submit_insight_data(payload)
        self.assertEqual(apply.call_count, 1)
        self.assertEqual(state.plan, {"orders": [{"Quantity": 5}]})
        self.assertEqual(state.pending_proposal, {"rule": "existing"})
        save.assert_not_called()

    def test_verified_data_update_replans_before_changing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = Path(directory) / "test.sqlite"
            with closing(sqlite3.connect(db_path)) as db:
                db.executescript("""
                    CREATE TABLE Product (Id INTEGER PRIMARY KEY);
                    CREATE TABLE Warehouse (Id INTEGER PRIMARY KEY);
                    CREATE TABLE Stock (ProductId INTEGER, WarehouseId INTEGER, Quantity INTEGER,
                                        PRIMARY KEY (ProductId, WarehouseId));
                    INSERT INTO Product VALUES (1);
                    INSERT INTO Warehouse VALUES (1);
                    INSERT INTO Stock VALUES (1, 1, 10);
                """)
            state = server.State()
            state.pending_proposal = {"rule": "old"}
            candidate = {"orders": [{"Quantity": 42}]}

            def plan(rules, path):
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT Quantity FROM Stock").fetchone()[0], 0)
                with closing(sqlite3.connect(db_path)) as db:
                    self.assertEqual(db.execute("SELECT Quantity FROM Stock").fetchone()[0], 10)
                return candidate

            analysis = {"products": [{"warehouse": {"id": 1}, "missing": []}]}
            with patch.object(server, "DB_PATH", db_path), \
                 patch.object(server, "STATE", state), \
                 patch.object(server, "calculate_plan", side_effect=plan), \
                 patch.object(server, "_save_state_file"), \
                 patch.object(server, "insights_product", return_value=analysis):
                server.submit_insight_data({"field": "stock", "product_id": 1, "warehouse_id": 1, "value": 0})
            with closing(sqlite3.connect(db_path)) as db:
                self.assertEqual(db.execute("SELECT Quantity FROM Stock").fetchone()[0], 0)
            self.assertEqual(state.plan, candidate)
            self.assertIsNone(state.pending_proposal)

    def test_http_routes_keep_rule_and_insight_responses_separate(self):
        httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            def post(path, payload=None):
                request = Request(
                    f"http://127.0.0.1:{httpd.server_port}{path}",
                    data=json.dumps(payload if payload is not None else {"text": "Keep 30 days of safety stock", "files": []}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urlopen(request) as response:
                    return json.load(response)

            with patch.object(server, "_message_result", return_value={"type": "proposal", "text": "rule"}), \
                 patch.object(server, "_insight_chat_response", return_value={"type": "answer", "text": "info"}):
                self.assertEqual(post("/message")["type"], "proposal")
                self.assertEqual(post("/insights/chat")["type"], "answer")
            state = server.State()
            state.pending_proposal = {"proposal_id": "latest"}
            with patch.object(server, "STATE", state), patch.object(server, "handle_approve") as approve:
                with self.assertRaises(HTTPError) as response:
                    post("/approve", {"proposal_id": "stale"})
                self.assertEqual(response.exception.code, 409)
                approve.assert_not_called()
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()

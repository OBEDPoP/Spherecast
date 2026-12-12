"""Exercise real SQLite, solver and HTTP cleanup on Windows."""

import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "service_skeleton"), str(ROOT / "planner"), str(ROOT / "tests")]

import server
from test_rule_engine_data_changes import write_tiny_database


class WindowsCleanupTests(unittest.TestCase):
    def _submit_real_plan(self, full_dataset=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "live.sqlite"
            if full_dataset:
                shutil.copyfile(ROOT / "data" / "db.sqlite", path)
            else:
                write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                if not full_dataset:
                    db.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                    db.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                    db.execute("UPDATE Retailer SET Name='Retailer'")
                product_id = db.execute("SELECT Id FROM Product ORDER BY Id LIMIT 1").fetchone()[0]
                warehouse_id = db.execute("SELECT Id FROM Warehouse ORDER BY Id LIMIT 1").fetchone()[0]
                db.execute("UPDATE Product SET ShelfLifeDays=0 WHERE Id=?", (product_id,))
                db.commit()

            opened = {}
            real_connect = sqlite3.connect

            class Tracked(sqlite3.Connection):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, **kwargs)
                    opened[id(self)] = str(args[0])

                def close(self):
                    try:
                        return super().close()
                    finally:
                        opened.pop(id(self), None)

            def connect(*args, **kwargs):
                kwargs["factory"] = Tracked
                return real_connect(*args, **kwargs)

            state = server.State()
            state.plan = {"orders": [], "metrics": {}}
            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), patch.object(server, "LANGFUSE", None), \
                 patch.object(sqlite3, "connect", side_effect=connect):
                httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
                thread = threading.Thread(target=httpd.serve_forever, daemon=True)
                thread.start()
                try:
                    request = Request(
                        f"http://127.0.0.1:{httpd.server_port}/insights/data",
                        data=json.dumps({
                            "field": "shelf_life_days", "product_id": product_id,
                            "warehouse_id": warehouse_id, "value": 365,
                        }).encode(),
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=300) as response:
                        self.assertEqual(json.load(response)["status"], "ok")
                    self.assertFalse(opened, f"SQLite connections left open: {opened}")
                    with closing(sqlite3.connect(path)) as db:
                        self.assertEqual(db.execute(
                            "SELECT ShelfLifeDays FROM Product WHERE Id=?", (product_id,)
                        ).fetchone()[0], 365)
                    self.assertFalse(opened)
                finally:
                    httpd.shutdown()
                    httpd.server_close()
                    thread.join()

    def test_real_http_submission_closes_every_sqlite_connection(self):
        self._submit_real_plan()

    def test_cleanup_failure_happens_before_any_live_change(self):
        original_temporary_directory = tempfile.TemporaryDirectory
        with original_temporary_directory() as directory:
            path = Path(directory) / "live.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                db.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                db.execute("UPDATE Retailer SET Name='Retailer'")
                db.commit()
            state = server.State()
            state.plan = {"orders": []}
            state.pending_proposal = {"rule": "still pending"}

            class FailedCleanup(original_temporary_directory):
                def cleanup(self):
                    super().cleanup()
                    raise PermissionError("simulated Windows cleanup failure")

            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), \
                 patch.object(server.tempfile, "TemporaryDirectory", FailedCleanup), \
                 patch.object(server, "_save_state_file") as save:
                with self.assertRaisesRegex(PermissionError, "simulated Windows cleanup"):
                    server.submit_insight_data({
                        "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                    })
                save.assert_not_called()
                self.assertEqual(state.plan, {"orders": []})
                self.assertEqual(state.pending_proposal, {"rule": "still pending"})
                self.assertEqual(state.insights_overrides, [])
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)

    @unittest.skipUnless(os.name == "nt", "Windows keeps SQLite files open")
    def test_locked_candidate_cannot_commit_live_data(self):
        original_temporary_directory = tempfile.TemporaryDirectory
        with original_temporary_directory() as directory:
            path = Path(directory) / "live.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("ALTER TABLE Purchase_Order ADD COLUMN OrderDate TEXT")
                db.execute("ALTER TABLE Retailer ADD COLUMN Name TEXT")
                db.execute("UPDATE Retailer SET Name='Retailer'")
                db.commit()
            state = server.State()
            state.plan = {"orders": []}
            handles = []

            class CandidateDirectory(original_temporary_directory):
                def __init__(self):
                    super().__init__(dir=directory)

            def plan_with_locked_candidate(rules, candidate):
                handles.append(sqlite3.connect(candidate))
                return {"orders": []}

            try:
                with patch.object(server, "DB_PATH", path), \
                     patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                     patch.object(server, "STATE", state), \
                     patch.object(server.tempfile, "TemporaryDirectory", CandidateDirectory), \
                     patch.object(server, "calculate_plan", side_effect=plan_with_locked_candidate), \
                     patch.object(server, "_save_state_file") as save:
                    with self.assertRaises(PermissionError):
                        server.submit_insight_data({
                            "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                        })
                    save.assert_not_called()
                    self.assertEqual(state.plan, {"orders": []})
                    self.assertEqual(state.insights_overrides, [])
                    with closing(sqlite3.connect(path)) as db:
                        self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)
            finally:
                for handle in handles:
                    handle.close()

    def test_dashboard_read_failure_closes_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.sqlite"
            with closing(sqlite3.connect(path)) as db:
                db.execute("CREATE TABLE Purchase_Order (OrderNumber TEXT)")
            with self.assertRaises(sqlite3.OperationalError):
                server.insights.load_order_history(str(path))
            # Windows refuses deletion while an SQLite handle remains open.
            path.unlink()

    def test_planner_read_failure_leaves_live_data_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "live.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute("UPDATE Settings SET PlanningStart='not-a-date'")
                db.commit()
            state = server.State()
            state.plan = {"orders": []}
            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), \
                 patch.object(server, "_save_state_file") as save:
                with self.assertRaisesRegex(ValueError, "Invalid isoformat"):
                    server.submit_insight_data({
                        "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                    })
                save.assert_not_called()
                self.assertEqual(state.plan, {"orders": []})
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)

    def test_checker_read_failure_closes_candidate_before_reporting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "live.sqlite"
            write_tiny_database(str(path))
            state = server.State()
            state.plan = {"orders": []}

            class BadDate:
                @staticmethod
                def fromisoformat(value):
                    raise ValueError("checker date failure")

            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE_FILE", Path(directory) / "state.json"), \
                 patch.object(server, "STATE", state), patch.object(server.checker, "date", BadDate), \
                 patch.object(server, "_save_state_file") as save:
                with self.assertRaisesRegex(ValueError, "checker date failure"):
                    server.submit_insight_data({
                        "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                    })
                save.assert_not_called()
                self.assertEqual(state.plan, {"orders": []})
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)

    def test_planner_failure_during_sql_iteration_releases_candidate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "live.sqlite"
            write_tiny_database(str(path))
            with closing(sqlite3.connect(path)) as db:
                db.execute(
                    "INSERT INTO Purchase_Order VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("broken", 1, 1, 1, "not-a-date", 1, "open"),
                )
                db.commit()
            state = server.State()
            state.plan = {"orders": []}
            with patch.object(server, "DB_PATH", path), \
                 patch.object(server, "STATE", state), \
                 patch.object(server, "_save_state_file") as save:
                with self.assertRaisesRegex(ValueError, "Invalid isoformat"):
                    server.submit_insight_data({
                        "field": "shelf_life_days", "product_id": 1, "warehouse_id": 1, "value": 200,
                    })
                save.assert_not_called()
                with closing(sqlite3.connect(path)) as db:
                    self.assertEqual(db.execute("SELECT ShelfLifeDays FROM Product").fetchone()[0], 365)

    @unittest.skipUnless(os.environ.get("SPHERECAST_FULL_DB_TEST") == "1", "slow full-dataset solver")
    def test_real_full_dataset_submission(self):
        self._submit_real_plan(full_dataset=True)


if __name__ == "__main__":
    unittest.main()

import unittest
from datetime import date
from unittest.mock import patch

from test_rule_engine_data_changes import tiny_planner_data
import inventory_mail
import operations
import server


class InventoryMailTests(unittest.TestCase):
    def test_stockout_is_ready_and_unassigned_product_stays_visible(self):
        data = tiny_planner_data()
        feed = {"id": "snapshot", "received_at": "2027-01-04T08:00:00", "previous": [],
                "rows": [{"product_id": 1, "warehouse_id": 1, "on_hand": 0, "reorder_at": None}]}
        report = operations.inventory_report(feed, data, {}, [])
        threads = inventory_mail.mailbox_threads(report, data, [], date(2027, 1, 4))
        self.assertTrue(threads[0]["ready"])
        self.assertTrue(threads[0]["out_of_stock"])
        self.assertIn("0 units", threads[0]["draft"])
        data.lanes = {}
        unassigned = inventory_mail.mailbox_threads(report, data, [], date(2027, 1, 4))[0]
        self.assertEqual(unassigned["supplier"], "No supplier on file")
        self.assertNotIn("draft", unassigned)

    def test_sent_text_and_observation_are_saved_and_reply_informs_next_draft(self):
        data = tiny_planner_data()
        state = server.State()
        state.inventory_feed = {"id": "snapshot", "received_at": "2026-12-10T08:00:00", "previous": [],
                                "rows": [{"product_id": 1, "warehouse_id": 1, "on_hand": 0, "reorder_at": 10}]}
        with patch.object(server, "STATE", state), patch.object(server.planner, "load_data", return_value=data), \
             patch.object(server, "_save_state_file"), patch.object(server, "mail_configured", return_value=True), \
             patch.object(inventory_mail, "send_supplier_mail") as send:
            thread = server.inventory_status()["mailbox"][0]
            message = {"thread_id": thread["id"], "snapshot_id": "snapshot", "recipient": "supplier@example.com",
                       "subject": "Delivery timing", "body": "Please confirm a Friday delivery."}
            with self.assertRaisesRegex(ValueError, "reading changed"):
                server.record_inventory_mail({**message, "snapshot_id": "old"}, outbound=True)
            sent = server.record_inventory_mail(message, outbound=True)["mailbox"][0]
            self.assertEqual(sent["messages"][0]["body"], message["body"])
            self.assertEqual(sent["messages"][0]["observation"]["on_hand"], 0)
            self.assertTrue(sent["last_requested_at"])
            self.assertFalse(sent["ready"])
            with self.assertRaisesRegex(ValueError, "not ready"):
                server.record_inventory_mail(message, outbound=True)
            send.assert_called_once()
            updated = server.record_inventory_mail({"thread_id": thread["id"], "body": "Friday works."}, outbound=False)
            self.assertIn("Friday works.", updated["mailbox"][0]["draft"])

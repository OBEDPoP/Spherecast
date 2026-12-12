"""Supplier correspondence for inventory observations."""

import math
import os
import re
import smtplib
import ssl
from datetime import date, timedelta
from email.message import EmailMessage


def mailbox_threads(report, data, history, today: date) -> list[dict]:
    threads = {}
    for item in history:
        key = item["thread_id"]
        if key not in threads:
            threads[key] = {**item["scope"], "id": key, "messages": []}
        threads[key]["messages"].append(item)
    for reading in report["signals"]:
        pid, wid = reading["product_id"], reading["warehouse_id"]
        weekly = [data.demand.get((pid, wid, week)) for week in data.weeks]
        daily = sum(weekly) / (7 * len(weekly)) if weekly and all(value is not None for value in weekly) else 0
        observed = date.fromisoformat(report["received_at"][:10])
        has_supplier = False
        for (sid, product), lane in data.lanes.items():
            if product != pid or lane["lead_time_weeks"] is None:
                continue
            has_supplier = True
            days_until = (
                min(36500, math.floor(reading["on_hand"] / daily)) - lane["lead_time_weeks"] * 7 - 2
                if daily else None
            )
            due = observed if reading["on_hand"] == 0 or reading["low"] else (
                observed + timedelta(days=max(0, min(36500, days_until))) if days_until is not None else None
            )
            key = f"{pid}:{wid}:{sid}"
            if key not in threads and (due is None or due > today + timedelta(days=14)):
                continue
            thread = threads.setdefault(key, {
                "id": key, "product_id": pid, "warehouse_id": wid, "supplier_id": sid,
                "product": reading["product"], "warehouse": reading["warehouse"],
                "supplier": data.suppliers[sid]["name"], "messages": [],
            })
            thread.update({
                "observation": {
                    "on_hand": reading["on_hand"], "reorder_at": reading["reorder_at"],
                    "received_at": report["received_at"], "previous_on_hand": reading["previous_on_hand"],
                    "snapshot_id": report["snapshot_id"],
                },
                "due": due.isoformat() if due else None,
                "ready": due is not None and due <= today + timedelta(days=3),
                "out_of_stock": reading["on_hand"] == 0,
            })
        if not has_supplier and (reading["on_hand"] == 0 or reading["low"]):
            key = f"{pid}:{wid}:unassigned"
            threads[key] = {
                "id": key, "product_id": pid, "warehouse_id": wid, "product": reading["product"],
                "warehouse": reading["warehouse"], "supplier": "No supplier on file", "messages": [],
                "out_of_stock": reading["on_hand"] == 0,
                "observation": {"on_hand": reading["on_hand"], "reorder_at": reading["reorder_at"], "received_at": report["received_at"]},
            }
    for thread in threads.values():
        messages = thread["messages"]
        last_sent = next((m for m in reversed(messages) if m["status"] == "sent"), None)
        last_reply = next((m for m in reversed(messages) if m["status"] == "received"), None)
        thread["last_requested_at"] = last_sent["at"] if last_sent else None
        latest_outbound = next((m for m in reversed(messages) if m["status"] != "received"), None)
        if latest_outbound and latest_outbound["status"] in {"sending", "unconfirmed"}:
            thread["ready"] = False
        observation = thread.get("observation")
        if observation and last_sent and last_sent["observation"].get("snapshot_id") == observation.get("snapshot_id"):
            thread["ready"] = False
        thread["recipient"] = last_sent["recipient"] if last_sent else ""
        if observation and thread.get("supplier_id") is not None:
            followup = f"\n\nWe last requested an update on {last_sent['at'][:10]}." if last_sent else ""
            if last_reply:
                followup += f"\nYour last reply said: {last_reply['body'][:450]}"
            thread["draft"] = (
                f"Hello {thread['supplier']},\n\nOur latest count for {thread['product']} "
                f"(#{thread['product_id']}) in {thread['warehouse']} is {observation['on_hand']:,} units."
                f"{followup}\n\nCan you confirm availability, your earliest delivery date, and minimum order quantity?\n\nThank you"
            )
    return sorted(threads.values(), key=lambda t: (not t.get("out_of_stock"), not t.get("ready"), t.get("due") or "~", t["product"], t["supplier"]))


def valid_address(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", value))


def send_supplier_mail(entry: dict) -> None:
    sender = os.environ["INVENTORY_SMTP_FROM"]
    message = EmailMessage()
    message["From"] = sender
    message["To"] = entry["recipient"]
    message["Subject"] = entry["subject"]
    message["Message-ID"] = f"<{entry['id']}@{sender.rsplit('@', 1)[1]}>"
    message.set_content(entry["body"])
    with smtplib.SMTP(os.environ["INVENTORY_SMTP_HOST"], int(os.environ.get("INVENTORY_SMTP_PORT", "587")), timeout=12) as client:
        client.starttls(context=ssl.create_default_context())
        if os.environ.get("INVENTORY_SMTP_USER"):
            client.login(os.environ["INVENTORY_SMTP_USER"], os.environ["INVENTORY_SMTP_PASSWORD"])
        client.send_message(message)

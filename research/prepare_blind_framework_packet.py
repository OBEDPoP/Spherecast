"""Build a blind strategy packet from challenge materials, excluding our solution."""

from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "blind-framework-input.md"
BASE_COMMIT = "bf829ea"


def git_bytes(path: str) -> bytes:
    result = subprocess.run(
        ["git", "show", f"{BASE_COMMIT}:{path}"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
    )
    return result.stdout


def pdf_text(payload: bytes) -> str:
    reader = PdfReader(io.BytesIO(payload))
    return "\n\n".join(
        f"[Page {index + 1}]\n{page.extract_text() or ''}"
        for index, page in enumerate(reader.pages)
    )


def database_snapshot() -> str:
    payload = git_bytes("data/db.sqlite")
    with tempfile.TemporaryDirectory() as directory:
        database_path = Path(directory) / "challenge.sqlite"
        database_path.write_bytes(payload)
        connection = sqlite3.connect(str(database_path))
        connection.row_factory = sqlite3.Row
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        snapshot = {}
        for table in tables:
            columns = [row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')]
            rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY rowid')]
            snapshot[table] = {"columns": columns, "rows": rows}
        connection.close()
    return json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))


def main() -> None:
    paths = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", BASE_COMMIT],
        cwd=ROOT,
        check=True,
        text=True,
        capture_output=True,
    ).stdout.splitlines()

    sections: list[str] = [
        "# Blind strategy packet: original challenge materials only",
        "",
        f"Source commit: `{BASE_COMMIT}`. This commit contains the challenge handout, fixed interface, evaluator, data, examples, and bonus materials before our Agnes implementation and added research. No files from later commits are included.",
        "",
        "## Challenge brief (extracted from the original PDF)",
        "",
        pdf_text(git_bytes("challenge.pdf")),
        "",
        "## Fixed interface",
        "",
        git_bytes("INTERFACE.md").decode("utf-8", errors="replace"),
        "",
        "## Original evaluator and challenge code",
        "",
    ]

    included = {"tests/checker.py", "tests/run_tests.py", "tests/scoring.json"}
    for path in sorted(included):
        sections.extend([f"### `{path}`", "", "```python" if path.endswith(".py") else "```json", git_bytes(path).decode("utf-8", errors="replace"), "```", ""])

    sections.extend([
        "## Holdout note",
        "",
        "The original kit contains 17 example cases and their source documents. Their inputs and expected answers are withheld from this design packet and reserved for the next API test stage. The evaluator implementation and scoring rules remain included.",
        "",
    ])

    sections.extend(["## Original dataset snapshot", "", "All rows from the SQLite database supplied with the challenge, encoded as compact JSON by table.", "", "```json", database_snapshot(), "```", ""])

    sections.extend(["## Challenge-provided bonus track descriptions", ""])
    for path in sorted(path for path in paths if path.startswith("bonus/") and path.endswith("README.md")):
        sections.extend([f"### `{path}`", "", git_bytes(path).decode("utf-8", errors="replace"), ""])
    for path in sorted(path for path in paths if path.startswith("bonus/b_external_signal/") and Path(path).suffix in {".md", ".txt"} and not path.endswith("README.md")):
        sections.extend([f"### `{path}`", "", "```text", git_bytes(path).decode("utf-8", errors="replace"), "```", ""])

    packet = "\n".join(sections)
    digest = hashlib.sha256(packet.encode("utf-8")).hexdigest()
    OUT.write_text(packet, encoding="utf-8")
    print(json.dumps({
        "source_commit": BASE_COMMIT,
        "included_file_count": len(included) + len([p for p in paths if p.startswith("bonus/") and (p.endswith("README.md") or (p.startswith("bonus/b_external_signal/") and Path(p).suffix in {".md", ".txt"}))]) + 3,
        "packet_path": str(OUT),
        "characters": len(packet),
        "rough_tokens_at_4_chars_each": len(packet) // 4,
        "sha256": digest,
    }, indent=2))


if __name__ == "__main__":
    main()

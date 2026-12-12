"""Smoke-test container startup without an API key."""

import json
import subprocess
import sys
import threading
from urllib.request import Request, urlopen


def main():
    ready = threading.Event()
    started = []
    process = subprocess.Popen(
        [sys.executable, "-u", "service_skeleton/server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    def read_output():
        for line in process.stdout:
            print(line, end="", flush=True)
            if "Ready on port" in line:
                started.append(True)
                ready.set()
        ready.set()

    thread = threading.Thread(target=read_output, daemon=True)
    thread.start()
    try:
        if not ready.wait(290) or not started:
            raise RuntimeError("Service did not become ready within five minutes.")
        for path in ("/health", "/plan", "/rules", "/insights"):
            with urlopen(f"http://127.0.0.1:8000{path}", timeout=60) as response:
                data = json.load(response)
            if path == "/plan":
                assert isinstance(data.get("orders"), list)
            if path == "/rules":
                assert isinstance(data.get("rules"), list)
            print(f"{path}: OK", flush=True)
        request = Request(
            "http://127.0.0.1:8000/reset", data=b"{}",
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request, timeout=60) as response:
            assert response.status == 200
        print("/reset: OK", flush=True)
        if len(sys.argv) > 1:
            subprocess.run(
                [sys.executable, "tests/run_tests.py", "--only", sys.argv[1],
                 "--report", "/tmp/spherecast-example-report.json"],
                check=True, timeout=650,
            )
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        thread.join(timeout=5)


if __name__ == "__main__":
    main()

"""Check workspace storage across a container restart on a clean runner."""

import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8766/api/v1/"
marker = Path("out/smoke.txt")


def request(url, token=None):
    req = urllib.request.Request(BASE + url)
    if token:
        req.data = b""
        req.add_header("X-Reconai", token)
        req.add_header("Idempotency-Key", "restart-smoke")
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)


if __name__ == "__main__":
    if sys.argv[1] == "submit":
        state = request("state")
        result = request("jobs/billing-close/runs", state["session"])
        assert result["affected_keys"] == 7 and result["decision"] == "hold"
        marker.parent.mkdir(exist_ok=True)
        marker.write_text(str(result["id"]))
    else:
        run = request("runs/" + marker.read_text())
        assert run["decision"] == "hold" and run["status"] == "open"
        state = request("state")
        assert request("jobs/billing-close/runs", state["session"]) == run
        assert request("state")["metrics"] == state["metrics"]

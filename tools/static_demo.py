"""Publish the four controls/incidents and a synthetic corrected replay."""

import json
import tempfile
from pathlib import Path

from reconai.api import WEB
from reconai.demo import assets
from reconai.store import DEFAULTS, Store


def build(out: Path):
    out.mkdir(parents=True, exist_ok=False)
    (out / ".nojekyll").touch()
    for route, (_, payload) in assets().items():
        if route == "/health":
            continue
        if route == "/":
            name = "review.html"
            payload = payload.replace(b'"/app.', b'"./app.')
        elif route == "/app.js":
            name = "app.js"
            payload = payload.replace(
                b'"/api/reports/" + scenario;', b'"./api/reports/" + scenario + ".json";'
            )
        else:
            name = route[1:] + (".json" if route.startswith("/api/") else "")
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    with tempfile.TemporaryDirectory() as directory:
        store = Store(Path(directory))
        runs = [store.execute(job.name) for job in reversed(DEFAULTS)]
        if [r["decision"] for r in runs] != ["pass", "hold", "pass", "hold"]:
            raise ValueError("unexpected synthetic decisions")
        # Simulate a corrected export arriving at the same approved target alias.
        original = runs[-1]
        store.sources["billing-ledger"] = store.sources["billing-control"]
        rerun = store.execute("billing-close", original)
        if rerun["decision"] != "pass" or rerun["changes"]["inputs"] != {
            "source": "same",
            "target": "changed",
        }:
            raise ValueError("invalid replay example")
        runs.append(rerun)
        data = {"reports": {r["id"]: r for r in runs}, "state": store.state()}
        (out / "snapshot.json").write_text(json.dumps(data), encoding="utf-8")
    (out / "assets").mkdir()
    for name in ["app.js", "app.css"]:
        (out / "assets" / name).write_bytes((WEB / name).read_bytes())
    (out / "index.html").write_bytes(
        (WEB / "index.html").read_bytes().replace(b"<body>", b"<body data-preview>")
    )


if __name__ == "__main__":
    build(Path("out/site"))

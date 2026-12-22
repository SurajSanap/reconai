"""Build a static review of exactly the same four reports for GitHub Pages."""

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
        data = {"reports": {r["id"]: r for r in runs}, "state": store.state()}
        if [r["decision"] for r in runs] != ["pass", "hold", "pass", "hold"]:
            raise ValueError("unexpected synthetic decisions")
        (out / "snapshot.json").write_text(json.dumps(data), encoding="utf-8")
    (out / "assets").mkdir()
    for name in ["app.js", "app.css"]:
        (out / "assets" / name).write_bytes((WEB / name).read_bytes())
    (out / "index.html").write_bytes(
        (WEB / "index.html").read_bytes().replace(b"<body>", b"<body data-preview>")
    )


if __name__ == "__main__":
    build(Path("out/site"))

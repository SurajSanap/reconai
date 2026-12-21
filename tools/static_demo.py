"""Build a static review of exactly the same four reports for GitHub Pages."""

from pathlib import Path

from reconai.demo import assets


def build(out: Path):
    out.mkdir(parents=True, exist_ok=False)
    (out / ".nojekyll").touch()
    for route, (_, payload) in assets().items():
        if route == "/health":
            continue
        if route == "/":
            name = "index.html"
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


if __name__ == "__main__":
    build(Path("out/site"))

"""Loopback-only single-operator API and static assets."""

import secrets
import threading
import time
from collections import deque
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .contracts import Job, Strict
from .replay import RequestConflict
from .store import Settings, Store

WEB = Path(__file__).with_name("workspace")


SubmissionKey = Annotated[
    str | None,
    Header(
        alias="Idempotency-Key",
        description="Unique to a logical submission. Reuse only for an identical retry.",
    ),
]


def submission_response(report, response, key):
    if key:
        response.headers["Idempotency-Replayed"] = (
            "true" if report.pop("reused", False) else "false"
        )
    return report


class Activation(Strict):
    active: bool


class Review(Strict):
    status: Literal["reviewing", "resolved", "open"]


def application(store: Store, rate=60):
    app = FastAPI(title="ReconAI local workspace", version="1.1.0", docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    token = secrets.token_urlsafe(32)
    writes = deque()
    lock = threading.Lock()

    @app.middleware("http")
    async def protect(request: Request, call_next):
        if request.headers.get("sec-fetch-site", "same-origin") not in ("none", "same-origin"):
            return JSONResponse({"detail": "same origin required"}, 403)
        if request.method != "GET":
            if (
                request.headers.get("origin") not in (None, f"http://{request.headers.get('host')}")
                or request.headers.get("x-reconai") != token
            ):
                return JSONResponse({"detail": "refresh workspace session"}, 403)
            length = request.headers.get("content-length", "")
            if (
                request.headers.get("transfer-encoding")
                or not length.isdecimal()
                or len(length) > 5
                or int(length) > 8192
            ):
                return JSONResponse({"detail": "bounded body required"}, 413)
            now = time.monotonic()
            while writes and writes[0] < now - 60:
                writes.popleft()
            if len(writes) >= rate:
                return JSONResponse({"detail": "write limit reached"}, 429)
            writes.append(now)
            if not lock.acquire(blocking=False):
                return JSONResponse({"detail": "another operation is running"}, 409)
            try:
                response = await call_next(request)
            finally:
                lock.release()
        else:
            response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'",
            }
        )
        return response

    @app.exception_handler(RequestConflict)
    async def conflict(request, exc):
        return JSONResponse({"detail": str(exc)}, 409)

    @app.exception_handler(ValueError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Invalid alias, job, run or status transition."}, 422)

    @app.exception_handler(RequestValidationError)
    async def validation(request, exc):
        return JSONResponse(
            {"detail": "Invalid request. Check the contract fields and limits."}, 422
        )

    @app.get("/")
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/assets/{name}")
    def asset(name: str):
        if name not in ("app.css", "app.js"):
            raise HTTPException(404)
        return FileResponse(WEB / name)

    @app.get("/health")
    def health():
        with store.session() as db:
            db.execute("SELECT 1 FROM runs LIMIT 1")
        return {"status": "ok", "version": "1.1.0"}

    @app.get("/api/v1/state")
    def state():
        return {**store.state(), "session": token}

    @app.put("/api/v1/jobs")
    def job(config: Job):
        store.put(config)
        return config

    @app.get("/api/v1/submissions/receipt")
    def receipt(idempotency_key: str = Header()):
        report = store.receipt(idempotency_key)
        if report is None:
            raise HTTPException(
                404, "No committed result yet. Check again before starting another run."
            )
        return report

    @app.post("/api/v1/jobs/{name}/runs")
    def run(name: str, response: Response, idempotency_key: SubmissionKey = None):
        report = store.execute(name, request_id=idempotency_key)
        return submission_response(report, response, idempotency_key)

    @app.get("/api/v1/runs/{run_id}")
    def result(run_id: int):
        return store.get(run_id)

    @app.post("/api/v1/runs/{run_id}/replay")
    def replay(run_id: int, response: Response, idempotency_key: SubmissionKey = None):
        previous = store.get(run_id)
        report = store.execute(previous["job"]["name"], previous, request_id=idempotency_key)
        return submission_response(report, response, idempotency_key)

    @app.patch("/api/v1/runs/{run_id}")
    def review(run_id: int, body: Review):
        store.transition(run_id, body.status)
        return store.get(run_id)

    @app.put("/api/v1/sources/{name}")
    def source(name: str, body: Activation):
        store.toggle(name, body.active)
        return body

    @app.put("/api/v1/settings")
    def preferences(body: Settings):
        store.preferences(body)
        return body

    return app

# Deployment, recovery and handover

## One local operator

Run from a clean checkout with Docker Compose v2 installed.

```sh
docker compose up --build --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8766/health
curl -fsS http://127.0.0.1:8765/health
docker compose ps
```

Use curl.exe on Windows. Open the [workspace](http://127.0.0.1:8766) for persistent runs or the [fixed viewer](http://127.0.0.1:8765) for an ephemeral demo. The containers use separate loopback host ports, read-only root filesystems, non-root UID 10001, 32 MiB tmpfs, one CPU, 64 PIDs and dropped capabilities. Memory limits are 768 MiB for the workspace and 512 MiB for the viewer. The history volume is writable only inside the workspace. The default image contains the built-in synthetic fixtures. Use [local Python](SETUP.md) for optional catalog connections and Ollama. Do not use --container outside Compose.

## Acceptance and recovery drill

On a disposable instance run `python -m tools.smoke submit`, then `docker compose restart workspace`, `docker compose up --wait`, and `python -m tools.smoke verify`. The probe checks the same saved incident after restart, repeats the keyed POST and verifies that the run count and metrics stay unchanged. It leaves one synthetic run. Stop with `docker compose down`. Keep the named volume for subsequent starts.

For an offline backup, stop the workspace before copying the SQLite database. For Compose use `docker compose stop workspace` then `docker compose cp workspace:/state/review.sqlite ./review-backup.sqlite` to a new location outside version control. Keep the catalog and version separately. Restore to a **new** offline folder by copying the backup there as review.sqlite. Run `python -m reconai workspace --state PATH_TO_FOLDER` with matching catalog and code. Verify the most recent run ID and review status before resuming. Keep the original volume intact until validation. For rollback, run the last verified revision with its compatible backup. Never approve from a missing report.

## Operations

Engineering checks health after startup and tracks errors, duration, review backlog and volume in System health, History and Investigation. The default view shows recent runs. SQLite retains all records until the operator archives them offline. Monitor disk usage separately. If startup fails, inspect `docker compose logs workspace` locally. If a source fails, check its alias, closure, schema and permissions. Recover with a fresh run. Escalate unexplained holds to billing. Closing a review has no effect on invoicing or the original decision.

## Public site

[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) serves static files within its [usage limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). The release build uses a new temporary SQLite store and fixed fixtures. No live API or file upload is published. No subscription is needed for the demo. Alternatives reviewed included [Render](https://render.com/docs/free), whose free web services may sleep, and [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview), which also supports static hosting.

Run `python -m tools.static_demo` from a clean checkout with no out/site directory. Inspect the generated snapshot, five synthetic runs, four compatibility JSON files, HTML, CSS, JS and .nojekyll. Preview with `python -m http.server 8780 --bind 127.0.0.1 --directory out/site`. Publish reviewed files to the gh-pages branch separately. Check the Pages workflow, overview, /review.html and both decisions. Roll back via a revert commit. Main CI runs tests and a container restart drill. Publication remains a reviewed step. Public dynamic hosting would need authentication, per-user authorization, TLS, quotas, network isolation and operational monitoring.

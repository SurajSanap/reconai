# Deployment and operating limits

## Local Compose

From the repository root with Docker and Compose v2, run these commands.

```sh
docker compose up --build --wait --wait-timeout 90
curl -fsS http://127.0.0.1:8765/health
curl -fsS http://127.0.0.1:8765/api/reports/telecom-incident
docker compose down
```

Use `curl.exe` in Windows PowerShell. Visit the [viewer](http://127.0.0.1:8765) before shutdown. Confirm the incident has seven affected keys and a hold. If startup fails, inspect `docker compose ps` and `docker compose logs review`. The service holds no state. Rebuild from a previously verified commit to roll back. The base image tag tracks Python 3.12 updates. Pin the image digest and lock build artifacts before a formal release.

The container uses a non-root UID, read-only filesystem, bounded temp storage, no host mounts, no added capabilities, 512 MiB RAM, one CPU, 64 PIDs and a loopback host port. Use the Compose mapping. The internal container flag listens on all interfaces. Do not use it directly on a host. There is no user authentication or application rate limiter. The development HTTP server must stay private.

## Public demo decision

The [live viewer](https://surajsanap.github.io/reconai/) is a static snapshot on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages). Public projects can use the free tier subject to [usage limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). Requests only retrieve public files. No server-side parameters, query engine, credentials or customer data. The host handles traffic limits. No paid services or custom domain are needed.

Alternatives reviewed on 21 December 2026 include [Render free web services](https://render.com/docs/free), which can spin down when idle, and [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview), whose free static option fits precomputed reports. Static hosting avoids exposing a Python process. Recheck provider conditions before redeploying. A future dynamic deployment requires a production server, authentication, request and query limits, isolated jobs, audit logs, network restrictions and review of resource usage.

## Refreshing the site

Run `python -m tools.static_demo` in a clean checkout with no out/site directory. The build intentionally refuses to overwrite an existing directory. Serve out/site locally, confirm four scenarios against local JSON and inspect the eight generated files. Use a separate checkout of the gh-pages branch and update only index.html, app.css, app.js, .nojekyll and the four files in api/reports. Review and commit the diff before publishing. Check the Pages workflow and verify every published decision after deployment. To roll back, publish a revert commit on that branch. Main branch changes alone do not change the public site.

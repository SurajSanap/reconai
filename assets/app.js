"use strict";
const byId = (id) => document.getElementById(id);
const esc = (value) =>
  String(value ?? "NULL").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const tag = (v) =>
  `<span class="tag ${esc(v)}">${esc(v).replaceAll("_", " ")}</span>`;
const names = {
  overview: "Overview",
  jobs: "Jobs",
  sources: "Sources",
  incidents: "Incidents",
  history: "History",
  system: "System health",
  settings: "Settings",
  result: "Run details",
};
const paths = {
  overview: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  jobs: "M4 4h16v16H4zM9 8l7 4-7 4z",
  sources:
    "M3 6a9 3 0 1 0 18 0a9 3 0 1 0-18 0v12a9 3 0 0 0 18 0V6M3 12a9 3 0 0 0 18 0",
  incidents: "M12 3L2 20h20zM12 9v4m0 3v.5",
  history: "M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v6l3 2",
  system: "M2 12h5l3-8 4 16 3-8h5",
  settings: "M4 7h5m4 0h7M4 17h9m4 0h3M9 5h4v4H9zM13 15h4v4h-4z",
};
const icon = (key) =>
  `<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[key]}" stroke="currentColor" fill="none" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/></svg>`;
const button = (title, action, value = "", cls = "") =>
  `<button class="${cls}" data-action="${action}" data-value="${esc(value)}">${esc(title)}</button>`;
const opt = (values, selected) =>
  values
    .map(
      (v) => `<option ${v === selected ? "selected" : ""}>${esc(v)}</option>`,
    )
    .join("");
const panel = (title, body, action = "") =>
  `<section><div class="line"><h2>${title}</h2>${action}</div>${body}</section>`;
const head = (title, desc, tools = "") =>
  `<div class="heading"><div><h1>${title}</h1><p>${desc}</p></div><div class="tools">${tools}</div></div>`;
const stats = (items) =>
  `<div class="metrics">${items.map(([label, value, detail]) => `<section><small>${label}</small><strong>${value}</strong><small>${detail}</small></section>`).join("")}</div>`;
const table = (headers, rows) =>
  rows.length
    ? `<div class="scroll"><table><thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell, i) => `<td data-label="${headers[i]}">${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
    : '<p class="empty">No entries in this view.</p>';
let state,
  current,
  tab = "Evidence",
  active = "overview",
  site,
  pending = false;
const preview = document.body.hasAttribute("data-preview");

async function api(route, method = "GET", data, key) {
  const res = await fetch("/api/v1/" + route, {
    method,
    headers: {
      "X-ReconAI": state?.session || "",
      "Content-Type": "application/json",
      ...(key ? { "Idempotency-Key": key } : {}),
    },
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  if (!res.ok)
    throw Object.assign(
      new Error((await res.json()).detail || "Request failed"),
      { status: res.status },
    );
  return res.json();
}
function alertUser(message = "") {
  byId("alert").hidden = !message;
  byId("alert").textContent = message;
}
async function sync() {
  if (preview) {
    if (!site) site = await (await fetch("./snapshot.json")).json();
    state = site.state;
  } else state = await api("state");
  byId("environment").textContent = preview
    ? "Read-only demo"
    : "Local workspace";
}
function show(name, content) {
  active = name;
  byId("crumb").textContent = "Northstar Mobile   /   " + names[name];
  byId("nav").innerHTML = Object.keys(paths)
    .filter((k) => !preview || k !== "settings")
    .map(
      (k) =>
        `<button aria-label="${names[k]}" data-action="nav" data-value="${k}" class="${active === k ? "selected" : ""}">${icon(k)}${names[k]}${k === "incidents" ? `<b>${state.metrics.open}</b>` : ""}</button>`,
    )
    .join("");
  byId("view").innerHTML = content;
}
const runButton = (r) =>
  button("#" + r.id + " · " + r.job, "open", r.id, "link");
const runTable = (rows) =>
  table(
    ["Run / job", "Started UTC", "Rows", "Affected", "Decision", "Review"],
    rows.map((r) => [
      runButton(r),
      r.started,
      r.rows ?? "—",
      r.affected ?? "—",
      tag(r.decision),
      tag(r.status),
    ]),
  );
const jobPicker = () =>
  preview
    ? ""
    : `<select id="job" aria-label="Select job">${opt(
        state.jobs.map((j) => j.name),
        "billing-close",
      )}</select>${button("Run comparison", "run", "", "primary")}`;
function chart(rows) {
  const results = rows
    .filter((r) => r.rows)
    .slice(0, 20)
    .reverse();
  if (!results.length)
    return '<p class="empty">Run a comparison to start the history.</p>';
  const max = Math.max(1, ...results.map((r) => r.affected));
  const step = 520 / results.length;
  return `<svg viewBox="0 0 550 150" role="img" aria-label="Affected keys by run"><path d="M15 30H535M15 75H535M15 120H535" stroke="#e3ebea"/>${results
    .map((r, i) => {
      const h = (90 * r.affected) / max,
        x = 15 + (i + 0.5) * step,
        w = Math.min(44, step * 0.62);
      return `<rect x="${x - w / 2}" y="${120 - h}" width="${w}" height="${Math.max(h, 3)}" rx="3" fill="${r.affected ? "#198475" : "#88b6ac"}"/><text x="${x}" y="${112 - h}" text-anchor="middle">${r.affected}</text><text x="${x}" y="142" text-anchor="middle">#${r.id}</text>`;
    })
    .join("")}</svg>`;
}
function overview() {
  const m = state.metrics;
  const pass = m.runs - m.holds - m.errors;
  const work = state.incidents
    .slice(0, 3)
    .map((r) => `<div class="row">${runButton(r)}${tag(r.status)}</div>`)
    .join("");
  show(
    "overview",
    head(
      "Reconciliation overview",
      preview
        ? "A corrected batch is ready. Compare its replay with the original hold."
        : "Review billing and financial migrations before release.",
      preview
        ? button("Compare replay", "open", state.runs[0].id, "primary")
        : jobPicker(),
    ) +
      stats([
        ["Comparisons", m.runs, pass + " passed"],
        ["On hold", m.holds, "Completed with findings"],
        ["Open incidents", m.open, "Awaiting review"],
        ["Mean duration", m.mean_ms + " ms", m.errors + " execution errors"],
      ]) +
      `<div class="columns">${panel("Affected keys by run", chart(state.runs), button("History →", "nav", "history", "link"))}
    ${panel("Needs review", work || '<p class="empty">No outstanding reviews.</p>', button("View all →", "nav", "incidents", "link"))}</div>` +
      panel(
        "Recent comparisons",
        runTable(state.runs.slice(0, 6)),
        preview
          ? '<a href="https://github.com/SurajSanap/reconai">Run locally ↗</a>'
          : button("Configure jobs →", "nav", "jobs", "link"),
      ),
  );
}
function sources() {
  const rows = Object.entries(state.sources).map(([alias, s]) => [
    esc(alias),
    s.kind,
    s.window.start.slice(0, 10),
    s.watermark,
    tag(s.active ? "active" : "disabled"),
    preview || !s.enabled
      ? "Operator catalog"
      : button(s.active ? "Disable" : "Enable", "toggle", alias),
  ]);
  show(
    "sources",
    head(
      "Data sources",
      "Approved aliases only. Paths and credentials stay on the server.",
    ) +
      panel(
        "Source registry",
        table(
          ["Alias", "Adapter", "From UTC", "Closed through", "State", "Access"],
          rows,
        ),
      ),
  );
}
function jobs(selected) {
  const job = state.jobs.find((j) => j.name === selected) || state.jobs[0];
  const r = job.rules;
  const rows = state.jobs.map((j) => [
    esc(j.name),
    esc(j.source),
    esc(j.target),
    j.rules.mode,
    preview
      ? button("View rules", "edit", j.name)
      : button("Configure", "edit", j.name),
  ]);
  const choices = Object.keys(state.sources).filter(
    (a) => state.sources[a].active || [job.source, job.target].includes(a),
  );
  const editor = `<form id="config"><label>Job name<input name="name" required pattern="[a-z][a-z0-9_\\x2d]{0,39}" value="${esc(job.name)}"></label>
    <label>Source<select name="source">${opt(choices, job.source)}</select></label>
    <label>Target<select name="target">${opt(choices, job.target)}</select></label>
    <label>Comparison mode<select name="mode">${opt(["incremental", "hash", "exact"], r.mode)}</select></label>
    <label>Row tolerance · USD<input required name="row_tolerance" value="${r.row_tolerance}"></label>
    <label>Total tolerance · USD<input required name="total_tolerance" value="${r.total_tolerance}"></label>
    <label>Example limit<input type="number" required min="1" max="100" name="limit" value="${r.limit}"></label>
    <label>Ordered key<input name="key" required value="${r.key.join(",")}"></label>
    <label>Compare fields<input name="compare" required value="${r.compare.join(",")}"></label>
    <label>Required fields<input name="required" required value="${r.required.join(",")}"></label>
    <div><button class="primary">Save job</button></div></form>
    <p>Use a new name to create a job. Saving an existing name replaces its rules. Both sources must cover the same closed window.</p>`;
  show(
    "jobs",
    head(
      "Reconciliation jobs",
      "Reusable rules for one closed USD batch.",
      jobPicker(),
    ) +
      panel(
        "Saved jobs",
        table(["Name", "Source", "Target", "Mode", "Rules"], rows),
      ) +
      panel(
        "Contract · " + esc(job.name),
        preview ? `<pre>${esc(JSON.stringify(job, null, 2))}</pre>` : editor,
      ),
  );
}
function history(filter = "All jobs") {
  const rows = state.runs.filter(
    (r) => filter === "All jobs" || r.job === filter,
  );
  show(
    "history",
    head(
      "Run history",
      "Latest " + state.settings.history + " runs across all jobs.",
      `<select aria-label="History filter" id="historyFilter">${opt(["All jobs", ...state.jobs.map((j) => j.name)], filter)}</select>`,
    ) +
      panel("Affected keys by run", chart(rows)) +
      panel("Comparisons", runTable(rows)),
  );
}
function incidents() {
  show(
    "incidents",
    head(
      "Incident queue",
      "Closing a review preserves the original decision. A corrected batch requires a new run.",
    ) +
      panel(
        "Outstanding reviews",
        table(
          ["Run / job", "Started UTC", "Decision", "Review"],
          state.incidents.map((r) => [
            runButton(r),
            r.started,
            tag(r.decision),
            tag(r.status),
          ]),
        ),
      ) +
      panel(
        "Recently resolved",
        runTable(state.runs.filter((r) => r.status === "resolved")),
      ),
  );
}
function system() {
  show(
    "system",
    head(
      "System health",
      preview
        ? "Snapshot of the demo build."
        : "Last recorded operations. Refresh to retrieve current counters.",
      preview ? "" : button("Refresh", "nav", "system"),
    ) +
      stats([
        [
          "Storage",
          preview ? "Static" : "SQLite",
          preview ? "Published evidence" : "State query succeeded",
        ],
        ["Errors", state.metrics.errors, "All runs"],
        [
          "Active aliases",
          Object.values(state.sources).filter((s) => s.active).length,
          "Operator registry",
        ],
        ["Investigator", state.settings.investigator, "Configured mode"],
      ]) +
      panel(
        "Activity log",
        table(
          ["Time UTC", "Action", "Subject"],
          state.audit.map((r) => [r.at, esc(r.action), esc(r.subject)]),
        ),
      ),
  );
}
function settings() {
  show(
    "settings",
    head(
      "Settings",
      "Preferences apply to the next run. Existing reports remain unchanged.",
    ) +
      panel(
        "Workspace preferences",
        `<form id="preferences"><label>Investigation<select name="investigator">${opt(["offline", "rules", "ollama"], state.settings.investigator)}</select></label><label>History length<input type="number" name="history" min="5" max="100" required value="${state.settings.history}"></label><div><button class="primary">Save settings</button></div></form><p>Offline uses a local classifier. Ollama requires a configured loopback model and falls back to the classifier if unavailable. Review SQL manually.</p>`,
      ),
  );
}
function evidence(r, filter = "All") {
  const rows = r.samples.filter((s) => filter === "All" || s.kind === filter);
  const checks = Object.entries(r.checks)
    .map(
      ([key, ok]) =>
        `<div class="row">${key.replace("_", " ")}${tag(ok ? "pass" : "fail")}</div>`,
    )
    .join("");
  const filters = `<select id="findingFilter" aria-label="Finding filter">${opt(["All", ...Object.keys(r.counts)], filter)}</select>`;
  const totals = `<p>${r.source.rows} → ${r.target.rows} rows · USD ${r.source.total ?? "unknown"} → ${r.target.total ?? "unknown"}</p><p>${r.comparable} one-to-one pairs · ${r.screened} verified outside the join.</p>`;
  const body = table(
    ["Key", "Finding", "Field", "Source", "Target"],
    rows.map((s) => [
      esc(s.id),
      tag(s.kind),
      s.field === "event_id" ? "Row count" : s.field,
      esc(s.source),
      esc(s.target),
    ]),
  );
  return `<div class="columns">${panel("Record evidence", body + `<p>Showing ${rows.length} of ${r.finding_count} findings. Keys show row counts. Totals omit null amounts.</p>`, filters)}${panel("Validation checks", checks + totals)}</div>`;
}
function lineage(r) {
  const node = (s) =>
    `<div class="node"><small>${s.kind}</small><h2>${esc(s.alias)}</h2><p>Watermark<br>${s.watermark}</p></div>`;
  return (
    panel(
      "Source-to-target pipeline",
      `<div class="flow">${node(r.lineage[0])}<b>→</b><div class="node accent"><small>DUCKDB</small><h2>${r.job.rules.mode} comparison</h2><p>${r.job.rules.key.join(", ")} · USD</p></div><b>←</b>${node(r.lineage[1])}</div><p>Window ${r.job.window.start} to ${r.job.window.end} (exclusive)</p>`,
    ) +
    panel(
      "Snapshot fingerprints",
      table(
        ["Input", "SHA-256", "Null counts"],
        ["source", "target"].map((k) => [
          k,
          esc(r[k].sha256),
          esc(JSON.stringify(r[k].nulls)),
        ]),
      ),
    ) +
    panel(
      "Executed contract",
      `<pre>${esc(JSON.stringify(r.job, null, 2))}</pre>`,
    )
  );
}
function investigation(r) {
  const a = r.investigation;
  return (
    `<div class="columns">${panel(
      "Verified observations",
      table(
        ["Reference", "Observed"],
        a.evidence.map((e) => [esc(e.ref), esc(e.value)]),
      ) +
        `<p>Pipeline signals · ${esc(a.log_signals.join(", ") || "None available")}</p><p>Volume · ${a.anomaly.state} (${a.anomaly.observations} prior batches)</p>`,
    )}
    ${panel("Investigation", `<h3>Hypothesis</h3><p>${esc(a.hypothesis || "No exception to explain.")}</p><h3>Business impact</h3><p>${esc(a.impact)}</p><h3>Next check</h3><p>${esc(a.next_check)}</p>`, tag(a.method))}</div>` +
    (a.review_sql
      ? panel(
          "Review query · " + a.playbook,
          `<pre>${esc(a.review_sql)}</pre><p>Illustrative relation names. Verify the mapping and obtain approval for remediation. No execution is available here.</p>`,
        )
      : "")
  );
}
function compareReplay(r) {
  const { original, current: latest, inputs, findings, coverage } = r.changes;
  const previous = button(
    "Open original #" + r.replay_of,
    "open",
    r.replay_of,
    "link",
  );
  const title = "Replay #" + r.id + " compared with #" + r.replay_of;
  if (coverage === "unavailable")
    return panel(
      title,
      "<p>One execution failed. A complete comparison requires two successful executions.</p>",
      previous,
    );
  const counts = Object.keys({ ...original.counts, ...latest.counts });
  const formatCheck = (ok) => tag(ok ? "pass" : "fail");
  const metrics = [
    ["Decision", tag(original.decision), tag(latest.decision)],
    ["Affected keys", original.affected_keys, latest.affected_keys],
    ["Total findings", original.finding_count, latest.finding_count],
    [
      "Known delta (USD)",
      esc(original.delta ?? "Unknown"),
      esc(latest.delta ?? "Unknown"),
    ],
    ...counts.map((k) => [
      esc(k.replaceAll("_", " ")),
      original.counts[k] ?? 0,
      latest.counts[k] ?? 0,
    ]),
  ];
  const checks = Object.keys(original.checks).map((k) => [
    esc(k.replaceAll("_", " ")),
    formatCheck(original.checks[k]),
    formatCheck(latest.checks[k]),
  ]);
  const headers = ["Metric", "Original", "Replay"];
  const intro = panel(
    title,
    `<div class="input-changes">Source ${tag(inputs.source)} Target ${tag(inputs.target)}</div>
    <p>Fingerprints compare input snapshots. The original decision and review history stay intact.</p>`,
    previous,
  );
  const detail =
    coverage === "partial"
      ? "<p>Examples were truncated in at least one run. Only the full counts and checks can be compared.</p>"
      : table(
          ["Key", "Finding", "Field", "Change"],
          findings.map((f) => [
            esc(f.id),
            tag(f.kind),
            esc(f.field),
            tag(f.change),
          ]),
        ) +
        "<p>Cleared means the same key, finding type and field no longer appear together. Review new findings and key integrity before sign-off.</p>";
  return (
    intro +
    '<div class="columns comparison">' +
    panel("Outcome", table(headers, metrics)) +
    panel("Validation checks", table(["Check", "Original", "Replay"], checks)) +
    "</div>" +
    panel("Finding changes", detail)
  );
}

const recoverySlot = "reconai.pending.v1";
function recoveryBanner() {
  if (preview) return;
  const panel = byId("recovery");
  panel.hidden = !sessionStorage.getItem(recoverySlot);
  if (!panel.hidden)
    panel.innerHTML =
      '<h2>Check an interrupted submission</h2><p>Look for the saved result before starting another job. Checking does not run the comparison again.</p><div class="tools">' +
      button("Find result", "recover", "", "primary") +
      button("Dismiss", "dismiss") +
      "</div>";
}
async function submitRun(route) {
  if (sessionStorage.getItem(recoverySlot))
    throw new Error("Check or dismiss the previous submission first.");
  const key = crypto.randomUUID();
  sessionStorage.setItem(recoverySlot, key);
  try {
    return await api(route, "POST", undefined, key);
  } catch (e) {
    // A rejected request never entered the run transaction.
    if ([403, 409, 413, 422, 429].includes(e.status))
      sessionStorage.removeItem(recoverySlot);
    throw e;
  }
}
async function showSubmission(report) {
  await sync();
  current = report;
  tab = current.changes ? "Changes" : "Evidence";
  result();
  sessionStorage.removeItem(recoverySlot);
  window.scrollTo(0, 0);
}

function result(filter = "All") {
  const r = current;
  const next = {
    open: ["Start review", "reviewing"],
    reviewing: ["Resolve review", "resolved"],
    resolved: ["Reopen", "open"],
  }[r.status];
  const tools =
    button("Export JSON", "export") +
    (preview
      ? ""
      : button("Replay", "replay") +
        (next ? button(next[0], "transition", next[1], "primary") : ""));
  const summary = head(
    "#" + r.id + " · " + esc(r.job.name),
    tag(r.status) +
      " &nbsp; " +
      esc(r.job.source) +
      " → " +
      esc(r.job.target) +
      (r.replay_of
        ? " · Replayed #" +
          r.replay_of +
          (r.same_inputs
            ? " · Same inputs"
            : r.changes?.coverage === "unavailable" ? " · Inputs unavailable" : " · Inputs changed")
        : ""),
    tools,
  );
  if (r.decision === "error") {
    show(
      "result",
      summary +
        (r.changes ? compareReplay(r) : "") +
        panel(
          "Blocked during " + esc(r.phase),
          `<p>${esc(r.error)} · ${esc(r.action)}</p>`,
        ),
    );
    return;
  }
  const nav = `<div class="tabs">${[...(r.changes ? ["Changes"] : []), "Evidence", "Lineage", "Investigation"].map((t) => button(t, "tab", t, t === tab ? "chosen" : "")).join("")}</div>`;
  show(
    "result",
    summary +
      stats([
        ["Decision", tag(r.decision), r.duration_ms + " ms"],
        [
          "Affected keys",
          r.affected_keys + " / " + r.keys,
          r.finding_count + " findings",
        ],
        ["Net change · USD", r.delta ?? "Unknown", "Known amounts only"],
        [
          "Tolerance · USD",
          r.rules.row_tolerance,
          "Total ≤ " + r.rules.total_tolerance,
        ],
      ]) +
      nav +
      (tab === "Changes"
        ? compareReplay(r)
        : tab === "Lineage"
          ? lineage(r)
          : tab === "Investigation"
            ? investigation(r)
            : evidence(r, filter)),
  );
}
const pages = { overview, jobs, history, sources, incidents, system, settings };
function exportRun() {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(current, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "reconai-" + current.id + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function handle(fn) {
  if (pending) return;
  pending = true;
  // Remove the previous view's actions from the tab order until the mutation commits.
  const controls = document.querySelectorAll("button:enabled");
  controls.forEach((el) => (el.disabled = true));
  alertUser();
  document.body.setAttribute("aria-busy", "true");
  try {
    await fn();
  } catch (e) {
    alertUser(e.message || "Cannot reach the workspace.");
  } finally {
    controls.forEach((el) => (el.disabled = false));
    recoveryBanner();
    pending = false;
    document.body.removeAttribute("aria-busy");
  }
}
document.addEventListener("click", (event) => {
  const action = event.target.closest("[data-action]");
  if (!action) return;
  const { action: key, value } = action.dataset;
  handle(async () => {
    if (key === "nav") {
      await sync();
      pages[value]();
    }
    if (key === "edit") {
      jobs(value);
      byId("view").lastElementChild.scrollIntoView();
    }
    if (key === "open") {
      current = preview ? site.reports[value] : await api("runs/" + value);
      tab = current.changes ? "Changes" : "Evidence";
      result();
    }
    if (key === "tab") {
      tab = value;
      result();
    }
    if (key === "export") exportRun();
    if (key === "run" || key === "replay") {
      const route =
        key === "run"
          ? "jobs/" + byId("job").value + "/runs"
          : "runs/" + current.id + "/replay";
      await showSubmission(await submitRun(route));
    }
    if (key === "recover") {
      await showSubmission(
        await api(
          "submissions/receipt",
          "GET",
          undefined,
          sessionStorage.getItem(recoverySlot),
        ),
      );
    }
    if (key === "dismiss") {
      sessionStorage.removeItem(recoverySlot);
    }
    if (key === "transition") {
      current = await api("runs/" + current.id, "PATCH", { status: value });
      await sync();
      result();
    }
    if (key === "toggle") {
      await api("sources/" + value, "PUT", {
        active: !state.sources[value].active,
      });
      await sync();
      sources();
    }
    if (["open", "nav", "run", "replay"].includes(key)) window.scrollTo(0, 0);
  });
});
document.addEventListener("change", (e) => {
  if (e.target.id === "historyFilter") history(e.target.value);
  if (e.target.id === "findingFilter") result(e.target.value);
});
document.addEventListener("submit", (event) => {
  event.preventDefault();
  handle(async () => {
    const data = Object.fromEntries(new FormData(event.target));
    if (event.target.id === "config") {
      const { name, source, target, ...rules } = data;
      for (const key of ["key", "compare", "required"])
        rules[key] = rules[key].split(",").map((x) => x.trim());
      rules.limit = Number(rules.limit);
      await api("jobs", "PUT", {
        name,
        source,
        target,
        rules,
        window: state.sources[source].window,
      });
      await sync();
      jobs(name);
      byId("job").value = name;
      alertUser("Saved " + name + ".");
    } else {
      await api("settings", "PUT", { ...data, history: Number(data.history) });
      await sync();
      settings();
      alertUser("Settings saved.");
    }
    window.scrollTo(0, 0);
  });
});
handle(async () => {
  await sync();
  overview();
});

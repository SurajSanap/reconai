"use strict";
const el = id => document.getElementById(id);
const set = (id, text) => { el(id).textContent = text; };
function add(parent, tag, text, cls = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = cls;
  parent.append(node);
  return node;
}
const usd = value => value === null ? "Unknown" :
  Number(value).toLocaleString("en-US", {style: "currency", currency: "USD"});
const labels = {row_count:"Row count", total:"Amount total", required:"Required fields",
  keys:"Key integrity", fields:"Field comparison"};
const title = word => word[0].toUpperCase() + word.slice(1);
const fields = {event_id: "Row count", occurred_at: "Time (UTC)", amount: "Amount", category: "Category"};

function renderRows(data, active = "all") {
  const filters = el("filters");
  filters.replaceChildren();
  for (const [kind, count] of Object.entries({all: data.finding_count, ...data.counts})) {
    const button = add(filters, "button", title(kind) + " " + count);
    button.setAttribute("aria-pressed", String(active === kind));
    button.onclick = () => {
      const index = [...filters.children].indexOf(button);
      renderRows(data, kind);
      filters.children[index].focus();
    };
  }
  filters.hidden = !data.finding_count;
  const rows = data.samples.filter(item => active === "all" || item.kind === active);
  el("empty").hidden = rows.length > 0;
  el("items").replaceChildren();
  for (const item of rows) {
    const tr = el("items").insertRow();
    const format = value => {
      if (value === null) return "NULL";
      if (item.field === "amount") return usd(value);
      if (item.field === "occurred_at") return value.replace("2026-03-01T", "").replace("Z", "");
      return value;
    };
    tr.insertCell().textContent = item.id;
    add(tr.insertCell(), "span", title(item.kind), "tag " + item.kind);
    tr.insertCell().textContent = fields[item.field];
    tr.insertCell().textContent = format(item.source);
    tr.insertCell().textContent = format(item.target);
  }
  set("number", rows.length + " of " + data.finding_count + " findings");
}

function render(data) {
  const pass = data.decision === "pass";
  set("title", el("scenario").value.startsWith("finance") ? "Ledger reconciliation" : "Billing reconciliation");
  const summary = el("summary");
  summary.replaceChildren();
  function metric(label, value, detail, cls) {
    const cell = add(summary, "div", label);
    add(cell, "strong", value, cls);
    add(cell, "small", detail);
  }
  const failed = Object.values(data.checks).filter(value => !value).length;
  metric("Release decision", title(data.decision), pass ? "All checks passed" : failed + " of 5 checks failed", pass ? "good" : "bad");
  metric("Row count", data.source.rows + " → " + data.target.rows, "Source → Target");
  metric("Net change · USD", usd(data.delta), usd(data.source.total) + " → " + usd(data.target.total));
  metric("Affected keys", data.affected_keys + " / " + data.keys, data.comparable + " one-to-one pairs");
  set("note", data.target.nulls.amount ? "Totals exclude missing amounts. The net change is incomplete." :
    "Key findings show row counts. Only one-to-one pairs are compared by field.");
  renderRows(data);
  el("checks").replaceChildren();
  for (const [key, value] of Object.entries(data.checks)) {
    const li = add(el("checks"), "li", labels[key]);
    add(li, "b", value ? "✓  Pass" : "×  Fail", value ? "good" : "bad");
  }
  const investigation = data.investigation;
  set("facts", pass ? "All keys and required values agree." :
    data.checks.total ? "Counts and totals agree, but " + data.affected_keys + " event IDs have discrepancies." :
    "The target has " + data.target.nulls.amount + " missing amount. The sum of known values differs by " + usd(data.delta) + ".");
  el("possible").hidden = el("hypothesis").hidden = !investigation.hypothesis;
  set("hypothesis", investigation.hypothesis);
  set("next", investigation.next_check);
}

async function load() {
  const scenario = el("scenario").value;
  const url = "./api/reports/" + scenario + ".json";
  el("report").hidden = true;
  el("download").removeAttribute("href");
  el("notice").hidden = false;
  set("notice", "Loading report…");
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error();
    const data = await response.json();
    if (scenario !== el("scenario").value) return;
    render(data);
    el("download").href = url;
    el("download").download = scenario + ".json";
    el("report").hidden = false;
    el("notice").hidden = true;
  } catch {
    if (scenario === el("scenario").value) set("notice", "Report unavailable. Check the local server and reload.");
  }
}
el("scenario").onchange = load;
load();

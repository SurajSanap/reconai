"""Grounded triage: classify structured signals and return only reviewed playbook entries."""

import http.client
import json
import math
import os
import statistics
from collections import Counter

# Labeled examples for a tiny multinomial Naive Bayes classifier.
TRAIN = {
    "replay": ["duplicate retry", "duplicate missing", "duplicate", "duplicate retry changed"],
    "cutoff": [
        "missing extra",
        "extra late_arrival",
        "missing partial_export",
        "missing late_arrival",
    ],
    "mapping": [
        "changed mapping_change",
        "changed required",
        "changed amount",
        "required null_key",
        "total",
    ],
}
BOOK = {
    "replay": (
        "A retry may have posted an event more than once.",
        "Match duplicate IDs to attempt logs. Rebuild a deduplicated staging copy only after choosing an authoritative attempt.",
        "SELECT event_id, count(*) AS copies FROM target_events GROUP BY event_id HAVING count(*) > 1 LIMIT 25",
    ),
    "cutoff": (
        "The extracts may cover different closing times.",
        "Compare accepted manifests, reconcile late arrivals and regenerate both exports for the agreed window.",
        "SELECT min(occurred_at), max(occurred_at), count(*) FROM target_events",
    ),
    "mapping": (
        "A transformation or rounding rule may have changed.",
        "Review the mapping version. Preview corrected values in staging and request sign-off before replacing an export.",
        "SELECT event_id, CAST(amount AS DECIMAL(18,2)) AS proposed_amount FROM source_events ORDER BY event_id LIMIT 25",
    ),
}


def classify(signals):
    words = {label: Counter(" ".join(examples).split()) for label, examples in TRAIN.items()}
    vocabulary = set().union(*words.values())

    def score(label):
        counts = words[label]
        return math.log(len(TRAIN[label])) + sum(
            math.log((1 + counts[token]) / (counts.total() + len(vocabulary)))
            for token in signals
            if token in vocabulary
        )

    return max(TRAIN, key=score)


def local_model(signals, model):
    # No free text, record values, identifiers, credentials or external URLs in the prompt.
    schema = {
        "type": "object",
        "properties": {"label": {"type": "string", "enum": list(BOOK)}},
        "required": ["label"],
        "additionalProperties": False,
    }
    body = {
        "model": model,
        "stream": False,
        "format": schema,
        "options": {"temperature": 0},
        "prompt": "Select a possible cause from replay, cutoff, mapping for these billing signals: "
        + json.dumps(signals),
    }
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=8)
    try:
        conn.request(
            "POST", "/api/generate", json.dumps(body), {"Content-Type": "application/json"}
        )
        with conn.getresponse() as response:
            if response.status != 200:
                raise ValueError("model unavailable")
            raw = response.read(16385)
            if len(raw) > 16384:
                raise ValueError("model response too large")
            parsed = json.loads(json.loads(raw)["response"])
            if set(parsed) != {"label"} or parsed["label"] not in BOOK:
                raise ValueError("invalid model choice")
            return parsed["label"]
    finally:
        conn.close()


def anomaly(value, history):
    if len(history) < 5:
        return {"state": "warming", "observations": len(history)}
    center = statistics.median(history)
    mad = statistics.median(abs(x - center) for x in history)
    flagged = abs(value - center) > max(3 * 1.4826 * mad, center * 0.05, 1)
    return {
        "state": "unusual" if flagged else "typical",
        "median": center,
        "mad": mad,
        "observations": len(history),
    }


def investigate(report, events, history, mode="offline"):
    counts = report["counts"]
    events = sorted(set(events) & {"retry", "late_arrival", "mapping_change", "partial_export"})
    evidence = [{"ref": "counts." + key, "value": n} for key, n in counts.items()]
    evidence.extend(
        {"ref": "checks." + key, "value": v} for key, v in report["checks"].items() if not v
    )
    evidence.append({"ref": "delta", "value": report["delta"]})
    result = {
        "evidence": evidence,
        "log_signals": events,
        "method": "rules",
        "playbook": None,
        "hypothesis": None,
        "next_check": "Verify both upstream closing manifests before release.",
        "review_sql": None,
        "anomaly": anomaly(report["target"]["rows"], history),
        "impact": "Hold invoicing until exceptions are reviewed. Net movement is not realized loss."
        if report["decision"] == "hold"
        else "No in-scope discrepancies detected.",
    }
    if report["decision"] == "pass":
        return result
    signals = list(counts) + events
    if not report["checks"]["total"]:
        signals.append("total")
    label = classify(signals)
    result["method"] = "naive_bayes"
    if mode == "rules":
        label = (
            "replay"
            if counts.get("duplicate")
            else "cutoff"
            if counts.get("missing") or counts.get("extra")
            else "mapping"
        )
        result["method"] = "rules"
    elif mode == "ollama":
        try:
            label = local_model(signals, os.environ["RECONAI_OLLAMA_MODEL"])
            result["method"] = "ollama"
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            http.client.HTTPException,
            RecursionError,
        ):
            result["method"] = "offline_fallback"
    result["playbook"] = label
    result["hypothesis"], result["next_check"], result["review_sql"] = BOOK[label]
    return result

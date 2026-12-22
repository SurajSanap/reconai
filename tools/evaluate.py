"""Offline evidence, playbook and volume checks on synthetic holdouts."""

import json
from pathlib import Path

from reconai.engine import compare
from reconai.fixtures import generate
from reconai.inputs import csv_bytes, parse
from reconai.investigator import investigate

HOLDOUT = [
    ("replay", ["retry"], "duplicate"),
    ("cutoff", ["partial_export"], "lost"),
    ("cutoff", ["late_arrival"], "late"),
    ("mapping", ["mapping_change"], "rate"),
    ("mapping", [], "rounding"),
    ("replay", [], "retry-offset"),
]


def check(a, b):
    return compare(parse(csv_bytes(a)), parse(csv_bytes(b)))


def holdout(kind):
    a, b = generate(clean=True, size=25)
    if kind == "duplicate":
        b.extend([a[-1], a[-1]])
    elif kind == "lost":
        b = b[:-3]
    elif kind == "late":
        b.append(("late", *a[-1][1:]))
    elif kind == "rate":
        b[-1] = (*a[-1][:2], "Special", a[-1][3])
    elif kind == "rounding":
        b[-2] = (*a[-2][:3], "0.01")
    elif kind == "retry-offset":
        b[-2] = b[-1]
    else:
        raise ValueError("unknown case")
    return check(a, b)


def evaluate():
    manifest = json.loads(Path("examples/expected.json").read_text(encoding="utf-8"))
    total = detected = spurious = false_holds = clean_keys = false_keys = 0
    for domain, expected in manifest.items():
        truth = set(map(tuple, expected))
        report = check(*generate(domain))
        observed = {(s["id"], s["kind"], s["field"]) for s in report["samples"]}
        total += len(truth)
        detected += len(truth & observed)
        spurious += len(observed - truth)
        clean = check(*generate(domain, clean=True))
        clean_keys += clean["keys"]
        false_keys += clean["affected_keys"]
        false_holds += clean["decision"] != "pass"
    result = {
        "injected": total,
        "detected": detected,
        "unexpected": spurious,
        "clean_keys": clean_keys,
        "false_keys": false_keys,
        "false_holds": false_holds,
        "triage": {},
    }
    for mode in ["rules", "offline"]:
        supported = claims = matched = 0
        cases = []
        for expected, events, kind in HOLDOUT:
            report = holdout(kind)
            review = investigate(report, events, [], mode)
            matched += review["playbook"] == expected
            cases.append({"case": kind, "expected": expected, "selected": review["playbook"]})
            for claim in review["evidence"]:
                field = report
                for key in claim["ref"].split("."):
                    field = field[key]
                claims += 1
                supported += field == claim["value"]
        result["triage"][mode] = {
            "cases": cases,
            "matches": matched,
            "supported": supported,
            "claims": claims,
        }
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))

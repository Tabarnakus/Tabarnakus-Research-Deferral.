"""Run the fixed v0.3 offline comparison from a Git checkout."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile

import benchmark as base

DATA = base.ROOT / "v03"
INPUTS = ["benchmark.py", "v02/worker.py", "v02/policy.json", "benchmark_v03.py",
          "v03/inputs.json", "v03/reference.json", "v03/worker.py", "v03/protocol.md"]
ARMS = ("v02_selective", "v03_selective", "always_research")


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def verify_passages(question, visible):
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run([sys.executable, "-I", "-S", str(DATA / "worker.py")],
                                input=json.dumps({"question": question, "passages": visible}),
                                cwd=tmp, env={}, text=True, capture_output=True, check=True, timeout=10)
    return json.loads(result.stdout)


def trial(case, sources, arm, threshold):
    if arm == "v02_selective":
        row = base.trial(case, sources, "selective", threshold)
        row["strategy"] = arm
        return row
    question = case["question"]
    given = {key: sources[key] for key in case["given"]}
    initial = verify_passages(question, given)
    candidate = initial
    lookups = []
    reason = initial.get("reason", "score below threshold")
    if arm == "always_research" or initial["value"] is None or initial["score"] < threshold:
        hits = {k: v for k, v in sources.items()
                if v["searchable"] and v["topic"].lower() in question.lower()}
        lookups.append({"query": question, "sources": list(hits),
                        "reason": "compulsory lookup" if arm == "always_research" else reason})
        candidate = verify_passages(question, {**hits, **given})
    answered = candidate["value"] is not None and candidate["score"] >= threshold
    return {"case": case["id"], "strategy": arm, "given": list(given), "lookups": lookups,
            "initial": initial, "candidate": candidate, "action": "answer" if answered else "defer",
            "missing": None if answered else candidate.get("reason", "Need higher-confidence evidence.")}


def run():
    if base.git("status", "--porcelain", "--", *INPUTS):
        raise ValueError("Commit the frozen inputs first")
    data, gold = read("inputs.json"), read("reference.json")
    base.validate(data, gold)
    legacy_venues = {doc["topic"] for doc in base.read("inputs.json")["sources"].values()}
    if any(c["family"] in legacy_venues or c["split"] != "evaluation" for c in data["cases"]):
        raise ValueError("Evaluation families must be new")
    policy = base.read("policy.json")
    groups, counts = {}, {}
    for arm in ARMS:
        rows = [trial(c, data["sources"], arm, policy["threshold"]) for c in data["cases"]]
        for row in rows:
            row.update(base.judge(row, gold[row["case"]], data["sources"]))
        clean = [r for r in rows if gold[r["case"]]["clean"]]
        groups[arm] = rows
        counts[arm] = {**base.summarize(rows), "clean_requests": len(clean),
                       "clean_lookups": sum(len(r["lookups"]) for r in clean),
                       "clean_deferrals": sum(r["action"] == "defer" for r in clean)}
    return {"protocol": "0.3.0", "dataset": data["dataset"], "model": None,
            "settings": {"backend": "deterministic controlled-English extractors",
                         "policy": "scope-currency-0.3.0", "baseline_policy": policy},
            "code_sha": base.git("log", "-1", "--format=%H", "--", *INPUTS),
            "sha256": {p: hashlib.sha256((base.ROOT / p).read_bytes()).hexdigest() for p in INPUTS},
            "counts": counts, "matched_errors": base.matched(groups), "outcomes": groups}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    result = run()
    if args.verify:
        if result != read("result.json"):
            sys.exit("v0.3 archive mismatch")
        print(json.dumps({k: result[k] for k in ("counts", "matched_errors")}, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))

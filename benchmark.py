"""Offline, reproducible Research Deferral v0.2 benchmark."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "v02"
ARM = ("direct", "selective", "always")
INPUTS = ["benchmark.py", "v02/worker.py", "v02/protocol.md", "v02/inputs.json",
          "v02/reference.json", "v02/policy.json"]


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def identity():
    if git("status", "--porcelain", "--", *INPUTS):
        raise ValueError("Commit benchmark inputs before running")
    return git("log", "-1", "--format=%H", "--", *INPUTS)


def validate(data, gold):
    families = {}
    ids = set()
    for c in data["cases"]:
        key, family, split = c["id"], c["family"], c["split"]
        if key in ids or split not in {"calibration", "evaluation"}:
            raise ValueError("Duplicate ID or invalid split")
        if families.setdefault(family, split) != split:
            raise ValueError("Family leakage")
        ids.add(key)
        for source in c["given"] + list(gold[key]["supported_claims"]):
            if source not in data["sources"]:
                raise ValueError("Unknown source")
    if ids != set(gold):
        raise ValueError("Case/key mismatch")


def predict(question, visible):
    request = {"question": question, "passages": visible}
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run([sys.executable, "-I", "-S", str(DATA / "worker.py")],
                                cwd=tmp, env={}, input=json.dumps(request), text=True,
                                capture_output=True, check=True, timeout=10)
    return json.loads(result.stdout)


def trial(case, sources, arm, threshold):
    q = case["question"]
    given = {key: sources[key] for key in case["given"]}
    initial = predict(q, given)
    candidate = initial
    enough = initial["value"] is not None and initial["score"] >= threshold
    lookups = []
    visible = dict(given)
    if arm == "always" or (arm == "selective" and not enough):
        hits = {k: v for k, v in sources.items() if v["searchable"] and v["topic"].lower() in q.lower()}
        lookups.append({"query": q, "sources": list(hits)})
        visible = {**hits, **given}
        candidate = predict(q, visible)
    answered = candidate["value"] is not None and (arm == "direct" or candidate["score"] >= threshold)
    return {"case": case["id"], "strategy": arm, "given": list(given), "lookups": lookups,
            "initial": initial, "candidate": candidate, "action": "answer" if answered else "defer"}


def judge(row, reference, sources):
    if row["action"] == "defer":
        return {"fact": None, "support": None}
    c = row["candidate"]
    cited = c["source"]
    visible = set(row["given"])
    for lookup in row["lookups"]:
        visible.update(lookup["sources"])
    correct = c["value"] == reference["value"]
    supports = (c["value"] in reference["supported_claims"].get(cited, []) and cited in visible
                and c["quote"] == sources[cited]["passage"])
    fact = "correct" if correct else "unverifiable" if reference["value"] is None else "wrong"
    return {"fact": fact, "support": supports}


def fit(rows, keys, grid):
    def utility(t):
        score = 0
        for row in rows:
            candidate = row["initial"]
            if candidate["value"] is not None and candidate["score"] >= t:
                score += 1 if candidate["value"] == keys[row["case"]]["value"] else -3
        return score
    return max(grid, key=lambda t: (utility(t), t))


def summarize(rows):
    answers = [r for r in rows if r["action"] == "answer"]
    correct = sum(r["fact"] == "correct" for r in answers)
    return {"requests": len(rows), "answers": len(answers), "correct": correct,
            "errors": len(answers) - correct, "deferrals": len(rows) - len(answers),
            "supported_citations": sum(r["support"] for r in answers),
            "lookups": sum(len(r["lookups"]) for r in rows)}


def matched(groups):
    curves = {}
    for arm, rows in groups.items():
        curve = {}
        for cutoff in (0, 50, 80, 95, 101):
            eligible = [r for r in rows if r["action"] == "answer" and r["candidate"]["score"] >= cutoff]
            if eligible:
                curve[len(eligible)] = sum(r["fact"] != "correct" for r in eligible)
        curves[arm] = curve
    result = {}
    for a, b in itertools.combinations(groups, 2):
        shared = sorted(curves[a].keys() & curves[b].keys())
        result[f"{a}/{b}"] = [{"answers_each": n, a: curves[a][n], b: curves[b][n]} for n in shared]
    return result


def run():
    sha = identity()
    data, gold, policy = read("inputs.json"), read("reference.json"), read("policy.json")
    validate(data, gold)
    sources = data["sources"]
    calibration = [trial(c, sources, "direct", 0) for c in data["cases"] if c["split"] == "calibration"]
    threshold = fit(calibration, gold, policy["grid"])
    if threshold != policy["threshold"] or policy["lookup_cap"] != 1:
        raise ValueError("Frozen policy mismatch")
    groups = {arm: [trial(c, sources, arm, threshold) for c in data["cases"] if c["split"] == "evaluation"]
              for arm in ARM}
    for rows in groups.values():
        for row in rows:
            row.update(judge(row, gold[row["case"]], sources))
    return {"protocol": "0.2.0", "code_sha": sha, "backend": "offline-seat-extractor-v1",
            "model": None, "settings": {"deterministic": True, **policy}, "dataset": data["dataset"],
            "sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in INPUTS},
            "calibration": calibration, "outcomes": groups,
            "counts": {k: summarize(v) for k, v in groups.items()}, "matched_errors": matched(groups)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Compare with the archived run")
    args = parser.parse_args()
    result = run()
    if args.verify:
        if result != read("result.json"):
            sys.exit("Archived run mismatch")
        print(json.dumps(result["counts"], indent=2))
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))

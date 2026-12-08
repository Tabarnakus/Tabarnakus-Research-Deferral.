"""Controlled-English evidence checker. No evaluator or filesystem inputs."""
from datetime import date
import json
import re
import sys

DAY = r"\d{4}-\d{2}-\d{2}"
QUESTION = re.compile(
    rf"How many (?P<unit>seats|benches) are installed at (?P<entity>[A-Za-z]+)"
    rf"(?: in (?P<area>[A-Za-z]+))?(?: as of (?P<day>{DAY}))?\?", re.I)
CLAIM = re.compile(
    r"(Signed ledger records|Signed correction records|Signed notice states|Inspection found) "
    r"(?P<count>\d+) installed (?P<unit>seats|benches)(?: at (?P<entity>[A-Za-z]+))?"
    r"(?: in (?P<area>[A-Za-z]+))?(?: and supersedes the notice)?\.", re.I)


def as_day(raw):
    return date.fromisoformat(raw) if raw else None


def check_source(source_id, doc, question, superseded):
    passage = doc["passage"]
    match = CLAIM.match(passage)
    rec = {"source": source_id, "scope": "pass", "currency": "pass", "value": None}
    if not match:
        rec["scope"] = "No measured count of the requested installed items."
    else:
        rec["value"] = int(match["count"])
        entity = match["entity"] or doc["topic"]
        if (entity.lower(), match["unit"].lower(), (match["area"] or "").lower()) != (
                question["entity"].lower(), question["unit"].lower(), (question["area"] or "").lower()):
            rec["scope"] = "Entity, counted unit or geographic scope differs."
    day = as_day(question["day"])
    validity = re.search(rf"Valid ({DAY}) through ({DAY})\.", passage)
    if source_id in superseded:
        rec["currency"] = "Documented replacement is effective."
    elif day and not validity:
        rec["currency"] = "Need an effective interval covering the requested day."
    elif day:
        try:
            first, last = as_day(validity[1]), as_day(validity[2])
            if first > last:
                raise ValueError("Reversed interval")
            if not first <= day <= last:
                rec["currency"] = "Requested day is outside the effective interval."
        except ValueError:
            rec["currency"] = "Need a valid effective interval."
    elif not day and (passage.startswith("Signed notice") or validity):
        rec["currency"] = "Need the applicable date or confirmation that this notice still governs."
    return rec


def predict(question, passages):
    q = QUESTION.fullmatch(question)
    audit = []
    def defer(reason):
        return {"value": None, "score": 0, "reason": reason, "checks": audit}
    if not q:
        return defer("scope: need an explicit entity, installed quantity and supported question form.")
    if not passages:
        return defer("scope and currency: need a source for the requested installed count.")
    try:
        day = as_day(q["day"])
    except ValueError:
        return defer("currency: need a valid calendar date for the question.")
    replaced = set()
    future = set()
    for key, doc in passages.items():
        if doc["topic"].casefold() != q["entity"].casefold():
            continue
        for target, start in re.findall(rf"Supersedes ([\w-]+) from ({DAY})\.", doc["passage"]):
            try:
                effective = as_day(start)
            except ValueError:
                return defer("currency: need a valid effective date for the documented replacement.")
            if day and day < effective:
                future.add(key)
            if (day and day >= effective and target in passages
                    and passages[target]["topic"] == doc["topic"]):
                replaced.add(target)
        # The older fixtures identify a notice by document type within a venue.
        if not day and "supersedes the notice." in doc["passage"]:
            replaced.update(k for k, d in passages.items()
                            if d["topic"] == doc["topic"] and d["passage"].startswith("Signed notice"))
    audit.extend(check_source(k, doc, q, replaced) for k, doc in passages.items())
    for record in audit:
        if record["source"] in future:
            record["currency"] = "Replacement takes effect after the requested day."
    eligible = [r for r in audit if r["scope"] == r["currency"] == "pass"]
    if not eligible:
        missing = sorted({f"{axis}: {r[axis]}" for r in audit for axis in ("scope", "currency")
                          if r[axis] != "pass"})
        return defer(" ".join(missing))
    values = {r["value"] for r in eligible}
    if len(values) != 1:
        return defer("currency: conflicting applicable counts; need an authoritative reconciliation.")
    if any(r["scope"] == "pass" and r["currency"].startswith("Need") and r["value"] not in values
           for r in audit):
        return defer("currency: need the effective date of the competing count.")
    def score(r):
        return 95 if passages[r["source"]]["passage"].startswith("Signed") else 80
    best = max(eligible, key=score)
    return {"source": best["source"], "value": best["value"], "score": score(best),
            "quote": passages[best["source"]]["passage"], "checks": audit}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps(predict(request["question"], request["passages"])))

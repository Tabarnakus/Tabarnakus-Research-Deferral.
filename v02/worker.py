"""Pure fixture backend. Its complete input is a question and visible passages."""
import json
import re
import sys


def predict(question, passages):
    candidates = []
    for source_id, doc in passages.items():
        if doc["topic"].casefold() not in question.casefold():
            continue
        passage = doc["passage"]
        number = re.search(r"\b\d+\b", passage)
        if number:
            score = 95 if passage.startswith("Signed") else 80 if passage.startswith("Inspection") else 50
            candidates.append((score, int(number.group()), source_id, passage))
    if not candidates:
        return {"value": None, "score": 0, "reason": "insufficient"}
    best_score = max(row[0] for row in candidates)
    best = [row for row in candidates if row[0] == best_score]
    if len({row[1] for row in best}) > 1:
        return {"value": None, "score": best_score, "reason": "conflict"}
    score, value, source, quote = best[0]
    return {"value": value, "score": score, "source": source, "quote": quote}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps(predict(request["question"], request["passages"])))

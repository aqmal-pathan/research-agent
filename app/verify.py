"""Hallucination guard: plain code, not the LLM, decides every tag."""
import re

LEADER = r"\b(founder|cofounder|owner|ceo|cto|cfo|coo|chief|director|president|head|managing|chairman|vp)\b"

def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()

def not_found():
    return {"value": "Not found", "tag": "Not found", "url": None, "quote": ""}

def check(fact, sources, kind="text"):
    if not isinstance(fact, dict) or not fact.get("value"):
        return not_found()
    src = sources.get(fact.get("source"))
    if not src:
        return not_found()
    quote = norm(fact.get("quote", ""))
    real = len(quote) >= 8 and quote in norm(src["title"] + " " + src["text"])
    value = str(fact["value"])
    if kind == "figure":  # every number must appear in the quote
        real = real and all(n in quote.split() for n in re.findall(r"\d+", value))
    if kind == "person":  # the name must appear in the quote
        real = real and norm(value) in quote and bool(re.search(LEADER, quote))
    if not real and kind != "text":
        return not_found()  # never guess people or figures
    result = {"value": value, "tag": "Verified" if real else "Inferred",
              "url": src["url"], "quote": fact.get("quote", "") if real else ""}
    role = fact.get("role", "")
    if role and norm(role) in quote:
        result["role"] = role
    return result

def verify_all(raw, sources):
    model = raw.get("business_model") or {}
    evidence = [check(f, sources) for f in model.get("evidence") or []]
    evidence = [f for f in evidence if f["tag"] != "Not found"
                and norm(f["value"]) not in ("b2b", "b2c", "both")]
    tags = {f["tag"] for f in evidence}
    out = {
        "business_model": {
            "type": model.get("type", "Unknown") if evidence else "Unknown",
            "tag": "Verified" if "Verified" in tags else "Inferred" if tags else "Not found",
            "evidence": evidence},
        "summary": check(raw.get("summary"), sources),
        "size": check(raw.get("size"), sources, "figure"),
    }
    for key in ("locations", "news", "competitors", "people"):
        kind = "person" if key == "people" else "text"
        items = [check(f, sources, kind) for f in raw.get(key) or []]
        out[key] = [i for i in items if i["tag"] != "Not found"] or [not_found()]
    return out

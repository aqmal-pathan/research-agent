import hashlib
import hmac
import os
import httpx

def send(to, body):
    token = os.getenv("WA_TOKEN")
    phone_id = os.getenv("WA_PHONE_ID")
    simulate = os.getenv("WA_SIMULATE", "").lower() == "true"

    if simulate or not token or not phone_id:
        return False

    url = (f"https://graph.facebook.com/{os.getenv('GRAPH_VERSION', 'v25.0')}/"
           f"{phone_id}/messages")
    r = httpx.post(
        url,
        headers={"Authorization": f"Bearer {token}"},
        json={
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": body[:4096]},
        },
        timeout=30,
    )
    if r.is_error:
        raise RuntimeError(r.text)
    return True
def summary(b):
    lines = [f"*{b['company']}* ({b['business_model']['type']}, {b['business_model']['tag']})",
             f"{b['summary']['value']} [{b['summary']['tag']}]", "", "*Ask them:*"]
    lines += [f"- {q}" for q in b["meeting_prep"].get("questions", [])]
    lines += ["", f"Source: {b['summary']['url'] or 'Not found'}"]
    return "\n".join(lines)

def valid_signature(raw, header):
    secret = os.getenv("WA_APP_SECRET")
    if not secret:
        return True  # local testing only; set the secret when deployed
    expected = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header or "")

def messages(payload):
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []):
                if m.get("type") == "text":
                    yield m["id"], m["from"], m["text"]["body"]

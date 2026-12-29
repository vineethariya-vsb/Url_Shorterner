import base64, json, os, re, secrets, string, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import chat
from storage import get_storage

ALPHABET = string.ascii_letters + string.digits
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{3,30}$")
RESERVED = {"api", "favicon.ico"}
store = get_storage()


def reply(status, body, content_type="application/json", headers=None):
    if content_type == "application/json":
        body = json.dumps(body)
    return {"statusCode": status,
            "headers": {"Content-Type": content_type, "Cache-Control": "no-store", **(headers or {})},
            "body": body}


def is_expired(link):
    return bool(link.get("expires_at")) and int(link["expires_at"]) <= time.time()


def create_link(event):
    try:
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode()
        data = json.loads(raw)
        url = str(data.get("url", "")).strip()
        alias = str(data.get("alias") or "").strip()
        days = int(data.get("expires_in_days") or 0)
        parsed = urlparse(url)
    except (ValueError, TypeError, AttributeError):
        return reply(400, {"error": "Invalid request"})

    if parsed.scheme not in ("http", "https") or not parsed.netloc or len(url) > 2048:
        return reply(400, {"error": "Enter a full http:// or https:// URL"})
    if alias and (not ALIAS_RE.match(alias) or alias.lower() in RESERVED):
        return reply(400, {"error": "Alias must be 3-30 letters, numbers, - or _"})
    if not 0 <= days <= 365:
        return reply(400, {"error": "Expiry must be 0-365 days"})

    now = int(time.time())
    for _ in range(5):
        code = alias or "".join(secrets.choice(ALPHABET) for _ in range(6))
        item = {"code": code, "url": url, "created_at": now}
        if days:
            item["expires_at"] = now + days * 86400
        if store.put_link(item):
            return reply(201, item)
        if alias:
            return reply(409, {"error": "That alias is already taken"})
    return reply(500, {"error": "Could not generate a code, try again"})


def device_type(user_agent):
    ua = user_agent.lower()
    if any(w in ua for w in ("bot", "crawler", "spider")):
        return "Bot"
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua):
        return "Tablet"
    if "mobi" in ua or "iphone" in ua:
        return "Mobile"
    return "Desktop"


def redirect(event, code):
    link = store.get_link(code)
    if not link or is_expired(link):
        return reply(404, {"error": "Link not found or expired"})
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    store.add_click(code, {
        "time": datetime.now(timezone.utc).isoformat(),
        "device": device_type(headers.get("user-agent", "")),
        "country": headers.get("cloudfront-viewer-country", "Unknown"),
    })
    # 302 (not 301) so browsers ask us every time and each click is counted
    return reply(302, "", "text/plain", {"Location": link["url"]})


def stats(code):
    link = store.get_link(code)
    if not link or is_expired(link):
        return reply(404, {"error": "Link not found or expired"})
    clicks = store.get_clicks(code)
    result = {"code": code, "url": link["url"], "total": len(clicks),
              "by_date": {}, "by_device": {}, "by_country": {}}
    for c in clicks:
        for group, key in (("by_date", c["time"][:10]), ("by_device", c["device"]),
                           ("by_country", c["country"])):
            result[group][key] = result[group].get(key, 0) + 1
    return reply(200, result)


def chat_reply(event):
    try:
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode()
        question = str(json.loads(raw).get("question", "")).strip()
    except (ValueError, TypeError, AttributeError):
        return reply(400, {"error": "Invalid request"})
    if not 0 < len(question) <= 300:
        return reply(400, {"error": "Ask a question of up to 300 characters"})
    return reply(200, chat.answer(question))


def handler(event, context=None):
    method = event["requestContext"]["http"]["method"]
    path = event.get("rawPath", "/")
    if method == "GET" and path == "/":
        page = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")
        return reply(200, page, "text/html; charset=utf-8")
    if method == "POST" and path == "/api/links":
        return create_link(event)
    if method == "POST" and path == "/api/chat":
        return chat_reply(event)
    if method == "GET" and path.startswith("/api/stats/"):
        return stats(path.rsplit("/", 1)[1])
    if method == "GET" and ALIAS_RE.match(path[1:]):
        return redirect(event, path[1:])
    return reply(404, {"error": "Not found"})

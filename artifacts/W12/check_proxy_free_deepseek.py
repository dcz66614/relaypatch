#!/usr/bin/env python3
"""One-off verification: is the free DeepSeek route on Sam's WorkBuddy
reverse proxy (100.94.215.83:5390, via the 3130 tunnel proxy) usable
right now? Reads the WorkBuddy relay key from
~/workspace/user/files/workbuddy__key.txt (stripped of CR/LF; the key
itself is never printed, logged, or written anywhere).

Checks, in order:
  1. GET /health (no auth) — proves Sam's PC + relay are up.
  2. GET /v1/models (Bearer key) — full model list; is the bare id
     `deepseek-v4.1-flash` listed? Is `opencode/deepseek-v4.1-flash-free`?
  3. One minimal real chat completion with the bare id
     `deepseek-v4.1-flash` (tiny prompt, max_tokens 16): status,
     returned model, usage tokens, latency, and any credit field.
     If the bare id fails, one minimal call with
     `opencode/deepseek-v4.1-flash-free` instead.
Results go to artifacts/W12/proxy_check.json (no key material).
"""
import json
import os
import time
import urllib.request
from pathlib import Path

RELAY = "http://100.94.215.83:5390"
KEY_FILE = Path.home() / "workspace" / "user" / "files" / "workbuddy__key.txt"
OUT = Path(__file__).resolve().parent / "proxy_check.json"
BARE_ID = "deepseek-v4.1-flash"
OPENCODE_FREE_ID = "opencode/deepseek-v4.1-flash-free"


def tunnel_proxy() -> str:
    https_proxy = os.environ["HTTPS_PROXY"]  # ...:3128
    return https_proxy.rsplit(":", 1)[0] + ":3130"


def opener():
    proxy = urllib.request.ProxyHandler({"http": tunnel_proxy(),
                                         "https": tunnel_proxy()})
    return urllib.request.build_opener(proxy)


def get(op, path, key=None, timeout=30):
    req = urllib.request.Request(RELAY + path, method="GET")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    t0 = time.perf_counter()
    with op.open(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
    return resp.status, body, round(time.perf_counter() - t0, 3)


def post_chat(op, key, model, timeout=120):
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
        "max_tokens": 16,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(RELAY + "/v1/chat/completions", data=payload,
                                 method="POST")
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Content-Type", "application/json")
    t0 = time.perf_counter()
    try:
        with op.open(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            status = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8")
        status = exc.code
    return status, body, round(time.perf_counter() - t0, 3)


def main():
    key = KEY_FILE.read_text(encoding="utf-8").strip().replace("\r", "").replace("\n", "")
    assert len(key) == 64, f"workbuddy key length {len(key)}, expected 64"
    op = opener()
    result = {"checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                              time.gmtime())}
    status, body, latency = get(op, "/health")
    result["health"] = {"status": status, "latency_s": latency, "body": body[:300]}
    print("health:", status, body[:200])
    status, body, latency = get(op, "/v1/models", key=key)
    models = json.loads(body)
    ids = [m.get("id") for m in models.get("data", [])]
    result["models"] = {"status": status, "latency_s": latency,
                        "count": len(ids), "ids": ids,
                        "bare_id_listed": BARE_ID in ids,
                        "opencode_free_listed": OPENCODE_FREE_ID in ids}
    print(f"models: {status}, count={len(ids)}, bare listed={BARE_ID in ids}, "
          f"opencode-free listed={OPENCODE_FREE_ID in ids}")
    for model in (BARE_ID, OPENCODE_FREE_ID):
        status, body, latency = post_chat(op, key, model)
        entry = {"status": status, "latency_s": latency, "body": body[:2000]}
        try:
            doc = json.loads(body)
            entry["returned_model"] = doc.get("model")
            entry["usage"] = doc.get("usage")
            entry["choices_text"] = [c.get("message", {}).get("content")
                                     for c in doc.get("choices", [])]
            entry["credit"] = doc.get("credit", doc.get("usage", {}).get("credit")
                              if isinstance(doc.get("usage"), dict) else None)
        except (ValueError, AttributeError):
            pass
        result["call_" + model.replace("/", "_")] = entry
        print(f"call {model}: {status} in {latency}s: {body[:300]}")
        if status == 200:
            break
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

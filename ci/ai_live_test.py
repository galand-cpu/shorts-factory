"""TEMPORARY: what GitHub Models really answers inside Actions (removed before merge)."""
import json, os, urllib.request, urllib.error
tok = os.environ["GITHUB_TOKEN"]
for hdrs in ({}, {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}):
    body = json.dumps({"model": "deepseek/deepseek-v3-0324", "messages": [{"role": "user", "content": "Reply with JSON {\"a\": 1}"}], "max_tokens": 2000}).encode()
    req = urllib.request.Request("https://models.github.ai/inference/chat/completions", data=body, method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}", **hdrs})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read()
            print("RESULT headers", hdrs, "->", r.status, dict(r.headers).get("Content-Type"), dict(r.headers).get("Content-Encoding"), len(raw), repr(raw[:300]), flush=True)
    except urllib.error.HTTPError as e:
        print("RESULT headers", hdrs, "-> HTTP", e.code, repr(e.read()[:300]), flush=True)

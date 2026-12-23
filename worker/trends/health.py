"""Daily key check: no key is assumed to last forever.

For every page: is the Meta Page key alive, when does it (and its data access) expire, which permissions are missing;
does the Instagram posting key still answer; does a YouTube login still refresh. Problems go into the reports and,
once a day, to the owner's phone (existing free ntfy notifications). Nothing here changes a key.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from urllib.parse import urlencode

from . import net
from .pages import DATA

NEED = {"instagram_basic": "read our Instagram account", "instagram_content_publish": "post Reels",
        "pages_read_engagement": "read Page data", "instagram_manage_insights": "competitor research (Business Discovery)"}
WARN_DAYS = 14


def _days(ts) -> int | None:
    if not ts:
        return None
    return (datetime.fromtimestamp(int(ts), timezone.utc).date() - date.today()).days


def meta(brand: str) -> dict:
    sfx = "" if brand == "ntm" else f"_{brand.upper()}"
    tok, uid = os.environ.get(f"FB_PAGE_TOKEN{sfx}", "").strip(), os.environ.get(f"IG_USER_ID{sfx}", "").strip()
    out = {"page_key": "missing" if not tok else "?", "problems": []}
    if not tok:
        out["problems"].append("Meta Page key missing (save-meta-token.ps1)")
        return out
    try:
        d = net.get("https://graph.facebook.com/v22.0/debug_token?" + urlencode({"input_token": tok, "access_token": tok}))["data"]
    except Exception as e:  # noqa: BLE001
        out["page_key"] = "error"
        out["problems"].append(f"Meta Page key could not be checked ({type(e).__name__}) - it may have been revoked")
        return out
    out["page_key"] = "valid" if d.get("is_valid") else "INVALID"
    exp, data_exp = _days(d.get("expires_at")), _days(d.get("data_access_expires_at"))
    out.update(expires_in_days=exp if d.get("expires_at") else "never", data_access_expires_in_days=data_exp, scopes=d.get("scopes", []))
    if not d.get("is_valid"):
        out["problems"].append("Meta Page key is no longer valid: re-issue it (save-meta-token.ps1)")
    if exp is not None and exp <= WARN_DAYS:
        out["problems"].append(f"Meta Page key expires in {exp} days")
    if data_exp is not None and data_exp <= WARN_DAYS:
        out["problems"].append(f"Meta data access expires in {data_exp} days: open the app once / re-issue the key to renew it")
    for s, why in NEED.items():
        if s not in out["scopes"]:
            out["problems"].append(f"missing permission {s} ({why})")
    if uid:
        try:
            net.get(f"https://graph.facebook.com/v22.0/{uid}?" + urlencode({"fields": "id,username", "access_token": os.environ.get(f"IG_TOKEN{sfx}", tok)}))
            out["posting_key"] = "answers"
        except Exception as e:  # noqa: BLE001
            out["posting_key"] = "error"
            out["problems"].append(f"Instagram posting key does not answer ({type(e).__name__})")
    return out


def youtube_login() -> dict:
    try:
        from worker import youtube
    except Exception as e:  # noqa: BLE001
        return {"youtube": f"not loaded ({type(e).__name__})"}
    out = {}
    for b in ("ntm", "cpf", "mot", "lab", "tmrw"):
        try:
            out[b] = "ok" if youtube._creds(b).valid else "not valid"
        except Exception as e:  # noqa: BLE001
            out[b] = f"error: {type(e).__name__}"
    return out


def check(pages: list[str], notify: bool = True) -> dict:
    rep = {"date": date.today().isoformat(), "meta": {p: meta(p) for p in pages}, "youtube_logins": youtube_login()}
    probs = [f"{p}: {x}" for p, m in rep["meta"].items() for x in m["problems"]] + [f"YouTube {b}: {v}" for b, v in rep["youtube_logins"].items() if v != "ok" and not str(v).startswith("error: NotConnected")]
    rep["problems"] = probs
    f = DATA / "health.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    if notify and probs and old.get("notified") != rep["date"]:
        try:
            from worker import notify as nt
            nt.send("Trend research: keys need attention", "\n".join(probs)[:900], tags="key")
            rep["notified"] = rep["date"]
            f.write_text(json.dumps(rep, indent=1), encoding="utf-8")
        except Exception:  # noqa: BLE001 - the report still shows it
            pass
    return rep

"""Generic CanPolymer Short template for HyperFrames.

build_project(script, timing, narration_wav, out_dir) writes a complete HyperFrames
project (index.html + compositions/) for a 1080x1920 Short. Each script line has a
`scene` dict with a `type`; visuals and captions are timed from the narration timing.

Scene types: hook, compare, stat, chips, codes, big, end.

Brands: "cpf" (CanPolymer, default) and "ntm" (Notice the Mind). The brand sets the
colours, the corner bug, the background and the end card.
"""
from __future__ import annotations

import base64
import html
import json
import random
import re
import shutil
from pathlib import Path

from . import sticks

import os

# NTM stick-figure scenes; switch on with NTM_STICKS=1 in config/secrets/worker.env
# (read when each video is built, after the worker has loaded its env file)

W, H = 1080, 1920
BRAND_DIR = Path(__file__).resolve().parent.parent / "brand"

BRANDS = {
    "cpf": {"ground": "#0B1F3A", "ink": "#F4F7FB", "accent": "#2F80ED", "pp": "#F2A541", "pe": "#2EC4B6",
            "muted": "#9FB3C8", "cap_bg": "rgba(6,18,36,0.82)", "glow": "47,128,237"},
    "ntm": {"ground": "#0B0E22", "ink": "#F2F1FF", "accent": "#F5C26B", "pp": "#B9ADFF", "pe": "#F5C26B",
            "muted": "#A9ADD6", "cap_bg": "rgba(11,14,34,0.86)", "glow": "185,173,255"},
}
_brand = "cpf"  # set by build_project; read by the brand-specific renderers below


def _logo_uri() -> str:
    """Notice the Mind logo as a data URI, so it renders inside any sub-composition."""
    p = BRAND_DIR / "ntm" / "logo-360.png"
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode() if p.exists() else ""


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


# ------------------------------------------------------------------ captions
def caption_chunks(show: str, max_words: int = 5) -> list[str]:
    """Split on-screen text into short caption chunks, breaking after punctuation."""
    words = show.split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 2 and w[-1] in ".,?!:;"):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) == 1:
            chunks[-1] += " " + cur[0]
        else:
            chunks.append(" ".join(cur))
    return chunks


def chunk_times(line: dict, timing_line: dict) -> list[tuple[str, float, float]]:
    chunks = caption_chunks(line["show"])
    weights = [len(c.split()) + (0.6 if c[-1] in ".?!" else 0.0) for c in chunks]
    total_w = sum(weights) or 1
    t, out = timing_line["start"], []
    for c, w in zip(chunks, weights):
        d = timing_line["duration"] * w / total_w
        out.append((c, round(t, 3), round(t + d, 3)))
        t += d
    return out


# ------------------------------------------------------------------ shared css
BASE_CSS = """
    #root { position: absolute; inset: 0; overflow: hidden; font-family: var(--font-body); color: var(--ink); }
    .h-title { font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.02em; line-height: 0.98; }
    .chip { display: inline-block; padding: 18px 30px; margin: 10px; border-radius: 999px; font-weight: 700;
            font-size: 40px; background: rgba(255,255,255,0.08); border: 2px solid rgba(255,255,255,0.18); }
    .pellet { position: absolute; width: 52px; height: 36px; border-radius: 50%; background: #dfe6ed;
              box-shadow: inset -8px -8px 0 rgba(150,165,180,0.55), inset 6px 6px 0 rgba(255,255,255,0.85),
                          0 6px 14px rgba(0,0,0,0.35); }
    .center { position: absolute; left: 0; width: 1080px; text-align: center; }
"""


def fit_size(text: str, base: int, max_chars: int) -> int:
    """Shrink display text so long headlines stay inside the 90% safe area."""
    n = len(text)
    return base if n <= max_chars else max(56, int(base * max_chars / n))


def appear(sel: str, t: float, kind: str = "rise") -> str:
    if kind == "blur":
        return (f'tl.fromTo("{sel}", {{ opacity: 0, filter: "blur(10px)" }}, '
                f'{{ opacity: 1, filter: "blur(0px)", duration: 0.18, ease: "power4.out" }}, {t:.3f});')
    if kind == "pop":
        return (f'tl.fromTo("{sel}", {{ opacity: 0, scale: 0.8 }}, '
                f'{{ opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.7)" }}, {t:.3f});')
    return (f'tl.fromTo("{sel}", {{ opacity: 0, y: 30 }}, '
            f'{{ opacity: 1, y: 0, duration: 0.4, ease: "power3.out" }}, {t:.3f});')


def cue(dur: float, frac: float) -> float:
    """A cue point at a fraction of the scene, kept inside the scene."""
    return round(max(0.15, min(dur - 0.6, dur * frac)), 3)


# ------------------------------------------------------------------ scene renderers
def scene_hook(sid, sc, dur):
    left, right = esc(sc.get("left", "")), esc(sc.get("right", ""))
    sub = esc(sc.get("sub", ""))
    rnd = random.Random(sid)
    pel = []
    for side, cx in (("l", 300), ("r", 780)):
        for _ in range(14):
            x = cx + rnd.uniform(-150, 150)
            y = 800 + rnd.uniform(-70, 70) + abs(x - cx) * 0.25
            pel.append(f'<div class="pellet {sid}-p" style="left:{x-26:.0f}px; top:{y-18:.0f}px; rotate:{rnd.uniform(-40,40):.0f}deg;"></div>')
    # 190px fits "PP or PE?"; longer names (HDPE, HOMO...) shrink so the line stays inside the safe area.
    size = min(190, int(190 * 5 / max(5, len(sc.get("left", "")) + len(sc.get("right", "")) + 1)))
    body = f"""
      <div id="{sid}-title" class="h-title center" style="top:300px; font-size:{size}px;">
        <span style="color:var(--pp);">{left}</span>
        <span style="font-size:100px; color:var(--muted);">or</span>
        <span style="color:var(--pe);">{right}?</span>
      </div>
      {''.join(pel)}
      <div id="{sid}-sub" class="center" style="top:1000px; font-size:48px; font-weight:800;">{sub}</div>"""
    js = [
        f'tl.fromTo("#{sid}-title", {{ scale: 1.08 }}, {{ scale: 1, duration: 0.5, ease: "expo.out" }}, 0);',
        f'tl.fromTo(".{sid}-p", {{ y: -620, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.55, ease: "power3.out", stagger: 0.03 }}, 0.35);',
        appear(f"#{sid}-sub", cue(dur, 0.55), "blur"),
    ]
    return body, js


def scene_compare(sid, sc, dur):
    title = esc(sc.get("title", ""))
    unit = esc(sc.get("unit", ""))
    L, R = sc.get("left", {}), sc.get("right", {})
    body = f"""
      <div id="{sid}-title" class="h-title center" style="top:300px; font-size:{fit_size(title, 120, 16)}px;">{title}</div>
      <div id="{sid}-l" style="position:absolute; left:90px; top:560px; width:430px; padding:40px 20px; border-radius:28px;
           background:rgba(255,255,255,0.06); border:3px solid var(--pp); text-align:center;">
        <div class="h-title" style="font-size:80px; color:var(--pp);">{esc(L.get('label',''))}</div>
        <div style="font-size:64px; font-weight:800; margin-top:16px;">{esc(L.get('value',''))}</div>
        <div style="font-size:36px; color:var(--muted); margin-top:6px;">{unit}</div>
      </div>
      <div id="{sid}-r" style="position:absolute; left:560px; top:560px; width:430px; padding:40px 20px; border-radius:28px;
           background:rgba(255,255,255,0.06); border:3px solid var(--pe); text-align:center;">
        <div class="h-title" style="font-size:80px; color:var(--pe);">{esc(R.get('label',''))}</div>
        <div style="font-size:64px; font-weight:800; margin-top:16px;">{esc(R.get('value',''))}</div>
        <div style="font-size:36px; color:var(--muted); margin-top:6px;">{unit}</div>
      </div>"""
    note = sc.get("note")
    js = [appear(f"#{sid}-title", 0.2, "blur"), appear(f"#{sid}-l", cue(dur, 0.25)), appear(f"#{sid}-r", cue(dur, 0.55))]
    if note:
        body += f'\n      <div id="{sid}-note" class="center" style="top:930px; font-size:42px; color:var(--muted); font-weight:700;">{esc(note)}</div>'
        js.append(appear(f"#{sid}-note", cue(dur, 0.75), "blur"))
    return body, js


def scene_stat(sid, sc, dur):
    kicker, head = esc(sc.get("kicker", "")), esc(sc.get("headline", ""))
    value, note = esc(sc.get("value", "")), esc(sc.get("note", ""))
    color = "var(--pe)" if sc.get("side") == "right" else "var(--pp)"
    body = f"""
      <div id="{sid}-k" class="h-title center" style="top:270px; font-size:62px; color:{color};">{kicker}</div>
      <div id="{sid}-h" class="h-title center" style="top:360px; font-size:{fit_size(head, 96, 20)}px;">{head}</div>
      <div id="{sid}-bar" style="position:absolute; left:140px; top:620px; width:800px; height:24px; border-radius:12px;
           background:{color}; transform-origin:0 50%;"></div>
      <div id="{sid}-v" class="h-title center" style="top:690px; font-size:{fit_size(value, 170, 8)}px; color:{color};">{value}</div>
      <div id="{sid}-n" class="center" style="top:900px; font-size:42px; color:var(--muted);">{note}</div>"""
    js = [appear(f"#{sid}-k", 0.15, "blur"), appear(f"#{sid}-h", 0.3, "blur"),
          f'tl.fromTo("#{sid}-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 1.2, ease: "power2.out" }}, {cue(dur, 0.3)});',
          appear(f"#{sid}-v", cue(dur, 0.35), "pop"), appear(f"#{sid}-n", cue(dur, 0.5), "blur")]
    return body, js


def scene_chips(sid, sc, dur):
    kicker, head = esc(sc.get("kicker", "")), esc(sc.get("headline", ""))
    chips = sc.get("chips", [])[:6]
    color = "var(--pe)" if sc.get("side") == "right" else "var(--pp)"
    chip_html = "".join(f'<span id="{sid}-c{i}" class="chip">{esc(c)}</span>' for i, c in enumerate(chips))
    body = f"""
      <div id="{sid}-k" class="h-title center" style="top:270px; font-size:62px; color:{color};">{kicker}</div>
      <div id="{sid}-h" class="h-title center" style="top:360px; font-size:{fit_size(head, 96, 20)}px;">{head}</div>
      <div id="{sid}-chips" style="position:absolute; left:60px; top:620px; width:960px; text-align:center;">{chip_html}</div>"""
    js = [appear(f"#{sid}-k", 0.15, "blur"), appear(f"#{sid}-h", 0.3, "blur")]
    for i in range(len(chips)):
        js.append(appear(f"#{sid}-c{i}", cue(dur, 0.3 + 0.55 * i / max(1, len(chips))), "pop"))
    return body, js


def scene_codes(sid, sc, dur):
    title = esc(sc.get("title", "Recycling codes"))
    items = sc.get("items", [])[:3]
    colors = ["#F2A541", "#2EC4B6", "#7FD8F2"]
    n = len(items) or 1
    width = 300
    gap = (W - n * width) / (n + 1)
    parts = []
    for i, it in enumerate(items):
        x = gap + i * (width + gap)
        c = colors[i % 3]
        parts.append(f"""
      <div id="{sid}-t{i}" style="position:absolute; left:{x:.0f}px; top:560px; width:{width}px; text-align:center;">
        <svg viewBox="0 0 120 110" width="240" height="220"><polygon points="60,8 112,100 8,100" fill="none" stroke="{c}" stroke-width="7" stroke-linejoin="round"/>
        <text x="60" y="82" text-anchor="middle" font-family="Oswald" font-size="52" fill="#F4F7FB">{esc(it.get('num',''))}</text></svg>
        <div class="h-title" style="font-size:64px; color:{c};">{esc(it.get('label',''))}</div>
      </div>""")
    body = f'\n      <div id="{sid}-title" class="h-title center" style="top:300px; font-size:112px;">{title}</div>' + "".join(parts)
    js = [appear(f"#{sid}-title", 0.2, "blur")]
    for i in range(len(items)):
        js.append(appear(f"#{sid}-t{i}", cue(dur, 0.2 + 0.6 * i / n)))
    return body, js


EYE_SVG = """<svg viewBox="0 0 240 120" width="300" height="150">
          <path d="M10 60 Q120 -20 230 60 Q120 140 10 60 Z" fill="none" stroke="var(--pp)" stroke-width="7" stroke-linejoin="round"/>
          <circle cx="120" cy="60" r="30" fill="none" stroke="var(--pp)" stroke-width="7"/>
          <circle cx="120" cy="60" r="11" fill="var(--pe)"/></svg>"""


def scene_big(sid, sc, dur):
    """One strong statement, centred above the captions: [eye on the hook] kicker, headline (*word* = highlighted), sub."""
    kicker, sub = esc(sc.get("kicker", "")), esc(sc.get("sub", ""))
    raw = str(sc.get("headline", ""))
    plain = raw.replace("*", "")
    head = re.sub(r"\*([^*]+)\*", r'<span style="color:var(--pe);">\1</span>', esc(raw))
    parts, js = [], []
    if sc.get("_hook"):
        parts.append(f'<div id="{sid}-eye" style="margin-bottom:40px;">{EYE_SVG}</div>')
        js.append(f'tl.fromTo("#{sid}-eye", {{ opacity: 0, scaleY: 0.05 }}, {{ opacity: 1, scaleY: 1, duration: 0.45, ease: "expo.out" }}, 0.05);')
    if kicker:
        parts.append(f'<div id="{sid}-k" class="h-title" style="font-size:60px; color:var(--pp); margin-bottom:22px;">{kicker}</div>')
        js.append(appear(f"#{sid}-k", 0.12, "blur"))
    parts.append(f'<div id="{sid}-h" class="h-title" style="font-size:{fit_size(plain, 150, 11)}px;">{head}</div>')
    js.append(f'tl.fromTo("#{sid}-h", {{ opacity: 0, scale: 0.92 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "expo.out" }}, 0.22);')
    if sub:
        parts.append(f'<div id="{sid}-s" style="font-size:48px; font-weight:700; color:var(--muted); margin-top:44px;">{sub}</div>')
        js.append(appear(f"#{sid}-s", cue(dur, 0.45), "blur"))
    body = (f'\n      <div style="position:absolute; left:80px; width:920px; top:260px; height:860px; display:flex; '
            f'flex-direction:column; justify-content:center; align-items:center; text-align:center;">{"".join(parts)}</div>')
    return body, js


def scene_end_ntm(sid, sc, dur):
    line = esc(sc.get("line", "Now you'll notice it."))
    logo = _logo_uri()
    img = (f'<img id="{sid}-logo" src="{logo}" style="position:absolute; left:390px; top:300px; width:300px; height:300px; border-radius:50%;">'
           if logo else "")
    body = f"""
      {img}
      <div id="{sid}-line" class="h-title" style="position:absolute; left:80px; width:920px; text-align:center; top:680px; font-size:{fit_size(line, 84, 22)}px;">{line}</div>
      <div id="{sid}-mark" class="h-title center" style="top:870px; font-size:112px; letter-spacing:0.04em;">NOTICE THE <span style="color:var(--pp);">MIND</span></div>
      <div id="{sid}-tag" class="center" style="top:1010px; font-size:44px; color:var(--muted); font-weight:700;">@noticethemind · follow to see it first</div>"""
    js = [f'tl.fromTo("#{sid}-logo", {{ opacity: 0, scale: 0.8 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "back.out(1.6)" }}, 0.1);' if logo else "",
          appear(f"#{sid}-line", 0.3, "blur"),
          f'tl.fromTo("#{sid}-mark", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "expo.out" }}, {cue(dur, 0.3)});',
          appear(f"#{sid}-tag", cue(dur, 0.45), "blur")]
    return body, [j for j in js if j]


def scene_end(sid, sc, dur):
    if _brand == "ntm":
        return scene_end_ntm(sid, sc, dur)
    line = esc(sc.get("line", "The right resin starts with the job."))
    body = f"""
      <div id="{sid}-line" class="h-title center" style="top:420px; font-size:{fit_size(line, 96, 22)}px;">{line}</div>
      <div id="{sid}-mark" class="h-title center" style="top:720px; font-size:150px; letter-spacing:0.04em;">CAN<span style="color:var(--accent);">POLYMER</span></div>
      <div id="{sid}-tag" class="center" style="top:900px; font-size:44px; color:var(--muted); font-weight:700;">PP &amp; PE resin supply · Canada</div>
      <div id="{sid}-url" style="position:absolute; left:290px; top:990px; width:500px; text-align:center; font-size:48px; font-weight:800;
           padding:18px 0; border-radius:999px; background:var(--accent); color:#0B1F3A;">canpolymer.com</div>"""
    js = [appear(f"#{sid}-line", 0.2, "blur"),
          f'tl.fromTo("#{sid}-mark", {{ opacity: 0, scale: 0.9 }}, {{ opacity: 1, scale: 1, duration: 0.5, ease: "expo.out" }}, {cue(dur, 0.3)});',
          appear(f"#{sid}-tag", cue(dur, 0.4), "blur"), appear(f"#{sid}-url", cue(dur, 0.5))]
    return body, js


def scene_act(sid, sc, dur, action):
    """NTM: compact headline at the top, stick figures acting the line below it."""
    t = sc.get("type")
    if t == "compare":
        kicker, raw = "", str(sc.get("title", ""))
    elif t == "stat":
        kicker, raw = str(sc.get("kicker", "")), f'*{sc.get("value", "")}* {sc.get("headline", "")}'
    else:
        kicker, raw = str(sc.get("kicker", "")), str(sc.get("headline", ""))
    plain = raw.replace("*", "")
    head = re.sub(r"\*([^*]+)\*", r'<span style="color:var(--pe);">\1</span>', esc(raw))
    parts = []
    if kicker:
        parts.append(f'<div id="{sid}-k" class="h-title" style="font-size:50px; color:var(--pp); margin-bottom:14px;">{esc(kicker)}</div>')
    parts.append(f'<div id="{sid}-h" class="h-title" style="font-size:{fit_size(plain, 104, 16)}px;">{head}</div>')
    text = (f'<div style="position:absolute; left:80px; width:920px; top:250px; height:330px; display:flex; '
            f'flex-direction:column; justify-content:center; align-items:center; text-align:center;">{"".join(parts)}</div>')
    stage, sjs = sticks.stage_svg(sid, action, dur, sc)
    js = ([appear(f"#{sid}-k", 0.1, "blur")] if kicker else []) + [
        f'tl.fromTo("#{sid}-h", {{ opacity: 0, scale: 0.92 }}, {{ opacity: 1, scale: 1, duration: 0.4, ease: "expo.out" }}, 0.15);'] + sjs
    return "\n      " + stage + "\n      " + text, js


RENDERERS = {"hook": scene_hook, "compare": scene_compare, "stat": scene_stat,
             "chips": scene_chips, "codes": scene_codes, "big": scene_big, "end": scene_end}


PUNCH_EVERY = 2.4  # s between punch-ins inside a scene (viral Shorts change shot every 1.5-3 s)


def fast_cuts() -> bool:
    """Hard cuts, punch-ins and sound hits; switch on with FAST_CUTS=1 in config/secrets/worker.env."""
    return os.environ.get("FAST_CUTS", "0") == "1"


def punch_times(dur: float) -> list[float]:
    out, t = [], PUNCH_EVERY
    while t < dur - 0.9:
        out.append(round(t, 3)); t += PUNCH_EVERY
    return out


def scene_file(sid, body, js_lines, dur, is_last):
    if fast_cuts():  # hard cut in, a snap-zoom settle, then a punch-in (reads as a new shot) every PUNCH_EVERY s
        exit_js = (f'tl.fromTo("#{sid}-wrap", {{ scale: 1.08 }}, {{ scale: 1, duration: 0.32, ease: "expo.out", transformOrigin: "540px 960px" }}, 0);'
                   + "".join(f'\n    tl.set("#{sid}-wrap", {{ scale: {1.18 if k % 2 == 0 else 1.0}, x: {(-46 if k % 4 == 0 else 46) if k % 2 == 0 else 0}, transformOrigin: "540px 420px" }}, {t:.3f});'
                             for k, t in enumerate(punch_times(dur))))
    else:
        exit_js = "" if is_last else (
        f'tl.fromTo("#{sid}-wrap", {{ opacity: 1, filter: "blur(0px)" }}, '
        f'{{ opacity: 0, filter: "blur(10px)", duration: 0.22, ease: "power2.in" }}, {dur - 0.3:.3f});')
    flash = ""
    js = "\n    ".join(js_lines)
    return f"""<template>
  <style>{BASE_CSS}</style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
    <div id="{sid}-wrap" style="position:absolute; inset:0;">{body}
    </div>{flash}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {js}
    {exit_js}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


# ------------------------------------------------------------------ 3D b-roll (CanPolymer)
CLIPS3D_DIR = BRAND_DIR / "clips3d" / "cpf"
CLIP_WORDS = [("mold_clamp", ("mold", "inject", "cap", "clamp", "cycle", "part")),
              ("extruder", ("extru", "melt", "screw", "film", "pipe", "barrel", "process")),
              ("polymer_chain", ("chain", "molecul", "polymer", "homo", "copolymer", "density", "branch", "crystal")),
              ("pellet_pour", ("pellet", "resin", "supply", "ton", "bag", "order", "grade")),
              ("pellets_macro", ("price", "quality", "virgin", "recycl", "colour", "color", "melt flow", "mfi"))]


def use_3d() -> bool:
    return (_brand == "cpf" and fast_cuts() and os.environ.get("CPF_3D", "0") == "1"
            and (CLIPS3D_DIR / "manifest.json").exists())


def style_mode(script: dict) -> str:
    """Per-video look. STYLE_MIX=rotate alternates 'full' (stick figures / 3D on every scene) and 'mix'
    (every other scene is a plain graphic scene) per brand, so consecutive posts look different.
    STYLE_MIX=full or mix forces one; unset = full."""
    v = os.environ.get("STYLE_MIX", "full")
    if v == "rotate":  # strict alternation per brand, remembered in output/_style_counter.json
        f = BRAND_DIR.parent / "output" / "_style_counter.json"
        try:
            cnt = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            cnt = {}
        n = int(cnt.get(_brand, 0)); cnt[_brand] = n + 1
        try:
            f.write_text(json.dumps(cnt), encoding="utf-8")
        except OSError:
            pass
        return ("full", "mix")[n % 2]
    return v if v in ("full", "mix") else "full"


def styled(i: int, mode: str) -> bool:
    """Scene i gets the rich style (stick figures / 3D): always in 'full', every other scene in 'mix'."""
    return mode == "full" or i % 2 == 0


def broll_plan(scenes: list, total: float, mode: str = "full") -> list[tuple[str, float, float]]:
    """(clip, start, duration) segments: a new 3D shot at every scene cut and every punch-in.
    The clip follows the words of the line; the opening shot is the pellet pour (playbook hook rule)."""
    man = json.loads((CLIPS3D_DIR / "manifest.json").read_text(encoding="utf-8"))
    names = [n for n, _ in CLIP_WORDS if n in man]
    plan, last, rot = [], None, 0
    for i, (ln, start, dur) in enumerate(scenes):
        if ln["scene"]["type"] == "end" or not styled(i, mode):
            continue
        text = (ln.get("say", "") + " " + ln.get("show", "")).lower()
        wanted = [n for n, words in CLIP_WORDS if n in man and any(w in text for w in words)]
        cuts = [start] + [round(start + t, 3) for t in punch_times(dur)] + [round(start + dur, 3)]
        for a, b in zip(cuts, cuts[1:]):
            if i == 0 and a == start and "pellet_pour" in man:
                pick = "pellet_pour"
            else:
                pool = [n for n in wanted if n != last] or [n for n in names if n != last]
                pick = pool[rot % len(pool)]; rot += 1
            plan.append((pick, a, round(min(b - a, man[pick]["dur"] - man[pick].get("media_start", 0)), 3)))
            last = pick
    return plan


# ------------------------------------------------------------------ project
def build_project(script: dict, timing: dict, narration_wav: Path, out_dir: Path, audio_dur: float,
                  brand: str = "cpf") -> dict:
    """Write a HyperFrames project for this script. Returns a summary dict."""
    global _brand
    _brand = brand if brand in BRANDS else "cpf"
    B = BRANDS[_brand]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    comp = out_dir / "compositions"
    (out_dir / "assets").mkdir(parents=True)
    comp.mkdir()
    shutil.copy(narration_wav, out_dir / "assets" / "narration.wav")
    (out_dir / "hyperframes.json").write_text(json.dumps({"paths": {"blocks": "compositions", "assets": "assets"}}), encoding="utf-8")

    total = round(timing["total"] + 0.05, 2)
    lines = script["lines"]
    tl = {t["id"]: t for t in timing["lines"]}
    ids = [ln["id"] for ln in lines]
    scenes = []
    for i, ln in enumerate(lines):
        start = 0.0 if i == 0 else round(tl[ln["id"]]["start"] - 0.35, 3)
        scenes.append([ln, start])
    for i, s in enumerate(scenes):
        end = scenes[i + 1][1] if i + 1 < len(scenes) else total
        s.append(round(end - s[1], 3))

    mode = style_mode(script)
    hosts, last_action = [], None
    for i, (ln, start, dur) in enumerate(scenes):
        sid = re.sub(r"[^a-z0-9]", "", ln["id"].lower()) or f"s{i}"
        kind = ln["scene"]["type"]
        sc = dict(ln["scene"], _hook=(i == 0))
        if _brand == "ntm" and os.environ.get("NTM_STICKS", "0") == "1" and kind != "end" and styled(i, mode):  # stick figures act out every line
            action = sc.get("action") if sc.get("action") in sticks.ACTIONS else sticks.pick_action(ln.get("say", ""), kind, last_action)
            last_action = action
            body, js = scene_act(sid, sc, dur, action)
        else:
            body, js = RENDERERS[kind](sid, sc, dur)
        (comp / f"{sid}.html").write_text(scene_file(sid, body, js, dur, i == len(scenes) - 1), encoding="utf-8")
        hosts.append(f"""      <div id="{sid}" class="clip" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html"
        data-start="{start}" data-duration="{dur}" data-track-index="2" data-track-kind="graphics"
        data-width="{W}" data-height="{H}" style="z-index: 3"></div>""")

    caps, n = [], 0
    for ln in lines:
        for txt, s, e in chunk_times(ln, tl[ln["id"]]):
            n += 1
            caps.append(f'    <div id="cap-{n}" class="clip cap" data-start="{s}" data-duration="{max(0.3, e - s):.3f}" '
                        f'data-track-index="0"><span class="cap-pill">{esc(txt)}</span></div>')
    (comp / "captions.html").write_text(f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    .cap {{ position:absolute; left:60px; top:1170px; width:960px; text-align:center; }}
    .cap-pill {{ display:inline-block; padding:16px 30px; border-radius:22px; background: {B["cap_bg"]};
                font-family: var(--font-body); font-weight:800; font-size:56px; line-height:1.15; color:#FFFFFF;
                border-bottom: 6px solid var(--accent); }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{W}" data-height="{H}" data-no-timeline>
{chr(10).join(caps)}
  </div>
</template>
""", encoding="utf-8")

    cuts = [s[1] for s in scenes[1:]] if fast_cuts() else []
    broll = ""
    if use_3d():
        man = json.loads((CLIPS3D_DIR / "manifest.json").read_text(encoding="utf-8"))
        (out_dir / "assets" / "3d").mkdir()
        plan = broll_plan(scenes, total, mode)
        for name in {c for c, _, _ in plan}:
            shutil.copy(CLIPS3D_DIR / man[name]["file"], out_dir / "assets" / "3d" / man[name]["file"])
        vids, hits = [], []
        for k, (name, st, d) in enumerate(plan):
            m = man[name]
            vids.append(f'      <video id="b3d{k}" class="clip" src="assets/3d/{m["file"]}" data-start="{st}" data-duration="{d}" '
                        f'data-media-start="{m.get("media_start", 0)}" data-track-index="{20 + k % 2}" muted playsinline '
                        f'style="position:absolute; left:0; top:0; width:{W}px; height:{H}px; object-fit:cover; opacity:0.5; z-index:2;"></video>')
            if m.get("hit") is not None and m["hit"] - m.get("media_start", 0) < d:  # mold slam lands on its clank
                hits.append(round(st + m["hit"] - m.get("media_start", 0), 3))
        broll = "\n".join(vids) + (f'\n      <div id="b3d-shade" data-layout-ignore style="position:absolute; inset:0; z-index:2; pointer-events:none; '
                                   f'background:linear-gradient(180deg, rgba(11,31,58,0.85) 0%, rgba(11,31,58,0.45) 22%, rgba(11,31,58,0.4) 60%, rgba(11,31,58,0.75) 100%);"></div>')
    else:
        hits = []
    (comp / "bg.html").write_text(bg_html(B, total, cuts), encoding="utf-8")
    sfx = ""
    if fast_cuts():  # sound hit on frame one, a whoosh on every cut (own sfx group; brand/sfx is synthesized, royalty-free)
        for f in ("impact.wav", "whoosh.wav", "clank.wav"):
            shutil.copy(BRAND_DIR / "sfx" / f, out_dir / "assets" / f)
        hit = "impact.wav" if _brand == "ntm" else "clank.wav"
        clips = [(hit, 0.0, 2.0, 0.95)] + [("whoosh.wav", max(0.0, round(c - 0.2, 3)), 0.45, 0.55) for c in cuts]
        if _brand == "cpf":
            clips.append(("impact.wav", 0.0, 0.9, 0.7))
        clips += [("clank.wav", h, 0.7, 0.6) for h in hits]
        sfx = "\n".join(f'      <audio id="sfx{k}" class="clip" src="assets/{f}" data-start="{st}" data-duration="{d}" '
                         f'data-track-index="{6 + k}" data-volume="{v}" data-audio-group="sfx"></audio>'
                         for k, (f, st, d, v) in enumerate(clips))

    (out_dir / "index.html").write_text(f"""<!doctype html>
<html lang="en" data-composition-variables='[
  {{"id":"color-ground","type":"color","label":"Background","default":"{B['ground']}"}},
  {{"id":"color-ink","type":"color","label":"Text","default":"{B['ink']}"}},
  {{"id":"color-accent","type":"color","label":"Brand accent","default":"{B['accent']}"}},
  {{"id":"color-pp","type":"color","label":"Left colour","default":"{B['pp']}"}},
  {{"id":"color-pe","type":"color","label":"Right colour","default":"{B['pe']}"}}
]'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{ --color-ground:{B['ground']}; --color-ink:{B['ink']}; --color-accent:{B['accent']}; --color-pp:{B['pp']}; --color-pe:{B['pe']};
        --ground:var(--color-ground); --ink:var(--color-ink); --accent:var(--color-accent); --pp:var(--color-pp); --pe:var(--color-pe);
        --muted:{B['muted']}; --font-display:"Oswald"; --font-body:"Montserrat"; }}
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ width:{W}px; height:{H}px; overflow:hidden; background:var(--ground); }}
      #root {{ position:relative; width:100%; height:100%; overflow:hidden; }}
      #ground {{ position:absolute; inset:0; background:var(--ground); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{W}" data-height="{H}">
      <div id="ground"></div>
      <div id="bg" class="clip" data-composition-id="bg" data-composition-src="compositions/bg.html" data-start="0" data-duration="{total}"
        data-track-index="1" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index: 1"></div>
{broll}
{chr(10).join(hosts)}
      <div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0"
        data-duration="{total}" data-track-index="3" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index: 5"></div>
      <audio id="narration" class="clip" src="assets/narration.wav" data-start="0" data-duration="{audio_dur:.2f}" data-track-index="4" data-volume="1" data-audio-group="voiceover"></audio>
{sfx}
    </div>
    <script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
""", encoding="utf-8")
    return {"style": mode, "total": total, "scenes": [(s[0]["id"], s[1], s[2]) for s in scenes], "captions": n}


def bg_html(B: dict, total: float, cuts: list[float] | None = None) -> str:
    """Background layer: glow, texture, corner bug and a progress bar, per brand."""
    if _brand == "ntm":
        logo = _logo_uri()
        rings = "".join(f'<circle cx="540" cy="900" r="{r}" fill="none" stroke="rgba({B["glow"]},{a})" stroke-width="3" stroke-dasharray="{d}"/>'
                        for r, a, d in ((300, 0.10, "4 18"), (470, 0.08, "2 22"), (650, 0.06, "6 26")))
        texture = f'<svg id="bg-rings" data-layout-ignore viewBox="0 0 1080 1920" width="1080" height="1920" style="position:absolute; left:0; top:0;">{rings}</svg>'
        bug = (f'<div id="bg-bug">' + (f'<img src="{logo}" style="width:62px; height:62px; border-radius:50%; vertical-align:middle; margin-right:16px;">' if logo else "")
               + '<span style="vertical-align:middle;">NOTICE THE <span style="color:var(--pp);">MIND</span></span></div>')
        anim = f'tl.fromTo("#bg-rings", {{ rotation: 0 }}, {{ rotation: 25, duration: {total}, ease: "none", transformOrigin: "540px 900px" }}, 0);'
    else:
        texture = '<div id="bg-grid" data-layout-ignore></div>'
        bug = '<div id="bg-bug">CAN<span style="color:var(--accent);">POLYMER</span></div>'
        anim = ""
    spots = ((0, 0), (260, 420), (-240, 760), (180, -120), (-200, 300))
    jumps = "\n    ".join(f'tl.set("#bg-glowpos", {{ x: {spots[(k + 1) % len(spots)][0]}, y: {spots[(k + 1) % len(spots)][1]} }}, {c:.3f});'
                          for k, c in enumerate(cuts or []))
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
    #bg-glow {{ position:absolute; left:-300px; top:-200px; width:1680px; height:1400px; border-radius:50%;
               background: radial-gradient(ellipse at center, rgba({B["glow"]},0.28) 0%, rgba({B["glow"]},0.08) 45%, rgba({B["glow"]},0) 70%); }}
    #bg-grid {{ position:absolute; inset:0; opacity:0.16;
               background-image: linear-gradient(rgba(255,255,255,0.35) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,0.35) 2px, transparent 2px);
               background-size: 120px 120px; }}
    #bg-bug {{ position:absolute; left:70px; top:{170 if _brand == "ntm" else 190}px; font-family: var(--font-display); font-size:38px; letter-spacing:0.08em; color: var(--ink); opacity:0.9; }}
    #bg-bar {{ position:absolute; left:0; top:0; width:1080px; height:10px; background: var(--accent); transform-origin: 0 50%; }}
  </style>
  <div id="root" data-composition-id="bg" data-width="{W}" data-height="{H}">
    <div id="bg-glowpos" data-layout-ignore style="position:absolute; inset:0;"><div id="bg-glow" data-layout-ignore></div></div>{texture}
    {bug}<div id="bg-bar" data-layout-ignore></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#bg-glow", {{ x: -60 }}, {{ x: 60, duration: {total}, ease: "none" }}, 0);
    tl.fromTo("#bg-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {total}, ease: "none" }}, 0);
    {anim}
    {jumps}
    window.__timelines["bg"] = tl;
  </script>
</template>
"""

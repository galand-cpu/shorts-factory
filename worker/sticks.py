"""Stick-figure explainer scenes for Notice the Mind.

Each NTM scene becomes: short headline at the top + a stage where stick figures act out
the line ("you" in lavender, "them" in gold). Limbs are posed with simple forward
kinematics in Python and animated by tweening SVG line endpoints (GSAP attr), so the
motion is deterministic and needs no transform-origin tricks. All original, $0.

A scene may set "action" (one of ACTIONS); otherwise it is picked from the narration.
"""
from __future__ import annotations

import html
import math
import re

W, H = 1080, 1920
GROUND = 1090
ZOOM = 1.15  # whole stage is drawn 15% larger around the floor centre
YOU, THEM, OTHER = "#B9ADFF", "#F5C26B", "#8E93C4"
INK, GOLD, RED, DARK, BG = "#F2F1FF", "#F5C26B", "#FF6B7A", "#1B1640", "#0B0E22"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ------------------------------------------------------------------ poses
# angles in degrees from straight down; positive = toward the way the figure faces
BASE = dict(L=0, ht=0, fa1=10, fa2=4, ba1=-10, ba2=-4, fl1=7, fl2=3, bl1=-7, bl2=-3)


def P(**k):
    d = dict(BASE)
    d.update(k)
    return d


STAND = P()
TALK = P(fa1=55, fa2=105)
TALK2 = P(fa1=72, fa2=45, ba1=18, ba2=55)
POINT = P(fa1=88, fa2=90)
REACH = P(L=10, fa1=82, fa2=78)
SHOCK = P(L=-6, fa1=150, fa2=172, ba1=-150, ba2=-172)
THINK = P(ht=10, fa1=28, fa2=152)
LEANBACK = P(L=-15, ht=-8, fa1=-28, fa2=-12, ba1=-38, ba2=-22)
FLINCH = P(L=-14, ht=-10, fa1=45, fa2=150, ba1=25, ba2=140)
STOP = P(fa1=86, fa2=176, ba1=-12)
SLUMP = P(L=13, ht=28, fa1=4, fa2=0, ba1=-2, ba2=0)
HIPS = P(fa1=42, fa2=-55, ba1=-42, ba2=55)
PHONE = P(ht=22, fa1=22, fa2=150, ba1=8, ba2=120)
SHRUG = P(fa1=50, fa2=150, ba1=-50, ba2=-150)
JUMP = P(fa1=160, fa2=175, ba1=-160, ba2=-175, fl1=35, fl2=-25, bl1=-15, bl2=-40)
CROUCH = P(L=12, fl1=40, fl2=-10, bl1=20, bl2=-25, fa1=-20, ba1=-30)
WHISPER = P(L=14, ht=10, fa1=60, fa2=150)
WAVE = P(fa1=140, fa2=175)
WAVE2 = P(fa1=125, fa2=150)
WALK1 = P(fl1=26, fl2=8, bl1=-24, bl2=-38, fa1=-22, fa2=-8, ba1=22, ba2=34)
WALK2 = P(fl1=-24, fl2=-38, bl1=26, bl2=8, fa1=22, fa2=34, ba1=-22, ba2=-8)
PUPPET_A = P(fa1=120, fa2=150, ba1=-60, ba2=-20)
PUPPET_B = P(fa1=60, fa2=20, ba1=-120, ba2=-150)

SEGS = ("torso", "faU", "faL", "baU", "baL", "flU", "flL", "blU", "blL")


def _dir(a, f):
    r = math.radians(a)
    return f * math.sin(r), math.cos(r)


def kin(p: dict, f: int) -> dict:
    def add(a, b, s):
        return a[0] + b[0] * s, a[1] + b[1] * s
    hip = (0.0, -152.0)
    up = (f * math.sin(math.radians(p["L"])), -math.cos(math.radians(p["L"])))
    neck, sh = add(hip, up, 122), add(hip, up, 106)
    ht = p["L"] + p["ht"]
    head = add(neck, (f * math.sin(math.radians(ht)), -math.cos(math.radians(ht))), 40)
    eF = add(sh, _dir(p["fa1"], f), 64)
    hF = add(eF, _dir(p["fa2"], f), 58)
    eB = add(sh, _dir(p["ba1"], f), 64)
    hB = add(eB, _dir(p["ba2"], f), 58)
    kF = add(hip, _dir(p["fl1"], f), 77)
    fF = add(kF, _dir(p["fl2"], f), 77)
    kB = add(hip, _dir(p["bl1"], f), 77)
    fB = add(kB, _dir(p["bl2"], f), 77)
    return {"torso": (hip, neck), "faU": (sh, eF), "faL": (eF, hF), "baU": (sh, eB), "baL": (eB, hB),
            "flU": (hip, kF), "flL": (kF, fF), "blU": (hip, kB), "blL": (kB, fB), "head": head, "hF": hF, "hB": hB}


MOUTHS = {"smile": '<path d="M-11 9 Q0 19 11 9" fill="none" stroke-width="5" stroke-linecap="round"/>',
          "frown": '<path d="M-11 17 Q0 7 11 17" fill="none" stroke-width="5" stroke-linecap="round"/>',
          "o": '<ellipse cx="0" cy="13" rx="6" ry="8" stroke="none"/>',
          "flat": '<path d="M-9 13 L9 13" fill="none" stroke-width="5" stroke-linecap="round"/>'}


class Fig:
    """One stick figure. x0 = where its feet stand; f = 1 faces right, -1 faces left."""

    def __init__(self, fid: str, x0: float, f: int, color: str, pose=STAND, mouth="flat", scale=1.0):
        self.id, self.x0, self.f, self.color, self.pose, self.mouth = fid, x0, f, color, pose, mouth
        self.scale, self.x = scale, x0
        self.js: list[str] = []

    def markup(self) -> str:
        k = kin(self.pose, self.f)
        lines = "".join(f'<line id="{self.id}-{s}" x1="{k[s][0][0]:.1f}" y1="{k[s][0][1]:.1f}" x2="{k[s][1][0]:.1f}" '
                        f'y2="{k[s][1][1]:.1f}"/>' for s in SEGS)
        hx, hy = k["head"]
        mouths = "".join(f'<g class="{self.id}-mo" id="{self.id}-mo-{m}" opacity="{1 if m == self.mouth else 0}" '
                         f'fill="{self.color}" stroke="{self.color}">{svg}</g>' for m, svg in MOUTHS.items())
        return (f'<g transform="translate({self.x0:.1f} {GROUND}) scale({self.scale})"><g id="{self.id}-m">'
                f'<g stroke="{self.color}" stroke-width="13" stroke-linecap="round">{lines}</g>'
                f'<circle id="{self.id}-head" cx="{hx:.1f}" cy="{hy:.1f}" r="35" fill="{BG}" stroke="{self.color}" stroke-width="11"/>'
                f'<g id="{self.id}-face" transform="translate({hx + self.f * 6:.1f} {hy:.1f})">'
                f'<g id="{self.id}-eyes" fill="{self.color}"><circle cx="-11" cy="-5" r="5.5"/><circle cx="11" cy="-5" r="5.5"/></g>'
                f'{mouths}</g></g></g>')

    def to(self, pose: dict, t: float, d: float = 0.3, f: int | None = None, mouth: str | None = None, ease="power2.inOut"):
        if f is not None:
            self.f = f
        self.pose = pose
        k = kin(pose, self.f)
        for s in SEGS:
            (x1, y1), (x2, y2) = k[s]
            self.js.append(f'tl.to("#{self.id}-{s}", {{ attr: {{ x1: {x1:.1f}, y1: {y1:.1f}, x2: {x2:.1f}, y2: {y2:.1f} }}, '
                           f'duration: {d}, ease: "{ease}" }}, {t:.3f});')
        hx, hy = k["head"]
        self.js.append(f'tl.to("#{self.id}-head", {{ attr: {{ cx: {hx:.1f}, cy: {hy:.1f} }}, duration: {d}, ease: "{ease}" }}, {t:.3f});')
        self.js.append(f'tl.to("#{self.id}-face", {{ attr: {{ transform: "translate({hx + self.f * 6:.1f} {hy:.1f})" }}, '
                       f'duration: {d}, ease: "{ease}" }}, {t:.3f});')
        if mouth:
            self.say(mouth, t)
        return self

    def say(self, mouth: str, t: float):
        self.js.append(f'tl.set(".{self.id}-mo", {{ opacity: 0 }}, {t:.3f}); tl.set("#{self.id}-mo-{mouth}", {{ opacity: 1 }}, {t:.3f});')

    def walk(self, x_to: float, t: float, d: float, f: int | None = None, end_pose=STAND):
        if f is not None:
            self.f = f
        self.js.append(f'tl.to("#{self.id}-m", {{ x: {(x_to - self.x0) / self.scale:.1f}, duration: {d}, ease: "power1.inOut" }}, {t:.3f});')
        steps = max(2, int(d / 0.26))
        st = d / steps
        for i in range(steps):
            self.to(WALK1 if i % 2 == 0 else WALK2, t + i * st, st * 0.95, ease="sine.inOut")
        self.to(end_pose, t + d, 0.2)
        self.x = x_to

    def hop(self, t: float, h: float = 60, d: float = 0.22):
        self.js.append(f'tl.to("#{self.id}-m", {{ y: {-h}, duration: {d}, ease: "power2.out", yoyo: true, repeat: 1 }}, {t:.3f});')

    def eyes_wide(self, t: float):
        self.js.append(f'tl.to("#{self.id}-eyes", {{ scale: 1.6, svgOrigin: "0 -5", duration: 0.15, ease: "back.out(3)" }}, {t:.3f});')

    def head_xy(self, pose=None) -> tuple[float, float]:
        hx, hy = kin(pose or self.pose, self.f)["head"]
        return self.x + hx * self.scale, GROUND + hy * self.scale

    def hand(self, which="hF", pose=None) -> tuple[float, float]:
        x, y = kin(pose or self.pose, self.f)[which]
        return self.x + x * self.scale, GROUND + y * self.scale


# ------------------------------------------------------------------ props (absolute stage coords)
def pop(sel: str, t: float, ox: float, oy: float, d=0.35) -> str:
    # transformOrigin is relative to the element's own box, which stays correct inside the scaled stage
    return (f'tl.fromTo("{sel}", {{ opacity: 0, scale: 0.2, transformOrigin: "50% 50%" }}, {{ opacity: 1, scale: 1, '
            f'transformOrigin: "50% 50%", duration: {d}, ease: "back.out(2.2)" }}, {t:.3f});')


def hide(sel: str, t: float, d=0.18) -> str:
    return f'tl.to("{sel}", {{ opacity: 0, duration: {d}, ease: "power2.in" }}, {t:.3f});'


def speech(pid: str, x: float, y: float, text: str, color: str, tail_left: bool = True) -> str:
    w = max(120, 26 * len(text) + 50)
    tx = x - 30 if tail_left else x + 30
    return (f'<g id="{pid}" opacity="0"><rect x="{x - w / 2:.0f}" y="{y - 46:.0f}" width="{w}" height="84" rx="30" fill="{INK}"/>'
            f'<path d="M{tx - 14:.0f} {y + 34:.0f} L{x - (40 if tail_left else -40):.0f} {y + 70:.0f} L{tx + 14:.0f} {y + 34:.0f} Z" fill="{INK}"/>'
            f'<text x="{x:.0f}" y="{y + 12:.0f}" text-anchor="middle" font-family="Montserrat" font-weight="800" font-size="38" fill="{DARK}">{esc(text)}</text>'
            f'<rect x="{x - w / 2:.0f}" y="{y - 46:.0f}" width="{w}" height="84" rx="30" fill="none" stroke="{color}" stroke-width="5"/></g>')


def mark(pid: str, x: float, y: float, ch: str, color: str, size=110) -> str:
    return (f'<text id="{pid}" opacity="0" x="{x:.0f}" y="{y:.0f}" text-anchor="middle" font-family="Oswald" font-weight="700" '
            f'font-size="{size}" fill="{color}">{esc(ch)}</text>')


def bulb(pid: str, x: float, y: float) -> str:
    rays = "".join(f'<line x1="{x + 70 * math.cos(a):.0f}" y1="{y - 10 + 70 * math.sin(a):.0f}" x2="{x + 95 * math.cos(a):.0f}" '
                   f'y2="{y - 10 + 95 * math.sin(a):.0f}"/>' for a in (math.radians(d) for d in (200, 240, 270, 300, 340)))
    return (f'<g id="{pid}" opacity="0" fill="none" stroke="{GOLD}" stroke-width="9" stroke-linecap="round">'
            f'<path d="M{x} {y - 60} a42 42 0 0 1 25 76 v16 h-50 v-16 a42 42 0 0 1 25 -76 Z" fill="rgba(245,194,107,0.25)"/>'
            f'<line x1="{x - 20}" y1="{y + 46}" x2="{x + 20}" y2="{y + 46}"/>{rays}</g>')


def thought(pid: str, x: float, y: float, inner: str) -> str:
    return (f'<g id="{pid}" opacity="0"><circle cx="{x - 90}" cy="{y + 110}" r="12" fill="{INK}" opacity="0.9"/>'
            f'<circle cx="{x - 60}" cy="{y + 78}" r="19" fill="{INK}" opacity="0.9"/>'
            f'<ellipse cx="{x}" cy="{y}" rx="110" ry="80" fill="{INK}"/>{inner}</g>')


def check(pid, x, y):
    return f'<path id="{pid}" opacity="0" d="M{x - 40} {y} l28 30 l52 -62" fill="none" stroke="#7BE495" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'


def cross(pid, x, y):
    return (f'<path id="{pid}" opacity="0" d="M{x - 32} {y - 32} L{x + 32} {y + 32} M{x + 32} {y - 32} L{x - 32} {y + 32}" '
            f'fill="none" stroke="{RED}" stroke-width="16" stroke-linecap="round"/>')


# ------------------------------------------------------------------ actions
class Stage:
    def __init__(self, sid: str, dur: float):
        self.sid, self.dur, self.figs, self.svg, self.js = sid, dur, [], [], []

    def fig(self, name, x0, f, color, **kw) -> Fig:
        fg = Fig(f"{self.sid}-{name}", x0, f, color, **kw)
        self.figs.append(fg)
        return fg

    def at(self, frac: float) -> float:
        return round(max(0.05, min(self.dur - 0.35, self.dur * frac)), 3)

    def id(self, name: str) -> str:
        return f"{self.sid}-{name}"


def act_talk(S: Stage, sc):
    a, b = S.fig("a", 330, 1, YOU, mouth="smile"), S.fig("b", 750, -1, THEM, mouth="smile")
    S.svg += [speech(S.id("sa"), 330, 640, sc.get("say_a", "..."), YOU, False), speech(S.id("sb"), 750, 640, sc.get("say_b", "..."), THEM)]
    a.to(TALK, S.at(0.08)); S.js.append(pop("#" + S.id("sa"), S.at(0.1), 330, 690))
    a.to(TALK2, S.at(0.28)); b.to(STAND, S.at(0.1))
    S.js.append(hide("#" + S.id("sa"), S.at(0.48)))
    b.to(TALK, S.at(0.5)); a.to(STAND, S.at(0.5)); S.js.append(pop("#" + S.id("sb"), S.at(0.52), 750, 690))
    b.to(TALK2, S.at(0.72))


def act_too_close(S: Stage, sc):
    a, b = S.fig("a", 300, 1, YOU), S.fig("b", 960, -1, THEM, mouth="smile")
    cx, cy = 300, GROUND - 175
    S.svg.append(f'<circle id="{S.id("ring")}" cx="{cx}" cy="{cy}" r="215" fill="none" stroke="{YOU}" stroke-width="7" stroke-dasharray="22 16" opacity="0"/>')
    S.js.append(pop("#" + S.id("ring"), S.at(0.05), cx, cy))
    b.walk(470, S.at(0.12), S.at(0.5) - S.at(0.12))
    t = S.at(0.52)
    S.js.append(f'tl.to("#{S.id("ring")}", {{ attr: {{ stroke: "{RED}" }}, duration: 0.15 }}, {t});')
    S.js.append(f'tl.fromTo("#{S.id("ring")}", {{ x: -8 }}, {{ x: 8, duration: 0.06, yoyo: true, repeat: 5 }}, {t});')
    a.to(LEANBACK, t, 0.25, mouth="frown"); a.eyes_wide(t)
    S.svg.append(mark(S.id("ex"), 230, 700, "!", RED))
    S.js.append(pop("#" + S.id("ex"), t + 0.05, 230, 680))


def act_touch(S: Stage, sc):
    a, b = S.fig("a", 360, 1, YOU), S.fig("b", 600, -1, THEM, mouth="smile")
    b.to(REACH, S.at(0.2), 0.45)
    t = S.at(0.45)
    a.to(FLINCH, t, 0.22, mouth="o"); a.eyes_wide(t)
    hx, hy = b.hand("hF", REACH)
    S.svg.append(f'<circle id="{S.id("glow")}" cx="{hx:.0f}" cy="{hy:.0f}" r="34" fill="none" stroke="{RED}" stroke-width="6" opacity="0"/>')
    S.js.append(pop("#" + S.id("glow"), S.at(0.3), hx, hy))
    S.js.append(f'tl.to("#{S.id("glow")}", {{ attr: {{ r: 60 }}, opacity: 0, duration: 0.6, repeat: 2 }}, {S.at(0.32)});')
    S.svg.append(mark(S.id("ex"), 300, 700, "!", RED))
    S.js.append(pop("#" + S.id("ex"), t + 0.05, 300, 680))


def act_stare(S: Stage, sc):
    a, b = S.fig("a", 300, 1, YOU), S.fig("b", 780, -1, THEM, mouth="flat")
    ax, ay = a.head_xy(); bx, by = b.head_xy()
    b.eyes_wide(S.at(0.1))
    S.svg.append(f'<line id="{S.id("beam")}" x1="{bx - 20:.0f}" y1="{by - 5:.0f}" x2="{ax + 40:.0f}" y2="{ay - 5:.0f}" stroke="{RED}" '
                 f'stroke-width="6" stroke-dasharray="18 14" opacity="0"/>')
    S.js.append(f'tl.fromTo("#{S.id("beam")}", {{ opacity: 0 }}, {{ opacity: 0.9, duration: 0.25 }}, {S.at(0.15)});')
    S.js.append(f'tl.fromTo("#{S.id("beam")}", {{ attr: {{ "stroke-dashoffset": 0 }} }}, {{ attr: {{ "stroke-dashoffset": -160 }}, '
                f'duration: {max(0.5, S.dur * 0.7):.2f}, ease: "none" }}, {S.at(0.15)});')
    t = S.at(0.45)
    a.to(P(ht=-25, L=-6, fa1=30, fa2=140), t, 0.3, mouth="frown")
    S.svg.append(f'<path id="{S.id("sweat")}" opacity="0" d="M{ax - 52:.0f} {ay - 40:.0f} q-14 22 0 30 q14 -8 0 -30 Z" fill="#7FD8F2"/>')
    S.js.append(pop("#" + S.id("sweat"), t + 0.1, ax - 52, ay - 25))
    S.js.append(f'tl.to("#{S.id("sweat")}", {{ y: 26, duration: 0.6, ease: "power1.in" }}, {t + 0.4:.3f});')


def act_think(S: Stage, sc):
    a = S.fig("a", 420, 1, YOU)
    a.to(THINK, S.at(0.08), 0.35)
    S.svg.append(thought(S.id("th"), 690, 690, mark(S.id("q"), 690, 725, "?", DARK, 120).replace('opacity="0" ', '')
                         + bulb(S.id("bulb"), 690, 700)))
    S.js.append(pop("#" + S.id("th"), S.at(0.15), 620, 760))
    t = S.at(0.6)
    S.js.append(hide("#" + S.id("q"), t))
    S.js.append(pop("#" + S.id("bulb"), t + 0.1, 690, 690))
    a.to(POINT, t, 0.3, f=1, mouth="smile")


def act_realize(S: Stage, sc):
    a = S.fig("a", 540, 1, YOU)
    a.to(CROUCH, S.at(0.12), 0.25)
    t = S.at(0.3)
    a.to(JUMP, t, 0.2, mouth="smile"); a.hop(t, 90, 0.25); a.to(STAND, t + 0.5, 0.25)
    S.svg.append(bulb(S.id("bulb"), 700, 770))
    S.js.append(pop("#" + S.id("bulb"), t + 0.05, 700, 770))
    a.to(POINT, S.at(0.7), 0.3)


def act_phone(S: Stage, sc):
    a = S.fig("a", 420, 1, YOU)
    a.to(PHONE, S.at(0.05), 0.35, mouth="flat")
    hx, hy = a.hand("hF", PHONE)
    S.svg.append(f'<rect id="{S.id("ph")}" opacity="0" x="{hx - 18:.0f}" y="{hy - 52:.0f}" width="40" height="66" rx="8" fill="{DARK}" stroke="{GOLD}" stroke-width="6"/>')
    S.js.append(pop("#" + S.id("ph"), S.at(0.25), hx, hy - 20))
    for i in range(3):
        y = 820 - i * 100
        S.svg.append(f'<g id="{S.id(f"n{i}")}" opacity="0"><rect x="600" y="{y}" width="300" height="74" rx="37" fill="{INK}"/>'
                     f'<circle cx="640" cy="{y + 37}" r="20" fill="{GOLD}"/><rect x="676" y="{y + 22}" width="{180 - i * 30}" height="12" rx="6" fill="{OTHER}"/>'
                     f'<rect x="676" y="{y + 42}" width="{120 - i * 20}" height="12" rx="6" fill="{OTHER}"/></g>')
        S.js.append(pop("#" + S.id(f"n{i}"), S.at(0.25 + i * 0.17), 640, y + 37))
    a.eyes_wide(S.at(0.6)); a.say("o", S.at(0.6))


def act_protect(S: Stage, sc):
    a, b = S.fig("a", 300, 1, YOU), S.fig("b", 960, -1, THEM, mouth="smile")
    b.walk(600, S.at(0.08), S.at(0.4) - S.at(0.08), end_pose=REACH)
    t = S.at(0.4)
    a.to(STOP, t, 0.22, mouth="flat")
    S.svg.append(f'<path id="{S.id("shield")}" opacity="0" d="M450 {GROUND - 360} q60 180 0 340" fill="none" stroke="{YOU}" stroke-width="16" stroke-linecap="round"/>')
    S.js.append(pop("#" + S.id("shield"), t + 0.05, 450, GROUND - 190))
    S.js.append(f'tl.to("#{S.id("shield")}", {{ attr: {{ stroke: "{GOLD}" }}, duration: 0.2, yoyo: true, repeat: 3 }}, {t + 0.3:.3f});')
    b.to(LEANBACK, t + 0.25, 0.2, mouth="o")
    b.js.append(f'tl.to("#{b.id}-m", {{ x: {(780 - b.x0):.0f}, duration: 0.45, ease: "power3.out" }}, {t + 0.25:.3f});')
    b.x = 780
    b.to(STAND, t + 0.8, 0.3)


def act_walk_away(S: Stage, sc):
    a, b = S.fig("a", 460, 1, YOU), S.fig("b", 740, -1, THEM, mouth="smile")
    b.to(TALK, S.at(0.08)); b.to(TALK2, S.at(0.25))
    S.svg.append(speech(S.id("sb"), 760, 640, sc.get("say_b", "blah blah"), THEM))
    S.js.append(pop("#" + S.id("sb"), S.at(0.1), 760, 690))
    t = S.at(0.38)
    a.to(STAND, t, 0.2, f=-1, mouth="smile")
    a.walk(120, t + 0.2, max(0.8, S.at(0.85) - t - 0.2), f=-1)
    b.to(SHRUG, S.at(0.7), 0.3, mouth="o")


def act_group(S: Stage, sc):
    a = S.fig("a", 210, 1, YOU, mouth="frown")
    c, d, e = (S.fig("c", 600, 1, OTHER, mouth="smile"), S.fig("d", 760, -1, OTHER, mouth="smile"),
               S.fig("e", 905, -1, THEM, mouth="smile"))
    for g in (c, d, e):
        g.scale = 0.92
    t = S.at(0.12)
    c.to(WHISPER, t); d.to(WHISPER, t + 0.1); e.to(TALK, t + 0.2)
    a.to(SLUMP, S.at(0.35), 0.4)
    S.svg.append(speech(S.id("sw"), 760, 640, "psst...", OTHER))
    S.js.append(pop("#" + S.id("sw"), S.at(0.3), 760, 690))
    S.svg.append(mark(S.id("q"), 210, 720, "?", YOU, 100))
    S.js.append(pop("#" + S.id("q"), S.at(0.45), 210, 700))


def act_manipulate(S: Stage, sc):
    a = S.fig("a", 540, 1, YOU, mouth="frown")
    bar_y = 660
    S.svg.append(f'<g id="{S.id("bar")}"><rect x="420" y="{bar_y - 14}" width="240" height="28" rx="14" fill="{GOLD}"/>'
                 f'<rect x="526" y="{bar_y - 70}" width="28" height="140" rx="14" fill="{GOLD}"/></g>')
    poses = [STAND, PUPPET_A, PUPPET_B, PUPPET_A, PUPPET_B, PUPPET_A]
    k = kin(STAND, 1)
    strings = []
    for side, hand in (("l", "hB"), ("r", "hF")):
        x = 430 if side == "l" else 650
        hx, hy = k[hand]
        strings.append(f'<line id="{S.id("s" + side)}" x1="{x}" y1="{bar_y}" x2="{540 + hx:.0f}" y2="{GROUND + hy:.0f}" stroke="{INK}" stroke-width="3" opacity="0.8"/>')
    S.svg.extend(strings)
    S.js.append(pop("#" + S.id("bar"), S.at(0.05), 540, bar_y))
    step = (S.at(0.9) - S.at(0.15)) / (len(poses) - 1)
    for i, p in enumerate(poses[1:], 1):
        t = S.at(0.15) + i * step
        a.to(p, t, 0.18, ease="back.out(2)")
        kk = kin(p, 1)
        tilt = 12 if i % 2 else -12
        S.js.append(f'tl.to("#{S.id("bar")}", {{ rotation: {tilt}, transformOrigin: "50% 50%", duration: 0.18 }}, {t:.3f});')
        for side, hand in (("l", "hB"), ("r", "hF")):
            ang = math.radians(tilt)
            bx = 540 + (-110 if side == "l" else 110) * math.cos(ang)
            by = bar_y + (-110 if side == "l" else 110) * math.sin(ang)
            hx, hy = kk[hand]
            S.js.append(f'tl.to("#{S.id("s" + side)}", {{ attr: {{ x1: {bx:.0f}, y1: {by:.0f}, x2: {540 + hx:.0f}, y2: {GROUND + hy:.0f} }}, duration: 0.18, ease: "back.out(2)" }}, {t:.3f});')


def act_sad(S: Stage, sc):
    a = S.fig("a", 540, 1, YOU, mouth="frown")
    a.to(SLUMP, S.at(0.1), 0.5)
    S.svg.append(f'<g id="{S.id("cloud")}" opacity="0"><ellipse cx="540" cy="650" rx="120" ry="52" fill="{OTHER}"/>'
                 f'<circle cx="480" cy="630" r="50" fill="{OTHER}"/><circle cx="580" cy="615" r="60" fill="{OTHER}"/></g>')
    S.js.append(pop("#" + S.id("cloud"), S.at(0.15), 540, 640))
    for i, x in enumerate((470, 520, 570, 615)):
        S.svg.append(f'<line id="{S.id(f"r{i}")}" x1="{x}" y1="710" x2="{x - 6}" y2="735" stroke="#7FD8F2" stroke-width="6" stroke-linecap="round" opacity="0"/>')
        S.js.append(f'tl.fromTo("#{S.id(f"r{i}")}", {{ opacity: 0.9, y: 0 }}, {{ opacity: 0, y: 90, duration: 0.6, ease: "none", repeat: {max(1, int(S.dur / 0.6) - 1)} }}, {S.at(0.2) + i * 0.15:.3f});')


def act_confident(S: Stage, sc):
    a = S.fig("a", 540, 1, YOU)
    a.to(HIPS, S.at(0.1), 0.35, mouth="smile")
    for i, (x, y) in enumerate(((400, 700), (690, 660), (720, 860), (370, 900))):
        S.svg.append(f'<path id="{S.id(f"sp{i}")}" opacity="0" d="M{x} {y - 30} L{x + 9} {y - 9} L{x + 30} {y} L{x + 9} {y + 9} L{x} {y + 30} '
                     f'L{x - 9} {y + 9} L{x - 30} {y} L{x - 9} {y - 9} Z" fill="{GOLD}"/>')
        S.js.append(pop("#" + S.id(f"sp{i}"), S.at(0.25 + i * 0.12), x, y))
    a.hop(S.at(0.6), 30)


def act_compare(S: Stage, sc):
    L, R = sc.get("left", {}) or {}, sc.get("right", {}) or {}
    a, b = S.fig("a", 290, 1, YOU), S.fig("b", 790, -1, THEM)
    a.to(HIPS, S.at(0.15), 0.35, mouth="smile")
    b.to(SLUMP, S.at(0.4), 0.35, mouth="frown")
    S.svg.append(check(S.id("ck"), 290, 660)); S.svg.append(cross(S.id("cx"), 790, 650))
    S.js.append(pop("#" + S.id("ck"), S.at(0.2), 290, 650)); S.js.append(pop("#" + S.id("cx"), S.at(0.45), 790, 650))
    for nm, x, lab, col in (("la", 290, L.get("label", ""), YOU), ("lb", 790, R.get("label", ""), THEM)):
        if lab:
            S.svg.append(f'<text id="{S.id(nm)}" opacity="0" x="{x}" y="{GROUND + 62}" text-anchor="middle" font-family="Oswald" '
                         f'font-size="52" fill="{col}">{esc(str(lab).upper())}</text>')
            S.js.append(pop("#" + S.id(nm), S.at(0.2 if nm == "la" else 0.45), x, GROUND + 45))


def act_wave(S: Stage, sc):
    a, b = S.fig("a", 330, 1, YOU, mouth="smile"), S.fig("b", 760, -1, THEM, mouth="smile")
    for i in range(4):
        a.to(WAVE if i % 2 == 0 else WAVE2, S.at(0.1) + i * 0.22, 0.2)
    a.to(STAND, S.at(0.1) + 0.9, 0.25)
    b.to(WAVE, S.at(0.35), 0.25); b.to(STAND, S.at(0.35) + 0.7, 0.25)


ACTIONS = {"talk": act_talk, "too_close": act_too_close, "touch": act_touch, "stare": act_stare, "think": act_think,
           "realize": act_realize, "phone": act_phone, "protect": act_protect, "walk_away": act_walk_away,
           "group": act_group, "manipulate": act_manipulate, "sad": act_sad, "confident": act_confident,
           "compare": act_compare, "wave": act_wave}

KEYWORDS = [  # first match wins
    ("too_close", r"proximity|too close|stand(s|ing)? (just )?(a little )?(too )?close|personal space|inches|lean(s)? in"),
    ("touch", r"\btouch|shoulder|\bhand on|\bhug|grab"),
    ("stare", r"eye contact|\bstare|\bgaz|blink|look(s|ing)? at you|watch(es|ing)? you"),
    ("phone", r"phone|\btext|message|scroll|notification|social media|online|\bapp\b"),
    ("walk_away", r"walk away|\bleave\b|ignore|cut (them )?off|block them|distance yourself"),
    ("realize", r"recogni|realiz|now you|once you|you'll notice|the truth|that's why"),
    ("protect", r"protect|boundar|say no|hold your ground|stand your ground|defend|push back"),
    ("manipulat", r"manipulat|puppet|control you|guilt|gaslight|pull(ing)? your strings"),
    ("group", r"people|group|friends|others|everyone|crowd|gossip|strangers"),
    ("sad", r"lonely|alone|\bsad\b|hurt|insecur|anxious|anxiety|depress|shame"),
    ("confident", r"confiden|power(ful)?|respect|\bcalm\b|strong|self-worth"),
    ("think", r"\bwhy\b|think|wonder|question|brain|\bmind\b|bias|memory|\?"),
    ("talk", r"talk|\bsay|said|conversation|compliment|\bask|tell|words|voice|tone"),
]


def pick_action(text: str, kind: str, last: str | None) -> str:
    t = text.lower()
    for name, pat in KEYWORDS:
        name = "manipulate" if name == "manipulat" else name
        if name != last and re.search(pat, t):
            return name
    if kind == "compare" and last != "compare":
        return "compare"
    return "think" if last != "think" else "talk"


def stage_svg(sid: str, action: str, dur: float, sc: dict) -> tuple[str, list[str]]:
    S = Stage(sid, dur)
    ACTIONS[action](S, sc)
    figs = "".join(f.markup() for f in S.figs)
    js = list(S.js)
    for f in S.figs:
        js += f.js
    floor = (f'<line x1="60" y1="{GROUND + 4}" x2="1020" y2="{GROUND + 4}" stroke="rgba(185,173,255,0.35)" stroke-width="5" '
             f'stroke-linecap="round" stroke-dasharray="2 18"/>')
    svg = (f'<svg id="{sid}-stage" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="position:absolute; left:0; top:0; overflow:visible">'
           f'<g transform="translate(540 {GROUND}) scale({ZOOM}) translate(-540 {-GROUND})">{floor}{"".join(S.svg)}{figs}</g></svg>')
    js.insert(0, f'tl.fromTo("#{sid}-stage", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.2 }}, 0.02);')
    return svg, js

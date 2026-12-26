"""Acorn Lane Pals cast: five original animal friends drawn as rigged 2D vector cartoons with cairo.

Every character is drawn from its feet (x, y) and takes a Pose. Same file for every episode, so the
cast always looks the same. Owner's rules: original designs only (no pigs, no blue dogs), ages 2-5.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cairo

INK = (0.23, 0.16, 0.12)          # warm dark-brown outline, softer than black for little ones


def hexc(h: str, a: float = 1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def lighten(c, k=0.25):
    return tuple(min(1, v + (1 - v) * k) for v in c[:3]) + (c[3] if len(c) > 3 else 1,)


def darken(c, k=0.2):
    return tuple(v * (1 - k) for v in c[:3]) + (c[3] if len(c) > 3 else 1,)


@dataclass
class Pose:
    t: float = 0.0                 # seconds, drives idle motion
    talk: float = 0.0              # 0..1 mouth open (from the voice loudness)
    blink: float = 0.0             # 0 open .. 1 shut
    emotion: str = "happy"         # happy, joy, sad, surprised, worried, thinking, sleepy, proud, shy
    action: str = "idle"           # idle, wave, point, cheer, think, walk, jump, dance, shrug, nod, clap, hug, hide, spin, sleep
    k: float = 0.0                 # 0..1 progress through the action
    facing: int = 1                # 1 faces right, -1 faces left
    look: tuple = (0.0, 0.0)       # eye direction -1..1
    scale: float = 1.0
    extra: dict = field(default_factory=dict)


# ---------- drawing helpers ----------

def ell(cr, cx, cy, rx, ry, rot=0.0):
    cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(max(rx, 0.01), max(ry, 0.01))
    cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()


def paint(cr, col, line=5.0, shade=None, box=None):
    """Fill the current path with a soft top-left light, then outline it."""
    if shade is not False and box:
        x0, y0, x1, y1 = box
        g = cairo.RadialGradient(x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.3, 0,
                                 x0 + (x1 - x0) * 0.5, y0 + (y1 - y0) * 0.5, max(x1 - x0, y1 - y0) * 0.75)
        g.add_color_stop_rgba(0, *lighten(col, 0.22)); g.add_color_stop_rgba(1, *darken(col, 0.12))
        cr.set_source(g)
    else:
        cr.set_source_rgba(*col)
    if line:
        cr.fill_preserve(); cr.set_source_rgba(*INK); cr.set_line_width(line)
        cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    else:
        cr.fill()


def blob(cr, cx, cy, rx, ry, col, line=5.0, rot=0.0):
    ell(cr, cx, cy, rx, ry, rot); paint(cr, col, line, box=(cx - rx, cy - ry, cx + rx, cy + ry))


def stroke(cr, w, col=INK):
    cr.set_source_rgba(*col); cr.set_line_width(w); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()


def limb(cr, x, y, ang, length, w, col, hand=None, hand_col=None):
    """A rounded arm/leg from (x, y) at angle ang (0 = down). Returns the tip."""
    ex, ey = x + math.sin(ang) * length, y + math.cos(ang) * length
    cr.move_to(x, y); cr.line_to(ex, ey)
    stroke(cr, w + 10); cr.move_to(x, y); cr.line_to(ex, ey); stroke(cr, w, col)
    if hand:
        blob(cr, ex, ey, hand, hand, hand_col or col, 4)
    return ex, ey


def ease(k):
    k = max(0.0, min(1.0, k)); return k * k * (3 - 2 * k)


# ---------- the shared face ----------

def eyes(cr, p: Pose, lx, rx, y, r, iris=(0.16, 0.11, 0.08, 1)):
    lookx, looky = p.look
    emo = p.emotion
    shut = p.blink
    if emo in ("joy",) or p.action == "sleep" or emo == "sleepy" and shut > 0.5:
        for ex in (lx, rx):                       # happy ^^ / sleeping arcs
            cr.new_sub_path()
            if emo == "joy":
                cr.arc(ex, y + r * 0.35, r * 0.75, math.pi * 1.1, math.pi * 1.9)
            else:
                cr.arc_negative(ex, y - r * 0.2, r * 0.7, math.pi * 0.9, math.pi * 0.1)
            stroke(cr, 5.5)
        return
    for ex in (lx, rx):
        ry = r * (1.1 if emo == "surprised" else 1.0) * (1 - 0.92 * shut)
        ell(cr, ex, y, r * 0.86, ry); paint(cr, (1, 1, 1, 1), 4, shade=False)
        if shut < 0.7:
            px, py = ex + lookx * r * 0.28, y + looky * r * 0.22 + r * 0.06
            pr = r * (0.42 if emo == "surprised" else 0.55)
            cr.save(); ell(cr, ex, y, r * 0.86, ry); cr.clip()
            ell(cr, px, py, pr, pr * 1.05); cr.set_source_rgba(*iris); cr.fill()
            ell(cr, px - pr * 0.32, py - pr * 0.38, pr * 0.34, pr * 0.34); cr.set_source_rgba(1, 1, 1, 0.95); cr.fill()
            ell(cr, px + pr * 0.35, py + pr * 0.3, pr * 0.14, pr * 0.14); cr.set_source_rgba(1, 1, 1, 0.8); cr.fill()
            cr.restore()
        if emo == "sleepy":                         # heavy lids
            cr.save(); ell(cr, ex, y, r * 0.86, ry); cr.clip()
            cr.rectangle(ex - r, y - r * 1.2, r * 2, r * 1.05); cr.set_source_rgba(*INK[:3], 0.9); cr.fill(); cr.restore()


def brows(cr, p: Pose, lx, rx, y, r, col=INK):
    emo = p.emotion
    tilt = {"sad": -0.35, "worried": -0.45, "surprised": 0.0, "thinking": 0.2, "proud": 0.15, "shy": -0.2}.get(emo, 0.08)
    lift = {"surprised": -r * 0.55, "worried": -r * 0.2, "sad": -r * 0.05}.get(emo, 0)
    for side, ex in ((-1, lx), (1, rx)):
        a = tilt * side
        if emo == "thinking" and side == 1:
            a, lift2 = -0.3, -r * 0.35
        else:
            lift2 = 0
        cx, cy = ex, y - r * 1.35 + lift + lift2
        cr.move_to(cx - r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a) * side * -1 + r * 0.25 * a * side)
        cr.line_to(cx + r * 0.55 * math.cos(a), cy - r * 0.55 * math.sin(a) * side * -1 - r * 0.25 * a * side)
        stroke(cr, 5.5, col)


def mouth(cr, p: Pose, x, y, w):
    o = p.talk
    emo = p.emotion
    if o > 0.06:
        h = w * (0.18 + 0.62 * o)
        cr.move_to(x - w * 0.5, y)
        cr.curve_to(x - w * 0.45, y + h * 1.25, x + w * 0.45, y + h * 1.25, x + w * 0.5, y)
        cr.curve_to(x + w * 0.2, y - h * 0.12, x - w * 0.2, y - h * 0.12, x - w * 0.5, y)
        cr.close_path()
        cr.set_source_rgba(0.42, 0.12, 0.13, 1); cr.fill_preserve()
        cr.save(); cr.clip(); ell(cr, x, y + h * 0.95, w * 0.3, h * 0.45); cr.set_source_rgba(0.93, 0.45, 0.5, 1); cr.fill(); cr.restore()
        cr.move_to(x - w * 0.5, y)
        cr.curve_to(x - w * 0.45, y + h * 1.25, x + w * 0.45, y + h * 1.25, x + w * 0.5, y)
        cr.curve_to(x + w * 0.2, y - h * 0.12, x - w * 0.2, y - h * 0.12, x - w * 0.5, y)
        stroke(cr, 4.5)
        return
    if emo == "surprised":
        ell(cr, x, y + w * 0.1, w * 0.17, w * 0.22); cr.set_source_rgba(0.42, 0.12, 0.13, 1); cr.fill_preserve(); stroke(cr, 4); return
    bend = {"sad": -0.25, "worried": -0.12, "thinking": 0.02, "shy": 0.12, "sleepy": 0.05}.get(emo, 0.32)
    cr.move_to(x - w * 0.42, y); cr.curve_to(x - w * 0.15, y + w * bend, x + w * 0.15, y + w * bend, x + w * 0.42, y)
    stroke(cr, 5)
    if emo in ("happy", "joy", "proud") and bend > 0.2:
        for s in (-1, 1):
            cr.move_to(x + s * w * 0.42, y - w * 0.05); cr.line_to(x + s * w * 0.5, y + w * 0.04); stroke(cr, 4)


def cheeks(cr, lx, rx, y, r, a=0.45):
    for ex in (lx, rx):
        ell(cr, ex, y, r, r * 0.62); cr.set_source_rgba(1.0, 0.45, 0.5, a); cr.fill()


# ---------- motion shared by everyone ----------

def motion(p: Pose):
    """Body offsets for the action: (dy, lean, squash, arm_l, arm_r, leg_l, leg_r, head_tilt, spin)."""
    t, k, a = p.t, p.k, p.action
    breathe = math.sin(t * 2.2) * 0.012
    dy, lean, sq = 0.0, math.sin(t * 0.9) * 0.02, 1 + breathe
    # limb angle 0 = straight down; the left arm goes outward with negative angles, the right arm with positive
    al, ar = -0.32 - math.sin(t * 1.7) * 0.05, 0.32 + math.sin(t * 1.9) * 0.05
    ll = lr = 0.0
    tilt = math.sin(t * 0.7) * 0.03
    spin = 1.0
    if p.talk > 0.05:
        tilt += math.sin(t * 7) * 0.03; dy -= p.talk * 3
        al -= 0.25 + math.sin(t * 3.1) * 0.15          # talking hands
    if a == "wave":
        ar = 2.55 + math.sin(t * 11) * 0.4
    elif a == "point":
        ar = 1.6
    elif a == "cheer":
        al, ar = -2.7 - math.sin(t * 9) * 0.15, 2.7 + math.sin(t * 9) * 0.15; dy -= abs(math.sin(t * 9)) * 14
    elif a == "think":
        ar, tilt = -2.8, 0.12
    elif a == "clap":
        c = abs(math.sin(t * 8))
        al, ar = 0.55 + c * 0.45, -0.55 - c * 0.45
    elif a == "shrug":
        al, ar = -1.7, 1.7; tilt = 0.12
    elif a == "nod":
        tilt = math.sin(t * 9) * 0.14
    elif a == "walk":
        s = math.sin(t * 9)
        ll, lr = s * 0.45, -s * 0.45; al, ar = -0.3 - s * 0.4, 0.3 - s * 0.4
        dy -= abs(math.cos(t * 9)) * 10; lean = 0.06
    elif a == "jump":
        h = math.sin(math.pi * ease(k))
        dy -= h * 120; sq = 1 + (0.16 if k < 0.12 or k > 0.9 else -0.08 * h)
        al, ar = -1.2 - h * 1.3, 1.2 + h * 1.3; ll, lr = -0.35 * h, 0.35 * h
    elif a == "dance":
        s = math.sin(t * 6)
        lean = s * 0.15; dy -= abs(math.sin(t * 12)) * 12
        al, ar = -1.8 + s * 0.9, 1.8 + s * 0.9; ll, lr = max(s, 0) * 0.4, min(s, 0) * 0.4
    elif a == "hug":
        al, ar = -1.4, 1.4
    elif a == "hide":
        dy += ease(k) * 70; al, ar = 2.75, -2.75
    elif a == "spin":
        spin = math.cos(ease(k) * math.pi * 2)
    elif a == "sleep":
        tilt = 0.25; sq = 1 + math.sin(t * 1.3) * 0.03
    if p.emotion == "sad":
        tilt -= 0.08; dy += 4
    if p.emotion == "shy":
        tilt += 0.1
    return dy, lean, sq, al, ar, ll, lr, tilt, spin


def ground_shadow(cr, x, y, w, lift):
    a = max(0.05, 0.22 - lift / 900)
    ell(cr, x, y + 4, w * (1 - min(lift, 140) / 400), w * 0.16)
    cr.set_source_rgba(0.1, 0.08, 0.05, a); cr.fill()


# ---------- the five friends ----------

class Animal:
    name = "?"
    height = 300
    width = 150
    voice = "af_heart"
    pitch = 1.0

    def draw(self, cr, x, y, p: Pose):
        dy, lean, sq, al, ar, ll, lr, tilt, spin = motion(p)
        ground_shadow(cr, x, y, self.width * 0.55 * p.scale, -dy)
        cr.save(); cr.translate(x, y + dy * p.scale); cr.scale(p.scale * p.facing * spin, p.scale)
        if abs(spin) < 0.08:
            cr.scale(0.08 / max(abs(spin), 1e-3), 1)
        cr.rotate(lean); cr.scale(1 / sq ** 0.5, sq)
        self.body(cr, p, al, ar, ll, lr, tilt)
        cr.restore()

    def body(self, cr, p, al, ar, ll, lr, tilt):
        raise NotImplementedError


class Hazel(Animal):
    """Curious red squirrel with a big curly tail and a green leaf scarf."""
    name, height, width, voice, pitch = "Hazel", 300, 170, "af_bella", 1.14
    fur, belly, scarf = hexc("#d9793a"), hexc("#fbe3c0"), hexc("#5fae4e")

    def body(self, cr, p, al, ar, ll, lr, tilt):
        sw = math.sin(p.t * 2.1) * 0.12
        cr.save(); cr.translate(-38, -70); cr.rotate(sw)       # tail behind
        cr.move_to(10, 0)
        cr.curve_to(-120, 10, -150, -170, -70, -235)
        cr.curve_to(-10, -280, 95, -235, 60, -165)
        cr.curve_to(40, -125, -20, -140, -15, -180)
        cr.curve_to(-55, -150, -50, -70, 25, -35)
        cr.close_path(); paint(cr, self.fur, 5.5, box=(-150, -280, 95, 0))
        for (cx, cy) in ((-95, -120), (-80, -200), (-20, -245), (40, -215)):
            cr.move_to(cx - 12, cy); cr.curve_to(cx - 4, cy - 10, cx + 6, cy - 8, cx + 12, cy + 2); stroke(cr, 3.5, darken(self.fur, 0.22))
        cr.restore()
        for s, a in ((-1, ll), (1, lr)):                       # feet
            cr.save(); cr.translate(s * 30, -40); cr.rotate(-a)
            blob(cr, s * 6, 34, 30, 15, darken(self.fur, 0.08), 4.5); cr.restore()
        blob(cr, 0, -95, 62, 74, self.fur)                    # body
        blob(cr, 0, -82, 38, 50, self.belly, 0)
        cr.save(); cr.translate(0, -165); cr.rotate(tilt)     # head
        for s in (-1, 1):                                     # ears with tufts
            cr.move_to(s * 30, -58); cr.curve_to(s * 34, -110, s * 62, -112, s * 66, -66); cr.close_path()
            paint(cr, self.fur, 5, box=(s * 30 - 20, -112, s * 66 + 20, -58))
            cr.move_to(s * 50, -100); cr.line_to(s * 56, -118); cr.line_to(s * 60, -102); stroke(cr, 4)
        blob(cr, 0, -40, 72, 64, self.fur)
        blob(cr, 0, -18, 44, 32, self.belly, 0)
        eyes(cr, p, -27, 27, -48, 17); brows(cr, p, -27, 27, -48, 17)
        cheeks(cr, -48, 48, -18, 11)
        blob(cr, 0, -26, 9, 7, hexc("#5a2e22"), 3)
        mouth(cr, p, 0, -12, 30)
        cr.restore()
        cr.move_to(-50, -150); cr.curve_to(-20, -130, 20, -130, 50, -150)   # scarf
        cr.curve_to(46, -132, -46, -132, -50, -150); cr.close_path(); paint(cr, self.scarf, 4.5, box=(-50, -150, 50, -128))
        cr.move_to(28, -137); cr.curve_to(40, -110, 34, -98, 52, -92); cr.curve_to(46, -110, 52, -122, 42, -138)
        cr.close_path(); paint(cr, self.scarf, 4, box=(28, -138, 52, -92))
        limb(cr, -46, -135, al, 52, 15, self.fur, 13)
        limb(cr, 46, -135, ar, 52, 15, self.fur, 13)


class Puddle(Animal):
    """Giggly yellow duckling with a blue bow and splashy feet."""
    name, height, width, voice, pitch = "Puddle", 220, 150, "af_sky", 1.2
    feather, beak, bow = hexc("#ffd84a"), hexc("#ff9a2e"), hexc("#3d8fe0")

    def body(self, cr, p, al, ar, ll, lr, tilt):
        for s, a in ((-1, ll), (1, lr)):
            cr.save(); cr.translate(s * 22, -28); cr.rotate(-a)
            cr.move_to(-18 + s * 4, 28); cr.line_to(0, 0); cr.line_to(20 + s * 4, 28); cr.close_path()
            paint(cr, self.beak, 4, box=(-18, 0, 20, 28)); cr.restore()
        blob(cr, 0, -75, 70, 58, self.feather)
        flap = math.sin(p.t * 14) * 0.35 if p.action in ("cheer", "jump", "dance", "wave") else 0
        for s, a in ((-1, al), (1, ar)):                     # wings
            cr.save(); cr.translate(s * 58, -90); cr.rotate(-(a + s * 0.32) * 0.6 - s * flap)
            cr.move_to(0, 0); cr.curve_to(s * 34, 10, s * 30, 52, s * 4, 50); cr.close_path()
            paint(cr, darken(self.feather, 0.05), 4.5, box=(-34, 0, 34, 52)); cr.restore()
        cr.save(); cr.translate(0, -135); cr.rotate(tilt)
        blob(cr, 0, -30, 56, 52, self.feather)
        cr.move_to(-4, -80); cr.curve_to(-10, -104, 10, -110, 6, -86); cr.curve_to(16, -102, 26, -96, 14, -78)
        paint(cr, self.feather, 4, box=(-10, -110, 26, -78))
        eyes(cr, p, -22, 22, -40, 13); brows(cr, p, -22, 22, -40, 13)
        cheeks(cr, -38, 38, -18, 9)
        o = p.talk
        cr.move_to(-26, -18); cr.curve_to(-20, -32, 20, -32, 26, -18); cr.curve_to(14, -12, -14, -12, -26, -18)
        cr.close_path(); paint(cr, self.beak, 4, box=(-26, -32, 26, -12))
        dyb = 4 + o * 18
        cr.move_to(-20, -16); cr.curve_to(-12, -14 + dyb, 12, -14 + dyb, 20, -16); cr.close_path()
        paint(cr, darken(self.beak, 0.12), 4, box=(-20, -16, 20, -14 + dyb))
        for s in (-1, 1):                                     # bow
            cr.move_to(30, -70); cr.line_to(30 + s * 22, -84 - s * 6); cr.line_to(30 + s * 22, -58 - s * 6); cr.close_path()
            paint(cr, self.bow, 4, box=(8, -90, 52, -52))
        blob(cr, 30, -71, 7, 7, darken(self.bow, 0.1), 3)
        cr.restore()


class Bramble(Animal):
    """Shy little hedgehog in a red knitted hat."""
    name, height, width, voice, pitch = "Bramble", 230, 170, "bm_lewis", 1.32
    spikes, face, hat = hexc("#7a5236"), hexc("#f3d2a8"), hexc("#d9453b")

    def body(self, cr, p, al, ar, ll, lr, tilt):
        for s, a in ((-1, ll), (1, lr)):
            cr.save(); cr.translate(s * 26, -30); cr.rotate(-a); blob(cr, s * 5, 26, 22, 12, darken(self.face, 0.15), 4); cr.restore()
        cr.save(); cr.translate(0, -88)                       # spiky back
        n = 15
        cr.move_to(-72, 30)
        for i in range(n + 1):
            a = math.pi * (1.05 - 1.1 * i / n)
            r1, r2 = 70, 98 + 6 * math.sin(i * 1.7)
            am = a + math.pi * 1.1 / n / 2
            cr.line_to(math.cos(a) * r1, -math.sin(a) * r1 * 1.05)
            cr.line_to(math.cos(am) * r2, -math.sin(am) * r2 * 1.02)
        cr.line_to(72, 30); cr.close_path(); paint(cr, self.spikes, 5, box=(-98, -100, 98, 30))
        cr.restore()
        blob(cr, 0, -70, 58, 56, self.face)
        cr.save(); cr.translate(0, -128); cr.rotate(tilt + (0.1 if p.emotion == "shy" else 0))
        blob(cr, 0, -22, 54, 46, self.face)
        cr.move_to(38, -26); cr.curve_to(70, -22, 74, -8, 50, -2); stroke(cr, 0)
        blob(cr, 0, -6, 10, 8, hexc("#2b1d16"), 3)
        eyes(cr, p, -22, 22, -30, 12); brows(cr, p, -22, 22, -30, 12)
        cheeks(cr, -36, 36, -8, 9, 0.5 if p.emotion != "shy" else 0.8)
        mouth(cr, p, 0, 8, 22)
        cr.move_to(-50, -44); cr.curve_to(-48, -100, 48, -100, 50, -44); cr.close_path()   # hat
        paint(cr, self.hat, 5, box=(-50, -100, 50, -44))
        for i in range(-3, 4):
            cr.move_to(i * 12, -48); cr.line_to(i * 11, -86); stroke(cr, 2.5, darken(self.hat, 0.2))
        cr.rectangle(-54, -52, 108, 14); paint(cr, lighten(self.hat, 0.45), 4, shade=False)
        blob(cr, 0, -102, 15, 15, (1, 0.97, 0.92, 1), 4)
        cr.restore()
        limb(cr, -44, -92, al, 38, 13, darken(self.face, 0.1), 11)
        limb(cr, 44, -92, ar, 38, 13, darken(self.face, 0.1), 11)


class Otis(Animal):
    """Playful otter in a blue striped shirt who loves the pond."""
    name, height, width, voice, pitch = "Otis", 330, 150, "am_michael", 1.18
    fur, face, shirt = hexc("#8a5b3d"), hexc("#e9cfae"), hexc("#3f7fd0")

    def body(self, cr, p, al, ar, ll, lr, tilt):
        sw = math.sin(p.t * 1.8) * 0.1
        cr.save(); cr.translate(-26, -40); cr.rotate(0.9 + sw)          # thick tail
        cr.move_to(0, -22); cr.curve_to(-40, 10, -80, 50, -125, 62); cr.curve_to(-80, 70, -30, 50, 4, 24); cr.close_path()
        paint(cr, darken(self.fur, 0.05), 5, box=(-110, -12, 0, 70)); cr.restore()
        for s, a in ((-1, ll), (1, lr)):
            cr.save(); cr.translate(s * 24, -36); cr.rotate(-a); blob(cr, s * 6, 30, 24, 12, darken(self.fur, 0.15), 4); cr.restore()
        cr.move_to(-46, -40); cr.curve_to(-62, -120, -50, -190, 0, -200)
        cr.curve_to(50, -190, 62, -120, 46, -40); cr.curve_to(20, -20, -20, -20, -46, -40); cr.close_path()
        paint(cr, self.fur, 5, box=(-62, -200, 62, -20))
        cr.save(); cr.move_to(-46, -40); cr.curve_to(-62, -120, -50, -190, 0, -200)
        cr.curve_to(50, -190, 62, -120, 46, -40); cr.curve_to(20, -20, -20, -20, -46, -40); cr.clip()
        cr.rectangle(-70, -175, 140, 105); cr.set_source_rgba(*self.shirt); cr.fill()
        for i in range(4):
            cr.rectangle(-70, -160 + i * 26, 140, 9); cr.set_source_rgba(1, 1, 1, 0.92); cr.fill()
        cr.restore()
        cr.move_to(-46, -40); cr.curve_to(-62, -120, -50, -190, 0, -200)
        cr.curve_to(50, -190, 62, -120, 46, -40); stroke(cr, 5)
        cr.save(); cr.translate(0, -205); cr.rotate(tilt)
        for s in (-1, 1):
            blob(cr, s * 46, -68, 15, 13, self.fur, 4.5)
        blob(cr, 0, -40, 60, 52, self.fur)
        blob(cr, 0, -16, 42, 28, self.face, 4)
        eyes(cr, p, -24, 24, -50, 13); brows(cr, p, -24, 24, -50, 13)
        blob(cr, 0, -28, 13, 9, hexc("#2b1d16"), 3)
        for s in (-1, 1):
            for j in (-1, 1):
                cr.move_to(s * 24, -20 + j * 4); cr.line_to(s * 62, -26 + j * 9); stroke(cr, 2.5)
        mouth(cr, p, 0, -8, 24)
        cr.restore()
        limb(cr, -44, -160, al, 54, 14, self.fur, 12)
        limb(cr, 44, -160, ar, 54, 14, self.fur, 12)


class GrannyMoss(Animal):
    """Wise, slow, kind old tortoise with round glasses and a daisy on her mossy shell. She teaches the real fact."""
    name, height, width, voice, pitch = "Granny Moss", 260, 220, "bf_emma", 0.97
    skin, shell, moss = hexc("#b9c97a"), hexc("#6f8f45"), hexc("#4f7a3a")

    def body(self, cr, p, al, ar, ll, lr, tilt):
        for s, a in ((-1, ll), (1, lr)):
            cr.save(); cr.translate(s * 50, -34); cr.rotate(-a * 0.5); blob(cr, 0, 18, 24, 22, self.skin, 4.5); cr.restore()
        cr.move_to(-100, -40); cr.curve_to(-104, -170, 104, -170, 100, -40); cr.close_path()   # shell
        paint(cr, self.shell, 5.5, box=(-104, -170, 104, -40))
        cr.save(); cr.move_to(-100, -40); cr.curve_to(-104, -170, 104, -170, 100, -40); cr.clip()
        for (hx, hy) in ((0, -110), (-58, -78), (58, -78), (-34, -150), (34, -150)):
            cr.new_sub_path()
            for i in range(6):
                a = math.pi / 3 * i
                cr.line_to(hx + math.cos(a) * 30, hy + math.sin(a) * 26)
            cr.close_path(); cr.set_source_rgba(*lighten(self.shell, 0.18)); cr.fill_preserve(); stroke(cr, 3.5, darken(self.shell, 0.3))
        cr.restore()
        cr.rectangle(-104, -52, 208, 18); paint(cr, hexc("#e7d49a"), 4.5, shade=False)
        for i in range(5):                                    # moss tufts + daisy
            blob(cr, -50 + i * 22, -152 + abs(i - 2) * 8, 14, 9, self.moss, 3)
        for i in range(8):
            a = i * math.pi / 4
            blob(cr, 38 + math.cos(a) * 12, -150 + math.sin(a) * 12, 7, 5, (1, 1, 1, 1), 2.5, a)
        blob(cr, 38, -150, 6, 6, hexc("#ffcc33"), 2.5)
        cr.save(); cr.translate(70, -120); cr.rotate(tilt * 0.8)    # neck + head, a little forward
        cr.move_to(-14, 10); cr.curve_to(-10, -30, 0, -50, 10, -56); cr.line_to(34, -50); cr.curve_to(26, -30, 22, -6, 22, 14)
        cr.close_path(); paint(cr, self.skin, 5, box=(-14, -56, 34, 14))
        cr.translate(18, -82)
        blob(cr, 0, 0, 52, 44, self.skin)
        eyes(cr, p, -18, 20, -6, 11); brows(cr, p, -18, 20, -6, 11, darken(self.skin, 0.55))
        for ex in (-18, 20):                                  # glasses
            ell(cr, ex, -6, 16, 15); stroke(cr, 4, hexc("#6b4a2b"))
        cr.move_to(-2, -8); cr.line_to(4, -8); stroke(cr, 4, hexc("#6b4a2b"))
        cheeks(cr, -32, 34, 16, 8, 0.4)
        mouth(cr, p, 2, 22, 26)
        cr.restore()

        limb(cr, -88, -88, al, 40, 16, self.skin, 13)
        limb(cr, 88, -88, ar, 40, 16, self.skin, 13)


CAST = {c.name: c() for c in (Hazel, Puddle, Bramble, Otis, GrannyMoss)}
NARRATOR = {"name": "Narrator", "voice": "bf_emma", "pitch": 1.0}

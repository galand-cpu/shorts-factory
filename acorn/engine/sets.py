"""Acorn Lane places, painted once per scene into a big still layer, plus cheap living details drawn every frame
(clouds, butterflies, rain, snow, leaves, fireflies, water sparkle)."""
from __future__ import annotations

import math
import random

import cairo

from .cast import INK, darken, ell, hexc, lighten, paint, stroke

W, H = 1920, 1080
GROUND = 900                       # where the feet stand, in world pixels
ZOOMS = (1.0, 1.3, 1.6)            # camera framings; each scene layer is painted once per zoom, so frames only slide it

SETS = ["lane", "pond", "meadow", "forest", "garden", "home"]
TIMES = ["morning", "day", "sunset", "night"]
WEATHER = ["clear", "rain", "snow", "leaves", "wind"]

SKY = {"morning": ("#ffd9b8", "#bfe3ff"), "day": ("#8fd0ff", "#e3f5ff"),
       "sunset": ("#ff9e6e", "#ffd88f"), "night": ("#1b2550", "#3c4a85")}
GRASS = {"spring": "#8fd16a", "summer": "#74c25a", "autumn": "#c9b45a", "winter": "#e9f1f7"}
LEAF = {"spring": "#6cc25a", "summer": "#4da64a", "autumn": "#e58a35", "winter": "#9bb7a2"}


def tint(c, time):
    if time == "night":
        return tuple(v * f for v, f in zip(c[:3], (0.42, 0.48, 0.72))) + (c[3],)
    if time == "sunset":
        return tuple(min(1, v * f) for v, f in zip(c[:3], (1.08, 0.9, 0.8))) + (c[3],)
    return c


def _sky(cr, time, weather="clear"):
    top, bot = SKY[time]
    if weather in ("rain", "snow") and time != "night":
        top, bot = ("#9aa9b8", "#d6dde4") if weather == "rain" else ("#c9d6e3", "#eef3f7")
    g = cairo.LinearGradient(0, 0, 0, GROUND); g.add_color_stop_rgba(0, *hexc(top)); g.add_color_stop_rgba(1, *hexc(bot))
    cr.set_source(g); cr.paint()
    if time == "night":
        rnd = random.Random(7)
        for _ in range(140):
            x, y, r = rnd.uniform(0, W), rnd.uniform(0, GROUND * 0.7), rnd.uniform(1, 3)
            ell(cr, x, y, r, r); cr.set_source_rgba(1, 1, 0.9, rnd.uniform(0.5, 1)); cr.fill()
        ell(cr, 1560, 170, 70, 70); cr.set_source_rgba(1, 0.97, 0.82, 1); cr.fill()
        ell(cr, 1590, 150, 62, 62); cr.set_source_rgba(*hexc(top)); cr.fill()
    elif weather not in ("rain", "snow"):
        sx, sy = (1600, 170) if time != "sunset" else (1450, 560)
        for r, a in ((190, 0.12), (130, 0.2)):
            ell(cr, sx, sy, r, r); cr.set_source_rgba(1, 0.95, 0.6, a); cr.fill()
        ell(cr, sx, sy, 80, 80); cr.set_source_rgba(1, 0.86, 0.35, 1); cr.fill()


def _hills(cr, y, amp, col, seed, time):
    rnd = random.Random(seed)
    cr.move_to(-50, H)
    cr.line_to(-50, y)
    x = -50
    while x < W + 100:
        nx = x + rnd.uniform(260, 480); ny = y - rnd.uniform(0, amp)
        cr.curve_to(x + (nx - x) * 0.4, ny - amp * 0.3, x + (nx - x) * 0.6, ny - amp * 0.3, nx, y - rnd.uniform(0, amp * 0.4))
        x = nx
    cr.line_to(W + 100, H); cr.close_path(); cr.set_source_rgba(*tint(hexc(col), time)); cr.fill()


def _ground(cr, season, time, weather):
    g = hexc(GRASS["winter" if weather == "snow" else season])
    cr.rectangle(0, GROUND - 60, W, H); cr.set_source_rgba(*tint(g, time)); cr.fill()
    cr.move_to(0, GROUND - 60)
    for i in range(13):
        cr.curve_to(i * 160 + 50, GROUND - 82, i * 160 + 110, GROUND - 82, (i + 1) * 160, GROUND - 60)
    cr.line_to(W, GROUND - 40); cr.line_to(0, GROUND - 40); cr.close_path(); cr.set_source_rgba(*tint(lighten(g, 0.12), time)); cr.fill()
    rnd = random.Random(3)
    for _ in range(90):                               # grass tufts
        x, y = rnd.uniform(0, W), rnd.uniform(GROUND - 40, H)
        for d in (-6, 0, 6):
            cr.move_to(x + d, y); cr.line_to(x + d * 1.6, y - rnd.uniform(10, 20))
        stroke(cr, 3, tint(darken(g, 0.2), time))


def _tree(cr, x, y, h, season, time, round_door=False):
    trunk = tint(hexc("#8a5a35"), time)
    cr.move_to(x - h * 0.09, y); cr.curve_to(x - h * 0.07, y - h * 0.4, x - h * 0.05, y - h * 0.55, x - h * 0.04, y - h * 0.65)
    cr.line_to(x + h * 0.04, y - h * 0.65); cr.curve_to(x + h * 0.05, y - h * 0.55, x + h * 0.07, y - h * 0.4, x + h * 0.09, y)
    cr.close_path(); paint(cr, trunk, 5, box=(x - h * 0.1, y - h * 0.65, x + h * 0.1, y))
    if round_door:
        dw = h * 0.055
        cr.move_to(x - dw, y); cr.line_to(x - dw, y - dw * 1.6); cr.arc(x, y - dw * 1.6, dw, math.pi, 0); cr.line_to(x + dw, y)
        cr.close_path(); paint(cr, tint(hexc("#c0412f"), time), 4.5, shade=False)
        ell(cr, x + dw * 0.55, y - dw * 1.0, 4, 4); cr.set_source_rgba(1, 0.85, 0.3, 1); cr.fill()
        win = (1, 0.85, 0.45, 1) if time == "night" else tint(hexc("#bfe6ff"), time)
        ell(cr, x, y - h * 0.4, h * 0.035, h * 0.035); paint(cr, win, 4, shade=False)
    leaf = tint(hexc(LEAF[season]), time)
    if season == "winter":
        for (dx, dy) in ((-0.15, -0.72), (0.15, -0.75), (0, -0.85)):
            cr.move_to(x, y - h * 0.62); cr.line_to(x + dx * h * 1.4, y + dy * h); stroke(cr, 9, trunk)
        return
    for (dx, dy, r) in ((-0.2, -0.7, 0.2), (0.2, -0.72, 0.2), (0, -0.88, 0.24), (-0.05, -0.68, 0.2)):
        ell(cr, x + dx * h, y + dy * h, r * h, r * h * 0.85)
        paint(cr, leaf, 5, box=(x + (dx - r) * h, y + (dy - r) * h, x + (dx + r) * h, y + (dy + r) * h))
    if season == "autumn" or season == "summer":
        rnd = random.Random(int(x))
        for _ in range(8):
            ell(cr, x + rnd.uniform(-0.3, 0.3) * h, y - rnd.uniform(0.6, 1.0) * h, 9, 9)
            cr.set_source_rgba(*tint(hexc("#e2483a" if season == "summer" else "#b5492c"), time)); cr.fill()


def _house_stump(cr, x, y, w, col, roof, time):
    cr.move_to(x - w / 2, y); cr.line_to(x - w / 2 * 0.92, y - w * 0.8); cr.line_to(x + w / 2 * 0.92, y - w * 0.8); cr.line_to(x + w / 2, y)
    cr.close_path(); paint(cr, tint(hexc(col), time), 5, box=(x - w / 2, y - w * 0.8, x + w / 2, y))
    ell(cr, x, y - w * 0.8, w * 0.47, w * 0.11); paint(cr, tint(hexc("#e8c28e"), time), 4.5, shade=False)
    cr.move_to(x - w * 0.6, y - w * 0.86); cr.curve_to(x - w * 0.4, y - w * 1.45, x + w * 0.4, y - w * 1.45, x + w * 0.6, y - w * 0.86)
    cr.close_path(); paint(cr, tint(hexc(roof), time), 5, box=(x - w * 0.6, y - w * 1.45, x + w * 0.6, y - w * 0.86))
    for i in range(5):
        ell(cr, x - w * 0.36 + i * w * 0.18, y - w * 1.08 - abs(i - 2) * -w * 0.03, w * 0.05, w * 0.05)
        cr.set_source_rgba(1, 1, 1, 0.85); cr.fill()
    win = (1, 0.85, 0.45, 1) if time == "night" else tint(hexc("#bfe6ff"), time)
    ell(cr, x - w * 0.18, y - w * 0.5, w * 0.1, w * 0.1); paint(cr, win, 4, shade=False)
    cr.rectangle(x + w * 0.04, y - w * 0.42, w * 0.2, w * 0.42); paint(cr, tint(hexc("#8a5a35"), time), 4, shade=False)


def _flowers(cr, seed, n, y0, y1, time):
    rnd = random.Random(seed)
    cols = ["#ff6b8a", "#ffd23f", "#ffffff", "#b98cff", "#ff8c42"]
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(y0, y1); c = hexc(rnd.choice(cols))
        cr.move_to(x, y); cr.line_to(x, y + 22); stroke(cr, 3, tint(hexc("#3f8f3a"), time))
        for i in range(5):
            a = i * 2 * math.pi / 5
            ell(cr, x + math.cos(a) * 8, y + math.sin(a) * 8, 7, 7); cr.set_source_rgba(*tint(c, time)); cr.fill()
        ell(cr, x, y, 5, 5); cr.set_source_rgba(*tint(hexc("#ffb400"), time)); cr.fill()


def _fence(cr, y, time):
    wood = tint(hexc("#d9a86c"), time)
    for i in range(0, W + 80, 80):
        cr.move_to(i, y); cr.line_to(i, y - 80); cr.line_to(i + 15, y - 98); cr.line_to(i + 30, y - 80); cr.line_to(i + 30, y)
        cr.close_path(); paint(cr, wood, 4, shade=False)
    for yy in (y - 62, y - 28):
        cr.rectangle(0, yy, W, 12); paint(cr, darken(wood, 0.08), 4, shade=False)


def _pond(cr, time):
    water = tint(hexc("#5cb8e6"), time)
    ell(cr, W * 0.5, GROUND - 95, 760, 58); paint(cr, water, 6, box=(W * 0.5 - 760, GROUND - 153, W * 0.5 + 760, GROUND - 37))
    rnd = random.Random(11)
    for _ in range(6):
        x = rnd.uniform(400, 1500); y = rnd.uniform(GROUND - 125, GROUND - 65)
        cr.move_to(x, y); cr.arc(x, y, 26, 0.3, 2 * math.pi - 0.3); cr.close_path(); paint(cr, tint(hexc("#59a845"), time), 4, shade=False)
    for x in (130, 190, 1720, 1790, 1850):
        cr.move_to(x, GROUND - 40); cr.curve_to(x - 6, GROUND - 120, x + 10, GROUND - 200, x + 4, GROUND - 240); stroke(cr, 7, tint(hexc("#4f8f3a"), time))
        ell(cr, x + 4, GROUND - 210, 9, 36); paint(cr, tint(hexc("#8a5a35"), time), 3, shade=False)


def _home(cr, time):
    wall = hexc("#f4d9a8") if time != "night" else hexc("#e0b878")
    cr.rectangle(0, 0, W, GROUND); cr.set_source_rgba(*wall); cr.fill()
    for i in range(0, W, 120):
        cr.move_to(i, 0); cr.line_to(i, GROUND); stroke(cr, 3, darken(wall, 0.08))
    cr.rectangle(0, GROUND - 60, W, H); cr.set_source_rgba(*hexc("#b9824f")); cr.fill()
    for i in range(0, W, 180):
        cr.move_to(i, GROUND - 60); cr.line_to(i - 60, H); stroke(cr, 3, hexc("#9a6a3c"))
    ell(cr, W * 0.5, GROUND + 60, 620, 90); paint(cr, hexc("#d9534f"), 5, shade=False)
    ell(cr, W * 0.5, GROUND + 60, 480, 64); stroke(cr, 6, hexc("#f2c94c"))
    cx, cy = 960, 330                                   # round window
    sky = hexc(SKY[time][1]) if time != "night" else hexc("#24306b")
    ell(cr, cx, cy, 150, 150); paint(cr, sky, 10, shade=False)
    if time == "night":
        ell(cr, cx + 40, cy - 40, 30, 30); cr.set_source_rgba(1, 0.97, 0.8, 1); cr.fill()
    cr.move_to(cx - 150, cy); cr.line_to(cx + 150, cy); cr.move_to(cx, cy - 150); cr.line_to(cx, cy + 150); stroke(cr, 9)
    cr.rectangle(120, 260, 320, 520); paint(cr, hexc("#a8693a"), 5, shade=False)       # bookshelf
    rnd = random.Random(5)
    for sh in range(4):
        y = 300 + sh * 125
        cr.move_to(120, y + 110); cr.line_to(440, y + 110); stroke(cr, 6)
        x = 140
        while x < 410:
            bw = rnd.uniform(18, 34); bh = rnd.uniform(60, 100)
            cr.rectangle(x, y + 110 - bh, bw, bh); paint(cr, hexc(rnd.choice(["#e05a47", "#3f7fd0", "#f2c94c", "#5fae4e", "#9b6bd6"])), 3, shade=False)
            x += bw + 4
    cr.rectangle(1480, 560, 300, 260); paint(cr, hexc("#7a4d2b"), 5, shade=False)          # armchair
    ell(cr, 1630, 560, 170, 90); paint(cr, hexc("#5fae4e"), 5)
    cr.rectangle(1500, 600, 260, 140); paint(cr, hexc("#6cc25a"), 5)
    lamp = (1, 0.88, 0.5, 0.35 if time == "night" else 0.15)
    ell(cr, 1350, 420, 200, 200); cr.set_source_rgba(*lamp); cr.fill()
    cr.move_to(1350, 800); cr.line_to(1350, 470); stroke(cr, 8, hexc("#6b4a2b"))
    cr.move_to(1290, 470); cr.line_to(1410, 470); cr.line_to(1380, 390); cr.line_to(1320, 390); cr.close_path(); paint(cr, hexc("#ffcf6e"), 5, shade=False)


def paint_set(name, time="day", weather="clear", season="spring", zoom=1.0) -> cairo.ImageSurface:
    """The still layer for one scene at one camera zoom (zoom times bigger than the frame)."""
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W * zoom), int(H * zoom))
    cr = cairo.Context(s); cr.scale(zoom, zoom)
    if name == "home":
        _home(cr, time); s.flush(); return s
    _sky(cr, time, weather)
    far = {"forest": "#6d9c6a", "pond": "#8fc0a0"}.get(name, "#9fd08a")
    if weather == "snow":
        far = "#dfe9f2"
    _hills(cr, GROUND - 330, 120, far, 1, time)
    _hills(cr, GROUND - 210, 90, "#f2f6fa" if weather == "snow" else "#7fbf68", 2, time)
    if name == "forest":
        for i, x in enumerate((80, 380, 700, 1250, 1560, 1850)):
            _tree(cr, x, GROUND - 40, 760 + (i % 3) * 120, season, time)
    _ground(cr, season, time, weather)
    if name == "lane":
        _tree(cr, 320, GROUND - 60, 820, season, time, round_door=True)
        _house_stump(cr, 1180, GROUND - 70, 230, "#c98b55", "#e05a47", time)
        _house_stump(cr, 1600, GROUND - 80, 200, "#b97b48", "#4f7fd0", time)
        cr.move_to(700, H); cr.curve_to(820, GROUND + 40, 1000, GROUND - 10, 1200, GROUND - 60)
        cr.line_to(1300, GROUND - 60); cr.curve_to(1100, GROUND - 10, 960, GROUND + 60, 960, H); cr.close_path()
        paint(cr, tint(hexc("#e8cf9a"), time), 4, shade=False)
        _flowers(cr, 4, 26, GROUND - 40, GROUND + 120, time)
    elif name == "pond":
        _tree(cr, 1650, GROUND - 120, 700, season, time)
        _pond(cr, time)
    elif name == "meadow":
        _tree(cr, 1500, GROUND - 200, 520, season, time)
        if weather != "snow":
            _flowers(cr, 9, 60, GROUND - 60, H - 20, time)
    elif name == "forest":
        rnd = random.Random(21)
        for _ in range(7):
            x = rnd.uniform(100, 1800); y = rnd.uniform(GROUND - 30, GROUND + 100)
            cr.rectangle(x - 6, y - 26, 12, 26); paint(cr, tint(hexc("#f6e7cf"), time), 3, shade=False)
            ell(cr, x, y - 28, 26, 16); paint(cr, tint(hexc("#e0473a"), time), 3.5, shade=False)
    elif name == "garden":
        _fence(cr, GROUND - 120, time)
        for row in range(2):
            y = GROUND + 40 + row * 90
            cr.rectangle(0, y - 18, W, 36); cr.set_source_rgba(*tint(hexc("#8a5a35"), time)); cr.fill()
            for i in range(14):
                x = 60 + i * 135 + row * 60
                if (i + row) % 2:
                    for d in (-10, 0, 10):
                        cr.move_to(x, y - 10); cr.line_to(x + d, y - 46); stroke(cr, 6, tint(hexc("#4da64a"), time))
                    cr.move_to(x - 10, y - 12); cr.line_to(x, y + 10); cr.line_to(x + 10, y - 12); cr.close_path(); paint(cr, tint(hexc("#ff8c2e"), time), 3, shade=False)
                else:
                    ell(cr, x, y - 18, 30, 24); paint(cr, tint(hexc("#7cc26a"), time), 4)
        for x in (300, 1650):
            cr.move_to(x, GROUND - 120); cr.line_to(x, GROUND - 400); stroke(cr, 7, tint(hexc("#4f8f3a"), time))
            for i in range(12):
                a = i * math.pi / 6
                ell(cr, x + math.cos(a) * 46, GROUND - 400 + math.sin(a) * 46, 26, 12, a); cr.set_source_rgba(*tint(hexc("#ffd23f"), time)); cr.fill()
            ell(cr, x, GROUND - 400, 34, 34); paint(cr, tint(hexc("#7a4d2b"), time), 4)
    if weather == "snow":
        for x in range(0, W, 140):
            ell(cr, x + 70, GROUND - 50, 120, 22); cr.set_source_rgba(1, 1, 1, 0.9); cr.fill()
    s.flush()
    return s


# ---------- living details, drawn every frame in world space ----------

def life(cr, name, time, weather, t, season="spring"):
    rnd = random.Random(99)
    if name != "home":
        for i in range(4):                                  # clouds
            y = 120 + i * 70 + rnd.uniform(-20, 20)
            x = (rnd.uniform(0, W) + t * (12 + i * 4)) % (W + 600) - 300
            c = (1, 1, 1, 0.85) if time != "night" else (0.7, 0.75, 0.95, 0.35)
            if weather == "rain":
                c = (0.78, 0.8, 0.86, 0.95)
            for dx, dy, r in ((0, 0, 60), (60, -20, 70), (130, 0, 55), (65, 15, 60)):
                ell(cr, x + dx, y + dy, r * 1.3, r * 0.8); cr.set_source_rgba(*c); cr.fill()
    if weather == "rain":
        for i in range(160):
            x = (rnd.uniform(0, W) + t * 120) % W; y = (rnd.uniform(0, H) + t * 900) % H
            cr.move_to(x, y); cr.line_to(x - 6, y + 26); stroke(cr, 3, (0.75, 0.85, 1, 0.6))
    elif weather == "snow":
        for i in range(120):
            x = (rnd.uniform(0, W) + math.sin(t + i) * 30) % W; y = (rnd.uniform(0, H) + t * (60 + i % 40)) % H
            r = 3 + i % 4
            ell(cr, x, y, r, r); cr.set_source_rgba(1, 1, 1, 0.9); cr.fill()
    elif weather == "leaves" or season == "autumn":
        for i in range(22):
            x = (rnd.uniform(0, W) + t * 60 + math.sin(t * 2 + i) * 40) % W; y = (rnd.uniform(0, H) + t * 80) % H
            ell(cr, x, y, 12, 6, t * 2 + i); cr.set_source_rgba(*hexc(rnd.choice(["#e58a35", "#d9453b", "#f2c94c"]))); cr.fill()
    if time == "night" and name != "home":
        for i in range(18):                                 # fireflies
            x = rnd.uniform(0, W) + math.sin(t * 0.7 + i) * 40; y = rnd.uniform(GROUND - 400, GROUND) + math.cos(t * 0.9 + i) * 30
            a = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
            ell(cr, x, y, 14, 14); cr.set_source_rgba(1, 0.95, 0.4, 0.18 * a); cr.fill()
            ell(cr, x, y, 4, 4); cr.set_source_rgba(1, 1, 0.6, a); cr.fill()
    elif weather == "clear" and name in ("meadow", "garden", "lane"):
        for i in range(3):                                  # butterflies
            x = (rnd.uniform(0, W) + t * 50) % W; y = GROUND - 250 + math.sin(t * 1.5 + i * 2) * 80
            f = abs(math.sin(t * 12 + i))
            col = hexc(["#ff8fb1", "#9b8cff", "#ffd23f"][i])
            for s in (-1, 1):
                ell(cr, x + s * 9 * f, y, 10 * f + 2, 12); cr.set_source_rgba(*col); cr.fill()
    if name == "pond":
        for i in range(10):
            x = 500 + i * 95 + math.sin(t + i) * 10; y = GROUND - 120 + (i % 3) * 22
            a = 0.4 + 0.4 * math.sin(t * 2 + i)
            cr.move_to(x - 18, y); cr.line_to(x + 18, y); stroke(cr, 3, (1, 1, 1, a))


def night_shade(cr, time):
    """Dims the friends to match the scene light (drawn over them, under the teaching card)."""
    if time == "night":
        cr.set_operator(cairo.OPERATOR_MULTIPLY); cr.set_source_rgba(0.55, 0.6, 0.85, 1); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
    elif time == "sunset":
        cr.set_source_rgba(1, 0.6, 0.3, 0.08); cr.paint()

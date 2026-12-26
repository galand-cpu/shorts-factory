"""Teaching pictures for little ones: icons and the big 'show card' that pops up when a friend teaches something
(count, colour, shape, word, one big thing, or two things side by side)."""
from __future__ import annotations

import math
import os

import cairo

from .cast import INK, blob, darken, ell, hexc, lighten, paint, stroke

COLOURS = {"red": "#e8453c", "blue": "#3f7fd0", "yellow": "#ffd23f", "green": "#5fae4e", "orange": "#ff8c2e",
           "purple": "#9b6bd6", "pink": "#ff8fb1", "brown": "#8a5a35", "white": "#ffffff", "black": "#2b2b2b", "gray": "#9aa3ad"}
ICONS = ["acorn", "apple", "star", "leaf", "flower", "fish", "egg", "sun", "cloud", "raindrop", "heart", "ball", "berry",
         "carrot", "mushroom", "butterfly", "snowflake", "moon", "circle", "square", "triangle", "cookie", "shell", "bee"]
SHAPES = ["circle", "square", "triangle", "star", "heart"]


def icon(cr, kind, x, y, r, col=None, t=0.0):
    """Draws one icon centred at (x, y), about 2r across."""
    c = hexc(col) if isinstance(col, str) else col
    if kind == "acorn":
        blob(cr, x, y + r * 0.2, r * 0.62, r * 0.72, c or hexc("#c98b4a"))
        cr.move_to(x - r * 0.75, y - r * 0.15); cr.curve_to(x - r * 0.8, y - r * 0.85, x + r * 0.8, y - r * 0.85, x + r * 0.75, y - r * 0.15)
        cr.close_path(); paint(cr, hexc("#7a4d2b"), 4, box=(x - r, y - r, x + r, y))
        cr.move_to(x, y - r * 0.6); cr.line_to(x + r * 0.15, y - r * 0.95); stroke(cr, 5)
    elif kind == "apple":
        blob(cr, x, y + r * 0.1, r * 0.85, r * 0.8, c or hexc("#e8453c"))
        cr.move_to(x, y - r * 0.6); cr.line_to(x + r * 0.1, y - r * 0.95); stroke(cr, 5)
        blob(cr, x + r * 0.35, y - r * 0.8, r * 0.28, r * 0.14, hexc("#5fae4e"), 3, -0.5)
    elif kind in ("star",):
        cr.new_path()
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
            cr.line_to(x + math.cos(a) * rr, y + math.sin(a) * rr)
        cr.close_path(); paint(cr, c or hexc("#ffd23f"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "heart":
        cr.move_to(x, y + r * 0.8)
        cr.curve_to(x - r * 1.2, y - r * 0.1, x - r * 0.6, y - r * 1.0, x, y - r * 0.4)
        cr.curve_to(x + r * 0.6, y - r * 1.0, x + r * 1.2, y - r * 0.1, x, y + r * 0.8)
        cr.close_path(); paint(cr, c or hexc("#ff6b8a"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "leaf":
        cr.move_to(x - r * 0.8, y + r * 0.6); cr.curve_to(x - r * 0.9, y - r * 0.6, x + r * 0.4, y - r, x + r * 0.8, y - r * 0.7)
        cr.curve_to(x + r * 0.7, y + r * 0.3, x - r * 0.2, y + r * 0.8, x - r * 0.8, y + r * 0.6); cr.close_path()
        paint(cr, c or hexc("#5fae4e"), 5, box=(x - r, y - r, x + r, y + r))
        cr.move_to(x - r * 0.8, y + r * 0.6); cr.line_to(x + r * 0.5, y - r * 0.5); stroke(cr, 3.5)
    elif kind == "flower":
        for i in range(6):
            a = i * math.pi / 3 + t * 0.3
            blob(cr, x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5, r * 0.38, r * 0.38, c or hexc("#ff8fb1"), 4)
        blob(cr, x, y, r * 0.35, r * 0.35, hexc("#ffd23f"), 4)
    elif kind == "fish":
        cr.move_to(x + r * 0.4, y); cr.line_to(x + r, y - r * 0.5); cr.line_to(x + r, y + r * 0.5); cr.close_path()
        paint(cr, darken(c or hexc("#ff8c2e"), 0.1), 4, shade=False)
        blob(cr, x - r * 0.15, y, r * 0.7, r * 0.48, c or hexc("#ff8c2e"))
        ell(cr, x - r * 0.5, y - r * 0.1, r * 0.1, r * 0.1); cr.set_source_rgba(*INK); cr.fill()
    elif kind == "egg":
        blob(cr, x, y + r * 0.1, r * 0.62, r * 0.82, c or hexc("#fff4dc"))
    elif kind == "sun":
        for i in range(10):
            a = i * math.pi / 5 + t * 0.4
            cr.move_to(x + math.cos(a) * r * 0.7, y + math.sin(a) * r * 0.7); cr.line_to(x + math.cos(a) * r, y + math.sin(a) * r)
            stroke(cr, 7, hexc("#ffb400"))
        blob(cr, x, y, r * 0.58, r * 0.58, c or hexc("#ffd23f"))
    elif kind == "cloud":
        for dx, dy, rr in ((-0.4, 0.1, 0.45), (0.05, -0.2, 0.55), (0.45, 0.1, 0.42)):
            ell(cr, x + dx * r, y + dy * r, rr * r, rr * r * 0.9)
        cr.set_source_rgba(*(c or (1, 1, 1, 1))); cr.fill_preserve(); stroke(cr, 4)
    elif kind == "raindrop":
        cr.move_to(x, y - r); cr.curve_to(x + r * 0.9, y + r * 0.1, x + r * 0.6, y + r * 0.8, x, y + r * 0.8)
        cr.curve_to(x - r * 0.6, y + r * 0.8, x - r * 0.9, y + r * 0.1, x, y - r); cr.close_path()
        paint(cr, c or hexc("#5cb8e6"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "ball":
        blob(cr, x, y, r * 0.8, r * 0.8, c or hexc("#3f7fd0"))
        cr.move_to(x - r * 0.8, y); cr.curve_to(x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3, x + r * 0.8, y); stroke(cr, 5, (1, 1, 1, 0.9))
    elif kind == "berry":
        for dx, dy in ((-0.3, 0.1), (0.3, 0.1), (0, -0.25), (0, 0.4)):
            blob(cr, x + dx * r, y + dy * r, r * 0.35, r * 0.35, c or hexc("#9b6bd6"), 3.5)
    elif kind == "carrot":
        cr.move_to(x - r * 0.4, y - r * 0.5); cr.line_to(x + r * 0.4, y - r * 0.5); cr.line_to(x, y + r); cr.close_path()
        paint(cr, c or hexc("#ff8c2e"), 5, box=(x - r, y - r, x + r, y + r))
        for d in (-0.2, 0, 0.2):
            cr.move_to(x, y - r * 0.5); cr.line_to(x + d * r, y - r); stroke(cr, 6, hexc("#4da64a"))
    elif kind == "mushroom":
        cr.rectangle(x - r * 0.2, y - r * 0.1, r * 0.4, r * 0.8); paint(cr, hexc("#f6e7cf"), 4, shade=False)
        cr.move_to(x - r * 0.9, y); cr.curve_to(x - r * 0.9, y - r, x + r * 0.9, y - r, x + r * 0.9, y); cr.close_path()
        paint(cr, c or hexc("#e8453c"), 5, box=(x - r, y - r, x + r, y))
        for dx in (-0.4, 0.1, 0.45):
            ell(cr, x + dx * r, y - r * 0.4, r * 0.1, r * 0.1); cr.set_source_rgba(1, 1, 1, 1); cr.fill()
    elif kind == "butterfly":
        f = 0.6 + 0.4 * abs(math.sin(t * 6))
        for s in (-1, 1):
            blob(cr, x + s * r * 0.45 * f, y - r * 0.25, r * 0.45 * f, r * 0.45, c or hexc("#9b8cff"), 4)
            blob(cr, x + s * r * 0.35 * f, y + r * 0.35, r * 0.3 * f, r * 0.3, lighten(c or hexc("#9b8cff"), 0.3), 4)
        blob(cr, x, y, r * 0.12, r * 0.55, INK, 0)
    elif kind == "snowflake":
        for i in range(6):
            a = i * math.pi / 3
            cr.move_to(x, y); cr.line_to(x + math.cos(a) * r, y + math.sin(a) * r)
        stroke(cr, 9);
        for i in range(6):
            a = i * math.pi / 3
            cr.move_to(x, y); cr.line_to(x + math.cos(a) * r, y + math.sin(a) * r)
        stroke(cr, 5, c or (0.85, 0.93, 1, 1))
    elif kind == "moon":
        cr.arc(x, y, r * 0.8, math.pi * 0.3, math.pi * 1.7); cr.arc_negative(x + r * 0.35, y - r * 0.1, r * 0.6, math.pi * 1.5, math.pi * 0.55)
        cr.close_path(); paint(cr, c or hexc("#ffe58a"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "circle":
        blob(cr, x, y, r * 0.85, r * 0.85, c or hexc("#3f7fd0"))
    elif kind == "square":
        cr.rectangle(x - r * 0.75, y - r * 0.75, r * 1.5, r * 1.5); paint(cr, c or hexc("#e8453c"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "triangle":
        cr.move_to(x, y - r * 0.85); cr.line_to(x + r * 0.9, y + r * 0.7); cr.line_to(x - r * 0.9, y + r * 0.7); cr.close_path()
        paint(cr, c or hexc("#5fae4e"), 5, box=(x - r, y - r, x + r, y + r))
    elif kind == "cookie":
        blob(cr, x, y, r * 0.85, r * 0.85, c or hexc("#d9a86c"))
        for dx, dy in ((-0.3, -0.2), (0.25, -0.3), (0.1, 0.3), (-0.35, 0.3), (0.4, 0.15)):
            ell(cr, x + dx * r, y + dy * r, r * 0.09, r * 0.09); cr.set_source_rgba(0.35, 0.2, 0.1, 1); cr.fill()
    elif kind == "shell":
        cr.move_to(x - r * 0.9, y + r * 0.5); cr.curve_to(x - r * 0.9, y - r * 0.9, x + r * 0.9, y - r * 0.9, x + r * 0.9, y + r * 0.5)
        cr.close_path(); paint(cr, c or hexc("#ffb3a0"), 5, box=(x - r, y - r, x + r, y + r))
        for d in (-0.5, -0.17, 0.17, 0.5):
            cr.move_to(x, y + r * 0.5); cr.line_to(x + d * r * 1.4, y - r * 0.4); stroke(cr, 3)
    elif kind == "bee":
        for s in (-1, 1):
            blob(cr, x + s * r * 0.15, y - r * 0.55, r * 0.3, r * 0.22, (1, 1, 1, 0.85), 3, s * 0.5)
        blob(cr, x, y, r * 0.75, r * 0.5, c or hexc("#ffd23f"))
        for d in (-0.2, 0.15):
            cr.rectangle(x + d * r, y - r * 0.48, r * 0.14, r * 0.96); cr.set_source_rgba(*INK); cr.fill()
        ell(cr, x + r * 0.45, y - r * 0.1, r * 0.08, r * 0.08); cr.set_source_rgba(*INK); cr.fill()
    else:
        blob(cr, x, y, r * 0.8, r * 0.8, c or hexc("#ffd23f"))


def _text(cr, txt, x, y, size, col=(1, 1, 1, 1), outline=INK):
    cr.select_font_face(os.environ.get("ACORN_FONT", "Comic Sans MS"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size)
    e = cr.text_extents(txt)
    cr.move_to(x - e.width / 2 - e.x_bearing, y)
    cr.text_path(txt); cr.set_source_rgba(*outline); cr.set_line_width(size * 0.16); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.stroke_preserve(); cr.set_source_rgba(*col); cr.fill()


def pop(k):
    """Overshoot pop-in 0..1."""
    k = max(0.0, min(1.0, k))
    return 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2


def card(cr, show: dict, age: float, dur: float, W=1920, H=1080):
    """The teaching card in the upper middle of the frame. age = seconds since it appeared."""
    k_in = min(1.0, age / 0.45); k_out = min(1.0, max(0.0, (dur - age) / 0.35))
    s = pop(k_in) * (k_out if k_out < 1 else 1)
    if s <= 0.01:
        return
    kind = show.get("kind", "item")
    cx, cy, w, h = W / 2, 290, 1100, 400
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    r = 40
    cr.new_sub_path()
    cr.arc(-w / 2 + r, -h / 2 + r, r, math.pi, 1.5 * math.pi); cr.arc(w / 2 - r, -h / 2 + r, r, 1.5 * math.pi, 0)
    cr.arc(w / 2 - r, h / 2 - r, r, 0, 0.5 * math.pi); cr.arc(-w / 2 + r, h / 2 - r, r, 0.5 * math.pi, math.pi); cr.close_path()
    cr.set_source_rgba(1, 0.98, 0.92, 0.96); cr.fill_preserve(); cr.set_source_rgba(*hexc("#e8b04a")); cr.set_line_width(10); cr.stroke()
    item = show.get("item", "acorn") if show.get("item") in ICONS else "star"
    col = hexc(COLOURS[show["color"]]) if show.get("color") in COLOURS else None
    if kind == "count":
        n = max(1, min(10, int(show.get("n", 3))))
        per = max(0.5, min(1.2, (dur - 1.2) / n))
        shown = min(n, int(age / per) + 1)
        gap = min(160, 1000 / n)
        for i in range(shown):
            ki = pop(min(1, (age - i * per) / 0.35))
            x = -gap * (n - 1) / 2 + i * gap
            cr.save(); cr.translate(x, -40); cr.scale(ki, ki); icon(cr, item, 0, 0, min(64, gap * 0.42), col, age); cr.restore()
        _text(cr, str(shown), 0, 150, 120, hexc("#ff8c2e"))
    elif kind == "color":
        icon(cr, item, -170, 0, 120, col or hexc("#e8453c"), age)
        _text(cr, show.get("color", "").upper(), 220, 40, 120, col or hexc("#e8453c"))
    elif kind == "shape":
        sh = show.get("shape", "circle"); sh = sh if sh in SHAPES else "circle"
        icon(cr, sh, -200, 0, 125, col, age)
        _text(cr, sh.upper(), 200, 40, 110, hexc("#3f7fd0"))
    elif kind == "pair":
        a, b = show.get("a", "apple"), show.get("b", "acorn")
        sa, sb = float(show.get("sa", 1)), float(show.get("sb", 1))
        icon(cr, a if a in ICONS else "apple", -260, -10, 110 * sa, None, age)
        icon(cr, b if b in ICONS else "acorn", 260, -10, 110 * sb, None, age)
        if show.get("word_a"):
            _text(cr, show["word_a"].upper(), -260, 165, 64, hexc("#3f7fd0"))
        if show.get("word_b"):
            _text(cr, show["word_b"].upper(), 260, 165, 64, hexc("#e8453c"))
    elif show.get("item") not in ICONS and show.get("text"):    # a word with no picture: the word, big
        _text(cr, show["text"].upper()[:14], 0, 45, 130, hexc("#5fae4e"))
    else:                                                  # item / word
        icon(cr, item, 0 if not show.get("text") else -260, -10, 130, col, age)
        if show.get("text"):
            _text(cr, show["text"].upper()[:12], 230, 40, 100, hexc("#5fae4e"))
    cr.restore()

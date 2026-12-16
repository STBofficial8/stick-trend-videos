"""Background sets and effects for the bold-pop stick-figure series.

Sets draw everything behind the actors (from just under the title down to the bottom of the frame)
in tints of the episode's background color, so every topic keeps one palette. Effects are drawn on top.
All functions take (ctx, st, ...) where st is the episode style (st["bg"], st["accent"], st["ink"]).

Sets:   arena, city, room, store, stage, park       -> call once per frame, before the actors
Effects: speed_lines, dust, burst, confetti, focus_lines, trail_ball, ghost, flash, sparkles,
         emote, sweat, glow
"""
import math
import random

import cairocffi as cairo

from stickstudio import FLOOR_Y, H, W, ink_circle, ink_lines, rgb, rounded, set_font

SKY_TOP = 545          # keep set detail below the title block


def shade(hexc, f):
    """f < 0 darkens toward black, f > 0 lightens toward white."""
    h = hexc.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if f < 0:
        r, g, b = [int(v * (1 + f)) for v in (r, g, b)]
    else:
        r, g, b = [int(v + (255 - v) * f) for v in (r, g, b)]
    return "#%02X%02X%02X" % (r, g, b)


def fill(ctx, hexc, a=1.0):
    ctx.set_source_rgba(*rgb(hexc, a))
    ctx.fill()


def outline(ctx, w=6, hexc="#111111", a=1.0):
    ctx.set_source_rgba(*rgb(hexc, a))
    ctx.set_line_width(w)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


_cache = {}


def _static(key, draw):
    if key not in _cache:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        draw(cairo.Context(s))
        _cache[key] = s
    return _cache[key]


def _paint(ctx, surf):
    ctx.set_source_surface(surf, 0, 0)
    ctx.paint()


def _floor(c, st, tone=0.55, planks=True, line="#FFFFFF"):
    c.rectangle(0, FLOOR_Y, W, H - FLOOR_Y)
    fill(c, shade(st["bg"], tone))
    if planks:
        c.set_line_width(4)
        c.set_source_rgba(*rgb(shade(st["bg"], tone - 0.18)))
        y, gap = FLOOR_Y + 40, 34
        while y < H:
            c.move_to(0, y)
            c.line_to(W, y)
            c.stroke()
            gap *= 1.35
            y += gap
    c.move_to(0, FLOOR_Y)
    c.line_to(W, FLOOR_Y)
    outline(c, 12)


def _spots(c, xs, a=0.09):
    for x in xs:
        c.move_to(x - 40, SKY_TOP)
        c.line_to(x + 40, SKY_TOP)
        c.line_to(x + 230, FLOOR_Y)
        c.line_to(x - 230, FLOOR_Y)
        c.close_path()
        fill(c, "#FFFFFF", a)


# ---------------- sets ----------------

def arena(ctx, st, lt, cheer=0.0, seed=4, board="STICK FIGURE LEAGUE"):
    """Sports arena: stands with a crowd, spotlights, a scrolling courtside board, wood floor with a court line.
    cheer 0..1 makes the crowd jump; board is the generic text on the courtside board."""
    bg = st["bg"]

    def static(c):
        c.rectangle(0, 860, W, 300)
        fill(c, shade(bg, -0.12))
        for y in (930, 1010, 1090):
            c.move_to(0, y)
            c.line_to(W, y)
            outline(c, 4, shade(bg, -0.3))
        _spots(c, [220, 860])
        _floor(c, st, 0.55)
        c.save()
        c.translate(905, FLOOR_Y + 70)
        c.scale(1, 0.09)
        c.arc(0, 0, 560, math.pi * 0.98, math.pi * 1.5)
        c.restore()
        outline(c, 7, "#FFFFFF")
    _paint(ctx, _static(("arena", bg), static))
    rng = random.Random(seed)
    head = shade(bg, -0.32)
    for row, y in enumerate((905, 985, 1065)):
        for i in range(19):
            x = 20 + i * 57 + (row % 2) * 28 + rng.uniform(-6, 6)
            ph = rng.uniform(0, 6.28)
            jump = cheer * 22 * abs(math.sin(lt * 7 + ph)) + 3 * math.sin(lt * 2 + ph)
            yy = y - jump
            ctx.arc(x, yy, 20, 0, 2 * math.pi)
            fill(ctx, head)
            ctx.save()
            ctx.translate(x, yy + 44)
            ctx.scale(1, 0.6)
            ctx.arc(0, 0, 30, math.pi, 2 * math.pi)
            ctx.restore()
            fill(ctx, head)
            if cheer > 0.4 and rng.random() < 0.18:       # arms up when they cheer
                ctx.move_to(x - 18, yy + 28)
                ctx.line_to(x - 30, yy - 18)
                ctx.move_to(x + 18, yy + 28)
                ctx.line_to(x + 30, yy - 18)
                outline(ctx, 7, head)
    # courtside board with scrolling text
    ctx.rectangle(0, 1150, W, 104)
    fill(ctx, "#111111")
    ctx.save()
    ctx.rectangle(0, 1150, W, 104)
    ctx.clip()
    set_font(ctx, ("Anton", False), 62)
    text = "   \u00b7   " + board.upper()
    tw = ctx.text_extents(text)[4]
    x = -((lt * 140) % tw)
    ctx.set_source_rgba(*rgb(st["accent"]))
    while x < W:
        ctx.move_to(x, 1226)
        ctx.show_text(text)
        x += tw
    ctx.restore()
    ctx.rectangle(0, 1150, W, 104)
    outline(ctx, 6, "#FFFFFF")


def city(ctx, st, lt, seed=2):
    """Street: two layers of skyline with windows, drifting clouds, sidewalk and curb, street lamp."""
    bg = st["bg"]

    def static(c):
        rng = random.Random(seed)
        for layer, (tone, base_h) in enumerate(((-0.1, 420), (-0.24, 300))):
            x = -20
            while x < W:
                w = rng.randint(90, 170)
                h = base_h + rng.randint(-80, 120)
                top = FLOOR_Y - 40 - h
                c.rectangle(x, top, w, h + 40)
                fill(c, shade(bg, tone))
                for wy in range(int(top) + 26, FLOOR_Y - 60, 46):
                    for wx in range(x + 16, x + w - 26, 34):
                        if rng.random() < 0.7:
                            c.rectangle(wx, wy, 16, 22)
                            fill(c, shade(bg, 0.35 if rng.random() < 0.3 else tone - 0.12))
                x += w + rng.randint(4, 30)
        _floor(c, st, 0.5, planks=False)
        c.rectangle(0, FLOOR_Y + 26, W, 14)
        fill(c, shade(bg, 0.25))
        c.move_to(960, FLOOR_Y)
        c.line_to(960, 760)
        c.curve_to(960, 720, 930, 712, 900, 716)
        outline(c, 14)
        c.arc(895, 732, 22, 0, 2 * math.pi)
        fill(c, st["accent"])
    _paint(ctx, _static(("city", bg, seed), static))
    for i, (x0, y, s) in enumerate(((120, 610, 1.0), (620, 660, 0.8), (980, 600, 0.9))):
        x = (x0 + lt * 18 * (1 + i * 0.3)) % (W + 300) - 150
        cloud(ctx, x, y, s)


def cloud(ctx, x, y, s=1.0):
    for dx, dy, r in ((0, 0, 38), (42, -16, 46), (90, 0, 36), (45, 12, 40)):
        ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
        fill(ctx, "#FFFFFF")


def room(ctx, st, lt):
    """Indoors: window with sky, picture frame, shelf with objects, floorboards, rug."""
    bg = st["bg"]

    def static(c):
        c.rectangle(0, FLOOR_Y - 130, W, 130)
        fill(c, shade(bg, -0.1))
        rounded(c, 640, 600, 300, 340, 10)
        fill(c, shade(bg, 0.6))
        rounded(c, 640, 600, 300, 340, 10)
        outline(c, 10)
        for x1, y1, x2, y2 in ((790, 600, 790, 940), (640, 770, 940, 770)):
            c.move_to(x1, y1)
            c.line_to(x2, y2)
            outline(c, 8)
        rounded(c, 120, 620, 220, 170, 6)
        fill(c, "#FFFFFF")
        rounded(c, 120, 620, 220, 170, 6)
        outline(c, 8)
        c.move_to(150, 760)
        c.line_to(210, 680)
        c.line_to(250, 730)
        c.line_to(280, 700)
        c.line_to(310, 760)
        c.close_path()
        fill(c, st["accent"])
        c.rectangle(100, 900, 300, 16)
        fill(c, "#111111")
        for i, (w, h, tone) in enumerate(((40, 90, 0.3), (34, 70, -0.3), (46, 110, 0.5))):
            c.rectangle(130 + i * 70, 900 - h, w, h)
            fill(c, shade(bg, tone))
            c.rectangle(130 + i * 70, 900 - h, w, h)
            outline(c, 5)
        _floor(c, st, 0.5)
        c.save()
        c.translate(520, FLOOR_Y + 120)
        c.scale(1, 0.16)
        c.arc(0, 0, 420, 0, 2 * math.pi)
        c.restore()
        fill(c, shade(bg, -0.25))
    _paint(ctx, _static(("room", bg), static))


def store(ctx, st, lt, seed=6):
    """Shop: shelves full of generic boxes and bottles, price tags, tiled floor, checkout counter."""
    bg = st["bg"]

    def static(c):
        rng = random.Random(seed)
        c.rectangle(40, 600, 1000, FLOOR_Y - 600)
        fill(c, shade(bg, -0.2))
        for y in (760, 930, 1100, 1270):
            c.rectangle(40, y, 1000, 14)
            fill(c, "#FFFFFF")
            x = 60
            while x < 1010:
                w, h = rng.randint(40, 80), rng.randint(70, 140)
                tone = rng.choice((0.35, 0.6, -0.4, 0.15))
                kind = rng.random()
                if kind < 0.6:
                    c.rectangle(x, y - h, w, h)
                else:
                    rounded(c, x, y - h, w * 0.7, h, 14)
                fill(c, st["accent"] if rng.random() < 0.15 else shade(bg, tone))
                if kind < 0.6:
                    c.rectangle(x, y - h, w, h)
                else:
                    rounded(c, x, y - h, w * 0.7, h, 14)
                outline(c, 4)
                x += w + rng.randint(6, 18)
        c.rectangle(0, FLOOR_Y, W, H - FLOOR_Y)
        fill(c, shade(bg, 0.6))
        c.set_line_width(4)
        c.set_source_rgba(*rgb(shade(bg, 0.4)))
        for x in range(0, W + 1, 120):
            c.move_to(x, FLOOR_Y)
            c.line_to(x + (x - W / 2) * 0.6, H)
            c.stroke()
        c.move_to(0, FLOOR_Y)
        c.line_to(W, FLOOR_Y)
        outline(c, 12)
    _paint(ctx, _static(("store", bg, seed), static))


def stage(ctx, st, lt, lights=1.0):
    """Show stage: curtains, moving spotlights, dark wood stage floor. Good for celebrities, music, awards."""
    bg = st["bg"]

    def static(c):
        for side in (0, 1):
            x0 = 0 if side == 0 else W - 170
            c.rectangle(x0, SKY_TOP, 170, FLOOR_Y - SKY_TOP)
            fill(c, shade(bg, -0.35))
            for k in range(1, 4):
                c.move_to(x0 + k * 42, SKY_TOP)
                c.line_to(x0 + k * 42 + (12 if side == 0 else -12), FLOOR_Y)
                outline(c, 5, shade(bg, -0.55))
        c.rectangle(0, SKY_TOP, W, 46)
        fill(c, shade(bg, -0.45))
        _floor(c, st, -0.35)
    _paint(ctx, _static(("stage", bg), static))
    for i, x in enumerate((300, 780)):
        sway = 160 * math.sin(lt * 0.9 + i * 2.1)
        ctx.move_to(x - 30, SKY_TOP + 46)
        ctx.line_to(x + 30, SKY_TOP + 46)
        ctx.line_to(x + sway + 200, FLOOR_Y)
        ctx.line_to(x + sway - 200, FLOOR_Y)
        ctx.close_path()
        fill(ctx, "#FFFFFF", 0.12 * lights)
        ctx.save()
        ctx.translate(x + sway, FLOOR_Y + 10)
        ctx.scale(1, 0.15)
        ctx.arc(0, 0, 200, 0, 2 * math.pi)
        ctx.restore()
        fill(ctx, "#FFFFFF", 0.2 * lights)


def park(ctx, st, lt):
    """Outdoors: sun with turning rays, hills, round trees, grass floor, drifting clouds."""
    bg = st["bg"]

    def static(c):
        for tone, y, amp in ((0.25, 1010, 70), (-0.12, 1110, 50)):
            c.move_to(0, FLOOR_Y)
            for x in range(0, W + 41, 40):
                c.line_to(x, y - amp * math.sin(x / 180 + tone * 9))
            c.line_to(W, FLOOR_Y)
            c.close_path()
            fill(c, shade(bg, tone))
        for x, s in ((150, 1.0), (930, 0.8)):
            c.rectangle(x - 12 * s, FLOOR_Y - 190 * s, 24 * s, 190 * s)
            fill(c, "#111111")
            c.arc(x, FLOOR_Y - 230 * s, 90 * s, 0, 2 * math.pi)
            fill(c, "#11B07A" if bg.upper() != "#11B07A" else shade(bg, -0.3))
            c.arc(x, FLOOR_Y - 230 * s, 90 * s, 0, 2 * math.pi)
            outline(c, 8)
        _floor(c, st, 0.45, planks=False)
    _paint(ctx, _static(("park", bg), static))
    ctx.save()
    ctx.translate(860, 650)
    ctx.rotate(lt * 0.4)
    for k in range(12):
        ctx.rotate(math.pi / 6)
        ctx.move_to(70, 0)
        ctx.line_to(100, 0)
    outline(ctx, 8, st["accent"])
    ctx.restore()
    ctx.arc(860, 650, 55, 0, 2 * math.pi)
    fill(ctx, st["accent"])
    ctx.arc(860, 650, 55, 0, 2 * math.pi)
    outline(ctx, 7)
    for i, (x0, y) in enumerate(((100, 620), (500, 700))):
        cloud(ctx, (x0 + lt * 15 * (i + 1)) % (W + 300) - 150, y, 0.8)


SETS = dict(arena=arena, city=city, room=room, store=store, stage=stage, park=park)


# ---------------- effects ----------------

def speed_lines(ctx, x, y, h=240, direction=-1, lt=0.0, n=7, length=170, a=0.85, seed=1):
    """Horizontal streaks trailing an object moving the other way (direction=-1 streaks to the left)."""
    rng = random.Random(seed)
    for i in range(n):
        yy = y - h / 2 + rng.uniform(0, h)
        ln = length * rng.uniform(0.5, 1.0)
        off = (lt * 900 * rng.uniform(0.7, 1.3) + rng.uniform(0, 200)) % 120
        x0 = x + direction * (40 + off)
        ctx.move_to(x0, yy)
        ctx.line_to(x0 + direction * ln, yy)
        outline(ctx, rng.choice((6, 9)), "#FFFFFF", a)


def dust(ctx, x, y, lt, t0, dur=0.55, size=1.0, seed=3):
    """Little white puffs kicked up at a foot or ball landing at time t0."""
    u = (lt - t0) / dur
    if not 0 <= u <= 1:
        return
    rng = random.Random(seed)
    for k in range(5):
        dx = (k - 2) * 26 * size * (0.4 + u)
        r = (10 + 18 * u) * size * rng.uniform(0.7, 1.2)
        ctx.arc(x + dx, y - 10 * size - 20 * u * size * rng.uniform(0.5, 1), r, 0, 2 * math.pi)
        fill(ctx, "#FFFFFF", 0.85 * (1 - u))


def burst(ctx, x, y, lt, t0, dur=0.5, color="#FFD23F", rays=12, r0=30, r1=170):
    """Comic impact burst: expanding rays plus a spiky star that fades."""
    u = (lt - t0) / dur
    if not 0 <= u <= 1:
        return
    e = 1 - (1 - u) ** 3
    for k in range(rays):
        a = k * 2 * math.pi / rays
        ra, rb = r0 + (r1 - r0) * e * 0.55, r0 + (r1 - r0) * e
        ctx.move_to(x + ra * math.cos(a), y + ra * math.sin(a))
        ctx.line_to(x + rb * math.cos(a), y + rb * math.sin(a))
        outline(ctx, 12 * (1 - u) + 3, color, 1 - u * 0.6)
    if u < 0.6:
        s = 1 - u / 0.6
        pts = 16
        for k in range(pts + 1):
            a = k * 2 * math.pi / pts
            r = (r0 * 1.8 if k % 2 == 0 else r0 * 0.9) * (0.6 + 0.8 * e)
            (ctx.move_to if k == 0 else ctx.line_to)(x + r * math.cos(a), y + r * math.sin(a))
        ctx.close_path()
        ctx.set_source_rgba(*rgb("#FFFFFF", s))
        ctx.fill_preserve()
        outline(ctx, 6, "#111111", s)


CONFETTI = ["#FFD23F", "#FFFFFF", "#2F80ED", "#E8445A", "#11B07A", "#8A4FFF"]


def confetti(ctx, lt, t0, x=540, y=560, n=90, spread=1.0, dur=3.2, seed=8, rain=False):
    """Confetti pieces launched from (x, y) at t0 (or raining from the top if rain=True)."""
    u = lt - t0
    if u < 0 or u > dur:
        return
    rng = random.Random(seed)
    fade = min(1.0, (dur - u) / 0.6)
    for i in range(n):
        if rain:
            px = rng.uniform(0, W)
            py = SKY_TOP - 40 + (u * rng.uniform(260, 420)) - rng.uniform(0, 300)
        else:
            vx = rng.uniform(-520, 520) * spread
            vy = rng.uniform(-1150, -500)
            px = x + vx * u
            py = y + vy * u + 0.5 * 1500 * u * u
            py = min(py, FLOOR_Y + 40)
        px += 22 * math.sin(u * rng.uniform(3, 7) + i)
        if py < SKY_TOP - 60 or py > FLOOR_Y + 60:
            continue
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(u * rng.uniform(4, 12) + i)
        ctx.scale(1, abs(math.cos(u * rng.uniform(5, 10) + i)) + 0.15)
        ctx.rectangle(-9, -5, 18, 10)
        ctx.restore()
        fill(ctx, rng.choice(CONFETTI), fade)


def focus_lines(ctx, cx, cy, amount=1.0, lt=0.0, n=46, seed=5):
    """Manga-style radial lines rushing toward (cx, cy). amount 0..1."""
    if amount <= 0:
        return
    ctx.save()
    ctx.rectangle(0, 0, W, FLOOR_Y)
    ctx.clip()
    rng = random.Random(seed + int(lt * 12))
    R = 1400
    for k in range(n):
        a = k * 2 * math.pi / n + rng.uniform(-0.04, 0.04)
        r_in = rng.uniform(330, 520)
        ca, sa = math.cos(a), math.sin(a)
        w = rng.uniform(0.012, 0.03)
        ctx.move_to(cx + R * math.cos(a - w), cy + R * math.sin(a - w))
        ctx.line_to(cx + r_in * ca, cy + r_in * sa)
        ctx.line_to(cx + R * math.cos(a + w), cy + R * math.sin(a + w))
        ctx.close_path()
        fill(ctx, "#FFFFFF", 0.5 * amount)
    ctx.restore()


def trail_ball(ctx, pts, r, color, a=0.35):
    """Fading ghost copies of a ball along recent positions (oldest first)."""
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        k = (i + 1) / (n + 1)
        ctx.arc(x, y, r * (0.6 + 0.4 * k), 0, 2 * math.pi)
        fill(ctx, color, a * k)


def ghost(ctx, alpha, draw):
    """Draw anything (e.g. an actor) semi-transparent: ghost(ctx, 0.3, lambda: actor(...))."""
    ctx.push_group()
    draw()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


def flash(ctx, lt, t0, dur=0.18, a=0.7):
    u = (lt - t0) / dur
    if 0 <= u <= 1:
        ctx.rectangle(0, 0, W, H)
        fill(ctx, "#FFFFFF", a * (1 - u))


def sparkles(ctx, x, y, lt, radius=120, n=6, color="#FFFFFF", seed=9):
    rng = random.Random(seed)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = radius * rng.uniform(0.6, 1.1)
        s = 14 + 12 * abs(math.sin(lt * 4 + i * 1.7))
        px, py = x + r * math.cos(a), y + r * math.sin(a)
        ctx.move_to(px, py - s)
        for dx, dy in ((s * 0.25, -s * 0.25), (s, 0), (s * 0.25, s * 0.25), (0, s), (-s * 0.25, s * 0.25),
                       (-s, 0), (-s * 0.25, -s * 0.25), (0, -s)):
            ctx.line_to(px + dx, py + dy)
        ctx.close_path()
        fill(ctx, color, 0.9)


def emote(ctx, kind, x, y, scale):
    """'!' or '?' in a pop balloon, or 'heart'. scale from pop_scale()."""
    if scale <= 0.01:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    if kind == "heart":
        ctx.move_to(0, 30)
        ctx.curve_to(-70, -20, -30, -70, 0, -32)
        ctx.curve_to(30, -70, 70, -20, 0, 30)
        ctx.close_path()
        ctx.set_source_rgba(*rgb("#E8445A"))
        ctx.fill_preserve()
        outline(ctx, 7)
    else:
        ctx.arc(0, 0, 44, 0, 2 * math.pi)
        ctx.set_source_rgba(*rgb("#FFFFFF"))
        ctx.fill_preserve()
        outline(ctx, 7)
        set_font(ctx, ("Anton", False), 64)
        ext = ctx.text_extents(kind)
        ctx.move_to(-ext[4] / 2, 23)
        ctx.set_source_rgba(*rgb("#111111"))
        ctx.show_text(kind)
    ctx.restore()


def sweat(ctx, head, lt, t0, face=1):
    """A sweat drop sliding down beside a head (joints['head']) from t0."""
    u = lt - t0
    if u < 0:
        return
    x = head[0] - face * 62
    y = head[1] - 30 + min(40, u * 40)
    ctx.move_to(x, y - 26)
    ctx.curve_to(x + 22, y, x + 14, y + 16, x, y + 16)
    ctx.curve_to(x - 14, y + 16, x - 22, y, x, y - 26)
    ctx.set_source_rgba(*rgb("#BFE6FF"))
    ctx.fill_preserve()
    outline(ctx, 5)


def glow(ctx, x, y, r, color="#FFFFFF", a=0.35):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    c = rgb(color)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()

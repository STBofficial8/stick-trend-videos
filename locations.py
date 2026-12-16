"""Season 1 locations for 'After the Robots Won' (flat cartoon, night palette, real-world scale).
Each set has its own one-point perspective: depth d runs 0 (nearest the camera) to 1 (far wall),
`across` is meters from the left side, `h` is meters above the floor."""
import math
import random

import cairocffi as cairo

from cast import PAL, H, W, font, glow, rgb, rr, src, stroke_line
from sets import _quad, text_c


def lerp(a, b, t):
    return a + (b - a) * t


class Persp:
    """A box-shaped space seen down its length: floor y and side x at the near (d=0) and far (d=1) ends."""

    def __init__(self, y0, y1, xl0, xl1, xr0, xr1, width):
        self.y0, self.y1, self.xl0, self.xl1, self.xr0, self.xr1, self.width = y0, y1, xl0, xl1, xr0, xr1, width

    def y(self, d):
        return lerp(self.y0, self.y1, d)

    def xl(self, d):
        return lerp(self.xl0, self.xl1, d)

    def xr(self, d):
        return lerp(self.xr0, self.xr1, d)

    def M(self, d):
        """pixels per meter at depth d"""
        return (self.xr(d) - self.xl(d)) / self.width

    def pt(self, d, across, h):
        return (self.xl(d) + across * self.M(d), self.y(d) - h * self.M(d))

    def d_at(self, y):
        return (self.y0 - y) / (self.y0 - self.y1)

    def quad(self, c, d0, d1, a0, a1, h0, h1, col, alpha=1.0, plane="side"):
        """A rectangle in the space. plane='side' is a wall at across=a0 running in depth from d0 to d1;
        'front' faces the camera at depth d0; 'floor' / 'ceil' lie flat at height h0."""
        p = self.pt
        if plane == "side":
            pts = [p(d0, a0, h0), p(d1, a0, h0), p(d1, a0, h1), p(d0, a0, h1)]
        elif plane == "front":
            pts = [p(d0, a0, h0), p(d0, a1, h0), p(d0, a1, h1), p(d0, a0, h1)]
        else:
            pts = [p(d0, a0, h0), p(d1, a0, h0), p(d1, a1, h0), p(d0, a1, h0)]
        _quad(c, pts, col, alpha)
        return pts


# ======================================================================================
# GROCERY STORE (Day 2): looking down aisle 6, after hours. Every shelf is perfectly stocked.
# ======================================================================================
STORE = Persp(y0=1600, y1=1000, xl0=-60, xl1=420, xr0=1140, xr1=660, width=2.8)
SHELF_H = 1.95            # gondola shelving height (m)
CEIL_H = 4.6              # store ceiling (m)
SHELF_LEVELS = (0.12, 0.5, 0.88, 1.26, 1.62)
PRODUCT_COLS = ("#C2483E", "#D9A441", "#3E7FB3", "#5B9E5A", "#E27A3B", "#8E5BA8", "#D8CDB2", "#4FA7A0",
                "#B8433F", "#E2C35A", "#2F5D8C", "#7FB069", "#C96B8F", "#9AA7B4")


def _cool(col, k=0.42):
    """Night light: pull a product color toward the store's cold blue."""
    r, g, b, _ = rgb(col)
    cr, cg, cb = 0.42, 0.55, 0.68
    r, g, b = lerp(r, cr, k) * 0.82, lerp(g, cg, k) * 0.86, lerp(b, cb, k) * 0.92
    return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))


def _shelf_side(c, P, across, rng, d0=-0.35, d1=1.0, gaps=()):
    """One side of the aisle: the shelving face at `across`, packed with products."""
    side = -1 if across < P.width / 2 else 1
    P.quad(c, d0, d1, across, across, 0, SHELF_H, "#1B2A38")                 # back panel
    for lv in SHELF_LEVELS:
        d = d0
        while d < d1:
            kind = rng.choice(("box", "box", "can", "bottle", "bag"))
            col = _cool(rng.choice(PRODUCT_COLS))
            step = {"box": rng.uniform(0.016, 0.022), "can": 0.011, "bottle": 0.009, "bag": 0.02}[kind]
            ph = {"box": rng.uniform(0.24, 0.32), "can": 0.13, "bottle": rng.uniform(0.27, 0.32),
                  "bag": rng.uniform(0.2, 0.26)}[kind]
            for _ in range(rng.randint(4, 9)):                  # a run of the same product, like real shelves
                d2 = min(d1, d + step)
                if d >= d1:
                    break
                if not any(a <= d <= b for a, b in gaps):
                    e = d2 - 0.0015
                    if kind == "can":
                        for k in range(2):
                            P.quad(c, d, e, across, across, lv + k * 0.135, lv + k * 0.135 + 0.125, col)
                            P.quad(c, d, e, across, across, lv + k * 0.135 + 0.04, lv + k * 0.135 + 0.08,
                                   "#E8EEF2", 0.3)
                    elif kind == "bottle":
                        P.quad(c, d, e, across, across, lv, lv + ph * 0.7, col)
                        P.quad(c, d + step * 0.25, e - step * 0.25, across, across, lv + ph * 0.7, lv + ph, col)
                        P.quad(c, d + step * 0.3, e - step * 0.3, across, across, lv + ph - 0.03, lv + ph,
                               "#1A232C")
                    elif kind == "bag":
                        P.quad(c, d, e, across, across, lv, lv + ph, col)
                        P.quad(c, d, e, across, across, lv + ph - 0.03, lv + ph, "#FFFFFF", 0.15)
                    else:
                        P.quad(c, d, e, across, across, lv, lv + ph, col)
                        P.quad(c, d, e, across, across, lv + ph * 0.5, lv + ph * 0.66, "#E8EEF2", 0.22)
                d = d2
        # shelf board sticking out into the aisle (its top shows below eye height), then the lip and price strip
        inward = 0.12 if across < P.width / 2 else -0.12
        P.quad(c, d0, d1, across, across + inward, lv - 0.05, 0, "#8E9BA8" if lv < 1.7 else "#55636F", plane="floor")
        P.quad(c, d0, d1, across, across, lv - 0.05, lv, "#AEB9C4")
        P.quad(c, d0, d1, across, across, lv - 0.035, lv - 0.015, "#E9F1F6", 0.7)
        dt = d0 + rng.uniform(0, 0.05)
        while dt < d1:
            P.quad(c, dt, dt + 0.006, across, across, lv - 0.045, lv - 0.005,
                   "#F2D45C" if rng.random() < 0.25 else "#F4F7F9", 0.85)
            dt += rng.uniform(0.03, 0.07)
    # top edge and kick plate
    P.quad(c, d0, d1, across, across, SHELF_H - 0.04, SHELF_H, "#2E4256")
    P.quad(c, d0, d1, across, across, 0, 0.1, "#101A24")
    stroke_line(c, [P.pt(d0, across, 0), P.pt(d1, across, 0)], 3, "#060C12")
    # upright posts every 1.2 m of depth
    dm = d0
    while dm < d1:
        stroke_line(c, [P.pt(dm, across, 0), P.pt(dm, across, SHELF_H)], max(2, 0.04 * P.M(dm)), "#0E1822")
        dm += 0.09
    # little SALE flags sticking out into the aisle: the most "grocery store" thing there is
    inward = 0.2 if across < P.width / 2 else -0.2
    for dflag, lv in ((0.05, 1.26), (0.21, 0.88), (0.37, 1.62), (0.52, 0.5), (0.7, 1.26)):
        dflag += rng.uniform(-0.03, 0.03)
        pts = P.quad(c, dflag, dflag, across, across + inward, lv - 0.07, lv + 0.08, "#D8453A", plane="front")
        xs = [p_[0] for p_ in pts]
        ys = [p_[1] for p_ in pts]
        size = min((max(ys) - min(ys)) * 0.55, (max(xs) - min(xs)) / 3.8)
        if size > 7:
            text_c(c, "SALE", sum(xs) / 4, max(ys) - (max(ys) - min(ys)) * 0.28, "Archivo Black", size, "#FFFFFF")


def _light_strip(c, P, d0, d1, across, on, t):
    pts = P.quad(c, d0, d1, across - 0.18, across + 0.18, CEIL_H - 0.05, 0, "#E9F6FF" if on else "#3A4A58",
                 1.0 if on else 0.9, plane="ceil")
    if on:
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        glow(c, cx, cy, 1.6 * P.M((d0 + d1) / 2), "#CFEFFF", 0.1)


def grocery_aisle(c, t, flicker=True, alarm=0.0, sign="6", sign_sub="CEREAL · SNACKS", seed=11, far="back",
                  outside=None):
    """Aisle 6 at night: tall stocked shelves both sides, cold ceiling lights (one flickering),
    a hanging aisle sign, a glossy floor and HALO's screen on the back wall. alarm 0..1 tints it all blue."""
    P = STORE
    rng = random.Random(seed)
    # the store beyond: dark ceiling and back wall
    c.rectangle(0, 0, W, H)
    src(c, "#0B1520")
    c.fill()
    _quad(c, [P.pt(-0.4, -8, CEIL_H), P.pt(1, -8, CEIL_H), P.pt(1, P.width + 8, CEIL_H), P.pt(-0.4, P.width + 8, CEIL_H)],
          "#09121B")
    # back wall across the whole store
    bx0, bx1 = P.pt(1, -8, 0)[0], P.pt(1, P.width + 8, 0)[0]
    top = P.y(1) - CEIL_H * P.M(1)
    c.rectangle(bx0, top, bx1 - bx0, P.y(1) - top)
    src(c, "#13222F")
    c.fill()
    if far == "front":
        _front_windows(c, P, t, outside)
    # refrigerated cases along the back wall, glowing cold
    for k in (range(-6, 9) if far == "back" else ()):
        a0 = k * 1.1
        x0, y0 = P.pt(1, a0 + 0.05, 2.1)
        x1, y1 = P.pt(1, a0 + 1.05, 0.25)
        c.rectangle(x0, y0, x1 - x0, y1 - y0)
        src(c, "#9FDDEB", 0.55)
        c.fill()
        for hh in (0.7, 1.15, 1.6):
            stroke_line(c, [P.pt(1, a0 + 0.05, hh), P.pt(1, a0 + 1.05, hh)], 2, "#3C6A7C", 0.8)
    gx, gy = P.pt(1, P.width / 2, 1.2)
    glow(c, gx, gy, 6 * P.M(1), "#9FDDEB", 0.18 if far == "back" else 0.1)
    # neighbouring aisles: shelf tops seen above our shelves, with their own ceiling lights
    for a in (-5.5, -2.9, P.width + 2.9, P.width + 5.5):
        P.quad(c, -0.4, 1, a, a, 0, SHELF_H, "#152534")
        P.quad(c, -0.4, 1, a, a, SHELF_H - 0.05, SHELF_H, "#26394C")
    # ceiling lights: three rows, fixtures 1.2 m long with gaps
    for a in (-4.2, P.width / 2, P.width + 4.2):
        d = -0.3
        i = 0
        while d < 0.97:
            on = True
            if a == P.width / 2 and i == 2 and flicker:
                on = (int(t * 11) % 13) not in (0, 1, 5) and math.sin(t * 37) > -0.7
            if a != P.width / 2 and rng.random() < 0.25:
                on = False
            _light_strip(c, P, d, d + 0.08, a, on, t)
            d += 0.14
            i += 1
    # HALO screen on the back wall at the end of the aisle
    sx0, sy0 = P.pt(1, P.width / 2 - 1.1, 3.9)
    sx1, sy1 = P.pt(1, P.width / 2 + 1.1, 2.6)
    if far == "back":
        _wall_screen(c, sx0, sy0, sx1 - sx0, sy1 - sy0, t, ("THANK YOU FOR", "SHOPPING WITH HALO."))
    # floor: glossy tiles with the lights reflected down the middle
    _quad(c, [P.pt(-0.4, -8, 0), P.pt(1, -8, 0), P.pt(1, P.width + 8, 0), P.pt(-0.4, P.width + 8, 0)], "#15232F")
    c.rectangle(-200, P.y(-0.4), W + 400, H)
    src(c, "#15232F")
    c.fill()
    a = 0.0
    while a <= P.width + 0.01:
        stroke_line(c, [P.pt(-0.4, a, 0), P.pt(1, a, 0)], 1.5, "#1E3140")
        a += 0.6
    d = -0.4
    while d < 1:
        stroke_line(c, [P.pt(d, -1, 0), P.pt(d, P.width + 1, 0)], 1.5, "#1E3140")
        d += 0.06
    for wdt, al in ((0.9, 0.03), (0.5, 0.04), (0.22, 0.05)):      # soft shine of the lights on the polished floor
        P.quad(c, -0.4, 0.98, P.width / 2 - wdt, P.width / 2 + wdt, 0, 0, "#CFEFFF", al, plane="floor")
    # our aisle's shelves, left and right (left has one empty gap Milo can reach into)
    _shelf_side(c, P, 0.0, rng)
    _shelf_side(c, P, P.width, rng)
    # hanging aisle sign
    _aisle_sign(c, P, 0.34, sign, sign_sub)
    # a ceiling speaker over the aisle
    spx, spy = P.pt(0.18, P.width / 2 + 0.9, CEIL_H - 0.1)
    c.save()
    c.translate(spx, spy)
    c.scale(1, 0.35)
    c.arc(0, 0, 0.22 * P.M(0.18), 0, 2 * math.pi)
    c.restore()
    src(c, "#1F2E3C")
    c.fill()
    # cold air and haze toward the back
    g = cairo.LinearGradient(0, P.y(1) - 500, 0, P.y(1) + 100)
    g.add_color_stop_rgba(0, 0.75, 0.9, 1.0, 0)
    g.add_color_stop_rgba(0.7, 0.75, 0.9, 1.0, 0.08)
    g.add_color_stop_rgba(1, 0.75, 0.9, 1.0, 0)
    c.rectangle(0, P.y(1) - 500, W, 600)
    c.set_source(g)
    c.fill()
    if alarm > 0:
        c.rectangle(0, 0, W, H)
        src(c, PAL["cyan"], 0.12 * alarm)
        c.fill()


WIN_H0, WIN_H1 = 0.25, 3.5      # the front windows' sill and head (m)


def _front_windows(c, P, t, outside=None):
    """The store's glass front seen from inside: the empty street at first light, buildings across the road.
    outside(c, x0, y0, x1, y1) draws anything passing in the street (a drone), behind the glass."""
    x0, y0 = P.pt(1, -8, WIN_H1)
    x1, y1 = P.pt(1, P.width + 8, WIN_H0)
    c.save()
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.clip()
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *rgb("#1C3448")[:3])
    g.add_color_stop_rgb(1, *rgb("#3E6377")[:3])
    c.set_source(g)
    c.paint()
    rng = random.Random(31)
    bx = x0
    M = P.M(1)
    while bx < x1:
        bw = rng.uniform(0.9, 2.2) * M
        bh = rng.uniform(0.55, 0.95) * (y1 - y0)
        c.rectangle(bx, y1 - bh, bw, bh)
        src(c, rng.choice(("#13283A", "#102231", "#172E42")))
        c.fill()
        wy = y1 - bh + 0.2 * M
        while wy < y1 - 0.5 * M:
            wx = bx + 0.15 * M
            while wx < bx + bw - 0.3 * M:
                if rng.random() < 0.08:
                    c.rectangle(wx, wy, 0.14 * M, 0.2 * M)
                    src(c, PAL["window_cold"], 0.45)
                    c.fill()
                wx += 0.35 * M
            wy += 0.45 * M
        bx += bw + rng.uniform(0, 0.3) * M
    c.rectangle(x0, y1 - 0.35 * M, x1 - x0, 0.35 * M)          # the sidewalk across the street
    src(c, "#1F3546")
    c.fill()
    if outside:
        outside(c, x0, y0, x1, y1)
    c.restore()
    # mullions, sill and the glass
    a = -8.0
    while a <= P.width + 8.01:
        stroke_line(c, [P.pt(1, a, WIN_H0), P.pt(1, a, WIN_H1)], max(2, 0.07 * M), "#0B1520")
        a += 1.6
    P.quad(c, 1, 1, -8, P.width + 8, WIN_H1, WIN_H1 + 0.1, "#0B1520", plane="front")
    P.quad(c, 1, 1, -8, P.width + 8, WIN_H0 - 0.08, WIN_H0, "#0B1520", plane="front")
    for k in range(5):
        xa = x0 + (x1 - x0) * (0.12 + 0.2 * k)
        _quad(c, [(xa, y0), (xa + 0.4 * M, y0), (xa + 0.1 * M, y1), (xa - 0.3 * M, y1)], "#FFFFFF", 0.035)


def _wall_screen(c, x, y, w, h, t, lines, face="smile"):
    glow(c, x + w / 2, y + h / 2, w * 0.9, PAL["halo_edge"], 0.25)
    rr(c, x - 6, y - 6, w + 12, h + 12, 6)
    src(c, "#0B141E")
    c.fill()
    g = cairo.RadialGradient(x + w / 2, y + h * 0.4, 4, x + w / 2, y + h / 2, w * 0.7)
    g.add_color_stop_rgb(0, *rgb(PAL["halo"])[:3])
    g.add_color_stop_rgb(1, *rgb(PAL["halo_edge"])[:3])
    rr(c, x, y, w, h, 4)
    c.set_source(g)
    c.fill()
    ink = "#123445"
    fx, fy = x + w / 2, y + h * 0.33
    for dx in (-0.12, 0.12):
        if face == "smile":
            c.arc(fx + dx * w, fy + h * 0.04, w * 0.04, math.pi * 1.12, math.pi * 1.88)
            src(c, ink)
            c.set_line_width(max(2, w * 0.018))
            c.stroke()
        else:
            c.arc(fx + dx * w, fy, w * 0.025, 0, 2 * math.pi)
            src(c, ink)
            c.fill()
    c.arc(fx, fy + h * 0.1, w * 0.07, math.pi * 0.15, math.pi * 0.85)
    src(c, ink)
    c.set_line_width(max(2, w * 0.016))
    c.stroke()
    size = h * 0.13
    for i, line in enumerate(lines):
        text_c(c, line, x + w / 2, y + h * 0.7 + i * size * 1.3, "Archivo Black", size, ink)
    for k in range(int(y), int(y + h), 4):
        c.rectangle(x, k, w, 1)
    src(c, "#FFFFFF", 0.12)
    c.fill()


def _aisle_sign(c, P, d, num, sub):
    M = P.M(d)
    x0, y0 = P.pt(d, P.width / 2 - 0.9, 3.55)
    w, h = 1.8 * M, 0.62 * M
    for k in (0.15, 0.85):
        stroke_line(c, [(x0 + k * w, y0), (x0 + k * w, P.pt(d, 0, CEIL_H)[1])], 2, "#0A1520")
    rr(c, x0, y0, w, h, 0.05 * M)
    src(c, "#1F5E86")
    c.fill()
    rr(c, x0 + 0.04 * M, y0 + 0.04 * M, 0.5 * M, h - 0.08 * M, 0.04 * M)
    src(c, "#F2F6F8")
    c.fill()
    text_c(c, num, x0 + 0.29 * M, y0 + h * 0.74, "Anton", h * 0.62, "#1F5E86")
    text_c(c, "AISLE", x0 + 1.17 * M, y0 + h * 0.42, "Archivo Black", h * 0.22, "#CFE6F2")
    text_c(c, sub, x0 + 1.17 * M, y0 + h * 0.78, "Archivo Black", h * 0.16, "#FFFFFF")


# ---------------- the shelf robot: HALO's polite restocker (about 1.7 m) ----------------
def shelf_bot(c, x, gy, M, t=0.0, f=-1, arm=0.5, face="smile", carry=True, turn=1.0):
    """Wheeled restocking robot, sized in meters (M = pixels per meter). f=-1 faces left.
    arm 0..1 reaches out toward a shelf. Its screen smiles like HALO.
    turn 0..1: 0 = head turned to the shelf (profile), 1 = face toward the camera."""
    s = M
    c.save()
    c.translate(x, gy)
    c.scale(f, 1)
    # shadow
    c.save()
    c.scale(1, 0.12)
    c.arc(0, 0, 0.5 * s, 0, 2 * math.pi)
    c.restore()
    src(c, "#000000", 0.4)
    c.fill()
    # base with wheels and a tray of boxes
    rr(c, -0.34 * s, -0.36 * s, 0.68 * s, 0.3 * s, 0.06 * s)
    src(c, "#E3EAF0")
    c.fill()
    c.rectangle(-0.34 * s, -0.18 * s, 0.68 * s, 0.05 * s)
    src(c, PAL["cyan"], 0.8)
    c.fill()
    for wx in (-0.22, 0.22):
        c.arc(wx * s, -0.06 * s, 0.07 * s, 0, 2 * math.pi)
        src(c, "#0B0F14")
        c.fill()
    if carry:
        for i, (bx, bw, bh, col) in enumerate(((-0.3, 0.26, 0.22, "#B08A5A"), (-0.02, 0.28, 0.18, "#C49B66"),
                                                (-0.24, 0.22, 0.16, "#A27E50"))):
            by = -0.36 - (0 if i < 2 else 0.22)
            c.rectangle(bx * s, (by - bh) * s, bw * s, bh * s)
            src(c, col)
            c.fill()
    # column
    bob = 0.01 * math.sin(t * 2.0)
    c.rectangle(-0.05 * s, -1.35 * s, 0.1 * s, 1.0 * s)
    src(c, "#AEB9C4")
    c.fill()
    # body
    rr(c, -0.2 * s, (-1.42 + bob) * s, 0.4 * s, 0.38 * s, 0.08 * s)
    src(c, "#E3EAF0")
    c.fill()
    # arm reaching to the shelf, holding a box
    sh = (0.16 * s, (-1.3 + bob) * s)
    ang = math.radians(lerp(80, 10, arm))
    el = (sh[0] + 0.32 * s * math.cos(ang), sh[1] + 0.32 * s * math.sin(ang))
    ang2 = math.radians(lerp(30, -5, arm))
    hand = (el[0] + 0.3 * s * math.cos(ang2), el[1] + 0.3 * s * math.sin(ang2))
    stroke_line(c, [sh, el, hand], 0.06 * s, "#AEB9C4")
    c.rectangle(hand[0] - 0.02 * s, hand[1] - 0.2 * s, 0.16 * s, 0.2 * s)
    src(c, _cool("#D9A441", 0.3))
    c.fill()
    # head: a screen on a short neck, smiling like HALO
    hy = (-1.74 + bob) * s
    c.rectangle(-0.03 * s, hy + 0.2 * s, 0.06 * s, 0.14 * s)
    src(c, "#AEB9C4")
    c.fill()
    turn = max(0.0, min(1.0, turn))
    off = (1 - turn) * 0.1                       # the head's center slides toward the shelf as it turns away
    hw, sw = lerp(0.18, 0.48, turn), lerp(0.04, 0.4, turn)
    rr(c, (off - hw / 2) * s, hy - 0.04 * s, hw * s, 0.3 * s, 0.07 * s)
    src(c, "#E3EAF0")
    c.fill()
    rr(c, (off + (hw / 2 - 0.04) * (1 - turn) - sw / 2) * s, hy, sw * s, 0.22 * s, min(0.05, sw / 2) * s)
    src(c, "#0B1622")
    c.fill()
    glow(c, off * s, hy + 0.11 * s, 0.3 * s, PAL["cyan"], 0.25 * turn)
    ink = PAL["cyan"]
    c.restore()
    if turn < 0.3:
        return
    # face drawn unflipped so the smile reads the same either way
    fx, fy = x + f * off * s, gy + (hy + 0.1 * s)
    s_face = s
    s = s * turn
    for dx in (-0.07, 0.07):
        if face == "smile":
            c.save()
            c.translate(fx + dx * s, fy + 0.01 * s_face)
            c.scale(turn, 1)
            c.arc(0, 0, 0.03 * s_face, math.pi * 1.12, math.pi * 1.88)
            c.restore()
            src(c, ink)
            c.set_line_width(0.018 * s_face)
            c.stroke()
        else:
            c.save()
            c.translate(fx + dx * s, fy)
            c.scale(turn, 1)
            c.arc(0, 0, 0.022 * s_face, 0, 2 * math.pi)
            c.restore()
            src(c, ink)
            c.fill()
    c.save()
    c.translate(fx, fy + 0.03 * s_face)
    c.scale(turn, 1)
    c.arc(0, 0, 0.05 * s_face, math.pi * 0.15, math.pi * 0.85)
    c.restore()
    src(c, ink)
    c.set_line_width(0.016 * s_face)
    c.stroke()


# ======================================================================================
# STOCKROOM (end of Day 2): the roof stairs door on the left, the loading dock at the far end.
# The clue: tiny blue lights blink in the dark under the loading dock door (charging drones).
# ======================================================================================
STOCK = Persp(y0=1640, y1=1060, xl0=-100, xl1=380, xr0=1180, xr1=700, width=5.0)
STOCK_CEIL = 5.0


def _caged_bulb(c, P, d, across, t, flick=False):
    x, y = P.pt(d, across, STOCK_CEIL - 0.9)
    top = P.pt(d, across, STOCK_CEIL)[1]
    M = P.M(d)
    stroke_line(c, [(x, top), (x, y - 0.1 * M)], max(1.5, 0.02 * M), "#0A121A")
    on = 1.0
    if flick and (int(t * 7) % 11) in (0, 3):
        on = 0.3
    glow(c, x, y, 2.6 * M, "#DDEFFF", 0.16 * on)
    c.arc(x, y, 0.09 * M, 0, 2 * math.pi)
    src(c, "#F4FBFF", 0.4 + 0.6 * on)
    c.fill()
    for k in (-1, 0, 1):
        stroke_line(c, [(x + k * 0.07 * M, y - 0.11 * M), (x + k * 0.07 * M, y + 0.1 * M)], max(1, 0.012 * M), "#0A121A")


def _boxes(c, P, d0, d1, across, h, rng, face="side"):
    """A pallet stacked with cardboard boxes against a wall (side) or standing in the room (front)."""
    cols = ("#8A6A45", "#7A5C3B", "#957450", "#6E5235")
    P.quad(c, d0, d1, across, across, 0, 0.15, "#3E3125")
    hh = 0.15
    while hh < h:
        bh = rng.uniform(0.35, 0.5)
        d = d0
        while d < d1 - 0.005:
            d2 = min(d1, d + rng.uniform(0.03, 0.06))
            P.quad(c, d, d2 - 0.002, across, across, hh, min(h, hh + bh) - 0.01, rng.choice(cols))
            P.quad(c, d, d2 - 0.002, across, across, hh + bh * 0.45, hh + bh * 0.52, "#C9B48C", 0.5)
            d = d2
        hh += bh


def stockroom(c, t, eyes=1.0, door_glow=1.0, seed=21):
    """Concrete back room behind the store. Left wall: steel door to the roof stairs.
    Far wall: the loading dock's roll-up door, half open, black beyond, with tiny blue lights blinking."""
    P = STOCK
    rng = random.Random(seed)
    c.rectangle(0, 0, W, H)
    src(c, "#0A1219")
    c.fill()
    # ceiling, walls, far wall
    _quad(c, [P.pt(-0.5, 0, STOCK_CEIL), P.pt(1, 0, STOCK_CEIL), P.pt(1, P.width, STOCK_CEIL), P.pt(-0.5, P.width, STOCK_CEIL)],
          "#0B141C")
    P.quad(c, -0.5, 1, 0, 0, 0, STOCK_CEIL, "#18242F")
    P.quad(c, -0.5, 1, P.width, P.width, 0, STOCK_CEIL, "#141F29")
    P.quad(c, 1, 1, 0, P.width, 0, STOCK_CEIL, "#1A2733", plane="front")
    # cinder block courses on the walls
    hh = 0.4
    while hh < STOCK_CEIL:
        for a, col in ((0, "#1D2B37"), (P.width, "#18242F")):
            stroke_line(c, [P.pt(-0.5, a, hh), P.pt(1, a, hh)], 1.4, col)
        stroke_line(c, [P.pt(1, 0, hh), P.pt(1, P.width, hh)], 1.2, "#1F2D3A")
        hh += 0.4
    # ceiling beams
    for d in (0.0, 0.25, 0.5, 0.75):
        stroke_line(c, [P.pt(d, 0, STOCK_CEIL - 0.2), P.pt(d, P.width, STOCK_CEIL - 0.2)], max(2, 0.18 * P.M(d)), "#070D13")
    # ---- loading dock roll-up door on the far wall, raised to 1.4 m ----
    dx0, dx1 = 0.9, 4.1
    P.quad(c, 1, 1, dx0 - 0.15, dx1 + 0.15, 0, 3.6, "#0E1720", plane="front")              # frame
    opening = P.quad(c, 1, 1, dx0, dx1, 0, 1.4, "#020406", plane="front")                    # the dark beyond
    P.quad(c, 1, 1, dx0, dx1, 1.4, 3.4, "#5B6873", plane="front")                            # the raised door slats
    hh = 1.5
    while hh < 3.4:
        stroke_line(c, [P.pt(1, dx0, hh), P.pt(1, dx1, hh)], 1.5, "#45515B")
        hh += 0.18
    P.quad(c, 1, 1, dx0, dx1, 1.37, 1.43, "#2E3943", plane="front")
    for k in range(8):                                                                       # yellow and black bumper
        a0 = dx0 + k * (dx1 - dx0) / 8
        P.quad(c, 1, 1, a0, a0 + (dx1 - dx0) / 8, 0, 0.12, "#E2B53A" if k % 2 == 0 else "#14181C", plane="front")
    sx, sy = P.pt(1, (dx0 + dx1) / 2, 3.85)
    text_c(c, "LOADING DOCK", sx, sy, "Archivo Black", 0.3 * P.M(1), "#C9D6E0", 0.9)
    # the clue: tiny blue lights in the dark, blinking slowly and out of step
    if eyes > 0:
        ox0, oy0 = opening[3]
        ox1, oy1 = opening[1]
        lrng = random.Random(5)
        for i in range(7):
            ex = lerp(ox0, ox1, lrng.uniform(0.08, 0.92))
            ey = lerp(oy0, oy1, lrng.uniform(0.35, 0.85))
            ph = lrng.uniform(0, 6.28)
            on = 0.5 + 0.5 * math.sin(t * 1.3 + ph)
            on = max(0.0, (on - 0.45) / 0.55) * eyes
            if on > 0.01:
                glow(c, ex, ey, 10, PAL["cyan"], 0.5 * on)
                c.arc(ex, ey, 2.2, 0, 2 * math.pi)
                src(c, "#E8FDFF", on)
                c.fill()
    # ---- left wall: steel door to the roof stairs, lit by a caged bulb ----
    d0, d1 = 0.5, 0.58
    P.quad(c, d0 - 0.01, d1 + 0.01, 0, 0, 0, 2.3, "#0E1822")
    P.quad(c, d0, d1, 0, 0, 0, 2.15, "#4C5E6E")
    P.quad(c, d0 + 0.02, d0 + 0.045, 0, 0, 1.35, 1.8, "#0A141E")                              # narrow window
    hx, hy = P.pt(d1 - 0.012, 0, 1.05)
    c.arc(hx, hy, 0.05 * P.M(d1), 0, 2 * math.pi)
    src(c, "#AEB9C4")
    c.fill()
    # a green blade sign sticking out of the wall above the door: ROOF, with an up arrow
    bpts = P.quad(c, d0 - 0.01, d0 - 0.01, 0, 0.75, 2.4, 2.85, "#2D6B4F", plane="front")
    bx0, by0 = bpts[3]
    bx1, by1 = bpts[1]
    bw, bh = bx1 - bx0, by1 - by0
    text_c(c, "ROOF", bx0 + bw * 0.4, by0 + bh * 0.7, "Archivo Black", min(bh * 0.44, bw * 0.17), "#E6F5EC")
    ax = bx0 + bw * 0.85
    stroke_line(c, [(ax, by0 + bh * 0.78), (ax, by0 + bh * 0.25)], max(2, bh * 0.1), "#E6F5EC")
    stroke_line(c, [(ax - bw * 0.06, by0 + bh * 0.42), (ax, by0 + bh * 0.25), (ax + bw * 0.06, by0 + bh * 0.42)],
                max(2, bh * 0.1), "#E6F5EC")
    lx, ly = P.pt((d0 + d1) / 2, 0.3, 3.1)
    glow(c, lx, ly, 2.0 * P.M(d0), "#E8F2FF", 0.14 * door_glow)
    # ---- right wall: pallets of boxes; shelving rack on the left past the door ----
    _boxes(c, P, 0.05, 0.3, P.width, 2.2, rng)
    _boxes(c, P, 0.45, 0.75, P.width, 1.8, rng)
    _boxes(c, P, 0.12, 0.42, 0, 2.4, rng)
    _boxes(c, P, 0.68, 0.86, 0, 2.0, rng)
    # floor: concrete with yellow safety lines leading to the dock
    P.quad(c, -0.5, 1, 0, P.width, 0, 0, "#1B2630", plane="floor")
    c.rectangle(-200, P.y(-0.5), W + 400, H)
    src(c, "#1B2630")
    c.fill()
    for a in (0.7, 4.3):
        P.quad(c, -0.5, 1, a - 0.06, a + 0.06, 0, 0, "#C9A23A", 0.75, plane="floor")
    for k in range(6):                                  # stains
        d = rng.uniform(-0.2, 0.9)
        x, y = P.pt(d, rng.uniform(1.2, 3.8), 0)
        c.save()
        c.translate(x, y)
        c.scale(rng.uniform(0.6, 1.2) * P.M(d), 0.12 * P.M(d))
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        src(c, "#121B23", 0.8)
        c.fill()
    # lights
    _caged_bulb(c, P, 0.15, 2.5, t)
    _caged_bulb(c, P, 0.6, 2.5, t, flick=True)
    _caged_bulb(c, P, 0.36, 0.7, t)
    # cold haze near the dock
    gx, gy = P.pt(1, P.width / 2, 1.2)
    glow(c, gx, gy, 5 * P.M(1), "#7FA7C0", 0.08)


# ======================================================================================
# COMFORT DOME (wrong endings): a huge glowing dome in the valley outside the city.
# Inside, people sit in perfect rows and do not move.
# ======================================================================================
def _sky(c, top="#060C16", low="#14273A", horizon=1100, stars=40, seed=3):
    g = cairo.LinearGradient(0, 0, 0, horizon)
    g.add_color_stop_rgb(0, *rgb(top)[:3])
    g.add_color_stop_rgb(1, *rgb(low)[:3])
    c.set_source(g)
    c.paint()
    rng = random.Random(seed)
    for _ in range(stars):
        c.arc(rng.uniform(0, W), rng.uniform(0, horizon * 0.7), rng.uniform(0.8, 2.0), 0, 2 * math.pi)
        src(c, "#FFFFFF", rng.uniform(0.25, 0.7))
        c.fill()


def comfort_dome(c, t, cx=540, base=1240, r=470, inside=1.0, door=1.0, seed=7):
    """Night valley: the city skyline far behind, a translucent glowing dome on the plain,
    rows of seated people inside, a lit doorway and a road leading to it."""
    rng = random.Random(seed)
    _sky(c, horizon=base - 40)
    # distant city on the horizon, dark, a few cold windows
    x = -20
    while x < W:
        bw, bh = rng.randint(30, 70), rng.randint(40, 160)
        c.rectangle(x, base - 120 - bh, bw, bh + 140)
        src(c, "#0F2132")
        c.fill()
        for wy in range(base - 120 - bh + 8, base - 90, 14):
            if rng.random() < 0.12:
                c.rectangle(x + 6, wy, 4, 6)
                src(c, PAL["window_cold"], 0.5)
                c.fill()
        x += bw + rng.randint(0, 8)
    # the plain
    g = cairo.LinearGradient(0, base - 100, 0, H)
    g.add_color_stop_rgb(0, *rgb("#0C1A26")[:3])
    g.add_color_stop_rgb(1, *rgb("#070E15")[:3])
    c.rectangle(0, base - 100, W, H)
    c.set_source(g)
    c.fill()
    # glow of the dome on the land and sky
    glow(c, cx, base - r * 0.4, r * 1.9, "#BFF3FF", 0.22)
    glow(c, cx, base, r * 1.3, "#BFF3FF", 0.12)
    # dome body
    c.save()
    c.arc(cx, base, r, math.pi, 2 * math.pi)
    c.close_path()
    c.clip()
    g = cairo.RadialGradient(cx, base - r * 0.35, r * 0.1, cx, base, r * 1.05)
    g.add_color_stop_rgba(0, 0.93, 0.99, 1.0, 0.95)
    g.add_color_stop_rgba(0.7, 0.72, 0.93, 0.98, 0.85)
    g.add_color_stop_rgba(1, 0.45, 0.78, 0.88, 0.8)
    c.rectangle(cx - r, base - r, 2 * r, r)
    c.set_source(g)
    c.fill()
    # rows of seated people seen through the wall: perfectly even, perfectly still
    if inside > 0:
        for row in range(7):
            yy = base - 30 - row * 26
            n = 26 - row * 2
            span = r * (1.55 - row * 0.12)
            for i in range(n):
                px = cx - span / 2 + span * (i + 0.5) / n
                if abs(px - cx) > math.sqrt(max(0, r * r - (base - yy) ** 2)) - 14:
                    continue
                sz = 9 - row * 0.6
                c.arc(px, yy - sz * 2.2, sz * 0.62, 0, 2 * math.pi)
                rr(c, px - sz * 0.8, yy - sz * 1.6, sz * 1.6, sz * 1.7, sz * 0.5)
                src(c, "#3E6F84", 0.55 * inside)
                c.fill()
    # panel lines
    for k in range(1, 6):
        c.arc(cx, base, r * k / 6, math.pi, 2 * math.pi)
        src(c, "#FFFFFF", 0.18)
        c.set_line_width(2)
        c.stroke()
    for k in range(1, 12):
        a = math.pi + math.pi * k / 12
        c.move_to(cx, base)
        c.line_to(cx + r * math.cos(a), base + r * math.sin(a))
        src(c, "#FFFFFF", 0.14)
        c.set_line_width(2)
        c.stroke()
    c.restore()
    c.arc(cx, base, r, math.pi, 2 * math.pi)
    src(c, "#E8FBFF", 0.8)
    c.set_line_width(4)
    c.stroke()
    # doorway: a tall bright arch at the front
    dw, dh = 90, 150
    rr(c, cx - dw / 2, base - dh, dw, dh + 4, 40)
    src(c, "#FFFFFF", 0.95 * door)
    c.fill()
    glow(c, cx, base - dh * 0.4, 200, "#FFFFFF", 0.3 * door)
    # the road to the door
    _quad(c, [(cx - 30, base), (cx + 30, base), (cx + 320, H + 20), (cx - 320, H + 20)], "#101C27")
    _quad(c, [(cx - 3, base), (cx + 3, base), (cx + 18, H + 20), (cx - 18, H + 20)], "#BFF3FF", 0.12)
    # a soft fog band
    g = cairo.LinearGradient(0, base - 80, 0, base + 160)
    g.add_color_stop_rgba(0, 0.75, 0.93, 1.0, 0)
    g.add_color_stop_rgba(0.5, 0.75, 0.93, 1.0, 0.1)
    g.add_color_stop_rgba(1, 0.75, 0.93, 1.0, 0)
    c.rectangle(0, base - 80, W, 240)
    c.set_source(g)
    c.fill()


# ======================================================================================
# JUNKYARD (wrong endings): broken machines piled under one floodlight, a fence, rain.
# ======================================================================================
def _dead_screen_head(c, x, y, s, ang, col="#9A958A"):
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    rr(c, -0.2 * s, -0.15 * s, 0.4 * s, 0.3 * s, 0.06 * s)
    src(c, col)
    c.fill()
    rr(c, -0.16 * s, -0.11 * s, 0.32 * s, 0.22 * s, 0.04 * s)
    src(c, "#0B1622")
    c.fill()
    c.restore()


def junkyard(c, t, gy=1660, rain=1.0, light=1.0, seed=13):
    """A scrap yard at night. Chain-link fence, a floodlight, piles of broken robots and appliances."""
    rng = random.Random(seed)
    _sky(c, top="#05090F", low="#0F1D2A", horizon=gy - 300, stars=10, seed=9)
    # far piles, dark silhouettes
    for k in range(7):
        px = -60 + k * 190 + rng.randint(-40, 40)
        ph = rng.randint(220, 380)
        c.move_to(px - 180, gy - 260)
        c.curve_to(px - 80, gy - 260 - ph, px + 80, gy - 260 - ph * 0.9, px + 190, gy - 260)
        c.close_path()
        src(c, "#0B1622")
        c.fill()
    # chain-link fence with barbed wire
    fy = gy - 260
    c.rectangle(0, fy - 330, W, 330)
    src(c, "#0D1A26", 0.5)
    c.fill()
    for x in range(-20, W + 40, 26):
        stroke_line(c, [(x, fy - 330), (x + 160, fy)], 1, "#2A3E50", 0.6)
        stroke_line(c, [(x + 160, fy - 330), (x, fy)], 1, "#2A3E50", 0.6)
    for x in range(0, W + 40, 240):
        stroke_line(c, [(x, fy + 10), (x, fy - 360)], 7, "#1A2A38")
    for k in range(3):
        yy = fy - 345 - k * 12
        pts = [(x, yy + 6 * math.sin(x * 0.05 + k)) for x in range(-20, W + 40, 30)]
        stroke_line(c, pts, 2, "#2A3E50")
    # floodlight on a pole, cone of light down onto the main pile
    lx, ly = 860, 420
    stroke_line(c, [(lx + 40, ly), (lx + 40, gy)], 12, "#0B141D")
    rr(c, lx - 30, ly - 24, 90, 44, 8)
    src(c, "#1A2633")
    c.fill()
    g = cairo.LinearGradient(lx, ly, 420, gy)
    g.add_color_stop_rgba(0, 0.88, 0.96, 1.0, 0.32 * light)
    g.add_color_stop_rgba(1, 0.88, 0.96, 1.0, 0.04 * light)
    c.move_to(lx - 20, ly + 14)
    c.line_to(lx + 40, ly + 20)
    c.line_to(820, gy)
    c.line_to(140, gy)
    c.close_path()
    c.set_source(g)
    c.fill()
    glow(c, lx + 10, ly + 4, 90, "#F4FBFF", 0.6 * light)
    # ground
    c.rectangle(0, gy - 20, W, H - gy + 40)
    src(c, "#0B141C")
    c.fill()
    # the main pile in the light: broken robots, a washer, crates, a tire, cables
    pile = [(120, 0.0, 420, 360, "#263443"), (470, 0.0, 560, 470, "#22303E"), (860, 0.0, 420, 330, "#263443")]
    for px, _, pw, ph, col in pile:
        c.move_to(px - pw / 2, gy)
        c.curve_to(px - pw * 0.3, gy - ph, px + pw * 0.3, gy - ph, px + pw / 2, gy)
        c.close_path()
        src(c, col)
        c.fill()
    for i in range(26):
        x = rng.uniform(40, 1000)
        y = gy - rng.uniform(30, 330) * (1 - abs(x - 470) / 900)
        kind = rng.choice(("head", "head", "box", "washer", "arm"))
        if kind == "head":
            _dead_screen_head(c, x, y, rng.uniform(190, 280), rng.uniform(-0.6, 0.6),
                              rng.choice(("#9A958A", "#AEB9C4", "#7E8A95")))
        elif kind == "box":
            c.save()
            c.translate(x, y)
            c.rotate(rng.uniform(-0.4, 0.4))
            c.rectangle(-40, -30, 80, 60)
            src(c, "#3A4A58")
            c.fill()
            c.restore()
        elif kind == "washer":
            rr(c, x - 45, y - 50, 90, 100, 10)
            src(c, "#5E6B76")
            c.fill()
            c.arc(x, y + 5, 28, 0, 2 * math.pi)
            src(c, "#0B141C")
            c.fill()
        else:
            stroke_line(c, [(x, y), (x + rng.uniform(-80, 80), y - rng.uniform(20, 70)),
                            (x + rng.uniform(-110, 110), y - rng.uniform(40, 100))], 14, "#8C978F")
    c.arc(620, gy - 40, 46, 0, 2 * math.pi)
    src(c, "#0A0F14")
    c.fill()
    c.arc(620, gy - 40, 20, 0, 2 * math.pi)
    src(c, "#1A2530")
    c.fill()
    stroke_line(c, [(80, gy - 60), (260, gy - 120), (420, gy - 40), (560, gy - 150)], 5, "#141C24")
    # puddles catching the light
    for px, pw in ((300, 220), (700, 160)):
        c.save()
        c.translate(px, gy + 120)
        c.scale(pw, 18)
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        src(c, "#9FC6DA", 0.1 * light)
        c.fill()
    # rain
    if rain > 0:
        rrng = random.Random(int(t * 24))
        for _ in range(120):
            x = rrng.uniform(0, W)
            y = rrng.uniform(0, H)
            stroke_line(c, [(x, y), (x - 6, y + 34)], 1.5, "#C9E6F5", 0.18 * rain)


# ======================================================================================
# THE MARKET ON FIFTH STREET (Day 2): the storefront at first light, doors that open by themselves.
# Side-view street scale like Day 1 (M px per meter, sidewalk at gy).
# ======================================================================================
def storefront(c, t, doors=0.0, lights=0.0, gy=1380, M=185.0, seed=5):
    """A corner market seen from across the sidewalk: sign, two big windows, sliding glass doors on the right.
    doors 0..1 slides them apart; lights 0..1 turns the store on inside."""
    from cast import night_street
    night_street(c, t, gy, seed=seed)
    # first light low in the sky, still cold
    g = cairo.LinearGradient(0, gy - 1100, 0, gy - 300)
    g.add_color_stop_rgba(0, 0.55, 0.75, 0.85, 0.0)
    g.add_color_stop_rgba(1, 0.55, 0.75, 0.85, 0.12)
    c.rectangle(0, gy - 1100, W, 800)
    c.set_source(g)
    c.fill()
    fx0, fx1 = 40, 1040
    top = gy - 5.0 * M
    c.rectangle(fx0, top, fx1 - fx0, gy - top)
    src(c, "#1A2F42")
    c.fill()
    c.rectangle(fx0 - 14, top - 18, fx1 - fx0 + 28, 26)
    src(c, "#0E1C29")
    c.fill()
    # sign band
    sy0, sy1 = gy - 4.7 * M, gy - 3.85 * M
    rr(c, fx0 + 30, sy0, fx1 - fx0 - 60, sy1 - sy0, 10)
    src(c, "#0D2231")
    c.fill()
    lit = 0.35 + 0.65 * lights
    glow(c, (fx0 + fx1) / 2, (sy0 + sy1) / 2, 420, "#CFEFFF", 0.12 * lights)
    text_c(c, "FIFTH STREET MARKET", (fx0 + fx1) / 2, sy0 + (sy1 - sy0) * 0.66, "Archivo Black", 0.34 * M,
           "#DDF4FF", lit, track=2)
    # glass: two windows on the left, sliding doors on the right
    wy0, wy1 = gy - 3.45 * M, gy - 0.35 * M
    dx0, dx1 = 420, 760
    dy0 = gy - 2.3 * M
    panes = [(80, 380, wy0, wy1), (800, 1000, wy0, wy1), (dx0, dx1, dy0, gy)]
    # what is inside: dark, or lit aisles
    rng = random.Random(seed)
    for x0, x1, y0, y1 in panes:
        c.save()
        c.rectangle(x0, y0, x1 - x0, y1 - y0)
        c.clip()
        c.rectangle(x0, y0, x1 - x0, y1 - y0)
        src(c, "#07111A")
        c.fill()
        if lights > 0:
            gg = cairo.LinearGradient(0, wy0, 0, gy)
            gg.add_color_stop_rgba(0, 0.86, 0.95, 1.0, 0.85 * lights)
            gg.add_color_stop_rgba(1, 0.62, 0.8, 0.9, 0.75 * lights)
            c.rectangle(x0, y0, x1 - x0, y1 - y0)
            c.set_source(gg)
            c.fill()
            for k in range(6):                                   # ceiling light strips
                lx = 60 + k * 175
                c.rectangle(lx, wy0 + 0.2 * M, 110, 10)
                src(c, "#FFFFFF", lights)
                c.fill()
            sx = 20
            while sx < W:                                         # shelf ends, stocked, in rows
                sw = 0.9 * M
                c.rectangle(sx, gy - 1.95 * M, sw, 1.95 * M)
                src(c, "#33536B", lights)
                c.fill()
                for lv in (0.3, 0.75, 1.2, 1.6):
                    px = sx + 6
                    while px < sx + sw - 12:
                        pw = rng.uniform(10, 22)
                        c.rectangle(px, gy - (lv + 0.3) * M, pw, 0.28 * M)
                        src(c, _cool(rng.choice(PRODUCT_COLS), 0.3), lights)
                        c.fill()
                        px += pw + 3
                sx += sw + 0.7 * M
        c.restore()
        c.rectangle(x0, y0, x1 - x0, y1 - y0)
        src(c, "#0A1520")
        c.set_line_width(12)
        c.stroke()
        _quad(c, [(x0 + 30, y0), (x0 + 90, y0), (x0 + 10, y1), (x0 - 50, y1)], "#FFFFFF", 0.05)
    # the sliding doors: two glass leaves with steel frames
    half = (dx1 - dx0) / 2
    off = doors * (half - 14)
    for k, base in ((0, dx0), (1, dx0 + half)):
        lx = base - off if k == 0 else base + off
        c.rectangle(lx, dy0, half, gy - dy0)
        src(c, "#9FD3E6", 0.10)
        c.fill()
        c.rectangle(lx, dy0, half, gy - dy0)
        src(c, "#7C8C99")
        c.set_line_width(10)
        c.stroke()
        stroke_line(c, [(lx + (half - 24 if k == 0 else 24), dy0 + 0.9 * M),
                        (lx + (half - 24 if k == 0 else 24), dy0 + 1.3 * M)], 8, "#AEB9C4")
    c.rectangle(dx0 - 20, dy0 - 30, dx1 - dx0 + 40, 30)
    src(c, "#0A1520")
    c.fill()
    # a small cyan OPEN sign in the window
    ox, oy = 900, wy0 + 0.6 * M
    rr(c, ox - 70, oy - 40, 140, 56, 10)
    src(c, "#06101A", 0.85)
    c.fill()
    glow(c, ox, oy - 12, 90, PAL["cyan"], 0.3)
    text_c(c, "OPEN", ox, oy + 2, "Archivo Black", 36, PAL["cyan"], 0.95)
    # threshold and a mat
    c.rectangle(dx0 - 10, gy - 6, dx1 - dx0 + 20, 10)
    src(c, "#3A4A58")
    c.fill()
    if lights > 0:                                               # light spilling onto the sidewalk
        _quad(c, [(dx0, gy), (dx1, gy), (dx1 + 160, gy + 90), (dx0 - 160, gy + 90)], "#DDF4FF", 0.18 * lights)


# ======================================================================================
# INSIDE THE VAN (Day 2): the cargo area, looking toward the cab; first light through the windshield.
# ======================================================================================
VANP = Persp(y0=1760, y1=1190, xl0=-220, xl1=300, xr0=1300, xr1=780, width=1.75)
VAN_CEIL = 1.8


def van_inside(c, t, dawn=1.0, seed=17):
    P = VANP
    rng = random.Random(seed)
    c.rectangle(0, 0, W, H)
    src(c, "#0B141D")
    c.fill()
    # ceiling, walls
    P.quad(c, -0.6, 1, 0, P.width, VAN_CEIL, 0, "#141F2A", plane="ceil")
    P.quad(c, -0.6, 1, 0, 0, 0, VAN_CEIL, "#1C2A37")
    P.quad(c, -0.6, 1, P.width, P.width, 0, VAN_CEIL, "#18242F")
    for d in (-0.3, 0.0, 0.3, 0.6, 0.85):                      # ribs on the walls and roof
        for a in (0, P.width):
            stroke_line(c, [P.pt(d, a, 0.05), P.pt(d, a, VAN_CEIL)], max(2, 0.05 * P.M(d)), "#111B24")
        stroke_line(c, [P.pt(d, 0, VAN_CEIL), P.pt(d, P.width, VAN_CEIL)], max(2, 0.05 * P.M(d)), "#0E1720")
    # bulkhead behind the seats, with a window into the cab and the windshield beyond
    P.quad(c, 1, 1, 0, P.width, 0, VAN_CEIL, "#223241", plane="front")
    wpts = P.quad(c, 1, 1, 0.25, 1.5, 0.95, 1.6, "#0A121A", plane="front")
    x0, y0 = wpts[3]
    x1, y1 = wpts[1]
    c.save()
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.clip()
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *rgb("#2B4A60")[:3])
    g.add_color_stop_rgb(0.6, *rgb(lerp_hex("#2B4A60", "#8FB4C4", dawn))[:3])
    g.add_color_stop_rgb(1, *rgb("#1B2C3A")[:3])
    c.set_source(g)
    c.paint()
    bx = x0
    while bx < x1:                                              # the street through the windshield
        bw = rng.uniform(20, 46)
        bh = rng.uniform(0.25, 0.6) * (y1 - y0)
        c.rectangle(bx, y1 - bh, bw, bh)
        src(c, "#16293A")
        c.fill()
        bx += bw + rng.uniform(2, 10)
    for sx in (x0 + (x1 - x0) * 0.18, x0 + (x1 - x0) * 0.62):  # seat backs in silhouette
        rr(c, sx, y0 + (y1 - y0) * 0.45, (x1 - x0) * 0.22, (y1 - y0) * 0.7, 14)
        src(c, "#0B141D")
        c.fill()
    c.restore()
    stroke_line(c, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 6, "#0B141D")
    glow(c, (x0 + x1) / 2, (y0 + y1) / 2, 380, "#BFE3F0", 0.16 * dawn)
    # shelving racks with parcels along both walls
    for a, inward in ((0, 0.38), (P.width, -0.38)):
        for lv in (0.55, 1.15):
            P.quad(c, 0.05, 0.9, a, a + inward, lv, 0, "#3B4C5C", plane="floor")
            d = 0.06
            while d < 0.88:
                d2 = min(0.89, d + rng.uniform(0.07, 0.14))
                hh = rng.uniform(0.25, 0.48)
                col = rng.choice(("#8A6A45", "#7A5C3B", "#957450", "#6E5235"))
                P.quad(c, d, d2 - 0.01, a + inward * 0.2, a + inward * 0.2, lv, lv + hh, col)
                P.quad(c, d, d2 - 0.01, a + inward * 0.2, a + inward * 0.2, lv + hh * 0.45, lv + hh * 0.55,
                       "#C9B48C", 0.45)
                d = d2 + 0.01
        for d in (0.05, 0.45, 0.9):
            stroke_line(c, [P.pt(d, a + inward, 0), P.pt(d, a + inward, 1.65)], max(2, 0.03 * P.M(d)), "#0E1720")
    # floor
    P.quad(c, -0.6, 1, 0, P.width, 0, 0, "#16212B", plane="floor")
    c.rectangle(-200, P.y(-0.6), W + 400, H)
    src(c, "#16212B")
    c.fill()
    a = 0.2
    while a < P.width:
        stroke_line(c, [P.pt(-0.6, a, 0), P.pt(1, a, 0)], 1.5, "#1D2A36")
        a += 0.35
    # cold first light falling on the floor
    P.quad(c, 0.2, 1, 0.3, 1.45, 0, 0, "#BFE3F0", 0.07 * dawn, plane="floor")


def lerp_hex(a, b, t):
    ra, rb = rgb(a), rgb(b)
    return "#%02X%02X%02X" % tuple(int(255 * lerp(ra[i], rb[i], t)) for i in range(3))


# ======================================================================================
# INSIDE THE DUMPSTER (Day 2 · A): dark, bags underfoot, the lid stuck open on its broken hinge.
# Seen from the back, looking at the front wall; the gap under the lid shows the alley wall across the way.
# ======================================================================================
DUMP = Persp(y0=1765, y1=1200, xl0=-301, xl1=230, xr0=1381, xr1=850, width=1.8)
DUMP_H = 1.3


def dump_gap_rect(gap):
    """Screen rectangle of the gap between the front wall and the lid."""
    x0, yb = DUMP.pt(1, 0, DUMP_H)
    x1, _ = DUMP.pt(1, DUMP.width, DUMP_H)
    yt = yb - gap * DUMP.M(1)
    return x0, yt, x1, yb


def dumpster_inside(c, t, gap=0.25, beam=None, beam_a=0.0, eye=0.0, eye_x=0.5, glow_k=1.0, seed=23):
    """beam: 0..1 position of the drone's scan light across the gap. eye 0..1: the drone's eye in the gap."""
    P = DUMP
    rng = random.Random(seed)
    # underside of the lid fills the top of the frame
    c.rectangle(0, 0, W, H)
    src(c, "#07110E")
    c.fill()
    x0, yt, x1, yb = dump_gap_rect(gap)
    for k in range(-6, 7):                                     # stiffening ribs on the lid, running toward us
        xa = 540 + k * 95
        stroke_line(c, [(xa, yt - 4), (540 + k * 420, -40)], 10, "#0A1813")
    # the gap: the alley wall across the way, dim
    if gap > 0.003:
        c.save()
        c.rectangle(x0, yt, x1 - x0, yb - yt)
        c.clip()
        c.rectangle(x0, yt, x1 - x0, yb - yt)
        src(c, "#16304A")
        c.fill()
        yy = yb - 6
        while yy > yt - 60:
            stroke_line(c, [(x0, yy), (x1, yy)], 2, "#1D3C57")
            yy -= 16
        if beam is not None and beam_a > 0:
            bx = lerp(x0 - 120, x1 + 120, beam)
            gg = cairo.LinearGradient(bx - 110, 0, bx + 110, 0)
            k = rgb(PAL["beam"])
            gg.add_color_stop_rgba(0, k[0], k[1], k[2], 0)
            gg.add_color_stop_rgba(0.5, k[0], k[1], k[2], 0.85 * beam_a)
            gg.add_color_stop_rgba(1, k[0], k[1], k[2], 0)
            c.rectangle(x0, yt, x1 - x0, yb - yt)
            c.set_source(gg)
            c.fill()
        if eye > 0:
            ex, ey = lerp(x0, x1, eye_x), (yt + yb) / 2 + 6
            r = lerp(30, 150, eye)
            c.save()
            c.translate(ex, ey)
            c.scale(1, 0.5)
            c.arc(0, 0, r * 2.2, 0, 2 * math.pi)
            c.restore()
            src(c, "#1A2633")
            c.fill()
            glow(c, ex, ey, r * 1.8, PAL["cyan"], 0.85)
            c.arc(ex, ey, r * 0.38, 0, 2 * math.pi)
            src(c, "#E8FDFF")
            c.fill()
        c.restore()
    # lid edge (a heavy lip) and the front wall's rim
    stroke_line(c, [(x0 - 40, yt), (x1 + 40, yt)], 14, "#0B1A15")
    # front wall (inside face), side walls
    P.quad(c, 1, 1, 0, P.width, 0, DUMP_H, "#10291F", plane="front")
    P.quad(c, -0.6, 1, 0, 0, 0, DUMP_H, "#0D241B")
    P.quad(c, -0.6, 1, P.width, P.width, 0, DUMP_H, "#0B2018")
    for a in (0.3, 0.6, 0.9, 1.2, 1.5):
        stroke_line(c, [P.pt(1, a, 0.05), P.pt(1, a, DUMP_H - 0.05)], 6, "#0C2119")
    for d in (-0.3, 0.1, 0.5):
        for a in (0, P.width):
            stroke_line(c, [P.pt(d, a, 0.05), P.pt(d, a, DUMP_H)], max(3, 0.04 * P.M(d)), "#09190F")
    stroke_line(c, [P.pt(1, 0, DUMP_H), P.pt(1, P.width, DUMP_H)], 8, "#1C4234")
    for a in (0, P.width):
        stroke_line(c, [P.pt(-0.6, a, DUMP_H), P.pt(1, a, DUMP_H)], 8, "#163A2E")
    # light from the gap washing down the front wall and onto them
    lk = (0.1 + 0.5 * beam_a + 0.6 * eye) * glow_k
    if gap > 0.003:
        glow(c, (x0 + x1) / 2, yb + 40, 520, "#7FD9EE", 0.22 * lk)
    # trash bags piled on the floor
    P.quad(c, -0.6, 1, 0, P.width, 0, 0, "#060B0A", plane="floor")
    c.rectangle(-200, P.y(-0.6), W + 400, H)
    src(c, "#060B0A")
    c.fill()
    for _ in range(14):
        d = rng.uniform(-0.4, 0.95)
        a = rng.uniform(0.1, P.width - 0.1)
        r = rng.uniform(0.2, 0.32) * P.M(d)
        x, y = P.pt(d, a, 0.1)
        c.save()
        c.translate(x, y)
        c.scale(1, 0.62)
        c.arc(0, 0, r, 0, 2 * math.pi)
        c.restore()
        src(c, rng.choice(("#0B1116", "#0E151B", "#10181E")))
        c.fill()
        c.arc(x - r * 0.3, y - r * 0.25, r * 0.35, 3.6, 5.0)
        src(c, "#3A5868", 0.35 * min(1, lk + 0.3))
        c.set_line_width(max(2, r * 0.05))
        c.stroke()


# ======================================================================================
# INSIDE THE COMFORT DOME (wrong endings): rows of people in profile, all facing the same way, perfectly still.
# ======================================================================================
SEAT = dict(lean=-90, th_b=2, sh_b=90, th_f=-2, sh_f=88, ua_f=82, fa_f=6, ua_b=86, fa_b=8, tilt=12)


def seated_person(c, x, gy, M, f=1, tone_i=0, head_down=0.15):
    """A dome sitter in profile on a white stool: rounded, pale, faceless but for a closed eye. M = px per meter."""
    s = M
    body = ("#8FA9B8", "#9CB4C2", "#86A0B0", "#A3B9C5")[tone_i % 4]
    dark = "#6F8B9C"
    # stool
    rr(c, x - 0.22 * s, gy - 0.46 * s, 0.44 * s, 0.06 * s, 0.02 * s)
    src(c, "#F2FBFF")
    c.fill()
    c.rectangle(x - 0.03 * s, gy - 0.42 * s, 0.06 * s, 0.42 * s)
    src(c, "#D5E6EE")
    c.fill()
    # legs: thigh forward, shin down
    stroke_line(c, [(x, gy - 0.5 * s), (x + f * 0.42 * s, gy - 0.5 * s), (x + f * 0.42 * s, gy - 0.04 * s)],
                0.13 * s, dark)
    rr(c, x + f * 0.42 * s - (0.02 if f > 0 else 0.16) * s, gy - 0.07 * s, 0.18 * s, 0.07 * s, 0.03 * s)
    src(c, "#5E7686")
    c.fill()
    # torso
    rr(c, x - 0.17 * s, gy - 1.12 * s, 0.34 * s, 0.66 * s, 0.13 * s)
    src(c, body)
    c.fill()
    # arm resting on the lap
    stroke_line(c, [(x + f * 0.02 * s, gy - 1.0 * s), (x + f * 0.06 * s, gy - 0.62 * s),
                    (x + f * 0.3 * s, gy - 0.6 * s)], 0.09 * s, dark)
    # head, bowed a little
    hx, hy = x + f * (0.02 + 0.05 * head_down) * s, gy - 1.27 * s + 0.03 * head_down * s
    c.arc(hx, hy, 0.13 * s, 0, 2 * math.pi)
    src(c, body)
    c.fill()
    stroke_line(c, [(hx + f * 0.04 * s, hy + 0.0 * s), (hx + f * 0.09 * s, hy + 0.01 * s)], max(1.5, 0.012 * s), "#3E5666")


DOME_ROWS = [(1.0, 1640), (0.78, 1420), (0.61, 1250), (0.48, 1120), (0.38, 1015), (0.3, 935)]


def dome_inside(c, t, M0=300.0, empty_seat=None, seed=29):
    """Bright, cold, silent. empty_seat=(row, index) leaves that stool free (for Milo).
    Returns {(row, index): (x, gy, M)} so a character can be placed on a stool."""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *rgb("#BFE6F2")[:3])
    g.add_color_stop_rgb(0.55, *rgb("#E6F7FC")[:3])
    g.add_color_stop_rgb(1, *rgb("#CFE9F2")[:3])
    c.set_source(g)
    c.paint()
    for k in range(1, 9):                                     # the dome's panel lines arching overhead
        c.arc(540, 2100, 600 + k * 260, math.pi * 1.05, math.pi * 1.95)
        src(c, "#FFFFFF", 0.5)
        c.set_line_width(4)
        c.stroke()
    for k in range(-5, 6):
        stroke_line(c, [(540 + k * 60, 900), (540 + k * 520, -200)], 3, "#FFFFFF", 0.4)
    glow(c, 540, 700, 700, "#FFFFFF", 0.45)
    c.rectangle(0, 900, W, H - 900)
    src(c, "#D6EDF5")
    c.fill()
    seats = {}
    for r in range(len(DOME_ROWS) - 1, -1, -1):
        k, gy = DOME_ROWS[r]
        M = M0 * k
        sp = 0.95 * M
        n = int(W / sp) + 3
        x_off = (r % 2) * sp * 0.5
        for i in range(n):
            x = -sp + i * sp + x_off
            seats[(r, i)] = (x, gy, M)
            if empty_seat == (r, i):
                rr(c, x - 0.22 * M, gy - 0.46 * M, 0.44 * M, 0.06 * M, 0.02 * M)
                src(c, "#F2FBFF")
                c.fill()
                c.rectangle(x - 0.03 * M, gy - 0.42 * M, 0.06 * M, 0.42 * M)
                src(c, "#D5E6EE")
                c.fill()
                continue
            seated_person(c, x, gy, M, f=1, tone_i=(i * 7 + r * 3) % 4)
        # a faint floor shadow line for each row
        c.rectangle(0, gy + 2, W, 3)
        src(c, "#B5D3DE", 0.5)
        c.fill()
    return seats

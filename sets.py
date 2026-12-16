"""Locations and cards for 'After the Robots Won' (flat cartoon, night palette)."""
import math
import random

import cairocffi as cairo

from cast import (PAL, H, W, drone, font, glow, halo_board, milo, night_street, rgb, rr, src, static_bot,
                  streetlamp, stroke_line)


def text_c(c, txt, x, y, fam, size, col, a=1.0, track=0.0):
    font(c, fam, size)
    if track:
        widths = [c.text_extents(ch)[4] for ch in txt]
        tw = sum(widths) + track * (len(txt) - 1)
        cx = x - tw / 2
        src(c, col, a)
        for ch, w in zip(txt, widths):
            c.move_to(cx, y)
            c.show_text(ch)
            cx += w + track
        return tw
    e = c.text_extents(txt)
    c.move_to(x - e[4] / 2, y)
    src(c, col, a)
    c.show_text(txt)
    return e[4]


# ---------------- delivery van (real size: 5.9 m long, 2.65 m tall) ----------------
def van(c, x, gy, M, door=0.0):
    """Side view delivery van, cab on the left, sized in meters (M = pixels per meter).
    door 0..1 slides the side door open. Returns the door opening (x, width, top)."""
    L, Hh = 5.9 * M, 2.65 * M
    top = gy - Hh
    wr = 0.36 * M
    c.save()
    c.translate(x + L / 2, gy + 4)
    c.scale(1, 0.08)
    c.arc(0, 0, L * 0.55, 0, 2 * math.pi)
    c.restore()
    src(c, "#000000", 0.45)
    c.fill()
    body_bot = gy - wr * 0.9
    c.move_to(x + 0.18 * M, top + 0.75 * M)
    c.line_to(x + 0.75 * M, top + 0.05 * M)
    c.line_to(x + L - 0.06 * M, top)
    c.line_to(x + L, top + 0.1 * M)
    c.line_to(x + L, body_bot)
    c.line_to(x, body_bot)
    c.line_to(x, top + 1.2 * M)
    c.close_path()
    src(c, "#B9C6D2")
    c.fill()
    c.rectangle(x, body_bot - 0.42 * M, L, 0.42 * M)
    src(c, "#8D9BA9")
    c.fill()
    # cab windows
    c.move_to(x + 0.24 * M, top + 0.78 * M)
    c.line_to(x + 0.78 * M, top + 0.16 * M)
    c.line_to(x + 1.35 * M, top + 0.16 * M)
    c.line_to(x + 1.35 * M, top + 1.12 * M)
    c.line_to(x + 0.12 * M, top + 1.12 * M)
    c.close_path()
    src(c, "#0B1622")
    c.fill()
    stroke_line(c, [(x + 0.8 * M, top + 0.3 * M), (x + 0.5 * M, top + 0.95 * M)], 0.05 * M, "#2E4A60", 0.6)
    stroke_line(c, [(x + 1.45 * M, top + 0.1 * M), (x + 1.45 * M, body_bot)], 0.03 * M, "#8D9BA9")
    # logo stripe (fictional company)
    c.rectangle(x + 3.4 * M, top + 1.05 * M, L - 3.6 * M, 0.3 * M)
    src(c, PAL["pack_stripe"], 0.9)
    c.fill()
    text_c(c, "QUIKDROP", x + 3.4 * M + (L - 3.6 * M) / 2, top + 1.29 * M, "Archivo Black", 0.22 * M, "#0B1622")
    # sliding side door, 1.3 m wide and 1.85 m tall
    dx0, dw, dtop = x + 1.7 * M, 1.3 * M, top + 0.35 * M
    dh = body_bot - dtop - 0.08 * M
    c.rectangle(dx0, dtop, dw, dh)
    src(c, "#05090E")
    c.fill()
    glow(c, dx0 + dw / 2, dtop + dh * 0.5, 0.9 * M, "#FFB070", 0.12 * door)
    off = door * 1.25 * M
    c.rectangle(dx0 + off, dtop, dw, dh)
    src(c, "#AEBBC8")
    c.fill()
    c.rectangle(dx0 + off, dtop, dw, dh)
    src(c, "#7D8B99")
    c.set_line_width(0.03 * M)
    c.stroke()
    rr(c, dx0 + off + 0.1 * M, dtop + dh * 0.45, 0.22 * M, 0.07 * M, 0.03 * M)
    src(c, "#55626F")
    c.fill()
    # wheels
    for wx in (x + 0.95 * M, x + L - 1.0 * M):
        c.arc(wx, gy - wr, wr, 0, 2 * math.pi)
        src(c, "#0B0F14")
        c.fill()
        c.arc(wx, gy - wr, wr * 0.45, 0, 2 * math.pi)
        src(c, "#6C7682")
        c.fill()
    rr(c, x + 0.03 * M, top + 1.55 * M, 0.16 * M, 0.2 * M, 0.04 * M)
    src(c, "#3A4652")
    c.fill()
    return dict(door=(dx0, dw, dtop))


# ---------------- alley in one-point perspective ----------------
# depth d: 0 = nearest the camera, 1 = the far end where the alley meets the street
AY0, AY1 = 1560.0, 900.0           # floor y at d=0 and d=1
AXL0, AXL1, AXR0, AXR1 = -40.0, 445.0, 1120.0, 635.0
ALLEY_W = 3.6                      # meters between the walls


def ay(d):
    return AY0 + (AY1 - AY0) * d


def axl(d):
    return AXL0 + (AXL1 - AXL0) * d


def axr(d):
    return AXR0 + (AXR1 - AXR0) * d


def aM(d):
    return (axr(d) - axl(d)) / ALLEY_W


def d_at(y):
    return (AY0 - y) / (AY0 - AY1)


def apt(d, across, h):
    """Point in the alley: depth d, meters from the left wall, meters above the floor."""
    return (axl(d) + across * aM(d), ay(d) - h * aM(d))


def _quad(c, pts, col, a=1.0):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()
    src(c, col, a)
    c.fill()


def alley(c, t, blue=0.0, seed=4):
    """Narrow alley between two tall brick buildings, a strip of night sky above, the lit street at the far end."""
    g = cairo.LinearGradient(0, 0, 0, AY1)
    g.add_color_stop_rgb(0, *rgb("#070E19")[:3])
    g.add_color_stop_rgb(1, *rgb("#13283D")[:3])
    c.set_source(g)
    c.paint()
    rng = random.Random(seed)
    for _ in range(18):
        c.arc(rng.uniform(380, 700), rng.uniform(0, 240), rng.uniform(1, 2.2), 0, 2 * math.pi)
        src(c, "#FFFFFF", rng.uniform(0.3, 0.7))
        c.fill()
    # the street beyond the far end: buildings across the road, a lamp, fog
    lit = PAL["cyan"]
    far_top = ay(1) - 12 * aM(1)
    for bx, bw, bh in ((430, 70, 420), (500, 60, 520), (560, 90, 380)):
        c.rectangle(bx, AY1 - bh * 0.6, bw, bh)
        src(c, "#16304A")
        c.fill()
        for wy in range(int(AY1 - bh * 0.6) + 12, int(AY1) - 20, 22):
            if rng.random() < 0.4:
                c.rectangle(bx + 10, wy, 8, 10)
                src(c, PAL["window_cold"], 0.5)
                c.fill()
    glow(c, 540, AY1 - 120, 220, "#E9FBFF" if blue < 0.05 else lit, 0.25 + 0.45 * blue)
    c.rectangle(AXL1, AY1 - 6, AXR1 - AXL1, 8)
    src(c, "#2A4058")
    c.fill()
    # floor
    _quad(c, [(AXL0, AY0), (AXL1, AY1), (AXR1, AY1), (AXR0, AY0)], "#0D1A26")
    c.rectangle(-200, AY0, W + 400, H - AY0 + 200)
    src(c, "#0D1A26")
    c.fill()
    for k in range(9):          # wet streaks running toward the far end
        a = k / 8
        p0 = (lerp_(AXL0, AXR0, a), AY0 + 300)
        p1 = (lerp_(AXL1, AXR1, a), AY1)
        stroke_line(c, [p0, p1], 2, "#1A3044")
    for d0, ac, wd in ((0.35, 1.2, 1.4), (0.6, 2.2, 1.0), (0.15, 2.6, 1.6)):     # puddles
        cx, cy = apt(d0, ac, 0)
        c.save()
        c.translate(cx, cy)
        c.scale(wd * aM(d0) / 2, 0.12 * aM(d0))
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        src(c, lit if blue > 0.05 else "#5C7E96", 0.12 + 0.3 * blue)
        c.fill()
    # walls
    big = 30
    _quad(c, [apt(-0.3, 0, 0), apt(1, 0, 0), apt(1, 0, 12), apt(-0.3, 0, big)], "#14293B")
    _quad(c, [apt(-0.3, ALLEY_W, 0), apt(1, ALLEY_W, 0), apt(1, ALLEY_W, 12), apt(-0.3, ALLEY_W, big)], "#0F2030")
    # brick courses
    hh = 0.45
    while hh < 12:
        for acr, col in ((0, "#1A3448"), (ALLEY_W, "#142A3C")):
            stroke_line(c, [apt(-0.3, acr, hh), apt(1, acr, hh)], 1.6, col)
        hh += 0.45
    # wall bases and roof edges
    for acr in (0, ALLEY_W):
        stroke_line(c, [apt(-0.3, acr, 0), apt(1, acr, 0)], 4, "#06101A")
        stroke_line(c, [apt(1, acr, 0), apt(1, acr, 12)], 3, "#06101A")
    # windows on both walls (dark, one dimly lit)
    for acr in (0, ALLEY_W):
        for d1, d2 in ((0.06, 0.2), (0.34, 0.44), (0.58, 0.65), (0.76, 0.8)):
            for h1 in (3.6, 6.8, 10.0):
                q = [apt(d1, acr, h1), apt(d2, acr, h1), apt(d2, acr, h1 + 1.5), apt(d1, acr, h1 + 1.5)]
                on = rng.random() < 0.12
                _quad(c, q, "#C9F2FF" if on else "#08131E", 0.5 if on else 1.0)
    # right wall: a back door with a small light above it
    _quad(c, [apt(0.42, ALLEY_W, 0), apt(0.5, ALLEY_W, 0), apt(0.5, ALLEY_W, 2.2), apt(0.42, ALLEY_W, 2.2)], "#0A1622")
    lx, ly = apt(0.46, ALLEY_W - 0.1, 2.6)
    flick = 0.35 if int(t * 9) % 17 == 0 else 1.0
    glow(c, lx, ly, 1.4 * aM(0.46), "#E9FBFF", 0.35 * flick)
    # pipe along the right wall
    stroke_line(c, [apt(-0.3, ALLEY_W - 0.05, 2.8), apt(1, ALLEY_W - 0.05, 2.8)], 10, "#08121B")
    stroke_line(c, [apt(0.22, ALLEY_W - 0.05, 0), apt(0.22, ALLEY_W - 0.05, 12)], 14, "#08121B")
    # fire escape on the left wall
    for h in (3.2, 6.2, 9.2):
        plat = [apt(0.12, 0, h), apt(0.48, 0, h), apt(0.48, 1.0, h), apt(0.12, 1.0, h)]
        _quad(c, plat, "#0A141E")
        stroke_line(c, [apt(0.12, 1.0, h + 0.9), apt(0.48, 1.0, h + 0.9)], 4, "#0A141E")
        for dd in (0.12, 0.2, 0.28, 0.36, 0.44, 0.48):
            stroke_line(c, [apt(dd, 1.0, h), apt(dd, 1.0, h + 0.9)], 3, "#0A141E")
        stroke_line(c, [apt(0.16, 0.8, h), apt(0.44, 0.8, h + 3.0)], 5, "#0A141E")
    # wires across the alley
    for d0, h0 in ((0.55, 7.5), (0.75, 8.5)):
        p0, p1 = apt(d0, 0, h0), apt(d0, ALLEY_W, h0)
        c.move_to(*p0)
        c.curve_to(p0[0] + 40, p0[1] + 40, p1[0] - 40, p1[1] + 40, *p1)
        src(c, "#06101A")
        c.set_line_width(2)
        c.stroke()
    # fog toward the far end, tinted by the street light
    gg = cairo.LinearGradient(0, AY1 - 300, 0, AY1 + 200)
    tint = rgb(lit) if blue > 0.05 else (0.75, 0.9, 1.0)
    gg.add_color_stop_rgba(0, tint[0], tint[1], tint[2], 0)
    gg.add_color_stop_rgba(0.6, tint[0], tint[1], tint[2], 0.1 + 0.12 * blue)
    gg.add_color_stop_rgba(1, tint[0], tint[1], tint[2], 0)
    c.rectangle(0, AY1 - 300, W, 500)
    c.set_source(gg)
    c.fill()


def lerp_(a, b, t):
    return a + (b - a) * t


def dumpster(c, d, across, lid=0.0):
    """A 1.8 m wide, 1.3 m tall dumpster standing at depth d, its left side `across` meters from the left wall."""
    M = aM(d)
    x, gy = apt(d, across, 0)
    w, h = 1.8 * M, 1.3 * M
    c.save()
    c.translate(x + w / 2, gy + 2)
    c.scale(1, 0.1)
    c.arc(0, 0, w * 0.6, 0, 2 * math.pi)
    c.restore()
    src(c, "#000000", 0.4)
    c.fill()
    # top (seen slightly from above)
    _quad(c, [(x, gy - h), (x + w, gy - h), (x + w - 0.1 * M, gy - h - 0.25 * M), (x + 0.1 * M, gy - h - 0.25 * M)], "#163A2E")
    c.rectangle(x, gy - h, w, h - 0.12 * M)
    src(c, "#1E4A3B")
    c.fill()
    for k in range(1, 5):
        stroke_line(c, [(x + k * w / 5, gy - h + 0.1 * M), (x + k * w / 5, gy - 0.25 * M)], 0.04 * M, "#163A2E")
    if lid > 0:      # lid propped open on a broken hinge: the dark inside shows through the gap
        _quad(c, [(x + 0.04 * M, gy - h - 0.01 * M), (x + w - 0.04 * M, gy - h - 0.01 * M),
                  (x + w - 0.12 * M, gy - h - 0.23 * M), (x + 0.12 * M, gy - h - 0.23 * M)], "#05080B")
    c.save()
    c.translate(x - 0.03 * M, gy - h)
    c.rotate(-0.6 * lid)
    c.rectangle(0, -0.08 * M, w + 0.06 * M, 0.1 * M)
    src(c, "#123126")
    c.fill()
    c.restore()
    for wx in (x + 0.25 * M, x + w - 0.25 * M):
        c.arc(wx, gy - 0.08 * M, 0.09 * M, 0, 2 * math.pi)
        src(c, "#0B0F14")
        c.fill()


def junk_back(c, d, across):
    """Junk pile pieces behind Static: crates and a broken lamp."""
    M = aM(d)
    x, gy = apt(d, across, 0)
    for bx, by, bw, bh, col in ((0.0, 1.0, 0.9, 0.7, "#4A3A2A"), (0.8, 0.75, 0.7, 0.55, "#3E3123"),
                                (0.3, 1.55, 0.6, 0.45, "#463827")):
        c.rectangle(x + bx * M, gy - by * M, bw * M, bh * M)
        src(c, col)
        c.fill()
        stroke_line(c, [(x + bx * M + 0.05 * M, gy - by * M + bh * M / 2),
                        (x + (bx + bw) * M - 0.05 * M, gy - by * M + bh * M / 2)], 0.03 * M, "#2C2218")
    stroke_line(c, [(x + 0.4 * M, gy - 1.55 * M), (x + 0.1 * M, gy - 2.1 * M), (x - 0.1 * M, gy - 2.15 * M)],
                0.05 * M, "#2A333D")


def junk_front(c, d, across):
    """Bags and a tire in front of Static (draw after Static)."""
    M = aM(d)
    x, gy = apt(d, across, 0)
    for bx, r in ((0.1, 0.38), (0.6, 0.32), (1.25, 0.4)):
        c.save()
        c.translate(x + bx * M, gy - r * 0.7 * M)
        c.scale(1, 0.78)
        c.arc(0, 0, r * M, 0, 2 * math.pi)
        c.restore()
        src(c, "#0B0F14")
        c.fill()
        c.arc(x + bx * M - r * 0.3 * M, gy - r * 0.95 * M, r * 0.18 * M, 3.6, 5.2)
        src(c, "#3A4A5A", 0.6)
        c.set_line_width(0.02 * M)
        c.stroke()
    c.save()
    c.translate(x + 0.95 * M, gy - 0.33 * M)
    c.scale(0.55, 1)
    c.arc(0, 0, 0.33 * M, 0, 2 * math.pi)
    src(c, "#0A0D12")
    c.set_line_width(0.18 * M)
    c.stroke()
    c.restore()


# ---------------- phone close-up ----------------
NOTES = [("QUIKDROP", "#2FB8C8"), ("BANK", "#4F7CFF"), ("MESSAGES", "#3CCB6A"), ("CLOUD PHOTOS", "#FFB02E")]


def phone_close(c, t, shown, glitch=0.0):
    """Close-up of Milo's phone: notification cards slide in (shown = float count), then a HALO glitch."""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *rgb("#08111F")[:3])
    g.add_color_stop_rgb(1, *rgb("#14283C")[:3])
    c.set_source(g)
    c.paint()
    rng = random.Random(2)
    for _ in range(14):
        glow(c, rng.uniform(0, W), rng.uniform(200, 1500), rng.uniform(40, 120), "#9FE3F2", 0.08)
    c.save()
    c.translate(540, 980)
    c.rotate(math.radians(-4))
    # sleeve + hand behind the phone
    stroke_line(c, [(260, 900), (120, 520)], 170, PAL["hoodie"])
    rr(c, -270, 300, 160, 230, 70)
    src(c, PAL["skin"])
    c.fill()
    # phone
    rr(c, -250, -470, 500, 960, 60)
    src(c, "#05080C")
    c.fill()
    sx, sy, sw, sh = -226, -446, 452, 912
    rr(c, sx, sy, sw, sh, 44)
    src(c, "#0F1823")
    c.fill()
    text_c(c, "3:12 AM", 0, sy + 64, "Archivo Black", 30, "#E8EEF4")
    text_c(c, "Tuesday", 0, sy + 104, "Archivo Black", 22, "#8EA0B2")
    for i, (app, col) in enumerate(NOTES):
        k = clamp01(shown - i)
        if k <= 0:
            continue
        y = sy + 160 + i * 150 + (1 - ease01(k)) * 60
        rr(c, sx + 18, y, sw - 36, 128, 22)
        src(c, "#E9EEF3", 0.92 * ease01(k))
        c.fill()
        rr(c, sx + 38, y + 24, 44, 44, 10)
        src(c, col, ease01(k))
        c.fill()
        font(c, "Archivo Black", 22)
        src(c, "#516070", ease01(k))
        c.move_to(sx + 100, y + 50)
        c.show_text(app)
        font(c, "Archivo Black", 30)
        src(c, "#E0284A", ease01(k))
        c.move_to(sx + 38, y + 104)
        c.show_text("Account deactivated.")
    if glitch > 0:
        c.save()
        rr(c, sx, sy, sw, sh, 44)
        c.clip()
        gg = cairo.RadialGradient(0, -60, 10, 0, 0, 520)
        gg.add_color_stop_rgba(0, *rgb(PAL["halo"])[:3], glitch)
        gg.add_color_stop_rgba(1, *rgb(PAL["halo_edge"])[:3], glitch)
        c.set_source(gg)
        c.paint()
        for dx in (-90, 90):
            c.arc(dx, -100, 44, math.pi * 1.12, math.pi * 1.88)
            src(c, "#123445", glitch)
            c.set_line_width(12)
            c.stroke()
        c.arc(0, -40, 80, math.pi * 0.15, math.pi * 0.85)
        c.stroke()
        rng = random.Random(int(t * 30))
        for _ in range(7):
            yy = rng.uniform(sy, sy + sh)
            c.rectangle(sx + rng.uniform(-40, 40), yy, sw, rng.uniform(6, 30))
            src(c, rng.choice(["#0F1823", PAL["cyan"], "#E0284A"]), 0.7 * glitch)
            c.fill()
        c.restore()
    # thumb over the edge
    rr(c, 170, 120, 120, 70, 34)
    src(c, PAL["skin"])
    c.fill()
    c.restore()


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease01(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


# ---------------- wide street with several billboards ----------------
def billboards_wide(c, t, lit, gy=1380, M=185):
    night_street(c, t, gy)
    boards = [(40, 760, 300, 170), (330, 520, 560, 300), (760, 900, 290, 170)]
    for (x, y, w, h), k in zip(boards, lit):
        if k <= 0.01:
            rr(c, x - 10, y - 10, w + 20, h + 20, 12)
            src(c, "#0B141E")
            c.fill()
            rr(c, x, y, w, h, 8)
            src(c, "#101C28")
            c.fill()
            continue
        on = k if k >= 1 else (1.0 if int(t * 22) % 2 else 0.25)
        halo_board(c, x, y, w, h, t, glow_a=on, lines=("RELOCATION COMPLETE.",) if w < 400 else
                   ("RELOCATION COMPLETE.", "THANK YOU FOR YOUR COOPERATION."))
        if on < 1:
            rr(c, x, y, w, h, 8)
            src(c, "#05090E", 1 - on)
            c.fill()
    streetlamp(c, 980, gy, t, M=M)


# ---------------- title and vote cards ----------------
def title_card(c, t, day=1, gy=1500):
    c.rectangle(0, 0, W, H)
    src(c, "#05090F")
    c.fill()
    rng = random.Random(9)
    x = -20
    while x < W:
        w = rng.randint(90, 180)
        h = rng.randint(220, 520)
        c.rectangle(x, gy - h, w, h + 500)
        src(c, "#0C1826")
        c.fill()
        for wy in range(gy - h + 24, gy, 40):
            for wx in range(x + 14, x + w - 20, 30):
                if rng.random() < 0.05:
                    c.rectangle(wx, wy, 12, 18)
                    src(c, PAL["window_cold"], 0.5)
                    c.fill()
        x += w + rng.randint(0, 20)
    glow(c, 760, gy - 420, 420, PAL["halo_edge"], 0.12)
    k = ease01(t / 0.6)
    s = 0.9 + 0.1 * k
    c.save()
    c.translate(540, 860)
    c.scale(s, s)
    text_c(c, f"DAY {day}", 0, 0, "Anton", 230, "#FFFFFF", k)
    text_c(c, "AFTER THE ROBOTS WON", 0, 110, "Archivo Black", 50, PAL["cyan"], ease01((t - 0.35) / 0.5), track=4)
    c.restore()
    # scan line sweeping down
    yy = (t * 700) % (H + 200) - 100
    c.rectangle(0, yy, W, 3)
    src(c, PAL["cyan"], 0.35)
    c.fill()


def vote_card(c, t, opt_a="HIDE IN THE DUMPSTER", opt_b="RUN BACK TO THE VAN", day_next=2):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *rgb("#06101C")[:3])
    g.add_color_stop_rgb(1, *rgb("#0E2234")[:3])
    c.set_source(g)
    c.paint()
    for xx in range(0, W, 60):
        stroke_line(c, [(xx, 0), (xx, H)], 1, "#FFFFFF", 0.03)
    text_c(c, "YOU DECIDE", 540, 360, "Archivo Black", 44, PAL["cyan"], ease01(t / 0.4), track=6)
    text_c(c, f"DAY {day_next}", 540, 520, "Anton", 170, "#FFFFFF", ease01((t - 0.15) / 0.4))
    for i, (letter, label) in enumerate((("A", opt_a), ("B", opt_b))):
        k = ease01((t - 0.5 - 0.25 * i) / 0.4)
        y = 640 + i * 250 + (1 - k) * 40
        rr(c, 90, y, 900, 200, 28)
        src(c, "#FFFFFF", 0.07 * k)
        c.fill()
        rr(c, 90, y, 900, 200, 28)
        src(c, PAL["cyan"] if i == 0 else "#FF7A2F", k)
        c.set_line_width(4)
        c.stroke()
        c.arc(190, y + 100, 62, 0, 2 * math.pi)
        src(c, PAL["cyan"] if i == 0 else "#FF7A2F", k)
        c.fill()
        text_c(c, letter, 190, y + 128, "Anton", 80, "#06101C", k)
        font(c, "Archivo Black", 44)
        src(c, "#FFFFFF", k)
        words = label.split()
        line1 = " ".join(words[:3])
        line2 = " ".join(words[3:])
        c.move_to(290, y + (92 if line2 else 118))
        c.show_text(line1)
        if line2:
            c.move_to(290, y + 146)
            c.show_text(line2)
    text_c(c, "COMMENT A OR B", 540, 1230, "Archivo Black", 52, "#FFFFFF", ease01((t - 1.2) / 0.4), track=3)
    text_c(c, "THEN FIND YOUR ANSWER ON OUR PROFILE", 540, 1305, "Archivo Black", 34, "#8EA0B2",
           ease01((t - 1.5) / 0.4), track=2)
    static_bot(c, 900, 2190, s=1.1, f=-1, text="?", t=t, crackle=0.0)


def cold_title(c, lt, label):
    """Cold-open title over the episode's scariest frame: DAY N · A big, AFTER THE ROBOTS WON under it.
    Fully readable from 0.5 s, which is the TikTok cover frame."""
    g = cairo.LinearGradient(0, 0, 0, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.78)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
    c.rectangle(0, 0, W, 900)
    c.set_source(g)
    c.fill()
    size = 230
    font(c, "Anton", size)
    wdt = c.text_extents(label)[4]
    if wdt > 940:
        size *= 940 / wdt
    s = 1.0 + 0.04 * (1 - min(1, lt / 0.5))
    c.save()
    c.translate(540, 400)
    c.scale(s, s)
    text_c(c, label, 0, 0, "Anton", size, "#FFFFFF", 1.0)
    text_c(c, "AFTER THE ROBOTS WON", 0, 110, "Archivo Black", 50, PAL["cyan"], 1.0, track=4)
    c.restore()

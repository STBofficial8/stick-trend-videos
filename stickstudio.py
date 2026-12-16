"""Stick-figure scene renderer for the trend-video series (1080x1920, cairo)."""
import math
import random

import cairocffi as cairo

W, H = 1080, 1920
FLOOR_Y = 1300


def rgb(h, a=1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


STYLES = {
    "notebook": dict(
        label="A · Notebook", bg="#FBFAF5", ink="#1E1E1E", accent="#F28C28",
        line_w=11, wobble=2.6, passes=1, outline=None,
        title_font=("Comic Relief", True), title_size=80, title_color="#1E1E1E",
        title_upper=False, title_stroke=None,
        sub_font=("Comic Relief", True), sub_size=54, sub_box="#FFE97A", sub_text="#1E1E1E",
        chip_bg="#1E1E1E", chip_text="#FBFAF5", paper=True,
    ),
    "chalk": dict(
        label="B · Chalkboard", bg="#26332D", ink="#F1F0E8", accent="#F5D76E",
        line_w=10, wobble=3.2, passes=3, outline=None,
        title_font=("Comic Relief", True), title_size=80, title_color="#F1F0E8",
        title_upper=False, title_stroke=None,
        sub_font=("Comic Relief", True), sub_size=54, sub_box=None, sub_text="#F5D76E",
        chip_bg="#F5D76E", chip_text="#26332D", chalkboard=True,
    ),
    "pop": dict(
        label="C · Bold pop", bg="#FF6B2C", ink="#111111", accent="#FFD23F",
        line_w=17, wobble=0.0, passes=1, outline="#FFFFFF", outline_w=34,
        title_font=("Anton", False), title_size=118, title_color="#FFFFFF",
        title_upper=True, title_stroke="#111111",
        sub_font=("Archivo Black", False), sub_size=48, sub_box="#FFFFFF", sub_text="#111111",
        chip_bg="#111111", chip_text="#FFFFFF", shadows=True,
    ),
}


# ---------- drawing helpers ----------

def wobble_points(pts, amp, rng, step=28):
    """Subdivide a polyline and nudge it sideways so it looks hand drawn."""
    if amp <= 0:
        return pts
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0) or 1
        n = max(2, int(L / step))
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        ph, fr = rng.uniform(0, 6.28), rng.uniform(1.2, 2.4)
        for i in range(n):
            t = i / n
            off = amp * math.sin(ph + fr * t * math.pi) * math.sin(t * math.pi)
            out.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
    out.append(pts[-1])
    return out


def poly(ctx, pts):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)


def ink_lines(ctx, st, lines, rng, width=None, color=None, use_outline=True):
    """Stroke polylines in the style's line treatment (outline, chalk passes, wobble)."""
    width = width or st["line_w"]
    color = color or st["ink"]
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    wob = [wobble_points(l, st["wobble"], rng) for l in lines]
    if st.get("outline") and use_outline:
        ctx.set_source_rgba(*rgb(st["outline"]))
        ctx.set_line_width(width + st["outline_w"] - st["line_w"])
        for l in wob:
            poly(ctx, l)
            ctx.stroke()
    passes = st["passes"]
    for p in range(passes):
        a = 1.0 if passes == 1 else 0.55
        ctx.set_source_rgba(*rgb(color, a))
        ctx.set_line_width(width * (1.0 if passes == 1 else rng.uniform(0.7, 1.0)))
        for l in wob:
            j = (lambda: rng.uniform(-1.6, 1.6)) if passes > 1 else (lambda: 0)
            poly(ctx, [(x + j(), y + j()) for x, y in l])
            ctx.stroke()


def ink_circle(ctx, st, cx, cy, r, rng, fill=None, width=None):
    pts = [(cx + r * math.cos(a / 40 * 2 * math.pi), cy + r * math.sin(a / 40 * 2 * math.pi))
           for a in range(41)]
    if fill:
        if st.get("outline"):
            ctx.set_source_rgba(*rgb(st["outline"]))
            ctx.arc(cx, cy, r + (st["outline_w"] - st["line_w"]) / 2 + (width or st["line_w"]) / 2, 0, 2 * math.pi)
            ctx.fill()
        ctx.set_source_rgba(*rgb(fill))
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.fill()
    ink_lines(ctx, st, [pts], rng, width=width, use_outline=not fill)


# ---------- backgrounds ----------

def background(ctx, st, rng):
    ctx.set_source_rgba(*rgb(st["bg"]))
    ctx.paint()
    if st.get("paper"):
        ctx.set_line_width(3)
        ctx.set_source_rgba(*rgb("#C9DDF0"))
        for y in range(150, H, 72):
            ctx.move_to(0, y)
            ctx.line_to(W, y)
            ctx.stroke()
        ctx.set_source_rgba(*rgb("#F2B8B8"))
        ctx.move_to(96, 0)
        ctx.line_to(96, H)
        ctx.stroke()
    if st.get("chalkboard"):
        for _ in range(14):  # soft eraser smudges
            x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(150, 420)
            g = cairo.RadialGradient(x, y, 0, x, y, r)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.045)
            g.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.set_source(g)
            ctx.arc(x, y, r, 0, 2 * math.pi)
            ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.05)
        for _ in range(5000):
            ctx.rectangle(rng.uniform(0, W), rng.uniform(0, H), 2, 2)
        ctx.fill()


# ---------- stick figure ----------

LIMB = dict(torso=175, uarm=105, farm=100, thigh=125, shin=125, head=50)


def figure(ctx, st, hip, pose, face, rng, s=1.0, draw=True):
    """pose: angles in degrees (0 = right, 90 = down). face: +1 right, -1 left.
    Returns joint positions so props can be attached."""
    def go(p, ang, ln):
        a = math.radians(ang)
        return (p[0] + ln * s * math.cos(a), p[1] + ln * s * math.sin(a))

    neck = go(hip, pose["torso"], LIMB["torso"])
    sh = go(hip, pose["torso"], LIMB["torso"] * 0.88)
    head = go(neck, pose["torso"], LIMB["head"] + 8)
    j = {"hip": hip, "neck": neck, "head": head}
    lines = [[hip, neck]]
    for side in "lr":
        el = go(sh, pose["ua_" + side], LIMB["uarm"])
        ha = go(el, pose["fa_" + side], LIMB["farm"])
        kn = go(hip, pose["th_" + side], LIMB["thigh"])
        ft = go(kn, pose["sh_" + side], LIMB["shin"])
        lines += [[sh, el, ha], [hip, kn, ft]]
        j["hand_" + side], j["foot_" + side] = ha, ft
    if not draw:
        return j
    if st.get("shadows"):
        ctx.set_source_rgba(0, 0, 0, 0.18)
        ctx.save()
        ctx.translate(hip[0], FLOOR_Y + 8)
        ctx.scale(1, 0.18)
        ctx.arc(0, 0, 95, 0, 2 * math.pi)
        ctx.restore()
        ctx.fill()
    ink_lines(ctx, st, lines, rng)
    ink_circle(ctx, st, head[0], head[1], LIMB["head"] * s, rng, fill=st["bg"] if not st.get("outline") else "#FFFFFF")
    # face: two eyes looking where the figure faces, small mouth
    ex = head[0] + face * 16 * s
    for dx in (-11, 11):
        ctx.set_source_rgba(*rgb(st["ink"]))
        ctx.arc(ex + dx * s, head[1] - 8 * s, 5.5 * s, 0, 2 * math.pi)
        ctx.fill()
    ctx.set_line_width(4.5 * s)
    ctx.set_source_rgba(*rgb(st["ink"]))
    ctx.arc(ex, head[1] + 8 * s, 13 * s, math.radians(25), math.radians(155))
    ctx.stroke()
    return j


# ---------- text ----------

def wrap(ctx, text, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if ctx.text_extents(t)[4] <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def set_font(ctx, font, size):
    fam, bold = font
    ctx.select_font_face(fam, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def chip(ctx, st, text, y):
    set_font(ctx, ("Archivo Black", False), 34)
    tw = ctx.text_extents(text)[4]
    x = (W - tw) / 2
    ctx.set_source_rgba(*rgb(st["chip_bg"]))
    rounded(ctx, x - 26, y - 44, tw + 52, 62, 31)
    ctx.fill()
    ctx.set_source_rgba(*rgb(st["chip_text"]))
    ctx.move_to(x, y)
    ctx.show_text(text)


def rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def title(ctx, st, text, top):
    text = text.upper() if st["title_upper"] else text
    set_font(ctx, st["title_font"], st["title_size"])
    lh = st["title_size"] * 1.12
    for i, line in enumerate(wrap(ctx, text, 900)):
        tw = ctx.text_extents(line)[4]
        x, y = (W - tw) / 2, top + st["title_size"] + i * lh
        ctx.move_to(x, y)
        ctx.text_path(line)
        if st["title_stroke"]:
            ctx.set_source_rgba(*rgb(st["title_stroke"]))
            ctx.set_line_width(14)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
        ctx.set_source_rgba(*rgb(st["title_color"]))
        ctx.fill()


def subtitle(ctx, st, text, top):
    set_font(ctx, st["sub_font"], st["sub_size"])
    lines = wrap(ctx, text, 860)
    lh = st["sub_size"] * 1.3
    for i, line in enumerate(lines):
        tw = ctx.text_extents(line)[4]
        x, y = (W - tw) / 2, top + st["sub_size"] + i * lh
        if st["sub_box"]:
            ctx.set_source_rgba(*rgb(st["sub_box"]))
            rounded(ctx, x - 20, y - st["sub_size"] * 0.95, tw + 40, st["sub_size"] * 1.28, 14)
            ctx.fill()
        ctx.set_source_rgba(*rgb(st["sub_text"]))
        ctx.move_to(x, y)
        ctx.show_text(line)

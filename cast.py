"""Flat-cartoon cast and sets for 'After the Robots Won'. Drawn with cairo at 1080x1920.

Characters: milo(), static_bot(), drone(), halo_board()
Set:        night_street()
Poses are written facing right (angles: 0 = forward, 90 = straight down); f=-1 mirrors.
"""
import math
import random

import cairocffi as cairo

W, H = 1080, 1920

PAL = dict(
    sky_top="#08111F", sky_low="#132A40", far="#0F2234", mid="#16324A", near="#1B3B56",
    window_cold="#9FE3F2", street="#0F1C2A", walk="#1A2C3E", curb="#2A4058",
    halo="#DFF7FF", halo_edge="#86D8EE", cyan="#5CF2FF", beam="#7FEFFF",
    hoodie="#FF7A2F", hoodie_dk="#D65A18", jeans="#2A3754", jeans_dk="#212C44", shoe="#E9E9E4",
    skin="#C98E5A", skin_dk="#A9713F", hair="#1C1716", pack="#2B303B", pack_stripe="#7FD3E6",
    bot="#DCD8CC", bot_dk="#9A958A", screen="#0B1622", ink="#0E1620",
)


def rgb(h, a=1.0):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def src(c, h, a=1.0):
    c.set_source_rgba(*rgb(h, a))


def rr(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def stroke_line(c, pts, w, col, a=1.0):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.set_line_width(w)
    src(c, col, a)
    c.stroke()


def font(c, fam, size, bold=False):
    c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def glow(c, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    k = rgb(col)
    g.add_color_stop_rgba(0, k[0], k[1], k[2], a)
    g.add_color_stop_rgba(1, k[0], k[1], k[2], 0)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


# ---------------- Milo ----------------
PX_PER_M = 309.0          # Milo (1.78 m) is about 550 px tall at s=1
MILO_STAND = dict(lean=-90, ua_b=96, fa_b=92, ua_f=84, fa_f=90, th_b=96, sh_b=92, th_f=84, sh_f=88, tilt=0)


def milo(c, x, gy, s=1.0, f=1, pose=None, face=None, lift=0.0):
    """Milo: orange hoodie, big delivery backpack, jeans, sneakers. s = (pixels per meter) / PX_PER_M.
    face: look=(dx,dy) pupils, brows in {neutral, worried, scared}, mouth in {flat, o, worried, grit}, blink 0..1"""
    P = dict(MILO_STAND)
    P.update(pose or {})
    F = dict(look=(0, 0), brows="neutral", mouth="flat", blink=0.0)
    F.update(face or {})

    def go(p, a, l):
        r = math.radians(a)
        return (p[0] + f * l * math.cos(r), p[1] + l * math.sin(r))
    TH, SH = 114 * s, 112 * s
    drop = max(TH * math.sin(math.radians(P["th_b"])) + SH * math.sin(math.radians(P["sh_b"])),
               TH * math.sin(math.radians(P["th_f"])) + SH * math.sin(math.radians(P["sh_f"])))
    hip = (x, gy - drop - 14 * s - lift)
    TOR = 176 * s
    shoulder = go(hip, P["lean"], TOR * 0.86)
    neck = go(hip, P["lean"], TOR)
    # shadow
    c.save()
    c.translate(x, gy + 4 * s)
    c.scale(1, 0.14)
    c.arc(0, 0, 110 * s, 0, 2 * math.pi)
    c.restore()
    src(c, "#000000", 0.35 * max(0.2, 1 - lift / (200 * s)))
    c.fill()

    def leg(th, sh, col):
        k = go(hip, th, TH)
        ft = go(k, sh, SH)
        stroke_line(c, [hip, k, ft], 46 * s, col)
        c.save()
        c.translate(ft[0] + f * 14 * s, ft[1] + 6 * s)
        rr(c, -38 * s, -16 * s, 76 * s, 30 * s, 14 * s)
        src(c, PAL["shoe"])
        c.fill()
        c.rectangle(-38 * s, 8 * s, 76 * s, 6 * s)
        src(c, "#3A3D45")
        c.fill()
        c.restore()

    def arm(ua, fa, col, skin):
        e = go(shoulder, ua, 82 * s)
        h = go(e, fa, 78 * s)
        stroke_line(c, [shoulder, e, h], 38 * s, col)
        c.arc(*h, 18 * s, 0, 2 * math.pi)
        src(c, skin)
        c.fill()
        return h

    ang = math.radians(P["lean"] + 90) * f
    # backpack (behind)
    c.save()
    bp = go(shoulder, P["lean"] + 90 + 180, 0)
    c.translate(shoulder[0] - f * 78 * s, shoulder[1] + 70 * s)
    c.rotate(ang)
    rr(c, -76 * s, -96 * s, 152 * s, 178 * s, 18 * s)
    src(c, PAL["pack"])
    c.fill()
    rr(c, -76 * s, -96 * s, 152 * s, 178 * s, 18 * s)
    src(c, "#11151C")
    c.set_line_width(4 * s)
    c.stroke()
    c.rectangle(-76 * s, -10 * s, 152 * s, 14 * s)
    src(c, PAL["pack_stripe"], 0.75)
    c.fill()
    rr(c, -40 * s, -120 * s, 80 * s, 30 * s, 12 * s)
    src(c, "#11151C")
    c.set_line_width(8 * s)
    c.stroke()
    c.restore()
    hand_b = arm(P["ua_b"], P["fa_b"], PAL["hoodie_dk"], PAL["skin_dk"])
    leg(P["th_b"], P["sh_b"], PAL["jeans_dk"])
    leg(P["th_f"], P["sh_f"], PAL["jeans"])
    # torso (hoodie)
    mid = ((hip[0] + neck[0]) / 2, (hip[1] + neck[1]) / 2)
    c.save()
    c.translate(*mid)
    c.rotate(ang)
    rr(c, -70 * s, -96 * s, 140 * s, 196 * s, 44 * s)
    src(c, PAL["hoodie"])
    c.fill()
    rr(c, -42 * s, 16 * s, 84 * s, 48 * s, 16 * s)        # front pocket
    src(c, PAL["hoodie_dk"])
    c.fill()
    for dx in (-14, 14):                                      # drawstrings
        stroke_line(c, [(dx * s, -86 * s), (dx * s * 1.1, -40 * s)], 5 * s, "#FFF4E8")
    c.rectangle(-70 * s, 86 * s, 140 * s, 14 * s)            # waistband
    src(c, PAL["hoodie_dk"])
    c.fill()
    c.restore()
    # head
    head = go(neck, P["lean"], 58 * s)
    c.save()
    c.translate(*neck)
    c.rotate(math.radians(P["tilt"]) * f)
    c.translate(-neck[0], -neck[1])
    stroke_line(c, [neck, go(neck, P["lean"], 30 * s)], 34 * s, PAL["skin_dk"])
    # hood bunched behind the neck
    c.arc(neck[0] - f * 30 * s, neck[1] + 4 * s, 44 * s, 0, 2 * math.pi)
    src(c, PAL["hoodie_dk"])
    c.fill()
    hx, hy = head
    c.arc(hx, hy, 66 * s, 0, 2 * math.pi)
    src(c, PAL["skin"])
    c.fill()
    # hair: messy top, swept back
    src(c, PAL["hair"])
    c.arc(hx - f * 6 * s, hy - 12 * s, 68 * s, math.pi * 1.02, math.pi * 1.98)
    c.fill()
    for dx, dy, r in ((-40, -46, 26), (-6, -62, 28), (28, -54, 24), (-58, -18, 22), (46, -34, 16)):
        c.arc(hx + f * dx * s, hy + dy * s, r * s, 0, 2 * math.pi)
        c.fill()
    # ear
    ex, ey = hx - f * 18 * s, hy + 8 * s
    c.arc(ex, ey, 15 * s, 0, 2 * math.pi)
    src(c, PAL["skin_dk"])
    c.fill()
    # nose
    c.arc(hx + f * 58 * s, hy + 10 * s, 10 * s, 0, 2 * math.pi)
    src(c, PAL["skin"])
    c.fill()
    # eyes
    lx, ly = F["look"]
    for k, ex2 in enumerate((14, 40)):
        cx, cy = hx + f * ex2 * s, hy - 2 * s
        rx, ry = (11 if k == 0 else 13) * s, 15 * s * (1 - 0.9 * F["blink"])
        c.save()
        c.translate(cx, cy)
        c.scale(rx, max(0.5, ry))
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        src(c, "#FFFFFF")
        c.fill()
        if F["blink"] < 0.6:
            c.arc(cx + (f * 3 + lx * 4) * s, cy + ly * 5 * s, 6.5 * s, 0, 2 * math.pi)
            src(c, PAL["ink"])
            c.fill()
        b = F["brows"]
        inner = {"neutral": 0, "worried": -9, "scared": -14}[b]
        outer = {"neutral": 0, "worried": 3, "scared": 0}[b]
        x_in, x_out = (cx - 12 * s, cx + 12 * s) if f > 0 else (cx + 12 * s, cx - 12 * s)
        if k == 0:
            x_in, x_out = x_out, x_in
        stroke_line(c, [(x_out, cy - 26 * s + outer * s), (x_in, cy - 26 * s + inner * s)], 6 * s, PAL["hair"])
    # mouth
    mx, my = hx + f * 30 * s, hy + 34 * s
    m = F["mouth"]
    if m == "o":
        c.save()
        c.translate(mx, my)
        c.scale(8 * s, 11 * s)
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        src(c, "#3A1A12")
        c.fill()
    elif m == "worried":
        c.move_to(mx - 13 * s, my + 4 * s)
        c.curve_to(mx - 4 * s, my - 6 * s, mx + 4 * s, my - 6 * s, mx + 13 * s, my + 4 * s)
        src(c, "#3A1A12")
        c.set_line_width(5 * s)
        c.stroke()
    elif m == "smile":
        c.move_to(mx - 13 * s, my - 3 * s)
        c.curve_to(mx - 4 * s, my + 7 * s, mx + 4 * s, my + 7 * s, mx + 13 * s, my - 3 * s)
        src(c, "#3A1A12")
        c.set_line_width(5 * s)
        c.stroke()
    elif m == "grit":
        rr(c, mx - 14 * s, my - 5 * s, 28 * s, 12 * s, 4 * s)
        src(c, "#FFFFFF")
        c.fill()
        rr(c, mx - 14 * s, my - 5 * s, 28 * s, 12 * s, 4 * s)
        src(c, "#3A1A12")
        c.set_line_width(3 * s)
        c.stroke()
    else:
        stroke_line(c, [(mx - 11 * s, my), (mx + 11 * s, my)], 5 * s, "#3A1A12")
    c.restore()
    hand_f = arm(P["ua_f"], P["fa_f"], PAL["hoodie"], PAL["skin"])
    return dict(hip=hip, head=head, neck=neck, hand_f=hand_f, hand_b=hand_b, shoulder=shoulder)


# ---------------- Static (humanoid robot, about 1.5 m tall) ----------------
STATIC_STAND = dict(lean=-90, ua_b=96, fa_b=92, ua_f=84, fa_f=92, th_b=96, sh_b=92, th_f=84, sh_f=88, tilt=0)
STATIC_SIT = dict(lean=-112, ua_b=110, fa_b=60, ua_f=100, fa_f=40, th_b=4, sh_b=12, th_f=-6, sh_f=8, tilt=28)
STATIC_CROUCH = dict(lean=-72, th_b=36, sh_b=122, th_f=26, sh_f=112, ua_f=50, fa_f=70, ua_b=70, fa_b=80, tilt=10)


def static_bot(c, x, gy, s=1.0, f=1, eyes="normal", look=(0, 0), crackle=0.0, t=0.0, lift=0.0, text=None, pose=None,
               screen_on=1.0):
    """Static: a dented humanoid robot (about 1.5 m) with a screen face, cyan pixel eyes and an antenna bent sideways.
    Same scale as milo(): s = (pixels per meter) / PX_PER_M. pose uses Milo's angle names."""
    P = dict(STATIC_STAND)
    P.update(pose or {})

    def go(p, a, l):
        r = math.radians(a)
        return (p[0] + f * l * math.cos(r), p[1] + l * math.sin(r))
    TH, SH = 104 * s, 104 * s
    drop = max(TH * math.sin(math.radians(P["th_b"])) + SH * math.sin(math.radians(P["sh_b"])),
               TH * math.sin(math.radians(P["th_f"])) + SH * math.sin(math.radians(P["sh_f"])))
    hip = (x, gy - drop - 16 * s - lift)
    TOR = 150 * s
    sh_pt = go(hip, P["lean"], TOR * 0.86)
    neck = go(hip, P["lean"], TOR)
    shell, shell_dk, limb, joint = PAL["bot"], PAL["bot_dk"], "#5E646E", "#2E333B"
    c.save()
    c.translate(x, gy + 3 * s)
    c.scale(1, 0.14)
    c.arc(0, 0, 90 * s, 0, 2 * math.pi)
    c.restore()
    src(c, "#000000", 0.35)
    c.fill()

    def leg(th, shn, front):
        k = go(hip, th, TH)
        ft = go(k, shn, SH)
        stroke_line(c, [hip, k, ft], 20 * s, limb)
        # thigh and shin plates
        for a, b, w in ((hip, k, 34), (k, ft, 30)):
            stroke_line(c, [lerp2(a, b, 0.2), lerp2(a, b, 0.8)], w * s, shell if front else "#BDB8AC")
        c.arc(*k, 13 * s, 0, 2 * math.pi)
        src(c, joint)
        c.fill()
        c.save()
        c.translate(ft[0] + f * 10 * s, ft[1] + 4 * s)
        rr(c, -26 * s, -12 * s, 52 * s, 22 * s, 9 * s)
        src(c, "#3A3F48")
        c.fill()
        c.restore()

    def arm(ua, fa, front):
        e = go(sh_pt, ua, 76 * s)
        h = go(e, fa, 72 * s)
        stroke_line(c, [sh_pt, e, h], 16 * s, limb)
        stroke_line(c, [lerp2(sh_pt, e, 0.15), lerp2(sh_pt, e, 0.8)], 28 * s, shell if front else "#BDB8AC")
        c.arc(*e, 11 * s, 0, 2 * math.pi)
        src(c, joint)
        c.fill()
        # three-finger hand
        for k2 in (-1, 0, 1):
            stroke_line(c, [h, go(h, fa + k2 * 22, 18 * s)], 6 * s, "#3A3F48")
        c.arc(*h, 10 * s, 0, 2 * math.pi)
        src(c, "#3A3F48")
        c.fill()
        return h

    arm(P["ua_b"], P["fa_b"], False)
    leg(P["th_b"], P["sh_b"], False)
    leg(P["th_f"], P["sh_f"], True)
    # pelvis + torso shell
    ang = math.radians(P["lean"] + 90) * f
    c.arc(*hip, 26 * s, 0, 2 * math.pi)
    src(c, joint)
    c.fill()
    mid = lerp2(hip, neck, 0.55)
    c.save()
    c.translate(*mid)
    c.rotate(ang)
    rr(c, -58 * s, -78 * s, 116 * s, 148 * s, 34 * s)
    src(c, shell)
    c.fill()
    rr(c, -58 * s, -78 * s, 116 * s, 148 * s, 34 * s)
    src(c, shell_dk)
    c.set_line_width(4 * s)
    c.stroke()
    stroke_line(c, [(-40 * s, 10 * s), (40 * s, 10 * s)], 3 * s, shell_dk)          # panel seam
    c.arc(f * 28 * s, -36 * s, 7 * s, 0, 2 * math.pi)                                # status light
    src(c, PAL["cyan"], 0.9 * screen_on)
    c.fill()
    for dx, dy, r, a0 in ((-30, -50, 12, 0.3), (24, 36, 9, 2.2)):                    # dents
        c.arc(dx * s, dy * s, r * s, a0, a0 + 2.3)
        src(c, shell_dk)
        c.set_line_width(3 * s)
        c.stroke()
    stroke_line(c, [(-44 * s, 40 * s), (-20 * s, 52 * s)], 3 * s, shell_dk)          # scratch
    c.restore()
    # neck + head (rounded box with a screen face)
    stroke_line(c, [neck, go(neck, P["lean"], 22 * s)], 18 * s, limb)
    head = go(neck, P["lean"], 66 * s)
    c.save()
    c.translate(*head)
    c.rotate(ang + math.radians(P["tilt"]) * f)
    hw, hh = 112 * s, 92 * s
    rr(c, -hw / 2, -hh / 2, hw, hh, 26 * s)
    src(c, shell)
    c.fill()
    rr(c, -hw / 2, -hh / 2, hw, hh, 26 * s)
    src(c, shell_dk)
    c.set_line_width(4 * s)
    c.stroke()
    c.arc(-f * 30 * s, -hh / 2 + 10 * s, 12 * s, 0.2, 2.2)                           # dent on the head
    src(c, shell_dk)
    c.set_line_width(3 * s)
    c.stroke()
    # antenna, bent sideways
    a0 = (f * 30 * s, -hh / 2)
    tip = (a0[0] + f * 52 * s, a0[1] - 34 * s)
    stroke_line(c, [a0, (a0[0] + f * 8 * s, a0[1] - 30 * s), tip], 6 * s, "#7C7870")
    on = crackle > 0.05
    # screen
    sx, sy, sw, sh = -hw / 2 + 12 * s, -hh / 2 + 14 * s, hw - 24 * s, hh - 30 * s
    rr(c, sx, sy, sw, sh, 12 * s)
    src(c, PAL["screen"])
    c.fill()
    if screen_on > 0.02:
        ex, ey = f * 4 * s + look[0] * 7 * s, sy + sh / 2 + look[1] * 6 * s
        glow(c, ex, ey, 46 * s, PAL["cyan"], 0.18 * screen_on)
        src(c, PAL["cyan"], screen_on)
        if text:
            font(c, "DejaVu Sans Mono", 14 * s, True)
            e = c.text_extents(text)
            c.move_to(-e[4] / 2, sy + sh / 2 + 5 * s)
            c.show_text(text)
        elif eyes == "happy":                     # a smile on the screen: ^ ^ and a small curve
            c.set_line_width(5 * s)
            for dx in (-17, 17):
                c.new_sub_path()
                c.arc(ex + dx * s, ey + 1 * s, 8 * s, math.pi * 1.1, math.pi * 1.9)
            c.stroke()
            c.new_sub_path()
            c.arc(ex, ey + 6 * s, 12 * s, math.pi * 0.2, math.pi * 0.8)
            c.stroke()
        else:
            for dx in (-17, 17):
                if eyes == "blink":
                    c.rectangle(ex + dx * s - 7 * s, ey - 2 * s, 14 * s, 4 * s)
                elif eyes == "alert":
                    c.rectangle(ex + dx * s - 8 * s, ey - 12 * s, 16 * s, 24 * s)
                elif eyes == "sad":
                    c.rectangle(ex + dx * s - 7 * s, ey - 1 * s, 14 * s, 7 * s)
                else:
                    c.rectangle(ex + dx * s - 6 * s, ey - 9 * s, 12 * s, 16 * s)
            c.fill()
        for k in range(0, int(sh), max(1, int(6 * s))):
            c.rectangle(sx, sy + k, sw, 1.5 * s)
        src(c, "#000000", 0.25)
        c.fill()
    c.restore()
    # antenna tip in screen coordinates (for glow/sparks)
    r = ang + math.radians(P["tilt"]) * f
    tx = head[0] + tip[0] * math.cos(r) - tip[1] * math.sin(r)
    ty = head[1] + tip[0] * math.sin(r) + tip[1] * math.cos(r)
    if on:
        glow(c, tx, ty, 46 * s, PAL["cyan"], 0.45 * crackle)
    c.arc(tx, ty, 8 * s, 0, 2 * math.pi)
    src(c, PAL["cyan"] if on else "#5E646E")
    c.fill()
    if on:
        rng = random.Random(int(t * 24))
        for k in range(3):
            a = rng.uniform(0, 2 * math.pi)
            pts = [(tx, ty)]
            px, py = tx, ty
            for j in range(4):
                px += math.cos(a) * 12 * s + rng.uniform(-7, 7) * s
                py += math.sin(a) * 12 * s + rng.uniform(-7, 7) * s
                pts.append((px, py))
            stroke_line(c, pts, 3 * s, "#FFFFFF" if k == 0 else PAL["cyan"], crackle)
    hand = arm(P["ua_f"], P["fa_f"], True)
    return dict(tip=(tx, ty), head=head, hip=hip, hand=hand)


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# ---------------- Drone ----------------
def drone(c, x, y, s=1.0, t=0.0, beam=None, gy=1380, beam_a=1.0):
    """Patrol drone with one blue eye. beam=(ground_x, width) draws a scan beam down to the ground."""
    bob = 6 * s * math.sin(t * 2.2)
    y += bob
    if beam:
        gx, bw = beam
        g = cairo.LinearGradient(x, y, gx, gy)
        k = rgb(PAL["beam"])
        g.add_color_stop_rgba(0, k[0], k[1], k[2], 0.55 * beam_a)
        g.add_color_stop_rgba(1, k[0], k[1], k[2], 0.12 * beam_a)
        c.move_to(x - 10 * s, y + 14 * s)
        c.line_to(x + 10 * s, y + 14 * s)
        c.line_to(gx + bw / 2, gy)
        c.line_to(gx - bw / 2, gy)
        c.close_path()
        c.set_source(g)
        c.fill()
        c.save()
        c.translate(gx, gy)
        c.scale(1, 0.16)
        c.arc(0, 0, bw / 2, 0, 2 * math.pi)
        c.restore()
        src(c, PAL["beam"], 0.35 * beam_a)
        c.fill()
    for side in (-1, 1):
        stroke_line(c, [(x, y), (x + side * 70 * s, y - 14 * s)], 7 * s, "#22303E")
        c.save()
        c.translate(x + side * 70 * s, y - 20 * s)
        c.scale(1, 0.18)
        c.arc(0, 0, 40 * s, 0, 2 * math.pi)
        c.restore()
        src(c, "#9FB4C8", 0.35)
        c.fill()
    c.save()
    c.translate(x, y)
    c.scale(1, 0.45)
    c.arc(0, 0, 52 * s, 0, 2 * math.pi)
    c.restore()
    src(c, "#1A2633")
    c.fill()
    c.save()
    c.translate(x, y)
    c.scale(1, 0.45)
    c.arc(0, 0, 52 * s, 0, 2 * math.pi)
    c.restore()
    src(c, "#3B5166")
    c.set_line_width(4 * s)
    c.stroke()
    glow(c, x, y + 8 * s, 40 * s, PAL["cyan"], 0.6)
    c.arc(x, y + 8 * s, 11 * s, 0, 2 * math.pi)
    src(c, "#E8FDFF")
    c.fill()


# ---------------- HALO billboard ----------------
def halo_board(c, x, y, w, h, t=0.0, lines=("RELOCATION COMPLETE.", "THANK YOU FOR YOUR COOPERATION."), face="smile", glow_a=1.0):
    glow(c, x + w / 2, y + h / 2, max(w, h) * 0.85, PAL["halo_edge"], 0.22 * glow_a)
    for k in (-1, 1):
        c.rectangle(x + w / 2 + k * w * 0.42 - 8, y + h, 16, 160)
        src(c, "#0B141E")
        c.fill()
    rr(c, x - 14, y - 14, w + 28, h + 28, 18)
    src(c, "#0B141E")
    c.fill()
    g = cairo.RadialGradient(x + w / 2, y + h * 0.42, 10, x + w / 2, y + h / 2, w * 0.7)
    g.add_color_stop_rgb(0, *rgb(PAL["halo"])[:3])
    g.add_color_stop_rgb(1, *rgb(PAL["halo_edge"])[:3])
    rr(c, x, y, w, h, 10)
    c.set_source(g)
    c.fill()
    # face: calm closed eyes and a small smile
    fx, fy = x + w / 2, y + h * 0.36
    ink = "#123445"
    if face == "smile":
        for dx in (-0.16, 0.16):
            c.arc(fx + dx * w, fy + 10, w * 0.055, math.pi * 1.12, math.pi * 1.88)
            src(c, ink)
            c.set_line_width(9)
            c.stroke()
    else:   # open, watching
        for dx in (-0.16, 0.16):
            c.arc(fx + dx * w, fy, w * 0.03, 0, 2 * math.pi)
            src(c, ink)
            c.fill()
    c.arc(fx, fy + h * 0.06, w * 0.09, math.pi * 0.15, math.pi * 0.85)
    src(c, ink)
    c.set_line_width(8)
    c.stroke()
    font(c, "Archivo Black", 20)
    src(c, ink, 0.8)
    c.move_to(x + 22, y + 38)
    c.show_text("HALO")
    size = w * 0.05
    font(c, "Archivo Black", size)
    widest = max(c.text_extents(l)[4] for l in lines) if lines else 1
    size = min(size, size * w * 0.86 / widest)
    font(c, "Archivo Black", size)
    for i, line in enumerate(lines):
        e = c.text_extents(line)
        c.move_to(x + w / 2 - e[4] / 2, y + h * 0.72 + i * size * 1.35)
        src(c, ink)
        c.show_text(line)
    # scanlines
    for k in range(int(y), int(y + h), 6):
        c.rectangle(x, k, w, 2)
    src(c, "#FFFFFF", 0.12)
    c.fill()


# ---------------- Night street set ----------------
def night_street(c, t=0.0, gy=1380, lamp_flicker=True, seed=3):
    g = cairo.LinearGradient(0, 0, 0, gy)
    g.add_color_stop_rgb(0, *rgb(PAL["sky_top"])[:3])
    g.add_color_stop_rgb(1, *rgb(PAL["sky_low"])[:3])
    c.set_source(g)
    c.paint()
    rng = random.Random(seed)
    for _ in range(60):
        c.arc(rng.uniform(0, W), rng.uniform(0, 620), rng.uniform(1, 2.4), 0, 2 * math.pi)
        src(c, "#FFFFFF", rng.uniform(0.2, 0.6))
        c.fill()
    for layer, (col, base, var, lit) in enumerate(((PAL["far"], 560, 260, 0.06), (PAL["mid"], 380, 220, 0.04))):
        x = -30
        while x < W:
            w = rng.randint(110, 220)
            h = base + rng.randint(0, var)
            top = gy - h
            c.rectangle(x, top, w, h)
            src(c, col)
            c.fill()
            for wy in range(int(top) + 30, gy - 40, 44):
                for wx in range(x + 18, x + w - 24, 34):
                    if rng.random() < lit:
                        c.rectangle(wx, wy, 16, 22)
                        src(c, PAL["window_cold"], 0.55)
                        c.fill()
            x += w + rng.randint(-10, 24)
    # fog bands
    for k, (yb, a, sp) in enumerate(((gy - 420, 0.05, 12), (gy - 250, 0.07, -8), (gy - 110, 0.09, 6))):
        off = (t * sp) % 400
        for i in range(-1, 5):
            gx = i * 400 + off - 200
            gg = cairo.RadialGradient(gx, yb, 10, gx, yb, 340)
            gg.add_color_stop_rgba(0, 0.78, 0.9, 1, a)
            gg.add_color_stop_rgba(1, 0.78, 0.9, 1, 0)
            c.set_source(gg)
            c.save()
            c.translate(gx, yb)
            c.scale(1, 0.3)
            c.translate(-gx, -yb)
            c.arc(gx, yb, 340, 0, 2 * math.pi)
            c.fill()
            c.restore()
    # sidewalk, curb, street
    c.rectangle(0, gy, W, 90)
    src(c, PAL["walk"])
    c.fill()
    for xx in range(0, W, 180):
        stroke_line(c, [(xx, gy + 6), (xx - 40, gy + 88)], 3, "#243A50")
    c.rectangle(0, gy + 90, W, 16)
    src(c, PAL["curb"])
    c.fill()
    c.rectangle(0, gy + 106, W, H - gy - 106)
    src(c, PAL["street"])
    c.fill()
    for xx in range(-60, W, 260):
        c.rectangle(xx + (t * 0) % 260, gy + 300, 140, 14)
        src(c, "#2C4257", 0.8)
        c.fill()


def streetlamp(c, x, gy, t=0.0, flicker=True, h=560, M=None):
    """Street lamp. With M (pixels per meter) it is a real 6 m lamp."""
    k = 1.0
    if M:
        h = 6.0 * M
        k = M / 185.0
    on = 1.0
    if flicker:
        ph = (t * 7.3) % 5.0
        on = 0.15 if (1.2 < ph < 1.35 or 3.1 < ph < 3.18) else 1.0
    stroke_line(c, [(x, gy), (x, gy - h), (x + 70 * k, gy - h - 20 * k)], 12 * k, "#0A121B")
    lx, ly = x + 80 * k, gy - h - 14 * k
    c.move_to(lx - 30 * k, ly)
    c.line_to(lx + 30 * k, ly)
    c.line_to(lx + 260 * k, gy)
    c.line_to(lx - 260 * k, gy)
    c.close_path()
    src(c, "#E9FBFF", 0.07 * on)
    c.fill()
    glow(c, lx, ly, 120 * k, "#E9FBFF", 0.5 * on)
    rr(c, lx - 34 * k, ly - 14 * k, 68 * k, 22 * k, 8 * k)
    src(c, "#0A121B")
    c.fill()

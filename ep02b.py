"""Day 2 · B: 'The van' (the right path). They ran back to the van; next morning they raid the market on Fifth
Street, Static's crackle warns of every drone, and the store's speaker spots them. Ends on the Day 3 choice.
The clue for that choice is planted in the stockroom and never pointed out: tiny blue lights blinking in the
dark under the loading dock door (the dock is a drone charging bay; the roof stairs are the way out)."""
import math
import sys

sys.path.insert(0, "/home/claude/robots")

import cairocffi as cairo

from cast import (H, PAL, PX_PER_M, STATIC_CROUCH, STATIC_SIT, STATIC_STAND, W, drone, milo, night_street, rr, src, static_bot,
                  streetlamp)
import series as S
from series import Episode, cue, lerp, seg
from sets import cold_title, text_c, van, vote_card
from locations import (STOCK, STORE, VANP, _cool, grocery_aisle, shelf_bot, stockroom, storefront, van_inside)
from ep01 import CROUCH, STAND, blend, steps, walk

GY = 1380                       # street scenes: sidewalk line
M_ST = 185.0                    # street scenes: pixels per meter (as Day 1)
S_ST = M_ST / PX_PER_M
LEGS_OUT = dict(lean=-100, th_b=4, sh_b=8, th_f=-2, sh_f=4, ua_f=100, fa_f=-15, ua_b=96, fa_b=-5, tilt=8)
STATIC_SITUP = dict(STATIC_CROUCH, lean=-84, th_b=14, sh_b=172, th_f=8, sh_f=168, ua_f=70, fa_f=40, tilt=4)
STATIC_SCARED = dict(STATIC_CROUCH, ua_f=40, fa_f=-25, tilt=6)
HOLD_OUT = dict(STATIC_STAND, ua_f=22, fa_f=-4)
REACH_SHELF = dict(STATIC_STAND, ua_f=-20, fa_f=-30)


def sc_of(P, d):
    return P.M(d) / PX_PER_M


def cereal_box(c, hx, hy, M):
    """A plain, made-up cereal box (0.2 x 0.3 m) held at a hand."""
    w, h = 0.2 * M, 0.3 * M
    x, y = hx - w / 2, hy - h * 0.8
    c.rectangle(x, y, w, h)
    src(c, _cool("#D9A441", 0.25))
    c.fill()
    c.rectangle(x, y + h * 0.18, w, h * 0.22)
    src(c, "#F4F7F9", 0.85)
    c.fill()
    c.arc(x + w / 2, y + h * 0.62, w * 0.28, 0, math.pi)
    src(c, "#F4F7F9", 0.9)
    c.fill()
    for k, (ox, oy) in enumerate(((-0.12, -0.03), (0.0, -0.06), (0.12, -0.03), (-0.05, 0.0), (0.07, 0.0))):
        c.arc(x + w / 2 + ox * w * 1.6, y + h * 0.6 + oy * h, w * 0.07, 0, 2 * math.pi)
        src(c, "#B8433F" if k % 2 else "#C9A23A", 0.9)
        c.fill()
    c.rectangle(x, y, w, h)
    src(c, "#3A2E1C", 0.6)
    c.set_line_width(max(1.5, 0.008 * M))
    c.stroke()


# ---------- 1: the van door slides shut; a scan beam passes over and moves on ----------
VAN_X = -150


def s1(c, lt, T):
    night_street(c, lt + 3, GY, seed=3)
    streetlamp(c, 120, GY, lt, M=M_ST)
    van(c, VAN_X, GY, M_ST, door=1 - seg(lt, 0.15, 0.8))
    # a drone crosses high above, its beam sliding over the van's roof, then on down the street
    u = seg(lt, 0.9, 6.2)
    dx = lerp(-200, 1300, u)
    drone(c, dx, 520, s=0.7, t=lt, beam=(dx + 60, 230), gy=GY + 40, beam_a=0.8)


def s1_cam(lt, T):
    return lerp(1.06, 1.12, seg(lt, 0, T)), 540, 1120


def s1_fx(T):
    return [(0.15, "door"), (0.8, "clunk"), (0.9, "hum:5.6")]


# ---------- 2: inside the van, first light; Milo is starving ----------
def s2(c, lt, T):
    P = VANP
    van_inside(c, lt, dawn=seg(lt, 0.3, cue("By morning") + 0.6) * 0.9 + 0.1)
    d = 0.76
    x, y = P.pt(d, 1.35, 0)
    q = lt > cue("actual food") + 0.2
    static_bot(c, x, y, s=sc_of(P, d), f=-1, look=(-0.6, 0.1), t=lt, text="?" if q else None,
               eyes="blink" if 2.0 < lt % 4.1 < 2.15 else "normal", pose=STATIC_SITUP)
    d = 0.62
    x, y = P.pt(d, 0.3, 0)
    hungry = lt > cue("starving") - 0.3
    milo(c, x, y, s=sc_of(P, d), f=1, pose=LEGS_OUT if hungry else dict(LEGS_OUT, ua_f=96, fa_f=40),
         face=dict(look=(1, 0.3) if lt < cue("Food") else (1, -0.1), brows="worried" if hungry else "neutral",
                   mouth="worried" if hungry else "flat", blink=1.0 if lt < 1.2 else 0.0))


def s2_cam(lt, T):
    return lerp(1.0, 1.12, seg(lt, 0, T)), 520, 1180


def s2_fx(T):
    return [(cue("actual food") + 0.3, "chirp_curious")]


# ---------- 3: the market on Fifth Street opens by itself ----------
def s3(c, lt, T):
    to = cue("was still open")
    lights = 0.0
    if lt > to + 0.35:
        k = lt - to - 0.35
        lights = 1.0 if k > 0.9 else (0.8 if int(k * 14) % 3 else 0.1)
    storefront(c, lt, doors=seg(lt, to, to + 0.9), lights=lights)
    u = seg(lt, 0.2, 2.6)
    moving = 0 < u < 1
    mx = lerp(-160, 250, u)
    sx = lerp(-330, 90, u)
    static_bot(c, sx, GY, s=S_ST, f=1, look=(0.6, -0.3), t=lt, lift=4 * abs(math.sin(lt * 7.5)) if moving else 0,
               pose=blend(STATIC_STAND, walk(lt * 7.5 + 1.2, 0.8), 1.0) if moving else STATIC_STAND)
    look_in = lt > cue("nobody inside") - 0.2
    milo(c, mx, GY, s=S_ST, f=1, pose=walk(lt * 7.5) if moving else dict(STAND, tilt=-4 if look_in else 0),
         face=dict(look=(1, -0.1), brows="worried" if look_in else "neutral", mouth="flat"),
         lift=3 * abs(math.cos(lt * 7.5)) if moving else 0)


def s3_cam(lt, T):
    return lerp(1.04, 1.14, seg(lt, 0, T)), 520, 1060


def s3_fx(T):
    to = cue("was still open")
    return steps(0.3, 2.6, 0.42) + [(to, "whoosh"), (to + 0.15, "store_chime")]


# ---------- 4: aisle six, looking toward the front windows; the crackle comes first, then the drone ----------
PASS_D = 2.2          # seconds a drone takes to cross the windows


def _passes():
    return [cue("slid past") - 0.7, cue("happened again") + 0.5, cue("And again") + 0.4, cue("When Static") + 0.7]


def _cracks():
    return [cue("began to crackle"), cue("happened again") - 1.2, cue("And again") - 1.0, cue("When Static")]


def s4(c, lt, T):
    P = STORE
    passes = _passes()

    def outside(c, x0, y0, x1, y1):
        for i, tp in enumerate(passes):
            u = (lt - tp) / PASS_D
            if 0 <= u <= 1:
                dx = lerp(x0 - 80, x1 + 80, u) if i % 2 == 0 else lerp(x1 + 80, x0 - 80, u)
                drone(c, dx, y0 + (y1 - y0) * 0.4, s=0.85, t=lt + i, beam=(dx + 30, 150), gy=y1, beam_a=0.75)
    grocery_aisle(c, lt, far="front", outside=outside)
    crack = 0.0
    for tc in _cracks():
        if tc <= lt < tc + 1.9:
            crack = max(crack, 0.85 * (1 - 0.4 * seg(lt, tc + 1.2, tc + 1.9)) * (0.75 + 0.25 * abs(math.sin(lt * 17))))
    d = 0.2
    sx, sy = P.pt(d, 1.75, 0)
    static_bot(c, sx, sy, s=sc_of(P, d), f=-1, eyes="alert" if crack > 0 else "normal",
               look=(0.1, -0.7) if crack > 0 else (-0.5, 0), crackle=crack, t=lt, pose=STATIC_STAND)
    duck = 0.0
    for i, tp in enumerate(passes):
        t0 = tp - 0.35 if i < 3 else _cracks()[3] + 0.25          # last time he hides on the crackle alone
        duck = max(duck, seg(lt, t0, t0 + 0.3) * (1 - seg(lt, tp + PASS_D, tp + PASS_D + 0.5)))
    if lt > cue("he hid"):
        duck = max(duck, 1.0)
    d = 0.14
    mx, my = P.pt(d, 0.8, 0)
    milo(c, mx, my, s=sc_of(P, d), f=1, pose=blend(dict(STAND, tilt=-4), CROUCH, duck),
         face=dict(look=(1, -0.7) if duck > 0.3 else (1, -0.2), brows="scared" if duck > 0.3 else "worried",
                   mouth="grit" if duck > 0.5 else "flat"))


def s4_cam(lt, T):
    return lerp(1.18, 1.28, seg(lt, 0, T)), 540, 1110


def s4_fx(T):
    out = []
    for tc in _cracks():
        out.append((tc, "crackle:1.2"))
    for tp in _passes():
        out.append((tp - 0.2, f"hum:{PASS_D + 0.4:.1f}@0.7"))
    return out


# ---------- 5, 6, 7: the shelf robot down aisle six (looking toward the back of the store) ----------
BOT_D, BOT_A = 0.5, 2.5


def restock_arm(lt):
    return 0.6 + 0.3 * math.sin(lt * 2.6)


def bot(c, lt, turn=0.5, arm=None):
    P = STORE
    bx, by = P.pt(BOT_D, BOT_A, 0)
    shelf_bot(c, bx, by, P.M(BOT_D), t=lt, f=1, arm=restock_arm(lt) if arm is None else arm, turn=turn)


def s5(c, lt, T):
    P = STORE
    grocery_aisle(c, lt)
    bot(c, lt, turn=0.5)
    d = 0.1
    sx, sy = P.pt(d, 1.55, 0)
    static_bot(c, sx, sy, s=sc_of(P, d), f=1, look=(0.6, -0.2), t=lt, pose=STATIC_STAND)
    d = 0.06
    mx, my = P.pt(d, 0.6, 0)
    milo(c, mx, my, s=sc_of(P, d), f=1, pose=dict(STAND, tilt=-3),
         face=dict(look=(1, -0.1), brows="worried", mouth="flat"))


def s5_cam(lt, T):
    u = seg(lt, 0, T)
    return lerp(1.05, 1.55, u), lerp(560, 660, u), lerp(1150, 1000, u)


def s5_fx(T):
    out, t = [], 0.6
    while t < T - 0.5:
        out.append((t, "servo"))
        t += 2 * math.pi / 2.6
    return out


# Static fetches a box of cereal (no lines), then Milo thanks him
GRAB, BACK0, BACK1 = 0.7, 0.85, 1.9
ST_D, ST_HOME, ST_SHELF = 0.14, 1.45, 2.2


def _static_fetch(c, lt, P, after_grab_only=False):
    s = sc_of(P, ST_D)
    if after_grab_only:
        lt = 99.0
    if lt < GRAB:
        sx, sy = P.pt(ST_D, ST_SHELF, 0)
        k = seg(lt, 0.05, GRAB - 0.05)
        static_bot(c, sx, sy, s=s, f=1, look=(1, -0.5), t=lt, pose=blend(STATIC_STAND, REACH_SHELF, k))
        return
    u = seg(lt, BACK0, BACK1)
    moving = 0 < u < 1
    sx, sy = P.pt(ST_D, lerp(ST_SHELF, ST_HOME, u), 0)
    k = seg(lt, BACK1, BACK1 + 0.35)
    pose = blend(blend(REACH_SHELF, dict(STATIC_STAND, ua_f=50, fa_f=10), seg(lt, GRAB, BACK0 + 0.2)), HOLD_OUT, k)
    if moving:
        pose = dict(blend(STATIC_STAND, walk(lt * 8, 0.8), 1.0), ua_f=50, fa_f=10)
    info = static_bot(c, sx, sy, s=s, f=-1 if lt > GRAB + 0.1 else 1, look=(-0.4, -0.1), t=lt,
                      eyes="happy" if k > 0.5 else "normal", pose=pose, lift=3 * abs(math.sin(lt * 8)) if moving else 0)
    cereal_box(c, *info["hand"], P.M(ST_D))


def _milo_aisle(c, lt, P, mouth="flat", look=(1, 0)):
    d = 0.08
    mx, my = P.pt(d, 0.72, 0)
    milo(c, mx, my, s=sc_of(P, d), f=1, pose=STAND, face=dict(look=look, brows="neutral", mouth=mouth))


def s6(c, lt, T):
    P = STORE
    grocery_aisle(c, lt)
    bot(c, lt + 7, turn=0.5)
    _static_fetch(c, lt, P)
    _milo_aisle(c, lt, P)


def s6b(c, lt, T):
    P = STORE
    grocery_aisle(c, lt + 2)
    bot(c, lt + 9, turn=0.5)
    _static_fetch(c, lt, P, after_grab_only=True)
    _milo_aisle(c, lt, P, mouth="smile" if lt > 0.3 else "flat")


def s6_cam(lt, T):
    return 1.12, 560, 1180


def s6_fx(T):
    return [(0.2, "servo@0.6"), (GRAB, "beep")] + steps(BACK0 + 0.1, BACK1, 0.33) + [(BACK1 + 0.3, "chirp_hello")]


# ---------- 7: the speaker chimes; the robot stops and turns its face to them ----------
def s7a(c, lt, T):
    P = STORE
    grocery_aisle(c, lt + 4)
    bot(c, 0.0 + 11, turn=lerp(0.5, 0.62, seg(lt, 0.6, T)), arm=restock_arm(11))
    _static_fetch(c, 9, P, after_grab_only=True)
    _milo_aisle(c, lt, P, look=(1, -0.3))


def s7b(c, lt, T):
    P = STORE
    grocery_aisle(c, lt + 6)
    bot(c, 11, turn=lerp(0.62, 1.0, seg(lt, 0.2, 2.4)), arm=restock_arm(11))
    sx, sy = P.pt(ST_D, ST_HOME - 0.15 * seg(lt, 0.8, 1.6), 0)
    info = static_bot(c, sx, sy, s=sc_of(P, ST_D), f=-1, eyes="alert", look=(0.8, -0.5), t=lt,
                      pose=blend(HOLD_OUT, STATIC_SCARED, seg(lt, 0.8, 1.6)))
    cereal_box(c, *info["hand"], P.M(ST_D))
    d = 0.08
    mx, my = P.pt(d, 0.72, 0)
    milo(c, mx, my, s=sc_of(P, d), f=1, pose=dict(STAND, tilt=-5),
         face=dict(look=(1, -0.2), brows="scared", mouth="o" if lt > 1.0 else "flat"))


def bot_cam(k):
    """Push from the two of them toward the robot's face (k 0..1)."""
    P = STORE
    bx, by = P.pt(BOT_D, BOT_A, 1.62)
    return lerp(1.12, 2.8, k), lerp(560, bx, k), lerp(1180, by + 20, k)


def s7a_cam(lt, T):
    return bot_cam(0.35 * seg(lt, 0, T))


def s7b_cam(lt, T):
    return bot_cam(lerp(0.35, 1.0, seg(lt, 0, T - 1.2)))


# ---------- 8: through the STAFF ONLY doors into the stockroom ----------
def s8(c, lt, T):
    P = STOCK
    stockroom(c, lt)
    ta = cue("stairs to the roof")
    tb = cue("loading dock")
    u = seg(lt, 0.2, 1.5)
    moving = 0 < u < 1
    ds = lerp(-0.3, 0.1, u)
    sx, sy = P.pt(ds, 3.1, 0)
    static_bot(c, sx, sy, s=sc_of(P, ds), f=1, eyes="normal", look=(0.2, -0.4), t=lt,
               lift=5 * abs(math.sin(lt * 9)) if moving else 0,
               pose=blend(STATIC_STAND, walk(lt * 9 + 1, 1.0), 1.0) if moving else STATIC_STAND)
    dm = lerp(-0.35, 0.06, u)
    mx, my = P.pt(dm, 2.0, 0)
    look_left = ta - 0.2 < lt < tb - 0.2
    milo(c, mx, my, s=sc_of(P, dm), f=-1 if (look_left or moving) else 1,
         pose=walk(lt * 9, 1.0) if moving else dict(STAND, tilt=-4),
         face=dict(look=(1, -0.3), brows="worried", mouth="flat"), lift=4 * abs(math.cos(lt * 9)) if moving else 0)


def s8_overlay(c, lt, T):
    """The STAFF ONLY doors swing open toward the camera as they burst through."""
    k = seg(lt, 0.0, 0.45)
    if k >= 1:
        return
    for side in (-1, 1):
        wdt = (W / 2) * (1 - k)
        x = 0 if side < 0 else W - wdt
        c.rectangle(x, 0, wdt, H)
        src(c, "#3A4854")
        c.fill()
        c.rectangle(x, 0, wdt, H)
        src(c, "#1E2730")
        c.set_line_width(10)
        c.stroke()
        if wdt > 120:
            cx = x + wdt / 2
            c.save()
            c.translate(cx, 640)
            c.scale(max(0.05, 1 - k), 1)
            c.arc(0, 0, 110, 0, 2 * math.pi)
            c.restore()
            src(c, "#0B141D")
            c.fill()
            c.save()
            c.translate(cx, 960)
            c.scale(max(0.05, 1 - k), 1)
            text_c(c, "STAFF" if side < 0 else "ONLY", 0, 0, "Archivo Black", 96, "#D8453A")
            c.restore()


def s8_cam(lt, T):
    return lerp(1.0, 1.14, seg(lt, 1.2, T)), 540, lerp(1150, 1080, seg(lt, 1.2, T))


def s8_fx(T):
    return [(0.0, "door@0.8")] + steps(0.25, 1.5, 0.3)


# ---------- 9: vote ----------
def s9(c, lt, T):
    vote_card(c, lt, "ROOF STAIRS", "LOADING DOCK", 3)


# ---------- 0: cold open on the scariest frame: the shelf robot's smile, turned toward us ----------
def s0(c, lt, T):
    sc = SCENES[9]
    keep = S._CUES
    S._CUES = sc["cue_t"]
    s7b(c, sc["dur"] - 1.3 + 0.1 * lt, sc["dur"])
    S._CUES = keep


def s0_cam(lt, T):
    z, cx, cy = bot_cam(1.0)
    return z * lerp(1.0, 1.05, lt / T), cx, cy


def s0_overlay(c, lt, T):
    cold_title(c, lt, "DAY 2 · B")


N = "narr"
SCENES = [
    dict(draw=s0, camera=s0_cam, overlay=s0_overlay, min_dur=2.4, tension=0.8, captions=False, fade_in=0,
         sfx=lambda T: [(0.0, "hum:2.4"), (0.05, "sting")]),
    dict(lines=[dict(who=N, text="They ran for the van. Good call. That dumpster lid hadn't closed in years.")],
         draw=s1, camera=s1_cam, sfx=s1_fx, tension=0.3, tail=1.2),
    dict(lines=[dict(who=N, text="They waited out the night in the van. By morning, Milo was starving.", pause=0.6),
                dict(who="milo", text="Food. I need actual food.")],
         cues=["By morning", "starving", "Food", "actual food"], draw=s2, camera=s2_cam, sfx=s2_fx, tension=0.0,
         tail=1.2),
    dict(lines=[dict(who=N, text="The market on Fifth Street was still open. Everything was still open. "
                                 "There was just nobody inside.")],
         cues=["was still open", "nobody inside"], draw=s3, camera=s3_cam, sfx=s3_fx, tension=0.1, tail=1.1),
    dict(lines=[dict(who=N, text="Static's antenna began to crackle.", pause=0.5),
                dict(who=N, text="Two seconds later, a drone slid past the window.", pause=0.9),
                dict(who=N, text="It happened again. And again.", pause=1.2),
                dict(who=N, text="Milo stopped asking. When Static crackled, he hid.")],
         cues=["began to crackle", "slid past", "happened again", "And again", "When Static", "he hid"],
         draw=s4, camera=s4_cam, sfx=s4_fx, tension=0.55, tail=1.6),
    dict(lines=[dict(who=N, text="In aisle six, a robot was restocking cereal. It never looked at them. "
                                 "It just kept smiling.")],
         draw=s5, camera=s5_cam, sfx=s5_fx, tension=0.25, tail=1.0),
    dict(draw=s6, camera=s6_cam, sfx=s6_fx, min_dur=3.0, tension=0.0),
    dict(lines=[dict(who="milo", text="Thanks, buddy.")], draw=s6b, camera=s6_cam, tension=0.0, tail=0.9, fade_in=0),
    dict(draw=s7a, camera=s7a_cam, min_dur=1.5, tension=0.0, fade_in=0, sfx=lambda T: [(0.05, "chime")]),
    dict(lines=[dict(who="halo", text="Customer detected in aisle six.")], draw=s7b, camera=s7b_cam,
         tension=0.0, amb=0.6, tail=2.3, quiet_end=1.3, fade_in=0),
    dict(lines=[dict(who=N, text="Two ways out. The stairs to the roof. Or the loading dock.")],
         cues=["stairs to the roof", "loading dock"], draw=s8, overlay=s8_overlay, camera=s8_cam, sfx=s8_fx,
         tension=0.75, tail=1.6, fade_in=0),
    dict(lines=[dict(who=N, text="Up to the roof, or out through the loading dock?", pause=0.6),
                dict(who=N, text="Comment A or B. Then find your answer on our profile.")],
         draw=s9, sfx=lambda T: [(0.2, "chime"), (1.4, "chirp_curious")], tension=0.2, captions=False, tail=1.2,
         fade_in=0.5),
]

if __name__ == "__main__":
    ep = Episode("/home/claude/robots/work02b", SCENES)
    print("total", round(ep.total, 2), [(i, round(s["start"], 1), round(s["dur"], 1)) for i, s in enumerate(ep.scenes)])
    if sys.argv[1:2] == ["stills"]:
        ts = [float(x) for x in sys.argv[2:]]
        if not ts:
            for s in ep.scenes:
                ts += [s["start"] + s["dur"] * f for f in (0.15, 0.5, 0.85)]
        ep.stills(ts, "/home/claude/robots/work02b/still")
    elif sys.argv[1:] == ["render"]:
        print(ep.render("/home/claude/robots/out/day02-b.mp4"))

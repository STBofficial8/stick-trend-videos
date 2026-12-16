"""Day 2 · A: 'The dumpster' (the wrong path). They hid in the dumpster, but the lid never closed: its hinge was
broken (Day 1's clue). The drone looks in, calls the others, and the story ends here: Milo is taken to the dome,
Static to the junkyard. Haunting and final; it ends on black, silence and a small THE END, with no prompt."""
import math
import random
import sys

sys.path.insert(0, "/home/claude/robots")

from cast import (H, PAL, PX_PER_M, STATIC_CROUCH, STATIC_SIT, STATIC_STAND, W, drone, halo_board, milo, src,
                  static_bot)
import series as S
from series import Episode, cue, lerp, seg
from sets import aM, alley, apt, cold_title, dumpster, text_c, _quad, stroke_line
from locations import (DUMP, SEAT, _dead_screen_head, comfort_dome, dome_inside, dump_gap_rect, dumpster_inside,
                       junkyard)
from ep01 import LID, STAND, blend, walk

KNEEL = dict(lean=-80, th_b=14, sh_b=172, th_f=8, sh_f=168, ua_f=60, fa_f=20, ua_b=70, fa_b=40, tilt=6)
REACH_UP = dict(KNEEL, lean=-84, ua_f=-60, fa_f=-75, ua_b=60, fa_b=30, tilt=-12)
STATIC_KNEEL = dict(STATIC_CROUCH, lean=-80, th_b=14, sh_b=172, th_f=8, sh_f=168)
MILO_D, MILO_A = 0.58, 0.38
STATIC_D, STATIC_A = 0.64, 1.42
GAP = 0.32


def sc_of(d):
    return DUMP.M(d) / PX_PER_M


def inside_pair(c, lt, milo_pose=KNEEL, mface=None, crack=0.0, s_eyes="alert", s_text=None, s_on=1.0):
    P = DUMP
    sx, sy = P.pt(STATIC_D, STATIC_A, 0)
    static_bot(c, sx, sy, s=sc_of(STATIC_D), f=-1, eyes=s_eyes, look=(-0.2, -1), crackle=crack, t=lt,
               pose=STATIC_KNEEL, text=s_text, screen_on=s_on)
    mx, my = P.pt(MILO_D, MILO_A, 0)
    milo(c, mx, my, s=sc_of(MILO_D), f=1, pose=milo_pose,
         face=mface or dict(look=(0.6, -1), brows="worried", mouth="flat"))


def gap_cam(z, k=1.0):
    """Camera pushed toward the gap under the lid."""
    x0, yt, x1, yb = dump_gap_rect(GAP)
    return lerp(1.0, z, k), lerp(540, 530, k), lerp(1150, (yt + yb) / 2 + 200, k)


# ---------- 1: inside the dumpster; the lid won't close ----------
def lid_gap(lt):
    tp, td = cue("pulled the lid"), cue("didn't close")
    if lt < tp:
        return GAP
    if lt < td - 0.35:
        return lerp(GAP, 0.03, seg(lt, tp, tp + 0.7))
    u = (lt - (td - 0.35)) / 0.6
    if u >= 1:
        return GAP
    return lerp(0.03, GAP, min(1.0, u * 1.6)) + 0.05 * math.sin(min(1.0, u) * math.pi) * (1 - u)


def s1(c, lt, T):
    tp, td = cue("pulled the lid"), cue("didn't close")
    g = lid_gap(lt)
    dumpster_inside(c, lt, gap=g, glow_k=g / GAP)
    reach = seg(lt, tp - 0.5, tp) * (1 - seg(lt, td + 0.3, td + 1.0))
    inside_pair(c, lt, milo_pose=blend(KNEEL, REACH_UP, reach), s_eyes="normal",
                mface=dict(look=(0.6, -1), brows="worried", mouth="grit" if reach > 0.5 else "flat"))


def s1_cam(lt, T):
    return lerp(1.0, 1.08, seg(lt, 0, T)), 540, 1150


def s1_fx(T):
    tp, td = cue("pulled the lid"), cue("didn't close")
    return [(tp, "creak"), (td - 0.35, "clunk"), (td - 0.25, "creak@0.5")]


# ---------- 2: the blue light sweeps past, stops, and comes back ----------
def beam_pos(lt):
    ts, tb = cue("swept past") - 0.3, cue("came back")
    if lt < ts:
        return -0.3
    if lt < tb:
        return lerp(-0.3, 1.3, seg(lt, ts, ts + 1.0))
    return lerp(1.3, 0.5, seg(lt, tb, tb + 2.6))


def s2(c, lt, T):
    crack = lerp(0.3, 1.0, seg(lt, 0, T)) * (0.75 + 0.25 * abs(math.sin(lt * 17)))
    b = beam_pos(lt)
    near = max(0.0, 1 - abs(b - 0.5) / 0.9)
    dumpster_inside(c, lt, gap=GAP, beam=b, beam_a=1.0, glow_k=0.5 + near)
    inside_pair(c, lt, crack=crack, mface=dict(look=(0.6, -1), brows="scared", mouth="grit"))


def s2_cam(lt, T):
    return gap_cam(1.3, seg(lt, 0, T))


def s2_fx(T):
    return [(0.3, "crackle:1.0@0.5"), (cue("swept past") - 0.3, "hum:1.6@0.6"), (cue("it stopped"), "crackle:1.2@0.8"),
            (cue("came back"), "hum:3.0@0.8"), (cue("came back") + 0.3, "crackle:1.5")]


# ---------- 3: it looks inside ----------
def s3(c, lt, T):
    e = seg(lt, 0.1, 1.4)
    dumpster_inside(c, lt, gap=GAP, beam=0.5, beam_a=0.6, eye=e, glow_k=1.2)
    err = None
    if lt > 1.2 and (lt > 1.8 or int(lt * 12) % 2):
        err = "ERROR."
    inside_pair(c, lt, crack=0.0, s_text=err, mface=dict(look=(0.6, -1), brows="scared", mouth="o"))


def s3_cam(lt, T):
    z, cx, cy = gap_cam(1.3, 1.0)
    return lerp(1.3, 1.42, seg(lt, 0, T)), cx, cy


def s3_fx(T):
    return [(1.2, "chirp_error@0.7"), (T - 1.6, "alert:740:3.2")]


# ---------- 4: one drone, then five, then the whole alley ----------
_rng = random.Random(41)
SWARM = [(0.47, 1.0, 2.3)]
SWARM += [(_rng.uniform(0.25, 0.7), _rng.uniform(0.3, 3.3), _rng.uniform(2.4, 4.5)) for _ in range(4)]
SWARM += [(_rng.uniform(0.15, 1.0), _rng.uniform(0.2, 3.4), _rng.uniform(2.2, 8.5)) for _ in range(22)]
DUMP_D, DUMP_A = 0.47, 0.15


def swarm(c, lt, shown, beams=5, avoid=None):
    order = sorted(range(len(SWARM)), key=lambda i: -SWARM[i][0])
    for i in order:
        k = shown[i]
        if k <= 0:
            continue
        d, a, h = SWARM[i]
        x, y = apt(d, a, h + 2.5 * (1 - k))
        if avoid and avoid[0] <= x <= avoid[2] and avoid[1] <= y <= avoid[3]:
            continue
        beam = None
        if i < beams:
            gx, gy = apt(DUMP_D, DUMP_A + 0.9, 1.3)
            beam = (gx, 0.9 * aM(DUMP_D))
            drone(c, x, y, s=0.8 * aM(d) / 150, t=lt + i * 0.7, beam=beam, gy=gy, beam_a=0.6 * k)
        else:
            drone(c, x, y, s=0.8 * aM(d) / 150, t=lt + i * 0.7)


def s4_shown(lt):
    t1, t2 = cue("never heard"), cue("called for help")
    out = [1.0]
    out += [seg(lt, t1 + 0.25 * i, t1 + 0.25 * i + 0.8) for i in range(4)]
    out += [seg(lt, t2 + 0.09 * i, t2 + 0.09 * i + 0.8) for i in range(22)]
    return out


def s4(c, lt, T):
    alley(c, lt, blue=lerp(0.6, 1.0, seg(lt, cue("called for help"), T)))
    dumpster(c, DUMP_D, DUMP_A, lid=LID)
    swarm(c, lt, s4_shown(lt))


def s4_cam(lt, T):
    u = seg(lt, 0.3, cue("called for help") + 1.2)
    return lerp(1.6, 1.0, u), lerp(420, 540, u), lerp(1120, 960, u)


def s4_fx(T):
    t1, t2 = cue("never heard"), cue("called for help")
    return [(0.0, f"hum:{T:.1f}@0.7"), (t1, "alert:880:2.0@0.7"), (t2, "alert:988:2.8"), (t2 + 0.35, "alert:660:3.0"),
            (t2 + 0.7, "alert:1175:2.4@0.8"), (t2 + 1.05, "alert:784:2.6@0.8")]


# ---------- 5: the billboard at the end of the alley wakes up ----------
def s5(c, lt, T):
    alley(c, lt, blue=1.0)
    on = 1.0 if lt > 0.5 else (1.0 if int(lt * 20) % 2 else 0.25)
    halo_board(c, 452, 560, 176, 112, lt, lines=("PLEASE REMAIN CALM.",), glow_a=on)
    if on < 1:
        c.rectangle(452, 560, 176, 112)
        src(c, "#05090E", 1 - on)
        c.fill()
    dumpster(c, DUMP_D, DUMP_A, lid=LID)
    swarm(c, lt + 5, [1.0] * len(SWARM), beams=1, avoid=(380, 470, 700, 760))


def s5_cam(lt, T):
    u = seg(lt, 0, T)
    return lerp(1.5, 2.5, u), 540, lerp(760, 640, u)


def s5_fx(T):
    return [(0.0, "flick"), (0.05, "chime"), (0.0, f"hum:{T:.1f}@0.5")]


# ---------- 6: they take Static first ----------
def dumpster_front(c, d, across):
    """Only the dumpster's front face, drawn over whoever stands inside it."""
    M = aM(d)
    x, gy = apt(d, across, 0)
    w, h = 1.8 * M, 1.3 * M
    c.rectangle(x, gy - h, w, h - 0.12 * M)
    src(c, "#1E4A3B")
    c.fill()
    for k in range(1, 5):
        stroke_line(c, [(x + k * w / 5, gy - h + 0.1 * M), (x + k * w / 5, gy - 0.25 * M)], 0.04 * M, "#163A2E")
    for wx in (x + 0.25 * M, x + w - 0.25 * M):
        c.arc(wx, gy - 0.08 * M, 0.09 * M, 0, 2 * math.pi)
        src(c, "#0B0F14")
        c.fill()


HANG = dict(STATIC_STAND, lean=-86, th_b=100, sh_b=96, th_f=80, sh_f=88, ua_f=-35, fa_f=-25, ua_b=110, fa_b=100, tilt=-10)
REACH_HIGH = dict(STAND, ua_f=-70, fa_f=-80, ua_b=110, fa_b=95, tilt=-16)


def static_lift(lt):
    return lerp(0.7, 7.5, seg(lt, 0.0, cue("took Static") + 1.6) ** 1.6)


def s6(c, lt, T):
    alley(c, lt, blue=1.0)
    dumpster(c, DUMP_D, DUMP_A, lid=2.6)
    M = aM(0.5)
    sxp, syp = apt(0.5, 1.45, 0)
    lift = static_lift(lt)
    info = static_bot(c, sxp, syp, s=M / PX_PER_M, f=-1, eyes="alert", look=(-0.8, 0.6), t=lt, lift=lift * M,
                      pose=HANG, crackle=0.0)
    mx, my = apt(0.5, 0.75, 0)
    milo(c, mx, my, s=M / PX_PER_M, f=1, pose=REACH_HIGH if lt > 0.3 else STAND,
         face=dict(look=(0.6, -1), brows="scared", mouth="o" if lt > cue("Put him down") - 0.3 else "grit"))
    dumpster_front(c, DUMP_D, DUMP_A)
    hx, hy = info["hip"]
    for side in (-1, 1):
        dxp, dyp = hx + side * 0.75 * M, hy - 1.05 * M
        drone(c, dxp, dyp, s=0.8 * M / 150, t=lt + side, beam=(hx, 0.6 * M), gy=hy - 0.2 * M, beam_a=0.7)
    swarm(c, lt + 9, [1.0] * len(SWARM), beams=0)


def s6_cam(lt, T):
    u = seg(lt, 0.5, T)
    return lerp(1.8, 1.45, u), lerp(420, 470, u), lerp(1040, 820, u)


def s6_fx(T):
    return [(0.3, "chirp_scared"), (1.5, "chirp_scared@0.6"), (2.7, "chirp_scared@0.35"), (3.9, "chirp_scared@0.18"),
            (5.1, "chirp_scared@0.08"), (0.0, f"hum:{T:.1f}@0.6")]


# ---------- 7: the dome ----------
DOME_SEAT = (0, 3)


def s7(c, lt, T):
    te, tsit = cue("Everyone was there") - 0.2, cue("He sat down")
    if lt < te:
        comfort_dome(c, lt)
        u = seg(lt, 0.0, te)
        y = lerp(1720, 1420, u)
        s = lerp(0.42, 0.31, u)
        milo(c, 540, y, s=s, f=1, pose=walk(lt * 5, 0.5), face=dict(look=(1, -0.2), brows="scared", mouth="flat"),
             lift=2 * abs(math.cos(lt * 5)))
        for dx in (-130, 130):
            drone(c, 540 + dx * s / 0.32, y - 240 * s / 0.32, s=0.6 * s / 0.32, t=lt + dx, beam=(540, 120 * s / 0.32),
                  gy=y, beam_a=0.35)
        return
    seats = dome_inside(c, lt, empty_seat=DOME_SEAT)
    x, gy, M = seats[DOME_SEAT]
    k = seg(lt, tsit, tsit + 1.2)
    milo(c, lerp(x - 0.55 * M, x, k), gy, s=M / PX_PER_M, f=1, pose=blend(dict(STAND, tilt=6), SEAT, k),
         face=dict(look=(0.8, 0.5) if k < 0.5 else (0.6, 0.8), brows="worried", mouth="flat",
                   blink=0.6 * seg(lt, tsit + 1.6, tsit + 2.6)))


def s7_cam(lt, T):
    te = cue("Everyone was there") - 0.2
    if lt < te:
        return lerp(1.0, 1.12, seg(lt, 0, te)), 540, 1180
    from locations import DOME_ROWS
    x = -0.95 * 300 + DOME_SEAT[1] * 0.95 * 300
    u = seg(lt, te, T)
    return lerp(1.0, 1.35, u), lerp(540, x, u), lerp(960, 1340, u)


def s7_fx(T):
    return [(k * 3.0, "low_hum") for k in range(int(T / 3.0) + 1)]


# ---------- 8: the junkyard; Static's screen keeps saying hello ----------
STATIC_YARD = (470, 1352, 0.9)


def yard(c, lt, hello_on=1.0):
    junkyard(c, lt)
    x, y, s = STATIC_YARD
    on = hello_on
    static_bot(c, x, y, s=s, f=1, eyes="sad", look=(-0.3, 0.4), t=lt, pose=STATIC_SIT,
               text="HELLO." if on > 0.05 else None, screen_on=max(0.0, on))
    _dead_screen_head(c, 700, 1370, 260, 0.35, "#7E8A95")
    _dead_screen_head(c, 300, 1395, 240, -0.5, "#AEB9C4")
    c.rectangle(520, 1360, 150, 70)
    src(c, "#2E3D4B")
    c.fill()


def hello_flicker(lt):
    ph = lt % 3.7
    if 1.1 < ph < 1.22 or 2.6 < ph < 2.68:
        return 0.0
    return 0.85 + 0.15 * math.sin(lt * 9)


def s8(c, lt, T):
    yard(c, lt, hello_flicker(lt))


def s8_cam(lt, T):
    u = seg(lt, 0, T)
    return lerp(1.0, 1.4, u), lerp(540, 480, u), lerp(1100, 1200, u)


def s8_fx(T):
    rng = random.Random(8)
    out, t = [], 0.5
    while t < T - 0.3:
        out.append((t, f"drip@{rng.uniform(0.4, 1.0):.2f}"))
        t += rng.uniform(0.6, 1.5)
    return out


# ---------- 9: the screen goes dark. Black. Silence. THE END ----------
DARK_AT, BLACK_AT, END_AT = 1.3, 1.8, 5.8


def s9(c, lt, T):
    if lt >= BLACK_AT:
        return
    on = 0.0
    if lt < 0.45 or 0.6 < lt < 0.85:
        on = 0.8
    elif 1.0 < lt < DARK_AT:
        on = 0.35 if int(lt * 30) % 2 else 0.1
    yard(c, lt + 30, on)


def s9_cam(lt, T):
    x, y, s = STATIC_YARD
    return 3.0, x - 75, y - 229


def s9_overlay(c, lt, T):
    if lt < BLACK_AT:
        return
    c.rectangle(0, 0, W, H)
    src(c, "#000000")
    c.fill()
    if lt >= END_AT:
        text_c(c, "THE END", 540, 980, "Archivo Black", 34, "#C9D6E0", seg(lt, END_AT, END_AT + 0.8), track=6)


# ---------- 0: cold open on the scariest frame: the drone's eye in the gap under the lid ----------
def s0(c, lt, T):
    sc = SCENES[3]
    keep = S._CUES
    S._CUES = sc["cue_t"]
    s3(c, 1.9 + 0.1 * lt, sc["dur"])
    S._CUES = keep


def s0_cam(lt, T):
    z, cx, cy = gap_cam(1.3, 1.0)
    return 1.42 * lerp(1.0, 1.03, lt / T), cx, cy


def s0_overlay(c, lt, T):
    cold_title(c, lt, "DAY 2 · A")


N = "narr"
SCENES = [
    dict(draw=s0, camera=s0_cam, overlay=s0_overlay, min_dur=2.4, tension=0.8, captions=False, fade_in=0,
         sfx=lambda T: [(0.0, "hum:2.4"), (0.05, "sting")]),
    dict(lines=[dict(who=N, text="They hid in the dumpster. Milo pulled the lid down. It didn't close.", pause=0.7),
                dict(who=N, text="The hinge had been broken for years.")],
         cues=["pulled the lid", "didn't close"], draw=s1, camera=s1_cam, sfx=s1_fx, tension=0.35, tail=1.4),
    dict(lines=[dict(who=N, text="The blue light swept past. Then it stopped. And slowly, it came back.")],
         cues=["swept past", "it stopped", "came back"], draw=s2, camera=s2_cam, sfx=s2_fx, tension=0.75, tail=2.0),
    dict(lines=[dict(who=N, text="It looked inside.")], draw=s3, camera=s3_cam, sfx=s3_fx, tension=0.0, amb=0.0,
         min_dur=4.8, fade_in=0),
    dict(lines=[dict(who=N, text="Then it did something Milo had never heard a machine do.", pause=0.7),
                dict(who=N, text="It called for help.")],
         cues=["never heard", "called for help"], draw=s4, camera=s4_cam, sfx=s4_fx, tension=0.9, tail=2.4),
    dict(lines=[dict(who="halo", text="Please remain calm. You are going somewhere comfortable.")],
         draw=s5, camera=s5_cam, sfx=s5_fx, tension=0.3, amb=0.7, tail=1.6),
    dict(lines=[dict(who="milo", text="Hey. Hey! Put him down!", pause=0.8),
                dict(who=N, text="They took Static first.")],
         cues=["Put him down", "took Static"], draw=s6, camera=s6_cam, sfx=s6_fx, tension=0.6, tail=2.2),
    dict(lines=[dict(who=N, text="Milo was taken to the dome outside the city.", pause=1.0),
                dict(who=N, text="Everyone was there. Sitting quietly. Perfectly still. Nobody looked up.", pause=1.0),
                dict(who=N, text="He sat down with them.")],
         cues=["Everyone was there", "He sat down"], draw=s7, camera=s7_cam, sfx=s7_fx, tension=0.0, amb=0.6,
         tail=3.2),
    dict(lines=[dict(who=N, text="Static was taken somewhere else. For a long time, its screen kept saying hello.",
                     pause=1.1),
                dict(who=N, text="To no one.")],
         draw=s8, camera=s8_cam, sfx=s8_fx, tension=0.0, amb=0.7, tail=2.6),
    dict(draw=s9, camera=s9_cam, overlay=s9_overlay, min_dur=9.6, tension=0.0, amb=0.5, quiet_end=9.6 - 1.4,
         captions=False, fade_in=0, sfx=lambda T: [(0.5, "drip@0.4")]),
]

if __name__ == "__main__":
    ep = Episode("/home/claude/robots/work02a", SCENES)
    print("total", round(ep.total, 2), [(i, round(s["start"], 1), round(s["dur"], 1)) for i, s in enumerate(ep.scenes)])
    if sys.argv[1:2] == ["stills"]:
        ts = [float(x) for x in sys.argv[2:]]
        if not ts:
            for s in ep.scenes:
                ts += [s["start"] + s["dur"] * f for f in (0.15, 0.5, 0.85)]
        ep.stills(ts, "/home/claude/robots/work02a/still")
    elif sys.argv[1:] == ["render"]:
        print(ep.render("/home/claude/robots/out/day02-a.mp4"))

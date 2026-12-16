"""Sample episode: the step-back three. The reference example every new episode follows:
a set behind the actors (fx.arena), effects on the big moments, and actions timed to narration cues."""
import math
import sys

sys.path.insert(0, "/home/claude/stickstudio")
import fx
from stickstudio import FLOOR_Y, ink_circle, ink_lines
from studio import (Episode, actor, cue, double_arrow, lerp, mix, pop_scale, pop_text, seg, sticker)

# ---- poses (written facing right; actor() mirrors them for face=-1) ----
STAND = dict(torso=-90, ua_l=100, fa_l=95, ua_r=80, fa_r=88, th_l=97, sh_l=93, th_r=83, sh_r=87)
DRIB_UP = dict(torso=-80, ua_l=125, fa_l=110, ua_r=55, fa_r=45, th_l=115, sh_l=85, th_r=65, sh_r=95)
DRIB_DN = dict(DRIB_UP, ua_r=65, fa_r=82)
RUN_A = dict(th_l=55, sh_l=105, th_r=125, sh_r=75)
RUN_B = dict(th_l=125, sh_l=75, th_r=55, sh_r=105)
GATHER = dict(torso=-92, ua_l=50, fa_l=-60, ua_r=20, fa_r=-70, th_l=115, sh_l=90, th_r=68, sh_r=92)
HOP = dict(GATHER, torso=-100, th_l=60, sh_l=125, th_r=105, sh_r=140)
LOAD = dict(torso=-88, ua_l=0, fa_l=-110, ua_r=-20, fa_r=-95, th_l=60, sh_l=125, th_r=45, sh_r=118)
RELEASE = dict(torso=-96, ua_l=-40, fa_l=-105, ua_r=-62, fa_r=-78, th_l=102, sh_l=112, th_r=74, sh_r=96)
FOLLOW = dict(STAND, torso=-92, ua_r=-62, fa_r=-25)
CELEB_A = dict(STAND, ua_l=-125, fa_l=-120, ua_r=-55, fa_r=-60, th_l=105, sh_l=95, th_r=75, sh_r=85)
CELEB_B = dict(CELEB_A, ua_l=-110, fa_l=-135, ua_r=-70, fa_r=-45)
WAVE_A = dict(STAND, ua_r=-40, fa_r=-100)
WAVE_B = dict(STAND, ua_r=-40, fa_r=-50)

D_STANCE = dict(torso=-82, ua_l=160, fa_l=140, ua_r=20, fa_r=40, th_l=118, sh_l=88, th_r=62, sh_r=92)
D_SLIDE = dict(D_STANCE, th_l=100, sh_l=92, th_r=80, sh_r=88)
D_LOW = dict(D_STANCE, th_l=128, sh_l=72, th_r=52, sh_r=108)
D_CONTEST = dict(torso=-96, ua_l=-84, fa_l=-88, ua_r=-62, fa_r=-68, th_l=100, sh_l=92, th_r=74, sh_r=84)
D_SLUMP = dict(STAND, torso=-62, ua_l=95, fa_l=90, ua_r=80, fa_r=88)

RIM_L, RIM_R, RIM_Y = 785, 905, 770
RIM_C = (RIM_L + RIM_R) / 2
BALL_R = 40
BALL_FLOOR = FLOOR_Y - BALL_R - 8


# ---- props ----
def hoop(ctx, st, rng):
    ink_lines(ctx, st, [[(965, FLOOR_Y), (965, 800), (905, 800)]], rng)
    ink_lines(ctx, st, [[(905, 640), (905, 840)]], rng, width=st["line_w"] * 1.6)


def rim_and_net(ctx, st, rng, wig=0.0, t=0.0):
    xs = [790, 804, 822, 834, 856, 866, 884, 874]
    ys = [770, 828, 770, 846, 770, 828, 770, 860]
    net = [(x + (wig * 14 * math.sin(t * 25 + i) if y > 780 else 0), y + (wig * 18 if y > 780 else 0))
           for i, (x, y) in enumerate(zip(xs, ys))]
    ink_lines(ctx, st, [net], rng, width=st["line_w"] * 0.45)
    ink_lines(ctx, st, [[(RIM_L, RIM_Y), (RIM_R, RIM_Y)]], rng, color="#FFFFFF")


def ball(ctx, st, x, y, rng, rot=0.0):
    ink_circle(ctx, st, x, y, BALL_R, rng, fill=st["accent"], width=st["line_w"] * 0.7)
    c, s = math.cos(rot) * BALL_R, math.sin(rot) * BALL_R
    ink_lines(ctx, st, [[(x - c, y - s), (x + c, y + s)], [(x + s, y - c), (x - s, y + c)]], rng,
              width=st["line_w"] * 0.45, use_outline=False)


def bezier(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


def dribble_pose(lt, f):
    k = abs(math.cos(math.pi * ((lt * f) % 1.0)))      # 1 = ball in hand, 0 = ball on floor
    return mix(DRIB_UP, DRIB_DN, k), k


def dribble_ball(ctx, st, j, k, rng):
    hx, hy = j["hand_r"]
    ball(ctx, st, hx + 14, lerp(BALL_FLOOR, hy + 46, k), rng)
    return hx + 14


def bounce_times(f, t0, t1):
    out, n = [], 0
    while (n + 0.5) / f < t1:
        if (n + 0.5) / f >= t0:
            out.append((n + 0.5) / f)
        n += 1
    return out


def held_ball(j):
    (ax, ay), (bx, by) = j["hand_l"], j["hand_r"]
    return (ax + bx) / 2 + 22, (ay + by) / 2 - 12


def footfall_dust(ctx, j, lt, period=0.38, seed=1):
    """Small puffs at alternating feet while running."""
    ph = lt % period
    foot = j["foot_l"] if int(lt / period) % 2 else j["foot_r"]
    fx.dust(ctx, foot[0], FLOOR_Y, ph, 0.0, dur=0.32, size=0.6, seed=seed)


# ---- scenes ----
def s1(ctx, st, lt, T, rng):
    fx.arena(ctx, st, lt, cheer=0.1)
    hoop(ctx, st, rng)
    rim_and_net(ctx, st, rng)
    dj = actor(ctx, st, 640, D_STANCE, -1, rng, lift=6 * abs(math.sin(lt * 4)))
    pose, k = dribble_pose(lt, 2.2)
    j = actor(ctx, st, 280, pose, +1, rng)
    bx = dribble_ball(ctx, st, j, k, rng)
    for tb in bounce_times(2.2, 0, T):
        fx.dust(ctx, bx, FLOOR_Y, lt, tb, dur=0.3, size=0.5)
    fx.emote(ctx, "?", dj["head"][0] + 10, dj["head"][1] - 120, pop_scale(lt, cue("impossible")))


def s1_fx(T):
    return [(t, "thump") for t in bounce_times(2.2, 0, T)] + [(cue("impossible"), "pop")]


def s2(ctx, st, lt, T, rng):
    fx.arena(ctx, st, lt, cheer=0.3)
    hoop(ctx, st, rng)
    rim_and_net(ctx, st, rng)
    m = seg(lt, 0.2, T - 0.6)
    moving = 0.0 < m < 1.0
    legs = mix(RUN_A, RUN_B, (math.sin(2 * math.pi * 2.6 * lt) + 1) / 2) if moving else {}
    t_def = cue("slides back")
    dx = lerp(640, 745, seg(lt, t_def - 1.2, T - 0.4))
    dl = mix(D_STANCE, D_SLIDE, (math.sin(2 * math.pi * 3 * lt) + 1) / 2) if t_def - 1.2 < lt < T - 0.4 else D_STANCE
    actor(ctx, st, dx, dl, -1, rng)
    sx = lerp(260, 480, m)
    if moving:
        fx.speed_lines(ctx, sx - 40, 1060, h=300, direction=-1, lt=lt)
    pose, k = dribble_pose(lt, 2.8)
    j = actor(ctx, st, sx, dict(pose, **legs), +1, rng)
    dribble_ball(ctx, st, j, k, rng)
    if moving:
        footfall_dust(ctx, j, lt)
    fx.emote(ctx, "!", dx + 10, 700, pop_scale(lt, t_def) if lt < t_def + 1.6 else 0)


def s2_fx(T):
    return [(t, "thump") for t in bounce_times(2.8, 0, T)] + [(0.25, "whoosh"), (cue("slides back"), "pop")]


def s3(ctx, st, lt, T, rng):
    fx.arena(ctx, st, lt, cheer=0.3)
    hoop(ctx, st, rng)
    rim_and_net(ctx, st, rng)
    tp, th = cue("plants"), cue("pushes off")
    t_land = th + 0.55
    actor(ctx, st, lerp(745, 775, seg(lt, 0.0, th + 0.4)), mix(D_SLIDE, D_STANCE, seg(lt, th, th + 0.5)), -1, rng)
    f = max(1, round(2.4 * tp)) / tp
    if lt < tp:
        pose, k = dribble_pose(lt, f)
        j = actor(ctx, st, 480, pose, +1, rng)
        dribble_ball(ctx, st, j, k, rng)
    else:
        pose0, _ = dribble_pose(tp, f)
        u = seg(lt, th, t_land)
        lift = 75 * math.sin(math.pi * u) if 0 < u < 1 else 0
        if lt < th:
            pose = mix(pose0, GATHER, seg(lt, tp, min(th, tp + 0.3)))
        elif lt < t_land:
            pose = mix(GATHER, HOP, min(1, math.sin(math.pi * u) * 1.6))
        else:
            pose = GATHER
        x = lerp(480, 280, u)
        if 0 < u < 1:              # motion trail of the hop
            for g, back in enumerate((0.3, 0.18, 0.08)):
                ug = max(0.0, u - back)
                fx.ghost(ctx, 0.18 + 0.08 * g, lambda ug=ug: actor(
                    ctx, st, lerp(480, 280, ug), mix(GATHER, HOP, min(1, math.sin(math.pi * ug) * 1.6)), +1, rng,
                    lift=75 * math.sin(math.pi * ug)))
            fx.speed_lines(ctx, x + 60, 1040, h=280, direction=+1, lt=lt, seed=4)
        j = actor(ctx, st, x, pose, +1, rng, lift=lift)
        ball(ctx, st, *held_ball(j), rng)
        fx.dust(ctx, 280, FLOOR_Y, lt, t_land, dur=0.5, size=1.0)
    ta = cue("three feet")
    double_arrow(ctx, st, 360, 690, FLOOR_Y - 64, rng, prog=seg(lt, ta, ta + 0.35))
    fx.burst(ctx, 525, FLOOR_Y - 132, lt, ta + 0.2, dur=0.5, color="#FFFFFF", r0=26, r1=150)
    pop_text(ctx, "SPACE", 525, FLOOR_Y - 132, 78, pop_scale(lt, ta + 0.2), fill=st["accent"])


def s3_fx(T):
    tp, th = cue("plants"), cue("pushes off")
    f = max(1, round(2.4 * tp)) / tp
    return ([(t, "thump") for t in bounce_times(f, 0, tp)] +
            [(th, "whoosh"), (th + 0.55, "thump"), (cue("three feet") + 0.2, "pop")])


def s4_times(T):
    a = cue("stops")
    R = max(a + 0.9, cue("already up"))
    return a, R


def s4(ctx, st, lt, T, rng):
    a, R = s4_times(T)
    fx.arena(ctx, st, lt, cheer=0.2 + 0.4 * seg(lt, R, T))
    fx.focus_lines(ctx, 300, 900, amount=0.9 * seg(lt, a, a + 0.3) * (1 - seg(lt, R + 0.4, R + 0.8)), lt=lt)
    hoop(ctx, st, rng)
    # defender: drifts the wrong way, then a late close-out
    if lt < a + 0.2:
        dj = actor(ctx, st, lerp(775, 790, seg(lt, 0, a)), D_STANCE, -1, rng)
    else:
        u = seg(lt, a + 0.2, a + 1.0)
        dj = actor(ctx, st, lerp(790, 650, u), mix(D_STANCE, D_CONTEST, min(1, u * 2)), -1, rng,
                   lift=40 * math.sin(math.pi * u) if u < 1 else 0)
        if u < 1:
            fx.speed_lines(ctx, lerp(790, 650, u) + 70, 1020, h=260, direction=+1, lt=lt, seed=6)
    fx.sweat(ctx, dj["head"], lt, a + 1.1, face=-1)
    # shooter: gather, load, rise, release, land
    load_end = (a + R) / 2
    if lt < a:
        pose, lift = GATHER, 0
    elif lt < load_end:
        pose, lift = mix(GATHER, LOAD, seg(lt, a, load_end)), 0
    elif lt < R + 0.5:
        pose, lift = mix(LOAD, RELEASE, seg(lt, load_end, R)), 85 * seg(lt, load_end, R)
    else:
        u = seg(lt, R + 0.5, R + 0.9)
        pose, lift = mix(RELEASE, FOLLOW, u), 85 * (1 - u)
    j = actor(ctx, st, 280, pose, +1, rng, lift=lift)
    if lt < load_end:
        ball(ctx, st, *held_ball(j), rng)
    elif lt < R:
        hx, hy = j["hand_r"]
        ball(ctx, st, hx + 6, hy - 30, rng)
    if lt >= R:
        hx, hy = actor(ctx, st, 280, RELEASE, +1, rng, lift=85, draw=False)["hand_r"]
        p0, p1, p2 = (hx + 6, hy - 30), (600, 480), (RIM_C, 700)
        u = min(1.0, (lt - R) / max(0.1, T - R))
        fx.trail_ball(ctx, [bezier(p0, p1, p2, max(0, u - d)) for d in (0.12, 0.08, 0.04)], BALL_R, "#FFFFFF")
        ball(ctx, st, *bezier(p0, p1, p2, u), rng, rot=lt * 6)
    rim_and_net(ctx, st, rng)


def s4_fx(T):
    a, R = s4_times(T)
    return [(a, "rise"), (a + 0.2, "whoosh"), (R, "whoosh"), (R + 0.9, "thump")]


def s5(ctx, st, lt, T, rng):
    fx.arena(ctx, st, lt, cheer=1.0)
    fx.glow(ctx, RIM_C, RIM_Y, 260, a=0.4 * max(0, 1 - lt / 1.2))
    hoop(ctx, st, rng)
    if lt < 0.35:
        bx, by = RIM_C, lerp(700, 880, lt / 0.35)
    else:
        u = lt - 0.35
        bx = max(800, RIM_C - 30 * u)
        h = 170 * abs(math.cos(math.pi * min(u, 3.0) * 1.3)) * math.exp(-u * 2.2) if u > 0.25 else 0
        by = lerp(880, BALL_FLOOR, min(1, u / 0.25)) if u < 0.25 else BALL_FLOOR - h
    ball(ctx, st, bx, by, rng, rot=lt * 3)
    rim_and_net(ctx, st, rng, wig=max(0.0, 1 - lt / 1.0), t=lt)
    fx.burst(ctx, RIM_C, RIM_Y + 20, lt, 0.12, dur=0.55, r0=40, r1=230)
    actor(ctx, st, 650, mix(D_CONTEST, D_SLUMP, seg(lt, 0.6, 1.1)), -1, rng)
    if lt < 0.5:
        pose, lift = FOLLOW, 0
    else:
        pose = mix(CELEB_A, CELEB_B, (math.sin(lt * 9) + 1) / 2)
        pose = mix(FOLLOW, pose, seg(lt, 0.5, 0.8))
        lift = 30 * abs(math.sin(2 * math.pi * 1.4 * (lt - 0.5))) if lt > 0.8 else 0
    actor(ctx, st, 280, pose, +1, rng, lift=lift)
    fx.confetti(ctx, lt, 0.2, x=RIM_C, y=RIM_Y, n=110, dur=3.0)
    if lt > 0.4:
        fx.sparkles(ctx, 640, 690, lt, radius=130)
    pop_text(ctx, "+3", 640, 690, 170, pop_scale(lt, 0.28), fill=st["accent"], angle=-6)
    fx.flash(ctx, lt, 0.12, dur=0.2, a=0.6)


def s5_fx(T):
    return [(0.12, "swish"), (0.28, "tada"), (0.6, "thump"), (1.05, "thump")]


def d_times(T):
    th = cue("steps back")
    rs = max(cue("Even then"), th + 1.0)
    R = rs + 0.7
    arrive = max(R + 1.0, T - 0.45)
    f = max(1, round(2.2 * th)) / th          # ball lands in hand exactly at th
    return th, rs, R, arrive, f


def s_def(ctx, st, lt, T, rng):
    th, rs, R, arrive, f = d_times(T)
    fx.arena(ctx, st, lt, cheer=0.15 + 0.85 * seg(lt, arrive, arrive + 0.3))
    hoop(ctx, st, rng)
    if lt < th:
        dpose = mix(D_STANCE, D_LOW, seg(lt, cue("Stay low"), cue("Stay low") + 0.3))
        actor(ctx, st, 650, dpose, -1, rng, lift=4 * abs(math.sin(lt * 4)))
    else:
        u = seg(lt, th, th + 0.45)
        actor(ctx, st, lerp(650, 540, u), mix(D_LOW, D_CONTEST, u), -1, rng,
              lift=25 * math.sin(math.pi * u) if u < 1 else 0)
    if lt < th:
        jab = 22 * math.sin(math.pi * seg(lt, cue("bite"), cue("bite") + 0.45))
        pose, kk = dribble_pose(lt, f)
        j = actor(ctx, st, 330 + jab, pose, +1, rng)
        dribble_ball(ctx, st, j, kk, rng)
    else:
        u = seg(lt, th + 0.3, th + 0.8)
        x = lerp(330, 250, u)
        if lt < th + 0.3:
            pose, lift = mix(dribble_pose(th, f)[0], GATHER, seg(lt, th, th + 0.3)), 0
        elif lt < th + 0.8:
            pose, lift = mix(GATHER, HOP, min(1, math.sin(math.pi * u) * 1.6)), 50 * math.sin(math.pi * u)
        elif lt < rs:
            pose, lift = GATHER, 0
        elif lt < rs + 0.35:
            pose, lift = mix(GATHER, LOAD, seg(lt, rs, rs + 0.35)), 0
        elif lt < R + 0.5:
            pose, lift = mix(LOAD, RELEASE, seg(lt, rs + 0.35, R)), 80 * seg(lt, rs + 0.35, R)
        else:
            uu = seg(lt, R + 0.5, R + 0.9)
            pose, lift = mix(RELEASE, FOLLOW, uu), 80 * (1 - uu)
        j = actor(ctx, st, x, pose, +1, rng, lift=lift)
        fx.dust(ctx, 250, FLOOR_Y, lt, th + 0.8, dur=0.45, size=0.8)
        if lt < rs + 0.35:
            ball(ctx, st, *held_ball(j), rng)
        elif lt < R:
            hx, hy = j["hand_r"]
            ball(ctx, st, hx + 6, hy - 30, rng)
        else:
            hx, hy = actor(ctx, st, 250, RELEASE, +1, rng, lift=80, draw=False)["hand_r"]
            p0, p1, p2 = (hx + 6, hy - 30), (560, 480), (RIM_C, 740)
            if lt < arrive:
                v = (lt - R) / (arrive - R)
                fx.trail_ball(ctx, [bezier(p0, p1, p2, max(0, v - d)) for d in (0.12, 0.08, 0.04)], BALL_R, "#FFFFFF")
                bx, by = bezier(p0, p1, p2, v)
            else:
                bx, by = p2[0], lerp(740, 880, min(1, (lt - arrive) / 0.4))
            ball(ctx, st, bx, by, rng, rot=lt * 6)
    rim_and_net(ctx, st, rng, wig=max(0.0, 1 - (lt - arrive) / 0.8) if lt > arrive else 0, t=lt)
    fx.burst(ctx, RIM_C, RIM_Y + 20, lt, arrive + 0.05, dur=0.45, r0=30, r1=180)
    tips = [(cue("Stay low"), "STAY LOW"), (cue("bite"), "DON'T BITE"), (th, "HAND UP!")]
    cur = [(t0, txt) for t0, txt in tips if t0 <= lt < rs]
    if cur:
        t0, txt = cur[-1]
        sticker(ctx, [txt], 540, 650, pop_scale(lt, t0), bg="#FFFFFF", size=70, angle=3)


def s_def_fx(T):
    th, rs, R, arrive, f = d_times(T)
    return ([(t, "thump") for t in bounce_times(f, 0, th)] +
            [(cue("Stay low"), "pop"), (cue("bite"), "pop"), (th, "pop"), (th + 0.3, "whoosh"),
             (th + 0.8, "thump"), (R, "whoosh"), (arrive, "swish"), (arrive + 0.1, "ding")])


def s6(ctx, st, lt, T, rng):
    fx.arena(ctx, st, lt, cheer=0.6)
    hoop(ctx, st, rng)
    rim_and_net(ctx, st, rng)
    ball(ctx, st, 800, BALL_FLOOR, rng)
    w = (math.sin(lt * 2 * math.pi * 1.8) + 1) / 2
    actor(ctx, st, 650, mix(WAVE_A, WAVE_B, w), -1, rng)
    actor(ctx, st, 280, mix(WAVE_A, WAVE_B, 1 - w), +1, rng)
    fx.confetti(ctx, lt, 0.0, n=70, dur=T, rain=True, seed=12)
    s = pop_scale(lt, 0.3)
    if s > 0.9:
        fx.sparkles(ctx, 540, 680, lt, radius=260, n=8)
    sticker(ctx, ["FOLLOW FOR", "TOMORROW'S TREND"], 540, 680, s, bg=st["accent"], size=74)


SCENES = [
    dict(narration="Why is the step-back three almost impossible to guard? Even great defenders get burned "
                   "by it every night. Here is the whole move, broken down in stick figures.",
         cues=["impossible"], draw=s1, sfx=s1_fx),
    dict(narration="It starts with a hard drive straight at the basket. The defender has no choice. "
                   "If he stays home, it's an easy layup, so he slides back with him to protect the rim.",
         cues=["slides back"], draw=s2, sfx=s2_fx),
    dict(narration="Then comes the trick. The shooter plants his front foot and pushes off backward. "
                   "One big hop, and suddenly there are three feet of open space between them.",
         cues=["plants", "pushes off", "three feet"], draw=s3, sfx=s3_fx, min_dur=4.0),
    dict(narration="The defender is still drifting toward the hoop. By the time he stops, turns, and closes out, "
                   "the ball is already up and on its way to the rim.",
         cues=["stops", "already up"], draw=s4, sfx=s4_fx, min_dur=5.0),
    dict(narration="Nothing but net. That's three points instead of two, and the defense did almost everything "
                   "right. That extra point is exactly why teams love this shot.",
         draw=s5, sfx=s5_fx, min_dur=4.0, shake=lambda lt, T: 14 * max(0.0, 1 - lt / 0.45)),
    dict(narration="So how do you guard it? Stay low, don't bite on the drive, and keep your feet under you. "
                   "The moment he steps back, get a hand high in his face. Even then, a great shooter will still hit it.",
         cues=["Stay low", "bite", "steps back", "Even then"], draw=s_def, sfx=s_def_fx, min_dur=7.0),
    dict(narration="That's today's trend, explained in stick figures. Follow for tomorrow's trend, "
                   "and drop a comment telling us what we should draw next.",
         draw=s6, sfx=lambda T: [(0.3, "pop"), (0.35, "tada")]),
]

if __name__ == "__main__":
    ep = Episode("/home/claude/stickstudio/ep_basketball", bg="#FF6B2C", trend="Basketball",
                 title_text="The step-back three, explained", scenes=SCENES)
    print("total", round(ep.total, 2), [(round(s["start"], 2), round(s["dur"], 2)) for s in ep.scenes])
    if sys.argv[1:] == ["stills"]:
        times = []
        for s in ep.scenes:
            T = s["dur"]
            times += [s["start"] + T * f for f in (0.3, 0.55, 0.85)]
        print(ep.stills(times, "/home/claude/stickstudio/ep_basketball/still"))
    else:
        print(ep.render("/home/claude/stickstudio/Step-back three sample v2.mp4"))

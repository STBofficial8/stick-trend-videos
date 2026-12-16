"""Day 1 test episode: 'Everyone's gone'. Third-person narrator, real-world scale, perspective alley."""
import math
import sys

sys.path.insert(0, "/home/claude/robots")

from cast import (H, PAL, PX_PER_M, STATIC_CROUCH, STATIC_SIT, STATIC_STAND, W, drone, milo, night_street,
                  src, static_bot, streetlamp)
import series as S
from series import Episode, cue, lerp, seg
from sets import (ALLEY_W, aM, alley, apt, billboards_wide, dumpster, junk_back, junk_front, phone_close,
                  text_c, title_card, van, vote_card)

LID = 0.55                      # the clue for Day 1's choice: the dumpster lid is propped open on a broken hinge

GY = 1380                       # street scenes: sidewalk line
M_ST = 185.0                    # street scenes: pixels per meter (Milo about 330 px tall)
S_ST = M_ST / PX_PER_M
D_C = (1560 - 1380) / 660       # alley: depth of the characters (their feet at y = 1380)
S_AL = aM(D_C) / PX_PER_M       # alley: character scale (about 0.8)


def walk(ph, amt=1.0):
    a = math.sin(ph) * amt
    return dict(th_f=90 - 24 * a, sh_f=90 - 6 * a + 18 * max(0, -a), th_b=90 + 24 * a,
                sh_b=90 + 6 * a + 18 * max(0, a), ua_f=90 + 20 * a, fa_f=80 + 20 * a,
                ua_b=90 - 20 * a, fa_b=80 - 20 * a)


STAND = dict(lean=-90, ua_b=96, fa_b=92, ua_f=84, fa_f=90, th_b=97, sh_b=93, th_f=83, sh_f=87, tilt=0)
CROUCH = dict(lean=-70, th_b=36, sh_b=122, th_f=26, sh_f=112, ua_f=40, fa_f=60, ua_b=64, fa_b=74, tilt=12)
SHIELD = dict(STAND, lean=-98, ua_b=165, fa_b=150, ua_f=60, fa_f=40, th_b=104, sh_b=96, th_f=72, sh_f=84)


def blend(p, q, t):
    keys = set(p) | set(q)
    return {k: lerp(p.get(k, STAND.get(k, 0)), q.get(k, STAND.get(k, 0)), t) for k in keys}


def steps(t0, t1, period=0.45):
    out, t = [], t0
    while t < t1:
        out.append((t, "step"))
        t += period
    return out


def at(d, across):
    return apt(d, across, 0)


# ---------- 0: cold open on the scariest frame, with the day title over it ----------
def _s6_time(lt):
    sc6 = SCENES[6]
    end = sc6["dur"] - 1.4
    return end - 0.6 + 0.1 * lt, sc6


def s0(c, lt, T):
    t6, sc6 = _s6_time(lt)
    keep = S._CUES
    S._CUES = sc6["cue_t"]
    s6(c, t6, sc6["dur"])
    S._CUES = keep


def s0_cam(lt, T):
    return lerp(1.0, 1.06, lt / T), 560, 1000      # wide enough to show the drone above them


def s0_overlay(c, lt, T):
    import cairocffi as cairo
    g = cairo.LinearGradient(0, 0, 0, 900)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.75)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
    c.rectangle(0, 0, W, 900)
    c.set_source(g)
    c.fill()
    s = 1.0 + 0.04 * (1 - min(1, lt / 0.5))
    c.save()
    c.translate(540, 400)
    c.scale(s, s)
    text_c(c, "DAY 1", 0, 0, "Anton", 230, "#FFFFFF", 1.0)
    text_c(c, "AFTER THE ROBOTS WON", 0, 110, "Archivo Black", 50, PAL["cyan"], 1.0, track=4)
    c.restore()


# ---------- 1: waking up in the van ----------
VAN_X = 30


def s1(c, lt, T):
    night_street(c, lt, GY)
    streetlamp(c, 1000, GY, lt, M=M_ST)
    tw = cue("When he woke")
    info = van(c, VAN_X, GY, M_ST, door=seg(lt, tw, tw + 0.9))
    dx0, dw, _ = info["door"]
    t_out = tw + 1.0
    if lt > t_out:
        u = seg(lt, t_out, t_out + 2.6)
        x = lerp(dx0 + dw / 2, 780, u)
        moving = 0 < u < 1
        look = (1, 0)
        if lt > cue("Not late night"):
            look = (1, 0) if int((lt - cue("Not late night")) / 1.2) % 2 else (1, -0.3)
        f = 1 if moving else (-1 if int(max(0, lt - cue("Not late night")) / 1.2) % 2 == 0 else 1)
        brows = "worried" if lt > cue("Empty quiet") else "neutral"
        milo(c, x, GY, s=S_ST, f=f, pose=walk((lt - t_out) * 7.5) if moving else STAND,
             face=dict(look=look, brows=brows, mouth="worried" if brows == "worried" else "flat"),
             lift=3 * abs(math.cos((lt - t_out) * 7.5)) if moving else 0)


def s1_cam(lt, T):
    return lerp(1.0, 1.1, seg(lt, 0, T)), 620, 1150


def s1_fx(T):
    tw = cue("When he woke")
    return [(tw, "door"), (tw + 0.9, "clunk")] + steps(tw + 1.1, tw + 3.5)


# ---------- 2: the empty street, then the phone ----------
def s2(c, lt, T):
    tp = cue("He checked his phone")
    if lt < tp:
        c.save()
        c.translate(lerp(0, -160, seg(lt, 0, tp)), 0)
        night_street(c, lt + 5, GY, seed=7)
        streetlamp(c, 260, GY, lt, M=M_ST)
        streetlamp(c, 1100, GY, lt + 1.3, M=M_ST)
        c.restore()
    else:
        shown = (lt - tp - 0.3) / 0.5
        g = seg(lt, T - 0.9, T - 0.6) * (1 - seg(lt, T - 0.25, T))
        phone_close(c, lt, shown, glitch=g)


def s2_cam(lt, T):
    tp = cue("He checked his phone")
    if lt < tp:
        return 1.05, 540, 1100
    return lerp(1.0, 1.08, seg(lt, tp, T)), 540, 980


def s2_fx(T):
    tp = cue("He checked his phone")
    return [(tp + 0.3 + 0.5 * i, "beep") for i in range(4)] + [(T - 0.9, "glitch")]


# ---------- 3: every billboard lights up ----------
def s3(c, lt, T):
    tl = cue("lit up")
    lit = [seg(lt, tl + 0.35 * i, tl + 0.35 * i + 0.35) for i in range(3)]
    lit = [1.0 if k >= 1 else (0.5 if k > 0 else 0) for k in lit]
    billboards_wide(c, lt, lit, GY, M=M_ST)
    th = cue("Of who")
    milo(c, 520, GY, s=S_ST, f=1, pose=dict(STAND, tilt=-16 if lt > tl else 0),
         face=dict(look=(0.3, -1 if lt > tl else 0), brows="worried" if lt > tl else "neutral",
                   mouth="o" if lt > th - 0.6 else "flat"))


def s3_cam(lt, T):
    u = seg(lt, cue("lit up"), T)
    return lerp(1.0, 1.16, u), 560, lerp(1150, 900, u)


def s3_fx(T):
    tl = cue("lit up")
    return [(tl + 0.35 * i, "flick") for i in range(3)] + [(cue("Relocation complete") - 0.7, "chime")]


# ---------- 4: something in the junk pile ----------
JUNK_D, STATIC_D, FRONT_D = 0.34, 0.31, 0.29


def s4(c, lt, T):
    tb, te = cue("blinking"), cue("hello")
    alley(c, lt)
    dumpster(c, 0.47, 0.15, lid=LID)
    junk_back(c, JUNK_D, 1.9)
    on = 0.0 if lt < tb else (1.0 if lt > tb + 0.5 or int(lt * 20) % 2 else 0.3)
    text = None
    if te <= lt < te + 2.2:
        text = "HELLO." if lt < cue("Error") else "ERROR."
    lift_head = seg(lt, cue("glad to see him"), cue("glad to see him") + 0.8)
    sx, sy = at(STATIC_D, 2.45)
    static_bot(c, sx, sy, s=aM(STATIC_D) / PX_PER_M, f=-1, look=(-0.6, -0.2 * lift_head), t=lt, text=text,
               pose=dict(STATIC_SIT, tilt=lerp(28, 4, lift_head)), screen_on=on)
    junk_front(c, FRONT_D, 2.0)
    ta = cue("pile of junk")
    mx_end = at(D_C, 1.1)[0]
    if lt < ta:
        u = seg(lt, 0.3, ta)
        x = lerp(-160, mx_end, u)
        moving = 0 < u < 1
        milo(c, x, 1380, s=S_AL, f=1, pose=walk(lt * 7.5) if moving else STAND, face=dict(look=(1, 0)),
             lift=3 * abs(math.cos(lt * 7.5)) if moving else 0)
    else:
        k = seg(lt, ta, ta + 0.7)
        glad = lt > cue("glad to see him")
        milo(c, mx_end, 1380, s=S_AL, f=1, pose=blend(STAND, CROUCH, k),
             face=dict(look=(1, 0.3), brows="neutral" if glad else "worried",
                       mouth="flat" if glad else ("o" if lt > tb else "worried")))


def s4_cam(lt, T):
    u = seg(lt, cue("blinking"), cue("blinking") + 2.5)
    return lerp(1.0, 1.3, u), lerp(540, 600, u), lerp(1060, 1150, u)


def s4_fx(T):
    return (steps(0.4, cue("pile of junk")) + [(cue("something clicked"), "clunk"), (cue("blinking"), "chirp_curious"),
                                              (cue("hello"), "chirp_hello"), (cue("Error"), "chirp_error")])


# ---------- 5: the crackle ----------
def s5(c, lt, T):
    tc, tl1, tl2, tk = cue("began to crackle"), cue("Then louder"), cue("And louder"), cue("didn't know")
    blue = seg(lt, tl2, T)
    alley(c, lt, blue=blue)
    dumpster(c, 0.47, 0.15, lid=LID)
    junk_back(c, JUNK_D, 2.1)
    crack = 0.0
    if lt > tc:
        crack = 0.35 + 0.3 * seg(lt, tl1, tl1 + 0.4) + 0.35 * seg(lt, tl2, tl2 + 0.4)
        crack *= 0.75 + 0.25 * abs(math.sin(lt * 17))
    up = seg(lt, 0.2, tc + 0.4)
    spose = blend(blend(STATIC_SIT, STATIC_CROUCH, min(1, up * 2)), STATIC_STAND, max(0, up * 2 - 1))
    sx, sy = at(D_C + 0.02, 2.4)
    static_bot(c, sx, sy, s=S_AL, f=-1, eyes="alert" if lt > tl1 else "normal",
               look=(0.6, -0.5) if lt > tl2 else (-0.6, -0.2), crackle=crack, t=lt, pose=spose)
    k = seg(lt, tk, tk + 0.8)
    mx = at(D_C, 1.0)[0]
    milo(c, mx, 1380, s=S_AL, f=1, pose=blend(CROUCH, dict(STAND, tilt=-6), k),
         face=dict(look=(1, -0.3 if k > 0.5 else 0.3), brows="worried" if lt > tl1 else "neutral",
                   mouth="worried" if lt > tl1 else "flat"))


def s5_cam(lt, T):
    return lerp(1.2, 1.34, seg(lt, 0, T)), 520, 1170


def s5_fx(T):
    return [(cue("began to crackle"), "crackle:1.0"), (cue("Then louder"), "crackle:1.4"),
            (cue("And louder"), "crackle:2.2"), (cue("And louder") + 0.4, "chirp_scared"),
            (cue("didn't know"), "hum:4.0")]


# ---------- 6: the drone comes down the alley (ends on a 3D shot) ----------
import cairocffi as _cairo

FR3D, N3D = "/home/claude/robots/3d/final/f_%04d.png", 105
_c3d = {}


def frame3d(i):
    i = max(1, min(N3D, i))
    if i not in _c3d:
        _c3d.clear()
        _c3d[i] = _cairo.ImageSurface.create_from_png(FR3D % i)
    return _c3d[i]


def t3d(T):
    return (T - 1.4) - N3D / 30.0


USE_3D = False      # the owner preferred the climax in 2D


def s6(c, lt, T):
    td, tbl, ts = cue("drifted into"), cue("blue light"), cue("straight for them")
    end = T - 1.4
    if USE_3D and lt >= t3d(T):
        return
    alley(c, lt, blue=1.0)
    dumpster(c, 0.47, 0.15, lid=LID)
    # drone: from the far end of the alley toward the camera, about 3.2 m up
    u = seg(lt, td - 0.4, tbl + 1.2)
    dd = lerp(1.02, 0.5, u)
    dx, dy = apt(dd, ALLEY_W / 2 + 0.2, 3.2)
    dsz = 0.8 * aM(dd) / 150
    beam, bgy = None, 1380
    if lt > tbl:
        v = seg(lt, tbl + 0.2, end)
        bd = lerp(0.8, D_C - 0.01, v)
        bx, bgy = apt(bd, lerp(2.0, 1.2, v), 0)
        beam = (bx, 1.4 * aM(bd))
    drone(c, dx, dy, s=dsz, t=lt, beam=beam, gy=bgy, beam_a=seg(lt, tbl, tbl + 0.4) if beam else 0)
    # Static hides behind Milo once the beam turns toward them
    hs = seg(lt, ts - 0.4, ts + 0.5)
    sx, sy = at(D_C + 0.03, lerp(2.4, 0.45, hs))
    crack = 0.8 + 0.2 * abs(math.sin(lt * 19))
    static_bot(c, sx, sy, s=S_AL, f=-1 if hs < 0.5 else 1, eyes="alert", look=(1, -0.4), crackle=crack, t=lt,
               pose=blend(STATIC_STAND, STATIC_CROUCH, hs))
    back = seg(lt, ts, end)
    pose = blend(dict(STAND, tilt=-6), SHIELD, seg(lt, ts - 0.3, ts + 0.5))
    mx = at(D_C, lerp(1.0, 0.8, back))[0]
    milo(c, mx, 1380, s=S_AL, f=1, pose=pose,
         face=dict(look=(1, 0.2), brows="scared", mouth="grit" if lt < end - 0.4 else "o"))
    if lt > end - 0.15:
        c.rectangle(-300, -300, W + 600, H + 600)
        src(c, PAL["beam"], 0.4 * seg(lt, end - 0.15, end + 0.1))
        c.fill()


def s6_overlay(c, lt, T):
    if USE_3D and t3d(T) <= lt < T - 0.9:
        c.set_source_surface(frame3d(int((lt - t3d(T)) * 30) + 1), 0, 0)
        c.paint()
        end = T - 1.4
        if lt > end - 0.15:
            c.rectangle(0, 0, W, H)
            src(c, PAL["beam"], 0.45 * seg(lt, end - 0.15, end + 0.1))
            c.fill()
    if lt > T - 0.9:
        c.rectangle(0, 0, W, H)
        src(c, "#000000")
        c.fill()


def s6_cam(lt, T):
    return lerp(1.0, 1.25, seg(lt, 0, T - 1.4)), 560, 1100


def s6_fx(T):
    td = cue("drifted into")
    return [(td - 0.4, f"hum:{T - td - 1.0:.2f}"), (cue("blue light"), "whoosh"),
            (cue("straight for them"), "riser"), (cue("straight for them") + 0.3, "chirp_scared"),
            (T - 0.9, "sting")]


# ---------- 7: vote ----------
def s7(c, lt, T):
    vote_card(c, lt)


N = "narr"
SCENES = [
    dict(draw=s0, camera=s0_cam, overlay=s0_overlay, min_dur=2.4, tension=0.8, captions=False, fade_in=0,
         sfx=lambda T: [(0.0, "hum:2.4"), (0.05, "sting")]),
    dict(lines=[dict(who=N, text="Day one. Milo fell asleep in his delivery van after a fourteen hour shift.", pause=0.55),
                dict(who=N, text="When he woke up, the city was quiet. Not late night quiet. Empty quiet.", pause=0.65),
                dict(who=N, text="The kind of quiet you can hear.")],
         cues=["When he woke", "Not late night", "Empty quiet"], draw=s1, camera=s1_cam, sfx=s1_fx, tension=0.15, tail=1.0),
    dict(lines=[dict(who=N, text="No cars. No sirens. No people.", pause=0.65),
                dict(who=N, text="He checked his phone. Every single app said the same thing.", pause=0.6),
                dict(who=N, text="Account deactivated.")],
         cues=["He checked his phone"], draw=s2, camera=s2_cam, sfx=s2_fx, tension=0.25, tail=1.1),
    dict(lines=[dict(who=N, text="Then every billboard on the street lit up at once.", pause=0.8),
                dict(who="halo", text="Relocation complete. Thank you for your cooperation.", pause=0.7),
                dict(who="milo", text="Relocation?... Of who?")],
         cues=["lit up", "Relocation complete", "Of who"], draw=s3, camera=s3_cam, sfx=s3_fx, tension=0.35, tail=1.0),
    dict(lines=[dict(who=N, text="Behind him, something clicked in the alley.", pause=0.55),
                dict(who=N, text="Under a pile of junk, a small robot was blinking.", pause=0.55),
                dict(who=N, text="Its screen said: hello. Error.", pause=0.65),
                dict(who=N, text="It was the only thing in the city that seemed glad to see him.")],
         cues=["something clicked", "pile of junk", "blinking", "hello", "Error", "glad to see him"], draw=s4,
         camera=s4_cam, sfx=s4_fx, tension=0.3, tail=0.9),
    dict(lines=[dict(who=N, text="Then its antenna began to crackle. Quiet at first. Then louder. And louder.", pause=0.65),
                dict(who=N, text="Milo didn't know what that sound meant yet.", pause=0.55),
                dict(who=N, text="He would learn.")],
         cues=["began to crackle", "Then louder", "And louder", "didn't know"], draw=s5, camera=s5_cam, sfx=s5_fx,
         tension=0.6, tail=1.0),
    dict(lines=[dict(who=N, text="A drone drifted into the alley. No sound. Just a blue light, sweeping the ground.", pause=0.6),
                dict(who=N, text="Coming straight for them.")],
         cues=["drifted into", "blue light", "straight for them"], draw=s6, overlay=s6_overlay, camera=s6_cam,
         sfx=s6_fx, tension=1.0, tail=3.2, quiet_end=1.4),
    dict(lines=[dict(who=N, text="Do they hide in the dumpster, or run back to the van?", pause=0.6),
                dict(who=N, text="Comment A or B. Then find your answer on our profile.")],
         draw=s7, sfx=lambda T: [(0.2, "chime"), (1.4, "chirp_curious")], tension=0.2, captions=False, tail=1.2, fade_in=0.5),
]

if __name__ == "__main__":
    ep = Episode("/home/claude/robots/work01", SCENES)
    print("total", round(ep.total, 2), [(round(s["start"], 1), round(s["dur"], 1)) for s in ep.scenes])
    if sys.argv[1:] == ["stills"]:
        ts = []
        for s in ep.scenes:
            ts += [s["start"] + s["dur"] * f for f in (0.3, 0.6, 0.9)]
        ep.stills(ts, "/home/claude/robots/work01/still")
    else:
        print(ep.render("/home/claude/robots/out/Day 1 test v5.mp4"))

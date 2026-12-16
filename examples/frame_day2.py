"""Style frames for the Day 2 locations: van interior, storefront, aisle front windows, dumpster inside, dome inside."""
import math
import sys
sys.path.insert(0, "/home/claude/robots")
import cairocffi as cairo
from cast import PX_PER_M, PAL, W, H, milo, static_bot, STATIC_STAND, STATIC_SIT, STATIC_CROUCH, drone
from locations import (STORE, VANP, DUMP, SEAT, grocery_aisle, shelf_bot, storefront, van_inside, dumpster_inside,
                       dome_inside, dump_gap_rect)
from ep01 import STAND, CROUCH, blend
sys.path.insert(0, "/home/claude/robots/examples")
from frame_store import caption

OUT = "/home/claude/robots/work02"
MILO_LEGS_OUT = dict(lean=-100, th_b=4, sh_b=8, th_f=-2, sh_f=4, ua_f=100, fa_f=-15, ua_b=96, fa_b=-5, tilt=8)
KNEEL = dict(lean=-80, th_b=14, sh_b=172, th_f=8, sh_f=168, ua_f=60, fa_f=20, ua_b=70, fa_b=40, tilt=6)


def surf():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    return s, cairo.Context(s)


def van_frame(t=1.0):
    s, c = surf()
    P = VANP
    van_inside(c, t)
    d = 0.72
    x, y = P.pt(d, 1.4, 0)
    static_bot(c, x, y, s=P.M(d) / PX_PER_M, f=-1, look=(-0.5, 0), t=t, text="?", pose=dict(STATIC_SIT, tilt=6, lean=-104))
    d = 0.62
    x, y = P.pt(d, 0.3, 0)
    milo(c, x, y, s=P.M(d) / PX_PER_M, f=1, pose=MILO_LEGS_OUT, face=dict(look=(1, 0.2), brows="worried", mouth="worried"))
    caption(c, "By morning, Milo was starving.", "#FFFFFF")
    s.write_to_png(f"{OUT}/f_van.png")


def store_frame(t=1.0):
    s, c = surf()
    M = 185.0
    storefront(c, t, doors=0.7, lights=1.0)
    milo(c, 430, 1380, s=M / PX_PER_M, f=1, pose=STAND, face=dict(look=(1, -0.3), brows="worried", mouth="flat"))
    static_bot(c, 250, 1380, s=M / PX_PER_M, f=1, look=(0.6, -0.3), t=t)
    caption(c, "There was just nobody inside.", "#FFFFFF")
    s.write_to_png(f"{OUT}/f_storefront.png")


def front_frame(t=1.0):
    s, c = surf()
    P = STORE

    def outside(c, x0, y0, x1, y1):
        drone(c, 520, y0 + (y1 - y0) * 0.35, s=0.55, t=t, beam=(560, 90), gy=y1, beam_a=0.7)
    grocery_aisle(c, t, far="front", outside=outside)
    d = 0.2
    sx, sy = P.pt(d, 1.75, 0)
    static_bot(c, sx, sy, s=P.M(d) / PX_PER_M, f=-1, eyes="alert", look=(0, -0.6), crackle=0.9, t=t, pose=STATIC_STAND)
    d = 0.14
    mx, my = P.pt(d, 0.8, 0)
    milo(c, mx, my, s=P.M(d) / PX_PER_M, f=1, pose=CROUCH, face=dict(look=(1, -0.6), brows="scared", mouth="grit"))
    caption(c, "a drone slid past the window.", "#FFFFFF")
    s.write_to_png(f"{OUT}/f_front.png")


def shelfbot_frame(t=1.0, turn=1.0, name="f_bot"):
    s, c = surf()
    P = STORE
    grocery_aisle(c, t)
    bx, by = P.pt(0.5, 2.4, 0)
    shelf_bot(c, bx, by, P.M(0.5), t=t, f=1, arm=0.3, turn=turn)
    d = 0.12
    sx, sy = P.pt(d, 1.75, 0)
    info = static_bot(c, sx, sy, s=P.M(d) / PX_PER_M, f=-1, eyes="happy", look=(-0.3, 0), t=t,
                      pose=dict(STATIC_STAND, ua_f=20, fa_f=0))
    from ep02b import cereal_box
    cereal_box(c, *info["hand"], P.M(d))
    d = 0.08
    mx, my = P.pt(d, 0.75, 0)
    milo(c, mx, my, s=P.M(d) / PX_PER_M, f=1, pose=STAND, face=dict(look=(1, 0), brows="neutral", mouth="smile"))
    caption(c, "Thanks, buddy.", "#FFC08A")
    s.write_to_png(f"{OUT}/{name}.png")


def dump_frame(t=1.0, gap=0.25, eye=0.0, beam=None, name="f_dump"):
    s, c = surf()
    P = DUMP
    dumpster_inside(c, t, gap=gap, eye=eye, beam=beam, beam_a=1.0 if beam is not None else 0.0)
    d = 0.6
    sx, sy = P.pt(d, 1.4, 0)
    static_bot(c, sx, sy, s=P.M(d) / PX_PER_M, f=-1, eyes="alert", look=(-0.2, -1), crackle=0.6, t=t,
               pose=dict(STATIC_CROUCH, lean=-80, th_b=14, sh_b=172, th_f=8, sh_f=168), text="ERROR." if eye > 0.5 else None)
    d = 0.55
    mx, my = P.pt(d, 0.45, 0)
    milo(c, mx, my, s=P.M(d) / PX_PER_M, f=1, pose=KNEEL, face=dict(look=(0.6, -1), brows="scared", mouth="o"))
    caption(c, "It looked inside.", "#FFFFFF")
    s.write_to_png(f"{OUT}/{name}.png")


def dome_frame(t=1.0):
    s, c = surf()
    seats = dome_inside(c, t, empty_seat=(0, 3))
    x, gy, M = seats[(0, 3)]
    milo(c, x, gy, s=M / PX_PER_M, f=1, pose=SEAT, face=dict(look=(0.5, 0.6), brows="worried", mouth="flat", blink=0.0))
    caption(c, "He sat down with them.", "#FFFFFF")
    s.write_to_png(f"{OUT}/f_dome.png")


if __name__ == "__main__":
    van_frame()
    store_frame()
    front_frame()
    shelfbot_frame()
    shelfbot_frame(turn=0.0, name="f_bot0")
    dump_frame(beam=0.5, name="f_dump_beam")
    dump_frame(eye=1.0, name="f_dump_eye")
    dome_frame()

import sys, math
sys.path.insert(0, "/home/claude/robots")
import cairocffi as cairo
from cast import PX_PER_M, PAL, W, H, milo, static_bot, STATIC_STAND, font, rr, src
from locations import STORE, grocery_aisle, shelf_bot
from ep01 import STAND, CROUCH, blend

def caption(c, text, col):
    font(c, "Archivo Black", 46)
    e = c.text_extents(text)
    rr(c, W / 2 - e[4] / 2 - 26, 1490 - 56, e[4] + 52, 80, 16)
    src(c, "#000000", 0.55); c.fill()
    src(c, col); c.move_to(W / 2 - e[4] / 2, 1490); c.show_text(text)

def frame(path, t=1.0, cap=True):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    P = STORE
    grocery_aisle(c, t)
    # shelf robot restocking the right shelf, far down the aisle
    bx, by = P.pt(0.58, 2.45, 0)
    shelf_bot(c, bx, by, P.M(0.58), t=t, f=1, arm=0.8)
    # Milo crouched, reaching into the left shelf
    d = 0.3
    mx, my = P.pt(d, 0.85, 0)
    milo(c, mx, my, s=P.M(d) / PX_PER_M, f=-1, pose=blend(CROUCH, dict(ua_f=150, fa_f=170), 0.6),
         face=dict(look=(1, 0), brows="worried", mouth="flat"))
    # Static behind him, watching the robot, antenna starting to crackle
    d = 0.16
    sx, sy = P.pt(d, 1.55, 0)
    static_bot(c, sx, sy, s=P.M(d) / PX_PER_M, f=1, eyes="alert", look=(0.4, -0.3), crackle=0.5, t=t,
               pose=STATIC_STAND)
    if cap:
        caption(c, "Customer detected in aisle six.", PAL["cyan"])
    surf.write_to_png(path)

if __name__ == "__main__":
    import os; os.makedirs("/home/claude/robots/work", exist_ok=True)
    frame("/home/claude/robots/work/store_frame.png")

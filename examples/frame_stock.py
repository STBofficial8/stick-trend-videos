import sys
sys.path.insert(0, "/home/claude/robots")
import cairocffi as cairo
from cast import PX_PER_M, PAL, W, H, milo, static_bot, STATIC_STAND
from locations import STOCK, stockroom
from ep01 import STAND, blend
sys.path.insert(0, "/home/claude/robots/examples")
from frame_store import caption

def frame(path, t=2.0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    P = STOCK
    stockroom(c, t)
    d = 0.1
    sx, sy = P.pt(d, 3.1, 0)
    static_bot(c, sx, sy, s=P.M(d) / PX_PER_M, f=1, eyes="normal", look=(0.2, -0.4), crackle=0.0, t=t, pose=STATIC_STAND)
    d = 0.06
    mx, my = P.pt(d, 2.0, 0)
    milo(c, mx, my, s=P.M(d) / PX_PER_M, f=-1, pose=dict(STAND, tilt=-4),
         face=dict(look=(-1, -0.2), brows="worried", mouth="flat"))
    caption(c, "Up to the roof, or out through the dock?", "#FFFFFF")
    surf.write_to_png(path)

if __name__ == "__main__":
    import os; os.makedirs("/home/claude/robots/work", exist_ok=True)
    frame("/home/claude/robots/work/stock_frame.png")

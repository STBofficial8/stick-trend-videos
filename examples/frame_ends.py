import sys
sys.path.insert(0, "/home/claude/robots")
import cairocffi as cairo
from cast import PX_PER_M, PAL, W, H, milo, static_bot, STATIC_SIT, drone
from locations import comfort_dome, junkyard
from ep01 import STAND, walk, blend
sys.path.insert(0, "/home/claude/robots/examples")
from frame_store import caption

def dome_frame(path, t=1.0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    comfort_dome(c, t)
    # Milo walking up the road between two drones, small against the dome
    s = 0.32
    milo(c, 540, 1400, s=s, f=1, pose=blend(STAND, walk(t * 6, 0.5), 1.0), face=dict(look=(1, -0.2), brows="scared", mouth="flat"))
    for dx, dy in ((-120, 1300), (120, 1300)):
        drone(c, 540 + dx, dy - 130, s=0.6, t=t + dx, beam=(540, 130), gy=1400, beam_a=0.35)
    caption(c, "Milo was taken to the dome.", "#FFFFFF")
    surf.write_to_png(path)

def yard_frame(path, t=1.0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    junkyard(c, t)
    static_bot(c, 470, 1352, s=0.9, f=1, eyes="sad", look=(-0.3, 0.4), crackle=0.0, t=t, pose=STATIC_SIT, text="HELLO.")
    from locations import _dead_screen_head
    from cast import src
    _dead_screen_head(c, 700, 1370, 260, 0.35, "#7E8A95")
    _dead_screen_head(c, 300, 1395, 240, -0.5, "#AEB9C4")
    c.rectangle(520, 1360, 150, 70); src(c, "#2E3D4B"); c.fill()
    caption(c, "Its screen kept saying hello.", "#FFFFFF")
    surf.write_to_png(path)

if __name__ == "__main__":
    import os; os.makedirs("/home/claude/robots/work", exist_ok=True)
    dome_frame("/home/claude/robots/work/dome_frame.png")
    yard_frame("/home/claude/robots/work/yard_frame.png")

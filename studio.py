"""Episode engine: narration (espeak-ng), timeline, captions, original beat + sound effects,
per-scene encoding and final mux. Episodes supply scenes that draw with stickstudio helpers."""
import math
import os
import random
import subprocess
import wave

import cairocffi as cairo
import numpy as np

from stickstudio import (FLOOR_Y, H, STYLES, W, chip, figure, ink_circle, ink_lines, rgb,
                         rounded, set_font, title, wrap)

FPS = 30
SR = 24000                 # the narrator model's native rate; the final mix is resampled to 44.1 kHz
VOICE = "am_puck"          # channel narrator (natural voice, Kokoro-82M, Apache-2.0)
VOICE_SPEED = 1.2
MODEL_DIR = os.environ.get("KOKORO_DIR", "/home/claude/tts")   # kokoro.onnx + voices.bin
MIN_TOTAL = 62.0          # TikTok Creator Rewards counts videos over 1 minute
SPEECH_LEAD = 0.25        # seconds of picture before the narrator starts each scene
SPEECH_TAIL = 0.55


# ---------- motion helpers for episodes ----------

def lerp(a, b, t):
    return a + (b - a) * t


def clamp(t):
    return max(0.0, min(1.0, t))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def seg(lt, t0, t1):
    """0..1 progress of lt through [t0, t1], eased."""
    return ease((lt - t0) / max(1e-6, t1 - t0))


def mix(p, q, t):
    return {k: lerp(p[k], q[k], t) for k in p}


def mirror(pose):
    """Poses are written facing right; mirror for a figure facing left."""
    return {k: 180 - v for k, v in pose.items()}


def ground_hip(pose, s=0.9, leg=125):
    def dy(a):
        return leg * s * math.sin(math.radians(a))
    return FLOOR_Y - max(dy(pose["th_l"]) + dy(pose["sh_l"]), dy(pose["th_r"]) + dy(pose["sh_r"])) - 4


def pop_scale(lt, t0, dur=0.32):
    """Overshoot pop-in: 0 before t0, ~1.12 peak, settles at 1."""
    u = (lt - t0) / dur
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    c = 1.7
    u -= 1
    return 1 + (c + 1) * u ** 3 + c * u ** 2


def actor(ctx, st, x, pose, face, rng, lift=0.0, s=0.9, draw=True):
    p = pose if face > 0 else mirror(pose)
    return figure(ctx, st, (x, ground_hip(pose, s) - lift), p, face, rng, s=s, draw=draw)


def pop_text(ctx, text, cx, cy, size, scale, fill="#FFFFFF", stroke="#111111", font=("Anton", False), angle=0):
    if scale <= 0.01:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(math.radians(angle))
    ctx.scale(scale, scale)
    set_font(ctx, font, size)
    ext = ctx.text_extents(text)
    ctx.move_to(-ext[4] / 2, ext[3] / 2 - (ext[3] + ext[1]))
    ctx.text_path(text)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*rgb(stroke))
    ctx.set_line_width(size * 0.14)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*rgb(fill))
    ctx.fill()
    ctx.restore()


def sticker(ctx, lines, cx, cy, scale, bg="#FFD23F", fg="#111111", size=72, angle=-4):
    if scale <= 0.01:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(math.radians(angle))
    ctx.scale(scale, scale)
    set_font(ctx, ("Anton", False), size)
    widths = [ctx.text_extents(l)[4] for l in lines]
    lh = size * 1.08
    bw, bh = max(widths) + 70, lh * len(lines) + 46
    ctx.set_source_rgba(*rgb("#111111"))
    rounded(ctx, -bw / 2 + 10, -bh / 2 + 12, bw, bh, 26)
    ctx.fill()
    ctx.set_source_rgba(*rgb(bg))
    rounded(ctx, -bw / 2, -bh / 2, bw, bh, 26)
    ctx.fill()
    ctx.set_source_rgba(*rgb("#111111"))
    ctx.set_line_width(8)
    rounded(ctx, -bw / 2, -bh / 2, bw, bh, 26)
    ctx.stroke()
    ctx.set_source_rgba(*rgb(fg))
    for i, (l, w) in enumerate(zip(lines, widths)):
        ctx.move_to(-w / 2, -bh / 2 + 23 + size * 0.92 + i * lh)
        ctx.show_text(l)
    ctx.restore()


def double_arrow(ctx, st, x0, x1, y, rng, prog=1.0):
    if prog <= 0:
        return
    mid = (x0 + x1) / 2
    half = (x1 - x0) / 2 * prog
    a, b = mid - half, mid + half
    ink_lines(ctx, st, [[(a, y), (b, y)], [(a + 34, y - 26), (a, y), (a + 34, y + 26)],
                        [(b - 34, y - 26), (b, y), (b - 34, y + 26)]], rng, width=13)


# ---------- narration cues ----------
# A scene may list "cues": phrases from its narration. Their spoken times are worked out from the voice
# track, and cue("phrase") returns that time (seconds into the scene) inside draw() and sfx().
_CUES = {}


def cue(phrase, default=0.0):
    return _CUES.get(phrase, default)


# ---------- narration ----------

_KOKORO = None


def tts(text, path):
    """Natural narration with Kokoro. Cached by text, voice and speed so re-runs don't re-synthesize."""
    import hashlib
    import soundfile as sf
    key = hashlib.sha1(f"{VOICE}|{VOICE_SPEED}|{text}".encode()).hexdigest()[:12]
    cache = f"{path[:-4]}_{key}.wav"
    if os.path.exists(cache):
        data, _ = sf.read(cache, dtype="float32")
        return data
    global _KOKORO
    if _KOKORO is None:
        from kokoro_onnx import Kokoro
        _KOKORO = Kokoro(os.path.join(MODEL_DIR, "kokoro.onnx"), os.path.join(MODEL_DIR, "voices.bin"))
    data, sr = _KOKORO.create(text, voice=VOICE, speed=VOICE_SPEED, lang="en-us")
    data = np.asarray(data, dtype=np.float32)
    if sr != SR:
        x = np.arange(int(len(data) * SR / sr)) * sr / SR
        data = np.interp(x, np.arange(len(data)), data).astype(np.float32)
    nz = np.where(np.abs(data) > 0.01)[0]
    if len(nz):
        data = data[max(0, nz[0] - 200): nz[-1] + 800]
    sf.write(cache, data, SR)
    return data


def caption_chunks(text, max_words=5):
    """Split at sentence and clause breaks, then into balanced chunks of <= max_words."""
    import re
    clauses = [c.strip() for c in re.findall(r"[^.,?!;:]+[.,?!;:]*", text) if c.strip()]
    out = []
    for c in clauses:
        words = c.split()
        n = max(1, math.ceil(len(words) / max_words))
        size = math.ceil(len(words) / n)
        out += [" ".join(words[i:i + size]) for i in range(0, len(words), size)]
    # glue one-word leftovers onto the previous chunk
    merged = []
    for c in out:
        if merged and len(c.split()) == 1 and len(merged[-1].split()) < max_words + 1:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


# ---------- synthesized audio (all original) ----------

def env(n, attack=0.002, decay=0.15):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def kick():
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.12)


def tok():
    """Woodblock-style backbeat: pure tones, no noise."""
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    return (0.7 * np.sin(2 * np.pi * 820 * t) + 0.5 * np.sin(2 * np.pi * 1230 * t)) * env(n, 0.0008, 0.025)


def pluck(freqs, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t) for f in freqs) / len(freqs)
    return s * env(n, 0.003, dur * 0.35)


def bass_note(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(4 * np.pi * freq * t)
    return s * env(n, 0.005, dur * 0.6)


def beat(total, bpm=100, seed=3):
    """Bouncy original loop: kick, woodblock backbeat, offbeat chord plucks, bass. No noise sounds."""
    out = np.zeros(int((total + 1) * SR))
    step = 60 / bpm / 2                        # eighth notes
    roots = [110.0, 110.0, 130.81, 98.0]       # A2 A2 C3 G2, one per bar
    chords = [[220.0, 261.63, 329.63], [220.0, 261.63, 329.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    k, tk = kick(), tok()
    i = 0
    while i * step < total:
        t0 = int(i * step * SR)
        pos, bar = i % 8, (i // 8) % 4
        parts = []
        if pos in (0, 3, 4):
            parts.append((k, 1.0))
        if pos in (2, 6):
            parts.append((tk, 0.5))
        if pos in (1, 5, 7):
            parts.append((pluck(chords[bar]), 0.32))
        if pos == 0:
            parts.append((bass_note(roots[bar] / 2, step * 7), 0.55))
        for s, g in parts:
            e = min(len(out), t0 + len(s))
            out[t0:e] += g * s[:e - t0]
        i += 1
    fade = int(1.0 * SR)
    end = int(total * SR)
    out[end - fade:end] *= np.linspace(1, 0, fade)
    out[end:] = 0
    return out


def glide(f0, f1, dur, decay=None, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 18 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return s * (env(n, 0.004, decay) if decay else np.sin(np.linspace(0, np.pi, n)) ** 2)


def sfx(kind, rng=None):
    """All sound effects are synthesized tones (no recorded or noise sounds)."""
    if kind == "thump":                       # ball bounce / landing
        n = int(0.16 * SR)
        t = np.arange(n) / SR
        return np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 40)) * t) * env(n, 0.001, 0.05)
    if kind == "pop":
        return glide(500, 1400, 0.11, decay=0.03)
    if kind == "whoosh":                      # quick tonal swoop
        return 0.6 * glide(900, 260, 0.3, vib=0.04)
    if kind == "rise":                        # build-up before a big moment
        return 0.45 * glide(300, 1200, 0.7, vib=0.02)
    if kind == "swish":                       # ball through the net
        return 0.7 * glide(2200, 700, 0.22, decay=0.08)
    if kind == "ding":
        n = int(0.6 * SR)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 1320 * t) + 0.5 * np.sin(2 * np.pi * 1980 * t)) * env(n, 0.002, 0.18) * 0.6
    if kind == "tada":                        # little win arpeggio
        out = np.zeros(int(0.7 * SR))
        for j, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
            s = pluck([f], 0.4) * 0.8
            a = int(j * 0.07 * SR)
            out[a:a + len(s)] += s[:len(out) - a]
        return out
    if kind == "boing":
        return 0.6 * glide(180, 520, 0.25, decay=0.12, vib=0.15)
    raise ValueError(kind)


# ---------- episode ----------

class Episode:
    """scenes: list of dicts with
         narration: str
         draw(ctx, st, lt, T, rng): draws actors/props (background, title, captions are automatic)
         min_dur: optional minimum seconds
         sfx(T): optional -> list of (local_time, kind)"""

    def __init__(self, workdir, bg, trend, title_text, scenes, style="pop"):
        self.dir = workdir
        os.makedirs(workdir, exist_ok=True)
        self.st = dict(STYLES[style], bg=bg)
        self.trend, self.title, self.scenes = trend, title_text, scenes
        self._layers()
        self._narrate()

    # static layers drawn once
    def _layers(self):
        self.base = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(self.base)
        c.set_source_rgba(*rgb(self.st["bg"]))
        c.paint()
        self.top = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(self.top)
        chip(c, self.st, "TODAY'S TREND · " + self.trend.upper(), 215)
        title(c, self.st, self.title, 250)

    def _narrate(self):
        t = 0.0
        for i, sc in enumerate(self.scenes):
            sc["voice"] = tts(sc["narration"], os.path.join(self.dir, f"v{i}.wav"))
            sc["speech"] = len(sc["voice"]) / SR
            sc["dur"] = max(sc.get("min_dur", 0), SPEECH_LEAD + sc["speech"] + SPEECH_TAIL)
            sc["start"] = t
            t += sc["dur"]
        if t < MIN_TOTAL:
            self.scenes[-1]["dur"] += MIN_TOTAL - t
            t = MIN_TOTAL
        self.total = t
        for sc in self.scenes:   # word cues: time of each listed phrase, proportional to characters spoken
            text, low = sc["narration"], sc["narration"].lower()
            sc["cue_t"] = {}
            for ph in sc.get("cues", []):
                i = low.find(ph.lower())
                if i < 0:
                    raise ValueError(f"cue not in narration: {ph!r}")
                sc["cue_t"][ph] = SPEECH_LEAD + sc["speech"] * i / len(text)
        for sc in self.scenes:   # caption timing proportional to characters spoken
            chunks = caption_chunks(sc["narration"])
            total_chars = sum(len(c) for c in chunks)
            ct, timed = SPEECH_LEAD, []
            for c in chunks:
                d = sc["speech"] * len(c) / total_chars
                timed.append((ct, ct + d, c))
                ct += d
            sc["captions"] = timed

    def frames(self):
        return int(round(self.total * FPS))

    def _caption(self, ctx, sc, lt):
        cur = None
        for a, b, c in sc["captions"]:
            if a - 0.05 <= lt < b + 0.15:
                cur = (a, c)
        if cur is None and sc["captions"] and lt >= sc["captions"][-1][0]:
            cur = (sc["captions"][-1][0], sc["captions"][-1][2])
        if not cur:
            return
        a, text = cur
        s = pop_scale(lt, a - 0.05, 0.22)
        if s <= 0.01:
            return
        st = self.st
        set_font(ctx, st["sub_font"], st["sub_size"])
        lines = wrap(ctx, text, 860)
        lh = st["sub_size"] * 1.3
        ctx.save()
        ctx.translate(W / 2, 1372 + len(lines) * lh / 2)
        ctx.scale(s, s)
        ctx.translate(-W / 2, -(1372 + len(lines) * lh / 2))
        for i, line in enumerate(lines):
            tw = ctx.text_extents(line)[4]
            x, y = (W - tw) / 2, 1372 + st["sub_size"] + i * lh
            ctx.set_source_rgba(*rgb(st["sub_box"]))
            rounded(ctx, x - 20, y - st["sub_size"] * 0.95, tw + 40, st["sub_size"] * 1.28, 14)
            ctx.fill()
            ctx.set_source_rgba(*rgb(st["sub_text"]))
            ctx.move_to(x, y)
            ctx.show_text(line)
        ctx.restore()

    def draw(self, surf, t):
        ctx = cairo.Context(surf)
        ctx.set_source_surface(self.base, 0, 0)
        ctx.paint()
        sc = next(s for s in reversed(self.scenes) if s["start"] <= t + 1e-9)
        lt = t - sc["start"]
        rng = random.Random(11)
        global _CUES
        _CUES = sc["cue_t"]
        amp = sc["shake"](lt, sc["dur"]) if sc.get("shake") else 0.0
        if amp > 0.5:
            ctx.save()
            ctx.translate(W / 2 + amp * math.sin(t * 91), H / 2 + amp * math.cos(t * 77))
            ctx.scale(1.03, 1.03)
            ctx.translate(-W / 2, -H / 2)
        sc["draw"](ctx, self.st, lt, sc["dur"], rng)
        if amp > 0.5:
            ctx.restore()
        # title pops in at the very start, then stays
        s = 1.0 if t > 0.5 else pop_scale(t, 0.05, 0.35)
        if s > 0.01:
            ctx.save()
            ctx.translate(W / 2, 360)
            ctx.scale(s, s)
            ctx.translate(-W / 2, -360)
            ctx.set_source_surface(self.top, 0, 0)
            ctx.paint()
            ctx.restore()
        self._caption(ctx, sc, lt)

    def stills(self, times, prefix):
        out = []
        for t in times:
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            self.draw(surf, t)
            p = f"{prefix}_{t:05.2f}.png"
            surf.write_to_png(p)
            out.append(p)
        return out

    def render(self, out_path):
        parts = []
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        f0 = 0
        for i, sc in enumerate(self.scenes):
            f1 = int(round((sc["start"] + sc["dur"]) * FPS))
            tmp = os.path.join(self.dir, f"_scene{i}.tmp.mp4")
            final = os.path.join(self.dir, f"scene{i}.mp4")
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                                  "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                                  "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp],
                                 stdin=subprocess.PIPE)
            for f in range(f0, f1):
                self.draw(surf, f / FPS)
                surf.flush()
                p.stdin.write(bytes(surf.get_data()))
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError(f"scene {i} encode failed")
            os.replace(tmp, final)
            parts.append(final)
            f0 = f1
        lst = os.path.join(self.dir, "parts.txt")
        with open(lst, "w") as fh:
            fh.writelines(f"file '{p}'\n" for p in parts)
        silent = os.path.join(self.dir, "video_silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", silent], check=True)
        wav = self.mix_audio(os.path.join(self.dir, "mix.wav"))
        tmp = out_path[:-4] + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v",
                        "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100",
                        "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, out_path)
        return out_path

    def mix_audio(self, path):
        rng = None
        n = int((self.total + 0.5) * SR)
        voice = np.zeros(n)
        fx = np.zeros(n)
        for sc in self.scenes:
            a = int((sc["start"] + SPEECH_LEAD) * SR)
            v = sc["voice"]
            v = v / (np.abs(v).max() + 1e-9) * 0.9
            voice[a:a + len(v)] += v[:n - a]
            global _CUES
            _CUES = sc["cue_t"]
            for lt, kind in sc.get("sfx", lambda T: [])(sc["dur"]):
                s = sfx(kind, rng)
                b = int((sc["start"] + lt) * SR)
                e = min(n, b + len(s))
                fx[b:e] += 0.5 * s[:e - b]
        b = beat(self.total)[:n]
        music = np.zeros(n)
        music[:len(b)] = b
        # duck the beat while the narrator talks
        vol = np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(SR // 5) / (SR // 5), mode="same")
        music *= 0.14 * (1 - 0.6 * np.clip(vol * 3, 0, 1))
        mixd = voice + fx + music
        mixd /= max(1.0, np.abs(mixd).max() / 0.95)
        pcm = (np.clip(mixd, -1, 1) * 32767).astype(np.int16)
        with wave.open(path, "w") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        return path

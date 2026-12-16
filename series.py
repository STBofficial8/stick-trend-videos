"""Episode engine for 'After the Robots Won'.

A scene is a dict:
  lines:    [ {"who": "milo"|"halo", "text": "...", "pause": 0.5}, ... ]   spoken in order
  cues:     phrases from the lines; cue("phrase") gives their time (seconds into the scene)
  draw:     draw(c, lt, T)  -> draws the world (camera already applied)
  overlay:  overlay(c, lt, T) -> drawn after the camera, before captions (optional)
  camera:   camera(lt, T) -> (zoom, cx, cy)   (optional; default no move)
  sfx:      sfx(T) -> [(t, kind), ...]       (optional)
  tension:  0..1 heartbeat level for the scene;  quiet_end: seconds of dead silence before the cut
  min_dur, tail: timing controls; captions: False to hide captions for the scene
"""
import hashlib
import math
import os
import random
import re
import subprocess
import wave

import cairocffi as cairo
import numpy as np

from cast import PAL, W, H, font, rr, src

FPS = 30
SR = 24000
# Voices chosen by the owner on Dec 15, 2026: narrator = warm blend (option 2), Milo = deeper, calmer blend (option D).
# Each line is voiced in one pass so the intonation flows, then the model's sentence-end silences are stretched.
NARR_CHAIN = ("highpass=f=70,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1.4:g=-1.5,deesser=i=0.3,"
              "highshelf=f=7500:g=-2.5,acompressor=threshold=-22dB:ratio=2:attack=8:release=120,"
              "aecho=1.0:0.9:14|27:0.09|0.05")
WARM_CHAIN = ("highpass=f=80,equalizer=f=160:t=q:w=1:g=2,equalizer=f=2800:t=q:w=1.5:g=-2,deesser=i=0.4,"
              "highshelf=f=6500:g=-3.5,acompressor=threshold=-20dB:ratio=2.5:attack=6:release=100,"
              "volume=2,asoftclip=type=tanh,volume=0.5")
VOICES = {
    "narr": dict(mix={"am_liam": 0.45, "am_michael": 0.55}, speed=1.05, chain=NARR_CHAIN, gap=0.75),
    "milo": dict(mix={"am_michael": 0.6, "am_fenrir": 0.4}, speed=0.97, chain=WARM_CHAIN, gap=0.5),
    "halo": dict(mix={"af_nicole": 1.0}, speed=0.92, chain=None, gap=0.6),
}
SENT_GAP = 0.75           # silence between sentences inside a narrator line (the owner asked for long pauses)
MODEL_DIR = os.environ.get("KOKORO_DIR", "/home/claude/tts")
MODEL_FILE = "kokoro-v1.0.onnx"     # full-quality model (the int8 one sounded metallic)
LEAD, LINE_GAP, TAIL = 0.4, 0.6, 1.0
CAP_Y = 1490

_CUES = {}


def cue(phrase, default=0.0):
    return _CUES.get(phrase, default)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(t):
    return max(0.0, min(1.0, t))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def seg(lt, t0, t1):
    return ease((lt - t0) / max(1e-6, t1 - t0))


def mixp(p, q, t):
    return {k: lerp(p[k], q.get(k, p[k]), t) for k in p}


# ---------------- voices ----------------
_K = None


def _kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(MODEL_DIR, MODEL_FILE), os.path.join(MODEL_DIR, "voices.bin"))
    return _K


def sentences(text):
    return [x.strip() for x in re.findall(r"[^.?!]+[.?!]+|[^.?!]+$", text) if x.strip()]


def _style(mix):
    k = _kokoro()
    return sum(w * k.get_voice_style(v) for v, w in mix.items()).astype(np.float32)


def _line(text, cfg, gap):
    """Voice a whole line in one pass, then stretch the sentence-end silences to `gap`.
    Returns audio and [(sentence, start, dur)]."""
    k = _kokoro()
    style = _style(cfg["mix"])
    sents = sentences(text)
    need = len(sents) - 1
    a, _ = k.create(text, voice=style, speed=cfg["speed"], lang="en-us")
    a = np.asarray(a, np.float32)
    hop = int(0.01 * SR)
    rms = np.sqrt(np.convolve(a ** 2, np.ones(hop) / hop, mode="same"))[::hop]
    quiet = rms < 0.012
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if i > 5 and j < len(quiet) - 5 and (j - i) >= 4:
                runs.append((i, j))
            i = j
        else:
            i += 1
    # pick, for each sentence end, the silence nearest to where it should fall (by letter count)
    lens = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", x))) for x in sents]
    tot = sum(lens)
    n_fr = len(quiet)
    picks, lo = [], 0
    for b in range(need):
        exp = n_fr * sum(lens[:b + 1]) / tot
        cands = [r for r in runs if r[0] >= lo]
        if not cands:
            break
        r = min(cands, key=lambda r: abs((r[0] + r[1]) / 2 - exp) - 0.3 * (r[1] - r[0]))
        picks.append(r)
        lo = r[1]
    pieces = []
    ok = len(picks) == need
    if ok:
        last = 0
        for (i, j) in picks:
            pieces.append(a[last:i * hop])
            last = j * hop
        pieces.append(a[last:])
        spoken = sum(len(p) for p in pieces)
        for p, L in zip(pieces, lens):            # each piece must be roughly as long as its sentence
            r = (len(p) / spoken) / (L / tot)
            if not 0.5 <= r <= 2.0:
                ok = False
    if not ok:                             # the model ran the sentences together: voice them one by one
        pieces = []
        for snt in sents:
            b, _ = k.create(snt, voice=style, speed=cfg["speed"], lang="en-us")
            pieces.append(np.asarray(b, np.float32))
    out, parts, t = [], [], 0.0
    for n, (snt, p) in enumerate(zip(sents, pieces)):
        nz = np.where(np.abs(p) > 0.01)[0]
        if len(nz):
            p = p[max(0, nz[0] - 200): nz[-1] + 800]
        parts.append((snt, t, len(p) / SR))
        out.append(p)
        t += len(p) / SR
        if n < need:
            g = gap + (0.15 if len(snt.split()) <= 3 else 0.0)     # short fragments get a little more air
            out.append(np.zeros(int(g * SR), np.float32))
            t += g
    return np.concatenate(out), parts


def speak(text, who, workdir, gap=None):
    """Returns (audio, [(sentence, start, dur), ...]) for one line, cached on disk."""
    import json
    import soundfile as sf
    cfg = VOICES[who]
    gap = cfg["gap"] if gap is None else gap
    key = hashlib.sha1(json.dumps([cfg["mix"], cfg["speed"], cfg["chain"], gap, text, "v5b"]).encode()).hexdigest()[:16]
    wav, meta = os.path.join(workdir, f"l_{key}.wav"), os.path.join(workdir, f"l_{key}.json")
    if os.path.exists(wav) and os.path.exists(meta):
        d, _ = sf.read(wav, dtype="float32")
        return d, [tuple(x) for x in json.load(open(meta))]
    a, parts = _line(text, cfg, gap)
    if cfg["chain"]:
        raw = wav + ".raw.wav"
        sf.write(raw, a, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", cfg["chain"], "-ar", str(SR), wav], check=True)
        a, _ = sf.read(wav, dtype="float32")
        os.remove(raw)
    else:
        sf.write(wav, a, SR)
    json.dump(parts, open(meta, "w"))
    return a, parts


def chunks(text, n=5):
    clauses = [x.strip() for x in re.findall(r"[^.,?!;:]+[.,?!;:]*", text) if x.strip()]
    out = []
    for cl in clauses:
        w = cl.split()
        k = max(1, math.ceil(len(w) / n))
        size = math.ceil(len(w) / k)
        out += [" ".join(w[i:i + size]) for i in range(0, len(w), size)]
    merged = []
    for x in out:
        if merged and len(x.split()) == 1 and len(merged[-1].split()) <= n:
            merged[-1] += " " + x
        else:
            merged.append(x)
    return merged


# ---------------- synthesized sound (tones only) ----------------
def env(n, a=0.003, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def tone(f, dur, d=None, a=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * (env(n, a, d) if d else 1.0)


def glide(f0, f1, dur, decay=None, vib=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    if vib:
        f = f * (1 + vib * np.sin(2 * np.pi * 6 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return s * (env(n, 0.004, decay) if decay else np.sin(np.linspace(0, np.pi, n)) ** 2)


def thump(f=55, dur=0.22, d=0.09):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f + 40 * np.exp(-t * 30)) * t) * env(n, 0.002, d)


def crackle(dur=0.8, density=40, seed=1):
    """Electrical crackle built from tiny square-wave zaps (no noise)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR))
    for _ in range(int(density * dur)):
        f = rng.uniform(1400, 4200)
        ln = int(rng.uniform(0.003, 0.014) * SR)
        t = np.arange(ln) / SR
        z = np.sign(np.sin(2 * np.pi * f * t)) * np.exp(-t / 0.004) * rng.uniform(0.25, 0.9)
        a = int(rng.uniform(0, len(out) - ln - 1))
        out[a:a + ln] += z
    return out * 0.35


def _chirp(f0, f1, dur, vib=0.0, vib_rate=24, tone=(1, 0.3, 0.1), att=0.008, rel=0.04, amp=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur) * (1 + vib * np.sin(2 * np.pi * vib_rate * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    w = sum(g * np.sin((i + 1) * ph) for i, g in enumerate(tone))
    e = np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel)
    return amp * w * e / sum(tone)


def _cat(*parts):
    return np.concatenate([p if isinstance(p, np.ndarray) else np.zeros(int(p * SR)) for p in parts])


def static_chirp(mood):
    if mood == "hello":
        return _cat(_chirp(650, 1050, 0.09, vib=0.02), 0.035, _chirp(850, 1450, 0.13, vib=0.03))
    if mood == "curious":
        return _chirp(700, 1250, 0.16, vib=0.03)
    if mood == "error":
        return _cat(_chirp(1000, 520, 0.24, vib=0.06, vib_rate=17), 0.05, _chirp(430, 380, 0.11))
    if mood == "scared":
        return _cat(*[x for _ in range(3) for x in (_chirp(1150, 1500, 0.055, vib=0.05, vib_rate=40), 0.03)])
    raise ValueError(mood)


def sfx(kind):
    if kind.startswith("hum:"):                      # drone hum for N seconds
        d = float(kind[4:])
        n = int(d * SR)
        t = np.arange(n) / SR
        s = (np.sin(2 * np.pi * 196 * t) + 0.8 * np.sin(2 * np.pi * 199.5 * t) + 0.3 * np.sin(2 * np.pi * 392 * t))
        e = np.minimum(1, t / 0.8) * np.minimum(1, (d - t) / 0.5)
        return 0.18 * s * e
    if kind.startswith("crackle:"):
        d = float(kind.split(":")[1])
        return crackle(d, 55, seed=int(d * 100))
    if kind == "crackle":
        return crackle(0.6, 45)
    if kind == "chime":                              # HALO's soft two-note bell
        a = tone(1318.5, 1.6, d=0.5) * 0.35
        b = tone(987.8, 1.8, d=0.6) * 0.35
        out = np.zeros(int(2.2 * SR))
        out[:len(a)] += a
        o = int(0.22 * SR)
        out[o:o + len(b)] += b[:len(out) - o]
        return out
    if kind == "flick":                              # a screen switching on
        return 0.6 * thump(120, 0.12, 0.04) + 0.25 * np.pad(tone(2400, 0.03, d=0.01), (0, int(0.09 * SR)))
    if kind == "sting":
        boom = glide(70, 28, 1.6, decay=0.6) * 0.9
        n = int(1.8 * SR)
        t = np.arange(n) / SR
        cl = (np.sin(2 * np.pi * 466.2 * t) + np.sin(2 * np.pi * 493.9 * t) + 0.7 * np.sin(2 * np.pi * 523.3 * t))
        cl *= env(n, 0.01, 0.7) * (1 + 0.3 * np.sin(2 * np.pi * 7 * t)) * 0.22
        out = np.zeros(n)
        out[:len(boom)] += boom
        return out + cl
    if kind == "riser":
        return 0.4 * glide(180, 900, 2.0, vib=0.01)
    if kind == "door":
        return 0.5 * glide(220, 110, 0.6, decay=0.3) + 0.0
    if kind == "clunk":
        return 0.8 * thump(90, 0.25, 0.08)
    if kind == "step":
        return 0.35 * thump(70, 0.15, 0.04)
    if kind == "beep":                               # soft, quiet blip (the owner found the old one too loud)
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        return 0.07 * np.sin(2 * np.pi * 1050 * t) * env(n, 0.004, 0.04)
    if kind.startswith("chirp_"):                    # Static's voice: warbly chirps, like it's trying to talk
        return 0.55 * static_chirp(kind[6:])
    if kind == "glitch":
        out = np.zeros(int(0.35 * SR))
        for i, f in enumerate((300, 900, 450, 1200, 380)):
            n = int(0.06 * SR)
            t = np.arange(n) / SR
            a = i * int(0.065 * SR)
            out[a:a + n] += 0.2 * np.sign(np.sin(2 * np.pi * f * t))
        return out
    if kind == "whoosh":
        return 0.5 * glide(700, 220, 0.35, vib=0.03)
    # added for Day 2 (all tonal)
    if kind == "servo":                              # a shelf robot's quiet motor: two soft rising glides
        return _cat(0.12 * glide(320, 520, 0.22), 0.06, 0.1 * glide(380, 600, 0.18))
    if kind == "store_chime":                        # an automatic door's soft two-note ding
        a = tone(784.0, 1.0, d=0.35) * 0.16
        b = tone(659.3, 1.2, d=0.45) * 0.16
        out = np.zeros(int(1.5 * SR))
        out[:len(a)] += a
        o = int(0.25 * SR)
        out[o:o + len(b)] += b[:len(out) - o]
        return out
    if kind.startswith("alert"):                     # a drone's long alert tone; alert:F:D sets pitch and length
        parts = kind.split(":")
        f = float(parts[1]) if len(parts) > 1 else 740.0
        d = float(parts[2]) if len(parts) > 2 else 2.6
        n = int(d * SR)
        t = np.arange(n) / SR
        s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)
        e = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.6) * (0.85 + 0.15 * np.sin(2 * np.pi * 5 * t))
        return 0.16 * s * e
    if kind == "creak":                              # metal hinge: a slow wavering glide
        return 0.22 * glide(260, 170, 0.7, vib=0.06)
    if kind == "drip":                               # one soft plink
        return 0.12 * glide(1900, 1100, 0.12, decay=0.05)
    if kind == "low_hum":                            # the dome: one steady, even tone
        n = int(4.0 * SR)
        t = np.arange(n) / SR
        e = np.minimum(1, t / 1.0) * np.minimum(1, (4.0 - t) / 1.0)
        return 0.12 * (np.sin(2 * np.pi * 110 * t) + 0.5 * np.sin(2 * np.pi * 165 * t)) * e
    raise ValueError(kind)


def ambience(total, scenes):
    """Low drone pad + heartbeat whose rate and level follow each scene's tension; dead silence where asked."""
    n = int((total + 0.5) * SR)
    t = np.arange(n) / SR
    pad = (np.sin(2 * np.pi * 55 * t) + 0.8 * np.sin(2 * np.pi * 55.35 * t) + 0.5 * np.sin(2 * np.pi * 82.41 * t)
           + 0.35 * np.sin(2 * np.pi * 110.2 * t))
    pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t)
    high = 0.06 * np.sin(2 * np.pi * 880 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t))
    amb = 0.07 * pad + high * 0.5
    gain = np.ones(n)
    beat = np.zeros(n)
    for sc in scenes:
        a, b = int(sc["start"] * SR), int((sc["start"] + sc["dur"]) * SR)
        ten = sc.get("tension", 0.0)
        gain[a:b] = sc.get("amb", 1.0)
        if ten > 0:
            bpm = 62 + 58 * ten
            k = sc["start"] + 0.2
            while k < sc["start"] + sc["dur"] - sc.get("quiet_end", 0):
                for off, g in ((0.0, 1.0), (0.17, 0.7)):
                    s = thump(48, 0.25, 0.08) * 0.55 * ten * g
                    i = int((k + off) * SR)
                    e = min(n, i + len(s))
                    beat[i:e] += s[:e - i]
                k += 60 / bpm
        q = sc.get("quiet_end", 0)
        if q:
            qa = int((sc["start"] + sc["dur"] - q) * SR)
            gain[qa:b] = 0.0
            beat[qa:b] = 0.0
    end = min(n, int(total * SR))
    if 0 < end < n:
        gain[end:] = gain[end - 1]            # past the last frame, hold the last scene's level (keeps an ending silent)
    # smooth gain changes
    k = int(0.25 * SR)
    gain = np.convolve(gain, np.ones(k) / k, mode="same")
    fade = int(1.5 * SR)
    amb[:fade] *= np.linspace(0, 1, fade)
    return amb * gain + beat


# ---------------- episode ----------------
class Episode:
    def __init__(self, workdir, scenes):
        self.dir = workdir
        os.makedirs(workdir, exist_ok=True)
        self.scenes = scenes
        t = 0.0
        for sc in scenes:
            lt = LEAD if sc.get("lines") else 0.0
            sc["spoken"] = []
            for ln in sc.get("lines", []):
                v, sents = speak(ln["text"], ln["who"], workdir, ln.get("gap"))
                d = len(v) / SR
                sc["spoken"].append(dict(ln, start=lt, dur=d, voice=v, sents=sents))
                lt += d + ln.get("pause", LINE_GAP)
            sc["dur"] = max(sc.get("min_dur", 0), lt + sc.get("tail", TAIL) - (LINE_GAP if sc["spoken"] else 0))
            sc["start"] = t
            t += sc["dur"]
            # cues
            sc["cue_t"] = {}
            for ph in sc.get("cues", []):
                found = False
                for sp in sc["spoken"]:
                    for snt, st, d in sp["sents"]:
                        i = snt.lower().find(ph.lower())
                        if i >= 0:
                            sc["cue_t"][ph] = sp["start"] + st + d * i / len(snt)
                            found = True
                            break
                    if found:
                        break
                if not found:
                    raise ValueError(f"cue not found: {ph}")
            # captions
            caps = []
            for sp in sc["spoken"]:
                for snt, st, sd in sp["sents"]:
                    cs = chunks(snt)
                    tot = sum(len(x) for x in cs)
                    ct = sp["start"] + st
                    for x in cs:
                        d = sd * len(x) / tot
                        caps.append((ct, ct + d, x, sp["who"]))
                        ct += d
            sc["caps"] = caps
        self.total = t

    def _caption(self, c, sc, lt):
        if not sc.get("captions", True):
            return
        cur = None
        for a, b, x, who in sc["caps"]:
            if a - 0.05 <= lt < b + 0.2:
                cur = (x, who, a)
        if not cur:
            return
        x, who, a = cur
        k = clamp((lt - a + 0.05) / 0.12)
        font(c, "Archivo Black", 46)
        e = c.text_extents(x)
        y = CAP_Y
        rr(c, W / 2 - e[4] / 2 - 26, y - 56, e[4] + 52, 80, 16)
        src(c, "#000000", 0.55 * k)
        c.fill()
        src(c, {"halo": PAL["cyan"], "milo": "#FFC08A"}.get(who, "#FFFFFF"), k)
        c.move_to(W / 2 - e[4] / 2, y)
        c.show_text(x)

    def draw(self, surf, t):
        global _CUES
        c = cairo.Context(surf)
        sc = next(s for s in reversed(self.scenes) if s["start"] <= t + 1e-9)
        lt, T = t - sc["start"], sc["dur"]
        _CUES = sc["cue_t"]
        z, cx, cy = sc["camera"](lt, T) if sc.get("camera") else (1.0, W / 2, H / 2)
        z = max(1.0, z)          # keep the view inside the drawn scene
        cx = min(max(cx, W / 2 / z), W - W / 2 / z)
        cy = min(max(cy, H / 2 / z), H - H / 2 / z)
        c.save()
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-cx, -cy)
        sc["draw"](c, lt, T)
        c.restore()
        if sc.get("overlay"):
            sc["overlay"](c, lt, T)
        self._caption(c, sc, lt)
        q = sc.get("quiet_end", 0)
        if q and sc.get("black_end", False) and lt > T - q:
            c.rectangle(0, 0, W, H)
            src(c, "#000000")
            c.fill()
        # fade in from black at the start of each scene
        f = sc.get("fade_in", 0.25)
        if f and lt < f:
            c.rectangle(0, 0, W, H)
            src(c, "#000000", 1 - lt / f)
            c.fill()

    def stills(self, times, prefix):
        out = []
        for t in times:
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            self.draw(s, t)
            p = f"{prefix}_{t:05.2f}.png"
            s.write_to_png(p)
            out.append(p)
        return out

    def render(self, out_path):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        parts, f0 = [], 0
        for i, sc in enumerate(self.scenes):
            f1 = int(round((sc["start"] + sc["dur"]) * FPS))
            tmp, fin = os.path.join(self.dir, f"_s{i}.tmp.mp4"), os.path.join(self.dir, f"s{i}.mp4")
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                                  "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset",
                                  "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
            for fr in range(f0, f1):
                self.draw(surf, fr / FPS)
                surf.flush()
                p.stdin.write(bytes(surf.get_data()))
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError(f"scene {i} failed")
            os.replace(tmp, fin)
            parts.append(fin)
            f0 = f1
        lst = os.path.join(self.dir, "parts.txt")
        with open(lst, "w") as fh:
            fh.writelines(f"file '{x}'\n" for x in parts)
        silent = os.path.join(self.dir, "silent.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        silent], check=True)
        wav = self.mix(os.path.join(self.dir, "mix.wav"))
        tmp = out_path[:-4] + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, out_path)
        return out_path

    def mix(self, path):
        global _CUES
        n = int((self.total + 0.5) * SR)
        voice, fx = np.zeros(n), np.zeros(n)
        for sc in self.scenes:
            for sp in sc["spoken"]:
                v = sp["voice"] / (np.abs(sp["voice"]).max() + 1e-9) * {"narr": 0.9, "milo": 0.85, "halo": 0.8}[sp["who"]]
                a = int((sc["start"] + sp["start"]) * SR)
                voice[a:a + len(v)] += v[:n - a]
            _CUES = sc["cue_t"]
            for lt, kind in (sc["sfx"](sc["dur"]) if sc.get("sfx") else []):
                kind, _, g = kind.partition("@")              # "kind@0.4" plays a sound quieter (0.4x)
                s = sfx(kind) * (float(g) if g else 1.0)
                a = int((sc["start"] + lt) * SR)
                e = min(n, a + len(s))
                if a < n:
                    fx[a:e] += 0.6 * s[:e - a]
        amb = ambience(self.total, self.scenes)[:n]
        duck = np.convolve((np.abs(voice) > 0.02).astype(float), np.ones(SR // 5) / (SR // 5), mode="same")
        amb = amb * (1 - 0.45 * np.clip(duck * 3, 0, 1))
        m = voice + fx + amb
        m /= max(1.0, np.abs(m).max() / 0.95)
        pcm = (np.clip(m, -1, 1) * 32767).astype(np.int16)
        with wave.open(path, "w") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        return path

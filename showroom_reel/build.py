#!/usr/bin/env python3
"""INTERIOR DOORS showroom reel: edit decision list, voice-over, SFX and music mix.

Writes src/timeline.json (read by the Remotion composition) and
out/mix.wav (voice + ducked music + SFX, loudness-normalised later).

Usage: python3 build.py SRC_DIR MUSIC.mp3
"""
import json
import os
import subprocess
import sys

import numpy as np

SR = 48000
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
SRC, MUSIC = sys.argv[1], sys.argv[2]

# ------------------------------------------------------------------ voice
# Voice segments cut out of the talking-head takes (pauses removed).
# words: (text, src_start, src_end, flags)  k = accent colour, h = hidden
# (shown by an infographic instead of a caption), / = chunk break before word.
SEGS = [
    dict(id="A", clip="IMG_8817", s0=2.62, s1=7.72, words=[
        ("Назарларыңызға", 2.77, 3.52, ""),
        ("/ерекше", 3.52, 4.00, "k"), ("дизайндағы", 4.00, 5.85, ""),
        ("/бөлмеаралық", 5.90, 6.48, "k"), ("есіктерді", 6.48, 7.02, "k"),
        ("/ұсынамыз.", 7.02, 7.60, ""),
    ]),
    dict(id="B", clip="IMG_8820", s0=1.95, s1=7.45, words=[
        ("Есіктер", 2.09, 2.52, ""), ("МДФ", 2.52, 3.02, "k"), ("және", 3.02, 3.22, ""),
        ("ағаш", 3.22, 3.70, "k"),
        ("/материалынан", 3.70, 4.22, ""), ("жасалынып,", 4.22, 4.76, ""),
        ("/жоғары", 4.76, 5.18, ""), ("сапалы", 5.18, 5.52, "k"),
        ("/итальяндық", 5.52, 6.32, "k"), ("бояумен", 6.32, 6.90, ""),
        ("/боялған.", 6.90, 7.28, ""),
    ]),
    dict(id="C", clip="IMG_8822", s0=1.70, s1=6.95, words=[
        ("Есіктеріміз", 1.82, 2.42, ""),
        ("/ақ", 2.42, 2.72, "h"), ("және", 2.72, 2.98, "h"), ("түсінде", 2.98, 3.82, "h"),
        ("/60", 3.82, 4.20, "h"), ("70", 4.20, 4.66, "h"), ("90", 4.66, 5.20, "h"),
        ("сантиметрге", 5.20, 5.84, "h"), ("дейін", 5.84, 6.10, "h"),
        ("қолжетімді.", 6.10, 6.80, "h"),
    ]),
    dict(id="D1", clip="IMG_8824", s0=2.18, s1=10.02, words=[
        ("Сонымен", 2.31, 2.70, ""), ("қатар,", 2.70, 3.08, ""),
        ("/рифленген", 3.08, 3.74, "k"), ("әйнегі", 3.74, 4.24, "k"), ("бар", 4.24, 4.34, ""),
        ("/модельдеріміз", 4.34, 5.02, ""), ("де", 5.02, 5.16, ""), ("бар.", 5.16, 5.40, ""),
        ("/Мұндай", 5.52, 5.78, "h"), ("әйнек", 5.78, 6.18, "h"), ("бөлмеге", 6.18, 6.66, "h"),
        ("жарық", 6.66, 7.02, "h"), ("өткізеді,", 7.02, 7.56, "h"),
        ("/әрі", 7.56, 7.82, "h"), ("ішкі", 7.82, 8.20, "h"), ("кеңістікті", 8.20, 8.78, "h"),
        ("сырт", 8.78, 9.12, "h"), ("көзден", 9.12, 9.44, "h"), ("қорғайды.", 9.44, 9.95, "h"),
    ]),
    dict(id="D2", clip="IMG_8824", s0=10.26, s1=14.64, words=[
        ("Ең", 10.33, 10.54, ""), ("бастысы,", 10.54, 10.90, ""),
        ("/есіктеріміз", 10.90, 11.58, ""),
        ("/қоймада", 11.58, 11.94, "k"), ("дайын", 11.94, 12.30, "k"), ("тұр,", 12.30, 12.64, ""),
        ("/тапсырыс", 12.92, 13.22, ""), ("беріп", 13.22, 13.46, ""),
        ("/күтудің", 13.46, 13.92, ""), ("қажеті", 13.92, 14.30, ""), ("жоқ.", 14.30, 14.58, "k"),
    ]),
    dict(id="D3", clip="IMG_8824", s0=14.90, s1=18.02, words=[
        ("Делдалсыз,", 14.98, 15.52, "k"),
        ("/тікелей", 15.72, 15.95, ""), ("қоймадан", 15.95, 16.34, ""),
        ("/тиімді", 16.34, 16.66, "k"), ("бағамен", 16.66, 17.15, "k"),
        ("/сатып", 17.37, 17.60, ""), ("аласыз.", 17.60, 17.93, ""),
    ]),
    dict(id="E", clip="IMG_8826", s0=1.55, s1=7.42, words=[
        ("Біздің", 1.67, 1.86, ""), ("мекенжайымыз:", 1.86, 2.48, ""),
        ("/Жансүгіров", 2.48, 2.94, "h"), ("көшесі,", 2.94, 3.40, "h"),
        ("85/1.", 3.40, 4.48, "h"),
        ("/Толық", 4.50, 4.78, ""), ("ақпарат", 4.78, 5.05, ""), ("алып,", 5.05, 5.30, ""),
        ("/бағасын", 5.30, 5.70, "k"), ("білу", 5.70, 5.80, ""), ("үшін", 5.80, 6.06, ""),
        ("/төмендегі", 6.06, 6.50, "h"), ("сілтемені", 6.50, 6.94, "h"), ("басыңыз.", 6.94, 7.31, "h"),
    ]),
]
END_CARD = 1.95  # seconds of brand card after the last word

t = 0.0
for s in SEGS:
    s["t0"] = round(t, 3)
    t += s["s1"] - s["s0"]
    s["t1"] = round(t, 3)
TOTAL = round(t + END_CARD, 3)
NFRAMES = int(round(TOTAL * FPS))


def to_t(seg, src):
    return round(seg["t0"] + src - seg["s0"], 3)


# captions -> chunks of words on the output timeline
chunks = []
for s in SEGS:
    cur = None
    for text, a, b, fl in s["words"]:
        brk = text.startswith("/")
        text = text.lstrip("/")
        if cur is None or brk:
            cur = dict(seg=s["id"], words=[])
            chunks.append(cur)
        cur["words"].append(dict(text=text, t0=to_t(s, a), t1=to_t(s, b),
                                 key="k" in fl, hidden="h" in fl))
for c in chunks:
    c["t0"] = c["words"][0]["t0"] - 0.06
for i, c in enumerate(chunks):
    nxt = chunks[i + 1]["t0"] if i + 1 < len(chunks) else TOTAL
    c["t1"] = min(c["words"][-1]["t1"] + 0.45, nxt)
    c["hidden"] = all(w["hidden"] for w in c["words"])
chunks = [c for c in chunks if not c["hidden"]]


def W(seg_id, text):
    """Output time of a word (first match) in a segment."""
    s = next(x for x in SEGS if x["id"] == seg_id)
    for w, a, b, _ in s["words"]:
        if w.lstrip("/") == text:
            return to_t(s, a)
    raise KeyError(text)


# ------------------------------------------------------------------ picture
# beat grid of the music (123 BPM, first beat at 0.07 s)
BEAT0, BEAT = 0.07, 60 / 123.0


def snap(x):
    k = round((x - BEAT0) / BEAT)
    return round(BEAT0 + k * BEAT, 3)


seg = {s["id"]: s for s in SEGS}
# (t_in, t_out, clip, src_in, rate, move) ; move: push / pull / drift / punch
shots = []


def shot(t_in, t_out, clip, src_in, rate=1.0, move="push", origin="50% 45%", whip=False):
    shots.append(dict(t0=round(t_in, 3), t1=round(t_out, 3), clip=clip, src=src_in,
                      rate=rate, move=move, origin=origin, whip=whip))


A, B, C, D1, D2, D3, E = (seg[k] for k in ("A", "B", "C", "D1", "D2", "D3", "E"))
# hook: a door swings open while the voice starts
cut1 = snap(1.5)
shot(0, cut1, "IMG_8853", 0.5, 1.5, "push", "50% 40%")
shot(cut1, A["t1"], "IMG_8817", A["s0"] + cut1, 1.0, "push", "50% 38%")
# B: material & paint - B-roll on beats
b1, b2 = snap(A["t1"] + 1.8), snap(W("B", "жоғары") + 0.3)
shot(A["t1"], b1, "IMG_8844", 0.4, 1.0, "push", "50% 50%", whip=True)
shot(b1, b2, "IMG_8851", 0.4, 0.8, "drift", "50% 40%")
shot(b2, B["t1"], "IMG_8839", 0.2, 0.7, "push", "40% 55%")
# C: colours & sizes - talking head
shot(B["t1"], C["t1"], "IMG_8822", C["s0"], 1.0, "push", "45% 40%")
# D1: ribbed glass
d1a, d1b, d1c = snap(D1["t0"] + 2.2), snap(W("D1", "Мұндай") + 0.5), snap(W("D1", "әрі") + 0.1)
shot(D1["t0"], d1a, "IMG_8845", 0.3, 1.0, "pull", "50% 50%", whip=True)
shot(d1a, d1b, "IMG_8858", 0.3, 0.8, "push", "60% 50%")
shot(d1b, d1c, "IMG_8857", 0.4, 0.8, "drift", "50% 55%")
shot(d1c, D1["t1"], "IMG_8847", 0.4, 0.9, "push", "50% 50%")
# D2: ready in stock
d2a = snap(W("D2", "тапсырыс") - 0.05)
shot(D1["t1"], d2a, "IMG_8840", 0.2, 1.4, "punch", "50% 50%")
shot(d2a, D2["t1"], "IMG_8849", 1.0, 1.1, "push", "50% 50%")
# D3: no middlemen
d3a = snap(W("D3", "тиімді") - 0.1)
shot(D2["t1"], d3a, "IMG_8848", 0.6, 0.9, "push", "55% 50%")
shot(d3a, D3["t1"], "IMG_8852", 0.6, 1.3, "pull", "50% 50%")
# E: address + CTA - talking head
shot(D3["t1"], E["t1"], "IMG_8826", E["s0"], 1.0, "push", "50% 36%", whip=True)
# end card background
shot(E["t1"], TOTAL, "IMG_8850", 0.4, 0.6, "push", "50% 45%")

# accent graphics (upper third) and infographics
gfx = [
    dict(kind="hook", t0=0.0, t1=cut1 + 0.25),
    dict(kind="badge", t0=W("B", "МДФ") - 0.05, t1=W("B", "итальяндық") - 0.05,
         icon="layers", title="МДФ + АҒАШ", sub="материал"),
    dict(kind="badge", t0=W("B", "итальяндық") - 0.05, t1=B["t1"] - 0.05,
         icon="brush", title="ИТАЛЬЯНДЫҚ", sub="бояу"),
    dict(kind="colors", t0=W("C", "ақ") - 0.05, t1=C["t1"],
         sizes=[W("C", "60"), W("C", "70"), W("C", "90")]),
    dict(kind="title", t0=W("D1", "рифленген") - 0.05, t1=W("D1", "Мұндай") + 0.4,
         lines=["РИФЛЕНГЕН", "ӘЙНЕК"]),
    dict(kind="chips", t0=W("D1", "Мұндай") - 0.05, t1=D1["t1"] - 0.03,
         items=[dict(t=W("D1", "Мұндай") - 0.05, icon="sun", text="Бөлмеге жарық өткізеді"),
                dict(t=W("D1", "әрі") - 0.05, icon="eye", text="Сырт көзден қорғайды")]),
    dict(kind="stamp", t0=W("D2", "қоймада") - 0.05, t1=D2["t1"] - 0.03, icon="check",
         text="ҚОЙМАДА ДАЙЫН"),
    dict(kind="stamp", t0=W("D3", "Делдалсыз,") - 0.05, t1=W("D3", "тиімді") - 0.1, icon="none",
         text="ДЕЛДАЛСЫЗ"),
    dict(kind="stamp", t0=W("D3", "тиімді") - 0.1, t1=D3["t1"] - 0.03, icon="tag",
         text="ТИІМДІ БАҒА"),
    dict(kind="address", t0=W("E", "Жансүгіров") - 0.05, t1=E["t1"]),
    dict(kind="cta", t0=W("E", "төмендегі") - 0.05, t1=E["t1"]),
    dict(kind="endcard", t0=E["t1"], t1=TOTAL),
]

timeline = dict(fps=FPS, total=TOTAL, frames=NFRAMES, shots=shots, chunks=chunks, gfx=gfx,
                segs=[dict(id=s["id"], t0=s["t0"], t1=s["t1"]) for s in SEGS])
with open(os.path.join(HERE, "src", "timeline.json"), "w") as f:
    json.dump(timeline, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ audio
def decode(path, start=None, dur=None, ch=1):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", str(start)]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-vn", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    return a.reshape(-1, ch) if ch > 1 else a


def voice_chain(x):
    """Clean up a phone-mic voice take: rumble, noise, presence, gentle comp."""
    p = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
         "-af", "highpass=f=85,afftdn=nr=14:nf=-42:tn=1,"
                "equalizer=f=220:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.0:g=3,"
                "equalizer=f=9000:t=h:w=0.7:g=1.5,"
                "acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,"
                "alimiter=limit=0.89",
         "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32)


n = int(TOTAL * SR) + SR
voice = np.zeros(n, np.float32)
fade = int(0.025 * SR)
for s in SEGS:
    # take 0.3 s of handles so the denoiser settles, then trim
    pre = 0.3
    x = decode(f"{SRC}/{s['clip']}.MOV", s["s0"] - pre, s["s1"] - s["s0"] + pre)
    x = voice_chain(x)[int(pre * SR):]
    L = int(round((s["s1"] - s["s0"]) * SR))
    x = x[:L].copy()
    # level-match takes: speech RMS (frames above -45 dBFS) to -20 dBFS
    fr = x[: len(x) // 480 * 480].reshape(-1, 480)
    r = np.sqrt((fr ** 2).mean(1))
    sp = r[r > 10 ** (-45 / 20)]
    x *= 10 ** (-20 / 20) / max(1e-6, np.sqrt((sp ** 2).mean()))
    env = np.ones(len(x), np.float32)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    i0 = int(round(s["t0"] * SR))
    voice[i0:i0 + len(x)] += x * env

# match loudness between takes is handled by the compressor; normalise peak
voice /= max(1.0, np.abs(voice).max() / 0.89)

# music: stereo, ducked under the voice with a smooth sidechain envelope
mus = decode(MUSIC, 0, TOTAL + 0.5, ch=2)[: n]
mus = np.pad(mus, ((0, max(0, n - len(mus))), (0, 0)))
win = int(0.05 * SR)
rms = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, mode="same"))
act = (rms > 0.02).astype(np.float32)
# attack 60 ms, release 350 ms
duck = np.zeros_like(act)
a_up, a_dn = 1 - np.exp(-1 / (0.06 * SR)), 1 - np.exp(-1 / (0.35 * SR))
v = 0.0
for i in range(0, n, 48):           # control rate 1 kHz
    tgt = act[i]
    v += (tgt - v) * (1 - (1 - (a_up if tgt > v else a_dn)) ** 48)
    duck[i:i + 48] = v
gain_db = -6.0 - 17.0 * duck          # music bed -6 dB, -23 dB under speech
t_ax = np.arange(n) / SR
# fade in 0.15 s, swell on the end card, fade out at the end
gain_db += np.where(t_ax > E["t1"], 2.0 * np.clip((t_ax - E["t1"]) / 0.4, 0, 1), 0)
g = 10 ** (gain_db / 20)
g *= np.clip(t_ax / 0.15, 0, 1) * np.clip((TOTAL - t_ax) / 1.2, 0, 1)
mus = mus * g[:, None]


# SFX, synthesised (no third-party samples)
def whoosh(dur=0.45, up=True):
    k = int(dur * SR)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(k).astype(np.float32)
    # band-pass sweep via a moving one-pole filter pair
    f = np.geomspace(300, 5000, k) if up else np.geomspace(5000, 300, k)
    y = np.zeros(k, np.float32)
    lp = hp = 0.0
    for i in range(k):
        c = 1 - np.exp(-2 * np.pi * f[i] / SR)
        lp += c * (noise[i] - lp)
        hp += 0.02 * (lp - hp)
        y[i] = lp - hp
    env = np.sin(np.linspace(0, np.pi, k)) ** 2
    return y * env / (np.abs(y).max() + 1e-6)


def pop(freq=880, dur=0.09):
    k = int(dur * SR)
    tt = np.arange(k) / SR
    f = freq * (1 + 0.6 * np.exp(-tt * 60))
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 38)
    return y.astype(np.float32)


def thump(dur=0.35):
    k = int(dur * SR)
    tt = np.arange(k) / SR
    f = 55 + 90 * np.exp(-tt * 25)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
    return y.astype(np.float32)


sfx = np.zeros(n, np.float32)


def place(sig, at, gain_db):
    i0 = max(0, int(at * SR))
    m = min(len(sig), n - i0)
    sfx[i0:i0 + m] += sig[:m] * 10 ** (gain_db / 20)


WH = whoosh()
for sh in shots:
    if sh["whip"]:
        place(WH, sh["t0"] - 0.25, -17)
place(whoosh(0.6), E["t1"] - 0.35, -16)
for gx in gfx:
    if gx["kind"] in ("badge", "title"):
        place(pop(1046), gx["t0"] + 0.05, -24)
    if gx["kind"] == "stamp":
        place(thump(), gx["t0"] + 0.08, -15)
    if gx["kind"] == "chips":
        for it in gx["items"]:
            place(pop(988), it["t"] + 0.05, -25)
    if gx["kind"] == "colors":
        place(pop(880), gx["t0"] + 0.05, -25)
        for k, s_t in enumerate(gx["sizes"]):
            place(pop(1174 + 120 * k, 0.06), s_t, -27)
    if gx["kind"] in ("address", "cta"):
        place(pop(784), gx["t0"] + 0.05, -23)

mix = mus + (voice + sfx)[:, None]
mix = mix[: int(TOTAL * SR)]
out = os.path.join(HERE, "out")
os.makedirs(out, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                "-c:a", "pcm_s24le", os.path.join(out, "mix_raw.wav")],
               input=mix.astype(np.float32).tobytes(), check=True)
print(f"total {TOTAL}s, {NFRAMES} frames, {len(shots)} shots, {len(chunks)} caption chunks")
for s in SEGS:
    print(f"  {s['id']}: {s['t0']:.2f}-{s['t1']:.2f}")
for sh in shots:
    print(f"  shot {sh['t0']:6.2f}-{sh['t1']:6.2f} {sh['clip']} src {sh['src']} x{sh['rate']}")

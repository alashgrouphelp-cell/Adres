#!/usr/bin/env python3
"""New Year "1+1 on perfume" ad (vertical 1080x1920, Kazakh) - second cut.

Takes IMG_8883 (hook + offer + CTA), IMG_8884 (choose + gift wrap), store walk IMG_8885.
Based on render.py (same look, music, SFX).


Talking-head takes IMG_8878 / IMG_8879 + store walk IMG_8885 are cut to the
voice, with face-tracked punch-ins, fast b-roll, falling snow, warm grade,
pop-up captions, an animated "ПОДРОБНЕЕ" button and a WhatsApp CTA.
Music: Mixkit "Let's All Dance This Christmas" (911.mp3), SFX synthesised.

Usage: python3 render.py SRC_DIR MUSIC.mp3 HAAR.xml OUT.mp4 [seconds_limit]
SRC_DIR must hold IMG_8878.MOV, IMG_8879.MOV, IMG_8885.MOV.
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, MUSIC, HAAR, OUT = sys.argv[1:5]
LIMIT = float(sys.argv[5]) if len(sys.argv) > 5 else None
W, H, FPS, SR = 1080, 1920, 30, 48000
F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
RED, GOLD, WHITE, GREEN = (214, 32, 39), (255, 200, 61), (255, 255, 255), (37, 211, 102)
MUSIC_OFFSET = 20.04          # groove section of the track, starts on a beat

A, B, S = "IMG_8883.MOV", "IMG_8884.MOV", "IMG_8885.MOV"

# ---------------------------------------------------------------- voice edit
# (file, src_in, src_out)  -> laid end to end on the output timeline
VOICE = [(A, 0.00, 5.90), (B, 0.00, 4.62), (A, 5.90, 9.86)]
VSTART = np.cumsum([0] + [o - i for _, i, o in VOICE]).tolist()
T1, T2, END = VSTART[1], VSTART[2], VSTART[3]


def sync(t_out):
    """source file/time that is lip-synced at output time t_out"""
    for (f, i, _), s, e in zip(VOICE, VSTART, VSTART[1:]):
        if t_out < e + 1e-6:
            return f, i + (t_out - s)
    f, i, _ = VOICE[-1]
    return f, i + t_out - VSTART[-2]


# ---------------------------------------------------------------- picture edit
# start, end, kind, params. kind: face (tracked), box (fixed point), broll
# tr = entrance transition: punch | whip | flash | none
SHOTS = [
    dict(t=(0.00, 1.42), kind="face", z=(1.06, 1.12), tr="punch"),
    dict(t=(1.42, 2.64), kind="face", z=(1.50, 1.58), tr="punch"),
    dict(t=(2.64, 4.10), kind="broll", src=0.0, sp=1.3, z=(1.10, 1.22), tr="whip"),
    dict(t=(4.10, T1), kind="face", z=(1.15, 1.25), tr="flash"),
    dict(t=(T1, T1 + 1.15), kind="broll", src=7.6, sp=1.3, z=(1.15, 1.28), tr="whip"),
    dict(t=(T1 + 1.15, T1 + 2.30), kind="broll", src=5.0, sp=1.4, z=(1.10, 1.22), tr="punch"),
    dict(t=(T1 + 2.30, T2), kind="box", c=(0.30, 0.50), z=(1.70, 1.85), tr="flash"),
    dict(t=(T2, END), kind="face", z=(1.10, 1.22), tr="punch"),
]
SHOTS[0]["tr"] = "open"

# ---------------------------------------------------------------- captions
CAPS = [
    dict(t=(0.12, 2.64), lines=[("ЖАҢА ЖЫЛҒА", WHITE), ("СЫЙЛЫҚ ІЗДЕСЕҢІЗ", GOLD)], y=1330, size=96),
    dict(t=(2.70, 4.10), lines=[("ПАРФЮМДАРДАН", WHITE)], y=1360, size=96),
    dict(t=(T1 + 0.05, T1 + 2.30), lines=[("ӨЗ ҚАЛАУЫҢЫЗША", WHITE), ("ТАҢДАҢЫЗ", GOLD)], y=1330, size=96),
    dict(t=(T1 + 2.30, T2), lines=[("ӘДЕМІ", WHITE), ("УПАКОВКАДА", GOLD)], y=1330, size=104),
    dict(t=(T2 + 0.05, T2 + 1.56), lines=[("ТОЛЫҒЫРАҚ", WHITE), ("БІЛГІҢІЗ КЕЛСЕ?", GOLD)], y=1290, size=92),
]
T_MEGA = 4.10                        # "1 плюс 1 акциясы"
T_BUTTON = T2 + (7.46 - 5.90)        # "төмендегі ватсап нөмірге жазыңыз"
T_WA = 1e9                           # WhatsApp pill is the main button here
BADGE_T = T1


def font(p, s):
    return ImageFont.truetype(p, s)


def shadowed(img, radius=14, offset=(0, 8), alpha=150):
    """RGBA image with soft drop shadow, padded"""
    pad = radius * 3
    out = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    a = img.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 255))
    sh.putalpha(a)
    out.paste(sh, (pad + offset[0], pad + offset[1]), sh)
    out = out.filter(ImageFilter.GaussianBlur(radius))
    out.alpha_composite(img, (pad, pad))
    return out


def text_block(lines, size, style="box"):
    fnt = font(F_BLACK, size)
    rows = []
    for text, col in lines:
        l, t, r, b = fnt.getbbox(text)
        tw, th = r - l, int(size * 0.78)
        px, py = int(size * 0.32), int(size * 0.22)
        bw, bh = tw + 2 * px, th + 2 * py
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        bg = (255, 255, 255, 255) if style == "chip" else (*RED, 255)
        fg = RED if style == "chip" else col
        d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=int(bh * 0.28), fill=bg)
        d.text((px - l, py - int(size * 0.205)), text, font=fnt, fill=(*fg, 255))
        rows.append(im)
    gap = int(size * 0.10)
    bw = max(r.width for r in rows)
    bh = sum(r.height for r in rows) + gap * (len(rows) - 1)
    out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    y = 0
    for i, r in enumerate(rows):
        x = (bw - r.width) // 2
        # slight alternating tilt look: offset rows
        out.alpha_composite(r, (x, y))
        y += r.height + gap
    return shadowed(out)


def badge():
    fnt = font(F_BLACK, 50)
    txt = "ПАРФЮМҒА 1+1 АКЦИЯ"
    l, t, r, b = fnt.getbbox(txt)
    tw = r - l
    px, h = 92, 96
    im = Image.new("RGBA", (tw + 2 * px, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, h - 1), radius=h // 2, fill=(*GOLD, 255))
    d.text((px - l, (h - 40) // 2 - 10), txt, font=fnt, fill=(150, 14, 20, 255))
    for cx in (px // 2, im.width - px // 2):
        snowflake(d, cx, h // 2, 22, (150, 14, 20, 255), 5)
    return shadowed(im, 10, (0, 6), 120)


def snowflake(d, cx, cy, r, col, w):
    for k in range(6):
        a = k * math.pi / 3
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line((cx, cy, x2, y2), fill=col, width=w)
        for s in (0.55,):
            bx, by = cx + r * s * math.cos(a), cy + r * s * math.sin(a)
            for da in (-0.7, 0.7):
                d.line((bx, by, bx + r * 0.35 * math.cos(a + da), by + r * 0.35 * math.sin(a + da)), fill=col, width=w - 1)


def button():
    fnt = font(F_BLACK, 74)
    txt = "ПОДРОБНЕЕ"
    l, t, r, b = fnt.getbbox(txt)
    bw, bh = (r - l) + 200, 150
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=36, fill=(255, 255, 255, 255))
    d.text((70 - l, (bh - 58) // 2 - 15), txt, font=fnt, fill=(*RED, 255))
    # chevron
    x0, cy = bw - 92, bh // 2
    d.line((x0, cy - 22, x0 + 22, cy, x0, cy + 22), fill=(*RED, 255), width=12, joint="curve")
    return shadowed(im, 16, (0, 10), 160)


def arrow():
    im = Image.new("RGBA", (120, 130), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line((60, 0, 60, 80), fill=(*GOLD, 255), width=18)
    d.polygon([(10, 64), (110, 64), (60, 126)], fill=(*GOLD, 255))
    return shadowed(im, 8, (0, 5), 140)


def wa_pill():
    fnt = font(F_BLACK, 66)
    txt = "WhatsApp-қа жазыңыз"
    l, t, r, b = fnt.getbbox(txt)
    icon = 96
    bw, bh = (r - l) + icon + 120, 140
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=(*GREEN, 255))
    # simple chat-bubble icon (generic, not the brand logo)
    cx, cy, rr = 40 + icon // 2, bh // 2, icon // 2 - 6
    d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 255, 255, 255), width=9)
    d.polygon([(cx - rr + 4, cy + rr - 22), (cx - rr - 10, cy + rr + 8), (cx - rr + 26, cy + rr - 4)], fill=(255, 255, 255, 255))
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(255, 255, 255, 255))
    d.text((40 + icon + 26 - l, (bh - 52) // 2 - 16), txt, font=fnt, fill=(255, 255, 255, 255))
    return shadowed(im, 16, (0, 10), 150)


def mega():
    fnt = font(F_BLACK, 420)
    txt = "1+1"
    l, t, r, b = fnt.getbbox(txt, stroke_width=22)
    im = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((20 - l, 20 - t), txt, font=fnt, fill=(*GOLD, 255), stroke_width=22, stroke_fill=(*RED, 255))
    pill = text_block([("АКЦИЯ", WHITE)], 96)
    out = Image.new("RGBA", (max(im.width, pill.width), im.height + pill.height - 40), (0, 0, 0, 0))
    out.alpha_composite(im, ((out.width - im.width) // 2, 0))
    out.alpha_composite(pill, ((out.width - pill.width) // 2, im.height - 70))
    return shadowed(out, 18, (0, 12), 170)


def ring(r, w, alpha):
    s = int(2 * r + 2 * w + 4)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    d.ellipse((c - r, c - r, c + r, c + r), outline=(255, 255, 255, int(255 * alpha)), width=int(w))
    return im


# pre-render RGBA graphics as premultiplied numpy
def to_np(im):
    a = np.asarray(im).astype(np.float32) / 255.0
    return a


CAP_IMG = [text_block(c["lines"], c["size"], c.get("style", "box")) for c in CAPS]
BADGE = badge()
BUTTON = wa_pill()
ARROW = arrow()
WA = wa_pill()
MEGA = mega()


# ---------------------------------------------------------------- easing
def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def back_out(x, s=1.9):
    x = min(max(x, 0.0), 1.0)
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def overlay(frame, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    """alpha-composite PIL RGBA im centred at cx,cy onto float frame (H,W,3, 0..1)"""
    if alpha <= 0.003 or scale <= 0.01:
        return
    if abs(scale - 1) > 1e-3 or rot:
        w, h = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im = im.resize((w, h), Image.BICUBIC)
        if rot:
            im = im.rotate(rot, Image.BICUBIC, expand=True)
    a = to_np(im)
    h, w = a.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if xa >= xb or ya >= yb:
        return
    src = a[ya - y0:yb - y0, xa - x0:xb - x0]
    al = src[..., 3:4] * alpha
    dst = frame[ya:yb, xa:xb]
    dst[:] = dst * (1 - al) + src[..., :3] * al


# ---------------------------------------------------------------- snow
rng = np.random.default_rng(7)
FLAKES = []
for layer, (n, rmin, rmax, vy, alpha) in enumerate([(190, 2.0, 3.6, 90, 0.7), (90, 3.6, 6.5, 170, 0.85), (18, 8, 13, 330, 0.6)]):
    for _ in range(n):
        FLAKES.append(dict(x=rng.uniform(0, W), y=rng.uniform(0, H), r=rng.uniform(rmin, rmax),
                           vy=vy * rng.uniform(0.8, 1.2), ph=rng.uniform(0, 6.28), amp=rng.uniform(15, 45),
                           a=alpha * rng.uniform(0.7, 1.0), layer=layer))


def snow(frame, t):
    lay = np.zeros((H // 2, W // 2), np.float32)
    big = np.zeros((H // 4, W // 4), np.float32)
    for f in FLAKES:
        y = (f["y"] + f["vy"] * t) % (H + 40) - 20
        x = (f["x"] + f["amp"] * math.sin(t * 1.3 + f["ph"])) % W
        if f["layer"] < 2:
            cv2.circle(lay, (int(x / 2), int(y / 2)), max(1, int(round(f["r"] / 2))), f["a"], -1, cv2.LINE_AA)
        else:
            cv2.circle(big, (int(x / 4), int(y / 4)), max(1, int(round(f["r"] / 4))), f["a"], -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.8)
    big = cv2.GaussianBlur(big, (0, 0), 1.6)
    m = cv2.resize(lay, (W, H)) + cv2.resize(big, (W, H))
    m = np.clip(m, 0, 1)[..., None]
    frame[:] = frame * (1 - m) + m


# ---------------------------------------------------------------- grade
xs = np.arange(256) / 255.0
curve = np.clip(xs + 0.035 * np.sin(2 * np.pi * (xs - 0.5)), 0, 1)  # gentle S
curve = 0.5 + (curve - 0.5) * 1.07
LUT_R = np.clip(curve * 1.035 + 0.006, 0, 1)
LUT_G = np.clip(curve * 1.0, 0, 1)
LUT_B = np.clip(curve * 0.965, 0, 1)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = 1 - 0.22 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1.4)
VIG = VIG[..., None].astype(np.float32)


def grade(rgb8):
    f = np.empty(rgb8.shape, np.float32)
    f[..., 0] = LUT_R[rgb8[..., 0]]
    f[..., 1] = LUT_G[rgb8[..., 1]]
    f[..., 2] = LUT_B[rgb8[..., 2]]
    lum = f.mean(axis=2, keepdims=True)
    f = lum + (f - lum) * 1.12          # +saturation
    return np.clip(f * VIG, 0, 1)


# ---------------------------------------------------------------- decoding
SRC_W, SRC_H = 1080, 1920


def decode(file, t0, n, speed=1.0):
    """n frames at 30 fps starting at source time t0, played at `speed`"""
    dur = n / FPS * speed + 0.3
    vf = f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={SRC_W}:{SRC_H}:flags=bicubic"
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", os.path.join(SRC, file),
           "-vf", vf, "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    sz = SRC_W * SRC_H * 3
    frames, last = [], None
    for _ in range(n):
        b = p.stdout.read(sz)
        if len(b) < sz:
            break
        last = np.frombuffer(b, np.uint8).reshape(SRC_H, SRC_W, 3)
        frames.append(last)
    p.stdout.close()
    p.wait()
    while len(frames) < n:
        frames.append(last)
    return frames


CASCADE = cv2.CascadeClassifier(HAAR)


def track_faces(frames):
    pts, prev = [], None
    for fr in frames:
        g = cv2.cvtColor(cv2.resize(fr, (270, 480)), cv2.COLOR_RGB2GRAY)
        r = CASCADE.detectMultiScale(g, 1.1, 5, minSize=(40, 40))
        if len(r):
            x, y, w, h = max(r, key=lambda q: q[2])
            c = np.array([(x + w / 2) / 270, (y + h / 2) / 480])
            if prev is None or np.linalg.norm(c - prev) < 0.12:
                prev = c
        pts.append(prev)
    first = next((p for p in pts if p is not None), np.array([0.45, 0.36]))
    pts = [first if p is None else p for p in pts]
    pts = np.array(pts)
    # heavy temporal smoothing (gaussian) so the crop glides
    k = cv2.getGaussianKernel(31, 7).ravel()
    pad = np.pad(pts, ((15, 15), (0, 0)), mode="edge")
    sm = np.stack([np.convolve(pad[:, i], k, mode="valid") for i in range(2)], axis=1)
    return sm


def crop_zoom(img, cx, cy, z, dx=0.0):
    """zoom z around normalised point (cx,cy), clamped inside frame, then optional x shift px"""
    cw, ch = SRC_W / z, SRC_H / z
    x0 = min(max(cx * SRC_W - cw / 2, 0), SRC_W - cw)
    y0 = min(max(cy * SRC_H - ch / 2, 0), SRC_H - ch)
    M = np.array([[z, 0, -x0 * z + dx], [0, z, -y0 * z]], np.float32)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------- audio
def load_audio(path, t0=0.0, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t0}", "-i", path]
    if dur:
        cmd += ["-t", f"{dur}"]
    cmd += ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def env(n, a=0.004, r=0.004):
    e = np.ones(n, np.float32)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[n - nr:] = np.linspace(1, 0, nr)
    return e


def sfx_whoosh(d=0.32):
    n = int(d * SR)
    t = np.arange(n) / SR
    x = rng.standard_normal(n).astype(np.float32)
    # moving band via resonator sweep
    out = np.zeros(n, np.float32)
    f = 600 + 4200 * (t / d) ** 1.5
    y1 = y2 = 0.0
    for i in range(n):
        w0 = 2 * math.pi * f[i] / SR
        rr = 0.985
        y = x[i] * 0.08 + 2 * rr * math.cos(w0) * y1 - rr * rr * y2
        out[i], y2, y1 = y, y1, y
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    out = out * shape
    return out / (np.abs(out).max() + 1e-9) * 0.35


def sfx_hit(d=0.45):
    n = int(d * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * math.pi * (55 + 60 * np.exp(-t * 25)) * t) * np.exp(-t * 7)
    click = rng.standard_normal(n) * np.exp(-t * 90) * 0.4
    return ((body + click) * 0.5).astype(np.float32)


def sfx_sparkle(d=0.7):
    n = int(d * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    for k in range(7):
        st = k * 0.045
        f = rng.choice([2093, 2349, 2637, 3136, 3520, 4186])
        tt = np.clip(t - st, 0, None)
        out += (np.sin(2 * math.pi * f * tt) * np.exp(-tt * 9) * (t >= st)).astype(np.float32) * 0.09
    return out


def sfx_pop(d=0.12):
    n = int(d * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * math.pi * (900 - 500 * t / d) * t) * np.exp(-t * 40) * 0.35).astype(np.float32)


def build_audio(total):
    n = int(total * SR)
    voice = np.zeros(n, np.float32)
    for (f, i, o), s in zip(VOICE, VSTART):
        seg = load_audio(os.path.join(SRC, f), i, o - i)
        seg = seg * env(len(seg), 0.008, 0.012)
        a = int(s * SR)
        if a >= n:
            continue
        seg = seg[: n - a]
        voice[a:a + len(seg)] += seg
    # voice to ~ -16 LUFS-ish by RMS of active parts
    act = np.abs(voice) > 0.01
    rms = np.sqrt(np.mean(voice[act] ** 2)) if act.any() else 0.1
    voice *= 0.16 / rms

    music = load_audio(MUSIC, MUSIC_OFFSET, total + 0.5)[:n]
    music = np.pad(music, (0, n - len(music)))
    # ducking from smoothed voice envelope
    e = np.abs(voice)
    win = int(0.15 * SR)
    e = np.convolve(e, np.ones(win) / win, mode="same")
    duck = np.where(e > 0.012, 0.19, 0.40).astype(np.float32)
    duck = np.convolve(duck, np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
    mrms = np.sqrt(np.mean(music ** 2)) + 1e-9
    music = music * (0.16 / mrms) * duck
    music[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    fo = int(0.6 * SR)
    music[-fo:] *= np.linspace(1, 0, fo)

    fx = np.zeros(n, np.float32)

    def put(sig, t, g=1.0):
        a = int(max(t, 0) * SR)
        if a >= n:
            return
        s = sig[: n - a]
        fx[a:a + len(s)] += s * g

    wh, hit, sp, pop = sfx_whoosh(), sfx_hit(), sfx_sparkle(), sfx_pop()
    for sh in SHOTS:
        t = sh["t"][0]
        if sh["tr"] == "whip":
            put(wh, t - 0.16, 0.9)
        elif sh["tr"] == "flash":
            put(hit, t, 0.8)
            put(sp, t, 0.8)
        elif sh["tr"] in ("punch", "open"):
            put(hit, t, 0.45)
    for c in CAPS:
        put(pop, c["t"][0], 0.7)
    put(sp, BADGE_T + 0.1, 0.8)
    put(sp, T_BUTTON, 1.0)
    put(hit, T_MEGA + 0.18, 1.0)
    put(sp, T_MEGA + 0.18, 1.0)
    put(pop, T_WA, 0.9)
    put(sp, T_WA, 0.7)

    mix = voice + music + fx
    peak = np.abs(mix).max()
    if peak > 0.95:
        mix *= 0.95 / peak
    return mix


# ---------------------------------------------------------------- render
def main():
    total = END if LIMIT is None else min(END, LIMIT)
    nfr = int(round(total * FPS))
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    wav = OUT + ".wav.f32"
    build_audio(total).astype(np.float32).tofile(wav)
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", wav,
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
        "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)

    fi = 0
    for si, sh in enumerate(SHOTS):
        a, b = sh["t"]
        f0, f1 = int(round(a * FPS)), int(round(b * FPS))
        f1 = min(f1, nfr)
        n = f1 - f0
        if n <= 0:
            continue
        if sh["kind"] == "broll":
            frames = decode(S, sh["src"], n, sh["sp"])
            centers = None
        else:
            file, st = sync(a + 0.5 / FPS)
            frames = decode(file, st, n)
            centers = track_faces(frames) if sh["kind"] == "face" else None
        for k in range(n):
            t = (f0 + k) / FPS
            u = k / max(n - 1, 1)
            z0, z1 = sh["z"]
            z = z0 + (z1 - z0) * ease_out(u * 0.9 + 0.1 * u)
            dx = 0.0
            tk = k / FPS
            if sh["tr"] in ("punch", "open"):
                z *= 1 + 0.10 * (1 - ease_out(tk / 0.22))
            if sh["tr"] == "whip":
                dx = -W * 0.04 * (1 - ease_out(tk / 0.20))
                z *= 1 + 0.08 * (1 - ease_out(tk / 0.20))
            if sh["kind"] == "face":
                cx, cy = centers[k]
                cy = cy + 0.07 / z     # keep a bit of chest, face above centre
            elif sh["kind"] == "box":
                cx, cy = sh["c"]
            else:
                cx, cy = 0.5, 0.5
            img = crop_zoom(frames[k], cx, cy, z, dx)
            if sh["tr"] == "whip" and tk < 0.2:
                ks = int(1 + 60 * (1 - ease_out(tk / 0.2)))
                img = cv2.blur(img, (ks, 1))
            fr = grade(img)
            snow(fr, t)

            # white flash
            if sh["tr"] == "flash":
                fl = max(0.0, 1 - tk / 0.18) * (0.75 if sh["tr"] == "flash" else 0.9)
                fr[:] = fr * (1 - fl) + fl

            # badge (top)
            if t >= BADGE_T:
                p = back_out((t - BADGE_T) / 0.35)
                overlay(fr, BADGE, W / 2, 300 - 120 * (1 - ease_out((t - BADGE_T) / 0.3)), 0.6 + 0.4 * p, min(1, (t - BADGE_T) / 0.15))

            # captions
            for c, im in zip(CAPS, CAP_IMG):
                ta, tb = c["t"]
                if ta <= t < tb:
                    pin = (t - ta) / 0.26
                    pout = (tb - t) / 0.10
                    s = 0.55 + 0.45 * back_out(pin)
                    al = min(1.0, pin * 3, pout)
                    if b - tb < 1e-3 and tb < END - 0.01:
                        al = min(1.0, pin * 3)      # cut with the shot
                    rot = 2.0 * (1 - ease_out(pin)) * (-1 if CAPS.index(c) % 2 else 1)
                    overlay(fr, im, W / 2, c["y"], s, al, rot)

            # 1+1 slam
            if T_MEGA <= t < T1:
                tm = t - T_MEGA
                s = 1.0 + 1.3 * (1 - ease_out(tm / 0.18)) if tm < 0.18 else back_out(min(1, (tm - 0.18) / 0.2) * 0.3 + 0.7, 2.5)
                s *= 1 + 0.03 * math.sin(tm * 2 * math.pi * 1.95)
                al = min(1, tm / 0.08, (T1 - t) / 0.08)
                shake = 14 * math.sin(tm * 90) * max(0.0, 1 - (tm - 0.18) / 0.25) if tm > 0.18 else 0
                overlay(fr, MEGA, W / 2 + shake, 1240, s * 0.9, al, -4)

            # CTA: button + arrow + ring + whatsapp
            if t >= T_BUTTON:
                tb_ = t - T_BUTTON
                s = 0.4 + 0.6 * back_out(tb_ / 0.32)
                pulse = 1 + 0.04 * math.sin(tb_ * 2 * math.pi * 1.95) * min(1, tb_ / 0.5)
                by = 1420
                overlay(fr, BUTTON, W / 2, by, s * pulse, min(1, tb_ / 0.12))
                if tb_ > 0.25:
                    bounce = 22 * abs(math.sin((tb_ - 0.25) * math.pi * 1.95))
                    overlay(fr, ARROW, W / 2, by + 150 + bounce, 1.0, min(1, (tb_ - 0.25) / 0.15))
                ph = (tb_ % 1.0)
                if tb_ > 0.4:
                    rg = ring(60 + 260 * ease_out(ph), 10 * (1 - ph) + 2, 0.6 * (1 - ph))
                    overlay(fr, rg, W / 2, by, 1.0, 1.0)
            if t >= T_WA:
                tw_ = t - T_WA
                overlay(fr, WA, W / 2, 1220 + 60 * (1 - ease_out(tw_ / 0.3)), 0.5 + 0.5 * back_out(tw_ / 0.32), min(1, tw_ / 0.12))

            # fade out last 0.25s? keep last frame readable: no fade
            out8 = (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)
            enc.stdin.write(out8.tobytes())
            fi += 1
        print(f"shot {si + 1}/{len(SHOTS)} done ({fi}/{nfr} frames)", flush=True)
        if fi >= nfr:
            break
    enc.stdin.close()
    enc.wait()
    os.remove(wav)
    print("OK", OUT, fi, "frames")


if __name__ == "__main__":
    main()

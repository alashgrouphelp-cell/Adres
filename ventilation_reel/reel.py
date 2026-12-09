#!/usr/bin/env python3
"""Vertical ad reel (9:16, 1080x1920, 30 fps) for Тепло Сервис — attic ventilation.

Structure (output seconds):
  0.0 – 5.1   hook: on-camera question "does your window sweat, do corners go mouldy?"
  5.1 – 14.4  problem: voice-over over attic footage, problem words as red pills
 14.4 – 24.1  solution: brand reveal on the music drop, installation footage,
              checklist of what the voice-over says the team does
 24.1 – 29.5  offer / call: on-camera "trust a reliable team", WhatsApp button
 29.5 – 33.0  end card: logo + animated "Напишите в WhatsApp" button

Every caption is the speaker's own words (Kazakh), transcribed and checked by
hand; nothing outside the recordings is claimed.

Usage: python3 reel.py SRC_DIR SFX_DIR OUT.mp4 [--logo logo.png]
SRC_DIR holds the Drive files (IMG_90xx.MOV, e0bf.mp4) and music_130.mp3.
"""
import argparse
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
DUR = 33.0
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
FONT_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

YELLOW = (255, 206, 28)
RED = (255, 66, 66)
WHITE = (255, 255, 255)
GREEN = (37, 211, 102)
DARK = (14, 16, 20)

# music: Tech House vibes (Mixkit), 123 BPM; the louder section starts at
# 15.645 s of the track and is placed on the brand reveal (14.38 s).
MUSIC_FILE = "music_130.mp3"
MUSIC_OFFSET = 1.265
BEAT = 60 / 123

# ---------------------------------------------------------------- grading
GRADE = {
    "natural": "eq=contrast=1.05:saturation=1.08:gamma=0.98,colorbalance=rm=0.02:bm=-0.02",
    "warm": "eq=contrast=1.09:saturation=1.14:gamma=0.96,colorbalance=rs=0.02:rm=0.03:bm=-0.03:bh=-0.02",
    "problem": "eq=contrast=1.12:saturation=0.55:brightness=-0.05:gamma=0.92,colorbalance=bs=0.07:bm=0.04:rs=-0.03",
    "roof": "eq=contrast=1.12:saturation=1.18:gamma=0.94,colorbalance=rm=0.03:bh=-0.03,unsharp=5:5:0.8",
    "endbg": "eq=contrast=1.08:saturation=1.2:gamma=0.9:brightness=-0.06,unsharp=5:5:0.6",
}

# ---------------------------------------------------------------- shots
# t0/t1 output time; src start; speed (number or [(t_rel, speed), ...]);
# zoom (z0, z1) over the shot; focus = point kept in frame (0..1); trans = in-transition
SHOTS = [
    dict(t0=0.000, t1=2.920, file="IMG_9045.MOV", src=1.92, zoom=(1.30, 1.24), focus=(0.42, 0.58),
         grade="natural", trans="hook"),
    dict(t0=2.920, t1=5.111, file="IMG_9045.MOV", src=4.84, zoom=(1.62, 1.70), focus=(0.40, 0.57),
         grade="natural", trans="punch"),
    dict(t0=5.111, t1=7.063, file="IMG_9040.MOV", src=0.30, zoom=(1.0, 1.12), focus=(0.55, 0.5),
         grade="warm", trans="punch"),
    dict(t0=7.063, t1=9.014, file="IMG_9031.MOV", src=0.40, zoom=(1.16, 1.0), focus=(0.5, 0.5),
         grade="warm", trans="cut"),
    dict(t0=9.014, t1=9.990, file="IMG_9028.MOV", src=0.80, zoom=(1.0, 1.08), focus=(0.5, 0.45),
         grade="warm", trans="punch"),
    dict(t0=9.990, t1=11.453, file="IMG_9047.MOV", src=9.0, zoom=(1.05, 1.18), focus=(0.5, 0.5),
         grade="problem", trans="cut"),
    dict(t0=11.453, t1=12.916, file="IMG_9029.MOV", src=0.6, zoom=(1.12, 1.02), focus=(0.5, 0.5),
         grade="problem", trans="punch"),
    dict(t0=12.916, t1=14.380, file="IMG_9035.MOV", src=0.2, speed=0.9, zoom=(1.0, 1.12), focus=(0.5, 0.6),
         grade="problem", trans="cut"),
    # --- brand reveal on the drop
    dict(t0=14.380, t1=15.843, file="IMG_9030.MOV", src=1.45,
         speed=[(0.0, 1.8), (0.42, 1.8), (0.62, 0.45), (2.0, 0.45)],
         zoom=(1.18, 1.04), focus=(0.5, 0.45), grade="warm", trans="flash"),
    dict(t0=15.843, t1=16.818, file="IMG_9033.MOV", src=0.7, speed=1.3, zoom=(1.0, 1.1), focus=(0.5, 0.55),
         grade="warm", trans="punch"),
    dict(t0=16.818, t1=17.794, file="IMG_9048.MOV", src=0.25, zoom=(1.12, 1.2), focus=(0.5, 0.5),
         grade="warm", trans="cut"),
    dict(t0=17.794, t1=18.770, file="IMG_9049.MOV", src=0.6, zoom=(1.1, 1.0), focus=(0.5, 0.5),
         grade="warm", trans="punch"),
    dict(t0=18.770, t1=20.233, file="IMG_9034.MOV", src=1.25,
         speed=[(0.0, 1.5), (0.3, 1.5), (0.5, 0.6), (2.0, 0.6)],
         zoom=(1.0, 1.08), focus=(0.5, 0.5), grade="warm", trans="cut"),
    dict(t0=20.233, t1=21.208, file="IMG_9036.MOV", src=0.4, speed=0.8, zoom=(1.15, 1.02), focus=(0.5, 0.55),
         grade="warm", trans="punch"),
    dict(t0=21.208, t1=22.184, file="e0bf.mp4", src=35.9, zoom=(1.0, 1.1), focus=(0.5, 0.45),
         grade="roof", trans="punch"),
    dict(t0=22.184, t1=23.160, file="e0bf.mp4", src=39.1, zoom=(1.08, 1.0), focus=(0.5, 0.5),
         grade="roof", trans="cut"),
    dict(t0=23.160, t1=24.135, file="e0bf.mp4", src=47.2, zoom=(1.0, 1.08), focus=(0.5, 0.5),
         grade="roof", trans="punch"),
    # --- call
    dict(t0=24.135, t1=27.000, file="IMG_9050.MOV", src=0.785, zoom=(1.0, 1.07), focus=(0.46, 0.45),
         grade="natural", trans="punch"),
    dict(t0=27.000, t1=29.500, file="IMG_9050.MOV", src=3.65, zoom=(1.48, 1.55), focus=(0.46, 0.50),
         grade="natural", trans="punch"),
    # --- end card background
    dict(t0=29.500, t1=DUR, file="e0bf.mp4", src=1.0, zoom=(1.05, 1.18), focus=(0.4, 0.5),
         grade="endbg", trans="flash"),
]

# voice: (file, src_start, src_end, out_start)
VOICE = [
    ("IMG_9045.MOV", 1.92, 7.03, 0.0),
    ("IMG_9047.MOV", 0.85, 19.90, 5.11),
    ("IMG_9050.MOV", 0.95, 6.05, 24.30),
]

# sound effects: (name, time, gain dB)
SFX = [
    ("impact", 0.02, -9), ("whoosh_short", 0.0, -16),
    ("pop", 1.42, -17), ("pop", 2.36, -17),
    ("whoosh_short", 2.84, -17),
    ("whoosh", 4.92, -15),
    ("whoosh_short", 8.94, -19), ("whoosh", 11.30, -18),
    ("pop", 11.86, -15), ("pop", 12.56, -15), ("pop", 13.16, -15),
    ("riser", 13.28, -17), ("impact", 14.36, -7),
    ("whoosh_short", 15.76, -18), ("whoosh_short", 17.71, -19),
    ("pop", 17.14, -15), ("pop", 17.62, -15),
    ("whoosh", 18.63, -19), ("whoosh_short", 20.15, -19), ("whoosh", 21.07, -18),
    ("pop", 22.18, -15), ("whoosh_short", 23.08, -19), ("whoosh", 24.00, -18),
    ("whoosh_short", 26.92, -18), ("pop", 27.98, -14),
    ("whoosh", 29.36, -14), ("impact", 29.48, -11),
    ("pop", 29.78, -15), ("pop", 30.32, -15), ("click", 31.30, -10), ("pop", 31.32, -18),
]

# captions: list of chunks; each chunk = list of lines; line = list of
# (word, t, style) with style "" | "big" | "hl" (yellow) | "bad" (red);
# a chunk shows from its first word until the next chunk (or `end`).
C = []


def chunk(lines, end=None, anchor=1400):
    C.append(dict(lines=lines, end=end, anchor=anchor))


A, B, D = -1.92, 4.26, 23.35   # src->out offsets of the three voice takes
chunk([[("ҮЙЛЕРІҢІЗДІҢ", 2.00 + A, ""), ("ТЕРЕЗЕСІ", 2.86 + A, "")],
       [("ТЕРЛЕЙ", 3.34 + A, "hl big"), ("МЕ?", 3.56 + A, "hl big")]])
chunk([[("БҰРЫШТАР", 3.78 + A, "")], [("КӨГЕРЕ", 4.28 + A, "hl big"), ("МЕ?", 4.56 + A, "hl big")]])
chunk([[("ОНЫҢ", 4.90 + A, ""), ("СЕБЕБІ —", 5.24 + A, "")],
       [("ВЕНТИЛЯЦИЯНЫҢ", 5.58 + A, "hl big")],
       [("ДҰРЫС", 6.30 + A, "big"), ("БОЛМАУЫ", 6.46 + A, "big")]], end=5.11)
chunk([[("ҚАЗІРГІ", 0.96 + B, ""), ("ҮЙЛЕРДІ", 1.68 + B, "")],
       [("УТЕПЛЕНИЕМЕН", 2.08 + B, "hl big")], [("САЛЫП,", 2.70 + B, "")]])
chunk([[("ПЯТИКАМЕРНЫЙ", 3.04 + B, "hl big")], [("ТЕРЕЗЕ", 3.74 + B, "big")],
       [("ҚОЙЫЛАДЫ", 4.10 + B, "")]])
chunk([[("ЖЫЛУ", 4.66 + B, "hl big")], [("САҚТАЛАДЫ,", 4.88 + B, "big")]])
chunk([[("АУА", 5.52 + B, ""), ("АЙНАЛЫМЫ", 5.78 + B, "")],
       [("ДҰРЫС", 6.14 + B, "bad big"), ("БОЛМАЙДЫ", 6.42 + B, "bad big")]])
chunk([[("СОНЫҢ", 6.88 + B, ""), ("САЛДАРЫНАН", 7.20 + B, "")],
       [("КОНДЕНСАТ,", 7.60 + B, "bad big")]])
chunk([[("ЗЕҢ", 8.30 + B, "bad big"), ("ЖӘНЕ", 8.70 + B, "")],
       [("АУЫР", 8.90 + B, "bad big"), ("АУА", 9.32 + B, "bad big")],
       [("ПАЙДА", 9.50 + B, ""), ("БОЛАДЫ", 9.80 + B, "")]], end=14.38)
# 14.38–15.5: "Тепло Сервис" is shown by the logo slam instead of a caption
chunk([[("ҮЙІҢІЗГЕ", 11.26 + B, ""), ("ДҰРЫС", 11.72 + B, "")],
       [("ВЕНТИЛЯЦИЯ", 12.08 + B, "hl big")], [("ЖҮЙЕСІН", 12.48 + B, "big")]])
chunk([[("ЖОБАЛАП,", 12.88 + B, "hl big")], [("ОРНАТЫП", 13.36 + B, "hl big")],
       [("БЕРЕДІ", 13.94 + B, "")]])
chunk([[("ВЕНТИЛЯЦИЯНЫ", 14.38 + B, "")],
       [("КЕЗ", 15.10 + B, "big"), ("КЕЛГЕН", 15.35 + B, "big")], [("ЖЕРГЕ", 15.64 + B, "big")]])
chunk([[("ҚОЮҒА", 15.98 + B, "")], [("БОЛМАЙДЫ", 16.36 + B, "bad big")]])
chunk([[("ОНЫҢ", 16.84 + B, ""), ("ӨЗ", 17.36 + B, "")],
       [("ОРНЫ", 17.60 + B, "hl big"), ("БАР", 17.78 + B, "hl big")]])
chunk([[("БІЗ", 17.92 + B, ""), ("ОНЫ", 18.36 + B, ""), ("ҚАЛАЙ", 18.54 + B, "")],
       [("ЖАСАУ", 18.84 + B, "big")]])
chunk([[("КЕРЕК", 19.06 + B, ""), ("ЕКЕНІН", 19.22 + B, "")],
       [("БІЛЕМІЗ", 19.36 + B, "hl big")]], end=24.135)
chunk([[("ҮЙІҢІЗДІҢ", 1.10 + D, "")], [("ВЕНТИЛЯЦИЯСЫН", 1.50 + D, "big")]])
chunk([[("СЕНІМДІ", 2.20 + D, "hl big")], [("КОМАНДАҒА", 2.68 + D, "hl big")],
       [("ТАПСЫРЫҢЫЗ", 3.22 + D, "")]])
chunk([[("ТОЛЫҚ", 3.70 + D, ""), ("АҚПАРАТ", 3.95 + D, "")], [("АЛУ", 4.20 + D, ""), ("ҮШІН", 4.32 + D, "")]],
      anchor=1270)
chunk([[("ТӨМЕНДЕГІ", 4.60 + D, "")], [("СІЛТЕМЕГЕ", 5.06 + D, "big")],
       [("БАСЫҢЫЗ", 5.46 + D, "hl big")]], end=29.5, anchor=1270)

for i, c in enumerate(C):
    c["t0"] = c["lines"][0][0][1] - 0.04
    if c["end"] is None:
        c["end"] = C[i + 1]["lines"][0][0][1] - 0.04 if i + 1 < len(C) else DUR


# ---------------------------------------------------------------- helpers
def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def back_out(t, s=1.9):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


@lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


def over(frame, rgba, x, y, alpha=1.0):
    """Alpha-composite an RGBA numpy image onto frame at (x, y)."""
    if alpha <= 0:
        return
    h, w = rgba.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] * (alpha / 255.0)
    dst = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (src[..., :3] * a + dst * (1 - a)).astype(np.uint8)


def over_scaled(frame, rgba, cx, cy, scale, alpha=1.0):
    if scale <= 0.01 or alpha <= 0:
        return
    h, w = rgba.shape[:2]
    if abs(scale - 1) > 0.01:
        rgba = cv2.resize(rgba, (max(1, int(w * scale)), max(1, int(h * scale))),
                          interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
        h, w = rgba.shape[:2]
    over(frame, rgba, cx - w / 2, cy - h / 2, alpha)


def text_img(text, size, fill, path=FONT_BLACK, stroke=0, stroke_fill=(0, 0, 0), shadow=True, squeeze=0.92):
    f = font(path, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    pad = int(size * 0.25) + stroke
    img = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((pad - l, pad - t), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    if shadow:
        a = img.split()[3]
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sh.putalpha(a.filter(ImageFilter.GaussianBlur(size * 0.08)).point(lambda v: int(v * 0.75)))
        out = Image.new("RGBA", img.size, (0, 0, 0, 0))
        out.alpha_composite(sh, (0, int(size * 0.05)))
        out.alpha_composite(img)
        img = out
    if squeeze != 1:
        img = img.resize((int(img.width * squeeze), img.height), Image.LANCZOS)
    return img


# ---------------------------------------------------------------- captions
STYLE_COL = {"": WHITE, "big": WHITE, "hl": YELLOW, "bad": RED}


@lru_cache(None)
def word_sprite(word, style, size):
    col = WHITE
    for k in ("hl", "bad"):
        if k in style.split():
            col = STYLE_COL[k]
    img = text_img(word, size, col, stroke=max(4, size // 14), stroke_fill=(0, 0, 0))
    return np.array(img)


def layout(chunk_):
    """Word sprites + their final centres. Lines are stacked upwards from anchor."""
    rows = []
    for line in chunk_["lines"]:
        big = any("big" in s for _, _, s in line)
        size = 108 if big else 62
        sprites = [word_sprite(w, s, size) for w, _, s in line]
        gap = -int(size * 0.18)
        width = sum(s.shape[1] for s in sprites) + gap * (len(sprites) - 1)
        k = min(1.0, 860 / width)
        rows.append((line, sprites, gap, width, k, size))
    items = []
    y = chunk_["anchor"]
    for line, sprites, gap, width, k, size in reversed(rows):
        lh = int(size * 1.02 * k)
        cy = y - lh / 2
        x = 520 - width * k / 2
        for (w, t, s), spr in zip(line, sprites):
            sw = spr.shape[1] * k
            items.append(dict(spr=spr, k=k, cx=x + sw / 2, cy=cy, t=t))
            x += sw + gap * k
        y -= lh
    return items


LAYOUTS = [layout(c) for c in C]


def draw_captions(frame, t):
    for c, items in zip(C, LAYOUTS):
        if not (c["t0"] <= t < c["end"]):
            continue
        fade = min(1.0, (c["end"] - t) / 0.07)
        for it in items:
            dt = t - (it["t"] - 0.04)
            if dt < 0:
                continue
            a = min(1.0, dt / 0.07) * fade
            s = it["k"] * (0.55 + 0.45 * back_out(dt / 0.2))
            over_scaled(frame, it["spr"], it["cx"], it["cy"] + 18 * (1 - ease_out(dt / 0.15)), s, a)


# ---------------------------------------------------------------- graphics
def pill(text, fill, icon=None, icon_fill=None, size=50, txt=WHITE, h=None, pad_x=34, radius=None):
    f = font(FONT_BLACK, size)
    tw = int(f.getlength(text) * 0.94)
    h = h or int(size * 1.9)
    iw = h if icon else 0
    w = tw + 2 * pad_x + iw
    img = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 21, 15 + w, 21 + h), radius or h // 2, fill=(0, 0, 0, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), radius or h // 2, fill=fill)
    x = 15 + pad_x // 2
    if icon:
        r = int(h * 0.36)
        cx, cy = x + h // 2 - 4, 15 + h // 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=icon_fill or WHITE)
        g = font(FONT_SYM, int(r * 1.35))
        d.text((cx, cy + 1), icon, font=g, fill=fill, anchor="mm")
        x += iw
    t_img = text_img(text, size, txt, shadow=False, squeeze=0.94)
    img.alpha_composite(t_img, (int(x + pad_x // 2 - size * 0.25 * 0.94), int(15 + h / 2 - t_img.height / 2)))
    return np.array(img)


def logo_lockup(scale=1.0, logo_path=None):
    """Brand mark: turbine-ventilator icon + ТЕПЛО / СЕРВИС wordmark."""
    if logo_path:
        img = Image.open(logo_path).convert("RGBA")
        k = 300 * scale / img.height
        return np.array(img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS))
    s = 4  # supersample
    R = int(110 * scale) * s
    icon = Image.new("RGBA", (2 * R + 8 * s, 2 * R + 8 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    c = R + 4 * s
    d.ellipse((c - R, c - R, c + R, c + R), fill=YELLOW)
    blades = 7
    for i in range(blades):
        a0 = i * 360 / blades
        box = (c - R * 0.78, c - R * 0.78, c + R * 0.78, c + R * 0.78)
        d.arc(box, a0, a0 + 38, fill=DARK, width=int(R * 0.16))
        ang = np.radians(a0 + 38)
        x1, y1 = c + np.cos(ang) * R * 0.78, c + np.sin(ang) * R * 0.78
        x2, y2 = c + np.cos(ang + 0.9) * R * 0.25, c + np.sin(ang + 0.9) * R * 0.25
        d.line((x1, y1, x2, y2), fill=DARK, width=int(R * 0.13))
    d.ellipse((c - R * 0.2, c - R * 0.2, c + R * 0.2, c + R * 0.2), fill=DARK)
    icon = icon.resize((icon.width // s, icon.height // s), Image.LANCZOS)
    t1 = text_img("ТЕПЛО", int(118 * scale), WHITE, shadow=False, squeeze=0.9)
    t2 = text_img("СЕРВИС", int(118 * scale), YELLOW, shadow=False, squeeze=0.9)
    gap = int(24 * scale)
    tw = max(t1.width, t2.width)
    th = int(t1.height * 0.78) + t2.height
    w = icon.width + gap + tw
    h = max(icon.height, th)
    img = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
    img.alpha_composite(icon, (20, 20 + (h - icon.height) // 2))
    ty = 20 + (h - th) // 2
    img.alpha_composite(t1, (20 + icon.width + gap, ty))
    img.alpha_composite(t2, (20 + icon.width + gap, ty + int(t1.height * 0.78)))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.7)))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 6))
    out.alpha_composite(img)
    return np.array(out)


def wa_button(width=860, h=150, size=58, text="WHATSAPP-ҚА ЖАЗЫҢЫЗ"):
    s = 2
    img = Image.new("RGBA", ((width + 40) * s, (h + 40) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20 * s, 28 * s, (20 + width) * s, (28 + h) * s), h * s // 2, fill=(0, 0, 0, 110))
    img = img.filter(ImageFilter.GaussianBlur(10 * s))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20 * s, 20 * s, (20 + width) * s, (20 + h) * s), h * s // 2, fill=GREEN)
    # WhatsApp-style glyph: speech bubble ring with a handset
    cx, cy, r = (20 + h * 0.62) * s, (20 + h / 2) * s, h * 0.3 * s
    lw = int(h * 0.055 * s)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE, width=lw)
    d.polygon([(cx - r * 0.95, cy + r * 1.05), (cx - r * 0.78, cy + r * 0.45), (cx - r * 0.35, cy + r * 0.9)], fill=WHITE)
    g = font(FONT_SYM, int(r * 1.05))
    d.text((cx, cy + r * 0.04), "✆", font=g, fill=WHITE, anchor="mm")
    img = img.resize((width + 40, h + 40), Image.LANCZOS)
    t = text_img(text, size, WHITE, shadow=False, squeeze=0.92)
    left, right = 20 + h * 1.02, 20 + width - h * 0.38
    if t.width > right - left:
        t = t.resize((int(right - left), t.height), Image.LANCZOS)
    tx = left + (right - left - t.width) / 2
    img.alpha_composite(t, (int(tx), int(20 + h / 2 - t.height / 2)))
    return np.array(img)


def ring_img(width, h):
    img = Image.new("RGBA", (width + 40, h + 40), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((20, 20, 20 + width, 20 + h), h // 2, outline=GREEN + (255,), width=6)
    return np.array(img)


def vignette():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = ((xx - W / 2) / (W / 2)) ** 2 * 0.8 + ((yy - H / 2) / (H / 2)) ** 2
    return (1 - 0.22 * np.clip(r - 0.25, 0, 1.5) / 1.5)[..., None]


def gradient(top, bottom, h0, h1, a0, a1):
    g = np.zeros((H, W, 4), np.uint8)
    ys = np.clip((np.arange(H) - h0) / (h1 - h0), 0, 1)
    g[..., 3] = (a0 + (a1 - a0) * ys)[:, None].astype(np.uint8)
    g[..., :3] = 0
    return g


# ---------------------------------------------------------------- video io
def probe_fps(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate", "-of", "default=nw=1:nk=1", str(path)],
                       capture_output=True, text=True).stdout.strip()
    a, b = r.splitlines()[0].split("/")
    return float(a) / float(b)


def src_time(shot, tr):
    """Source seconds consumed after tr output seconds (integral of the speed curve)."""
    sp = shot.get("speed", 1.0)
    if not isinstance(sp, list):
        return sp * tr
    acc, n = 0.0, 64
    dt = tr / n if tr > 0 else 0
    for i in range(n):
        x = (i + 0.5) * dt
        acc += np.interp(x, [p[0] for p in sp], [p[1] for p in sp]) * dt
    return acc


def shot_frames(shot, src_dir):
    path = Path(src_dir) / shot["file"]
    fps = probe_fps(path)
    n_out = int(round(shot["t1"] * FPS)) - int(round(shot["t0"] * FPS))
    want = [int(round(src_time(shot, i / FPS) * fps)) for i in range(n_out)]
    need = (want[-1] + 3) / fps
    vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
          + GRADE[shot["grade"]])
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{shot['src']:.3f}", "-i", str(path), "-t", f"{need:.3f}",
           "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=W * H * 3 * 2)
    k, last, out_i = -1, None, 0
    size = W * H * 3
    while out_i < n_out:
        while k < want[out_i]:
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            k += 1
        yield last
        out_i += 1
    p.stdout.close()
    p.wait()


def zoom_frame(img, z, focus):
    if abs(z - 1) < 1e-3:
        return img.copy()
    cw, ch = W / z, H / z
    x0 = min(max(focus[0] * W - cw / 2, 0), W - cw)
    y0 = min(max(focus[1] * H - ch / 2, 0), H - ch)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


# ---------------------------------------------------------------- main render
def render_video(src_dir, out_path, logo_path=None):
    vig = vignette()
    lockup = logo_lockup(1.0, logo_path)
    bad_pills = [(pill(t, RED + (255,), icon="✕", icon_fill=WHITE, size=52), tt)
                 for t, tt in (("КОНДЕНСАТ", 7.60 + B), ("ЗЕҢ", 8.30 + B), ("АУЫР АУА", 8.90 + B))]
    checks = [(pill(t, (18, 20, 24, 225), icon="✓", icon_fill=YELLOW, size=48), tt)
              for t, tt in (("ЖОБАЛАУ", 12.88 + B), ("ОРНАТУ", 13.36 + B), ("ГЕРМЕТИЗАЦИЯ", 22.18))]
    wa_small = wa_button(780, 128, 50)
    wa_big = wa_button(900, 160, 56)
    ring = ring_img(900, 160)
    tagline = text_img("ВЕНТИЛЯЦИЯ ЖҮЙЕСІН", 66, WHITE, stroke=0)
    tagline2 = text_img("ЖОБАЛАП, ОРНАТЫП БЕРЕДІ", 66, YELLOW, stroke=0)
    ru_cta = text_img("Напишите в WhatsApp", 56, WHITE, path=FONT_BOLD, squeeze=1.0)
    end_grad = gradient(0, 0, 0, H, 80, 190)
    cap_grad = gradient(0, 0, 900, 1600, 0, 120)

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
         "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), str(out_path)],
        stdin=subprocess.PIPE)

    frame_no = 0
    for shot in SHOTS:
        n0 = int(round(shot["t0"] * FPS))
        n1 = int(round(shot["t1"] * FPS))
        dur = (n1 - n0) / FPS
        for i, src in enumerate(shot_frames(shot, src_dir)):
            t = (n0 + i) / FPS
            tr = i / FPS
            z0, z1 = shot["zoom"]
            z = z0 + (z1 - z0) * ease_io(tr / dur)
            tri = shot["trans"]
            if tri == "punch":
                z *= 1 + 0.14 * (1 - ease_out(tr / 0.2))
            elif tri == "hook":
                z *= 1 + 0.28 * (1 - ease_out(tr / 0.35))
            elif tri == "flash":
                z *= 1 + 0.10 * (1 - ease_out(tr / 0.4))
            img = zoom_frame(src, z, shot["focus"])
            if tri in ("punch", "hook") and tr < 0.1:
                # zoom blur on the first frames of a punch-in
                k = 1 - tr / 0.1
                bl = zoom_frame(img, 1.06, (0.5, 0.5))
                img = cv2.addWeighted(img, 1 - 0.5 * k, bl, 0.5 * k, 0)
            img = (img.astype(np.float32) * vig).astype(np.uint8)
            if tri == "flash" and tr < 0.25:
                k = (1 - tr / 0.25) ** 1.5 * 0.85
                img = (img * (1 - k) + 255 * k).astype(np.uint8)

            # ------- graphics layers
            if t < 29.5:
                over(img, cap_grad, 0, 0)
            # problem pills
            for j, (p, tt) in enumerate(bad_pills):
                dt = t - tt
                if dt >= 0 and t < 14.38:
                    a = min(1, dt / 0.08)
                    x = 70 - 120 * (1 - ease_out(dt / 0.22))
                    s = 0.8 + 0.2 * back_out(dt / 0.25)
                    ph, pw = p.shape[:2]
                    over_scaled(img, p, x + pw / 2, 300 + j * 118 + ph / 2, s, a)
            # brand slam -> badge
            if 14.38 <= t < 29.5:
                dt = t - 14.38
                lh, lw = lockup.shape[:2]
                big_c = (540, 560)
                badge_s = 0.42
                badge_c = (70 + lw * badge_s / 2, 245 + lh * badge_s / 2)
                if dt < 1.45:
                    s = 1.0 + 0.5 * (1 - ease_out(dt / 0.22))
                    over_scaled(img, lockup, *big_c, s, min(1, dt / 0.06))
                else:
                    m = ease_io((dt - 1.45) / 0.35)
                    cx = big_c[0] + (badge_c[0] - big_c[0]) * m
                    cy = big_c[1] + (badge_c[1] - big_c[1]) * m
                    over_scaled(img, lockup, cx, cy, 1 + (badge_s - 1) * m)
            # checklist
            for j, (p, tt) in enumerate(checks):
                dt = t - tt
                if dt >= 0 and t < 24.135 + 0.25:
                    out = max(0.0, t - 24.135) / 0.25
                    a = min(1, dt / 0.08) * (1 - out)
                    ph, pw = p.shape[:2]
                    x = 70 - 140 * (1 - ease_out(dt / 0.22)) - 200 * ease_io(out)
                    s = 0.8 + 0.2 * back_out(dt / 0.25)
                    over_scaled(img, p, x + pw / 2, 370 + j * 108 + ph / 2, s, a)
            # captions
            draw_captions(img, t)
            # WhatsApp CTA during the call
            if 27.95 <= t < 29.5:
                dt = t - 27.95
                s = (0.7 + 0.3 * back_out(dt / 0.3)) * (1 + 0.035 * np.sin(dt * 9) * (dt > 0.3))
                over_scaled(img, wa_small, 520, 1420 + 60 * (1 - ease_out(dt / 0.3)), s, min(1, dt / 0.1))
            # end card
            if t >= 29.5:
                dt = t - 29.5
                over(img, end_grad, 0, 0, min(1, dt / 0.25))
                over_scaled(img, lockup, 540, 560, 1.15 * (0.6 + 0.4 * back_out((dt - 0.25) / 0.35)),
                            min(1, max(0, dt - 0.25) / 0.1))
                for k_, (tg, y, d0) in enumerate(((tagline, 800, 0.75), (tagline2, 880, 0.9))):
                    e = ease_out((dt - d0) / 0.3)
                    over_scaled(img, np.array(tg), 520, y + 40 * (1 - e), 1.0, e)
                e = (dt - 0.8)
                if e > 0:
                    press = 1 - 0.07 * np.exp(-((t - 31.33) / 0.06) ** 2)
                    pulse = 1 + 0.03 * np.sin((t - 30.3) * 7) * (t > 30.6)
                    # pulsing outline rings
                    for ring_k in range(2):
                        ph_ = ((t - 30.4) * 0.9 + ring_k * 0.5) % 1.0
                        if t > 30.4:
                            over_scaled(img, ring, 520, 1130, 1 + 0.16 * ph_, 0.9 * (1 - ph_))
                    over_scaled(img, wa_big, 520, 1130 + 80 * (1 - ease_out(e / 0.3)),
                                (0.75 + 0.25 * back_out(e / 0.35)) * press * pulse, min(1, e / 0.1))
                    ee = ease_out((dt - 1.05) / 0.3)
                    over_scaled(img, np.array(ru_cta), 520, 1290 + 30 * (1 - ee), 1.0, ee)
                # tap indicator
                tt = t - 31.25
                if 0 <= tt < 0.6:
                    ov = np.zeros((300, 300, 4), np.uint8)
                    rr = int(30 + 110 * ease_out(tt / 0.6))
                    cv2.circle(ov, (150, 150), rr, (255, 255, 255, int(230 * (1 - tt / 0.6))), 8, cv2.LINE_AA)
                    cv2.circle(ov, (150, 150), 34, (255, 255, 255, int(200 * (1 - tt / 0.6))), -1, cv2.LINE_AA)
                    over(img, ov, 760 - 150, 1150 - 150)
            enc.stdin.write(img.tobytes())
            frame_no += 1
        print(f"{shot['file']:14s} {shot['t0']:6.2f}-{shot['t1']:6.2f}", flush=True)
    enc.stdin.close()
    enc.wait()
    return frame_no


def render_audio(src_dir, sfx_dir, out_wav):
    src_dir, sfx_dir = Path(src_dir), Path(sfx_dir)
    inputs, parts = [], []
    for i, (f, a, b, t) in enumerate(VOICE):
        inputs += ["-i", str(src_dir / f)]
        d = int(t * 1000)
        parts.append(
            f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=mono,"
            f"afade=t=in:d=0.03,afade=t=out:st={b - a - 0.06:.3f}:d=0.06,adelay={d}|{d}[v{i}]")
    nv = len(VOICE)
    voice_mix = "".join(f"[v{i}]" for i in range(nv))
    parts.append(
        f"{voice_mix}amix=inputs={nv}:normalize=0,"
        "highpass=f=85,lowpass=f=13000,afftdn=nr=14:nf=-50:tn=1,"
        "equalizer=f=220:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=2.5,"
        "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,"
        "loudnorm=I=-15:TP=-1.5:LRA=7,aresample=48000,"
        f"apad=whole_dur={DUR},asplit=2[voice][key]")
    mi = nv
    inputs += ["-i", str(src_dir / MUSIC_FILE)]
    parts.append(
        f"[{mi}:a]atrim={MUSIC_OFFSET}:{MUSIC_OFFSET + DUR},asetpts=PTS-STARTPTS,aresample=48000,"
        f"volume=-9dB,afade=t=in:d=0.15,afade=t=out:st={DUR - 1.1}:d=1.1[mus]")
    parts.append("[mus][key]sidechaincompress=threshold=0.025:ratio=6:attack=25:release=350:makeup=1[duck]")
    sfx_labels = []
    for j, (name, t, g) in enumerate(SFX):
        k = mi + 1 + j
        inputs += ["-i", str(sfx_dir / f"{name}.wav")]
        d = max(0, int(t * 1000))
        parts.append(f"[{k}:a]volume={g}dB,adelay={d}|{d}[s{j}]")
        sfx_labels.append(f"[s{j}]")
    parts.append(f"{''.join(sfx_labels)}amix=inputs={len(SFX)}:normalize=0[fx]")
    parts.append(f"[voice][duck][fx]amix=inputs=3:normalize=0,alimiter=limit=0.93,"
                 f"atrim=0:{DUR}[out]")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(";\n".join(parts))
        script = fh.name
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex_script", script,
                    "-map", "[out]", "-ac", "2", "-ar", "48000", str(out_wav)], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src_dir")
    ap.add_argument("sfx_dir")
    ap.add_argument("out")
    ap.add_argument("--logo", help="PNG logo with transparency to use instead of the drawn wordmark")
    ap.add_argument("--audio-only", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_v = out.with_suffix(".video.mp4")
    tmp_a = out.with_suffix(".audio.wav")
    render_audio(args.src_dir, args.sfx_dir, tmp_a)
    if not args.audio_only:
        n = render_video(args.src_dir, tmp_v, args.logo)
        print(f"{n} frames = {n / FPS:.2f}s")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_v), "-i", str(tmp_a),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("->", out)


if __name__ == "__main__":
    main()

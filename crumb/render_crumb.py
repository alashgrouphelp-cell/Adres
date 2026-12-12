#!/usr/bin/env python3
"""Vertical ad reel: gas-block crumb (газоблочная крошка) for roof insulation.

Structure
  A  IMG_9090  presenter, intro (with punch-in zoom on the 2nd phrase)
  B  IMG_9094  audio only (camera pointed at the ground) used as voice-over
               over drone shots DJI_0647 / DJI_0648 with animated callouts
  C  IMG_9097  presenter, call to action + WhatsApp end card

Phone clips IMG_9091-9093 are stabilized first (vidstab, two pass) into SRC_DIR/stab/*.mp4:
  vidstabdetect=shakiness=6:accuracy=15 ; vidstabtransform=smoothing=10:optzoom=2:zoomspeed=0.15

Usage: python3 render_crumb.py SRC_DIR MUSIC.mp3 OUT.mp4 [WHATSAPP_NUMBER]
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
YELLOW = (255, 214, 0)
WHITE = (255, 255, 255)
GREEN = (37, 211, 102)

SRC, MUSIC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PHONE = sys.argv[4] if len(sys.argv) > 4 else ""

# ------------------------------------------------------------------ timeline
A_DUR = 9.25                 # IMG_9090 0 .. 9.25
B_OFF = 0.0                  # IMG_9094 audio start
B_DUR = 17.45
C_SRC = 5.6                  # IMG_9097 usable length
C_DUR = 8.6                  # incl. freeze on the end card
T_B = A_DUR
T_C = A_DUR + B_DUR
TOTAL = T_C + C_DUR

# drone b-roll inside B: (file, src_start, dur)
BROLL = [  # (file, src_start, cut_at)  - hard cuts on the voice-over phrases
    ("stab/IMG_9092.mp4", 0.10, 0.00),   # "Преимущества"      - crumb close-up
    ("DJI_0647.MP4",      0.30, 1.46),   # теплоизоляция        - wide with trucks
    ("stab/IMG_9091.mp4", 0.20, 2.96),   # негорючий материал   - bags, low angle
    ("DJI_0648.MP4",      6.00, 4.32),   # небольшой вес        - pile from above
    ("stab/IMG_9093.mp4", 0.30, 5.24),   # удобство укладки     - bags, pan
    ("DJI_0647.MP4",     12.00, 6.64),   # доступная цена       - pile pass
    ("DJI_0648.MP4",      0.00, 7.74),   # приглашаем ...       - wide with trucks
    ("stab/IMG_9093.mp4", 1.80, 9.90),   # подрядчиков          - bags
    ("DJI_0648.MP4",      7.60, 11.78),  # владельцев домов     - top-down
    ("DJI_0647.MP4",      2.00, 13.22),  # прямые поставки      - trucks + bags
    ("stab/IMG_9091.mp4", 1.15, 15.36),  # опт/розница/без посредников
]

# word timings (seconds, global timeline) for captions
A_WORDS = [("Предлагаем", 0.00), ("газоблочную", 1.28), ("крошку", 1.96), ("собственного", 2.44),
           ("производства", 3.10), ("для", 3.86), ("утепления", 4.16), ("крыш", 4.82),
           ("частных", 5.14), ("домов,", 5.64), ("многоэтажных", 6.40), ("зданий", 7.02),
           ("и", 7.42), ("коммерческих", 7.84), ("объектов.", 8.50)]
A_GROUPS = [(0, 3), (3, 5), (5, 8), (8, 10), (10, 12), (12, 15)]
C_WORDS = [("Для", 0.00), ("уточнения", 0.76), ("стоимости", 1.38), ("и", 1.96),
           ("оформления", 2.12), ("заказа", 2.66), ("пишите", 3.16), ("по", 3.62),
           ("номеру", 3.78), ("WhatsApp", 4.06)]
C_GROUPS = [(0, 3), (3, 6), (6, 10)]
A_END = 8.94
C_END = 4.40

# callouts in B (time relative to B start = IMG_9094 audio time)
FEATURES = [("Хорошая теплоизоляция", 1.46), ("Негорючий материал", 2.96),
            ("Небольшой вес", 4.32), ("Удобство укладки", 5.24), ("Доступная цена", 6.64)]
PARTNERS = [("Строительные компании", 9.32), ("Подрядчики", 10.60), ("Владельцы частных домов", 11.78)]
DIRECT = [("Опт и розница", 14.86), ("Без посредников", 16.12)]


# ------------------------------------------------------------------ helpers
def font(p, s):
    return ImageFont.truetype(p, s)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def back(t):
    t = min(max(t, 0.0), 1.0)
    c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def over(frame, rgba, x, y, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    dst = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (src[..., :3] * a + dst * (1 - a)).astype(np.uint8)


def shadowed(img, blur=10, strength=0.75, off=(0, 6)):
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * strength)))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, off)
    out.alpha_composite(img)
    return out


def text_img(text, size, fill=WHITE, path=FONT, stroke=0, pad=24):
    f = font(path, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    img = Image.new("RGBA", (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=f, fill=fill,
                             stroke_width=stroke, stroke_fill=(0, 0, 0))
    return img


def pill(text, size, bg, fg, path=FONT, padx=34, pady=18, icon=None):
    f = font(path, size)
    l, t, r, b = f.getbbox(text)
    iw = int(size * 1.25) if icon else 0
    w, h = r - l + 2 * padx + iw, b - t + 2 * pady
    img = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), radius=h // 2 if icon else 22, fill=bg)
    if icon:
        icon(d, 15 + padx, 15 + h // 2, size)
    d.text((15 + padx + iw - l, 15 + pady - t), text, font=f, fill=fg)
    return np.array(shadowed(img, 12, 0.55))


def check_icon(d, x, cy, s):
    r = int(s * 0.5)
    d.ellipse((x, cy - r, x + 2 * r, cy + r), fill=YELLOW)
    d.line([(x + r * 0.5, cy), (x + r * 0.9, cy + r * 0.4), (x + r * 1.55, cy - r * 0.4)],
           fill=(20, 20, 20), width=max(4, s // 9), joint="curve")


def wa_icon(d, x, cy, s):
    r = int(s * 0.52)
    cx = x + r
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=WHITE, width=max(4, s // 12))
    d.polygon([(cx - r * 0.75, cy + r * 0.55), (cx - r * 1.05, cy + r * 1.1), (cx - r * 0.3, cy + r * 0.9)], fill=WHITE)
    # handset
    d.rounded_rectangle((cx - r * 0.45, cy - r * 0.5, cx - r * 0.15, cy - r * 0.05), radius=4, fill=WHITE)
    d.rounded_rectangle((cx + r * 0.05, cy + r * 0.15, cx + r * 0.5, cy + r * 0.45), radius=4, fill=WHITE)
    d.line([(cx - r * 0.32, cy - r * 0.1), (cx + r * 0.1, cy + r * 0.3)], fill=WHITE, width=max(4, s // 10))


def item_sprite(text, size=64):
    return pill(text, size, (12, 12, 12, 200), WHITE, path=FONT_B, icon=check_icon)


def caption_sprite(words, active, size=74):
    """Group of words, the active one highlighted in yellow."""
    f = font(FONT, size)
    space = f.getlength(" ")
    widths = [f.getlength(w.upper()) for w in words]
    lines, cur, cw = [], [], 0
    for i, w in enumerate(widths):           # wrap at ~900px
        if cur and cw + space + w > 900:
            lines.append(cur)
            cur, cw = [], 0
        cw += (space if cur else 0) + w
        cur.append(i)
    lines.append(cur)
    lh = int(size * 1.15)
    img = Image.new("RGBA", (W, lh * len(lines) + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for li, idxs in enumerate(lines):
        lw = sum(widths[i] for i in idxs) + space * (len(idxs) - 1)
        x = (W - lw) / 2
        for i in idxs:
            col = YELLOW if i == active else WHITE
            d.text((x, 30 + li * lh), words[i].upper(), font=f, fill=col,
                   stroke_width=7, stroke_fill=(0, 0, 0))
            x += widths[i] + space
    return np.array(shadowed(img, 10, 0.6))


def gradient(top, bottom, a0, a1):
    g = np.zeros((H, W, 4), np.uint8)
    ys = np.arange(H)
    a = np.clip((ys - top) / max(bottom - top, 1), 0, 1)
    g[..., 3] = (a0 + (a1 - a0) * a)[:, None].astype(np.uint8)
    g[ys < top, :, 3] = 0
    return g


# ------------------------------------------------------------------ sprites
TITLE = [np.array(shadowed(text_img("ГАЗОБЛОЧНАЯ", 118, YELLOW, stroke=6), 12, 0.7)),
         np.array(shadowed(text_img("КРОШКА", 150, WHITE, stroke=7), 12, 0.7)),
         pill("от производителя", 48, YELLOW, (15, 15, 15), path=FONT_B)]
H_FEAT = pill("ПРЕИМУЩЕСТВА", 70, YELLOW, (15, 15, 15))
H_PART = [pill("ПРИГЛАШАЕМ", 66, YELLOW, (15, 15, 15)), pill("К СОТРУДНИЧЕСТВУ", 66, YELLOW, (15, 15, 15))]
H_DIR = [pill("ПРЯМЫЕ ПОСТАВКИ", 66, YELLOW, (15, 15, 15)), pill("С ЗАВОДА", 66, YELLOW, (15, 15, 15))]
S_FEAT = [(item_sprite(t), s) for t, s in FEATURES]
S_PART = [(item_sprite(t), s) for t, s in PARTNERS]
S_DIR = [(item_sprite(t), s) for t, s in DIRECT]
GRAD_LOW = gradient(H * 0.40, H * 0.85, 0, 170)
GRAD_TOP = 255 - gradient(0, 560, 0, 255)          # dark at top, fades out
GRAD_TOP[..., :3] = 0
GRAD_TOP[..., 3] = (GRAD_TOP[..., 3].astype(np.float32) * 0.55).astype(np.uint8)

CAPS_A = [(A_WORDS[a][1], (A_WORDS[b][1] if b < len(A_WORDS) else A_END + 0.25), a, b) for a, b in A_GROUPS]
CAPS_C = [(C_WORDS[a][1], (C_WORDS[b][1] if b < len(C_WORDS) else C_END + 0.3), a, b) for a, b in C_GROUPS]
_cap_cache = {}


def captions(img, t, words, groups):
    for t0, t1, a, b in groups:
        if t0 <= t < t1:
            act = a
            for i in range(a, b):
                if t >= words[i][1]:
                    act = i
            key = (id(words), a, act)
            if key not in _cap_cache:
                _cap_cache[key] = caption_sprite([w for w, _ in words[a:b]], act - a)
            spr = _cap_cache[key]
            k = ease((t - t0) / 0.12)
            sc = 0.85 + 0.15 * k
            if sc < 0.999:
                im = Image.fromarray(spr)
                im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
                spr = np.array(im)
            over(img, spr, (W - spr.shape[1]) // 2, 1330 - spr.shape[0] // 2 + 40, k)


def stack(img, t, header, items, y0, t_head):
    """Header pill(s) drop in, check items slide in from left."""
    y = y0
    for j, hp in enumerate(header):
        k = back((t - t_head - j * 0.08) / 0.35)
        if k > 0:
            over(img, hp, (W - hp.shape[1]) // 2, int(y - (1 - k) * 60), min(1, k * 1.5))
        y += hp.shape[0] - 18
    y += 26
    for spr, ts in items:
        k = back((t - ts) / 0.38)
        if k > 0:
            x = int((W - spr.shape[1]) / 2 - (1 - k) * 260)
            over(img, spr, x, y, min(1, (t - ts) / 0.15))
        y += spr.shape[0] - 6


def end_card(img, tc):
    k = ease((tc - 3.1) / 0.45)
    if k <= 0:
        return
    over(img, GRAD_LOW, 0, 0, k)
    lab = pill("Цена и заказ:", 56, (15, 15, 15, 210), WHITE, path=FONT_B)
    wa = pill(PHONE if PHONE else "WhatsApp", 76, GREEN, WHITE, icon=wa_icon)
    y = int(1500 + (1 - k) * 120)
    over(img, lab, (W - lab.shape[1]) // 2, y, k)
    sc = 1 + 0.04 * np.sin(max(tc - 3.6, 0) * 5) if tc > 3.6 else 1
    spr = wa
    if sc != 1:
        im = Image.fromarray(wa)
        spr = np.array(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS))
    over(img, spr, (W - spr.shape[1]) // 2, y + lab.shape[0] + 4 - (spr.shape[0] - wa.shape[0]) // 2, k)
    if PHONE:
        sub = pill("WhatsApp", 44, (15, 15, 15, 200), WHITE, path=FONT_B)
        over(img, sub, (W - sub.shape[1]) // 2, y + lab.shape[0] + wa.shape[0] + 4, k)


# ------------------------------------------------------------------ video io
def decode(path, start, dur, vf=""):
    chain = f"fps={FPS},scale={W}:{H}:flags=lanczos" + ("," + vf if vf else "")
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-t", str(dur),
           "-vf", chain, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    p.wait()


def zoom(img, z, cx=0.5, cy=0.5):
    if abs(z - 1) < 1e-3:
        return img
    zw, zh = int(W / z), int(H / z)
    x0 = int(min(max(cx * W - zw / 2, 0), W - zw))
    y0 = int(min(max(cy * H - zh / 2, 0), H - zh))
    im = Image.fromarray(img[y0:y0 + zh, x0:x0 + zw])
    return np.array(im.resize((W, H), Image.BILINEAR))


def take(gen, n):
    out = []
    last = None
    for f in gen:
        out.append(f)
        last = f
        if len(out) == n:
            break
    while len(out) < n:            # pad with last frame (freeze)
        out.append(last.copy())
    return out


def main():
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-",
         "-vf", "eq=contrast=1.06:saturation=1.15:gamma=0.98,unsharp=5:5:0.35",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         VIDEO_TMP], stdin=subprocess.PIPE)
    sink = enc.stdin
    fi = 0

    # ---- A: presenter intro
    n = int(round(A_DUR * FPS))
    for i, fr in enumerate(take(decode(f"{SRC}/IMG_9090.MOV", 0, A_DUR + 0.2), n)):
        t = i / FPS
        if t < 3.86:
            img = zoom(fr, 1.0 + 0.06 * t / 3.86, 0.47, 0.5)
        else:                                   # punch-in on the 2nd phrase
            img = zoom(fr, 1.38 + 0.05 * (t - 3.86) / 5.4, 0.465, 0.47)
        over(img, GRAD_TOP, 0, 0)
        # title (first ~3.9s), then small persistent tag
        if t < 3.86:
            y = 150
            for j, spr in enumerate(TITLE):
                k = back((t - 0.15 - j * 0.15) / 0.4)
                if k > 0:
                    over(img, spr, (W - spr.shape[1]) // 2, int(y - (1 - k) * 80), min(1, k * 1.4))
                y += spr.shape[0] - 30
        else:
            k = ease((t - 3.86) / 0.3)
            over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120, k)
        captions(img, t, A_WORDS, CAPS_A)
        if i < 3:
            img = (img * (i / 3) + 255 * 0 * (1 - i / 3)).astype(np.uint8)   # fade from black
        sink.write(img.tobytes())
        fi += 1

    # ---- B: drone b-roll with callouts
    tb = 0.0
    nb = int(round(B_DUR * FPS))
    for ci, (f, s, cut) in enumerate(BROLL):
        f0 = int(round(cut * FPS))
        f1 = int(round(BROLL[ci + 1][2] * FPS)) if ci + 1 < len(BROLL) else nb
        n = f1 - f0
        for i, fr in enumerate(take(decode(f"{SRC}/{f}", s, n / FPS + 0.2), n)):
            t = (f0 + i) / FPS
            img = fr
            over(img, GRAD_LOW, 0, 0)
            over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120)
            if t < 7.74:
                stack(img, t, [H_FEAT], S_FEAT, 820, 0.0)
            elif t < 13.22:
                stack(img, t, H_PART, S_PART, 860, 7.74)
            else:
                stack(img, t, H_DIR, S_DIR, 900, 13.22)
            sink.write(img.tobytes())
            fi += 1

    # ---- C: presenter call to action + end card
    n = int(round(C_DUR * FPS))
    for i, fr in enumerate(take(decode(f"{SRC}/IMG_9097.MOV", 0, C_SRC), n)):
        t = i / FPS
        z = 1.0 + 0.10 * min(t, C_SRC) / C_SRC
        if t < 3.45:
            z = 1.0                              # 0.5–3.4s is already a close-up
        img = zoom(fr, z, 0.47, 0.45)
        over(img, GRAD_TOP, 0, 0)
        over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120)
        if t < 3.1:
            captions(img, t, C_WORDS, CAPS_C)
        end_card(img, t)
        if t > C_DUR - 0.5:                     # fade out
            k = (C_DUR - t) / 0.5
            img = (img * max(k, 0)).astype(np.uint8)
        sink.write(img.tobytes())
        fi += 1

    sink.close()
    enc.wait()
    print("frames", fi, "duration", fi / FPS, flush=True)

    # ---- audio: cleaned voice + ducked music
    voice = ("highpass=f=90,afftdn=nf=-30,acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=4,"
             "equalizer=f=3000:t=q:w=1.2:g=2")
    fc = (
        f"[0:a]atrim=0:{A_DUR},asetpts=PTS-STARTPTS,afade=t=out:st={A_DUR-0.15}:d=0.15[a];"
        f"[1:a]atrim={B_OFF}:{B_OFF+B_DUR},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={B_DUR-0.15}:d=0.15[b];"
        f"[2:a]atrim=0:{C_SRC},asetpts=PTS-STARTPTS,afade=t=out:st={C_SRC-0.3}:d=0.3,apad=whole_dur={C_DUR}[c];"
        f"[a][b][c]concat=n=3:v=0:a=1,{voice},loudnorm=I=-15:TP=-1.5:LRA=9[v];"
        f"[3:a]atrim=0:{TOTAL},asetpts=PTS-STARTPTS,volume=0.13,afade=t=in:d=0.5,afade=t=out:st={TOTAL-1.2}:d=1.2[m];"
        f"[v]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];"
        f"[v1][md]amix=inputs=2:normalize=0,alimiter=limit=0.9,apad[out]"
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", f"{SRC}/IMG_9090.MOV", "-i", f"{SRC}/IMG_9094.MOV",
         "-i", f"{SRC}/IMG_9097.MOV", "-i", MUSIC, "-i", VIDEO_TMP,
         "-filter_complex", fc, "-map", "4:v", "-map", "[out]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{TOTAL:.3f}",
         "-movflags", "+faststart", OUT], check=True)


H_TAG = pill("ГАЗОБЛОЧНАЯ КРОШКА", 54, YELLOW, (15, 15, 15))
VIDEO_TMP = os.path.join(tempfile.gettempdir(), "crumb_video.mp4")

if __name__ == "__main__":
    main()

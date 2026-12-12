#!/usr/bin/env python3
"""Vertical ad reel: Eco Building Group autoclaved gas blocks (KZ + RU voice).

Structure
  1  IMG_9067  presenter (KZ): question + "Eco Building Group ... отандық зауыт",
               second phrase over a drone shot of the plant
  2  IMG_9062  RU voice-over (4.4-11.45s) over hard-cut b-roll with callouts
  3  IMG_9071  presenter (KZ): call to action + WhatsApp end card

Phone b-roll (IMG_9058/9062/9068) is stabilized first into SRC_DIR/stab/*.mp4:
  vidstabdetect=shakiness=6:accuracy=15 ; vidstabtransform=smoothing=10:optzoom=2:zoomspeed=0.15

Usage: python3 render_eco.py SRC_DIR MUSIC.mp3 OUT.mp4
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

# ------------------------------------------------------------------ timeline
S1 = 8.15                    # IMG_9067 audio 0 .. 8.15
S2_OFF, S2 = 4.40, 7.05      # IMG_9062 audio 4.40 .. 11.45
S3_SRC, S3 = 5.25, 7.75      # IMG_9071 audio 0 .. 5.25, then end card hold
TOTAL = S1 + S2 + S3

# (file, src_start, cut_at) per section, cut_at relative to the section start
CUTS1 = [("IMG_9067.MOV", 0.0, 0.0), ("DJI_0642.MP4", 6.0, 4.05)]
CUTS2 = [("stab/IMG_9062.mp4", 8.2, 0.0),    # идеальная геометрия - pallets close
         ("stab/IMG_9068.mp4", 3.3, 1.56),   # высокая прочность   - forklift lifts
         ("DJI_0644.MP4", 7.4, 3.74),        # сократить расходы   - stacks from above
         ("stab/IMG_9058.mp4", 2.3, 5.40)]   # ускорить строительство - loading a truck

W1 = [("Құрылыс", 0.00), ("нысаныңызға", 0.80), ("үлкен", 1.50), ("көлемде", 1.90),
      ("автоклавты", 2.40), ("газоблок", 3.08), ("керек", 3.60), ("пе?", 3.80),
      ("Eco", 4.12), ("Building", 4.68), ("Group", 5.08), ("автоклавты", 5.36), ("газоблок", 6.08),
      ("шығаратын", 6.60), ("отандық", 7.14), ("зауыт.", 7.76)]
G1 = [(0, 3), (3, 8), (8, 11), (11, 13), (13, 16)]
E1 = 8.05
W3 = [("Қажетті", 0.00), ("көлемде", 1.04), ("тиімді", 1.50), ("бағамен", 2.00), ("сатып", 2.24),
      ("алғыңыз", 2.60), ("келсе,", 2.86), ("төмендегі", 3.14), ("WhatsApp", 3.72),
      ("нөміріне", 4.06), ("жазыңыз.", 4.52)]
G3 = [(0, 4), (4, 7), (7, 11)]
E3 = 5.0
FEATS = [("Идеальная геометрия", 0.12), ("Высокая прочность", 1.56),
         ("Сокращение расходов", 3.74), ("Быстрое строительство", 5.40)]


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
TITLE = [np.array(shadowed(text_img("ECO BUILDING", 124, YELLOW, stroke=6), 12, 0.7)),
         np.array(shadowed(text_img("GROUP", 124, WHITE, stroke=6), 12, 0.7)),
         pill("автоклавный газоблок", 50, YELLOW, (15, 15, 15), path=FONT_B)]
H_TAG = pill("ECO BUILDING GROUP", 54, YELLOW, (15, 15, 15))
H_FEAT = pill("ПРЕИМУЩЕСТВА", 70, YELLOW, (15, 15, 15))
S_FEAT = [(item_sprite(t), s) for t, s in FEATS]
GRAD_LOW = gradient(H * 0.40, H * 0.85, 0, 170)
GRAD_TOP = np.zeros((H, W, 4), np.uint8)
GRAD_TOP[..., 3] = (np.clip(1 - np.arange(H) / 560, 0, 1) * 140)[:, None].astype(np.uint8)
CAPS_A = [(W1[a][1], (W1[b][1] if b < len(W1) else E1 + 0.1), a, b) for a, b in G1]
CAPS_C = [(W3[a][1], (W3[b][1] if b < len(W3) else E3 + 0.2), a, b) for a, b in G3]
VIDEO_TMP = os.path.join(tempfile.gettempdir(), "eco_video.mp4")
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




def end_card(img, tc, t_in=3.6):
    k = ease((tc - t_in) / 0.45)
    if k <= 0:
        return
    over(img, GRAD_LOW, 0, 0, k)
    lab = pill("Тапсырыс / Заказ:", 56, (15, 15, 15, 210), WHITE, path=FONT_B)
    wa = pill("WhatsApp", 80, GREEN, WHITE, icon=wa_icon)
    y = int(1480 + (1 - k) * 120)
    over(img, lab, (W - lab.shape[1]) // 2, y, k)
    spr = wa
    if tc > t_in + 0.5:
        sc = 1 + 0.04 * np.sin((tc - t_in - 0.5) * 5)
        im = Image.fromarray(wa)
        spr = np.array(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS))
    over(img, spr, (W - spr.shape[1]) // 2, y + lab.shape[0] + 4 - (spr.shape[0] - wa.shape[0]) // 2, k)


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



def section(cuts, dur, sink, draw):
    nb = int(round(dur * FPS))
    for ci, (f, s, cut) in enumerate(cuts):
        f0 = int(round(cut * FPS))
        f1 = int(round(cuts[ci + 1][2] * FPS)) if ci + 1 < len(cuts) else nb
        n = f1 - f0
        avail = n / FPS + 0.2
        for i, fr in enumerate(take(decode(f"{SRC}/{f}", s, avail), n)):
            draw(fr, (f0 + i) / FPS, f)
            sink.write(fr.tobytes())
    return nb


def main():
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-",
         "-vf", "eq=contrast=1.05:saturation=1.12:gamma=0.98,unsharp=5:5:0.35",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         VIDEO_TMP], stdin=subprocess.PIPE)
    sink = enc.stdin

    def d1(img, t, f):
        over(img, GRAD_TOP, 0, 0)
        if t < 4.05:
            y = 150
            for j, spr in enumerate(TITLE):
                k = back((t - 0.15 - j * 0.15) / 0.4)
                if k > 0:
                    over(img, spr, (W - spr.shape[1]) // 2, int(y - (1 - k) * 80), min(1, k * 1.4))
                y += spr.shape[0] - 30
        else:
            over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120, ease((t - 4.05) / 0.3))
        captions(img, t, W1, CAPS_A)
        if t < 0.1:
            img[:] = (img * (t / 0.1)).astype(np.uint8)

    def d2(img, t, f):
        over(img, GRAD_LOW, 0, 0)
        over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120)
        stack(img, t, [H_FEAT], S_FEAT, 900, 0.0)

    def d3(img, t, f):
        over(img, GRAD_TOP, 0, 0)
        over(img, H_TAG, (W - H_TAG.shape[1]) // 2, 120)
        if t < 3.6:
            captions(img, t, W3, CAPS_C)
        end_card(img, t)
        if t > S3 - 0.5:
            img[:] = (img * max((S3 - t) / 0.5, 0)).astype(np.uint8)

    n = section(CUTS1, S1, sink, d1)
    n += section(CUTS2, S2, sink, d2)
    n += section([("IMG_9071.MOV", 0.0, 0.0)], S3, sink, d3)
    sink.close()
    enc.wait()
    print("frames", n, "duration", n / FPS, flush=True)

    voice = ("highpass=f=90,afftdn=nf=-28,acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=4,"
             "equalizer=f=3000:t=q:w=1.2:g=2")
    fc = (
        f"[0:a]atrim=0:{S1},asetpts=PTS-STARTPTS,afade=t=out:st={S1-0.12}:d=0.12[a];"
        f"[1:a]atrim={S2_OFF}:{S2_OFF+S2},asetpts=PTS-STARTPTS,afade=t=in:d=0.06,afade=t=out:st={S2-0.12}:d=0.12[b];"
        f"[2:a]atrim=0:{S3_SRC},asetpts=PTS-STARTPTS,afade=t=out:st={S3_SRC-0.25}:d=0.25,apad=whole_dur={S3}[c];"
        f"[a][b][c]concat=n=3:v=0:a=1,{voice},loudnorm=I=-15:TP=-1.5:LRA=9[v];"
        f"[3:a]atrim=0:{TOTAL},asetpts=PTS-STARTPTS,volume=0.13,afade=t=in:d=0.5,afade=t=out:st={TOTAL-1.2}:d=1.2[m];"
        f"[v]asplit[v1][v2];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];"
        f"[v1][md]amix=inputs=2:normalize=0,alimiter=limit=0.9,apad[out]"
    )
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", f"{SRC}/IMG_9067.MOV", "-i", f"{SRC}/IMG_9062.MOV",
         "-i", f"{SRC}/IMG_9071.MOV", "-i", MUSIC, "-i", VIDEO_TMP,
         "-filter_complex", fc, "-map", "4:v", "-map", "[out]",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{TOTAL:.3f}",
         "-movflags", "+faststart", OUT], check=True)


if __name__ == "__main__":
    main()

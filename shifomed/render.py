#!/usr/bin/env python3
"""Vertical selling edit for ShifoMed (talking head about herbal products).

- pauses are cut out (jump cuts found from the speech envelope)
- every cut alternates framing (wide / punch-in) so jumps read as edits
- logo and phone number are on screen from the first to the last frame
- hook title at the start, call-to-action card at the end
- voice cleaned up and normalised to -14 LUFS

Usage: python3 render.py SRC.MOV LOGO.JPG OUT.mp4
"""
import json
import subprocess
import sys
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
PHONE = "8 707 404 71 27"
FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GREEN = (46, 125, 50)
LIGHT_GREEN = (124, 179, 66)
YELLOW = (255, 214, 0)
WHITE = (255, 255, 255)


def font(path, size):
    return ImageFont.truetype(path, size)


# ------------------------------------------------------------------ cut plan
def plan_cuts(wav_path):
    w = wave.open(wav_path)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    dur = len(x) / sr
    hop = int(sr * 0.02)
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))
    floor, peak = np.percentile(db, 10), np.percentile(db, 95)
    speech = db > floor + 0.5 * (peak - floor)
    runs, s = [], None
    for i, v in enumerate(speech):
        if v and s is None:
            s = i
        if not v and s is not None:
            runs.append([s * 0.02, i * 0.02])
            s = None
    if s is not None:
        runs.append([s * 0.02, n * 0.02])
    merged = []
    for a, b in runs:
        if merged and a - merged[-1][1] < 0.28:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    merged = [r for r in merged if r[1] - r[0] >= 0.12]
    keep = []
    for a, b in merged:
        a, b = max(0.0, a - 0.10), min(dur, b + 0.14)
        # small gaps are not worth a jump cut: keep them
        if keep and a - keep[-1][1] < 0.30:
            keep[-1][1] = b
        else:
            keep.append([a, b])
    # snap to frames
    return [(int(round(a * FPS)), int(round(b * FPS))) for a, b in keep]


# ------------------------------------------------------------------ graphics
def load_logo(path, size):
    img = Image.open(path).convert("RGB")
    a = np.array(img).astype(int)
    g = (a[..., 1] > a[..., 0] + 30) & (a[..., 1] > a[..., 2] + 30)
    ys, xs = np.where(g)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    r = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2 + 4
    crop = img.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    pad = 30
    out = Image.new("RGBA", (size + 2 * pad, size + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sm = Image.new("L", out.size, 0)
    sm.paste(mask, (pad, pad + 8))
    sh.putalpha(sm.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.55)))
    out.alpha_composite(sh)
    logo = crop.convert("RGBA")
    logo.putalpha(mask)
    out.alpha_composite(logo, (pad, pad))
    return out


def phone_glyph(size, color):
    f = font(FONT_SYM, size)
    l, t, r, b = f.getbbox("☎")
    im = Image.new("RGBA", (r - l + 4, b - t + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((2 - l, 2 - t), "☎", font=f, fill=color)
    return im


def phone_banner():
    """Bottom banner with the phone number (shown for the whole video)."""
    bw, bh = 960, 210
    img = Image.new("RGBA", (bw + 60, bh + 60), (0, 0, 0, 0))
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((30, 40, 30 + bw, 40 + bh), radius=48, fill=170)
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(14)))
    img.alpha_composite(shadow)
    d = ImageDraw.Draw(img)
    x0, y0 = 30, 30
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=48, fill=GREEN + (245,),
                        outline=WHITE + (255,), width=5)
    # label strip
    f_lab = font(FONT_BOLD, 40)
    label = "ЗВОНИТЕ  ·  КОНСУЛЬТАЦИЯ"
    lw = f_lab.getlength(label)
    d.text((x0 + (bw - lw) / 2, y0 + 20), label, font=f_lab, fill=(220, 240, 200))
    # icon in yellow circle + number
    f_num = font(FONT_BLACK, 92)
    nw = f_num.getlength(PHONE)
    icon_d = 96
    total = icon_d + 26 + nw
    ix = x0 + (bw - total) / 2
    iy = y0 + 84
    d.ellipse((ix, iy, ix + icon_d, iy + icon_d), fill=YELLOW)
    g = phone_glyph(60, GREEN)
    img.alpha_composite(g, (int(ix + (icon_d - g.width) / 2), int(iy + (icon_d - g.height) / 2)))
    d.text((ix + icon_d + 26, iy - 6), PHONE, font=f_num, fill=WHITE)
    return img


def text_block(lines, width=W):
    """Centered stacked lines: (text, size, color, font)."""
    layers = []
    for text, size, color, fpath in lines:
        f = font(fpath, size)
        l, t, r, b = f.getbbox(text, stroke_width=max(3, size // 16))
        lay = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((20 - l, 20 - t), text, font=f, fill=color,
                                 stroke_width=max(3, size // 16), stroke_fill=(0, 0, 0))
        if lay.width > width - 60:
            k = (width - 60) / lay.width
            lay = lay.resize((int(lay.width * k), int(lay.height * k)), Image.LANCZOS)
        layers.append(lay)
    hgt = sum(l.height for l in layers) - 10 * (len(layers) - 1)
    img = Image.new("RGBA", (width, hgt + 40), (0, 0, 0, 0))
    y = 20
    for lay in layers:
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.7)))
        x = (width - lay.width) // 2
        img.alpha_composite(sh, (x + 4, y + 6))
        img.alpha_composite(lay, (x, y))
        y += lay.height - 10
    return img


def pill(text, size=54, bg=YELLOW, fg=(20, 20, 20)):
    f = font(FONT_BLACK, size)
    tw = f.getlength(text)
    l, t, r, b = f.getbbox(text)
    w, h = int(tw + 80), int(b - t + 50)
    img = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 10 + w, 10 + h), radius=h // 2, fill=bg)
    d.text((10 + 40, 10 + 25 - t), text, font=f, fill=fg)
    return img


def end_card(logo_big):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lx = (W - logo_big.width) // 2
    img.alpha_composite(logo_big, (lx, 330))
    tb = text_block([
        ("ЗВОНИТЕ", 130, YELLOW, FONT_BLACK),
        ("ПРЯМО СЕЙЧАС!", 104, WHITE, FONT_BLACK),
    ])
    img.alpha_composite(tb, (0, 330 + logo_big.height + 10))
    return img


# ------------------------------------------------------------------ compositing
def to_np(im):
    return np.array(im)


def over(frame, rgba, x=0, y=0, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    dst = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (src[..., :3] * a + dst * (1 - a)).astype(np.uint8)


def scaled(rgba, s):
    if abs(s - 1) < 1e-3:
        return rgba
    h, w = rgba.shape[:2]
    return cv2.resize(rgba, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)


def ease_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def back_out(t):
    t = min(max(t, 0.0), 1.0)
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def zoom(img, z, cy=0.42):
    if z <= 1.001:
        return img
    zw, zh = int(W / z), int(H / z)
    x0 = (W - zw) // 2
    y0 = int(min(max(cy * H - zh / 2, 0), H - zh))
    return cv2.resize(img[y0:y0 + zh, x0:x0 + zw], (W, H), interpolation=cv2.INTER_LINEAR)


# ------------------------------------------------------------------ main
def frames(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf",
           f"fps={FPS},scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    p.wait()


def main():
    src, logo_path, out = sys.argv[1:4]
    tmp = out + ".tmp"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                    tmp + ".wav"], check=True)
    keep = plan_cuts(tmp + ".wav")
    json.dump(keep, open(out + ".cuts.json", "w"))
    total = sum(b - a for a, b in keep)
    print(f"{len(keep)} segments, {total / FPS:.1f}s", flush=True)

    # graphics
    logo_small = to_np(load_logo(logo_path, 210))
    logo_big = load_logo(logo_path, 560)
    banner = to_np(phone_banner())
    hook = to_np(text_block([
        ("ОЗДОРОВИТЕЛЬНЫЙ ЦЕНТР", 84, WHITE, FONT_BLACK),
        ("SHIFOMED", 150, YELLOW, FONT_BLACK),
    ]))
    tagline = to_np(pill("Сила природы в каждой травинке", 46, LIGHT_GREEN, WHITE))
    mid_pill = to_np(pill("Звоните — подскажем и подберём!", 48))
    card = to_np(end_card(logo_big))

    # timeline (output seconds)
    T = total / FPS
    HOOK_END = 3.2
    CARD_START = T - 4.0
    MID_AT = [T * 0.33, T * 0.66]   # short reminders mid-video

    seg_of = {}
    for si, (a, b) in enumerate(keep):
        for f in range(a, b):
            seg_of[f] = si

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-",
         "-vf", "eq=contrast=1.07:saturation=1.15:gamma=0.98,unsharp=5:5:0.5",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", tmp + ".mp4"],
        stdin=subprocess.PIPE)

    oi = 0
    seg_start_out = {}
    for fi, fr in enumerate(frames(src)):
        si = seg_of.get(fi)
        if si is None:
            continue
        if si not in seg_start_out:
            seg_start_out[si] = oi
        a, b = keep[si]
        k = (fi - a) / max(b - a - 1, 1)
        t = oi / FPS
        # alternate framing per segment + gentle push-in inside the segment
        base = 1.0 if si % 2 == 0 else 1.22
        if si == 0:
            base = 1.0
        z = base + 0.05 * k
        if t >= CARD_START:
            z = 1.0 + 0.10 * ease_out((t - CARD_START) / 4.0)
        img = zoom(fr, z)

        # ---- end card: darken + blur background
        if t >= CARD_START:
            ca = ease_out((t - CARD_START) / 0.5)
            bl = cv2.GaussianBlur(img, (0, 0), 18)
            img = (img * (1 - ca) + bl * ca * 0.45).astype(np.uint8)
            c_pop = back_out((t - CARD_START) / 0.6)
            sc = scaled(card, 0.8 + 0.2 * c_pop)
            over(img, sc, (W - sc.shape[1]) // 2, int((H - sc.shape[0]) * 0.0) + (H - sc.shape[0]) // 2 - 120,
                 ca)
        else:
            # flash on cut
            fo = oi - seg_start_out[si]
            if si > 0 and fo < 2:
                img = (img.astype(np.float32) * 0.75 + 255 * 0.25).astype(np.uint8)

        # ---- hook title
        if t < HOOK_END:
            p = back_out(t / 0.5)
            fade = 1.0 if t < HOOK_END - 0.3 else (HOOK_END - t) / 0.3
            hs = scaled(hook, 0.7 + 0.3 * p)
            over(img, hs, (W - hs.shape[1]) // 2, 300, min(1.0, t / 0.2) * fade)
            if t > 0.5:
                tp = ease_out((t - 0.5) / 0.4)
                over(img, tagline, (W - tagline.shape[1]) // 2, 300 + hook.shape[0] + 10 + int(30 * (1 - tp)),
                     tp * fade)

        # ---- mid reminders
        for m in MID_AT:
            if m <= t < m + 3.0 and t < CARD_START:
                u = t - m
                al = ease_out(u / 0.3) * (1.0 if u < 2.7 else (3.0 - u) / 0.3)
                x = int((W - mid_pill.shape[1]) / 2 + (1 - ease_out(u / 0.35)) * 400)
                over(img, mid_pill, x, H - 520, al)

        # ---- always on: logo (top-right) + phone banner (bottom)
        bob = int(4 * np.sin(t * 2.2))
        over(img, logo_small, W - logo_small.shape[1] - 10, 50 + bob)
        pulse = 1.0 + 0.025 * max(0.0, np.sin(t * 2 * np.pi / 1.6)) ** 8
        bn = scaled(banner, pulse)
        over(img, bn, (W - bn.shape[1]) // 2, H - 300 - (bn.shape[0] - banner.shape[0]) // 2)

        enc.stdin.write(img.tobytes())
        oi += 1
    enc.stdin.close()
    enc.wait()
    print(f"video frames: {oi}", flush=True)

    # ---- audio: same cuts, short fades at every cut, voice clean-up, loudness
    parts, labels = [], []
    for i, (a, b) in enumerate(keep):
        s, e = a / FPS, b / FPS
        parts.append(f"[0:a]atrim={s:.4f}:{e:.4f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.015,afade=t=out:st={e - s - 0.02:.4f}:d=0.02[a{i}]")
        labels.append(f"[a{i}]")
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(keep)}:v=0:a=1," \
        "highpass=f=80,afftdn=nf=-30,acompressor=threshold=-20dB:ratio=3:attack=5:release=120," \
        "loudnorm=I=-14:TP=-1.5:LRA=9[aout]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", tmp + ".mp4", "-filter_complex", fc,
                    "-map", "1:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-shortest", "-movflags", "+faststart", out], check=True)
    print("done", out)


if __name__ == "__main__":
    main()

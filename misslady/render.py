#!/usr/bin/env python3
"""Selling vertical reel for MISS LADY (women's underwear wholesale, Shymkent).

Talking-head clips are tightened (pauses removed by silence detection) with
alternating punch-in zoom on each jump cut, product cutaways cover parts of the
talk, then a beat-synced product montage with category labels and an end card.

Usage: python3 render.py SRC_DIR MUSIC.mp3 OUT.mp4
"""
import subprocess
import sys

import cv2
import librosa
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
RED = (214, 31, 44)
WHITE = (255, 255, 255)

INSTAGRAM = "@miss.lady_shymkent"

# Talk: (file, in, out, zoom, cutaways[(offset, file, src_in, dur, label)], label)
TALK = [
    ("IMG_8667.MOV", 0.00, 1.97, 1.00, [], "HOOK"),
    ("IMG_8667.MOV", 2.28, 6.22, 1.12, [], None),
    ("IMG_8667.MOV", 6.50, 8.20, 1.00, [], None),
    ("IMG_8670.MOV", 0.60, 4.06, 1.00, [(1.5, "IMG_8671.MOV", 0.2, 1.8, "НОСКИ")], None),
    ("IMG_8670.MOV", 4.33, 8.55, 1.15, [(2.2, "IMG_8672.MOV", 0.0, 1.5, "ОГРОМНЫЙ ВЫБОР")], None),
    ("IMG_8670.MOV", 8.86, 10.78, 1.00, [], None),
    ("IMG_8670.MOV", 11.02, 14.70, 1.20, [(1.4, "IMG_8673.MOV", 0.3, 1.8, "ВСЕ РАЗМЕРЫ И ЦВЕТА")], None),
    ("IMG_8670.MOV", 14.94, 15.75, 1.28, [], None),
]

# Montage: (file, src_in, beats, label)
MONTAGE = [
    ("IMG_8680.MOV", 0.4, 2, "ЖЕНСКОЕ БЕЛЬЁ"),
    ("IMG_8681.MOV", 0.2, 2, None),
    ("IMG_8681.MOV", 4.2, 2, "БЮСТГАЛЬТЕРЫ"),
    ("IMG_8682.MOV", 1.0, 2, "ТРУСЫ"),
    ("IMG_8683.MOV", 2.0, 2, None),
    ("IMG_8686.MOV", 0.4, 2, "ХАЛАТЫ"),
    ("IMG_8687.MOV", 0.6, 3, None),
    ("IMG_8688.MOV", 0.3, 2, None),
]
END_DUR = 3.2


# ------------------------------------------------------------------ graphics
def font(p, s):
    return ImageFont.truetype(p, s)


def label(text, size=78, bg=RED, fg=WHITE):
    f = font(FONT, size)
    l, t, r, b = f.getbbox(text)
    px, py = int(size * 0.45), int(size * 0.28)
    w, h = r - l + 2 * px, b - t + 2 * py
    img = Image.new("RGBA", (w + 30, h + 30), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((15, 21, 15 + w, 21 + h), radius=h // 4, fill=(0, 0, 0, 150))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((15, 15, 15 + w, 15 + h), radius=h // 4, fill=bg + (255,))
    d.text((15 + px - l, 15 + py - t), text, font=f, fill=fg)
    return np.array(img)


def outlined(text, size, fill=WHITE, stroke=None):
    f = font(FONT, size)
    sw = stroke if stroke is not None else max(3, size // 14)
    l, t, r, b = f.getbbox(text, stroke_width=sw)
    img = Image.new("RGBA", (r - l + 40, b - t + 40), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((20 - l + 4, 20 - t + 6), text, font=f, fill=(0, 0, 0, 180),
                            stroke_width=sw, stroke_fill=(0, 0, 0, 180))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(img).text((20 - l, 20 - t), text, font=f, fill=fill,
                             stroke_width=sw, stroke_fill=(0, 0, 0))
    return np.array(img)


def ig_icon(d, x, y, s, col=WHITE, w=5):
    d.rounded_rectangle((x, y, x + s, y + s), radius=s // 3.4, outline=col, width=w)
    d.ellipse((x + s * .25, y + s * .25, x + s * .75, y + s * .75), outline=col, width=w)
    d.ellipse((x + s * .7, y + s * .13, x + s * .84, y + s * .27), fill=col)


def ig_pill():
    f = font(FONT_B, 44)
    w = int(f.getlength(INSTAGRAM)) + 110
    img = Image.new("RGBA", (w, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, 79), radius=40, fill=(0, 0, 0, 140))
    ig_icon(d, 24, 18, 44)
    d.text((86, 12), INSTAGRAM, font=f, fill=WHITE)
    return np.array(img)


def end_card(bg):
    """bg: RGB frame -> blurred, darkened, with brand info."""
    img = cv2.GaussianBlur(bg, (0, 0), 18)
    img = (img * 0.45).astype(np.uint8)
    pil = Image.fromarray(img).convert("RGBA")
    d = ImageDraw.Draw(pil)

    def center(text, f, y, fill=WHITE):
        d.text(((W - f.getlength(text)) / 2, y), text, font=f, fill=fill)

    center("Miss lady", font(FONT, 150), 470)
    d.rounded_rectangle((170, 690, W - 170, 800), radius=30, fill=RED)
    center("ОПТОМ", font(FONT, 84), 700)
    center("Женское бельё • носки • халаты", font(FONT_B, 50), 860)
    center("г. Шымкент", font(FONT_B, 58), 1040, (255, 225, 225))
    center("2 этаж, бутик № 8", font(FONT, 76), 1120)
    f = font(FONT_B, 54)
    tw = f.getlength(INSTAGRAM)
    x = (W - tw - 80) / 2
    ig_icon(d, int(x), 1308, 58, w=6)
    d.text((x + 80, 1300), INSTAGRAM, font=f, fill=WHITE)
    center("ЖДЁМ ВАС!", font(FONT, 96), 1500, (255, 210, 60))
    return np.array(pil.convert("RGB"))


# ------------------------------------------------------------------ frames
def over(frame, rgba, x, y, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    s = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255.0 * alpha
    frame[y0:y1, x0:x1] = (s[..., :3] * a + frame[y0:y1, x0:x1] * (1 - a)).astype(np.uint8)


def pop(rgba, t, cx, y, frame, dur=0.22):
    """Draw sprite centred at cx with a scale pop-in."""
    k = min(max(t / dur, 0), 1)
    s = 0.6 + 0.4 * (1 - (1 - k) ** 3) + 0.08 * np.sin(np.pi * k)
    h, w = rgba.shape[:2]
    sw, sh = max(1, int(w * s)), max(1, int(h * s))
    spr = cv2.resize(rgba, (sw, sh), interpolation=cv2.INTER_AREA)
    over(frame, spr, int(cx - sw / 2), int(y + (h - sh) / 2), min(1.0, k * 2))


def read(path, start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path, "-t", f"{dur + 0.1:.3f}",
           "-vf", f"fps={FPS},scale={W}:{H}:flags=bicubic", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()
    n = int(round(dur * FPS))
    if len(fr) < n:
        fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    return fr[:n]


def zoom(img, z, cy=0.42):
    if z <= 1.001:
        return img.copy()
    zw, zh = int(W / z), int(H / z)
    x0 = (W - zw) // 2
    y0 = int(min(max(cy * H - zh / 2, 0), H - zh))
    return cv2.resize(img[y0:y0 + zh, x0:x0 + zw], (W, H), interpolation=cv2.INTER_LINEAR)


# ------------------------------------------------------------------ main
def main():
    src, music, out = sys.argv[1], sys.argv[2], sys.argv[3]

    talk_len = sum(round((b - a) * FPS) for _, a, b, *_ in TALK) / FPS

    # music: put a beat exactly where the montage starts
    y, sr = librosa.load(music, sr=22050)
    _, beats = librosa.beat.beat_track(y=y, sr=sr)
    bt = librosa.frames_to_time(beats, sr=sr)
    period = float(np.median(np.diff(bt)))
    target = 16.2                      # the track's drop lands on the montage start
    mbeat = float(bt[np.argmin(np.abs(bt - target))])
    m_off = mbeat - talk_len           # music offset at timeline 0
    print(f"talk {talk_len:.2f}s, beat {period:.3f}s, music offset {m_off:.2f}s")

    pill = ig_pill()
    hook1 = outlined("ЖЕНСКОЕ БЕЛЬЁ", 104)
    hook2 = label("ОПТОМ В ШЫМКЕНТЕ", 74)
    place = label("2 ЭТАЖ • БУТИК № 8", 58, bg=(255, 255, 255), fg=RED)

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-vf", "eq=contrast=1.05:saturation=1.12,unsharp=5:5:0.35",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "/tmp/claude-0/s/629328017058/scratchpad/video_only.mp4"], stdin=subprocess.PIPE)

    t_line = 0.0
    speech = []                        # (file, in, out) for the audio track
    for si, (f, a, b, z, cuts, tag) in enumerate(TALK):
        n = int(round((b - a) * FPS))
        speech.append((f, a, a + n / FPS))
        fr = read(f"{src}/{f}", a, n / FPS)
        cut_fr = [(int(round(o * FPS)), read(f"{src}/{cf}", ci, d), lab) for o, cf, ci, d, lab in cuts]
        for i in range(n):
            t = t_line + i / FPS
            img = zoom(fr[i], z)
            for o, cfr, lab in cut_fr:
                if o <= i < o + len(cfr):
                    j = i - o
                    img = zoom(cfr[j], 1.0 + 0.06 * j / len(cfr), 0.5)
                    pop(label(lab, 80), j / FPS, W // 2, 1440, img)
            if tag == "HOOK":
                pop(hook1, i / FPS - 0.05, W // 2, 1170, img)
                pop(hook2, i / FPS - 0.25, W // 2, 1330, img)
            else:
                over(img, pill, (W - pill.shape[1]) // 2, 120, 0.95)
                if si in (1, 2):
                    pop(place, (t - 2.0), W // 2, 1560, img)
            enc.stdin.write(img.tobytes())
        t_line += n / FPS

    # beat montage
    last = None
    for k, (f, a, nb, lab) in enumerate(MONTAGE):
        # quantise each shot to the beat grid of the music
        start_b = sum(m[2] for m in MONTAGE[:k])
        n = int(round((mbeat + (start_b + nb) * period - m_off) * FPS)) - int(round(t_line * FPS))
        fr = read(f"{src}/{f}", a, n / FPS)
        for i in range(n):
            # punch: starts at 1.12 and settles to 1.0 in 6 frames
            z = 1.0 + 0.12 * max(0.0, 1 - i / 6) ** 2
            img = zoom(fr[i], z, 0.5)
            if i < 2:
                img = cv2.addWeighted(img, 0.6, np.full_like(img, 255), 0.4, 0)
            if lab:
                pop(label(lab, 84), i / FPS, W // 2, 1440, img)
            over(img, pill, (W - pill.shape[1]) // 2, 120, 0.95)
            enc.stdin.write(img.tobytes())
            last = fr[i]
        t_line += n / FPS

    # end card fades in over the last montage frame
    card = end_card(last)
    n = int(END_DUR * FPS)
    for i in range(n):
        a = min(1.0, i / 8)
        img = cv2.addWeighted(last, 1 - a, card, a, 0)
        enc.stdin.write(img.tobytes())
    t_line += n / FPS
    enc.stdin.close()
    enc.wait()

    # ---------------------------------------------------------------- audio
    inputs, chains, labels = [], [], []
    for k, (f, a, b) in enumerate(speech):
        inputs += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", f"{src}/{f}"]
        chains.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,"
                      f"afade=t=in:d=0.012,afade=t=out:st={b - a - 0.015:.3f}:d=0.015[s{k}]")
        labels.append(f"[s{k}]")
    mi = len(speech)
    lead = max(0.0, -m_off)            # music enters later if the drop is too early
    inputs += ["-ss", f"{max(m_off, 0):.3f}", "-i", music]
    total = t_line
    end_talk = talk_len
    fc = ";".join(chains) + ";"
    fc += "".join(labels) + f"concat=n={len(speech)}:v=0:a=1,highpass=f=90,afftdn=nf=-25," \
          "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=4," \
          f"loudnorm=I=-14:TP=-1.5,apad=whole_dur={total:.3f},asplit=2[voice][key];"
    # music: quiet under the talk, full in the montage, fade at the end
    fc += f"[{mi}:a]aresample=48000,adelay={int(lead * 1000)}:all=1,atrim=0:{total:.3f}," \
          f"volume='if(lt(t,{end_talk - 0.3:.3f}),0.16,1.0)':eval=frame," \
          f"afade=t=in:st={lead:.3f}:d=1.5,afade=t=out:st={total - 1.2:.3f}:d=1.2[mus];"
    fc += "[mus][key]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300[duck];"
    fc += "[voice][duck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs,
                    "-i", "/tmp/claude-0/s/629328017058/scratchpad/video_only.mp4",
                    "-filter_complex", fc, "-map", f"{mi + 1}:v", "-map", "[out]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    print(f"total {total:.1f}s -> {out}")


if __name__ == "__main__":
    main()

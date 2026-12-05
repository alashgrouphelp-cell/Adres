#!/usr/bin/env python3
"""ShifoMed reel v2: word-level edit + karaoke subtitles.

Cuts are built from a Whisper word transcript (transcript.json) intersected
with the speech envelope: every pause, drawn-out "ыы/эээ" filler and the
repeated phrases are removed. Subtitles show 2-3 words, current word yellow.
Logo and the phone number stay on screen from the first to the last frame.

Usage: python3 render_v2.py SRC.MOV LOGO.JPG transcript.json OUT.mp4
"""
import json
import subprocess
import sys
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import render as R

W, H, FPS = R.W, R.H, R.FPS

# source-time ranges to drop entirely (restart, stumbles, repeats)
DELETE = [
    (0.00, 1.84),     # "Суставные заболевания." – false start, repeated right after
    (17.70, 21.55),   # "С этой мазью, не только с этой, с другой мазью," – stumbling
    (27.15, 28.13),   # repeated "в комплексе брать."
    (91.11, 99.0),    # repeated "Всем добра"
]
# word start (rounded to 0.01) -> exact intervals to keep (drawn-out fillers cut)
OVERRIDE = {
    3.53: [(3.50, 3.86)],      # "не-е-е-е" -> "не"
    4.79: [(4.48, 5.52)],      # "суставы" incl. the quiet "с"
    8.05: [(8.30, 8.62)],      # "Вот" (quiet)
    8.49: [(8.62, 8.75)],      # "у-у-у" -> "у"
    9.91: [(9.85, 10.09)],     # "нас"
    28.13: [(29.00, 29.38)],   # "Нужно" + drag
    29.49: [(29.98, 30.95)],   # "сначала"
    43.41: [(43.41, 43.86)],   # "вы" (drag cut)
    43.75: [(44.28, 44.95)],   # "зря"
    44.71: [(45.10, 45.30)],   # "не-е-е" -> "не"
    45.53: [(45.48, 45.95)],   # "тратите"
    47.09: [(47.28, 47.52)],   # "У-у-у" -> "У"
    78.07: [(78.05, 78.33)],   # "куда-а-а" -> "куда"
    79.39: [(79.26, 79.73)],   # "надо"
}
# display fixes (word start -> text); "" hides a word (merged into previous)
TEXT = {
    21.75: "мазью", 25.79: "лекарство.", 33.81: "желудочно-кишечный", 35.31: "",
    52.33: "желудочно-кишечный", 52.97: "", 56.25: "желудочно-кишечный", 56.73: "",
    70.73: "месяц-другой", 71.11: "", 87.09: "WhatsApp", 90.43: "Всем", 90.85: "добра!",
    21.57: "Любой", 24.39: "Надо", 39.49: "лекарства",
}
PHONE_SCALE = 0.72


# ------------------------------------------------------------------ edit list
def envelope(wav_path):
    w = wave.open(wav_path)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    hop = int(sr * 0.01)
    n = len(x) // hop

    def env(sig, k):
        db = 20 * np.log10(np.sqrt((sig[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
        floor, peak = np.percentile(db, 10), np.percentile(db, 95)
        return db > floor + k * (peak - floor)
    # fricatives (с, ш, з) are quiet but bright: also look at the >2.5 kHz band
    spec = np.fft.rfft(x)
    spec[: int(2500 * len(x) / sr)] = 0
    hi = np.fft.irfft(spec, len(x)).astype(np.float32)
    return env(x, 0.40) | env(hi, 0.40), len(x) / sr


def voiced_runs(sp, a, b):
    i0, i1 = int(a * 100), int(b * 100)
    runs, s = [], None
    for i in range(i0, i1):
        v = sp[i] if i < len(sp) else False
        if v and s is None:
            s = i
        if not v and s is not None:
            runs.append([s / 100, i / 100])
            s = None
    if s is not None:
        runs.append([s / 100, i1 / 100])
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < 0.15:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return [r for r in merged if r[1] - r[0] >= 0.03]


def build_edit(transcript, wav_path):
    sp, dur = envelope(wav_path)
    words = [w for s in transcript for w in s["words"]]
    out = []   # list of dict(text, ivals)
    for wd in words:
        s, e = wd["s"], wd["e"]
        if any(a <= s + 0.02 and e - 0.02 <= b for a, b in DELETE):
            continue
        key = round(s, 2)
        text = TEXT.get(key, wd["w"].strip())
        if key in OVERRIDE:
            iv = [list(x) for x in OVERRIDE[key]]
        else:
            runs = voiced_runs(sp, s, e)
            iv = runs if runs else [[s, e]]
            iv = [[max(s - 0.04, a - 0.05), min(e + 0.06, b + 0.07)] for a, b in iv]
        if text == "" and out:
            out[-1]["ivals"] += iv
            continue
        out.append(dict(text=text, ivals=iv))
    # flatten into source keep-intervals, merging tiny gaps
    segs = []
    for wi, w in enumerate(out):
        for a, b in w["ivals"]:
            if segs and a - segs[-1][1] < 0.09:
                segs[-1][1] = max(segs[-1][1], b)
                segs[-1][3].add(wi)
            else:
                segs.append([a, b, None, {wi}])
    # frame-snap and compute the output timeline
    keep, t_out = [], 0
    for a, b, _, ws in segs:
        fa, fb = int(round(a * FPS)), int(round(b * FPS))
        if fb <= fa:
            continue
        keep.append(dict(fa=fa, fb=fb, out0=t_out))
        t_out += fb - fa

    def to_out(t):
        f = t * FPS
        for k in keep:
            if k["fa"] <= f < k["fb"]:
                return (k["out0"] + f - k["fa"]) / FPS
            if f < k["fa"]:
                return k["out0"] / FPS
        return t_out / FPS

    for w in out:
        w["o0"] = to_out(w["ivals"][0][0])
        w["o1"] = to_out(w["ivals"][-1][1] - 1e-3)
    return keep, out, t_out


def chunks(words):
    """Group words into subtitle lines: max 3 words / 20 chars, break on punctuation."""
    res, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        txt = " ".join(words[j]["text"] for j in cur)
        end_punct = w["text"][-1:] in ".,!?"
        nxt = words[i + 1]["text"] if i + 1 < len(words) else ""
        if end_punct or len(cur) >= 3 or len(txt) + 1 + len(nxt) > 20:
            res.append(cur)
            cur = []
    if cur:
        res.append(cur)
    return res


# ------------------------------------------------------------------ subtitle art
SUB_SIZE = 84


def sub_line(texts, active):
    f = R.font(R.FONT_BLACK, SUB_SIZE)
    clean = [t.rstrip(".,") if t.rstrip(".,") else t for t in texts]
    clean = [t.upper() for t in clean]
    space = f.getlength(" ")
    widths = [f.getlength(t) for t in clean]
    total = sum(widths) + space * (len(clean) - 1)
    stroke = 9
    img = Image.new("RGBA", (int(total) + 80, SUB_SIZE + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 40
    for i, t in enumerate(clean):
        col = R.YELLOW if i == active else R.WHITE
        d.text((x, 30), t, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
        x += widths[i] + space
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.putalpha(img.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6)))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(sh, (3, 6))
    out.alpha_composite(img)
    if out.width > W - 40:
        k = (W - 40) / out.width
        out = out.resize((int(out.width * k), int(out.height * k)), Image.LANCZOS)
    return np.array(out)


def phone_banner_small():
    b = R.phone_banner()
    # relabel: speaker says "write us on WhatsApp"
    return np.array(b.resize((int(b.width * PHONE_SCALE), int(b.height * PHONE_SCALE)), Image.LANCZOS))


def patch_banner_label():
    orig = R.phone_banner

    def banner():
        img = orig()
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 45, img.width - 60, 100), radius=10, fill=R.GREEN + (245,))
        f = R.font(R.FONT_BOLD, 40)
        label = "ЗВОНИТЕ  ·  WHATSAPP"
        d.text(((img.width - f.getlength(label)) / 2, 50), label, font=f, fill=(220, 240, 200))
        return img
    R.phone_banner = banner


# ------------------------------------------------------------------ main
def main():
    src, logo_path, tr_path, out = sys.argv[1:5]
    tmp = out + ".tmp"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000",
                    tmp + ".wav"], check=True)
    keep, words, total = build_edit(json.load(open(tr_path)), tmp + ".wav")
    lines = chunks(words)
    T = total / FPS
    print(f"{len(keep)} cuts, {T:.1f}s, {len(lines)} subtitle lines", flush=True)
    with open(out + ".srt", "w") as fsrt:
        def ts(t):
            return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(t * 1000 % 1000):03d}"
        for i, ln in enumerate(lines):
            a = words[ln[0]]["o0"]
            b = words[lines[i + 1][0]]["o0"] if i + 1 < len(lines) else T
            fsrt.write(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{' '.join(words[j]['text'] for j in ln)}\n\n")

    patch_banner_label()
    logo_small = R.to_np(R.load_logo(logo_path, 190))
    banner = phone_banner_small()
    hook = R.to_np(R.text_block([
        ("ОЗДОРОВИТЕЛЬНЫЙ ЦЕНТР", 76, R.WHITE, R.FONT_BLACK),
        ("SHIFOMED", 136, R.YELLOW, R.FONT_BLACK),
    ]))
    tagline = R.to_np(R.pill("Сила природы в каждой травинке", 44, R.LIGHT_GREEN, R.WHITE))
    card = np.array(R.end_card(R.load_logo(logo_path, 440)))

    # end card from "Пишите на эти номера"
    card_start = next((w["o0"] for w in words if w["text"].startswith("Пишите") and w["o0"] > T * 0.8), T - 4)
    HOOK_END = 3.0
    # sentence starts -> framing changes
    sent_start = {0}
    for i in range(1, len(words)):
        if words[i - 1]["text"][-1:] in ".!?":
            sent_start.add(i)
    sub_cache = {}

    def framing(t):
        idx = 0
        for i, w in enumerate(words):
            if w["o0"] <= t + 1e-6:
                idx = i
        s = max(i for i in sent_start if i <= idx)
        sent_no = sorted(sent_start).index(s)
        return sent_no

    src_to_keep = {}
    for ki, k in enumerate(keep):
        for f in range(k["fa"], k["fb"]):
            src_to_keep[f] = ki

    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-",
         "-vf", "eq=contrast=1.07:saturation=1.15:gamma=0.98,unsharp=5:5:0.5",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", tmp + ".mp4"],
        stdin=subprocess.PIPE)

    oi = 0
    for fi, fr in enumerate(R.frames(src)):
        ki = src_to_keep.get(fi)
        if ki is None:
            continue
        k = keep[ki]
        t = oi / FPS
        sn = framing(t)
        base = 1.0 if sn % 2 == 0 else 1.2
        # tiny zoom change on every mid-sentence jump cut hides the jump
        base += 0.04 * (ki % 2)
        z = base + 0.03 * (fi - k["fa"]) / max(k["fb"] - k["fa"], 1)
        if t >= card_start:
            z = 1.0 + 0.08 * R.ease_out((t - card_start) / 4.0)
        img = R.zoom(fr, z)

        if t >= card_start:
            ca = R.ease_out((t - card_start) / 0.5)
            bl = cv2.GaussianBlur(img, (0, 0), 18)
            img = (img * (1 - ca) + bl * ca * 0.45).astype(np.uint8)
            sc = R.scaled(card, 0.8 + 0.2 * R.back_out((t - card_start) / 0.6))
            R.over(img, sc, (W - sc.shape[1]) // 2, (H - sc.shape[0]) // 2 - 260, ca)

        if t < HOOK_END:
            p = R.back_out(t / 0.5)
            fade = 1.0 if t < HOOK_END - 0.3 else (HOOK_END - t) / 0.3
            hs = R.scaled(hook, 0.7 + 0.3 * p)
            R.over(img, hs, (W - hs.shape[1]) // 2, 280, min(1.0, t / 0.2) * fade)
            if t > 0.4:
                tp = R.ease_out((t - 0.4) / 0.4)
                R.over(img, tagline, (W - tagline.shape[1]) // 2,
                       280 + hook.shape[0] + int(30 * (1 - tp)), tp * fade)

        # subtitles
        li = None
        for i, ln in enumerate(lines):
            if words[ln[0]]["o0"] <= t + 1e-6:
                li = i
        if li is not None:
            ln = lines[li]
            act = 0
            for j, wj in enumerate(ln):
                if words[wj]["o0"] <= t + 1e-6:
                    act = j
            key = (li, act)
            if key not in sub_cache:
                sub_cache[key] = sub_line([words[j]["text"] for j in ln], act)
            sub = sub_cache[key]
            age = t - words[ln[0]]["o0"]
            s = 0.85 + 0.15 * R.back_out(age / 0.18)
            ss = R.scaled(sub, s)
            R.over(img, ss, (W - ss.shape[1]) // 2, 1330 - ss.shape[0] // 2)

        bob = int(4 * np.sin(t * 2.2))
        R.over(img, logo_small, W - logo_small.shape[1] - 10, 50 + bob)
        pulse = 1.0 + 0.03 * max(0.0, np.sin(t * 2 * np.pi / 1.6)) ** 8
        bn = R.scaled(banner, pulse)
        R.over(img, bn, (W - bn.shape[1]) // 2, H - 250 - (bn.shape[0] - banner.shape[0]) // 2)

        enc.stdin.write(img.tobytes())
        oi += 1
    enc.stdin.close()
    enc.wait()
    print(f"video frames: {oi} (planned {total})", flush=True)

    parts, labels = [], []
    for i, k in enumerate(keep):
        s, e = k["fa"] / FPS, k["fb"] / FPS
        fd = min(0.012, (e - s) / 4)
        parts.append(f"[0:a]atrim={s:.4f}:{e:.4f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={fd:.4f},afade=t=out:st={e - s - fd:.4f}:d={fd:.4f}[a{i}]")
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

#!/usr/bin/env python3
"""ShifoMed vertical reel (Instagram / TikTok, 1080x1920).

Interview IMG_8790 is the base; product clips are cut in as B-roll,
logo sits top-left, phone pill at the bottom, word-highlighted Kazakh
subtitles above it, and an end card with logo + phone closes the video.

Usage: python3 shifomed_reel.py SRC_DIR OUT.mp4
"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
PHONE = "8 707 404 71 27"
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
GREEN = (46, 125, 50)
TMP = tempfile.mkdtemp()

# (start, end, corrected Kazakh text) -- timings from Whisper segments
LINES = [
    (1.26, 6.50, "Торпеданы алған адамдар бізден сұрайды:"),
    (6.84, 10.38, "«Торпеданы ішіп едім, қызым күйеуге шығып кетті, содан емес пе?»"),
    (11.14, 15.16, "«Ішіп едім, көшемізге асфальт төселіп кетті, содан емес пе?»"),
    (15.72, 18.60, "«Ішкен едім, балам машина алды, содан емес пе?»"),
    (18.72, 19.58, "Жоқ, содан емес."),
    (19.58, 26.14, "Бұның нағыз әсері: 15 түрлі ауруыңызға айқын көмегі бар."),
    (26.18, 31.26, "Біріншіден, қаныңызды тазартады, вирустарды өлтіріп, несеп арқылы шығарады."),
    (31.70, 34.70, "Гепатиттің қай түрі болса да, вирустарын өлтіреді."),
    (34.70, 41.42, "Зақымданған жасушалардың бәрін қалпына келтіреді."),
    (41.44, 49.20, "Қазіргі заманда 90% адамның бауырын май басқан."),
    (49.30, 50.82, "Соны тазартып береді."),
    (50.92, 56.00, "Цирроз, гепатоз, гепатит, инсульт, инфаркт:"),
    (56.06, 57.90, "соның бәріне пайдасы болады."),
    (58.02, 60.00, "Алып, ішіп көріңіздер!"),
    (60.00, 67.92, "Ұнаса, төмендегі телефон нөміріне хабарласыңыздар!"),
]
# B-roll cut-ins: (file, timeline start, source start, duration)
BROLL = [
    ("IMG_8791.MOV", 20.0, 0.0, 2.7),
    ("IMG_8793.MOV", 27.5, 0.0, 2.6),
    ("IMG_8792.MOV", 36.0, 0.0, 1.76),
    ("IMG_8795.MOV", 50.9, 0.0, 3.6),
]
END_CARD = 67.95

# ------------------------------------------------------------ graphics
def logo_circle(size):
    im = Image.open(os.path.join(SRC, "IMG_8806.JPG")).convert("RGB")
    g = im.convert("L").point(lambda v: 255 if v < 140 else 0)
    x0, y0, x1, y1 = g.getbbox()               # dark-green ring bounds
    # the ring is the outermost dark element; make crop square around it
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = max(x1 - x0, y1 - y0) / 2 + 6
    crop = im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size * 4 - 1, size * 4 - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(crop, (0, 0), mask)
    return out

def shadowed(layer, blur=14, alpha=150):
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    a = layer.split()[3].point(lambda v: v * alpha // 255)
    sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    base.alpha_composite(sh, (0, 8))
    base.alpha_composite(layer)
    return base

def phone_pill(scale=1.0):
    f_small = ImageFont.truetype(FONT_BOLD, int(34 * scale))
    f_num = ImageFont.truetype(FONT_BLACK, int(76 * scale))
    label = "БАЙЛАНЫС / WHATSAPP"
    pw, ph = int(760 * scale), int(170 * scale)
    pill = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(pill)
    d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=int(40 * scale), fill=GREEN + (245,),
                        outline=(255, 255, 255, 255), width=max(3, int(4 * scale)))
    tw = d.textlength(label, font=f_small)
    d.text((30 + (pw - tw) / 2, 30 + 18 * scale), label, font=f_small, fill=(205, 240, 190, 255))
    tw = d.textlength(PHONE, font=f_num)
    d.text((30 + (pw - tw) / 2, 30 + 62 * scale), PHONE, font=f_num, fill=(255, 255, 255, 255))
    return shadowed(pill)

def overlay_png():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lg = shadowed(logo_circle(210), blur=10)
    ov.alpha_composite(lg, (40, 100))
    pill = phone_pill()
    ov.alpha_composite(pill, ((W - pill.width) // 2, 1500))
    p = os.path.join(TMP, "overlay.png"); ov.save(p); return p

def endcard_png():
    ov = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    lg = shadowed(logo_circle(560), blur=18)
    ov.alpha_composite(lg, ((W - lg.width) // 2, 430))
    pill = phone_pill(1.2)
    ov.alpha_composite(pill, ((W - pill.width) // 2, 1150))
    p = os.path.join(TMP, "endcard.png"); ov.save(p); return p

# ------------------------------------------------------------ subtitles
def ts(t):
    t = max(t, 0); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def chunks(words, maxc=22):
    out, cur = [], []
    for w in words:
        if cur and len(" ".join(cur + [w])) > maxc:
            out.append(cur); cur = []
        cur.append(w)
        if w[-1] in ".,:!?»" and len(" ".join(cur)) > 10:
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def subtitles_ass():
    ev = []
    for st, en, text in LINES:
        words = text.split()
        total = sum(len(w) + 1 for w in words)
        t, wt = st, []
        for w in words:
            d = (en - st) * (len(w) + 1) / total
            wt.append((t, t + d)); t += d
        i = 0
        for ch in chunks(words):
            cs, ce = wt[i][0], wt[i + len(ch) - 1][1]
            for k in range(len(ch)):
                a = wt[i + k][0]
                b = wt[i + k + 1][0] if k + 1 < len(ch) else ce
                parts = [("{\\c&H00E6FF&}" + w + "{\\c&HFFFFFF&}") if j == k else w for j, w in enumerate(ch)]
                ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{{\\fad(0,0)}}" + " ".join(parts))
            i += len(ch)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter Display Black,82,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,7,3,2,70,70,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    p = os.path.join(TMP, "subs.ass")
    open(p, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
    return p

# ------------------------------------------------------------ render
ov, ec, ass = overlay_png(), endcard_png(), subtitles_ass()
main = os.path.join(SRC, "IMG_8790.MOV")
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", main]))
inputs = ["-i", main]
for f, t0, s0, d in BROLL:
    inputs += ["-ss", str(s0), "-t", str(d), "-i", os.path.join(SRC, f)]
inputs += ["-loop", "1", "-i", ov, "-loop", "1", "-t", str(dur), "-i", ec]
look = "eq=contrast=1.06:saturation=1.12:brightness=0.01,unsharp=5:5:0.6"
fc = [f"[0:v]scale={W}:{H}:flags=lanczos,{look},setsar=1,fps=30[v0]"]
prev = "v0"
for k, (f, t0, s0, d) in enumerate(BROLL, 1):
    fc.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{look},"
              f"fps=30,setsar=1,setpts=PTS-STARTPTS+{t0}/TB[b{k}]")
    fc.append(f"[{prev}][b{k}]overlay=enable='between(t,{t0},{t0 + d - 0.04})':eof_action=pass[v{k}]")
    prev = f"v{k}"
n = len(BROLL) + 1
fc.append(f"[{prev}]ass={ass}:fontsdir=/usr/share/fonts/opentype/inter[vs]")
fc.append(f"[vs][{n}:v]overlay=shortest=1[vo]")
fc.append(f"[{n + 1}:v]format=rgba,fade=in:st={END_CARD}:d=0.4:alpha=1[ecf]")
fc.append(f"[vo][ecf]overlay=shortest=1,format=yuv420p[v]")
fc.append("[0:a]highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=100,"
          "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]")
cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
       "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-r", "30", "-b:v", "0", "-maxrate", "16M", "-bufsize", "24M",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("done", OUT)

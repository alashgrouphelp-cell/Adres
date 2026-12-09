#!/usr/bin/env python3
"""ShifoMed vertical reel #5 (IMG_8798: diabetes tincture, chicory, Alatoo; Russian speech) (Instagram / TikTok, 1080x1920).

Interview IMG_8790 is the base; product clips are cut in as B-roll,
logo sits top-left, phone pill at the bottom, word-highlighted Kazakh
subtitles above it, and an end card with logo + phone closes the video.

Pauses, a false start and an "ээ" filler are cut out (jump cuts alternate
a slight punch-in), and an optional music bed sits under the voice.

Usage: python3 shifomed_reel.py SRC_DIR OUT.mp4 [MUSIC.mp3]
"""
import os, re, subprocess, sys, tempfile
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
    (0.75, 2.25, "Сахарный диабет."),
    (2.35, 3.75, "Кого мучает сахар,"),
    (3.93, 5.39, "у кого сахар повышенный —"),
    (5.69, 7.49, "у нас есть решение."),
    (7.60, 10.78, "Вот настойка от диабета — «Диабетическая»."),
    (11.58, 15.66, "Будете принимать по одной чайной ложке два раза в день,"),
    (16.20, 18.14, "или два-три раза в день."),
    (18.24, 20.18, "У вас будет сахар в норме,"),
    (20.34, 25.46, "вы не будете покупать в аптеке всякие лекарства за большие суммы."),
    (25.63, 27.25, "Это первый вариант."),
    (27.31, 28.43, "Второй вариант —"),
    (28.69, 31.15, "цикорий. Цикорий в пачке."),
    (31.83, 33.45, "Готовый: промыли,"),
    (34.44, 37.44, "высушили в тени, измельчили."),
    (38.02, 38.58, "Чистый."),
    (39.87, 42.30, "Если вы помните, мы сделали видео, ездили,"),
    (42.46, 44.46, "где мы это всё собираем —"),
    (45.22, 46.26, "вдали от города."),
    (47.46, 49.08, "Экологически чистый продукт."),
    (49.30, 50.50, "Поэтому, если сахар мучает —"),
    (50.90, 52.20, "возьмите, попробуйте."),
    (53.37, 56.79, "Будете пить одну столовую ложку на литр воды."),
    (56.99, 59.69, "Два-три дня пропьёте — у вас сахар будет в норме."),
    (59.92, 63.10, "Лишних денег вы не будете тратить на лекарства."),
    (63.38, 64.64, "Он безвредный."),
    (64.68, 66.38, "Два-три дня — потом отдыхать."),
    (67.04, 68.99, "У вас будет сахар в норме."),
    (69.31, 72.85, "Если будет получаться, будете поднимать до 1 литра в день."),
    (74.11, 76.50, "Поэтому берите, пользуйтесь."),
    (76.89, 77.28, "И ещё есть вот"),
    (78.20, 79.12, "продукция Alatoo."),
    (80.15, 82.22, "Для сахара очень хорошо помогает."),
    (82.34, 85.62, "Одна бутылка вам на 3 дня хватит."),
    (86.17, 86.66, "Поэтому"),
    (87.90, 90.17, "можете взять тут на выбор."),
    (90.19, 92.30, "Есть ещё другие лекарства от сахара."),
    (92.97, 94.37, "Поэтому берите, пользуйтесь."),
    (95.01, 97.44, "Не болейте, всем здоровья!"),
    (97.58, 99.36, "Пишите нам в WhatsApp."),
    (99.82, 103.14, "Мы вас любим, мы вас ценим."),
    (103.70, 105.71, "Пишите, кто у нас лекарство брал."),
    (105.81, 107.21, "Пишите нам в WhatsApp,"),
    (107.35, 109.19, "звоните, не теряйтесь!"),
]
# hand-picked cuts (original timeline): "ээ" fillers
MANUAL_CUTS = [(7.86, 8.60), (23.74, 24.56), (38.46, 39.87), (46.20, 47.46), (52.20, 53.37),
               (77.28, 78.20), (86.66, 87.90), (89.17, 89.55)]
SPEECH_IN, SPEECH_OUT = 0.70, 109.30
PAUSE_MAX, PAUSE_KEEP = 0.18, 0.08      # pauses longer than this keep 2x PAUSE_KEEP
END_DUR = 2.6
MUSIC = sys.argv[3] if len(sys.argv) > 3 else None
# B-roll cut-ins: (file, timeline start, source start, duration)
BROLL = [  # (file, ORIGINAL-timeline start, source start, duration)
    ("IMG_8795.MOV", 78.3, 0.0, 3.0),
]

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

def subtitles_ass(remap):
    ev = []
    for st, en, text in LINES:
        st, en = remap(st), remap(en)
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

# ------------------------------------------------------------ edit list
def keep_segments(main):
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", main, "-af", "highpass=f=80,afftdn=nf=-25,loudnorm=I=-18,silencedetect=n=-32dB:d=0.18",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = [(float(a), float(b)) for a, b in re.findall(r"silence_start: ([\d.]+).*?silence_end: ([\d.]+)", log, re.S)]
    cuts = [(a + PAUSE_KEEP, b - PAUSE_KEEP) for a, b in sil if b - a > PAUSE_MAX]
    cuts += MANUAL_CUTS
    cuts.sort()
    segs, t = [], SPEECH_IN
    for a, b in cuts:
        if b <= t: continue
        if a >= SPEECH_OUT: break
        if a > t + 0.05: segs.append((t, a))
        t = max(t, b)
    if t < SPEECH_OUT: segs.append((t, SPEECH_OUT))
    return segs

def make_remap(segs):
    def remap(x):
        acc = 0.0
        for a, b in segs:
            if x < a: return acc
            if x <= b: return acc + x - a
            acc += b - a
        return acc
    return remap

# ------------------------------------------------------------ render
main = os.path.join(SRC, "IMG_8798.MOV")
segs = keep_segments(main)
remap = make_remap(segs)
body = sum(b - a for a, b in segs)
total = body + END_DUR
print(f"{len(segs)} pieces, {body:.2f}s speech + {END_DUR}s end card")
ov, ec, ass = overlay_png(), endcard_png(), subtitles_ass(remap)
look = "eq=contrast=1.06:saturation=1.12:brightness=0.01,unsharp=5:5:0.6"
inputs = ["-i", main]
fc = [f"[0:v]scale={W}:{H}:flags=lanczos,{look},setsar=1,fps=30,split={len(segs)}" +
      "".join(f"[s{i}]" for i in range(len(segs))),
      "[0:a]asplit=" + str(len(segs)) + "".join(f"[sa{i}]" for i in range(len(segs)))]
cat = ""
for i, (a, b) in enumerate(segs):
    zoom = "" if i % 2 == 0 else f",scale={int(W*1.09)}:-2,crop={W}:{H}:(iw-{W})/2:(ih-{H})*0.35,setsar=1"
    fc.append(f"[s{i}]trim={a}:{b},setpts=PTS-STARTPTS{zoom}[c{i}]")
    fc.append(f"[sa{i}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,"
              f"afade=t=out:st={b - a - 0.012:.3f}:d=0.012[ca{i}]")
    cat += f"[c{i}][ca{i}]"
fc.append(f"{cat}concat=n={len(segs)}:v=1:a=1[vcat][acat]")
fc.append(f"[vcat]tpad=stop_mode=clone:stop_duration={END_DUR}[v0]")
prev, k = "v0", 0
for f, t0, s0, d in BROLL:
    k += 1; t0 = remap(t0)
    inputs += ["-ss", str(s0), "-t", str(d), "-i", os.path.join(SRC, f)]
    fc.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{look},"
              f"fps=30,setsar=1,setpts=PTS-STARTPTS+{t0:.3f}/TB[b{k}]")
    fc.append(f"[{prev}][b{k}]overlay=enable='between(t,{t0:.3f},{t0 + d - 0.04:.3f})':eof_action=pass[v{k}]")
    prev = f"v{k}"
n = k + 1
inputs += ["-loop", "1", "-t", f"{total:.3f}", "-i", ov, "-loop", "1", "-t", f"{total:.3f}", "-i", ec]
fc.append(f"[{prev}]ass={ass}:fontsdir=/usr/share/fonts/opentype/inter[vs]")
fc.append(f"[vs][{n}:v]overlay=shortest=1[vo]")
fc.append(f"[{n + 1}:v]format=rgba,fade=in:st={body:.3f}:d=0.35:alpha=1[ecf]")
fc.append(f"[vo][ecf]overlay=shortest=1,format=yuv420p[v]")
fc.append("[acat]highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=100,"
          f"loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,apad=whole_dur={total:.3f},asplit[voice][vkey]")
amap = "[voice]"
if MUSIC:
    inputs += ["-i", MUSIC]
    m = n + 2
    # music bed ~24 dB under the voice, ducked further while he speaks, swells on the end card, fades out
    fc.append(f"[{m}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,aresample=48000,loudnorm=I=-24:TP=-4,volume=-14dB,"
              f"volume='if(gte(t,{body:.3f}),min(1+(t-{body:.3f})*8,3.5),1)':eval=frame,"
              f"afade=t=in:d=0.8,afade=t=out:st={total - 1.2:.3f}:d=1.2[mus0]")
    fc.append("[mus0][vkey]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[mus]")
    fc.append("[voice][mus]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]")
    amap = "[a]"
cmd = ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc),
       "-map", "[v]", "-map", amap, "-t", f"{total:.3f}",
       "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-r", "30", "-maxrate", "16M", "-bufsize", "24M",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("done", OUT)

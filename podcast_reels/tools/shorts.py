#!/usr/bin/env python3
"""Vertical 9:16 shorts from a horizontal multicam podcast.

  python3 shorts.py CLIPS.json CLIP_ID OUT.mp4

Each clip has `segs`: list of [start, end, text] in source seconds, where text
is the corrected transcript of that piece.  Words are aligned to Whisper word
timings (words.jsonl), pauses longer than GAP are cut out, the 9:16 window
follows the visible / speaking person, punch-in zooms land on *starred* words.
"""
import difflib, json, os, re, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = "/tmp/claude-0/s/832362838901/scratchpad/src/podcast.mp4"
WORK = "/tmp/claude-0/s/832362838901/scratchpad/work"
W, H, FPS = 1080, 1920, 25
SW, SH = 1920, 1080
GAP = 0.32          # silences longer than this are cut
PAD = 0.08          # keep this much air around words
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_T = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
YEL = (255, 214, 0)
GRN = (64, 230, 120)
WHITE = (255, 255, 255)
SUB_Y = 1235        # centre line of subtitles (safe zone: above captions/UI)

# ------------------------------------------------------------------ words
def load_words(cid):
    import glob
    ws = []
    for fn in sorted(glob.glob(f"{WORK}/tr_r*.jsonl")):
        for l in open(fn):
            d = json.loads(l)
            for s, e, w in d["w"]:
                ws.append((s, e, w.strip()))
    ws.sort()
    out = []
    for w in ws:
        if out and abs(w[0] - out[-1][0]) < 0.25 and norm(w[2]) == norm(out[-1][2]):
            continue
        if out and w[0] < out[-1][1] - 0.05:      # overlap from another file
            continue
        out.append(w)
    return out

ALL_WORDS = None

def norm(w):
    return re.sub(r"[^\wё]", "", w.lower().replace("ё", "е"))

def align(seg_start, seg_end, text):
    """Return [(start, end, word, flags)] for corrected `text` inside a range."""
    src = [w for w in ALL_WORDS if w[1] > seg_start - 0.05 and w[0] < seg_end + 0.05]
    toks = text.split()
    words, flags = [], []
    for t in toks:
        f = set()
        while t and t[0] in "*^~":
            f.add({"*": "key", "^": "zoom", "~": "cut"}[t[0]]); t = t[1:]
        words.append(t); flags.append(f)
    a = [norm(w[2]) for w in src]
    b = [norm(w) for w in words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    times = [None] * len(words)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[j1 + k] = (src[i1 + k][0], src[i1 + k][1])
        elif op == "replace" and i2 > i1:
            s0, e0 = src[i1][0], src[i2 - 1][1]
            n = j2 - j1
            for k in range(n):
                times[j1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
    # interpolate the rest
    for j in range(len(words)):
        if times[j] is None:
            pj = next((times[k][1] for k in range(j - 1, -1, -1) if times[k]), seg_start)
            nj = next((times[k][0] for k in range(j + 1, len(words)) if times[k]), seg_end)
            run = [k for k in range(j, len(words)) if times[k] is None]
            run = run[:next((i for i, k in enumerate(run) if k != j + i), len(run))]
            n = len(run)
            for i, k in enumerate(run):
                times[k] = (pj + (nj - pj) * i / n, pj + (nj - pj) * (i + 1) / n)
    out = []
    for (s, e), w, f in zip(times, words, flags):
        s = max(s, seg_start); e = min(max(e, s + 0.06), seg_end)
        out.append([s, e, w, f])
    for i in range(len(out) - 1):          # monotonic
        if out[i + 1][0] < out[i][0]:
            out[i + 1][0] = out[i][0] + 0.02
    return out

def cut_pauses(seg_start, seg_end, words):
    """Split a segment into pieces, removing silences > GAP and ~cut words."""
    keep = [w for w in words if "cut" not in w[3]]
    if not keep:
        return []
    pieces = []
    cur = [max(seg_start, keep[0][0] - PAD), None]
    for a, b in zip(keep, keep[1:]):
        cut_between = any("cut" in w[3] and w[0] >= a[1] - 0.02 and w[1] <= b[0] + 0.02 + 1e-3
                          for w in words) or any("cut" in w[3] and a[0] < w[0] < b[0] for w in words)
        if b[0] - a[1] > GAP or cut_between:
            pad = PAD if not cut_between else 0.03
            mid_a = a[1] + min(pad, (b[0] - a[1]) / 2) if not cut_between else a[1] + 0.03
            mid_b = b[0] - min(pad, (b[0] - a[1]) / 2) if not cut_between else b[0] - 0.03
            cur[1] = mid_a
            pieces.append(cur)
            cur = [mid_b, None]
    cur[1] = min(seg_end, keep[-1][1] + PAD + 0.1)
    pieces.append(cur)
    return [p for p in pieces if p[1] - p[0] > 0.1]

# ------------------------------------------------------------------ framing
FRAMES = None
KEYS = None

def fr_at(t):
    k = round(round(t * 5) / 5, 1)
    import bisect
    i = bisect.bisect_left(KEYS, k)
    i = min(max(i, 0), len(KEYS) - 1)
    if i > 0 and abs(KEYS[i - 1] - k) < abs(KEYS[i] - k):
        i -= 1
    return FRAMES[str(KEYS[i])]

def big_face(fr):
    fs = [f for f in fr["f"] + fr["p"] if f[3] > 38 and f[1] < 160]
    if not fs:
        return None
    f = max(fs, key=lambda f: f[3])
    return (f[0] + f[2] / 2) / 480, (f[1] + f[3] / 2) / 270

def plan_crop(pieces, spk_of):
    """Per output frame: centre x (0..1), centre y (0..1), kind."""
    ts = []
    for s, e in pieces:
        n = int(round((e - s) * FPS))
        ts += [s + i / FPS for i in range(n)]
    frs = [fr_at(t) for t in ts]
    th = [np.array(f["th"], float) for f in frs]
    # shot boundaries: piece joins + big thumbnail change
    cuts = [0]
    acc = 0
    joins = set()
    for s, e in pieces:
        acc += int(round((e - s) * FPS)); joins.add(acc)
    for i in range(1, len(ts)):
        if i in joins or np.abs(th[i] - th[i - 1]).mean() > 14:
            cuts.append(i)
    cuts.append(len(ts))
    cx = np.zeros(len(ts)); cy = np.full(len(ts), 0.42); kind = ["w"] * len(ts)
    for a, b in zip(cuts, cuts[1:]):
        if b <= a:
            continue
        sh = frs[a:b]
        bf = [big_face(f) for f in sh]
        nb = sum(1 for x in bf if x)
        blue = np.median([f["ba"] for f in sh])
        if nb >= 0.35 * len(sh) or blue > 9000:
            xs = [x[0] for x in bf if x]
            ys = [x[1] for x in bf if x]
            if xs:
                x = float(np.median(xs)); y = float(np.median(ys))
            else:
                x = float(np.median([f["bx"] for f in sh])); y = 0.35
            cx[a:b] = x; cy[a:b] = min(max(y + 0.08, 0.38), 0.6); kind[a:b] = ["c"] * (b - a)
        else:
            bxs = [f["bx"] for f in sh if f["ba"] > 60 and f["bx"] < 0.5]
            host = float(np.median(bxs)) if bxs else 0.27
            gx = []
            for f in sh:
                for q in f["f"] + f["p"]:
                    c = (q[0] + q[2] / 2) / 480
                    if c > 0.5:
                        gx.append(c)
            guest = float(np.median(gx)) if gx else 0.71
            # speaker per frame, with min hold 1s to avoid ping-pong
            who = [spk_of(ts[i]) for i in range(a, b)]
            cur = who[0]; hold = 0
            for i in range(b - a):
                if who[i] != cur and hold >= FPS:
                    cur = who[i]; hold = 0
                hold += 1
                cx[a + i] = host if cur == "h" else guest
            cy[a:b] = 0.5
    return ts, cx, cy, kind

# ------------------------------------------------------------------ text
_fcache = {}
def font(size, path=FONT):
    k = (size, path)
    if k not in _fcache:
        _fcache[k] = ImageFont.truetype(path, size)
    return _fcache[k]

def chunk_words(words, maxc=16, maxw=3):
    """Group words into caption lines (by time & length)."""
    groups, cur = [], []
    for w in words:
        txt = " ".join(x[2] for x in cur + [w])
        end_sent = cur and re.search(r"[.!?…]$", cur[-1][2])
        gap = cur and w[0] - cur[-1][1] > 0.45
        weak = cur and len(norm(cur[-1][2])) <= 2 and not end_sent
        if cur and (len(txt) > maxc + (6 if weak else 0) or len(cur) >= maxw + (1 if weak else 0) or end_sent or gap):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups

def render_caption(group, t):
    """RGBA caption image for output time t (group words carry output times)."""
    size = 92
    f = font(size)
    disp = [re.sub(r"[,;:]$", "", w[2]).upper() for w in group]
    sp = f.getlength(" ")
    widths = [f.getlength(d) for d in disp]
    total = sum(widths) + sp * (len(disp) - 1)
    scale = min(1.0, 960 / total)
    img = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    lay = Image.new("RGBA", (int(total) + 60, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = 30
    for w, txt, wd in zip(group, disp, widths):
        active = w[0] <= t < w[1] + 0.05
        spoken = t >= w[0]
        if "key" in w[3]:
            col = YEL
        else:
            col = WHITE
        if active and "key" not in w[3]:
            col = GRN if False else WHITE
        alpha = 255 if spoken else 120
        c = col + (alpha,)
        d.text((x, 40), txt, font=f, fill=c, stroke_width=7, stroke_fill=(0, 0, 0, int(alpha * 0.9)))
        x += wd + sp
    if scale < 1:
        lay = lay.resize((int(lay.width * scale), int(lay.height * scale)), Image.LANCZOS)
    # pop-in of the group
    age = t - group[0][0]
    pop = 0.86 + 0.14 * min(1, max(age, 0) / 0.12) if age < 0.12 else 1.0
    if pop != 1.0:
        lay = lay.resize((max(1, int(lay.width * pop)), max(1, int(lay.height * pop))), Image.LANCZOS)
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55)))
    ox = (W - lay.width) // 2
    oy = (260 - lay.height) // 2
    img.alpha_composite(sh, (ox, oy + 6))
    img.alpha_composite(lay, (ox, oy))
    return img

def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    return lines

def render_hook(text):
    """Top headline plate shown for the first seconds."""
    f = font(70, FONT_T)
    lines = wrap(text.upper(), f, 900)
    lh = 84
    hgt = lh * len(lines) + 56
    img = Image.new("RGBA", (W, hgt + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    wmax = max(f.getlength(l) for l in lines)
    x0 = (W - wmax) / 2 - 34
    d.rounded_rectangle((x0, 10, W - x0, 10 + hgt), radius=26, fill=(12, 12, 12, 215))
    y = 10 + 28
    for l in lines:
        parts = l.split("|")
        lw = f.getlength(l.replace("|", ""))
        x = (W - lw) / 2
        for i, p in enumerate(parts):
            d.text((x, y), p, font=f, fill=YEL if i % 2 else WHITE)
            x += f.getlength(p)
        y += lh
    return img

# ------------------------------------------------------------------ video
def read_frames(s, e):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{s:.3f}", "-i", SRC, "-t", f"{e - s + 0.2:.3f}",
           "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=SW * SH * 3 * 2)
    n = SW * SH * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
    p.stdout.close(); p.wait()

def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def main():
    global ALL_WORDS, FRAMES, KEYS
    clips = json.load(open(sys.argv[1]))
    cid = sys.argv[2]
    out = sys.argv[3]
    clip = next(c for c in clips if c["id"] == cid)
    ALL_WORDS = load_words(cid)
    import os
    FRAMES = json.load(open(os.environ.get("FRAMES", f"{WORK}/frames.json")))
    KEYS = sorted(float(k) for k in FRAMES)
    FRAMES = {str(float(k)): v for k, v in FRAMES.items()}

    # 1) words + pieces
    pieces, owords, spk = [], [], []
    for s, e, who, text in clip["segs"]:
        ws = align(s, e, text)
        global GAP
        GAP = clip.get("gap", 0.32)
        ps = cut_pauses(s, e, ws)
        pieces += ps
        spk.append((s, e, who))
        for w in ws:
            if "cut" not in w[3]:
                owords.append(w)
    # map source time -> output time
    offs, acc = [], 0.0
    for s, e in pieces:
        offs.append((s, e, acc)); acc += e - s
    total = acc
    if os.environ.get("DRY"):
        print(f"{cid}: {total:.1f}s {len(pieces)} pieces"); return

    def to_out(t):
        best = None
        for s, e, o in offs:
            if s - 1e-6 <= t <= e + 1e-6:
                return o + t - s
            if t < s:
                return o if best is None else best
            best = o + e - s
        return best

    ow = []
    for s, e, w, f in owords:
        os_, oe = to_out(s), to_out(e)
        if oe - os_ < 0.05:
            oe = os_ + 0.12
        ow.append((os_, oe, w, f))
    groups = chunk_words(ow)
    for gi in range(len(groups) - 1):    # keep group on screen until next starts
        pass
    g_times = [(g[0][0], groups[i + 1][0][0] if i + 1 < len(groups) else g[-1][1] + 0.4)
               for i, g in enumerate(groups)]
    zooms = [w[0] for w in ow if "zoom" in w[3]]

    # 2) framing
    def spk_of(t):
        for s, e, who in spk:
            if s - 0.3 <= t <= e + 0.3:
                return who
        return "g"
    ts, cxs, cys, kinds = plan_crop(pieces, spk_of)
    hook = render_hook(clip["hook"]) if clip.get("hook") else None
    ga = np.zeros((H, 1), np.float32)
    yy = np.arange(H)
    ga[:, 0] = np.clip((yy - 1440) / 420, 0, 1) ** 1.3 * 0.82
    ga[:, 0] += np.clip((260 - yy) / 260, 0, 1) ** 1.5 * 0.35
    grad = ga[:, :, None]

    # 3) audio
    af = []
    for i, (s, e) in enumerate(pieces):
        d = e - s
        af.append(f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.012,afade=t=out:st={max(d - 0.015, 0):.3f}:d=0.015[a{i}]")
    graph = ";".join(af) + ";" + "".join(f"[a{i}]" for i in range(len(pieces))) + \
        f"concat=n={len(pieces)}:v=0:a=1,highpass=f=70,lowpass=f=15000," \
        "afftdn=nr=12:nf=-42:tn=1,equalizer=f=180:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2," \
        "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2," \
        "loudnorm=I=-14:TP=-1.2:LRA=9[aout]"
    apath = out + ".wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", graph,
                    "-map", "[aout]", "-ar", "48000", apath], check=True)

    # 4) video
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", apath,
                            "-vf", "unsharp=5:5:0.55:3:3:0.0,eq=contrast=1.04:saturation=1.08",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                           stdin=subprocess.PIPE)
    fi = 0
    prev_cx = None
    cut_alt = 0
    for pi, (s, e) in enumerate(pieces):
        n = int(round((e - s) * FPS))
        # alternate framing on jump cuts inside the same shot to hide them
        if pi > 0:
            cut_alt ^= 1
        k = 0
        for fr in read_frames(s, e):
            if k >= n:
                break
            t_out = offs[pi][2] + k / FPS
            cx = cxs[fi] * SW
            kind = kinds[fi]
            z = 1.0 + (0.06 if cut_alt else 0.0)
            for zt in zooms:                       # punch-in on key moments
                dt = t_out - zt
                if -0.25 < dt < 3.2:
                    z += 0.12 * ease((dt + 0.25) / 0.45) * (1 - ease((dt - 2.4) / 0.8))
            if t_out < 2.0:                        # slow hook push-in
                z += 0.05 * (1 - t_out / 2.0)
            cw = SH * 9 / 16 / z
            ch = SH / z
            # head room: keep faces upper third in close-ups
            cy = cys[fi] * SH
            x0 = min(max(cx - cw / 2, 0), SW - cw)
            y0 = min(max(cy - ch / 2, 0), SH - ch)
            M = np.float32([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]])
            img = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LANCZOS4)
            img = (img.astype(np.float32) * (1 - grad)).astype(np.uint8)
            pim = Image.fromarray(img).convert("RGBA")
            # subtitles
            for gi, (gs, ge) in enumerate(g_times):
                if gs <= t_out < ge:
                    cap = render_caption(groups[gi], t_out)
                    pim.alpha_composite(cap, (0, SUB_Y - 130))
                    break
            if hook is not None and t_out < clip.get("hook_dur", 3.0):
                a = 1.0 - ease((t_out - clip.get("hook_dur", 3.0) + 0.3) / 0.3)
                hk = hook if a >= 1 else Image.blend(Image.new("RGBA", hook.size, (0, 0, 0, 0)), hook, a)
                pim.alpha_composite(hk, (0, 250))
            enc.stdin.write(np.asarray(pim.convert("RGB")).tobytes())
            fi += 1; k += 1
            if fi >= len(cxs):
                break
        while k < n and fi < len(cxs):           # pad if decoder came up short
            enc.stdin.write(np.asarray(pim.convert("RGB")).tobytes()); fi += 1; k += 1
    enc.stdin.close(); enc.wait()
    print(f"{cid}: {total:.1f}s, {len(pieces)} pieces -> {out}")

if __name__ == "__main__":
    main()

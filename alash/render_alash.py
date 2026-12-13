#!/usr/bin/env python3
"""Vertical promo reel for ALASH MARKETING — "Эволюция маркетинга".

Structure follows the reference ad: a headline over four "stages" shown side
by side (here: phones with an Instagram-like profile whose feed, follower
counter and reach chart get better from stage to stage), the camera then
glides from the weakest stage to ALASH MARKETING, and a glowing end card with
a typed subtitle and a call-to-action button closes the video.

Everything is drawn procedurally (PIL + OpenCV), no footage needed.

Usage: python3 render_alash.py OUT.mp4 [MUSIC.mp3]
"""
import math
import random
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
DUR = 15.0
N = int(DUR * FPS)

F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
F_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
F_MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"

GOLD = (255, 196, 46)
GOLD2 = (255, 140, 30)
WHITE = (255, 255, 255)
BG = (6, 6, 9)

HANDLE = "@alash.marketing"
BRAND = "Alash Marketing"
SUBTITLE = "SMM · Таргет · Контент"
CTA = "Написать в Direct"
HEAD1, HEAD2 = "ЭВОЛЮЦИЯ", "МАРКЕТИНГА"

# Timeline (seconds)
T_PAN0 = 6.0      # camera leaves the wide shot
T_PAN1 = 9.6      # camera arrives at ALASH
T_END = 10.4      # cross-fade to end card starts
T_END1 = 11.0

_fc = {}


def font(path, size):
    key = (path, size)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(path, size)
    return _fc[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def glow(img, radius, strength=1.0):
    """Return img with a blurred copy of itself added behind it."""
    g = img.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        a = np.array(g).astype(np.float32)
        a[..., 3] = np.clip(a[..., 3] * strength, 0, 255)
        g = Image.fromarray(a.astype(np.uint8))
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(img)
    return out


def fmt_num(v):
    v = int(v)
    if v >= 10000:
        return f"{v / 1000:.1f}K".replace(".0K", "K").replace(".", ",")
    return f"{v:,}".replace(",", " ")


# --------------------------------------------------------------------------
# Stage icons (drawn at 2x then downsampled for smooth edges)
# --------------------------------------------------------------------------

def icon(kind, size):
    s = size * 2
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = s // 5
    if kind == "self":
        d.rounded_rectangle([0, 0, s - 1, s - 1], r, fill=(245, 245, 245))
        # a tangled scribble
        rnd = random.Random(3)
        pts = [(s * 0.5, s * 0.5)]
        for _ in range(14):
            pts.append((s * (0.2 + 0.6 * rnd.random()), s * (0.2 + 0.6 * rnd.random())))
        d.line(pts, fill=(40, 40, 40), width=max(2, s // 28), joint="curve")
    elif kind == "free":
        d.rounded_rectangle([0, 0, s - 1, s - 1], r, fill=(232, 70, 60))
        # laptop
        d.rounded_rectangle([s * .24, s * .28, s * .76, s * .62], s // 30, outline=WHITE, width=s // 18)
        d.rounded_rectangle([s * .14, s * .66, s * .86, s * .74], s // 40, fill=WHITE)
    elif kind == "agency":
        d.rounded_rectangle([0, 0, s - 1, s - 1], r, fill=(40, 110, 245))
        # building
        d.rectangle([s * .3, s * .22, s * .7, s * .8], fill=WHITE)
        for yy in (0.3, 0.44, 0.58):
            for xx in (0.37, 0.55):
                d.rectangle([s * xx, s * yy, s * (xx + .09), s * (yy + .08)], fill=(40, 110, 245))
    elif kind == "alash":
        d.rounded_rectangle([0, 0, s - 1, s - 1], r, fill=(20, 18, 14))
        emblem(d, s / 2, s / 2, s * 0.36, GOLD)
    return im.resize((size, size), Image.LANCZOS)


def emblem(d, cx, cy, R, col, width=None):
    """ALASH emblem: a stylised 'A' / rising arrow inside a ring."""
    width = width or max(2, int(R * 0.16))
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=col, width=width)
    top = (cx, cy - R * 0.62)
    bl = (cx - R * 0.52, cy + R * 0.5)
    br = (cx + R * 0.52, cy + R * 0.5)
    d.line([bl, top, br], fill=col, width=width, joint="curve")
    d.line([(cx - R * 0.26, cy + R * 0.12), (cx + R * 0.26, cy + R * 0.12)], fill=col, width=width)


# --------------------------------------------------------------------------
# Phone mock-ups for the four stages
# --------------------------------------------------------------------------
PW, PH = 600, 1140          # phone size in "world" pixels

STAGES = [
    dict(kind="self", name="Сам", followers=137, posts=4, quality=0.0, color=(150, 150, 150)),
    dict(kind="free", name="Фрилансер", followers=1240, posts=7, quality=0.33, color=(232, 70, 60)),
    dict(kind="agency", name="Агентство", followers=8700, posts=9, quality=0.66, color=(40, 110, 245)),
    dict(kind="alash", name="Alash Marketing", followers=128000, posts=9, quality=1.0, color=GOLD),
]


def chart_series(q, n=60, seed=0):
    rnd = random.Random(seed)
    ys = []
    for i in range(n):
        x = i / (n - 1)
        if q < 0.1:      # flat, chaotic, sliding down
            y = 0.25 - 0.12 * x + 0.12 * math.sin(i * 1.7) * rnd.random()
        elif q < 0.5:    # zig-zag, barely up
            y = 0.25 + 0.15 * x + 0.15 * math.sin(i * 0.9) * rnd.random()
        elif q < 0.9:    # steady
            y = 0.2 + 0.4 * x + 0.04 * math.sin(i * 0.7)
        else:            # exponential
            y = 0.1 + 0.85 * (math.exp(3 * x) - 1) / (math.e ** 3 - 1) + 0.015 * math.sin(i)
        ys.append(clamp(y, 0.02, 0.98))
    return ys


SERIES = [chart_series(s["quality"], seed=i) for i, s in enumerate(STAGES)]


def tile_colors(q, idx, seed):
    rnd = random.Random(seed * 100 + idx)
    if q < 0.1:
        g = rnd.randint(55, 95)
        return (g, g, g), (g + 10, g + 10, g + 10)
    if q < 0.5:
        c = [(230, 80, 60), (80, 200, 120), (250, 220, 70), (120, 90, 220), (60, 160, 230)][rnd.randint(0, 4)]
        return c, tuple(int(v * 0.6) for v in c)
    if q < 0.9:
        return (50, 105 + idx * 6, 210), (30, 60, 140)
    # cohesive black/gold brand grid
    if idx % 2 == 0:
        return (30, 26, 20), (60, 48, 24)
    return GOLD, GOLD2


def draw_phone(si, t):
    """Draw stage `si` phone at local animation time t (seconds)."""
    st = STAGES[si]
    q = st["quality"]
    im = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # body
    d.rounded_rectangle([0, 0, PW - 1, PH - 1], 70, fill=(28, 28, 32))
    d.rounded_rectangle([14, 14, PW - 15, PH - 15], 58, fill=(12, 12, 14))
    d.rounded_rectangle([PW // 2 - 70, 30, PW // 2 + 70, 62], 16, fill=(0, 0, 0))
    x0, y0 = 40, 96
    # profile header
    av = 110
    ring = st["color"] if q > 0.5 else (90, 90, 90)
    d.ellipse([x0, y0, x0 + av, y0 + av], outline=ring, width=6)
    d.ellipse([x0 + 12, y0 + 12, x0 + av - 12, y0 + av - 12], fill=(40, 40, 46))
    ic = icon(st["kind"], av - 40)
    im.alpha_composite(ic, (x0 + 20, y0 + 20))
    # counters
    grow = ease_out((t - 0.6) / 3.6)
    if q < 0.1:   # stuck, even drops a bit
        f = st["followers"] * (1 + 0.1 * math.sin(t * 2.0) * grow)
    else:
        f = st["followers"] * grow
    lbl = font(F_MED, 22)
    for k, (val, name) in enumerate([(st["posts"], "публ."), (f, "подписч."),
                                     (12 + int(40 * q), "подписки")]):
        cx = x0 + av + 70 + k * 135
        num = fmt_num(val) if k == 1 else str(val)
        fn = font(F_BOLD, 34 if len(num) < 6 else 30)
        d.text((cx, y0 + 30), num, font=fn, fill=WHITE, anchor="mt")
        d.text((cx, y0 + 74), name, font=lbl, fill=(170, 170, 170), anchor="mt")
    d.text((x0, y0 + av + 22), st["name"].lower().replace(" ", "."), font=font(F_SEMI, 28), fill=WHITE)
    # grid of posts (they "appear" one by one)
    gy = y0 + av + 80
    cell = (PW - 2 * x0 - 2 * 8) // 3
    rnd = random.Random(si)
    for idx in range(9):
        r, c = divmod(idx, 3)
        px, py = x0 + c * (cell + 8), gy + r * (cell + 8)
        appear = (t - 0.3 - idx * 0.22) / 0.35
        if idx >= st["posts"] or appear <= 0:
            d.rectangle([px, py, px + cell, py + cell], outline=(40, 40, 44), width=2)
            continue
        a = ease(appear)
        c1, c2 = tile_colors(q, idx, si)
        tile = Image.new("RGBA", (cell, cell))
        td = ImageDraw.Draw(tile)
        for yy in range(cell):
            k = yy / cell
            td.line([(0, yy), (cell, yy)], fill=tuple(int(lerp(c1[j], c2[j], k)) for j in range(3)))
        if q < 0.1:      # blurry, tilted, half-empty shots
            td.line([(10, cell - 20), (cell - 10, 20)], fill=(120, 120, 120), width=3)
            tile = tile.filter(ImageFilter.GaussianBlur(4)).rotate(rnd.uniform(-8, 8), fillcolor=(20, 20, 20))
        elif q < 0.5:
            td.text((cell / 2, cell / 2), rnd.choice(["SALE!!!", "Акция", "???", "ХИТ"]),
                    font=font(F_BLACK, 30), fill=(255, 255, 255), anchor="mm")
        elif q < 0.9:
            td.rounded_rectangle([cell * .2, cell * .35, cell * .8, cell * .65], 10, outline=WHITE, width=4)
        else:
            if idx % 2 == 0:
                emblem(td, cell / 2, cell / 2, cell * 0.26, GOLD, width=6)
            else:
                td.text((cell / 2, cell / 2), ["+340%", "ROI", "x5", "TOP"][idx // 2 % 4],
                        font=font(F_BLACK, 40), fill=(20, 18, 14), anchor="mm")
        tile.putalpha(int(255 * a))
        im.alpha_composite(tile, (px, py + int(20 * (1 - a))))
    # reach chart
    cy0 = gy + 3 * (cell + 8) + 30
    ch = PH - 60 - cy0
    cw = PW - 2 * x0
    d.rounded_rectangle([x0, cy0, x0 + cw, cy0 + ch], 24, fill=(22, 22, 26))
    d.text((x0 + 24, cy0 + 18), "Охваты", font=font(F_SEMI, 24), fill=(180, 180, 180))
    ys = SERIES[si]
    prog = ease((t - 1.2) / 3.4)
    n = max(2, int(len(ys) * prog))
    pts = [(x0 + 24 + (cw - 48) * i / (len(ys) - 1),
            cy0 + ch - 20 - (ch - 70) * ys[i]) for i in range(n)]
    lc = st["color"] if q > 0.1 else (140, 140, 140)
    if q > 0.9:
        poly = pts + [(pts[-1][0], cy0 + ch - 20), (pts[0][0], cy0 + ch - 20)]
        fill_layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(fill_layer).polygon(poly, fill=GOLD + (60,))
        im.alpha_composite(fill_layer)
        d = ImageDraw.Draw(im)
    d.line(pts, fill=lc, width=6, joint="curve")
    ex, ey = pts[-1]
    d.ellipse([ex - 9, ey - 9, ex + 9, ey + 9], fill=lc)
    return im


# --------------------------------------------------------------------------
# World layout: 4 phones with labels above, side by side
# --------------------------------------------------------------------------
GAP = 50
LABEL_H = 230
WW = 4 * PW + 5 * GAP
WH = PH + LABEL_H + 60
PHONE_X = [GAP + i * (PW + GAP) for i in range(4)]
PHONE_Y = LABEL_H


def labels_layer():
    im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, st in enumerate(STAGES):
        cx = PHONE_X[i] + PW // 2
        ic = icon(st["kind"], 110)
        im.alpha_composite(ic, (cx - 55, 20))
        d.text((cx, 150), st["name"], font=font(F_BOLD, 64 if len(st["name"]) < 12 else 54), fill=WHITE, anchor="mt")
    return glow(im, 10, 0.6)


LABELS = labels_layer()


def world_frame(t):
    im = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    # golden halo behind the winning phone
    halo = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hx = PHONE_X[3] + PW // 2
    hd.ellipse([hx - PW * 0.75, PHONE_Y + 100, hx + PW * 0.75, PHONE_Y + PH - 100], fill=GOLD + (70,))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(120)))
    for i in range(4):
        ph = draw_phone(i, t)
        if i == 3:
            ph = glow(ph, 18, 0.7)
        im.alpha_composite(ph, (PHONE_X[i], PHONE_Y))
    im.alpha_composite(LABELS)
    return im


# --------------------------------------------------------------------------
# Headline & end card
# --------------------------------------------------------------------------

def headline():
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((80, 140), HEAD1, font=font(F_BLACK, 118), fill=GOLD)
    d.text((80, 262), HEAD2, font=font(F_BLACK, 118), fill=WHITE)
    return glow(im, 14, 0.8)


HEADLINE = headline()


def background():
    a = np.zeros((H, W, 3), np.float32)
    a[:] = BG
    yy, xx = np.mgrid[0:H, 0:W]
    v = np.exp(-(((xx - W / 2) / (W * 0.9)) ** 2 + ((yy - H * 0.55) / (H * 0.6)) ** 2))
    a += (v[..., None] * np.array([18, 16, 10])).astype(np.float32)
    return a.astype(np.uint8)


BGARR = background()


def end_bg(t):
    a = np.zeros((H, W, 3), np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    pulse = 1 + 0.08 * math.sin(t * 3)
    v = np.exp(-(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.42) / (H * 0.35)) ** 2))
    a += v[..., None] * np.array([60, 44, 8]) * pulse
    a += BG
    return np.clip(a, 0, 255).astype(np.uint8)


def end_card(t):
    """t = seconds since end card start."""
    frame = Image.fromarray(end_bg(t)).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = W // 2, 720
    # emblem: ring draws itself, then pops
    p = ease_out(t / 0.9)
    R = 150 * (0.85 + 0.15 * ease_out(t / 0.6))
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    if p < 1:
        rd.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + 360 * p, fill=GOLD, width=22)
    else:
        emblem(rd, cx, cy, R, GOLD, width=22)
    if p > 0.6:
        a = clamp((p - 0.6) / 0.4)
        inner = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        emblem(ImageDraw.Draw(inner), cx, cy, R, GOLD, width=22)
        inner.putalpha(Image.fromarray((np.array(inner)[..., 3] * a).astype(np.uint8)))
        ring.alpha_composite(inner)
    layer.alpha_composite(glow(ring, 26, 1.4))
    # brand name
    a = ease((t - 0.7) / 0.6)
    if a > 0:
        tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(tl).text((cx, 1000), BRAND, font=font(F_BOLD, 112), fill=GOLD, anchor="mm")
        tl = glow(tl, 12, 0.6)
        tl.putalpha(Image.fromarray((np.array(tl)[..., 3] * a).astype(np.uint8)))
        layer.alpha_composite(tl, (0, int(30 * (1 - a))))
    # typed subtitle with blinking caret
    typed = int(clamp((t - 1.3) / 1.3) * len(SUBTITLE))
    if t > 1.2:
        caret = "|" if int(t * 2.5) % 2 == 0 or typed < len(SUBTITLE) else " "
        d.text((cx, 1100), SUBTITLE[:typed] + caret, font=font(F_MED, 54), fill=WHITE, anchor="mm")
    # CTA button
    b = ease_out((t - 1.8) / 0.5)
    if b > 0:
        s = 0.8 + 0.2 * b + 0.03 * math.sin(max(0, t - 2.3) * 5)
        bw, bh = int(560 * s), int(128 * s)
        btn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(btn)
        bd.rounded_rectangle([cx - bw // 2, 1290 - bh // 2, cx + bw // 2, 1290 + bh // 2], bh // 4,
                             fill=GOLD + (int(255 * b),))
        bd.text((cx, 1290), CTA, font=font(F_BOLD, int(52 * s)), fill=(20, 16, 8, int(255 * b)), anchor="mm")
        layer.alpha_composite(glow(btn, 22, 0.9))
        d.text((cx, 1440), HANDLE, font=font(F_SEMI, 46), fill=(200, 200, 200, int(255 * b)), anchor="mm")
    frame.alpha_composite(layer)
    return np.array(frame.convert("RGB"))


# --------------------------------------------------------------------------
# Camera
# --------------------------------------------------------------------------

def camera(t):
    """Return (center_x, center_y, scale) of the world on screen."""
    wide_s = (W - 20) / WW
    wide = (WW / 2, WH / 2, wide_s)
    close_s = 1.02
    def at(i):
        return (PHONE_X[i] + PW / 2, WH / 2 + 30, close_s)
    if t < T_PAN0:
        # slow push-in on the wide shot
        k = t / T_PAN0
        return (wide[0], wide[1], wide_s * (1 + 0.04 * k))
    # zoom into stage 0 then glide to stage 3
    zk = ease((t - T_PAN0) / 0.8)
    start = (wide[0], wide[1], wide_s * 1.04)
    pk = ease((t - T_PAN0 - 0.5) / (T_PAN1 - T_PAN0 - 0.5))
    tx = lerp(at(0)[0], at(3)[0], pk)
    target = (tx, at(0)[1], close_s)
    cxw = lerp(start[0], target[0], zk)
    cyw = lerp(start[1], target[1], zk)
    s = lerp(start[2], target[2], zk)
    # small extra push on arrival
    s *= 1 + 0.06 * ease((t - T_PAN1) / 0.8)
    return cxw, cyw, s


def render_main(t):
    world = np.array(world_frame(t))
    cxw, cyw, s = camera(t)
    sy = H * 0.57 if t < T_PAN0 + 0.8 else lerp(H * 0.57, H * 0.52, ease((t - T_PAN0) / 0.8))
    if t >= T_PAN0 + 0.8:
        sy = H * 0.52
    M = np.float32([[s, 0, W / 2 - s * cxw], [0, s, sy - s * cyw]])
    rgb = world[..., :3].astype(np.float32)
    al = world[..., 3:].astype(np.float32) / 255
    pre = (rgb * al).astype(np.float32)
    warped = cv2.warpAffine(pre, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    walpha = cv2.warpAffine(al, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    out = BGARR.astype(np.float32) * (1 - walpha) + warped
    # headline, fades out as the camera moves in
    ha = 1 - ease((t - T_PAN0 - 0.3) / 0.7)
    hin = ease(t / 0.5)
    ha *= hin
    if ha > 0:
        hl = np.array(HEADLINE).astype(np.float32)
        a = hl[..., 3:] / 255 * ha
        oy = int(-20 * (1 - hin))
        y0 = 60 + oy
        region = out[y0:y0 + hl.shape[0]]
        out[y0:y0 + hl.shape[0]] = region * (1 - a) + hl[..., :3] * a
    # soft vignette top/bottom
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    out = sys.argv[1]
    music = sys.argv[2] if len(sys.argv) > 2 else None
    vid = out + ".video.mp4" if music else out
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", vid],
        stdin=subprocess.PIPE)
    for f in range(N):
        t = f / FPS
        if t < T_END:
            fr = render_main(t)
        elif t < T_END1:
            k = ease((t - T_END) / (T_END1 - T_END))
            fr = (render_main(t).astype(np.float32) * (1 - k)
                  + end_card(t - T_END).astype(np.float32) * k).astype(np.uint8)
        else:
            fr = end_card(t - T_END)
        enc.stdin.write(fr.tobytes())
        if f % 30 == 0:
            print(f"frame {f}/{N}", flush=True)
    enc.stdin.close()
    enc.wait()
    if music:
        # track 766: drop at 9.02 s -> start at 2.42 s so the drop hits the camera move (6.6 s)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", vid, "-ss", "2.42", "-i", music,
             "-filter_complex",
             "[1:a]volume='if(lt(t,6.55),3.5,1)':eval=frame,afade=t=out:st=13.8:d=1.2[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
             "-shortest", "-movflags", "+faststart", out], check=True)
        subprocess.run(["rm", "-f", vid])


if __name__ == "__main__":
    main()

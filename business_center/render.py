#!/usr/bin/env python3
"""Vertical promo reel (1080x1920, 22 s) for a business center, Kazakh / Russian text.

Offer: 50% discount, 4 000 ₸ per m².
Through-line: the "50%" stamp slams in on the music drop, shrinks into a
corner badge that rides along the tour, then flies into the final price card.

Usage: python3 render.py SRC_DIR MUSIC.mp3 OUT.mp4 [kz|ru] [MUSIC_OFFSET]
  MUSIC_OFFSET: second of the track that plays at 0:00 (drop should land at 0:04).
  SRC_DIR holds IMG_8713.MOV, IMG_8715..8719.MOV (phone clips from Drive).
"""
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
YEL = (255, 204, 0)
NAVY = (10, 22, 48)
WHITE = (255, 255, 255)
LANG = sys.argv[4] if len(sys.argv) > 4 else "kz"
MUSIC_OFFSET = float(sys.argv[5]) if len(sys.argv) > 5 else 12.0

TEXTS = {
    "kz": dict(title="БИЗНЕС-ОРТАЛЫҚ", rent="КЕҢСЕЛЕР ЖАЛҒА БЕРІЛЕДІ", disc="ЖЕҢІЛДІК",
               a1="КЕҢ", a2="ӘРІ ЖАРЫҚ", b1="КЕЗ КЕЛГЕН", b2="БИЗНЕСКЕ",
               m2="1 м² БАҒАСЫ", withdisc="50% ЖЕҢІЛДІКПЕН", hurry="АСЫҒЫҢЫЗ!"),
    "ru": dict(title="БИЗНЕС-ЦЕНТР", rent="ОФИСЫ В АРЕНДУ", disc="СКИДКА",
               a1="ПРОСТОРНО", a2="И СВЕТЛО", b1="ДЛЯ ЛЮБОГО", b2="БИЗНЕСА",
               m2="ЦЕНА ЗА 1 м²", withdisc="СО СКИДКОЙ 50%", hurry="УСПЕЙТЕ!"),
}
T = TEXTS[LANG]
DUR = 22.0

# file, source start, speed, out start, out end, transition INTO this shot
SHOTS = [
    dict(file="IMG_8713.MOV", ss=0.0, speed=1.25, t0=0.0, t1=4.0, tr=None),
    dict(file="IMG_8715.MOV", ss=0.0, speed=1.8, t0=4.0, t1=8.5, tr="flash"),
    dict(file="IMG_8716.MOV", ss=0.0, speed=1.1, t0=8.5, t1=11.0, tr="whip_left"),
    dict(file="IMG_8717.MOV", ss=0.0, speed=1.0, t0=11.0, t1=13.5, tr="zoom"),
    dict(file="IMG_8718.MOV", ss=0.0, speed=1.4, t0=13.5, t1=16.0, tr="whip_up"),
    dict(file="IMG_8719.MOV", ss=0.0, speed=0.75, t0=16.0, t1=22.0, tr="flash"),
]
# first cut 0->1 is also a whip up (handled by tr of shot 1 = flash + whip)


# ------------------------------------------------------------------ easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def out_cubic(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def in_cubic(t):
    t = clamp(t)
    return t ** 3


def out_back(t, s=1.4):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def prog(t, start, dur):
    return clamp((t - start) / dur)


# ------------------------------------------------------------------ sprites
def font(path, size):
    return ImageFont.truetype(path, size)


def text_sprite(text, size, fill=WHITE, path=BLACK, shadow=True, pad=30):
    f = font(path, size)
    l, t, r, b = f.getbbox(text)
    w, h = r - l + 2 * pad, b - t + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=fill)
    if shadow:
        a = np.array(im)[..., 3]
        sh = cv2.GaussianBlur(a, (0, 0), size * 0.06)
        sh = np.roll(np.roll(sh, int(size * 0.04), 0), int(size * 0.02), 1)
        out = np.zeros((h, w, 4), np.uint8)
        out[..., 3] = (sh * 0.75).astype(np.uint8)
        im = Image.alpha_composite(Image.fromarray(out), im)
    return np.array(im)


def plate_sprite(text, size, fg=WHITE, bg=NAVY, path=BLACK, padx=34, pady=20, alpha=235):
    f = font(path, size)
    l, t, r, b = f.getbbox(text)
    tw, th = r - l, b - t
    w, h = tw + 2 * padx, th + 2 * pady
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=min(18, h // 4), fill=bg + (alpha,))
    d.text((padx - l, pady - t), text, font=f, fill=fg)
    return np.array(im)


def badge_sprite(text="−50%", size=78):
    f = font(BLACK, size)
    l, t, r, b = f.getbbox(text)
    tw, th = r - l, b - t
    d_ = int(max(tw, th) * 1.45)
    im = Image.new("RGBA", (d_ + 20, d_ + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # starburst sticker
    cx = cy = (d_ + 20) / 2
    pts = []
    for i in range(32):
        ang = i / 32 * 2 * np.pi
        rr = d_ / 2 if i % 2 == 0 else d_ / 2 * 0.88
        pts.append((cx + rr * np.cos(ang), cy + rr * np.sin(ang)))
    d.polygon(pts, fill=YEL)
    d.text((cx - tw / 2 - l, cy - th / 2 - t), text, font=f, fill=NAVY)
    return np.array(im)


def letters(text, size, fill=WHITE):
    """Per-letter sprites with x-centre offsets relative to word centre."""
    f = font(BLACK, size)
    total = f.getlength(text)
    out = []
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        x0 = f.getlength(text[:i])
        cw = f.getlength(ch)
        spr = text_sprite(ch, size, fill)
        out.append((spr, x0 + cw / 2 - total / 2))
    return out


# ------------------------------------------------------------------ compose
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


def place(frame, spr, cx, cy, s=1.0, alpha=1.0, rot=0.0, mblur=0, crop_x=1.0):
    """Draw sprite centred at (cx, cy) with scale / rotation / horizontal
    motion blur / left-to-right reveal (crop_x in 0..1)."""
    if alpha <= 0.003 or s <= 0.01:
        return
    img = spr
    if crop_x < 1.0:
        img = img.copy()
        img[:, int(img.shape[1] * clamp(crop_x)):, 3] = 0
    if s != 1.0:
        img = cv2.resize(img, (max(1, int(img.shape[1] * s)), max(1, int(img.shape[0] * s))),
                         interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    if rot:
        h, w = img.shape[:2]
        d = int(np.hypot(w, h)) + 2
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0)
        M[0, 2] += (d - w) / 2
        M[1, 2] += (d - h) / 2
        img = cv2.warpAffine(img, M, (d, d), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if mblur >= 3:
        k = np.zeros((1, int(mblur)), np.float32)
        k[:] = 1.0 / int(mblur)
        img = cv2.filter2D(img, -1, k)
    h, w = img.shape[:2]
    over(frame, img, int(cx - w / 2), int(cy - h / 2), alpha)


def scrim(frame, y0, y1, strength=0.55):
    """Soft dark band behind text for legibility."""
    ys = np.arange(y0, y1)
    m = np.sin(np.linspace(0, np.pi, len(ys))) * strength
    sl = frame[y0:y1].astype(np.float32)
    frame[y0:y1] = (sl * (1 - m[:, None, None])).astype(np.uint8)


# ------------------------------------------------------------------ video in
def shot_frames(src_dir, s):
    n = int(round((s["t1"] - s["t0"]) * FPS))
    src_dur = (s["t1"] - s["t0"]) * s["speed"] + 0.3
    cmd = ["ffmpeg", "-v", "error", "-ss", str(s["ss"]), "-i", f"{src_dir}/{s['file']}",
           "-t", str(src_dur),
           "-vf", f"setpts=PTS/{s['speed']},fps={FPS},scale={W}:{H}:flags=lanczos,"
                  "eq=contrast=1.07:saturation=1.12:gamma=0.98",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    if len(fr) < n:   # pad with last frame
        fr = np.concatenate([fr, np.repeat(fr[-1:], n - len(fr), 0)])
    return fr[:n]


def push_in(img, p, z0=1.0, z1=1.07):
    z = z0 + (z1 - z0) * p
    if z <= 1.0:
        return img
    zw, zh = int(W / z), int(H / z)
    x0, y0 = (W - zw) // 2, (H - zh) // 2
    return cv2.resize(img[y0:y0 + zh, x0:x0 + zw], (W, H), interpolation=cv2.INTER_LINEAR)


def dir_blur(img, n, vertical=False):
    n = int(n)
    if n < 3:
        return img
    k = np.ones((n, 1) if vertical else (1, n), np.float32) / n
    return cv2.filter2D(img, -1, k)


def shake(img, amp, t):
    if amp < 0.5:
        return img
    dx = amp * np.sin(t * 91.0)
    dy = amp * np.cos(t * 77.0)
    M = np.float32([[1.03, 0, dx - W * 0.015], [0, 1.03, dy - H * 0.015]])
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def transition(img, t, cut, kind, incoming):
    """Apply the transition look to frames near `cut` (±0.17 s)."""
    d = t - cut
    win = 0.17
    if abs(d) > win:
        return img
    k = 1 - abs(d) / win            # 1 at the cut
    if kind == "whip_left":
        off = int((-1 if incoming else 1) * (1 - k) * 0 + (W * 0.35 * k) * (1 if incoming else -1))
        img = np.roll(img, off, 1)
        img = dir_blur(img, 120 * k)
    elif kind == "whip_up":
        off = int(H * 0.3 * k) * (1 if incoming else -1)
        img = np.roll(img, off, 0)
        img = dir_blur(img, 140 * k, vertical=True)
    elif kind == "zoom":
        z = 1 + 0.25 * k
        img = push_in(img, 1.0, 1.0, z)
        acc = img.astype(np.float32)
        for i in range(1, 4):
            acc += push_in(img, 1.0, 1.0, 1 + 0.03 * i * k)
        img = (acc / 4).astype(np.uint8)
    elif kind == "flash":
        if incoming:
            f = clamp(1 - d / 0.2) * 0.85
            img = (img * (1 - f) + 255 * f).astype(np.uint8)
        else:
            img = dir_blur(img, 100 * k, vertical=True)
            img = np.roll(img, int(-H * 0.25 * k), 0)
    return img


# ------------------------------------------------------------------ graphics
class Gfx:
    def __init__(self):
        self.bc = letters(T["title"], 96)
        self.rent = plate_sprite(T["rent"], 62, NAVY, YEL)
        self.fifty = text_sprite("50%", 360, YEL)
        self.disc = plate_sprite(T["disc"], 96, WHITE, NAVY)
        self.badge = badge_sprite()
        self.ken = text_sprite(T["a1"], 170 if len(T["a1"]) <= 5 else 130)
        self.zharyk = text_sprite(T["a2"], 120)
        self.kez = plate_sprite(T["b1"], 84, WHITE, NAVY)
        self.biz = plate_sprite(T["b2"], 112, NAVY, YEL)
        self.m2 = plate_sprite(T["m2"], 80, WHITE, NAVY)
        self.m2_big = text_sprite("1 м²", 120)
        self.price = {}
        self.tenge = text_sprite("₸", 200, YEL)
        self.withdisc = plate_sprite(T["withdisc"], 64, NAVY, YEL)
        self.hurry = text_sprite(T["hurry"], 120, WHITE)
        # grain tiles
        rng = np.random.default_rng(7)
        self.grain = [rng.normal(0, 6, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        self.vign = (1 - 0.22 * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None].astype(np.float32)

    def price_sprite(self, value):
        key = f"{value:,}".replace(",", " ")
        if key not in self.price:
            self.price[key] = text_sprite(key, 250, YEL)
        return self.price[key]

    # badge position as the through-line
    BADGE_HOME = (W - 200, 360)

    def draw(self, img, t):
        # ---------- S1 0–4: БИЗНЕС-ОРТАЛЫҚ letters drop + rent plate wipe
        if t < 4.15:
            out = in_cubic(prog(t, 3.7, 0.3))
            scrim(img, 300, 820, 0.35 * (1 - out))
            for i, (spr, dx) in enumerate(self.bc):
                p = prog(t, 0.25 + i * 0.05, 0.45)
                if p <= 0:
                    continue
                y = 470 - 140 * (1 - out_back(p, 2.0)) - out * 500
                place(img, spr, W / 2 + dx, y, alpha=clamp(p * 3) * (1 - out))
            p = prog(t, 1.3, 0.5)
            if p > 0:
                place(img, self.rent, W / 2, 610 - out * 500, crop_x=out_cubic(p),
                      alpha=1 - out)

        # ---------- S2 4–8.5: 50% slam on the drop, ЖЕҢІЛДІК, then -> badge
        if 4.0 <= t < 8.5:
            scrim(img, 560, 1260, 0.45 * (1 - prog(t, 7.9, 0.4)))
            p = prog(t, 4.0, 0.35)
            fly = out_cubic(prog(t, 7.9, 0.6))
            s = (2.4 - 1.4 * out_back(p, 1.6)) * (1 - fly) + 0.32 * fly
            bx, by = self.BADGE_HOME
            cx = W / 2 * (1 - fly) + bx * fly
            cy = 820 * (1 - fly) + by * fly
            if fly < 0.85:
                place(img, self.fifty, cx, cy, s=s, alpha=clamp(p * 4) * (1 - prog(fly, 0.6, 0.25)),
                      rot=-6 * fly)
            if fly > 0.6:
                place(img, self.badge, cx, cy, s=0.55 + 0.45 * out_back(prog(fly, 0.6, 0.4)),
                      rot=8, alpha=clamp((fly - 0.6) * 4))
            q = prog(t, 4.35, 0.4)
            if q > 0:
                place(img, self.disc, W / 2, 1100 + 60 * (1 - out_cubic(q)) + 300 * in_cubic(fly),
                      alpha=clamp(q * 2) * (1 - fly))
        # badge rides along S3–S5
        if 8.5 <= t < 16.0:
            wob = 3 * np.sin(t * 2 * np.pi * 1.0)     # gentle on-beat wobble
            pulse = 1 + 0.06 * max(0, np.cos((t - 8.5) * 2 * np.pi * 2)) ** 8
            if t < 15.6:
                place(img, self.badge, *self.BADGE_HOME, s=pulse, rot=8 + wob)

        # ---------- S3 8.5–11: КЕҢ / ӘРІ ЖАРЫҚ
        if 8.5 <= t < 11.2:
            out = in_cubic(prog(t, 10.75, 0.25))
            scrim(img, 1080, 1500, 0.4)
            p1 = prog(t, 8.65, 0.45)
            p2 = prog(t, 8.95, 0.45)
            place(img, self.ken, W / 2 - 500 * (1 - out_cubic(p1)) - out * 900, 1200,
                  alpha=clamp(p1 * 3), mblur=60 * (1 - p1) if p1 < 1 else 0)
            place(img, self.zharyk, W / 2 + 500 * (1 - out_cubic(p2)) - out * 900, 1360,
                  alpha=clamp(p2 * 3), mblur=60 * (1 - p2) if p2 < 1 else 0)

        # ---------- S4 11–13.5: КЕЗ КЕЛГЕН / БИЗНЕСКЕ
        if 11.0 <= t < 13.5:
            out = in_cubic(prog(t, 13.25, 0.25))
            p1 = prog(t, 11.15, 0.4)
            p2 = prog(t, 11.4, 0.45)
            place(img, self.kez, W / 2, 1230 - out * 80, crop_x=out_cubic(p1), alpha=1 - out)
            if p2 > 0:
                place(img, self.biz, W / 2, 1350 - out * 80, s=0.6 + 0.4 * out_back(p2, 2.2),
                      alpha=clamp(p2 * 3) * (1 - out))

        # ---------- S5 13.5–16: 1 м² БАҒАСЫ ... (tension before price)
        if 13.5 <= t < 16.0:
            p = prog(t, 13.7, 0.45)
            out = in_cubic(prog(t, 15.75, 0.25))
            scrim(img, 700, 1150, 0.4)
            place(img, self.m2, W / 2, 920 - 60 * (1 - out_cubic(p)) - 200 * out,
                  alpha=clamp(p * 3) * (1 - out))
            # three dots ticking on the beat -> suspense
            for i in range(3):
                q = prog(t, 14.5 + i * 0.5, 0.15)
                if q > 0:
                    r = int(14 * out_back(q, 2.5))
                    cv2.circle(img, (int(W / 2 - 60 + 60 * i), 1060), max(r, 1), YEL, -1,
                               lineType=cv2.LINE_AA)

        # ---------- S6 16–22: price card
        if t >= 16.0:
            card_in = out_cubic(prog(t, 16.0, 0.4))
            scrim(img, 560, 1500, 0.62 * card_in)
            place(img, self.m2_big, W / 2, 770 + 40 * (1 - card_in), alpha=card_in)
            cnt = out_cubic(prog(t, 16.1, 0.9))
            val = int(round(4000 * cnt / 50.0) * 50)
            ps = self.price_sprite(val)
            settle = out_back(prog(t, 16.95, 0.3), 2.5) if t >= 16.95 else 0
            s = 1.0 + 0.08 * (1 - settle) if t >= 16.95 else 0.92 + 0.08 * cnt
            pw = ps.shape[1] * s
            tw = self.tenge.shape[1]
            gap = -20
            total = pw + gap + tw
            place(img, ps, W / 2 - total / 2 + pw / 2, 960, s=s, alpha=card_in)
            place(img, self.tenge, W / 2 + total / 2 - tw / 2, 975, alpha=prog(t, 16.95, 0.15))
            # the badge flies in from its corner and lands on the price
            fp = out_cubic(prog(t, 15.6, 0.7))
            bx0, by0 = self.BADGE_HOME
            bx1, by1 = W / 2, 470
            bx = bx0 + (bx1 - bx0) * fp
            by = by0 + (by1 - by0) * fp - 120 * np.sin(np.pi * fp)
            place(img, self.badge, bx, by, s=1.0 + 0.35 * fp, rot=8 - 20 * fp)
            q = prog(t, 17.3, 0.45)
            place(img, self.withdisc, W / 2, 1160, crop_x=out_cubic(q), alpha=1.0 if q > 0 else 0)
            # АСЫҒЫҢЫЗ! pulses on the beat
            h = prog(t, 18.5, 0.35)
            if h > 0:
                beat = max(0, np.cos((t - 18.5) * 2 * np.pi * 2)) ** 10
                place(img, self.hurry, W / 2, 1360, s=(0.7 + 0.3 * out_back(h, 2.2)) * (1 + 0.05 * beat),
                      alpha=clamp(h * 3))
        elif 15.6 <= t < 16.0:
            fp = out_cubic(prog(t, 15.6, 0.7))
            bx0, by0 = self.BADGE_HOME
            bx1, by1 = W / 2, 470
            bx = bx0 + (bx1 - bx0) * fp
            by = by0 + (by1 - by0) * fp - 120 * np.sin(np.pi * fp)
            place(img, self.badge, bx, by, s=1.0 + 0.35 * fp, rot=8 - 20 * fp)
        return img

    def finish(self, img, i, t):
        g = cv2.resize(self.grain[i % len(self.grain)], (W, H), interpolation=cv2.INTER_NEAREST)
        out = img.astype(np.float32) * self.vign + g[..., None]
        # fade out last 0.4 s, fade in first 0.25 s
        f = min(clamp(t / 0.25), clamp((DUR - t) / 0.4))
        return np.clip(out * f, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ main
def main():
    src_dir, music, out = sys.argv[1], sys.argv[2], sys.argv[3]
    silent = out.replace(".mp4", "_video.mp4")
    gfx = Gfx()
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", silent],
        stdin=subprocess.PIPE)
    fi = 0
    for si, s in enumerate(SHOTS):
        frs = shot_frames(src_dir, s)
        n = len(frs)
        nxt = SHOTS[si + 1] if si + 1 < len(SHOTS) else None
        for k in range(n):
            t = fi / FPS
            img = push_in(frs[k], k / max(n - 1, 1))
            if s["tr"]:
                img = transition(img, t, s["t0"], s["tr"], incoming=True)
            if nxt and nxt["tr"]:
                img = transition(img, t, nxt["t0"], nxt["tr"], incoming=False)
            # impact shake on the two big hits
            for hit in (4.0, 16.95):
                if hit <= t < hit + 0.35:
                    img = shake(img, 14 * (1 - (t - hit) / 0.35), t)
            img = gfx.draw(np.array(img), t)
            img = gfx.finish(img, fi, t)
            enc.stdin.write(img.tobytes())
            fi += 1
        print(f"{s['file']}: {n} frames", flush=True)
    enc.stdin.close()
    enc.wait()

    sfx = out.replace(".mp4", "_sfx.wav")
    make_sfx(sfx)
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", silent,
        "-ss", str(MUSIC_OFFSET), "-t", str(DUR), "-i", music, "-i", sfx,
        "-filter_complex",
        f"[1:a]volume=0.8,afade=t=in:d=0.3,afade=t=out:st={DUR - 1.6}:d=1.6[m];"
        "[2:a]volume=0.9[s];[m][s]amix=inputs=2:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-ar", "48000", "-shortest", "-movflags", "+faststart", out], check=True)
    print(f"{fi / FPS:.2f}s -> {out}")


# ------------------------------------------------------------------ sfx
SR = 48000


def make_sfx(path):
    rng = np.random.default_rng(3)
    a = np.zeros(int(DUR * SR), np.float32)

    def add(sig, t):
        i = int(t * SR)
        j = min(len(a), i + len(sig))
        a[i:j] += sig[:j - i]

    def whoosh(d=0.35, peak=0.6):
        n = int(d * SR)
        x = rng.normal(0, 1, n).astype(np.float32)
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        # sweep: crude band-pass by mixing differently smoothed noise
        lo = np.convolve(x, np.ones(60) / 60, "same")
        hi = x - np.convolve(x, np.ones(6) / 6, "same")
        mix = np.linspace(0, 1, n)
        return ((lo * 3 * (1 - mix) + hi * 0.5 * mix) * env * peak).astype(np.float32)

    def impact(peak=1.0):
        n = int(0.7 * SR)
        tt = np.arange(n) / SR
        f = 55 + 90 * np.exp(-tt * 18)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 6)
        click = rng.normal(0, 1, n) * np.exp(-tt * 60) * 0.5
        return ((body + click) * peak).astype(np.float32)

    def tick(peak=0.25, f=2400):
        n = int(0.05 * SR)
        tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 120) * peak).astype(np.float32)

    for t in (3.83, 8.33, 10.83, 13.33, 15.83):
        add(whoosh(), t)
    add(impact(1.0), 4.0)
    add(impact(0.9), 16.95)
    for i in range(len(T["title"].replace(" ", ""))):   # title letters
        add(tick(0.12, 1800 + 60 * i), 0.4 + i * 0.05)
    for i in range(3):                     # suspense dots
        add(tick(0.3, 1500), 14.5 + i * 0.5)
    for i in range(18):                    # price counter
        add(tick(0.15, 2000 + 40 * i), 16.1 + i * 0.05)
    add(whoosh(0.5, 0.5), 15.6)            # badge flight
    pcm = (np.clip(a, -1, 1) * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    main()

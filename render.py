#!/usr/bin/env python3
"""Vertical promo reel for INTERIOR DOORS (ул. Жансугурова, 85/1).

Drone clips are decoded with ffmpeg, street names are "painted" on the road
with a locally tracked homography (OpenCV LK optical flow + RANSAC), the house
number floats over the building and scales with the camera, a fixed headline
sits on top and an address / Instagram card closes the video.

Usage: python3 render.py SRC_DIR OUT.mp4
"""
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920          # output size
TW, TH = 540, 960          # tracking size (coords in SHOTS are in this space)
FPS = 30
SRC_FPS = 60000 / 1001
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"

STREET = "ЖАНСУГУРОВА"
NUMBER = "85/1"
SCHOOL = "ШКОЛА"
RAIL = "Ж/Д ВОКЗАЛ"
ADDRESS = "ул. Жансугурова, 85/1"
INSTAGRAM = "@interiordoors.sklad"
HEAD = [
    ("INTERIOR DOORS", "yellow", 128),
    ("СКЛАД |МЕЖКОМНАТНЫХ| ДВЕРЕЙ", "white", 64),
    ("ГДЕ МЫ НАХОДИМСЯ?", "white", 70),
]

YELLOW = (255, 221, 0)
BLUE = (24, 134, 255)

# file, start(s), duration of source used(s), speed, overlays
SHOTS = [
    # rails near the railway station + school (Илияс Жансугуров school)
    dict(file="DJI_0633.MP4", start=0.5, src_dur=5.4, speed=1.5, overlays=[
        dict(kind="ground", text=RAIL,
             quad=[(17, 700), (53, 420), (87, 420), (73, 700)], t_in=0.1),
        dict(kind="pin", text=SCHOOL, pt=(420, 345), size=80, t_in=0.5),
    ]),
    dict(file="DJI_0634.MP4", start=16.0, src_dur=7.0, speed=1.4, overlays=[
        dict(kind="ground", text=STREET,
             quad=[(262, 640), (395, 432), (420, 447), (300, 663)], t_in=0.2),
        dict(kind="pin", text=NUMBER, pt=(185, 425), size=120, t_in=0.6),
    ]),
    dict(file="DJI_0631.MP4", start=0.0, src_dur=4.2, speed=1.0, overlays=[
        dict(kind="ground", text=STREET,
             quad=[(40, 800), (330, 838), (322, 910), (32, 878)], t_in=0.1),
        dict(kind="pin", text=NUMBER, pt=(255, 335), size=150, t_in=0.3),
    ]),
    dict(file="DJI_0635.MP4", start=0.0, src_dur=2.6, speed=1.0, overlays=[
        dict(kind="pin", text=NUMBER, pt=(280, 340), size=170, t_in=0.15),
    ]),
    # quick cut of door clips (free Mixkit stock, horizontal -> vertical crop)
    # cx = horizontal centre of the 9:16 crop as a fraction of source width
    dict(stock=[
        dict(file="doors/16293.mp4", start=0.0, dur=1.4, cx=0.74),
        dict(file="doors/21812.mp4", start=10.0, dur=1.3, cx=0.72),
        dict(file="doors/34613.mp4", start=0.5, dur=1.4, cx=0.50),
        dict(file="doors/35896.mp4", start=17.5, dur=1.3, cx=0.75),
        dict(file="doors/12118.mp4", start=16.5, dur=1.5, cx=0.78),
    ]),
    dict(file="DJI_0632.MP4", start=0.0, src_dur=4.2, speed=1.0, card_at=0.6, overlays=[
        dict(kind="pin", text=NUMBER, pt=(285, 400), size=130, t_in=0.1),
    ]),
]


# ---------------------------------------------------------------- text art
def font(path, size):
    return ImageFont.truetype(path, size)


def text_sprite(text, size, fill, glow, squeeze=0.78, stroke=0, stroke_fill=None, pad=40):
    """RGBA image of condensed bold text with a soft glow."""
    f = font(FONT, size)
    l, t, r, b = f.getbbox(text, stroke_width=stroke)
    w, h = r - l + 2 * pad, b - t + 2 * pad
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.text((pad - l, pad - t), text, font=f, fill=fill,
           stroke_width=stroke, stroke_fill=stroke_fill)
    a = base.split()[3]
    glow_l = Image.new("RGBA", (w, h), glow + (0,))
    glow_l.putalpha(a.filter(ImageFilter.GaussianBlur(size * 0.07)).point(lambda v: min(255, int(v * 0.9))))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow.putalpha(a.filter(ImageFilter.GaussianBlur(size * 0.05)).point(lambda v: int(v * 0.55)))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.alpha_composite(shadow, (int(size * 0.03), int(size * 0.05)))
    out.alpha_composite(glow_l)
    out.alpha_composite(base)
    out = out.resize((int(w * squeeze), h), Image.LANCZOS)
    return np.array(out), pad


def headline():
    img = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
    y = 90
    for line, color, size in HEAD:
        f = font(FONT, size)
        parts = line.split("|")
        # measure
        widths = [f.getlength(p) for p in parts]
        total = sum(widths)
        layer = Image.new("RGBA", (int(total) + 40, size + 40), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        x = 20
        for i, p in enumerate(parts):
            c = YELLOW if (color == "yellow" or i % 2 == 1) else (255, 255, 255)
            d.text((x, 10), p, font=f, fill=c, stroke_width=max(2, size // 22), stroke_fill=(0, 0, 0))
            x += widths[i]
        squeeze = 0.82
        layer = layer.resize((int(layer.width * squeeze), layer.height), Image.LANCZOS)
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        sh.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.7)))
        lx = (W - layer.width) // 2
        img.alpha_composite(sh, (lx + 3, y + 5))
        img.alpha_composite(layer, (lx, y))
        y += int(size * 1.08)
    return np.array(img)


def end_card():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # bottom gradient for legibility
    grad = np.zeros((H, W, 4), np.uint8)
    ys = np.arange(H)
    alpha = np.clip((ys - H * 0.50) / (H * 0.35), 0, 1) * 200
    grad[..., 3] = alpha[:, None].astype(np.uint8)
    img = Image.fromarray(grad)
    d = ImageDraw.Draw(img)
    # pin icon + address
    f1 = font(FONT, 78)
    f2 = font(FONT_B, 60)
    y0 = 1420
    addr_w = f1.getlength(ADDRESS)
    x0 = (W - addr_w - 70) // 2
    # map pin
    cx, cy = x0 + 25, y0 + 38
    d.ellipse((cx - 25, cy - 35, cx + 25, cy + 15), fill=YELLOW)
    d.polygon([(cx - 21, cy - 2), (cx + 21, cy - 2), (cx, cy + 40)], fill=YELLOW)
    d.ellipse((cx - 10, cy - 20, cx + 10, cy), fill=(30, 30, 30))
    d.text((x0 + 70, y0), ADDRESS, font=f1, fill=(255, 255, 255),
           stroke_width=3, stroke_fill=(0, 0, 0))
    # instagram glyph + handle
    y1 = y0 + 130
    ig_w = f2.getlength(INSTAGRAM)
    x1 = (W - ig_w - 80) // 2
    s = 56
    d.rounded_rectangle((x1, y1 + 6, x1 + s, y1 + 6 + s), radius=16, outline=(255, 255, 255), width=6)
    d.ellipse((x1 + 14, y1 + 20, x1 + s - 14, y1 + s - 8), outline=(255, 255, 255), width=6)
    d.ellipse((x1 + s - 17, y1 + 13, x1 + s - 9, y1 + 21), fill=(255, 255, 255))
    d.text((x1 + 80, y1), INSTAGRAM, font=f2, fill=(255, 255, 255),
           stroke_width=2, stroke_fill=(0, 0, 0))
    return np.array(img)


# ---------------------------------------------------------------- compositing
def over(frame, rgba, x=0, y=0, alpha=1.0):
    h, w = rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    dst = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (src[..., :3] * a + dst * (1 - a)).astype(np.uint8)


def warp_over(frame, rgba, M, alpha=1.0):
    warped = cv2.warpPerspective(rgba, M, (W, H), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    a = warped[..., 3:4].astype(np.float32) / 255.0 * alpha
    m = a[..., 0] > 0
    if not m.any():
        return
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    aa = a[y0:y1, x0:x1]
    frame[y0:y1, x0:x1] = (warped[y0:y1, x0:x1, :3] * aa +
                           frame[y0:y1, x0:x1] * (1 - aa)).astype(np.uint8)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


# ---------------------------------------------------------------- tracking
class Tracker:
    """Keeps a homography from shot frame 0 to the current frame, estimated
    from features near the tracked region only (local planar tracking)."""

    def __init__(self, region_pts):
        self.H = np.eye(3)
        self.region = np.float32(region_pts)

    def roi_mask(self, shape):
        pts = cv2.perspectiveTransform(self.region.reshape(-1, 1, 2), self.H).reshape(-1, 2)
        c = pts.mean(0)
        r = max(np.linalg.norm(pts - c, axis=1).max() * 1.6, 70)
        m = np.zeros(shape, np.uint8)
        cv2.circle(m, (int(c[0]), int(c[1])), int(r), 255, -1)
        return m

    def step(self, g0, g1, Hglobal):
        mask = self.roi_mask(g0.shape)
        p0 = cv2.goodFeaturesToTrack(g0, 400, 0.01, 6, mask=mask)
        Hs = None
        if p0 is not None and len(p0) >= 12:
            p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None, winSize=(25, 25), maxLevel=4)
            ok = st.ravel() == 1
            if ok.sum() >= 12:
                Hs, inl = cv2.findHomography(p0[ok], p1[ok], cv2.RANSAC, 2.5)
                if Hs is not None and inl.sum() < 10:
                    Hs = None
        if Hs is None:
            Hs = Hglobal
        self.H = Hs @ self.H


def global_h(g0, g1):
    p0 = cv2.goodFeaturesToTrack(g0, 800, 0.01, 8)
    p1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p0, None, winSize=(25, 25), maxLevel=4)
    ok = st.ravel() == 1
    Hs, _ = cv2.findHomography(p0[ok], p1[ok], cv2.RANSAC, 3.0)
    return Hs if Hs is not None else np.eye(3)


# ---------------------------------------------------------------- shots
def frames(path, start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-t", str(dur),
           "-vf", f"scale={W}:{H}:flags=bicubic", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    p.wait()


def ig_tag():
    f = font(FONT_B, 50)
    w = int(f.getlength(INSTAGRAM)) + 110
    img = Image.new("RGBA", (w, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, 89), radius=45, fill=(0, 0, 0, 150))
    x1, y1, sz = 26, 20, 48
    d.rounded_rectangle((x1, y1, x1 + sz, y1 + sz), radius=14, outline=(255, 255, 255), width=5)
    d.ellipse((x1 + 12, y1 + 12, x1 + sz - 12, y1 + sz - 12), outline=(255, 255, 255), width=5)
    d.ellipse((x1 + sz - 14, y1 + 6, x1 + sz - 7, y1 + 13), fill=(255, 255, 255))
    d.text((x1 + sz + 18, 14), INSTAGRAM, font=f, fill=(255, 255, 255))
    return np.array(img)


def stock_frames(path, start, dur, cx):
    """Decode a horizontal clip, crop a 9:16 window at cx, resample to FPS."""
    w, h = map(int, subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(","))
    cw = int(h * 9 / 16) // 2 * 2
    x = int(min(max(cx * w - cw / 2, 0), w - cw))
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-t", str(dur),
           "-vf", f"fps={FPS},crop={cw}:{h}:{x}:0,scale={W}:{H}:flags=lanczos",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy()
    p.wait()


def render_stock(shot, src_dir, sink, head, tag):
    total = 0
    for clip in shot["stock"]:
        fr = list(stock_frames(f"{src_dir}/{clip['file']}", clip["start"], clip["dur"], clip["cx"]))
        n = len(fr)
        for i, img in enumerate(fr):
            # slow push-in
            z = 1.0 + 0.08 * i / max(n - 1, 1)
            zw, zh = int(W / z), int(H / z)
            x0, y0 = (W - zw) // 2, (H - zh) // 2
            img = cv2.resize(img[y0:y0 + zh, x0:x0 + zw], (W, H), interpolation=cv2.INTER_LINEAR)
            # short white flash on each cut
            if i < 3:
                k = (3 - i) / 3 * 0.6
                img = (img * (1 - k) + 255 * k).astype(np.uint8)
            over(img, head, 0, 0)
            over(img, tag, (W - tag.shape[1]) // 2, H - 260)
            sink.write(img.tobytes())
            total += 1
    return total


def render_shot(shot, src_dir, sink, head, card):
    out_n = int(round(shot["src_dur"] / shot["speed"] * FPS))
    want = [int(round(i * shot["speed"] * SRC_FPS / FPS)) for i in range(out_n)]
    want_set = {}
    for i, k in enumerate(want):
        want_set.setdefault(k, []).append(i)

    sprites = []
    trackers = []
    S = W / TW
    for ov in shot["overlays"]:
        if ov["kind"] == "ground":
            spr, pad = text_sprite(ov["text"], 220, (255, 255, 255), (255, 255, 255), squeeze=0.80)
            h, w = spr.shape[:2]
            px, py = pad * 0.80, pad
            src = np.float32([[px, py], [w - px, py], [w - px, h - py], [px, h - py]])
            dst = np.float32(ov["quad"]) * S
            # text rect -> quad in frame-0 output space
            base = cv2.getPerspectiveTransform(src, dst)
            sprites.append((spr, base))
            trackers.append(Tracker(ov["quad"]))
        else:
            spr, pad = text_sprite(ov["text"], ov["size"] * 2, BLUE, (90, 170, 255),
                                   squeeze=0.85, stroke=6, stroke_fill=(255, 255, 255))
            sprites.append((spr, None))
            x, y = ov["pt"]
            trackers.append(Tracker([(x - 30, y - 30), (x + 30, y - 30), (x + 30, y + 30), (x - 30, y + 30)]))

    prev_g = None
    out_i = 0
    for k, fr in enumerate(frames(f"{src_dir}/{shot['file']}", shot["start"], shot["src_dur"] + 0.2)):
        if out_i >= out_n:
            break
        g = cv2.cvtColor(cv2.resize(fr, (TW, TH), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
        if prev_g is not None:
            Hg = global_h(prev_g, g)
            for tr in trackers:
                tr.step(prev_g, g, Hg)
        prev_g = g
        if k not in want_set:
            continue
        for oi in want_set[k]:
            t = oi / FPS
            img = fr.copy()
            for ov, (spr, base), tr in zip(shot["overlays"], sprites, trackers):
                a = ease((t - ov["t_in"]) / 0.35)
                if a <= 0:
                    continue
                Hc = np.diag([S, S, 1]) @ tr.H @ np.diag([1 / S, 1 / S, 1])
                if ov["kind"] == "ground":
                    warp_over(img, spr, Hc @ base, a)
                else:
                    x, y = ov["pt"]
                    p = np.float32([[[x, y]], [[x + 10, y]]])
                    q = cv2.perspectiveTransform(p, tr.H)[:, 0]
                    scale = np.linalg.norm(q[1] - q[0]) / 10.0
                    pop = 0.6 + 0.4 * ease((t - ov["t_in"]) / 0.3)
                    sc = min(max(scale, 0.75) * pop, 3.0) * 0.5   # sprite drawn at 2x
                    h, w = spr.shape[:2]
                    sw, sh = max(1, int(w * sc)), max(1, int(h * sc))
                    small = cv2.resize(spr, (sw, sh), interpolation=cv2.INTER_AREA)
                    cx, cy = q[0] * S
                    over(img, small, int(cx - sw / 2), int(cy - sh * 0.85), a)
            over(img, head, 0, 0)
            if card is not None and shot.get("card_at") is not None:
                ca = ease((t - shot["card_at"]) / 0.4)
                if ca > 0:
                    over(img, card, 0, int((1 - ca) * 80), ca)
            sink.write(img.tobytes())
            out_i += 1
    return out_i


def main():
    src_dir, out = sys.argv[1], sys.argv[2]
    head = headline()
    card = end_card()
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-vf", "eq=contrast=1.06:saturation=1.18:gamma=0.97,unsharp=5:5:0.4",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    total = 0
    tag = ig_tag()
    for s in SHOTS:
        if "stock" in s:
            n = render_stock(s, src_dir, enc.stdin, head, tag)
            print(f"stock: {n} frames", flush=True)
            total += n
            continue
        n = render_shot(s, src_dir, enc.stdin, head, card if s.get("card_at") else None)
        print(f"{s['file']} @{s['start']}: {n} frames", flush=True)
        total += n
    enc.stdin.close()
    enc.wait()
    print(f"total {total / FPS:.1f}s -> {out}")


if __name__ == "__main__":
    main()

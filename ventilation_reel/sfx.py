#!/usr/bin/env python3
"""Synthesised sound effects (whoosh, pop, impact, click, riser).

Generated from noise and sine waves, so they carry no third-party licence.
Usage: python3 sfx.py OUT_DIR
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def save(path, x):
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.89, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def bandpass_sweep(n, f0, f1, q=2.5):
    """White noise through a state-variable band-pass whose centre sweeps f0->f1."""
    x = rng.standard_normal(n)
    fc = np.geomspace(f0, f1, n)
    low = band = 0.0
    out = np.empty(n)
    damp = 1.0 / q
    for i in range(n):
        f = 2 * np.sin(np.pi * fc[i] / SR)
        high = x[i] - low - damp * band
        band += f * high
        low += f * band
        out[i] = band
    return out


def whoosh(dur=0.42, f0=300, f1=4200):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    env = np.sin(np.pi * t ** 0.7) ** 2
    up = bandpass_sweep(n, f0, f1)
    return up * env


def riser(dur=1.1):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    env = t ** 2.2 * (1 - np.clip((t - 0.96) / 0.04, 0, 1))
    return bandpass_sweep(n, 200, 6000, q=4) * env


def pop(dur=0.09):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 500 + 900 * (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t * 55) * (1 - np.exp(-t * 2500))
    return np.sin(ph) * env


def click(dur=0.05):
    n = int(SR * dur)
    t = np.arange(n) / SR
    tick = rng.standard_normal(n) * np.exp(-t * 900)
    tone = np.sin(2 * np.pi * 2600 * t) * np.exp(-t * 180) * 0.6
    return tick * 0.5 + tone


def impact(dur=1.2):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 38 + 90 * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    boom = np.sin(ph) * np.exp(-t * 3.2)
    noise = rng.standard_normal(n)
    k = 30
    noise = np.convolve(noise, np.ones(k) / k, "same") * np.exp(-t * 14) * 2.5
    crack = rng.standard_normal(n) * np.exp(-t * 60) * 0.35
    return boom + noise + crack


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    save(out / "whoosh.wav", whoosh())
    save(out / "whoosh_short.wav", whoosh(0.26, 600, 5000))
    save(out / "riser.wav", riser())
    save(out / "pop.wav", pop())
    save(out / "click.wav", click())
    save(out / "impact.wav", impact())
    print("sfx ->", out)


if __name__ == "__main__":
    main()

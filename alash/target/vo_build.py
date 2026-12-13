#!/usr/bin/env python3
"""Add a voice-over to the rendered Alash ads.

Each line is synthesised with Piper (local TTS), trimmed, sped up only as much as
needed to fit its scene window, placed on a timeline, and mixed over the ad's
own soundtrack with side-chain ducking (music/SFX dip under the voice).

Usage: python3 vo_build.py VARIANT IN.mp4 OUT.mp4 VOICES_DIR WORK_DIR
VARIANT: ru | hook | kz | stories
"""
import json
import os
import subprocess
import sys

VARIANT, SRC, OUT, VOICES, WORK = sys.argv[1:6]
os.makedirs(WORK, exist_ok=True)

RU_TAIL = [
    (5.15, 7.30, "Проблема не в рекламе. А в настройке."),
    (7.55, 11.05, "Ала́ш Ма́ркетинг. Та́ргет, конте́нт и анали́тика, которые приво́дят зая́вки."),
    (11.40, 13.75, "Вот так должна работать реклама."),
    (14.10, 16.95, "Напишите «Заявки» в директ, и мы подскажем, с чего начать."),
]
LINES = {
    "ru": [
        (0.12, 1.90, "Реклама крутится, а зая́вок — ноль?"),
        (2.15, 4.90, "Бюджет уходит, лайки есть, а клиентов нет."),
    ] + RU_TAIL,
    "hook": [
        (0.12, 1.90, "Реклама не приносит заявок? Стоп!"),
        (2.15, 4.90, "Хватит сливать бюджет: лайки есть, а клиентов нет."),
    ] + RU_TAIL,
    "kz": [
        (0.12, 1.90, "Жарнама жүріп жатыр, ал өтінім нөл?"),
        (2.15, 4.90, "Бюджет кетіп жатыр, лайк бар, клиент жоқ."),
        (5.15, 7.30, "Мәселе жарнамада емес. Баптауда."),
        (7.55, 11.05, "Алаш Маркетинг. Таргет, контент және аналитика өтінім әкеледі."),
        (11.40, 13.75, "Жарнама міне, осылай жұмыс істеуі керек."),
        (14.10, 16.95, "Директке «Өтінім» деп жазыңыз, неден бастау керегін айтамыз."),
    ],
    "stories": [
        (0.12, 1.90, "Реклама крутится, а зая́вок — ноль?"),
        (2.00, 5.60, "Ала́ш Ма́ркетинг. Та́ргет, конте́нт и анали́тика, которые приво́дят зая́вки."),
        (5.75, 7.90, "Вот так должна работать реклама."),
        (8.10, 11.05, "Напишите «Заявки» в директ, и мы подскажем, с чего начать."),
    ],
}
RU_VOICE = os.environ.get("RU_VOICE", "ru_RU-dmitri-medium.onnx")
VOICE = {"ru": (RU_VOICE, None), "hook": (RU_VOICE, None),
         "stories": (RU_VOICE, None), "kz": ("kk_KZ-issai-high.onnx", "0")}
MAX_TEMPO = 1.35


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True).stdout)


model, spk = VOICE[VARIANT]
placed = []
report = []
for i, (t0, t1, text) in enumerate(LINES[VARIANT]):
    raw = os.path.join(WORK, f"{VARIANT}_{i}_raw.wav")
    cmd = [sys.executable, "-m", "piper", "-m", os.path.join(VOICES, model), "-f", raw, "--length-scale", "0.92"]
    if spk:
        cmd += ["-s", spk]
    subprocess.run(cmd, input=text, text=True, check=True, capture_output=True)
    trim = os.path.join(WORK, f"{VARIANT}_{i}_trim.wav")
    # trim leading/trailing silence
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse", trim], check=True)
    d = dur(trim)
    slot = t1 - t0
    tempo = min(MAX_TEMPO, max(1.0, d / slot))
    fit = os.path.join(WORK, f"{VARIANT}_{i}.wav")
    # voice EQ: cut mud, add presence; light compression; tempo fit
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", trim, "-af",
                    f"atempo={tempo:.3f},highpass=f=90,equalizer=f=3000:t=q:w=1:g=3,"
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=80,aresample=48000",
                    "-ac", "1", fit], check=True)
    nd = dur(fit)
    placed.append((t0, fit))
    report.append(dict(line=text, start=t0, slot=round(slot, 2), raw=round(d, 2), tempo=round(tempo, 2),
                       end=round(t0 + nd, 2), overrun=round(max(0, t0 + nd - t1), 2)))

# build the VO stem
inputs, chains = [], []
for k, (t0, f) in enumerate(placed):
    inputs += ["-i", f]
    ms = int(round(t0 * 1000))
    chains.append(f"[{k}:a]adelay={ms}|{ms},apad[v{k}]")
n = len(placed)
total = dur(SRC)
vo = os.path.join(WORK, f"{VARIANT}_vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                ";".join(chains) + ";" + "".join(f"[v{k}]" for k in range(n)) +
                f"amix=inputs={n}:normalize=0,atrim=0:{total:.3f},loudnorm=I=-16:TP=-2:LRA=7[o]",
                "-map", "[o]", "-ar", "48000", "-ac", "1", vo], check=True)

# mix: duck the original soundtrack under the voice, then normalise the whole thing
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-i", vo, "-filter_complex",
                "[1:a]asplit=2[vsc][vmix];"
                "[0:a]volume=0.8[bed];"
                "[bed][vsc]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=250:makeup=1[duck];"
                "[vmix]pan=stereo|c0=c0|c1=c0,volume=1.25[vv];"
                "[duck][vv]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", OUT], check=True)
print(json.dumps(report, ensure_ascii=False, indent=1))

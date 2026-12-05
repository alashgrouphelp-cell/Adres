#!/usr/bin/env python3
"""Lay a background music bed under the voice of a finished reel.

The music is loudness-matched, sits ~15 dB under the voice, ducks a bit more
while the speaker talks (sidechain), fades in/out, and the mix is normalised
to -14 LUFS for social platforms. Video stream is copied untouched.

Usage: python3 add_music.py IN.mp4 MUSIC.mp3 OUT.mp4 [music_offset_s] [bed_db]
"""
import subprocess
import sys


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip())


def main():
    src, music, out = sys.argv[1:4]
    offset = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    bed_db = float(sys.argv[5]) if len(sys.argv) > 5 else -15.0
    d = duration(src)
    fade_out = 1.8
    fc = (
        f"[1:a]atrim=start={offset},asetpts=PTS-STARTPTS,aresample=48000,"
        f"aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-2,volume={bed_db}dB,"
        f"afade=t=in:d=0.6,afade=t=out:st={d - fade_out:.3f}:d={fade_out}[m];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit[v][sc];"
        "[m][sc]sidechaincompress=threshold=0.02:ratio=4:attack=30:release=450:makeup=1[md];"
        "[v][md]amix=inputs=2:duration=first:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=9[a]"
    )
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-i", music, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-t", f"{d:.3f}", "-movflags", "+faststart", out], check=True)
    print("done", out)


if __name__ == "__main__":
    main()

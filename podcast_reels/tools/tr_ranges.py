import json, subprocess, numpy as np, sys
from faster_whisper import WhisperModel
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", cpu_threads=4)
P = "Подкаст. Жанбол Нурмуханбет, Жан Кофе, Жанпресса, кофейни, бариста, кредиторы, Kaspi, вендинговые аппараты, франшизы, долги, миллионов тенге, Аллах, намаз."
import os
for rid, s, e in json.load(open("ranges.json")):
    if os.path.exists(f"tr_{rid}.jsonl"): continue
    a = np.frombuffer(subprocess.run(["ffmpeg","-v","error","-ss",str(s),"-t",str(e-s),"-i","../src/audio16.wav","-f","s16le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.int16).astype(np.float32)/32768
    segs,_ = m.transcribe(a, language="ru", word_timestamps=True, beam_size=5, initial_prompt=P, vad_filter=True)
    with open(f"tr_{rid}.jsonl","w") as f:
        for x in segs:
            f.write(json.dumps({"s":x.start+s,"e":x.end+s,"t":x.text,"w":[(w.start+s,w.end+s,w.word) for w in x.words]},ensure_ascii=False)+"\n")
    print(rid, flush=True)

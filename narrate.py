import os, re, hashlib
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
import json, subprocess
import numpy as np
import soundfile as sf
from kokoro import KPipeline

SR = 24000
AFTER = {"heading": 1.0, "epigraph": 0.5, "attribution": 1.2, "body": 0.9}
GAP, SPEED, VOICE = 0.4, 0.95, "af_heart"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
os.makedirs(CACHE, exist_ok=True)

items = json.load(open("prep.json"))
pipeline = KPipeline(lang_code="a", device="mps")
silence = lambda s: np.zeros(int(SR * s), dtype=np.float32)

SENT = re.compile(r'(?<=[.!?])\s+|(?<=[.!?]["”’])\s+')

def sentences(text):
    out, buf = [], ""
    for s in SENT.split(text):
        buf = f"{buf} {s}".strip()
        if len(buf) >= 25:  # merges "Mr." and other stubs into the next sentence
            out.append(buf); buf = ""
    if buf: out.append(buf)
    return out

def render(kind, text):
    parts = [silence(1.5)] if kind == "heading" else []
    for s in sentences(text):
        for _, _, audio in pipeline(s, voice=VOICE, speed=SPEED):
            parts.append(audio.numpy())
        if kind in ("body", "epigraph"):
            parts.append(silence(GAP))
    parts.append(silence(AFTER[kind]))
    return np.concatenate(parts)

def piece(kind, text):
    key = f"{kind}|{text}|{VOICE}|{SPEED}|{GAP}|{AFTER[kind]}"
    path = os.path.join(CACHE, hashlib.sha1(key.encode()).hexdigest() + ".wav")
    if os.path.exists(path):
        return sf.read(path, dtype="float32")[0]
    audio = render(kind, text)
    sf.write(path + ".tmp", audio, SR, subtype="PCM_16", format="WAV")
    os.replace(path + ".tmp", path)  # a half-written file never counts as cached
    return audio

pos, part, marks = 0, "", []
with sf.SoundFile("book.wav", "w", SR, 1) as out:
    for n, it in enumerate(items, 1):
        kind, text = it["kind"], it["text"]
        if kind == "heading":
            is_chapter = text.startswith("Chapter")
            if not is_chapter:
                part = text
            marks.append((pos + int(SR * 1.5), f"{part} - {text}" if is_chapter and part else text))
        audio = piece(kind, text)
        out.write(audio)
        pos += len(audio)
        print(f"{n}/{len(items)}", flush=True)

meta = [";FFMETADATA1"]
for i, (start, title) in enumerate(marks):
    end = marks[i + 1][0] if i + 1 < len(marks) else pos
    meta += ["[CHAPTER]", f"TIMEBASE=1/{SR}", f"START={start}", f"END={end}", f"title={title}"]
open("meta.txt", "w").write("\n".join(meta))

subprocess.run("ffmpeg -y -loglevel error -i book.wav -i meta.txt -map 0:a "
               "-map_chapters 1 -c:a aac -b:a 64k book.m4b", shell=True, check=True)
os.remove("book.wav")

import os
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
import json, subprocess
import numpy as np
import soundfile as sf
from kokoro import KPipeline

SR = 24000
AFTER = {"heading": 1.0, "epigraph": 0.5, "attribution": 1.2, "body": 0.7}
items = json.load(open("prep.json"))
pipeline = KPipeline(lang_code="a", device="mps")
silence = lambda s: np.zeros(int(SR * s), dtype=np.float32)

pos, part, marks = 0, "", []
with sf.SoundFile("book.wav", "w", SR, 1) as out:
    def write(x):
        global pos
        out.write(x)
        pos += len(x)

    for n, it in enumerate(items, 1):
        kind, text = it["kind"], it["text"]
        if kind == "heading":
            write(silence(1.5))
            is_chapter = text.startswith("Chapter")
            if not is_chapter:
                part = text
            marks.append((pos, f"{part} - {text}" if is_chapter and part else text))
        for _, _, audio in pipeline(text, voice="af_heart"):
            write(audio.numpy())
        write(silence(AFTER[kind]))
        print(f"{n}/{len(items)}", flush=True)

meta = [";FFMETADATA1"]
for i, (start, title) in enumerate(marks):
    end = marks[i + 1][0] if i + 1 < len(marks) else pos
    meta += ["[CHAPTER]", f"TIMEBASE=1/{SR}", f"START={start}", f"END={end}", f"title={title}"]
open("meta.txt", "w").write("\n".join(meta))

subprocess.run("ffmpeg -y -loglevel error -i book.wav -i meta.txt -map 0:a "
               "-map_chapters 1 -c:a aac -b:a 64k book.m4b", shell=True, check=True)
import os
os.remove("book.wav")

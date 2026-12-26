import json, re, subprocess, sys
from pathlib import Path
import soundfile as sf
from kokoro import KPipeline

folder = Path(sys.argv[1])
extract = Path(__file__).resolve().parent / "extract.py"
if (folder / "book.pdf").exists():
    subprocess.run([sys.executable, extract], cwd=folder, check=True)

HEADING = re.compile(r"(prologue|epilogue|chapter\s+\w+)", re.I)
ONES = "ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE".split()
TEENS = "TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN".split()
TENS = "TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY".split()
NUMBERS = set(ONES + TEENS + TENS + [f"{t}-{o}" for t in TENS for o in ONES])
chapters = [["Opening", []]]
for line in (folder / "book.txt").read_text().splitlines():
    if HEADING.fullmatch(line) or line in NUMBERS:
        chapters.append([("Chapter " if line in NUMBERS else "") + line.title(), []])
    chapters[-1][1].append(line)
chapters = [c for c in chapters if "".join(c[1]).strip()]

pipeline = KPipeline(lang_code="a")
ready = []
for i, (title, lines) in enumerate(chapters):
    name = f"{i:03}"
    if not (folder / f"{name}.json").exists():  # skip finished chapters
        timings, frames = [], 0
        with sf.SoundFile(folder / "temp.wav", "w", 24000, 1) as out:
            for said, _, audio in pipeline(" ".join(lines), voice="af_heart"):
                timings.append({"start": frames / 24000, "text": said})
                out.write(audio.numpy())
                frames += len(audio)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "temp.wav",
                        "-c:a", "aac", "-b:a", "64k", f"{name}.m4a"],
                       cwd=folder, check=True)
        (folder / f"{name}.json").write_text(json.dumps(timings))
    ready.append({"id": name, "title": title})
    (folder / "chapters.json").write_text(
        json.dumps({"total": len(chapters), "ready": ready}))
    print(f"Ready: {title} ({i + 1}/{len(chapters)})", flush=True)

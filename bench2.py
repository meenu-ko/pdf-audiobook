import json, sys, time
from kokoro import KPipeline

device = sys.argv[1]
text = " ".join(i["text"] for i in json.load(open("prep.json")))[:600]
print("loading", device, flush=True)
p = KPipeline(lang_code="a", device=device)
print("warming up", flush=True)
list(p(text[:100], voice="af_heart"))
start = time.time()
secs = sum(len(a) / 24000 for _, _, a in p(text, voice="af_heart"))
print(device, f"{secs / (time.time() - start):.1f}x real time", flush=True)

import os, time
os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
import numpy as np, soundfile as sf

TEXT = ("The house was quiet when she came home. Somewhere in the walls, "
        "the old pipes ticked as they cooled, and she stood in the hallway "
        "for a long moment, listening, before she set down her keys.")

def report(name, audio, sr, t):
    secs = len(audio) / sr
    print(f"{name}: {secs:.1f}s audio in {t:.1f}s -> {secs/t:.1f}x real time")
    sf.write(f"sample_{name}.wav", audio, sr)

def kokoro(device):
    from kokoro import KPipeline
    p = KPipeline(lang_code="a", device=device)
    list(p(TEXT, voice="af_heart"))  # warmup
    t = time.time()
    audio = np.concatenate([a.cpu().numpy() if hasattr(a, "cpu") else a
                            for _, _, a in p(TEXT, voice="af_heart")])
    report(f"kokoro_{device}", audio, 24000, time.time() - t)

for dev in ("cpu", "mps"):
    try: kokoro(dev)
    except Exception as e: print(f"kokoro {dev} failed: {e}")

try:
    from supertonic import TTS
    tts = TTS(auto_download=True)
    style = tts.get_voice_style(voice_name="F1")
    tts.synthesize(TEXT, voice_style=style)  # warmup
    t = time.time()
    wav, _ = tts.synthesize(TEXT, voice_style=style)
    report("supertonic", np.squeeze(wav), tts.sample_rate, time.time() - t)
except Exception as e:
    print(f"supertonic failed: {e}  (pip install supertonic, then retry)")

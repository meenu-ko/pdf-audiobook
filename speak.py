import numpy as np
import soundfile as sf
from kokoro import KPipeline

pipeline = KPipeline(lang_code="a")
text = "It was a quiet night, which was the first suspicious thing about it."
chunks = [audio for _, _, audio in pipeline(text, voice="af_heart")]
sf.write("test.wav", np.concatenate(chunks), 24000)

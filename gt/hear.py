import sys, os
from faster_whisper import WhisperModel
m = WhisperModel("small.en", device="cpu", compute_type="int8"); os.makedirs("out", exist_ok=True)
seg, _ = m.transcribe("private/a.wav", word_timestamps=True)
with open("out/words.txt", "w") as f:
    for s in seg:
        for w in s.words: f.write(f"{w.start:.2f} {w.end:.2f} {w.probability:.2f} {w.word}\n")

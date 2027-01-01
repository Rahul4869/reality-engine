"""The side of tools/lock.py that runs inside a room of its own (the renewal's proof, the spoken test file), with the room's libraries. See docs/CURRENT/SYSTEM.md."""
import os, sys
USAGE = """    python tools/lock_room.py hear WAV    what the pipeline's own speech reader hears in a file; exit 1 when it hears nothing
    python tools/lock_room.py speak FLAC  two seconds of speech by the pipeline's own voice model (the spoken test file)"""

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from tools.lock import SAID


def hear(wav):
    from whatifs import voiceheard as VH
    words = " ".join(w for _a, _b, w in VH._whisper_words(wav) or []); print("heard:", words or "NOTHING", flush=True); return 0 if words else 1


def speak(wav):
    import numpy as np, soundfile as sf; from kokoro import KPipeline
    x = np.concatenate([np.asarray(a) for _g, _p, a in KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")(SAID, voice="am_michael")]); n = int(len(x) * 16000 / 24000)
    sf.write(wav, np.interp(np.arange(n) * 1.5, np.arange(len(x)), x), 16000, subtype="PCM_16"); print("spoken:", round(n / 16000, 2), "s", flush=True)


if __name__ == "__main__":
    do, at = (sys.argv[1:] + ["", ""])[:2]
    if do == "hear": sys.exit(hear(at))
    elif do == "speak": speak(at)
    else: sys.exit(USAGE)

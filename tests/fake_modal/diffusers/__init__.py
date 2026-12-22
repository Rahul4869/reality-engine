"""The stand-in of the open model (tests/test_freemotion.py): it moves the still it is given. A word in a shot's text says what goes wrong with it:
DEADCLIP = it never moves, ONCEDEAD = only its first try stands still, DARKCLIP = it starts darker than its still, SHORTCLIP = too few frames,
CRASHCLIP = the machine dies, SLOWCLIP = it takes its time. FAKE_MODAL's dead_from = n: every shot after the first n never moves."""
import json, os, time
CFG = json.loads(os.environ.get("FAKE_MODAL") or "{}")


class Cosmos3DistilledModularPipeline:
    transformer = vae = None
    tried = {}
    @classmethod
    def from_pretrained(cls, path): return cls()
    def load_components(self, **k): self.transformer = self.vae = object()
    def to(self, device): return self
    def disable_safety_checker(self): self.free = True

    def __call__(self, prompt, image, num_frames, height, width, fps, generator, **k):
        import numpy as np
        from PIL import Image
        words = json.loads(prompt)["temporal_caption"]; n = self.tried[words] = self.tried.get(words, 0) + 1
        assert image.size == (width, height) and self.free
        if "CRASHCLIP" in words: raise RuntimeError("CUDA error")
        if "SLOWCLIP" in words: time.sleep(3)
        a = np.asarray(image.convert("RGB"))
        if "DARKCLIP" in words: a = (a * 0.7).astype("uint8")
        step = 0 if len(self.tried) > CFG.get("dead_from", 99) or "DEADCLIP" in words or ("ONCEDEAD" in words and n == 1) else 3
        if "SHORTCLIP" in words: num_frames = 20
        return [[Image.fromarray(np.roll(a, step * t, axis=1)) for t in range(num_frames)]]

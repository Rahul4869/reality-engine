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

    def __call__(self, prompt, num_frames, height, width, fps, generator, image=None, video=None, **k):
        import numpy as np
        from PIL import Image
        if video is not None: return self._held(json.loads(prompt)["temporal_caption"], video, num_frames, (width, height), generator, **k)
        words = json.loads(prompt)["temporal_caption"]
        if CFG.get("begun"):      # every clip this machine begins
            with open(CFG["begun"], "a") as f: f.write(words[:40].replace("\n", " ") + "\n")
        n = self.tried[words] = self.tried.get(words, 0) + 1
        assert image.size == (width, height) and self.free
        if "CRASHCLIP" in words: raise RuntimeError("CUDA error")
        if "SLOWCLIP" in words: time.sleep(3)
        a = np.asarray(image.convert("RGB"))
        if "DARKCLIP" in words: a = (a * 0.7).astype("uint8")
        step = 0 if len(self.tried) > CFG.get("dead_from", 99) or "DEADCLIP" in words or ("ONCEDEAD" in words and n == 1) else 3
        if "SHORTCLIP" in words: num_frames = 20
        return [[Image.fromarray(np.roll(a, step * t, axis=1)) for t in range(num_frames)]]

    def _held(self, words, video, n, size, generator, condition_frame_indexes_vision, condition_video_keep, **k):
        """A clip that is held to frames it is given: it goes on from five of them, or from a first picture to a last one (FELTM)."""
        import numpy as np
        from PIL import Image
        assert self.free and condition_video_keep == "first" and all(f.size == size for f in video)
        if "NOWAY" in words: raise RuntimeError("shapes do not fit")
        at = condition_frame_indexes_vision; a = [np.asarray(f.convert("RGB")) for f in video]
        if at == (0, 1): assert len(a) == 5; return [[Image.fromarray(np.roll(a[min(t, 4)], 3 * max(0, t - 4), axis=1)) for t in range(n)]]
        assert at == (0, (n - 1) // 4) and len(a) == n; return [[Image.fromarray(np.roll(f, 2 * (t if t < n - 5 else 0), axis=1)) for t, f in enumerate(a)]]


class QwenImageEditPlusPipeline:
    """The stand-in of the model that puts the man into a scene (FELTM): the scene it is given, tinted by the seed. BADEDIT = it breaks."""
    @classmethod
    def from_pretrained(cls, path, **k): assert path.endswith("qedit"); return cls()
    def to(self, device): return self
    def __call__(self, prompt, image, width, height, generator, num_inference_steps, true_cfg_scale, negative_prompt, **k):
        import types, numpy as np
        assert isinstance(image, list) and image and num_inference_steps == 25
        if "BADEDIT" in prompt: raise RuntimeError("CUDA out of memory")
        a = np.asarray(image[0].convert("RGB").resize((width, height))).astype("int16"); a[:60, :60] = (generator.seed * 37) % 200
        from PIL import Image
        return types.SimpleNamespace(images=[Image.fromarray(a.clip(0, 255).astype("uint8"))])

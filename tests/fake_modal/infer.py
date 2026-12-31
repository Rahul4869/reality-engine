"""The stand-in of Ming-Image's own infer.py (tests/test_feltm_takes.py): a picture made of its words and its seed. FLATSCENE = one even grey, BADSCENE = it breaks."""


class _Profile:
    def resolve_sampling_parameters(self, steps, cfg): return "its own steps"


def load_model_and_processor(d, a): assert d.name == "ming" and a.num_gpus == 1; return "model", "processor"
def load_checkpoint_capabilities(d): return _Profile()


def run_generation(model, proc, prof, task, prompt, input_image, resolution, width, height, sampling, seed, num_layers, dtype):
    import zlib, numpy as np
    from PIL import Image
    assert task == "text-to-image" and input_image is None and resolution == 2048 and sampling == "its own steps"
    if "BADSCENE" in prompt: raise RuntimeError("CUDA error")
    if "FLATSCENE" in prompt: return [Image.new("RGB", (width, height), (90, 90, 90))]
    a = np.random.default_rng(zlib.crc32(prompt.encode()) + seed).integers(40, 200, (32, 18, 3), dtype=np.uint8)
    return [Image.fromarray(a).resize((width, height), Image.BICUBIC)]

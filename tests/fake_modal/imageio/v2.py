"""imageio's writer as the free-motion machine uses it, on OpenCV (tests/test_freemotion.py)."""


class get_writer:
    def __init__(self, path, fps=24, **k): self.path, self.fps, self.w = path, fps, None
    def __enter__(self): return self
    def __exit__(self, *a): self.w.release()
    def append_data(self, f):
        import cv2
        if self.w is None: self.w = cv2.VideoWriter(self.path, cv2.VideoWriter_fourcc(*"mp4v"), self.fps, (f.shape[1], f.shape[0]))
        self.w.write(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))

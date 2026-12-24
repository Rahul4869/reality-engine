"""The few names of torch the free-motion machine uses (tests/test_freemotion.py)."""
bfloat16 = "bfloat16"


def zeros(*a, **k): return None


class cuda:
    @staticmethod
    def synchronize(): pass


class Generator:
    def __init__(self, device): self.seed = 0
    def manual_seed(self, n): self.seed = int(n); return self

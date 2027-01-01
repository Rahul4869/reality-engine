"""which pictures belong to a piece that runs from second a to second b: the first one is never before a, the next piece takes over without a gap. See docs/CURRENT/SYSTEM.md."""
import math
def span(a, b, fps=24): return math.ceil(a * fps - 1e-6), math.ceil(b * fps - 1e-6)

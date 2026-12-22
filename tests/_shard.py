"""The unit suite in N parallel parts (GitHub's Checks, .github/workflows/checks.yml, job guard_and_rehearsal: one machine a part). As ONE process
the suite reached 55% in 4 hours on the 2-core machine GitHub gives private code, and the job may run 350 minutes at most. RE_SHARD="i/N" keeps
part i of N: a test belongs to exactly one part, picked by a stable hash of its node id (crc32 - the same on every machine, process and Python
hash seed), so the N parts together run every test exactly once. RE_SHARD unset or empty: the whole suite runs, as before. Used by
tests/conftest.py; proven in tests/test_split_suite.py."""
import re, zlib
try:
    from pytest import UsageError          # the real pytest: the run ends as a usage error (exit code 4) with the plain sentence
except ImportError:                        # the proof's stand-in pytest (shim/minitest.py) has none; the guard of tests/test_v12_floor.py keeps every
    class UsageError(Exception):           # test file to the pytest names it gives, so this file never reads pytest.UsageError
        pass

MAX_PARTS = 32
MIN_COLLECTED = 50          # a part that keeps no test out of this many collected means the split is broken: the run stops instead of passing empty


def parse_shard(text):
    """'i/N' -> (i, N), integers with 1 <= i <= N <= MAX_PARTS. Anything else raises UsageError: a malformed value never runs everything and
    never runs nothing. An empty value is not parsed here - from_env reads it as unset."""
    m = re.fullmatch(r"([0-9]+)/([0-9]+)", text if isinstance(text, str) else "")
    if not m:
        raise UsageError(f"RE_SHARD={text!r} is not of the form i/N (for example 2/6), so the run stops: no part of the suite may be missed silently.")
    i, n = int(m.group(1)), int(m.group(2))
    if not 1 <= i <= n <= MAX_PARTS:
        raise UsageError(f"RE_SHARD={text!r} names part {i} of {n}, but a part must be between 1 and the number of parts, and there are at most {MAX_PARTS} parts.")
    return i, n


def in_shard(nodeid, i, n):
    """True when the test with this node id belongs to part i of n."""
    return zlib.crc32(nodeid.encode("utf-8")) % n == i - 1


def from_env(environ):
    """(i, N) from RE_SHARD; None when it is unset or empty (the whole suite). RE_HALF (1 or 2; BATTLE A2) keeps half of that part: of part i of N it is
    part i or i + N of 2N, so the two halves a machine runs side by side are together exactly the part."""
    text, half = environ.get("RE_SHARD", ""), environ.get("RE_HALF", "")
    if half == "": return None if text == "" else parse_shard(text)
    if half not in ("1", "2"): raise UsageError(f"RE_HALF={half!r} is not 1 or 2, so the run stops: no half of the suite may be missed silently.")
    i, n = parse_shard(text) if text else (1, 1)
    return i + (int(half) - 1) * n, 2 * n


def split(items, part):
    """(kept, dropped): the collected items of part (i, N) and all the others, each in collection order. Raises UsageError when the part keeps
    none of MIN_COLLECTED or more collected tests."""
    i, n = part
    kept, dropped = [], []
    for it in items: (kept if in_shard(it.nodeid, i, n) else dropped).append(it)
    if not kept and len(items) >= MIN_COLLECTED:
        raise UsageError(f"RE_SHARD={i}/{n} keeps none of the {len(items)} tests collected: the split is broken, so the run stops instead of passing empty.")
    return kept, dropped

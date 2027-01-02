"""The unit suite in N parallel parts (GitHub's Checks, .github/workflows/checks.yml, job guard_and_rehearsal: one machine a part). As ONE process
the suite reached 55% in 4 hours on the 2-core machine GitHub gives private code, and the job may run 350 minutes at most. RE_SHARD="i/N" keeps
part i of N: a test belongs to exactly one part, so the N parts together run every test exactly once. The slow tests stand with their measured
seconds in tests/shard_seconds.json and are dealt out from that list alone, so that the parts end together (2 Jan 2027: the longest of 18 took 79
minutes, the shortest 26); every other test, also a new or renamed one, goes by a stable hash of its node id (crc32 - the same on every machine,
process and Python hash seed). What a machine happens to collect never moves a test. RE_SHARD unset or empty: the whole suite runs, as before. Used by
tests/conftest.py; proven in tests/test_split_suite.py."""
import functools, json, os, re, sys, zlib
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


SECONDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shard_seconds.json")      # {"rest": seconds of all quick tests, "slow": {node id: seconds}}, made by this file (below)
WORKERS, SLOW_S, FIRST_S = 4, 4.0, 840.0          # files at once on a part's machine; from here on a test is dealt by its seconds; the free rehearsal, which part 1 runs too


def deal(slow, rest, n):
    """({node id: part}, [minutes a part's tests take by reckoning]): the longest first, each to the part that ends soonest with it. A part lasts as long as its work shared by WORKERS or its longest file, whichever is more (one file's tests run one after the other)."""
    work, files, whose = [rest / n] * n, [{} for _ in range(n)], {}
    extra = [FIRST_S if k == 0 and n > 1 else 0.0 for k in range(n)]
    def ends(k, f="", s=0.0): return extra[k] + max((work[k] + s) / WORKERS, max(files[k].values(), default=0.0), files[k].get(f, 0.0) + s)
    for x in sorted(slow, key=lambda x: (-slow[x], x)):
        f, s = x.split("::")[0], float(slow[x]); k = min(range(n), key=lambda k: (ends(k, f, s), work[k], k))
        whose[x] = k + 1; work[k] += s; files[k][f] = files[k].get(f, 0.0) + s
    return whose, [round(ends(k) / 60, 1) for k in range(n)]


@functools.lru_cache(maxsize=None)
def _dealt(n):
    d = json.load(open(SECONDS, encoding="utf-8")); return deal(d["slow"], float(d["rest"]), n)


def in_shard(nodeid, i, n):
    """True when the test with this node id belongs to part i of n."""
    k = _dealt(n)[0].get(nodeid)
    return k == i if k else zlib.crc32(nodeid.encode("utf-8")) % n == i - 1


def from_env(environ):
    """(i, N) from RE_SHARD; None when it is unset or empty (the whole suite)."""
    text = environ.get("RE_SHARD", "")
    return None if text == "" else parse_shard(text)


def split(items, part):
    """(kept, dropped): the collected items of part (i, N) and all the others, each in collection order. Raises UsageError when the part keeps
    none of MIN_COLLECTED or more collected tests."""
    i, n = part
    kept, dropped = [], []
    for it in items: (kept if in_shard(it.nodeid, i, n) else dropped).append(it)
    if not kept and len(items) >= MIN_COLLECTED:
        raise UsageError(f"RE_SHARD={i}/{n} keeps none of the {len(items)} tests collected: the split is broken, so the run stops instead of passing empty.")
    return kept, dropped


def measured(folder):
    """{"rest", "slow"} from the junit reports (*.xml, pytest --junitxml) of one whole run in `folder`; a test measured twice counts with its longer time."""
    import glob
    import xml.etree.ElementTree as ET
    took = {}
    for path in glob.glob(os.path.join(folder, "**", "*.xml"), recursive=True):
        for c in ET.parse(path).getroot().iter("testcase"):
            x = str(c.get("classname")).replace(".", "/") + ".py::" + str(c.get("name")); took[x] = max(took.get(x, 0.0), float(c.get("time") or 0))
    return {"rest": round(sum(s for s in took.values() if s < SLOW_S)), "slow": {x: round(took[x], 1) for x in sorted(took) if took[x] >= SLOW_S}}


if __name__ == "__main__":          # python tests/_shard.py FOLDER_OF_REPORTS: writes the list again
    got = measured(sys.argv[1]); assert got["slow"], "no report with a slow test found"
    with open(SECONDS, "w", encoding="utf-8", newline="\n") as f: json.dump(got, f, indent=0, sort_keys=True); f.write("\n")
    print(len(got["slow"]), "slow tests,", got["rest"], "seconds of quick ones; minutes of the parts:", deal(got["slow"], got["rest"], MAX_PARTS)[1])

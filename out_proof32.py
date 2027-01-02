import os, subprocess, sys, zlib, collections
def ids(part=""):
    r = subprocess.run([sys.executable, "-m", "pytest", "tests", "--collect-only", "-q", "-p", "no:cacheprovider"], capture_output=True, text=True, env=dict(os.environ, RE_SHARD=part)); assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-500:]
    return [x for x in r.stdout.splitlines() if x.startswith("tests/") and "::" in x]
whole = ids(); print("whole", len(whole), "different", len(set(whole)))
old = [[x for x in whole if zlib.crc32(x.encode()) % 18 == i] for i in range(18)]; print("the 18 of before hold", sum(map(len, old)))
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(4) as ex: new = list(ex.map(lambda i: ids(f"{i}/32"), range(1, 33)))
C = collections.Counter(x for p in new for x in p); print("the 32 hold", sum(C.values()), "missing", len(set(whole) - set(C)), "twice", sum(v > 1 for v in C.values()), "foreign", len(set(C) - set(whole)), "sizes", [len(p) for p in new])
assert C == collections.Counter(whole) == collections.Counter(x for p in old for x in p); print("PROVEN: the 32 parts hold exactly the tests of the 18, none missing, none twice")

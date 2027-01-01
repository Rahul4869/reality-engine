import json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
H, OUT, T, t0, CAP = os.path.abspath("lostrun"), os.path.abspath("out"), "/tmp/t", time.time(), 78 * 60
os.makedirs(T, exist_ok=True); ROOT = os.getcwd(); W = json.load(open(H + "/secs.json"))
def sh(*a, **k):
    r = subprocess.run(a, capture_output=True, text=True, **k)
    if r.returncode: print("RC", r.returncode, a[:5], (r.stdout + r.stderr)[-500:], flush=True)
    return r
URL = "https://github.com/" + os.environ["GITHUB_REPOSITORY"]; sh("git", "fetch", "-q", "--depth", "1", URL, open(H + "/base.txt").read().strip()); REV = sh("git", "rev-parse", "FETCH_HEAD").stdout.strip()
def tree(name, *patches, docs=True):
    d = f"{T}/{name}"; sh("git", "worktree", "add", "-f", "--detach", d, REV)
    for p in patches: sh("git", "apply", "--index", f"{H}/{p}", cwd=d)
    for x in ("whatifs/stage/node_modules", "fonts"):
        if os.path.isdir(x) and not os.path.exists(f"{d}/{x}"): os.symlink(f"{ROOT}/{x}", f"{d}/{x}")
    if docs:
        sh(sys.executable, "tools/gen_docs.py", cwd=d); r = sh("git", "diff", "--binary", "--", "docs", cwd=d); open(f"{OUT}/docs_{name}.patch", "w").write(r.stdout); print("DOCS", name, len(r.stdout), flush=True)
    return d
def one(d, f):
    left = CAP - (time.time() - t0)
    if left < 20: return 99, "NOT RUN: no time left"
    try: r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f], cwd=d, capture_output=True, text=True, timeout=left); return r.returncode, r.stdout + r.stderr[-1500:]
    except subprocess.TimeoutExpired as e: return 98, "NOT FINISHED in time: " + str((e.stdout or b"")[-300:])
def suite(tag, d, files):
    files = sorted(files, key=lambda f: -W.get(f.split("::")[0], 20)); bad = []; ran = 0
    with ThreadPoolExecutor(4) as P: R = list(P.map(lambda f: (f, *one(d, f)), files))
    print("SUITE", tag, len(files), "files", f"{(time.time() - t0) / 60:.1f} min", flush=True)
    for f, rc, o in R:
        L = [l[:330] for l in o.splitlines() if l.startswith(("FAILED", "ERROR"))]; last = [l for l in o.splitlines() if re.search(r"\d+ (passed|failed|error|skipped)", l)][-1:]
        ran += sum(int(x) for x in re.findall(r"(\d+) passed", " ".join(last)))
        if rc or not last: print("  RED", rc, f, last or o[-300:], *L, sep="\n     ", flush=True); bad += [l.split(" ")[1] for l in L] or [f]
        else: print("  ok", f, last[0], flush=True)
        open(f"{OUT}/suite_{tag}.txt", "a").write(f"\n===== {f}\n" + o[-30000:])
    print("  passed", ran, "red", len(bad), flush=True); return bad
def guard(d): r = subprocess.run([sys.executable, "tools/plan_guard.py"], cwd=d, capture_output=True, text=True); print("PLAN GUARD", r.returncode, (r.stdout + r.stderr)[-300:], flush=True)
def near(d, rx, *more):
    return sorted(f"tests/{f}" for f in os.listdir(d + "/tests") if f.startswith("test_") and f.endswith(".py") and (f[5:-3] in more or re.search(rx, open(f"{d}/tests/{f}", encoding="utf-8").read())))
def split(files, n):
    L = [[0, []] for _ in range(n)]
    for f in sorted(files, key=lambda f: -W.get(f, 20)): x = min(L, key=lambda y: y[0]); x[0] += W.get(f, 20); x[1].append(f)
    return [x[1] for x in L]
def red_first(tag, files, *under):      # the new tests on the tree below are red
    d = tree("under", *under, docs=False)
    for f in files: shutil.copy(f"{H}/../{f}" if os.path.exists(f"{H}/../{f}") else f"{NEW}/{f}", f"{d}/{f}")
    suite(tag + "_red_first", d, files)
def again(d_under, bad): return suite("same_below", d_under, sorted(set(bad))) if bad else []
t = lambda *n: [f"tests/test_{x}.py" for x in n]; X = sys.argv[1]
K = r"paintalive|freemotion|movers|cloud_motion|_lay_aside|_again_due|_waited_out|own_lines|CF\.room|_its_turn_again|facts as|Free_Motion"
M = r"eyemend|_fits_redraw|told_again|supervisor|earlylook|PF\.replan|PF\.mend\b|moneygates|CF\.sound\b|SOUND_WRONG|WATCH_Q|STILLS_Q|CC\.looks|CC\.verdict|CC\.sure|k38_month"
MORE = ("docs_current", "job_imports", "decided_28dec", "k38_month", "k38d_money", "k38e_money", "killed_ways_1jan", "killed_own_1jan", "killed_movers_1jan", "movers_1jan", "job63_repairs", "standards_29dec", "fits_28dec")
if X == "killed":
    NEW = tree("killed", "a.patch"); guard(NEW); bad = suite("killed_own", NEW, t("killed_ways_1jan", "killed_own_1jan", "killed_movers_1jan", "mostmem_1jan", "mend92_1jan"))
    bad += suite("killed_near", NEW, t("free_takes", "freemotion", "free_film", "seams_26dec", "movers_1jan", "k38_month", "k38d_money", "k38e_money", "k30_machine", "docs_current", "job_imports", "decided_28dec", "job63_repairs", "fits_28dec", "set_film", "long_road", "longlife_26dec", "read4_31dec"))
    again(tree("below", docs=False), bad)
elif X in ("both0", "both1"):
    NEW = tree("both", "a.patch", "b.patch"); guard(NEW); files = split(near(NEW, K + "|" + M, *MORE), 2)[int(X[-1])]; bad = suite(X, NEW, files); again(tree("below", docs=False), bad)
else:
    NEW = tree("mem", "a.patch", "b.patch", "c.patch"); guard(NEW); bad = suite("mem_own", NEW, t("machinemem_1jan", "mostmem_1jan", "mend7_1jan")); red_first("mem", t("machinemem_1jan"), "a.patch", "b.patch")
    bad += suite("mem_near", NEW, near(NEW, r"freemotion|cloud_motion|free_takes|fake_modal", "standards_29dec", "docs_current", "k38_month", "k38d_money", "k38e_money", "k27_reach", "job63_repairs")); again(tree("below", docs=False), bad)

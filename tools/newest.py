"""The machine under the code: the exact image, Python and packages every job names, the monthly free trial on the newest, and the one pull request that moves them. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import glob, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# the trial's own job runs `resolve` before any package is installed: nothing but the standard library is imported up here
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK, WF, TRIAL = "packages.lock", os.path.join(".github", "workflows"), "newest.yml"
LISTS = ("requirements.txt", os.path.join("tools", "judge_requirements.txt"))
SOON_DAYS = 120          # an end date nearer than this starts the move early
TORCH = "https://download.pytorch.org/whl/cpu"
_LINE = re.compile(r"([a-z0-9][a-z0-9._-]*)==([0-9][A-Za-z0-9.+!_-]*)$")
_SPEC = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)((?:[<>=!~][^\"'\s]*)?)$")

def _read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f: return f.read()

def _workflows(root=ROOT): return {os.path.relpath(p, root).replace(os.sep, "/"): _read(p) for p in sorted(glob.glob(os.path.join(root, WF, "*.yml")))}

def current(root=ROOT):
    """{"image", "python", "actions": {name: major}} as the workflow files name them today (Pipeline's own lines; one major per action everywhere)."""
    t = _read(root, WF, "pipeline.yml"); acts = {}
    for x in _workflows(root).values():
        for a, v in re.findall(r"uses: (actions/[\w-]+)@v(\d+)", x): acts[a] = max(int(v), acts.get(a, 0))
    return {"image": (re.search(r"runs-on: (ubuntu-(?!slim)\S+)", t) or [None, ""])[1], "python": (re.search(r'python-version: "([\d.]+)"', t) or [None, ""])[1], "actions": acts}

def read_lock(text):
    """{package: version} of a lock: exact versions and comments, nothing else (an address, a range or an option raises ValueError)."""
    out = {}
    for l in str(text).splitlines():
        l = l.split(" #")[0].strip()
        if not l or l.startswith("#"): continue
        m = _LINE.match(l)
        if not m: raise ValueError(f"not an exact version: {l[:80]!r}")
        out[m.group(1)] = m.group(2)
    return out

def made(root=ROOT):
    """The day the lock in use was made (its first line)."""
    return (re.search(r"\d{4}-\d\d-\d\d", _read(root, LOCK).splitlines()[0]) or [""])[0]

def needs(root=ROOT):
    """{package: its written bounds} of all that any job installs: the two lists and every hand-written pip line."""
    out = {}
    segs = [l.split("#")[0] for f in LISTS for l in _read(root, f).splitlines()]
    for f, t in _workflows(root).items():
        if not f.endswith("/" + TRIAL): segs += re.findall(r"pip install([^&;|\n#]*)", t)
    for seg in segs:
        words = seg.split(); skip = False
        for i, w in enumerate(words):
            if skip: skip = False; continue
            if w.startswith("-"): skip = w in ("-r", "--index-url", "--extra-index-url", "--only-binary"); continue
            m = _SPEC.match(w.strip("\"'"))
            if m and (m.group(2) or not out.get(m.group(1).lower())): out[m.group(1).lower()] = m.group(2)
    return out

# ------------------------------------------------------------------ the trial's job (no key, nothing installed yet)
def _uv(args, text):
    r = subprocess.run(["uv", "pip", "compile", "-", *args], input=text, capture_output=True, text=True, timeout=900)
    return r.returncode == 0, r.stdout if r.returncode == 0 else r.stderr

def lock_for(python, root=ROOT, today=""):
    """(ok, text): the exact newest versions inside our written bounds, wheels only, for this Python on GitHub's Linux machine; torch without the graphics-card parts."""
    ok, t = _uv(["--python-version", python, "--python-platform", "x86_64-manylinux_2_39", "--only-binary", ":all:", "--index-url", TORCH, "--extra-index-url", "https://pypi.org/simple",
                 "--index-strategy", "unsafe-best-match", "--no-header", "--no-annotate", "--no-emit-index-url"], "\n".join(n + s for n, s in sorted(needs(root).items())) + "\n")
    if not ok: return False, t
    return True, f"# Made {today or dt.date.today().isoformat()} for Python {python} by tools/newest.py: the exact version of every package a job installs. Never by hand.\n" + "".join(f"{n}=={v}\n" for n, v in read_lock(t).items())

def _newest_actions(names):
    """{action: its newest major} from GitHub's own release list; one that cannot be read is left out (it then stays as it is)."""
    import urllib.request
    out = {}
    for a in names:
        try:
            with urllib.request.urlopen(f"https://api.github.com/repos/{a}/releases/latest", timeout=30) as r: out[a] = int(re.match(r"v(\d+)", json.load(r)["tag_name"]).group(1))
        except Exception as e: print(f"{a}: its newest version was not read ({str(e)[:80]})")
    return out

def resolve(out, root=ROOT, top=None, today="", image=""):
    """Write what would be the newest: the newest Python every package has a wheel for, its lock, this machine's image, the actions' newest majors. SystemExit when no Python fits."""
    here = current(root); low = int(here["python"].split(".")[1]); top = int(top or sys.version_info[1]); why = ""
    if not image: image = "ubuntu-" + re.search(r'VERSION_ID="?([\d.]+)', _read("/etc/os-release")).group(1)
    for n in range(max(top, low), low - 1, -1):
        ok, text = lock_for(f"3.{n}", root, today)
        if not ok: why = text; print(f"Python 3.{n}: not every package has a wheel yet"); continue
        os.makedirs(out, exist_ok=True); m = {"image": image, "python": f"3.{n}", "actions": _newest_actions(sorted(here["actions"]))}
        with open(os.path.join(out, LOCK), "w", encoding="utf-8", newline="\n") as f: f.write(text)
        with open(os.path.join(out, "move.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(m, f)
        return m
    raise SystemExit("no Python fits all our packages: " + why[-300:])

# ------------------------------------------------------------------ the offer's job (main's own code, the packages in use)
def _api(method, path, body=None):
    import requests
    from whatifs.builds import API, _h, FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.request(method, f"{API}/repos/{os.environ['GH_REPO']}/{path}", headers=_h(), json=body, timeout=60)
    if r.status_code >= 300: raise RuntimeError(f"GitHub said {r.status_code} to {method} {path.split('?')[0]}: {r.text[:120]}")
    return r.json()

def _runs(): return sorted(_api("GET", f"actions/workflows/{TRIAL}/runs?branch=main&per_page=20").get("workflow_runs") or [], key=lambda r: str(r.get("created_at") or ""), reverse=True)

def last_run():
    """The newest run of the trial, or {}."""
    return (_runs() or [{}])[0]

def _green_last_month(now):
    before = (now.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    return next((r.get("conclusion") == "success" for r in _runs() if str(r.get("created_at") or "").startswith(before)), False)

def _checked(out, here, root):
    """(move, lock text) of the trial's answer, or ValueError: only a newer image, Python and action by their exact forms, and a lock of exact versions that holds all we need."""
    text = _read(out, LOCK); lock = read_lock(text); m = json.loads(_read(out, "move.json")); miss = [n for n in needs(root) if n not in lock]
    if miss: raise ValueError("the lock misses " + ", ".join(miss[:4]))
    nums = lambda s: [int(x) for x in re.findall(r"\d+", s)]
    for k, form in (("image", r"ubuntu-\d\d\.04"), ("python", r"3\.\d+")):
        if not re.fullmatch(form, str(m.get(k))) or nums(m[k]) < nums(here[k]): raise ValueError(f"{k} {str(m.get(k))[:40]!r}")
    m["actions"] = {a: int(v) for a, v in (m.get("actions") or {}).items() if a in here["actions"] and int(v) > here["actions"][a]}
    return m, text

def moved(root, here, m, text, actions=False):
    """{file: its new text}: every job on the newer image and Python, the new lock, and the actions' newest majors when `actions`. A 1-core job keeps its image (it has one name only)."""
    out = {}
    for f, t in _workflows(root).items():
        n = t.replace(f"runs-on: {here['image']}\n", f"runs-on: {m['image']}\n").replace(f'python-version: "{here["python"]}"', f'python-version: "{m["python"]}"')
        for a, v in (m["actions"] if actions else {}).items(): n = re.sub(rf"uses: {re.escape(a)}@v\d+", f"uses: {a}@v{v}", n)
        if n != t: out[f] = n
    if read_lock(text) != read_lock(_read(root, LOCK)):
        p = WF.replace(os.sep, "/") + "/pipeline.yml"; stamp = "# packages.lock: " + text.splitlines()[0][7:17]      # the tick's kept packages go by this file's hash: a new lock renews them once
        out[LOCK] = text; out[p] = re.sub(r"\n# packages\.lock: .*\n$", "\n", out.get(p) or _read(root, p)).rstrip("\n") + "\n" + stamp + "\n"
    return out

def propose(br, title, body, entries, main=""):
    """One pull request onto main made through GitHub's own data calls (nothing is checked out, Rs 0), with its Checks started. `entries`: the files as git/trees takes them. Returns its number."""
    from whatifs import builds as BLD
    main = main or _api("GET", "git/ref/heads/main")["object"]["sha"]
    tree = _api("POST", "git/trees", {"base_tree": _api("GET", f"git/commits/{main}")["tree"]["sha"], "tree": entries})["sha"]
    sha = _api("POST", "git/commits", {"message": title, "tree": tree, "parents": [main]})["sha"]; _api("POST", "git/refs", {"ref": "refs/heads/" + br, "sha": sha})
    pr = _api("POST", "pulls", {"title": title, "head": br, "base": "main", "body": body})["number"]; BLD.dispatch("checks.yml", {}, ref=br); return pr

def offer(out, root=ROOT, now=None):
    """The trial was green. Green last month too, or an end date nearer than SOON_DAYS = ONE pull request with the move, its checks started, one card (his Merge); else nothing.
    Returns {"pr", "why"}."""
    from whatifs import core, builds as BLD, drift as DR
    now = now or core.now_utc(); no = lambda why: core.log("the machine's newest parts: " + why) or {"pr": "", "why": why}
    if not core.S("NEWEST_ON", bool): return no("switched off (NEWEST_ON)")
    here = current(root)
    try: m, text = _checked(out, here, root)
    except (ValueError, KeyError, TypeError, OSError) as e: return no(f"the trial's answer was refused: {str(e)[:120]}")
    try: dates = DR.machine_ends()
    except Exception as e: dates = {}; print(f"the end dates were not read ({core.scrub(e)[:100]}): two green months are enough")
    ends = {k: d for k, d in dates.items() if d and (dt.date.fromisoformat(d) - now.date()).days < SOON_DAYS}
    files = moved(root, here, m, text, actions=any(k.startswith("Node") for k in ends))
    if not files: return no("nothing newer")
    if any(str((p.get("head") or {}).get("ref") or "").startswith("claude/newest-") for p in _api("GET", "pulls?state=open&per_page=100")): return no("an offer is open already")
    if not ends and not _green_last_month(now): return no("green for the first month: noted")
    why = "They passed the free rehearsal two months in a row." if not ends else "They passed the free rehearsal, and " + ", ".join(f"{k} is supported only until {d}" for k, d in ends.items()) + "."
    br = f"claude/newest-{now:%Y-%m-%d-%H%M}"; title = f"The machine's newest parts: {m['image']}, Python {m['python']}, packages of {now:%d %b %Y}"
    was, new = read_lock(_read(root, LOCK)), read_lock(text); diff = [f"- {n} {was.get(n, 'new')} -> {v}" for n, v in new.items() if was.get(n) != v]
    try:
        pr = propose(br, title, f"{why}\n\nImage {here['image']} -> {m['image']}, Python {here['python']} -> {m['python']}. Cost: Rs 0. "
                                    "To undo: revert this pull request (the old lock comes back with it). To stop these offers: cell NEWEST_ON FALSE.\n\n" + "\n".join(diff[:80]), [{"path": f, "mode": "100644", "type": "blob", "content": t} for f, t in files.items()])
    except RuntimeError as e:          # its key may not change workflow files: said once a year, never tried in silence for years
        from whatifs import notify as NT
        key = f"newest|refused|{now:%Y}"
        if not NT.told(key): NT.send("platform_change", f"The newest image, Python and packages passed their test, but GitHub did not let the pipeline make the change ({core.scrub(e)[:140]}). Nothing changed, and the videos go on as they are. "
                "The key GH_MERGE_TOKEN needs Contents, Pull requests and Workflows on \"write\".", [("OK", "OK")], tier="now", urgent=False, default="it stays as it is", expires_h=168, dedupe_key=key)
        return no(f"GitHub refused the offer: {core.scrub(e)[:120]}")
    BLD.build_ready(pr, "the newest image, Python and packages", br, note=why + " Nothing changes until you tap.")
    return {"pr": pr, "why": why}

def main(a):
    if a[:1] == ["resolve"]:
        m = resolve(a[1]); print(json.dumps(m))
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f: f.write(f"python={m['python']}\n")
    elif a[:1] == ["offer"]: print(json.dumps(offer(a[1])))
    elif a[:1] == ["lock"]:
        ok, t = lock_for(current()["python"])
        if not ok: raise SystemExit(t[-400:])
        with open(os.path.join(ROOT, LOCK), "w", encoding="utf-8", newline="\n") as f: f.write(t)
    else: raise SystemExit("newest.py resolve <folder> | offer <folder> | lock")

if __name__ == "__main__": main(sys.argv[1:])

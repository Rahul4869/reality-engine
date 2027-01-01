"""THE EXACT VERSIONS EVERY MACHINE INSTALLS (constraints.txt), made on a fresh machine and proven by listening there. See docs/CURRENT/SYSTEM.md.
    python tools/lock.py make OUT        everything requirements.txt and the workflows name, and all it pulls in, as pip chooses it today: OUT/constraints.txt, and OUT/images.json for the rented machines
    python tools/lock.py hear WAV        what the pipeline's own speech reader hears in a file; exit 1 when it hears nothing
    python tools/lock.py speak WAV       two seconds of speech by the pipeline's own voice model (the spoken test file)
It changes nothing in the repository by itself. Python's standard library only, so that it runs before anything is installed."""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "constraints.txt"
CPU = "https://download.pytorch.org/whl/cpu"
CLIENT = "modal"      # lives in a folder of its own on the machines, under the same file
SAID = "The old clock strikes seven in the morning."
SPEC = re.compile(r'"([A-Za-z0-9_.\-]+)((?:[<>=!~]=?[^"]*)?)"')
plain = lambda name: re.sub(r"[-_.]+", "-", name).lower()


def lines():
    """[(workflow, the words of one pip install)] of every workflow, comments left out."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")) + glob.glob(os.path.join(ROOT, ".github", "actions", "*", "action.yml"))):
        for l in open(f, encoding="utf-8").read().splitlines():
            if l.lstrip().startswith("#"): continue
            out += [(os.path.basename(f), m.strip()) for m in re.findall(r"""pip"?'? install\b((?:"[^"]*"|'[^']*'|[^&;|#"'])*)""", l)]
    return out


def named():
    """{a library: the bounds we give it} from requirements.txt, tools/judge_requirements.txt and every quoted word of a workflow's pip line."""
    got = {}
    for f in ("requirements.txt", os.path.join("tools", "judge_requirements.txt")):
        for l in open(os.path.join(ROOT, f), encoding="utf-8").read().splitlines():
            m = re.match(r"([A-Za-z0-9_.\-]+)(.*)", l.split("#", 1)[0].strip())
            if m: got.setdefault(plain(m[1]), set()).update(x.strip() for x in m[2].split(",") if x.strip())
    for _f, l in lines():
        for name, spec in SPEC.findall(l): got.setdefault(plain(name), set()).update(x.strip() for x in spec.split(",") if x.strip())
        for w in re.sub(r'"[^"]*"|-r \S+|-c \S+|--\S+ (?:https?://\S+|:all:)', "", l).split():
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.\-]*", w): got.setdefault(plain(w), set())
    return got


def kept(text=None):
    """{a library: its exact version} of constraints.txt."""
    text = open(os.path.join(ROOT, FILE), encoding="utf-8").read() if text is None else text
    return {plain(m[1]): m[2] for l in text.splitlines() if (m := re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", l))}


def images():
    """{a rented machine's image: (its Python, the libraries named for it)} read from the code."""
    out = {}
    for f in ("cloud_motion", "cloud_pictures", "cloud_paint"):
        text = open(os.path.join(ROOT, "whatifs", f + ".py"), encoding="utf-8").read(); text = text[text.index("modal.App("):]
        for n, m in enumerate(re.finditer(r'debian_slim\(python_version="([\d.]+)"\)((?:(?!debian_slim|@app).)*?)\.pip_install\(([^()]*)\)', text, re.S)): out[f"{f}{n}"] = (m[1], [a + b for a, b in SPEC.findall(m[3])])
    return out


def _run(*a, **k): print("$", " ".join(a)[:300], flush=True); return subprocess.run(list(a), check=True, text=True, **k)


def _room(at, python=sys.executable): _run(python, "-m", "venv", at); return os.path.join(at, "bin", "python")


def _freeze(py):
    got = {}
    for l in _run(py, "-m", "pip", "freeze", "--all", stdout=subprocess.PIPE).stdout.splitlines():
        if m := re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", l): got[plain(m[1])] = m[2].split("+")[0]
        else: print("not by its number:", l, flush=True)
    got.pop("pip", None); return got


def make(out):
    """Installs as a film's machine does, in a room of its own, and writes down what came. The client of the rented machines goes into a second room under the same versions."""
    os.makedirs(out, exist_ok=True); all_ = named(); spec = lambda n: n + ",".join(sorted(all_[n])); tmp = os.environ.get("RUNNER_TEMP") or out; py = _room(os.path.join(tmp, "film"))
    _run(py, "-m", "pip", "install", "-q", spec("torch"), "--index-url", CPU)
    _run(py, "-m", "pip", "install", "-q", "--prefer-binary", "-r", os.path.join(ROOT, "requirements.txt"), *[spec(n) for n in sorted(all_) if n not in ("torch", CLIENT)])
    got = _freeze(py); first = os.path.join(out, "film_only.txt"); _write(first, got)
    two = _room(os.path.join(tmp, "client")); _run(two, "-m", "pip", "install", "-q", spec(CLIENT), "-c", first); more = _freeze(two)
    if bad := {n: (got[n], v) for n, v in more.items() if n in got and got[n] != v and n != "setuptools"}: sys.exit(f"the client wants other versions: {bad}")
    got = {**more, **got}; _write(os.path.join(out, FILE), got)
    print(f"{len(got)} libraries; {len([n for n in got if n not in all_])} of them nobody had named", flush=True); _images(out); return py


def _images(out):
    got = {}
    for name, (v, want) in images().items():
        py = next((p for p in [*glob.glob(os.path.join(os.environ.get("RUNNER_TOOL_CACHE", "/none"), "Python", v + ".*", "x64", "bin", "python")), "/usr/bin/python" + v] if os.path.exists(p)), None)
        if not py: print(f"no Python {v} here for {name}", flush=True); continue
        at = os.path.join(out, name + ".report"); _run(py, "-m", "pip", "install", "-q", "--dry-run", "--ignore-installed", "--break-system-packages", "--only-binary", ":all:", "--report", at, *want)
        got[name] = {"python": v, "versions": {plain(x["metadata"]["name"]): x["metadata"]["version"] for x in json.load(open(at, encoding="utf-8"))["install"]}}; os.remove(at)
    with open(os.path.join(out, "images.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(got, f, indent=1, sort_keys=True)


def _write(path, got):
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write("# The exact version of everything our machines install, direct or pulled in (Python 3.11). Made by tools/lock.py make on a fresh machine; never by hand.\n" + "".join(f"{n}=={got[n]}\n" for n in sorted(got)))


def hear(wav):
    sys.path.insert(0, ROOT); from whatifs import voiceheard as VH
    words = " ".join(w for _a, _b, w in VH._whisper_words(wav) or []); print("heard:", words or "NOTHING", flush=True); return 0 if words else 1


def speak(wav):
    import numpy as np, soundfile as sf; from kokoro import KPipeline
    x = np.concatenate([np.asarray(a) for _g, _p, a in KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")(SAID, voice="am_michael")]); n = int(len(x) * 16000 / 24000)
    sf.write(wav, np.interp(np.arange(n) * 1.5, np.arange(len(x)), x), 16000, subtype="PCM_16"); print("spoken:", round(n / 16000, 2), "s", flush=True)


if __name__ == "__main__":
    do, at = (sys.argv[1:] + ["", ""])[:2]
    if do == "make": make(at)
    elif do == "hear": sys.exit(hear(at))
    elif do == "speak": speak(at)
    else: sys.exit(__doc__)

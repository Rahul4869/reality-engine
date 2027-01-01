"""OUR OWN MOVEMENT (cell OWN_MOVE_ON, maker "own" of the cell MOVERS): a painted scene is cut apart, joined at neck, shoulder, elbow and hip, and moved by our own program, for no money. See docs/CURRENT/SYSTEM.md."""
# What it can: one person's face changes on the word and one limb does one deed; the others breathe and answer; water, lamps, magic light and hanging things live; the camera has true depth. What it never does:
# a body that walks, throws, falls or turns round, two bodies that handle each other, a hand that grips anew. Any doubt is a no, and the scene goes to the next maker of the list.
# THE WAY. can() reads the order's own words and costs nothing. make() asks the cheap eye ONE question a painting (ownmotion/ask.py: who is where, in numbers), ownmotion/find.py checks every number, and the
# scenes that pass are drawn by .github/workflows/ownmove.yml, MACHINES machines side by side, each scene kept in Drive the moment it is done. The film's own job waits for them as long as it can afford; what is
# not home by then goes to the next maker, and a later visit finds it. ownmotion/auto.py looks at its own pictures beside the painting and refuses what has lost its beauty.
# THE SOUND OF ITS SCENES (two listeners, 1 Jan 2027; for whoever lays the sound): the second of a deed that lands with a knock is given by lands(p). A blow there is as loud as the voice, never louder, and has body between 120 and
# 400 Hz, because a phone plays nothing deeper: a thud made of deep bass alone was noticed by nobody. Water that is hit has a full splash over the blow, not a hollow knock. Under a voice that goes on over a still
# place lies always the place itself (wind, sea, wood, a room), never silence. What stands nearest is heard: planks, ropes, chains, cloth. No comic spring, whistle or boing on a great or serious deed.
from __future__ import annotations
import hashlib, json, os, re, subprocess, sys, time

from whatifs.core import S, WORK, log, scrub

ENGINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ownmotion")
MACHINES = 4                       # ownmove.yml's machines
LEAST_S, MOST_S = 2.5, 8.0         # shorter is over before a face has changed; longer holds one painting too long
KEEP_MIN, POLL_S = 35, 30          # what the film's job must still have after the wait: the next makers are asked then, and the film is drawn
AT_ONCE, ONE_MOST_S = 4, 1500     # so many scenes one machine cuts and draws side by side; and where a drawing is hanging
SHEET = 4                          # so many paintings in one question
ASK_INR = 1.0                      # what one painting costs in it, about, at the prices of 1 Jan 2027 (USD 1.50 in, 7.50 out a million): 1,700 in and some 800 out, most of them the numbers themselves
UPRIGHT = False                    # upright paintings (the phone's): drawn by the same program, but no Short gets them before the blind look that judged the wide ones has passed upright ones too
SHORT_LEAST = 0.85                 # paintalive.MOVING_LEAST: a Short of which less moves does not go out
SYSTEM = "You measure paintings for an animation program. You answer with exact numbers, as JSON only."
# The models that find and fill, each free for a channel that earns: code and weights Apache-2.0 (SAM 2.1, LaMa, Depth Anything V2 in its size Small) and BSD-3 (Real-ESRGAN), read on their makers' pages 1 Jan 2027.
_HF = "https://huggingface.co/{}/resolve/{}/{}".format
_SAM, _DEP = ("facebook/sam2.1-hiera-large", "665f8e2ad61cf5f53d65644ff27c8ee525124610"), ("depth-anything/Depth-Anything-V2-Small-hf", "5426e4f0f36572d16453bbda7a8389317b1bef99")
WEIGHTS = [{"name": "own_sam21_large.safetensors", "as": "sam/model.safetensors", "from": _HF(*_SAM, "model.safetensors"), "sha256": "dc407dce21301fd94abb395c5099b4f2c455fdc8a8f261ac3d0ea6d4cd197230"},
           {"name": "own_sam21_config.json", "as": "sam/config.json", "from": _HF(*_SAM, "config.json"), "sha256": "00446988cf4d617118d2d347eabe2c46aebed744628facdd540508be30b69ec3"},
           {"name": "own_sam21_pre.json", "as": "sam/preprocessor_config.json", "from": _HF(*_SAM, "preprocessor_config.json"), "sha256": "6ebf229ee259368ce4a8d4f2fe893a72b053023710853e257253939e601f583d"},
           {"name": "own_sam21_proc.json", "as": "sam/processor_config.json", "from": _HF(*_SAM, "processor_config.json"), "sha256": "f8a68e865cfad115c1c2763f3d93eca7b1c622da06da2a9273eb437fb2389b6d"},
           {"name": "own_depth_small.safetensors", "as": "depth/model.safetensors", "from": _HF(*_DEP, "model.safetensors"), "sha256": "3152477ce0d8d6978d76b995120de97cb5b928701fd0f817769f59e249a16b70"},
           {"name": "own_depth_config.json", "as": "depth/config.json", "from": _HF(*_DEP, "config.json"), "sha256": "c56698d3643dde1f83ea2212759e6b31a22b8f827246a36dd007ee8a22b3ff75"},
           {"name": "own_depth_pre.json", "as": "depth/preprocessor_config.json", "from": _HF(*_DEP, "preprocessor_config.json"), "sha256": "d41175c0d889477ca8fc67191e540faef14baf6275157b3fdecf78469e6bbf84"},
           {"name": "own_lama.pt", "as": "big-lama.pt", "from": "https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt", "sha256": "7ba7aa7ac37a4d41fdbbeba3a2af7ead18058552997e3a3cd1a3b2210c9e6b4c"},
           {"name": "own_esr.pth", "as": "esr.pth", "from": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth", "sha256": "b8a8376811077954d82ca3fcf476f1ac3da3e8a68a4f4d71363008000a18b75d"}]
# the deed's first words -> the tested movement that carries it (ask.KINDS); the eye has the last word
MOVES = [(re.compile(t, re.I), k) for t, k in (
    (r"\b(?:laughs?|laughing|chuckles?|giggles?)\b", "laugh"), (r"\b(?:sobs?|cries|crying|weeps?)\b", "sob"), (r"\bnods?\b", "nod"), (r"\bshakes? (?:the|his|her|its) head\b", "shake_head"),
    (r"\b(?:begs?|pleads?|offers?|explains?|holds? out (?:a|the|one|his|her) (?:open )?(?:hand|palm))\b", "plead"), (r"\b(?:chews?|munch\w*|eats?)\b", "chew"),
    (r"\b(?:raises?|lifts?|points?|pumps?) (?:up )?(?:a |the |one |his |her |its )?(?:\w+ )?(?:arm|hand|fist|finger|glove)\b|\bpoints?\b", "raise_hand"), (r"\blowers? (?:a |the |one |his |her |its )?(?:\w+ )?(?:arm|hand|fist|glove)\b", "lower_hand"),
    (r"\bswings?\b.{0,60}\b(?:arm|hand|rope|bar)\b", "swing"), (r"\b(?:draws?|pulls?|gathers?|holds?) (?:\w+ ){1,4}closer\b", "draw_close"),
    (r"\b(?:says?|shouts?|speaks?|talks?|calls?|whispers?|yells?|screams?|asks?|answers?|sings?)\b", "talk"), (r"\b(?:leans?|bends?|bows?) (?:back|away)\b|\brecoils?\b", "lean_back"), (r"\b(?:leans?|bends?|bows?)\b", "lean_in"),
    (r"\b(?:straightens?|rises?|squares?|(?:lifts?|pushes) (?:the|his|her) (?:chin|chest|shoulders?))\b", "rise"), (r"\b(?:sinks?|slumps?|sags?)\b", "sink"), (r"\b(?:strains?|trembles?|shivers?|braces?|holds? (?:on|firm|fast|still)|grips?)\b", "hold"),
    (r"\b(?:looks?|stares?|glances?|watch\w*|turns? (?:the |his |her |its )?(?:head|eyes|face)|eyes? (?:widen|narrow|open)\w*|blinks?|frowns?|smiles?|grins?|smirks?|listens?|sees?|notices?|gasps?|breathes?|peers?|squints?|glares?|freez\w+|presses|clench\w+|narrow\w*|raises? (?:the|his|her) eyes?|eyebrows?|eyelids?|(?:shuts?|opens?|lowers?|lifts?|raises?) (?:the|his|her|their) (?:\w+ )?(?:eyes?|head|chin|mouth))\b", "look"),
    (r"\b(?:glass|aim|scope|telescope|spyglass|rifle)\b.{0,40}\b(?:slides?|swings?|drifts?|moves?|turns?|glides?|creeps?)\b|\bdrags? (?:his|her|the) aim\b", "aim"), (r"\b(?:slides?|glides?|drifts?|floats?|rolls?|creeps?|sails?|rushes|roars|shoots)\b", "glide"))]
# what the eye would refuse anyway, so that no question is paid for it: a hand that changes what it holds, a body that goes
MORE_NO = re.compile(r"\b(?:rolls?|lunges?|yanks?|rips?|heaves?|hauls?|hammers?|rams?|ties|buckles|tightens?|skids?|ducks?|hops?|kneels?|thumps?|slams?|crash\w*|surges?|dives?|bumps?|slews?|flings?|fl(?:y|ies) (?:back|off|up)|hangs? up|shakes? the|sets (?:a|his|her|it)|pulls? (?:a|the|his|her|it)|pushes? (?:the|one|on|it)|steps?|stepping|folds? (?:his|her|the)|slips?|clos(?:es|ing) (?:round|around)|tears?|wraps?|wip(?:es|ing)|cuts?|folds|digs?|squats?|crouches|kneels? down|swerv\w+|shoves?|scoops?|unfolds?|flips?|pours?|opens? (?:the|a) (?:door|box|bag|lid)|puts?|picks?|lays?|sets? down|takes? (?:hold|off|out|up)|lets? go|rises? (?:half|to|over|off))\b", re.I)


def on():
    try: return bool(S("OWN_MOVE_ON", bool))
    except Exception: return False


def _cell(name, low, high, other):
    try: return max(low, min(high, int(float(S(name)))))
    except (TypeError, ValueError, KeyError): return other


def scenes_most(): return _cell("OWN_MOVE_SCENES", 0, 200, 120)
def ask_most(): return _cell("OWN_MOVE_ASK_INR", 0, 200, 30)
def wait_most(): return _cell("OWN_MOVE_WAIT_MIN", 0, 50, 40)


def _engine():
    """ask.py and find.py stand beside the drawing program and know nothing of the pipeline."""
    if ENGINE not in sys.path: sys.path.append(ENGINE)
    import ask, find
    return ask, find


def deed(j):
    """What happens next in this scene, as it is told to the machine: what was seen in the finished painting first (lookfirst), else the order's own sentence."""
    _a, F = _engine(); seen = j.get("seen") or {}
    return str(seen.get("deed") or "") or F.deed_words(str(j.get("words") or ""))


def seconds(j): return float(j.get("for") or j.get("secs") or 0)


def view(j):
    """The units in which this scene is measured and drawn: 1280 x 720, or 720 x 1280 for the phone's upright one."""
    a, _f = _engine(); return a.UP if float(j.get("h") or 0) > float(j.get("w") or 1) else a.WIDE


def can(j):
    """The name of the tested movement that carries this scene's deed, or "". It reads words only and costs nothing: it keeps away what surely is no scene for us.
    The eye in make() decides the rest (ask.py: a wrong yes is worse than a no); an answer of it that is already there is checked here."""
    if not on() or not LEAST_S <= seconds(j) <= MOST_S or not UPRIGHT and float(j.get("h") or 0) > float(j.get("w") or 1): return ""
    _a, F = _engine(); t = deed(j); seen = j.get("seen") or {}
    if not t.strip(): return ""
    if sum(bool(x.get("near")) for x in seen.get("people") or []) > 5: return ""
    k = next((k for rx, k in MOVES if rx.search(t)), "still")      # no body's verb at all: a face, a light, a thing at rest; the eye says which
    m = F.NEVER.search(F.plain(t)) or MORE_NO.search(F.plain(t))
    if m and not (k == "draw_close" and re.match(r"hug|embrac|pull", m[0], re.I) or k == "glide" and re.match(r"roll|plung|tears|spin|whirl|climb|bump", m[0], re.I) or k == "aim" and m[0].lower().startswith("drag")): return ""
    if k == "glide" and re.search(r"\b(?:legs?|feet|arms?|hands?|fingers?|back|chin)\b", t, re.I): return ""      # somebody slides, not a thing
    if k and isinstance(j.get("eye"), dict): k = F.check(json.loads(json.dumps(j["eye"])), t, view(j))[0]
    return k


def share(jobs):
    """How much of these scenes our own movement may make, by their words: 0.0 to 1.0. Nothing is asked and nothing is paid; the eye and the cutting refuse some of them later."""
    return sum(bool(can(j)) for j in jobs) / len(jobs) if jobs else 0.0


# ------------------------------------------------------------------ the scene as it is handed over
def _code():
    """The mark of the program that draws: another program draws anew."""
    h = hashlib.sha256()
    for n in sorted(os.listdir(ENGINE)):
        if n.endswith((".py", ".sh")):
            with open(os.path.join(ENGINE, n), "rb") as f: h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def name_of(j):
    """One scene by its painting, its deed, its seconds and the program: the same four give the same file, and nothing is drawn or asked twice."""
    with open(j["first"], "rb") as f: pic = f.read()
    return "own_" + hashlib.sha256(pic + f"|{deed(j)}|{seconds(j):.3f}|{_code()}".encode()).hexdigest()[:14]


def _hand_over(j, n, d):
    """NAME.png (16 to 9, or 9 to 16) and NAME.json (words, seconds, seed) in the folder d, as the drawing program reads them."""
    import cv2
    a, _f = _engine(); im = a.frame(cv2.imread(j["first"]), view(j)); cv2.imwrite(os.path.join(d, n + ".png"), im)
    with open(os.path.join(d, n + ".json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"name": n, "words": deed(j), "seconds": round(seconds(j), 3), "seed": int(n[4:11], 16)}, f)
    return im


def _asked(lot, p, ask=None):
    """The eye's answers about a few paintings in ONE question, each checked on its own: [(answer, "") or (None, why not)]. lot = [(job, its painting)]. Each painting goes as a picture of its own, so that none is made smaller;
    the long rules are paid for once. Seven paintings asked four and three at a time were answered as well as one by one (1 Jan 2027)."""
    import base64, cv2
    from whatifs import paintalive as PA
    a, F = _engine(); pics, V = [], view(lot[0][0])      # one film's or one Short's: all of one shape
    for _j, im in lot: ok, b = cv2.imencode(".png", cv2.resize(im, V, interpolation=cv2.INTER_CUBIC if im.shape[1] < V[0] else cv2.INTER_AREA)); pics.append(("image/png", base64.b64encode(b.tobytes()).decode()))
    got = (ask or PA._ask_one)(SYSTEM, a.many([deed(j) for j, _im in lot], V), pics, p["id"]); rows = got.get("pictures") if isinstance(got, dict) else None; out = []
    for k, (j, _im) in enumerate(lot):
        mine = [e for e in rows or [] if isinstance(e, dict) and e.get("picture") == k + 1]
        if len(mine) != 1: out.append((None, "the painting was not read")); continue
        try: name, why = F.check(json.loads(json.dumps(mine[0])), deed(j), V)
        except Exception as e: name, why = "", f"the answer could not be used ({type(e).__name__})"
        out.append((mine[0], "") if name else (None, why))
    return out


# ------------------------------------------------------------------ the film's side
def make(jobs, p, wd, ask=None, start=None, sleep=time.sleep, clock=time.time):
    """{scene key: [its clip]} for every scene our own program could move and bring home in time. Never raises for a scene; what is missing goes to the next maker."""
    from whatifs import builds as BLD, setfilm as SF, shorts2 as SH
    if not on(): return {}
    d = os.path.join(wd, "own"); os.makedirs(d, exist_ok=True); rows = SF._rows(p); names, todo, no, want, earlier = {}, [], {}, [], None
    for j in sorted((j for j in jobs if can(j)), key=lambda j: can(j) == "still")[:scenes_most()]:      # whose deed is named goes first
        try:
            n = name_of(j); note = json.loads((rows.get(n) or {}).get("json") or "{}")
            if note.get("refused"): no[j["key"]] = note["refused"]; continue
            names[j["key"]] = n
            if note.get("file"): continue      # drawn at an earlier visit
            if earlier is None: earlier = set(SF._back(p, wd, "own_ask") and os.listdir(d)) if "own_ask" in rows else set()
            im = _hand_over(j, n, d)
            if n + ".eye.json" in earlier: todo.append(n); continue      # asked at an earlier visit whose machines did not come to it
            if (len(want) + 1) * ASK_INR > ask_most(): names.pop(j["key"]); continue
            want.append((j, im))
        except Exception as e: names.pop(j["key"], None); log(f"a scene of {p['id']} was not handed to our own movement ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    for at in range(0, len(want), SHEET):
        lot = want[at:at + SHEET]
        try: answers = _asked(lot, p, ask)
        except Exception as e: answers = [(None, f"the eye did not answer ({type(e).__name__})")] * len(lot)
        for (j, _im), (eye, why) in zip(lot, answers):
            n = names[j["key"]]
            if eye is None: names.pop(j["key"]); no[j["key"]] = why; continue
            with open(os.path.join(d, n + ".eye.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(eye, f)
            todo.append(n)
    if todo:
        try:
            SF._store(p, "own_ask", wd, [f"own/{n}{x}" for n in todo for x in (".png", ".json", ".eye.json")], {"names": todo})
            if not (start or (lambda: BLD.dispatch("ownmove.yml", {"film": p["id"]})))(): raise RuntimeError("its machines did not start")
        except Exception as e: log(f"our own movement of {p['id']} could not begin ({scrub(e)[:100]}): its {len(todo)} scenes go to the next maker", "WARN", p["id"]); names = {k: n for k, n in names.items() if n not in todo}; todo = []
    t0 = clock(); open_ = set(todo)
    while open_:
        rows = SF._rows(p); open_ -= set(rows); left = SH.time_left_min()
        if not open_ or clock() - t0 > wait_most() * 60 or (left is not None and left < KEEP_MIN): break
        sleep(POLL_S)
    out = {}
    for key, n in names.items():
        try:
            note = json.loads((rows.get(n) or {}).get("json") or "{}")
            if note.get("refused"): no[key] = note["refused"]
            if not note.get("file"): continue
            SF._back(p, wd, n); f = os.path.join(wd, "own", note["file"])
            if os.path.isfile(f):
                out[key] = [f]
                if note.get("lands") is not None: p.setdefault("own_lands", {})[key] = note["lands"]
        except Exception as e: log(f"a moved scene of {p['id']} did not come home ({type(e).__name__})", "WARN", p["id"])
    log(f"our own movement of {p['id']}: {len(out)} scenes moved, {len(no)} refused, {len(open_)} not home in time", "INFO", p["id"]); return out


def lands(p):
    """{scene key: the second, counted from the clip's first picture, at which its deed lands}: for the step that lays the sound. Only clips of ours with a deed that lands with a knock (find.blow), never a soft one; the key is the one under which the film keeps the scene's clip."""
    return {k: float(t) for k, t in (p.get("own_lands") or {}).items()}


# ------------------------------------------------------------------ a machine's side
def shares(names, k):
    """Machine k's scenes: every one in turn, the same on every start."""
    return sorted(names)[k::MACHINES]


def _short(ep):
    """A Short whose scenes were handed over (its own record holds them), while the engine runs; None for anything else."""
    from whatifs import manage as MG, setfilm as SF
    return {"id": ep} if re.fullmatch(r"[A-Za-z0-9_-]{3,40}", str(ep or "")) and not MG.paused() and "own_ask" in SF._rows({"id": ep}) else None


def part(film, k, draw=None, now=None):
    """Machine k's share, each scene kept as it is done; what is kept is not drawn again. (ownmove.yml)"""
    from whatifs import setfilm as SF, stagejob as SJ
    from whatifs.core import now_utc
    p, why = SJ._film(film, now or now_utc())
    if not p: p = _short(film)
    if not p: log(f"own movement: nothing is drawn: {why}"); return {"ok": False, "why": why}
    wd = os.path.join(WORK, f"{p['id']}_own{k}"); os.makedirs(wd, exist_ok=True); names = (SF._back(p, wd, "own_ask").get("own_ask") or {}).get("names") or []; mine = [n for n in shares(names, k) if n not in SF._rows(p)]; made = 0
    w = weights() if mine and draw is None else ""; d = os.path.join(wd, "own")
    for at in range(0, len(mine), AT_ONCE):
        lot = [n for n in mine[at:at + AT_ONCE] if n not in SF._rows(p)]
        try:
            for n, rep in (draw or drawn)(d, lot, w) if lot else ():
                there = not rep.get("refused") and os.path.isfile(os.path.join(d, n + ".mp4")); made += there
                SF._store(p, n, wd, [f"own/{n}.mp4"] if there else [], {"file": n + ".mp4", "by": rep.get("movement"), "s": rep.get("draw_s"), "lands": rep.get("lands")} if there else {"refused": str(rep.get("refused") or "no clip came")[:160]})
        except Exception as e: log(f"own movement: a lot of {p['id']} was not finished ({type(e).__name__}: {scrub(e)[:120]})", "WARN", p["id"])
    bad = len([n for n in mine if n not in SF._rows(p)]); log(f"own movement: {p['id']} machine {k}: {made} scenes drawn, {bad} failed", "INFO", p["id"]); return {"ok": not bad, "made": made, "failed": bad}


def drawn(d, names, w, env=None):
    """These scenes cut by one process (the models are loaded once), then moved side by side, each in a process of its own: (name, its report), as each one is done. One that breaks brings nothing and is asked again."""
    import cv2
    h, b = (cv2.imread(os.path.join(d, names[0] + ".png"))).shape[:2]; wide = b >= h; size = "1920x1080" if wide else "1080x1920"
    e = {**os.environ, "OWN_WEIGHTS": w, "VIEW": "1280x720" if wide else "720x1280", "TEXW": "3344" if wide else "1882", "SIZE": size, "OUT": size, "SRC": os.path.join(d, "layers") + "/", **(env or {})}; run = lambda *a: [sys.executable, os.path.join(ENGINE, a[0]), d, *a[1:]]
    r = subprocess.run(run("cut.py", *names), env=e, capture_output=True, text=True, timeout=ONE_MOST_S)
    if r.returncode: raise RuntimeError(f"cut.py: {(r.stderr or '').strip().splitlines()[-1:]}")
    one = {**e, "NUMBA_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "CVT": "1"}; on_ = {n: subprocess.Popen(run("auto.py", n, os.path.join(d, n + ".mp4")), env=one, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for n in names}; t0 = time.time()
    while on_:
        for n, q in list(on_.items()):
            if q.poll() is None:
                if time.time() - t0 > ONE_MOST_S: q.kill(); q.wait(); on_.pop(n); log("own movement: a drawing hung and was stopped", "WARN")
                continue
            on_.pop(n); f = os.path.join(d, n + ".report.json")
            if q.returncode == 0 and os.path.isfile(f):
                with open(f, encoding="utf-8") as h: yield n, json.load(h)
            else: log("own movement: a drawing broke", "WARN")
        time.sleep(1)


# ------------------------------------------------------------------ the models' files: our own store first, each checked
def _right(path, w):
    if not os.path.isfile(path): return False
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest() == w["sha256"]


def _fetched(w, path):
    import requests
    with requests.get(w["from"], stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)


def weights(fetch=None):
    """The folder with every model file: what lies here, else from our own store, else once from its maker's page and then into the store. A file with another sum is never used. Raises when one cannot be had."""
    from whatifs import publish as PUB, storymask as SM
    home = os.path.join(WORK, "own_weights")
    for w in WEIGHTS:
        p = os.path.join(home, w["as"]); new = p + ".new"; os.makedirs(os.path.dirname(p), exist_ok=True)
        if _right(p, w): continue
        try: ids = SM._in_store(w["name"])
        except Exception as e: ids = None; log(f"the store was not asked for {w['name']} ({scrub(e)[:80]})", "WARN")
        for i in ids or []:
            try: PUB.drive_download(i, new)
            except Exception as e: log(f"{w['name']} did not come out of the store ({scrub(e)[:80]})", "WARN"); continue
            if _right(new, w): os.replace(new, p); break
            log(f"{w['name']} in the store has another sum: it is not used", "WARN")
        if _right(p, w): continue
        (fetch or _fetched)(w, new)
        if not _right(new, w): raise RuntimeError(f"{w['name']} at its maker's page is no longer the one we know: nothing is moved by us")
        os.replace(new, p)
        if ids is not None and not ids:
            try: PUB.drive_upload(p, w["name"])
            except Exception as e: log(f"{w['name']} was not put into the store ({scrub(e)[:80]}): it is fetched once more next time", "WARN")
    return home

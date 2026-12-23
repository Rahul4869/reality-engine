"""The run of a film the agent makes (D14): the questions before it, the agent's job without a posting key, the sealed way out of it, the door every finished film passes. See docs/CURRENT/SYSTEM.md."""
# FILM_AGENT (23 Dec 2026), PART K: calibrate.yml, modes filmagent and filmdoor. THREE jobs, each blind to what the others hold:
#   before  the Sheet, no agent: his lock, the machines' proof and stops, the month's money, the script looked up at a source. It hands on a word, a name and a number.
#   agent   the makers' two keys, no Sheet, no Drive, nothing that posts or tells: the loop (whatifs/filmagent.py) with the tools (whatifs/filmtools.py). seal: all it made, encrypted, on every ending.
#   door    the Sheet and Drive, no agent: books the money, asks EVERY gate, files the film privately. It publishes nothing. filmdoor = the same door for a film made elsewhere.
# WHY AN ENCRYPTED ARTIFACT and not the machines' volume: the key is made from a secret both jobs hold already (nobody sets a new one), it needs no third service at the moment of handing over, and it can be tested here.
# The logs are public: they carry gate names, codes, seconds and money, never a line of the film. The reasons stand in the Sheet (tab Specials, column checks).
import contextlib, hashlib, hmac, io, json, os, re, shutil, subprocess, sys, types, zipfile
from whatifs import core
from whatifs.core import S, iso, log, now_utc, scrub, store

TOPICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "film_topics.json")
CELLS = {"FILM_AGENT_ON": "TRUE", "FELT_FILM_USD": "4.0", "FELT_FORM_ON": "TRUE", "FELT_LONG_ON": "FALSE", "SHORT_FACTS_ON": "TRUE", "FREE_MOTION_ON": "TRUE"}      # on for this process alone (core.FORCED); his lock is never among them
HIS = ("ANTHROPIC_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")      # all the agent's job may hold
NOT_HIS = tuple(k for k in core._SECRET_ENVS if k not in HIS)
SEALED, MAGIC = "film.sealed", b"FILM1\n"
PACK_MOST = 3 << 30                      # bytes a package may unfold to
STATUS = "FILE_HELD (film_door)"         # the row of a film the door has seen: no road of the pipeline posts it, counts it or looks at it again
HANDED = ("FILM_AGENT_API_USD", "FILM_AGENT_MINUTES", "FILM_AGENT_CALLS", "FILM_AGENT_EFFORT", "FILM_AGENT_MODEL", "FILM_AGENT_EYE_MODEL", "FREE_MOTION_USD_MONTH", "FREE_MOTION_WAIT_MIN")      # what the job with the Sheet tells the agent's job of it: names of cells and their short values, no more
LOOKS_USD, LOOK_MOST_USD, CLIPS_KEEP_USD = 0.80, 0.03, 0.36    # the part of the API's stop kept for the looks at pictures (filmtools.seen, check; the loop does not count them), the most one of them costs, and what flags (check) leave for the looks before clips
HANDS = {"dear": ("opus", ""), "dear-medium": ("opus", "medium"), "cheap": ("sonnet", "high")}      # the form's input `hand`: which of Claude's families makes the film, and how hard it thinks ("" = the cell FILM_AGENT_EFFORT); the look at the joined draft stays with the dear one (FILM_AGENT_EYE_MODEL)
OWN = ("shell", "ledger", "save", "finish")      # the loop's own tools beside filmtools.TOOLS
AIM_INR = 750                             # what a finished Short may cost, everything in it: a number to look at, never a gate
PAID = ("facts", "stills", "stranger", "look", "film_judge")      # the gates that ask a model
CANNOT = "cannot judge"


class Shut(Exception): pass


def topic(name):
    with open(TOPICS, encoding="utf-8") as f: t = next((x for x in json.load(f) if x["id"] == name), None)
    if t: t["script"] = {k: t[k] for k in ("title", "premise", "place", "light", "last", "ordeal", "beats", "facts")}
    return t

def _wd(): d = os.path.join(core.WORK, "film"); os.makedirs(d, exist_ok=True); return d
def _known(facts): return " ".join(f"{f['claim']} ({f['source']})" if isinstance(f, dict) else str(f) for f in facts or [])
def _facts(sc, m, ep):
    """Its words looked up at a source; a look that found none is asked once more, of the other maker's search. A no is a no."""
    from whatifs import shortfacts as SF
    t = {"premise": m["premise"], "facts": _known(m.get("facts"))}; r = SF.look(sc, t, ep); return SF.look(sc, t, ep, role=SF.SECOND) if r["ok"] is None else r
def _hand(): return os.environ.get("FILM_HAND", "").strip() or "dear"
def _speaks(): return os.environ.get("FILM_VOICE", "").strip() in ("yes", "true")      # the form's input `voice`, which ships no
def _most(*keys, voice=False): from whatifs import costguard as CG, filmtools as FT; return sum(l["inr"] for l in CG.lines("film", seconds=FT.FILM_MOST_S if voice else None) if not keys or l["key"] in keys)

@contextlib.contextmanager
def _unsaid():
    """What the judges and the makers print of a film is not printed: this job's log is public. The whole of it still goes to the Sheet's Run_Log."""
    with contextlib.redirect_stdout(io.StringIO()): yield

# ------------------------------------------------------------------ before
def why_not(name, ep):
    """The code of the first question that is a no ('' = the film may begin). The one that costs money is the last."""
    from whatifs import governor as G, publicdoor as DOOR, takes as TK
    t = topic(name)
    if not t: return "topic"
    if _hand() not in HANDS or not all(_hands()): return "hand"
    if DOOR.felt_lock("D", t["script"]): return "his_lock"
    if TK.shut(ep, "FILM_AGENT_ON", S("FELT_FILM_USD", float)): return "machines"
    if G.production_room_inr() < _most(voice=_speaks()): return "money"
    if _facts(t["script"], t, ep)["ok"] is not True: return "facts"
    return "" if not _speaks() or _spoken(t, ep) else "voice"

def _hands():
    """(the model that makes the film, the model that looks at its joined draft), by their ids: the dear hand is the cell's or the newest of its family, the cheap one the newest of its own."""
    from whatifs import models as M
    dear = str(M.model(HANDS["dear"][0]) or ""); return str(M.model(HANDS["cheap"][0]) or "") if _hand() == "cheap" else str(S("FILM_AGENT_MODEL") or "").strip() or dear, str(S("FILM_AGENT_EYE_MODEL") or "").strip() or dear

def _spoken(t, ep):
    """The one take of a film that speaks, made after every other question has said yes; False = it could not be made, and no machine is asked."""
    from whatifs import filmtools as FT, filmvoice as FV
    try: FV.take(t, ep, FT.FILM_MOST_S - .5); return True
    except Exception as e: log(f"the film's voice was not made: {type(e).__name__}: {scrub(e)[:300]}", "WARN", ep, public="the film's voice was not made"); return False

def before(name):
    from whatifs import freemotion as FM, models as M
    ep = f"SHA{now_utc():%Y%m%d%H%M}"; cells, price, ids = {}, {}, {}
    with _unsaid():
        why = why_not(name, ep); used = 0.0 if why else FM.used_usd()
        if not why: hand, eye = _hands(); price = {m: M.prices(next((f for f in M.CLAUDE_FAMILIES if f in m), "opus"), m) for m in (hand, eye)}; cells = {k: str(S(k)).strip() for k in HANDED} | ({"FILM_AGENT_EFFORT": HANDS[_hand()][1]} if HANDS[_hand()][1] else {}) | {"FILM_AGENT_MODEL": hand, "FILM_AGENT_EYE_MODEL": eye}; ids = {f: str(M.model(f)) for f in M.CLAUDE_FAMILIES if M.model(f)}
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f: f.write("go=false\n" if why else f"go=true\nep={ep}\ncells={json.dumps(cells)}\nprice={json.dumps(price)}\nmodels={json.dumps(ids)}\n" + ("voice=true\n" if _speaks() else ""))
    print(f"NOT BEGUN: {why}. No film was asked for." if why else f"BEGIN: {ep}, the machines have used USD {used:.2f} this month"); return 1 if why else 0

# ------------------------------------------------------------------ the agent's job
def _handed():
    """What the job before read in the Sheet, as this process's own cells; a name that is not on the list is left where it is."""
    try: got = json.loads(os.environ.get("FILM_CELLS") or "{}"); price = {str(m): {k: float(v) for k, v in p.items()} for m, p in json.loads(os.environ.get("FILM_PRICE") or "{}").items()}
    except (ValueError, TypeError, AttributeError): return {}
    core.FORCED.update({k: str(got[k])[:60] for k in HANDED if str(got.get(k) or "").strip()}); return price

def _models_handed():
    """His Sheet's Claude models as this process's own list: its looks at pictures ask no provider's list, which may not come."""
    from whatifs import models as M
    try: ids = json.loads(os.environ.get("FILM_MODELS") or "{}"); names = {f: str(ids[f])[:60] for f in M.CLAUDE_FAMILIES if ids.get(f)}
    except (ValueError, TypeError, AttributeError): return
    if names: M._models = names      # held by this process alone: tab Models has its own three writers (tests/test_v12_drift.py)

def dearest(rows, n=5):
    """The dearest turns of the hand and what they were for: the tools it called in them, by name."""
    usd, did = {}, {}
    for x in rows or []:
        if x.get("tool") == "claude": usd[x["turn"]] = usd.get(x["turn"], 0.0) + (0.0 if x.get("eye") else float(x["usd"]))
        elif x.get("tool") != "runner": did.setdefault(x["turn"], []).append(str(x.get("tool")))
    return [{"turn": t, "usd": round(usd[t], 4), "for": "the start" if not t else ", ".join(dict.fromkeys(did.get(t) or ["no tool"]))} for t in sorted(usd, key=lambda t: (-usd[t], t))[:n]]

class _Trail:
    """Which clips were asked of the machines, and from which takes every later file was made: what of them stands in the last saved cut is what was kept."""
    def __init__(self, wd): self.wd, self.asked, self.clips, self.of = wd, 0, set(), {}
    def rel(self, x): return os.path.relpath(os.path.join(self.wd, str(x)), self.wd)
    def note(self, name, a, r):
        from whatifs import filmtools as FT
        outs = [self.rel(f) for f in r.get("files") or []]; ins = [self.rel(x) for v in a.values() for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) and "." in x]
        if name == "clips" and (outs or float(r.get("usd") or 0) > 0):      # a long move is as many clips as it has pieces
            parts = {self.rel(f): [self.rel(x) for x in xs] for f, xs in (r.get("parts") or {}).items()}; one = {x for f in outs for x in parts.get(f, [f])}; self.of.update(parts); self.clips |= one; self.asked += max(len(one), sum(1 + len(o.get("goes_on") or ()) for o in a.get("orders") or () if isinstance(o, dict)) * int(a.get("seeds") or 1))
        elif name != "clips": self.of.update({o: [i for i in ins if FT._stem(i) in o] or ins for o in outs})
    def kept(self, cuts):
        todo, seen = [self.rel(c["file"]) for c in cuts if isinstance(c, dict) and c.get("file")], set()
        while todo:
            f = todo.pop()
            if f not in seen: seen.add(f); todo += [] if f in self.clips else self.of.get(f, [])
        return len(seen & self.clips)

def _counted(tools, looks, trail):
    """The tools as the loop gets them: what their looks at pictures cost is counted in `looks`, clips are not asked when the looks could pass their share, and `trail` notes what was made of what."""
    def of(name, fn):
        def go(job, **a):
            if name == "check" and sum(looks) + LOOK_MOST_USD > LOOKS_USD - CLIPS_KEEP_USD: return {"ok": False, "usd": 0.0, "files": [], "note": "no more flags on pictures: what is left is kept for the look before each clip; look yourself"}
            if name == "clips" and sum(looks) + LOOK_MOST_USD * len(a.get("orders") or ()) > LOOKS_USD: return {"ok": False, "usd": 0.0, "files": [], "note": "the money for looks at pictures is used up: no more clips; mend by code, by an edit or by the cut"}
            r = fn(job, **a); looks.append(float((r or {}).get("api_usd") or 0)); trail.note(name, a, r or {}); return r
        return go
    return {n: dict(t, fn=of(n, t["fn"])) for n, t in tools.items()}

def _spent(wd):
    """What the loop counted after its last turn (agent_ledger.json), whatever happened to it then."""
    try: g = json.load(open(os.path.join(wd, "agent_ledger.json"), encoding="utf-8")); return {"api_usd": float(g["usd_api"]), "usd": float(g["usd_machine"]), "calls": int(g["calls"]), "minutes": float(g["minutes"])}
    except (OSError, ValueError, KeyError, TypeError): return {}

def agent(name):
    """The loop (whatifs/filmagent.py) with the script as data, the tools, and what the job before read in the Sheet. Its machines are let go here, whatever happened."""
    from whatifs import filmtools as FT, freemotion as FM, realsounds as RS
    lying = [k for k in NOT_HIS if os.environ.get(k)]; ep = os.environ.get("FILM_EP") or f"SHA{now_utc():%Y%m%d%H%M}"; t = topic(name)
    if lying: print(f"The agent is not started: {', '.join(lying)} lies in its job's environment."); return 1
    if not t: print("The agent is not started: the topic is not known."); return 1
    if os.environ.get("GITHUB_RUN_ATTEMPT", "1") not in ("", "1"): print("The agent is not started: this job was started over, on a count of money that is old - start the workflow anew."); return 1
    try: from whatifs import filmagent as FA
    except ImportError: print("The agent is not started: its loop (whatifs/filmagent.py) is not in this tree."); return 1
    voice = None
    if _speaks():
        from whatifs import filmvoice as FV
        try: voice = FV.given(os.path.realpath(_wd()))
        except (Shut, OSError, ValueError, KeyError, TypeError): print("The agent is not started: the voice of the job before did not come or did not open."); return 1
    core.quiet(t["script"]); core.FORCED["FREE_MOTION_PROOF"] = f"{iso()} pass read by the job before"; price = _handed(); _models_handed(); FA.PRICES.update(price)
    FA.SEAM = tuple(dict.fromkeys((*getattr(FA, "SEAM", ()), *FT.TOOLS)))      # the loop offers only the names it knows: here it is told every tool of the list
    core.FORCED["FILM_AGENT_API_USD"] = f"{S('FILM_AGENT_API_USD', float) - LOOKS_USD:g}"; looks = []; wd = os.path.realpath(_wd()); trail = _Trail(wd)
    said = {"premise": t["premise"], "title": t["title"], "facts": t["facts"], "lines": [], "cuts": [], "maker": "the agent", "voice": False, "hand": _hand(), "ep": ep, "film": "", "stop": "crash"}; job = types.SimpleNamespace(wd=wd, script=t["script"], topic=t["premise"], left_usd=S("FELT_FILM_USD", float), ep=ep, voice=voice)
    try:
        with _lines_hushed(): r = FA.run(job, _counted(FT.TOOLS, looks, trail))
        cut = r["saved"] if isinstance(r.get("saved"), dict) else {}
        said.update(film=r["film"] or "", stop=r["stop"], join=r["join"], calls=r["calls"], tokens_a_call=r.get("tokens_a_call"), usd_eye=r.get("usd_eye"), bill=r.get("bill") or {}, dearest=dearest(r.get("ledger")), minutes=r["minutes"], api_usd=float(r["usd_api"]), usd=float(r["usd_machine"]), cuts=cut.get("cuts") or [], lines=[str(c["text"]) for c in cut.get("captions") or [] if isinstance(c, dict) and str(c.get("text") or "").strip()])
        if voice: said.update(FV.said(voice, said["film"]), lines=[b["line"] for b in t["script"]["beats"]] + said["lines"])
    except Exception as e: said.update(_spent(wd)); print(f"The loop fell over: {type(e).__name__}"); log(f"the film agent fell over: {scrub(e)[:300]}", "WARN", ep, public="the film agent fell over")
    finally:
        for f in list(FM.FILMS.values()): said["usd"] = float(said.get("usd") or 0) + float(f.close()["usd"])
    said["api_usd"] = round(float(said.get("api_usd") or 0) + sum(looks), 4); said["usd"] = round(float(said.get("usd") or 0), 4); said["looks_usd"] = round(sum(looks), 4); said["clips_asked"], said["clips_kept"] = trail.asked, trail.kept(said["cuts"]); said["credit"] = RS.credit(RS.used(wd)); core.flush_log()
    with open(os.path.join(core.WORK, "said.json"), "w", encoding="utf-8") as f: json.dump(said, f)
    print(f"THE AGENT: {'a film' if said['film'] else 'no film'}, stop {said['stop'] or 'none'}, {said.get('calls', '?')} calls, {said.get('minutes', '?')} min, USD {said['api_usd']} and {said['usd']}"); return 0 if said["film"] else 1

class _Hush(io.TextIOBase):
    def __init__(self, out): self.out = out
    def write(self, s): self.out.write(core.hushed(s)); return len(s)
    def flush(self): self.out.flush()
def _lines_hushed(): return contextlib.redirect_stdout(_Hush(sys.stdout))      # four words of the film in a row are ***, whoever prints them (the loop shuts this log itself: this is the second lock)

def seal():
    """What the agent's job made and spent, in one sealed file - written on every ending, a crash too: the money must reach the book."""
    from whatifs import freemotion as FM
    wd = os.path.realpath(_wd()); p = os.path.join(core.WORK, "said.json"); said = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else dict(_spent(wd), stop="crash", film="")
    ep = said.get("ep") or os.environ.get("FILM_EP", ""); d = os.path.join(core.WORK, "pack"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); mine = lambda tab, key: [r for r in store().rows(tab) if str(r.get(key)) == ep]
    api, usd = float(said.get("api_usd") or 0) - float(said.get("looks_usd") or 0), float(said.get("usd") or 0)      # a look wrote its own row when it was made
    if api > 0 and not any(r.get("item") == "film_agent" for r in mine("Cost_Log", "episode_id")): core.cost("film_agent", "anthropic", int(said.get("calls") or 1), api, episode=ep); core.flush_log()
    rest = usd - sum(float(r.get("usd") or 0) for r in mine(FM.TAB, "ep"))      # every ask books itself; what the loop counted beyond (an ask that broke without its bill) is booked here
    if rest > 0.005: FM.book(ep, rest)
    film = os.path.realpath(os.path.join(wd, str(said.get("film") or "")))
    for n in sorted(os.listdir(wd)):
        if os.path.isdir(os.path.join(wd, n)): shutil.copytree(os.path.join(wd, n), os.path.join(d, n), symlinks=True, ignore=lambda a, ns: [x for x in ns if os.path.islink(os.path.join(a, x))])
        elif n.endswith((".json", ".jsonl")) and n not in ("film.json", "rows.json") and not os.path.islink(os.path.join(wd, n)): shutil.copyfile(os.path.join(wd, n), os.path.join(d, n))
    if said.get("film") and film.startswith(os.path.realpath(wd) + os.sep) and os.path.isfile(film): shutil.copyfile(film, os.path.join(d, "film.mp4"))
    for k, x in (said.pop("stems", None) or {}).items(): shutil.copyfile(x, os.path.join(d, f"stem_{k}.wav"))      # the two halves of its sound: check short_bed reads them where the pauses are short
    rows = {"Cost_Log": mine("Cost_Log", "episode_id"), FM.TAB: mine(FM.TAB, "ep")}
    for n, x in (("film.json", said), ("rows.json", rows)):
        with open(os.path.join(d, n), "w", encoding="utf-8") as f: json.dump(x, f, default=str)
    seal_dir(d, os.path.join(core.WORK, SEALED)); print("sealed"); return 0

# ------------------------------------------------------------------ the sealed way between the jobs: AES-256 by openssl, and a mark over the whole of it that is checked before a byte is opened
def _keys():
    k = os.environ.get("MODAL_TOKEN_SECRET", "")
    if len(k) < 16: raise Shut("the secret both jobs hold (MODAL_TOKEN_SECRET) is not here")
    f = lambda what: hmac.new(k.encode(), f"film {what} {os.environ.get('GITHUB_RUN_ID', '')}".encode(), hashlib.sha256).hexdigest(); return f("lock"), f("mark").encode()
def _aes(way, a, b, key):
    p = subprocess.run(["openssl", "enc", way, "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", "env:FILM_LOCK", "-in", a, "-out", b], env={"PATH": os.environ.get("PATH", ""), "FILM_LOCK": key}, capture_output=True, text=True, timeout=900)
    if p.returncode: raise Shut("the package was not " + ("sealed" if way == "-e" else "opened"))
def _mark(path, key, skip=0):
    h = hmac.new(key, digestmod=hashlib.sha256)
    with open(path, "rb") as f:
        f.seek(skip)
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.digest()

def seal_dir(d, out):
    lock, mark = _keys(); z, x = out + ".zip", out + ".x"
    try:
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
            for root, _ds, ns in os.walk(d):
                for n in sorted(ns): p = os.path.join(root, n); f.write(p, os.path.relpath(p, d))
        _aes("-e", z, x, lock)
        with open(out, "wb") as f, open(x, "rb") as g: f.write(MAGIC + _mark(x, mark)); shutil.copyfileobj(g, f)
    finally: [os.remove(p) for p in (z, x) if os.path.exists(p)]
    return out

def unseal(path, d):
    lock, mark = _keys(); n = len(MAGIC) + 32; z, x = path + ".zip", path + ".x"
    with open(path, "rb") as f: head = f.read(n)
    if head[:len(MAGIC)] != MAGIC or not hmac.compare_digest(head[len(MAGIC):], _mark(path, mark, n)): raise Shut("the package is not the one that was sealed")
    try:
        with open(path, "rb") as f, open(x, "wb") as g: f.seek(n); shutil.copyfileobj(f, g)
        _aes("-d", x, z, lock); return unpack(z, d)
    finally: [os.remove(p) for p in (z, x) if os.path.exists(p)]

def unpack(z, d):
    try:
        with zipfile.ZipFile(z) as f:
            root = os.path.realpath(d); ns = f.infolist()
            if sum(i.file_size for i in ns) > PACK_MOST or any(not os.path.realpath(os.path.join(root, i.filename)).startswith(root + os.sep) for i in ns): raise Shut("the package is too large, or a file of it leads out of its folder")
            os.makedirs(root, exist_ok=True); f.extractall(root)
    except zipfile.BadZipFile: raise Shut("the package is no zip file")
    return d

# ------------------------------------------------------------------ the door
def _num(v):
    try: v = float(v); return v if 0 <= v < 1e6 else None
    except (TypeError, ValueError): return None

def book(d, ep):
    """The rows of the agent's own book that are this film's and can be read, into the real one - each once, however often the door is asked."""
    from whatifs import freemotion as FM
    try: got = json.load(open(os.path.join(d, "rows.json"), encoding="utf-8"))
    except (OSError, ValueError): return 0
    st, new = store(), []; key = lambda r: tuple(str(r.get(k)) for k in ("ts", "item", "provider")); have = [key(r) for r in st.rows("Cost_Log") if str(r.get("episode_id")) == ep]
    for r in got.get("Cost_Log") or []:
        if not isinstance(r, dict) or str(r.get("episode_id")) != ep or _num(r.get("inr")) is None: continue
        if key(r) in have: have.remove(key(r))
        else: new.append({k: v for k, v in r.items() if k in core.TABS["Cost_Log"]})
    if new: st.append("Cost_Log", new)
    runs = {str(r.get("run")) for r in FM._rows()}; more = [{k: v for k, v in r.items() if k in core.TABS[FM.TAB]} for r in got.get(FM.TAB) or [] if isinstance(r, dict) and str(r.get("ep")) == ep and _num(r.get("usd")) is not None and str(r.get("run")) not in runs]
    if more: st.append(FM.TAB, more)
    return len(new) + len(more)

def _frames(path, wd):
    """One frame from the middle of every shot, as shorts2's look over all pictures reads them (f0.png, f1.png ...)."""
    from whatifs import filmjudge as FJ
    T = FJ._duration(path); e = [0.0] + [c for c in FJ._cuts(path) if 0.05 < c < T - 0.05] + [T]
    for i, (a, b) in enumerate(zip(e, e[1:])): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(a + b) / 2:.3f}", "-i", path, "-frames:v", "1", os.path.join(wd, f"f{i}.png")], check=True, timeout=120)
    return [i for i in range(len(e) - 1) if os.path.isfile(os.path.join(wd, f"f{i}.png"))]

def _starts(cuts):
    """Where each piece of the maker's cut list begins: seconds as they stand, or the pieces of the tool join (file, from, to, speed) counted up. [] = none that can be read."""
    out, t = [], 0.0
    try:
        for c in cuts if isinstance(cuts, list) else []:
            if not isinstance(c, dict): out.append(float(c)); continue
            out.append(round(t, 3)); t += (float(c["to"]) - float(c.get("from") or 0)) / float(c.get("speed") or 1)
    except (KeyError, TypeError, ValueError, ZeroDivisionError): return []
    return out if out and out == sorted(out) and out[0] < 0.05 else []

def _plan(path, starts):
    """The film as the checks of a made file read a plan. A piece whose join nobody sees (a clip that goes on from the one before) is no scene; a jump at no piece's start stays an unplanned one."""
    from whatifs import filmjudge as FJ, shortab as AB
    T = FJ._duration(path); seen = AB.cuts_of(path, T - 0.1, shaken=True); st = starts or [0.0]; vis = [x for x in st if x < 0.05 or any(abs(c - x) <= 0.2 for c in seen)]
    return {"felt": {"ordeal": True}, "seconds": T, "loop_at": T, "scenes": [{"start": a, "end": b} for a, b in zip(vis, vis[1:] + [T])], "shots": [{"beat": n, "start": a, "end": b, "src": "picture", "part": a not in vis} for n, (a, b) in enumerate(zip(st, st[1:] + [T]))]}

def file_of(path, cuts, units, more): return {"path": path, "units": units, "sound": None, "format": "D", "plan": _plan(path, _starts(cuts)) | more}      # a made film as the checks of a Short's file take it

def _gates(path, m, ep, wd):
    """Every gate by its name: {name: ("pass" | "no" | "cannot judge", why)}. The free ones first; a paid one is asked only while the month's money holds all of them."""
    from whatifs import contract as CON, felt as FELT, filmjudge as FJ, formats as FMT, filmvoice as FV, freemotion as FM, governor as G, packaging as PK, publicdoor as DOOR, shorts2 as SH, stranger as ST
    from whatifs.org import look as LOOK
    sc = {"title": m["title"], "beats": [{"line": l} for l in m["lines"]], "ordeal": {}}; text = "\n".join(m["lines"]); out = {}
    yes = lambda bad: ("no", bad) if bad else ("pass", "")
    def costguard():
        a, b = _num(m.get("api_usd")), _num(m.get("usd"))
        if a is None or b is None: return CANNOT, "its maker's record names no bill"
        return yes("; ".join(w for w in (f"USD {a:.2f} of the API, at most {S('FILM_AGENT_API_USD', float):g}" if a > S("FILM_AGENT_API_USD", float) else "", f"USD {b:.2f} of the machines, at most {S('FELT_FILM_USD', float):g}" if b > S("FELT_FILM_USD", float) else "",
                                         "the machines' month is over its stop" if FM.used_usd() > FM.stop_usd() else "") if w))
    def likeness():
        if not text.strip(): return CANNOT, "no word of it is on record"
        a = FMT.short_kept_report(sc, "D", "", SH.history())["alike"]; return yes("it is like " + ", ".join(a) if a else "")
    def facts():
        if not text.strip(): return CANNOT, "no word of it is on record"
        r = _facts(sc, m, ep); return (CANNOT, r["why"]) if r["ok"] is None else yes("" if r["ok"] else r["why"] or "a claim is wrong")
    def stills():
        v, why = SH._stills_look(_frames(path, wd), wd, ep, "the film: "); a = SH.stills_answer(v, why); DOOR.record_stills(ep, a["answer"], a); return (CANNOT, a["why"]) if v is None else yes(", ".join(v["noes"]))
    said = {}
    def word(r): return {"pass": ("pass", ""), "fail": ("no", str(r.get("why") or r.get("fix") or ""))}.get(str(r.get("status")), (CANNOT, str(r.get("why") or r.get("status") or "no answer")))
    def stranger(): said["stranger"] = ST.look(path, m["premise"], m["title"], ep, wd); return word(said["stranger"])
    def look():
        from whatifs.org import runner as ORG
        said["look"] = LOOK.plain(ORG.work("D13", "short_look", ep, lambda b: LOOK.run(b, ep, path, wd, "short"), measure=LOOK.m_run)) or {}; return word(said["look"])
    def file():
        st = _starts(m.get("cuts")); us = m["timeline"].get("units") if m.get("voice") and isinstance(m.get("timeline"), dict) else []; stems = {k: os.path.join(os.path.dirname(path), f"stem_{k}.wav") for k in ("bed", "voice")}; r = CON.run("short_file", {"ep": ep, "short_file": file_of(path, m.get("cuts"), us or [], FV.plan(m.get("words"), stems) if us else {}), "stranger": said.get("stranger"), "look": said.get("look")}, ep)
        def blind(f, e):      # what a check says of a film only because it has no voice, or its maker left no cut list, is no judgement of the film
            if f == "short_scenes": return "" if st else "its maker's record names no cuts"
            if us: return ""
            return ("its maker's record carries no seconds of its words" if m.get("voice") else "the film has no voice") if f in ("short_type", "short_bed") and "font was missing" not in e or f == "short_sound" and e.strip(" ;.") == NO_VOICE else ""
        bad = [(f, blind(f, str(e))) for f, e in r["failed"]]; hard = [f for f, w in bad if not w]
        return ("no", ", ".join(hard)) if hard else (CANNOT, "; ".join(f"{f}: {w}" for f, w in bad)) if bad else ("pass", "")
    def film_judge(): v, ev = FJ.film_verdict(ep, "short", path); return (CANNOT, str(ev.get("why") or "")) if v == "void" else yes("" if v == "pass" else str(ev.get("why") or "refused"))
    asked = {"his_lock": lambda: yes(DOOR.felt_lock("D", sc)), "costguard": costguard, "words": lambda: yes(", ".join(PK.ad_risk(text + "\n" + m["title"]))), "likeness": likeness,
             "slop": lambda: (CANNOT, "the slop score reads the shot list and the voice of a long video; no Short has one"), "facts": facts, "stills": stills, "stranger": stranger, "look": look, "file": file, "film_judge": film_judge}
    money = G.production_room_inr() >= _most() - _most("film_agent")
    for g, f in asked.items():
        try: out[g] = (CANNOT, "money") if g in PAID and not money else f()
        except Exception as e: out[g] = (CANNOT, f"{type(e).__name__}: {scrub(e)[:120]}")
    return out
NO_VOICE = "no voice timeline reached the gate"

TOLD = (("hand", "hand"), ("calls", "calls"), ("tokens a call", "tokens_a_call"), ("USD hand", "usd_hand"), ("- written", "usd_written"), ("- new pictures", "usd_new_pictures"), ("- new text", "usd_new_text"), ("- read again", "usd_read_again"), ("- answers that never came", "usd_lost"), ("USD eye", "usd_eye"), ("USD looks at pictures", "usd_looks"), ("USD machines", "usd_machines"), ("minutes", "minutes"), ("clips asked", "clips_asked"), ("clips kept", "clips_kept"))
def _run_of(m):
    """What one run used, in numbers; None where its maker left none."""
    n = {k: _num(m.get(k)) for k in ("calls", "tokens_a_call", "usd_eye", "minutes", "clips_asked", "clips_kept")} | {"usd_looks": _num(m.get("looks_usd")), "usd_machines": _num(m.get("usd"))}; b = m.get("bill") if isinstance(m.get("bill"), dict) else {}; n |= {"usd_" + k: _num(b.get(x)) for k, x in (("written", "written"), ("new_pictures", "pictures"), ("new_text", "text"), ("read_again", "again"), ("lost", "lost"))}; api = _num(m.get("api_usd"))
    return n | {"hand": m.get("hand") if m.get("hand") in HANDS else None, "usd_hand": None if api is None else round(api - (n["usd_eye"] or 0) - (n["usd_looks"] or 0), 4)}

def _turns(m):
    """The dearest turns as the maker's package says them: numbers and the names of the loop's own tools, nothing else reaches the public log."""
    from whatifs import filmtools as FT
    ok = {"the start", "no tool", *FT.TOOLS, *OWN}; out = []
    for x in m.get("dearest") if isinstance(m.get("dearest"), list) else []:
        if isinstance(x, dict) and _num(x.get("usd")) is not None and _num(x.get("turn")) is not None: out.append((int(_num(x["turn"])), _num(x["usd"]), ", ".join(w for w in str(x.get("for")).split(", ") if w in ok) or "?"))
    return out[:5]

def _bill(run, ep):
    """What the whole film cost, everything in it, said beside the aim. No film is held for it."""
    cash = sum(_num(r.get("inr")) or 0.0 for r in store().rows("Cost_Log") if str(r.get("episode_id")) == ep); free = (run["usd_machines"] or 0.0) * S("USD_INR", float); run["inr"], run["inr_free"] = round(cash), round(free)
    print(f"THE BILL: Rs {cash + free:.0f} in all (aim {AIM_INR}, no gate): Rs {cash:.0f} in cash, Rs {free:.0f} of the machines' free credit")

def _beside(run, premise, ep, turns=()):
    """This run beside the last other one on the same script - of the other hand, if there is one: numbers alone, for the public log."""
    def told(r):
        try: return json.loads(r.get("steps") or "{}").get("run")
        except ValueError: return None
    old = [t for r in store().rows("Specials") if str(r.get("premise")) == premise and str(r.get("id")) != ep for t in [told(r)] if isinstance(t, dict)]; both = [run] + ([x for x in old if x.get("hand") != run["hand"]] or old)[-1:]
    say = lambda k, v: "?" if v is None else str(v) if k == "hand" else f"{float(v):.2f}" if k.startswith("usd") else f"{float(v):.0f}"
    print("SIDE BY SIDE: this run" + (" and the last other one on this script" if len(both) > 1 else "; no other run on this script is on record") + "\n" + "\n".join(f"{n} | " + " | ".join(say(k, r.get(k)) for r in both) for n, k in TOLD))
    for x in turns: print(f"turn {x[0]}: USD {x[1]:.2f} for {x[2]}")

def door(d, ep):
    """A finished film and what its maker says of it, WHOEVER made it: its money booked, every gate asked, the film and its takes in the private folder. {gates, held, blind, filed, why}. It publishes nothing."""
    from whatifs import publish as PUB, release as REL
    m = {"premise": "", "title": "", "lines": [], "facts": [], "stop": ""}
    try: m.update({k: v for k, v in json.load(open(os.path.join(d, "film.json"), encoding="utf-8")).items() if v is not None or k in ("usd", "api_usd")})
    except (OSError, ValueError): pass
    m["lines"] = [str(l) for l in m["lines"]] if isinstance(m["lines"], list) else []; core.quiet(m["premise"], m["title"], m["lines"], m["facts"]); n = book(d, ep); print(f"THE MONEY: {n} rows booked"); r = {"gates": {}, "held": [], "blind": [], "filed": False, "why": ""}
    if m["stop"] == "no_credit":
        from whatifs import steward as STW
        STW.tell_account("claude", RuntimeError("credit balance is too low"))
    path = os.path.join(d, "film.mp4"); run = _run_of(m); _beside(run, m["premise"], ep, _turns(m))
    if not os.path.isfile(path): r["why"] = f"no film: {re.sub(r'[^a-z_ ]', '', str(m['stop']).lower())[:30] or 'its maker left none'}"; print(r["why"]); return r
    row = {"ts": iso(), "id": ep, "kind": "short", "title": m["title"], "format": "D", "premise": m["premise"], "script": "\n".join(m["lines"]), "status": STATUS, "sha": REL.sha(path), "steps": json.dumps({"form": "ordeal", "door": str(m.get("maker") or "")[:40], "run": run} | ({"credit": str(m["credit"])[:300]} if m.get("credit") else {}))}      # credit = the line its description must carry on the day it is published
    if not store().update("Specials", "id", ep, row): store().append("Specials", [row])
    wd = os.path.join(core.WORK, ep); os.makedirs(wd, exist_ok=True)
    with _unsaid(): r["gates"] = _gates(path, m, ep, wd)
    r["held"] = [g for g, (w, _y) in r["gates"].items() if w == "no"]; r["blind"] = [g for g, (w, _y) in r["gates"].items() if w == CANNOT]
    for g, (w, _y) in r["gates"].items(): print(f"GATE {g}: {w}")
    upd = {"checks": json.dumps({g: f"{w}: {y}"[:300] if y else w for g, (w, y) in r["gates"].items()})}
    try:
        fid = PUB.drive_upload(path, f"{ep}.mp4", public=False)[0]; upd["file"] = f"drive:{fid}"; r["filed"] = True
        z = os.path.join(core.WORK, f"{ep}_takes.zip")
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
            for root, _ds, ns in os.walk(d):
                for x in ns:
                    if x != "film.mp4": f.write(os.path.join(root, x), os.path.relpath(os.path.join(root, x), d))
        PUB.drive_upload(z, f"{ep}_takes.zip", public=False)
    except Exception as e: r["why"] = f"not filed: {type(e).__name__}"; log(f"the film {ep} was not filed whole: {scrub(e)[:200]}", "WARN", ep, public="the film was not filed whole")
    core.flush_costs(); _bill(run, ep); upd["steps"] = json.dumps(json.loads(row["steps"]) | {"run": run}); store().update("Specials", "id", ep, upd)
    print(f"THE DOOR: {ep} " + ("passed every gate" if not r["held"] + r["blind"] else f"held by {', '.join(r['held']) or 'none'}; could not be judged by {', '.join(r['blind']) or 'none'}") + (", in the private folder" if r["filed"] else ", NOT in the private folder") + ". Nothing was published."); return r

def lost(ep):
    """The agent's job began and its package never came: what it spent is not known, so it is booked at the most it could."""
    from whatifs import freemotion as FM
    if not any(str(r.get("ep")) == ep for r in FM._rows()): store().append(FM.TAB, [{"run": f"{ep}-LOST", "month": FM.month(), "ts": iso(), "ep": ep, "state": "lost", "usd": S("FELT_FILM_USD", float), "usd_most": S("FELT_FILM_USD", float), "why": "no package", "closed": iso()}])
    if not any(str(r.get("episode_id")) == ep for r in store().rows("Cost_Log")): store().append("Cost_Log", [{"ts": iso(), "episode_id": ep, "item": "film_agent", "provider": "anthropic", "units": 1, "inr": round(_most("film_agent"), 2), "basis": "estimated"}])
    print(f"The film's package did not come or did not open: its money is booked at its most. {ep} is no film."); return 1

def _given():
    """The link of the mode filmdoor, from the event file and nowhere else: it is on no command line, in no environment and in no log."""
    try: return str((json.load(open(os.environ.get("GITHUB_EVENT_PATH", ""), encoding="utf-8")).get("inputs") or {}).get("film") or "").strip()
    except (OSError, ValueError, AttributeError): return ""

def main(argv):
    if not argv or argv[0] not in ("before", "agent", "seal", "door", "filmdoor") or len(argv) != (2 if argv[0] in ("before", "agent") else 1): print("usage: python -m whatifs.filmrun before|agent <topic> | seal | door | filmdoor"); return 2
    core.FORCED.update(CELLS); what = argv[0]; ep = os.environ.get("FILM_EP") or f"SHA{now_utc():%Y%m%d%H%M}"; d = os.path.join(core.WORK, "in")
    try:
        if what in ("before", "agent"): return {"before": before, "agent": agent}[what](argv[1])
        if what == "seal": return seal()
        if what == "door":
            try: unseal(os.path.join(core.WORK, SEALED), d)
            except (Shut, OSError): return lost(ep)
        else:
            if not _given(): print("Nothing was judged: no film was given (one link to a zip with film.mp4 and film.json)."); return 1
            from whatifs.org import floor as FLR
            z = os.path.join(core.WORK, "given.zip"); FLR.fetch(_given(), z, video=False); unpack(z, d)
        r = door(d, ep); return 0 if r["filed"] else 1
    except (Shut, RuntimeError) as e: print(f"Nothing was judged: {scrub(e)[:160]}"); return 1
    finally: core.flush_log()


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))

"""One named proof of 1 January 2027, run once with its own stop and a shut door to everything but its cost rows. By hand only, from a side branch; never part of the pipeline.
    python -m tools.proof_run NAME dry|paid
dry  = the tool's free form; no seller is asked, the door is tried with every kind of write (nothing is sent), and the month's counts are read with and without proof rows.
paid = the real ask. Refused when this name has a cost row already, on a re-run, or when what the five cost so far plus this one's stop is over ALL_INR.
The log of the machine is public: this prints only numbers and yes/no. The whole output goes to out/log.txt, which leaves locked."""
import json, os, re, runpy, subprocess, sys, tempfile, traceback
from urllib.parse import urlsplit, unquote

ALL_INR = 150.0
NAMES = {      # name: (the id its cost rows carry, its own stop, the module, the words before the private ones)
    "decision": ("DECISION-PROOF", 15.0, "tools.decision_proof"), "deed": ("PROOF", 15.0, "tools.deed_proof"), "told": ("TOLD-PROOF", 15.0, "tools.told_proof"),
    "ear": ("EARPROOF", 35.0, "tools.voiceear_proof"), "listener": ("LISTENER-PROOF", 60.0, "tools.listener_proof")}
IDS = tuple(v[0] for v in NAMES.values())
GOOGLE, SHEET = "oauth2.googleapis.com", "sheets.googleapis.com"
SELLERS = ("generativelanguage.googleapis.com", "api.anthropic.com", "queue.fal.run", "fal.run")
READS = (SHEET, "www.googleapis.com", "fal.media", "huggingface.co", "hf.co", *SELLERS)
TABS = ("Cost_Log", "Orders_Out")
COUNT = {"refused": 0, "money_rows": 0, "stray": 0, "asked": 0}


def _in(host, hosts): return any(host == h or host.endswith("." + h) for h in hosts)


def judge(method, url, body, paid):
    """"go", "no" (refused without a word to its caller: a Sheet write) or "stop" (refused with an error) for one request."""
    u = urlsplit(url); host, path = u.hostname or "", unquote(u.path); method = method.upper()
    if u.scheme != "https": return "stop"
    if host == GOOGLE: return "go" if method == "POST" and path == "/token" else "stop"
    if host == SHEET and method != "GET":
        if method == "POST" and re.fullmatch(r"/v4/spreadsheets/[^/]+/values/(%s)!A1:append" % "|".join(TABS), path): return "go"
        data = (body or {}).get("data") if isinstance(body, dict) else None
        if method == "POST" and path.endswith("/values:batchUpdate") and data and all(str(d.get("range")).startswith("Orders_Out!") for d in data): return "go"
        return "no"
    if _in(host, SELLERS): return "go" if paid else "stop"
    return "go" if method in ("GET", "HEAD") and _in(host, READS) else "stop"


def shut(name, paid, send=None):
    """The door, hung under every request of this process. send = what stands in for the net (a test)."""
    import requests
    real = send or requests.sessions.Session.request
    def request(self, method, url, **k):
        what = judge(method, url, k.get("json"), paid)
        if what == "go":
            COUNT["asked"] += method.upper() == "POST" and _in(urlsplit(url).hostname or "", SELLERS); return real(self, method, url, **k)
        COUNT["refused"] += 1
        if what == "stop": raise PermissionError("the proof's door is shut for this request")
        r = requests.Response(); r.status_code = 200; r._content = b"{}"; r.url = ""; return r
    requests.sessions.Session.request = request


def named(name, store_class):
    """Only this proof's own name stands on a money row; its role is marked, so no price or count of a film is learned from it."""
    ep = NAMES[name][0]; was = store_class.append
    def append(self, tab, rows):
        if tab not in TABS: COUNT["refused"] += 1; return None
        out = []
        for r in rows or []:
            r = dict(r)
            if str(r.get("episode_id") or "").split("|")[0] != ep: COUNT["stray"] += 1; r["episode_id"] = ep
            if tab == "Cost_Log" and not str(r.get("role") or "").startswith("proof:"): r["role"] = "proof:" + str(r.get("role") or r.get("item") or "")
            out.append(r)
        COUNT["money_rows"] += len(out); return was(self, tab, out)
    store_class.append = append


def booked(rows, ids=IDS):
    """{id: rupees} of the five proofs as Cost_Log holds them."""
    out = {}
    for r in rows:
        i = str(r.get("episode_id") or "").split("|")[0]
        if i in ids and r.get("basis") != "summary": out[i] = out.get(i, 0.0) + float(r.get("inr") or 0)
    return out


def purse(stop):
    """The one question before every paid order (governor.fits) also asks this proof's own stop."""
    from whatifs import core, governor as G
    gone = {"inr": 0.0}; core.COST_TAPS.append(lambda inr, *_a: gone.__setitem__("inr", gone["inr"] + float(inr or 0))); fits = G.fits
    def both(inr): return gone["inr"] + G._OUT["inr"] + float(inr or 0) <= stop + 1e-9 and fits(inr)
    G.fits = both; return gone


def counts(extra=()):
    """What the month counts as films and Shorts, with `extra` cost rows laid over the real ones in this process's memory only."""
    from whatifs import comicfilm as CF, core, governor as G, outbook as OB
    cls = type(core.store()); was = cls.rows
    def rows(self, tab): return [*was(self, tab), *([dict(r) for r in extra] if tab == "Cost_Log" else [])]
    cls.rows = rows; core.refresh_spend()
    try:
        now = CF.current(); return [G.long_videos_this_month(), G.films_now(), G.long_kept(), G.begun_films() and [x[0] for x in G.begun_films()], [(x[0], x[1] and sorted(x[1])) for x in G.begun_shorts()], now and now.get("id"), len(CF.papers()), sorted(OB.held()[0])]
    finally: cls.rows = was; core.refresh_spend()


def rows_like(inr=0.01):
    from whatifs.core import iso
    return [dict(ts=iso(), episode_id=i + e, item=item, provider=p, units=1, inr=inr, usd=inr / 100, role="proof:x", cid=f"x{i}{e}{p}", basis="measured", job="proof") for i in IDS for e in ("", "|short") for item, p in (("llm", "gemini"), ("llm", "claude"), ("eleven_tts", "fal"))]


def rehearsed(module, args):
    """The tool's paid form in a process of its own with the pipeline's stand-ins: does its code run to its end? Its keys are taken away, so nothing could be bought."""
    env = {k: v for k, v in os.environ.items() if not re.search(r"KEY|REFRESH|SHEET|TOKEN|CLIENT", k)}; env.update(WI_FAKE="1", PYTHONPATH=os.getcwd(), FAL_KEY="stand-in", HTTPS_PROXY="http://127.0.0.1:9", HTTP_PROXY="http://127.0.0.1:9", ALL_PROXY="http://127.0.0.1:9")      # a word, no key: the voice code only asks whether there is one; and no way out of the machine
    r = subprocess.run([sys.executable, "-m", module, *args], env=env, capture_output=True, text=True, timeout=1500); print("REHEARSED", r.stdout, r.stderr); last = re.findall(r"(?m)^(\w+(?:Error|Exception|Refused|NewVoiceOnce|Held))\b", r.stderr)
    return f"{r.returncode}" + (f" ({last[-1]})" if last else "")


def summary(name, text):
    """What of the tool's words may stand in the public log: its closing figures alone."""
    pats = {"deed": r"faults caught (\d+) of (\d+), sound ones refused (\d+) of (\d+)", "told": r"(planted scene named: (?:True|False|NO ANSWER)|a good scene passes: (?:True|False|NO ANSWER)|the smear found: (?:True|False|NO ANSWER)|cost Rs [\d.]+|NO ANSWER)",
            "ear": r"(planted faults named: \d+ of 3|good passages named beside them: \d+|in the good take: (?:\d+|no answer)|PASSED|NOT PASSED)", "listener": r"(?m)^(\d\. [a-z ]+: (?:yes|NO ANSWER|NO)|untouched \d of 3, planted \d of 3: (?:HOLDS|DOES NOT HOLD|NO VERDICT)|nobody is asked)", "decision": r"(?m)^((?:PASSED|FAILED|NO VERDICT): real faults called clean [\w ,()]+|no answer three times|its own stop)"}
    said = ["/".join(x) if isinstance(x, tuple) else x for x in re.findall(pats[name], text)]
    if name == "deed":      # the planted and the real faults apart, as the rule counts them
        rows = [json.loads(m) for m in re.findall(r"(?m)^\d+ (\{.*\})$", text)]
        if "NO VERDICT" in text or not any("ok" in r for r in rows): return ["NO VERDICT"]
        out = lambda r: bool(r.get("read")) or not r.get("code") or not r.get("ok") or r.get("deed") == "no"; n = lambda what, f: (lambda R: f"{what} {sum(map(out, R))} of {len(R)}")([r for r in rows if f(r)])
        said += [n("planted caught", lambda r: r.get("planted")), n("real caught", lambda r: r["expect"] == "no" and not r.get("planted")), n("sound refused", lambda r: r["expect"] == "pass"), n("weak refused", lambda r: r["expect"] == "weak")]
    return said


def main(name, mode):
    paid = mode == "paid"; ep, stop, module = NAMES[name]; say = lambda *a: print(*a, file=PUBLIC, flush=True); os.makedirs("out", exist_ok=True)
    given = json.load(open("private/args.json", encoding="utf-8")) if os.path.exists("private/args.json") else {}
    if name in ("ear", "listener"): os.makedirs("out/tmp", exist_ok=True); os.environ["TMPDIR"] = os.path.abspath("out/tmp"); tempfile.tempdir = None      # the takes, and the listener's whole answers, come back locked
    shut(name, paid)
    from whatifs import core, outbook as OB
    core.JOB.update(name="proof", episode=ep); st = core.store()
    if type(st).__name__ != "SheetStore": say("no Sheet here: nothing is asked"); return 3
    named(name, type(st)); had = booked(st.rows("Cost_Log")); before = round(sum(had.values()), 2); open_ = [r for r in OB._open() if str(r.get("episode_id") or "").split("|")[0] in IDS]
    say(f"{name} {mode}: booked so far {json.dumps({k: round(v, 2) for k, v in had.items()})}, together Rs {before}; own stop Rs {stop:g}; open orders of the proofs {len(open_)}")
    if not paid:
        same = counts() == counts(rows_like()); say("the month's films, Shorts, holds and begun work are the same with proof rows:", "yes" if same else "NO")
        from whatifs import governor as G
        say("the month has room for this stop:", "yes" if G.fits(stop) else "NO")
        if name in ("ear", "deed"): say("the paid form walked with stand-ins, no key and no net behind it: exit", rehearsed(module, given.get("paid", [])))
        if name == "listener":      # the paid form with a listener who says nothing: would the live cells, the two stories and the measure let it ask?
            from tools import listener_proof as LP
            ids = [a for a in given.get("paid", []) if not a.startswith("--")]; sent = []
            try: got = LP.run(*ids, True, lambda *a, **k: sent.append(1) or "")
            except Exception as e: got = type(e).__name__; traceback.print_exc()
            say("the paid form with a mute listener: asks", len(sent), "ends", got)
        if name == "ear":
            from whatifs import storyvoice as SV, voiceheard as VH
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=2", "-ar", "16000", "out/tone.wav"], check=True); say("the free reader stands here:", "yes" if VH.on() and VH._whisper_words("out/tone.wav") is not None else "NO", "; rubberband:", "yes" if SV.has_rubberband() else "NO")
    elif str(os.environ.get("GITHUB_RUN_ATTEMPT") or "1") != "1" or ep in had or open_: say("REFUSED: this proof was started before"); return 4
    elif before + stop > ALL_INR: say(f"REFUSED: Rs {before} and this stop are over Rs {ALL_INR:g}"); return 5
    gone = purse(stop); args = given.get("paid" if paid else "dry", []); code = 0; sys.argv = [module, *args]
    try: runpy.run_module(module, run_name="__main__", alter_sys=False)
    except SystemExit as e: code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
    except BaseException as e: code = 99; traceback.print_exc(); say("the tool broke:", type(e).__name__)
    sys.stdout.flush(); core.flush_costs(); core.refresh_spend(); after = booked(st.rows("Cost_Log")); OB.close(); left = [r for r in OB._open() if str(r.get("episode_id") or "").split("|")[0] in IDS]
    say("answer:", "; ".join(summary(name, open("out/log.txt", encoding="utf-8", errors="replace").read())) or "none")
    rows = [r for r in st.rows("Cost_Log") if str(r.get("episode_id") or "").split("|")[0] == ep]
    use = {}
    for r in rows:
        u = use.setdefault(str(r.get("provider")), {"rows": 0, "inr": 0.0, "usd": 0.0, "in": 0, "out": 0, "unmeasured": 0}); u["rows"] += 1; u["inr"] = round(u["inr"] + float(r.get("inr") or 0), 2); u["usd"] = round(u["usd"] + float(r.get("usd") or 0), 5)
        u["in"] += int(float(r.get("in_tok") or 0)); u["out"] += int(float(r.get("out_tok") or 0)); u["unmeasured"] += not str(r.get("basis") or "").startswith("measured")
    say(f"exit {code}; cost booked Rs {after.get(ep, 0.0):.2f} (counted here Rs {gone['inr']:.2f}); the five together Rs {sum(after.values()):.2f}; by seller {json.dumps(use)}")
    say(f"asks sent {COUNT['asked']}, money rows {COUNT['money_rows']}, other writes refused {COUNT['refused']}, rows under another name {COUNT['stray']}, orders left open {len(left)}"); return 0 if code in (0, 1, 2) else code


if __name__ == "__main__":
    PUBLIC = os.fdopen(os.dup(1), "w", encoding="utf-8"); os.makedirs("out", exist_ok=True); f = os.open("out/log.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC); os.dup2(f, 1); os.dup2(f, 2)
    sys.exit(main(*sys.argv[1:3]))

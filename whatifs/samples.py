"""The desk's sample runs (workflow Sample): the gate, the books and his private copy, on main's own prices and stops. See docs/CURRENT/SYSTEM.md."""
import hashlib, io, json, os, re, sys, time, zipfile, zlib
from contextlib import contextmanager
from urllib.parse import urlsplit
import requests
from whatifs import core, samplekinds as SK

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_EP = "SMP"                    # Cost_Log episode id SMP<run id> (never "SP...": specials.spent_this_month counts those as specials)
RUN1_MOST_INR = 300.0                # run 1 (r1s1 + r1s2) of EVERY card together (D:136; ruling R4)
BOTH_MOST_INR = 500.0                # run 1 and run 2 of every card together
R1S2_RESERVE_USD = 2.04              # R14 (4): stage 2 of run 1 at main's bounds (5 clips 1.10, 6 ElevenLabs takes 0.24, 2 Google takes 0.10, the bed 0.6), kept from r1s1
USD_INR_FLOOR = 117.0                # a row counts at the higher of the live USD_INR cell and this (core.DEFAULTS["USD_INR"]; JOB 30 E4: was 99.0)
BOUND_USD = {k: v["bound"] for k, v in SK.KINDS.items()}      # the most one call of each kind can cost: main's one table (R13 (2), R14 (3))
COUNT_AT = {"asked": "bound", "unsettled": "bound", "paid": "usd", "over": "usd", "failed": None, "refused": None, "clock": None, "held": None}
RUN1 = ("r1s1", "r1s2")
STEPS = ("r1s1", "r1s2", "r2", "stills", "voices")       # in order: a card's prev_runs are runs of an EARLIER step of the same card
FIRST = ("r1s1", "stills", "voices") # the steps a card may begin with. "stills" (the desk, 22 Dec 2026): the launch slate's first pictures - pictures only, a card of its own, seen by him before a Short is paid
STILLS_MOST_INR = 70.0               # every "stills" run of every card together: its own stop, inside BOTH_MOST_INR (five pictures and one retake of each at their bounds)
VOICES_MOST_INR = 30.0               # step "voices" (the desk, 22 Dec 2026): voice takes only, a card of its own, heard by him before a voice is changed - every "voices" run together, inside BOTH_MOST_INR
VOICE_ACT, VOICE_ACT_MOST_INR = "voice-act-", 100.0      # the cards whose card_id begins so (the owner's word of 23 Dec 2026: "Voice test, max Rs 100"): a stop of their own over all of them, beside BOTH_MOST_INR (his other word, for the sample runs), inside the month's room; they are not counted in the 30
KEPT = {"kept:sheet_B": "B"}         # a "stills" item's reference to the man's sheet kept in this repository (looks.SHEET_KEPT, its sha256 checked): the runs that bought it are gone from GitHub
PAID = ("paid", "over")              # a row whose file was bought
CARD_MOST_BYTES, MOST_ITEMS, TEXT_MOST, VOICE_TEXT_MOST, MOST_TRIES, WORKFLOW = 24000, 40, 900, 500, 3, "sample.yml"      # a voice's bound holds to 500 characters
NO_LINK = ("http", "youtube.com", "youtu.be")
API = "https://api.github.com"
WRITES = {"gate": [("POST", "oauth2.googleapis.com", r"/token")],
          "book": [("POST", "oauth2.googleapis.com", r"/token"), ("POST", "sheets.googleapis.com", r"/v4/spreadsheets/[^/]+/values/Cost_Log!A1:append")],
          "send": [("POST", "oauth2.googleapis.com", r"/token"), ("POST", "www.googleapis.com", r"/upload/drive/v3/files"),
                   ("PUT", "www.googleapis.com", r"/upload/drive/v3/files")],      # core.google_access, SheetStore.append, publish.drive_upload (public=False)
          "buy": [("POST", "queue.fal.run", r"/.+"), ("POST", "generativelanguage.googleapis.com", r"/v1beta/interactions")]}      # samplekinds' two sellers
BUY_MOST_S, MIME = 40 * 60, {"png": "image/png", "mp4": "video/mp4", "wav": "audio/wav"}      # BUY asks nothing after minute 40 of its step


class Refused(Exception):
    """A run that cannot be counted, or a card or step that fails its check: nothing is asked."""


# ------------------------------------------------------------------ the card: the list of purchases (R13 (1), M0 v3 T-A)
def _item_problems(n, it, seen, known, stills=False, voices=False):
    """One item's problems. `seen` = {key: kind} of the card's earlier items; `known` = {key: "<run>/<key>.<ext>"} of the prev runs (None: not checked);
    stills: the card is of step "stills" (pictures only; its references may name the kept sheet); voices: of step "voices" (voice takes only)."""
    if not isinstance(it, dict): return [f"item {n}: not an object"]
    key = it.get("key"); q = f"item {n} ({key!r})"; p = [f"{q}: missing: {k}" for k in ("key", "kind", "text") if k not in it]
    p += [f"{q}: not a field of an item: {k}" for k in sorted(set(it) - {"key", "kind", "text", "refs", "start", "voice", "stability"})]
    if not (isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9._#-]{1,40}", key)): p.append(f"{q}: key: 1-40 of A-Z a-z 0-9 . _ # -")
    elif key in seen: p.append(f"{q}: key used twice")
    elif known is not None and key in known: p.append(f"{q}: {key!r} was bought by an earlier run - a second try is a new key #n")      # R15 S2
    elif not re.fullmatch(r"[^#]+(#[1-9])?", key): p.append(f"{q}: key: at most one #n (n 1-9), at its end")
    elif "#" in key and not 1 <= int(key.split("#")[1]) <= MOST_TRIES: p.append(f"{q}: try {int(key.split('#')[1])} is past {MOST_TRIES}")
    kind = it.get("kind"); k = SK.KINDS.get(kind) if isinstance(kind, str) else None
    if k is None: return p + [f"{q}: kind {kind!r} is not one main buys"]
    if stills and k["ext"] != "png": p.append(f"{q}: step stills buys pictures only")
    if voices and not k["voice"]: p.append(f"{q}: step voices buys voice takes only")
    most = VOICE_TEXT_MOST if k["voice"] else TEXT_MOST
    if not (isinstance(it.get("text"), str) and 1 <= len(it["text"]) <= most and it["text"].strip()): p.append(f"{q}: text: 1-{most} characters, not only blanks")
    refs, start = it.get("refs", []), it.get("start")
    if not (isinstance(refs, list) and all(isinstance(r, str) for r in refs) and len(set(refs)) == len(refs)): return p + [f"{q}: refs: a list of keys"]
    if len(refs) > k["max_refs"]: p.append(f"{q}: refs: {len(refs)} past {kind}'s {k['max_refs']}")
    if "start" in it and not k["start"]: p.append(f"{q}: start: {kind} takes no first frame")
    elif "start" in it and not isinstance(start, str): p.append(f"{q}: start: one key")
    elif "start" not in it and k["start"]: p.append(f"{q}: start: {kind} needs a first frame")      # R15 N1: as call() refuses
    if "voice" in it and not k["voice"]: p.append(f"{q}: voice: {kind} speaks no voice")
    elif "voice" in it and not (isinstance(it["voice"], str) and re.fullmatch(r"[A-Za-z0-9 ._-]{1,40}", it["voice"])): p.append(f"{q}: voice: 1-40 of A-Z a-z 0-9 space . _ -")
    elif "voice" not in it and k["voice"]: p.append(f"{q}: voice: {kind} needs a voice")
    if "stability" in it and SK.unsteady(kind, it["stability"]): p.append(f"{q}: stability: {SK.unsteady(kind, it['stability'])}")
    if known is None: return p
    for s in refs + ([start] if isinstance(start, str) and k["start"] else []):
        if stills and s in KEPT: continue
        if k["ext"] == "mp4" and s not in known: p.append(f"{q}: {s!r} is no picture an earlier run bought (a clip moves only a picture already seen, R5)")
        elif s not in seen and s not in known: p.append(f"{q}: {s!r} is no earlier item of this card nor a file an earlier run bought")
        elif not (str(known[s]).endswith(".png") if s in known else SK.KINDS.get(seen[s], {}).get("ext") == "png"): p.append(f"{q}: {s!r} is no picture")
    return p


def check_card(card, known=None):
    """The card's problems ([] = whole). `card` is the file's bytes (a dict is dumped as written); `known` = {key: "<run>/<key>.<ext>"}: what the card's
    prev runs bought (GATE hands it; None = the references are not checked against earlier runs)."""
    raw = card if isinstance(card, bytes) else (card if isinstance(card, str) else json.dumps(card, indent=1, ensure_ascii=False)).encode("utf-8")
    p = []
    if len(raw) > CARD_MOST_BYTES: p.append(f"the card is {len(raw)} bytes (at most {CARD_MOST_BYTES})")
    if any(b not in (10, 13) and not 32 <= b <= 126 for b in raw): p.append("the card is not printable ASCII")
    p += [f"the card holds {w!r}" for w in NO_LINK if w in raw.decode("utf-8", "replace").lower()]
    try: c = json.loads(raw.decode("utf-8", "replace"))
    except ValueError: return p + ["the card is not JSON"]
    if not isinstance(c, dict): return p + ["the card is not a JSON object"]
    step = c.get("step")
    if step not in STEPS: return p + [f"step {step!r} is not r1s1, r1s2 or r2 (nor stills, voices)"]
    want = {"card_id", "step", "prev_runs", "items"}
    p += [f"missing: {k}" for k in sorted(want - set(c))] + [f"not a field of the card: {k}" for k in sorted(set(c) - want)]
    if not (isinstance(c.get("card_id"), str) and re.fullmatch(r"[a-z0-9-]{4,40}", c["card_id"])): p.append("card_id: 4-40 of a-z, 0-9, -")
    pr = c.get("prev_runs")
    if step in FIRST and pr != []: p.append(f"prev_runs: [] for {step}")
    if step not in FIRST and not (isinstance(pr, list) and 1 <= len(pr) <= 3 and all(isinstance(x, str) and re.fullmatch(r"[0-9]{1,20}", x) for x in pr)):
        p.append("prev_runs: 1-3 run ids (digits) of this card's earlier steps")
    items = c.get("items")
    if "items" in c and not (isinstance(items, list) and 1 <= len(items) <= MOST_ITEMS): return p + [f"items: 1-{MOST_ITEMS} purchases"]
    seen = {}
    for n, it in enumerate(items or [], 1):
        p += _item_problems(n, it, seen, known, step == "stills", step == "voices")
        if isinstance(it, dict) and isinstance(it.get("key"), str): seen.setdefault(it["key"], it["kind"] if isinstance(it.get("kind"), str) else None)
    return p


def card_hash(raw): return hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------ the count (plan section 3; ruling R1)
def _rate(v):
    try: return max(float(v), USD_INR_FLOOR)
    except (TypeError, ValueError): return USD_INR_FLOOR


def _usd(r):
    """USD one ledger row counts (None: nothing): asked and unsettled at the highest of its bound, main's bound and any measure it holds (R15 S4),
    paid and over at the measure. An unknown state, a kind main has no bound for, a missing key, or a figure that is missing, not a number or below 0
    is Refused (reader's S3, M18; R15 N4) - never a ValueError, KeyError or TypeError."""
    if not isinstance(r, dict): raise Refused(f"ledger row {str(r)[:40]!r}: not an object")
    key = r.get("key")
    if not isinstance(key, str): raise Refused(f"ledger row {str(key)[:40]!r}: no key")
    if r.get("state") not in COUNT_AT: raise Refused(f"ledger row {key!r}: unknown state {r.get('state')!r}")
    if r.get("kind") not in BOUND_USD: raise Refused(f"ledger row {key!r}: kind {r.get('kind')!r} has no bound on main")
    at = COUNT_AT[r["state"]]
    if not at: return None
    def num(f):
        v = r.get(f)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v < float("inf"): raise Refused(f"ledger row {key!r}: {f} {str(v)[:40]!r} is no price")
        return float(v)
    return max(num("bound_usd"), BOUND_USD[r["kind"]], num("usd") if "usd" in r else 0.0) if at == "bound" else num("usd")


def _rows(ledger):
    """A ledger's rows; a ledger that is not an object with a list of rows is Refused (R15 N4)."""
    rows = ledger.get("rows") if isinstance(ledger, dict) else None
    if not isinstance(ledger, dict) or not isinstance(rows if rows is not None else [], list): raise Refused("ledger: not an object with a list of rows")
    return rows or []


def count_inr(ledger):
    """Rupees a ledger counts: asked and unsettled at the bound, paid and over at the measure, failed, refused, clock, held 0; times its rate (at least 99)."""
    return sum(u for u in map(_usd, _rows(ledger)) if u is not None) * _rate(ledger.get("usd_inr"))


class GitHub:
    """The GETs of GATE and BOOK with the job's own token: this workflow's runs, a run's first-attempt jobs and its artifacts, an artifact's files."""
    def __init__(self, repo, token): self.repo, self.h = repo, {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    def _get(self, path, **q):
        r = requests.get(f"{API}/repos/{self.repo}{path}", headers=self.h, params=q, timeout=60); r.raise_for_status(); return r
    def runs(self):
        out, page = [], 1
        while True:
            got = self._get(f"/actions/workflows/{WORKFLOW}/runs", per_page=100, page=page).json().get("workflow_runs") or []
            out += got; page += 1
            if len(got) < 100: return out
    def jobs(self, run_id): return self._get(f"/actions/runs/{run_id}/attempts/1/jobs", per_page=100).json().get("jobs") or []
    def artifacts(self, run_id): return self._get(f"/actions/runs/{run_id}/artifacts", per_page=100).json().get("artifacts") or []
    def files(self, artifact_id):
        z = zipfile.ZipFile(io.BytesIO(self._get(f"/actions/artifacts/{artifact_id}/zip").content))
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


class _NoHub:
    """Fake mode: no GitHub call, no earlier run."""
    def runs(self): return []


def _hub():
    if core.FAKE: return _NoHub()
    repo, token = core.env("GITHUB_REPOSITORY"), core.env("GH_TOKEN")
    if not (repo and token): raise Refused("no GitHub token or repository: the earlier runs cannot be counted")
    return GitHub(repo, token)


def _facts(api, run_id, rows):
    """What one earlier run left: its ledger (sample-ledger-1), its gate figures (sample-gate-1), each file picked by its name; whether its buy STEP
    started (B1: skipped, queued, or no such step or job = never started); its Cost_Log rows."""
    arts = {a["name"]: a for a in api.artifacts(run_id) if not a.get("expired")}
    def js(name, file):
        got = [v for k, v in api.files(arts[name]["id"]).items() if k.replace("\\", "/").rsplit("/", 1)[-1] == file] if name in arts else []
        return json.loads(got[0]) if got else None
    buy = [s for j in api.jobs(run_id) if j.get("name") == "buy" for s in j.get("steps") or [] if s.get("name") == "buy"]
    mine = [r for r in rows if str(r.get("episode_id")) == f"{SAMPLE_EP}{run_id}"]
    return {"ledger": js("sample-ledger-1", "ledger.json"), "gate": js("sample-gate-1", "gate.json"),
            "buy_started": bool(buy) and buy[0].get("status") in ("in_progress", "completed") and buy[0].get("conclusion") != "skipped",
            "rows_inr": sum(float(r.get("inr") or 0) for r in mine), "roles": [str(r.get("role") or "") for r in mine],
            "costs": [(str(r.get("role") or ""), str(r.get("item") or ""), str(r.get("model") or "")) for r in mine], "bought": arts.get("sample-bought")}


def _labels(roles):
    return (roles[0].split(":") + ["", "", ""])[:3] if roles else ["", "", ""]


def past_spend(api, sheet_rows, this_run):
    """{run id: {"inr", "step", "card_id", "card_hash", "facts"}} of every OTHER run of sample.yml, counted by the first that exists (R1, R4): its ledger
    (at the higher of the ledger and its Cost_Log rows); its buy step never started (its rows, 0); its gate's full ceiling (or its rows, if
    higher); its rows alone. None of them: Refused - nothing is asked. Cost_Log rows of a run GitHub no longer lists count at their sum (S5)."""
    out, runs = {}, api.runs()
    for run in runs:
        rid = str(run["id"])
        if rid == str(this_run): continue
        f = _facts(api, rid, sheet_rows)
        if f["ledger"] is not None: inr, src = max(f["rows_inr"], count_inr(f["ledger"])), f["ledger"]
        elif not f["buy_started"]: inr, src = f["rows_inr"], {}
        elif f["gate"] is not None: inr, src = max(f["rows_inr"], float(f["gate"]["ceiling_inr"])), f["gate"]
        elif f["roles"]: inr, src = f["rows_inr"], {}
        else: raise Refused(f"run {rid} cannot be counted")
        role = _labels(f["roles"])
        out[rid] = {"inr": inr, "step": src.get("step") or role[2], "card_id": src.get("card_id") or role[1], "card_hash": src.get("card_hash") or "", "facts": f}
    listed, rest = {str(r["id"]) for r in runs} | {str(this_run)}, {}
    for r in sheet_rows:
        ep = str(r.get("episode_id") or "")
        if ep.startswith(SAMPLE_EP) and ep[len(SAMPLE_EP):].isdigit() and ep[len(SAMPLE_EP):] not in listed: rest.setdefault(ep[len(SAMPLE_EP):], []).append(r)
    for rid, mine in rest.items():
        f = {"ledger": None, "gate": None, "buy_started": False, "rows_inr": sum(float(r.get("inr") or 0) for r in mine),
             "roles": [str(r.get("role") or "") for r in mine],
             "costs": [(str(r.get("role") or ""), str(r.get("item") or ""), str(r.get("model") or "")) for r in mine], "bought": None}
        role = _labels(f["roles"])
        out[rid] = {"inr": f["rows_inr"], "step": role[2], "card_id": role[1], "card_hash": "", "facts": f}
    return out


def ceiling(step, past, room, rate=USD_INR_FLOOR, card_id=""):
    """This run's ceiling: run 1 at most RUN1_MOST_INR less run 1 of every card (r1s1 also less the stage-2 reserve, R14 (4)), both runs at most
    BOTH_MOST_INR less all, never past the month's room; never below 0. "stills" and "voices": at most their own stop less every run of that step, inside the same total;
    a voices card of the voice test (VOICE_ACT): at most VOICE_ACT_MOST_INR less every card of that test and the month's room, nothing else; it does not count in the 30 of the other voices, and still counts in the 500 of every other card."""
    every = sum(v["inr"] for v in past.values()); run1 = sum(v["inr"] for v in past.values() if v["step"] in RUN1)
    keep = R1S2_RESERVE_USD * rate if step == "r1s1" else 0.0
    act = step == "voices" and str(card_id).startswith(VOICE_ACT); own = VOICE_ACT_MOST_INR if act else {"stills": STILLS_MOST_INR, "voices": VOICES_MOST_INR}.get(step)
    mine = sum(v["inr"] for v in past.values() if v["step"] == step and (step != "voices" or str(v.get("card_id") or "").startswith(VOICE_ACT) == act))
    return max(0.0, min([room] + ([] if act else [BOTH_MOST_INR - every]) + ([RUN1_MOST_INR - run1 - keep] if step in RUN1 else [])
                        + ([own - mine] if own is not None else [])))


def _same_model(kind, model):
    """Was this bought on the model its kind buys on today (an empty model reads as unknown: it holds)? A changed model is a changed dependence: the key may be bought again."""
    m = str(model or ""); return not m or kind not in SK.KINDS or m == SK.KINDS[kind]["model"]


def held(past, card_id, step):
    """The keys an earlier run of the same card and step already asked (asked, unsettled, paid, over): BUY never asks them again (a retry is a new key "#n").
    A run whose files GitHub no longer keeps (its ledger artifact expired) is read from its Cost_Log rows instead - a sample bought once is not bought
    again only because 90 days have passed; a key whose model has changed since it was bought is not held."""
    out = {str(r["key"]) for v in past.values() if v["card_id"] == card_id and v["step"] == step
           for r in (v["facts"]["ledger"] or {}).get("rows") or [] if COUNT_AT.get(r.get("state")) and _same_model(r.get("kind"), r.get("model"))}
    for v in past.values():
        for role, item, model in v["facts"].get("costs") or []:
            p = str(role).split(":")
            if len(p) == 4 and p[0] == "sample" and p[1] == card_id and p[2] == step and _same_model(str(item)[len("sample_"):] if str(item).startswith("sample_") else "", model):
                out.add(p[3])
    return sorted(out)


def _known(rid, ledger):
    """{key: "<run>/<key>.<ext>"} of the files a prev run's ledger holds as bought."""
    return {str(r["key"]): f"{rid}/{r['key']}.{SK.KINDS[r['kind']]['ext']}" for r in (ledger or {}).get("rows") or []
            if r.get("state") in PAID and r.get("kind") in SK.KINDS}


def _outputs(**kv):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write("".join(f"{k}={v}\n" for k, v in kv.items()))


def _summary(line):
    """One line on the run's summary page (S6: a refused tap says why there)."""
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write(line + "\n\n")


def _unzip(files, dest):
    for n, b in files.items():
        p = os.path.realpath(os.path.join(dest, n))
        if not p.startswith(os.path.realpath(dest) + os.sep): raise Refused(f"artifact file {n!r} leaves its folder")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(b)


def gate(branch_dir, out_dir, api=None, this_run=None):
    """GATE: the card and workflow of the started commit checked, every earlier run counted, this run's ceiling handed in out/gate.json. Reads only."""
    def no(why):
        print(f"Sample: {why} - nothing is made"); _summary(f"Sample: {why} - nothing is made"); _outputs(go="false", step="", prev="false")
        return {"go": False, "why": why}
    card_p = os.path.join(branch_dir, "samples", "card.json")
    if not os.path.isfile(card_p): return no("No card on this branch")
    theirs, mine = os.path.join(branch_dir, ".github", "workflows", WORKFLOW), os.path.join(ROOT, ".github", "workflows", WORKFLOW)
    if not os.path.isfile(theirs) or open(theirs, "rb").read() != open(mine, "rb").read(): return no("this branch's sample.yml is not main's")
    raw = open(card_p, "rb").read(); probs = check_card(raw)
    if probs: return no("the card: " + "; ".join(probs[:5]))
    c, h = json.loads(raw), card_hash(raw); step, cid = c["step"], c["card_id"]
    this_run = str(this_run or core.env("GITHUB_RUN_ID"))
    try:
        api = api or _hub(); past = past_spend(api, core.store().rows("Cost_Log"), this_run)
        if any(v["card_hash"] and v["card_hash"] != h for v in past.values() if v["card_id"] == cid and v["step"] == step):
            raise Refused(f"card {cid} {step} was run with other words: give changed words a new card_id")
        prev, known = [], {}
        for rid in c["prev_runs"]:
            v = past.get(rid)
            if not v or v["card_id"] != cid or v["step"] not in STEPS[:STEPS.index(step)] or not (v["facts"]["ledger"] or v["facts"]["roles"]):
                raise Refused(f"run {rid} is no earlier-step run of card {cid} that bought anything")
            if not v["facts"]["bought"]: raise Refused(f"the files of run {rid} are gone (kept 3 days)")
            prev.append((rid, v["facts"]["bought"])); known.update(_known(rid, v["facts"]["ledger"]))
        before = STEPS[STEPS.index(step) - 1]
        if step not in FIRST and before not in {past[rid]["step"] for rid, _ in prev}: raise Refused(f"step {step} of card {cid} before {before} is counted")
        probs = check_card(raw, known)
        if probs: raise Refused("the card: " + "; ".join(probs[:5]))
    except Refused as e: return no(str(e))
    from whatifs import governor
    rate, skip = _rate(core.S("USD_INR", float)), held(past, cid, step)
    room = governor.remaining_inr() - sum(max(0.0, v["inr"] - v["facts"]["rows_inr"]) for v in past.values())      # S4: counted, not yet in Cost_Log
    ceil = ceiling(step, past, room, rate, cid)      # never past the month's room under his cap
    if ceil <= 0: return no("no money is left under the stops")
    need = sum(BOUND_USD[i["kind"]] for i in c["items"] if i["key"] not in skip) * rate
    if need > ceil + 1e-9: return no(f"the card's purchases at their bounds, Rs {need:.2f}, pass this run's ceiling Rs {ceil:.2f}")
    for rid, art in prev: _unzip(api.files(art["id"]), os.path.join(out_dir, "prev", rid))
    g = {"run_id": this_run, "card_id": cid, "step": step, "card_hash": h, "ceiling_inr": round(ceil, 2), "usd_inr": rate,
         "bounds": dict(BOUND_USD), "held": skip, "prev_runs": [rid for rid, _ in prev], "known": known}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "card.json"), "wb") as f: f.write(raw)      # BUY reads this copy, its hash in gate.json: never the branch
    with open(os.path.join(out_dir, "gate.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(g, f, indent=1)
    _outputs(go="true", step=step, prev="true" if prev else "false")
    print(f"Sample: card {cid}, step {step}, ceiling Rs {g['ceiling_inr']:.2f}")
    return dict(g, go=True)


# ------------------------------------------------------------------ BUY (R13 (2), M0 v3 T-C): main buys; the keys never reach branch code
def _put(path, data):
    """Written whole or not at all (a temp file, then os.replace)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f: f.write(data if isinstance(data, bytes) else (json.dumps(data, indent=1) + "\n").encode("utf-8"))
    os.replace(path + ".part", path)


def _source(key, bought, known_dir, known):
    """(bytes, mime) of a start or reference picture: this run's own bought/<key>.png, else the prev run's file GATE fetched; None if neither is there.
    KEPT: the repository's own sheet of the man; a file that is not the one that was bought = None (nothing is drawn of another man)."""
    if key in KEPT:
        from whatifs import looks
        data = looks.kept_sheet(KEPT[key])[0]; return (data, "image/png") if data else None
    paths = [os.path.join(bought, f"{key}.png")] + ([os.path.join(known_dir, known[key])] if key in known else [])
    for p in paths:
        if os.path.realpath(p).startswith((os.path.realpath(bought) + os.sep, os.path.realpath(known_dir) + os.sep)) and os.path.isfile(p):
            with open(p, "rb") as f: return f.read(), MIME[p.rsplit(".", 1)[1]]
    return None


def _seed(key):
    """One seed a key (the desk, 18 Dec): a retry "#n" is another take, the same key asked again the same take."""
    return zlib.crc32(key.encode()) % 2**31


def buy(card, gate, known_dir, out_dir, call=None, now=time.monotonic):
    """BUY: the items of GATE's copy of the card, in order, each ONE call of its kind through main's table (samplekinds.call; never a loop). Held, nothing
    asked: a key an earlier run of this card and step asked, a kind that cost more than its bound in this run, a start or reference not bought, an item
    whose bound would take the count past the gate's ceiling; after minute 40: clock. The ledger (out/ledger/ledger.json) is written before and after
    every call; files go to out/bought/<key>.<ext> (+ <key>.json: the seller's extra). Returns the ledger."""
    call = call or SK.call
    t0 = now()
    raw = card if isinstance(card, bytes) else str(card).encode("utf-8")
    if card_hash(raw) != gate.get("card_hash"): raise Refused("the card is not the card GATE checked: nothing is asked")
    known = gate.get("known") or {}
    probs = check_card(raw, known)
    if probs: raise Refused("the card: " + "; ".join(probs[:5]))
    c, rate, ceil, skip = json.loads(raw), _rate(gate.get("usd_inr")), float(gate["ceiling_inr"]), set(gate.get("held") or [])
    bought, led = os.path.join(out_dir, "bought"), os.path.join(out_dir, "ledger", "ledger.json")
    L = {"run_id": str(gate["run_id"]), "card_id": c["card_id"], "step": c["step"], "card_hash": gate["card_hash"], "usd_inr": rate, "rows": []}
    over = set(); os.makedirs(bought, exist_ok=True); _put(led, L)
    for it in c["items"]:
        key, kind = it["key"], it["kind"]; k = SK.KINDS[kind]; bound = BOUND_USD[kind]
        row = {"key": key, "kind": kind, "state": "held", "bound_usd": bound, "usd": 0.0, "model": k["model"], "file": "", "why": ""}
        L["rows"].append(row)
        names = it.get("refs", []) + ([it["start"]] if "start" in it else [])
        srcs = {s: _source(s, bought, known_dir, known) for s in names}
        if key in skip: row["why"] = "asked by an earlier run of this card and step"
        elif kind in over: row["why"] = f"{kind} cost more than its bound in this run"
        elif any(v is None for v in srcs.values()): row["why"] = "source not bought: " + ", ".join(s for s, v in srcs.items() if v is None)
        elif count_inr(L) + bound * rate > ceil + 1e-9: row["why"] = f"past the ceiling Rs {ceil:.2f}"
        elif now() - t0 > BUY_MOST_S: row["state"], row["why"] = "clock", "after minute 40"
        else:
            row["state"] = "asked"; _put(led, L)
            try: got = call(kind, it["text"], start=srcs.get(it.get("start")), refs=[srcs[s] for s in it.get("refs", [])], voice=it.get("voice"), seed=_seed(key), **({"stability": it["stability"]} if "stability" in it else {}))
            except Exception as e: got = {"state": "unsettled", "why": f"the call raised {type(e).__name__}"}      # never its text: it may hold a key
            st, usd, data = got.get("state"), got.get("usd"), got.get("data")
            row["model"], row["why"] = str(got.get("model") or k["model"]), str(got.get("why") or "")[:200]
            if st == "paid" and isinstance(data, bytes) and data:
                _put(os.path.join(bought, f"{key}.{k['ext']}"), data); row["file"] = f"{key}.{k['ext']}"
                if got.get("extra") is not None: _put(os.path.join(bought, f"{key}.json"), got["extra"])
                usd = float(usd) if isinstance(usd, (int, float)) and not isinstance(usd, bool) and 0 <= usd < float("inf") else bound      # no figure: the bound
                if usd > 3 * bound:      # R15 S4: counted and booked at 3 x bound; S4b: the real figure kept in its own field, named in the why
                    row["usd"], row["usd_measured"], row["state"], row["why"] = 3 * bound, usd, "unsettled", f"measure USD {usd:.2f} past 3x bound: read the bill"
                else: row["usd"], row["state"] = usd, ("over" if usd > bound + 1e-9 else "paid")
                if row["state"] != "paid": over.add(kind)
            elif st == "failed": row["state"] = "failed"
            else: row["state"] = "unsettled"
        _put(led, L)
        print(f"BUY {key}: {row['state']} {row['why']}".rstrip())
    return L


# ------------------------------------------------------------------ BOOK and SEND
def book(ledgers, cost=None):
    """BOOK: each counted ledger row whose purchase has no Cost_Log row yet (R1: a key is booked once; a BOOK that died partway is finished by
    the next) - asked and unsettled at the bound (basis "bound"), paid and over at the measure, under the provider main's table names. Returns the rows booked."""
    cost = cost or core.cost
    usd = [[_usd(r) for r in _rows(L)] for L in ledgers]      # every row checked before the first is booked (S3)
    for L, us in zip(ledgers, usd, strict=True):
        if us and not all(isinstance(L.get(f), str) and L[f] for f in ("run_id", "card_id", "step")): raise Refused("ledger: missing run_id, card_id or step")
    have = {(str(r.get("episode_id")), str(r.get("role"))) for r in core.store().rows("Cost_Log")}
    n = 0
    for L, us in zip(ledgers, usd, strict=True):
        ep = f"{SAMPLE_EP}{L.get('run_id')}"
        for r, u in zip(_rows(L), us, strict=True):
            at = COUNT_AT[r["state"]]; role = f"sample:{L['card_id']}:{L['step']}:{r['key']}"
            if u is None or (ep, role) in have: continue
            cost(f"sample_{r['kind']}", SK.KINDS[r["kind"]]["provider"], 1, u,
                 episode=ep, role=role, basis="bound" if at == "bound" else "measured", model=str(r.get("model") or ""))
            have.add((ep, role)); n += 1
    core.flush_costs()
    if core._cost_buf: raise RuntimeError(f"{len(core._cost_buf)} cost rows were not written: the next BOOK writes them")
    return n


def send(folder, upload=None):
    """SEND: each file for_owner.json names, into his Drive as a PRIVATE file (no link opened). No for_owner.json: nothing is sent."""
    from whatifs import publish
    upload = upload or publish.drive_upload
    fo = os.path.join(folder, "for_owner.json")
    if not os.path.isfile(fo): print("no for_owner.json: nothing sent"); return []
    names = json.load(open(fo, encoding="utf-8")); base = os.path.realpath(folder)
    paths = [os.path.realpath(os.path.join(folder, n)) for n in names] if isinstance(names, list) and all(isinstance(n, str) for n in names) else None
    if paths is None or any(not (p.startswith(base + os.sep) and os.path.isfile(p)) for p in paths): raise Refused("for_owner.json must name files of its own folder")
    return [upload(p, f"SAMPLE {os.path.basename(p)}", public=False, parent=None)[0] for p in paths]


@contextmanager
def _guard(writes):
    """Every request but a GET must be one of this command's own writes (method, host, path); any other raises before it leaves."""
    real = requests.Session.request
    def request(self, method, url, *a, **k):
        m, u = str(method).upper(), urlsplit(str(url))
        if m != "GET" and not any(m == wm and u.hostname == host and re.fullmatch(path, u.path) for wm, host, path in writes):
            raise Refused(f"refused: {m} {u.hostname}{u.path} is no write of this command")
        return real(self, method, url, *a, **k)
    requests.Session.request = request
    try: yield
    finally: requests.Session.request = real


def main(argv=None):
    """python -m whatifs.samples gate <branch dir> [out dir] | buy <gate dir> [prev dir] [out dir] | book <ledger.json>... | send <folder>"""
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] not in WRITES or len(a) < 2:
        print("usage: python -m whatifs.samples gate <branch dir> [out dir] | buy <gate dir> [prev dir] [out dir] | book <ledger.json>... | send <folder>"); return 2
    with _guard(WRITES[a[0]]):
        if a[0] == "gate": return 0 if gate(a[1], a[2] if len(a) > 2 else "out")["go"] else 1      # S6: a refused tap ends red
        elif a[0] == "buy":
            _put(os.path.join(a[3] if len(a) > 3 else "out", "ledger", "ledger.json"), {"run_id": os.environ.get("GITHUB_RUN_ID", ""), "rows": []})      # R15 S1: before anything is read
            g = json.load(open(os.path.join(a[1], "gate.json"), encoding="utf-8"))
            with open(os.path.join(a[1], "card.json"), "rb") as f: raw = f.read()
            L = buy(raw, g, a[2] if len(a) > 2 else "prev", a[3] if len(a) > 3 else "out")
            for r in L["rows"]:
                if r["state"] != "paid": _summary(f"BUY {r['key']} ({r['kind']}): {r['state']} {r['why']}".rstrip())
            return 0 if all(r["state"] == "paid" for r in L["rows"]) else 1      # the run's page names each item that was not paid
        elif a[0] == "send":
            n = len(send(a[1])); print(f"sent {n} private file(s)")
            if not n: _summary("SEND: nothing was sent to his Drive - no file came from BUY or ASSEMBLE"); return 1      # R15 S6: no green run that delivered nothing
        else:
            this_run, api = core.env("GITHUB_RUN_ID"), _hub()
            earlier = [f["ledger"] for f in (_facts(api, str(r["id"]), []) for r in api.runs() if str(r["id"]) != this_run) if f["ledger"]]
            print(f"booked {book(earlier + [json.load(open(p, encoding='utf-8')) for p in a[1:]])} cost row(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

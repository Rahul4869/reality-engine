"""The desk's sample runs (workflow Sample): the gate, the books and his private copy, on main's own prices and stops. See docs/CURRENT/SYSTEM.md."""
import hashlib, io, json, os, re, sys, zipfile
from contextlib import contextmanager
from urllib.parse import urlsplit
import requests
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_EP = "SMP"                    # Cost_Log episode id SMP<run id> (never "SP...": specials.spent_this_month counts those as specials)
RUN1_MOST_INR = 300.0                # run 1 (r1s1 + r1s2) of EVERY card together (D:136; ruling R4)
BOTH_MOST_INR = 500.0                # run 1 and run 2 of every card together
USD_INR_FLOOR = 99.0                 # a row counts at the higher of the live USD_INR cell and this (core.DEFAULTS["USD_INR"])
BOUND_USD = {"pic_google": 0.10, "pic_plain": 0.003, "clip_768_5s": 0.175, "clip_480_5s": 0.10, "voice_el_v4": 0.04, "voice_el_turbo": 0.02,
             "voice_google": 0.05, "music_1min": 0.6, "clip_happywan_480_5s": 0.25,
             "clip_h3max_768_5s": 0.45, "clip_muse_720_5s": 0.40}      # the most one call can cost (plan H, ruling R12; the maker gets them only from gate.json)
COUNT_AT = {"asked": "bound", "unsettled": "bound", "paid": "usd", "over": "usd", "failed": None, "refused": None, "clock": None, "held": None}
RUN1 = ("r1s1", "r1s2")
STAGE1_KEYS = ("sheet_B", "sheet_A", "V1.fig1", "V1.fig2", "V1.plain1", "V1.plain2", "V2.fig1", "V2.fig2", "V2.plain1", "V2.plain2",
               "V3.fig1", "V3.fig2", "M.fig1", "M.fig2")
CARD_MOST_BYTES, MOST_TRIES, WORKFLOW = 8000, 3, "sample.yml"
NO_LINK = ("http", "youtube.com", "youtu.be")
API = "https://api.github.com"
WRITES = {"gate": [("POST", "oauth2.googleapis.com", r"/token")],
          "book": [("POST", "oauth2.googleapis.com", r"/token"), ("POST", "sheets.googleapis.com", r"/v4/spreadsheets/[^/]+/values/Cost_Log!A1:append")],
          "send": [("POST", "oauth2.googleapis.com", r"/token"), ("POST", "www.googleapis.com", r"/upload/drive/v3/files"),
                   ("PUT", "www.googleapis.com", r"/upload/drive/v3/files")]}      # core.google_access, SheetStore.append, publish.drive_upload (public=False)


class Refused(Exception):
    """A run that cannot be counted, or a card or step that fails its check: nothing is asked."""


# ------------------------------------------------------------------ the card (plan section 4)
def _text(most): return lambda v: isinstance(v, str) and len(v) <= most
def _texts(n, most): return lambda v: isinstance(v, list) and len(v) == n and all(_text(most)(x) for x in v)
def _named(names, most): return lambda v: isinstance(v, dict) and set(v) == set(names) and all(_text(most)(x) for x in v.values())
def _opening(v):
    return (isinstance(v, dict) and set(v) == {"id", "figure_shots", "plain_shots", "title"} and isinstance(v["id"], str)
            and bool(re.fullmatch(r"[a-z0-9-]{1,40}", v["id"])) and _texts(2, 400)(v["figure_shots"]) and _texts(2, 400)(v["plain_shots"]) and _text(60)(v["title"]))
def _retry(v): return isinstance(v, list) and len(v) <= 8 and len(set(map(str, v))) == len(v) and all(k in STAGE1_KEYS for k in v)
R1S1 = {"looks": _named(("A", "B"), 400), "sheet": _text(600), "figure": _text(400), "opening": _opening}
FIELDS = {"r1s1": R1S1, "r1s2": dict(R1S1, voice_text=_text(500), voices=_named(("el1", "el2", "google"), 40), clip_prompts=_named(("V1", "V2"), 300),
                                     music=_text(300), retry=_retry)}


def check_card(card, tries=None):
    """The card's problems ([] = whole). `card` is the file's bytes (a dict is dumped as written); `tries` = {stage-1 key: tries made} from earlier ledgers."""
    raw = card if isinstance(card, bytes) else (card if isinstance(card, str) else json.dumps(card, indent=1, ensure_ascii=False)).encode("utf-8")
    p = []
    if len(raw) > CARD_MOST_BYTES: p.append(f"the card is {len(raw)} bytes (at most {CARD_MOST_BYTES})")
    if any(b not in (10, 13) and not 32 <= b <= 126 for b in raw): p.append("the card is not printable ASCII")
    p += [f"the card holds {w!r}" for w in NO_LINK if w in raw.decode("utf-8", "replace").lower()]
    try: c = json.loads(raw.decode("utf-8", "replace"))
    except ValueError: return p + ["the card is not JSON"]
    if not isinstance(c, dict): return p + ["the card is not a JSON object"]
    step = c.get("step")
    if step == "r2": return p + ["step r2: its card is typed with run 2 (plan S8); refused until then"]
    if step not in FIELDS: return p + [f"step {step!r} is not r1s1 or r1s2"]
    want = {"card_id", "step", "prev_runs"} | set(FIELDS[step])
    p += [f"missing: {k}" for k in sorted(want - set(c))] + [f"not a field of {step}: {k}" for k in sorted(set(c) - want)]
    if not (isinstance(c.get("card_id"), str) and re.fullmatch(r"[a-z0-9-]{4,40}", c["card_id"])): p.append("card_id: 4-40 of a-z, 0-9, -")
    pr = c.get("prev_runs")
    if step == "r1s1" and pr != []: p.append("prev_runs: [] for r1s1")
    if step != "r1s1" and not (isinstance(pr, list) and 1 <= len(pr) <= 3 and all(isinstance(x, str) and re.fullmatch(r"[0-9]{1,20}", x) for x in pr)):
        p.append("prev_runs: 1-3 run ids (digits) of this card's previous step")
    p += [f"{k}: wrong shape or too long" for k, ok in FIELDS[step].items() if k in c and not ok(c[k])]
    if isinstance(c.get("retry"), list):
        p += [f"retry {k}: try {(tries or {}).get(k, 0) + 1} is past {MOST_TRIES}" for k in c["retry"] if (tries or {}).get(k, 0) + 1 > MOST_TRIES]
    return p


def card_hash(raw): return hashlib.sha256(raw).hexdigest()


# ------------------------------------------------------------------ the count (plan section 3; ruling R1)
def _rate(v):
    try: return max(float(v), USD_INR_FLOOR)
    except (TypeError, ValueError): return USD_INR_FLOOR


def count_inr(ledger):
    """Rupees a ledger counts: asked and unsettled at the bound, paid and over at the measure, failed, refused, clock, held 0; times its rate (at least 99)."""
    usd = 0.0
    for r in ledger.get("rows") or []:
        if r.get("state") not in COUNT_AT: raise Refused(f"ledger row {r.get('key')!r}: unknown state {r.get('state')!r}")
        at = COUNT_AT[r["state"]]
        if at: usd += float(r["bound_usd"] if at == "bound" else r["usd"])
    return usd * _rate(ledger.get("usd_inr"))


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
    """What one earlier run left: its ledger (sample-ledger-1), its gate figures (sample-gate-1), its make job skipped or never run, its Cost_Log rows."""
    arts = {a["name"]: a for a in api.artifacts(run_id) if not a.get("expired")}
    def js(name):
        if name not in arts: return None
        got = [v for k, v in sorted(api.files(arts[name]["id"]).items()) if k.endswith(".json")]
        return json.loads(got[0]) if got else None
    make = [j for j in api.jobs(run_id) if j.get("name") == "make"]
    mine = [r for r in rows if str(r.get("episode_id")) == f"{SAMPLE_EP}{run_id}"]
    return {"ledger": js("sample-ledger-1"), "gate": js("sample-gate-1"), "make_skipped": not make or make[0].get("conclusion") == "skipped",
            "rows_inr": sum(float(r.get("inr") or 0) for r in mine), "roles": [str(r.get("role") or "") for r in mine], "full": arts.get("sample-full")}


def past_spend(api, sheet_rows, this_run):
    """{run id: {"inr", "step", "card_id", "card_hash", "facts"}} of every OTHER run of sample.yml, counted by the first that exists (R1, R4): its ledger
    (at the higher of the ledger and its Cost_Log rows); its make job skipped or never run (its rows, 0); its gate's full ceiling (or its rows, if
    higher); its rows alone. None of them: Refused - nothing is asked."""
    out = {}
    for run in api.runs():
        rid = str(run["id"])
        if rid == str(this_run): continue
        f = _facts(api, rid, sheet_rows)
        if f["ledger"] is not None: inr, src = max(f["rows_inr"], count_inr(f["ledger"])), f["ledger"]
        elif f["make_skipped"]: inr, src = f["rows_inr"], {}
        elif f["gate"] is not None: inr, src = max(f["rows_inr"], float(f["gate"]["ceiling_inr"])), f["gate"]
        elif f["roles"]: inr, src = f["rows_inr"], {}
        else: raise Refused(f"run {rid} cannot be counted")
        role = (f["roles"][0].split(":") + ["", "", ""])[:3] if f["roles"] else ["", "", ""]
        out[rid] = {"inr": inr, "step": src.get("step") or role[2], "card_id": src.get("card_id") or role[1], "card_hash": src.get("card_hash") or "", "facts": f}
    return out


def ceiling(step, past, room):
    """This run's ceiling: run 1 at most RUN1_MOST_INR less run 1 of every card, both runs at most BOTH_MOST_INR less all, never past the month's room; never below 0."""
    every = sum(v["inr"] for v in past.values()); run1 = sum(v["inr"] for v in past.values() if v["step"] in RUN1)
    return max(0.0, min([BOTH_MOST_INR - every, room] + ([RUN1_MOST_INR - run1] if step in RUN1 else [])))


def _asked(past, card_id, steps):
    """[(key, try)] the ledgers of this card's earlier runs of these steps asked (asked, unsettled, paid, over)."""
    return [(r["key"], int(r.get("try") or 1)) for v in past.values() if v["card_id"] == card_id and v["step"] in steps
            for r in (v["facts"]["ledger"] or {}).get("rows") or [] if COUNT_AT.get(r.get("state"))]


def held(past, card_id, step):
    """The purchases ("key#try") an earlier run of the same card and step already asked: the maker never asks them again."""
    return sorted({f"{k}#{t}" for k, t in _asked(past, card_id, (step,))})


def _outputs(**kv):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a", encoding="utf-8") as f: f.write("".join(f"{k}={v}\n" for k, v in kv.items()))


def _unzip(files, dest):
    for n, b in files.items():
        p = os.path.realpath(os.path.join(dest, n))
        if not p.startswith(os.path.realpath(dest) + os.sep): raise Refused(f"artifact file {n!r} leaves its folder")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f: f.write(b)


def gate(branch_dir, out_dir, api=None, this_run=None):
    """GATE: the card and workflow of the started commit checked, every earlier run counted, this run's ceiling handed in out/gate.json. Reads only."""
    def no(why):
        print(f"Sample: {why} - nothing is made"); _outputs(go="false", step="", prev="false"); return {"go": False, "why": why}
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
        tries = {}
        for k, t in _asked(past, cid, RUN1): tries[k] = max(tries.get(k, 0), t)
        probs = check_card(raw, tries)
        if probs: raise Refused("the card: " + "; ".join(probs[:5]))
        prev = []
        for rid in c["prev_runs"]:
            v = past.get(rid)
            if not v or v["card_id"] != cid or v["step"] != "r1s1" or not (v["facts"]["ledger"] or v["facts"]["roles"]):
                raise Refused(f"run {rid} is no stage-1 run of card {cid} that bought anything")
            if not v["facts"]["full"]: raise Refused(f"the pictures of run {rid} are gone (kept 3 days)")
            prev.append((rid, v["facts"]["full"]))
    except Refused as e: return no(str(e))
    from whatifs import governor
    ceil = ceiling(step, past, governor.remaining_inr())      # never past the month's room under his cap
    if ceil <= 0: return no("no money is left under the stops")
    for rid, art in prev: _unzip(api.files(art["id"]), os.path.join(out_dir, "prev", rid))
    g = {"run_id": this_run, "card_id": cid, "step": step, "card_hash": h, "ceiling_inr": round(ceil, 2), "usd_inr": _rate(core.S("USD_INR", float)),
         "bounds": dict(BOUND_USD), "held": held(past, cid, step), "prev_runs": [rid for rid, _ in prev]}
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gate.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(g, f, indent=1)
    _outputs(go="true", step=step, prev="true" if prev else "false")
    print(f"Sample: card {cid}, step {step}, ceiling Rs {g['ceiling_inr']:.2f}")
    return dict(g, go=True)


# ------------------------------------------------------------------ BOOK and SEND
def book(ledgers, cost=None):
    """BOOK: each counted ledger row whose purchase has no Cost_Log row yet (R1: a key is booked once; a BOOK that died partway is finished by
    the next) - asked and unsettled at the bound (basis "bound"), paid and over at the measure. A dry ledger books nothing. Returns the rows booked."""
    cost = cost or core.cost
    have = {(str(r.get("episode_id")), str(r.get("role"))) for r in core.store().rows("Cost_Log")}
    n = 0
    for L in ledgers:
        if L.get("dry"): print("dry ledger: nothing booked"); continue
        ep = f"{SAMPLE_EP}{L['run_id']}"
        for r in L.get("rows") or []:
            if r.get("state") not in COUNT_AT: raise Refused(f"ledger row {r.get('key')!r}: unknown state {r.get('state')!r}")
            at = COUNT_AT[r["state"]]; role = f"sample:{L['card_id']}:{L['step']}:{r['key']}#{int(r.get('try') or 1)}"
            if not at or (ep, role) in have: continue
            cost(f"sample_{r['kind']}", "google" if r["kind"] in ("pic_google", "voice_google") else "fal", 1, float(r["bound_usd"] if at == "bound" else r["usd"]),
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
    """python -m whatifs.samples gate <branch dir> [out dir] | book <ledger.json>... | send <folder>"""
    a = list(sys.argv[1:] if argv is None else argv)
    if not a or a[0] not in WRITES or len(a) < 2:
        print("usage: python -m whatifs.samples gate <branch dir> [out dir] | book <ledger.json>... | send <folder>"); return 2
    with _guard(WRITES[a[0]]):
        if a[0] == "gate": gate(a[1], a[2] if len(a) > 2 else "out")
        elif a[0] == "send": print(f"sent {len(send(a[1]))} private file(s)")
        else:
            this_run, api = core.env("GITHUB_RUN_ID"), _hub()
            earlier = [f["ledger"] for f in (_facts(api, str(r["id"]), []) for r in api.runs() if str(r["id"]) != this_run) if f["ledger"]]
            print(f"booked {book(earlier + [json.load(open(p, encoding='utf-8')) for p in a[1:]])} cost row(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

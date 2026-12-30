"""JOB 2B N1 (finishes LIVE_AUDIT M3; audit rows A2/A3): an idle tick inside its first minute. GitHub bills a job by the started minute, and 24-27
ticks a day at 3 started minutes each used more than the free month by themselves. The live idle tick spent 85.3 s in the app (median of 125 idle
ticks, 5-10 Dec, saved logs) on 101 Sheet requests (median); run 48602839556: {"n": 109, "busiest_minute": 51} - over the store's pace of 50 reads
a minute. On this file's stub of Google (LAT seconds a request) the same code sent one request for each tab it read, and read tabs again that it had
not written, its 10-second read memory having run out between. MENDED: the tick reads the tabs it reads in every tick in ONE request (values:batchGet)
and keeps what it read for core.TICK_READ_KEEP_S; a write of its own still forgets its tab, and every write still reads its row fresh.
THE BAR: a tick with something due behaves exactly as before. For each kind of due work the tick starts (a video slot, a release, a Short, a waiting
approval that ran out, a retry, the month close, the learning hand-off) the same tick on the same Sheet, with the batch and without it, returns the
same action, starts the same jobs and writes the same tabs in the same order - and the job is really started."""
import copy, json, re, time, datetime as dt
import pytest
from whatifs import core

LAT = 0.45      # seconds one Sheet request takes on the stub's clock (the live idle tick: 85.3 s of app for 101 requests, pacing waits included)

class _Resp:
    def __init__(self, body): self.status_code = 200; self._b = body; self.text = json.dumps(body)
    def json(self): return self._b

def _tab(url):
    tail = url.split("/spreadsheets/SIM", 1)[1]
    return re.split(r"[!:?]", tail.split("/values/", 1)[1], maxsplit=1)[0] if "/values/" in tail else ("batchGet" if "batchGet" in tail else tail.split("?")[0])

def _on_sheet(monkeypatch, hold=True):
    """The fixture's store, as it stands, copied into a stub of Google; the tick then runs on a real core.SheetStore whose requests go to the stub.
    The clock runs LAT seconds a request (so the 10-second read memory runs out as it does live); a sleep moves the clock. Returns (G, sent, dispatched)."""
    G = {t: [list(core.TABS[t])] + [[r.get(c, "") for c in core.TABS[t]] for r in core.store().rows(t)] for t in core.TABS}
    sent, added, real = [], [0.0], time.monotonic
    def answer(method, url, **kw):
        added[0] += LAT; tab = _tab(url); sent.append((method, tab))
        if method == "GET" and tab == "batchGet":
            return _Resp({"valueRanges": [{"values": copy.deepcopy(G[r.strip("'")])} for r in kw["params"]["ranges"]]})
        if method == "GET" and tab in G: return _Resp({"values": copy.deepcopy(G[tab])})
        if method == "GET": return _Resp({"sheets": [{"properties": {"title": t, "sheetId": i, "gridProperties": {"columnCount": 60}}} for i, t in enumerate(G)]})
        if url.endswith("/values:batchUpdate"):                                 # 26 Dec 2026: update() writes only the cells that changed, in one request
            sent.pop()
            for x in kw["json"]["data"]:
                t, col, n = re.match(r"'?(\w+)'?!([A-Z]+)(\d+)$", x["range"]).groups(); c = 0; n = int(n)
                for ch in col: c = c * 26 + ord(ch) - 64
                while len(G[t]) < n: G[t].append([])
                row = G[t][n - 1]; row += [""] * (c - len(row)); row[c - 1] = x["values"][0][0]
                if sent[-1:] != [(method, t)]: sent.append((method, t))
            return _Resp({})
        if tab in G and ":append" in url: G[tab].extend(kw["json"]["values"])
        elif tab in G and ":clear" in url: G[tab][1:] = []
        elif tab in G and method == "PUT":
            n = int(re.search(r"!A(\d+)", url).group(1)); vals = kw["json"]["values"]
            while len(G[tab]) < n - 1 + len(vals): G[tab].append([])
            G[tab][n - 1:n - 1 + len(vals)] = vals
        return _Resp({})
    monkeypatch.setattr(core.requests, "request", answer); monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core.time, "monotonic", lambda: real() + added[0]); monkeypatch.setattr(core.time, "sleep", lambda s: added.__setitem__(0, added[0] + s))
    monkeypatch.setattr(core, "_SHEET_CALLS", {"n": 0, "quota": 0, "minute": {}, "failed": 0})
    if not hold: monkeypatch.setattr(core.SheetStore, "hold", lambda self, tabs, keep_s: 0, raising=False)      # the tick as it was: no batch, the 10-second memory
    monkeypatch.setattr(core, "_store", core.SheetStore("SIM")); core._settings_cache = None
    from whatifs import builds as BLD
    dispatched = []; monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs=None, *a, **k: dispatched.append((wf, dict(inputs or {}))) or True)
    return G, sent, dispatched

def _rows(G, tab): return [dict(zip(G[tab][0], r)) for r in G[tab][1:]]

def _live(setting):
    """The shipped switches (the live Sheet holds the defaults): every switch the older tests turn off is put back to its default."""
    from tests import conftest as CF
    keys = {k for n in dir(CF) if n.startswith("OLD_") and isinstance(getattr(CF, n), dict) for k in getattr(CF, n)} | {"LADDER_ON", "DEEP_TRIAL_ON", "DUTIES_ON"}
    for k in sorted(keys):
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])
    setting("VOICE", "A")

def _tick(monkeypatch, hold, local, d):
    """One tick on a stub of Google that holds `d` (a copy of the offline store's tabs), with the batch or without it."""
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    local.d = copy.deepcopy(d); monkeypatch.setattr(core, "_store", local); FIN.forget(); core._settings_cache = None
    G, sent, dispatched = _on_sheet(monkeypatch, hold)
    a = MG.tick()
    with core._lock: core._logbuf.clear()
    return a, G, sent, dispatched

def _rereads(sent):
    """Reads of a tab this tick had read and not written since - the read that update() makes just before its write (the overwrite guard) excepted."""
    seen, out = set(), []
    for i, (m, t) in enumerate(sent):
        if m != "GET": seen.discard(t); continue
        if t == "batchGet": continue
        nxt = sent[i + 1] if i + 1 < len(sent) else ("", "")
        if t in seen and not (nxt[0] != "GET" and nxt[1] == t): out.append(t)
        seen.add(t)
    return out

def test_an_idle_tick_reads_its_tabs_in_one_request_and_never_reads_a_tab_again_it_did_not_write(monkeypatch, setting):
    from whatifs import manage as MG
    _live(setting); setting("PRODUCE_AHEAD_HOURS", "0")                         # JOIN4 J2: no long slot inside the production window, at any hour the test runs (born at 01:26 UTC, 39 h before the next slot;
    MG.tick()                                                                   # inside the 30-hour window the ladder's gate runs - its reads are not the idle tick's). The first tick of the day did its daily work: the next one is the idle tick of every half hour
    local = core.store(); d = copy.deepcopy(local.d)
    a, G, sent, dispatched = _tick(monkeypatch, True, local, d)
    assert a == {"action": "idle"} and dispatched == [], (a, dispatched)
    reads = [t for m, t in sent if m == "GET"]
    assert reads.count("batchGet") == 1 and _rereads(sent) == [], (reads, _rereads(sent))
    singles = [t for t in reads if t != "batchGet"]                            # JOIN4 J2: every tab, the batch's or not - a461974's Packaging_Tests was read alone in every tick
    writes = {t for m, t in sent if m != "GET"}
    assert not [t for t in singles if t not in writes], f"a tab was read alone though this tick never wrote it: {singles}"
    assert len(reads) <= 12 and core.sheet_calls()["busiest_minute"] < core.SHEET_PER_MIN, (len(reads), reads, core.sheet_calls())
    b, _G, sent_b, _d = _tick(monkeypatch, False, local, d)                          # the same tick without the batch: the requests it saves, measured on the same stub
    assert b == a and len([1 for m, _ in sent_b if m == "GET"]) > 2 * len(reads), (len(sent_b), len(sent))

def test_the_batch_is_one_request_kept_for_the_tick_and_a_write_still_forgets_its_tab(monkeypatch):
    core.store().append("Episodes", [{"episode_id": "E1", "status": "LIVE"}])
    G, sent, _d = _on_sheet(monkeypatch)
    sh = core.store(); assert sh.hold(["Episodes", "Specials"], core.TICK_READ_KEEP_S) == 2 and sent == [("GET", "batchGet")]
    core.time.sleep(core.TICK_READ_KEEP_S - 5)                                  # far past the 10-second memory, inside the tick's
    assert [r["episode_id"] for r in sh.rows("Episodes")] == ["E1"] and sh.rows("Specials") == [] and len(sent) == 1, sent
    sh.append("Episodes", [{"episode_id": "E2", "status": "LIVE"}])            # its own write: the tab is forgotten and read again
    assert [r["episode_id"] for r in sh.rows("Episodes")] == ["E1", "E2"] and sent[-1] == ("GET", "Episodes"), sent
    assert sh.update("Specials", "id", "nope", {"status": "X"}) is False and sent[-1] == ("GET", "Specials")      # a write still reads Google fresh
    core.time.sleep(core.TICK_READ_KEEP_S + 1); n = len(sent); sh.rows("Episodes"); assert len(sent) == n + 1        # past the tick's keep: asked again
    assert core.LocalStore(str(core.WORK) + "/none.json").hold(["Episodes"], 60) == 0                            # the offline store keeps nothing

def _due_short(monkeypatch, setting):
    for k, v in (("SHORTS_TRACK_ON", "TRUE"), ("SHORTS_NEED_MASTERS", "FALSE"), ("SHORTS_START_HOUR_IST", "0"), ("SHORTS_LAST_DISPATCH", "")): setting(k, v)
    from whatifs import shorts2 as SH2
    monkeypatch.setattr(SH2, "due", lambda now=None: True)                     # a Short is due (its own rules have their tests); the tick starts it

def _slot(setting):
    setting("PRODUCE_AHEAD_HOURS", "10000"); setting("OWNER_NEXT_PREMISE", "What if the Moon were twice as close?")
    from whatifs import manage as MG
    return MG.next_slots(1)[0].strftime("%Y-%m-%dT%H:%M:%SZ")

def _case(name, monkeypatch, setting):
    """Seeds one kind of due work on the fixture's store; returns the check that the tick really started it: check(action, G, dispatched)."""
    now = core.now_utc(); ago = lambda h: core.iso(now - dt.timedelta(hours=h))
    st = core.store(); setting("VOICE", "A")
    if name == "video_slot":
        s = _slot(setting); return lambda a, G, d: a.get("action") == "produce" and a.get("slot") == s
    if name == "release":                                                       # JOIN4 J3: a Short due and the next long slot inside the window at every hour (born at 01:26 UTC, when neither was) -
        _due_short(monkeypatch, setting); s = _slot(setting)                    # the due release is started all the same, never displaced: the production and the Short run beside it
        st.append("Episodes", [{"episode_id": "EPR1", "status": "SCHEDULED", "slot_et": ago(1), "updated": ago(1)}])
        return lambda a, G, d: a == {"action": "release1", "episode": "EPR1", "slot": s} and ("special.yml", {"kind": "short"}) in d
    if name == "short":
        _due_short(monkeypatch, setting); return lambda a, G, d: ("special.yml", {"kind": "short"}) in d
    if name == "approval_ran_out":
        from whatifs import notify as NT
        cid = NT.send("policy", "A test card.", [("Pause 7 days", "PAUSE")], tier="now", default="posts go on", expires_h=1)
        st.update("Owner_Actions", "id", cid, {"expires_at": ago(1)})
        return lambda a, G, d: [(r["status"], r["answer"]) for r in _rows(G, "Owner_Actions") if r["id"] == cid] == [("DEFAULTED", "posts go on")]
    if name == "retry":
        s = _slot(setting); st.append("Episodes", [{"episode_id": "EPF1", "status": "FAILED", "slot_et": s, "updated": ago(2)}])
        return lambda a, G, d: a.get("action") == "produce" and a.get("slot") == s
    if name == "month_close":
        setting("BREAKOUT_FUND_MONTH", "2000-01")
        mk = now.strftime("%Y-%m")
        return lambda a, G, d: any(r["key"] == "BREAKOUT_FUND_MONTH" and r["value"] == mk for r in _rows(G, "Settings"))
    if name == "learning_hand_off":
        from whatifs import ladder as LAD
        st.append(LAD.QUEUE, [{"ts": ago(10), "video_key": "SHW1", "status": "ORDERED", "plan": "", "due": ago(1)}])
        return lambda a, G, d: [r["status"] for r in _rows(G, LAD.QUEUE) if r["video_key"] == "SHW1"] == ["OVERDUE"]
    raise AssertionError(name)

@pytest.mark.parametrize("name", ["video_slot", "release", "short", "approval_ran_out", "retry", "month_close", "learning_hand_off"])
def test_a_tick_with_work_due_starts_it_and_does_exactly_what_it_did_without_the_batch(name, monkeypatch, setting):
    started = _case(name, monkeypatch, setting)
    local = core.store(); before = copy.deepcopy(local.d)                      # the same Sheet for both ticks
    a1, G1, sent1, d1 = _tick(monkeypatch, True, local, before)
    assert started(a1, G1, d1), (name, "the tick with the batch", a1, d1)
    a0, G0, sent0, d0 = _tick(monkeypatch, False, local, before)               # then the tick as it was (the batch switched off for the rest of the test)
    assert started(a0, G0, d0), (name, "the tick as it was", a0, d0)
    assert (a1, d1) == (a0, d0), (name, a0, a1, d0, d1)
    assert [x for x in sent1 if x[0] != "GET"] == [x for x in sent0 if x[0] != "GET"], (name, "the same writes in the same order")
    assert len([1 for m, _ in sent1 if m == "GET"]) < len([1 for m, _ in sent0 if m == "GET"]), (name, "and fewer reads")

def test_a_sheet_without_a_tab_yet_keeps_the_ticks_one_batch_and_the_tick_goes_on(monkeypatch, setting):
    """JOINB (the desk's word, 12 Dec: Sound_Library joins TICK_TABS): a Sheet that does not hold one of the tick's tabs yet (his live Sheet before
    ensure_tabs makes it, at the next learn or Setup). Google answers the whole batch 400 "Unable to parse range": the batch is asked once more for
    the tabs the Sheet holds (one request for their names between), the missing tab is read alone as before, and the tick goes on."""
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    _live(setting); setting("PRODUCE_AHEAD_HOURS", "0")
    MG.tick()                                                                   # the first tick of the day does its daily work, as in the idle tick's test
    local = core.store(); local.d = copy.deepcopy(local.d); FIN.forget(); core._settings_cache = None
    G, sent, _dispatched = _on_sheet(monkeypatch)
    G.pop("Sound_Library"); stub = core.requests.request
    def google(method, url, **kw):                                              # Google's answer to a batch that names a tab the Sheet does not hold
        bad = [r for r in (kw.get("params") or {}).get("ranges", []) if r.strip("'") not in G] if url.endswith("values:batchGet") else []
        if not bad: return stub(method, url, **kw)
        sent.append((method, "batchGet")); r = _Resp({"error": {"code": 400, "message": f"Unable to parse range: {bad[0]}", "status": "INVALID_ARGUMENT"}})
        r.status_code = 400; return r
    monkeypatch.setattr(core.requests, "request", google)
    sh = core.store()
    assert sh.hold(["Episodes", "Sound_Library", "Specials"], core.TICK_READ_KEEP_S) == 2 and sent == [("GET", "batchGet"), ("GET", ""), ("GET", "batchGet")], sent
    n = len(sent); sh.rows("Episodes"); sh.rows("Specials"); assert len(sent) == n, sent[n:]          # the two it holds are kept for the tick
    sent.clear(); core._settings_cache = None
    assert MG.tick() == {"action": "idle"}                                      # the tick goes on
    reads = [t for m, t in sent if m == "GET"]
    assert reads[:3] == ["batchGet", "", "batchGet"] and reads.count("batchGet") == 2 and reads.count("") == 1, reads
    assert not [t for t in reads[3:] if t in MG.TICK_TABS and t != "Sound_Library" and t not in {x for m, x in sent if m != "GET"}], reads      # every tab the Sheet holds came in the batch

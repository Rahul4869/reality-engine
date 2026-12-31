"""PATCH1 lane L-D (the owner's face: the dashboard, WhatsApp, the Worker, the first run). D1: no shipped line greets him by a personal name. D2
(R2-M9b): what a card shows is what its tap builds - on the dashboard and on WhatsApp. D3 (R2-L6): a kept tap or message older than a day is told to
him and NOT done. D4 (E6 iv): a first run with no SHEET_ID is red. D5 (E1): every tab's column order is read in one request; a proven wrong order is
red, an unread batch is said. D6 (R2-M7a): the Worker's tests named PATCH1 (a lock over every address; deleting pin_hash ends every session)."""
import json, os, re, shutil, subprocess
import pytest
from whatifs import core, dash as DS, notify as NT, wa as WA, firstrun as FR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ D1 (L1): no shipped file greets him by a personal name
NAME = "Ra" + "hul"                                                  # built from two halves: this file never holds the word itself
SHIPPED = ("whatifs", "tools", "mission_control")
EXTS = (".py", ".js", ".mjs", ".html")

def _named(text): return NAME in str(text)

def test_no_shipped_file_greets_by_a_personal_name():
    assert _named("Hi " + NAME + ". What do you want to see?") and not _named("Hi. What do you want to see?")      # the scan sees a planted name
    found, n = [], 0
    for top in SHIPPED:
        for dp, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [d for d in dirs if d not in ("node_modules", "__pycache__", ".git")]       # installed packages are not shipped code
            for f in sorted(files):
                if not f.endswith(EXTS): continue
                p = os.path.join(dp, f); n += 1
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for i, ln in enumerate(fh, 1):
                        if _named(ln): found.append(f"{os.path.relpath(p, ROOT)}:{i}")
    assert n > 50 and found == [], found                              # the shipped tree was read, and no line names him
    assert "Hi. What do you want to see?" in open(os.path.join(ROOT, "whatifs", "wa.py"), encoding="utf-8").read()


# ------------------------------------------------------------------ D2 (R2-M9b): what a card shows is what its tap builds
def test_the_dashboard_builds_exactly_the_idea_text_it_shows(monkeypatch, setting):
    """An idea row of 1,200 characters: the dashboard's text of it is all of it, and the BUILD verb hands exactly that text to ONE build - the row's
    own handler (wa._idea_answer, which builds the words kept in its key) is the real one here and starts no second build (PATCH2 O1). Every other
    row still shows 400 characters, a caller's own length stands, and a private card is never built from the dashboard."""
    from tests.test_v12_owner import _wire, _mailbox
    import whatifs.builds as BD
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch)
    words = ("Make the first second of every Short louder and show the clock in the corner. " * 20)[:1200]
    aid = NT.send("idea", words, [("Build it", "BUILD"), ("Not now", "PARK")], tier="fyi", dedupe_key="idea|planted-1200|" + json.dumps({"spec": "x", "kind": "feature"}))
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert len(row["text"]) == 1200 and DS._text(row) == row["text"], len(DS._text(row))
    other, short = DS._text({"kind": "bakeoff", "text": "y" * 1200}), DS._text(row, 90)      # JOINB: W2 (6bb4297) - whole sentences, a cut marked " ..."
    assert other.startswith("y" * 390) and other.endswith(" ...") and len(other) <= 401 and len(short) <= 90 and row["text"].startswith(short)      # other rows and named lengths: still cut
    calls = []
    monkeypatch.setattr(BD, "request_build", lambda spec, kind="tweak": calls.append((kind, spec)) or True)      # every build of the tap is seen here: the real handler's too
    assert DS.route(f"BUILD|{aid}") == (True, "build started")
    assert calls == [("feature", DS._text(row))] and len(calls[0][1]) == 1200, [(k, len(s)) for k, s in calls]      # ONE build, of the card's text (PATCH2 O1)
    done = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert (done["status"], done["answer"], done["channel"]) == ("ANSWERED", "BUILD", "dash"), done              # his tap is recorded on the row
    core.store().update("Owner_Actions", "id", aid, {"status": "OPEN", "text": words + " " + "z" * 399})      # a row longer than it can show (a hand edit, another writer): the tap builds what it shows, never more
    calls.clear(); long_row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert DS.route(f"BUILD|{aid}") == (True, "build started") and calls == [("feature", DS._text(long_row))] and len(calls[0][1]) <= 1500, [len(c[1]) for c in calls]      # JOINB: W2 (6bb4297) cuts at a whole sentence
    private = NT.send("special_ready", "Script: the jar opens at midnight", [("Approve", "APPROVE S1")], tier="week", dedupe_key="special|planted")
    calls.clear()
    assert DS.route(f"BUILD|{private}") == (False, "that card cannot be built from the dashboard") and calls == []


def _chat_says(monkeypatch, reply):
    """The chat model stood in: the real `wa.chat` runs (its SPEC line is read and cut there); every other role keeps the fake-mode model."""
    import whatifs.models as M
    real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: reply if str(role).startswith("owner_chat") else real(role, system, prompt, **k))

def _button_text(bodies):
    taps = [b for b in bodies if b.get("type") == "interactive" and b["interactive"]["type"] == "button"]
    assert taps, bodies
    return taps[-1]["interactive"]["body"]["text"]

ASK_TAIL = "from the month's build money)?"      # item 630 (TOOLS I3): was "on your Claude plan, Rs 0 API)?" - its rupees, never a plan

def test_the_whatsapp_build_card_shows_the_spec_it_builds(monkeypatch, setting):
    """The chat answers with a SPEC of 500 characters: the card keeps 300 of them, the message he taps under holds those 300 whole (and its question
    is not cut off), and the tap builds exactly them."""
    from tests.test_v12_owner import _desk_on, _wire, _labels, _inbound
    import whatifs.builds as BD
    _desk_on(setting); bodies = _wire(monkeypatch); _labels(monkeypatch, kind="other")
    spec = "clock" + "".join(f"-{i:04d}" for i in range(99))                              # 500 characters, no space: a cut is seen exactly
    assert len(spec) == 500
    _chat_says(monkeypatch, "Good idea.\nSPEC: " + spec + "\nKIND: feature")
    _inbound(monkeypatch, "wamid.S1", "add a countdown clock to cold opens")
    idea = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "idea")
    kept = json.loads(idea["dedupe_key"].split("|", 2)[2])["spec"]
    assert kept == spec[:300] and len(kept) == 300, len(kept)
    body = _button_text(bodies)
    assert f"Build this? {kept}" in body and spec[:301] not in body and len(body) <= 1024 and body.endswith(ASK_TAIL), body[-120:]
    calls = []; monkeypatch.setattr(BD, "request_build", lambda s, kind="tweak": calls.append((kind, s)) or True)
    assert WA._idea_answer(idea, "BUILD") == "build started" and calls == [("feature", kept)]
    assert f"Build this? {calls[0][1]}" in body                                              # the very words the tap builds are on the card

def test_the_desks_build_card_shows_the_words_its_tap_builds(monkeypatch, setting):
    """Where the desk made its own `idea` row for his line, that row is the card (one card a line): the message shows the words THAT row builds -
    his own words, never the chat's different spec."""
    from tests.test_v12_owner import _desk_on, _wire, _labels, _inbound, _desk_rows
    import whatifs.builds as BD
    _desk_on(setting); bodies = _wire(monkeypatch); _labels(monkeypatch, kind="change_request", department="none", raises_breakout=False)
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Good idea.", "show a countdown clock in cold opens, switch COLD_OPEN_CLOCK_ON", "tweak"))
    _inbound(monkeypatch, "wamid.D1", "add a countdown clock to cold opens")
    ideas = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "idea"]
    assert len(ideas) == 1 and ideas[0]["id"] == _desk_rows()[-1]["action"], ideas
    body = _button_text(bodies)
    calls = []; monkeypatch.setattr(BD, "request_build", lambda s, kind="tweak": calls.append((kind, s)) or True)
    assert WA._idea_answer(ideas[0], "BUILD") == "build started" and len(calls) == 1
    assert f"Build this? {calls[0][1]}" in body and "COLD_OPEN_CLOCK_ON" not in body and body.endswith(ASK_TAIL), body[-200:]
    assert "(feature, " in body


# ------------------------------------------------------------------ D3 (R2-L6): a kept tap older than a day is told and not done
def test_a_kept_tap_older_than_a_day_is_told_and_not_done(monkeypatch, setting):
    from tests.test_v12_owner_face import _inbox
    kept, KV = _inbox(monkeypatch); setting("TWO_SCREENS_ON", "TRUE")
    now = core.now_utc(); now_ms = now.timestamp() * 1000
    old = {"id": "M-OLD", "verb": "MERGE|41", "ts": int(now_ms - 30 * 3.6e6), "src": "dash"}          # a real clock time, 30 hours ago
    fresh = {"id": "M-NEW", "verb": "MERGE|42", "ts": int(now_ms - 5 * 60e3), "src": "dash"}           # 5 minutes ago
    small = {"id": "P-SMALL", "verb": "PAUSE", "ts": 1_000_000, "src": "dash"}                         # not a real clock time: handled as before
    wa_old = {"messages": [{"id": "wamid.OLD", "ts": str(int(now.timestamp()) - 30 * 3600), "type": "text", "text": "hi"}], "statuses": []}
    v_old, v_fresh, v_small, v_wa = kept(old), kept(fresh), kept(small), kept(wa_old)
    kv = KV({"inbox:old-merge": v_old, "inbox:new-merge": v_fresh, "inbox:small": v_small, "inbox:wa:wamid.OLD": v_wa})
    seen, wa_seen, real_handle = [], [], DS.handle_action
    monkeypatch.setattr(DS, "handle_action", lambda val: seen.append(val) or True)
    monkeypatch.setattr(WA, "handle_inbound", lambda val: wa_seen.append(val) or 1)
    assert DS.drain(kv, now=now) == 2 and kv.d == {}, kv.d                                       # two handled; the two old keys told and gone
    assert seen == [v_small, v_fresh] and wa_seen == [], (len(seen), len(wa_seen))
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "input_unread"]
    assert sorted(r["dedupe_key"] for r in rows) == ["input_unread|old|inbox:old-merge", "input_unread|old|inbox:wa:wamid.OLD"], [r["dedupe_key"] for r in rows]
    for r in rows:
        assert "30 hours ago" in r["text"] and "NOT done" in r["text"] and "MERGE" not in r["text"] and "hi" not in r["text"].split(), r["text"]
    old2 = {"id": "M-OLD2", "verb": "PAUSE", "ts": int(now_ms - 50 * 3.6e6), "src": "dash"}            # the telling fails: the key stays, untold, never deleted
    kv = KV({"inbox:old2": kept(old2)}); real_send = NT.send
    monkeypatch.setattr(DS, "handle_action", lambda val: seen.append(val) or real_handle(val))      # PATCH2 O5: from here a tap that reaches the handler is really done - the PAUSED check below bites
    def send(kind, *a, **k):
        if kind == "input_unread": raise TimeoutError("planted: the sending failed")
        return real_send(kind, *a, **k)
    monkeypatch.setattr(NT, "send", send)
    assert DS.drain(kv, now=now) == 0 and set(kv.d) == {"inbox:old2"} and seen == [v_small, v_fresh]
    monkeypatch.setattr(NT, "send", real_send)
    assert DS.drain(kv, now=now) == 0 and kv.d == {} and seen == [v_small, v_fresh]
    assert "input_unread|old|inbox:old2" in [r["dedupe_key"] for r in core.store().rows("Owner_Actions") if r["kind"] == "input_unread"]
    assert core.S("PAUSED", bool) is False                                                       # the old Pause was never done (the real handler would have paused)
    done_tap = {"id": "M-DONE", "verb": "MERGE|43", "ts": int(now_ms - 30 * 3.6e6), "src": "dash"}      # done by its own run while KV could not be read: never told as NOT done
    core.store().append("Dash_Acks", [{"ts": core.iso(), "id": "M-DONE", "verb": "MERGE|43", "ok": "TRUE", "note": "merged"}])
    kv = KV({"inbox:M-DONE": kept(done_tap)})
    assert DS.drain(kv, now=now) == 1 and kv.d == {} and "input_unread|old|inbox:M-DONE" not in [r["dedupe_key"] for r in core.store().rows("Owner_Actions")]


# ------------------------------------------------------------------ D4 (E6 iv): a first run with no SHEET_ID is red
def test_first_run_is_red_when_the_job_holds_no_sheet_id(monkeypatch):
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.delenv("SHEET_ID", raising=False)
    out = []; FR._g0(out)
    assert [(r["group"], r["ok"], r["tab"], r["cell"]) for r in out] == [(1, False, "Settings", "SHEET_ID")] and "SHEET_ID is not set" in out[0]["line"], out
    for g in ("_g1", "_g2", "_g3", "_g4", "_g5", "_g6", "_g7"): monkeypatch.setattr(FR, g, lambda *a, **k: None)
    rows = FR.check(core.store(), now=core.now_utc())
    assert [r["cell"] for r in rows if not r["ok"]] == ["SHEET_ID"], rows                         # `check` asks it before any group
    monkeypatch.setenv("SHEET_ID", "planted-sheet-id"); out = []; FR._g0(out); assert out == []
    monkeypatch.setattr(core, "FAKE", True); monkeypatch.delenv("SHEET_ID", raising=False); out = []; FR._g0(out); assert out == []


# ------------------------------------------------------------------ D5 (E1): every tab's column order, read in one request
def _store_with(tmp_path, name, headers_fn):
    class Store(core.LocalStore):
        def headers(self, tabs): return headers_fn(list(tabs))
    return Store(path=str(tmp_path / f"{name}.json"))

class _Bare:
    """A store with no `headers` method (a test's own): group 3 is read as before."""
    def __init__(s, st): s.st = st
    def header(s, tab): return s.st.header(tab)
    def rows(s, tab): return s.st.rows(tab)

def test_a_tab_outside_the_first_five_with_a_wrong_column_order_is_red(tmp_path):
    assert "Episodes" not in FR.SHEET_TABS and "Memos" not in FR.SHEET_TABS
    cols = list(core.TABS["Episodes"]); swapped = [cols[1], cols[0]] + cols[2:]
    def swap(tabs): got = {t: list(core.TABS[t]) for t in tabs}; got["Episodes"] = swapped; return got
    out = []; FR._g3(_store_with(tmp_path, "swap", swap), out)
    red = [r for r in out if not r["ok"]]
    assert len(red) == 1 and red[0]["tab"] == "Episodes" and "tab Episodes" in red[0]["line"] and "order" in red[0]["line"], [r["line"] for r in red]
    assert cols[0] in red[0]["line"] and cols[1] in red[0]["line"], red[0]["line"]
    good = []; FR._g3(_store_with(tmp_path, "good", lambda tabs: {t: list(core.TABS[t]) for t in tabs}), good)
    bare = []; FR._g3(_Bare(core.LocalStore(path=str(tmp_path / "bare.json"))), bare)
    assert all(r["ok"] for r in good) and len(good) == len(bare), ([r["line"] for r in good if not r["ok"]], len(good), len(bare))      # the right order adds no row
    assert core.LocalStore(path=str(tmp_path / "ls.json")).headers(["Episodes"]) == {"Episodes": cols}
    short = list(core.TABS["Memos"])[:-1]                                                          # a column missing from row 1: red, and it says to run setup
    out = []; FR._g3(_store_with(tmp_path, "short", lambda tabs: {**{t: list(core.TABS[t]) for t in tabs}, "Memos": short}), out)
    red = [r for r in out if not r["ok"]]
    assert len(red) == 1 and red[0]["tab"] == "Memos" and f"the column {core.TABS['Memos'][-1]} is missing" in red[0]["line"], [r["line"] for r in red]
    out = []; FR._g3(_store_with(tmp_path, "empty", lambda tabs: {"Episodes": []}), out)          # an empty row 1, or a tab absent from the reply: nothing to judge
    assert all(r["ok"] for r in out), [r["line"] for r in out if not r["ok"]]

def test_an_unread_batch_of_headers_is_said_not_red(tmp_path):
    def down(tabs): raise RuntimeError("Sheets busy after retries")
    out = []; FR._g3(_store_with(tmp_path, "down", down), out)
    said = [r for r in out if r["what"] == "the other tabs' column order"]
    assert all(r["ok"] for r in out), [r["line"] for r in out if not r["ok"]]
    n = len([t for t in core.TABS if t not in FR.SHEET_TABS])
    assert len(said) == 1 and f"the other {n} tabs' header rows were not read in one call" in said[0]["line"] and "not checked this run" in said[0]["line"], said

def test_sheet_headers_is_one_request(monkeypatch):
    monkeypatch.setattr(core, "_SHEET_CALLS", {"n": 0, "quota": 0, "minute": {}}); monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core.time, "sleep", lambda s: None)
    class _Resp:
        def __init__(s, code, body): s.status_code = code; s._b = body; s.text = json.dumps(body)
        def json(s): return s._b
    reply = {"spreadsheetId": "SHEET", "valueRanges": [{"range": "'Episodes'!A1:AF1", "majorDimension": "ROWS", "values": [["episode_id", "title"]]},
                                                       {"range": "'Memos'!A1:Z1", "majorDimension": "ROWS"}]}
    sent = []; monkeypatch.setattr(core.requests, "request", lambda method, url, **kw: sent.append((method, url, kw)) or _Resp(200, reply))
    got = core.SheetStore("SHEET").headers(["Episodes", "Memos"])
    assert got == {"Episodes": ["episode_id", "title"]}, got                                     # a tab with no values is absent
    assert len(sent) == 1 and core.sheet_calls()["n"] == 1, sent                                 # ONE request, counted as one
    method, url, kw = sent[0]
    assert method == "GET" and url.endswith("/SHEET/values:batchGet") and kw["params"]["ranges"] == ["'Episodes'!1:1", "'Memos'!1:1"], (url, kw)
    assert core.SheetStore("SHEET").headers([]) == {} and len(sent) == 1                         # nothing asked: no request


# ------------------------------------------------------------------ D6 (R2-M7a): the Worker's PATCH1 tests, run here so a break run sees a break of worker.js
def test_the_worker_tests_of_patch1_pass():
    if not shutil.which("node"): pytest.skip("node not installed")
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "--test-name-pattern", "PATCH1", "mission_control/test_worker.mjs"],
                       capture_output=True, text=True, timeout=120, cwd=ROOT)
    out = r.stdout + r.stderr
    assert r.returncode == 0 and re.search(r"(?m)^# pass 2$", out) and re.search(r"(?m)^# fail 0$", out), out[-800:]

"""The Sheet store's read memory, its overwrite guard and its pacing (repair of 5 Dec 2026): one tick re-read the same tabs up to 21 times, about 300-420
requests, and every tick ran at Google's limit of 60 reads and 60 writes a minute. No test here really waits: the clock and the sleep are the test's own."""
import copy, json
from whatifs import core

class _Resp:
    def __init__(self, code, body): self.status_code = code; self._b = body; self.text = json.dumps(body) if body is not None else ""
    def json(self): return self._b

class _Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t

def _stub(monkeypatch, answer):
    """A SheetStore on a stub of Google (built as tests/test_v12_b10.py _stub_sheet): `answer(method, url, kw)` replies, every request is recorded, the clock and the sleep are ours."""
    sent, slept, clock = [], [], _Clock()
    monkeypatch.setattr(core, "_SHEET_CALLS", {"n": 0, "quota": 0, "minute": {}}); monkeypatch.setattr(core, "gheaders", lambda: {})
    monkeypatch.setattr(core.time, "sleep", slept.append); monkeypatch.setattr(core.time, "monotonic", clock)
    monkeypatch.setattr(core.requests, "request", lambda method, url, **kw: sent.append((method, url, kw)) or answer(method, url, kw))
    return core.SheetStore("SHEET"), sent, slept, clock

def _google(sheet):
    """Google as a dict {tab: values}: a GET of '/values/<tab>' answers the values the dict holds NOW (a copy); any other request answers {}."""
    return lambda method, url, kw: _Resp(200, {"values": copy.deepcopy(sheet[url.split("/values/", 1)[1].split("!")[0]])} if method == "GET" and "/values/" in url else {})

def _gets(sent, tab): return [u for m, u, _ in sent if m == "GET" and u.endswith(f"/values/{tab}")]

def test_two_reads_of_one_tab_inside_the_keep_time_send_one_request(monkeypatch):
    # a: rows() inside SHEET_READ_KEEP_S is served from the memory (no request, not counted); after it Google is asked again; header() always asks Google
    sheet = {"Episodes": [["episode_id", "title"], ["E1", "one"]]}; sh, sent, slept, clock = _stub(monkeypatch, _google(sheet))
    first = sh.rows("Episodes"); assert sh.rows("Episodes") == first == [{"episode_id": "E1", "title": "one"}] and len(sent) == 1, sent
    clock.t += core.SHEET_READ_KEEP_S - 1
    assert sh.rows("Episodes") == first and len(sent) == 1 and core.sheet_calls()["n"] == 1, sent
    first[0]["title"] = "changed"                                                                       # a caller changes what it was given ...
    assert sh.rows("Episodes")[0]["title"] == "one" and len(sent) == 1                                  # ... the kept copy is untouched
    clock.t += 1; sh.rows("Episodes"); assert len(sent) == 2 and core.sheet_calls()["n"] == 2, sent    # SHEET_READ_KEEP_S after the read: asked again
    assert sh.header("Episodes") == ["episode_id", "title"] and sh.header("Episodes") == ["episode_id", "title"] and len(sent) == 4, sent      # header() always asks Google: row 1 as it is NOW

def test_a_write_to_one_tab_forgets_that_tab_and_no_other(monkeypatch):
    # b: append to Episodes sends the next rows("Episodes") to Google; the kept tab Memos is not asked again
    sheet = {"Episodes": [["episode_id"], ["E1"]], "Memos": [["id"], ["M1"]]}; sh, sent, slept, clock = _stub(monkeypatch, _google(sheet))
    sh.rows("Episodes"); sh.rows("Memos"); sh.append("Episodes", [{"episode_id": "E2"}])
    sheet["Episodes"].append(["E2"]); sh.rows("Memos")
    assert [r["episode_id"] for r in sh.rows("Episodes")] == ["E1", "E2"], sent
    assert len(_gets(sent, "Episodes")) == 2 and len(_gets(sent, "Memos")) == 1, sent

def test_update_and_update_where_write_back_the_row_google_holds_now(monkeypatch):
    # c: the overwrite guard - another process changed ANOTHER cell inside the keep time; the row written back must hold that cell's new value
    sheet = {"Episodes": [["episode_id", "title", "status"], ["E1", "old title", "draft"]]}; sh, sent, slept, clock = _stub(monkeypatch, _google(sheet))
    sh.rows("Episodes"); sheet["Episodes"][1][1] = "new title"; clock.t += 1
    assert sh.rows("Episodes")[0]["title"] == "old title"                                               # the memory is on: a plain read still sees the kept copy
    assert sh.update("Episodes", "episode_id", "E1", {"status": "done"})
    m, u, kw = sent[-1]; assert m == "POST" and u.endswith("/values:batchUpdate") and kw["json"] == {"valueInputOption": "RAW", "data": [{"range": "Episodes!C2", "values": [["done"]]}]}, sent[-1]
    sh.rows("Episodes"); sheet["Episodes"][1][1] = "newer title"; clock.t += 1
    assert sh.rows("Episodes")[0]["title"] == "new title"                                               # kept again ...
    assert sh.update_where("Episodes", {"episode_id": "E1"}, {"status": "final"})
    m, u, kw = sent[-1]; assert m == "POST" and u.endswith("/values:batchUpdate") and kw["json"] == {"valueInputOption": "RAW", "data": [{"range": "Episodes!C2", "values": [["final"]]}]}, sent[-1]      # ... only the changed cell is written

def test_a_write_whose_url_names_no_tab_forgets_every_tab(monkeypatch):
    # d: ':batchUpdate' names no tab, so every kept tab is asked again
    sheet = {"Episodes": [["episode_id"], ["E1"]], "Memos": [["id"], ["M1"]]}; sh, sent, slept, clock = _stub(monkeypatch, _google(sheet))
    sh.rows("Episodes"); sh.rows("Memos"); sh.rows("Episodes"); sh.rows("Memos"); assert len(sent) == 2, sent      # both kept
    sh._req("POST", sh.API + sh.id + ":batchUpdate", json={"requests": []})
    sh.rows("Episodes"); sh.rows("Memos")
    assert len(_gets(sent, "Episodes")) == 2 and len(_gets(sent, "Memos")) == 2, sent

def test_pacing_waits_once_for_the_51st_request_of_one_kind_inside_60_seconds(monkeypatch):
    # e: the 51st read inside 60 s waits exactly until the first is 60 s old; a write is counted apart; after 60 s nothing waits; a frozen clock never hangs
    sh, sent, slept, clock = _stub(monkeypatch, lambda m, u, kw: _Resp(200, {}))
    monkeypatch.setattr(core.time, "sleep", lambda s: (slept.append(s), setattr(clock, "t", clock.t + s)))      # this sleep moves the clock, as a real one does
    for _ in range(core.SHEET_PER_MIN): sh._req("GET", "u"); clock.t += 1                                  # 50 reads, one a second (t = 0 .. 49)
    sh._req("POST", sh.API + sh.id + ":batchUpdate", json={}); assert slept == [], slept                 # 50 reads and one write: nothing waits
    sh._req("GET", "u"); assert slept == [10], slept                                                     # t = 50: the first read is 50 s old - wait exactly 10 s
    clock.t += 60; sh._req("GET", "u"); sh._req("POST", sh.API + sh.id + ":batchUpdate", json={}); assert slept == [10], slept      # 60 s later: nothing waits
    sh, sent, slept, clock = _stub(monkeypatch, lambda m, u, kw: _Resp(200, {}))                          # a sleep that does nothing and a clock that never moves
    for _ in range(core.SHEET_PER_MIN + 10): sh._req("GET", "u")
    assert len(sent) == 60 and slept == [60] * 10, slept                                                 # it ends: ONE sleep per request past the 50th, never a loop

def test_an_answer_fetched_before_a_write_of_this_store_is_returned_but_never_kept(monkeypatch):
    # g: a worker thread writes tab A while another thread's GET of A is in flight; that answer is returned, but the next rows(A) asks Google again
    sheet = {"Episodes": [["episode_id"], ["E1"]]}; box = {}
    def answer(method, url, kw):
        if method == "GET" and not box.get("wrote"): box["wrote"] = True; box["sh"].append("Episodes", [{"episode_id": "E2"}])      # the same store writes A while this GET is in flight
        return _google(sheet)(method, url, kw)
    sh, sent, slept, clock = _stub(monkeypatch, answer); box["sh"] = sh
    assert sh.rows("Episodes") == [{"episode_id": "E1"}] and sent[-1][0] == "POST", sent                # the answer fetched before the write is returned ...
    n = len(_gets(sent, "Episodes")); sh.rows("Episodes"); assert len(_gets(sent, "Episodes")) == n + 1, sent  # ... but never kept

def test_a_429_sent_again_is_still_two_requests_on_the_count(monkeypatch):
    # f (guard): the retry rule and the count are unchanged - a 429 sent again is a second request, and the retry waits 5 s
    answers = [_Resp(429, {"error": "quota"}), _Resp(200, {"values": [["a"]]})]; sh, sent, slept, clock = _stub(monkeypatch, lambda m, u, kw: answers.pop(0))
    assert sh._req("GET", "u") == {"values": [["a"]]}
    assert core.sheet_calls() == {"n": 2, "quota": 1, "busiest_minute": 2, "failed": 0} and slept == [5], (core.sheet_calls(), slept)

def test_a_subclass_that_skips_init_reads_twice_and_shares_nothing(monkeypatch):
    # f (guard): the per-instance state is made on first use; a second instance asks Google itself
    class _NoInit(core.SheetStore):
        def __init__(self): self.id = "X"
    sheet = {"Episodes": [["episode_id"], ["E1"]]}; sh, sent, slept, clock = _stub(monkeypatch, _google(sheet))
    a, b = _NoInit(), _NoInit()
    assert a.rows("Episodes") == a.rows("Episodes") == [{"episode_id": "E1"}]
    n = len(sent); assert b.rows("Episodes") == [{"episode_id": "E1"}] and len(sent) == n + 1, sent

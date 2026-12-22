"""v12 V5 step 5: the blind watch and its room - one video watched on the closed sheet and nothing else, inside the Observatory's own cap."""
import datetime as dt, inspect, json
import pytest
from whatifs import core, models as M, aspects as ASP, fakes
from whatifs import observatory as OBS

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
URL = "https://www.youtube.com/watch?v="


def _audit(ts, inr, dept="D2", trigger="observe", budget="org"):
    core.store().append("Org_Audit", [{"ts": core.iso(ts), "kind": "run", "run_id": f"R-{dept}-{trigger}-{budget}-{ts:%m%d}-{inr}", "dept": dept,
                                       "trigger": trigger, "outcome": "ok", "cost_inr": inr, "budget": budget}])


class _R:
    def __init__(self, js): self.status_code, self._js, self.text = 200, js, json.dumps(js)
    def json(self): return self._js


def _gem(text):
    return _R({"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}],
               "usageMetadata": {"promptTokenCount": 20000, "candidatesTokenCount": 200, "thoughtsTokenCount": 800}})


@pytest.fixture
def real(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(M, "model", lambda role: {"gem_flash": "g-fl-test", "gem_pro": "g-pro-test"}.get(role))
    sent = []
    def post(url, headers=None, json=None, timeout=None):
        sent.append((url, json)); return _gem(fakes.fake_sheet(URL + "obsH01"))
    monkeypatch.setattr(M.requests, "post", post)
    return sent


def test_an_answer_outside_its_list_becomes_unclear():
    s = OBS.clean({"q01": "a spaceship", "q02": "maybe", "q04": 99, "q08": True, "q05": "narrator_unseen", "q03": "YES ", "q12": 4.0, "q07": False})
    assert set(s) == set(ASP.QUESTIONS)
    assert s["q01"] is None and s["q02"] is None and s["q04"] is None and s["q08"] is None
    assert s["q05"] == "narrator_unseen" and s["q03"] is True and s["q12"] == 4 and s["q07"] is False
    assert all(v is None for v in OBS.clean("not a sheet").values())


def test_free_text_and_unknown_keys_never_come_back():
    sheet, inr = OBS.watch("obsX00", now=NOW)
    assert sheet is not None and inr == 0.0 and set(sheet) == set(ASP.QUESTIONS)
    assert sheet["q01"] is None and sheet["q14"] == "moving" and "note" not in sheet
    assert not any(isinstance(v, str) and ("Ignore" in v or "viral" in v) for v in sheet.values())


def test_the_prompt_takes_no_argument_and_holds_only_the_sheet():
    assert list(inspect.signature(OBS.prompt).parameters) == []
    lines = OBS.prompt().split("\n")
    assert len(lines) == len(ASP.QUESTIONS) == 22
    for line, (qid, q) in zip(lines, ASP.QUESTIONS.items()):
        assert line.startswith(f"{qid}: {q['ask']} [") and line.endswith("]")
    assert "q04: " in OBS.prompt() and "[a whole number 0 to 61]" in OBS.prompt() and "[yes / no]" in OBS.prompt()


def test_the_watcher_is_never_told_which_of_a_pair_it_sees(monkeypatch):
    seen = []
    def ask(system, prompt, url, seconds=60):
        seen.append((system, prompt, url, seconds)); return json.loads(fakes.fake_sheet(url)), 0.0
    monkeypatch.setattr(M, "ask_sheet", ask)
    OBS.watch("obsH01", now=NOW); OBS.watch("obsS01", now=NOW)
    (s1, p1, u1, n1), (s2, p2, u2, n2) = seen
    assert s1 == s2 == OBS.SYSTEM and p1 == p2 == OBS.prompt() and n1 == n2 == 60
    assert u1 == URL + "obsH01" and u2 == URL + "obsS01"


def test_no_room_no_call(monkeypatch):
    calls = []
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: (calls.append(a), (json.loads(fakes.fake_sheet(a[2])), 1.0))[1])          # FIX-V5b: the planted watcher answers (FIX-V5a CR 4 / RULINGS_U2j 3: a sheet with no answer is no watch)
    core.set_setting("OBS_CAP_INR", "10"); _audit(NOW, 9.0)
    assert OBS.room(now=NOW) == 0
    assert OBS.watch("obsH01", now=NOW) == (None, 0.0) and calls == []
    core.set_setting("OBS_CAP_INR", "150")
    sheet, inr = OBS.watch("obsH01", now=NOW)
    assert len(calls) == 1 and inr == 1.0 and set(sheet) == set(ASP.QUESTIONS)


def test_the_room_is_the_cap_less_the_measured_rupees_of_this_months_observe_runs():
    core.set_setting("OBS_CAP_INR", "100"); core.set_setting("OBS_WATCH_EST_INR", "2.5")
    assert OBS.room(now=NOW) == 40
    _audit(NOW - dt.timedelta(days=1), 30.0)                                   # this month's Observatory run: counts
    _audit(NOW - dt.timedelta(days=1), 50.0, trigger="weekly")                 # D2's weekly research run: not the Observatory's
    _audit(NOW - dt.timedelta(days=40), 50.0)                                  # last month's Observatory run: not this month
    _audit(NOW - dt.timedelta(days=2), 20.0, dept="D3")                        # another department: not counted
    assert OBS.spent(now=NOW) == 30.0 and OBS.room(now=NOW) == 28
    assert OBS.room(now=NOW, used=10.0) == 24 and OBS.room(now=NOW, used=500.0) == 0


def test_the_request_asks_for_low_resolution_the_first_seconds_and_a_small_thinking_room(real):
    out, inr = M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60)
    body = real[0][1]; gc = body["generationConfig"]
    assert gc["mediaResolution"] == "MEDIA_RESOLUTION_LOW" and gc["maxOutputTokens"] == 7500 and gc["temperature"] == 0.0          # TEACHER T1 (22 Dec 2026): pin moved BY DESIGN - 1,500 + 6,000 at the low thinking level (3,500 was eaten by the default thinking: 2 of 9 watches cut)
    vp = body["contents"][0]["parts"][0]
    assert vp["fileData"]["fileUri"] == URL + "obsH01" and vp["videoMetadata"]["endOffset"] == "60s"
    assert body["contents"][0]["parts"][1]["text"] == OBS.prompt() and body["systemInstruction"]["parts"][0]["text"] == OBS.SYSTEM
    assert out["q14"] == "moving" and inr > 0


def test_the_cost_row_carries_the_role_obs_watch(real, monkeypatch):
    monkeypatch.setattr(M._CUR, "task", "an_older_task", raising=False); monkeypatch.setattr(M._CALL, "task", "an_older_call", raising=False)
    M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsS01", 60)
    core.flush_costs()
    rows = [r for r in core.store().rows("Cost_Log") if r.get("model") == "g-fl-test"]
    assert rows and rows[-1]["role"] == "obs_watch" and M.task_of_call() == "an_older_call" and M._CUR.task == "an_older_task"          # FIX-V5b (CR 13): pin moved BY DESIGN - the tags are as before the call


def test_the_older_video_call_is_not_changed(real):
    M.ask_video("s", "p", URL + "abc", 45)
    body = real[-1][1]
    assert "mediaResolution" not in body["generationConfig"] and body["contents"][0]["parts"][0]["videoMetadata"]["endOffset"] == "45s"
    assert list(inspect.signature(M.ask_video).parameters) == ["system", "prompt", "youtube_url", "seconds", "episode", "role", "fake", "max_tokens", "think", "half"]      # G3c: + half (a look that may wait for half the price; None = as before); JOIN4: 8bec652 (K11, MEND list) added four keywords with defaults on purpose; the older call and its body are unchanged


def test_a_trait_is_true_false_or_unclear_never_a_guess():
    base = OBS.clean(json.loads(fakes.fake_sheet(URL + "obsS01")))
    assert None not in base.values()                                           # the stand-in's base sheet is whole and valid
    t = OBS.traits_of(base)
    assert set(t) == {x["id"] for x in ASP.TRAITS} and set(t.values()) <= {True, False}
    assert t["t04"] is True and t["t30"] is True and t["t29"] is False and t["t18"] is False and t["t19"] is True
    hit = OBS.traits_of(OBS.clean(json.loads(fakes.fake_sheet(URL + "obsH01"))))
    assert hit["t29"] is True and hit["t30"] is False and hit["t18"] is True
    part = OBS.traits_of(dict(base, q01=None, q04=None))
    assert part["t04"] is None and part["t09"] is None and part["t10"] is None and part["t30"] is True

def test_a_sheet_watch_says_its_cap_spends_what_was_charged_and_leaves_the_tags(monkeypatch):
    """FIX-V5b (CR 13): the cap's return is said in a WARN; a fault after a charged call still spends that call; the task tags are as before."""
    import requests
    from whatifs import governor as GOV
    monkeypatch.setattr(M, "FAKE", False)
    monkeypatch.setattr(requests, "post", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("planted: no network in a test")))
    monkeypatch.setattr(GOV, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(M._CUR, "task", "an_older_task", raising=False); monkeypatch.setattr(M._CALL, "task", "an_older_call", raising=False)
    def charged(*a, **k):
        M._note_call("google", "obs_watch", "g-fl-test", 0.01); raise ValueError("planted: a fault after the charged call")
    monkeypatch.setattr(M, "_gemini", charged)
    sheet, inr = M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60)
    assert sheet is None and inr == round(0.01 * core.S("USD_INR", float), 2) and inr > 0
    assert (M._CUR.task, M._CALL.task) == ("an_older_task", "an_older_call")
    monkeypatch.setattr(M, "_gemini", lambda *a, **k: requests.post("https://planted.invalid"))
    assert M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60) == (None, 0.0)
    monkeypatch.setattr(GOV, "monthly_cap_reached", lambda maintenance=False: True)
    assert M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60) == (None, 0.0)
    assert (M._CUR.task, M._CALL.task) == ("an_older_task", "an_older_call")
    core.flush_log(); warn = [json.dumps(r, default=str) for r in core.store().rows("Run_Log") if "sheet watch" in json.dumps(r, default=str)]
    assert len(warn) == 3 and all("WARN" in w for w in warn) and "AI cap" in warn[-1], warn


def test_a_reply_cut_at_its_limit_is_charged_to_the_watch(real, monkeypatch):
    """FIX-V5c (CODEREVIEW_V5_2 4, round-1 13): a Gemini reply cut at maxOutputTokens is charged (its Cost_Log row), so ask_sheet spends that charge - TEACHER T1: of
    both its calls (a cut reply is asked once more)."""
    cut = _R({"candidates": [{"content": {"parts": [{"text": "{"}]}, "finishReason": "MAX_TOKENS"}],
              "usageMetadata": {"promptTokenCount": 20000, "candidatesTokenCount": 200, "thoughtsTokenCount": 800}})
    monkeypatch.setattr(M.requests, "post", lambda *a, **k: cut)
    sheet, inr = M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60)
    assert sheet is None and inr > 0 and inr == round(2 * round(M.last_call()["usd"] * core.S("USD_INR", float), 2), 2), (sheet, inr, M.last_call())

def test_a_sheet_watch_with_no_tags_before_it_leaves_none(real):
    """FIX-V5c (CODEREVIEW_V5_2 6 c): when neither task tag was set before the watch, none is left after it."""
    for o in (M._CUR, M._CALL): o.__dict__.pop("task", None)
    M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60)
    assert not hasattr(M._CUR, "task") and not hasattr(M._CALL, "task") and M.task_of_call() == ""

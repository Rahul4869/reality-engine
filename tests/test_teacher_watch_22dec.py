"""TEACHER T1 (22 Dec 2026): the watcher answers - a video watch thinks at the low level, has room for its answer, and a cut reply is asked once more; an
unwatched pair says its real cause. Before: default thinking ate the 3,500 tokens and 2 of 9 watches of one run were charged and lost."""
import datetime as dt, json
import pytest
from whatifs import core, models as M, fakes, observatory as OBS
from tests.test_v12_v5_6 import Brief, _pair_row, obs, rows          # noqa: F401 - the Observatory's own stand-ins

URL = "https://www.youtube.com/watch?v="
USAGE = {"promptTokenCount": 20000, "candidatesTokenCount": 200, "thoughtsTokenCount": 800}


class R:
    def __init__(self, js, code=200): self.status_code, self._js, self.text = code, js, json.dumps(js)
    def json(self): return self._js


def good(): return R({"candidates": [{"content": {"parts": [{"text": fakes.fake_sheet(URL + "obsH01")}]}, "finishReason": "STOP"}], "usageMetadata": USAGE})
def cut(): return R({"candidates": [{"content": {"parts": [{"text": "{"}]}, "finishReason": "MAX_TOKENS"}], "usageMetadata": USAGE})
def refused(words): return R({"error": {"code": 400, "message": words, "status": "INVALID_ARGUMENT"}}, 400)


@pytest.fixture
def google(monkeypatch):
    """Google answered by the replies of `queue` in turn (the last one again and again); every request body is kept."""
    from whatifs import governor as G
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: False)
    monkeypatch.setattr(M, "model", lambda role: {"gem_flash": "g-fl-test", "gem_pro": "g-pro-test"}.get(role)); getattr(M, "_NO_THINK_LEVEL", set()).clear()
    sent, queue = [], [good]
    def post(url, headers=None, json=None, timeout=None):
        sent.append(__import__("copy").deepcopy(json)); return (queue.pop(0) if len(queue) > 1 else queue[0])()
    monkeypatch.setattr(M.requests, "post", post)
    yield sent, queue
    getattr(M, "_NO_THINK_LEVEL", set()).clear()


def _charged():
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("model") == "g-fl-test"]


def _sheet(): return M.ask_sheet(OBS.SYSTEM, OBS.prompt(), URL + "obsH01", 60)


def test_a_sheet_watch_asks_for_low_thinking_and_has_room_for_its_answer(google):
    sent, _ = google; out, inr = _sheet(); gc = sent[0]["generationConfig"]
    assert gc["thinkingConfig"] == {"thinkingLevel": "low"} and "thinkingBudget" not in json.dumps(sent[0])
    assert gc["maxOutputTokens"] == 1500 + 6000 and out["q14"] == "moving" and inr > 0 and len(sent) == 1


def test_a_cut_reply_is_asked_once_more_with_double_room_and_both_are_charged(google):
    sent, queue = google; queue[:] = [cut, good]; out, inr = _sheet()
    assert out is not None and out["q14"] == "moving" and len(sent) == 2
    assert [b["generationConfig"]["maxOutputTokens"] for b in sent] == [7500, 13500] and len(_charged()) == 2
    one = float(M.last_call()["usd"]) * core.S("USD_INR", float); assert inr == pytest.approx(2 * one, abs=0.02) and inr > one


def test_a_reply_cut_twice_is_no_sheet_and_there_is_no_third_call(google):
    sent, queue = google; queue[:] = [cut]; out, inr = _sheet()
    assert out is None and len(sent) == 2 and len(_charged()) == 2 and M.last_call().get("cut") is True and inr > 0


def test_a_model_that_refuses_the_level_is_asked_without_it_for_the_rest_of_the_job(google):
    sent, queue = google; queue[:] = [lambda: refused("Unknown name \"thinkingLevel\" at 'generation_config.thinking_config'"), good]
    assert _sheet()[0] is not None and "thinkingConfig" in sent[0]["generationConfig"] and "thinkingConfig" not in sent[1]["generationConfig"]
    assert _sheet()[0] is not None and len(sent) == 3 and "thinkingConfig" not in sent[2]["generationConfig"]


def test_another_refusal_is_not_asked_again_and_every_other_gemini_call_sends_no_level(google):
    sent, queue = google; queue[:] = [lambda: refused("API key not valid. Please pass a valid API key.")]
    assert _sheet() == (None, 0.0) and len(sent) == 1
    queue[:] = [good]; M._gemini("gem_flash", "s", "p", 100, 0.2, False, True); assert "thinkingConfig" not in sent[-1]["generationConfig"]


# ------------------------------------------------------------------ the cause on the pair's row
NOW = dt.datetime(2026, 11, 12, 6, 0, tzinfo=dt.timezone.utc)


def _one(monkeypatch, answer, first=()):
    """One waiting pair (after those of `first`), watched by a stand-in: `answer(side)` = (sheet, rupees)."""
    core.set_setting("OBS_WATCHLIST", ""); monkeypatch.setattr(OBS, "now_utc", lambda: NOW)
    core.store().append(OBS.TAB, [_pair_row(i, core.iso(NOW - dt.timedelta(days=3))) for i in first] + [_pair_row("OBP-one", core.iso(NOW - dt.timedelta(days=2)))])
    monkeypatch.setattr(M, "ask_sheet", lambda s, p, url, seconds=60, **k: answer("hit" if url.endswith("obsH01") else "sib"))
    try: OBS.run(Brief())
    except RuntimeError as e: assert "watched none of its 1 pair" in str(e)
    return rows()[-1]["state"]


def _good(side): return M.parse_json(fakes.fake_sheet(URL + "obsS01")), 1.0


def test_a_pair_whose_watch_was_cut_says_so(obs, monkeypatch):          # noqa: F811
    def answer(side):
        if side == "sib": M._CALL.last = {"cut": True}; return None, 3.0
        return _good(side)
    assert _one(monkeypatch, answer) == "unwatched: no answer (cut)"


def test_a_pair_the_cap_had_no_room_for_says_so(obs, monkeypatch):          # noqa: F811
    core.set_setting("OBS_CAP_INR", "100"); core.set_setting("OBS_WATCH_EST_INR", "2.5"); bill = [1.0, 1.0, 1.0, 96.0]          # the first pair and its self-check, then this pair's first side
    assert _one(monkeypatch, lambda side: (_good(side)[0], bill.pop(0)), first=("OBP-first",)) == "unwatched: no room under the cap"
    assert bill == [] and rows()[0]["state"] == "watched"


def test_the_months_ai_cap_is_no_room_too(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: True)
    assert M.ask_sheet("s", "p", URL + "x") == (None, 0.0) and M.last_call().get("cap") is True


def test_a_pair_nobody_answered_for_says_so_and_an_older_call_is_never_blamed(obs, monkeypatch):          # noqa: F811
    M._CALL.last = {"cut": True}          # what an older call of this thread left behind
    assert _one(monkeypatch, lambda side: ({}, 1.0)) == "unwatched: no answer"


@pytest.mark.parametrize("before, again", [("unwatched: no answer", False), ("unwatched: no answer (cut)", False), ("unwatched: no room under the cap or no answer", False),
                                           ("unwatched: no room under the cap", True)])
def test_no_answer_in_two_runs_ends_a_pair_and_no_room_never_does(obs, monkeypatch, before, again):          # noqa: F811
    """RULINGS_U2k 8.B kept: a pair that gave no answer twice is never carried again (the words of before 22 Dec count as one). A pair the cap had no room for
    was not asked: it waits on."""
    core.set_setting("OBS_WATCHLIST", ""); monkeypatch.setattr(OBS, "now_utc", lambda: NOW)
    core.store().append(OBS.TAB, [_pair_row("OBP-one", core.iso(NOW - dt.timedelta(days=2)), before)])
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: ({}, 1.0))
    with pytest.raises(RuntimeError): OBS.run(Brief())
    assert bool(OBS.waiting(now=NOW)) is again and rows()[0]["state"] == ("unwatched: no answer" if again else "unwatched twice: no answer")


def test_a_pair_ended_under_the_older_words_stays_ended_and_is_no_voided_week(obs):          # noqa: F811
    core.store().append(OBS.TAB, [_pair_row("OBP-old", core.iso(NOW - dt.timedelta(days=2)), "unwatched twice: no room under the cap or no answer")])
    assert OBS.waiting(now=NOW) == []
    for i, s in enumerate(("no answer", "no answer (cut)", "no room under the cap", "no room under the cap or no answer")):
        core.store().append(OBS.TAB, [_pair_row(f"OBP-{i}", core.iso(NOW - dt.timedelta(days=12)), "unwatched: " + s)])
    core.set_setting("OBS_WATCHLIST", "lane:UCobs01"); assert not [p for p in OBS.schedule_issues(now=NOW) if "voided" in p]

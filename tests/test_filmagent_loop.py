"""The film agent's loop with a scripted Claude and stand-in tools (tests/test_filmagent_api.py): the stops, the pages, the answers that are no answer, the broken tools, the public log. No network, no
money. The stand-in Claude refuses a changed earlier turn as the real one does, so every film here also proves that none was changed: `clean` asks it."""
import json, os, re, sys, time
import pytest
from whatifs import core, filmagent as FA
from tests.test_filmagent_api import CUT, EYE_SAYS, SCRIPT, Claude, Clock, GoodWall, Kit, NoWall, film, priced      # noqa: F401 - fixture

ORDER = {"orders": [{"words": "a man falls through the ice", "seeds": 4}, {"words": "hands on the ice from below"}]}; MOVE = {"orders": [{"words": "a man falls through the ice", "goes_on": ["he sinks on", "he is held"]}]}
SAVE, JOIN, LOOK = {"use": [("save", CUT)]}, {"use": [("join", CUT)]}, {"use": [("sheet", {"takes": ["takes/a.mp4"]})]}
TABLE = [{"shot": f"{i} | 2 s", "does": f"he falls through the ice, {i}", "answer": "the water closes", "where": "on the lake, the red hut behind him", "faces": "to us", "deep": d, "wet": "wet to the chest", "view": v, "take": "takes/a.mp4", "faults": "dark sleeve"} for i, (v, d) in enumerate((("home", "knee"), ("act", "waist"), ("home", "waist"), ("act", "waist"), ("home", "chest"), ("whole body", "free")), 1)]
LINES = {"use": [("ledger", {"lines": [{"take": "takes/a.mp4", "line": "he falls, right"}], "table": TABLE})]}
PICS, CLIPS, DONE, THINK = {"use": [("pictures", ORDER)]}, {"use": [("clips", MOVE)]}, {"use": [("finish", {})]}, {"use": [("ledger", {})]}
WHOLE = [LINES, PICS, LOOK, LINES, CLIPS, LOOK, LINES, JOIN, SAVE, DONE]
LSAVE, LPICS = {"use": LINES["use"] + SAVE["use"]}, {"use": LINES["use"] + PICS["use"]}          # with the shot list, without which no machine is asked

def clean(c): assert c.faults == [], c.faults[:3]
def texts(body, k=0): return "\n".join(b.get("text", "") for b in body["messages"][k]["content"])
def names(body): return [t["name"] for t in body.get("tools") or []]
def talk(c): return [b for b in c.bodies if b.get("tools")][1:]          # the calls of the film itself: not the first check, not the fresh eye
def codes(r): return [x["code"] for x in r["ledger"]]


# ------------------------------------------------------------------ off, and a whole film
def test_off_as_shipped_nothing_is_called(tmp_path, monkeypatch):
    for v in (None, "", "FALSE", "maybe"):
        wd = tmp_path / "wd"; wd.mkdir(exist_ok=True); c = Claude(WHOLE); k = Kit(wd, Clock()); monkeypatch.setattr(core, "FORCED", {} if v is None else {"FILM_AGENT_ON": v}); monkeypatch.delenv("FILM_AGENT_ON", raising=False)
        r = FA.run(type("J", (), {"wd": str(wd), "script": SCRIPT, "topic": ""})(), k.tools(), client=c); assert (r["ok"], r["stop"], c.bodies, k.asked, os.listdir(wd)) == (False, "off", [], [], [])

def test_a_whole_film_from_the_plan_to_the_joined_file(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, WHOLE, monkeypatch); clean(c)
    assert r["ok"] and r["stop"] == "finished" and r["join"] == "joined" and open(r["film"], "rb").read().startswith(b"film") and r["saved"]["cut_list"][0]["to"] == 2
    assert r["calls"] == len(c.bodies) == 12 and r["usd_machine"] == pytest.approx(0.5) and r["usd_api"] == pytest.approx(sum(FA.usd_of(u, r["model"]) for u in c.usages), abs=1e-3)
    assert set(r) == {"ok", "film", "saved", "usd_api", "usd_eye", "usd_machine", "calls", "minutes", "tokens_a_call", "bill", "stop", "join", "model", "ledger"}
    assert {b["model"] for b in c.bodies} == {"fake-opus"} and {b["output_config"]["effort"] for b in c.bodies} == {"high"}
    d = json.load(open(os.path.join(k.wd, "agent_ledger.json"), encoding="utf-8")); assert d["stop"] == "finished" and d["rows"] == r["ledger"] and "saved" not in d and "film" not in d

def test_the_first_call_proves_the_account_before_any_machine(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, WHOLE, monkeypatch); b = c.bodies[0]; assert len(b["messages"]) == 1 and b["max_tokens"] == 2000 and names(b) == names(c.bodies[1]) and c.usages[1]["cache_read_input_tokens"] > 3000
    for n, (status, words, code) in enumerate([(400, "In order to access this model, your organization or workspace must have data retention enabled.", "no_retention"), (400, "Your credit balance is too low to access the Anthropic API.", "no_credit"), (401, "invalid x-api-key", "key_refused"), (404, "model: not found", "no_model"), (400, "tools.3: odd", "bad_request"), (529, "Overloaded", "api_busy")]):
        c = Claude(WHOLE); c.ready = {"status": status, "error": words}; r, c, k = film(tmp_path / str(n), c, monkeypatch)
        assert (r["ok"], r["film"], r["stop"], r["join"], k.asked) == (False, None, code, "no_saved_list", []) and len(c.bodies) == (6 if code == "api_busy" else 1)
    monkeypatch.setattr(core, "FORCED", {"FILM_AGENT_ON": "TRUE"}); wd = tmp_path / "bare"; wd.mkdir(); r = FA.run(type("J", (), {"wd": str(wd), "script": "x", "topic": ""})(), k.tools(), wall=NoWall()); assert (r["stop"], r["ok"], r["usd_api"]) == ("api_fault", False, 0)          # no client of its own in fake mode: nothing leaves


# ------------------------------------------------------------------ the four stops
STOPS = {"api_usd": ({"FILM_AGENT_API_USD": "2.0"}, {}), "machine_usd": ({"FELT_FILM_USD": "1.0"}, {"usd": {"edit": 0.3}}), "minutes": ({"FILM_AGENT_MINUTES": "30"}, {}), "calls": ({"FILM_AGENT_CALLS": "14"}, {})}
def _stopped(which, saved, tmp_path, monkeypatch):
    cells, kit = STOPS[which]; more = {"use": [("edit", ORDER)], "out": 6000}
    return film(tmp_path, ([LINES, SAVE] if saved else [LINES]) + [more], monkeypatch, cells=cells, **kit)

@pytest.mark.parametrize("which", list(STOPS))
def test_no_call_past_a_stop_and_the_runner_joins_the_saved_cut(which, tmp_path, monkeypatch):
    r, c, k = _stopped(which, True, tmp_path, monkeypatch); clean(c); assert r["stop"] == which and r["ok"] and r["join"] == "joined" and k.asked[-1][0] == "join" and k.asked[-1][1]["cut_list"][0]["to"] == 2
    n = {"FILM_AGENT_API_USD": 9, "FELT_FILM_USD": 4, "FILM_AGENT_MINUTES": 120, "FILM_AGENT_CALLS": 60, **{a: float(b) for a, b in STOPS[which][0].items()}}
    assert r["usd_api"] <= n["FILM_AGENT_API_USD"] and r["usd_machine"] <= n["FELT_FILM_USD"] and r["minutes"] <= n["FILM_AGENT_MINUTES"] and r["calls"] == len(c.bodies) <= n["FILM_AGENT_CALLS"]

@pytest.mark.parametrize("which", list(STOPS))
def test_no_saved_cut_is_no_film_and_is_said(which, tmp_path, monkeypatch):
    r, c, k = _stopped(which, False, tmp_path, monkeypatch); clean(c); assert (r["ok"], r["film"], r["saved"], r["stop"], r["join"]) == (False, None, [], which, "no_saved_list") and "join" not in [a[0] for a in k.asked] and codes(r)[-2:] == [which, "no_saved_list"]

def test_the_largest_call_so_far_must_still_fit(tmp_path, monkeypatch):
    big = {"use": [("ledger", {})], "out": 16000}; r, c, k = film(tmp_path, [SAVE, big, THINK], monkeypatch, cells={"FILM_AGENT_API_USD": "1.6"}); dear = max(x["usd"] for x in r["ledger"] if x["tool"] == "claude")
    assert r["stop"] == "api_usd" and r["ok"] and dear > 0.32 and 1.6 - dear < r["usd_api"] <= 1.6          # cheap calls would still fit; the dearest one so far would not
    spent = most = 0
    for x in [x for x in r["ledger"] if x["tool"] == "claude"]: assert spent + most <= 1.6 + 1e-3, x; spent += x["usd"]; most = max(most, x["usd"])

def test_an_answer_can_never_cost_more_than_what_is_left(tmp_path, monkeypatch):
    for n, stop in enumerate(("0.25", "0.3", "0.36", "0.45", "0.9")):
        r, c, k = film(tmp_path / str(n), [dict(THINK, out=128000)], monkeypatch, cells={"FILM_AGENT_API_USD": stop}); assert r["stop"] == "api_usd" and r["usd_api"] <= float(stop), (stop, r["usd_api"])
        assert all(b["max_tokens"] >= 1000 for b in c.bodies)

def test_a_stop_of_nothing_starts_nothing(tmp_path, monkeypatch):
    for cell, code in (("FILM_AGENT_API_USD", "api_usd"), ("FELT_FILM_USD", "machine_usd"), ("FILM_AGENT_MINUTES", "minutes"), ("FILM_AGENT_CALLS", "calls")):
        r, c, k = film(tmp_path / code, WHOLE, monkeypatch, cells={cell: "0"}); assert (r["stop"], r["ok"], c.bodies, k.asked) == (code, False, [], [])

@pytest.mark.parametrize("which", list(STOPS))
def test_pictures_and_clips_leave_the_list_at_70_percent(which, tmp_path, monkeypatch):
    cells, kit = STOPS[which]; r, c, k = film(tmp_path, [LSAVE, {"use": [("edit", ORDER), ("pictures", ORDER)], "out": 5000}], monkeypatch, cells=cells, **{**kit, "usd": {"pictures": 0.05, "edit": 0.15}}); clean(c)
    lists = [("pictures" in names(b), "clips" in names(b)) for b in talk(c)]; assert lists[0] == (True, True) and lists[-1] == (False, False) and lists == sorted(lists, reverse=True) and "edit" in names(talk(c)[-1]) and "sharpen" in names(talk(c)[-1])
    assert "closed" in codes(r) or "stopped" in codes(r); first = lists.index((False, False)); assert len(talk(c)[first]["messages"]) == 1          # the list changes with a new talk only
    stop = {"api_usd": 2.0, "machine_usd": 1.0, "minutes": 30, "calls": 14}[which]; spent = 0          # and no picture was asked once 70% was used
    if which == "machine_usd":
        for name, _a, left in k.asked:
            if name in FA.CLOSED: assert stop - left < 0.7 * stop + 1e-9
            spent += k.usd.get(name, 0)

def test_a_machine_ask_as_large_as_the_largest_must_fit_and_the_tool_is_told_what_is_left(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [LSAVE, CLIPS, {"use": [("edit", ORDER)]}, {"use": [("sharpen", ORDER)]}, {"use": [("sharpen", ORDER)]}, DONE], monkeypatch, cells={"FELT_FILM_USD": "1.0"}, usd={"clips": 0.3, "sharpen": 0.4, "edit": 0.05}); clean(c)
    assert [(a[0], a[2]) for a in k.asked[:3]] == [("clips", 1.0), ("edit", 0.7), ("sharpen", 0.65)] and "closed_money" in codes(r) and r["usd_machine"] == pytest.approx(0.75) and r["ok"]


# ------------------------------------------------------------------ the pages
def _pictures(body): return [b for m in body["messages"] for b in m["content"] if b["type"] == "image"] + [x for m in body["messages"] for b in m["content"] if b["type"] == "tool_result" for x in b["content"] if x["type"] == "image"]

def test_a_page_keeps_the_record_the_man_and_the_last_two_pictures(tmp_path, monkeypatch):
    pin = {"use": [("ledger", {"lines": [{"take": "takes/a.mp4", "line": "reads as kneeling ON the ice, wrong"}], "table": [{"shot": "1 fall", "take": "takes/a.mp4", "faults": "none"}], "pin": "sheets/s2.jpg", "box": [0.1, 0.1, 0.5, 0.6]})]}
    r, c, k = film(tmp_path, [LPICS, LOOK, pin] + [LOOK] * 7 + [SAVE, DONE], monkeypatch); clean(c); t = talk(c); fresh = [b for b in t if len(b["messages"]) == 1][1:]; assert len(fresh) >= 2
    for b in fresh:
        w = texts(b); assert "reads as kneeling ON the ice, wrong" in w and "shot: 1 fall" in w and "a man falls through the ice" in w and SCRIPT["lines"][0] in w and "THE LAST TURNS" in w and "THE MAN, pinned: sheets/s2.jpg" in w
        assert len(_pictures(b)) == 3 and all(m["role"] == "user" for m in b["messages"])          # the man and two sheets; no tool call without its answer can be left behind
    assert all(len([m for m in b["messages"] if m["role"] == "assistant"]) < FA.FOLD_TURNS for b in t) and max(len(_pictures(b)) for b in t) <= 3 + FA.FOLD_TURNS - 1

def test_inside_a_page_nothing_earlier_changes_and_every_call_has_its_answer(tmp_path, monkeypatch):
    from tests.test_filmagent_api import bare
    r, c, k = film(tmp_path, [LPICS, {"use": [("sheet", {"takes": ["takes/a.mp4"]}), ("measure", {}), ("ledger", {})]}, THINK, THINK, LOOK, THINK, THINK, SAVE, DONE], monkeypatch); clean(c); t = talk(c)
    for a, b in zip(t, t[1:]):
        if len(b["messages"]) > 1: assert bare(b["messages"][:len(a["messages"])]) == bare(a["messages"]) and len(b["messages"]) == len(a["messages"]) + 2 and b["tools"] == a["tools"]

def test_the_stand_in_would_have_caught_a_page_that_edits_its_past(tmp_path, monkeypatch):
    real = FA._Film.messages
    def edits(self):          # what the first design did: the sheet of an older turn replaced by words, in place
        for m, _w in self.live[:-2]:
            for b in m["content"]:
                if b["type"] == "tool_result": b["content"] = [{"type": "text", "text": "seen"}]
        return real(self)
    monkeypatch.setattr(FA._Film, "messages", edits); r, c, k = film(tmp_path, [LOOK, LOOK, LOOK, SAVE, DONE], monkeypatch); assert any("bound to a different conversation" in f for f in c.faults)

def test_the_cache_is_read_inside_a_page(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [LOOK, THINK, LOOK, THINK, THINK, SAVE] * 3 + [DONE], monkeypatch); clean(c); t = talk(c); u = [x for b, x in zip(c.bodies, c.usages) if b.get("tools")][1:]
    for b, x in zip(t, u): assert x["cache_read_input_tokens"] >= (0.55 if len(b["messages"]) > 1 else 0.15) * (x["cache_read_input_tokens"] + x["cache_creation_input_tokens"] + x["input_tokens"]) and x["input_tokens"] < 50, len(b["messages"])

def test_a_page_ends_when_its_cache_is_cold_or_a_cut_is_saved(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [THINK, LINES, CLIPS, THINK, THINK, SAVE, THINK, DONE], monkeypatch); n = [len(b["messages"]) for b in talk(c)]; assert n == [1, 3, 5, 1, 3, 5, 1, 3]          # after the clips (seven minutes) and after the saved cut

def test_a_400_in_the_middle_gets_one_fresh_page_and_no_more(tmp_path, monkeypatch):
    bad = {"status": 400, "error": "messages.3: something odd"}; r, c, k = film(tmp_path, [SAVE, LOOK, bad, THINK, DONE], monkeypatch); assert r["stop"] == "finished" and "bad_request" in codes(r); i = [x["code"] for x in r["ledger"] if x["tool"] == "claude"].index("bad_request"); b = c.bodies[i + 1]
    assert len(b["messages"]) == 1 and _pictures(b) == [] and "its pictures are gone" in texts(b)
    r, c, k = film(tmp_path / "2", [SAVE, LOOK, bad], monkeypatch); assert r["stop"] == "bad_request" and r["ok"] and codes(r).count("bad_request") == 3          # twice at the call, once as the stop


# ------------------------------------------------------------------ the fresh eye
def test_the_fresh_eye_gets_the_shot_list_and_the_sheet_and_nothing_else(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [LINES, JOIN, SAVE, DONE], monkeypatch); clean(c); e = [b for b in c.bodies if not b.get("tools")]; assert len(e) == 1 and len(e[0]["messages"]) == 1; w = texts(e[0]) + e[0]["system"][0]["text"]
    assert "he falls through the ice" in w and "You do not know who made it" in w and len(_pictures(e[0])) == 1 and not [x for x in ("dark sleeve", "takes/a.mp4", SCRIPT["lines"][0], "handbook", "your draft", "you made") if x.lower() in w.lower()]
    b = next(b for b in talk(c) if EYE_SAYS in json.dumps(b)); assert "THE FRESH EYE" in json.dumps(b)
    r, c, k = film(tmp_path / "2", [JOIN] * 9 + [SAVE, DONE], monkeypatch); assert len([b for b in c.bodies if not b.get("tools")]) == FA.EYES and r["ok"]

def test_a_blind_fresh_eye_does_not_end_the_film(tmp_path, monkeypatch):
    class Blind(Claude):
        def send(self, body, timeout): return (400, {"error": {"message": "no"}}, 0) if not body.get("tools") else super().send(body, timeout)
    r, c, k = film(tmp_path, Blind([LINES, JOIN, SAVE, DONE]), monkeypatch); assert r["stop"] == "finished" and r["ok"]


# ------------------------------------------------------------------ answers that are no answer
def test_a_refusal_is_reworded_once_then_the_shot_is_left_out(tmp_path, monkeypatch):
    no = {"stop": "refusal", "details": {"category": "bio"}, "use": [("clips", ORDER)]}
    r, c, k = film(tmp_path, [SAVE, no, THINK, DONE], monkeypatch); clean(c); assert r["stop"] == "finished" and "refusal_bio" in codes(r) and "clips" not in [a[0] for a in k.asked]; b = talk(c)[2]; assert len(b["messages"]) == 1 and "milder, plainer words" in texts(b)
    r, c, k = film(tmp_path / "2", [SAVE, LOOK, no, no, THINK, DONE], monkeypatch); clean(c); b = talk(c)[4]; assert r["stop"] == "finished" and "Leave that shot out" in texts(b) and _pictures(b) == []
    r, c, k = film(tmp_path / "3", [SAVE, no], monkeypatch); clean(c); assert r["stop"] == "refused" and r["ok"] and r["calls"] == 5 and [a[0] for a in k.asked] == ["join"]

@pytest.mark.parametrize("stop,code,times", [("schema_enforcement_failed", "schema_failed", 2), ("max_tokens", "cut_short", 3), ("end_turn", "idle", 3), ("model_context_window_exceeded", "too_large", 3)])
def test_an_answer_with_nothing_to_run_is_dropped_and_ends_after_a_few(stop, code, times, tmp_path, monkeypatch):
    odd = {"stop": stop, "use": [] if stop == "end_turn" else [("clips", ORDER)], "text": "I think it is fine."}
    r, c, k = film(tmp_path, [SAVE, THINK, odd, THINK, DONE], monkeypatch); clean(c); assert r["stop"] == "finished" and "clips" not in [a[0] for a in k.asked]
    r, c, k = film(tmp_path / "2", [SAVE, THINK, odd], monkeypatch); clean(c); assert r["stop"] == code and r["ok"] and r["calls"] == 3 + times and [a[0] for a in k.asked] == ["join"]

def test_a_busy_service_is_asked_six_times_and_a_cut_line_is_paid_for(tmp_path, monkeypatch):
    busy, dead = {"status": 529, "error": "Overloaded", "after": 7}, {"hang": True}
    r, c, k = film(tmp_path, [SAVE, busy, busy, THINK, DONE], monkeypatch); clean(c); assert r["stop"] == "finished" and codes(r).count("http_529") == 2
    r, c, k = film(tmp_path / "2", [SAVE, busy], monkeypatch); assert r["stop"] == "api_busy" and r["ok"] and r["calls"] == 8
    r, c, k = film(tmp_path / "5", [SAVE, dead], monkeypatch); assert r["stop"] == "api_busy" and r["ok"] and r["calls"] == 5
    r, c, k = film(tmp_path / "3", [SAVE, dead, THINK, DONE], monkeypatch); assert r["stop"] == "finished"; x = next(x for x in r["ledger"] if x["code"] == "api_no_answer"); assert x["usd"] > 0.3          # it may have been billed: counted whole
    r, c, k = film(tmp_path / "4", [SAVE, {"status": 402, "error": "x"}], monkeypatch); assert r["stop"] == "no_credit" and r["ok"]

def test_another_model_and_a_model_without_a_price_end_the_work(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [SAVE, dict(THINK, model="claude-other-9")], monkeypatch); assert r["stop"] == "other_model" and r["ok"]
    r, c, k = film(tmp_path / "2", WHOLE, monkeypatch, cells={"FILM_AGENT_MODEL": "claude-new-7"}); assert (r["stop"], c.bodies) == ("no_price", [])
    r, c, k = film(tmp_path / "3", WHOLE, monkeypatch, cells={"FILM_AGENT_MODEL": "fake-sonnet", "FILM_AGENT_EFFORT": "odd"}); assert r["ok"] and r["model"] == "fake-sonnet" == c.bodies[3]["model"] and c.bodies[3]["output_config"] == {"effort": "high"}


# ------------------------------------------------------------------ tools that fail
def test_a_tool_that_fails_breaks_or_answers_nonsense_does_not_end_the_film(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, [LSAVE, PICS, CLIPS, LOOK, {"use": [("measure", {}), ("nothing_like_it", {}), ("ledger", {"lines": 7})]}, DONE], monkeypatch, broken=("clips", "sheet")); clean(c)
    assert r["stop"] == "finished" and r["ok"] and codes(r).count("tool_broke") == 3 and "unknown_tool" in codes(r) and r["usd_machine"] == pytest.approx(0.10 + FA.CRASH_USD)          # a machine that broke without a bill is counted
    res = [b for x in talk(c) for m in x["messages"] for b in m["content"] if b["type"] == "tool_result" and b["is_error"]]; assert res
    for n, answer in enumerate((None, {"ok": False, "usd": 0.2, "files": [], "note": "the order was bad"}, {"ok": True, "usd": "nan", "files": ["../../x.png", 7], "note": None}, {"ok": 1})):
        monkeypatch.setattr(Kit, "fn", (lambda real: lambda self, name: (lambda job, **a: answer) if name == "clips" else real(self, name))(Kit.fn)); r, c, k = film(tmp_path / str(n), [LSAVE, CLIPS, DONE], monkeypatch); clean(c); assert r["stop"] == "finished" and r["ok"] and 0 <= r["usd_machine"] <= 0.3; monkeypatch.undo()

def test_a_tool_that_does_not_come_back_is_given_up(tmp_path, monkeypatch, printed):
    said_ = printed()
    kept = []; monkeypatch.setattr(FA, "MACHINE_S", 0.2); real = Kit.fn
    class Q(FA._Quiet):
        def __init__(self): kept.append(self)
    monkeypatch.setattr(FA, "_Quiet", Q); monkeypatch.setattr(Kit, "fn", lambda self, name: (lambda job, **a: time.sleep(1.5) or print("LATE WORDS")) if name == "clips" else real(self, name))
    try: r, c, k = film(tmp_path, [LSAVE, CLIPS, PICS, DONE], monkeypatch); time.sleep(1.8); print("after the film")
    finally: kept[0].open()
    clean(c); out = said_.readouterr().out; assert r["ok"] and r["stop"] == "finished" and "tool_late" in codes(r) and "closed_machine" in codes(r) and "log_kept_shut" in out and "LATE" not in out and "after the film" not in out

def test_the_last_join_falls_back_and_says_so(tmp_path, monkeypatch):
    two = {"use": [("save", {"cut_list": [{"file": "takes/a.mp4", "from": 1, "to": 3}]})]}; real = Kit.fn
    def picky(self, name):
        go = real(self, name)
        return (lambda job, **a: go(job, **a) if a["cut_list"][0]["to"] == 2 else {"ok": False, "usd": 0, "files": [], "note": "x"}) if name == "join" else go
    monkeypatch.setattr(Kit, "fn", picky); r, c, k = film(tmp_path, [SAVE, two, DONE], monkeypatch); assert r["ok"] and r["join"] == "joined_older_cut"
    def once(self, name):
        go = real(self, name)
        return (lambda job, **a: go(job, **a) if "join" not in [x[0] for x in self.asked] else {"ok": False}) if name == "join" else go
    monkeypatch.setattr(Kit, "fn", once); r, c, k = film(tmp_path / "2", [JOIN, SAVE, DONE], monkeypatch); assert r["ok"] and r["join"] == "joined_before" and open(r["film"], "rb").read().startswith(b"film")
    r, c, k = film(tmp_path / "3", [SAVE, DONE], monkeypatch, broken=("join",)); assert (r["ok"], r["film"], r["join"]) == (False, None, "join_failed")

def test_only_files_of_the_work_folder_and_a_cut_that_is_there(tmp_path, monkeypatch):
    (tmp_path / "secret.png").write_bytes(b"x"); out = str(tmp_path / "secret.png"); bad = lambda f: {"use": [("sheet", {"takes": [f]})]}
    r, c, k = film(tmp_path / "f", [{"use": [("finish", {})]}, bad("../secret.png"), bad(out), bad("agent_private/saved.json"), bad("/proc/self/environ"), {"use": [("save", {"cut_list": [{"file": "takes/none.mp4"}]}), ("save", {}), ("ledger", {"pin": "../secret.png"})]}, SAVE, {"use": [("mark", {"takes": ["takes/a.mp4", "and/or he falls."]})]}, DONE], monkeypatch); clean(c)
    assert codes(r).count("outside") == 4 and codes(r).count("bad_cut") == 2 and "no_picture" in codes(r) and codes(r).count("no_saved_list") == 1 and "sheet" not in [a[0] for a in k.asked] and r["ok"]
    a = next(a for a in k.asked if a[0] == "mark")[1]["takes"]; assert os.path.samefile(a[0], os.path.join(k.wd, "takes", "a.mp4")) and a[1] == "and/or he falls."

def test_the_shell_is_there_only_behind_a_wall(tmp_path, monkeypatch):
    cmd = {"use": [("shell", {"command": "python3 -c 'print(1)'"})]}; w = GoodWall(); r, c, k = film(tmp_path, [SAVE, cmd, DONE], monkeypatch, wall=w); assert "shell" in names(c.bodies[0]) and w.ran == ["python3 -c 'print(1)'"] and "wall_stands" in codes(r)
    r, c, k = film(tmp_path / "2", [SAVE, cmd, DONE], monkeypatch); assert "shell" not in names(c.bodies[0]) and r["ledger"][0]["code"] == "no_wall" and "no_shell" in codes(r) and r["ok"]


# ------------------------------------------------------------------ what the public may read
def test_the_public_log_holds_no_word_of_the_film(tmp_path, monkeypatch, printed):
    said_ = printed()
    odd = {"use": [("clips", MOVE), (SCRIPT["title"], {}), ("caption", {"takes": SCRIPT["lines"]})], "text": SCRIPT["lines"][2]}
    r, c, k = film(tmp_path, [LINES, PICS, LOOK, odd, JOIN, SAVE, DONE], monkeypatch, broken=("clips",), chatty=True); out, err = said_.readouterr(); assert r["ok"] and err == "" and out.count("film agent | ") == len(r["ledger"]) == len(out.splitlines())
    words = {w.lower() for t in [SCRIPT["title"], "walruses"] + SCRIPT["lines"] + SCRIPT["facts"] + [o["words"] for o in ORDER["orders"]] for w in re.findall(r"[A-Za-z]{4,}", t)} - {"film", "from"}
    public = (out + json.dumps(r["ledger"]) + open(os.path.join(k.wd, "agent_ledger.json"), encoding="utf-8").read()).lower(); assert not [w for w in words if re.search(rf"\b{w}\b", public)] and k.wd.lower() not in public and "toolu" not in public
    assert all(re.fullmatch(r"film agent \| t\d+ \| [a-z_]+ \| \d+ s \| USD \d+\.\d{3} \| [a-z0-9_]+", x) for x in out.splitlines()), out[:400]
    assert SCRIPT["lines"][1] in open(os.path.join(k.wd, "agent_private", "printed.txt"), encoding="utf-8").read(); print("open again"); assert "open again" in said_.readouterr().out          # what the tools printed is kept, privately; the log is open again after the film

def test_a_fault_of_the_runner_itself_still_ends_in_a_joined_film(tmp_path, monkeypatch):
    real = FA._Film.count
    def breaks(self):
        if self.saves: raise KeyError(SCRIPT["title"])
        return real(self)
    monkeypatch.setattr(FA._Film, "count", breaks); r, c, k = film(tmp_path, [SAVE, THINK], monkeypatch); assert r["stop"] == "runner_fault" and r["ok"] and "fault_keyerror" in codes(r)


# ------------------------------------------------------------------ the handbook
def test_the_handbook_fits_and_holds_its_orders():
    t = open(FA.HANDBOOK, encoding="ascii", newline="").read(); assert "\r" not in t and len(t) / 2.5 <= 15000
    for w in ("ALL BASE PICTURES in one ask", "THE FIRST MOVE ALONE", "NOT PROVEN YET", "ALL OTHER CLIPS in one ask", "before 40% of the money", "THREE WORST", "14 of 18", "22 of 41", "18 of 23", "30 of 36", "WORDS THAT FAILED", "One man, one set of clothes", "No gore", "No method a viewer could copy", "to oneself", "Silence before the first hit", "The end runs into the first shot", "AS ITS FIRST FRAME SHOWS IT",
              "WORDS ON THE FIRST FRAME", "gone by 1.9 s", "second colour", "SIX TO SIXTEEN PICTURES", "ONE ACT AND ITS ANSWER", "THE HOME VIEW", "at least three times", "ONE SIGN THAT GROWS", "THE WHOLE MAN in at least half", "A face alone at most twice", "None under 1.5 s but the hit", "ONE PLACE, ONE LANDMARK", "NEVER AT A CUT", "ONE HEIGHT", "ONE THING ON THE SCREEN AT A TIME", "ONE cry", "Write orders and verdicts in short lines", "An edit reads ONE picture",
              "agree from shot to shot", "name a way out need a picture", "never lie over clothes", "needs the doing", "bright and sharp", "where is it weaker"): assert w in t, w          # orders 4, 6, 7 and 9 to 13 of 23 Dec
    assert t.isascii() and not [w for w in ("no title", "17 pieces", "FIVE TO EIGHT", "two thirds", "black_clock", "turnaround", "The camera shakes", "Never three texts", "One look inside") if w in t]          # what order 12 took back


# ------------------------------------------------------------------ long runs, and what they cost
def long_film(turns, out=3000):
    """A film of `turns` answers as a careful agent makes it: one ask of pictures, one of clips, then looks, lines, code, joins and mends."""
    lines = {"use": [("ledger", {"lines": [{"take": f"takes/clips5_{i}.mp4", "line": "he is hit from behind and jolts forward, right; the sleeve is lighter than in the first picture"} for i in range(8)], "table": [{"shot": f"{i} | 2 s", "does": f"his hands claw at the sand, try {i}", "answer": "the sand closes over his chest", "where": "in the hole, the red rock behind him", "faces": "to the sea, left", "deep": ("shin", "knee", "waist", "chest")[min(3, i // 3)], "wet": "wet to the chest", "view": "home" if i % 3 == 0 else "act" if i % 3 == 1 else "whole body", "take": f"takes/clips5_{i}.mp4", "faults": "first half second still"} for i in range(12)]})], "out": out}
    order = {"orders": [{"words": "First person, camera at the bottom of a deep narrow hole in pale sand, looking straight up; my own two bare forearms reach up along the wall. No other person, no writing. Photo, hard sunlight. " * 2, "seeds": 4} for _ in range(8)]}; first = {"orders": [dict(order["orders"][0], goes_on=["he sinks on, his arms go up", "the sand packs hard round him"])]}
    code, look, join = {"use": [("mark", {"takes": ["takes/a.mp4"]}), ("shake", {"takes": ["takes/a.mp4"]})], "out": out}, dict(LOOK, out=out), dict(JOIN, out=out)
    start = [lines, {"use": [("pictures", order)], "out": 2 * out}, look, lines, {"use": [("clips", first)], "out": out}, look, dict(lines, use=lines["use"] + [("ledger", {"lines": [{"take": "takes/clips5_0.mp4", "line": "the same man to its end"}, {"take": "takes/clips4_0.mp4", "line": "the same man to its end"}, {"take": "takes/clips3_0.mp4", "line": "the same man to its end"}]})]), {"use": [("clips", order)], "out": 2 * out}, look, lines, code, join, dict(SAVE, out=800)]
    return lambda body, n: DONE if n >= turns - 1 else start[n] if n < len(start) else [look, lines, code, {"use": [("edit", order)], "out": out}, look, lines, code, join, dict(SAVE, out=800), code][(n - len(start)) % 10]

def test_sixty_turns_end_in_a_joined_file(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, long_film(99), monkeypatch, side=1568, cells={"FILM_AGENT_MINUTES": "400", "FILM_AGENT_API_USD": "30", "FELT_FILM_USD": "9", "FILM_AGENT_CALLS": "66"}); clean(c)
    assert r["stop"] == "calls" and r["calls"] == 66 and len(talk(c)) >= 60 and r["ok"] and os.path.getsize(r["film"]) > 0 and r["join"] == "joined" and [len(a[1]["orders"]) for a in k.asked if a[0] == "clips"] == [1, 8]

def test_a_film_of_fifty_calls_stays_small_and_inside_its_money(tmp_path, monkeypatch):
    r, c, k = film(tmp_path, long_film(46), monkeypatch, side=1568); clean(c); u = c.usages; whole = [x["input_tokens"] + x["cache_read_input_tokens"] + x["cache_creation_input_tokens"] for x in u]
    print(f"calls {r['calls']} tokens a call {r['tokens_a_call']} most {max(whole)} read {sum(x['cache_read_input_tokens'] for x in u)} written {sum(x['cache_creation_input_tokens'] for x in u)} fresh {sum(x['input_tokens'] for x in u)} out {sum(x['output_tokens'] for x in u)} USD {r['usd_api']} machines {r['usd_machine']} minutes {r['minutes']}", file=sys.stderr)
    assert r["stop"] == "finished" and r["ok"] and 48 <= r["calls"] <= 52 and r["tokens_a_call"] == pytest.approx(sum(whole) / len(whole), abs=1) and r["tokens_a_call"] <= 70000 and max(whole) <= FA.FOLD_TOKENS + 25000 and r["usd_api"] < 7

def test_a_schema_with_a_word_of_its_own_is_cleaned(tmp_path, monkeypatch):
    real = Kit.tools
    def odd(self, *a): t = real(self, *a); t["mark"]["schema"] = {"type": "object", "x-order": 3, "properties": {"nullable": {"type": "string", "nullable": True}, "kind": {"enum": ["x-order"], "type": "string"}}}; return t
    monkeypatch.setattr(Kit, "tools", odd); r, c, k = film(tmp_path, [SAVE, DONE], monkeypatch); clean(c); assert r["ok"] and next(t for t in c.bodies[0]["tools"] if t["name"] == "mark")["input_schema"] == {"type": "object", "properties": {"nullable": {"type": "string"}, "kind": {"enum": ["x-order"], "type": "string"}}}

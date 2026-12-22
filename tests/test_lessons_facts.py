"""LESSONS 2 (22 Dec 2026, BRIEFS/LESSONS_BRIEF.md point 2; NO_HANDS row 3): the science of a Short is looked up at a source, once, on its last text and before
its voice is bought. A wrong or unfounded line is written again once with the source's fact; still wrong = the next topic. A look that found no source is
"could not look" and never counts as right: the Short waits for the next tick, at most twice. Fake mode, no keys, no network."""
import datetime as dt
import json
import pytest
from whatifs import core, costguard as CG, fakes as FK, formats as FMT, governor as G, models as MDL, prompts as P, room as RM, shortfacts as SF, shorthook as SHH, shorts2 as SH, specials as SP
from whatifs.core import store
from tests.test_s1d_clips import _d_run

NOW = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
TICK = lambda n: NOW + dt.timedelta(minutes=30 * n)
HITS = [{"url": "https://search.example/redirect/a", "title": "noaa.gov", "page_age": ""}, {"url": "https://search.example/redirect/b", "title": "nature.com", "page_age": ""}]
RIGHT = {"checked": 2, "issues": [], "claims": [{"claim": "a tornado lifts roofs", "source": "www.noaa.gov"}]}
WRONG = {"checked": 2, "issues": [{"claim": "the wind is 900 miles an hour", "severity": "wrong", "problem": "too fast", "correction": "the fastest ever measured is about 300 miles an hour (nature.com)"}]}
WEAK = {"checked": 2, "issues": [{"claim": "it always turns left", "severity": "weak", "problem": "no source", "correction": "most turn one way in the north, not all"}]}

class Heard(RuntimeError): pass


@pytest.fixture(autouse=True)
def looked(setting): setting("SHORT_FACTS_ON", "TRUE")      # as his Sheet has it (tests/conftest.py switches it off for the older tests)


@pytest.fixture
def road(monkeypatch, tmp_path, setting):
    """shorts2.run up to the voice: `said` = what happened in order; `looks` = the answers of the next searches (the last one again when they run out)."""
    _d_run(monkeypatch, tmp_path, setting); setting("SHORT_STOP_AFTER", "9")
    class R: said, looks, asked, voiced, wrote = [], [RIGHT], [], [], []
    R.said, R.looks, R.asked, R.voiced, R.wrote, R.who = [], [RIGHT], [], [], [], []
    real = MDL.ask
    def ask(role, system, prompt, *a, **k):
        if role in ("research", "facts_second"):
            assert k.get("search") is True; R.said.append("look"); R.who.append(role); R.asked.append(str(system) + "\n" + str(prompt))
            x = R.looks.pop(0) if len(R.looks) > 1 else R.looks[0]
            if isinstance(x, Exception): raise x
            who, hits, rep = x if isinstance(x, tuple) else ("gem_pro", HITS, x)
            MDL._note_call("gemini", who, "m", 0.0, (), hits); return json.loads(json.dumps(rep))
        if role == "short_writer": R.said.append("write"); R.wrote.append(prompt)
        return real(role, system, prompt, *a, **k)
    monkeypatch.setattr(MDL, "ask", ask); monkeypatch.setattr(RM, "ask", ask)
    def voice(sc, ep, wd, sub="voice"): R.said.append("voice"); R.voiced.append(FMT.short_lines(sc)); raise Heard("the test stops here")
    monkeypatch.setattr(SH, "voice", voice)
    R.run = staticmethod(lambda n=0, **k: SH.run(force=True, publish=False, now=TICK(n), **k))
    return R

def _rows(): return store().rows("Specials")
def _facts(r): return json.loads(r["facts"])


# ------------------------------------------------------------------ one look, on the last text, before the voice
def test_the_whole_script_is_looked_up_once_before_its_voice_and_the_row_keeps_claim_and_link(road):
    road.run(); r = _rows()[-1]
    assert [x for x in road.said if x != "write"] == ["look", "voice"], road.said
    for line in road.voiced[0]: assert line in road.asked[0]                                         # the lines that are voiced, every one
    f = _facts(r); assert f["claims"] == [{"claim": "a tornado lifts roofs", "is": "right", "fact": "", "link": HITS[0]["url"]}], f
    assert core.TABS["Specials"][-1] == "facts"


def test_a_wrong_line_is_written_again_once_with_the_sources_fact(road):
    road.looks[:] = [WRONG, RIGHT]; road.run()
    assert road.said[road.said.index("look"):] == ["look", "write", "look", "voice"], road.said
    fix = road.wrote[-1]; assert "900 miles an hour" in fix and "about 300 miles an hour" in fix and "The Short:" in fix
    f = _facts(_rows()[-1]); bad = [c for c in f["claims"] if c["is"] == "wrong"]
    assert bad and bad[0]["link"] == HITS[1]["url"] and "300 miles" in bad[0]["fact"] and [c for c in f["claims"] if c["is"] == "right"], f


def test_an_unfounded_line_is_written_again_once_and_a_simplification_left_is_no_stop(road):
    road.looks[:] = [WEAK, WEAK]; road.run()
    assert road.said[road.said.index("look"):] == ["look", "write", "look", "voice"], road.said
    assert [c["is"] for c in _facts(_rows()[-1])["claims"]].count("unfounded") == 2 and "neither the sources you found nor the facts given above" in road.asked[0]


def test_still_wrong_is_held_before_any_voice_and_the_next_topic_is_another(road, monkeypatch):
    road.looks[:] = [WRONG]; r = road.run(); row = _rows()[-1]
    assert r["ok"] is False and r["failed"] == ["short_facts"] and road.said.count("look") == 2 and "voice" not in road.said, (r, road.said)
    assert row["status"] == "HELD (short_facts)" and SP.SHORT_CHECK_WORDS["short_facts"] and not SH._made(row)
    # FELTK: the two lines that asked whatifs/lessons.py (LESSONS 1, not on this branch) stay on desk/lessons-22dec


def test_the_topic_a_source_refused_is_not_the_next_one(monkeypatch, tmp_path):
    p = tmp_path / "s.json"; monkeypatch.setattr(SH, "SLATE_PATH", str(p)); from whatifs import premise as PRM
    base = {"title": "What If Rain Fell Up Over Your House?", "first_picture": "the man on his porch as raindrops rise", "first_sentence": "When rain falls up, your roof goes first.", "count_from": "", "count_to": ""}
    p.write_text(json.dumps([dict(base, id=i, premise=f"What if {i} rose?") for i in ("R1", "R2")]), encoding="utf-8")
    row = lambda sid, st, n, **k: store().append("Specials", [{"ts": core.iso(TICK(n)), "id": sid, "kind": "short", "format": "D", "status": st, "made": "", **k}])
    row("SHA", "HELD (short_facts)", 0, slate="R1", premise="What if R1 rose?"); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R2"
    row("SHB", f"FAILED ({SH.NO_LOOK})", 1, slate="R2", premise="What if R2 rose?"); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R1"      # each once more, never twice in a row
    p.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(PRM, "bench_rows", lambda **k: [{"bench_id": f"B{i}", "premise": f"What if B{i} rose?", "src": "ai", "status": "READY"} for i in (1, 2)])
    row("SHC", "HELD (short_facts)", 2, premise="What if B1 rose?"); assert SH.pick_topic(None, NOW, "D")["premise"] == "What if B2 rose?"


# ------------------------------------------------------------------ could not look
NO_ANSWER, NO_SOURCE, CHEAP = RuntimeError("the search is down"), ("gem_pro", [], RIGHT), ("gem_flash", HITS, RIGHT)

@pytest.mark.parametrize("blind", [NO_ANSWER, NO_SOURCE, CHEAP, ("gem_pro", HITS, {"checked": 0})], ids=["no answer", "no source", "a cheap model", "no list"])
def test_could_not_look_waits_for_the_next_tick_with_its_script_and_is_never_right(road, blind):
    road.looks[:] = [blind]; r = road.run(); row = _rows()[-1]
    assert r["ok"] is False and r["skipped"] == "facts" and "voice" not in road.said and "could not be looked up" in row["status"], (r, row["status"])
    assert row["status"].startswith(SH.VOICE_WAITING) and SH._unmade(row) and _facts(row)["waits"] == 1 and not _facts(row)["ok"]
    assert SH.voice_waiting(TICK(1))["id"] == row["id"] and SH.due(TICK(1))                          # the next tick, not hours later
    n = road.said.count("write"); road.looks[:] = [RIGHT]; road.run(1)
    assert road.said.count("write") == n and road.said[-2:] == ["look", "voice"] and len(_rows()) == 1, road.said      # its script is never paid twice
    assert not str(_rows()[-1].get("voice_tries") or "").strip() or SH._voice_tries(_rows()[-1]) == 1                    # a wait for the search is no try of the voice


def test_after_two_waits_it_is_the_next_topic(road):
    road.looks[:] = [NO_ANSWER]
    for n in range(3): r = road.run(n)
    row = _rows()[-1]; assert len(_rows()) == 1 and road.said.count("look") == 3 and "voice" not in road.said
    assert row["status"] == f"FAILED ({SH.NO_LOOK})" and "could not" in SH.NO_LOOK and r["skipped"] == "facts", (row["status"], r)
    assert SH.voice_waiting(TICK(9)) is None


def test_a_wait_after_the_rewrite_keeps_the_rewrite_and_buys_no_second_one(road):
    road.looks[:] = [WRONG, NO_ANSWER]; road.run(); assert road.said.count("write") and _facts(_rows()[-1])["fixed"] == 1
    n = road.said.count("write"); road.looks[:] = [WRONG]; r = road.run(1)
    assert road.said.count("write") == n and r["failed"] == ["short_facts"], (r, road.said)              # still wrong: it was written again once already


# ------------------------------------------------------------------ the launch rows' facts are sources
def test_the_launch_rows_facts_count_as_sources(road, monkeypatch):
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if a tornado crossed your road?", "follow_of": "", "family": "F01", "facts": "PLANTED: a thigh bone breaks near ten times the body's weight."})
    road.looks[:] = [dict(RIGHT, claims=[{"claim": "ten times the weight breaks a leg", "source": "given"}])]; road.run()
    a = road.asked[0]; i = a.index("PLANTED: a thigh bone"); assert "count as sources" in a[:i] and P.FACTCHECK[:60] in a
    assert _facts(_rows()[-1])["claims"][0]["link"] == SF.GIVEN


# ------------------------------------------------------------------ a text changed after the voice is looked up too; none is paid twice
def test_a_rewrite_after_the_voice_is_looked_up_before_it_is_voiced_again(road, monkeypatch):
    road.run(); sc = json.loads(FK.fake_reply("short_script", "SHORT FORMAT: D")); ep = _rows()[-1]["id"]
    monkeypatch.setattr(SHH, "pre_voice", lambda sc, *a, **k: sc); topic = {"premise": "What if a tornado crossed your road?"}
    def again(s): del road.said[:]; SH._road_again(s, ep, "D", "when", [], ".", topic, False, "v2")
    old = dict(sc, beats=[dict(b, line=l) for b, l in zip(sc["beats"], road.voiced[0])])
    with pytest.raises(Heard): again(old)
    assert road.said == ["voice"]                                                                       # the same lines: looked up already
    new = dict(old, beats=[dict(old["beats"][0], line="The wind is 900 miles an hour.")] + old["beats"][1:])
    for x in (WRONG, NO_ANSWER):
        road.looks[:] = [x]
        with pytest.raises(RuntimeError) as e: again(new)
        assert not isinstance(e.value, Heard) and road.said == ["look"], road.said                      # refused, nothing voiced: the version before stands
    road.looks[:] = [RIGHT]
    with pytest.raises(Heard): again(new)
    assert road.said == ["look", "voice"]


def test_a_short_that_waited_for_its_voice_is_not_looked_up_twice(road, monkeypatch):
    from whatifs.voice import NewVoiceOnce
    def down(sc, ep, wd, sub="voice"): road.said.append("voice"); raise NewVoiceOnce("no voice")
    monkeypatch.setattr(SH, "voice", down); road.run(); assert _rows()[-1]["status"].startswith(SH.VOICE_WAITING) and road.said.count("look") == 1
    SH.run(force=True, publish=False, now=NOW + dt.timedelta(hours=2)); assert road.said.count("voice") == 2 and road.said.count("look") == 1, road.said


def test_after_a_blind_look_the_other_makers_search_is_asked_at_the_next_tick(road, monkeypatch):
    """A provider whose answers come without their sources must not stop every Short: the second look is the other family's, the third the first one's again."""
    road.looks[:] = [NO_SOURCE]; road.run(0); road.run(1); road.run(2)
    assert road.who == ["research", "facts_second", "research"] and "voice" not in road.said, road.who
    assert [x[0] for x in MDL.CHAINS[MDL.route("facts_second")[0]]] == ["c", "c"] and MDL.CHAINS["research"][0][0] == "g"      # another maker, and never a cheap model


def test_the_other_makers_answer_counts_and_a_later_rewrite_is_asked_of_who_could_look(road, monkeypatch):
    road.looks[:] = [NO_SOURCE, ("sonnet", HITS, RIGHT)]; road.run(0); road.run(1)
    assert road.who == ["research", "facts_second"] and road.said[-1] == "voice"
    ep = _rows()[-1]["id"]; SF.again({"title": "t", "beats": [{"line": "Another line."}]}, {"premise": "p"}, ep); assert road.who[-1] == "facts_second"


def test_the_other_makers_search_asks_the_months_money_first(road, monkeypatch):
    road.looks[:] = [NO_SOURCE]; road.run(0); asked = []
    whole = SH.est_inr("D") + SF.second_inr() - 0.2                                                    # the other search and the road after it: that is what is refused
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (est < whole, "Rs 1 left"))[1])
    road.run(1); assert road.who == ["research", "research"] and max(asked) >= whole and 10 < SF.second_inr() < 25, (road.who, asked)


def test_the_look_asks_for_plain_sentences_before_its_json():
    """Google leaves the sources out of an answer that is nothing but JSON (developers' reports, Dec 2026): the reading in words comes first, and is parsed past."""
    assert SF.ASK.index("plain sentences") < SF.ASK.index("THEN the JSON") and "code block" in SF.ASK
    assert MDL.parse_json('noaa.gov says a tornado lifts roofs.\nNothing else stood out.\n{"checked": 1, "issues": [], "claims": []}') == {"checked": 1, "issues": [], "claims": []}


# ------------------------------------------------------------------ its switch and its money
def test_the_switch_and_the_money(road, setting):
    assert core.DEFAULTS["SHORT_FACTS_ON"][0] == "FALSE"      # FELTK (23 Dec): shipped OFF on this branch; TRUE on desk/lessons-22dec, and that one stands at the join
    L = {l["key"]: l for l in CG.lines("short", fmt="D")}; mine = L["short_facts"]["inr"]
    assert L["short_facts"]["calls"] == {"text:research": 2} and 5 < mine < 16, mine
    assert SH.est_inr("D") == pytest.approx(sum(l["inr"] for l in L.values()), abs=0.1)                    # inside the one estimate the money door asks about before any paid call
    setting("SHORT_FACTS_ON", "FALSE"); assert set(L) - {l["key"] for l in CG.lines("short", fmt="D")} == {"short_facts"}
    road.run(); assert "look" not in road.said and road.said[-1] == "voice"


def test_the_rewrite_asks_the_months_money_first(road, monkeypatch):
    """Like every rewrite of a Short (the free mend's door): what it costs AND the road after it. Refused = nothing is written; a wrong line is still never spoken."""
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (len(asked) == 1, "Rs 1 left"))[1])      # the Short itself may start, its rewrite may not
    road.looks[:] = [WRONG, RIGHT]; r = road.run()
    assert r["failed"] == [SH.FACTS] and road.said[road.said.index("look"):] == ["look"], (r, road.said)
    assert len(asked) == 2 and asked[1] >= core.S("SHORT_VARIANT_EST_INR", float) + sum(l["inr"] for l in CG.lines("short", fmt="D")) - 0.1, asked


def test_januarys_shorts_are_all_still_paid_with_the_look_counted(setting, monkeypatch):
    """His own Sheet after his one tap (tests/test_s1z_fit.py), the push's January of 23 Shorts at the old and unraised cap: every one is still paid."""
    from whatifs import governor as G
    from tests.test_s1z_fit import _his, _tap, _clock, DEC, JAN, FEB
    _his(setting, monkeypatch); setting("SHORT_FACTS_ON", "TRUE"); _tap(monkeypatch, DEC)
    for when, owed in ((DEC, 18), (JAN, 23), (FEB, 12)):
        _clock(monkeypatch, when); sh = G.share_now(when); assert sh["pays"] == sh["owed"] == owed and G.yields(when)["fits"], (when, sh)


def test_the_long_videos_check_is_the_same_question(monkeypatch):
    seen = []; monkeypatch.setattr(RM, "ask", lambda *a, **k: seen.append((a, k)) or {"issues": []})
    s = {"script": "## BEAT 1\n[calm] Hello.", "facts": [{"claim": "c"}]}
    assert RM.fact_check({"premise": "What if?"}, s, "EP1") is s and seen[0][0][0] == "research" and seen[0][1]["search"] is True and seen[0][0][2] == "Check the facts now."

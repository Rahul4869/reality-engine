"""DUET JOB 41 (G10): a long video built from a Short answers that Short's question within HOOK_ANSWER_S seconds of speech - the writer is told so,
a free code check counts the spoken words before the answer (at WPM_ESTIMATE, 150 = 2.5 words a second) and, if late, asks ONE rewrite of the
opening only. A long video not built from a Short is unchanged."""
import os
from whatifs import core, ladder as LAD, room as ROOM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = "Your tide just stopped."                                                   # 4 spoken words
ANSWER = "The Moon falls into the Pacific and the sea climbs ten metres in an hour."
REST = "## BEAT 2\n[DIRECTOR] And then the real trouble starts far inland.\n[DIRECTOR] Nobody had planned for a second high tide."


def _short(sid="SHJ41"):
    LAD.enter({"id": sid, "premise": "What if the Moon fell into the sea?", "hook": "you_pov"}, hook_line=LINE)
    return {"ladder": sid}


def _script(words_before):
    """A narration whose answer starts after `words_before` spoken words (the Short's first line counted)."""
    fill = " ".join(["wait"] * (words_before - 4))
    text = f"## BEAT 1\n[DIRECTOR] [tension] {LINE}\n[DIRECTOR] {fill}\n[DIRECTOR] [reveal] {ANSWER}\n{REST}"
    return {"script": text, "hook_answer": ANSWER}


def _no_call(*a, **k):
    raise AssertionError("no rewrite may be asked")


def test_the_cell_sits_right_after_fact_check_on():
    keys = list(core.DEFAULTS)
    assert keys[keys.index("FACT_CHECK_ON") + 1] == "HOOK_ANSWER_S" and core.DEFAULTS["HOOK_ANSWER_S"][0] == "10"


def test_an_opening_that_answers_at_word_20_passes_with_no_rewrite(monkeypatch):
    sp = _short(); sc = _script(20)
    assert ROOM.hook_answer_at(sc["script"], ANSWER) == 20
    monkeypatch.setattr(ROOM, "ask", _no_call)
    out, rec = ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41A")
    assert out is sc and rec["ok"] and rec["at_s"] == 8.0 and rec["rewrites"] == 0, rec            # 20 words at 2.5 a second = 8 s


def test_an_opening_that_answers_at_word_60_asks_one_rewrite_of_the_opening_only(monkeypatch):
    sp = _short(); sc = _script(60); calls = []

    def ask(role, system, prompt, **k):
        calls.append((role, prompt, k.get("fake_key")))
        head = prompt.split("OPENING:\n", 1)[1]
        assert REST not in head and LINE in head                                                    # only the opening travels; it starts on the Short's line
        return {"opening": f"## BEAT 1\n[DIRECTOR] [tension] {LINE}\n[DIRECTOR] [reveal] {ANSWER}\n[DIRECTOR] " + " ".join(["wait"] * 56), "hook_answer": ANSWER}
    monkeypatch.setattr(ROOM, "ask", ask)
    out, rec = ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41B")
    assert len(calls) == 1 and calls[0][0] == "rewrite" and calls[0][2] == "hook_answer", calls
    assert "within the first 10 seconds" in calls[0][1] and f'Keep its first line word for word: "{LINE}"' in calls[0][1]
    assert rec["rewrites"] == 1 and rec["fixed"] and rec["ok"] and rec["at_s"] == 1.6, rec        # 4 words = 1.6 s
    assert out["script"].endswith(REST) and out["script"].count("## BEAT") == 2                    # the rest of the narration byte for byte


def test_a_rewrite_that_is_still_late_is_not_kept_and_no_second_is_asked(monkeypatch):
    sp = _short(); sc = _script(60); calls = []
    monkeypatch.setattr(ROOM, "ask", lambda role, system, prompt, **k: calls.append(role) or {"opening": prompt.split("OPENING:\n", 1)[1], "hook_answer": ANSWER})
    out, rec = ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41C")
    assert calls == ["rewrite"] and out is sc and rec["rewrites"] == 1 and not rec["fixed"] and not rec["ok"] and rec["at_s"] == 24.0, rec


def test_no_answer_named_is_late_and_a_rewrite_that_drops_the_shorts_line_is_refused(monkeypatch):
    sp = _short(); sc = dict(_script(20), hook_answer=""); calls = []
    monkeypatch.setattr(ROOM, "ask", lambda role, system, prompt, **k: calls.append(role) or {"opening": f"## BEAT 1\n[DIRECTOR] [reveal] {ANSWER}", "hook_answer": ANSWER})
    out, rec = ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41D")
    assert calls == ["rewrite"] and out is sc and rec["at_s"] is None and not rec["ok"], rec


def test_the_writers_brief_carries_the_rule_only_for_a_long_video_from_a_short():
    sp = _short()
    s = ROOM.hook_answer_brief(sp)
    assert s.startswith("ANSWER THE SHORT FIRST (fixed):") and "within the first 10 seconds of speech (the first 25 spoken words" in s and '"hook_answer"' in s, s
    assert LINE in s and "What if the Moon fell into the sea?" in s
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read()
    assert "wbrief = GR.insert_before_json(wbrief, hook_answer_brief(spine))" in src                 # in the writer's brief ...
    assert "script, d[\"hook_answer\"] = hook_answer_pass(script, wbrief, spine, episode, reserve_s=reserve)" in src     # ... and checked after the last rewrite


def test_a_long_video_not_from_a_short_is_untouched(monkeypatch, setting):
    monkeypatch.setattr(ROOM, "ask", _no_call)
    LAD.override("test", "a topic that never started as a Short")
    ovr = next(r for r in core.store().rows(LAD.TAB) if r.get("state") == "OVERRIDE")
    sc = _script(60)
    for sp in ({}, {"ladder": ""}, {"ladder": "NOPE"}, {"ladder": ovr["id"]}):
        assert ROOM.hook_answer_brief(sp) == "" and ROOM.short_question(sp) is None
        out, rec = ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41E")
        assert out is sc and rec == {}
    assert GR_same("BRIEF\nReturn JSON: {}", {})
    setting("HOOK_ANSWER_S", "0")                                                                  # off: a Short's long video as before too
    sp = _short("SHJ41OFF")
    assert ROOM.hook_answer_brief(sp) == "" and ROOM.hook_answer_pass(sc, "BRIEF", sp, "EPJ41F") == (sc, {})


def GR_same(brief, spine):
    """The brief of a long video not built from a Short stays byte for byte."""
    from whatifs import growth as GR
    return GR.insert_before_json(brief, ROOM.hook_answer_brief(spine)) == brief


def test_the_room_hands_the_rule_to_the_writer_and_checks_the_final_script(monkeypatch, setting):
    """The real room, offline: a pitch built from a Short sends the rule in every writer call and records the check; the same room without the Short
    sends nothing of it."""
    from whatifs import manage as MG, models as M_
    from whatifs.sampler import draw as DRAW
    sp = _short("SHJ41R"); seen = []
    monkeypatch.setattr(M_, "ASK_TAPS", list(M_.ASK_TAPS) + [lambda task, system, prompt: (seen.append((str(task), str(system), str(prompt))), system)[1]])
    orig = ROOM.scout_and_pick
    monkeypatch.setattr(ROOM, "scout_and_pick", lambda d, ctx, ep: dict(orig(d, ctx, ep), ladder=sp["ladder"]))
    MG.setup(); d = DRAW("EPJ41R", "collective"); ROOM.run_room(d, "EPJ41R")
    writer = [s for t, s, p in seen if t == "writer"]
    assert writer and all("ANSWER THE SHORT FIRST (fixed):" in s for s in writer)
    assert d["hook_answer"]["limit_s"] == 10.0 and d["hook_answer"]["rewrites"] <= 1, d["hook_answer"]
    assert sum(1 for t, s, p in seen if "THE SHORT'S ANSWER COMES TOO LATE" in p) == d["hook_answer"]["rewrites"]
    seen.clear(); monkeypatch.setattr(ROOM, "scout_and_pick", orig)
    d2 = DRAW("EPJ41S", "collective"); ROOM.run_room(d2, "EPJ41S")
    assert d2["hook_answer"] == {} and not any("ANSWER THE SHORT FIRST" in s or "THE SHORT'S ANSWER" in p for t, s, p in seen)

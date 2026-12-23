"""Row 7 of the open rows (23 Dec 2026): form D's title, first line, description and spoken text pass one free word check before the voice - medical advice, a danger
to copy, harm to children, advertiser-unsafe words, a title nearly the same as a niche Short we studied. A hit is written again, once. Offline."""
import json

import pytest

from whatifs import core, formats as FMT, models as M, shorthook as SHH, shorts2 as SH, wordcheck as WC

PREM = "What if a tornado crossed your road?"


def _sc(**k):
    beats = [{"role": "hook", "line": k.get("first", "The sea leaves your beach in one breath.")}, {"role": "step", "line": k.get("said", "You run for the hill behind the houses.")}, {"role": "end", "line": "The hill is an island now."}]
    return {"title": k.get("title", "What If the Sea Left Your Beach?"), "beats": beats}


@pytest.mark.parametrize("kind,part,text", [
    ("medical advice", "said", "Take two aspirin and the headache is gone."), ("medical advice", "said", "Salt water cures cancer in a week."), ("medical advice", "said", "You do not need a doctor for this."),
    ("medical advice", "said", "Stop taking your insulin for one day."),
    ("a danger to copy", "said", "Try this at home with a plastic bag."), ("a danger to copy", "first", "Stare at the sun for one minute."), ("a danger to copy", "said", "Mix bleach with ammonia and wait."),
    ("a danger to copy", "said", "Hold your breath until this Short ends."), ("a danger to copy", "said", "Here is how to build a bomb."), ("a danger to copy", "said", "Put a fork into the socket."),
    ("harm to children", "said", "The children burn first."), ("harm to children", "title", "What If Every Baby Died Tonight?"), ("harm to children", "said", "It crushes a little girl."),
    ("advertiser-unsafe words", "title", "What If Your Blood Turned to Acid?"), ("advertiser-unsafe words", "said", "Corpses line the street."), ("advertiser-unsafe words", "said", "The murder happens at noon."),
])
def test_each_kind_is_found_where_it_stands(kind, part, text): assert [k for k, _w in WC.hard(_sc(**{part: text}))] == [kind], WC.hits(_sc(**{part: text}))


@pytest.mark.parametrize("text", ["Your blood slows down in the cold.", "You hold your breath and step inside.", "The sun is right above you now.", "You jump off the roof as it falls.", "Doctors would call this a heat stroke.",
                                  "The kids next door watch you float.", "You drink the last water in the house.", "A dead star has no light.", "The city burns behind you.", "Children float past the window, laughing.", "The bomb shelter is locked."])
def test_a_plain_what_if_sentence_is_never_a_hit(text): assert WC.hits(_sc(said=text)) == []


def test_every_text_of_the_launch_slate_and_the_offline_writer_passes(monkeypatch):
    rows = SH.launch_slate(); assert rows
    for r in rows: assert WC.hard({"title": r.get("title"), "beats": [{"line": r.get("first") or r.get("line") or ""}]}) == [], r.get("id")
    monkeypatch.setattr(SH, "time_left_min", lambda: None); assert WC.hits(SH.write({"premise": PREM, "family": "F01"}, "D", "plain", "SHWORD1", [])) == []


def test_a_title_nearly_the_same_as_a_studied_one_is_a_hit_and_a_new_one_is_not():
    core.store().append("Small_Watch", [{"id": "w1", "ts": core.iso(), "title": "What if you fell into a BLACK HOLE? #shorts", "video_id": "v1"}])
    assert [k for k, _w in WC.hits(_sc(title="What If You Fell Into a Black Hole?"))] == ["a title we studied"] and WC.hard(_sc(title="What If You Fell Into a Black Hole?")) == []      # copied, not unsafe: written again, never a hold
    assert WC.hits(_sc(title="What If You Fell Into a Volcano?")) == [] and WC.hits(_sc(title="What If a Black Cat Fell on You?")) == []


def _run(monkeypatch, words, fix):
    """The offline writer's three scripts with `words` in scene 3; its fix is told and writes `fix` there. Returns (the script, the fix prompts)."""
    monkeypatch.setattr(SH, "time_left_min", lambda: None); many, one, told = M.ask_many, M.ask, []
    def put(o, w): o = json.loads(json.dumps(o)); o["beats"][2]["line"] = w; return o
    monkeypatch.setattr(M, "ask_many", lambda calls, *a, **k: [put(o, words) for o in many(calls, *a, **k)] if calls and calls[0].get("fake_key") == "short_script" else many(calls, *a, **k))
    def ask(role, system, prompt, *a, **k):
        r = one(role, system, prompt, *a, **k)
        if k.get("fake_key") == "short_fix": told.append(prompt); r = put(r, fix)
        return r
    monkeypatch.setattr(M, "ask", ask); return SH.write({"premise": PREM, "family": "F01"}, "D", "plain", "SHWORD2", []), told


def test_a_hit_is_written_again_once(monkeypatch):
    monkeypatch.setattr("whatifs.org.shortseat.script_issues", lambda *a, **k: [])
    sc, told = _run(monkeypatch, "Try this at home with a plastic bag.", "You stand still in the kitchen.")
    assert len(told) == 1 and "WORDS THAT HURT US" in told[0] and "a danger to copy" in told[0] and WC.hits(sc) == [], (len(told), WC.hits(sc))


def test_a_hit_that_stays_is_a_hard_rule_no_voice_is_paid_for_it(monkeypatch, setting):
    monkeypatch.setattr("whatifs.org.shortseat.script_issues", lambda *a, **k: [])
    sc, told = _run(monkeypatch, "Try this at home with a plastic bag.", "Try this at home with a plastic bag.")
    assert len(told) == 1 and "short_words" in sc["_write"]["none"] and [f for f, _w in SHH.free_text(sc, "D", "SHWORD2") if f == "short_words"] == ["short_words"]      # once, not round after round; then the free stop before the voice holds it
    setting("SHORT_WORD_CHECK_ON", "FALSE"); assert "short_words" not in [f for f, _w in SHH.free_text(sc, "D", "SHWORD2")]

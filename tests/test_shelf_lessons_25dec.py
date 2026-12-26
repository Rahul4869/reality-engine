"""What two strangers found in the first stories the pipeline wrote alone (25 Dec 2026) and its own judge had let through: a man without a voice who speaks, an ask on the stroke of midnight, a name nobody knows, a
narrator who keeps accounts, a wish or a danger that comes too late, a story that gets smaller. The ask is counted by code; the others are asked of the judge. Its answers here are written by hand: that a reader FINDS these faults is no matter of this file."""
import copy
import pytest
from whatifs import models as M, storycold as COLD, storyshort as ST
from whatifs.storyshort import first_list as shipped      # as it ships (tests/conftest.py)
from tests.test_story_write import raw

def tale(): return ST.read(raw())

LINE = {"say": "New rule: you subscribe. Sorry.", "tone": "wicked"}

def judged(monkeypatch, **said): monkeypatch.setattr(M, "ask", lambda *a, **k: dict(said)); return dict(ST.judge(tale(), "SHT")[0])

def shaped(shots, silence, answered):
    """A story with so many pictures a beat, its held breath at (beat, shot), its question answered in beat `answered`."""
    st = copy.deepcopy(tale()); b = st["beats"][0]; one = b["shots"][0]; st["beats"] = []
    for k, n in enumerate(shots, 1): q = copy.deepcopy(b); q["shots"] = [dict(copy.deepcopy(one), seconds=2.0) for _ in range(n)]; q["sound"]["silence"] = silence[1] if k == silence[0] else 0; q["lines"] = [{"who": ST.NARRATOR, "tone": ST.TONES[0], "say": f"Line {k}."}]; st["beats"].append(q)
    st["one_question"] = dict(st["one_question"], answered=answered); return st

@pytest.mark.parametrize("beat, fits", [(1, False), (2, False), (3, True), (4, False), (5, False), (6, False), (7, False), (8, False), (0, False)])
def test_the_ask_stands_where_all_is_well_and_never_near_the_turn(beat, fits):
    st = shaped((1, 2, 2, 2, 2, 3, 3), (5, 2), 6)      # RULES: midnight strikes in picture 9, all of it falls from picture 10 on; the old line stood at the end of beat 5
    assert COLD.ask_fits(st, beat) is fits

def test_an_ask_that_does_not_fit_is_not_said_and_the_writer_hears_of_it(monkeypatch):
    monkeypatch.setattr(COLD, "ask", lambda slate="": "TRUE"); st = shaped((1, 2, 2, 2, 2, 3, 3), (5, 2), 6)
    bad, good = dict(st, ask_line=dict(LINE, beat=5)), dict(st, ask_line=dict(LINE, beat=3)); assert COLD.asked(bad, "x") == ("", bad); a, said = COLD.asked(good, "x"); assert a == "TRUE" and said["beats"][2]["lines"][-1]["say"] == LINE["say"]
    note = lambda s: [say for c, say in ST.faults(s) if c == "ask"]; assert len(note(bad)) == 1 and "turn" in note(bad)[0] and note(good) == [] and note(st) == [] and "ask" not in ST.BROKEN and "turning point" in COLD.ASK_SAY

def test_every_ask_on_the_shelf_fits():
    has = {st["id"]: COLD.ask_fits(st, st["ask_line"]["beat"]) for st in shipped() if st.get("ask_line")}; assert has and all(has.values()), has

def test_a_rule_that_does_not_hold_is_heavy(monkeypatch):
    got = judged(monkeypatch, rule_broken=[{"beat": 2, "what": "he has no voice till midnight and speaks"}]); assert "he has no voice till midnight and speaks" in got["rule_broken"] and "rule_broken" in ST.HEAVY and "rule_broken" not in judged(monkeypatch, rule_broken=[])

@pytest.mark.parametrize("wish, danger, words", [(2, 5, ()), (2, 0, ("go wrong",)), (0, 3, ("wants",)), (2, 90, ("go wrong",)), (90, 90, ("wants", "go wrong"))])
def test_the_wish_and_the_danger_are_clear_in_the_first_third(monkeypatch, wish, danger, words):
    said = judged(monkeypatch, clear_by={"wish": wish, "danger": danger}).get("clear_by", ""); assert bool(said) is bool(words) and all(w in said for w in words)

@pytest.mark.parametrize("said", [None, {}, "early", {"wish": "soon", "danger": 3}, {"wish": 2}])
def test_an_answer_that_is_no_answer_is_no_note(monkeypatch, said): assert "clear_by" not in judged(monkeypatch, clear_by=said)

def test_a_story_that_shrinks_is_told_so(monkeypatch): assert "a street lamp" in judged(monkeypatch, smaller=[{"beat": 2, "what": "the sun has become a street lamp"}])["smaller"]

def test_the_judge_is_asked_for_each_of_them():
    q = {k: ST.JUDGE[ST.JUDGE.index(f'"{k}": '):][:620] for k in ("nowhere", "stiff", "rule_broken", "clear_by", "smaller")}
    for k, words in {"nowhere": ("a name",), "stiff": ("keeps accounts",), "rule_broken": ("without a voice", "undone"), "clear_by": ("wish", "danger", "0 for never"), "smaller": ("smaller", "quiet last")}.items(): assert all(w in q[k] for w in words), (k, q[k])
    asked = [k for _w, ks in ST.SIDES.values() for k in ks]; assert {"rule_broken", "clear_by", "smaller"} <= set(asked) and all(f'"{k}": ' in ST.side(n) for n, (_w, ks) in ST.SIDES.items() for k in ks)


# ------------------------------------------------------------------ Job 76: the six faults, each planted in ONE story and absent from ONE other, both ways of the judge
# The reader below is FAKED: it answers a fault only when the prompt it was sent asks that question in the branch's words AND the story it was sent holds the planted line.
# It proves that the question is asked, in the one call and in its own side of the five, and that its answer comes back as a note; never that a live judge SEES the fault (that proof is the desk's).
MARTA = "Marta knows already."
PLANTS = {      # fault: (words its question carries, the beat and the planted line, the reader's answer to the story that holds it, the note's code, what the note says)
    "rule_broken": ("set and not undone", (3, "A lie to his boss turns the boss's coffee green."), [{"beat": 3, "what": "a lie to his boss changes a coffee, and only a lie to her changes her tea"}], "rule_broken", "against a rule"),
    "nowhere": ("before one has seen or been told whose it is", (1, MARTA), [{"beat": 1, "what": "the name Marta, heard before one knows whose it is"}], "nowhere", "Marta"),
    "stiff": ("keeps accounts", (5, "Two lies left of ten. Eight used up."), [{"beat": 5, "line": "Two lies left of ten. Eight used up.", "say": "Oh no. Only two left."}], "stiff", "Only two left"),
    "clear_by": ("0 for never", (6, "Only now we learn: he must never let her know he was fired."), {"wish": 31, "danger": 0}, "clear_by", "what can go wrong never"),
    "smaller": ("so that the story shrinks", (7, "And the golden kitchen shrinks to one warm spoon."), [{"beat": 7, "what": "the golden kitchen becomes one warm spoon"}], "smaller", "gets smaller")}
EARLY = {"clear_by": {"wish": 3, "danger": 5}}      # what the reader says of the story without the plant: an answer, and no fault in it

def planted(fault):
    beat, line = PLANTS[fault][1]; st = tale(); b = st["beats"][beat - 1]; b["lines"] = [*b["lines"], {"who": ST.NARRATOR, "tone": "calm", "say": line, **({"shot": 1} if len(b["shots"]) > 1 else {})}]; return st

def reader(monkeypatch):
    """The faked judge: [the system prompt of each call]; it answers each fault whose question that prompt asks, from the story the call was sent."""
    sent = []
    def ask(role, system, user, **k):
        sent.append(system); out = {}
        for fault, (words, (_beat, line), said, _code, _say) in PLANTS.items():
            q = system[system.index(f'"{fault}": '):][:700] if f'"{fault}": ' in system else ""
            if words in q: out[fault] = said if line in user else EARLY.get(fault, [])
        return out
    monkeypatch.setattr(M, "ask", ask); return sent

@pytest.mark.parametrize("split", ["FALSE", "TRUE"])
@pytest.mark.parametrize("fault", list(PLANTS))
def test_the_judge_names_each_planted_fault_and_none_in_the_story_without_it(monkeypatch, setting, fault, split):
    setting("STORY_JUDGE_SPLIT_ON", split); sent = reader(monkeypatch); words, _l, _said, code, say = PLANTS[fault]
    bad = [n for c, n in ST.judge(planted(fault), "SHT")[0] if c == code]; good = [n for c, n in ST.judge(tale(), "SHT")[0] if c == code]
    assert len(bad) == 1 and say in bad[0] and good == [], (fault, bad, good)
    assert len(sent) == (10 if split == "TRUE" else 2) and sum(words in s for s in sent) == 2      # the one call, or the one side of five that asks it, for each of the two stories

def test_a_planted_fault_of_the_judge_pays_its_mend_as_its_kind_says():
    assert {"rule_broken", "nowhere"} <= set(ST.HEAVY) and not {"stiff", "clear_by", "smaller"} & set(ST.HEAVY)      # what a viewer would not follow is mended a second time; the rest once

ASK_AT = {"bad": 5, "good": 2}      # beat 5 holds the story's breath (its silence): the peak; beat 2 is calm, after second 8, and words follow it
def test_an_ask_at_the_peak_is_named_by_code_and_one_where_all_is_well_is_not():
    st = tale(); assert st["beats"][4]["sound"]["silence"] and sum(ST.beat_s(b) for b in st["beats"][:2]) >= COLD.ASK_FROM_S
    bad, good = (dict(st, ask_line=dict(LINE, beat=ASK_AT[k])) for k in ("bad", "good"))
    note = lambda s: [n for c, n in ST.faults(s) if c == "ask"]; assert len(note(bad)) == 1 and note(good) == []
    for k, fits in ((1, False), (len(st["beats"]), False)): assert COLD.ask_fits(st, k) is fits      # never in the first eight seconds, never last

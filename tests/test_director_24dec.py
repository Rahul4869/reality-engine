"""24 Dec 2026, row L1: a written story goes once to the writer's own model as a director, before a picture is paid; code decides whether its version is filmed, and whatever goes wrong the story is filmed as it was written.
Stand-in answers only: no key, no network, no money."""
import copy, hashlib, json, os

import pytest

from whatifs import core, costguard as CG, models as M, storycover as COVER, storydirect as DIR, storyrun as RUN, storyshort as ST
from whatifs.storyshort import first_list as SHIPPED      # as they ship (tests/conftest.py)
from tests import two_films as TWO
from tests.test_story_write import asked, raw      # noqa: F401 - a fixture

def paper(n="stop-time"): return next(x for x in SHIPPED() if x["id"] == n)
def film(st=None):
    """A direction that may be taken: the same beats, one shot shorter, one line shorter, one clip less, its cover named anew."""
    b = copy.deepcopy((st or paper())["beats"]); b[1]["shots"][0]["seconds"] = 1.5; next(l for y in b for l in y["lines"] if l["say"] == "You breathe out. He has no idea.")["say"] = "He has no idea."; k = next((i, j) for i, y in enumerate(b) for j, x in enumerate(y["shots"]) if i > 1 and x["figures"] and not x.get("take") and not x.get("same") and not x["hero"])
    b[k[0]]["shots"][k[1]]["take"] = "picture"; return {"movement": "Each time he breathes out, the movement we stopped is finished.", "beats": b, "thumb": {"shot": 1}}
def other(change, st=None): x = film(st); change(x); return x

@pytest.fixture
def on(asked, setting):
    setting("STORY_DIRECT_ON", "TRUE"); asked.say["story_director"] = [film()]; return asked

def asks(on): return [x for x in on.log if x[0] == "story_director"]


# ------------------------------------------------------------------ taken
def test_a_directed_story_is_taken_and_only_its_movement_is_new(on):
    st = paper(); two, notes = DIR.directed(st, "SH1", ["writer: a note", *[f"{c}: {s}" for c, s in ST.faults(st)]]); assert len(asks(on)) == 1
    assert ST.seconds(two) < ST.seconds(st) and len(ST.filmed(two)) == len(ST.filmed(st)) - 1 and len(ST.pictures(two)) == len(ST.pictures(st)) and two["directed"].endswith("the movement we stopped is finished.") and two["direct"]["taken"]
    moved = {"beats", "places", "seeds", "one_question", "mood", "plant", "thumb", "direct", "directed"}; assert {k: v for k, v in two.items() if k not in moved} == {k: v for k, v in st.items() if k not in moved}
    assert two["one_question"] == st["one_question"] and two["mood"] == st["mood"] and two["plant"] == st["plant"] and two["seeds"] == st["seeds"]      # numbers he left out are found by what is seen there
    assert notes[0] == "writer: a note" and notes[-1].startswith("directed: ") and len([n for n in notes if n.split(":")[0] in {c for c, _s in ST.faults(st)}]) <= len(ST.faults(st))

def test_what_he_is_asked(on, monkeypatch):
    monkeypatch.setattr(ST, "came_back", lambda now=None: "- half of them left at second 9"); st = paper(); DIR.directed(st, "SH1"); _r, system, q = asks(on)[0]; s, p, c = DIR._size(st)
    assert ST._file(DIR.BOOK[0]).strip() in system and ST.form() in system and "@@" not in system and "half of them left at second 9" in q and f"IT HAS {s:g} seconds, {p} new pictures and {c} clips: never more of either" in q
    sent = json.loads(q.split("\n")[1]); assert sent["beats"] == st["beats"] and sent["title"] == st["title"] and not {"openings", "id", "directed", "direct"} & set(sent)

def test_numbers_he_left_out_follow_the_beats_when_one_is_cut(on):
    x = film(); at = sum(len(b["shots"]) for b in x["beats"][:3]); cut = x["beats"].pop(3); x["beats"][3]["because"] = cut["because"]; st = paper()
    for y in [y for b in x["beats"][3:] for y in b["shots"]]:      # a direction counts its own shots
        for c in ("same", "like"):
            if (y.get(c) or 0) > at: y[c] = y[c] - len(cut["shots"]) if y[c] > at + len(cut["shots"]) else y.pop(c) and None
        if not y.get("same"): y.pop("take", None)
    line = {"beat": 9, "say": "Quick, subscribe.", "tone": "amused"}; two = DIR._merged(dict(st, ask_line=line, from_comment={"said": "x", "by": "y"}), x); n = len(two["beats"])
    assert two["ask_line"] == dict(line, beat=8) and two["from_comment"] == {"said": "x", "by": "y"}      # what a story carries beside its film goes with it
    assert n == len(st["beats"]) - 1 and two["mood"]["turn_beat"] == st["mood"]["turn_beat"] - 1 and two["one_question"]["answered"] == n and two["plant"]["pays"] in (0, st["plant"]["pays"] - 1)


# ------------------------------------------------------------------ refused, each for its own reason
def _word(x): x["beats"][1]["lines"][0]["say"] = "And then you fly to the moon."
def _order(x): w = x["beats"][1]["lines"][0]; w["say"] = " ".join(reversed(w["say"].split()))
def _clip(x):
    for b in x["beats"]:
        for y in b["shots"]: y.update(hero=False, seconds=2.0) or [y.pop(c, None) for c in ("take", "same", "like", "reverse")]
def _end(x): x["beats"][-1] = dict(copy.deepcopy(x["beats"][0]), question="Which moment would you hold your breath for?", because="BECAUSE it is over now", lines=[])
def _notes(x):
    for b in x["beats"][:6]: b["question"] = ""; b["because"] = ""
def _gone(x):
    for b in x["beats"]:
        b["figures"] = [f for f in b["figures"] if f != "PAINTER"]
        for y in b["shots"]: y["figures"] = [f for f in y["figures"] if f != "PAINTER"]

BAD = {"the story's title was changed": lambda x: x.update(title="What If Everybody Forgot You?"), "the story's rule was changed": lambda x: x.update(rule="Whoever sings turns to stone until morning."), "the story's power was changed": lambda x: x.update(power="he can talk with fish"),
       "the story's question was changed": lambda x: x.update(one_question={"question": "Who stole the bakery's golden spoon?"}), "the story's people were changed": lambda x: x.update(figures=[{"id": "YOU"}, {"id": "A_DRAGON"}]), "PAINTER acted or spoke in the story and is gone": _gone,
       "NARRATOR says words that are not his": _word, "or in another order": _order, "new pictures and the story had": _clip, "clips and the story had": _clip, "the last beat is not the story's end": _end, "notes of the form's rules hold against it": _notes,
       "could not be read": lambda x: x.update(beats=[]), "the answer is no object": None}

@pytest.mark.parametrize("why", list(BAD))
def test_what_breaks_the_story_is_mended_once_and_then_not_filmed(on, why):
    bad = other(BAD[why]) if BAD[why] else ["a list"]; st = paper(); on.say["story_director"] = [bad]; same, notes = DIR.directed(st, "SH1", ["writer: a note"])
    assert {k: v for k, v in same.items() if k != "direct"} == st and same["direct"]["taken"] is False and notes[0] == "writer: a note" and notes[-1].startswith("director: not taken: ") and len(asks(on)) == 2
    if BAD[why]: assert why in asks(on)[1][2] and "IT IS NOT FILMED LIKE THAT" in asks(on)[1][2]
    on.log.clear(); on.say["story_director"] = [bad, film()]; two, notes = DIR.directed(st, "SH1"); assert two["direct"]["taken"] and len(asks(on)) == 2 and not any("not taken" in n for n in notes)      # his mend is taken

def _clips(st, n):
    """The story with n clips: its last ones are pictures the camera moves."""
    st = copy.deepcopy(st)
    while len(ST.filmed(st)) > n: x = ST.shots(st)[ST.filmed(st)[-1] - 1]; x.update(take="picture", hero=False)
    return st

@pytest.mark.parametrize("clips, calls", [(7, 0), (6, 1), (4, 2)])
def test_the_director_never_costs_the_film_itself(on, setting, monkeypatch, clips, calls):
    monkeypatch.setattr(RUN, "carried", lambda: 172.3); st = _clips(paper(), clips); assert (len(ST.pictures(st)), len(ST.filmed(st))) == (8, clips); on.say["story_director"] = [other(_word)]      # what is left under Rs 450 as it ships
    two, notes = DIR.directed(st, "SH1"); assert len(asks(on)) == calls and ST.filmed(two) == ST.filmed(st) and any("not asked" in n for n in notes) == (not calls)
    on.log.clear(); DIR.directed(st, "SH2", paper=st); DIR.directed(st, "SHA", ahead=True); assert len(asks(on)) == 4      # a story that lay ready paid for no writing; the credit pays for the shelf

def test_the_writer_is_not_told_one_number_and_stopped_at_another(monkeypatch):
    for left, p, n in ((None, 8, 7), (400, 8, 7), (193.2, 8, 7), (172.3, 8, 6), (60, 6, 1)): monkeypatch.setattr(RUN, "carried", lambda left=left: left); assert ST.planned() == (p, n) and f"{p} NEW PICTURES AND {n} CLIPS" in ST.form()

def test_a_turn_that_is_not_there_any_more_is_named(on):
    st = paper(); assert st["mood"]["second"] and st["mood"]["turn_beat"] > 4; x = other(lambda x: x.update(mood={"turn_beat": 1})); assert any("turn is not in the beat" in w for w in DIR.refused(st, DIR._merged(st, x), x))

@pytest.mark.parametrize("answer", [RuntimeError("all models failed"), None])
def test_no_answer_and_the_story_goes_on(on, answer):
    on.say["story_director"] = [answer]; st = paper(); same, notes = DIR.directed(st, "SH1"); assert same["beats"] == st["beats"] and len(asks(on)) == (1 if answer else 2) and "director: not taken" in notes[-1]
    waits, _n = DIR.directed(st, "SHA", ahead=True); assert "direct" not in waits      # only written for the shelf: when nobody answered, the day of its film asks once more

@pytest.mark.parametrize("st", [dict(paper(), directed="by hand, 24 Dec 2026"), dict(paper(), direct={"of": 1, "taken": False}), next(x for x in SHIPPED() if x["id"] == "shoes")], ids=["by hand", "asked before", "laid in layers"])
def test_a_film_that_is_directed_already_is_left_alone(on, st): assert DIR.directed(st, "SH1", ["x"]) == (st, ["x"]) and on.log == []

def test_switched_off_nothing_is_asked(on, setting): setting("STORY_DIRECT_ON", "FALSE"); st = paper(); assert DIR.directed(st, "SH1") == (st, []) and DIR.again(st) is st and on.log == []


# ------------------------------------------------------------------ on the road
@pytest.fixture
def ready(on, monkeypatch):
    """One story lies ready, a paper of the first list."""
    on.lies = [paper()]; monkeypatch.setattr(ST, "untold", lambda now=None: copy.deepcopy(on.lies[0])); monkeypatch.setattr(ST, "first_list", lambda: [copy.deepcopy(on.lies[0])]); return on

def test_a_ready_story_is_directed_and_its_next_try_uses_the_same_version(ready):
    got = ST.story("SH1"); one = got["story"]; assert one["directed"] and any(n.startswith("directed: ") for n in got["story_notes"]) and json.loads(ST.rows()[-1]["json"])["directed"]
    two = ST.story("SH2")["story"]; assert two["beats"] == one["beats"] and two["id"] == one["id"] and len(asks(ready)) == 1      # a film that was stopped: its paid pictures are this version's (storypics.paid)
    ready.lies[0]["beats"][0]["shots"][0]["start"] += " A red kite in the sky."; ST.story("SH3"); assert len(asks(ready)) == 2      # the desk changed the paper: directed anew

def test_a_ready_story_in_the_place_of_a_silent_writer_comes_back_the_same_too(ready, monkeypatch):
    one = ST.story("SH1")["story"]; ready.say["story_writer"] = [RuntimeError("all models failed")]; lies = [None, paper()]; monkeypatch.setattr(ST, "untold", lambda now=None: lies.pop(0))
    got = ST.story("SH2"); assert got["story"]["beats"] == one["beats"] and "writer: it did not answer; this story lay ready" in got["story_notes"] and len(asks(ready)) == 1

def test_a_direction_that_was_not_taken_is_not_paid_for_again(ready):
    ready.say["story_director"] = [other(_word)]; ST.story("SH1"); n = len(asks(ready)); st = ST.story("SH2")["story"]; assert n == 2 == len(asks(ready)) and st["beats"] == paper()["beats"]

def test_a_new_story_is_directed_too(on, setting):
    on.say["story_director"] = [{"movement": "One lie, one colour.", "beats": raw()["beats"]}]; got = ST.story("SH1", {"after": "none"}); assert "One lie, one colour." in got["story"]["directed"] and [x[0] for x in on.log][-1] == "story_director"

def test_written_ahead_it_is_directed_on_the_credit_alone(on, monkeypatch, setting):
    from whatifs.org import finance as FIN
    setting("STORY_ON", "TRUE"); ran = []; monkeypatch.setattr(ST, "write", lambda ep, *a, **k: (dict(paper(), id=""), [])); monkeypatch.setattr(ST, "_room", lambda now=None: 1 if not ST.rows("ahead") else 0); monkeypatch.setattr(ST, "TRIES", 1)
    monkeypatch.setattr(FIN, "wide_run", lambda lane, est, fn, now=None: ran.append((lane, est)) or ("ran", fn())); ST.write_ahead(); assert ran == [("story", core.S("STORY_AHEAD_EST_INR", float)), ("story", DIR.EST_INR)] and json.loads(ST.rows("ahead")[0]["json"])["directed"]

def test_no_room_on_the_credit_and_the_day_of_its_film_directs_it(on, monkeypatch, setting):
    from whatifs.org import finance as FIN
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(ST, "write", lambda ep, *a, **k: (dict(paper(), id=""), [])); monkeypatch.setattr(ST, "_room", lambda now=None: 1 if not ST.rows("ahead") else 0); monkeypatch.setattr(ST, "TRIES", 1)
    monkeypatch.setattr(FIN, "wide_run", lambda lane, est, fn, now=None: ("no room", "0") if est == DIR.EST_INR else ("ran", fn())); ST.write_ahead(); st = json.loads(ST.rows("ahead")[0]["json"]); assert "direct" not in st and "directed" not in st and on.log == []

def test_the_cover_of_the_paper_is_kept_when_the_shots_count_otherwise(on):
    st = paper("float"); before = COVER.wanted(st); two = dict(st, thumb=dict(st["thumb"], shot=4), directed="x"); assert COVER.wanted(two)["thing"] == before["thing"] and COVER.wanted(two)["own"]["start"] == before["own"]["start"]
    assert COVER.wanted(dict(st, thumb=dict(st["thumb"], shot=4)))["thing"] != before["thing"]      # nobody directed it: a paper that does not fit is not taken


# ------------------------------------------------------------------ what it stands on
def test_role_price_cell_and_book(setting):
    assert M.ROUTES["story_director"] == M.ROUTES["story_writer"] and "story_director" in M.OPUS_ALONE and "story_director" in CG.PRODUCTION and core.DEFAULTS["STORY_DIRECT_ON"][0] == "FALSE"
    assert hashlib.sha256(open(os.path.join(os.path.dirname(ST.__file__), "data", "story", DIR.BOOK[0]), "rb").read()).hexdigest() == DIR.BOOK[1] and DIR.BOOK[0] not in ST.BOOKS
    setting("STORY_FILM_MAX_INR", "450"); setting("STORY_DIRECT_ON", "FALSE"); had = RUN.carried(); setting("STORY_DIRECT_ON", "TRUE"); L = {x["key"]: x for x in RUN.lines([])}; assert 20 < L["story_director"]["inr"] <= DIR.EST_INR / 2 and RUN.carried() < had      # its price is in the film's plan, and the writer is told the smaller rest

OWN = {"stop-time": {"You carry Biscuit like a surfboard.": "You carry your dog like a surfboard.", "You want to keep this.": "Just to keep it."},
       "float": {"Only your own truth brings you down.": "Only the truth brings you down.", "Dad's never said he misses you.": "Your father has never said he misses you.", "I didn't give him any.": "", "Okay. He had mine.": "Sorry, buddy.", "I love it!": "I love soup."}}
@pytest.mark.parametrize("n, sec, clips, much", [("stop-time", 37.0, 2, 7), ("float", 36.0, 1, 6)])
def test_a_direction_as_bold_as_the_ones_made_by_hand_is_taken_when_it_keeps_the_words(on, n, sec, clips, much):
    """The door is wide enough: FLOAT and STOP TIME as directed by hand on 24 December, ten seconds shorter and with one or two clips in place of six or seven, their lines cut out of the story's own."""
    x = TWO.float_() if n == "float" else TWO.stop_time()
    for b in x["beats"]: b["lines"] = [l for l in (dict(l, say=OWN[n].get(l["say"], l["say"])) for l in b["lines"]) if l["say"]]
    st = paper(n); x = {k: x[k] for k in ("beats", "seeds", "one_question", "mood", "thumb")}; on.say["story_director"] = [x]; two, notes = DIR.directed(st, "SH1"); assert not any("not taken" in t for t in notes), notes
    assert abs(ST.seconds(two) - sec) < 0.6 and len(ST.filmed(two)) == clips and len(ST.filmed(st)) == much and ST.broken(ST.faults(two)) == [] and len(asks(on)) == 1

def test_the_directed_films_of_24_december_pass_the_same_door():
    """... and as they were written down that day new words are all that code would have refused in them."""
    for n, two in (("float", TWO.float_()), ("stop-time", TWO.stop_time())):
        st = paper(n); assert all("words that are not his" in w for w in DIR.refused(st, DIR._merged(st, two), two)), n

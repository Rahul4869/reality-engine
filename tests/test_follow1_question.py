"""THE FILM'S OWN QUESTION (FOLLOW1 row 1, 23 Dec 2026): the writer of a story hands in one line that stands under the film: the channel's first comment and the
last line of words of the Instagram and Facebook captions. No model call of its own. Fake mode, no keys."""
import copy, json, os
import pytest
from whatifs import core, ladder as LAD, release as REL, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
Q = "Which lie would your grandmother taste first?"
RULE = "If your grandmother could taste every lie, what would you do first?"

@pytest.fixture(autouse=True)
def stories_on(setting): setting("STORY_3D_ON", "TRUE")      # the invitation is said only while stories are made

def said(q): return ST.read(dict(copy.deepcopy(RAW), own_question=q))["own_question"]
def kept(q, sid="SH1"): ST.keep(ST.read(dict(copy.deepcopy(RAW), own_question=q)), sid)
ASK = "\n" + LAD.INVITE      # under every story, since the writer is asked to name the comment a story came from (row B20)
def row(**k): return dict({"id": "SH1", "hook": "story", "premise": "What if your grandmother could taste every lie?", "title": "x"}, **k)
def special(**k): return dict({"id": "SH1", "kind": "short", "slate": "story:tea", "title": RAW["title"], "script": "Your grandmother tastes your lies.\nYou lie to her."}, **k)


def test_the_writer_is_asked_for_it_and_the_road_keeps_it():
    assert '"own_question"' in ST.form() and said(Q) == Q and said("  Which lie would\n your grandmother taste first? ") == Q

@pytest.mark.parametrize("q", ["Would you open the window of her kitchen?", "Would you drink her tea all winter?", "Would you win her tea back with the truth?", "Would you follow her into the kitchen?", "Would she like the truth more than a lie?",
                               "Would you share it with your grandmother?"])
def test_a_clean_question_is_not_refused_for_a_word_that_only_looks_like_an_ask(q): assert said(q) == q

@pytest.mark.parametrize("q", ["", None, 7, ["Which lie?"], "Tell her the truth.", "A lie?", "Which lie would she taste? And which one would you?", "Which lie would she taste first? Comment below", "Comment below: which lie would she taste?",
                               "Like if you lied to your grandmother?", "Would you leave a like for grandmother?", "Which lie wins a prize from grandmother?", "Would you lie to win money from grandmother?", "Subscribe for the next lie?", "Follow us for grandmother's next lie?",
                               "Share this with your grandmother?", "Which lie would she taste, see www.tea.com?", "Which lie would she taste, @tea?", "Which lie would she taste #lies?", "What would you do?", "Which lie " + "would she taste " * 9 + "first?"])
def test_an_ask_a_link_a_general_or_a_long_line_is_not_taken(q): assert said(q) == ""

def test_a_missing_question_costs_no_second_call_and_is_no_fault():
    assert [c for c, _s in ST.faults(ST.read(copy.deepcopy(RAW)))] == [c for c, _s in ST.faults(ST.read(dict(copy.deepcopy(RAW), own_question="")))]

def test_the_rewrite_keeps_the_drafts_question_when_it_hands_in_none(monkeypatch):
    from whatifs import models as M
    out = [dict(copy.deepcopy(RAW), own_question=Q), dict(copy.deepcopy(RAW), own_question="")]; asked = []
    def ask(role, *a, **k): asked.append(role); return {"leave": [{"beat": 2, "why": "nothing happens"}]} if role == "jury" else out.pop(0)
    monkeypatch.setattr(M, "ask", ask); st, _notes = ST.write("SH1"); assert st["own_question"] == Q and asked == ["story_writer", "jury", "story_writer"]


# ---------------------------------------------------------------- where it stands
def test_the_first_comment_is_the_films_own_question_else_the_rule_of_before():
    assert LAD.own_text(row()) == RULE + ASK; kept(Q)
    assert LAD.own_text(row()) == Q + ASK and LAD.own_text(row(), "https://youtu.be/L") == Q + ASK + "\n\nFull story: https://youtu.be/L"
    assert LAD.own_text(row(id="SH2")) == RULE + ASK                                                     # another film's question is never taken
    core.store().update("Stories", "short_id", "SH1", {"json": json.dumps(dict(json.loads(core.store().rows("Stories")[0]["json"]), own_question="Subscribe, grandmother?"))}); assert LAD.own_text(row()) == RULE + ASK      # the tab was changed by hand

def test_no_other_short_reads_the_stories(monkeypatch):
    monkeypatch.setattr(ST, "rows", lambda *a: pytest.fail("a Short that is no story read the tab Stories")); assert LAD.own_text(row(hook="pov")) == RULE
    REL.texts({"id": "SH1", "kind": "short", "title": "The Day the Moon Left", "script": "The Moon just left."})

def test_the_captions_end_on_it_before_the_hashtags_and_youtubes_words_stay():
    kept(""); was = REL.texts(special()); kept(Q); now = REL.texts(special())
    assert now["youtube"] == was["youtube"] and now != was
    for p, k in (("instagram", "caption"), ("facebook", "description")):
        a, b = was[p][k].split("\n"), now[p][k].split("\n"); assert b == a[:-1] + [Q, a[-1]] and a[-1].startswith("#") and REL.text_issues(p, now[p][k]) == [], p

def test_it_stands_there_once_and_an_unread_tab_never_stops_a_film(monkeypatch):
    kept(Q); tx = REL.texts(special(script=Q + "\nYou lie to her.")); assert tx["instagram"]["caption"].count(Q) == 1 and tx["facebook"]["description"].count(Q) == 1
    def down(*a): raise RuntimeError("the Sheet is away")
    monkeypatch.setattr(ST, "rows", down); assert Q not in REL.texts(special())["instagram"]["caption"]

def test_the_first_five_have_theirs():
    qs = [st["own_question"] for st in ST.first_list()]; assert all(qs) and len(set(qs)) == 5

@pytest.mark.parametrize("cell", ['{"title": "cut off he', "[1, 2]", '"a word"', "7", json.dumps({"own_question": Q}), json.dumps({"own_question": Q, "title": None, "plant": "x", "beats": 3})])
def test_one_broken_cell_ends_nothing_the_rule_stands_and_the_next_short_has_its_own(cell):
    kept(Q); core.store().update("Stories", "short_id", "SH1", {"json": cell}); ST.keep(dict(ST.read(copy.deepcopy(RAW)), own_question=Q), "SH2")
    assert LAD.own_text(row()) == RULE + ASK and LAD.own_text(row(id="SH2")) == Q + ASK and Q not in REL.texts(special())["instagram"]["caption"]

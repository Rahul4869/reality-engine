"""Row B20 (24 Dec 2026): a story that came from a viewer's comment keeps the words and the name they stood under; our own comment is no viewer's. No key, no network, no money."""
import copy
import pytest
from whatifs import community as COM, core, ladder as LAD, storyshort as ST
from tests.test_follow1_cold import film
from tests.test_follow1_question import Q, RAW

SAID = "what if my shadow walked away one day"

@pytest.fixture
def wrote(monkeypatch):
    """One film of ours is public; under it stand our own comment and a viewer's."""
    ST._WROTE.clear(); film("SH0", 1600); core.store().update("Specials", "id", "SH0", {"yt_id": core.store().rows("Lifetime")[0]["yt_id"]})
    monkeypatch.setattr(COM, "fetch_comments", lambda v, n=100: [{"id": "a", "author": "@ours", "text": "Or tell me your own what-if", "likes": 9, "mine": True}, {"id": "b", "author": "@mia.draws", "text": SAID, "likes": 3}]); return ST.ask_words()

def _read(v): return ST.read(dict(copy.deepcopy(RAW), own_question=Q, from_comment=v)).get("from_comment")

def test_the_writer_reads_the_viewers_words_never_ours_and_is_asked_which_one_it_took(wrote): assert SAID in wrote and "tell me your own" not in wrote and "@mia" not in wrote and '"from_comment"' in ST.form()

@pytest.mark.parametrize("v, got", [(SAID, True), (f'"{SAID}"', True), ("what if nobody wrote this", False), ("", False), (None, False), (7, False), ([SAID], False)])
def test_code_puts_the_name_to_the_words_and_words_nobody_wrote_are_nothing(wrote, v, got): assert _read(v) == ({"said": SAID, "by": "@mia.draws"} if got else None)

def test_no_story_is_promised_while_none_is_made(setting):
    setting("STORY_3D_ON", "FALSE")
    text = LAD.own_text({"id": "SC1", "hook": "story", "title": "x", "premise": "What if the sea forgot its tide?"})
    assert LAD.INVITE not in text and text.rstrip().endswith("?")


def test_the_name_stays_with_the_story_and_stands_under_its_film(wrote, setting):
    setting("STORY_3D_ON", "TRUE")
    st = ST.read(dict(copy.deepcopy(RAW), own_question=Q, from_comment=SAID)); ST._WROTE.clear(); st = ST.read(copy.deepcopy(st)); ST.keep(st, "SH1")
    assert LAD.own_text({"id": "SH1", "hook": "story", "title": "x"}) == f"{Q}\n{LAD.INVITE}\n\nThis one came from a comment by @mia.draws. Thank you!"

def test_the_rewrite_keeps_it(wrote, monkeypatch):
    from whatifs import models as M
    out = [dict(copy.deepcopy(RAW), from_comment=SAID), copy.deepcopy(RAW)]; monkeypatch.setattr(ST, "again", lambda st, past: "")
    monkeypatch.setattr(M, "ask", lambda role, *a, **k: {"leave": [{"beat": 2, "why": "x"}]} if role == "jury" else out.pop(0)); st, _n = ST.write("SH9"); assert not out and st["from_comment"]["by"] == "@mia.draws"

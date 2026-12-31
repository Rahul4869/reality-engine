"""K37 (3): the promise step, which sees only title and wish, is not asked where a pitch or a told story stands; a kept promise of another story's people and deeds is not used. See docs/CURRENT/SYSTEM.md."""
import pytest

from whatifs import comicwrite as CW

PITCH = "A night baker can stop the clocks. Each stop costs him one year. His daughter Lena stops remembering him when he lifts the roof off the burning mill."
TITLE, WISH = "What If You Could Stop Time", "stop time"


def _idea(**more): return dict({"title": TITLE, "wish": WISH}, **more)


def _moment(foe, act, seen_by): return {"foe": foe, "act": act, "breaks": "the night", "seen_by": seen_by, "kind": "awe", "size": "town"}


FOREIGN = {"promise": "stop time and feel it", "too_small": [], "nonsense": [], "moments": [_moment("a bank robber", "freezes the bullet", "a teller named Rosa"), _moment("a tsunami", "walks into the wave", "a surfer")]}
MIXED = dict(FOREIGN, moments=FOREIGN["moments"] + [_moment("the fire in the mill", "lifts the roof", "Lena")])


class Purse:
    ep = "EPK37"


@pytest.fixture
def asked(monkeypatch, setting):
    setting("PROMISE_ON", "TRUE"); calls = []
    monkeypatch.setattr(CW, "_promise_make", lambda *a, **k: calls.append(a) or dict(FOREIGN))
    monkeypatch.setattr(CW, "_keep_promise_row", lambda *a: None)
    return calls


class Book:
    def get(self, key, purse, make): return make()


@pytest.mark.parametrize("story", [{"pitch": PITCH}, {"told": "I am a night baker and my daughter is Lena."}, {"told_now": "I stopped the clocks."}])
def test_with_a_pitch_or_a_told_story_the_step_is_not_asked(asked, story):
    idea = _idea(**story)
    assert CW.promise_step(idea, Purse(), None, Book()) is None and asked == [] and "promise" not in idea


def test_without_them_it_is_asked_as_before(asked):
    assert CW.promise_step(_idea(), Purse(), None, Book())["promise"] == FOREIGN["promise"] and len(asked) == 1


def test_a_kept_promise_of_another_story_is_not_used(asked):
    assert CW.promise_step(_idea(pitch=PITCH, promise=dict(FOREIGN)), Purse(), None, Book()) is None and asked == []


def test_of_a_kept_promise_only_what_shares_a_person_or_a_deed_is_used(asked):
    got = CW.promise_step(_idea(pitch=PITCH, promise=MIXED), Purse(), None, Book())
    assert [m["seen_by"] for m in got["moments"]] == ["Lena"] and asked == []
    text = CW.promise_text(got); assert "Lena" in text and "Rosa" not in text and "tsunami" not in text


def test_the_title_and_the_wish_alone_make_no_shared_person_or_deed(asked):
    p = dict(FOREIGN, moments=[_moment("a man", "stops time", "everybody")])
    assert CW.promise_step(_idea(pitch=PITCH, promise=p), Purse(), None, Book()) is None


def test_a_kept_promise_stands_where_no_pitch_and_no_story_stands(asked):
    assert len(CW.promise_step(_idea(promise=dict(FOREIGN)), Purse(), None, Book())["moments"]) == 2


def test_a_short_with_a_pitch_is_not_asked_and_reads_no_foreign_promise(asked, monkeypatch):
    calls = []; monkeypatch.setattr(CW, "promise_for", lambda *a, **k: calls.append(a) or dict(FOREIGN))
    assert CW.promise_short(_idea(pitch=PITCH), "EPK37S") == "" and calls == []
    assert CW.promise_short(_idea(pitch=PITCH, promise=dict(FOREIGN)), "EPK37S") == ""
    order = _idea(); assert "tsunami" in CW.promise_short(order, "EPK37S") and len(calls) == 1 and order["promise"]["promise"] == FOREIGN["promise"]

"""A story that is written already is not charged for its writing a second time (25 Dec 2026). In a practice life of 70 days nearly every film was planned with 6 new pictures and 6 or 7 clips in place of 8 and 7: the ceiling of one film was read as if each story were still to be written,
those of the shelf too, whose writing another day's money (or the free credit) had paid."""
import pytest
from whatifs import core, storyrun as RUN, storyshort as ST, storytake as TK
from whatifs.storyshort import first_list as shipped      # the conftest swaps it for the older ones

@pytest.fixture(autouse=True)
def money(setting): setting("STORY_FILM_MAX_INR", core.DEFAULTS["STORY_FILM_MAX_INR"][0])

def write_inr(): return sum(x["inr"] for x in RUN.lines([]) if x["key"] in RUN.WRITTEN)

def test_the_ceiling_leaves_a_written_story_what_its_writing_would_have_cost(setting):
    assert write_inr() > 60 and RUN.carried(True) == pytest.approx(RUN.carried() + write_inr() / (1 + RUN.AGAIN), abs=0.02)
    assert set(RUN.WRITTEN) < set(RUN.BEFORE) and not {"voice", "story_looks", "first_same", "ugly_film"} & set(RUN.WRITTEN), "what is paid on the day of the film stays counted"
    setting("STORY_FILM_MAX_INR", "0"); assert RUN.carried(True) is None and RUN.dear(40, 40, True) == 0

def test_a_dearer_dollar_takes_no_picture_from_a_story_written_ahead(setting, monkeypatch):
    monkeypatch.setattr(ST, "on", lambda: True); setting("USD_INR", "108");      # 126 until 1 Jan 2027: the looks are counted at their measured price since (storyrun.LOOK_TOK, 92be4deb), so a smaller step of the dollar bites
    less = ST.planned(); assert less != (ST.PICTURES, ST.most_clips()), "a story written and filmed on one day pays both"
    seen = []; monkeypatch.setattr(ST, "write", lambda *a, **k: seen.append(ST.planned()) or (_ for _ in ()).throw(ST.Held("enough"))); from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_run", lambda what, est, job, now=None: ("ran", job())); monkeypatch.setattr(ST, "_room", lambda: 1); monkeypatch.setattr(ST, "open_idea", lambda: None)
    ST.write_ahead(); assert seen == [(ST.PICTURES, ST.most_clips())] * 2 and ST.planned() == less, "and the rule of the day stands again after the round"

def test_a_story_of_the_list_keeps_the_clip_that_only_its_writing_would_have_taken(setting):
    n = 0; setting("STORY_FILM_MAX_INR", "430")
    for st in shipped():
        p, c = len(ST.pictures(st)), len(ST.filmed(st))
        if RUN.dear(p, c) and not RUN.dear(p, c, True): n += 1; assert TK.thinned(st, words=False) == (st, []) and "price" not in [x for x, _s in ST.faults(st)], st["id"]; new = {k: v for k, v in st.items() if k != "id"}; assert "price" in [x for x, _s in ST.faults(new)], st["id"]
    assert n, "no story of the list shows it"

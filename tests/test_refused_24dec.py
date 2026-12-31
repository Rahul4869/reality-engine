"""A story that was refused is remembered (24 Dec 2026): the next draft is told not to bring it again, and the month's own story ahead is paid once a day, kept or not. Offline."""
import copy, datetime as dt
import pytest
from whatifs import core, storyshort as ST, storyrun as STR, manage as MG
from whatifs.org import finance as FIN

NOW = dt.datetime(2027, 1, 12, 9, tzinfo=dt.timezone.utc)

@pytest.fixture
def road(setting, monkeypatch):
    for k in ("STORY_ON",): setting(k, "TRUE")
    for k in ("STORY_SECOND_WORDS_ON", "STORY_DRAW_ON", "STORY_RETELL_ON", "STORY_SECOND_READER_ON"): setting(k, "FALSE")
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(ST, "ready_n", lambda *a: 0); monkeypatch.setattr(ST, "open_idea", lambda: None)
    monkeypatch.setattr(STR, "_pays", lambda *a, **k: (True, "")); monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("closed", "no credit lane"))

def _bad():
    st = copy.deepcopy(ST.first_list()[1]); st.pop("id", None); st["title"] = "What If Your Boss Could See Next Week?"; st["beats"][0]["shots"][0]["start"] += " holding a bloody knife"; return st

def test_a_refused_story_stands_in_the_next_order_with_its_reason(road, monkeypatch):
    monkeypatch.setattr(ST, "past", lambda *a, **k: []); monkeypatch.setattr(ST, "_draft", lambda p, ep: (_bad(), [])); monkeypatch.setattr(ST, "judge", lambda *a, **k: ([], 0, ""))
    assert "REFUSED LATELY" not in ST.ask_words(now=NOW)
    with pytest.raises(ST.Held): ST.write("SH1", now=NOW)
    say = ST.ask_words(now=NOW); assert "REFUSED LATELY" in say and "What If Your Boss Could See Next Week?" in say.split("REFUSED LATELY")[1] and "bloody" in say.split("REFUSED LATELY")[1]

def test_a_refusal_that_cannot_be_noted_is_still_a_refusal(road, monkeypatch):
    monkeypatch.setattr(ST, "past", lambda *a, **k: []); monkeypatch.setattr(ST, "_draft", lambda p, ep: (_bad(), [])); monkeypatch.setattr(ST, "judge", lambda *a, **k: ([], 0, ""))
    real = core.store().append
    def no(tab, rows): 
        if rows and rows[0].get("kind") == "refused": raise RuntimeError("Sheets 503")
        return real(tab, rows)
    monkeypatch.setattr(core.store(), "append", no)
    with pytest.raises(ST.Held) as e: ST.write("SH1", now=NOW)
    assert "bloody" in str(e.value)

@pytest.mark.parametrize("end", [ST.Held("no"), ST.Unjudged("the judge is silent")])
def test_the_months_own_story_is_paid_once_a_day_whatever_becomes_of_it(road, monkeypatch, end):
    paid = []
    def write(ep, *a, **k): paid.append(ep); raise end
    monkeypatch.setattr(ST, "write", write); assert ST._stock_due(NOW)
    for h in range(6): ST.write_ahead(NOW + dt.timedelta(hours=h))
    assert len(paid) == 1 and not ST._stock_due(NOW + dt.timedelta(hours=6)) and ST._stock_due(NOW + dt.timedelta(days=1))

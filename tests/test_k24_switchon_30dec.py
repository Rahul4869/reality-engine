"""JOB K24 (30 Dec 2026): on the switch-on day nothing tells, studies or checks as if the older roads still made the films. All offline, WI_FAKE=1."""
import datetime as dt, json

import pytest

from whatifs import core, craft as CR, decided as D, governor as G, insights as INS, playbook as PB

UTC = dt.timezone.utc
MON1, MON2 = dt.datetime(2027, 1, 4, 9, tzinfo=UTC), dt.datetime(2027, 1, 11, 9, tzinfo=UTC)
LEFT_OUT = ("BESIDE_HIT_ON", "NO_DEAD_SECOND_ON", "YARDSTICK_ON", "PROMISE_ON", "ACT_LAYER_ON", "INSIDE_ON", "COVER_PAINTED_ON")


def film(fid, rec):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(MON1), "status": "POSTED", "sec": 540}])
    core.store().append("Stories", [{"ts": core.iso(MON1), "kind": "comicrec", "id": fid, "json": json.dumps(rec)}])


def never(*a, **k): raise AssertionError("asked, and it may cost money")


@pytest.fixture
def today(setting):
    for k, v in (("PAINTED_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("REPEAT_JUDGES_ON", "FALSE"), ("STORY_ON", "TRUE"), ("COMIC_ON", "TRUE")): setting(k, v)
    for k in LEFT_OUT: setting(k, "TRUE")
    return setting


def test_a_law_the_painted_road_leaves_out_is_no_fault(today, monkeypatch, tmp_path):
    film("SC0", {"drawer": "painted"}); film("SC1", {"drawer": "painted"})
    ans = D.answers(MON1)
    assert {k: ans[k] for k in LEFT_OUT} == {k: D.NOT_THERE for k in LEFT_OUT}
    assert "FILM_ACT_EVERY_SHOT" not in ans
    crash = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(crash))
    D.weekly(MON1); D.weekly(MON2)
    text = crash.read_text() if crash.exists() else ""
    assert not [k for k in (*LEFT_OUT, "FILM_ACT_EVERY_SHOT") if f"- {k}:" in text], text
    assert "FILM_ACT_EVERY_SHOT" not in D.after_film("SC1", record={"drawer": "painted"}, now=MON1)


def test_the_same_laws_are_still_judged_where_the_code_runs_them(today):
    for k, v in (("PAINTED_ON", "FALSE"), ("TELLING_ON", "FALSE"), ("REPEAT_JUDGES_ON", "TRUE")): today(k, v)
    film("SC0", {}); film("SC1", {})
    ans = D.answers(MON1)
    assert {k: ans[k] for k in LEFT_OUT} == {k: D.IN_NAME_ONLY for k in LEFT_OUT}
    assert ans["FILM_ACT_EVERY_SHOT"] == D.NOT_THERE


def test_no_mail_proposes_a_clip_for_a_film_that_is_not_made(setting, monkeypatch):
    setting("KLING_4TH_PROPOSE_ON", "TRUE"); setting("KLING_CLIPS", "3")
    monkeypatch.setattr(G, "headroom", lambda: {"headroom_inr": 9999.0, "videos_left": 4})
    setting("STORY_ON", "FALSE"); assert G.kling4_proposal()
    setting("STORY_ON", "TRUE"); assert G.kling4_proposal() is None


def test_nothing_is_studied_for_the_older_writers_while_the_stories_run(setting, monkeypatch):
    from whatifs import research as RS
    for k in ("STORY_ON", "COMMENT_MINING_ON", "TECHNIQUE_RESEARCH_ON", "PLAYBOOK_ON"): setting(k, "TRUE")
    setting("CARDS_TO_WRITER_ON", "FALSE")      # pin moved BY DESIGN, 31 Dec (C1-4): with the cell on the cards are filed for the films' writer
    from whatifs import models as M
    monkeypatch.setattr(INS, "mine_candidates", never); monkeypatch.setattr(M, "ask", never); monkeypatch.setattr(PB, "rows", never)      # the free filing of other films' hits goes on (test_k24b)
    assert INS.mine_comments() == 0
    assert CR.research_techniques() == 0
    assert PB.research(ask_fn=never) == {"status": "off"}


def test_the_research_brief_of_the_older_writers_is_not_bought(setting, monkeypatch):
    from whatifs import demand as DMD, outlier_lab as OLB, research as RS
    from whatifs.org import rnd as RND
    setting("STORY_ON", "TRUE"); setting("RESEARCH_ON", "TRUE")
    bought = []
    monkeypatch.setattr(RS, "latest_rows", lambda *a: []); monkeypatch.setattr(RS, "run_research", lambda *a, **k: bought.append(1) or {}); monkeypatch.setattr(RS, "save_brief", lambda b: None)
    monkeypatch.setattr(OLB, "run", lambda: []); monkeypatch.setattr(DMD, "run", lambda: None); monkeypatch.setattr(RND, "refresh", lambda *a: {})
    monkeypatch.setattr(RND, "_defer_all", lambda *a: [])
    class Brief:
        def take(self): pass
    RND.daily(Brief())
    assert bought == []
    setting("STORY_ON", "FALSE"); RND.daily(Brief())
    assert bought == [1]


def test_the_departments_are_told_of_painted_films_once_they_are_painted(setting):
    setting("PAINTED_ON", "TRUE"); said = core.channel_is()
    assert "painted in flat 2D pictures" in said and "flat stage" not in said      # K32: its cleaned wording wins over K24's "painted, moving what-if stories"
    setting("PAINTED_ON", "FALSE"); assert "flat stage" in core.channel_is()


def test_the_two_guides_tell_of_todays_film_first():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in ("CONCEPT.md", "SYSTEM.md"):
        with open(os.path.join(root, "docs", "CURRENT", name), encoding="utf-8") as f: page = f.read()
        assert "painted, moving what-if" in page[:2500], name

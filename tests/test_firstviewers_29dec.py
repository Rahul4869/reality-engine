"""The first viewers of a young channel (29 Dec 2026): few or no views slow nothing and turn nothing, and a film that is shown is answered within a day with more of its kind. Offline."""
import datetime as dt, json

import pytest

from whatifs import breakout as BRK, comicfilm as CF, core, hdgate as HG, ladder as LAD, lifetime as LIFE, longcold as LC, longlearn as LL, manage as MG, notify as NT
from whatifs import publish as PUB, seo as SEO, setplan as SPL, shown as SHOWN, storycold as COLD, turns as TURN, worlds as W
from tests.test_longcold import NOW, cards, film, group

H, D = dt.timedelta(hours=1), dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def _shipped(setting, monkeypatch):
    for k in ("LOW_VIEWS_SLOW_ON",):
        setting(k, core.DEFAULTS.get(k, ("FALSE",))[0])
    for k, v in (("PAUSED", "FALSE"), ("STORY_ON", "TRUE"), ("LONG_COLD_ON", "TRUE"), ("CLICK_RULES_ON", "TRUE"), ("WORLDS_ON", "TRUE"), ("JUDGE_FROM", "2026-01-01T00:00:00Z")):
        setting(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)


def _rows(tab, **kw): return [r for r in core.store().rows(tab) if all(r.get(k) == v for k, v in kw.items())]


def _long(fid, at, title="What If You Waved At Every Bus", **kw):
    core.store().append("Specials", [dict({"ts": core.iso(at), "id": fid, "kind": "setfilm", "format": "comic", "title": title, "status": "POSTED", "yt_id": "yt_" + fid, "premise": "to be noticed", "sec": 600}, **kw)])


def _paper_of(fid, world, at):
    core.store().append("Stories", [{"ts": core.iso(at), "kind": "comicfilm", "id": fid, "short_id": "made: " + fid,
                                      "json": json.dumps({"id": fid, "plan": {"title": "T", "wish": "to be noticed", "engine": "practice", "world": world}})}])


def _idea(iid, title, world, at, **kw):
    SPL._row(CF.IDEA, iid, at, ts=core.iso(at), title=title, json=json.dumps(dict({"title": title, "wish": "to fly", "state": "waiting", "world": world}, **kw)))


# ------------------------------------------------------------------ 1. an idea is never lost
def test_the_idea_that_is_passed_over_for_its_world_still_waits(setting):
    a, b = W.names()[:2]
    _idea("CIdone", "What If One", a, NOW - 9 * D, state="taken")
    _idea("CIfirst", "What If Two", a, NOW - 5 * D); _idea("CIother", "What If Three", b, NOW - 4 * D)
    p = CF.begin(NOW)
    assert p["idea"] == "CIother"
    assert [r["id"] for r, _d in CF.ideas()] == ["CIfirst"], "the idea that was passed over is still waiting"


# ------------------------------------------------------------------ 2. life B: within a day, more of the same kind
def test_a_long_film_shown_to_5000_is_a_hit_the_first_day_and_its_sibling_is_next(monkeypatch):
    a, b = W.names()[:2]
    core.store().append("Monitor48", [{"yt_id": f"o{i}", "video_key": f"O{i}", "kind": "long", "published": core.iso(NOW - (9 + i) * D), "v24": 7, "v48": 12} for i in range(3)])
    _long("SF4", NOW - 25 * H); _paper_of("SF4", a, NOW - 3 * D)
    _idea("CIdone", "What If One", a, NOW - 9 * D, state="taken"); _idea("CIother", "What If Three", b, NOW - 4 * D)
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: 5000 if y == "yt_SF4" else 0 for y in ids})
    BRK.monitor(NOW)
    hit = [r for r in _rows("Stories", kind=CF.IDEA) if r["id"].startswith("CIH")]
    assert len(hit) == 1, "noticed 25 hours after it went public"
    assert json.loads(hit[0]["json"])["world"] == a
    assert CF.begin(NOW)["idea"] == hit[0]["id"], "the next film is its sibling"
    BRK.monitor(NOW + D); assert len([r for r in _rows("Stories", kind=CF.IDEA) if r["id"].startswith("CIH")]) == 1


def test_a_sibling_written_ahead_is_filmed_before_the_older_papers(monkeypatch):
    a, b = W.names()[:2]
    CF._keep({"id": "SCold", "idea": "CIx", "title": "What If Old", "step": "ready", "plan": {}}, NOW - 3 * D)
    _long("SF4", NOW - 2 * D); _paper_of("SF4", a, NOW - 3 * D)
    LL.hit("SF4", "yt_SF4", 5000, NOW)
    new = CF._paper(CF.ideas(), NOW, ahead=True); CF._keep(dict(new, step="ready"), NOW)
    assert new["plan"]["hit"] == "SF4" and CF._ready()[0]["id"] == new["id"]


# ------------------------------------------------------------------ 3. tiny numbers are no take-off
@pytest.mark.parametrize("before, now_", [((0, 0), 0), ((3, 3), 15)])
def test_a_film_nobody_saw_never_takes_off(before, now_):
    for i, v in enumerate((*before, now_)): film(i, NOW - (50 - 5 * i) * D, views7=v)
    st = LC.read(NOW)
    assert st["winners"] == [] and not [r for r in _rows("Stories", kind=CF.IDEA)] and not cards("breakout")


# ------------------------------------------------------------------ 4. few views never hold the posting up
def _unshown_short(i):
    sid = f"SH{i}"; at = NOW - (9 - i) * D
    core.store().append("Specials", [{"ts": core.iso(at), "id": sid, "kind": "short", "status": "POSTED", "yt_id": "yt" + sid, "title": sid, "slate": f"story:SF1.{i}"}])
    core.store().append(LIFE.TAB, [{"video_key": sid, "yt_id": "yt" + sid, "kind": "short", "published": core.iso(at), "covered": 3, "sources": json.dumps({"SHORTS": [[0, 4]]}), "marks": json.dumps({"2": [2.0, 4]}), "days": "[]"}])


def test_three_shorts_nobody_saw_rest_nothing():
    for i in range(3): _unshown_short(i)
    assert not COLD.rest(NOW) and not core.S("POSTING_RESTS_UNTIL") and not cards("posting_rest")


def test_a_rest_written_before_holds_nothing_back(setting):
    setting("POSTING_RESTS_UNTIL", core.iso(NOW + 2 * D))
    assert COLD.resting(NOW) is None


def test_ten_long_films_nobody_saw_rest_nothing_and_ask_to_spend_no_less():
    group(10, imp=30)
    LC.read(NOW)
    assert not core.S("POSTING_RESTS_UNTIL") and not cards("posting_rest") and not cards("half_year")


def test_the_first_shorts_do_not_wait_for_each_other():
    at = NOW - 5 * H
    core.store().append("Specials", [{"id": "SHA", "kind": "short", "ts": core.iso(at), "made": core.iso(at), "title": "A", "yt_id": "ytSHA", "status": "POSTED"}])
    core.store().append("Ladder", [{"id": "SHA", "topic": "SHA", "yt_id": "ytSHA", "posted": core.iso(at), "state": "POSTED"}])
    assert SHOWN.may_follow(NOW) == (True, "")


# ------------------------------------------------------------------ 5. few views turn nothing
def test_long_films_nobody_saw_turn_no_topic():
    for i in range(5):
        _long(f"SF{i}", NOW - (30 - i) * D)
        core.store().append(LIFE.TAB, [{"video_key": f"SF{i}", "yt_id": f"yt_SF{i}", "kind": "long", "published": core.iso(NOW - (30 - i) * D), "marks": json.dumps({"14": [14, 6]}), "days": "[]"}])
    assert TURN._kind(NOW) == "" and not TURN._said().get("long_line")


def test_long_films_nobody_saw_move_no_hour():
    group(8, imp=30)
    mets = LC.measured(NOW)
    said = []
    for k in range(2, len(mets) + 1):
        st, _events = LC._judge(mets[:k]); said.append(st["change"])
    assert "scene_short" in said and "other_hour" not in said


def test_views_of_a_few_people_teach_no_hour(setting):
    setting("PUBLISH_HOUR_ET", "10:00")
    rows = []
    for i in range(20):
        hour = 11 if i % 3 == 0 else 10
        at = dt.datetime(2026, 3, 7, hour, 0, tzinfo=MG.ET) + i * 7 * D
        at += dt.timedelta(minutes=MG._jitter(at.date()))
        rows.append({"yt_id": f"Y{i}", "video_key": f"V{i}", "kind": "long", "published": core.iso(at.astimezone(dt.timezone.utc)), "v24": "10" if hour == 10 else "15"})
    core.store().append("Monitor48", rows)
    assert MG._learn_hour(NOW) == 10 and not core.S("PUBLISH_HOUR_LEARNED")


# ------------------------------------------------------------------ 6. what stands beside each film
def test_a_public_long_film_stands_once_in_the_long_films_list(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); _long("SFA", NOW - D)
    listed = []
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"})
    monkeypatch.setattr(PUB, "yt_playlist", lambda v, name, about="": listed.append((v, name)) or True)
    HG.tick(NOW); HG.tick(NOW + H)
    assert listed == [("yt_SFA", SEO.LONG_LIST[0])]


def test_the_two_shorts_of_a_film_get_two_different_comments(setting, monkeypatch):
    setting("SHORT_OWN_COMMENT_ON", "TRUE")
    said = []
    monkeypatch.setattr(PUB, "yt_comment", lambda v, t: said.append(t) or f"c{len(said)}")
    for k, line in (("1", "Why is my dog reading the paper?"), ("2", '"Put the leash down," he says.')):
        core.store().append("Specials", [{"ts": core.iso(NOW - 2 * H), "id": "SH" + k, "kind": "short", "status": "POSTED", "yt_id": "ytSH" + k, "title": "T" + k, "slate": "story:SF1." + k, "turns": "story_scene_of=SF1;story_scene=" + k}])
        core.store().append("Ladder", [{"id": "SH" + k, "yt_id": "ytSH" + k, "posted": core.iso(NOW - 2 * H), "state": "POSTED", "hook": "story", "premise": "What If Your Dog Could Talk", "title": "T" + k, "hook_line": line}])
    assert LAD.own_comment(NOW) == 2
    assert said[0].split("\n")[0] != said[1].split("\n")[0]
    assert said[0].startswith('"Why is my dog reading the paper?" ') and said[1].startswith('"\'Put the leash down,\' he says." ')
    assert not any("Your Dog Could Talk" in t for t in said)


def test_a_scene_shorts_hashtags_name_the_films_thing_not_a_stray_word_of_its_title(setting):
    from whatifs import release as REL
    setting("SHORT_HASHTAGS", core.DEFAULTS["SHORT_HASHTAGS"][0])
    for title in ("Who Let The Dog Speak?", "The Dog Knows Your Secret"):
        got = REL.texts({"id": "SH1", "kind": "short", "title": title, "premise": "What If Your Dog Could Talk", "script": "Sit.", "slate": "story:SF1.1", "turns": "story_scene_of=SF1;story_scene=1"})["youtube"]
        marks = got["description"].split("\n")[-1].split()
        assert "#dog" in marks and not {"#let", "#knows", "#speak", "#secret"} & set(marks), marks


def test_the_two_shorts_of_a_film_stand_in_the_films_own_playlist():
    for title in ("She Heard Everything", "Do Not Think That"):
        row = {"id": "SH1", "title": title, "premise": "What If Your Girlfriend Could Read Minds", "slate": "story:SF1.1", "turns": "story_scene_of=SF1;story_scene=1"}
        assert SEO.playlist(row)[0] == "What if your girlfriend ..."

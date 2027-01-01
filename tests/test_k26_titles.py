"""K26 mends of the ideas, the thumbnail order, follow-up titles and Shorts. Offline, made-up stories only."""
import datetime as dt, json

import pytest

from whatifs import badrule as BR, clickrules as CK, comicidea as CI, core, longlearn as LL, loudcover as LC


@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON")]


# 1 -------------------------------------------------------------- another's film falls, whatever else happens
COPY = "no: a copy of a film that exists"


def _judge(*rows):
    ideas = [{"title": f"What If You {k}", "wish": "w"} for k in range(len(rows))]
    said = [{**{q: "yes" for q in CI._ASKED_NEW}, "n": n, "best": 5, **r} for n, r in enumerate(rows, 1)]
    return [i["title"][-1] for i in CI.judge(ideas, lambda *a, **k: json.dumps({"ideas": said}))]


def test_a_copy_does_not_go_as_the_best_of_a_refused_round(painted):
    assert _judge({"own": COPY}) == []
    assert _judge({"own": COPY, "best": 9}, {"own": "I want it", "wants": "no"}) == ["1"]
    assert _judge({"own": "no: it copies another film"}) == []


def test_a_copy_falls_also_while_friend_only_advises(painted):
    for _k in range(12): BR.judged("idea:friend", True, "x")
    assert BR.advice("idea:friend") and _judge({"own": COPY}, {"own": "I want it"}) == ["1"]


def test_the_count_of_answers_reads_them_as_the_judge_is_read(painted):
    _judge({"own": "I want it", "sense": "Yes, it does", "wants": "no: thin"})
    book = json.loads(core.S("BAD_RULE_BOOK"))["judges"]
    assert book["idea:sense"] == [[0, ""]] and book["idea:wants"] == [[1, "What If You 0"]]


# 2 -------------------------------------------------------------- every missing or invalid field is asked once
def _idea(**kw):
    return {"title": "What If You Could Never Lose Your Home", "wish": "to keep the house", "engine": "grows", "palette": "warm", "opening": "thing",
            "ending": "gift", "world": "school", "form": "survive", "force": "the bank", "price": "your sleep", "stakes": "your home", **kw}


def _mend(idea, given):
    asked, out = [], CI.screen([idea])[1]
    def ask(role, prompt, **k): asked.append(prompt); return json.dumps({"ideas": [dict(given, n=1)]})
    return CI.screen(CI.mended([idea], out, ask))[0], asked


@pytest.mark.parametrize("field,listed", [("wish", ""), ("engine", "visitor"), ("ending", "riddle"), ("form", "only_you"), ("world", "monster")])
def test_one_missing_field_of_any_sort_is_asked(painted, field, listed):
    idea = _idea(); good = idea.pop(field)
    stand, asked = _mend(idea, {field: good})
    if field in CI.CLOSED_BY_CODE and CI.allowed().get(field):      # K83 (f1abd8f): a closed word is put in by code from the words allowed, and nothing is asked
        assert asked == [] and len(stand) == 1 and stand[0][field] in CI.allowed()[field]; return
    assert len(asked) == 1 and field in asked[0] and listed in asked[0] and len(stand) == 1


def test_all_missing_and_invalid_fields_are_asked_in_the_one_call(painted):
    idea = _idea(engine="banana"); del idea["stakes"], idea["force"]
    stand, asked = _mend(idea, {"engine": "grows", "stakes": "your home", "force": "the bank"})
    assert len(asked) == 1 and all(x in asked[0] for x in ("stakes", "force")) and len(stand) == 1      # K83 (f1abd8f): the wrong engine is put right by code, from the words allowed, and is not asked
    assert "engine" not in asked[0] and stand[0]["engine"] in CI.allowed()["engine"]


def test_a_repaired_idea_is_compared_with_those_standing(painted):
    a, b = _idea(), _idea(title="What If You Woke Up Owning Your Whole Town"); del b["stakes"]      # the same wish as a
    def ask(role, prompt, step="", **k): return json.dumps({"ideas": [dict(a), dict(b)] if step == "ideas" else [{"n": 1, "stakes": "your town"}]})
    assert [i["title"] for i in CI.make(["to keep the house"], ask)[0]] == [a["title"]]


# 4 -------------------------------------------------------------- a mystery, a time travel and an uncanny film are no power film on the thumbnail
PICTURE = {"situation": "a moment", "hero": "calm, holding on", "others": "a crowd in awe", "place": "a harbour", "word": "", "from_line": 0}
OF_POWER = ("RIGHT, enormous", "something enormous", "how enormous", "the power DID", "THE POWER AND ITS PRICE", "the power of this film")


def _film(kind): return {"title": "Title One", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann", "looks": "a green coat"}]}}


def _asked(monkeypatch, kind):
    from whatifs import models as M
    asked = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []})
    LC.ideas({"id": "x"}, _film(kind)); return asked[0]


@pytest.mark.parametrize("kind", ["MYSTERY", "TIME", "UNCANNY"])
def test_a_quiet_kind_has_its_own_thumbnail_orders(painted, monkeypatch, kind):
    order, asked = LC.order(PICTURE, _film(kind)), _asked(monkeypatch, kind)
    for word in OF_POWER: assert word not in order + asked, word
    assert len({LC.order(PICTURE, _film(k)).split("THE SITUATION:")[1].split("PLACE:")[0] for k in ("MYSTERY", "TIME", "UNCANNY", "POWER")}) == 4


def test_a_love_film_hears_no_power_in_the_shared_part(painted, monkeypatch):
    asked = _asked(monkeypatch, "LOVE")
    assert not any(word in asked for word in ("the power DID", "THE POWER AND ITS PRICE", "the power of this film"))


@pytest.mark.parametrize("kind", ["", "POWER"])
def test_a_power_film_and_one_without_a_kind_keep_their_thumbnail_orders(painted, monkeypatch, kind):
    asked = _asked(monkeypatch, kind)
    assert "RIGHT, enormous" in LC.order(PICTURE, _film(kind))
    assert all(w in asked for w in ("what the power DID", "THE POWER AND ITS PRICE", "something enormous", "how enormous"))


# 5 -------------------------------------------------------------- follow-up titles keep the click's rules and never come twice
def _chain(first, n):
    titles = [first]
    for _k in range(n): titles.append(LL._next_title(titles[-1], titles))
    return titles


@pytest.mark.parametrize("first", ["What If You Could Stop Anyone", "What If You Woke Up Owning Every House In Your Whole Town"])
def test_follow_up_titles_keep_the_rules_and_never_come_twice(first):
    got = _chain(first, 9)
    assert len({t.lower() for t in got}) == 10 and [CK.title_faults(t) for t in got] == [[]] * 10, got
    assert all(sum(t.count(end.strip(", ")) for end in LL.AGAIN) <= 1 for t in got), got      # one ending, never two on one another
    assert all(t.startswith("What If You ") and not t.split(",")[0].endswith((" The", " In", " Your", " Again Again")) for t in got), got


def test_a_title_that_says_again_itself_is_left_whole():
    t = "What If You Could Live It All Again"
    one = LL._next_title(t, [t])
    two = LL._next_title(t, [t, one])      # the first film takes off a second time
    assert one.startswith(t) and two.startswith(t) and one != two and "Again Again" not in one + two, (one, two)
    assert LL._next_title(one, [t, one, two]).startswith(t)


def test_a_hit_takes_no_title_already_used(setting):
    from whatifs import storyshort as SS
    core.store().append("Specials", [{"ts": core.iso(core.now_utc()), "id": "SCK26F", "kind": "setfilm", "format": "comic", "title": "What If You Could Stop Anyone", "status": "POSTED", "yt_id": "v1"}])
    core.store().append("Specials", [{"ts": core.iso(core.now_utc()), "id": "SCK26G", "kind": "setfilm", "format": "comic", "title": "What If You Could Stop Anyone Again", "status": "POSTED", "yt_id": "v2"}])
    iid = LL.hit("SCK26F", "v1", 50_000)
    assert [r["title"] for r in SS.rows(LL.IDEA) if r["id"] == iid] == ["What If You Could Stop Anyone, Once More"]


# 6 -------------------------------------------------------------- the best scene for a Short is judged by what is seen
def test_the_pick_sees_the_deed_and_code_prefers_it(setting, monkeypatch):
    from whatifs import comicfilm as CF, scenecut as SC
    setting("COMIC_FILM_MAX_INR", "500"); monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, ""))
    cands = [{"i": k, "j": k, "seconds": 30, "places": ["a"]} for k in range(2)]
    script = {"lines": [{"say": "He tells them why.", "seen": "He sits at a table."}, {"say": "And then it was over.", "seen": "He throws the car over the wall."}], "rows": [{}, {}], "paper": {}, "rows_by_code": True}
    asked = []; SC.look_pick(script, {}, cands, "SC1", ask=lambda role, system, prompt, **k: asked.append(prompt) or {"picks": []})
    assert "He throws the car over the wall." in asked[0]
    assert SC._code_pick(script, cands, 1)[0]["i"] == 1
    drawn = dict(script, rows_by_code=False, lines=[{"say": "a"}, {"say": "b"}], rows=[{"who": [{"action": "talk"}]}, {"who": [{"action": "throw"}]}])
    assert SC._code_pick(drawn, cands, 1)[0]["i"] == 1
    assert SC._code_pick(script, [dict(cands[0], send=True), cands[1]], 1)[0]["i"] == 0      # the send-on moment still comes first


# 7 -------------------------------------------------------------- the day-two title does not say the new cover's words again
@pytest.mark.parametrize("cc", [{"order": {"a": {"words": "OH NO"}, "b": {"words": "THE BUS"}}},
                                {"loud_covers": [{"word": "OH NO", "moment": "a"}, {"word": "", "moment": "b"}], "loud_ideas": [{"moment": "b", "bubble": "that bus"}]}])
def test_the_day_two_title_is_checked_against_the_new_covers_words(setting, monkeypatch, cc):
    from whatifs import daytwo as DT, models as M
    setting("CLICK_RULES_ON", "TRUE")
    said, free = "What If You Could Lift A Bus", "What If You Could Lift A House"
    assert DT._second_title({}, dict(cc, title_b=said, alt_title=free), "What If You Were Strong") == free
    for new, kept in ((said, ""), (free, free)):
        monkeypatch.setattr(M, "ask", lambda *a, **k: {"title": new})
        assert DT._write_title("I lifted it.", "What If You Were Strong", "SC1", DT._cover_text(cc)) == kept

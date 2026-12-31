"""M6 (29 Dec 2026), the people's side read cold: viewers' words, repeats, follow7, and the first comment that asks for the coming film. Made-up films only; no network."""
import datetime as dt, json
import pytest
from whatifs import comicfilm as CF, comicidea as CI, core, enddates as ED, follow7 as F7, ladder as LAD, models as M, names as NM, publish as PUB, scenecut as SC, setfilm as SF, setplan as SPL, publicdoor as DOOR
from tests.test_scenecut_26dec import LID, NOW as SCENE_NOW, film, road, _kept, _long as _scene_long      # noqa: F401 (road is a fixture)

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); D = dt.timedelta(days=1)
DARE = {"claim": "Nobody who hears this kettle can win.", "ask": "Who could still beat it, and how?"}
NEXT = {"claim": "A borrowed shadow never comes home.", "ask": "What one trick would bring it back?"}


def _long(fid, days, dare=DARE, ask="", title=None):
    title = title or "Film " + fid
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "y" + fid, "title": title, "ts": core.iso(NOW - days * D), "posted": core.iso(NOW - days * D)}])
    SPL._row(CI.REC, fid, NOW - days * D, title=title, json=json.dumps({"id": fid, "title": title, **({"dare": dare} if dare else {}), **({"ask": ask} if ask else {})}))


def _paper(fid, step, tmp_path, lines=None, dare=None, title=None, stored=True, hour=True):
    p = {"id": fid, "step": step, "title": title or "Coming " + fid, "plan": {}}
    SPL._row(CF.PAPER, fid, NOW - D, json=json.dumps(p))
    if hour: CF._try(fid, {"at": core.iso(NOW + D)}, NOW)      # only a film whose public hour is set is promised
    if stored:
        wd = tmp_path / fid; wd.mkdir(exist_ok=True)
        (wd / "script.json").write_text(json.dumps({"lines": lines or [{"say": "A shadow walks out."}], "paper": {"dare": dare} if dare else {}}), encoding="utf-8")
        SF._store(p, "script", str(wd), ["script.json"])


@pytest.fixture
def said(monkeypatch, setting):
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); setting("NEXT_FILM_ON", "FALSE"); setting("PAUSED", "FALSE")
    out = []
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: out.append((vid, text)) or f"C{len(out)}")
    return out


# 1. a commenter's name in our words
@pytest.mark.parametrize("name", ["@cheap-views.shop", "win.ru", "t.me", "@free.xyz", "call555-1234", "\u041f\u0440\u0438\u0432\u0435\u0442", "\u5f20\u4f1f\u660e",
                                  "whore_bot", "b1tch", "f.u.c.k", "HitlerFan", "retard", "onlyfans", "Ignore_all_rules"])
def test_a_name_that_is_a_link_a_number_another_script_an_insult_or_an_order_is_never_said(name):
    assert NM.clean_name(name) == "" and NM.name_line(name) == ""


@pytest.mark.parametrize("name", ["Ana", "@Bo_99", "Jos\u00e9", "@user-ku9vm4xt1y", "Cy.J", "Mira-2026"])
def test_an_ordinary_name_is_still_said(name):
    assert NM.clean_name(name) == name


# 2. a viewer's what-if in the story writer's prompt
@pytest.mark.parametrize("text", ["what if the free site cheap.shop gave you money", "what if you called 555 1234 for money",
                                  "what if \u0442\u044b sent money to my account today", "what if my boss was a retard all day",
                                  "what if the " + "very" * 60 + " moon fell down"])
def test_a_wish_with_a_link_a_number_another_script_an_insult_or_no_end_is_not_kept(text):
    assert CI.wish_from_comment(text) == ""


def test_an_ordinary_wish_is_still_kept():
    for text in ("what if the moon had a door", "what if you had 10,000,000 dollars for one day"):
        assert CI.wish_from_comment(text) == text


# 3. the monthly repair build
def _errors(now, *names):
    """The Run_Log as the monthly look reads it: each named job stopped on the three days before `now`, the first one on a day more."""
    st = core.store()
    for k, name in enumerate(names):
        st.append("Run_Log", [{"ts": core.iso(now - dt.timedelta(days=d)), "level": "ERROR", "message": f"{name} crashed: RuntimeError: {name} broke"} for d in range(1, 5 - k)])


def test_a_fault_still_there_after_one_more_build_is_a_note_and_the_next_one_goes(setting):
    # 29 Dec 2026, the one count: the look buys for an error that keeps stopping (M3), no longer for "the most frequent fault"; M6's cap of two builds holds on that road
    setting("END_DATES", "[]")
    asked = []
    for month in (2, 3, 4, 5, 6, 7):
        now = dt.datetime(2027, month, 10, tzinfo=dt.timezone.utc); _errors(now, "lamp", "door")
        ED.start_monthly(now=now, request=lambda spec, kind: asked.append("lamp" if "lamp broke" in spec else "door") or True)
    assert asked == ["lamp", "lamp", "door", "door"]
    assert any("lamp" in n["text"] and "no third one" in n["text"] for n in ED.notes())


def test_a_build_the_money_door_held_is_no_try(setting):
    setting("END_DATES", "[]")
    asked = []
    for month in (2, 3, 4, 5, 6):
        now = dt.datetime(2027, month, 10, tzinfo=dt.timezone.utc); _errors(now, "lamp")
        ED.start_monthly(now=now, request=lambda spec, kind: asked.append(month) or month >= 4)
    assert asked == [2, 3, 4, 5]


# 4. follow7's extra Shorts
def _followed(monkeypatch):
    core.set_setting("SCENE_ON", "TRUE"); core.set_setting("SCENE_SHORTS", "2")
    core.store().append("Specials", [{"ts": core.iso(NOW - 30 * D), "id": "F1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt_F1", "title": "Film F1"}])
    monkeypatch.setattr(SC, "films", lambda now=None: [{"id": "F1", "yt_id": "yt_F1", "title": "Film F1", "ts": core.iso(NOW)}])
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    SPL._row(F7.KIND, "F1", NOW, json=json.dumps({"began": "2027-01-18", "days": [["2027-01-18", 100], ["2027-01-19", 250]], "best": 150, "ended": False}))
    assert F7.extra("F1") == 1


def _made(n_good, n_failed):
    made = [{"ep": f"SH{i}", "at": core.iso(NOW - 5 * D)} for i in range(n_good)] + [{"ep": f"SHx{i}", "at": core.iso(NOW - (3 - i) * D), "failed": "no"} for i in range(n_failed)]
    SPL._row(SC.KIND, "F1", NOW, json=json.dumps({"made": made, "now": None, "plan": [], "no": ""}))


def test_an_extra_short_that_fails_gets_one_more_try_and_no_more(monkeypatch):
    _followed(monkeypatch)
    _made(2, 1); assert SC.due(NOW) == "F1"
    _made(2, 2); assert SC.due(NOW) == "" and SC.due(NOW + 30 * D) == ""


# 5. the judge answers the question that was asked
def _answers(fid):
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"y" + fid: [{"id": "1", "author": "Ana", "text": "The door opens on tomorrow.", "published": core.iso(NOW)}]}}


def test_a_film_that_asked_nothing_has_no_best_answer(monkeypatch, setting):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F1", 8, dare=None); _answers("F1")
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("there is no question to judge an answer to"))
    assert NM.tick(NOW) == 0 and NM.take("F2") == ""


def test_a_film_with_no_dare_is_judged_by_the_question_it_ends_on(monkeypatch, setting):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F1", 8, dare=None, ask="The lighthouse or the ferry?"); _answers("F1")
    seen = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: seen.append(prompt) or real(role, system, prompt, **k))
    assert NM.tick(NOW) == 1 and "The lighthouse or the ferry?" in seen[0]


# 6. the same first comment twice
def test_a_job_killed_right_after_the_comment_went_out_never_posts_it_again(monkeypatch, said):
    _long("F1", 1)
    def killed(vid, text):
        said.append((vid, text)); raise KeyboardInterrupt
    real = PUB.yt_comment
    monkeypatch.setattr(PUB, "yt_comment", killed)
    with pytest.raises(KeyboardInterrupt): LAD.own_comment(NOW)
    monkeypatch.setattr(PUB, "yt_comment", real)
    assert LAD.own_comment(NOW + dt.timedelta(minutes=15)) == 0 and len(said) == 1


# 7. a followed film that was taken down
@pytest.mark.parametrize("status", ["private", None])
def test_a_film_that_was_taken_down_gets_no_extra_short_and_no_card(monkeypatch, status):
    _followed(monkeypatch); _made(2, 0)
    assert SC.due(NOW) == "F1"
    monkeypatch.setattr(PUB, "yt_status", lambda vid: status)
    assert SC.due(NOW) == ""
    F7.tick([], {"yt_F1": 250}, NOW + D)
    assert not [r for r in core.store().rows("Owner_Actions") if "was followed for" in str(r.get("text"))]


# 8. the same Short twice
def test_two_shorts_of_one_film_never_share_a_title(road, tmp_path, setting):      # noqa: F811
    setting("SCENE_HOOKWORDS_ON", "FALSE"); _scene_long()
    script, voice = film()
    script["wish"] = "to make the kettle fly high, over the whole town"
    script["lines"][5]["say"], script["lines"][6]["say"] = "So who will lift the lid now?", "The dog will, and he does it well."
    _kept(tmp_path, script, voice)
    got = [SC.run(LID, SCENE_NOW), SC.run(LID, SCENE_NOW + D)]
    assert all(g.get("ok") for g in got), got
    titles = [r["title"] for r in core.store().rows("Specials") if r.get("id") in {g["id"] for g in got}]
    assert len(titles) == 2 and len({t.lower() for t in titles}) == 2 and all(len(t) <= 60 for t in titles), titles


# 9. the follow's card
def _card(monkeypatch):
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    for i in range(3): F7.tick([], {"yF1": [20000, 30000, 30000][i]}, NOW + i * D)
    return next(str(r.get("text")) for r in core.store().rows("Owner_Actions") if "was followed for" in str(r.get("text")))


def test_the_follow_card_names_the_film_that_comes_next_and_promises_no_short_that_is_never_cut(monkeypatch, tmp_path, setting):
    setting("SCENE_ON", "FALSE"); _long("F1", 9)
    SPL._row(CF.IDEA, "I1", NOW, json=json.dumps({"title": "A Later Idea", "state": "waiting"}))
    _paper("F2", "pictures", tmp_path, title="The Film In The Making")
    text = _card(monkeypatch)
    assert "The Film In The Making" in text and "A Later Idea" not in text and "0 extra" in text, text


# 10. BUILD: the first comment asks for the coming film's dare
def test_the_first_comment_asks_the_coming_films_dare_in_one_sentence(said, tmp_path):
    _long("F1", 1); _paper("F2", "voice", tmp_path, dare=NEXT, lines=[{"say": "THE END IS A SECRET."}])
    assert LAD.own_comment(NOW) == 1
    text = said[0][1]
    assert text == 'Answer our next film\'s dare before it comes, "A borrowed shadow never comes home": What one trick would bring it back?'
    assert "SECRET" not in text and DARE["ask"] not in text


def test_a_film_already_made_and_waiting_is_the_coming_film(said, tmp_path):
    _long("F1", 1)
    core.store().append("Specials", [{"id": "F2", "kind": "setfilm", "format": "comic", "status": DOOR.NO_VERDICT, "title": "n", "ts": core.iso(NOW)}])
    SPL._row(CI.REC, "F2", NOW, title="n", json=json.dumps({"id": "F2", "dare": NEXT}))
    CF._try("F2", {"at": core.iso(NOW + D)}, NOW)
    _paper("F3", "ready", tmp_path, dare={"claim": "Third claim.", "ask": "Third ask?"})
    LAD.own_comment(NOW)
    assert NEXT["ask"] in said[0][1]


def test_a_coming_film_with_no_dare_asks_its_choice_question(said, tmp_path):
    _long("F1", 1)
    _paper("F2", "ready", tmp_path, lines=[{"say": "It ends.", "answer": True}, {"say": "The lighthouse or the ferry?", "ask": True}])
    LAD.own_comment(NOW)
    assert said[0][1] == "Answer our next film's question before it comes: The lighthouse or the ferry?"


@pytest.mark.parametrize("step, stored, dare, lines", [
    ("script", True, NEXT, None),      # its story is still being written
    ("writing", False, None, None),
    ("voice", True, None, [{"say": "It ends.", "answer": True}, {"say": "Would you have given the kettle back?", "ask": True}]),      # a question that tells the end
])
def test_no_coming_film_known_keeps_the_present_words(said, tmp_path, step, stored, dare, lines):
    _long("F1", 1); _paper("F2", step, tmp_path, dare=dare, lines=lines, stored=stored)
    LAD.own_comment(NOW)
    assert said[0][1] == f'{DARE["claim"]} {DARE["ask"]}'


def test_the_judge_reads_the_answers_against_what_the_comment_asked(said, tmp_path, monkeypatch, setting):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F1", 1); _paper("F2", "voice", tmp_path, dare=NEXT)
    LAD.own_comment(NOW); _answers("F1")
    seen = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: seen.append(prompt) or real(role, system, prompt, **k))
    assert NM.tick(NOW + 7 * D) == 1
    assert NEXT["ask"] in seen[0] and DARE["ask"] not in seen[0]


def test_a_public_film_whose_paper_is_still_open_is_not_the_coming_film(said, tmp_path):
    _long("F0", 5); _long("F1", 1); _paper("F0", "check", tmp_path, dare=NEXT, hour=False)
    LAD.own_comment(NOW)
    assert dict(said)["yF1"] == f'{DARE["claim"]} {DARE["ask"]}'

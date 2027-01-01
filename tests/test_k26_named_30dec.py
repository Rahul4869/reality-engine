"""JOB K26 part 2: what was only named, one test each. Offline, made-up stories only."""
import datetime as dt, json, os
import pytest
from whatifs import comicidea as CI, core, flowplan as FP, loudcover as LC, sellers as SL, telling as TL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _text(*p):
    with open(os.path.join(ROOT, "whatifs", *p), encoding="utf-8") as f: return f.read()


# 1 -------------------------------------------------------------- every kind its own
def test_what_every_film_hears_holds_no_power_fight():
    said = _text("data", "story", "DIRECTION.md") + _text("data", "story", "crafts", "PLOT.md")
    for word in ("mightier foe", "strong and clever", "dream to be him", "one sees it with the sound off"):      # "something that should win" is the second pass's own wording
        assert word not in said, word


def _shot(creature=False, goes=1):
    who = [{"name": "Bo", "called": "the shaggy brown dog" if creature else "the round-headed man in the blue coat", "clothes": "a red collar" if creature else "a blue coat", **({"creature": True} if creature else {})}]
    return {"secs": 4.8, "flow": {"goes": [{"at": 0.0, "does": "The dog leaps over the low wall."}][:goes], "who": who}}


@pytest.mark.parametrize("kind", ["LOVE", "MYSTERY", "UNCANNY", "TIME"])
def test_a_quiet_kind_is_not_ordered_as_an_action_film(kind):
    for clip in (0.0, 8.0):
        said = FP.words(_shot(), clip=clip, kind=kind)
        assert "action film" not in said and "with weight and force" not in said and "Heavy, fast" not in said, said
        assert len(said) <= len(FP.words(_shot(), clip=clip)) + 10


def test_a_power_film_and_a_film_without_a_kind_keep_their_order():
    assert FP.words(_shot(), kind="POWER") == FP.words(_shot()) and "big animated action film" in FP.words(_shot()) and "with weight and force" in FP.words(_shot())


# 2 -------------------------------------------------------------- the teller hears the opening steps, one length
def test_the_teller_hears_the_opening_steps_before_he_tells():
    order = TL.law() + TL.TELL
    assert "second 5" in order and "second 8" in order
    assert "one enemy" not in TL.law() and "Nothing is counted" not in TL.law()      # a love film has no enemy; the words are counted
    assert len(TL.law()) + len(TL.TELL) <= 2630      # 31 Dec 2026: six per cent more, for what the winners of our own twelve films taught (K41b); the rule is twelve


# 3 -------------------------------------------------------------- the picture
def test_an_animal_is_never_given_a_round_head():
    said = FP.words(_shot(creature=True))
    assert "round-headed" not in said and "smooth round head" not in said
    assert "round head" not in FP.words(_shot())      # since 2 Jan 2027 nobody has one


def test_a_scene_told_again_keeps_its_third_deed():
    shot = {"n": 1, "lines": [1], "t0": 0.0, "t1": 8.0, "secs": 8.0}
    assert FP.again_part(dict(shot, flow={"goes": [{}, {}, {}]}))["long"] is True
    assert "long" not in FP.again_part(dict(shot, flow={"goes": [{}]}))


def test_the_views_turn_from_film_to_film():
    scenes = lambda: [{"place": "hill", "view": ""}, {"place": "hill", "view": ""}]
    views = {tuple(s["view"] for s in FP.sides(scenes(), FP.turn_of(f"SC2026120{n}"))) for n in range(1, 8)}
    assert len(views) > 1 and FP.turn_of("SC1") == FP.turn_of("SC1")


# 4 -------------------------------------------------------------- nothing is thrown away for a form
def test_a_refused_painting_is_ordered_in_other_words(monkeypatch, tmp_path):
    from whatifs import paintbuy as PB
    asked = []
    def buy_sheet(fid, sheet, folder, **k):
        asked.append(sheet["text"])
        if len(asked) == 1: PB.REFUSED.add(f"{fid}|{sheet['id']}")
        return None
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet)
    PB.sheet_ready("SCK26", {"id": "s1", "text": "A lamp flickers as he strikes the bell.", "kind": "back", "ground": "none", "layout": "grid", "fields": [{"name": f"f{i}", "text": "a bell"} for i in range(4)]}, str(tmp_path), buy=lambda *a, **k: None)
    assert len(asked) == 2 and "flickers" not in asked[1] and "strikes" not in asked[1] and "refused" in asked[1]


def test_a_misnamed_field_of_an_idea_is_read():
    got = CI.named({"Title": "What If You Flew", " Wish": "to fly", "Stake": "her life", "world ": "new"})
    assert got == {"title": "What If You Flew", "wish": "to fly", "stakes": "her life", "world": "new"}
    assert CI.named({"wish": "a", "Wish": "b"})["wish"] == "a"


def test_an_idea_that_lacks_a_field_is_asked_once_more_and_its_closed_words_come_from_code():
    asked = []
    def ask(role, prompt, **k):
        asked.append(prompt); return json.dumps({"ideas": [{"n": 1, "stakes": "her house"}]})
    idea = {"title": "What If You Flew", "wish": "to fly", "rule": "only at night", "catch": "you forget"}
    got = CI.mended([idea], [("What If You Flew", "says no stakes")], ask)
    assert len(asked) == 1 and len(got) == 1 and {k: v for k, v in got[0].items() if k not in CI.CLOSED_BY_CODE} == dict(idea, stakes="her house")
    ok = CI.allowed(); assert all(got[0][k] in ok[k] for k in CI.CLOSED_BY_CODE if k in got[0]) and not any(f"{k} (one of" in asked[0] for k in CI.CLOSED_BY_CODE)      # K83 (1 Jan 2027, his item 1931): a closed word is never asked for
    assert CI.mended([idea], [("What If You Flew", "unsafe: x")], ask) == [] and len(asked) == 1


def test_a_failed_thumbnail_idea_call_is_asked_again_at_the_next_visit(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, models as M
    calls = []
    def away(*a, **k): calls.append(1); raise RuntimeError("529 overloaded")
    monkeypatch.setattr(M, "ask", away); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    p, script = {"id": "SCK26T", "plan": {}}, {"lines": [{"say": "The kettle stops."}]}
    with pytest.raises(LC.Again): LC.make(p, script, str(tmp_path))
    assert not p.get("loud_ideas_lost") and len(calls) == 1
    assert LC.make(p, script, str(tmp_path)) == [] and p.get("loud_ideas_lost") and len(calls) == 2      # once more, then the painted cover goes


def test_an_answered_idea_call_without_an_idea_is_not_asked_twice(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, models as M
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"ok": True}); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    p = {"id": "SCK26U", "plan": {}}
    assert LC.make(p, {"lines": []}, str(tmp_path)) == [] and p.get("loud_ideas_lost")


# 5 -------------------------------------------------------------- titles, shorts, lessons
def test_a_follow_up_has_no_part_two_in_its_title():
    from whatifs import longlearn as LL
    first = LL._next_title("What If You Could Stop Anyone")
    assert "Part" not in first and first.startswith("What If You Could Stop Anyone") and first != "What If You Could Stop Anyone"
    second = LL._next_title(first)
    assert "Part" not in second and second not in (first, "What If You Could Stop Anyone") and len(second) <= 100
    assert LL._next_title("What If You Flew, Part Two").count("Part") == 0


def test_the_best_scene_for_a_short_is_one_strong_deed():
    from whatifs import scenecut as SC
    assert "one strong deed anybody understands without the film" in SC.LOOK_SYS and len(SC.LOOK_SYS) <= 232


def test_the_day_two_title_passes_the_title_rules(monkeypatch, setting):
    from whatifs import daytwo as DT, models as M
    setting("CLICK_RULES_ON", "TRUE")
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"title": "Amazing Things Happen"})
    assert DT._write_title("I lifted the bus.", "What If You Lifted Buses", "SC1") == ""
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"title": "What If You Could Lift A Bus"})
    assert DT._write_title("I lifted the bus.", "What If You Were Strong", "SC1") == "What If You Could Lift A Bus"
    assert DT._second_title({}, {"title_b": "Amazing Things Happen"}, "What If You Lifted Buses") == ""


def test_a_learned_line_needs_more_than_two_films_against_two():
    from whatifs import marketeye as ME
    assert ME.TRIAL_FILMS == 3


# 6 -------------------------------------------------------------- years alone
def test_failing_backups_make_one_card(monkeypatch, setting):
    from whatifs import caretaker as CT
    setting("SHEET_BACKUP_ON", "TRUE")
    monkeypatch.setattr(CT, "FAKE", False)
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Drive 503")))
    now = core.now_utc()
    for n in range(4):
        with pytest.raises(RuntimeError): CT.backup(now + dt.timedelta(days=7 * n))
    cards = [r for r in core.store().rows("Owner_Actions") if "backup" in str(r.get("text")).lower()]
    assert len(cards) == 1, cards


def test_old_picture_files_go_after_sixty_days(monkeypatch):
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF, setplan as SPL
    gone = []
    monkeypatch.setattr(PUB, "drive_delete", lambda f: gone.append(f) or True)
    now = core.now_utc()
    for fid, age, out in (("SCOLD", 90, "vid1"), ("SCNEW", 10, "vid2"), ("SCPRIV", 90, "")):
        core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "ts": core.iso(now - dt.timedelta(days=age)), "yt_id": out}])
        for what in ("paint-s1", "voice", "rec"): SPL._row(SF.MADE, f"{fid}|{what}", now - dt.timedelta(days=age), ts=core.iso(now - dt.timedelta(days=age)), short_id=f"{fid}-{what}", json="{}")
    assert SF.sweep_old(now) == 1 and gone == ["SCOLD-paint-s1"]
    assert SF.sweep_old(now) == 0 and len(gone) == 1

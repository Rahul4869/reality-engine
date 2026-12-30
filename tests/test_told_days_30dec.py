"""30 Dec 2026 (row K28): the practice life of tools/m7_months.py walks the told road. One practice film is written from idea to script by the pipeline's own writer, with the life's own practice answers.
Offline, no ffmpeg; every film and word here is invented."""
import json

from tools import livesim_long as LL, m7_months as M7
from whatifs import comicwrite as CW, fakes as FK, telling as TL

IDEAS = [{"title": f"What If You Could Hear Every {t}", "wish": f"to know what a {t.lower()} knows"} for t in ("Lamp", "Bridge", "Clock")]


def written(idea, tmp_path, setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("PROMISE_ON", "FALSE")
    writer, steps = M7.practice(LL._answers())(idea), []
    def ask(role, prompt, **kw):      # as tools/livesim_film.py asks: the practice writer's answer, else the offline stand-in's
        steps.append(kw["step"]); got = writer(role, prompt, **kw)
        return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
    return CW.run(idea, "E-told", ask=ask, spent=lambda ep: 0.0, work=str(tmp_path)), steps, CW.Book("E-told", str(tmp_path))


def test_a_practice_film_is_written_by_the_told_road_from_idea_to_script(tmp_path, setting):
    got, steps, book = written(IDEAS[0], tmp_path, setting)
    told, lines = got["paper"]["telling"], got["lines"]
    assert told and book.has("telling") and all(book.has(f"told_act{a}") for a in (1, 2, 3)), steps
    assert not book.has("act1") and not {"weak", "bored", "readers", "shots"} & set(steps), steps      # the old road is not taken
    assert "telling" in steps and "telling_reader" in steps and steps.count("words") == 3, steps
    assert TL.faults(told, lines) == [] and got["rows_by_code"] is True and 8 <= len(got["chapters"]) <= 12
    assert TL.shortest_words() <= len(told.split()) <= TL.too_long_words()


def test_two_practice_films_never_tell_the_same_words():
    a, b = (M7.told_story(i) for i in IDEAS[1:])
    same = set(TL._sentences(a)) & set(TL._sentences(b))
    assert not same and all(TL.shortest_words() <= len(x.split()) <= TL.too_long_words() for x in (a, b, M7.told_story(IDEAS[0])))


def test_a_story_that_comes_told_keeps_every_word_and_buys_no_plot_reader_and_no_telling(tmp_path, setting):
    """RULES 83: a good writer told the story before the film began: the plot is read off it, nobody reads, mends or tells it again."""
    first, _steps, _book = written(IDEAS[1], tmp_path / "a", setting); told = first["paper"]["telling"]
    seen = []
    def ask(role, prompt, **kw):
        seen.append((kw["step"], prompt)); got = M7.practice(LL._answers())(IDEAS[1])(role, prompt, **kw)
        return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
    got = CW.run(dict(IDEAS[1], told=told), "E-given", ask=ask, spent=lambda ep: 0.0, work=str(tmp_path / "b"), tries=(2, 1)); steps = [s for s, _ in seen]
    assert got["paper"]["telling"] == told and TL.faults(told, got["lines"]) == []
    assert not {"telling", "telling_reader", "telling_mend", "strangers", "guess", "mend", "choose", "promise"} & set(steps), steps
    assert steps.count("spine") == 1 and told in next(p for s, p in seen if s == "spine"), steps


def test_a_told_story_too_short_or_with_a_forbidden_word_is_told_here(setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    good = "You lift the bridge and it stays up. " * (TL.shortest_words() // 8 + 2)
    assert TL.ready({"told": good}) == good.strip() and TL.ready({}) == "" and TL.ready({"told": "You lift the bridge."}) == ""
    setting("TELLING_ON", "FALSE"); assert TL.ready({"told": good}) == ""


def test_the_telling_is_read_from_the_ideas_own_row_and_never_put_into_the_films_record(monkeypatch):
    from whatifs import comicfilm as CF, core, storyshort as ST
    core.store().append(ST.TAB, [{"ts": core.iso(), "kind": CF.IDEA, "id": "CI-t", "title": "T", "json": json.dumps({"title": "T", "wish": "w", "state": "waiting", "told": "the whole story"})}])
    row, d = next((r, d) for r, d in CF.ideas() if r["id"] == "CI-t")
    assert CF.told_of({"idea": "CI-t"}) == {"told": "the whole story"} and CF.told_of({"idea": "CI-none"}) == {} and CF.told_of({}) == {}
    p = CF._paper(CF.ideas(), core.now_utc()); assert p["idea"] == "CI-t" and "the whole story" not in json.dumps(p)


def told_first(idea, ep, work, setting, answer=None):
    """One practice film: [(step, system, prompt, the effort its call would think at)] and what came out."""
    from whatifs import models as M
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("PROMISE_ON", "TRUE")
    seen = []
    def ask(role, prompt, **kw):
        seen.append((kw["step"], kw["system"], prompt, M.effort_for(role, M.route(role)[1])))
        got = (answer or (lambda *a: None))(kw["step"], prompt) or M7.practice(LL._answers())(idea)(role, prompt, **kw)
        return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
    return seen, lambda: CW.run(idea, ep, ask=ask, spent=lambda e: 0.0, work=str(work), tries=(2, 1))


def test_the_story_is_told_before_any_plot_by_one_writer_with_room_to_think(tmp_path, setting):
    """RULES 84: the telling comes from the bare idea; the plot is read off it; nobody plots twice, guesses, reads or mends a plot."""
    idea = dict(IDEAS[2], pitch="A clock that hears lies stops for a minute.")
    seen, run = told_first(idea, "E-first", tmp_path, setting); got = run(); steps = [s for s, *_ in seen]
    assert steps[0] == "telling" and steps.index("spine") > steps.index("telling_reader") and steps.count("spine") == 1, steps
    assert not set(CW.TOLD_OUT) & set(steps), steps
    _s, system, prompt, effort = seen[0]
    assert "FORWARD, BECAUSE" in system and "hears lies stops for a minute" in prompt and effort == "high"
    spine = next(x for x in seen if x[0] == "spine"); assert got["paper"]["telling"] in spine[2] and spine[3] == "medium"      # the role's own thought again
    assert TL.faults(got["paper"]["telling"], got["lines"]) == []


def test_the_teller_has_the_room_of_its_thought_and_fits_beside_the_rest_of_the_film(setting):
    from whatifs import models as M
    setting("USD_INR", "117.9"); system, prompt = "x" * 6000, "y" * 3000
    room = CW._tokens("telling", "story_writer", system, prompt); assert CW.seconds()[1] * CW.WPS * 1.5 < room <= 6000      # the longest telling and no more
    plain = M.think_cap("story_writer", "high"); M.STEP_EFFORT[0] = CW.THINKS["telling"]
    try:
        assert M.think_cap("story_writer", "high") == M.THINK_ROOM_BY_EFFORT["high"] > plain and M.think_cap("story_writer", "medium") <= plain      # asked again lower: its role's room
        assert CW.most("story_writer", system, prompt, room) < 80      # at full price too it fits beside voices, sheets, covers and looks (about 340) under the stop of 450
    finally: M.STEP_EFFORT[0] = ""


def test_a_film_whose_plot_was_written_before_the_rule_goes_on_as_it_was(tmp_path, setting):
    seen, _run = told_first(IDEAS[0], "E-old", tmp_path, setting)
    book, purse = CW.Book("E-old", str(tmp_path)), CW.Purse("E-old", lambda ep: 0.0)
    book.get("spine", purse, lambda: {"scenes": []})
    assert TL.first(IDEAS[0], [], purse, None, book) == "" and seen == []


def test_two_listeners_with_the_same_no_stop_the_story_before_a_plot_is_paid(tmp_path, setting):
    import pytest
    no = {"stop": "", "why": "I did not care", "know": "", "clear": True, "stay": False}
    seen, run = told_first(IDEAS[1], "E-no", tmp_path, setting, answer=lambda step, prompt: no if step == "telling_reader" else None)
    with pytest.raises(CW.Held): run()
    assert "spine" not in [s for s, *_ in seen] and [s for s, *_ in seen].count("telling_reader") == 2

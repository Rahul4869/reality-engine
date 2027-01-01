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


def test_a_story_that_comes_told_and_holds_its_listener_keeps_every_word_and_buys_no_plot_reader_and_no_telling(tmp_path, setting):
    """RULES 83: a good writer told the story before the film began: the plot is read off it, nobody tells it again. 1 Jan 2027, mend 1: one listener hears it, once; where he names nothing, not a letter is changed."""
    first, _steps, _book = written(IDEAS[1], tmp_path / "a", setting); told = first["paper"]["telling"]
    seen = []
    def ask(role, prompt, **kw):
        seen.append((kw["step"], prompt)); got = {"stop": "", "why": "", "know": "more", "clear": True, "stay": True} if kw["step"] == "telling_reader" else M7.practice(LL._answers())(IDEAS[1])(role, prompt, **kw)
        return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
    got = CW.run(dict(IDEAS[1], told=told), "E-given", ask=ask, spent=lambda ep: 0.0, work=str(tmp_path / "b"), tries=(2, 1)); steps = [s for s, _ in seen]
    assert got["paper"]["telling"] == told and TL.faults(told, got["lines"]) == []
    assert not {"telling", "telling_mend", "strangers", "guess", "mend", "choose", "promise"} & set(steps) and steps.count("telling_reader") == 1, steps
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
    plain = M.think_cap("story_writer", "high"); M.STEP_EFFORT[:] = [CW.THINKS["telling"], "story_writer"]
    try:
        assert M.think_cap("story_writer", "high") == M.THINK_ROOM_BY_EFFORT["high"] > plain and M.think_cap("story_writer", "medium") <= plain      # asked again lower: its role's room
        assert CW.most("story_writer", system, prompt, room) < 80      # at full price too it fits beside voices, sheets, covers and looks (about 340) under the stop of 450
    finally: M.STEP_EFFORT[:] = ["", ""]


def test_a_film_whose_plot_was_written_before_the_rule_goes_on_as_it_was(tmp_path, setting):
    seen, _run = told_first(IDEAS[0], "E-old", tmp_path, setting)
    book, purse = CW.Book("E-old", str(tmp_path)), CW.Purse("E-old", lambda ep: 0.0)
    book.get("spine", purse, lambda: {"scenes": []})
    assert TL.first(IDEAS[0], [], purse, None, book) == "" and seen == []


def test_two_listeners_with_the_same_no_stop_the_story_before_a_plot_is_paid(tmp_path, setting):
    import pytest
    no = {"stop": "", "why": "I did not care", "know": "", "clear": False, "stay": True}
    seen, run = told_first(IDEAS[1], "E-no", tmp_path, setting, answer=lambda step, prompt: no if step == "telling_reader" else None)
    with pytest.raises(CW.Held): run()
    assert "spine" not in [s for s, *_ in seen] and [s for s, *_ in seen].count("telling_reader") == 2


def _dies(answer=None, at="words"):
    """An answer that kills the job at the first call of a step."""
    def f(step, prompt):
        if step == at: raise RuntimeError("the job was killed")
        return answer(step, prompt) if answer else None
    return f


def test_a_job_that_died_after_the_plot_goes_on_with_the_story_the_plot_was_read_off(tmp_path, setting):
    """A longer telling had no room in the first job and has room in the second: the plot stands already, so the story does too (a second reader found it, 30 Dec 2026)."""
    short = {"telling": "You lift the bridge and it stays up. " * (TL.least_words() // 8 + 2)}; n = [0]      # short of the wish, long enough for a film: a shorter one is held before a voice
    def answer(step, prompt):
        if step != "telling": return None
        n[0] += 1
        if n[0] >= 2: raise CW.Held("money: no room for a second telling")
        return short
    seen, _run = told_first(IDEAS[0], "E-die", tmp_path, setting, answer=answer)
    def job(book):
        def ask(role, prompt, **kw):
            seen.append((kw["step"],)); got = answer(kw["step"], prompt) or M7.practice(LL._answers())(IDEAS[0])(role, prompt, **kw)
            return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
        return TL.first(IDEAS[0], [], CW.Purse("E-die", lambda ep: 0.0), ask, book)
    one = job(CW.Book("E-die", str(tmp_path))); assert one.split() == short["telling"].split() and n[0] == 1      # K83: a telling short of the aim is a note, the teller is not asked again
    CW.Book("E-die", str(tmp_path)).get("spine", CW.Purse("E-die", lambda ep: 0.0), lambda: {"scenes": []}); asked = len(seen)
    assert job(CW.Book("E-die", str(tmp_path))) == one and len(seen) == asked      # nothing asked, nothing told anew


def test_a_story_that_came_told_stands_when_its_row_is_gone_at_the_next_job(tmp_path, setting):
    import pytest
    first, _steps, _book = written(IDEAS[1], tmp_path / "a", setting); told = first["paper"]["telling"]
    _seen, run = told_first(dict(IDEAS[1], told=told), "E-gone", tmp_path / "b", setting, answer=_dies())
    with pytest.raises(RuntimeError): run()
    seen, run = told_first(IDEAS[1], "E-gone", tmp_path / "b", setting); got = run(); steps = [s for s, *_ in seen]
    assert got["paper"]["telling"] == told and TL.faults(told, got["lines"]) == []
    assert not {"telling", "telling_reader", "telling_mend", "promise", "guess", "strangers", "spine"} & set(steps), steps


def test_only_the_teller_thinks_harder_and_not_the_repair_of_its_answer():
    from whatifs import models as M
    plain = M.effort_for("json_repair", "chore"); at = []
    def ask(role, prompt, **kw): at.append((M.effort_for(role, "creative"), M.effort_for("json_repair", "chore"))); return "{}"
    CW.Purse("E-eff", lambda ep: 0.0, keep=0, stop=10 ** 6).call(ask, "telling", "s", "p")
    assert at == [("high", plain)] and plain != "high" and M.STEP_EFFORT == ["", ""]

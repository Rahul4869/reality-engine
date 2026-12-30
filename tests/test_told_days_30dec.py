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

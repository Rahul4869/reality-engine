"""JOB 61, THE WHOLE (24 Dec 2026): a practice month with stand-ins. Each day one more finished story Short stands; on its ninth day a made long film of a set stands at the door (its making is proven in tests/test_set_film.py
and tests/test_job61_maker.py: here it is a stand-in file). Only the ticks run (the door's sweep and the sets' job, three times a day), and by the month's end one long film and two joined films are public, no Short is in both
joined films, the Shorts' own rows and days are as they were, and the month's money stays under its cap. Offline only, nothing is paid (WI_FAKE=1)."""
import datetime as dt, inspect, json
import pytest, time_machine
from whatifs import core, filmjudge as FJ, governor as G, joinfilm as JF, publicdoor as DOOR, setfilm as SF, setjudge as SJ, storyshort as ST
from tests.test_job61_joined import on, shorts
from tests.test_m_judge_ready import _ready
from tests.test_set_judge import YES, film, prove, row_of      # noqa: F401 (film is the stand-in long film, a fixture)

START = dt.datetime(2027, 1, 1, 10, 0, tzinfo=dt.timezone.utc)


def test_a_month_of_ticks_makes_one_long_film_and_two_joined_films_public_by_themselves(film, setting, monkeypatch):
    on(setting); [setting(k, v) for k, v in (("SET_FILM_MIN_S", "30"), ("SET_FILM_MAX_S", "60"), ("SET_PARTS_MIN", "3"), ("UPLOAD_LOCK", "off"))]      # the stand-in long film's own bars, as tests/test_set_judge.py has them; the uploads are open
    monkeypatch.setenv("FAL_KEY", "made-up"); monkeypatch.setattr(JF, "LENGTH_S", (30.0, 16 * 60.0))      # stand-in Shorts of 4 s: the joined films are shorter, every other check stands
    monkeypatch.setattr(FJ, "_asked", lambda src, question, road, fake, clean, episode=None: clean(YES)); monkeypatch.setattr(FJ, "_wait", lambda s: None)      # the long film's looks stood in: always a settled yes
    ticks, made = [], {}
    for day in range(31):
        t = START + dt.timedelta(days=day)
        with time_machine.travel(t, tick=False):
            if day == 0: _ready()      # the film judge of the Shorts is proven (its door opens for every kind it judges)
            made[day] = shorts(1, views={day: 50 + (day * 37) % 400}, start=day)[0]
            if day == 8: prove(); row_of(film, fid="SF2701090900", title="Six wishes and one breath")
            for h in (0, 4, 8):
                with time_machine.travel(t + dt.timedelta(hours=h), tick=False): DOOR.sweep(); r = SF.run(); ticks.append((day, h, r.get("did") or r.get("skipped")))
    rows = core.store().rows("Specials"); longs = [r for r in rows if r.get("kind") == SJ.KIND]
    sets = [r for r in longs if str(r.get("format")) != JF.FORMAT]; joined = JF.joined()
    assert len(sets) == 1 and str(sets[0].get("yt_id") or "").strip(), sets      # the long film: judged at the door and sent by the sets' own job
    assert len(joined) == 2 and all(str(r.get("yt_id") or "").strip() for r, _i, _k in joined), [(r["id"], r.get("status")) for r, _i, _k in joined]
    a, b = (set(ids) for _r, ids, _k in joined); assert len(a) == len(b) == JF.N and not a & b and a | b <= set(made.values())
    assert sum(d == "join" for _day, _h, d in ticks) == 2 and [day for day, _h, d in ticks if d == "join"] == [11, 23]      # as often as there are twelve, the day the twelfth stands
    shorts_now = [r for r in rows if r.get("kind") == "short"]; assert len(shorts_now) == 31 and all(r["status"] == "POSTED" and r["yt_id"] for r in shorts_now)      # the Shorts' own rows: untouched
    assert "kind=\"spinoff\"" in inspect.getsource(JF.run) and "extras_allowed" in inspect.getsource(JF.run)      # a joined film is paid only from what is left after the Shorts' own days (governor.extras_allowed)
    spent = sum(float(c.get("inr") or 0) for c in core.store().rows("Cost_Log") if str(c.get("ts") or "")[:7] == "2027-01")
    print(f"the practice month: Rs {spent:.1f} spent of a cap of Rs {G.cap_inr():.0f}; ticks that did something: {[x for x in ticks if x[2] != 'nothing is due']}")
    assert spent < G.cap_inr()

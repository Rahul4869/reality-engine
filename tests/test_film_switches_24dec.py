"""SWITCHES THAT WAIT FOR A FILM (24 Dec 2026): the build list (row N12) switches the short answers to viewers on with film 4 and the channel's own words on after film 5. Here 3, 4, 5 and 6 story films are public and
the pipeline's own jobs are run whole, the tick and the daily job, with a moved clock: which job throws which switch, with nobody at the Sheet? Offline, nothing is sent or bought.
A real fault stays here as xfail(strict): it turns red the day it is mended, and then the mark goes."""
import datetime as dt
import pytest, time_machine
from whatifs import core, manage as MG
from tests.test_years_24dec import _jan, _seen, _z, form_b, live, plain      # noqa: F401 - form_b and live are fixtures

D = dt.timedelta(days=1)

def at(t): return time_machine.travel(t, tick=False)

def film(i, feed=1600):
    """Film i of ours: public on day i of January at 10:00 UTC, tried by the feed and passed unless a test says else."""
    _seen(i, feed); core.store().update("Specials", "id", f"SH{i}", {"yt_id": f"yt{i}", "ts": _z(_jan(i, 9)), "made": _z(_jan(i, 9))})
    core.store().append("Ladder", [{"ts": _z(_jan(i, 10)), "id": f"SH{i}", "yt_id": f"yt{i}", "posted": _z(_jan(i, 10)), "state": "POSTED"}])

SAW = {}
def jobs(n, setting):
    """n films public; then the jobs of the last film's day, of the next morning and of eight days later (a weekly look has its turn). What stands in the cells after them, and what he was asked."""
    if n not in SAW:
        from whatifs import lifetime as LIFE
        from whatifs.org import duties as DUT
        for k in ("DUTIES_ON", "DRIFT_ON"): setting(k, "TRUE")
        with at(_jan(1, 1)): DUT.seed(core.store()); MG.tick()                                 # his Resume: from here on our films count
        for i in range(1, n + 1): film(i)
        for t in (_jan(n, 12), _jan(n, 12) + D, _jan(n, 12) + 8 * D):
            with at(t): MG.tick(); MG.learn(); assert sum(k == "short" for _i, _y, _p, k in LIFE._public()) == n
        SAW[n] = dict({k: core.S(k, bool) for k in ("SHORT_ANSWERS_ON", "CHANNEL_WORDS_ON")}, asked=[r["text"] for r in core.store().rows("Owner_Actions")])
    return SAW[n]


# ------------------------------------------------------------------ row N12: who throws them?
def test_neither_is_on_before_its_film(live, setting):
    assert not jobs(3, setting)["SHORT_ANSWERS_ON"] and not jobs(3, setting)["CHANNEL_WORDS_ON"]

def test_the_channels_words_are_not_yet_on_with_film_4(live, setting): assert not jobs(4, setting)["CHANNEL_WORDS_ON"]

@pytest.mark.parametrize("n", [4, 5, 6])
def test_the_short_answers_are_on_from_film_4(live, setting, n): saw = jobs(n, setting); assert saw["SHORT_ANSWERS_ON"]

@pytest.mark.parametrize("n", [5, 6])
def test_the_channels_own_words_are_on_after_film_5(live, setting, n): saw = jobs(n, setting); assert saw["CHANNEL_WORDS_ON"]

@pytest.mark.parametrize("n", [4, 5, 6])
def test_nobody_is_told_that_a_switch_waits_for_him(live, setting, n):
    """The pipeline throws them itself: no card asks him to."""
    assert not [t for t in jobs(n, setting)["asked"] if "SHORT_ANSWERS_ON" in t or "CHANNEL_WORDS_ON" in t or "answers to viewers" in t.lower()]


# ------------------------------------------------------------------ once a switch is on, the pipeline does the rest
def test_once_on_the_tick_itself_answers_and_not_in_his_pause(live, setting, monkeypatch):
    from whatifs import community as COM
    ran = []; monkeypatch.setattr(COM, "answer_viewers", lambda *a, **k: ran.append(core.iso())); film(4)
    for on, paused, want in (("FALSE", "FALSE", 0), ("TRUE", "TRUE", 0), ("TRUE", "FALSE", 1)):
        setting("SHORT_ANSWERS_ON", on); setting("PAUSED", paused)
        with at(_jan(4, 12)): MG.tick()
        assert len(ran) == want, (on, paused)

def test_put_on_by_hand_the_words_go_out_with_the_ticks_weekly_look_so_up_to_seven_days_later(live, setting, monkeypatch):
    from whatifs import seo as SEO
    ran = []; monkeypatch.setattr(SEO, "_ask_terms", lambda now: {"rows": []}); monkeypatch.setattr(SEO, "channel_words", lambda: ran.append(core.iso())); setting("CHANNEL_WORDS_ON", "TRUE"); setting("SEO_WEEK_AT", _z(_jan(5, 9)))
    for t in (_jan(5, 12), _jan(12, 8)):
        with at(t): MG.tick()
    assert not ran
    with at(_jan(12, 10)): MG.tick()
    assert ran == [_z(_jan(12, 10))]


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_each_switch_is_told_once_in_one_plain_line_of_the_weekly_mail(live, setting, n):
    from whatifs import turns as TURN
    lines = _thrown(n); assert len(lines) == (n >= 4) + (n >= 5)
    for r in lines: plain(r["text"]); assert r["tier"] == "week" and "You need do nothing" in r["text"]
    with at(_jan(n, 12) + 9 * D): assert TURN.daily() == [] and len(_kind()) == len(lines)

def _kind(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "plan_turn"]
def _thrown(n):
    """n films public, his Resume on 1 January, and the daily job of the last film's day."""
    with at(_jan(1, 1)): MG.tick()
    for i in range(1, n + 1): film(i)
    with at(_jan(n, 12)): MG.learn()
    return _kind()

def test_a_switch_he_puts_back_is_never_thrown_again_and_none_is_thrown_back(live, setting):
    _thrown(5); setting("SHORT_ANSWERS_ON", "FALSE"); film(6); film(7)
    with at(_jan(7, 12)): MG.learn()
    assert not core.S("SHORT_ANSWERS_ON", bool) and core.S("CHANNEL_WORDS_ON", bool)
    core.store().replace("Ladder", []); core.store().replace("Specials", [])      # no film counts any more
    with at(_jan(8, 12)): MG.learn()
    assert core.S("CHANNEL_WORDS_ON", bool)

@pytest.mark.parametrize("case", ["earlier channel", "no Resume yet", "his pause", "not a story"])
def test_only_public_stories_of_this_channel_count(live, setting, case):
    for i in range(1, 7): film(i)
    setting("JUDGE_FROM", {"earlier channel": _z(_jan(4, 1)), "no Resume yet": ""}.get(case, _z(_jan(1, 1)))); setting("PAUSED", "TRUE" if case == "his pause" else "FALSE")
    if case == "not a story": [core.store().update("Specials", "id", f"SH{i}", {"slate": ""}) for i in range(1, 7)]
    from whatifs import turns as TURN
    with at(_jan(6, 12)): assert TURN.daily() == []
    assert not core.S("SHORT_ANSWERS_ON", bool) and not core.S("CHANNEL_WORDS_ON", bool)

def test_thrown_by_the_pipeline_the_words_go_out_the_same_day(live, setting, monkeypatch):
    from whatifs import seo as SEO
    ran = []; monkeypatch.setattr(SEO, "_ask_terms", lambda now: {"rows": []}); monkeypatch.setattr(SEO, "channel_words", lambda: core.S("CHANNEL_WORDS_ON", bool) and ran.append(core.iso())); setting("SEO_WEEK_AT", _z(_jan(5, 9)))
    _thrown(5); assert not ran
    for h in (13, 14, 20):
        with at(_jan(5, h)): MG.tick()
    assert ran == [_z(_jan(5, 13))]


# ------------------------------------------------------------------ the other rules that count films
@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_the_rules_that_count_our_films_read_the_count_themselves(live, setting, n):
    """No switch, so nothing to throw: the free choice of topics after five made films, and the optimizer after five that passed YouTube's first test."""
    from whatifs import topicroad as ROAD
    from whatifs.org import learning as ORGL
    setting("OPT_MIN_SHORTS", core.DEFAULTS["OPT_MIN_SHORTS"][0])      # as shipped (tests/conftest.py puts it to 0)
    with at(_jan(1, 1)): MG.tick()
    assert core.S("JUDGE_FROM")
    for i in range(1, n + 1): film(i)
    with at(_jan(n, 12)): assert ROAD.first_five() == (n < 5) and bool(ORGL._opt_waits(core.store())) == (n < 5)

@pytest.mark.parametrize("n", [4, 5, 6])
def test_the_daily_job_itself_turns_the_form_after_five_that_were_left(live, form_b, n):
    """T5 with a second text planted: the whole daily job is run, not only its line read."""
    for i in range(1, n + 1): film(i, 400)
    with at(_jan(n, 12) + 4 * D): MG.learn()
    assert core.S("STORY_FORM") == ("B" if n >= 5 else "A")

def test_the_daily_job_turns_the_form_with_what_is_in_the_code(live):
    for i in range(1, 6): film(i, 400)
    with at(_jan(9, 12)): MG.learn(); MG.learn()
    assert core.S("STORY_FORM") == "B"; r, = [r for r in _kind() if "did not pass" in r["text"]]; plain(r["text"]); assert "another way" in r["text"] and r["tier"] == "week"

def test_the_writer_is_given_the_text_of_the_form_the_cell_names(setting, monkeypatch):
    """The text itself is the desk's and is replaced: only what this form differs in is asked, never its sentences."""
    from whatifs import storyshort as ST
    a = ST.form(); setting("STORY_FORM", "B"); b = ST.form(); own = b[len(a):]; assert b.startswith(a) and own.strip() == ST.FORM_B and "@@" not in b and "<!--" not in b and b.isascii()
    for what in ("CONSEQUENCE", "ONE PLACE", "ONE CHAIN OF TROUBLE", "RELIEF, THEN NEW TROUBLE", "NO NARRATOR IN THE FIRST TWO SECONDS"): assert what in own and what not in a
    assert "to be replaced" in ST._file("form_b.md") and "to be replaced" not in own
    setting("STORY_FORM", "A"); assert ST.form() == a

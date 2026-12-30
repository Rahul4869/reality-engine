"""THE PIPELINE CORRECTS ITS OWN PRICES FROM THE REAL BILLS (29 Dec 2026)."""
import pytest

from whatifs import core
from whatifs import realprice
from tests.test_paintfilm_28dec import road  # noqa: F401 (fixture)


@pytest.fixture(autouse=True)
def _realprice_cache():
    """The one read of the Cost_Log tab is emptied between tests (the read is once per process and at most every 10 minutes)."""
    realprice.CACHE.clear()
    yield
    realprice.CACHE.clear()


def pay(film, step, task, inr, basis="measured", ts=None):
    """One real call's row, as the real code writes it (item claude_<task>, role "<step>:<task>", basis measured)."""
    rate = float(core.S("USD_INR", float) or 117.0)
    core.cost(f"claude_{task}", "anthropic", 0, inr / rate, film, role=f"{step}:{task}", basis=basis, model=task, in_tok=0, out_tok=0)
    core.flush_costs()


def test_three_films_change_the_forecast(setting):
    for film, sums in {"F1": [10, 20], "F2": [15, 15], "F3": [25, 25]}.items():
        for v in sums:
            pay(film, "spine", "story_writer", v)
    want = (30 + 30 + 50) / 3
    assert realprice.usual("spine", 28) == pytest.approx(want)
    from whatifs import comicwrite as CW
    assert CW.usual("spine") == pytest.approx(want)


def test_two_films_is_the_guess(setting):
    pay("F1", "spine", "story_writer", 100)
    pay("F2", "spine", "story_writer", 200)
    assert realprice.usual("spine", 28) == 28


def test_fake_rows_are_ignored(setting):
    for film in ("F1", "F2", "F3"):
        pay(film, "spine", "story_writer", 500, basis="fake")
    pay("F1", "spine", "story_writer", 500, basis="measured")     # not tagged with the step: ignored
    row = core.safe_rows("Cost_Log")[-1]
    row["role"] = "story_writer"
    core.store().update("Cost_Log", "cid", row["cid"], row)
    assert realprice.usual("spine", 28) == 28


def test_more_than_1_5_times_warns_once_a_week(setting, monkeypatch):
    for film in ("F1", "F2", "F3"):
        pay(film, "spine", "story_writer", 100)
    warns = []
    monkeypatch.setattr("whatifs.realprice.log", lambda msg, level="INFO", *a, **k: warns.append((level, msg)))
    assert realprice.usual("spine", 28) == pytest.approx(3 * 28)
    assert any("more than 1.5" in w[1] for w in warns)
    n = len(warns)
    assert realprice.usual("spine", 28) == pytest.approx(3 * 28)
    assert len(warns) == n


def test_watch_inr_usual_reads_the_real_price(setting):
    from whatifs import comiccheck as CC
    guess = CC.watch_inr(60, usual=True)
    assert guess > 0
    for film in ("F1", "F2", "F3"):
        pay(film, "watch", "gem_pro", guess + 2)
    realprice.CACHE.clear()      # the rows are new since the tab was read: a new forecast
    assert CC.watch_inr(60, usual=True) == pytest.approx(guess + 2, abs=0.01)


def test_viewer_usual_reads_the_real_price(setting):
    for film in ("F1", "F2", "F3"):
        pay(film, "viewer", "gem_pro", 5)
    from whatifs import comicfilm as CF
    assert CF.viewer_usual() == pytest.approx(5)


def test_ask_usual_reads_the_real_price(setting):
    from whatifs import paintplan as PP
    from whatifs import paintfilm as PF
    for film in ("F1", "F2", "F3"):
        for _part in range(PF.shot_parts()):
            pay(film, PP.SHOTS_STEP, "story_reader", 20)      # a film's shots are asked in parts: its bill is their sum
    assert PF.ask_usual(PP.SHOTS_STEP) == pytest.approx(20)   # one part, which the callers multiply by the parts again


def test_a_look_room_shrinks_to_what_is_left(setting):
    from whatifs import comiccheck as CC
    sec = 525.0
    whole_cost = CC._watch_room_cost(CC.WHOLE_ROOM_TOK, sec)
    need, room = CC.look_room(whole_cost, sec)
    assert room == CC.WHOLE_ROOM_TOK
    small_need = CC._watch_room_cost(CC.ROOM_MIN_TOK, sec)
    need, room = CC.look_room(small_need, sec)
    assert room == CC.ROOM_MIN_TOK
    assert need == pytest.approx(small_need)
    need, room = CC.look_room(small_need * 0.5, sec)
    assert room is None


def pay_id(fid, step, task, inr, basis="measured"):
    """One real call's row with a specific episode id (as "<film>|step")."""
    rate = float(core.S("USD_INR", float) or 117.0)
    core.cost(f"claude_{task}", "anthropic", 0, inr / rate, fid, role=f"{step}:{task}", basis=basis, model=task, in_tok=0, out_tok=0)
    core.flush_costs()


def test_promise_and_promise_pick_are_apart(setting):
    for film in ("F1", "F2", "F3"):
        pay(film, "promise", "writer", 20)
    assert realprice.usual("promise", 12) == pytest.approx(20)
    assert realprice.usual("promise_pick", 4) == 4
    for film in ("F1", "F2", "F3"):
        pay_id(f"{film}|promise_pick", "promise_pick", "writer", 30)
    realprice.CACHE.clear()
    assert realprice.usual("promise", 12) == pytest.approx(20)
    assert realprice.usual("promise_pick", 4) == pytest.approx(min(3 * 4, 30))


def test_one_forecast_reads_the_tab_once(setting, monkeypatch):
    import whatifs.realprice as RP
    calls = []
    real_store = RP.store
    class Counting:
        def __call__(self):
            return self
        def rows(self, tab):
            calls.append(tab)
            return real_store().rows(tab)
    monkeypatch.setattr(RP, "store", Counting())
    for _ in range(5):
        realprice.usual("spine", 28)
    assert calls == ["Cost_Log"]


def test_two_dear_steps_warn_once_each_a_week(setting, monkeypatch):
    for step, guess in (("spine", 28), ("words", 60)):
        for film in ("F1", "F2", "F3"):
            pay(film, step, "writer", guess * 2)
    warns = []
    monkeypatch.setattr("whatifs.realprice.log", lambda msg, level="INFO", *a, **k: warns.append((level, msg)))
    assert realprice.usual("spine", 28) == pytest.approx(56)
    assert realprice.usual("words", 60) == pytest.approx(120)
    said = [w for w in warns if "more than 1.5" in w[1]]
    assert len(said) == 2
    import json
    val = core.S("REALPRICE_WARN", str)
    m = json.loads(val)
    assert set(m) == {"spine", "words"}
    n = len(warns)
    realprice.usual("spine", 28); realprice.usual("words", 60)
    assert len(warns) == n


def test_a_look_room_of_6000_tokens_is_what_the_rest_allows(setting):
    from whatifs import comiccheck as CC
    sec = 525.0
    while not (CC._watch_room_cost(CC.ROOM_MIN_TOK, sec) <= 6000.0 < CC._watch_room_cost(CC.WHOLE_ROOM_TOK, sec)):
        sec += 50.0
    need, room = CC.look_room(6000.0, sec)
    assert need <= 6000.0 + 1e-9
    assert room is not None and room >= CC.ROOM_MIN_TOK
    assert CC._watch_room_cost(room, sec) <= 6000.0
    assert CC._watch_room_cost(room, sec) > 0.0


def test_a_film_whose_rest_is_under_the_room_min_is_held_as_today(setting):
    from whatifs import comiccheck as CC
    sec = 525.0
    floor = CC._watch_room_cost(CC.ROOM_MIN_TOK, sec)
    need, room = CC.look_room(floor - 0.01, sec)
    assert room is None and need == pytest.approx(CC._watch_room_cost(CC.WHOLE_ROOM_TOK, sec))


def test_the_real_watch_keeps_max_tokens_plus_think_under_the_room(setting, monkeypatch):
    """M1/M2: the real _watch asks the look with max_tokens + think <= the room it was given."""
    from whatifs import comiccheck as CC
    from whatifs import models as M
    seen = {}

    def fake_gemini(role, system, prompt, max_tokens, temperature, search, want_json, images=None, episode=None, video=None, parts=None, think=None):
        seen["max_tokens"] = max_tokens
        seen["think"] = think
        return '{"broken": [], "misfit": []}'

    monkeypatch.setattr(M, "_gemini", fake_gemini)
    monkeypatch.setattr(M, "FAKE", False)
    CC.WATCH_CAP = None
    CC._watch("f.mp4", "q", 525.0, "fid", room=6000.0)
    assert seen["max_tokens"] + seen["think"] <= 6000


def test_a_check_the_money_refuses_leaves_no_room_behind(road, monkeypatch):
    """The look's smaller room belongs to one film's look: a payment that is refused leaves nothing for the next film of the job."""
    import sys
    from whatifs import comicfilm as CF
    from tests.test_paintfilm_28dec import NOW, lines9, script_of, seed
    cc, real_pays, asked = sys.modules["whatifs.comiccheck"], CF._pays, []
    cc.WATCH_CAP = None

    def pays(p, what, need, after):
        if what == "a look of its check":
            asked.append(what); raise CF.Held("money: no room for the look")
        return real_pays(p, what, need, after)

    monkeypatch.setattr(CF, "_pays", pays)
    p = seed("SCRPCAP", road.wd, script_of(lines9()))
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})
    with pytest.raises(CF.Held):
        CF.make(p, road.wd, NOW)
    assert asked and cc.WATCH_CAP is None

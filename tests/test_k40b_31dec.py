"""31 Dec 2026 (K40b): the dare never vanishes, the titles call has a ceiling in rupees, and our best and worst speak from the first films on. Offline, made-up stories only."""
import json, types

import pytest

from tests import test_k40_31dec as K
from tests.test_paintfilm_28dec import NOW
from whatifs import comicidea as CI, comicwrite as CW, core, filmlaws as FL, longlearn as LL, models as M

PEOPLE = [{"name": "mayor", "sex": "he"}, {"name": "Nell", "sex": "she"}]


def _paper(people=PEOPLE): return {"lines": [{"say": "You wake."}], "people": people}


def _kept(claim, ask, kind="WISH", people=PEOPLE):
    return FL.dare_kept([{"claim": claim, "ask": ask}], _paper(people), kind)


# ------------------------------------------------------------------ 1. the dare never vanishes
def test_the_writer_is_told_the_rule_where_he_writes_the_dare():
    line = next(x for x in CW.SPINE.splitlines() if x.strip().startswith('"dare"'))
    assert "about himself" in line and "names nobody of the film" in line


@pytest.mark.parametrize("claim, ask, want", [
    ("The mayor was right to light the town.", "Why did the mayor wait?", ("He was right to light the town.", "Why did he wait?")),
    ("Nell paid too much for one night.", "What would you pay when Nell asked?", ("She paid too much for one night.", "What would you pay when she asked?")),
    ("It was wrong that the mayor slept at all.", "Which lantern would you leave dark?", ("It was wrong that he slept at all.", "Which lantern would you leave dark?")),
])
def test_a_name_is_taken_out_by_code_where_the_sentence_still_stands(claim, ask, want):
    assert _kept(claim, ask) == {"claim": want[0], "ask": want[1]}


def test_a_name_of_unknown_sex_is_they_only_where_the_verb_allows_it():
    assert _kept("The crowd should have slept.", "What would you take?", people=[{"name": "crowd"}])["claim"] == "They should have slept."
    assert _kept("The crowd was wrong.", "What would you take?", people=[{"name": "crowd"}]) == FL.plain_dare("WISH")


@pytest.mark.parametrize("claim", [
    "You should thank the mayor for the dark.",            # not the subject: "thank he" does not stand
    "The mayor's lamp was worth one night.",               # a possessive
    "The old mayor lied to everybody.",                    # a word between
    "Your mayor lied to everybody.",
    "The mayor, more than anybody, lied.",
    "Nobody wanted the mayor to sleep.",
])
def test_where_a_name_cannot_go_safely_the_plain_question_of_the_kind_stands(claim):
    assert _kept(claim, "Which lantern would you leave dark?") == FL.plain_dare("WISH")


def test_never_nothing(setting):
    plain = FL.plain_dare("WISH")
    assert FL.dare_kept([None, None], _paper(), "WISH") == plain
    assert FL.dare_kept([{"claim": "", "ask": ""}], _paper(), "WISH") == plain
    assert FL.dare_kept([{"claim": "Fine.", "ask": "Would you do it?"}], _paper(), "WISH") == plain      # a yes or no question
    assert FL.dare_kept([None], _paper(), "") == FL.plain_dare("OTHER")
    good = {"claim": "Nobody should light a whole town.", "ask": "Which lantern would you leave dark?"}
    assert FL.dare_kept([{"claim": "The mayor's fault.", "ask": "Who?"}, good], _paper(), "WISH") == good      # a lawful one of the writer's wins
    from whatifs import tellkind as TK
    for kind in (*TK.blocks(), "OTHER"):
        assert FL.dare_faults(dict(_paper(), dare=FL.plain_dare(kind)), "long") == [], kind
        assert "you" in FL.plain_dare(kind)["ask"].lower()


@pytest.mark.parametrize("dare, want", [
    ({"claim": "The mayor was right to light the town.", "ask": "Why did the mayor wait?"}, {"claim": "He was right to light the town.", "ask": "Why did he wait?"}),
    ({"claim": "You should thank the mayor for the dark.", "ask": "Which lantern would you leave dark?"}, "plain"),
    (None, "plain"),
])
def test_a_told_painted_film_always_leaves_its_writing_with_a_dare(tmp_path, monkeypatch, setting, dare, want):
    plot = dict(K.PLOT, people=[{"name": "boy", "sex": "he", "want": "to sleep"}, {"name": "mayor", "sex": "he", "want": "light"}])
    plot.pop("dare")
    if dare: plot["dare"] = dare
    monkeypatch.setattr(K, "PLOT", plot)
    _ask, got = K._write(tmp_path, monkeypatch, setting, ep="SCDARE")
    assert got[0]["dare"] == (FL.plain_dare("WISH") if want == "plain" else want)


# ------------------------------------------------------------------ 2. the titles call has a ceiling
class Wire:
    """The wire to the maker: every request's body kept, the reply as planted."""
    def __init__(self, status=200, stop="end_turn", text='{"titles": []}'): self.bodies, self.status, self.stop, self.text = [], status, stop, text
    def __call__(self, body, headers):
        self.bodies.append(json.loads(json.dumps(body)))
        j = {"content": [{"type": "text", "text": self.text}], "stop_reason": self.stop, "usage": {"input_tokens": 100, "output_tokens": 100}, "model": body["model"]}
        return types.SimpleNamespace(status_code=self.status, text="server error", json=lambda: j)


def _live(monkeypatch, setting, **wire):
    w = Wire(**wire)
    monkeypatch.setenv("ANTHROPIC_KEY", "offline-test-key"); monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_post", w)
    monkeypatch.setattr(M, "model", lambda role, *a, **k: f"claude-test-{role}")
    setting("DRIFT_ON", "FALSE")      # the price table's own rows of each family, for any id
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    return w


def _most_inr(body):
    """The highest price of one request by the price table: its input at a token every two letters and at the dearest cache write, its whole room as output."""
    p = M.prices("opus", body["model"]); letters = len(json.dumps([body["system"], body["messages"]]))
    return (letters / 2 * p["in"] * max(p["w5"], p["w1h"], 1) + body["max_tokens"] * p["out"]) / 1e6 * core.S("USD_INR", float)


def test_the_titles_call_can_never_cost_more_than_its_ceiling(monkeypatch, setting):
    w = _live(monkeypatch, setting, text=json.dumps({"titles": [K.T1, K.T2]}))
    got = CI.more_titles("What If You Could Light A Lantern", "You ask and it lights. " * 600, "LANTERN", CW._door, episode="SCCEIL")
    assert got == [K.T1, K.T2] and len(w.bodies) == 1
    body = w.bodies[0]
    assert CI.MORE_TITLES_CEILING_INR == 12.0 and _most_inr(body) <= 12.0, _most_inr(body)
    assert body["max_tokens"] >= 2000      # and there is still room to think
    assert '"effort": "medium"' in json.dumps(body)


@pytest.mark.parametrize("wire", [{"stop": "max_tokens"}, {"status": 500}, {"text": "no json at all"}], ids=["cut", "server", "unreadable"])
def test_a_titles_call_that_fails_is_not_asked_again(monkeypatch, setting, wire):
    w = _live(monkeypatch, setting, **wire)
    assert CI.more_titles("What If You Could Light A Lantern", "A story.", "", CW._door, episode="SCCEIL2") == []
    assert len(w.bodies) == 1, [b["max_tokens"] for b in w.bodies]


def test_a_dearer_price_row_means_less_room_and_none_means_no_request(monkeypatch, setting):
    w = _live(monkeypatch, setting)
    real = M.prices
    monkeypatch.setattr(M, "prices", lambda fam, mid=None: dict(real(fam, mid), out=500.0))
    assert CI.more_titles("What If You Flew", "A story.", "", CW._door, episode="SCCEIL3") == [] and w.bodies == []


def test_the_film_gate_and_the_cost_model_hold_the_ceiling(setting):
    from whatifs import costguard as CG
    line = next(x for x in CG.paid_steps("long") if x["key"] == "more_titles")
    assert line["most_inr"] == CI.MORE_TITLES_CEILING_INR == 12.0 and line["usual_inr"] <= line["most_inr"]


# ------------------------------------------------------------------ 3. our best and worst from the first films on
def _own(n, views, **kw):
    for i, (fid, _v, title, first, left) in enumerate(K.SIX[:n]):
        K._own(fid, views[i], title, first, left, **kw)


def test_three_films_of_300_views_give_a_hint_and_say_it_is_no_law(setting):
    _own(3, (800, 500, 310))
    for who in ("idea", "story"):
        line = LL.ends_line(who)
        assert line.startswith("OF OUR OWN FILMS these were opened most: ") and "Glass Town" in line.split("; these least: ")[0]
        assert "Still few views: a hint, no law." in line and "A rule" not in line and "A lead" not in line


def test_two_films_or_films_under_300_say_nothing(setting):
    _own(3, (800, 500, 299))
    assert LL.ends_line("idea") == "" and LL.ends_line("story") == ""


def test_six_films_of_900_speak_as_before_and_the_900_rule_stays_elsewhere(setting):
    from whatifs import lifetime as LIFE
    K._six()
    line = LL.ends_line("idea")
    assert "A rule: " in line and "hint" not in line
    assert LIFE.STEP_TESTED == 900 and LIFE.judged(899, core.iso(NOW), "long") == "untested"


def test_five_tested_films_and_small_ones_are_a_hint_from_all_that_have_300(setting):
    _own(6, (9000, 8000, 4000, 3500, 1200, 400))
    line = LL.ends_line("idea")
    assert "a hint, no law" in line and "Glass Town" in line and "Won A House" in line.split("; these least: ")[1]

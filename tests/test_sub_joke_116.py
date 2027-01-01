"""Job 116 B: the ask is a joke of the story's own rule and it pays off at the end; a film made from a viewer's comment names who asked; somebody of an earlier film comes back. Offline, made-up stories only."""
import pytest
from whatifs import comicwrite as CW

JOKE = "Subscribe. I already drew you doing it."
ASK = "Subscribe. Draw it yourself."


def test_the_writer_is_asked_for_two_lines_the_joke_and_its_answer():
    t = CW.SUB_ASK
    assert '"sub_joke"' in t and '"sub_ask"' in t and "12 and 40 per cent" in t and "impossible rule" in t and "hero" in t and "answers" in t
    assert "never please, like or share" in t


@pytest.mark.parametrize("joke", ["Please subscribe, the pencil is waiting", "Like and subscribe for the pencil", "Subscribe", "", None, {"a": 1}, ASK])
def test_both_lines_go_through_the_same_bans_and_a_bad_joke_is_simply_not_written(joke):
    assert CW.sub_lines({"sub_joke": joke, "sub_ask": ASK}) == ("", ASK)


def test_a_good_pair_stands_and_either_one_may_be_missing():
    assert CW.sub_lines({"sub_joke": f" {JOKE} ", "sub_ask": ASK}) == (JOKE, ASK)
    assert CW.sub_lines({"sub_joke": JOKE}) == (JOKE, "") and CW.sub_lines({}) == ("", "") and CW.sub_lines(None) == ("", "")


def test_a_mend_that_forgets_the_two_lines_keeps_the_spines_and_asks_nothing_again(monkeypatch):
    calls = []
    monkeypatch.setattr(CW, "ask_read", lambda *a, **k: calls.append(a) or {"title": "t", "scenes": []})
    book = type("B", (), {"get": lambda self, key, purse, fn: fn()})()
    out = CW.mend_step({"title": "t", "scenes": [], "sub_joke": JOKE, "sub_ask": ASK}, ["a note"], None, None, book)
    assert out["sub_joke"] == JOKE and out["sub_ask"] == ASK and len(calls) == 1


from whatifs import paintfilm as PF


def long_film(marks=None, n=10, secs=10, plan_letters=None):
    """A made-up film of n lines of secs seconds each, one shot a line; marks = {line: {mark: value}}."""
    lines = [{"say": f"line {i} of the pencil", "who": "hero", **(marks or {}).get(i, {})} for i in range(n)]
    plans = [{"layers": [], "secs": secs, **({"letters": plan_letters[i]} if plan_letters and i in plan_letters else {})} for i in range(n)]
    return {"paper": {"sub_joke": JOKE, "sub_ask": ASK}, "lines": lines, "painted": {"plans": plans, "shots": [{"t0": i * secs, "t1": (i + 1) * secs} for i in range(n)]}}


def jokes(got):
    fps = got[0]["fps"]
    return [(g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t0"], g["shot_from"] / fps + (g["plan"].get("span") or [0])[0] + q["t1"], q) for g in got for q in g["plan"].get("letters") or [] if q["text"] == JOKE and q.get("ink") == [244, 244, 244]]


def test_the_joke_stands_large_for_a_moment_on_the_first_joke_line_between_12_and_40_per_cent(setting):
    got = PF.segments(long_film({0: {"joke": 2}, 2: {"joke": 3}, 3: {"pay": "pencil"}}))
    (a, b, q), = jokes(got)
    assert a == pytest.approx(30 - PF.SUB_JOKE_S, abs=0.05) and b == pytest.approx(30, abs=0.05) and 20 <= a and b <= 40
    ask = next(x for g in got for x in g["plan"].get("letters") or [] if x["text"] == ASK and x.get("ink") == [244, 244, 244])
    tall = lambda x: x["quad"][3][1] - x["quad"][0][1]; wide = lambda x: x["quad"][1][0] - x["quad"][0][0]
    assert 1.7 <= tall(q) / tall(ask) <= 2.3 and 1.7 <= wide(q) / wide(ask) <= 2.3
    assert sum(g["frames"] for g in got) == sum(g["frames"] for g in PF.segments(long_film()))      # it costs the film no second


@pytest.mark.parametrize("marks", [{0: {"joke": 2}, 5: {"joke": 2}}, {2: {"joke": 2, "climax": True}}, {2: {"joke": 2, "moment": {"word": ""}}}, {2: {"pay": "pencil", "calm": True}}, {2: {"joke": 1, "say": ""}}, {}])
def test_never_before_second_20_nor_after_40_per_cent_nor_over_a_climax_a_big_moment_or_a_silence(marks, setting):
    got = PF.segments(long_film(marks)); assert jokes(got) == []
    assert any(x["text"] == ASK for g in got for x in g["plan"].get("letters") or [])      # the last ask stands as before


def test_a_blocked_first_joke_gives_the_next_one_in_the_window_and_other_letters_block_too(setting):
    (a, _b, _q), = jokes(PF.segments(long_film({2: {"joke": 2, "climax": True}, 3: {"paid_from": "pencil"}})))
    assert a == pytest.approx(40 - PF.SUB_JOKE_S, abs=0.05)
    note = {"text": "A NOTE", "quad": [[.1, .1], [.5, .1], [.5, .2], [.1, .2]], "t0": 0, "t1": 1e9}
    assert jokes(PF.segments(long_film({2: {"more": "the rest"}}, plan_letters={2: [note]}))) == []


def test_the_cells_switch_it_off_and_a_missing_joke_is_simply_not_written(setting):
    setting("SUB_JOKE_ON", "FALSE"); got = PF.segments(long_film({2: {"joke": 2}})); assert jokes(got) == [] and any(x["text"] == ASK for g in got for x in g["plan"].get("letters") or [])
    setting("SUB_JOKE_ON", "TRUE"); s = long_film({2: {"joke": 2}}); s["paper"]["sub_joke"] = "Please like and subscribe"; assert jokes(PF.segments(s)) == []
    setting("SMALL_WRITING_ON", "FALSE"); assert not any(g["plan"].get("letters") for g in PF.segments(long_film({2: {"joke": 2}})))

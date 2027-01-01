"""JOB 125 pB: the dollar's rate read at one place, and pages of six pictures priced, counted and marked as they are bought. No key, no network, Rs 0; every figure invented."""
import pytest

from whatifs import core


# ------------------------------------------------------------------ point 3: USD_INR zero, empty or absurd
@pytest.fixture
def fresh_rate(monkeypatch):
    monkeypatch.setattr(core, "_FX_GOOD", [], raising=False)
    with core._lock: core._logbuf.clear()
    core._SAFETY_SAID.clear()


def _said():
    return [x for x in core._logbuf if x.get("level") == "WARN" and "USD_INR" in str(x.get("message"))]


@pytest.mark.parametrize("bad", ["0", "", "30", "300", "abc", "nan"])
def test_a_bad_dollar_rate_is_read_as_the_last_good_one_with_one_line(fresh_rate, setting, bad):
    setting("USD_INR", "121.5"); assert core.S("USD_INR", float) == 121.5
    setting("USD_INR", bad)
    assert core.S("USD_INR", float) == 121.5 and core.S("USD_INR", float) == 121.5      # every reader, twice
    assert len(_said()) == 1, _said()


@pytest.mark.parametrize("bad", ["0", "", "30", "300"])
def test_a_bad_dollar_rate_with_no_good_one_before_is_the_shipped_figure(fresh_rate, setting, bad):
    setting("USD_INR", bad)
    assert core.S("USD_INR", float) == float(core.DEFAULTS["USD_INR"][0]) and len(_said()) == 1


def test_a_price_read_at_a_bad_rate_is_never_nothing(fresh_rate, setting):
    from whatifs import paintbuy as PB
    setting("USD_INR", "0"); assert PB.sheet_inr() > 0
    setting("USD_INR", "118"); assert core.S("USD_INR", float) == 118.0 and not _said()[1:]      # a good rate is read as it stands


# ------------------------------------------------------------------ point 6: pages of six pictures
@pytest.fixture
def six(setting, monkeypatch):
    from whatifs import paintalive as PA, paintbuy as PB
    for k, v in (("PAINTED_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("PAINT_SHEET_KIND", PB.FINE_KIND), ("PAINT_PAGE", "6"),
                 ("PAINT_PAGE_SAID", "6 yes SC1 2027-01-05"), ("PAINT_LEVEL_FIRST", "xhigh"), ("PICTURE_HALF_PRICE_ON", "TRUE")):
        setting(k, v)
    monkeypatch.setattr(PA, "own_only", lambda: True)


def test_6a_the_most_of_the_pages_is_at_the_dearest_page_of_six(six):
    from whatifs import costguard as CG, paintbuy as PB, paintpage as PG, storyrun as STR
    line = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    dearest = max(PB.sheet_inr({"layout": PG.SIZES[6], "level": "xhigh"}), PB.sheet_inr({"layout": PG.SIZES[6]}))
    assert dearest > PB.sheet_inr()
    assert line["most_inr"] >= (line["n"] + 3) * (dearest + float(STR.look_inr())) - 0.05 and line["most_inr"] >= line["usual_inr"], line      # its pages and three more at most


def test_6b_a_page_of_six_at_half_price_mode_is_counted_whole(six):
    from whatifs import costguard as CG
    whole = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    half = next(x for x in CG.paid_steps("long", half=True) if x["key"] == "painted_sheets")
    assert (half["usual_inr"], half["most_inr"]) == (whole["usual_inr"], whole["most_inr"])


def test_6c_a_page_of_six_in_half_price_mode_is_marked_out_before_its_money_goes(six, monkeypatch, tmp_path):
    from whatifs import sellers as SL
    seen = []
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: seen.append(("buy", kind)))
    SL.picture_later("pic_gpt_wide_6", "six fields of a cat on a roof", "EPX", str(tmp_path / "p.png"), name="p", slot="EPX|sheet|flow_01|0", p={"id": "EPX"}, before_full=lambda: seen.append(("out", "")))
    assert seen == [("out", ""), ("buy", "pic_gpt_wide_6")], seen

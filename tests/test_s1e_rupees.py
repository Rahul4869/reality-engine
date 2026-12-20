"""JOB 30 E4: THE RUPEES HIS CARD REALLY PAYS FOR A DOLLAR. USD_INR is 117: Rs 92.2 on 18 Dec 2026, the card's 3.5% with its GST and a margin
(= 99), times 1.18 for India's GST on a foreign online service. The default of a new Sheet AND, once, his live cell where it still holds 99
(the way T24a's clipprice_upgrade moves a cell: stamped, never twice, one WARN line for any other figure). Never below 113.3. Fake mode."""
import os, re
from whatifs import core, manage as MG, samples as SMP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOOR = 113.3          # 92.2 x 1.0413 x 1.18: the day's rate, the card's 3.5% with the GST on it, India's GST on the service


def _settings(): return {r.get("key"): r.get("value") for r in core.store().rows("Settings")}


def test_a_dollar_is_counted_at_what_his_card_pays():
    v, note = core.DEFAULTS["USD_INR"]
    assert v == "117" and "92.2" in note and "3.5%" in note and "1.18" in note and "GST" in note and "18 Dec" in note, (v, note)
    assert core.DEFAULTS["USDINR_FLIPS_DONE"][0] == "" and MG.USDINR_OLD == 99.0 and MG.USDINR_NEW == "117"


def test_usd_inr_is_never_below_what_the_card_pays():
    assert round(92.2 * 1.0413 * 1.18, 1) == FLOOR
    assert float(core.DEFAULTS["USD_INR"][0]) >= FLOOR and float(MG.USDINR_NEW) >= FLOOR and SMP.USD_INR_FLOOR >= FLOOR      # the default, the move's figure, the sample run's floor
    assert SMP.USD_INR_FLOOR == float(core.DEFAULTS["USD_INR"][0])                                                            # the floor names the default: one figure


def test_no_fallback_counts_a_dollar_under_the_default():
    """Where the code reads the cell with a fallback for a cell that reads 0 (S("USD_INR", float) or <figure>), the figure is the default's."""
    seen = []
    for base, _dirs, files in os.walk(os.path.join(ROOT, "whatifs")):
        for f in files:
            if not f.endswith(".py"): continue
            src = open(os.path.join(base, f), encoding="utf-8").read()
            seen += [(f, float(m)) for m in re.findall(r"""S\(['"]USD_INR['"], float\) or ([0-9.]+)""", src)]
    assert len(seen) >= 10 and all(v == float(core.DEFAULTS["USD_INR"][0]) for _f, v in seen), sorted(set(seen))


def test_the_one_time_move_takes_his_live_cell_from_99_to_117_once(monkeypatch):
    said = []; monkeypatch.setattr(MG, "log", lambda m, *a, **k: said.append((m, a)))
    core.set_setting("USD_INR", "99"); core.set_setting("USDINR_FLIPS_DONE", "")
    assert MG.usdinr_upgrade(core.store()) == ["USD_INR"]
    s = _settings(); stamp = s["USDINR_FLIPS_DONE"]
    assert s["USD_INR"] == "117" and stamp.strip() and core.S("USD_INR", float) == 117.0
    assert not [m for m, a in said if "WARN" in a]
    core.set_setting("USD_INR", "99")                                        # a second call changes nothing: a figure he typed after the move stays
    assert MG.usdinr_upgrade(core.store()) == []
    s = _settings(); assert s["USD_INR"] == "99" and s["USDINR_FLIPS_DONE"] == stamp


def test_a_live_cell_with_another_figure_is_left_and_told_in_one_warn_line(monkeypatch):
    for other in ("104.5", "130", "eighty"):
        said = []; monkeypatch.setattr(MG, "log", lambda m, *a, **k: said.append((m, a)))
        core.set_setting("USD_INR", other); core.set_setting("USDINR_FLIPS_DONE", "")
        assert MG.usdinr_upgrade(core.store()) == []
        s = _settings(); assert s["USD_INR"] == other and s["USDINR_FLIPS_DONE"].strip()
        warn = [m for m, a in said if "WARN" in a]
        assert len(warn) == 1 and "USD_INR" in warn[0] and other in warn[0] and "117" in warn[0], (other, said)


def test_a_cell_already_at_the_new_figure_or_missing_is_stamped_without_a_word(monkeypatch):
    said = []; monkeypatch.setattr(MG, "log", lambda m, *a, **k: said.append((m, a)))
    core.set_setting("USD_INR", "117"); core.set_setting("USDINR_FLIPS_DONE", "")
    assert MG.usdinr_upgrade(core.store()) == [] and _settings()["USD_INR"] == "117" and _settings()["USDINR_FLIPS_DONE"].strip() and said == []


def test_setup_and_the_daily_upgrade_both_run_the_move():
    src = open(os.path.join(ROOT, "whatifs", "manage.py"), encoding="utf-8").read()
    assert src.count("try: usdinr_upgrade(st)") == src.count("try: clipprice_upgrade(st)") == 2      # beside T24a's move, at both of its call sites

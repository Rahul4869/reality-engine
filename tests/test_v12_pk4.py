"""v12 PK4 (what kind of premise grows the channel), U3 patch PK1-PK4 + MS1, row TYPE-PK-B. A premise FAMILY leans a Short's topic only on 10 measured
Shorts in it, only when it beats the median family on engaged share AND subscribers per 1000 views, and only among premises the judges scored within
FAMILY_LEAN_BAND of the best. Every test passes its own clock (T0, shorts2.now_utc patched): no test reads today's date. PK_SHIFT_DAYS moves it."""
import datetime as dt, os
from whatifs import core, shorts2 as SH
from whatifs.org import learning as LRN

UTC = dt.timezone.utc
SHIFT = dt.timedelta(days=int(os.environ.get("PK_SHIFT_DAYS", "0")))
T0 = dt.datetime(2026, 12, 2, 6, 0, tzinfo=UTC) + SHIFT
R1, R2, R3 = "What if rain fell upward?", "What if the sea turned to milk?", "What if night never came?"


def _at(monkeypatch, t): monkeypatch.setattr(SH, "now_utc", lambda: t)


def _fam(name, n, views=1000, engaged=500, subs=10, evidence="measured", bench=True):
    """n Shorts of a premise family on the Ladder (each with a USED bench row that names the family)."""
    for i in range(n):
        p = f"What if {name or 'plain'} thing {i} happened?"
        if bench: core.store().append("Premise_Bench", [{"bench_id": f"U{name}{i}", "premise": p, "status": "USED", "family": name, "combined": 8}])
        core.store().append("Ladder", [{"id": f"SH{name}{i}", "premise": p, "evidence": evidence, "views": views, "engaged": engaged, "subs": subs, "state": "POSTED"}])


def _three():
    _fam("A", 10, engaged=800, subs=20); _fam("B", 10, engaged=300, subs=2); _fam("C", 10, engaged=500, subs=8)      # A beats the median on both, B on neither


def _ready(*rows):
    core.store().append("Premise_Bench", [{"bench_id": f"R{i}", "premise": p, "status": "READY", "family": f, "combined": c, "src": "original", "added": "", "demand_json": "{}"}
                                          for i, (p, f, c) in enumerate(rows, 1)])


def test_pk4_nine_shorts_in_a_family_change_nothing(monkeypatch):
    _at(monkeypatch, T0); _fam("A", 9, engaged=900, subs=50); _fam("B", 10, engaged=300, subs=2); _ready((R1, "B", 9.0), (R2, "A", 8.9))
    assert LRN.family_lean() == []                                                                   # nine is not enough; the other family is alone
    assert SH.pick_topic()["premise"] == R1                                                          # the bench order alone


def test_pk4_ten_measured_shorts_lean_the_order_inside_the_band(monkeypatch):
    _at(monkeypatch, T0); _three(); _ready((R1, "B", 9.0), (R2, "A", 8.8), (R3, "C", 8.6))
    assert LRN.family_lean() == ["A"]
    assert SH.pick_topic()["premise"] == R2                                                          # inside 0.5 of the best: the leaning family goes first


def test_pk4_a_lean_never_lifts_a_premise_outside_the_band(monkeypatch):
    _at(monkeypatch, T0); _three(); _ready((R1, "B", 9.0), (R2, "A", 8.0), (R3, "A", "n/a"))
    assert LRN.family_lean() == ["A"] and SH.pick_topic()["premise"] == R1                         # 1.0 away and an unreadable score both stay where they were


def test_pk4_one_family_alone_is_no_lean(monkeypatch):
    _at(monkeypatch, T0); _fam("A", 12, engaged=900, subs=50); _fam("B", 9, engaged=100, subs=1); _ready((R1, "B", 9.0), (R2, "A", 8.9))
    assert LRN.family_lean() == [] and SH.pick_topic()["premise"] == R1


def test_pk4_unmeasured_and_familyless_rows_do_not_count(monkeypatch):
    _at(monkeypatch, T0)
    _fam("A", 10, engaged=900, subs=50, evidence="partial")                                         # not measured
    _fam("B", 10, engaged=300, subs=2); _fam("C", 10, engaged=500, subs=8)
    _fam("Z", 10, engaged=900, subs=50, bench=False)                                                 # no bench row: no family
    _fam("", 10, engaged=900, subs=50)                                                               # a bench row with no family
    core.store().append("Ladder", [{"id": "SHB-zero", "premise": "What if B thing 0 happened?", "evidence": "measured", "views": 0, "engaged": 0, "subs": 0}])
    g = LRN.family_growth()
    assert set(g) == {"B", "C"} and g["B"]["n"] == 10 and g["C"]["n"] == 10                          # a row with no views is left out too
    assert LRN.family_lean() == ["C"]


def test_pk4_switch_off_is_the_bench_order(monkeypatch, setting):
    _at(monkeypatch, T0); _three(); _ready((R1, "B", 9.0), (R2, "A", 8.8), (R3, "C", 8.6))
    assert SH.pick_topic()["premise"] == R2                                                          # on (the default)
    setting("PREMISE_FAMILY_LEAN_ON", "FALSE")
    assert LRN.family_lean() == [] and SH.pick_topic()["premise"] == R1


def test_pk4_engaged_is_capped_at_views():
    core.store().append("Premise_Bench", [{"bench_id": "X1", "premise": "What if X1?", "status": "USED", "family": "F"}, {"bench_id": "X2", "premise": "What if X2?", "status": "USED", "family": "F"}])
    core.store().append("Ladder", [{"id": "SHX1", "premise": "What if X1?", "evidence": "measured", "views": 1000, "engaged": 5000, "subs": 10},
                                   {"id": "SHX2", "premise": "What if X2?", "evidence": "measured", "views": 1000, "engaged": 500, "subs": 30}])
    g = LRN.family_growth()["F"]
    assert g["n"] == 2 and g["engaged_share"] == 0.75 and g["subs_per_1000"] == 20.0                # (1000 + 500) / 2000, 1000 * 40 / 2000


def test_pk4_the_weekly_line_names_the_family(monkeypatch, setting):
    setting("LEARN_LOOP_ON", "TRUE"); _three()
    assert "Leaning to: A" in LRN.summary(core.store(), T0)
    setting("PREMISE_FAMILY_LEAN_ON", "FALSE")
    assert not any(str(x).startswith("Leaning to") for x in LRN.summary(core.store(), T0))


# ------------------------------------------------------------------ CR-PKMS (scratch): reader TG 5, SF 2
def test_cr_tg5_above_on_one_number_only_is_no_lean():
    _fam("A", 10, engaged=900, subs=1); _fam("B", 10, engaged=300, subs=20); _fam("C", 10, engaged=500, subs=8)
    assert LRN.family_lean() == []


def test_cr_sf2_a_failed_family_read_is_logged(monkeypatch):
    _three()
    def bad(*a, **k): raise ValueError("CR test: a bad cell")
    monkeypatch.setattr(LRN, "_num", bad)
    n = len(core._logbuf); assert LRN.family_lean() == []
    assert any("family lean not read" in x["message"] for x in core._logbuf[n:]), core._logbuf[n:]

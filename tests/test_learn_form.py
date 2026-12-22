"""LEARN A (22 Dec 2026): the running form of the Shorts is not tested by YouTube. Of its FORM_FAIL_N newest public Shorts with a 48-hour step none reached
900 views: the code decides - a second form whose judge is proven (FORM_ALT) gets every second Short; with none, nothing is switched and he is told in ONE
line per ten Shorts. No keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, coldstart as COLD, formats as FMT, notify as NT, shorts2 as SH

NOW = dt.datetime(2027, 1, 30, 6, 0, tzinfo=dt.timezone.utc)
START = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc)
HOUR = dt.timedelta(hours=1)
_n = [0]

@pytest.fixture(autouse=True)
def _world(setting, monkeypatch):
    _n[0] = 0; monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])
    for f in ("S1", "S2", "S3", "A", "B", "C", "D"): setting("SHORT_SHARE_" + f, "100" if f == "D" else "0")
    setting("RESUMED_AT", core.iso(START))

def short(form, views=None, at=None, sid=None, stay=None, **kw):
    """One public Short of `form`; `views` = its public views at 48 hours (None: not read yet), `stay` = (engaged, views) of its first processed days."""
    _n[0] += 1; t = at or START + _n[0] * 24 * HOUR; sid = sid or f"SH{_n[0]:03d}"; st = core.store()
    st.append("Specials", [dict({"ts": core.iso(t), "id": sid, "kind": "short", "format": form, "title": "t", "status": "POSTED", "yt_id": "y" + sid, "made": core.iso(t), "premise": "p " + sid}, **kw)])
    if views is not None: st.append("Lifetime", [{"yt_id": "y" + sid, "video_key": sid, "kind": "short", "published": core.iso(t), "marks": json.dumps({"2": [2.0, views]}), "days": "[]", "covered": 3}])
    if stay: st.append("Analytics", [{"episode_id": sid, "yt_id": "y" + sid, "first_json": json.dumps({"days": 3, "engaged": stay[0], "views": stay[1]})}])
    return sid

def judged(*forms):
    from tests.test_s1d_look import calibrated
    for f in forms: calibrated(f)

def turns(n):
    """The forms of the next n Shorts, each made and not read yet."""
    out = []
    for _ in range(n): out.append(COLD.form_turn("D")); short(out[-1])
    return out

def lines(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("form_fail|")]


# ------------------------------------------------------------------ 1. the number
def test_ten_shorts_under_900_at_48_hours_are_a_form_that_fails():
    for _ in range(9): short("D", 400)
    assert not COLD.form_fail("D")["on"]
    short("D", 899); assert COLD.form_fail("D")["on"]

def test_one_of_the_newest_ten_that_was_tested_is_enough():
    for v in [400] * 9 + [950]: short("D", v)
    assert not COLD.form_fail("D")["on"]
    for _ in range(9): short("D", 100)
    assert not COLD.form_fail("D")["on"]
    short("D", 100); assert COLD.form_fail("D")["on"]                                   # read again at every Short: the 950 is no longer among the newest ten

def test_shorts_public_before_his_resume_and_shorts_not_read_yet_never_count():
    for k in range(10): short("D", 10, at=START - (k + 1) * 24 * HOUR)
    assert not COLD.form_fail("D")["on"]
    for _ in range(9): short("D", 400)
    short("D"); assert not COLD.form_fail("D")["on"]                                    # its 48 hours are not read
    short("A", 5); assert not COLD.form_fail("D")["on"]                                 # another form's Short is not form D's

def test_the_cell_at_0_switches_it_off(setting):
    for _ in range(12): short("D", 4)
    setting("FORM_FAIL_N", "0"); setting("FORM_ALT", "A"); judged("D", "A")
    assert not COLD.form_fail("D")["on"] and COLD.form_turn("D") == "D" and COLD.form_tell(NOW) == "" and not lines()


# ------------------------------------------------------------------ 2. a second form that is proven
def test_a_proven_second_form_gets_every_second_short(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(9): short("D", 400)
    assert COLD.form_turn("D") == "D"
    short("D", 400); assert turns(6) == ["A", "D", "A", "D", "A", "D"]

def test_no_second_form_or_one_whose_judge_is_not_proven_changes_nothing(setting, monkeypatch):
    judged("D")
    for _ in range(12): short("D", 400)
    assert core.DEFAULTS["FORM_ALT"][0] == "" and turns(4) == ["D"] * 4
    setting("FORM_ALT", "A"); assert turns(4) == ["D"] * 4                              # named, not proven: never a form that would make no Short at all
    setting("FORM_ALT", "ZZ"); assert COLD.form_turn("D") == "D"
    judged("A"); setting("FORM_ALT", "A"); assert COLD.form_turn("D") == "A"
    monkeypatch.setattr(SH, "_judged_form", lambda f: "D", raising=False); assert COLD.form_turn("D") == "D"      # the hit path's own guard, where it exists, is asked too

def test_after_ten_of_each_the_form_youtube_tested_more_often_gets_four_of_five(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(10): short("D", 400)
    for k in range(10): short("A", 1000 if k < 3 else 200); short("D", 400)
    assert turns(10) == ["A", "A", "A", "A", "D"] * 2
    for _ in range(10): short("D", 2000)                                                 # ... and the choice turns back: the count is each form's newest ten
    assert turns(5).count("D") == 4

def test_a_tie_goes_to_the_higher_stay_share_and_then_to_the_running_form(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(10): short("A", 400, stay=(60, 100)); short("D", 400, stay=(40, 100))
    assert COLD.form_turn("D") == "A"
    core.store().replace("Analytics", []); assert COLD.form_turn("D") == "D"
    core.store().append("Analytics", [{"episode_id": "SH001", "yt_id": "ySH001", "first_json": json.dumps({"days": 3, "engaged": 29, "views": 29})}])
    assert COLD.form_turn("D") == "D"                                                    # a stay share is read from 30 views on, never under

def test_a_held_short_of_the_second_form_has_had_its_turn(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(10): short("D", 400)
    short("A", None, status="HELD (short gate)", made="", yt_id=""); assert COLD.form_turn("D") == "D"      # else a form that is always held would stop all Shorts

def test_slate_and_follow_up_shorts_are_not_a_turn(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(10): short("D", 400)
    short("A"); short("D", slate="L1"); short("D", sid="BRK1"); assert COLD.form_turn("D") == "D"


# ------------------------------------------------------------------ 3. the Short's own run asks it
class Started(BaseException): pass

@pytest.fixture
def can_start(setting, monkeypatch, tmp_path):
    from tests.test_s1d_look import _png
    from whatifs import launch as LA
    setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); setting("FORM_ALT", "A"); judged("D", "A"); monkeypatch.setattr(LA, "lock_state", lambda: "off")
    core.store().append("Premise_Bench", [{"bench_id": f"B{k}", "premise": f"What if a tornado crossed your road {k}?", "status": "READY", "combined": 9, "added": core.iso(NOW)} for k in range(3)])
    monkeypatch.setattr(SH, "est_inr", lambda fmt, *a, **k: (_ for _ in ()).throw(Started(fmt)))
    from whatifs import premise as PRM; monkeypatch.setattr(PRM, "now_utc", lambda: NOW)
    def go(**kw):
        with pytest.raises(Started) as e: SH.run(force=True, publish=False, now=NOW, **kw)
        return str(e.value)
    return go

def test_the_next_short_is_started_in_the_second_form(can_start):
    for _ in range(10): short("D", 400)
    assert can_start() == "A"
    short("A"); assert can_start() == "D"

def test_a_slate_row_a_winners_follow_up_and_a_forced_form_keep_their_form(can_start, setting, monkeypatch):
    for _ in range(10): short("D", 400)
    monkeypatch.setattr(SH, "order_due", lambda now=None: {"video_key": "SH001", "premise": "What if it rained up?", "format": "D"}); assert can_start() == "D"
    monkeypatch.setattr(SH, "order_due", lambda now=None: {})
    monkeypatch.setattr(SH, "_slate_topic", lambda fmt: {"premise": "x", "origin": "slate", "slate_id": "L1", "first_sentence": "If rain fell up, run."} if fmt == "D" else None); assert can_start() == "D"
    monkeypatch.setattr(SH, "_slate_topic", lambda fmt: None); assert can_start() == "A"
    setting("SHORT_FORMAT_FORCE", "D"); assert can_start() == "D"

def test_a_fault_in_the_count_makes_the_short_as_picked(can_start, monkeypatch):
    for _ in range(10): short("D", 400)
    monkeypatch.setattr(COLD, "form_turn", lambda *a, **k: 1 / 0); assert can_start() == "D"


# ------------------------------------------------------------------ 4. ONE line to him per ten Shorts
def test_he_gets_one_line_per_ten_shorts_and_it_is_plain(setting):
    for _ in range(9): short("D", 400)
    assert COLD.form_tell(NOW) == ""
    tenth = short("D", 400); assert COLD.form_tell(NOW)
    (r,) = lines(); assert r["dedupe_key"] == f"form_fail|{tenth}" and r.get("buttons") in ("", "[]", None) and NT.klass(r["kind"]) == NT.INFORM
    assert "under its mark" in r["text"] and "No second form is proven yet" in r["text"] and "nothing is switched" in r["text"] and "no Short is held" in r["text"]
    core.store().update("Owner_Actions", "id", r["id"], {"status": "EXPIRED"})
    for _ in range(9): short("D", 400); assert COLD.form_tell(NOW) == ""                 # never again before ten more, also when the first row is closed
    short("D", 400); assert COLD.form_tell(NOW) and len(lines()) == 2

def test_with_a_proven_second_form_the_line_says_what_changes(setting):
    setting("FORM_ALT", "A"); judged("D", "A")
    for _ in range(10): short("D", 400)
    COLD.form_tell(NOW); (r,) = lines(); assert "every second Short is made in form A" in r["text"] and "No second form" not in r["text"]

def test_paused_he_is_not_told_and_the_line_waits(setting):
    for _ in range(10): short("D", 400)
    setting("PAUSED", "TRUE"); assert COLD.form_tell(NOW) == "" and not lines()
    setting("PAUSED", "FALSE"); assert COLD.form_tell(NOW) and len(lines()) == 1

def test_the_line_fits_his_phone_whole(setting):
    for alt in ("", "A"):
        ss = NT.sentences(COLD.form_text(10, "D", alt)); assert len(ss) == 3 and all(len(s) <= 160 for s in ss), [len(s) for s in ss]

def test_the_daily_job_tells_it():
    from whatifs import manage as MG
    src = open(MG.__file__, encoding="utf-8").read(); i = src.index("COLD.cold_tell()"); assert "COLD.form_tell()" in src[i:i + 600]

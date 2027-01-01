"""Day-two rescue for drawn long films (whatifs/daytwo.py). Fake mode, no keys, no network."""
import datetime as dt, json, os
import pytest
from whatifs import core

NOW = dt.datetime(2027, 6, 10, 12, 0, tzinfo=dt.timezone.utc)


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    from whatifs import daytwo as DT
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)      # the titles here stand in; the title rules have their own tests (test_k26_named, test_k26_titles)
    setting("DAY_TWO_ON", "TRUE")
    setting("CLICK_RULES_ON", "TRUE")
    setting("LONG_COLD_ON", "TRUE")


def _plant_film(fid, pub, title="What If You Never Slept", yt=None, reach_days=(),
                avg_view_pct=42.0, ret30=68.0, life_days=(), title_b="", swap_step=None,
                line_map=None, hook="", script="", own_test=False, cc_changes=(),
                pkg_tests=()):
    yt = yt or f"yt_{fid}"
    row = {
        "id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED",
        "yt_id": yt, "ts": _iso(pub), "title": title, "sec": 600,
        "premise": "to keep every night awake", "hook": hook, "script": script,
    }
    if line_map is not None:
        row["line_map"] = json.dumps(line_map)
    if ret30 is not None:
        row["stranger"] = json.dumps({"curve": {"7": {"ret30": ret30, "drop15": 3}}})
    core.store().append("Specials", [row])
    for d_off, imp, ctr in reach_days:
        d = (pub.date() + dt.timedelta(days=d_off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|{yt}", "date": d, "video_id": yt, "impressions": imp, "ctr": ctr}])
    if avg_view_pct is not None:
        core.store().append("Analytics", [{"episode_id": fid, "yt_id": yt, "avg_view_pct": avg_view_pct}])
    if life_days:
        core.store().append("Lifetime", [{
            "yt_id": yt, "video_key": fid, "kind": "long", "published": _iso(pub),
            "marks": json.dumps({}), "days": json.dumps(life_days), "covered": len(life_days),
            "best": max(d[1] for d in life_days), "state": "growing",
        }])
    cc = {"vid": yt, "posted": _iso(pub)}
    if title_b:
        cc["title_b"] = title_b
    if swap_step:
        cc["swap"] = swap_step
    if own_test:
        cc["own_test"] = True
        cc["own_test_at"] = _iso(NOW - dt.timedelta(hours=10))
    if cc_changes:
        cc["changes"] = list(cc_changes)
    from whatifs import setplan as SPL
    SPL._row("comicclick", fid, pub, json=json.dumps(cc))
    for pt in pkg_tests:
        core.store().append("Packaging_Tests", [pt])
    return fid, yt


def _fake_media(monkeypatch, has_cover2=True, thumb_ok=True, title_ok=True):
    from whatifs import publish as PUB, setfilm as SF
    calls = {"titles": [], "thumbs": [], "status": []}
    monkeypatch.setattr(PUB, "yt_status", lambda vid: calls["status"].append(vid) or "public")
    monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: calls["titles"].append((vid, t)) or title_ok)
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, p: calls["thumbs"].append((vid, os.path.basename(p))) or thumb_ok)
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, d: (None, None))

    def back(p, wd, *what):
        open(os.path.join(wd, "cover1.jpg"), "wb").write(b"a")
        if has_cover2:
            open(os.path.join(wd, "cover2.jpg"), "wb").write(b"b")
        return {"covers"}

    monkeypatch.setattr(SF, "_back", back)
    return calls


def _dt_row(fid):
    from whatifs import daytwo as DT
    return DT.row(fid)


def _special(fid):
    return next(r for r in core.store().rows("Specials") if str(r.get("id")) == fid)


# ------------------------------------------------------------------ cell and timing
def test_day_two_on_ships_true_and_off_does_nothing(monkeypatch, setting):
    from whatifs import daytwo as DT
    assert core.DEFAULTS["DAY_TWO_ON"][0] == "TRUE"
    calls = _fake_media(monkeypatch)
    _plant_film("F0", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)], title_b="What If Sleep Was Banned")
    setting("DAY_TWO_ON", "FALSE")
    assert DT.read(NOW) == [] and DT.writer_lines() == []
    assert calls["titles"] == [] and calls["thumbs"] == []


# 1 Jan 2027 (the shelf order): ONE change instead of both - door a the title alone, door b the second cover alone; the second step and the wake list have their tests in test_shelf_2jan
def test_timing_two_to_seven_days_and_read_once(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("EARLY", NOW - dt.timedelta(hours=30), reach_days=[(0, 50, 0.01), (1, 40, 0.01)], title_b="What If You Never Rested")
    _plant_film("LATE", NOW - dt.timedelta(hours=170), reach_days=[(0, 50, 0.01), (1, 40, 0.01)], title_b="What If Nights Disappeared")
    _plant_film("OK", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)], title_b="What If You Quit Sleeping")
    got = DT.read(NOW)
    assert [x[0] for x in got] == ["OK"]
    assert len(calls["titles"]) == 1 and calls["thumbs"] == []
    assert DT.read(NOW + dt.timedelta(hours=4)) == []
    assert len(calls["titles"]) == 1


# ------------------------------------------------------------------ three doors
def test_door_a_hardly_shown_under_200_changes_the_title_alone(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("A1", NOW - dt.timedelta(hours=48), title="What If You Froze Time",
                reach_days=[(0, 60, 0.05), (1, 60, 0.05)], title_b="What If Every Clock Stopped For You")
    res = DT.read(NOW)
    assert res == [("A1", "a")]
    assert calls["titles"] == [("yt_A1", "What If Every Clock Stopped For You")]
    assert calls["thumbs"] == []
    rec = _dt_row("A1")
    assert rec["change"]["old_title"] == "What If You Froze Time"
    assert rec["change"]["what"] == "title" and "new_cover" not in rec["change"]
    assert rec["change"]["numbers"]["impressions"] == 120
    assert rec["change"]["at"] == _iso(NOW)
    assert _special("A1")["title"] == "What If Every Clock Stopped For You"


def test_door_a_hardly_shown_under_quarter_of_last_five_median(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    for i in range(5):
        _plant_film(f"P{i}", NOW - dt.timedelta(days=10 + i * 2), reach_days=[(0, 1000, 0.05), (1, 1000, 0.05)])
    _plant_film("A2", NOW - dt.timedelta(hours=48), reach_days=[(0, 150, 0.05), (1, 150, 0.05)],
                title_b="What If Your Shadow Quit")
    assert DT.read(NOW) == [("A2", "a")]
    assert calls["titles"] == [("yt_A2", "What If Your Shadow Quit")]
    assert calls["thumbs"] == []


def test_door_b_not_clicked_under_2_5_pct_changes_the_cover_alone(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("B1", NOW - dt.timedelta(hours=48), reach_days=[(0, 300, 0.02), (1, 300, 0.02)],
                title_b="What If Everyone Heard Your Thoughts")
    assert DT.read(NOW) == [("B1", "b")]
    assert calls["titles"] == []
    assert calls["thumbs"] == [("yt_B1", "cover2.jpg")]


def test_door_b_not_clicked_under_0_6_of_own_median(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    for i in range(5):
        _plant_film(f"Q{i}", NOW - dt.timedelta(days=10 + i * 2), reach_days=[(0, 500, 0.06), (1, 500, 0.06)])
    _plant_film("B2", NOW - dt.timedelta(hours=48), reach_days=[(0, 500, 0.03), (1, 500, 0.03)],
                title_b="What If Gravity Picked You")
    assert DT.read(NOW) == [("B2", "b")]
    assert calls["titles"] == []
    assert calls["thumbs"] == [("yt_B2", "cover2.jpg")]


def test_door_c_left_in_first_30s_makes_no_change(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("C1", NOW - dt.timedelta(hours=48), reach_days=[(0, 600, 0.05), (1, 600, 0.05)],
                ret30=40.0, title_b="What If You Turned Invisible")
    assert DT.read(NOW) == [("C1", "c")]
    assert calls["titles"] == [] and calls["thumbs"] == []
    assert _dt_row("C1")["door"] == "c" and "change" not in _dt_row("C1")


def test_healthy_film_is_not_touched(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("H1", NOW - dt.timedelta(hours=48), reach_days=[(0, 600, 0.05), (1, 600, 0.05)], ret30=70.0)
    assert DT.read(NOW) == [("H1", "ok")]
    assert calls["titles"] == [] and calls["thumbs"] == []


# ------------------------------------------------------------------ writer fallback and atomicity
def test_writer_makes_new_title_from_first_ten_seconds(monkeypatch):
    from whatifs import daytwo as DT, models as M
    calls = _fake_media(monkeypatch)
    asked = []
    def fake_ask(role, system, prompt, **kw):
        asked.append((role, system, prompt))
        return {"title": "What If Your Rent Paid You"}
    monkeypatch.setattr(M, "ask", fake_ask)
    lm = [
        {"start": 0.0, "end": 4.0, "text": "You wake up and your landlord hands you cash."},
        {"start": 5.0, "end": 9.5, "text": "Every bill you get is now upside down."},
        {"start": 12.0, "end": 18.0, "text": "Later at the bus stop nothing matters."},
    ]
    _plant_film("W1", NOW - dt.timedelta(hours=48), title="What If Rent Reversed",
                reach_days=[(0, 50, 0.01), (1, 40, 0.01)], line_map=lm)
    assert DT.read(NOW) == [("W1", "a")]
    assert len(asked) == 1
    assert "landlord hands you cash" in asked[0][2]
    assert "bus stop" not in asked[0][2]
    assert calls["titles"] == [("yt_W1", "What If Your Rent Paid You")]
    assert calls["thumbs"] == []
    assert _dt_row("W1")["change"]["title_source"] == "writer"


def test_no_partial_change_when_cover2_missing_or_thumb_fails(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch, has_cover2=False)
    _plant_film("M1", NOW - dt.timedelta(hours=48), reach_days=[(0, 300, 0.01), (1, 300, 0.01)], title_b="What If Dogs Spoke")
    assert DT.read(NOW) == []
    assert calls["titles"] == [] and calls["thumbs"] == []

    calls2 = _fake_media(monkeypatch, has_cover2=True, thumb_ok=False)
    _plant_film("M2", NOW - dt.timedelta(hours=48), title="Old Title",
                reach_days=[(0, 300, 0.01), (1, 300, 0.01)], title_b="New Title")
    assert DT.read(NOW) == []
    assert calls2["titles"] == [] and _special("M2")["title"] == "Old Title"
    assert "change" not in _dt_row("M2")


# ------------------------------------------------------------------ guards
def test_at_most_one_change_and_24h_cooldowns_and_climbing(monkeypatch):
    from whatifs import daytwo as DT, setplan as SPL
    calls = _fake_media(monkeypatch)
    # 1. climbing: day 1 has 2x day 0
    _plant_film("CL1", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)],
                life_days=[[0, 100, 0, 40, 0, 0], [1, 220, 0, 90, 0, 0]], title_b="What If Climbing")
    assert DT.read(NOW) == []
    # 2. clickrules change within 24h
    _plant_film("CK1", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)],
                cc_changes=[{"at": _iso(NOW - dt.timedelta(hours=12)), "to": "B"}], title_b="What If Click")
    assert DT.read(NOW) == []
    # 3. own test active
    _plant_film("OT1", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)],
                own_test=True, title_b="What If Own Test")
    assert DT.read(NOW) == []
    # 4. packaging test window within 24h
    _plant_film("PT1", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)],
                pkg_tests=[{"episode_id": "PT1", "yt_id": "yt_PT1", "window_start": _iso(NOW - dt.timedelta(hours=10))}],
                title_b="What If Pkg Test")
    assert DT.read(NOW) == []
    # 5. longcold activated within 24h
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"change": "scene_short", "activated": _iso(NOW - dt.timedelta(hours=6))}))
    _plant_film("LC1", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, 0.01), (1, 40, 0.01)], title_b="What If Longcold")
    assert DT.read(NOW) == []
    assert calls["titles"] == [] and calls["thumbs"] == []
    # Clear longcold recent activation (>24h ago) -> LC1 can change now
    SPL._row("longcold", "longcold", NOW, json=json.dumps({"change": "scene_short", "activated": _iso(NOW - dt.timedelta(hours=30))}))
    assert DT.read(NOW) == [("LC1", "a")]
    assert len(calls["titles"]) == 1


# ------------------------------------------------------------------ 48h evaluation and revert
def test_48h_better_writes_result_and_lesson_into_longlearn(monkeypatch):
    from whatifs import daytwo as DT, longlearn as LL
    calls = _fake_media(monkeypatch)
    pub = NOW - dt.timedelta(hours=48)
    _plant_film("EV1", pub, title="What If First Title",
                reach_days=[(0, 50, 0.01), (1, 50, 0.01)], title_b="What If Second Title")
    assert DT.read(NOW) == [("EV1", "a")]
    later = NOW + dt.timedelta(hours=49)
    for d_off in (3, 4):
        d = (pub.date() + dt.timedelta(days=d_off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|yt_EV1", "date": d, "video_id": "yt_EV1", "impressions": 300, "ctr": 0.05}])
    res = DT.read(later)
    assert res == [("EV1", "better")]
    rec = _dt_row("EV1")
    assert rec["result"]["verdict"] == "better" and rec["result"]["reverted"] is False
    assert rec["result"]["numbers"]["impressions"] == 600
    assert len(calls["titles"]) == 1  # not reverted
    assert any("What If Second Title" in l and "better" in l for l in LL.lines())


def test_48h_worse_by_a_third_reverts_once_and_records_lesson(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    pub = NOW - dt.timedelta(hours=48)
    _plant_film("RV1", pub, title="What If Old Pair",
                reach_days=[(0, 600, 0.024), (1, 600, 0.024)], title_b="What If Worse Pair")
    assert DT.read(NOW) == [("RV1", "b")]
    later = NOW + dt.timedelta(hours=49)
    # CTR drops from 0.024 to 0.010 (< 0.024 * 2/3 = 0.016)
    for d_off in (3, 4):
        d = (pub.date() + dt.timedelta(days=d_off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|yt_RV1", "date": d, "video_id": "yt_RV1", "impressions": 500, "ctr": 0.010}])
    assert DT.read(later) == [("RV1", "worse")]
    assert calls["titles"] == []
    assert calls["thumbs"] == [("yt_RV1", "cover2.jpg"), ("yt_RV1", "cover1.jpg")]
    rec = _dt_row("RV1")
    assert rec["result"]["verdict"] == "worse" and rec["result"]["reverted"] is True
    assert _special("RV1")["title"] == "What If Old Pair"
    # Running again never reverts twice
    assert DT.read(later + dt.timedelta(hours=2)) == []
    assert len(calls["thumbs"]) == 2
    assert any("What If Old Pair" in l and "worse" in l for l in DT.writer_lines())


def test_48h_same_does_not_revert(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    pub = NOW - dt.timedelta(hours=48)
    _plant_film("SM1", pub, title="What If Old Same",
                reach_days=[(0, 500, 0.020), (1, 500, 0.020)], title_b="What If New Same")
    assert DT.read(NOW) == [("SM1", "b")]
    later = NOW + dt.timedelta(hours=49)
    # CTR drops slightly from 0.020 to 0.016 (not under 2/3 = 0.0133)
    for d_off in (3, 4):
        d = (pub.date() + dt.timedelta(days=d_off)).isoformat()
        core.store().append("Reach", [{"key": f"{d}|yt_SM1", "date": d, "video_id": "yt_SM1", "impressions": 500, "ctr": 0.016}])
    assert DT.read(later) == [("SM1", "same")]
    assert _dt_row("SM1")["result"]["verdict"] == "same"
    assert len(calls["thumbs"]) == 1 and calls["titles"] == []


# ------------------------------------------------------------------ dead/missing numbers
def test_dead_or_missing_numbers_log_one_line_and_never_stop(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    logged = []
    monkeypatch.setattr(DT, "log", lambda msg, *a, **k: logged.append(msg))
    _plant_film("D2", NOW - dt.timedelta(hours=48), reach_days=[(0, 50, float("nan")), (1, 50, 0.01)], title_b="What If Nan")
    assert DT.read(NOW) == []
    assert calls["titles"] == [] and calls["thumbs"] == []
    assert len(logged) == 1      # job 91 (4): a film with no row at all after 96 hours is no missing number any more - it was shown to nobody


def test_shown_to_nobody_counts_like_under_200(monkeypatch):
    """Job 91 (4): 0 showings, or no row at all after FULL_BY_H hours, is door a - the second title and cover go on; before 96 hours a film with no row waits.
    Job 104 (4): no row counts as nobody only while the Reach reader holds rows of OTHER films for those same days (here a film of another list)."""
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("N0", NOW - dt.timedelta(hours=50), reach_days=[(0, 0, 0.0), (1, 0, 0.0)], title_b="What If Nobody Saw")
    _plant_film("N1", NOW - dt.timedelta(hours=100), reach_days=[], title_b="What If Missing")
    _more("yt_elsewhere", NOW - dt.timedelta(hours=100), (0, 300, 0.02), (1, 300, 0.02))      # the reader read those days: of other films
    _plant_film("N2", NOW - dt.timedelta(hours=60), reach_days=[], title_b="What If Too Soon")
    assert sorted(DT.read(NOW)) == [("N0", "a"), ("N1", "a")]
    assert sorted(calls["titles"]) == [("yt_N0", "What If Nobody Saw"), ("yt_N1", "What If Missing")]
    assert _dt_row("N1")["change"]["numbers"]["impressions"] == 0 and not DT.row("N2")


def test_no_row_is_no_proof_that_nobody_saw_it(monkeypatch):
    """Job 104 (4): a film with no row after FULL_BY_H hours, while the Reach reader holds no row of another film for its days either, may have been seen: it is not touched."""
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch)
    _plant_film("N0", NOW - dt.timedelta(hours=50), reach_days=[(0, 0, 0.0), (1, 0, 0.0)], title_b="What If Nobody Saw")      # rows of another film, on other days
    _plant_film("N1", NOW - dt.timedelta(hours=100), reach_days=[], title_b="What If Missing")
    assert DT.read(NOW) == [("N0", "a")] and calls["titles"] == [("yt_N0", "What If Nobody Saw")] and not DT.row("N1")


# ------------------------------------------------------------------ mended by the reader: late numbers, a day against a day, the other thumbnail rule
def _more(yt, pub, *days):
    for d_off, imp, ctr in days:
        d = (pub.date() + dt.timedelta(days=d_off)).isoformat(); core.store().append("Reach", [{"key": f"{d}|{yt}", "date": d, "video_id": yt, "impressions": imp, "ctr": ctr}])


def test_it_waits_for_the_first_full_day_and_takes_the_first_day_alone_after_four(monkeypatch):
    from whatifs import daytwo as DT
    _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=50)
    _plant_film("LATE1", pub, reach_days=[(0, 50, 0.01)], title_b="What If You Waited")
    assert DT.read(NOW) == [] and not DT.row("LATE1")
    assert DT.read(NOW + dt.timedelta(hours=47)) == [("LATE1", "a")]


def test_a_film_hardly_shown_is_never_called_worse_and_better_is_counted_by_the_day(monkeypatch):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=60)
    for fid, days in (("FALL", [(4, 5, 0.01), (5, 3, 0.01)]), ("RISE", [(4, 90, 0.03), (5, 80, 0.03)]), ("LONGER", [(4, 50, 0.01), (5, 50, 0.01), (6, 50, 0.01), (7, 50, 0.01)])):
        _plant_film(fid, pub, title=f"What If {fid}", reach_days=[(0, 60, 0.01), (1, 40, 0.01)], title_b=f"What If Two {fid}")
    assert sorted(DT.read(NOW)) == [("FALL", "a"), ("LONGER", "a"), ("RISE", "a")]
    for fid, days in (("FALL", [(4, 5, 0.01), (5, 3, 0.01)]), ("RISE", [(4, 90, 0.03), (5, 80, 0.03)]), ("LONGER", [(4, 50, 0.01), (5, 50, 0.01), (6, 50, 0.01), (7, 50, 0.01)])): _more(f"yt_{fid}", pub, *days)
    n = len(calls["titles"]); assert sorted(DT.read(NOW + dt.timedelta(days=6))) == [("FALL", "same"), ("LONGER", "same"), ("RISE", "better")]
    assert len(calls["titles"]) == n


def test_a_click_rate_of_few_showings_waits_and_ends_as_the_same(monkeypatch):
    from whatifs import daytwo as DT
    _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=60)
    _plant_film("FEW", pub, reach_days=[(0, 600, 0.02), (1, 600, 0.02)], title_b="What If Few Saw It")
    assert DT.read(NOW) == [("FEW", "b")]
    _more("yt_FEW", pub, (4, 20, 0.0), (5, 20, 0.0))
    assert DT.read(NOW + dt.timedelta(days=5)) == []
    assert DT.read(NOW + dt.timedelta(days=15)) == [("FEW", "same")]


def test_the_daily_thumbnail_rule_leaves_the_film_alone_afterwards(monkeypatch):
    from whatifs import clickrules as CK, daytwo as DT
    calls = _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=60)
    _plant_film("ONCE", pub, reach_days=[(0, 600, 0.02), (1, 600, 0.02)], title_b="What If Only Once")
    assert DT.read(NOW) == [("ONCE", "b")] and CK.row("ONCE")["swap"]["step"] == "done"
    n = len(calls["thumbs"]); CK.after_posting(NOW + dt.timedelta(hours=1)); assert len(calls["thumbs"]) == n


# ------------------------------------------------------------------ 1 Jan 2027: a film that runs, and a film nobody was shown
def _marks(fid, **marks): core.store().update("Lifetime", "video_key", fid, {"marks": json.dumps({k[1:]: [float(k[1:]), v] for k, v in marks.items()})})


def test_the_cover_of_a_film_that_runs_is_left_alone_though_no_day_doubles_the_one_before(monkeypatch):
    """YouTube shows a hit to everybody: its click rate falls while it climbs, evenly and not by doubling."""
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=60); days = [(0, 900_000, 0.02), (1, 1_400_000, 0.02)]
    _plant_film("HIT", pub, reach_days=days, life_days=[[0, 60_000, 0, 1, 0, 0], [1, 84_000, 0, 1, 0, 0]]); _marks("HIT", _1=60_000, _2=144_000)
    assert DT.read(NOW) == [] and calls["thumbs"] == [] == calls["titles"]
    _plant_film("SMALL", pub, reach_days=[(0, 900, 0.02), (1, 1400, 0.02)], life_days=[[0, 60, 0, 1, 0, 0], [1, 84, 0, 1, 0, 0]]); assert DT.read(NOW) == [("SMALL", "b")] and calls["thumbs"] == [("yt_SMALL", "cover2.jpg")]


@pytest.mark.parametrize("views, verdict", [(144_000, "same"), (900, "worse")], ids=["a film that runs", "a small film"])
def test_a_film_that_took_off_with_its_new_cover_keeps_it(monkeypatch, views, verdict):
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch); _plant_film("C1", NOW - dt.timedelta(hours=60), reach_days=[(0, 900, 0.02), (1, 1400, 0.02)], life_days=[[0, 60, 0, 1, 0, 0]]); assert DT.read(NOW) == [("C1", "b")]
    _more("yt_C1", NOW, (1, 500_000, 0.01), (2, 500_000, 0.01)); _marks("C1", _1=60, _4=views); assert DT.read(NOW + dt.timedelta(days=4)) == [("C1", verdict)]
    assert [c for _v, c in calls["thumbs"]] == ["cover2.jpg"] + ["cover1.jpg"] * (verdict == "worse")


@pytest.mark.parametrize("own", [[(0, 0, 0.0), (1, 0, 0.0)], []], ids=["rows of nothing", "no row at all"])
def test_a_film_nobody_was_shown_gets_another_title(monkeypatch, own):
    """No showing = no click rate: it was logged as missing numbers and stayed as it was, the very film the rule was made for."""
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=100); _plant_film("Z1", pub, reach_days=own, title_b="What If You Were Seen", life_days=[[0, 3, 0, 1, 0, 0]])
    _more("yt_other", pub, (0, 700, 0.05)); assert DT.read(NOW) == ([("Z1", "a")] if own else [])      # the report has not both its days yet
    if not own: _more("yt_other", pub, (1, 700, 0.05)); assert DT.read(NOW) == [("Z1", "a")]
    assert calls["titles"] == [("yt_Z1", "What If You Were Seen")] and calls["thumbs"] == [] and DT.row("Z1")["numbers"]["impressions"] == 0


def test_a_film_people_did_watch_was_not_shown_to_nobody(monkeypatch):
    """No row in the report and hundreds of views: the report is wrong, not the film."""
    from whatifs import daytwo as DT
    calls = _fake_media(monkeypatch); pub = NOW - dt.timedelta(hours=100); _plant_film("Z2", pub, title_b="What If You Were Seen", life_days=[[0, 700, 0, 1, 0, 0]])
    _more("yt_other", pub, (0, 700, 0.05), (1, 700, 0.05)); assert DT.read(NOW) == [] and calls["titles"] == []

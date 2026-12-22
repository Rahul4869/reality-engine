"""REVIEW1 LIST S (the Fable desk, 11 Dec 2026; NOTES/LIVE_AUDIT/REVIEW1_MEND_BRIEF.md): the faults the code review found in how a Short is made.
Each test fails on ec6203f for its case and passes after the mend."""
import datetime as dt
import json
from whatifs import core


def _sp(now, *spec):
    """Specials rows: (id, hours ago, status, made?, premise)."""
    core.store().append("Specials", [{"ts": (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ"), "id": sid, "kind": "short", "status": status,
                                      "made": core.iso(now - dt.timedelta(hours=h)) if made else "", "premise": prem, "file": f"drive:f{sid[-3:]}"}
                                     for sid, h, status, made, prem in spec])


# ------------------------------------------------------------------ S1: a kept follow-up is never paid again and again
def test_s1_a_follow_up_made_and_kept_is_tried_once_more_then_never_paid_again(monkeypatch, setting):
    """Review 1 area 1 no. 1: a follow-up Short made and KEPT left its order open; order_due handed it out again after ORDER_WAIT_H (6 h) until the order
    lapsed (about 16 whole Shorts paid). The 'nothing is paid a third time' guard counted only Shorts held BEFORE they were made. MENDED: a kept try
    counts as a held one - after SHORT_HOLD_RETRIES more tries (1 as shipped) the order is no longer handed out."""
    from whatifs import shorts2 as SH, ladder as LAD
    now = core.now_utc(); setting("SHORT_HOLD_RETRIES", "1")
    q = {"video_key": "SHWIN1", "status": "ORDERED", "plan": f"1 follow-up Short; last try {core.iso(now - dt.timedelta(hours=7))}: made and kept"}
    monkeypatch.setattr(LAD, "open_orders", lambda: [q]); monkeypatch.setattr(SH, "_order_premise", lambda o: "The Moon Stops")
    assert SH.order_due(now) == q                                                                                  # no try yet
    _sp(now, ("BRK209912110001", 20, "HELD (short_stranger)", True, "the moon stops"))
    assert SH.order_due(now) == q                                                                                  # one kept try: tried once more (as a held one is)
    _sp(now, ("BRK209912110002", 8, "FILE_HELD (short_moving)", True, "the moon stops"))
    assert SH.order_due(now) is None                                                                               # two kept tries: nothing is paid a third time
    assert SH.order_due(now + dt.timedelta(hours=30)) is None                                                      # ... ever, not after the next 6 hours either


def test_s1_one_held_and_one_kept_try_also_end_the_order_and_a_posted_one_or_a_crash_does_not_count(monkeypatch, setting):
    from whatifs import shorts2 as SH, ladder as LAD
    now = core.now_utc(); setting("SHORT_HOLD_RETRIES", "1")
    q = {"video_key": "SHWIN2", "status": "ORDERED", "plan": ""}
    monkeypatch.setattr(LAD, "open_orders", lambda: [q]); monkeypatch.setattr(SH, "_order_premise", lambda o: "a sky of glass")
    _sp(now, ("BRK209912110011", 30, "FAILED (boom)", False, "a sky of glass"), ("SH209912110012", 30, "POSTED", True, "another topic"))
    assert SH.order_due(now) == q                                                                                  # a crash says nothing about the topic; another topic's Short is not this order's
    _sp(now, ("BRK209912110013", 20, "HELD (short_open)", False, "a sky of glass"))
    assert SH.order_due(now) == q
    _sp(now, ("BRK209912110014", 10, "HELD (short_look)", True, "a sky of glass"))
    assert SH.order_due(now) is None                                                                               # held once + kept once = two paid tries
    setting("SHORT_HOLD_RETRIES", "2"); assert SH.order_due(now) == q                                              # the cell still decides how many


# ------------------------------------------------------------------ S2: a job cut by its time limit leaves a row, and no picture is bought without the time
class _Cut(BaseException):
    """special.yml's 60-minute limit kills the job: no `except Exception` runs, nothing after it is written."""


def _short_road(monkeypatch, setting):
    from tests.test_v11_shorts import _quiet, _bench
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch); _bench("What if the Moon left tonight?")
    from whatifs import shorts2 as SH
    made = []
    monkeypatch.setattr(SH, "make", lambda *a, **k: made.append(1) or (_ for _ in ()).throw(_Cut()))
    return SH, made


def test_s2_a_job_cut_while_its_short_is_made_leaves_a_making_row_the_cadence_waits_and_it_is_a_crash(monkeypatch, setting):
    """Review 1 area 1 no. 2: no Specials row was written until the Short was finished - a job cut by special.yml's 60-minute limit left no record, the
    tick dispatched again after 50 minutes and paid a whole new Short; the 24 h wait and the stop after 3 never saw it. MENDED: a MAKING row before the
    first paid call; its end is written over it (one row); a MAKING row older than the job's limit is a crash."""
    import pytest
    SH, made = _short_road(monkeypatch, setting); now = core.now_utc(); setting("SHORTS_START_HOUR_IST", "0")
    with pytest.raises(_Cut): SH.run(force=True, now=now)
    rows = [r for r in core.store().rows("Specials") if r.get("kind") == "short"]
    assert made == [1] and len(rows) == 1 and rows[0]["status"] == "MAKING" and not rows[0]["made"], rows             # on record before the paid work, never made
    ok, why = SH.cadence(now + dt.timedelta(minutes=50)); assert not ok and "held or failed" in why, why              # the tick's next look: not due again
    assert not SH._failed(rows[0]) and SH._failed(dict(rows[0], ts=core.iso(now - dt.timedelta(minutes=61))))          # stale = a crash
    later = [dict(rows[0], ts=core.iso(now - dt.timedelta(minutes=61)))]
    monkeypatch.setattr(SH, "_rows", lambda: later); assert "what if the moon left tonight?" not in SH._spent_premises()[0]      # a crash says nothing about the topic


def test_s2_the_end_of_a_short_is_written_over_its_making_row(monkeypatch, setting):
    from whatifs import shorts2 as SH
    from tests.test_v11_shorts import _quiet, _bench
    _quiet(monkeypatch); _bench("What if the Moon left tonight?")
    monkeypatch.setattr(SH, "make", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("clip refused")))
    r = SH.run(force=True, publish=False); assert r["ok"] is False
    rows = [x for x in core.store().rows("Specials") if x.get("kind") == "short"]
    assert len(rows) == 1 and rows[0]["status"].startswith("FAILED (clip refused"), rows                                    # one row: the crash over its MAKING row


def test_s2_a_follow_up_cut_off_waits_order_wait_h_before_it_is_paid_again(monkeypatch, setting):
    import pytest
    from whatifs import ladder as LAD
    SH, made = _short_road(monkeypatch, setting); now = core.now_utc(); st = core.store()
    st.append("Episodes", [{"episode_id": "E7", "premise": "What if the Sun went out?", "title": "The Sun On Trial"}])
    st.append("Breakout_Queue", [{"ts": core.iso(now), "video_key": "E7", "status": "APPROVED", "left": 1}])
    assert SH.order_due(now)["video_key"] == "E7"
    with pytest.raises(_Cut): SH.run(force=True, now=now)
    assert SH.order_due(now + dt.timedelta(minutes=50)) is None and SH.order_due(now + dt.timedelta(hours=7))["video_key"] == "E7"      # was: due again at once
    assert LAD.open_orders()[0]["video_key"] == "E7"


def test_s2_no_picture_is_bought_when_the_job_has_too_little_time_left(monkeypatch, setting):
    import time
    SH, made = _short_road(monkeypatch, setting)
    monkeypatch.setenv("SHORT_T0", str(time.time() - (SH.SHORT_JOB_MIN - SH.MAKE_MIN + 2) * 60))      # the job's first step was long ago: too little time is left
    r = SH.run(force=True, publish=False)
    rows = [x for x in core.store().rows("Specials") if x.get("kind") == "short"]
    assert made == [] and r["ok"] is False and r["skipped"] == "time" and len(rows) == 1 and rows[0]["status"].startswith("FAILED (the job's time ran out"), (r, rows)
    monkeypatch.setenv("SHORT_T0", str(time.time() - 60))
    assert SH.time_left_min() > SH.MAKE_MIN                                                                                  # a fresh job has its time
    monkeypatch.delenv("SHORT_T0"); assert SH.time_left_min() is None                                                     # no job clock (a laptop, the sweep): nothing is stopped


def test_s2_the_job_clock_is_the_first_step_of_the_shorts_job_and_its_limit_is_the_one_the_code_counts():
    import os, yaml
    from whatifs import shorts2 as SH
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    job = yaml.safe_load(open(os.path.join(root, ".github", "workflows", "special.yml"), encoding="utf-8"))["jobs"]["special"]
    assert 'SHORT_T0=$(date +%s)' in job["steps"][0]["run"] and "GITHUB_ENV" in job["steps"][0]["run"]
    assert job["timeout-minutes"] == SH.SHORT_JOB_MIN == SH.MAKING_STALE_MIN and 0 < SH.MAKE_MIN < SH.SHORT_JOB_MIN


# ------------------------------------------------------------------ S3: "Post it" only for a judgement - never a measured fault, never a check that did not run
def _ledger(sid, stage, feature, status):
    from whatifs import release as REL          # DUET 20 (3): a judgement's FAIL carries the judge's own first words (REL.JUDGED_SAYS); a measured fault's does not (pin moved BY DESIGN)
    ev = (dict(REL.JUDGED_SAYS).get(feature, "") if status == "FAIL" else "") + "x"
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": stage, "feature": feature, "status": status, "evidence": ev}])


def test_s3_the_kept_shorts_card_offers_post_it_only_when_a_judgement_kept_the_last_one(monkeypatch, setting):
    """Review 1 area 1 no. 3 by the desk's RULING: the breaker card offered "Post it" for the last kept Short whatever kept it - also a MEASURED
    visible fault (short_type, short_scenes, short_open_move) or a check that never ran - and one tap posted it. MENDED: "Post it" only when every
    check that kept it is a judgement (the stranger, the look bar) that ran and said FAIL; else the card asks nothing and says a new Short is made."""
    from tests.test_mend_11dec import _kept_rows, _rp_on
    from whatifs import shorts2 as SH, specials as SP, notify as NT
    _rp_on(setting); SP.register(); now = core.now_utc(); posted = []
    monkeypatch.setattr(SP, "approve", lambda sid, replace=False, kept=False: posted.append((sid, kept)) or f"posted {sid}")
    cases = (("SH209912120101", "FILE_HELD (short_type)", [("short_file", "short_type", "FAIL")], False),                  # measured: words too small
             ("SH209912120201", "FILE_HELD (short_scenes, short_open_move)", [("short_file", "short_scenes", "FAIL"), ("short_file", "short_open_move", "FAIL")], False),
             ("SH209912120301", "HELD (short_look)", [("short_file", "short_look", "N/A")], False),                           # the look bar could not look
             ("SH209912120401", "HELD (not every gate ran)", [], False),                                                     # a gate that did not run
             ("SH209912120501", "HELD (short_look, short_type)", [("short_file", "short_look", "FAIL"), ("short_file", "short_type", "FAIL")], False),      # a judgement AND a measured fault
             ("SH209912120601", "HELD (short_stranger)", [("short_file", "short_stranger", "FAIL")], True),                  # judgements alone: his eye may overrule them
             ("SH209912120701", "FILE_HELD (short_look, short_stranger)", [("short_file", "short_look", "FAIL"), ("short_file", "short_stranger", "N/A"), ("short_file", "short_stranger", "FAIL")], True))
    for sid, status, ledger, post in cases:
        first = sid[:-1] + "0"
        _kept_rows(now, (first, 30, "HELD (short_stranger)"), (sid, 28, status))
        for stage, f, s in ledger: _ledger(sid, stage, f, s)
        rows = [r for r in SH._rows() if r["id"] in (first, sid)]
        SH._breaker(rows); c = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "shorts_kept" and r.get("episode_id") == sid]
        assert len(c) == 1, (sid, c); btn = [b[0] for b in json.loads(c[0]["buttons"])]
        if post: assert btn == ["Post it", "Keep it"] and "Post it posts that one" in c[0]["text"], c[0]
        else:
            assert btn == [] and not NT.asks(c[0]) and "Post it" not in c[0]["text"], c[0]      # was: Post it on every card
            if "not every gate ran" in status:      # JOINB (W9, 29d0e96 + 366c138, W's words by design): a round that could not run is said as such; no "Nothing for you to do"
                assert "one round of its checks could not run" in c[0]["text"] and "Nothing for you to do." not in c[0]["text"], c[0]
            elif any(s == "N/A" for _st, _f, s in ledger):      # TROUBLES 6: nobody could look, so no fault of the film is named and it is looked at again
                assert "nobody could look" in c[0]["text"] and "looked at again by itself" in c[0]["text"] and "not a matter of taste" not in c[0]["text"], c[0]
            else: assert "not a matter of taste" in c[0]["text"] and "Nothing for you to do." in c[0]["text"], c[0]
        assert SH.judged_only(rows[-1]) is post, sid
        if not post:
            assert ("the next Short is tried after a 72-hour wait." if "not every gate ran" in status else "The next Short is made after a 72-hour wait.") in c[0]["text"], c[0]["text"]
            assert SP._kept_answer(c[0], f"SHORTS KEPT POST {sid}").startswith("kept: it has a fault the pipeline found") and posted == []      # a typed or old tap posts nothing
    SP._kept_answer({}, "SHORTS KEPT POST SH209912120601"); assert posted == [("SH209912120601", True)]                                  # a judgement: his word posts it


# ------------------------------------------------------------------ S4: a kept Short is told and kept even when Drive fails at the hand-over
def test_s4_a_kept_short_is_not_uploaded_twice_and_a_drive_failure_never_makes_it_upload_waiting(monkeypatch, setting):
    """Review 1 area 1 no. 4: keep_short was called without the Drive file the Short already has - the master was uploaded a second time, and when
    Drive failed there the Short became "UPLOAD_WAITING (the hand-over failed)": never told kept, counted as made, a title card for it, a breakout
    order closed as done. MENDED: the file on its record is passed; a Drive failure in keep_short leaves the card without its link, never a raise."""
    from tests.test_v12_owner import _short8, _cards8, _sp_row, _gates8, _SC8
    from whatifs import publish as PUB, contract as CON
    up = []
    def boom(path, name, public=False): up.append(name); raise RuntimeError("Drive is down")
    for sid, rec in (("SH209912120801", {"file": "drive:fKEEP"}), ("SH209912120802", {})):
        SH, SP, sid, posted = _short8(monkeypatch, setting, sid=sid); monkeypatch.setattr(PUB, "drive_upload", boom); up.clear()
        upd = SH._hand_over(dict(rec, id=sid), _SC8, "x.mp4", None, 5, core.now_utc(), gates=_gates8(short_look=(CON.NA, "the look bar could not run")))
        c = _cards8(sid)
        assert upd["status"] == "HELD (short_look)" and _sp_row(sid)["status"] == "HELD (short_look)" and SH._kept(_sp_row(sid)), (sid, upd)      # kept: costs him no Short
        assert len(c) == 1 and c[0]["kind"] == "special_held" and "the look of its pictures" in c[0]["text"], c                                   # he is told it is kept
        if rec: assert up == [] and "https://drive.google.com/file/d/fKEEP/view" in c[0]["text"]                                              # the file it has: never a second upload
        else: assert up == [f"{sid}.mp4"] and "drive.google.com" not in c[0]["text"]                                                          # no file yet: tried once, told without a link
    def down(*a, **k): raise RuntimeError("the Sheet did not answer")
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912120803"); monkeypatch.setattr(SP, "keep_short", down)
    upd = SH._hand_over({"id": sid, "file": "drive:fK3"}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_gates8(short_sound=(CON.FAIL, "no sound in its first frame")))
    assert upd == {"status": "HELD (short_sound)"} and SH._kept(_sp_row(sid)), upd                                                         # any other failure: still kept, never UPLOAD_WAITING


# ------------------------------------------------------------------ S5: the day of a series counts only the parts viewers get
def test_s5_a_kept_part_of_a_series_is_not_a_day_viewers_saw(monkeypatch, setting):
    """Review 1 area 1 no. 5: day_of counted every MADE format-B Short - a kept part (never posted) was a day too: viewers saw Day 1 then Day 3, and
    "yesterday ended on" a part they never saw. MENDED: a part counts when it went out or is on its way out (made and not kept)."""
    from whatifs import shorts2 as SH, shortab as AB
    monkeypatch.setattr(SH, "_earned", lambda r: True); now = core.now_utc(); P = "What if you woke up as a cat?"      # THIRD PR T5: each day earned it (moved BY DESIGN)
    core.store().append("Specials", [
        {"ts": core.iso(now - dt.timedelta(hours=72)), "id": "SH209912120901", "kind": "short", "format": "B", "premise": P, "status": "POSTED", "made": core.iso(), "yt_id": "yt1", "script": "Day one.\nYou find a sunbeam."},
        {"ts": core.iso(now - dt.timedelta(hours=48)), "id": "SH209912120902", "kind": "short", "format": "B", "premise": P, "status": "FILE_HELD (short_type)", "made": core.iso(), "script": "Day two.\nA dog appears."},
        {"ts": core.iso(now - dt.timedelta(hours=40)), "id": "SH209912120903", "kind": "short", "format": "B", "premise": P, "status": "HELD (short_open)", "made": "", "script": "x"}])
    assert AB.day_of(P) == 2                                                                                    # was 3: the kept part counted
    s = SH._series(set()); assert s["series"] == 2 and s["series_of"] == "SH209912120901" and s["yesterday"] == "You find a sunbeam.", s
    core.store().append("Specials", [{"ts": core.iso(now - dt.timedelta(hours=20)), "id": "SH209912120904", "kind": "short", "format": "B", "premise": P, "status": "AWAITING_APPROVAL", "made": core.iso(), "script": "Day two.\nThe dog is friendly."}])
    assert AB.day_of(P) == 3 and SH._series(set())["series_of"] == "SH209912120904"                         # a part on its way out (waits for his Approve) is a day


# ------------------------------------------------------------------ S10: the labels, the verdict stamp and the bar's word fit the picture, as the captions do
def test_s10_a_long_label_verdict_or_bar_word_is_set_smaller_and_a_short_one_keeps_its_size(tmp_path):
    """Review 1 area 1 no. 10: only the captions went through _fit - a long scene label, the verdict stamp (popped to 160%) and the bar's word could
    run off both edges. MENDED: each is fitted to its line at its largest moment (the label's pop at 125%, the stamp's at 160%, the bar at 100%).
    JOIN5 (PR 15, the real Anton: the words under the floor): the sizes come from the measured font; a label or the stamp wraps onto two lines
    rather than shrink under shortab.least_size, its pop gives way to the line; B's one-word bar label stays one line (shrunk only to fit)."""
    import re as _re
    from whatifs import shortab as AB
    W, H = 1080, 1920
    def lines(label, verdict, bar):                            # JOIN5: the label and the verdict (format A) apart from the bar (format B), as the formats make them
        out, ty = {}, {}
        for pl in ({"scenes": [{"start": 0.0, "end": 3.0, "label": ""}, {"start": 3.0, "end": 9.0, "label": label}], "verdict": verdict, "seconds": 9.0, "loop_at": 9.0},
                   {"scenes": [{"start": 0.0, "end": 3.0, "label": ""}, {"start": 3.0, "end": 9.0, "label": "08:30"}], "bar": bar, "seconds": 9.0, "loop_at": 9.0}):
            txt = open(AB.ass({"units": []}, str(tmp_path / "c.ass"), pl, W, H), encoding="utf-8").read(); ty = pl["type"]
            for st in ("Label", "Stamp", "Bar") if "verdict" in pl else ("Bar",): out[st] = [l for l in txt.splitlines() if l.startswith("Dialogue:") and f",{st}," in l]
        return out, ty
    def fs(l):
        m = _re.search(r"\\fs(\d+)", l); return int(m.group(1)) if m else None
    def scale(l):
        m = _re.search(r"\\fscx(\d+)", l); return int(m.group(1)) / 100.0 if m else 1.0
    (big, m), (small, _m) = lines("NINE YEARS LATER", "SEALED FOREVER", "OVERWHELMING"), lines("3 DAYS", "DOOMED", "PANIC")
    lo = AB.least_size(H, m)
    huge, _m = lines("THREE HUNDRED AND SIXTY FIVE DAYS LATER", "COMPLETELY UNSURVIVABLE", "OVERWHELMING")      # JOIN5: past two lines at least_size (or one word past the line): the size that holds them
    for st in ("Label", "Stamp", "Bar"):
        assert huge[st] and len({_re.search(r"\\pos\(\d+,(\d+)\)", l).group(1) for l in huge[st]}) <= 2, huge[st][:3]               # two lines at most ...
        assert all(AB._width(_re.sub(r"\{[^}]*\}", "", l.split(",,", 1)[1].split(",,", 1)[1]), (fs(l) or m["sizes"][st]) * scale(l), W, H, m) <= AB.avail_of(W) for l in huge[st])      # ... never off the frame
    for st, size, peak in (("Label", m["sizes"]["Label"], 1.25), ("Stamp", m["sizes"]["Stamp"], 1.60), ("Bar", m["sizes"]["Bar"], 1.0)):
        assert big[st] and size >= int(H * {"Label": AB.LABEL_FS, "Stamp": AB.STAMP_FS, "Bar": AB.BAR_FS}[st]), (st, big[st][:2])    # never under the designed size
        assert len({fs(l) for l in big[st]}) == 1, big[st][:3]                                                                       # one size for the whole run of a bar
        for l in big[st]:                                                                                                          # was: no size of its own - it ran off the edges
            body = _re.sub(r"\{[^}]*\}", "", l.split(",,", 1)[1].split(",,", 1)[1]); s = fs(l) or size
            whole = AB._width(body, size, W, H, m) <= AB.avail_of(W)            # THE ONE PR (Duet 21A): the font that draws here may fit the bar's word at its own size (Anton: OVERWHELMING does)
            assert (s >= lo if st != "Bar" else (s < size or whole)) and scale(l) <= peak and AB._width(body, s * scale(l), W, H, m) <= AB.avail_of(W), (st, l, lo)              # JOIN5: at its largest moment inside the line, never under least_size
        assert small[st] and all(fs(l) is None for l in small[st]), (st, small[st][:2])                                         # a short one keeps the style's own size
    for st in ("Label", "Stamp"):                                                                                                  # JOIN5: too long for one line at least_size - two lines
        assert len(big[st]) == 2 or AB._width(_re.sub(r"\{[^}]*\}", "", big[st][0].split(",,", 1)[1].split(",,", 1)[1]), lo, W, H, m) <= AB.avail_of(W), big[st]


# ------------------------------------------------------------------ S6: one reading of a scene's time, right for thousands, plurals and the big units
def test_s6_the_time_a_label_names_is_read_right_and_the_voice_reads_it_the_same_way():
    """Review 1 area 1 no. 6: shortab.clock_s read "1,000 years" as 1.0 year (a right ladder then failed "does not climb" after the writing and the
    voice were paid); "hrs", "yrs", "trillion" were not read; shortvoice.clock_s read "milliseconds" as 60 s and "decades" as one day; "6 AM" was no
    clock of the day. MENDED: thousands commas, the missing units, one parser (shortvoice reuses shortab's)."""
    from whatifs import shortab as AB, shortvoice as SV
    Y = 31557600.0
    for label, want in (("1,000 years", 1000 * Y), ("10,000 years", 1e4 * Y), ("1,000,000 years", 1e6 * Y), ("0,3 ms", 0.3 * 0.001), ("1.5 hours", 5400.0),
                        ("3 hrs", 3 * 3600.0), ("5 yrs", 5 * Y), ("2 trillion years", 2e12 * Y), ("40 milliseconds", 0.04), ("3 decades", 3 * 315576000.0),
                        ("2 centuries", 2 * 3155760000.0), ("10 mins", 600.0), ("6 weeks", 6 * 604800.0), ("After 3 days", 3 * 86400.0), ("2 wks", 2 * 604800.0)):
        assert abs(AB.clock_s(label) - want) <= 1e-9 * max(1.0, want), (label, AB.clock_s(label), want)
        assert SV.clock_s(label) == AB.clock_s(label), label                                                    # the voice's levels read the same clock
    for label in ("soon", "6 AM", "Day 2", ""): assert AB.clock_s(label) is None and SV.clock_s(label) is None, label
    ladder = ["10 years", "100 years", "1,000 years", "10,000 years"]; secs = [AB.clock_s(x) for x in ladder]
    assert all(b > a for a, b in zip(secs, secs[1:])), secs                                                       # a right ladder climbs (was: 1,000 years < 100 years)
    assert AB.day_min("6 AM") == 360 and AB.day_min("6am") == 360 and AB.day_min("9 PM") == 21 * 60 and AB.day_min("12 am") == 0 and AB.day_min("07:00") == 420
    assert AB.day_min("6") is None and AB.day_min("13 pm") is None                                                # a bare number or a wrong hour is no clock


# ------------------------------------------------------------------ S12: a crash of the Short's voice direction is on the log, the narration goes on
def test_s12_a_voice_direction_that_crashes_is_logged_and_the_line_is_still_voiced(tmp_path, monkeypatch):
    """Review 1 area 1 no. 11: a crash in the Short's voice direction (unit_hook) was swallowed with no log - the Short went out undirected and
    nobody could know. MENDED: one WARN line names it; the narration goes on undirected (a helper never stops the voice)."""
    from whatifs import voice as VO
    said = []; real = core.log
    monkeypatch.setattr(core, "log", lambda msg, level="INFO", episode=None, public=None: said.append((level, str(msg))) or real(msg, level, episode, public))
    def boom(units): raise ValueError("a beat with no role")
    b = VO.Blend("guide", {"af_heart": 1.0}, gvoice="Pulcherrima", gstyle="")
    vo = VO.narrate("[DIRECTOR] The water is up to your knees now.", b, str(tmp_path / "s12"), seed="S12", speaker_blends={"DIRECTOR": b}, unit_hook=boom)
    assert vo.wav_path and [x for x in said if x[0] == "WARN" and "voice direction" in x[1] and "a beat with no role" in x[1]], said


# ------------------------------------------------------------------ S11: the kept-Shorts card leaves by itself; Post it closes that Short's kept row
def test_s11_the_kept_shorts_card_leaves_with_the_stops_wait_or_when_a_short_is_made_and_post_it_closes_the_kept_row(monkeypatch, setting):
    """Review 1 area 3 no. 1: the kept-Shorts card never left his list (in WAITS: no clock; nothing closed it; each run added one), and after Post it
    the Short's "kept, not posted" row stayed and was wrong. MENDED: out of WAITS, the card's clock is the stop's wait (SHORT_STOP_WAIT_H); a Short
    made after the run closes it; Post it closes that Short's kept row."""
    from tests.test_mend_11dec import _kept_rows, _rp_on
    from whatifs import shorts2 as SH, specials as SP, notify as NT
    _rp_on(setting); SP.register(); now = core.now_utc(); posted = []
    monkeypatch.setattr(SP, "approve", lambda sid, replace=False, kept=False: posted.append(sid) or f"posted {sid}")
    assert "shorts_kept" not in NT.WAITS
    def card(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "shorts_kept"]
    run = ("SH209912121001", "SH209912121002", "SH209912121003")
    _kept_rows(now, (run[0], 30, "HELD (short_stranger)"), (run[1], 29, "FILE_HELD (short_moving)"), (run[2], 28, "HELD (short_stranger)"))
    _ledger(run[2], "short_file", "short_stranger", "FAIL")
    SH.cadence(now); c = card(); assert len(c) == 1, c
    h = (core.parse_iso(c[0]["expires_at"]) - core.parse_iso(c[0]["created"])).total_seconds() / 3600; assert abs(h - 72) < 0.05, h      # was: no clock
    NT.expire_defaults(now=now + dt.timedelta(hours=73)); assert card()[0]["status"] not in ("OPEN", "QUEUED"), card()                # it left his list
    # a second run: its card closes the moment a Short is made after it
    later = now + dt.timedelta(hours=100); run2 = ("SH209912121011", "SH209912121012", "SH209912121013")
    _kept_rows(later, (run2[0], 30, "HELD (short_stranger)"), (run2[1], 29, "HELD (short_stranger)"), (run2[2], 28, "FILE_HELD (short_type)"))
    SH.cadence(later); c2 = [r for r in card() if r["episode_id"] == run2[2]]; assert len(c2) == 1 and c2[0]["status"] in ("OPEN", "QUEUED"), c2
    core.store().append("Specials", [{"ts": core.iso(later - dt.timedelta(hours=1)), "id": "SH209912121020", "kind": "short", "status": "POSTED", "made": core.iso(later), "yt_id": "y20"}])
    SH.cadence(later); c2 = [r for r in card() if r["episode_id"] == run2[2]]; assert c2[0]["status"] == "ANSWERED" and c2[0]["answer"].startswith("done: "), c2
    # Post it on a judged Short: its "kept, not posted" row leaves his list
    SH2, SP2, sid, _ = __import__("tests.test_v12_owner", fromlist=["_short8"])._short8(monkeypatch, setting, sid="SH209912121030")
    monkeypatch.setattr(SP, "approve", lambda s, replace=False, kept=False: posted.append(s) or f"posted {s}")
    core.store().update("Specials", "id", sid, {"status": "HELD (short_stranger)"}); _ledger(sid, "short_file", "short_stranger", "FAIL")
    SP.keep_short(None, sid, "not every check ran and passed (short_stranger)", fid="fk")
    held = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{sid}"]; assert held and held[0]["status"] in ("OPEN", "QUEUED"), held
    SP._kept_answer({}, f"SHORTS KEPT POST {sid}"); held = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{sid}"]
    assert posted[-1] == sid and held[0]["status"] == "ANSWERED", held


# ------------------------------------------------------------------ S7: a pause set while a Short is written stops its paid pictures
def test_s7_a_pause_set_while_the_short_is_written_stops_it_before_any_picture_is_bought(monkeypatch, setting):
    """Review 1 area 1 no. 7: the pause was asked only at the start (due): a pause he set while the script was written still let make() pay for every
    picture and clip. MENDED: paused() is asked again right before make(); nothing more is bought, the Short is on record as stopped."""
    from whatifs import manage as MG
    SH, made = _short_road(monkeypatch, setting); calls = []
    monkeypatch.setattr(MG, "paused", lambda: calls.append(1) or len(calls) > 0)          # the pause is on by the time the pictures would be bought
    r = SH.run(force=True, publish=False)                                                   # force: the start's own question (due) is not asked - as when the pause comes after it
    rows = [x for x in core.store().rows("Specials") if x.get("kind") == "short"]
    assert made == [] and r["ok"] is False and r["skipped"] == "paused" and len(rows) == 1 and rows[0]["status"].startswith("FAILED (the engine was paused"), (r, rows)
    monkeypatch.setattr(MG, "paused", lambda: False)
    import pytest
    with pytest.raises(_Cut): SH.run(force=True, publish=False, now=core.now_utc() + dt.timedelta(minutes=2))      # no pause: the pictures are bought
    assert made == [1]

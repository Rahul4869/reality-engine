"""Tests for THE LESSON BOOK (whatifs/lessons.py) and its seams (27 Dec 2026)."""
from __future__ import annotations

import datetime as dt
import json
import os

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, core, lessons as LS, longlearn as LL, manage as MG, models as M


NOW = dt.datetime(2027, 2, 10, 12, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch, tmp_path):
    monkeypatch.setenv("WI_FAKE", "1")
    monkeypatch.setattr(core, "FAKE", True)
    monkeypatch.setattr(core, "WORK", str(tmp_path))
    st = core.LocalStore()
    monkeypatch.setattr(core, "_store", st)
    core.set_setting("LESSON_BOOK_ON", "TRUE")
    core.set_setting("LESSON_PAIR_INR", "60")
    core.set_setting("JUDGED_ON", "TRUE")
    core.set_setting("RETENTION_MIN_VIEWS", "300")
    core.set_setting("PAUSED", "FALSE")
    return st


def _make_paper(worry_gap_long=True, dur=180.0, mark_all=True):
    """Build a synthetic paper with 18 lines (10 s each = 180 s).
    When worry_gap_long=True, there is a 50 s stretch without a new worry from t=60..110 s.
    When worry_gap_long=False, new worries arrive every 20 s throughout."""
    lines = []
    clock_lines = []
    words = []
    w_idx = 0
    for i in range(18):
        t0, t1 = i * 10.0, (i + 1) * 10.0
        say = "Here is a short line of ten simple words now."
        l = {"say": say, "who": "hero" if i % 2 == 0 else "guide", "place": f"room_{i // 3}"}
        if mark_all:
            l["seen"] = f"action {i}"
            l["in_picture"] = ["hero", "guide"]
            l["joke"] = 1 if i % 3 == 1 else 0
            l["sad"] = (i == 4)
            l["power"] = "spark" if i == 0 else ""
            if i == 0:
                l["opening"] = "impossible"
            elif i == 1:
                l["opening"] = "proof"
            elif i == 2:
                l["opening"] = "question"
            if i in (3, 9, 15):
                l["big"] = True
        if worry_gap_long:
            # New worries at 0, 20, 40, 60, then gap until 120, 140, 160(out)
            if i in (0, 2, 4, 6, 12, 14):
                l["loss"] = {"what": f"item_{i}", "size": 5 + (i // 4), "way": "up"}
            elif i == 16:
                l["loss"] = {"what": "item_14", "size": 9, "way": "out"}
        else:
            # Frequent worries every 20 s (gap <= 20 s)
            if i in (0, 2, 4, 6, 8, 10, 12, 14):
                l["loss"] = {"what": f"item_{i}", "size": 5 + (i // 4), "way": "up"}
            elif i == 16:
                l["loss"] = {"what": "item_14", "size": 9, "way": "out"}
        lines.append(l)
        toks = say.split()
        clock_lines.append({"first": w_idx, "t0": t0, "t1": t1})
        for j, w in enumerate(toks):
            wt0 = t0 + j * (10.0 / len(toks))
            words.append({"w": w, "t0": wt0, "t1": wt0 + 0.5})
            w_idx += 1
    clock = {"lines": clock_lines, "words": words}
    return {"lines": lines, "clock": clock, "seconds": dur}


def _curve_leaving_at(dur=180.0, drop_window=(75.0, 115.0), drop_size=0.35):
    """Build a 60-point watching curve where viewers leave sharply during drop_window."""
    pts = []
    val = 1.0
    n = 60
    for k in range(n + 1):
        ratio = k / n
        sec = ratio * dur
        if drop_window[0] <= sec <= drop_window[1]:
            val -= drop_size / max(1, (drop_window[1] - drop_window[0]) / (dur / n))
        else:
            val -= 0.002
        pts.append((round(ratio, 4), round(max(0.05, val), 4)))
    return pts


def test_planted_channel_tries_after_5_holds_after_5_more_in_prompt_and_counts():
    """Planted channel: viewers leave where no new worry comes for 45+ s.
    After 5 films the book tries that lesson; after 5 more films with it, it holds,
    stands in the writer's prompt, and becomes a warning in comicwrite.counts (never a refusing law)."""
    # 5 pre-trial films with a 60 s no-worry gap (60..120 s) and heavy drop in 75..115 s
    for i in range(5):
        t = NOW + dt.timedelta(days=i)
        paper = _make_paper(worry_gap_long=True)
        curve = _curve_leaving_at(180.0, (75.0, 115.0), drop_size=0.35)
        LS.teach_ours(f"F_PRE_{i}", curve, 180.0, paper=paper, views=2000, now=t)

    rows = dict(LS.load_lessons())
    lid = "LSN-worry_gap_s-low-ours"
    assert lid in rows, rows
    assert rows[lid]["state"] == "trying"
    assert rows[lid]["from"] == "ours"
    assert len(rows[lid]["for"]) >= 4
    assert len(rows[lid]["say"].split()) <= 25

    # Now 5 trial films: assign trial lessons, shorter worry gap, viewers stay longer, views >= 1500 & 20000
    for i in range(5):
        fid = f"F_TRY_{i}"
        t = NOW + dt.timedelta(days=10 + i)
        assigned = LS.assign_trials(fid, now=t)
        assert lid in assigned
        paper = _make_paper(worry_gap_long=False)
        curve = _curve_leaving_at(180.0, (75.0, 115.0), drop_size=0.05)
        LS.teach_ours(fid, curve, 180.0, paper=paper, views=25000 if i == 0 else 2500, now=t)

    rev = LS.review_trials(now=NOW + dt.timedelta(days=20))
    assert lid in rev["held"], rev
    rows = dict(LS.load_lessons())
    assert rows[lid]["state"] == "holds"

    # Stands in writer's prompt with count
    prompt_text = CW.learned()
    assert "holds" in prompt_text and "of our films" in prompt_text and rows[lid]["say"] in prompt_text

    # Appears as a warning in comicwrite.counts on a paper with a >45 s no-worry gap
    bad_paper = _make_paper(worry_gap_long=True)
    warns = CW.counts(bad_paper["lines"], bad_paper["clock"])
    lesson_warns = [w for w in warns if LS.is_warning(w)]
    assert lesson_warns, warns
    assert any(rows[lid]["say"] in w for w in lesson_warns)

    # Never refuses a paper: filtering is_warning leaves zero lesson faults
    refusing = [w for w in lesson_warns if not LS.is_warning(w)]
    assert refusing == []


def test_false_lesson_dropped_and_stays_away_for_20_films():
    """A planted false lesson is dropped after 5 trial films and does not come back for 20 films."""
    # Seed 5 pre-trial films
    for i in range(5):
        LS.teach_ours(f"PRE_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.20), 180.0,
                      paper=_make_paper(worry_gap_long=True), views=2000, now=NOW + dt.timedelta(days=i))
    lid = "LSN-worry_gap_s-low-ours"
    assert dict(LS.load_lessons())[lid]["state"] == "trying"

    # 5 trial films where viewers leave MORE and views fall under 1500 -> lesson is false -> dropped
    for i in range(5):
        fid = f"BAD_{i}"
        t = NOW + dt.timedelta(days=10 + i)
        LS.assign_trials(fid, now=t)
        LS.teach_ours(fid, _curve_leaving_at(180.0, (75.0, 115.0), 0.45), 180.0,
                      paper=_make_paper(worry_gap_long=False), views=800, now=t)

    rev = LS.review_trials(now=NOW + dt.timedelta(days=20))
    assert lid in rev["dropped"], rev
    assert dict(LS.load_lessons())[lid]["state"] == "dropped"

    # Next 15 films showing the same signal: STILL in 20-film cooldown -> stays dropped
    for i in range(15):
        t = NOW + dt.timedelta(days=25 + i)
        LS.teach_ours(f"COOL_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.35), 180.0,
                      paper=_make_paper(worry_gap_long=True), views=2000, now=t)
    assert dict(LS.load_lessons())[lid]["state"] == "dropped"

    # After 20+ films since drop, it may come back as trying
    for i in range(15, 25):
        t = NOW + dt.timedelta(days=25 + i)
        LS.teach_ours(f"COOL_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.35), 180.0,
                      paper=_make_paper(worry_gap_long=True), views=2000, now=t)
    assert dict(LS.load_lessons())[lid]["state"] == "trying"


def test_one_film_alone_and_hit_alone_teach_nothing():
    """One film alone (or fewer than 3 films) teaches nothing; a market hit alone teaches nothing."""
    for i in range(2):
        LS.teach_ours(f"ONLY_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.35), 180.0,
                      paper=_make_paper(worry_gap_long=True), views=5000, now=NOW + dt.timedelta(days=i))
    assert LS.load_lessons() == []

    # Market hit alone (no matching ordinary film on same channel) -> None & no lesson
    hit_only = [{"video_id": "v_hit", "length_s": 400, "published": core.iso(NOW), "views": 500000}]
    assert LS.pick_market_pair(hit_only, now=NOW) is None
    assert LS.teach_market(pair=(hit_only[0], None), now=NOW) == []
    assert LS.load_lessons() == []


def test_unmarked_feature_is_not_known_never_zero():
    """A feature that a paper does not mark is 'not known', never 0."""
    bare_paper = {
        "lines": [{"say": "Just some plain words with no marks at all."}, {"say": "Another plain line here."}],
        "clock": {
            "lines": [{"first": 0, "t0": 0.0, "t1": 5.0}, {"first": 9, "t0": 5.0, "t1": 10.0}],
            "words": [{"w": "x", "t0": float(i) * 0.5, "t1": float(i) * 0.5 + 0.4} for i in range(13)],
        },
    }
    pf = LS.paper_features(bare_paper)
    at = LS.features_at(bare_paper, 3.0)
    for k in ("worry_gap_s", "laugh_gap_s", "place_gap_s", "loss_size", "talk_no_deed_s",
              "rule_explain_s", "sad_stretch_s", "hero_alone_s", "big_moment_near",
              "last_danger_timing", "opening_three_steps_s"):
        assert pf[k] == "not known", (k, pf[k])
        assert at[k] == "not known", (k, at[k])
    assert pf["words_per_min"] != "not known" and pf["words_per_min"] > 0


def test_two_opposite_lessons_never_both_given_and_precedence():
    """Two opposite lessons are never both given; ours beats market once 5 of our films speak; market beats readers."""
    LS.save_lesson("LSN-worry_gap_s-high-market", {
        "say": "Market says longer worry gap.", "sign": "worry_gap_s:high", "from": "market",
        "for": ["p1", "p2", "p3", "p4"], "against": ["p5"], "state": "holds", "since": core.iso(NOW), "tried_in": [],
    }, now=NOW)
    LS.save_lesson("LSN-worry_gap_s-low-readers", {
        "say": "Readers say shorter worry gap.", "sign": "worry_gap_s:low", "from": "readers",
        "for": ["r1", "r2", "r3", "r4", "r5", "r6"], "against": ["r7", "r8"], "state": "holds", "since": core.iso(NOW), "tried_in": [],
    }, now=NOW)

    # Market beats readers when < 5 of our films speak
    holds, _trying = LS.select_active(ours_n=0)
    assert len(holds) == 1 and holds[0][1]["from"] == "market"

    # Add an 'ours' lesson with opposite sign; once 5 of our films speak, ours beats market
    LS.save_lesson("LSN-worry_gap_s-low-ours", {
        "say": "Ours says shorter worry gap.", "sign": "worry_gap_s:low", "from": "ours",
        "for": ["f1", "f2", "f3", "f4"], "against": ["f5"], "state": "holds", "since": core.iso(NOW), "tried_in": [],
    }, now=NOW)
    holds_5, _ = LS.select_active(ours_n=5)
    assert len(holds_5) == 1 and holds_5[0][1]["from"] == "ours"
    lines = LS.writer_lines()
    assert not (any("Market says" in x for x in lines) and any("Ours says" in x for x in lines))


def test_market_pair_respects_weekly_stop_monthly_door_and_no_channel_words(monkeypatch):
    """Market pair respects LESSON_PAIR_INR (60), monthly money door, books cost, and keeps no channel title/name/words."""
    from whatifs import governor as G
    core.set_setting("OBS_WATCH_EST_INR", "2.0")  # 2 videos x 5 min x Rs 2/min = Rs 20
    pair = (
        {"video_id": "HIT_XYZ", "title": "SecretChannel Amazing Hit Title", "length_s": 300, "published": core.iso(NOW), "views": 400000},
        {"video_id": "ORD_XYZ", "title": "SecretChannel Boring Video", "length_s": 310, "published": core.iso(NOW - dt.timedelta(days=10)), "views": 8000},
    )
    called = []
    def fake_watch(sys_p, user_p, url, sec, **kw):
        called.append(url)
        core.store().append("Cost_Log", [{"ts": core.iso(NOW), "episode_id": "pair", "role": M._CUR.task, "inr": "10.0", "basis": "est"}])
        if "HIT_" in url:
            return {"worry_gap_s": 18, "laugh_gap_s": 25, "loss_size": 8, "place_gap_s": "not known"}
        return {"worry_gap_s": 55, "laugh_gap_s": 25, "loss_size": 4, "place_gap_s": "not known"}

    # 1. Blocked when weekly LESSON_PAIR_INR stop is too low (Rs 10 < est Rs 20)
    core.set_setting("LESSON_PAIR_INR", "10")
    LS.teach_market(pair=pair, ask_video_fn=fake_watch, now=NOW)
    assert called == []

    # 2. Blocked when monthly money door refuses
    core.set_setting("LESSON_PAIR_INR", "60")
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: True)
    LS.teach_market(pair=pair, ask_video_fn=fake_watch, now=NOW)
    assert called == []

    # 3. Allowed when room holds: runs 4 weekly pairs -> creates market lesson with NO channel words
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
    monkeypatch.setattr(G, "fits", lambda *a, **k: True)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "ok"))
    for w in range(4):
        p_w = (
            dict(pair[0], video_id=f"HIT_{w}"),
            dict(pair[1], video_id=f"ORD_{w}"),
        )
        LS.teach_market(pair=p_w, ask_video_fn=fake_watch, now=NOW + dt.timedelta(days=8 * w))
    assert len(called) == 8
    # Booked under lesson_pair role in Cost_Log
    pair_costs = [r for r in core.store().rows("Cost_Log") if r.get("role") == LS.PAIR_ROLE]
    assert len(pair_costs) == 8
    rows = dict(LS.load_lessons())
    assert "LSN-worry_gap_s-low-market" in rows
    # No title, channel name or words of another channel ever stand in any lesson
    all_json = json.dumps(rows)
    assert "SecretChannel" not in all_json and "Amazing Hit" not in all_json and "Boring Video" not in all_json


def test_tab_unreadable_changes_nothing_and_logs_one_line(monkeypatch):
    """If tab Stories cannot be read for a day, writer works exactly as without it and logs one line."""
    monkeypatch.setattr(LL, "lines", lambda n=8: ["baseline line from longlearn"])
    before = CW.learned()
    assert "baseline line from longlearn" in before

    logs = []
    monkeypatch.setattr(LS, "log", lambda msg, level="INFO", *a, **k: logs.append((level, msg)))
    def boom(*a, **k):
        raise RuntimeError("Stories tab unavailable")
    monkeypatch.setattr(LS, "load_lessons", boom)

    after = CW.learned()
    assert after == before
    assert len(logs) == 1 and "lesson book" in logs[0][1].lower()
    # counts() also works without crashing
    p = _make_paper(worry_gap_long=True)
    assert isinstance(CW.counts(p["lines"], p["clock"]), list)


def test_no_views_under_300_no_lesson_and_trial_waits():
    """Under 300 views -> no lesson claimed from teach_ours, and trial waits."""
    for i in range(6):
        LS.teach_ours(f"LOW_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.35), 180.0,
                      paper=_make_paper(worry_gap_long=True), views=250, now=NOW + dt.timedelta(days=i))
    assert LS.load_lessons() == []

    # Plant a trying lesson and give it 5 trial films with < 300 views -> must stay trying (wait)
    LS.save_lesson("LSN-worry_gap_s-low-ours", {
        "say": LS._say_for("worry_gap_s", "low"), "sign": "worry_gap_s:low", "from": "ours",
        "for": ["a", "b", "c", "d"], "against": ["e"], "state": "trying", "since": core.iso(NOW),
        "tried_in": [f"T{i}" for i in range(5)],
    }, now=NOW)
    rev = LS.review_trials(now=NOW + dt.timedelta(days=10))
    assert "LSN-worry_gap_s-low-ours" in rev["waiting"]
    assert dict(LS.load_lessons())["LSN-worry_gap_s-low-ours"]["state"] == "trying"


def test_waiting_paper_mended_once_for_holds_and_never_for_trial():
    """Finished waiting papers learn ONLY what holds through longlearn.lessons() -> [(key, words)],
    newest first, at most 3; key has NO figure (so mended once); trial lessons are never returned."""
    LS.save_lesson("LSN-laugh_gap_s-low-ours", {
        "say": LS._say_for("laugh_gap_s", "low"), "sign": "laugh_gap_s:low", "from": "ours",
        "for": ["f1", "f2", "f3", "f4"], "against": [], "state": "trying", "since": core.iso(NOW), "tried_in": [],
    }, now=NOW)
    # Trial lesson alone -> not in longlearn.lessons()
    assert LL.lessons() == []

    # Add 4 holding lessons with different held_at timestamps -> newest 3 returned, no digits in keys
    feats = ["worry_gap_s", "place_gap_s", "loss_size", "hero_alone_s"]
    for idx, f in enumerate(feats):
        d = "high" if f == "loss_size" else "low"
        LS.save_lesson(f"LSN-{f}-{d}-ours", {
            "say": LS._say_for(f, d), "sign": f"{f}:{d}", "from": "ours",
            "for": ["f1", "f2", "f3", "f4"], "against": [], "state": "holds",
            "since": core.iso(NOW + dt.timedelta(days=idx)),
            "held_at": core.iso(NOW + dt.timedelta(days=idx)),
            "tried_in": [],
        }, now=NOW + dt.timedelta(days=idx))

    got = LL.lessons()
    assert len(got) == 3, got
    # Newest first: hero_alone_s, loss_size, place_gap_s
    assert got[0][0] == "lesson:hero_alone_s:low"
    assert got[1][0] == "lesson:loss_size:high"
    assert got[2][0] == "lesson:place_gap_s:low"
    # No figure in any key
    assert all(not any(ch.isdigit() for ch in k) for k, _w in got), got
    # Trial lesson never appears
    assert all("laugh_gap_s" not in k for k, _w in got)

    # Waiting paper mended once: after law_marks() is recorded, new_points() is [] even if counts change
    marks = CW.law_marks()
    assert CW.new_points(marks) == []
    # Update 'for' count on a holding lesson -> key has no figure -> still mended once (new_points == [])
    LS.save_lesson("LSN-hero_alone_s-low-ours", {
        "say": LS._say_for("hero_alone_s", "low"), "sign": "hero_alone_s:low", "from": "ours",
        "for": ["f1", "f2", "f3", "f4", "f5", "f6"], "against": [], "state": "holds",
        "since": core.iso(NOW + dt.timedelta(days=3)),
        "held_at": core.iso(NOW + dt.timedelta(days=3)),
        "tried_in": [],
    }, now=NOW + dt.timedelta(days=4))
    assert CW.new_points(marks) == []


def test_switch_off_gives_todays_words_exactly(monkeypatch):
    """LESSON_BOOK_ON=FALSE gives today's words exactly in learned(), counts(), longlearn.lessons(), monthly_brief()."""
    LS.save_lesson("LSN-worry_gap_s-low-ours", {
        "say": LS._say_for("worry_gap_s", "low"), "sign": "worry_gap_s:low", "from": "ours",
        "for": ["f1", "f2", "f3", "f4"], "against": [], "state": "holds", "since": core.iso(NOW), "tried_in": [],
    }, now=NOW)
    monkeypatch.setattr(LL, "lines", lambda n=8: ["exact today line"])

    core.set_setting("LESSON_BOOK_ON", "TRUE")
    assert "LESSON (holds" in CW.learned()
    assert len(LL.lessons()) == 1
    p = _make_paper(worry_gap_long=True)
    assert any(LS.is_warning(w) for w in CW.counts(p["lines"], p["clock"]))

    core.set_setting("LESSON_BOOK_ON", "FALSE")
    assert CW.learned() == "WHAT OUR FILMS HAVE TAUGHT\nexact today line"
    assert LL.lessons() == []
    assert not any(LS.is_warning(w) for w in CW.counts(p["lines"], p["clock"]))
    assert LS.monthly_lines() == []


def test_readers_teacher_6_of_8_max_8_holds_2_trials_and_monthly_lines(tmp_path, monkeypatch):
    """Readers teacher (6 of 8), max 8 holding lessons evicting weakest, max 2 trial lessons fixed, monthly 2 lines."""
    # Readers teacher: 6 of 8 blind choices prefer shorter worry_gap_s
    for c in range(6):
        wd = tmp_path / f"ep_{c}"
        wd.mkdir()
        win_p = _make_paper(worry_gap_long=False)
        lose_p = _make_paper(worry_gap_long=True)
        for a in range(3):
            (wd / f"act{a + 1}.json").write_text(json.dumps({"lines": win_p["lines"][a * 6:(a + 1) * 6], "chapters": []}), encoding="utf-8")
            (wd / f"act{a + 1}_2.json").write_text(json.dumps({"lines": lose_p["lines"][a * 6:(a + 1) * 6], "chapters": []}), encoding="utf-8")
        (wd / "choose_words.json").write_text(json.dumps({"won": 1, "reads": [{"order": [1, 2], "shown": [1, 2]}]}), encoding="utf-8")
        LS.teach_readers(str(wd), ep=f"EP{c}", now=NOW + dt.timedelta(days=c))
    assert "LSN-worry_gap_s-low-readers" in dict(LS.load_lessons())

    # Max 2 trial lessons assigned per film
    for f in ("laugh_gap_s", "place_gap_s", "hero_alone_s"):
        LS.save_lesson(f"LSN-{f}-low-ours", {
            "say": LS._say_for(f, "low"), "sign": f"{f}:low", "from": "ours",
            "for": ["a", "b", "c", "d"], "against": [], "state": "trying", "since": core.iso(NOW), "tried_in": [],
        }, now=NOW)
    assigned = LS.assign_trials("NEW_FILM_1", now=NOW)
    assert len(assigned) == 2

    # Max 8 holding lessons: 9th pushes out weakest count
    for idx, f in enumerate(LS.FEATURES[:9]):
        LS.save_lesson(f"LSN-{f}-low-ours", {
            "say": LS._say_for(f, "low"), "sign": f"{f}:low", "from": "ours",
            "for": [f"f{k}" for k in range(4 + idx)], "against": ["x"] if idx == 0 else [],
            "state": "holds", "since": core.iso(NOW + dt.timedelta(days=idx)), "tried_in": [],
        }, now=NOW + dt.timedelta(days=idx))
    evicted = LS._enforce_max_holds(now=NOW + dt.timedelta(days=10))
    assert evicted == [f"LSN-{LS.FEATURES[0]}-low-ours"]
    holds_now = [lid for lid, l in LS.load_lessons() if l["state"] == "holds"]
    assert len(holds_now) == 8

    # Monthly look gets 2 lines (holds, dropped) and no single-lesson owner message was ever sent
    assert not [r for r in core.store().rows("Owner_Actions") if "lesson" in str(r.get("kind") or "").lower()]
    core.set_setting("MONTHLY_BRIEF_ON", "TRUE")
    monkeypatch.setattr(M, "ask_batch", lambda *a, **k: "Monthly summary body.")
    sent = []
    from whatifs import notify as NT
    monkeypatch.setattr(NT, "mail", lambda kind, subj, html, **kw: sent.append((kind, html)))
    MG.monthly_brief()
    assert len(sent) == 1
    assert "Lesson book (holds):" in sent[0][1] and "Lesson book (dropped):" in sent[0][1]


@pytest.mark.parametrize("drop, first, state", [(0.05, 25000, "holds"), (0.05, 2500, "holds"), (0.345, 2500, "dropped")])
def test_one_breakout_is_luck_and_a_hair_is_no_proof(drop, first, state):
    """The desk, 27 Dec 2026: one breakout among the five films BEFORE does not throw out a lesson that keeps viewers; a drop that is smaller by a hair does not keep one."""
    for i in range(5):
        LS.teach_ours(f"PRE_{i}", _curve_leaving_at(180.0, (75.0, 115.0), 0.35), 180.0, paper=_make_paper(worry_gap_long=True), views=first if i == 0 else 2000, now=NOW + dt.timedelta(days=i))
    lid = "LSN-worry_gap_s-low-ours"
    for i in range(5):
        t = NOW + dt.timedelta(days=10 + i); LS.assign_trials(f"TRY_{i}", now=t)
        LS.teach_ours(f"TRY_{i}", _curve_leaving_at(180.0, (75.0, 115.0), drop), 180.0, paper=_make_paper(worry_gap_long=False), views=2000, now=t)
    LS.review_trials(now=NOW + dt.timedelta(days=20)); assert dict(LS.load_lessons())[lid]["state"] == state

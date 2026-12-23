"""v12 B8 step 11 - miss 311, the teacher loop: the watching curve (YouTube's 100 points) tied to the script's LINES, their picture and sound.
`learning.teach` writes one Line_Marks row a span once a video (a span never names less than TEACH_MIN_POINTS of the curve; the intro's fall and
the end screen are no line's doing); the 7 d memo names the lost and held lines; `_read_marks` gives H2 one number a VIDEO, never a line."""
import datetime as dt, inspect
import pytest
from whatifs import core
from whatifs.core import store
from whatifs.org import learning as LRN

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _lm(dur, step, shots=None):
    """Lines of `step` seconds from 0 to `dur`: [start, end, i, shot type, sound, text]."""
    n = int(round(dur / step))
    return [[k * step, (k + 1) * step, k, (shots or {}).get(k, "still"), False, f"line {k}"] for k in range(n)]


def _curve(dur, extra=(), base=0.001, n=100):
    """YouTube's curve: n points at ratios 1/n .. 1; viewers fall `base` a second, and `rate` more a second inside each (a, b) of `extra`."""
    def f(sec):
        v = 1.0 - base * sec
        for a, b, r in extra: v -= r * max(0.0, min(sec, b) - a)
        return v
    return [(k / n, f(k / n * dur)) for k in range(1, n + 1)]


def _teach(y="y1", dur=300.0, step=12.0, extra=(), shots=None, n=100):
    return LRN.teach({"episode_id": "E" + y, "yt_id": y}, _curve(dur, extra, n=n), {"duration_sec": dur, "line_map": _lm(dur, step, shots)}, store(), NOW)


def test_a_mark_never_names_less_than_two_points():
    rows = _teach(step=2.0)                                  # 2-second lines on a 300 s video: one point of the curve is 3 s
    assert rows and all(r["end"] - r["start"] >= 2 * 300 / 100.0 - 1e-9 for r in rows), [(r["start"], r["end"]) for r in rows[:5]]
    assert all(len(r["units"].split(",")) == 3 for r in rows[:-1])


def test_the_intro_and_the_end_screen_are_never_marked():
    rows = _teach(extra=((0, 30, 0.02), (285, 300, 0.02)))
    assert rows and all(r["start"] >= 30.0 and r["end"] <= 300 * 0.95 for r in rows), [(r["start"], r["end"]) for r in rows]
    assert not [r for r in rows if r["mark"] == "lost"]      # skipped spans are in no median: nothing else is far over the usual


def test_only_a_span_far_over_the_usual_loss_is_marked_lost():
    rows = _teach(extra=((144, 156, 0.004), (168, 180, 0.0005)))      # 5 times the usual loss; 1.5 times (under TEACH_DROP_X 1.8)
    assert [(r["start"], r["end"], r["x"]) for r in rows if r["mark"] == "lost"] == [(144.0, 156.0, 5.0)]
    assert next(r for r in rows if r["start"] == 168.0)["mark"] == ""


def test_a_thin_curve_makes_no_marks():
    assert _teach(n=40) == [] and store().rows("Line_Marks") == []
    assert LRN.teach({"episode_id": "E1", "yt_id": "y1"}, None, {"duration_sec": 300, "line_map": _lm(300, 12)}, store(), NOW) == []
    assert LRN.teach({"episode_id": "E1", "yt_id": "y1"}, _curve(300), {"duration_sec": 300}, store(), NOW) == []


def test_a_video_is_marked_once():
    first = _teach(); assert first and len(store().rows("Line_Marks")) == len(first)
    assert _teach(extra=((144, 156, 0.004),)) == [] and len(store().rows("Line_Marks")) == len(first)


def test_the_n_of_marks_is_videos_not_lines():
    clips = {k: "kling" for k in range(12, 18)}
    for y in ("y1", "y2"): _teach(y, shots=clips, extra=((144, 216, -0.0005),))      # the animated lines lose half the usual
    store().append("Monitor48", [{"yt_id": "y3", "kind": "short"}]); _teach("y3", shots=clips)      # a Short: another kind, never read with the long videos
    r = LRN.READINGS["marks"]({"ref": "H2", "metric": "loss"}, store(), NOW)
    assert r["n"] == 2 and r["value"] < r["base"], r
    h2 = next(x for x in LRN.seed() if x["id"] == "H2")
    assert (h2["reading"], h2["feature"], h2["metric"], h2["direction"]) == ("marks", "animated", "loss", "down") and "loss" in LRN.METRICS


def test_the_7d_memo_names_the_lost_lines():
    _teach(shots={12: "kling"}, extra=((144, 156, 0.004), (192, 204, -0.001)))
    said = LRN.teach_lines("y1")
    assert said[0] == "lost most at 2:24-2:36 (a moving clip): 'line 12' - 5.0 times this video's usual loss", said
    assert said[1] == "held best at 3:12-3:24 (a still): 'line 16'" and len(said) == 2, said
    assert LRN.teach_lines("nobody") == ["the watching curve was not readable"]
    assert 'teach_lines(y, st) if v["kind"] == "short" or y in pulled else' in inspect.getsource(LRN.windows)


def test_a_shorts_curve_marks_its_lines():
    rows = _teach("s1", dur=45.0, step=3.0)
    assert rows and min(r["start"] for r in rows) == 3.0 and max(r["end"] for r in rows) <= 45 * 0.95, [(r["start"], r["end"]) for r in rows]
    units = [{"i": k, "start": 3.0 * k, "end": 3.0 * (k + 1), "text": f"said {k}"} for k in range(3)]
    assert LRN.line_map(units, [{"type": "kling", "start": 0.0, "end": 6.0}, {"type": "kling", "start": 6.0, "end": 9.0}])[2] == [6.0, 9.0, 2, "kling", False, "said 2"]
    assert LRN.line_map(units, [{"unit": 0, "type": "graphic", "sound": "whoosh"}, {"unit": 1, "type": "still", "sound": "none"}])[:2] == \
        [[0.0, 3.0, 0, "graphic", True, "said 0"], [3.0, 6.0, 1, "still", False, "said 1"]]


def test_a_short_keeps_its_line_map(monkeypatch):
    """R1 111 (i): shorts2 writes the Short's line map where its voice timeline is known - every spoken line, its seconds, the clip under it."""
    import json
    from whatifs import shorts2 as SH, publish as PUB, notify as NT
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr("whatifs.governor.short_clip_s_max", lambda now=None: core.S("SHORT_CLIP_S_MAX", float))      # THIRD PR T9 (M-d, pin moved BY DESIGN): a month not bridged - this month is bridged and its even cut puts a still in (tests/test_third_bridged_short.py)
    store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "status": "READY", "combined": 9}])
    assert SH.run(force=True)["ok"]
    row = next(r for r in store().rows("Specials") if r.get("kind") == "short")
    lm = json.loads(row["line_map"])
    assert lm and all(len(x) == 6 and 0.0 <= x[0] < x[1] <= float(row["sec"]) and x[3] == "kling" and x[5] for x in lm), lm
    assert [x[2] for x in lm] == sorted(x[2] for x in lm)


def test_a_shorts_own_7d_memo_pulls_its_curve_once(monkeypatch):
    """R1 111 (iv): a Short's curve is pulled ONCE, at its own 7 d memo, to the window's last day; a Short with no line map is not pulled and says so."""
    import json
    from whatifs import brain as BR, manage as MG
    from whatifs.core import iso
    from whatifs.org import memos as MEM
    pub = NOW - dt.timedelta(days=10.5)
    for y, lm in (("s7", json.dumps(_lm(45.0, 3.0, {8: "kling"}))), ("s8", "")):
        store().append("Monitor48", [{"yt_id": y, "video_key": "SH-" + y, "kind": "short", "published": iso(pub), "v24": "", "v48": "900", "updated": ""}])      # TINY NUMBERS (23 Dec 2026): films YouTube tested, 900 views and more
        store().append("Specials", [{"id": "SH-" + y, "kind": "short", "sec": "45.0", "line_map": lm}])
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: [{"i": i, "views": 10.0, "engaged": 5.0, "avp": 50.0, "shares": 0, "subs": 1} for i in range(12)])
    monkeypatch.setattr(LRN, "_usual", lambda *a, **k: (1000.0, 6))
    calls = []
    def pull(y, t, dur=None, end=None):
        calls.append((y, dur, (end - t).days)); return {"views": 350, "curve": _curve(45.0, ((24, 27, 0.02),))}      # TINY NUMBERS: a line is marked from 300 views on
    monkeypatch.setattr(MG, "_analytics", pull)
    LRN.windows(now=NOW)
    memo = {m["links"]["key"]: m for m in MEM.rows() if m["type"] == "performance_memo" and "key" in (m.get("links") or {})}
    assert calls == [("s7", 45.0, 7)], calls
    assert memo["perf|s7|7d"]["body"]["changes"][1].startswith("lost most at 0:24-0:27 (a moving clip): 'line 8'"), memo["perf|s7|7d"]["body"]["changes"]
    assert memo["perf|s8|7d"]["body"]["changes"][1:] == ["the watching curve was not readable"]
    assert {r["episode_id"] for r in store().rows("Line_Marks")} == {"SH-s7"}
    LRN.windows(now=NOW + dt.timedelta(days=1))
    assert calls == [("s7", 45.0, 7)]


def test_the_line_map_gives_way_before_draw_json_passes_its_cell():
    """RULINGS_U2m 1: draw_json is one Sheet cell (core._cell cuts it at 49,000 characters): over DRAW_JSON_MAX_CHARS the line map's words give way -
    to 24 characters, then none - never a line, its seconds, its picture or its sound."""
    import json
    from whatifs import episode as EP
    lm = [[float(k), float(k + 1), k, "still", False, "w" * 40] for k in range(400)]
    size = lambda d: len(json.dumps(d, ensure_ascii=False))
    a = {"pad": "x" * 15000, "line_map": [list(r) for r in lm]}
    assert size(a) > 45000 >= size({"pad": "x" * 15000, "line_map": [r[:5] + ["w" * 24] for r in lm]}), size(a)
    LRN.fit_line_map(a)
    assert size(a) <= 45000 and len(a["line_map"]) == 400 and [r[:5] for r in a["line_map"]] == [r[:5] for r in lm], size(a)
    assert all(len(r[5]) <= 24 for r in a["line_map"]) and a["line_map"][0][5] == "w" * 24 and a["pad"] == "x" * 15000
    b = {"pad": "x", "line_map": [list(r) for r in lm[:10]]}
    assert LRN.fit_line_map(b) == {"pad": "x", "line_map": lm[:10]}
    c = {"pad": "x" * 44000, "line_map": [list(r) for r in lm]}
    assert LRN.fit_line_map(c)["line_map"] == [] and c["pad"] == "x" * 44000
    assert 'd["line_map"] = LRN11.line_map(units, shots); LRN11.fit_line_map(d)' in inspect.getsource(EP)


def test_a_clip_that_gave_up_is_marked_a_still():
    """RULINGS_U2m 2: the map names what the viewer SAW - a living or kling shot whose clip was never delivered is a still on screen; a delivered
    living clip is animated (H2 counts it). `_finish` rewrites the map before the upload."""
    from whatifs import episode as EP
    units = [{"i": k, "start": 3.0 * k, "end": 3.0 * (k + 1), "text": f"said {k}"} for k in range(3)]
    shots = [{"unit": 0, "type": "living"}, {"unit": 1, "type": "kling"}, {"unit": 2, "type": "still"}]
    d = {"line_map": LRN.line_map(units, shots)}
    assert [r[3] for r in LRN.shown(d, shots, {1: "c.mp4"})["line_map"]] == ["still", "kling", "still"], d
    d = {"line_map": LRN.line_map(units, shots)}
    assert [r[3] for r in LRN.shown(d, shots, {0: "a.mp4", 1: "c.mp4"})["line_map"]] == ["living", "kling", "still"] and "living" in LRN.ANIMATED
    src = inspect.getsource(EP._finish)
    assert 'LRN11.fit_line_map(LRN11.shown(S_["d"], S_.get("shots"), files.get("clips")))' in src
    assert src.index("LRN11.shown(") < src.index('ORG.work("D9", "publish"')


def _long(y, age):
    from whatifs.core import iso
    store().append("Monitor48", [{"yt_id": y, "video_key": f"ep-{y}", "kind": "long", "published": iso(NOW - dt.timedelta(days=age)), "v24": "", "v48": 500, "updated": ""}])


def _rows7(n, views=10.0):
    return [{"i": i, "views": views, "engaged": views / 2, "avp": 50.0, "shares": 0, "subs": 1} for i in range(n)]


def _perf7():
    from whatifs.org import memos as MEM
    return [m for m in MEM.rows() if m["type"] == "performance_memo"]


def test_a_long_videos_7d_memo_waits_for_its_curve(monkeypatch):
    """RULINGS_U2m 3 as re-ruled by RULINGS_U3e 7: a long video's 7 d memo waits for learn's one pull of its curve until day 16, then is written
    saying the curve was not pulled in time."""
    from whatifs import brain as BR
    from whatifs.core import iso
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows7(20))
    _long("L1", 10.5); _long("L2", 17.0)
    key = lambda m: (m.get("links") or {}).get("key")
    LRN.windows(now=NOW)
    assert "perf|L1|7d" not in {key(m) for m in _perf7()}                                     # leg 1: no row in tab Analytics: it waits
    m2 = next(m for m in _perf7() if key(m) == "perf|L2|7d")                                    # the wait ended at day 16 (U3e 7): age 17 is written
    assert any("was not pulled in time" in c for c in m2["body"]["changes"])
    store().append("Analytics", [{"episode_id": "ep-L1", "yt_id": "L1", "pulled": iso(NOW), "views": 99999, "avg_view_pct": 41.0, "ret30": 55.0}])
    _teach("L1", shots={12: "kling"}, extra=((144, 156, 0.004), (192, 204, -0.001)))
    LRN.windows(now=NOW)
    m1 = next(m for m in _perf7() if key(m) == "perf|L1|7d")                                    # leg 2: learn has read it: the memo names the lost lines
    assert any(c.startswith("lost most at") for c in m1["body"]["changes"])
    _long("L3", 19.5); LRN.windows(now=NOW)
    assert any("was not pulled in time" in c for m in _perf7() if key(m) == "perf|L3|7d" for c in m["body"]["changes"])           # leg 3


def test_the_check_notes_a_waiting_memo_and_fails_a_lost_one(monkeypatch):
    """RULINGS_U3e 7: learning_due counts a waiting memo as a NOTE, never a problem; a memo still unwritten past the wait's end plus 3 days is one."""
    from whatifs import brain as BR
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: _rows7(20))
    _long("W1", 14.0)
    p, s = LRN.issues(store(), NOW)
    assert not [x for x in p if "ep-W1" in x] and any("ep-W1 waits for learn's one pull" in n for n in s["notes"]), (p, s["notes"])
    _long("W2", 19.5)
    p, s = LRN.issues(store(), NOW); assert "the 7d memo of ep-W2 was not written" in p, p


def test_a_shorts_clip_that_fails_leaves_no_made_short(monkeypatch, tmp_path):
    """RULINGS_U3e 8 (U2m 2 (d)): `make` has no "gave up -> still" path - a clip that fails raises, the Short is not made, so its planned line map is the
    shown one. If a later change gives `make` a still fallback, the map must be rewritten after delivery by U2m 2's `shown` rule."""
    import os, subprocess
    from tests.test_v12_short import SH, SEAT, MD, good
    n = [0]
    def flaky(image_url, image_path, prompt, path, episode, hero=False, **k):
        n[0] += 1
        if n[0] == 2: raise RuntimeError("the clip gave up")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=5", "-pix_fmt", "yuv420p", path], check=True)
        return path
    monkeypatch.setattr(MD, "animate", flaky); sc = good("S1"); wd = str(tmp_path / "s"); os.makedirs(wd)
    # MOVED BY JOB 34 END (E4: a dollar is Rs 117): at the seed limit the month is bridged and this Short buys ONE clip, so the second (failing) call was
    # never made and nothing raised. The test's own Sheet carries the cells after his one tap (Rs 10,710): the Short buys its three clips, as it did at Rs 99.
    core.set_setting("MONTH_CAP_OVERRIDES", core.now_utc().strftime("%Y-%m") + "=10710")
    v = SH.voice(sc, "SHL1", wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], "S1"), sc, "S1")
    with pytest.raises(RuntimeError, match="the clip gave up"): SH.make(sc, v, pl, "SHL1", wd)
    assert n[0] == 2 and not [r for r in store().rows("Specials") if r.get("line_map")]


def test_a_short_with_no_line_map_is_not_taught_and_says_so(monkeypatch):
    """RUL-MU2fix 16: a Short that cannot be taught leaves a WARN line, never a silent []."""
    from whatifs.core import iso
    store().append("Specials", [{"id": "SH-s9", "kind": "short", "sec": "45.0", "line_map": "[]"}])
    seen = []; monkeypatch.setattr(LRN, "log", lambda m, *a, **k: seen.append(m))
    v = {"yt_id": "s9", "video_key": "SH-s9", "published": iso(NOW - dt.timedelta(days=10))}
    assert LRN._short_teach(v, 7, store(), NOW) == [] and any("not taught" in m for m in seen), seen


def test_a_clip_is_found_by_its_shot_not_its_unit():
    """RUL-MU2fix 17: clips are keyed by the SHOT's place in the plan; a unit-keyed shown() fails both halves."""
    units = [{"i": 0, "start": 0.0, "end": 5.0, "text": "line 0"}, {"i": 1, "start": 5.0, "end": 10.0, "text": "line 1"}]
    shots = [{"unit": 1, "type": "living"}, {"unit": 0, "type": "still"}]
    d = {"line_map": LRN.line_map(units, shots)}
    assert LRN.shown(d, shots, {0: "a.mp4"})["line_map"][1][3] == "living"
    d = {"line_map": LRN.line_map(units, shots)}
    assert LRN.shown(d, shots, {1: "x.mp4"})["line_map"][1][3] == "still"


def test_a_map_that_cannot_be_corrected_is_left_out_of_the_stored_draw():
    """RUL-MU2fix 22 (source pin; the behavioural cases of item 23 are NEEDS RULING): no map is better than a map of pictures nobody saw."""
    from whatifs import episode as EPI22
    src = inspect.getsource(EPI22._finish)
    assert 'the map is left out", "WARN")' in src and 'dict(S_.get("d") or {}, line_map=[])' in src and 'line map not cleared' in src

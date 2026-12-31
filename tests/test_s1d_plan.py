"""STAGE 1 D6 - THE SHOT PLAN of a form-D Short (whatifs/shortab.py: plan, paced, pace_report, explains): the plan's shots are held, before any
picture is paid, to the code numbers the film judge reads on the finished file (the design's section 5.1, as the plan of stage 1 gives them); at
least one shot in four explains what is said; a clip is planned in its kind's own seconds; and on the made file every planned scene has its cut
while the cuts between the views of one scene are no new scene. Fake mode, no keys, no network."""
import json, os, statistics, pytest
from tests.test_format_c import script
from tests.test_s1d_look import SC
from whatifs import contract as CON, formats as FMT, looks as LK, sellers as SL, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

# THE 5.1 CODE NUMBERS, as a fixture (READ: DUET/STAGE1/PLAN.md, task D6 and the film judge's gate table J2): the median shot, the longest shot, the
# first change, the last shot, the changes per 10 s in every third of the film; "about 36 shots in 60 s" is what that median gives
N51 = {"median_s": (1.3, 1.9), "longest_s": 6.7, "first_s": 2.8, "last_s": 4.1, "third_per_10s": 3.5, "explain": 0.25}
ABOUT_36 = (60 / N51["median_s"][1], 60 / N51["median_s"][0])      # 31.6 to 46.2 shots in 60 s: the count a median shot of 1.3 to 1.9 s gives


def _plan(sc, ep, tmp_path, setting):
    """The plan of a form-D script as run() makes it: the offline voice, shortab.plan, the seat's repairs. Returns (plan, units)."""
    setting("SHORT_SIGHTS_ON", "TRUE"); wd = str(tmp_path / ep); os.makedirs(wd, exist_ok=True)
    with FMT.short_using("D"):
        v = SH.voice(sc, ep, wd); return SEAT.shape(SH.plan(sc, v["timeline"], "D"), sc, "D"), v["timeline"]["units"]

def _numbers(pl):
    """The film judge's own arithmetic (filmjudge.measures), on the plan's shots instead of the file's cuts - typed here apart from the code under test."""
    dur = float(pl["seconds"]); cuts = [float(s["start"]) for s in pl["shots"][1:]]; edges = [0.0] + cuts + [dur]; L = [b - a for a, b in zip(edges, edges[1:])]
    third = dur / 3.0
    return {"shots": len(L), "per_60s": len(L) * 60.0 / dur, "median_s": statistics.median(L), "longest_s": max(L), "first_s": cuts[0], "last_s": L[-1],
            "thirds": [10.0 * sum(1 for c in cuts if i * third <= c < (i + 1) * third) / third for i in range(3)]}

def _scripts():
    return [("hand", SC)] + [(f"writer{k}", script("D", p)) for k, p in enumerate(("What if a tiger moved into your house?", "What if a rock hung over your street?"))]


def test_a_d_plan_meets_the_5_1_code_numbers(tmp_path, setting):
    assert FMT.pace("D") == N51                                                                        # the form's pace: the numbers of the design's table, typed here apart from the code (E2: the code reads the film judge's table and keeps no copy)
    for name, sc in _scripts():
        pl, units = _plan(sc, "SHD6" + name.upper(), tmp_path, setting); n = _numbers(pl); r = AB.pace_report(pl, "D")
        assert N51["median_s"][0] <= n["median_s"] <= N51["median_s"][1], (name, n)
        assert n["longest_s"] <= N51["longest_s"] and n["first_s"] <= N51["first_s"] and n["last_s"] <= N51["last_s"] and min(n["thirds"]) >= N51["third_per_10s"], (name, n)
        assert ABOUT_36[0] <= n["per_60s"] <= ABOUT_36[1], (name, n)                                    # about 36 shots in 60 s
        assert r["problems"] == [] and r["shots"] == n["shots"], (name, r)                              # the code's own measure says the same
        assert (r["median_s"], r["longest_s"], r["first_s"], r["last_s"]) == tuple(round(n[k], 2) for k in ("median_s", "longest_s", "first_s", "last_s")), (name, r, n)
        assert SEAT.shape_report(sc, "D", units, pl)["problems"] == [], name                            # ... and the short gate's shape check passes it
    # the pace is the form's OWN: the cell that paces A, B and C (0 = one view a scene) does not reach form D
    wd = str(tmp_path / "SHD6CELL"); os.makedirs(wd)
    with FMT.short_using("D"):
        tl = SH.voice(SC, "SHD6CELL", wd)["timeline"]; base = [(s["start"], s["end"]) for s in SH.plan(SC, tl, "D")["shots"]]
        setting("SHORT_VIEW_S", "0"); assert [(s["start"], s["end"]) for s in SH.plan(SC, tl, "D")["shots"]] == base and len(base) > 2 * len(SC["beats"])
    # VIOLATED: the same Short with one shot a scene (its views taken out) - the measure names the pace, and the short gate holds it before any paid call
    pl, units = _plan(SC, "SHD6SLOW", tmp_path, setting)
    slow = dict(pl, shots=[dict(s, i=k) for k, s in enumerate(dict(x, end=x.get("scene_at", x["start"]) + x.get("scene_s", x["end"] - x["start"])) for x in pl["shots"] if not x.get("part"))])
    bad = AB.pace_report(slow, "D")
    assert bad["median_s"] > N51["median_s"][1] and any("the median shot" in p and "1.3 to 1.9 s" in p for p in bad["problems"]), bad
    st, ev = CON.p_short_shape({"short": {"script": SC, "format": "D", "units": units, "plan": slow}})
    assert st == CON.FAIL and "the median shot" in ev, (st, ev)
    assert CON.p_short_shape({"short": {"script": SC, "format": "D", "units": units, "plan": pl}})[0] == CON.PASS
    # a form without a pace of its own is not measured by it
    assert "na" in AB.pace_report(pl, "A")


def test_a_quarter_of_shots_explain(tmp_path, setting):
    for name, sc in _scripts():
        pl, units = _plan(sc, "SHD6E" + name.upper(), tmp_path, setting); told = [s for s in pl["shots"] if s.get("src") != "loop"]
        share = sum(1 for s in told if AB.explains(s)) / len(told); r = AB.pace_report(pl, "D")
        assert share >= N51["explain"] and r["explain"] == round(share, 2) and r["problems"] == [], (name, share, r)
    # what code can recognise as explaining: the picture names a thing its own line names, or it shows the thing alone (no person in it)
    assert AB.explains({"picture": "a silver car on the shoulder of a highway", "said": "A car is only a box that the wind can lift.", "figure": True})
    assert AB.explains({"picture": "dust rolling over an empty road", "said": "The wind is faster than a car.", "figure": False})
    assert not AB.explains({"picture": "the man standing at a window", "said": "The wind is faster than a car.", "figure": True})
    # VIOLATED: pictures of the man that show nothing their lines name, in more than three shots of four - held at the short gate with the words the writer mends from
    dull = json.loads(json.dumps(SC))
    for b in dull["beats"][1:]: b.pop("figure", None); b["picture"] = "the man standing at a window, a tornado far away"
    for b, line in zip(dull["beats"][1:], ("Fifty seconds are left on the clock.", "Forty seconds are left on the clock.", "Thirty seconds are left now.", "Twenty five seconds are left now.", "Twenty seconds are left on the clock.", "Fifteen seconds are left now.",
                                           "Twelve seconds are left on the clock.", "Ten seconds are left now.", "Five seconds are left on the clock.", "Three seconds are left now.", "At zero you are the one who stayed low.")): b["line"] = line
    pl, units = _plan(dull, "SHD6DULL", tmp_path, setting); r = AB.pace_report(pl, "D")
    assert r["explain"] < N51["explain"] and any("explain" in p and "one shot in four" in p for p in r["problems"]), r
    st, ev = CON.p_short_shape({"short": {"script": dull, "format": "D", "units": units, "plan": pl}})
    assert st == CON.FAIL and "one shot in four" in ev, (st, ev)


def test_a_d_clip_is_planned_in_its_kinds_own_seconds(tmp_path, setting):
    from whatifs import governor as G
    for kind in ("clip_heygen_768_5s", "clip_h3max_768_3s"):
        setting("SHORT_CLIP_KIND", kind); secs = float(SL.SECONDS[kind]); pl, _u = _plan(SC, "SHD6K" + kind[5:9].upper(), tmp_path, setting)
        paid = [s for s in pl["shots"] if s.get("type") == "kling" and s.get("src") == "picture"]
        assert paid and paid[0]["i"] == 0 and all(float(s["buy"]) == secs for s in paid), (kind, [(s["i"], s["buy"]) for s in paid])      # the kind's seconds, never the clip market's
        assert len(paid) <= LK.clip_count() and len(paid) * secs <= G.short_clip_s_max() + 1e-6, (kind, len(paid))                      # the clips the estimate counts (D2), inside the month's clip seconds
        for s in paid:
            scene = float(s.get("scene_s") or (s["end"] - s["start"]))
            assert s["slow"] == round(max(1.0, scene / secs), 4), (kind, s)
            if s["i"]: assert scene <= secs * SEAT.STRETCH_MAX + 1e-6, (kind, s)      # after the first scene a clip is planned only where it covers its scene
        assert AB.pace_report(pl, "D")["problems"] == [], kind


def test_the_joins_reach_the_scene_count(tmp_path, setting, monkeypatch):
    pl, _units = _plan(SC, "SHD6JOIN", tmp_path, setting); scenes = pl["scenes"]; lo, hi = FMT.SHORTS["D"]["scenes"]
    assert len(scenes) == len(SC["beats"]) and lo <= len(scenes) <= hi and len(pl["shots"]) > 2 * len(scenes)      # every scene of the script, cut into views
    every = [float(s["start"]) for s in pl["shots"][1:]]                                                           # the made file cuts at every view (and at the loop)
    def cuts(found): monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(c, 0.3) if strength else c for c in found if c < until])
    cuts(every); r = AB.scenes_report("x.mp4", pl, "D")
    assert r["found"] == r["planned"] == len(scenes) and r["problems"] == [] and r["missing"] == [] and r["extra"] == [], r      # the joins reach the scene count; a view's cut is no new scene
    gone = float(scenes[5]["start"]); cuts([c for c in every if abs(c - gone) > 1e-6]); r = AB.scenes_report("x.mp4", pl, "D")
    assert any(f"scene 6 (planned at {gone:g} s) is missing" in p for p in r["problems"]), r                         # a planned scene with no cut is missing (job 26's T1), on form D too

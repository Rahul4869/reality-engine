"""COUNTED ON 23 FILMS, 27 DEC 2026: the seven counted numbers (places, crowds, touch/big,
hushes, first sound, endings, no made-up feeling). Each test has a small paper that broke the
old rule and is fine now, and one that breaks the new rule. Made-up papers only, offline."""
import copy

import numpy as np
import pytest

from whatifs import comicwrite as CW, filmlaws as FL, stagesound as SO, stagewrite as ST, stagerows as SR, wholelook as WL
from tests.test_comicwrite import good
from tests.test_stagewrite import SPINE as ST_SPINE, plain as st_plain, quietly as st_quietly
from tests.test_wholelook_27dec import film as wl_film


def _cw_place_faults(lines, spine=None):
    return [f for f in CW.counts(lines, CW.estimate(lines), spine=spine) if "one place" in f or "places in the film" in f]


def _fl_place_faults(paper):
    f = FL._Film(paper, "long")
    return FL._place(f)


def _wl_place_faults(script, clock):
    return [f for f in WL.faults(script, clock) if "one place" in f]


# ------------------------------------------------------------------ 1. PLACES
def test_1_places_one_95s_fault_no_ceiling_and_the_one_place_spine_is_free():
    assert CW.PLACE_MOST_S == FL.PLACE_MOST_S == WL.FLOORS["PLACE_MOST_S"] == 95.0
    assert not hasattr(CW, "PLACES_MOST") and "PLACE_FIRST_S" not in WL.FLOORS and "PLACE_LATER_S" not in WL.FLOORS
    law = CW.law()
    assert "move on by about 50 s" in law and "12 to 20 places in a film of ten minutes" in law
    assert '"one_place": true' in CW.SPINE and "one_place_why" in CW.SPINE
    ls = good()
    for i in range(35, 50):
        ls[i]["place"] = "place5"          # about 64 s in one place: comicwrite's old 35 s and wholelook's old 45/60 s faulted it
    assert _cw_place_faults(ls) == [] and _fl_place_faults(FL.named(ls)) == []
    ls2 = good()
    for i in range(30, 75):
        ls2[i]["place"] = "attic"          # about 193 s: over the counted 95 s
    assert _cw_place_faults(ls2) and _fl_place_faults(FL.named(ls2))
    assert _cw_place_faults(ls2, spine={"one_place": True, "one_place_why": "the lift never opens"}) == []
    assert _fl_place_faults(dict(FL.named(ls2), one_place=True)) == []
    ls3 = good()
    for i, l in enumerate(ls3):
        l["place"] = f"p{i // 4}"          # 38 places: over the old ceiling of 12, no fault now
    assert _cw_place_faults(ls3) == []
    s, c = wl_film()
    for r in s["rows"][:30]:
        r.update(place="kitchen", set="kitchen")     # 60 s in the first place: wholelook faulted it at 45 s, fine at 95 s
    assert _wl_place_faults(s, c) == []
    for r in s["rows"][:60]:
        r.update(place="kitchen", set="kitchen")     # 120 s: over 95 s
    assert _wl_place_faults(s, c)
    s2, c2 = wl_film()
    for r in s2["rows"][:60]:
        r.update(place="lift", set="kitchen")
    s2["paper"] = dict(s2["paper"], one_place=True, one_place_why="the lift never opens")
    assert _wl_place_faults(s2, c2) == []


# ------------------------------------------------------------------ 2. CROWDS
def _crowd_rows():
    from tests.test_stagecrowd_26dec import row
    rows = []
    for k in range(8):      # one scene of 8 shots, every one with the writer's crowd
        rows.append(row("street", line=0, crowd=[{"n": 5, "deed": "clap"}]))
    for k in range(12):     # another scene of 12 with none
        rows.append(row("kitchen", line=0))
    return rows


def test_2_crowds_at_most_a_quarter_of_the_shots_and_the_earliest_of_the_fullest_scene_go():
    assert not hasattr(SR, "CROWD_SCENES")
    assert "at most a quarter of the film's shots" in ST.shots_system({"hero", "nina"})
    rows = _crowd_rows()
    got = ST.few_crowds(rows)
    crowd_at = [i for i, r in enumerate(got) if r.get("crowd")]
    assert crowd_at == [3, 4, 5, 6, 7]      # 8 of 20 over a quarter (5): the earliest 3 of the fullest scene lose theirs
    from tests.test_stagecrowd_26dec import row
    rows2 = [row("street", line=0, crowd=[{"n": 5, "deed": "clap"}]) if k < 2 else row("street", line=0) for k in range(7)]
    rows2 += [row("kitchen", line=0, crowd=[{"n": 5, "deed": "clap"}]) if k < 2 else row("kitchen", line=0) for k in range(7)]
    rows2 += [row("office", line=0, crowd=[{"n": 5, "deed": "clap"}]) if k < 1 else row("office", line=0) for k in range(6)]
    assert [i for i, r in enumerate(ST.few_crowds(rows2)) if r.get("crowd")] == [0, 1, 7, 8, 14]      # crowds in three scenes but only 5 of 20 shots: the old two-scenes rule cut the first scene, the counted rule keeps all
    s, c = wl_film()
    for r in s["rows"]:
        r.pop("crowd", None)
        for p in r.get("who") or []:
            if p["action"] == "comfort":
                p["action"] = "write"
    assert not any("no crowd" in f for f in WL.faults(s, c))      # CROWD_GAP_S is told, never a fault
    assert "120" in WL.told_text(s, c)


# ------------------------------------------------------------------ 3. TOUCH and BIG DEEDS
def test_3_touch_and_big_are_told_never_faults_and_empty_now_faults_only_over_45_and_20():
    assert WL.FLOORS["EMPTY_SHARE"] == 45.0 and WL.FLOORS["EMPTY_GAP_S"] == 20.0
    assert "somebody DOES something in most pictures, quick and clear, but no hand moves only to be busy" in ST.shots_system({"hero", "nina"})
    s, c = wl_film()
    for i, r in enumerate(s["rows"]):
        if i % 5 == 0 and r.get("who"):
            r["who"][0]["action"] = "write"          # big deeds almost gone (old fault)
        for p in r.get("who") or []:
            if p["action"] == "comfort":
                p["action"] = "write"                # no touch at all (old fault)
    got = WL.faults(s, c)
    assert not any("big deed" in f or "touches anybody" in f for f in got), got
    told = WL.told_text(s, c)
    assert "60" in told and "25" in told            # the touch and big numbers are told as numbers
    s, c = wl_film()
    rows = [r for r in s["rows"] if r.get("who")]
    for k, r in enumerate(rows):
        if k % 10 < 3:                               # 30 per cent empty in short stretches: the old 18 per cent faulted it, the counted 45 does not
            for p in r["who"]:
                p["action"] = "talk"
    assert not any("nobody does anything in" in f or "nobody does anything for" in f for f in WL.faults(s, c))
    for k, r in enumerate(rows):
        if k % 10 < 6:                               # 60 per cent empty: over 45
            for p in r["who"]:
                p["action"] = "talk"
    assert any("per cent of the film, over 45 per cent" in f for f in WL.faults(s, c))
    s, c = wl_film()
    for r in s["rows"][20:28]:
        for p in r.get("who") or []:
            p["action"] = "idle"                     # 16 s empty: the old 4 s faulted it
    assert not any("nobody does anything for" in f for f in WL.faults(s, c))
    for r in s["rows"][28:33]:
        for p in r.get("who") or []:
            p["action"] = "idle"                     # 26 s at a stretch: over 20
    assert any("over 20 s" in f for f in WL.faults(s, c))


# ------------------------------------------------------------------ 4. HUSHES
def test_4_hushes_one_deep_the_rest_breath_longer_ones_shortened_never_refused():
    assert SO.HUSH_DB == 24.0 and SO.BREATH_DB == 15.0
    assert FL.DEEP_OUT_S == (1.2, 2.5) and FL.BREATH_OUT_S == (0.5, 0.9)
    m_breath = {"line": 0, "word": 0, "at": 0.0, "build": [], "out_from": -3.0, "out_to": 0.0, "hit_sound": "gong", "face_from": 0.2, "face_to": 1.0}
    m_deep = dict(m_breath, line=1, out_from=-3.0, hit_sound="bell")
    clock = {"words": [{"w": "a", "t0": 8.0, "t1": 8.5}, {"w": "b", "t0": 20.0, "t1": 20.5}], "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}]}
    at = [(SO.lands(m_breath, clock), m_breath), (SO.lands(m_deep, clock), m_deep)]
    g = SO.hush(at, 30 * SO_SS_SR())
    db = lambda t: 20 * np.log10(g[int(t * SO_SS_SR())] + 1e-12)
    assert db(19.0) == pytest.approx(-24, abs=0.2)          # the deep one (the last moment, no climb named): 24 dB, shortened to 2.5 s before its hit
    assert db(17.4) == pytest.approx(0, abs=0.2)            # before the shortened window: no hush (the written 3 s was shortened by code)
    assert db(7.6) == pytest.approx(-15, abs=0.2)           # the breath: 15 dB, shortened to its 0.9 s before the hit
    assert db(6.9) == pytest.approx(0, abs=0.2)
    room = SO.hush(at, 30 * SO_SS_SR(), room=True)
    assert 20 * np.log10(room[int(7.6 * SO_SS_SR())] + 1e-12) == pytest.approx(-9, abs=0.2)      # the room stays 6 dB up from the breath (15 - 6)
    gs = SO.hush(at, 30 * SO_SS_SR(), short=True)
    assert 20 * np.log10(gs[int(19.2 * SO_SS_SR())] + 1e-12) == pytest.approx(-24, abs=0.2)
    assert 20 * np.log10(gs[int(18.7 * SO_SS_SR())] + 1e-12) == pytest.approx(0, abs=0.2)        # a Short's deep one is at most 1.2 s
    ls = good()
    none = [f for f in FL.faults(FL.named(ls), "long") if "moment" in f]
    assert none == []
    ls[70]["moment"] = dict(ls[70]["moment"], out_from=0.0, out_to=3.0)      # 3 s: the old law faulted over 3 s and under 1.2 s; shortened by code now, never refused
    ls[70]["hold"] = 3.0
    assert not any("out_from to out_to must last" in f for f in FL.faults(FL.named(ls), "long"))
    ls[70]["moment"] = dict(ls[70]["moment"], out_from=0.0, out_to=1.0)
    assert not any("out_from to out_to must last" in f for f in FL.faults(FL.named(ls), "long"))
    assert not any("spoken inside its moment" in f for f in FL.faults(FL.named(ls), "long"))


def SO_SS_SR():
    from whatifs import storysound as SS
    return SS._SR


# ------------------------------------------------------------------ 5. THE FIRST SOUND
def test_5_first_sound_the_voice_first_at_full_level_no_made_up_slap():
    from whatifs import comicfilm as CF
    rate = 48000
    wave = np.zeros(4 * rate, dtype=np.float32)
    wave[int(1.2 * rate):int(3.2 * rate)] = 0.4 * np.sin(np.arange(int(2.0 * rate)) * 0.05)
    units = [{"line": 0, "who": "", "start": 1.2, "end": 2.0, "words": [{"w": "go", "s": 1.2, "e": 1.6}, {"w": "now", "s": 1.6, "e": 2.0}]}]
    out, moved, cut = CF.trim_first(wave, units, rate)
    assert cut > 0.9 and moved[0]["words"][0]["s"] <= 0.25
    first = float(np.sqrt(np.mean(np.asarray(out[:int(0.3 * rate)], dtype=np.float64) ** 2)))
    middle = float(np.sqrt(np.mean(np.asarray(out[int(1.0 * rate):int(1.3 * rate)], dtype=np.float64) ** 2)))
    loudest_tenth = max(float(np.sqrt(np.mean(np.asarray(out[a:a + int(0.1 * rate)], dtype=np.float64) ** 2))) for a in range(0, int(0.2 * rate), int(0.05 * rate)))
    assert loudest_tenth >= middle * 0.9 and first > 0
    from tests.test_stagesound import _bed
    import tempfile, pathlib
    rows = [{"line": 0, "word": 0, "kind": "scene", "place": "kitchen", "light": "day", "sound": "door"}, {"line": 2, "word": 0, "kind": "scene", "place": "street", "light": "rain"}]
    with tempfile.TemporaryDirectory() as td:
        x, laid = _bed(pathlib.Path(td), _NoPatch(), rows=rows)
    assert [0.0, "slap"] not in laid and not any(n == "slap" and t == 0.0 for t, n in laid)
    assert any(n == "door" for _t, n in laid)             # the first shot's own sound, on its frame; no made-up slap where there is none
    hand = {"line": 2, "word": 0, "at": 0.0, "build": [], "out_from": -1.6, "out_to": 0.0, "hit_sound": "slap", "face_from": 0.2, "face_to": 1.4}
    with tempfile.TemporaryDirectory() as td:
        _x, laid2 = _bed(pathlib.Path(td), _NoPatch(), moments=[hand], rows=rows)
    assert [0.0, "slap"] in laid2                          # a film typed by hand (its moments stand on the script itself) whose first moment names "slap" keeps it


class _NoPatch:
    def setattr(self, *a, **k):
        pass


# ------------------------------------------------------------------ 6. ENDINGS
def test_6_endings_the_tail_is_100s_and_the_out_may_stand_at_80_per_cent():
    assert FL.LOSS_TAIL_S == 100.0 and FL.LOSS_OUT_PC == (0.80, 0.96)
    law = CW.law()
    assert "80 to 96" in law and "within 100 s" in law
    ls = good()
    ls[148]["say"] += " and waits" * 6                     # the tail passes the old 60 s (about 64 s after the last out)
    assert not any("after the last out at" in f and "over 100 s" in f for f in FL.faults(FL.named(ls), "long"))
    ls2 = good()
    ls2[148]["say"] += " and waits" * 80                   # well over 100 s after the out: faults under the new number
    assert any("after the last out at" in f and "over 100 s" in f for f in FL.faults(FL.named(ls2), "long"))
    ls3 = good()[:137]                                     # the film ends at the out itself: its share is over 96 per cent
    assert any("% of the film, not 80 to 96" in f for f in FL.faults(FL.named(ls3), "long"))


# ------------------------------------------------------------------ 7. NO MADE-UP FEELING
def test_7_no_made_up_feeling_a_lines_own_feeling_or_only_a_blink_and_a_look():
    lines = st_quietly(6)
    for l in lines:
        l.update(face="", felt="", hurt=False, joke=0, danger=False)
    lines[0]["who"] = "hero"
    rows = [st_plain(0, lines=lines, beats=[]), st_plain(1, lines=lines, beats=[])]
    rows[0]["who"] = [dict(rows[0]["who"][0], face="calm")]
    rows[1]["who"] = [dict(rows[1]["who"][0], face="calm", target="spoon")]
    got = ST.close(rows, lines)
    b0 = got[0]["beats"][-1]
    assert b0["face"] == "blink"                            # no feeling on the line: only life, never the first happy face for a sad line
    lines[1].update(face="sad")
    got = ST.close(rows, lines)
    assert got[1]["beats"][-1]["face"] == "sad"             # the line's own face comes in
    lines[1].update(face="", hurt=True)
    assert ST.close(rows, lines)[1]["beats"][-1]["face"] == "sad"
    lines[1].update(hurt=False, joke=2)
    assert ST.close(rows, lines)[1]["beats"][-1]["face"] == "blink"      # a joke is told with a straight face
    assert CW.felt_face({"joke": 2}) is None and CW.felt_face({"joke": 2, "face": "happy"}) == "happy"
    from tests.test_comicwrite import a_row
    dlines = good()
    drow = a_row(10, move="point")
    drow["who"] = [dict(drow["who"][0], face="calm", pose="stand")]
    drow["beats"] = []
    long_rows = [dict(drow, line=10, word=0)]
    dlines[10].update(face="", felt="", hurt=False, joke=0, danger=False)
    got = CW.liven(copy.deepcopy(long_rows), dlines)
    assert got[0]["beats"] and got[0]["beats"][0]["face"] == "blink"
    dlines[10]["face"] = "sad"
    got = CW.liven(copy.deepcopy(long_rows), dlines)
    assert got[0]["beats"][0]["face"] == "sad"


def test_7_the_feeling_goes_to_the_speaker_else_the_hero_else_to_nobody():
    two = [{"person": "goat"}, {"person": "hero"}, {"person": "father"}]
    assert CW.face_to(two, {"who": "father"}) == 2 and CW.face_to(two, {"who": "nina"}) == 1
    assert CW.face_to(two[:1], {"who": "nina"}) is None
    lines = st_quietly(6)
    for l in lines:
        l.update(face="sad", felt="", hurt=False, joke=0, danger=False, who="father")
    row = st_plain(0, lines=lines, beats=[])
    first = dict(row["who"][0], person="goat", face="calm"); other = dict(first, person="father")
    row["who"] = [first, other]; row["camera"] = dict(row["camera"], on="goat")
    got = ST.close([row], lines)[0]["beats"][-1]
    assert (got["who"], got["face"]) == (1, "sad")                       # the speaker, not the one the row names first
    row["who"] = [first]
    got = ST.close([row], lines)[0]["beats"][-1]
    assert got["face"] == "blink"                                         # neither speaker nor hero in the picture: nobody
    from tests.test_comicwrite import a_row
    dlines = good(); drow = a_row(10, move="point")
    base = dict(drow["who"][0], face="calm", pose="stand")
    drow["who"] = [dict(base, person="goat"), dict(base, person="hero")]; drow["beats"] = []
    dlines[10].update(face="sad", who="hero")
    b = CW.liven([dict(drow, line=10, word=0)], dlines)[0]["beats"][0]
    assert (b["who"], b["face"]) == (1, "sad")


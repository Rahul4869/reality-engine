"""P1 A - THE MOVING OPENING of a form-D Short (22 Dec 2026; the rulings: every shot that starts before SHORT_OPEN_S is a bought moving clip, a long
opening scene becomes two pictures, the clips after it are spread over the rest, the switch off is the plan as before). The plan is code from a
script and a voice timeline: nothing is asked, nothing is paid. Fake mode, no keys, no network."""
import hashlib, json, os
import pytest
from tests.test_format_c import tl_of
from tests.test_s1d_look import SC
from whatifs import core, costguard as CG, formats as FMT, governor as G, looks as LK, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

WORDS = "one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


@pytest.fixture(autouse=True)
def scenes(setting):
    setting("SHORT_SIGHTS_ON", "TRUE")
    return setting


def _script(n):
    return {"title": "A test", "subject": "a storm", "promise": "a test", "beats": [
        {"role": "condition" if i == 0 else ("ending" if i == n - 1 else "count"), "line": f"This is the line of scene {WORDS[i]}.", "picture": f"a grey stone {WORDS[i]} in a field",
         "label": str(i), "figure": False} for i in range(n)]}

def _tl(lens):
    """A voice timeline whose scenes last exactly `lens` seconds (each scene one spoken sentence, no pause between two)."""
    units, t = [], 0.0
    for L in lens: units.append({"start": round(t, 3), "end": round(t + L, 3), "text": "x", "speaker": "DIRECTOR", "words": []}); t += L
    return {"units": units, "duration": round(t, 2)}

def _plan(lens, clip_s, monkeypatch):
    """The plan of a Short with scenes of these lengths while a form-D Short may buy `clip_s` seconds of clip."""
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: float(clip_s), raising=False); monkeypatch.setattr(G, "short_clip_s_max", lambda now=None: float(clip_s))
    with FMT.short_using("D"): return SH.plan(_script(len(lens)), _tl(lens), "D")

def _sights(pl):
    """Every made picture of the plan with the seconds it stays on the screen: [(start, seconds, is it a clip, its picture words)]."""
    out = []
    for s in pl["shots"]:
        if s.get("src") == "picture": out.append((s["start"], float(s.get("scene_s") or (s["end"] - s["start"])), s["type"] == "kling", s["picture"]))
    return out

def _sha(pl):
    pl = dict(pl, shots=[dict(s, zoom=round(min(1.6, 1.0 + 0.2 * s["part"]), 2)) if "zoom" in s else s for s in pl["shots"]])      # CUTS (22 Dec 2026): a later view's framing alone was changed (shortab.VIEW_ZOOM) - with the old one put back every plan is the same, byte for byte
    return hashlib.sha256(json.dumps(pl, sort_keys=True).encode()).hexdigest()[:16]

LONG_FIRST = [8.0, 4.0, 3.5] + [3.6] * 10
AS_BEFORE = {"sc": "4c40fa857d07940a", "even": "5aba6d884630bd8b", "long": "b6c415631ff85de5"}      # MEASURED on main 9236fe80 with this file's own scripts, before a line of the plan was changed


def test_switch_off_is_todays_plan(setting, monkeypatch):
    setting("SHORT_MOTION_ON", "FALSE")
    with FMT.short_using("D"): sc = SH.plan(SC, tl_of(SC), "D")
    got = {"sc": _sha(sc), "even": _sha(_plan([4.0] * 15, 25, monkeypatch)), "long": _sha(_plan(LONG_FIRST, 25, monkeypatch))}
    assert got == AS_BEFORE, got


@pytest.mark.parametrize("money", [15, 25, 40])
@pytest.mark.parametrize("lens", [[5.0] * 12, [4.0] * 15, [3.5] * 17, [2.6] * 20, [6.2, 2.0, 7.5] + [3.4] * 10, [2.5, 2.5, 2.5, 6.4] + [4.0] * 10, LONG_FIRST], ids=["12", "15", "17", "20", "long1", "long4", "8s"])
def test_every_shot_that_starts_before_9s_is_a_clip(monkeypatch, lens, money):
    pl = _plan(lens, money, monkeypatch); upto = core.S("SHORT_OPEN_S", float)
    early = [s for s in pl["shots"] if s["start"] < upto - 1e-6]
    assert early and all(s["type"] == "kling" for s in early), [(s["start"], s["type"]) for s in early]      # views too: a still's later view is a still
    op = [x for x in _sights(pl) if x[0] < upto - 1e-6]
    assert len(op) >= 3 and len({x[3] for x in op}) == len(op), op                                            # three clips at least, each its own picture
    assert all(x[1] <= AB.OPEN_SCENE_S + 0.02 or x[1] <= LK.clip_s() * SEAT.STRETCH_MAX + 0.02 for x in op), op
    assert all(float(s.get("slow") or 1) <= SEAT.STRETCH_MAX + 1e-3 for s in pl["shots"] if s["type"] == "kling" and s["src"] == "picture")
    clips = [x for x in _sights(pl) if x[2]]
    assert len(clips) <= max(len(op), int(money // LK.clip_s())), (len(clips), money)                          # after the opening: only what the share still pays
    assert pl["open"] == {"clips": len(op), "pictures": len(op), "target": 5, "all": len(clips)}      # the target of five is a record, no gate reads it


def test_long_opening_scene_becomes_two_pictures(monkeypatch):
    pl = _plan([5.2, 3.0, 3.0] + [4.0] * 10, 25, monkeypatch); s = _sights(pl)
    assert [round(x[0], 1) for x in s[:4]] == [0.0, 2.6, 5.2, 8.2] and s[1][3] == s[0][3] + AB.SECOND_SHOT, s[:4]      # cut in the middle, the second its own picture of the same scene
    assert len(pl["scenes"]) == 13                                                                            # still one scene in the plan's list
    pl = _plan([4.4, 4.4, 4.4] + [6.0] * 7, 15, monkeypatch); s = _sights(pl)
    assert [round(x[0], 1) for x in s[:4]] == [0.0, 4.4, 8.8, 13.2] and round(s[4][0], 1) == 19.2, s[:5]        # 4.5 s and under stay whole, and a scene after the opening is never cut


def test_the_finished_file_counts_a_split_scene_as_one(monkeypatch):
    """The finished file's scene count (check short_scenes) read the cut to a scene's second picture as an unplanned scene: every Short with one was held."""
    pl = _plan([5.2, 3.0, 5.0] + [4.0] * 10, 25, monkeypatch); every = [float(s["start"]) for s in pl["shots"][1:]]
    def cuts(found): monkeypatch.setattr(AB, "cuts_of", lambda path, until, strength=False: [(c, 0.3) if strength else c for c in found if c < until])
    cuts(every); r = AB.scenes_report("x.mp4", pl, "D"); assert r["found"] == r["planned"] == 13 and r["problems"] == [], r
    cuts(every + [15.55]); r = AB.scenes_report("x.mp4", pl, "D"); assert any("unplanned jump at 15.55 s" in p for p in r["problems"]), r      # a jump nobody planned is still named
    cuts([c for c in every if abs(c - 8.2) > 0.01]); r = AB.scenes_report("x.mp4", pl, "D"); assert any("scene 3" in p and "missing" in p for p in r["problems"]), r


def test_later_clips_spread_after_the_opening(monkeypatch):
    pl = _plan([3.0] * 20, 40, monkeypatch); s = _sights(pl); clips = [i for i, x in enumerate(s) if x[2]]
    assert len(clips) == 8 and clips[:3] == [0, 1, 2], clips
    edge = clips[2:] + [len(s)]; gaps = [b - a - 1 for a, b in zip(edge, edge[1:])]
    assert max(gaps) <= 4 and clips[-1] >= 14, (clips, gaps)                                                   # five clips over the seventeen scenes after it: never a long run of pans


def test_five_pictures_only_from_7_clips_and_the_switch(setting, monkeypatch):
    lens = [3.8] * 15; n = lambda pl: len({x[3] for x in _sights(pl) if x[0] < 9 - 1e-6})
    assert core.DEFAULTS["SHORT_OPEN_PICS"][0] == "3" and n(_plan(lens, 60, monkeypatch)) == 3                 # as it ships: three, whatever the money
    setting("SHORT_OPEN_PICS", "5")
    assert n(_plan(lens, 30, monkeypatch)) == 3                                                              # six clips: three
    pl = _plan(lens, 35, monkeypatch); s = _sights(pl)
    assert n(pl) == 5 and all(x[2] for x in s if x[0] < 9 - 1e-6) and sum(x[2] for x in s) == 7, s[:7]          # seven: five and two later


def test_the_estimate_counts_the_split_pictures(setting, monkeypatch):
    most = FMT.SHORTS["D"]["scenes"][1]
    for pics, money in (("3", 25), ("5", 40)):
        setting("SHORT_OPEN_PICS", pics)
        pl = _plan([4.8, 4.7] + [2.8] * (most - 2), money, monkeypatch); bought = sum(1 for s in pl["shots"] if s.get("src") == "picture")
        assert bought > most and CG.short_shots("D")[2] >= bought + 1, (pics, bought, CG.short_shots("D"))        # every picture of the longest plan and one more try of frame 1
        assert SH.est_inr("D") >= SH.est_inr("D", pl)
    setting("SHORT_MOTION_ON", "FALSE"); assert CG.short_shots("D")[2] == most + 1


def test_the_opening_stands_on_the_shorts_row_beside_its_target(setting, monkeypatch):
    from whatifs import dash as DS, push as PU
    pl = _plan([3.0] * 15, 25, monkeypatch); ep = "SHP1ROW"
    SH.step(ep, "gate", "1"); SH._note_open(ep, pl); SH._put({"kind": "short", "id": ep, "format": "D", "ts": core.iso(), "status": "MAKING", "made": ""})
    st = json.loads(next(r for r in core.store().rows("Specials") if r["id"] == ep)["steps"])
    assert st == {"gate": "1", "open": {"clips": 3, "pictures": 3, "target": 5, "all": 5}}
    assert "short gate 1 of 1 first time" in DS._pass_line() and PU.first_tries(core.now_utc().strftime("%Y-%m"))["stills"] == (0, 0)      # its other readers are not disturbed
    src = open(SH.__file__, encoding="utf-8").read(); assert "_note_open(ep, pl)" in src.split("def run(")[1]      # written by the run itself


def test_an_opening_picture_nobody_read_holds_the_short_before_any_clip(tmp_path, monkeypatch, setting):
    """T7: no clip is bought on a picture the eye never read - it is moved by code as a still. Before SHORT_OPEN_S a still is the film he rejected: the
    Short is held there, before a clip is paid; after the opening it stays as it was."""
    from tests import test_s1d_look as TL
    setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_STILLS_LOOK_ON", "FALSE"); seen = []
    def eye(after): return lambda *a, **k: (seen.append(1), SH.PICTURE_SLOW if len(seen) > after else {"ok": True, "shows": True, "clean": True, "why": "fine", "show": ""})[1]
    monkeypatch.setattr(SH, "_picture_eye", eye(1))
    bought, shots, _s, err = TL._make(tmp_path, monkeypatch, setting, "SHP1EYE1")
    assert isinstance(err, SH.PictureHeld) and "before 9 s" in str(err) and TL.CLIPS == [], (err, TL.CLIPS)
    n = sum(1 for s in shots if s.get("src") == "picture" and s["start"] < 9); del seen[:]; monkeypatch.setattr(SH, "_picture_eye", eye(n))
    bought, shots, _s, err = TL._make(tmp_path, monkeypatch, setting, "SHP1EYE2")
    assert err is None and len(TL.CLIPS) == n >= 3, (err, n, TL.CLIPS)                                     # the opening moves; the pictures nobody read after it move by code


def test_the_short_gate_holds_a_plan_whose_opening_does_not_move(monkeypatch):
    pl = _plan([3.0] * 20, 25, monkeypatch); assert not [p for p in AB.pace_report(pl, "D")["problems"] if "moving clip" in p]
    bad = json.loads(json.dumps(pl)); k = next(i for i, s in enumerate(bad["shots"]) if s["src"] == "picture" and s["start"] > 1); bad["shots"][k]["type"] = "still"
    said = [p for p in AB.pace_report(bad, "D")["problems"] if "moving clip" in p]
    assert said == ["the shot at 3 s is not a moving clip (every shot before 9 s is one)", "the opening has 2 moving clips (at least 3)"], said
    bad.pop("open"); assert not [p for p in AB.pace_report(bad, "D")["problems"] if "moving clip" in p]          # a plan made with the switch off is read as before

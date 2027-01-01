"""K43c (31 Dec 2026): a deed is seen once more only at a height and twice a film at most; a cut still start leaves the deed at its word. Offline, made-up material."""
import pytest
from whatifs import comicfilm as CF, paintalive as PA, paintfilm as PF

S = 4.4


def _film(marks, hit=1.4):
    n = len(marks)
    views = [{"w": 1280, "h": 720, "secs": S, "layers": [{"pic": f"p{k}.png", "flow": f"s{k}"}]} for k in range(n)]
    clips = {PA.name_of(v): {"pic": f"c{k}.mp4", "still": f"p{k}.png", "secs": 4.875, "head": 0.4, "end": 2.6} for k, v in enumerate(views)}
    units = [{"line": i, "who": "", "start": i * S, "end": i * S + 4.0, "words": [{"w": f"w{k}", "s": round(i * S + k * .6, 3), "e": round(i * S + k * .6 + .4, 3)} for k in range(6)]} for i in range(n)]
    shots = [{"n": i + 1, "lines": [i + 1], "t0": i * S, "t1": (i + 1) * S, "secs": S, "layers": [{"place": "p"}], "hits": [{"t": round(i * S + hit, 3), "what": "slap"}]} for i in range(n)]
    PA.lay(views, {"views": clips, "pics": {}}, shots=shots)
    script = {"painted": {"shots": shots, "plans": views, "fields": {f"f{k}": {"pic": f"p{k}.png", "faces": [[.5, .42, .12]]} for k in range(n)}},      # 1 Jan 2027: a deed is shown nearer only where every face of it is known (facewhole.may_near)
              "rows": [{"line": i, "word": 0, "kind": "scene"} for i in range(n)], "paper": {},
              "lines": [{"say": "w0 w1 w2 w3 w4 w5", "who": "", **({m: True} if m else {})} for m in marks]}
    return script, {"clock": CF.clock_of(units), "seconds": n * S, "units": units}


# ------------------------------------------------------------------ 1. the deed shown once more
def test_a_quiet_scene_gives_no_second_view_and_the_camera_goes_on():
    script, v = _film(("", "", "")); plans = PF.as_cut(script, v)
    assert all(x["stands"] for x in script["painted"]["plans"]) and not any("replay" in x for x in plans)
    assert [s["shot"] for s in PF.segments(script, v)] == [0, 1, 2]
    for x in plans:
        first, held, last = x["cam"]["keys"]
        assert first[3] == held[3] == 1.0 < last[3] <= 1.1 + 1e-9 and held[0] <= x["stands"]["done"] < last[0]


def test_the_third_time_in_a_film_there_is_no_second_view():
    script, v = _film(("climax", "strike", "moment", "")); plans = PF.as_cut(script, v)
    again = [i for i, x in enumerate(plans) if "replay" in x]
    assert len(again) == 2 and set(again) < {0, 1, 2}
    third = plans[({0, 1, 2} - set(again)).pop()]; assert third["cam"]["keys"][-1][3] > 1.0
    assert len(PF.segments(script, v)) == 6


def test_the_second_view_is_closer_and_starts_just_before_the_blow():
    script, v = _film(("climax", "")); plan = PF.as_cut(script, v)[0]; again = plan["replay"]["view"]
    first, film = plan["layers"][0]["film"], again["layers"][0]["film"]
    blow = PF._heights(script, v)[0][4]; struck = first["skip"] + blow * first["speed"]
    assert 0 < struck - film["skip"] <= PF.BEFORE_BLOW_S + 1e-3
    assert again["cam"]["keys"][0][3] >= 1.25 and S - plan["early"] - plan["replay"]["secs"] - blow >= PF.AFTER_BLOW_S
    assert PF.as_cut(script, v)[0] == plan      # cut again it says the same


def test_a_blow_so_late_that_it_would_stutter_gets_no_second_view(monkeypatch):
    script, v = _film(("climax", "")); found = PF._heights(script, v)
    monkeypatch.setattr(PF, "_heights", lambda *_a: {0: (*found[0][:4], 3.7, True, 0.0)})
    assert "replay" not in PF.as_cut(script, v)[0]


# ------------------------------------------------------------------ 2. the still start
def _still(end=4.6):
    view = {"w": 1280, "h": 720, "secs": S, "layers": [{"pic": "q.png", "flow": "q"}]}
    return view, {"pic": "q.mp4", "still": "q.png", "secs": 4.875, "head": 0.4, "moves": 1.2, "end": end}


def test_a_still_start_of_12_s_before_a_word_at_10_s_keeps_the_deed_at_07_s_or_later():
    view, clip = _still(); known = {"views": {PA.name_of(view): clip}, "pics": {}}
    PA.lay([view], known, shots=[{"t0": 10.0, "hits": [{"t": 11.0, "what": "slap"}]}]); film = view["layers"][0]["film"]
    assert 0.7 - 1e-3 <= (1.2 - film["skip"]) / film["speed"] <= 0.75
    PA.lay([view], known, shots=[{"t0": 10.0, "flow": {"goes": [{"at": 0.0}, {"at": 1.0}]}}]); film = view["layers"][0]["film"]      # no sound: the step's word
    assert (1.2 - film["skip"]) / film["speed"] >= 0.7 - 1e-3
    PA.lay([view], known, shots=[{"t0": 10.0}]); assert view["layers"][0]["film"]["skip"] == 1.2      # no word is named: cut whole


def test_a_scene_that_begins_sooner_still_keeps_the_deed_at_its_word():
    view, clip = _still(); before = {"w": 1280, "h": 720, "secs": S, "layers": [{"pic": "p.png", "flow": "p"}]}
    known = {"views": {PA.name_of(before): {"pic": "p.mp4", "still": "p.png", "secs": 4.875, "head": 0.4, "end": 2.6}, PA.name_of(view): clip}, "pics": {}}
    PA.lay([before, view], known, shots=[{"t0": 0.0}, {"t0": S, "hits": [{"t": S + 1.0, "what": "slap"}]}]); film = view["layers"][0]["film"]
    assert view["lead"] > 0 and (1.2 - film["skip"]) / film["speed"] - view["lead"] >= 0.7 - 1e-3

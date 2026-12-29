"""EVERYTHING FITS ITS MOMENT (28 Dec 2026): painted shots say what is felt; the two looks name a misfit beside a broken thing; a misfit is redrawn once, recorded and taught to the next plan. Offline, no network."""
import copy, json
from whatifs import comiccheck as CC, core, paintplan as PP, paintfilm as PF, viewer as VW


def _sheet(sid, kind, of, fields):
    return {"id": sid, "kind": kind, "of": of, "look": f"{of} as plainly seen", "ground": "none" if kind == "place" else "green",
            "fields": [{"name": n, "text": t + (", seen from the side" if kind == "figure" and "behind" not in t else "")} for n, t in fields]}


SHEETS = [
    _sheet("fig_a", "figure", "keeper", [("a_stand", "keeper standing tall"), ("a_calm", "keeper calm and smiling"), ("a_run", "keeper running"), ("a_down", "keeper on one knee")]),
    _sheet("fig_b", "figure", "storm", [("b_stand", "storm standing tall"), ("b_roar", "storm roaring with mouth wide"), ("b_push", "storm pushing forward"), ("b_lean", "storm leaning down")]),
    _sheet("faces_a", "faces", "keeper", [("a_face", "keeper still face"), ("a_smile", "keeper smiling"), ("a_fear", "keeper afraid"), ("a_angry", "keeper angry")]),
    _sheet("place_clear", "place", "shore", [("clear_as", "a sunny holiday shore"), ("clear_two", "a clear blue sky over the shore"), ("clear_three", "the shore at noon"), ("clear_four", "the shore from afar")]),
    _sheet("place_night", "place", "night shore", [("night_as", "a dark storm shore"), ("night_two", "the night shore"), ("night_three", "the shore in rain"), ("night_four", "the shore from afar")]),
]


def test_the_order_asks_for_the_feeling_in_five_sentences_and_the_cell_ships_true(setting):
    assert core.DEFAULTS["FITS_ON"][0] == "TRUE" and core.S("FITS_ON", bool) is True
    system = PP.shots_system(SHEETS)
    low = system.lower()
    for w in PP.FEELS: assert w in low
    for phrase in ("face, body, speed of the movement, light and weather", "the power's owner is calm", "mightier foe loses his face", "danger is never under a plain blue sky", "a figure in danger never rests", "a sound starts at the frame of its cause"):
        assert phrase in low, phrase
    assert '"feel"' in system and '"whose"' in system


def test_old_shots_without_feel_stay_readable_and_a_new_plan_takes_the_closed_list(setting):
    old = {"shots": [{"n": 1, "secs": 1.6, "layers": [{"place": "night_as"}, {"alive": "a_stand", "size": "whole", "at": "centre"}], "camera": "push", "words": "keeper", "hits": []}]}
    assert PP.shot_faults(old["shots"], [{"n": 1, "who": "keeper", "say": "I hold the light.", "seen": "keeper stands"}], SHEETS) == []
    bad = copy.deepcopy(old["shots"]); bad[0].update(feel="joy", whose="keeper")
    assert any("feel" in f for f in PP.shot_faults(bad, [{"n": 1, "who": "keeper", "say": "I hold the light.", "seen": "keeper stands"}], SHEETS))
    ask = lambda *a, **k: {"shots": [{"n": 1, "secs": 1.6, "feel": "awe", "whose": "keeper", "layers": [{"place": "night_as"}, {"alive": "a_stand", "size": "whole", "at": "centre"}], "camera": "push", "words": "keeper", "hits": []}]}
    setting("PAINTED_ON", "TRUE")
    got = PP.shots([{"n": 1, "who": "keeper", "say": "I hold the light.", "seen": "keeper stands"}], SHEETS, None, ask)
    assert got and got[0]["feel"] in PP.FEELS and got[0]["whose"] == "keeper"


def test_the_plain_contradictions_are_faults_of_the_mend_round(setting):
    base = {"n": 1, "secs": 1.6, "feel": "dread", "whose": "keeper", "camera": "push", "words": "keeper", "hits": [],
            "layers": [{"place": "clear_as"}, {"poses": ["a_stand", "a_calm"], "when": [0, 1.5]}]}
    rows = [{"n": 1, "who": "keeper", "say": "The storm is coming.", "seen": "keeper stands on the shore"}]
    F = PP.shot_faults([base], rows, SHEETS)
    assert any("smiling" in f or "calm" in f for f in F), F
    no_who = dict(base, whose="stranger")
    assert any("whose" in f for f in PP.shot_faults([no_who], rows, SHEETS))
    piece = {"n": 1, "secs": 1.6, "feel": "playful", "whose": "keeper", "camera": "push", "words": "keeper", "hits": [],
             "layers": [{"place": "night_as"}, {"piece": "roar"}, {"alive": "a_stand", "size": "whole", "at": "centre"}]}
    assert any("roar" in f for f in PP.shot_faults([piece], rows, SHEETS))
    three = []
    for i, n in enumerate((1, 2, 3)):
        grow = dict(base, n=n, feel="dread", whose="keeper", layers=[{"place": "clear_as"}, {"alive": "a_stand", "size": "whole", "at": "centre"}])
        three.append(grow)
    rows3 = [dict(rows[0], n=n) for n in (1, 2, 3)]
    assert any("sunny" in f or "holiday" in f or "clear" in f for f in PP.shot_faults(three, rows3, SHEETS))
    clock = [(0.0, 3.0), (3.0, 6.0), (6.0, 9.0)]
    clk = [dict(s, lines=[s["n"]], t0=clock[i][0], t1=clock[i][1]) for i, s in enumerate(three)]
    assert any("three dangerous" in f for f in PP.clock_shot_faults(clk, rows3, clock, SHEETS))


def test_both_looks_ask_for_misfit_beside_broken_and_read_misfit_is_its_sister():
    for q in (CC.STILLS_Q, CC.WATCH_Q):
        low = q.lower()
        assert "misfit" in low and "at most five" in low and "should" in low and "broken" in low
    assert CC.read_look({"broken": [{"still": 2, "what": "an arm bent"}]}, "still", CC.STILLS) == [(2, "an arm bent")]
    ans = {"misfit": [{"still": 2, "is": "the god smiles", "should": "the god is calm"}] + [{"still": k, "is": f"wrong {k}", "should": "right"} for k in range(3, 9)]}
    got = CC.read_misfit(ans, "still", CC.STILLS)
    assert got and len(got) == 5 and got[0] == (2, "is the god smiles should be the god is calm")
    assert CC.read_misfit({"misfit": [{"still": 0, "is": "x", "should": "y"}]}, "still", CC.STILLS) is None
    assert CC.read_misfit({"broken": []}, "still", CC.STILLS) is None


def test_the_stills_look_gets_one_spoken_line_a_still(monkeypatch, setting):
    from whatifs import governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    monkeypatch.setattr(CC, "page", lambda *a, **k: "page.jpg")
    monkeypatch.setattr(CC, "_watch", lambda *a, **k: {"broken": []})
    from whatifs import setjudge as SJ
    monkeypatch.setattr(SJ, "copy_of", lambda *a, **k: "small.mp4")
    captured = {}
    rec = {"rows": [{"kind": "pair", "place": "a"}], "clock": {"words": [{"w": "x", "t0": 0.0, "t1": 1.0}], "lines": [{"first": 0, "last": 0, "who": "hero"}]},
           "lines": [{"say": "The god is calm.", "who": "hero"}]}
    def see(page_path, prompt, episode=None): captured["p"] = prompt; return {"broken": [], "misfit": []}
    # make one page in a temporary folder and read the prompt only
    CC.looks("film.mp4", rec, "SCFIT", 64.0, see=see, watch=lambda *a, **k: {"broken": []})
    for k in (1, 2, CC.STILLS):
        assert f"{k}:" in captured["p"]
    assert "The god is calm." in captured["p"]


def test_a_misfit_is_no_fail_and_its_words_are_is_should_be(monkeypatch, setting):
    from whatifs import governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    monkeypatch.setattr(CC, "page", lambda *a, **k: "page.jpg")
    from whatifs import setjudge as SJ
    monkeypatch.setattr(SJ, "copy_of", lambda *a, **k: "small.mp4")
    rec = {"rows": [{"kind": "pair", "place": "a"}], "clock": {"words": [{"w": "x", "t0": 0.0, "t1": 1.0}], "lines": [{"first": 0, "last": 0, "who": "hero"}]},
           "lines": [{"say": "The god is calm.", "who": "hero"}]}
    got = CC.looks("film.mp4", rec, "SCFIT", 64.0,
                   see=lambda p, prompt, episode=None: {"broken": [], "misfit": [{"still": 4, "is": "the god smiles", "should": "the god is calm"}]},
                   watch=lambda *a, **k: {"broken": [], "misfit": [{"second": 20, "is": "a hit before it lands", "should": "hear it on the landing"}]})
    assert got == [] and len(got.misfits) == 2
    mis = got.misfits
    assert all("is " in m["why"] and " should be " in m["why"] and "why" in m for m in mis)


def test_what_stays_is_recorded_taught_to_the_next_plan_and_paintfilm_mend_carries_the_words(tmp_path, monkeypatch, setting):
    setting("FITS_ON", "TRUE")
    items = [{"why": "is the god smiles should be the god is calm", "at": 2.0}]
    CC.note_misfits("SCFITS", items)
    rows = core.store().rows("Lessons")
    assert rows[-1]["lesson"] == "misfit: is the god smiles should be the god is calm" and rows[-1]["evidence"] == "SCFITS"
    script = {"misfits": items}
    p = {"id": "SCFITS", "title": "t", "plan": {}}
    rec = {"id": "SCFITS", "misfits": items}
    assert PP.misfit_lessons(3) == ["is the god smiles should be the god is calm"]
    captured = []
    ask = lambda role, prompt, system="", max_tokens=0, episode=None, step="": captured.append(prompt) or {"shots": []}
    old = PP.on; monkeypatch.setattr(PP, "on", lambda: True)
    PP.shots([{"n": 1, "who": "keeper", "place": "shore", "say": "x", "seen": "y"}], SHEETS, None, ask)
    assert any("is the god smiles should be the god is calm" in x for x in captured)
    got = []
    monkeypatch.setattr(PF, "replan", lambda p_, s_, idxs, words=(), **k: got.extend(words) or [])
    PF.mend(p, {"rows": [{"line": 0}], "painted": {}}, {"mend": [{"row": 0, "why": "is the god smiles should be the god is calm"}]}, str(tmp_path))
    assert "is the god smiles should be the god is calm" in got


def test_a_misfit_never_fails_and_is_carried_on_the_verdict(tmp_path, monkeypatch, setting):
    film = tmp_path / "film.mp4"; film.write_bytes(b"x")
    monkeypatch.setattr(CC, "code_faults", lambda p, rec: ([], {"seconds": 64.0}))
    one = [{"scene": 2, "why": "is the god smiles should be the god is calm", "at": 2.0, "still": 2}]
    monkeypatch.setattr(CC, "looks", lambda *a, **k: CC._Looked([], one))
    rec = {"id": "SCFITP", "rows": [{"kind": "pair"}], "clock": {"words": [], "lines": []}}
    s, ev = CC.verdict(rec, str(film))
    assert s == "pass" and ev["faults"] == [] and ev["misfits"] == one and ev["mends"] == one

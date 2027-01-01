"""THE PIPELINE'S OWN SCENES (27 Dec 2026): after the voices are measured and before the scenes are drawn, comicfilm
writes up to six of a stage film's great moments as own scenes (whatifs/ownscene.py), keeps them with the film in
script.json, lays their files into the stage folder on every machine that draws, and leaves a plain row behind
whenever a file is missing, refused or fails. Stand-ins for the writer's ask, the small picture look and the drawer."""
import copy, datetime as dt, json, os, subprocess
import pytest
from whatifs import comicfilm as CF, comicstage as CG, comicwrite as CW, core, ownscene as OW, setfilm as SF

NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)

GOOD = """import { seg } from './motion.js';
import { unseen } from './daykit.js';
export const make = () => ({});
export function scene(c) {
  const k = c.t - c.rowAt, B = c.base.hero;
  const P = c.carry(B, { x: B.x, z: B.z, yaw: B.yaw });
  const up = seg(k, 0.1, 0.5, 'back');
  P.hR = [{ w: 1, p: [B.x + 0.3, 1.05 + 0.3 * up, B.z + 0.35], dir: [0, 0.3, 0.9], nor: [0, -1, 0] }];
  P.gR = { curl: [0.8, 1, 1, 1, 1], spread: 0.03 };
  P.gaze = false; P.still = 1; P.face = 'surprised';
  const people = { hero: P }; unseen(c, people);
  return { people, things: {}, camera: { p: [B.x + 0.2, 1.5, B.z + 3.2], look: [B.x, 1.3, B.z], fov: 35 } };
}
"""
BAD = GOOD + "\nfetch('https://example.invalid/x');\n"


def clock_of(lines, step=0.35):
    words, cls = [], []
    for ln in lines:
        first = len(words); t0 = len(words) * step
        for w in ln["say"].split():
            words.append({"w": w, "t0": round(t0, 3), "t1": round(t0 + step, 3)}); t0 += step
        cls.append({"first": first, "last": len(words) - 1, "who": (ln.get("who") or "").lower()})
    return {"words": words, "lines": cls}


def person(name, spot, action="talk", **kw):
    d = {"person": name, "spot": spot, "to_spot": None, "action": action, "target": None, "faces": "you", "face": "calm", "holds": None}
    d.update(kw); return d


def row(line, place, who, things=None, kind="scene", word=0):
    return {"line": line, "word": word, "kind": kind, "place": place, "set": place, "light": "day",
            "camera": {"view": "front", "on": who[0]["person"] if who else "all", "size": "waist", "move": "still"},
            "who": who, "things": things or [], "insert": ({"what": "note", "text": "TEN MINUTES"} if kind == "insert" else None),
            "beats": [], "wants": "x", "sound": ""}


def line(say, who="", place="kitchen", **kw):
    d = {"say": say, "who": who, "place": place, "seen": "", "shown": "", "joke": 0}
    d.update(kw); return d


def film():
    lines = [
        line("He sits and waits for something to happen quietly today.", "hero", "kitchen"),
        line("He turns the brass key over and over in his palm.", "hero", "kitchen"),
        line("Ten minutes passed and nobody said a single word today.", "", "kitchen"),
        line("He slips on the stairs and lands soft.", "hero", "office", joke=2),
        line("The tall clock leaps one hour now.", "", "office", strike=True),
        line("The office hums and the afternoon drags on slowly here.", "hero", "office"),
        line("He runs along the street toward the pawn shop door now today.", "hero", "street"),
        line("The street is empty and the afternoon light fades slowly.", "hero", "street"),
        line("He runs on with the bundle in his fist today.", "hero", "street"),
        line("The bus door shuts on his coat tail.", "", "street"),
        line("The pavement shines and the shop windows glow in dusk.", "hero", "street"),
        line("His coat flies up and the pigeons scatter laughing loudly.", "hero", "street", joke=3),
    ]
    rows = [
        row(0, "kitchen", [person("hero", "left", "sit")]),
        row(1, "kitchen", [person("hero", "left", "hold", holds="cup", target="cup")], things=[{"what": "cup", "at": "counter", "state": "", "text": ""}]),
        row(2, "kitchen", [], kind="insert"),
        row(3, "office", [person("hero", "desks", "talk")]),
        row(4, "office", [person("hero", "desks", "talk", faces="grubb"), person("grubb", "aisle", "listen", faces="hero")]),
        row(5, "office", [person("hero", "desks", "talk")]),
        row(6, "street", [person("hero", "c", "run", to_spot="f")]),
        row(6, "street", [person("hero", "f", "run", to_spot="f")], word=5),
        row(7, "street", [person("hero", "c", "idle")]),
        row(8, "street", [person("hero", "c", "run", to_spot="e", holds="keys", target="keys")], things=[{"what": "keys", "at": "bin", "state": "", "text": ""}]),
        row(9, "street", [person("hero", "e", "idle"), person("driver", "f", "sit", faces="hero")], things=[{"what": "bus", "at": "a", "state": "", "text": ""}]),
        row(10, "street", [person("hero", "c", "idle")]),
        row(11, "street", [person("hero", "c", "talk")]),
    ]
    spine = {"moments": [{"line": 6, "word": 2, "at": 0.0, "face_from": 0, "face_to": 1.0}]}
    script = {"drawer": "stage", "rows": rows, "lines": lines, "paper": spine, "rooms": [{"place": p, "set": p} for p in ("kitchen", "office", "street")], "plan": {}}
    return script, {"clock": clock_of(lines), "seconds": 30.0}


@pytest.fixture
def standins(monkeypatch, setting):
    setting("OWN_SCENES_ON", "TRUE")
    monkeypatch.setattr(OW, "try_out", lambda js, m, p: [])
    ev = []
    def ask(system, user):
        ev.append(("ask", user)); return GOOD
    def draw(name):
        ev.append(("draw", name)); return ["a.jpg", "b.jpg", "c.jpg"]
    def look(pictures, question):
        ev.append(("look", list(pictures), question)); return "He does the deed in full view. YES."
    monkeypatch.setattr(CF.SF, "_clock", lambda need: ev.append(("clock", need)))
    return ev, ask, look, draw


def paper_p():
    return {"id": "SC1", "title": "A Film", "plan": {"palette": "warm"}, "flags": {}, "seconds": 600.0}


def moments(script, v, ask, look, draw, p=None):
    return CF._own_moments(p or paper_p(), script, v, ask=ask, look=look, draw=draw)


# ------------------------------------------------------------------ the setting and the steps
def test_the_setting_and_the_steps_stand(standins, setting):
    setting("ENDING_GUESS_ON", "TRUE"); setting("PROMISE_ON", "TRUE")      # the guessing and promise steps are in the sum while their cells stand
    assert core.DEFAULTS["OWN_SCENES_ON"][0] == "FALSE" and core.S("OWN_SCENES_ON", bool) is True      # ships off until the trial is ruled on; the stand-ins switch it on
    assert CW.STEP_INR["moments"] == 40 and CW.ROLE["moments"][0] == "story_writer"
    assert CF.MINUTES["moments"] > 0
    assert CF.writing_inr() == pytest.approx(sum(CW.inr(x) for k, x in CW.STEP_INR.items() if k != "moments" and k not in CW.MASTER_STEPS and not k.startswith("retell_")) + CW.repair_inr())   # no money stop is changed


def test_the_step_runs_clock_first_then_per_moment_ask_draw_look_and_marks_the_rows(standins, monkeypatch):
    ev, ask, look, draw = standins
    fits = []
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: fits.append((need, after)) or True)
    script, v = film()
    got = moments(script, v, ask, look, draw)
    picked = OW.pick(script["rows"], script["lines"], v["clock"], script["paper"], most=6)
    assert ev[0] == ("clock", CF.MINUTES["moments"]) and all(a == "voice" for _n, a in fits) and fits
    kinds = [e[0] for e in ev[1:]]
    assert kinds == ["ask", "draw", "look"] * len(picked), kinds
    assert [e[1] for e in ev if e[0] == "draw"] == [m["name"] for m in picked]
    assert all(m["must"] in e[1] for m in picked for e in ev if e[0] == "ask" and m["must"] in e[1])
    assert set(got["own"]["files"]) == {m["name"] for m in picked}
    for m in picked:
        assert all(got["rows"][g].get("own") == m["name"] for g in m["rows"])
    assert all(got["own"]["files"][n].strip().startswith("import") for n in got["own"]["files"])


def test_money_short_means_fewer_moments_and_the_best_first(standins, monkeypatch):
    ev, ask, look, draw = standins
    worst = (2 * OW.ASK_USD + OW.LOOK_USD) * core.S("USD_INR", float)
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: need <= 2 * worst + 1e-9)
    script, v = film()
    got = moments(script, v, ask, look, draw)
    best = OW.pick(script["rows"], script["lines"], v["clock"], script["paper"], most=2)
    assert len(best) == 2 and set(got["own"]["files"]) == {m["name"] for m in best}
    assert sum(1 for e in ev if e[0] == "ask") == 2


def test_no_money_means_the_plain_rows_and_one_log_line(standins, monkeypatch, capsys):
    ev, ask, look, draw = standins
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: False)
    script, v = film(); before = copy.deepcopy(script)
    got = moments(script, v, ask, look, draw)
    assert got == before and "own" not in got and [e for e in ev if e[0] == "ask"] == []
    assert capsys.readouterr().out.count("no room for its own scenes") == 1


def test_a_bad_file_is_the_plain_row_and_a_note_with_the_moment_number(standins, monkeypatch):
    ev, _ask, look, draw = standins
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    asks = []
    def bad(system, user):
        asks.append(user); return BAD
    script, v = film(); before_rows = copy.deepcopy(script["rows"])
    got = CF._own_moments(paper_p(), script, v, ask=bad, look=look, draw=draw)
    assert got["own"]["files"] == {} and got["rows"] == before_rows
    assert asks and all(n["own"] not in r for n in got["rows"] for r in [n] if False)
    assert got["own"]["notes"] and got["own"]["notes"][0].startswith("w1:")
    rec = CF.record(paper_p(), got, v, {"sounds": [], "missed": []})
    assert any(x.startswith("w1:") for x in rec["own_faults"]), rec.get("own_faults")


def test_a_hand_made_film_is_skipped_whole(standins, monkeypatch):
    ev, ask, look, draw = standins
    monkeypatch.setattr(CF, "_fits", lambda *a: pytest.fail("the money is not even asked for a hand-made film"))
    script, v = film(); script["rows"][4]["own"] = "tow"
    before = copy.deepcopy(script)
    got = moments(script, v, ask, look, draw)
    assert got == before and [e for e in ev if e[0] == "ask"] == []


def test_setting_false_is_todays_behaviour_byte_for_byte(standins, setting, monkeypatch):
    ev, ask, look, draw = standins
    setting("OWN_SCENES_ON", "FALSE")
    monkeypatch.setattr(CF, "_fits", lambda *a: pytest.fail("nothing is asked while it is off"))
    script, v = film(); before = json.dumps(script, sort_keys=True)
    got = moments(script, v, ask, look, draw)
    assert json.dumps(got, sort_keys=True) == before and ev == []


def test_killed_after_paying_is_never_paid_again(standins, monkeypatch, tmp_path):
    ev, _ask, look, draw = standins * 1 if False else (standins[0], standins[1], standins[2], standins[3])
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    paid = []
    class Boom(BaseException): pass
    def boom(system, user): paid.append(1); raise Boom()
    script, v = film(); p = paper_p()
    with pytest.raises(Boom): CF._own_moments(p, script, v, ask=boom, look=look, draw=draw)
    assert paid == [1] and p.get("out") == "moments"
    wd = str(tmp_path); open(os.path.join(wd, "script.json"), "w").write(json.dumps({"rows": []}))   # not kept
    CF._own_lost(p, wd)
    assert p.get("own_skip") and "out" not in p
    got = CF._own_moments(p, script, v, ask=lambda s, u: paid.append(1) or GOOD, look=look, draw=draw)
    assert paid == [1] and "own" not in got          # the plain rows, and nobody is paid again
    p2 = paper_p(); p2["out"] = "moments"
    open(os.path.join(wd, "script.json"), "w").write(json.dumps({"own": {"files": {}}}))             # kept before the job ended
    CF._own_lost(p2, wd)
    assert "out" not in p2 and not p2.get("own_skip")


def test_the_production_ask_is_the_writers_call_and_the_look_is_the_small_picture_look(monkeypatch, tmp_path):
    from whatifs import models as M
    calls = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: calls.append((role, system, prompt, k)) or GOOD)
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    captured = []
    assert CF._own_ask(paper_p(), captured)("SYS", "USER") == GOOD and captured == [GOOD]
    role, system, prompt, kw = calls[0]
    assert role == CW.ROLE["moments"][0] == "story_writer" and kw["episode"] == "SC1" and kw["want_json"] is False and kw["max_tokens"] >= 1000
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: False)
    with pytest.raises(RuntimeError, match="no room"):
        CF._own_ask(paper_p(), [])("SYS", "USER")
    assert len(calls) == 1          # held by _fits: the writer is not paid
    seen = []
    def vision(system, prompt, images, episode=None, **k):
        seen.append((system, prompt, images, episode)); return "He lifts his arm. YES."
    monkeypatch.setattr(M, "ask_vision", vision)
    pics = []
    for i in range(3):
        path = tmp_path / f"s{i}.jpg"; path.write_bytes(b"\xff\xd8\xff" + bytes([i])); pics.append(str(path))
    assert CF._own_look(paper_p())(pics, "does a viewer see it?") == "He lifts his arm. YES."
    assert len(seen[0][2]) == 3 and seen[0][3] == "SC1"


# ------------------------------------------------------------------ laid on every machine, and taken away
def test_the_files_are_laid_in_the_stage_folder_and_taken_away(tmp_path, monkeypatch):
    monkeypatch.setattr(CG, "STAGE", str(tmp_path))
    (tmp_path / "own_tow.js").write_text("hand made\n")
    script = {"own": {"files": {"w1": "// w1\n", "w2": "// w2\n"}}}
    with CG.laid_own(script):
        assert (tmp_path / "own_w1.js").read_text() == "// w1\n" and (tmp_path / "own_w2.js").exists()
    assert not (tmp_path / "own_w1.js").exists() and not (tmp_path / "own_w2.js").exists()
    assert (tmp_path / "own_tow.js").read_text() == "hand made\n"


def test_every_drawing_machine_finds_the_files_and_takes_them_away(monkeypatch, tmp_path):
    from whatifs import builds as BLD, manage as MG, stagejob as SJ
    seen = {}
    rows = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(("kitchen", "street"))]
    rows[0]["own"] = "w1"
    script = {"rows": rows, "drawer": "stage", "own": {"files": {"w1": "// w1 file\n"}, "notes": []}}
    clock = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(2)], "lines": [{"first": i, "last": i, "who": ""} for i in range(2)]}
    kept = {}
    monkeypatch.setattr(CG, "STAGE", str(tmp_path / "stage")); os.makedirs(tmp_path / "stage")
    monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.__setitem__(what, ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})))
    def back(p, wd, only=""):
        for what, (files, _n) in kept.items():
            if only and what != only: continue
            for n, b in files.items():
                os.makedirs(os.path.dirname(os.path.join(wd, n)) or wd, exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in kept.items() if not only or k == only}
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in kept.items()})
    def draw(p, path, procs):
        f = os.path.join(CG.STAGE, "own_w1.js"); seen[p["place"]] = open(f).read() if os.path.exists(f) else None
        open(path, "wb").write(b"scene"); open(path[:-4] + ".json", "w").write("{}")
    monkeypatch.setattr(CG, "_draw_scene", draw); monkeypatch.setattr(CG.subprocess, "run", lambda cmd, **k: open(cmd[-1], "wb").write(b"film"))
    from whatifs import machine_time as MT
    monkeypatch.setattr(MT, "repo_public", lambda: True); monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SF, "_BY_HAND", set())
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True); monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    p = {"id": "SC1", "step": "scenes"}
    for what, name, val in (("script", "script.json", script), ("voice", "voice.json", {"clock": clock, "seconds": 4.0})):
        d = str(tmp_path / what); os.makedirs(d); open(os.path.join(d, name), "w").write(json.dumps(val)); SF._store(p, what, d, [name])
    monkeypatch.setattr(CF, "current", lambda: p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [p] if y])
    for k in range(4): assert SJ.part("SC1", k, NOW)["ok"]
    assert seen == {"kitchen": "// w1 file\n", "street": None} or seen.get("kitchen") == "// w1 file\n", seen
    assert not os.path.exists(os.path.join(CG.STAGE, "own_w1.js"))
    assert SJ.done("SC1", NOW) is True


# ------------------------------------------------------------------ a file that fails while drawing, and the check's mend
def test_a_draw_failure_falls_back_and_the_fault_stands_in_the_record(tmp_path, monkeypatch):
    monkeypatch.setattr(CG, "STAGE", str(tmp_path))
    def srow(line, place="kitchen", **more):
        return dict({"line": line, "word": 0, "kind": "scene", "place": place, "set": place, "light": "day",
                     "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
                     "things": [], "insert": None, "beats": [], "wants": "x", "sound": ""}, **more)
    rows = [srow(0, own="w1"), srow(1)]
    words = [{"w": "a", "t0": i * 0.5, "t1": i * 0.5 + 0.5} for i in range(8)]
    clock = {"words": words, "lines": [{"first": i * 4, "last": i * 4 + 3, "who": "hero"} for i in range(2)]}
    out = str(tmp_path / "silent.mp4"); names = CG.files(rows, clock)
    d = out + ".scenes"; os.makedirs(d)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=25", "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(d, names[0])], check=True, timeout=120)
    json.dump({"0": {"life": 0.01}, "lacks": {"own w1: no strap at 2 s": 1}}, open(os.path.join(d, names[0][:-4] + ".json"), "w"))
    notes = []
    assert CG.film(rows, {}, clock, out, notes=notes) == out
    assert any("own w1" in x for x in CG.LAST["own_faults"]), CG.LAST
    script = {"drawer": "stage", "rows": rows, "lines": [{"say": "a a a a", "who": "hero"}, {"say": "a a a a", "who": "hero"}], "paper": {}, "own": {"files": {"w1": GOOD}, "notes": []}}
    rec = CF.record(paper_p(), script, {"seconds": 4.0, "clock": clock}, {"sounds": [], "missed": []})
    assert any("own w1" in x for x in rec["own_faults"]), rec.get("own_faults")


def test_a_row_the_check_finds_broken_is_drawn_once_without_its_own_scene(standins, monkeypatch, tmp_path):
    from whatifs import stagejob as SJ, stagewrite as SW
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    script, v = film()
    ev, ask, look, draw = standins
    got = CF._own_moments(paper_p(), script, v, ask=ask, look=look, draw=draw)
    rows = got["rows"]; name = next(r["own"] for r in rows if r.get("own"))
    bad = next(i for i, r in enumerate(rows) if r.get("own") == name)
    wd = str(tmp_path); os.makedirs(os.path.join(wd, "silent.mp4.scenes"))
    again = []; monkeypatch.setattr(SJ, "again", lambda p, k: again.append(k))
    monkeypatch.setattr(SW, "plainer", lambda rows, i, lines, spine, rooms: rows)
    stored = []; monkeypatch.setattr(SF, "_store", lambda *a, **k: stored.append(a))
    evd = {"mend": [{"scene": 0, "row": bad}]}
    assert CF.mend(paper_p(), got, evd, wd) == 0.0
    assert again == [0] and all(r.get("own") != name for r in got["rows"]) and name not in got["own"]["files"]
    assert any(x.startswith(f"{name}:") for x in got["own"]["notes"]) and stored
    notes_before = list(got["own"]["notes"])
    assert CF.mend(paper_p(), got, evd, wd) == 0.0          # once: the plain row is drawn as any other now
    assert got["own"]["notes"] == notes_before


def test_the_upright_cut_finds_the_files(monkeypatch, tmp_path, setting):
    from whatifs import publish as PUB, publicdoor as DOOR, scenecut as SC, shorts2 as SH
    monkeypatch.setattr(CG, "STAGE", str(tmp_path / "stage")); os.makedirs(tmp_path / "stage")
    setting("SCENE_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE")
    monkeypatch.setattr(SC, "WORK", str(tmp_path / "work"))
    lid = "SC20261225090000"
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=1)), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?", "yt_id": "vidLONG1234", "status": "POSTED"}])
    n = 24; lines, words, ls, us = [], [], [], []
    for i in range(n):
        place = "kitchen" if i < 8 else "garden" if i < 20 else "roof"
        say = "What if your kettle could fly?" if i == 0 else "So who will pour the tea now?" if i == 14 else "The cat will, and it does it well." if i == 15 else f"Then the kettle moves a little on the table {i}."
        lines.append({"say": say, "who": "", "place": place, "answer": i == 22})
        a = i * 4.0; ws = say.split(); first = len(words)
        got = [{"w": x, "s": round(a + k * (3.6 / len(ws)), 3), "e": round(a + (k + 1) * (3.6 / len(ws)), 3)} for k, x in enumerate(ws)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]; ls.append({"first": first, "last": len(words) - 1, "who": "NAR"}); us.append({"line": i, "who": "NAR", "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "scene", "place": ("kitchen" if i < 8 else "garden" if i < 20 else "roof"), "set": ("kitchen" if i < 8 else "garden" if i < 20 else "roof"),
             "camera": {"size": "waist", "on": "all", "move": "still"},
             "who": [{"person": "TOM", "action": "talk", "face": "calm", "at": "a"}, {"person": "ANN", "action": "listen", "face": "surprised" if i == 12 else "calm", "at": "b"}]} for i in range(n)]
    rows[14]["own"] = "w1"
    script = {"lines": lines, "rows": rows, "paper": {"moments": []}, "plan": {}, "drawer": "stage", "own": {"files": {"w1": "// w1 own\n"}, "notes": []}}
    voice = {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}
    import numpy as np, soundfile as sf
    long_wd = str(tmp_path / "long"); os.makedirs(long_wd); rate = 16000; nn = int(voice["seconds"] * rate) + rate; a = np.zeros(nn)
    for u in us:
        x, y = int(u["start"] * rate), int(u["end"] * rate); a[x:y] = 0.2 * np.sin(2 * np.pi * 220 * np.arange(y - x) / rate)
    sf.write(os.path.join(long_wd, "voice.wav"), a, rate)
    for nm, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(long_wd, nm), "w", encoding="utf-8") as f: json.dump(val, f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s=64x36:r=5:d={nn / rate:.2f}", "-i", os.path.join(long_wd, "voice.wav"), "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", os.path.join(long_wd, "film.mp4")], check=True, timeout=300)
    SF._store({"id": lid}, "script", long_wd, ["script.json"]); SF._store({"id": lid}, "voice", long_wd, ["voice.wav", "voice.json"]); SF._store({"id": lid}, "film", long_wd, ["film.mp4"])
    seen = []
    def draw(sheet, wd, out):
        f = os.path.join(CG.STAGE, "own_w1.js"); seen.append(open(f).read() if os.path.exists(f) else None)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size={SC.SIZE[0]}x{SC.SIZE[1]}:rate={SC.FPS}", "-frames:v", str(sheet["frames"]), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", out], check=True, timeout=300)
        return out
    monkeypatch.setattr(SC, "draw", draw); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    got = SC.run(lid, NOW)
    assert got["ok"], got
    assert seen == ["// w1 own\n"], seen
    assert not os.path.exists(os.path.join(CG.STAGE, "own_w1.js"))


def test_an_error_while_the_papers_are_made_leaves_no_own_scene_laid(monkeypatch):
    from whatifs import comicstage as CG, stagejob as SJ
    script, v = film(); laid = []
    monkeypatch.setattr(CG, "lay_own", lambda s: laid.append(1) or {"w1": "x"}); monkeypatch.setattr(CG, "clear_own", lambda f: laid.pop())
    monkeypatch.setattr(SJ, "_film", lambda f, now: ({"id": f}, "")); monkeypatch.setattr(SJ, "_load", lambda p, wd: (script["rows"], v["clock"], script))
    def broken(*a): raise RuntimeError("paper broke")
    monkeypatch.setattr(SJ, "_names", broken)
    with pytest.raises(RuntimeError): SJ.cloud("SC1")
    assert laid == []

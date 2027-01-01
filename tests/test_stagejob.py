"""THE STAGE'S DRAWING JOB (26 Dec 2026): the scenes of a film of the stage are drawn by four free machines at once (stage.yml), each scene kept as soon as it is made; the film's own job only waits and joins (whatifs/stagejob.py)."""
import datetime as dt, json, os, yaml
from types import SimpleNamespace
import pytest
from whatifs import builds as BLD, comicstage as CG, core, manage as MG, setfilm as SF, setplan as SPL, stagejob as SJ

NOW = dt.datetime(2026, 12, 30, 9, 0, tzinfo=dt.timezone.utc)
ROWS = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(("kitchen", "street", "bus", "hall", "field"))]
CLOCK = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(5)], "lines": [{"first": i, "last": i, "who": ""} for i in range(5)]}
SCRIPT, V = {"rows": ROWS, "drawer": "stage"}, {"clock": CLOCK, "seconds": 10.0}

@pytest.fixture
def world(monkeypatch, tmp_path):
    """His Drive as a dictionary; the drawer writes a word instead of a film; what was started stands in .sent."""
    class W: kept, sent, drawn, broken, off = {}, [], [], set(), False
    W.kept, W.sent, W.drawn, W.broken = {}, [], [], set()
    def store(p, what, wd, names, note=None): W.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for what, (files, _n) in W.kept.items():
            if only and what != only: continue
            for n, b in files.items(): os.makedirs(os.path.dirname(os.path.join(wd, n)), exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in W.kept.items() if not only or k == only}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in W.kept.items()})
    def draw(p, path, procs):
        if p["place"] in W.broken: raise CG.NotDrawn("12 frames are missing")
        W.drawn.append(p["place"]); open(path, "wb").write(p["place"].encode()); open(path[:-4] + ".json", "w").write("{}")
    monkeypatch.setattr(CG, "_draw_scene", draw); monkeypatch.setattr(CG.subprocess, "run", lambda cmd, **k: SimpleNamespace(stdout='{"streams":[{"nb_read_packets":"25","r_frame_rate":"25/1"}]}') if cmd[0] == "ffprobe" else open(cmd[-1], "wb").write(b"film"))      # RULES 38 (b): the join reads each scene's frames first
    from whatifs import machine_time as MT; monkeypatch.setattr(MT, "repo_public", lambda: True)
    monkeypatch.setattr(BLD, "dispatch", lambda w, i, ref="main": W.sent.append((w, i)) or True); monkeypatch.setattr(MG, "paused", lambda: W.off); monkeypatch.setattr(SF, "_BY_HAND", set())
    W.p = {"id": "SC1", "step": "scenes"}; W.wd = lambda n: str(tmp_path / n); monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    store(W.p, "script", *(lambda d: (d, ["script.json"]))(_dump(tmp_path, "script.json", SCRIPT))); store(W.p, "voice", *(lambda d: (d, ["voice.json"]))(_dump(tmp_path, "voice.json", V)))
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "current", lambda: W.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [W.p] if y]); return W

def _dump(d, n, v): open(d / n, "w").write(json.dumps(v)); return str(d)

def test_the_film_asks_for_four_machines_once_and_waits(world):
    for h in (0, 0.9):
        with pytest.raises(SF.Waits, match="drawn"): SJ.scenes(world.p, SCRIPT, V, world.wd("a"), NOW + dt.timedelta(hours=h))
    assert world.sent == [("stage.yml", {"film": "SC1", "road": "machines"})] and world.drawn == []

def test_each_machine_draws_its_share_and_keeps_each_scene_at_once(world):
    for k in range(4): assert SJ.part("SC1", k, NOW)["ok"]
    assert sorted(world.drawn) == ["bus", "field", "hall", "kitchen", "street"] and sorted(k for k in world.kept if k.startswith("scene")) == [f"scene{i:03d}" for i in range(5)]
    out = SJ.scenes(world.p, SCRIPT, V, world.wd("b"), NOW); assert open(out, "rb").read() == b"film" and len(world.drawn) == 5 and world.sent == []      # all there: joined, nobody asked

def test_a_scene_that_failed_does_not_take_the_others_with_it_and_is_asked_again(world):
    world.broken = {"bus"}; got = [SJ.part("SC1", k, NOW) for k in range(4)]; assert sum(not g["ok"] for g in got) == 1 and len([k for k in world.kept if k.startswith("scene")]) == 4
    with pytest.raises(SF.Waits): SJ.scenes(world.p, SCRIPT, V, world.wd("c"), NOW)
    world.broken = set(); world.drawn.clear(); [SJ.part("SC1", k, NOW) for k in range(4)]; assert world.drawn == ["bus"] and SJ.scenes(world.p, SCRIPT, V, world.wd("c"), NOW)

def test_a_run_that_brought_no_end_is_asked_again_after_an_hour_and_three_times_at_most(world):
    t = NOW
    for n in range(1, 4):
        with pytest.raises(SF.Waits): SJ.scenes(world.p, SCRIPT, V, world.wd("d"), t)
        assert len(world.sent) == n; t += dt.timedelta(hours=1, minutes=1)
    with pytest.raises(SF.Waits, match="last start"): SJ.scenes(world.p, SCRIPT, V, world.wd("d"), t)      # a run may take 150 minutes: no paid film is given up while it draws
    t += dt.timedelta(hours=2)
    with pytest.raises(SF.Held, match="three"): SJ.scenes(world.p, SCRIPT, V, world.wd("d"), t)

def test_a_new_round_of_mends_has_its_own_three_starts(world):
    world.p.update(draws=3, drawing=core.iso(NOW - dt.timedelta(hours=9)), draw_round=0, rounds=1)
    with pytest.raises(SF.Waits): SJ.scenes(world.p, SCRIPT, V, world.wd("e"), NOW)
    assert world.p["draws"] == 1 and world.p["draw_round"] == 1

def test_github_said_no_is_no_start(world, monkeypatch):
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False)
    with pytest.raises(SF.Waits, match="not start"): SJ.scenes(world.p, SCRIPT, V, world.wd("f"), NOW)
    assert not world.p.get("drawing") and not world.p.get("draws")

def test_paused_machines_draw_nothing_but_a_film_by_hand(world):
    world.off = True; assert SJ.part("SC1", 0, NOW)["ok"] is False and world.drawn == []
    world.p["hand"] = True; assert SJ.part("SC1", 0, NOW)["ok"]

def test_another_film_or_none_draws_nothing(world):
    assert SJ.part("SC2", 0, NOW)["ok"] is False and SJ.part("../x", 0, NOW)["ok"] is False and world.drawn == []

def test_the_last_machine_wakes_the_film_only_when_all_is_there(world):
    assert SJ.done("SC1", NOW) is False and [x[0] for x in world.sent] == ["stage.yml"]; world.sent.clear(); [SJ.part("SC1", k, NOW) for k in range(4)]; assert SJ.done("SC1", NOW) is True and world.sent == [("special.yml", {"kind": "set"})]
    world.sent.clear(); world.p["hand"] = True; SJ.done("SC1", NOW); assert world.sent == [("special.yml", {"kind": "set", "rehearse": "true"})]

def test_the_workflow_gives_the_machines_no_paid_key_and_names_four():
    root = os.path.dirname(os.path.dirname(os.path.abspath(SJ.__file__))); txt = open(os.path.join(root, ".github", "workflows", "stage.yml"), encoding="utf-8").read(); y = yaml.safe_load(txt); draw = y["jobs"]["draw"]
    assert draw["strategy"] == {"fail-fast": False, "matrix": {"part": [0, 1, 2, 3]}} and SJ.MACHINES == 4 and draw["timeout-minutes"] <= 150 and y["jobs"]["done"]["needs"] == ["cloud", "draw"]
    for k in ("ANTHROPIC", "GEMINI", "FAL", "ELEVEN", "META", "WA_"): assert k not in txt
    assert y["permissions"] == {"contents": "read"} and "npm ci --ignore-scripts" in txt and "mesa-vulkan-drivers" in txt and '"$FILM"' in txt      # the film's id goes in as a value, never as words of the script


def test_the_checks_have_the_graphics_driver_the_stage_draws_on():
    """29 Dec 2026: the pull request's own checks ran the stage's tests on a machine without it: "Error creating WebGL context", one part red after ninety minutes."""
    import yaml
    from pathlib import Path
    y = yaml.safe_load((Path(__file__).resolve().parents[1] / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8"))
    steps = [s for j in y["jobs"].values() for s in j["steps"]]
    assert any("npm ci" in str(s.get("run")) for s in steps)
    assert [s for s in steps if str(s.get("uses", "")).endswith("/ffmpeg") and "mesa-vulkan-drivers" in str((s.get("with") or {}).get("extra"))]

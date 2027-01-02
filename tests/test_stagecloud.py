"""THE STAGE DRAWN ON MODAL'S ORDINARY PROCESSORS (26 Dec 2026): once the code is private every minute of GitHub's machines is counted, so the scenes of a film are drawn there, inside the month's free credit; GitHub's four
machines are the second road. The client's process, its clock, node and ffmpeg are the real ones; Modal's client (tests/fake_modal) and the drawer (a script that lays down one picture over and over) are stand-ins. No key, no money."""
import datetime as dt, json, os, sys, yaml
import pytest
from PIL import Image
from whatifs import builds as BLD, cloud_stage as CS, comicstage as CG, core, freemotion as FM, machine_time as MT, manage as MG, setfilm as SF, setplan as SPL, stagejob as SJ

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FAKES = os.path.join(ROOT, "tests", "fake_modal")
KEYS = {"MODAL_TOKEN_ID": "ak-made-up-for-tests", "MODAL_TOKEN_SECRET": "as-made-up-for-tests"}
NOW = dt.datetime(2027, 1, 12, 9, 0, tzinfo=dt.timezone.utc)
PLACES = ("kitchen", "street", "bus")
ROWS = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(PLACES)]
CLOCK = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(3)], "lines": [{"first": i, "last": i, "who": ""} for i in range(3)]}
DRAW = """import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const a = Object.fromEntries(process.argv.slice(2).map(s => s.split(/=(.*)/s).slice(0, 2))), base = path.dirname(fileURLToPath(import.meta.url)), p = JSON.parse(fs.readFileSync(a.paper, 'utf8')); fs.mkdirSync(a.out, { recursive: true });
fs.appendFileSync(path.join(base, 'asked.txt'), `${p.place} ${a.gl} ${a.w || ''}\\n`);
const bad = p.place === process.env.BAD || fs.existsSync(path.join(base, 'bad_' + p.place)) || (a.gl === 'vk' && fs.existsSync(path.join(base, 'novk')));
if (!bad) for (let i = 0; i < p.frames; i++) fs.copyFileSync(path.join(base, a.w ? 'small.jpg' : 'one.jpg'), path.join(a.out, 'f' + String(i).padStart(5, '0') + '.jpg'));
fs.writeFileSync(path.join(a.out, 'notes.json'), JSON.stringify({ 0: { cam: 'wide' }, lacks: {} }));
console.log(JSON.stringify({ frames: bad ? 0 : p.frames, missing: bad ? p.frames : 0, black: 0, restarts: 0, seconds: 0.1, why: bad ? 'too many starts' : '' }));"""


class World: pass

@pytest.fixture
def w(monkeypatch, tmp_path, setting):
    W = World(); W.kept, W.sent, W.public, W.log, W.cfg = {}, [], False, str(tmp_path / "machines.jsonl"), {}
    stage = tmp_path / "drawer"; stage.mkdir(); (stage / "draw.mjs").write_text(DRAW); Image.new("RGB", (1920, 1080), (200, 120, 60)).save(stage / "one.jpg"); Image.new("RGB", (1280, 720), (200, 120, 60)).save(stage / "small.jpg"); (stage / "package.json").write_text("{}"); W.stage = stage
    monkeypatch.setattr(CG, "STAGE", str(stage)); monkeypatch.setattr(CG, "stage_mark", lambda place: "m")
    def store(p, what, wd, names, note=None): W.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for what, (files, _n) in W.kept.items():
            if only and what != only: continue
            for n, b in files.items(): os.makedirs(os.path.dirname(os.path.join(wd, n)), exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in W.kept.items()}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in W.kept.items()})
    monkeypatch.setattr(BLD, "dispatch", lambda f, i, ref="main": W.sent.append((f, i)) or True); monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    monkeypatch.setattr(MT, "repo_public", lambda: W.public); monkeypatch.setattr(MT, "held", lambda *a, **k: W.sent.append(("held", a[0])))
    for n, v in (("script.json", {"rows": ROWS, "drawer": "stage"}), ("voice.json", {"clock": CLOCK, "seconds": 6.0})): (tmp_path / n).write_text(json.dumps(v)); store(None, n[:-5], str(tmp_path), [n])
    from whatifs import comicfilm as CF
    W.p = {"id": "SC1", "step": "scenes"}; monkeypatch.setattr(CF, "current", lambda: W.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [W.p] if y])
    for k, v in KEYS.items(): monkeypatch.setenv(k, v)
    monkeypatch.setattr(FM, "_py", lambda: sys.executable); real = FM._env
    monkeypatch.setattr(FM, "_env", lambda: dict({k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "TEMP", "TMP")}, **real(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(W.cfg), FAKE_MODAL_LOG=W.log))
    W.ask = lambda now=NOW: SJ.scenes(W.p, {"rows": ROWS}, {"clock": CLOCK}, str(tmp_path / "film"), now)
    W.rows = lambda: core.store().rows("Free_Motion"); W.starts = lambda: [json.loads(x) for x in open(W.log)] if os.path.exists(W.log) else []; W.setting = setting; W.tmp = tmp_path
    return W

def scenes_kept(w): return sorted(k for k in w.kept if k.startswith("scene"))


# ------------------------------------------------------------------ which road
@pytest.mark.parametrize("public,cell,want", [(True, "auto", "machines"), (False, "auto", "modal"), (None, "auto", "machines"), (True, "modal", "modal"), (False, "machines", "machines"), (False, "nonsense", "modal")])
def test_the_road_follows_the_code_s_visibility_and_one_cell(w, public, cell, want):
    w.public = public; w.setting("STAGE_ROAD", cell)
    with pytest.raises(SF.Waits): w.ask()
    assert w.sent == [("stage.yml", {"film": "SC1", "road": want})]

def test_the_last_of_the_three_starts_is_always_github_s(w):
    for n in range(3):
        with pytest.raises(SF.Waits): w.ask(NOW + dt.timedelta(hours=1.1 * n))
    assert [x[1]["road"] for x in w.sent] == ["modal", "modal", "machines"]


# ------------------------------------------------------------------ the scenes come home
def test_the_scenes_are_drawn_over_there_and_each_is_kept(w):
    r = SJ.cloud("SC1", NOW); assert r["ok"] and r["made"] == 3 and scenes_kept(w) == ["scene000", "scene001", "scene002"]
    names = CG.files(ROWS, CLOCK); files, note = w.kept["scene001"]; assert note == {"file": names[1]} and len(files) == 2
    film = [b for n, b in files.items() if n.endswith(".mp4")][0]; (w.tmp / "x.mp4").write_bytes(film); assert SJ._shape(str(w.tmp / "x.mp4")) == (1920, 1080, 50)
    assert json.loads([b for n, b in files.items() if n.endswith(".json")][0]) == {"1": {"cam": "wide"}, "lacks": {}}      # its notes, by the film's row
    assert [x["name"] for x in w.starts()] == ["scene_it"] * 3 and all(not x["gpu"] and x["max_containers"] == CS.MACHINES for x in w.starts())
    assert SJ.cloud("SC1", NOW)["made"] == 0 and len(w.starts()) == 3      # all there: no machine is asked for

def test_a_scene_that_failed_there_does_not_take_the_others_with_it(w):
    (w.stage / "bad_street").write_text(""); r = SJ.cloud("SC1", NOW)
    assert not r["ok"] and r["failed"] == [1] and scenes_kept(w) == ["scene000", "scene002"]

def test_a_machine_without_the_quick_engine_draws_with_the_slow_one(w):
    (w.stage / "novk").write_text(""); assert SJ.cloud("SC1", NOW)["ok"]


# ------------------------------------------------------------------ the money
def test_the_row_stands_at_its_most_before_a_machine_is_asked_for_and_is_closed_after(w, monkeypatch):
    real, seen, st = FM._child, [], core.store()
    def child(*a, **k): seen.append([dict(r) for r in st.rows("Free_Motion")]); return real(*a, **k)
    monkeypatch.setattr(FM, "_child", child); SJ.cloud("SC1", NOW); a, b = seen[-1][-1], w.rows()[-1]      # the call before it only asked the meter
    assert a["state"] == "open" and float(a["usd"]) == float(a["usd_most"]) > 0 and b["state"] == "closed" and 0 < float(b["usd"]) < float(b["usd_most"]) and int(b["used"]) == 3

def test_the_month_s_stop_is_asked_before_a_machine_is(w):
    core.store().append("Free_Motion", [{"run": "OLD", "month": FM.month(), "state": "closed", "usd_most": 27.999, "usd": 27.999}])
    r = SJ.cloud("SC1", NOW); assert not r["ok"] and r["why"] == "credit" and w.starts() == [] and len(w.rows()) == 1

@pytest.mark.parametrize("cfg,why", [({"refuse": "PermissionDeniedError"}, "refused"), ({"start_error": "AuthError"}, "refused"), ({"meter": 29.9}, "credit"), ({"broken": True}, "crash")])
def test_modal_says_no_and_github_draws_the_same_day(w, cfg, why):
    with pytest.raises(SF.Waits): w.ask()
    w.cfg = cfg; r = SJ.cloud("SC1", NOW); assert not r["ok"] and r["why"] == why and scenes_kept(w) == []
    w.sent.clear(); assert SJ.done("SC1", NOW) is False and w.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]      # asked again at once, on the other road

def test_no_key_no_machine(w, monkeypatch):
    monkeypatch.delenv("MODAL_TOKEN_ID"); assert SJ.cloud("SC1", NOW)["why"] == "key" and w.rows() == []

def test_nothing_of_the_client_s_words_reaches_our_log(w, capsys):
    w.cfg = {"refuse": "PermissionDeniedError"}; SJ.cloud("SC1", NOW); out = "".join(capsys.readouterr()); assert "his-private-workspace" not in out and "made-up" not in out


# ------------------------------------------------------------------ asked again at once, and the room
def test_a_missing_scene_is_asked_for_again_at_once_three_times_at_most(w):
    with pytest.raises(SF.Waits): w.ask()
    for _ in range(3): SJ.done("SC1", NOW)
    assert len(w.sent) == 3
    with pytest.raises(SF.Waits, match="last start"): w.ask(NOW + dt.timedelta(hours=1.1))      # the third start may still be drawing: 2.75 hours after it the film is held
    with pytest.raises(SF.Held): w.ask(NOW + dt.timedelta(hours=2.8))

def test_all_there_starts_the_film_s_own_job(w):
    SJ.cloud("SC1", NOW); assert SJ.done("SC1", NOW) and w.sent == [("special.yml", {"kind": "set"})]

def _count(monkeypatch, left, reserve=5.0): monkeypatch.setattr(MT, "reading", lambda now=None: {"fresh": True, "used": 10.0, "limit": 53.0, "left": left, "reserve": reserve, "renew": dt.date(2027, 2, 1)})

def test_no_room_on_the_machines_no_drawing_and_he_is_told(w, monkeypatch):
    _count(monkeypatch, 5.1)
    with pytest.raises(SF.Waits, match="machine time"): w.ask()
    assert w.sent == [("held", "produce")] and not w.p.get("draws")
    w.public = True; w.sent.clear()      # public: GitHub's machines cost nothing
    with pytest.raises(SF.Waits, match="drawn"): w.ask()
    assert w.sent[0][0] == "stage.yml"

def test_room_enough(w, monkeypatch):
    _count(monkeypatch, 6.5)
    with pytest.raises(SF.Waits, match="drawn"): w.ask()

def test_github_draws_smaller_once_its_minutes_are_counted(w, monkeypatch):
    seen = []; monkeypatch.setattr(CG, "draw", lambda rows, clock, k, path, size=(): seen.append(size) or (open(path, "wb").write(b"x"), open(path[:-4] + ".json", "w").write("{}")))
    SJ.part("SC1", 0, NOW); assert seen and set(seen) == {(1280, 720)}
    w.kept = {k: v for k, v in w.kept.items() if not k.startswith("scene")}; seen.clear(); w.public = True; SJ.part("SC1", 0, NOW); assert set(seen) == {()}

def test_a_smaller_scene_leaves_in_the_film_s_own_shape(w, monkeypatch):
    monkeypatch.setattr(CG, "ready", lambda: None); p = str(w.tmp / "s.mp4"); CG.draw(ROWS, CLOCK, 0, p, size=(1280, 720)); assert SJ._shape(p) == (1920, 1080, 50) and "1280" in (w.stage / "asked.txt").read_text()


# ------------------------------------------------------------------ the job
def test_the_job_has_both_roads_and_the_two_keys_stand_on_one_step_only():
    txt = open(os.path.join(ROOT, ".github", "workflows", "stage.yml"), encoding="utf-8").read(); y = yaml.safe_load(txt); jobs = y["jobs"]
    assert set(jobs) == {"cloud", "draw", "done"} and jobs["cloud"]["if"] == "${{ inputs.road == 'modal' }}" and jobs["draw"]["if"] == "${{ inputs.road != 'modal' }}" and jobs["done"]["needs"] == ["cloud", "draw"] and "!cancelled()" in jobs["done"]["if"]
    for n, job in jobs.items():
        for s in job["steps"]: assert ("MODAL_TOKEN_ID" in (s.get("env") or {})) == ("stage \"$FILM\" cloud" in str(s.get("run"))), n
    assert "MODAL" not in str(y.get("env")) and txt.count("MODAL_TOKEN_SECRET }}") == 1 and f"modal=={FM.CLIENT}" in txt
    assert (y.get("on") or y[True])["workflow_dispatch"]["inputs"]["road"]["default"] == "machines"

def test_the_sum_of_a_whole_film_fits_the_free_month_many_times():
    jobs = [{"frames": n} for n in [900] * 12 + [1500] * 2 + [450]]; assert sum(j["frames"] for j in jobs) >= 14000
    assert 0.1 < CS.film_usd(jobs) < 1.2

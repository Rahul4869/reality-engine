"""THE FREE MACHINES' MONTH NEVER STOPS A FILM (27 Dec 2026): a stage film keeps its own out rate in its script, chosen once before its first scene is drawn. Public code (GitHub free) draws at the cell; on Modal's road the rate falls only to 30, then 25, as the free month thins -- never lower, never a wait. Modal's seconds a picture are measured from closed orders and replace the shipped estimate from the second order on."""
import datetime as dt, json, os, sys
import pytest
from PIL import Image
from whatifs import builds as BLD, cloud_stage as CD, comicstage as CG, core, freemotion as FM, governor as G, machine_time as MT, manage as MG, scenecut as SC, setfilm as SF, stagejob as SJ

NOW = dt.datetime(2027, 1, 12, 9, 0, tzinfo=dt.timezone.utc)
ROWS = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(("kitchen", "street", "bus"))]
CLOCK = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(3)], "lines": [{"first": i, "last": i, "who": ""} for i in range(3)]}


def long_film(seconds=600):
    """One scene a row, places changing every row: a ten-minute film's shape."""
    rows = [{"line": i, "word": 0, "kind": "scene", "place": "kitchen" if i % 2 else "street",
             "light": "day", "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
             "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
             "things": [], "insert": None, "beats": [], "wants": "he must wait", "sound": ""} for i in range(seconds // 10)]
    ck = {"words": [{"w": "w", "t0": float(i), "t1": float(i + 1)} for i in range(seconds)],
          "lines": [{"first": i * 10, "last": i * 10 + 9, "who": ""} for i in range(seconds // 10)]}
    return rows, ck


LONG_ROWS, LONG_CLOCK = long_film()


class Month:
    public, left, planned, done = True, 28.0, 20, 0


@pytest.fixture
def month(monkeypatch, setting):
    M = Month(); M.public, M.left, M.planned, M.done = True, 28.0, 20, 0
    setting("STAGE_OUT_FPS", "60"); setting("STAGE_ROAD", "auto"); setting("STAGE_FRAME_S", "")
    monkeypatch.setattr(MT, "repo_public", lambda: M.public)
    monkeypatch.setattr(FM, "credit_left", lambda: M.left)
    monkeypatch.setattr(G, "max_long_videos", lambda: M.planned)
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: M.done)
    return M


# ------------------------------------------------------------------ the choice
def test_public_code_costs_nothing_and_takes_the_cell(month):
    month.public = True; month.left = 0.0
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK) == 60


def test_the_cell_while_the_others_still_fit_at_30_no_longer_30_as_soon_as_all_do_not_fit_at_the_cell(month, monkeypatch):
    month.public = False; month.left = 28.0; month.planned = 20
    monkeypatch.setattr(SJ, "_film_usd_at", lambda rows, clock, rate: {60: 1.65, 30: 0.93}.get(rate, 0.80))
    rates, spent = [], 0.0
    for done in range(20):
        month.done, month.left = done, 28.0 - spent
        rates.append(SJ.choose_rate(LONG_ROWS, LONG_CLOCK)); spent += {60: 1.65, 30: 0.93}.get(rates[-1], 0.80)
    assert rates[0] == 60 and rates[-1] >= 30 and 30 in rates and len(rates) == 20 and spent < 28.0, (rates, spent)


def test_private_a_month_that_cannot_carry_this_film_at_the_cell_and_the_rest_at_30_takes_30(month, monkeypatch):
    monkeypatch.setattr(SJ, "_film_usd_at", lambda rows, clock, rate: {60: 1.65, 30: 0.93}.get(rate, 0.80))
    month.public = False; month.left = 20.0; month.planned, month.done = 20, 0
    assert CD.frame_s() == CD.FRAME_S == 0.32
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK) == 30


def test_private_with_a_measured_015_seconds_a_picture_takes_60(month, setting):
    month.public = False; month.left = 28.0; month.planned, month.done = 20, 0
    setting("STAGE_FRAME_S", "0.15")
    assert CD.frame_s() == 0.15
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK) == 60


def test_the_last_film_of_a_nearly_empty_month_takes_25(month):
    month.public = False; month.planned, month.done = 20, 19
    at30, at25 = SJ._film_usd_at(LONG_ROWS, LONG_CLOCK, 30), SJ._film_usd_at(LONG_ROWS, LONG_CLOCK, 25)
    month.left = (at30 + at25) / 2 * 1.1
    assert at25 * 1.1 < month.left < at30 * 1.1
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK) == 25


def test_a_film_begun_at_60_stays_at_60(month):
    month.public = False; month.left = 0.0
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK, {"out_fps": 60}) == 60
    assert SJ.choose_rate(LONG_ROWS, LONG_CLOCK, {"out_fps": 25}) == 25


def test_no_rate_kept_is_the_cell_and_names_carry_the_rate(month):
    assert CG.files(ROWS, CLOCK) == CG.files(ROWS, CLOCK, out=60)
    assert CG.files(ROWS, CLOCK, out=30) != CG.files(ROWS, CLOCK, out=60)
    assert CG.paper(ROWS, CLOCK, 0)["out_fps"] == 60


# ------------------------------------------------------------------ measured seconds a picture
def test_the_measured_figure_is_the_middle_of_the_last_five_clamped(setting):
    setting("STAGE_FRAME_S", "0.10,0.20,0.15,9,0.01,0.30")
    assert CD.frame_s() == 0.20
    setting("STAGE_FRAME_S", "2"); assert CD.frame_s() == 1.0
    setting("STAGE_FRAME_S", "0.01"); assert CD.frame_s() == 0.05
    setting("STAGE_FRAME_S", ""); assert CD.measured_frame_s() is None and CD.frame_s() == CD.FRAME_S


def test_the_measured_figure_comes_from_the_seconds_the_machines_report():
    scenes = {"0": {"s": 30.0, "fault": ""}, "1": {"s": 99.0, "fault": "boom"}, "2": {"s": 15.0, "fault": ""}}
    assert CD.order_frame_s(scenes, {0: 200, 1: 900, 2: 100}) == pytest.approx(0.15)
    assert CD.order_frame_s({"0": {"s": 3.0, "fault": "boom"}}, {0: 100}) is None


def test_the_measured_figure_replaces_frame_s_in_the_money_sums(setting):
    jobs = [{"frames": 1000, "paper": {"out_fps": 25, "fps": 25}}]
    setting("STAGE_FRAME_S", ""); shipped = CD.film_usd(jobs)
    setting("STAGE_FRAME_S", "0.15")
    assert CD.order_s(jobs) == pytest.approx(1.3 * (CD.START_S + 1000 * 0.15))
    assert CD.film_usd(jobs) < shipped


# ------------------------------------------------------------------ the film's own road (scenes asked, machines drawing)
class World: pass


@pytest.fixture
def world(monkeypatch, tmp_path, setting):
    W = World(); W.kept, W.sent, W.drawn, W.public, W.left, W.planned, W.done = {}, [], [], True, 28.0, 20, 0
    def store(p, what, wd, names, note=None): W.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for what, (files, _n) in W.kept.items():
            if only and what != only: continue
            for n, b in files.items(): os.makedirs(os.path.dirname(os.path.join(wd, n)), exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in W.kept.items()}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back)
    monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in W.kept.items()})
    def draw_scene(p, path, procs, size=()):
        W.drawn.append(p); open(path, "wb").write(b"scene"); open(path[:-4] + ".json", "w").write("{}")
    monkeypatch.setattr(CG, "_draw_scene", draw_scene)
    monkeypatch.setattr(MT, "repo_public", lambda: W.public)
    monkeypatch.setattr(FM, "credit_left", lambda: W.left)
    monkeypatch.setattr(G, "max_long_videos", lambda: W.planned)
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: W.done)
    monkeypatch.setattr(BLD, "dispatch", lambda f, i, ref="main": W.sent.append((f, i)) or True)
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work"))
    from whatifs import comicfilm as CF
    W.p = {"id": "SC1", "step": "scenes"}; monkeypatch.setattr(CF, "current", lambda: W.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [W.p] if y])
    W.tmp = tmp_path; W.setting = setting
    def keep(script):
        d = tmp_path / "seed"; d.mkdir(exist_ok=True); (d / "script.json").write_text(json.dumps(script)); store(W.p, "script", str(d), ["script.json"])
    W.keep_script = keep
    (tmp_path / "voice.json").write_text(json.dumps({"clock": CLOCK, "seconds": 6.0}))
    store(W.p, "voice", str(tmp_path), ["voice.json"])
    setting("STAGE_ROAD", "auto"); setting("STAGE_FRAME_S", "")
    return W


def test_a_film_begun_at_60_is_drawn_at_60_by_the_machines(world):
    world.setting("STAGE_OUT_FPS", "25"); world.public = False; world.left = 0.0
    world.keep_script({"rows": ROWS, "out_fps": 60})
    for k in range(4): assert SJ.part("SC1", k, NOW)["ok"], k
    assert world.drawn and {p["out_fps"] for p in world.drawn} == {60}
    names = CG.files(ROWS, CLOCK, out=60)
    kept = {k: n for k, (_f, n) in world.kept.items() if k.startswith("scene")}
    assert [kept[k].get("file") for k in sorted(kept)] == names


def test_a_lesser_rate_stands_in_the_film_record_and_the_weekly_mail(world):
    world.setting("STAGE_OUT_FPS", "60"); world.public = False; world.left = 0.5; world.planned, world.done = 20, 0
    rows5 = [{"line": i, "word": 0, "kind": "scene", "place": p} for i, p in enumerate(("kitchen", "street", "bus", "hall", "field"))]
    ck5 = {"words": [{"w": "a", "t0": i * 2.0, "t1": i * 2.0 + 2.0} for i in range(5)], "lines": [{"first": i, "last": i, "who": ""} for i in range(5)]}
    world.keep_script({"rows": rows5})
    script = {"rows": rows5}
    with pytest.raises(SF.Waits): SJ.scenes(world.p, script, {"clock": ck5}, str(world.tmp / "film"), NOW)
    assert script["out_fps"] == 30
    line = script.get("out_fps_note") or ""
    assert "30" in line and "60" in line
    assert "30" in str(world.p.get("out_note") or "")
    said = json.loads(world.kept["script"][0]["script.json"])
    assert said["out_fps"] == 30
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("tier") == "week"]
    assert any("30" in str(r.get("text") or "") and "60" in str(r.get("text") or "") for r in rows)
    with pytest.raises(SF.Waits): SJ.scenes(world.p, script, {"clock": ck5}, str(world.tmp / "film"), NOW + dt.timedelta(minutes=30))
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("tier") == "week" and "30" in str(r.get("text") or "")]
    assert len(rows) == 1


# ------------------------------------------------------------------ a Short cut from the film
def _short_script(seconds, fps_out):
    n = max(2, seconds // 2)
    rows = [{"line": i, "word": 0, "kind": "scene", "place": "kitchen", "light": "day",
             "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
             "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
             "things": [], "insert": None, "beats": [], "wants": "he must wait", "sound": ""} for i in range(n)]
    words = [{"w": "w", "t0": i * 0.5, "t1": i * 0.5 + 0.5} for i in range(n * 4)]
    voice = {"clock": {"words": words, "lines": [{"first": i * 4, "last": i * 4 + 3, "who": "hero"} for i in range(n)]},
             "units": [{"line": i, "who": "hero", "words": [{"w": "w", "s": float(i * 2), "e": float(i * 2 + 2)}]} for i in range(n)]}
    script = {"lines": [{"say": "He waits here now.", "who": "hero", "place": "kitchen"} for _ in range(n)], "rows": rows}
    if fps_out: script["out_fps"] = fps_out
    return script, voice, {"t0": 0.0, "t1": float(seconds), "pre": False, "w": 0, "s": 0, "i": 0, "j": n - 1}


def test_a_scene_short_takes_the_cell_while_its_own_cost_is_small(setting):
    setting("STAGE_OUT_FPS", "60"); setting("STAGE_FRAME_S", "")
    script, voice, c = _short_script(8, 25)
    assert SC.paper(script, voice, c)["out_fps"] == 60


def test_a_scene_short_takes_the_films_rate_when_its_own_cost_is_not_small(setting):
    setting("STAGE_OUT_FPS", "60"); setting("STAGE_FRAME_S", "1.0")
    script, voice, c = _short_script(58, 25)
    assert SC.paper(script, voice, c)["out_fps"] == 25


# ------------------------------------------------------------------ drawn on the fake Modal
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FAKES = os.path.join(ROOT, "tests", "fake_modal")
DRAW = """import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const a = Object.fromEntries(process.argv.slice(2).map(s => s.split(/=(.*)/s).slice(0, 2))), base = path.dirname(fileURLToPath(import.meta.url)), p = JSON.parse(fs.readFileSync(a.paper, 'utf8')); fs.mkdirSync(a.out, { recursive: true });
const bad = p.place === process.env.BAD || fs.existsSync(path.join(base, 'bad_' + p.place)) || (a.gl === 'vk' && fs.existsSync(path.join(base, 'novk')));
if (!bad) for (let i = 0; i < p.frames; i++) fs.copyFileSync(path.join(base, a.w ? 'small.jpg' : 'one.jpg'), path.join(a.out, 'f' + String(i).padStart(5, '0') + '.jpg'));
fs.writeFileSync(path.join(a.out, 'notes.json'), JSON.stringify({ 0: { cam: 'wide' }, lacks: {} }));
console.log(JSON.stringify({ frames: bad ? 0 : p.frames, missing: bad ? p.frames : 0, black: 0, restarts: 0, seconds: 0.1, why: bad ? 'too many starts' : '' }));"""


@pytest.fixture
def cloudw(monkeypatch, tmp_path, setting):
    W = World(); W.kept, W.log, W.cfg, W.left, W.planned, W.done = {}, str(tmp_path / "machines.jsonl"), {}, 28.0, 20, 0
    stage = tmp_path / "drawer"; stage.mkdir(); (stage / "draw.mjs").write_text(DRAW)
    Image.new("RGB", (1920, 1080), (200, 120, 60)).save(stage / "one.jpg"); Image.new("RGB", (1280, 720), (200, 120, 60)).save(stage / "small.jpg")
    (stage / "package.json").write_text("{}"); W.stage = stage; W.tmp = tmp_path; W.setting = setting
    monkeypatch.setattr(CG, "STAGE", str(stage)); monkeypatch.setattr(CG, "stage_mark", lambda place: "m")
    def store(p, what, wd, names, note=None): W.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})
    def back(p, wd, only=""):
        for what, (files, _n) in W.kept.items():
            if only and what != only: continue
            for n, b in files.items(): os.makedirs(os.path.dirname(os.path.join(wd, n)), exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in W.kept.items()}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back)
    monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in W.kept.items()})
    monkeypatch.setattr(BLD, "dispatch", lambda f, i, ref="main": True); monkeypatch.setattr(MG, "paused", lambda: False)
    monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SJ, "_keep", lambda p: None)
    monkeypatch.setattr(MT, "repo_public", lambda: False)
    monkeypatch.setattr(FM, "credit_left", lambda: W.left)
    monkeypatch.setattr(G, "max_long_videos", lambda: W.planned)
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: W.done)
    from whatifs import comicfilm as CF
    W.p = {"id": "SC1", "step": "scenes"}; monkeypatch.setattr(CF, "current", lambda: W.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [W.p] if y])
    def keep(script):
        d = tmp_path / "seed"; d.mkdir(exist_ok=True); (d / "script.json").write_text(json.dumps(script)); store(W.p, "script", str(d), ["script.json"])
    W.keep_script = keep
    (tmp_path / "voice.json").write_text(json.dumps({"clock": CLOCK, "seconds": 6.0})); store(W.p, "voice", str(tmp_path), ["voice.json"])
    for k, v in {"MODAL_TOKEN_ID": "ak-made-up-for-tests", "MODAL_TOKEN_SECRET": "as-made-up-for-tests"}.items(): monkeypatch.setenv(k, v)
    monkeypatch.setattr(FM, "_py", lambda: sys.executable); real = FM._env
    monkeypatch.setattr(FM, "_env", lambda: dict({k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "TEMP", "TMP")}, **real(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(W.cfg), FAKE_MODAL_LOG=W.log))
    setting("STAGE_ROAD", "auto")
    return W


def _jobs_at(rows, clock, rate):
    return [{"frames": CG.paper(rows, clock, k, out=rate)["out_frames"], "paper": CG.paper(rows, clock, k, out=rate)} for k in range(len(CG.scenes(rows)))]


def test_the_last_film_of_a_nearly_empty_month_is_drawn_at_25_over_there(cloudw):
    cloudw.setting("STAGE_OUT_FPS", "60"); cloudw.setting("STAGE_FRAME_S", "")
    cloudw.planned, cloudw.done = 20, 19
    at30, at25 = CD.film_usd(_jobs_at(ROWS, CLOCK, 30)), CD.film_usd(_jobs_at(ROWS, CLOCK, 25))
    cloudw.left = (at30 + at25) / 2 * 1.1
    assert at25 * 1.1 <= cloudw.left < at30 * 1.1
    cloudw.keep_script({"rows": ROWS})
    r = SJ.cloud("SC1", NOW)
    assert r["ok"] and r["made"] == 3
    assert [k for k in cloudw.kept if k.startswith("scene")] and json.loads(cloudw.kept["script"][0]["script.json"])["out_fps"] == 25
    files, _n = cloudw.kept["scene001"]; film = [b for n, b in files.items() if n.endswith(".mp4")][0]
    (cloudw.tmp / "x.mp4").write_bytes(film); assert SJ._shape(str(cloudw.tmp / "x.mp4")) == (1920, 1080, 50)


def test_twice_the_need_is_asked_until_a_measured_figure_stands_then_13(cloudw):
    cloudw.setting("STAGE_OUT_FPS", "25"); cloudw.keep_script({"rows": ROWS, "out_fps": 25})
    cloudw.setting("STAGE_FRAME_S", "")
    cloudw.left = 28.0
    need = CD.film_usd(_jobs_at(ROWS, CLOCK, 25))
    assert SJ.cloud("SC1", NOW)["ok"]
    row = core.store().rows("Free_Motion")[-1]
    assert float(row["usd_most"]) == pytest.approx(round(min(28.0, CD.USD_MOST, 2 * need), 4))
    got = [float(x) for x in str(core.S("STAGE_FRAME_S") or "").split(",") if x]
    assert got and all(0.05 <= x <= 1.0 for x in got)


def test_once_a_measured_figure_stands_only_13_times_the_need_is_asked(cloudw):
    cloudw.setting("STAGE_OUT_FPS", "25"); cloudw.keep_script({"rows": ROWS, "out_fps": 25})
    cloudw.setting("STAGE_FRAME_S", "0.15"); cloudw.left = 28.0
    need = CD.film_usd(_jobs_at(ROWS, CLOCK, 25))
    assert SJ.cloud("SC1", NOW)["ok"]
    row = core.store().rows("Free_Motion")[-1]
    assert float(row["usd_most"]) == pytest.approx(round(min(28.0, CD.USD_MOST, 1.3 * need), 4))
    assert float(row["usd"]) <= float(row["usd_most"])

"""THE JOINED PAINTED ROAD (28 Dec): the mend and the fast pool together, and Modal's guards. Twelve shots, one shot of three views, one blow, one segment killed in the pool: the pool's pictures against one process's, the exact length, nothing drawn or paid twice. Modal: no key said once and drawn here, the free month's stop asked before each job, a job that dies asked once more then drawn here. Offline fakes only."""
import datetime as dt, hashlib, json, os, subprocess, sys
import numpy as np, pytest
from PIL import Image, ImageDraw
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKES = os.path.join(ROOT, "tests", "fake_modal")
NOW = dt.datetime(2027, 1, 12, 9, 0, tzinfo=dt.timezone.utc)
FPS = 30


def _assets(d):
    os.makedirs(d, exist_ok=True)
    im = Image.new("RGB", (640, 360), (180, 120, 70)); dr = ImageDraw.Draw(im)
    for i in range(16):
        x0, y0 = (i * 97) % 640, (i * 61) % 360
        dr.ellipse([x0, y0, x0 + 120, y0 + 70], fill=(120 + i * 3 % 100, 90 + i * 5 % 80, 60 + i * 7 % 90))
    im.save(os.path.join(d, "small_back.png"))
    im = Image.new("RGB", (400, 600), (0, 255, 0)); dr = ImageDraw.Draw(im)
    dr.rectangle([140, 40, 260, 180], fill=(240, 200, 160), outline=(60, 40, 30), width=4)
    dr.rectangle([110, 170, 290, 420], fill=(40, 60, 200), outline=(60, 40, 30), width=4)
    dr.rectangle([140, 410, 190, 580], fill=(40, 60, 160)); dr.rectangle([210, 410, 260, 580], fill=(40, 60, 160))
    im.save(os.path.join(d, "small_man.png"))
    return d


def _plan(secs, near=.5, blow=False):
    layers = [{"pic": "small_back.png", "near": 0}, {"pic": "small_man.png", "green": 1, "near": near}]
    if blow:
        layers.append({"piece": "hit", "t0": 0.2, "at": [.5, .5], "k": 1})
    return {"w": 640, "h": 360, "fps": FPS, "secs": secs, "layers": layers,
            "cam": {"push": [1, 1.05]}, "sweep": [], "sparks": [], "shut": [[0, 0]]}


def _script12():
    plans, shots, lines = [], [], []
    for i in range(12):
        if i == 5:
            plans.append([_plan(.4, .4), _plan(.3, .55), _plan(.3, .7)])
        elif i == 2:
            plans.append(_plan(1.0, blow=True))
        else:
            plans.append(_plan(1.0))
        shots.append({"n": i + 1, "lines": [i + 1], "t0": float(i), "t1": float(i + 1), "secs": 1.0})
        lines.append({"who": "Ana", "say": f"line {i + 1} spoken here", "place": "yard", "seen": "ana in the yard", "size": "whole"})
    return {"drawer": "stage", "out_fps": FPS, "lines": lines,
            "rows": [{"line": i, "place": "yard"} for i in range(12)],
            "painted": {"sheets": [], "fields": {}, "shots": shots, "plans": plans}}


def _v12():
    words = [{"w": f"w{i}", "t0": float(i), "t1": float(i + 1)} for i in range(12)]
    clock = {"words": words, "lines": [{"first": i, "last": i, "who": "Ana"} for i in range(12)]}
    return {"seconds": 12.0, "clock": clock, "units": []}


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                          "-show_entries", "stream=nb_read_frames,width,height:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(out.stdout)
    return d["streams"][0], float(d["format"]["duration"])


def _frame(path, at, dest):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ss", f"{at:.3f}",
                    "-frames:v", "1", dest], check=True)
    with Image.open(dest) as im:
        return np.asarray(im.convert("RGB")).astype(np.int32)


def _worker_init():
    """A spawned pool worker's recorder: one cv2 thread, every attempt logged, segment (shot 6, view 0) killed on its first attempt."""
    import cv2 as _cv2
    _cv2.setNumThreads(1)
    from whatifs import paintfilm as _PF
    real = _PF._draw_segment

    def recording(seg, dest, wd, voice=None):
        with open(os.environ["PAINT85_LOG"], "a") as f:
            f.write(f"{os.getpid()} {_cv2.getNumThreads()} {seg['shot']} {seg.get('seg')}\n")
        if seg["shot"] == 6 and seg.get("seg") == 0 and not os.path.exists(os.environ["PAINT85_KILL"]):
            with open(os.environ["PAINT85_KILL"], "w") as f:
                f.write("killed\n")
            raise RuntimeError("the segment was killed")
        return real(seg, dest, wd, voice)
    _PF._draw_segment = recording


# ------------------------------------------------------------------ the pool, whole
def test_pool_twelve_shots_views_blow_and_a_killed_segment(monkeypatch, tmp_path):
    from whatifs import paintfilm as PF, setfilm as SF
    assets = _assets(str(tmp_path / "assets"))
    script, v = _script12(), _v12()
    segs = PF.segments(script, v)
    assert len(script["painted"]["shots"]) == 12 and len(segs) == 14
    assert [s["frames"] for s in segs if s["shot"] == 5] == [12, 9, 9]
    assert sum(s["frames"] for s in segs) == 12 * FPS
    single, pool = str(tmp_path / "single"), str(tmp_path / "pool")
    for wd in (single, pool):
        os.makedirs(wd)
        for f in ("small_back.png", "small_man.png"):
            open(os.path.join(wd, f), "wb").write(open(os.path.join(assets, f), "rb").read())
    PF.film({"id": "SCP85"}, script, v, single)
    st, dur = _probe(os.path.join(single, "silent.mp4"))
    assert int(st["nb_read_frames"]) == 12 * FPS and abs(dur - 12.0) < 0.2
    names = PF.files(script, v)
    log = str(tmp_path / "workers.txt"); open(log, "w").close()
    kill = str(tmp_path / "killed.txt")
    monkeypatch.setenv("PAINT85_LOG", log); monkeypatch.setenv("PAINT85_KILL", kill)
    monkeypatch.setattr(PF, "_part_init", _worker_init)
    monkeypatch.setattr(os, "cpu_count", lambda: 4)
    stores = {}
    real_store = SF._store

    def counting(p, what, wd, names_, note=None):
        stores[what] = stores.get(what, 0) + 1
        return real_store(p, what, wd, names_, note)
    monkeypatch.setattr(SF, "_store", counting)
    paid_before = [dict(r) for r in core.store().rows("Cost_Log")]
    got = PF.part({"id": "SCP85"}, script, v, pool, 0)
    monkeypatch.setattr(SF, "_store", real_store)
    assert got["ok"] and got["made"] == len(segs) and got["failed"] == []
    attempts = {}
    rows = [x.split() for x in open(log).read().splitlines() if x.strip()]
    assert rows and all(r[1] == "1" for r in rows)
    assert len({r[0] for r in rows}) >= 2 and str(os.getpid()) not in {r[0] for r in rows}
    for r in rows:
        attempts[(int(r[2]), int(r[3]))] = attempts.get((int(r[2]), int(r[3])), 0) + 1
    assert attempts[(6, 0)] == 2 and all(n == 1 for k, n in attempts.items() if k != (6, 0))
    assert all(stores.get(f"pscene{i:03d}", 0) == 1 for i in range(len(segs)))   # kept once each
    assert [dict(r) for r in core.store().rows("Cost_Log")] == paid_before        # nothing paid, twice or once
    silent = PF.film({"id": "SCP85"}, script, v, pool)
    assert PF.LAST["drawn"] == []                                                 # the join draws nothing anew
    st, dur = _probe(silent)
    assert int(st["nb_read_frames"]) == 12 * FPS and abs(dur - 12.0) < 0.2
    parts1, parts2 = os.path.join(single, "silent.mp4.scenes"), os.path.join(pool, "silent.mp4.scenes")
    for idx in (0, 5, 13):
        seg = segs[idx]
        a = _frame(os.path.join(parts1, names[idx]), seg["frames"] / 2 / FPS, str(tmp_path / f"a{idx}.png"))
        b = _frame(os.path.join(parts2, names[idx]), seg["frames"] / 2 / FPS, str(tmp_path / f"b{idx}.png"))
        assert float(np.abs(a - b).mean()) < 1.0, idx
    killed = hashlib.md5(open(os.path.join(parts2, names[8]), "rb").read()).hexdigest()
    plain = hashlib.md5(open(os.path.join(parts1, names[8]), "rb").read()).hexdigest()
    assert killed != plain                                                        # the killed segment is the safe shot, drawn once


def test_a_film_with_no_painted_segments_is_refused_before_any_concat(tmp_path):
    from whatifs import paintfilm as PF
    wd = str(tmp_path / "empty"); os.makedirs(wd)
    script = {"drawer": "stage", "lines": [], "painted": None}
    with pytest.raises(RuntimeError, match="no painted segments"):
        PF.film({"id": "SCP85E"}, script, {"seconds": 0.0, "clock": {"words": [], "lines": []}}, wd)
    assert not os.path.exists(os.path.join(wd, "silent.mp4.list.txt"))


# ------------------------------------------------------------------ Modal's guards, on the painted road
@pytest.fixture
def modalworld(monkeypatch, tmp_path, setting):
    from whatifs import builds as BLD, comicfilm as CF, freemotion as FM, machine_time as MT, manage as MG, setfilm as SF, stagejob as SJ
    W = type("W", (), {})(); W.kept, W.sent, W.public, W.cfg = {}, [], False, {}
    W.log = str(tmp_path / "machines.jsonl")
    W.p = {"id": "SC1", "step": "scenes", "rounds": 0}

    def store(p, what, wd, names, note=None):
        W.kept[what] = ({n: open(os.path.join(wd, n), "rb").read() for n in names}, note or {})

    def back(p, wd, only=""):
        for what, (files, _n) in W.kept.items():
            if only and what != only:
                continue
            for n, b in files.items():
                os.makedirs(os.path.dirname(os.path.join(wd, n)) or wd, exist_ok=True); open(os.path.join(wd, n), "wb").write(b)
        return {k: n for k, (_f, n) in W.kept.items()}
    monkeypatch.setattr(SF, "_store", store); monkeypatch.setattr(SF, "_back", back)
    monkeypatch.setattr(SF, "_rows", lambda p: {k: {"json": json.dumps(n)} for k, (_f, n) in W.kept.items()})
    monkeypatch.setattr(BLD, "dispatch", lambda f, i, ref="main": W.sent.append((f, i)) or True)
    monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SJ, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(SJ, "_keep", lambda p: None); monkeypatch.setattr(MT, "repo_public", lambda: W.public)
    monkeypatch.setattr(CF, "current", lambda: W.p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [W.p] if y])
    for k, v in (("MODAL_TOKEN_ID", "ak-made-up-for-tests"), ("MODAL_TOKEN_SECRET", "as-made-up-for-tests")):
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(FM, "_py", lambda: sys.executable); real_env = FM._env
    monkeypatch.setattr(FM, "_env", lambda: dict({k: v for k, v in os.environ.items() if k in ("SYSTEMROOT", "TEMP", "TMP")},
                                                 **real_env(), PYTHONPATH=FAKES, FAKE_MODAL=json.dumps(W.cfg), FAKE_MODAL_LOG=W.log))
    assets = _assets(str(tmp_path / "assets"))
    plans = [{"w": 640, "h": 360, "fps": FPS, "secs": 1.0,
              "layers": [{"pic": "small_back.png", "near": 0}, {"pic": "small_man.png", "green": 1, "near": .5}],
              "cam": {"push": [1, 1.05]}, "sweep": [], "sparks": [], "shut": [[0, 0]]} for _ in range(2)]
    script = {"drawer": "stage", "out_fps": FPS,
              "lines": [{"who": "Ana", "say": "one spoken line", "place": "yard", "seen": "ana in the yard", "size": "whole"} for _ in range(2)],
              "rows": [{"line": 0, "word": 0, "kind": "scene", "place": "yard"}, {"line": 1, "word": 0, "kind": "scene", "place": "yard"}],
              "painted": {"sheets": [], "fields": {}, "shots": [{"n": 1}, {"n": 2}], "plans": plans}}
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 1.0, "t1": 2.0}],
             "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}]}
    cloud_wd = tmp_path / "work" / "SC1_cloud"; cloud_wd.mkdir(parents=True)
    for f in ("small_back.png", "small_man.png"):
        (cloud_wd / f).write_bytes(open(os.path.join(assets, f), "rb").read())
    for n, v in (("script.json", script), ("voice.json", {"clock": clock, "seconds": 2.0})):
        (tmp_path / n).write_text(json.dumps(v)); store(None, n[:-5], str(tmp_path), [n])
    W.script, W.clock, W.tmp = script, clock, tmp_path
    W.starts = lambda: [json.loads(x) for x in open(W.log)] if os.path.exists(W.log) else []
    W.rows = lambda: core.store().rows("Free_Motion")
    return W


def test_modal_no_key_says_so_once_and_draws_here(modalworld, monkeypatch, capsys):
    from whatifs import stagejob as SJ
    monkeypatch.delenv("MODAL_TOKEN_SECRET")
    r = SJ.cloud("SC1", NOW)
    out = "".join(capsys.readouterr())
    assert not r["ok"] and r["why"] == "key" and modalworld.rows() == [] and modalworld.starts() == []
    assert out.count("Modal draws nothing (key)") == 1
    assert SJ.road(modalworld.p) == "machines"
    assert SJ.done("SC1", NOW) is False
    assert modalworld.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]


def test_modal_stop_is_asked_before_each_job(modalworld):
    from whatifs import freemotion as FM, stagejob as SJ
    core.store().append("Free_Motion", [{"run": "OLD", "month": FM.month(), "state": "closed", "usd_most": 27.999, "usd": 27.999}])
    for _ in range(2):
        r = SJ.cloud("SC1", NOW)
        assert not r["ok"] and r["why"] == "credit"
        assert modalworld.starts() == [] and len(modalworld.rows()) == 1


def test_modal_job_that_dies_is_asked_once_more_then_drawn_here(modalworld):
    from whatifs import stagejob as SJ
    modalworld.cfg = {"start_error": "Error"}
    r = SJ.cloud("SC1", NOW)
    assert not r["ok"] and modalworld.starts() == []
    rows = modalworld.rows()
    assert rows and rows[-1]["state"] == "closed" and float(rows[-1]["usd"]) < float(rows[-1]["usd_most"])
    r2 = SJ.cloud("SC1", NOW)
    assert not r2["ok"] and len(modalworld.rows()) == 2
    assert SJ.done("SC1", NOW) is False
    assert modalworld.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]

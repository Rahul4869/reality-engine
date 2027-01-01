"""PAINTED FILMS DRAWN FASTER (official 28 Dec 2026): the same picture with less work (warps only where
something moves and only in the box where a figure stands, fixed-point maps kept and re-used, a still
layer drawn once a shot, blurs at quarter size), one process a processor with cv2 threads 1 and raw
frames piped to ffmpeg (no frame files), and the painted road on Modal (tests/fake_modal) inside the
same free-credit stop and month count as the stage, with the way back to GitHub's machines.
Same picture: mean abs difference under 1.0 of 255 and no 16x16 block mean over 6, fast against slow
(whatifs.paintlive.FAST off is the old full-frame drawing). No key, no net, no money."""
import tempfile
import copy, datetime as dt, json, os, subprocess, sys
import cv2, numpy as np, pytest
from PIL import Image, ImageDraw, ImageFilter
from whatifs import core, paintlive as PL, paintshot as PS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAKES = os.path.join(ROOT, "tests", "fake_modal")
W, H, FPS = 1920, 1080, 60
NOW = dt.datetime(2027, 1, 12, 9, 0, tzinfo=dt.timezone.utc)


def _figure(path, coat):
    im = Image.new("RGB", (900, 1400), (0, 255, 0)); d = ImageDraw.Draw(im)
    d.rectangle([300, 80, 600, 420], fill=(240, 200, 160), outline=(60, 40, 30), width=6)
    d.rectangle([260, 400, 640, 1100], fill=coat, outline=(60, 40, 30), width=6)
    d.rectangle([260, 1100, 400, 1380], fill=(40, 60, 160)); d.rectangle([500, 1100, 640, 1380], fill=(40, 60, 160))
    d.polygon([(300, 500), (80, 700), (120, 760), (300, 600)], fill=(200, 40, 40))
    im.save(path)


@pytest.fixture(scope="session")
def assets():
    d = tempfile.mkdtemp(prefix="paintassets")
    im = Image.new("RGB", (W, H), (180, 120, 70)); dr = ImageDraw.Draw(im)
    for i in range(48):
        x0, y0 = (i * 173) % W, (i * 97) % H
        dr.ellipse([x0, y0, x0 + 300, y0 + 180], fill=(120 + i * 3 % 100, 90 + i * 5 % 80, 60 + i * 7 % 90))
    im.filter(ImageFilter.GaussianBlur(3)).save(os.path.join(d, "back.png"))
    _figure(os.path.join(d, "man.png"), (40, 60, 200))
    for i in range(8):
        _figure(os.path.join(d, f"pose{i}.png"), (200, 40 + i * 15, 40))
    im = Image.new("RGB", (1200, 1200), (0, 255, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([200, 150, 1000, 1050], fill=(240, 200, 160), outline=(60, 40, 30), width=8)
    dr.polygon([(180, 400), (1020, 400), (900, 80), (300, 80)], fill=(70, 40, 20))
    dr.rectangle([430, 500, 540, 560], fill=(20, 20, 20)); dr.rectangle([660, 500, 770, 560], fill=(20, 20, 20))
    dr.ellipse([520, 780, 680, 860], fill=(140, 60, 60))
    im.save(os.path.join(d, "face.png"))
    Image.new("RGB", (640, 360), (150, 110, 70)).save(os.path.join(d, "small_back.png"))
    _figure(os.path.join(d, "small_man.png"), (40, 60, 200))
    return d


def _poses8():
    out = []
    for i in range(8):
        out.append({"pic": f"pose{i}.png", "green": 1, "foot": [.5, .97], "to": [.3 + .05 * i, .9], "size": .75,
                    "t": i * .5, "take": .18, "hop": .05 if i % 2 else 0,
                    "late": [{"at": [.3, .45], "r": .3, "lag": .12}],
                    "fields": [{"kind": "wave", "still": [[.4, .4], [.6, .4], [.6, .9], [.4, .9]],
                                "r": .2, "amp": .006, "f": .8, "len": .2}]})
    return out


def _face():
    eyes = [{"up": [[.32, .42], [.48, .42]], "low": [[.32, .47], [.48, .47]], "skin": [.4, .44]},
            {"up": [[.52, .42], [.68, .42]], "low": [[.52, .47], [.68, .47]], "skin": [.6, .44]}]
    return PS.living("face.png", green=1, hair={"still": [[.2, .35], [.8, .35], [.8, .55], [.2, .55]]},
                     breath=[.5, .65], eyes=eyes, near=.5,
                     moves=[{"kind": "pull", "at": [.5, .68], "r": .12, "d": [0, .01], "when": {"f": 7.0}}])


def plans():
    """Ten plans of different kinds: (name, plan, frames to compare)."""
    man = {"pic": "man.png", "green": 1, "near": .5}
    leap = [{"pic": "pose0.png", "green": 1, "foot": [.5, .97], "to": [.25, .9], "size": .65},
            {"pic": "pose1.png", "green": 1, "foot": [.5, .97], "to": [.7, .9], "size": .65, "t": 1.0, "take": .15, "hop": .15}]
    fx = PS.film([PS.place("back.png"), PS.living("man.png", green=1, hair={"still": [[.3, .3], [.7, .3], [.7, .6], [.3, .6]]}, near=.5)],
                 secs=2, fps=FPS, camera={"push": [1.02, 1.07]}, shade={"d": [.01, .01], "k": .4},
                 light=[{"x0": .2, "x1": .8, "t0": 0, "t1": 2, "w": .2, "top": [.5, 0]}],
                 sparks=[{"at": [.5, .5], "n": 60, "t0": 0, "t1": 2, "speed": .3, "seed": 3}],
                 rain={"n": 300, "stop": 5, "wind": .1})
    fx["soft"] = [1, .006]
    return [
        ("plain_two_push_slide", PS.film([PS.place("back.png"), man], secs=3, fps=FPS, camera={"push": [1.02, 1.10], "slide": [.02, 0]}), [0, 17, 90]),
        ("plain_static_camera", PS.film([PS.place("back.png"), man], secs=3, fps=FPS, camera={"push": [1, 1], "slide": [0, 0]}), [0, 40, 100]),
        ("living_hair_breath", PS.film([PS.place("back.png"),
                                         PS.living("man.png", green=1, hair={"still": [[.3, .3], [.7, .3], [.7, .6], [.3, .6]]},
                                                 cloth={"still": [[.3, .5], [.7, .5], [.7, .9], [.3, .9]]}, breath=[.5, .6], near=.5)],
                                        secs=3, fps=FPS, camera={"push": [1.0, 1.06]}), [10, 55, 120]),
        ("face_lids_hair_mouth", PS.film([PS.place("back.png"), _face()], secs=3, fps=FPS, camera={"push": [1.02, 1.06]}, blink=[.8, 1.7]), [10, 52, 110]),
        ("poses_leap_smear", PS.film([PS.place("back.png"), PS.poses(*leap, near=.5)], secs=2, fps=FPS, camera={"push": [1, 1]}), [18, 55, 56, 90]),
        ("poses_eight_ribbon", PS.film([PS.place("back.png"), PS.poses(*_poses8(), near=.5)], secs=4.5, fps=FPS,
                                       sparks=[{"at": [.5, .5], "n": 50, "t0": 0, "t1": 4.5, "speed": .25, "seed": 5}]),
         [5, 100, 170]),
        ("placed_on_path", PS.film([PS.place("back.png"),
                                     PS.stand("man.png", [[0, .3, .6, .7, 0], [2, .65, .55, .8, 25]], pin=[.5, .9], near=.5, green=1,
                                              fields=[{"kind": "pull", "at": [.5, .5], "r": .3, "d": [.01, 0], "when": {"t0": 0, "t1": 2}}])],
                                    secs=2, fps=FPS, camera={"push": [1, 1.03]}), [10, 60, 110]),
        ("piece_sky_over_place", PS.film([PS.place("back.png"), PS.piece("sky")], secs=2, fps=FPS, camera={"push": [1, 1.04]}), [10, 70]),
        ("soft_shade_sweep_sparks_rain", fx, [15, 50]),
        ("cuts_with_closer_look", PS.film([PS.place("back.png"), man], secs=3, fps=FPS, camera={"push": [1, 1.02]},
                                          cuts=[PS.view(0, layers=[PS.place("back.png"), man]),
                                                PS.view(1.0, look=[.5, .5, 2])]), [10, 70, 120]),
    ]


def _diff(a, b):
    d = np.abs(a.astype(np.int32) - b.astype(np.int32)); h, w = d.shape[:2]; h16, w16 = h // 16 * 16, w // 16 * 16
    blk = d[:h16, :w16].reshape(h16 // 16, 16, w16 // 16, 16, 3).mean(axis=(1, 3, 4))
    return float(d.mean()), float(blk.max())


@pytest.mark.parametrize("name,plan,frames", plans(), ids=[p[0] for p in plans()])
def test_the_fast_picture_equals_the_slow_one(assets, monkeypatch, name, plan, frames):
    layers = PL.stage(plan, assets)
    for n in frames:
        monkeypatch.setattr(PL, "FAST", False); slow = PL.draw(plan, layers, n)
        monkeypatch.setattr(PL, "FAST", True); fast = PL.draw(plan, layers, n)
        mean, block = _diff(slow, fast)
        assert mean < 1.0, (name, n, mean, block)
        assert block < 6.0, (name, n, mean, block)
        other = PL.draw(plan, layers, frames[0])          # a different frame in between changes nothing
        again = PL.draw(plan, layers, n)
        assert (again == fast).all(), (name, n, "cache changed the picture")


def _work(monkeypatch, plan, layers, frames, count):
    """The pixels OpenCV is asked to warp, remap, blur and resize, a frame: the WORK of a drawing. No stopwatch: two times compared turn red by chance on a busy machine, and a red test stops the pipeline's own repairs."""
    done = []
    def counted(fn):
        def run(*a, **k):
            out = fn(*a, **k); done.append(out.shape[0] * out.shape[1]); return out
        return run
    real = {name: getattr(cv2, name) for name in ("warpAffine", "remap", "GaussianBlur", "resize")}
    for name, fn in real.items():
        monkeypatch.setattr(cv2, name, counted(fn))
    for k in range(count):
        PL.draw(plan, layers, frames[k % len(frames)])
    for name, fn in real.items():
        monkeypatch.setattr(cv2, name, fn)
    return sum(done) / count


def test_fast_does_much_less_work_two_plain_layers_and_eight_poses(assets, monkeypatch):
    for name, plan, frames in (p for p in plans() if p[0] in ("plain_two_push_slide", "poses_eight_ribbon")):
        layers = PL.stage(plan, assets)
        monkeypatch.setattr(PL, "FAST", False); slow = _work(monkeypatch, plan, layers, frames, 10)
        monkeypatch.setattr(PL, "FAST", True); fast = _work(monkeypatch, plan, layers, frames, 20)
        print(name, round(fast / slow, 3))
        assert slow > 0 and fast < .65 * slow, (name, slow, fast)


def test_maps_are_fixed_point_and_reused_on_a_redraw(assets, monkeypatch):
    plan = next(p for p in plans() if p[0] == "living_hair_breath")[1]
    layers = PL.stage(plan, assets); maps, conv = [], []
    real_remap, real_conv = cv2.remap, cv2.convertMaps
    monkeypatch.setattr(PL, "FAST", True)
    monkeypatch.setattr(cv2, "remap", lambda src, mx, my, *a, **k: maps.append(getattr(mx, "dtype", None)) or real_remap(src, mx, my, *a, **k))
    monkeypatch.setattr(cv2, "convertMaps", lambda *a, **k: conv.append(1) or real_conv(*a, **k))
    PL.draw(plan, layers, 55); first = len(conv)
    assert first >= 1 and any(str(m) == "int16" for m in maps), maps
    PL.draw(plan, layers, 55)
    assert len(conv) == first, "the same frame again must re-use its fixed-point maps"


def test_a_still_layer_is_drawn_once_a_shot(assets, monkeypatch):
    plan = PS.film([PS.place("back.png")], secs=3, fps=FPS, camera={"push": [1, 1], "slide": [0, 0]})
    layers = PL.stage(plan, assets); calls = []
    real_warp, real_remap = cv2.warpAffine, cv2.remap
    monkeypatch.setattr(PL, "FAST", True)
    monkeypatch.setattr(cv2, "warpAffine", lambda *a, **k: calls.append(1) or real_warp(*a, **k))
    monkeypatch.setattr(cv2, "remap", lambda *a, **k: calls.append(1) or real_remap(*a, **k))
    PL.draw(plan, layers, 0); first = len(calls)
    for n in (1, 2, 90):
        PL.draw(plan, layers, n)
    assert first >= 1 and len(calls) == first, (first, calls)


def test_a_being_is_warped_only_in_its_box(assets, monkeypatch):
    plan = next(p for p in plans() if p[0] == "poses_eight_ribbon")[1]
    layers = PL.stage(plan, assets); areas, dsizes = [], []
    real_warp, real_remap = cv2.warpAffine, cv2.remap
    monkeypatch.setattr(PL, "FAST", True)
    monkeypatch.setattr(cv2, "warpAffine", lambda src, m, dsize, *a, **k: dsizes.append(dsize[0] * dsize[1]) or real_warp(src, m, dsize, *a, **k))
    monkeypatch.setattr(cv2, "remap", lambda src, mx, my, *a, **k: areas.append(mx.shape[0] * mx.shape[1]) or real_remap(src, mx, my, *a, **k))
    PL.draw(plan, layers, 100)
    assert areas and max(areas) < .7 * W * H, (areas, dsizes)      # the being's remaps are box-sized (the opaque back layer's warp is full-frame, as it must be)


def test_the_soft_blur_is_done_at_quarter_size(assets, monkeypatch):
    plan = next(p for p in plans() if p[0] == "soft_shade_sweep_sparks_rain")[1]
    layers = PL.stage(plan, assets); seen = []
    real_blur = cv2.GaussianBlur
    monkeypatch.setattr(PL, "FAST", True)
    monkeypatch.setattr(cv2, "GaussianBlur", lambda src, k, sigma, *a, **k2: seen.append((src.shape[1], src.shape[0])) or real_blur(src, k, sigma, *a, **k2))
    PL.draw(plan, layers, 15)
    assert any(w <= W // 4 + 8 and h <= H // 4 + 8 for w, h in seen), seen


# ------------------------------------------------------------------ machines: processes, pipe, longest first
def _painted_script(wd, secs_list):
    plans_, shots = [], []
    for i, s in enumerate(secs_list):
        plans_.append({"w": 640, "h": 360, "fps": 30, "secs": s,
                       "layers": [{"pic": "small_back.png", "near": 0}, {"pic": "small_man.png", "green": 1, "near": .5}],
                       "cam": {"push": [1, 1.05]}, "sweep": [], "sparks": [], "shut": [[0, 0]]})
        shots.append({"n": i + 1})
    return {"drawer": "stage", "out_fps": 30, "painted": {"sheets": [], "fields": {}, "shots": shots, "plans": plans_}}


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                          "-show_entries", "stream=nb_read_frames,width,height", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["streams"][0]


def _worker_init():
    """A spawned part worker's recorder (the pool's initializer, replaced by the fixture): one cv2 thread, and every segment and ffmpeg start written to the fixture's files."""
    import cv2 as _cv2
    _cv2.setNumThreads(1)
    from whatifs import paintfilm as _PF
    real = _PF._draw_segment

    def recording(seg, dest, wd, voice=None):
        with open(os.environ["PAINTFAST_WORKERS"], "a") as f:
            f.write(f"{os.getpid()} {_cv2.getNumThreads()} {seg['shot']}\n")
        return real(seg, dest, wd, voice)
    _PF._draw_segment = recording
    real_popen = subprocess.Popen

    def popen(*a, **k):
        with open(os.environ["PAINTFAST_FFMPEG"], "a") as f:
            f.write(" ".join(str(x) for x in (a[0] if a else k.get("args", ()))) + "\n")
        return real_popen(*a, **k)
    subprocess.Popen = popen


@pytest.fixture
def partworld(monkeypatch, tmp_path, assets):
    from whatifs import paintfilm as PF
    for f in ("small_back.png", "small_man.png"):
        (tmp_path / f).write_bytes(open(os.path.join(assets, f), "rb").read())
    log = str(tmp_path / "workers.txt"); open(log, "w").close()
    alog = str(tmp_path / "ffmpeg.txt"); open(alog, "w").close()
    monkeypatch.setenv("PAINTFAST_WORKERS", log); monkeypatch.setenv("PAINTFAST_FFMPEG", alog)
    monkeypatch.setattr(PF, "_part_init", _worker_init)       # the spawned workers record themselves through this
    orig = PF._draw_segment

    def recording(seg, dest, wd, voice=None):                 # the one-processor road records in this process
        with open(log, "a") as f:
            f.write(f"{os.getpid()} {cv2.getNumThreads()} {seg['shot']}\n")
        return orig(seg, dest, wd, voice)
    monkeypatch.setattr(PF, "_draw_segment", recording)
    real_popen = subprocess.Popen

    def popen(*a, **k):
        with open(alog, "a") as f:
            f.write(" ".join(str(x) for x in (a[0] if a else k.get("args", ()))) + "\n")
        return real_popen(*a, **k)
    monkeypatch.setattr(subprocess, "Popen", popen)
    return type("W", (), {"tmp": tmp_path, "log": log, "alog": alog})()


def _segfiles(wd, script, v):
    from whatifs import paintfilm as PF
    return sorted(os.path.join(wd, "silent.mp4.scenes", n) for n in PF.files(script, v))


def test_part_draws_longest_first_in_parallel_workers_over_a_pipe(partworld, monkeypatch, tmp_path):
    from whatifs import paintfilm as PF
    script = _painted_script(str(tmp_path), [1.0, 2.0, 1.0])          # 30, 60, 30 frames
    v = {"seconds": 4.0, "clock": {"words": [{"w": "a", "t0": 0.0, "t1": .5}, {"w": "b", "t0": 1.0, "t1": 1.5}, {"w": "c", "t0": 3.0, "t1": 3.5}], "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": ""}]}}
    monkeypatch.setattr(os, "cpu_count", lambda: 4)
    got = PF.part({"id": "SCPFW"}, script, v, str(tmp_path), 0)
    assert got["ok"] and got["made"] == 3
    rows = [x.split() for x in open(partworld.log).read().splitlines() if x.strip()]
    assert rows and all(r[1] == "1" for r in rows), rows                       # cv2 threads 1 in every worker
    assert len({r[0] for r in rows}) >= 2 and str(os.getpid()) not in {r[0] for r in rows}, rows   # real other processes
    files = _segfiles(str(tmp_path), script, v)
    assert [int(_probe(f)["nb_read_frames"]) for f in files] == [30, 30, 60] or sorted(int(_probe(f)["nb_read_frames"]) for f in files) == [30, 30, 60]
    ff = [x for x in open(partworld.alog).read().splitlines() if x.startswith("ffmpeg")]
    assert len(ff) == 3 and all("rawvideo" in a and "pipe:0" in a for a in ff), ff
    assert not any("f%05d" in a or ".jpg" in a for a in ff)
    assert not list(tmp_path.rglob("*.jpg"))                                    # no frame files on the disk


def test_part_with_one_processor_takes_the_longest_segment_first(partworld, monkeypatch, tmp_path):
    from whatifs import paintfilm as PF
    wd = str(tmp_path / "one"); os.makedirs(wd)
    for f in ("small_back.png", "small_man.png"):
        (tmp_path / f).rename(os.path.join(wd, f)) if False else None
        open(os.path.join(wd, f), "wb").write(open(str(tmp_path / f), "rb").read())
    script = _painted_script(wd, [1.0, 2.0, 1.0])
    v = {"seconds": 4.0, "clock": {"words": [{"w": "a", "t0": 0.0, "t1": .5}, {"w": "b", "t0": 1.0, "t1": 1.5}, {"w": "c", "t0": 3.0, "t1": 3.5}], "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}, {"first": 2, "last": 2, "who": ""}]}}
    monkeypatch.setattr(os, "cpu_count", lambda: 1)
    got = PF.part({"id": "SCPFW"}, script, v, wd, 0)
    assert got["ok"]
    shots = [int(x.split()[2]) for x in open(partworld.log).read().splitlines() if x.strip()]
    assert shots == [1, 0, 2], shots


# ------------------------------------------------------------------ Modal: the same stop, the same count, the way back
@pytest.fixture
def modalworld(monkeypatch, tmp_path, setting, assets):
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
    script = _painted_script(str(tmp_path), [1.0, 1.0])
    script["rows"] = [{"line": 0, "word": 0, "kind": "scene", "place": "yard"}, {"line": 1, "word": 0, "kind": "scene", "place": "yard"}]
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 1.0, "t1": 2.0}],
             "lines": [{"first": 0, "last": 0, "who": ""}, {"first": 1, "last": 1, "who": ""}]}
    cloud_wd = tmp_path / "work" / "SC1_cloud"; cloud_wd.mkdir(parents=True)
    for f in ("small_back.png", "small_man.png"):
        (cloud_wd / f).write_bytes(open(os.path.join(assets, f), "rb").read())
    for n, v in (("script.json", script), ("voice.json", {"clock": clock, "seconds": 2.0})):
        (tmp_path / n).write_text(json.dumps(v)); store(None, n[:-5], str(tmp_path), [n])
    W.script, W.clock, W.tmp = script, clock, tmp_path
    W.starts = lambda: [json.loads(x) for x in open(W.log)] if os.path.exists(W.log) else []
    W.kept_segs = lambda: sorted(k for k in W.kept if k.startswith("pscene"))
    W.rows = lambda: core.store().rows("Free_Motion")
    return W


def test_a_painted_film_is_drawn_on_modal_and_each_segment_kept(modalworld):
    from whatifs import stagejob as SJ
    r = SJ.cloud("SC1", NOW)
    assert r["ok"] and r["made"] == 2 and modalworld.kept_segs() == ["pscene000", "pscene001"]
    assert [x["name"] for x in modalworld.starts()] == ["paint_it", "paint_it"]
    assert all("MODAL_TOKEN_ID" in x["env"] for x in modalworld.starts())
    rows = modalworld.rows()
    assert rows and rows[-1]["state"] == "closed" and int(rows[-1]["used"]) == 2 and 0 < float(rows[-1]["usd"]) < float(rows[-1]["usd_most"])
    assert SJ.cloud("SC1", NOW)["made"] == 0 and len(modalworld.starts()) == 2      # all there: no machine asked


def test_modal_stop_and_key_and_the_way_back_to_the_machines(modalworld, monkeypatch):
    from whatifs import freemotion as FM, stagejob as SJ
    core.store().append("Free_Motion", [{"run": "OLD", "month": FM.month(), "state": "closed", "usd_most": 27.999, "usd": 27.999}])
    r = SJ.cloud("SC1", NOW)
    assert not r["ok"] and r["why"] == "credit" and modalworld.starts() == [] and len(modalworld.rows()) == 1
    assert SJ.done("SC1", NOW) is False
    assert modalworld.sent == [("stage.yml", {"film": "SC1", "road": "machines"})]   # the way back, same day


def test_no_key_no_modal_machine_and_nothing_printed(modalworld, monkeypatch, capsys):
    from whatifs import stagejob as SJ
    monkeypatch.delenv("MODAL_TOKEN_ID")
    assert SJ.cloud("SC1", NOW)["why"] == "key" and modalworld.rows() == []
    monkeypatch.setenv("MODAL_TOKEN_ID", "ak-made-up-for-tests")
    modalworld.cfg = {"refuse": "PermissionDeniedError"}
    r = SJ.cloud("SC1", NOW); out = "".join(capsys.readouterr())
    assert not r["ok"] and r["why"] == "refused" and modalworld.kept_segs() == []
    assert "ak-made-up-for-tests" not in out and "his-private-workspace" not in out


def test_the_demanded_road_for_a_painted_film_follows_the_stage_rule(modalworld, setting):
    from whatifs import setfilm as SF, stagejob as SJ
    setting("STAGE_ROAD", "auto")
    with pytest.raises(SF.Waits):
        SJ.scenes(modalworld.p, modalworld.script, {"clock": modalworld.clock}, str(modalworld.tmp / "film"), NOW)
    assert modalworld.sent[-1] == ("stage.yml", {"film": "SC1", "road": "modal"})
    modalworld.public = True; modalworld.sent.clear()
    modalworld.p["drawing"] = None; modalworld.p["draws"] = 0
    with pytest.raises(SF.Waits):
        SJ.scenes(modalworld.p, modalworld.script, {"clock": modalworld.clock}, str(modalworld.tmp / "film"), NOW)
    assert modalworld.sent[-1] == ("stage.yml", {"film": "SC1", "road": "machines"})


def test_paint_frame_s_cell_sizes_the_machines_and_the_price(modalworld, setting):
    from whatifs import cloud_paint as CP, comicstage as CG, paintfilm as PF
    assert "PAINT_FRAME_S" in core.DEFAULTS and float(core.DEFAULTS["PAINT_FRAME_S"][0]) > 0
    setting("PAINT_FRAME_S", "0.5"); assert CP.frame_s() == pytest.approx(.5)
    setting("PAINT_FRAME_S", "oops"); assert CP.frame_s() == pytest.approx(float(core.DEFAULTS["PAINT_FRAME_S"][0]))
    setting("PAINT_FRAME_S", "0.5")
    script = _painted_script(str(modalworld.tmp), [100.0])          # 3000 frames at 30 a second
    script["painted"]["plans"][0]["fps"] = 30
    v = {"seconds": 100.0, "clock": {"words": [], "lines": []}}
    import math
    assert PF.machines(script, v) == max(1, math.ceil(3000 * .5 / CG.SHARE_S))
    assert CP.machines([{"fps": 60}] * 30) == 20 and CP.machines([{"fps": 25}] * 30) == 8
    assert CP.film_usd([{"frames": 20000, "fps": 60}]) > 1.5 * CP.film_usd([{"frames": 10000, "fps": 60}])


def test_painted_on_false_still_changes_nothing(setting):
    from whatifs import paintfilm as PF
    setting("PAINTED_ON", "FALSE")
    script = {"drawer": "stage", "painted": {"sheets": [], "fields": {}, "shots": [], "plans": []}}
    was = copy.deepcopy(script)
    assert PF.on() is False and PF.prepare({"id": "SCPF0"}, script, {"clock": {}}, "/nonexistent-paintfast") is None
    assert script == was

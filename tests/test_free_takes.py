"""FELTM (23 Dec 2026): a felt film's pictures and clips from the free machines - every order from one start, several takes of each, a clip that goes on from the pick of the one before it, and the stops
that are asked before a machine is. The client's process, the machines' meters and the files are the real ones; Modal's client, the models and part P's sift are stand-ins (tests/fake_modal).
No key, no network, no money."""
import base64, io, json, os, subprocess, sys, time
import cv2, numpy as np, pytest, yaml
from PIL import Image
from whatifs import cloud_motion as CM, cloud_pictures as CP, core, freemotion as FM
from tests.test_freemotion import FAKES, KEYS, ROOT, WORKSPACE, Cloud, _heard, _rows, _starts, _still, cloud      # noqa: F401 - fixture

W, H = 480, 832                     # the machine's small size: the stand-ins draw every frame


@pytest.fixture
def free(cloud, monkeypatch, tmp_path):
    """The switch on, a passed proof, the keys, the stand-in client - and part P's stand-in where takepick.py will lie."""
    monkeypatch.setattr(FM, "SIFT", os.path.join(FAKES, "takepick.py")); monkeypatch.setattr(FM, "WORK", str(tmp_path / "work")); monkeypatch.setenv("FREE_MOTION_MING", str(tmp_path)); on = cloud.on
    def with_ming(**cfg):
        on(**cfg); real = FM._env; monkeypatch.setattr(FM, "_env", lambda: dict(real(), FREE_MOTION_MING=str(tmp_path))); return cloud
    cloud.on = with_ming; return cloud


def _scene(key, words="the man on the ice", n=2, **k): return dict({"key": key, "make": "scene", "words": words, "refs": [], "seeds": n, "w": 288, "h": 512}, **k)
def _edit(key, refs, words="put the man in", n=2, **k): return dict({"key": key, "make": "edit", "words": words, "refs": refs, "seeds": n, "w": 232, "h": 416}, **k)
def _clip(tmp, key, words="the wind hits him", **k):
    first = None if k.get("after") is not None else _still(tmp / f"f{key}.png", sum(map(ord, key)))
    return dict({"key": key, "first": first, "last": None, "after": None, "words": words, "kind": {"id": "k" + key}, "tries": 2, "secs": 49 / 24, "w": W, "h": H, "seed": 5}, **k)
def _frames(path):
    cap = cv2.VideoCapture(path); v = []
    while True:
        ok, f = cap.read()
        if not ok: return v
        v.append(f.astype(np.int16))
def _near(a, b): return float(np.mean([np.abs(x - y).mean() for x, y in zip(a, b)]))


# ------------------------------------------------------------------ the pictures
def test_all_scenes_of_a_film_come_from_one_start(free):
    free.on(); got = FM.pictures([_scene("0"), _scene("1:lead", "the storm")], "SHFT1")
    assert sorted(got) == ["0", "1:lead"] and all(len(v) == 2 for v in got.values())
    for f in got["0"] + got["1:lead"]: assert Image.open(f).size == (288, 512)
    assert open(got["0"][0], "rb").read() != open(got["0"][1], "rb").read()                                  # two seeds, two pictures
    m = _starts(free); assert [(x["name"], x["gpu"]) for x in m] == [("scenes_it", "H100")] and m[0]["max_containers"] == 1 and not m[0]["retries"]
    r = _rows(); assert len(r) == 1 and r[0]["ep"] == "SHFT1" and r[0]["state"] == "closed" and (int(r[0]["asked"]), int(r[0]["used"])) == (2, 2) and 0 < float(r[0]["usd"]) < float(r[0]["usd_most"])
    assert m[0]["timeout"] <= float(r[0]["usd_most"]) / CP.MODELS["scene"]["usd_s"] and float(r[0]["freed_inr"]) == 0


def test_edits_are_one_start_of_their_own_machine_and_keep_the_scene(free, tmp_path):
    free.on(); a, b = _still(tmp_path / "a.png", 1), _still(tmp_path / "b.png", 2)
    got = FM.pictures([_scene("0", n=1), _edit("0", [a, b]), _edit("0:last", [b], n=1)], "SHFT2")            # a key asked of both makers keeps the edit, which is asked last
    m = _starts(free); assert [(x["name"], x["gpu"]) for x in m] == [("scenes_it", "H100"), ("edits_it", "RTX-PRO-6000")] and {k: len(v) for k, v in got.items()} == {"0": 2, "0:last": 1}
    im = lambda p: np.asarray(Image.open(p).convert("RGB").resize((116, 208))).astype(int)[40:]
    assert np.abs(im(got["0"][0]) - im(a)).mean() < 6 < np.abs(im(got["0"][0]) - im(b)).mean()               # picture 1 is the first one of refs
    assert len({r["run"] for r in _rows()}) == 2


def test_a_picture_that_breaks_costs_itself_alone(free, tmp_path):
    free.on(); got = FM.pictures([_edit("0", [_still(tmp_path / "a.png")], "BADEDIT", n=1), _edit("1", [_still(tmp_path / "a.png")], n=1), _edit("2", [_still(tmp_path / "a.png")], n=1)], "SHFT3")
    assert sorted(got) == ["1", "2"] and _rows()[0]["why"] == "0:none"
    got = FM.pictures([_scene("0", "FLATSCENE", 1), _scene("1", "BADSCENE", 1), _scene("2", "BADSCENE again", 1), _scene("3", n=1)], "SHFT3B")      # a grey one is not handed on; two broken in a row end the start
    assert got == {} and _rows()[1]["why"] == "crash" and len(_starts(free)) == 2


def test_weights_of_another_commit_are_fetched_first(free):
    free.on(old_weights=True); got = FM.pictures([_scene("0", n=1)], "SHFT4"); m = _starts(free); assert list(got) == ["0"] and [(x["name"], x["gpu"]) for x in m] == [("fetch_pictures", None), ("scenes_it", "H100")]


def test_an_edit_that_reads_two_pictures_is_counted_as_longer():
    j = lambda n: {"w": 928, "h": 1664, "refs": ["a", "b", "c"][:n], "tries": 1}
    assert [round(CP.take_s("edit", j(n)), 1) for n in (1, 2)] == [44.0, 68.5] and CP.take_s("scene", {"w": 1152, "h": 2048}) == 3.1      # measured 23 Dec 2026


def test_the_count_of_a_start_is_never_under_its_bill():
    """The three real starts of 23 Dec 2026: the machine's own clock when it ended, and what the bill said of it (USD)."""
    for clock, rate, bill in ((52.6, CP.MODELS["scene"]["usd_s"], 0.0727), (115.3, CP.MODELS["edit"]["usd_s"], 0.1269), (123.0, CM.RATE, 0.2957)): assert bill < (clock + CM.START_S) * rate < 1.4 * bill


def test_every_model_is_pinned_with_its_licence():
    for m in CP.MODELS.values(): assert len(m["commit"]) == 40 and m["licence"] in ("MIT", "Apache-2.0") and m["repo"].count("/") == 1 and m["most"] <= FM.FILM_USD / 2
    assert CP.MODELS["edit"]["px"] == 928 * 1664 and CP.STEPS == 25 and set(CP.MARKS) == {"ming.ok", "qedit.ok"}


# ------------------------------------------------------------------ the clips
def test_a_films_clips_in_one_start_and_a_chain_goes_on_from_its_parents_pick(free, tmp_path):
    free.on(); last = _still(tmp_path / "end.png", 99)
    jobs = [_clip(tmp_path, "2", after="1", tries=1), _clip(tmp_path, "0", kind={"id": "a"}), _clip(tmp_path, "1", kind={"id": "b", "out": 1}), _clip(tmp_path, "3", last=last, tries=1)]
    got = FM.clips(jobs, "SHFT5"); m = _starts(free)
    assert [(x["name"], x["gpu"]) for x in m] == [("takes_it", "B200")] and {k: len(v) for k, v in got.items()} == {"0": 2, "1": 2, "2": 1, "3": 1}
    for f in sum(got.values(), []): v = _frames(f); assert len(v) == 49 and v[0].shape == (H, W, 3)
    child, parents = _frames(got["2"][0]), [_frames(f) for f in sorted(got["1"])]; assert "_s2" in got["1"][0] and "_s1" in got["1"][1]      # the one the sift let through is handed on first
    assert _near(child[:5], parents[1][-5:]) < 3 and "_from2" in got["2"][0]                                 # the sift threw the first take out: the chain waited for that and goes on from the second one
    end = cv2.resize(cv2.imread(last), (W, H)).astype(np.int16); v = _frames(got["3"][0]); assert np.abs(v[-1] - end).mean() < 12 < np.abs(v[0] - end).mean()      # from its first picture to its last one
    r = _rows(); assert len(r) == 1 and r[0]["state"] == "closed" and float(r[0]["freed_inr"]) == pytest.approx(4 * FM._clip_inr(), abs=0.02) and float(r[0]["usd_most"]) <= CM.TAKES_USD_MOST


def test_a_chain_waits_for_a_slow_sift_of_its_parents_first_take(free, tmp_path):
    """The sift of the parent's first take is slow, so the second take's sift finishes first: the chain still goes on from the second take (the first is thrown out), never from the first - the machine's stands() waits for each sift's own verdict, and the stand-in judges a take by its own number, not by which thread finished first."""
    free.on(); jobs = [_clip(tmp_path, "1", kind={"id": "b", "out": 1, "slow0": 2}), _clip(tmp_path, "2", after="1", tries=1)]
    got = FM.clips(jobs, "SHSLOW1")
    assert {k: len(v) for k, v in got.items()} == {"1": 2, "2": 1}
    child, parents = _frames(got["2"][0]), [_frames(f) for f in sorted(got["1"])]; assert "_s2" in got["1"][0] and "_s1" in got["1"][1]      # the one the sift let through is handed on first
    assert _near(child[:5], parents[1][-5:]) < 3 and "_from2" in got["2"][0]


def test_dead_takes_are_made_again_in_the_same_start_at_most_twice_a_shot(free, tmp_path):
    free.on(); got = FM.clips([_clip(tmp_path, "0", "ONCEDEAD", tries=1), _clip(tmp_path, "1", "DEADCLIP", tries=1), _clip(tmp_path, "2", after="1", tries=1), _clip(tmp_path, "3", tries=1)], "SHFT6")
    assert {k: len(v) for k, v in got.items()} == {"0": 1, "3": 1} and len(_starts(free)) == 1               # 1 never moves, and nothing can go on from it
    d = os.path.join(FM.WORK, "free_takes", "SHFT6"); kept = sorted(os.listdir(d)); dead = [f for f in kept if f.endswith("_frozen.mp4")]
    assert len(kept) == 3 + 1 + CM.SHOT_REMAKES and len(dead) == 4 and CM.REMAKES == 4, kept                 # three first tries, one again for 0, two for 1 which never moves; the dead ones are kept beside, not handed on


def test_a_shot_whose_tries_break_loses_only_itself(free, tmp_path):
    free.on(); got = FM.clips([_clip(tmp_path, "0", tries=1), _clip(tmp_path, "1", "NOWAY", after="0", tries=1), _clip(tmp_path, "2", tries=1)], "SHFT7")
    assert sorted(got) == ["0", "2"]


def test_the_frames_are_counted_as_the_library_counts_them(free, tmp_path):
    for n in (49, 57, 97, 125, 169): assert CM.grid(round(n / 24, 3)) == n
    out, files, keys = FM._order("clip", [_clip(tmp_path, "4", after="3"), _clip(tmp_path, "3", after="1"), _clip(tmp_path, "1", secs=5.208), _clip(tmp_path, "2")], "SHFT8")
    assert keys == ["1", "2", "3", "4"] and [j["after"] for j in out] == [None, None, 0, 2] and out[0]["n"] == 125 and len(files) == 2      # parents first, each picture once


def test_what_is_not_in_order_is_left_out_and_the_rest_is_made(free, tmp_path):
    jobs = [_clip(tmp_path, "0", tries=1), _clip(tmp_path, "1", "blood and guts everywhere"), _clip(tmp_path, "2", after="1"), _clip(tmp_path, "3", w=500), _clip(tmp_path, "4", after="4"), _clip(tmp_path, "5", first=str(tmp_path / "no.png"))]
    out, _f, keys = FM._order("clip", jobs, "SHFT9"); assert keys == ["0"] and len(out) == 1                 # the pipeline's own word check stands before the clip machine
    out, _f, keys = FM._order("edit", [_edit("0", []), _edit("1", [jobs[0]["first"]], "")], "SHFT9"); assert keys == []


def test_the_first_try_of_every_shot_comes_before_a_second_of_any(tmp_path):
    """The machine alone, with money for two takes and a half: the second try of the first shot is not begun on the later shot's money."""
    b = io.BytesIO(); Image.open(_still(tmp_path / "s.png")).resize((W, H)).save(b, "PNG"); job = {"first": "p0", "last": None, "after": None, "words": "the wind", "kind": {"id": "x"}, "n": 49, "w": W, "h": H, "seed": 1}
    p = {"jobs": [dict(job, i=0, tries=2), dict(job, i=1, tries=1)], "files": {"p0": base64.b64encode(b.getvalue()).decode()}, "remakes": 4, "until": time.time() + 600, "drop": 3, "allow": (CM.START_S + 720) * CM.RATE}      # ten times the real seconds, so that a slow PC does not eat a take
    (tmp_path / "in.json").write_text(json.dumps(p)); code = ("import json, sys, cloud_motion as C; C.GEN = {k: 400 * 24 / 49 for k in C.GEN}; C.TAKES_LOAD_S = 0\n"
                                                              "for x in C.takes(json.load(open(sys.argv[1]))): x.pop('mp4', 0); print(json.dumps(x))")
    e = subprocess.run([sys.executable, "-c", code, str(tmp_path / "in.json")], env=dict(os.environ, PYTHONPATH=FAKES + os.pathsep + os.path.join(ROOT, "whatifs"), FREE_MOTION_WEIGHTS=str(tmp_path)), capture_output=True, text=True)
    x = [json.loads(q) for q in e.stdout.splitlines()]; assert [(q["i"], q["take"]) for q in x if "i" in q] == [(0, 0), (1, 0)] and {k: v for k, v in x[-1].items() if k != "mem"} == {"end": "stop"}, e.stderr[-600:]


# ------------------------------------------------------------------ the stops, all asked before a machine
def _none(free, got): assert got == {} and _starts(free) == []

def test_no_proof_no_switch_no_key_is_nothing_at_once(free, monkeypatch, tmp_path):
    jobs = [_clip(tmp_path, "0")]; free.on(); free.setting("FREE_MOTION_PROOF", ""); t = time.time(); _none(free, FM.clips(jobs, "SHFT10")); _none(free, FM.pictures([_scene("0")], "SHFT10"))
    free.on(); free.setting("FREE_MOTION_ON", "FALSE"); _none(free, FM.clips(jobs, "SHFT10")); assert _rows() == [] and time.time() - t < 5
    free.on(); monkeypatch.delenv("MODAL_TOKEN_SECRET"); _none(free, FM.pictures([_scene("0")], "SHFT10")); assert _rows() == [] and FM.pictures([], "SHFT10") == FM.clips([], "SHFT10") == {}


def test_the_films_stop_and_the_months_stop_are_asked_before_a_machine(free, tmp_path):
    free.on(); row = lambda run, ep, usd: core.store().append("Free_Motion", [{"run": run, "month": FM.month(), "ep": ep, "state": "closed", "usd_most": usd, "usd": usd}])
    row("A", "SHFT11", 3.45); _none(free, FM.clips([_clip(tmp_path, "0")], "SHFT11"))                       # this film's other starts used its USD 3.60
    row("B", "OTHER", FM.stop_usd() - 3.45 - 0.1); _none(free, FM.clips([_clip(tmp_path, "0")], "SHFT11B")); _none(free, FM.pictures([_scene("0")], "SHFT11B")); assert len(_rows()) == 2


def test_the_accounts_own_meter_is_asked_too(free, tmp_path):
    free.on(meter=FM.stop_usd() - 0.6); _none(free, FM.clips([_clip(tmp_path, "0")], "SHFT12")); assert _rows()[0]["why"] == "credit" and float(_rows()[0]["usd"]) < 0.1      # what was used by hand is on no Sheet of ours
    free.on(meter=1.0); assert list(FM.pictures([_scene("0", n=1)], "SHFT12B")) == ["0"]


def test_a_busy_or_breaking_machine_is_not_waited_for(free, monkeypatch, tmp_path):
    free.on(busy=True); monkeypatch.setattr(FM, "BUSY_S", 2); t = time.time(); assert FM.pictures([_scene("0")], "SHFT13") == {} and time.time() - t < 20 and _rows()[0]["why"] == "busy"
    free.on(refuse="ResourceExhaustedError"); assert FM.clips([_clip(tmp_path, "0")], "SHFT13B") == {} and _rows()[1]["why"] == "credit"
    monkeypatch.setattr(FM, "BUSY_S", 300); free.on(restart_after=3); FM.pictures([_scene("0", n=4)], "SHFT13C"); assert _rows()[2]["why"] == "restart"      # Modal starts an interrupted run again by itself: it is not paid twice


def test_a_row_that_cannot_be_written_starts_nothing(free, monkeypatch):
    free.on(); st = core.store(); real = type(st).append
    monkeypatch.setattr(type(st), "append", lambda self, tab, rows: (_ for _ in ()).throw(RuntimeError("quota")) if tab == "Free_Motion" else real(self, tab, rows)); _none(free, FM.pictures([_scene("0")], "SHFT14"))


# ------------------------------------------------------------------ the proof, the logs
def test_the_felt_proof_starts_each_machine_once(free, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path); free.on(); free.setting("FREE_MOTION_ON", "FALSE"); free.setting("FREE_MOTION_PROOF", ""); monkeypatch.setitem(CM.GEN, (720, 1280), 0.5)      # (the stand-in's clock)
    with pytest.raises(SystemExit) as e: FM.main(["proof", "felt"])
    p = core.S("FREE_MOTION_PROOF"); assert e.value.code == 0 and " pass USD " in p and p.endswith("felt") and [x["name"] for x in _starts(free)] == ["scenes_it", "edits_it", "takes_it"]
    assert len(os.listdir("out/free_motion")) == 5 and sum(float(r["usd"]) for r in _rows()) < FM.PROOF_FELT_USD and not core.S("FREE_MOTION_ON", bool)
    free.cfg = {"refuse": "AuthError"}
    with pytest.raises(SystemExit) as e: FM.main(["proof", "felt"])
    assert e.value.code == 1 and " fail USD " in core.S("FREE_MOTION_PROOF") and not FM.on()


def test_the_workflow_knows_the_felt_proof():
    f = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "free_motion.yml"), encoding="utf-8")); on = f.get("on", f.get(True)); assert on["workflow_dispatch"]["inputs"]["what"]["options"] == ["clips", "felt"]
    run = [s for s in f["jobs"]["proof"]["steps"] if "whatifs.freemotion proof" in str(s.get("run"))]; assert len(run) == 1 and "inputs." not in run[0]["run"] and run[0]["env"]["WHAT"] == "${{ inputs.what }}" and "GEMINI_KEY" in run[0]["env"]


def test_his_workspace_and_his_keys_reach_no_log(free, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path); told = tmp_path / "printed.txt"
    with _heard(told):
        subprocess.run([sys.executable, "-c", "print('a child is heard')"])
        for n, cfg in enumerate(({}, {"refuse": "AuthError"}, {"start_error": "Error"}, {"meter": 99})): free.on(**cfg); FM.pictures([_scene("0", "BADSCENE", 1), _scene("1", n=1)], f"SHFT15{n}"); FM.clips([_clip(tmp_path, "0", tries=1)], f"SHFT15{n}")
        core.flush_log()
    out = told.read_text(); page = json.dumps(core.store().d, default=str); assert "a child is heard" in out and "free takes" in out
    for bad in (WORKSPACE, "modal.com/", *KEYS.values()): assert bad not in out and bad not in page, bad


def test_the_machines_file_knows_nothing_of_ours_and_prints_nothing():
    src = open(CP.__file__, encoding="utf-8").read(); assert "import whatifs" not in src and "from whatifs" not in src and "print(" not in src and "enable_output" not in src and "detach" not in src

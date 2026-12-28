"""SMOOTH (27 Dec 2026): more pictures a second out of the same 25-a-second paper. The paper's clock (stagerows.FPS) does not move: words, cuts, hits and holds stand at the same second; only the drawing takes its pictures at STAGE_OUT_FPS a second."""
import json, math, os, pathlib, subprocess
import pytest
from whatifs import cloud_stage as CD, comiccheck as CC, comicstage as CG, core, scenecut as SC, stagerows as SR

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGE = ROOT / "whatifs" / "stage"


def row(line, place="kitchen", **more):
    return dict({"line": line, "word": 0, "kind": "scene", "place": place, "light": "day",
                 "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                 "who": [{"person": "hero", "spot": "back", "to_spot": None, "action": "idle", "target": None, "faces": "you", "face": "calm", "holds": None}],
                 "things": [], "insert": None, "beats": [], "wants": "he must wait", "sound": ""}, **more)


def clock(seconds=2.0, n=3):
    """n lines of `seconds` each, one word a line."""
    return {"words": [{"w": "word", "t0": i * seconds, "t1": (i + 1) * seconds} for i in range(n)],
            "lines": [{"first": i, "last": i, "who": ""} for i in range(n)]}


ROWS = [row(0), row(1), row(2, "street")]
CLK = clock()


def code_words(fps):
    c = CG.code_words(fps); out = {}
    for i, x in enumerate(c):
        if x.startswith("-") and i + 1 < len(c) and not c[i + 1].startswith("-"):
            out[x] = c[i + 1]
    return out


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=avg_frame_rate,nb_frames,codec_name,level:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    d = json.loads(out); s = d["streams"][0]
    fr = s["avg_frame_rate"]; num, den = (int(x) for x in fr.split("/"))
    return {"fps": num / den if den else 0, "frames": int(s.get("nb_frames") or 0), "codec": s.get("codec_name"),
            "level": s.get("level"), "seconds": float(d["format"]["duration"])}


@pytest.fixture
def drawn(monkeypatch):
    """The drawer planted: writes small pictures for every asked picture; asked = [(place, from, to)]."""
    from PIL import Image
    asked = []
    def run(paper, out, a, b, **k):
        p = json.load(open(paper, encoding="utf-8")); asked.append((p["place"], a, b, p.get("out_fps"), p.get("out0"), p.get("out_frames")))
        os.makedirs(out, exist_ok=True)
        for n in range(a, b):
            Image.new("RGB", (1920, 1080), (40 + n % 90, 60, 90)).save(os.path.join(out, f"f{n:05d}.jpg"))
        json.dump({"0": {"life": 0.01}}, open(os.path.join(out, "notes.json"), "w"))
        return {"frames": b - a, "missing": 0, "restarts": 0, "black": 0}
    monkeypatch.setattr(CG, "run_draw", run)
    return asked


# ------------------------------------------------------------------ the cell
def test_the_cell_defaults_to_60_and_only_whole_25_30_50_60_are_taken(setting):
    assert core.DEFAULTS["STAGE_OUT_FPS"][0] == "60"
    assert SR.FPS == 25                      # the paper's clock never moves
    for ok in ("25", "30", "50", "60", " 50 "):
        setting("STAGE_OUT_FPS", ok); assert CG.out_fps() == int(ok), ok
    for bad in ("24", "0", "-60", "60.5", "fast", ""):
        setting("STAGE_OUT_FPS", bad); assert CG.out_fps() == 60, bad


def test_an_unreadable_cell_is_60_and_said(setting):
    CG.LAST["notes"] = []
    setting("STAGE_OUT_FPS", "17")
    assert CG.out_fps() == 60
    notes = [x for x in CG.LAST["notes"] if "STAGE_OUT_FPS" in x]
    assert notes and "60" in notes[0]


# ------------------------------------------------------------------ the paper
def test_the_paper_keeps_every_25_frame_timing_and_only_adds_out_pictures(setting):
    setting("STAGE_OUT_FPS", "60")
    a = CG.paper(ROWS, dict(CLK, held=[[1.0, 2.0]]), 1)       # second scene: starts at 4 s of the film
    setting("STAGE_OUT_FPS", "25")
    b = CG.paper(ROWS, dict(CLK, held=[[1.0, 2.0]]), 1)
    assert (a["fps"], b["fps"]) == (25, 25)
    assert a["shots"] == b["shots"]                            # from/to, held, protect, push: the same paper frames
    assert (a["frames"], b["frames"]) == (50, 50)              # 2 s at 25 a second, as before
    assert (a["out_fps"], a["out0"], a["out_frames"]) == (60, 240, 120)
    assert (b["out_fps"], b["out0"], b["out_frames"]) == (25, 100, 50)
    setting("STAGE_OUT_FPS", "60")
    total = sum(CG.paper(ROWS, CLK, k)["out_frames"] for k in range(2))
    assert total == 360                                        # 6 s at 60 a second, every scene partitioned at the cut


def test_picture_k_stands_at_k_over_out_and_its_paper_frame_is_the_floor_of_it():
    """shot.js outFrame: picture k of the film at t = k/OUT, paper frame floor(t*25 + 1e-6); a held stretch stands at its first frame."""
    shots = [{"from": 0, "to": 50}, {"from": 50, "to": 100, "held": [[75, 90]]}]
    def at(k, out=60, ref25=100, out0=240):
        code = (f"import * as S from {json.dumps((STAGE / 'shot.js').as_uri())};"
                f"console.log(JSON.stringify(S.outFrame({k - out0}, 25, {out}, {ref25}, {out0}, 100, {json.dumps(shots)})))")
        r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-900:]
        return json.loads(r.stdout)
    assert at(240) == {"n": 0, "t": 0.0}                       # the scene's first picture at its first second
    assert at(241)["n"] == 0 and at(241)["t"] == pytest.approx(1 / 60)
    assert at(243)["n"] == 1                                   # 3/60 s -> floor(1.25) = 1
    assert at(270)["n"] == 12 and at(270)["t"] == pytest.approx(0.5)
    for k in range(420, 456):                                  # the held stretch (paper frames 75..89): every picture stands at its first frame
        x = at(k); assert x["t"] == pytest.approx(3.0), (k, x)
    assert at(456)["n"] == 90 and at(456)["t"] == pytest.approx(3.6)


def test_a_held_stretch_stands_still_for_all_its_pictures():
    shots = [{"from": 0, "to": 200, "held": [[50, 90]]}]
    code = ("import * as S from %s; const sh = %s;"
            "console.log(JSON.stringify(Array.from({length: 240}, (_, k) => S.outFrame(k, 25, 60, 0, 0, 200, sh))))") % (
        json.dumps((STAGE / "shot.js").as_uri()), json.dumps(shots))
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    got = json.loads(r.stdout)
    still = [x for x in got if 2.0 <= x["t"] + 1e-9 <= 3.7]
    # the pictures drawn inside the held stretch (their true seconds 2.0..3.6) all stand at its first frame's second
    inside = [got[k] for k in range(120, 216)]
    assert all(x["t"] == pytest.approx(2.0) for x in inside), [x["t"] for x in inside[:5]]
    assert got[119]["t"] < 2.0 and got[216]["t"] > 2.0


# ------------------------------------------------------------------ the whip and the dive, broken
def _js(expr, data={}):
    code = f"import * as S from {json.dumps((STAGE / 'shot.js').as_uri())}; const D = {json.dumps(data)}; console.log(JSON.stringify({expr}))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)


def test_the_whip_turns_evenly_on_broken_frames_and_its_smear_is_one_drawn_picture():
    own = {"p": [0, 1.4, 5], "look": [0, 1.4, 0], "fov": 40}
    nxt = {"p": [0, 1.4, 5], "look": [-3.586, 1.4, 1.516], "fov": 40}      # turned 0.8 rad from own
    step = 25 / 60                                             # one drawn picture at 60 out of the 25-a-second paper
    at = lambda off, stp=1: _js("S.whipCamera(D.off < 0 ? D.own : D.nxt, D.off < 0 ? D.nxt : D.own, D.off, 'whip', 16/9, 1920, D.step)", {"own": own, "nxt": nxt, "off": off, "step": stp})
    frac = [at(-3 + i * step, step)["look"] for i in range(15)]     # through the cut, in 60-a-second steps
    yaw = [math.atan2(l[0] - 0, l[2] - 5) for l in frac]
    turns = [math.atan2(math.sin(b - a), math.cos(b - a)) for a, b in zip(yaw, yaw[1:])]
    assert all(0 < t < 0.5 for t in turns)                             # turns evenly, one way, through the cut
    assert turns[7] > turns[0]                                         # fastest at the cut
    whole = at(-1, 1); part = at(-1, step)
    assert whole["smear"] > 20
    assert part["smear"] < whole["smear"] * 0.55               # one picture at 60 moves 25/60 of one at 25
    assert at(-1)["smear"] == pytest.approx(whole["smear"])    # no step given: exactly as before


def test_the_dive_share_runs_on_broken_frames():
    vals = _js("[...Array(37)].map((_, i) => S.diveShare(-9 + i * 0.5))")
    assert vals[0] == pytest.approx(0.0, abs=0.05) and vals[18] == pytest.approx(1.0, abs=0.05)
    assert all(b >= a - 1e-9 for a, b in zip(vals[:16], vals[1:17]))    # gains evenly up to the cut (past 1 it is capped in diveCamera)


# ------------------------------------------------------------------ the film file
def test_the_film_is_drawn_at_out_and_coded_at_out_for_its_whole_length(tmp_path, drawn, setting):
    for out, want_fps, want_range in (("25", 25, 100), ("60", 60, 240)):
        setting("STAGE_OUT_FPS", out); drawn.clear()
        path = str(tmp_path / f"silent{out}.mp4")
        assert CG.film(ROWS, {}, CLK, path) == path
        assert [d[1:3] for d in drawn] == [(0, want_range), (0, want_range // 2)], drawn
        p = probe(path)
        assert p["fps"] == want_fps and p["codec"] == "h264"
        assert abs(p["seconds"] - 6.0) < 0.06, p
        assert p["frames"] == 6 * want_fps, p


def test_file_names_name_the_out_rate_and_are_the_same_for_the_same_paper(setting):
    setting("STAGE_OUT_FPS", "25"); a = CG.files(ROWS, CLK)
    setting("STAGE_OUT_FPS", "60"); b = CG.files(ROWS, CLK)
    assert a != b and CG.files(ROWS, CLK) == b and len(set(b)) == 2
    setting("STAGE_OUT_FPS", "25"); assert CG.files(ROWS, CLK) == a


def test_the_coding_words_fit_1080p60_at_50_and_60_and_stay_as_before_at_25():
    w60 = code_words(60)
    assert w60["-r"] == "60" and w60["-c:v"] == "libx264"
    bits = int(w60["-b:v"].rstrip("M")) * 1_000_000
    assert 12_000_000 <= bits <= 16_000_000
    assert int(w60["-maxrate"].rstrip("M")) * 1_000_000 <= 16_000_000
    assert w60["-level"] in ("4.2", "42")
    w50 = code_words(50); assert w50["-r"] == "50" and w50["-level"] in ("4.2", "42")
    w25 = code_words(25); assert w25["-r"] == "25" and "-b:v" not in w25 and "-level" not in w25


def test_a_scene_drawn_for_out_is_coded_at_out(tmp_path, drawn, setting):
    """_draw_scene's ffmpeg takes the pictures at the out rate, not the paper's 25."""
    setting("STAGE_OUT_FPS", "60")
    seen = []
    real = CG.subprocess.run
    def spy(cmd, **k):
        seen.append(cmd); return real(cmd, **k)
    import types
    old = CG.subprocess
    path = str(tmp_path / "one.mp4")
    CG.draw(ROWS, CLK, 0, path)
    got = probe(path)
    assert got["fps"] == 60 and got["frames"] == 240 and abs(got["seconds"] - 4.0) < 0.05, got


# ------------------------------------------------------------------ shares and machines
def long_rows(seconds=420):
    """A 420 s film: one 10 s line a row, places changing every row."""
    rows = [row(i, "kitchen" if i % 2 else "street") for i in range(seconds // 10)]
    ck = {"words": [{"w": "w", "t0": float(i), "t1": float(i + 1)} for i in range(seconds)],
          "lines": [{"first": i * 10, "last": i * 10 + 9, "who": ""} for i in range(seconds // 10)]}
    return rows, ck


def test_shares_are_balanced_in_out_pictures_and_cover_every_scene_once(setting):
    setting("STAGE_OUT_FPS", "60")
    rows, ck = long_rows()
    for n in (2, 5, 9):
        sh = CG.shares(rows, ck, n)
        assert sorted(set().union(*sh)) == list(range(len(CG.scenes(rows)))) and sum(len(x) for x in sh) == len(CG.scenes(rows))
        loads = []
        for mine in sh:
            loads.append(sum(CG.paper(rows, ck, k)["out_frames"] for k in mine))
        assert max(loads) - min(loads) <= 600, (n, loads)      # one scene's pictures at most apart


def test_the_number_of_machines_grows_with_out_so_no_share_comes_near_its_limit(setting):
    rows, ck = long_rows()
    counts = {}
    for out in ("25", "30", "50", "60"):
        setting("STAGE_OUT_FPS", out); counts[out] = CG.machines(rows, ck)
        total = sum(CG.paper(rows, ck, k)["out_frames"] for k in range(len(CG.scenes(rows))))
        assert counts[out] == max(1, math.ceil(total * CG.FRAME_S / CG.SHARE_S))
        assert total * CG.FRAME_S / counts[out] <= CG.SHARE_S
        assert CG.SHARE_S <= 1800                              # far under the drawing job's 150 minutes
    assert counts["25"] < counts["30"] < counts["50"] < counts["60"]


def test_the_cloud_machines_grow_with_out():
    def jobs(out, n=30):
        return [{"frames": 100, "paper": {"fps": 25, "out_fps": out, "frames": 100}} for _ in range(n)]
    assert CD.machines(jobs(25)) == 8
    assert CD.machines(jobs(60)) > CD.machines(jobs(25))
    assert CD.machines(jobs(60)) <= len(jobs(60))


# ------------------------------------------------------------------ the upright paper and its readers
def test_the_upright_paper_carries_out_and_its_groups_partition_the_shorts_timeline(setting):
    setting("STAGE_OUT_FPS", "60")
    script = {"lines": [{"say": f"Line {i} here now.", "who": "", "place": "kitchen" if i < 2 else "street"} for i in range(4)],
              "rows": [row(i, "kitchen" if i < 2 else "street") for i in range(4)]}
    words = [{"w": "w", "t0": float(i), "t1": float(i + 1)} for i in range(8)]
    voice = {"clock": {"words": words, "lines": [{"first": i * 2, "last": i * 2 + 1, "who": "hero"} for i in range(4)]},
             "units": [{"line": i, "who": "hero", "words": [{"w": "w", "s": float(i * 2), "e": float(i * 2 + 2)}]} for i in range(4)]}
    c = {"t0": 0.0, "t1": 8.0, "pre": False, "w": 0, "s": 0, "i": 0, "j": 3}
    p = SC.paper(script, voice, c)
    assert p["fps"] == 25 and p["out_fps"] == 60 and p["out0"] == 0
    assert p["out_frames"] == CG.out_count(0, p["frames"], 60)
    assert p["shots"][-1]["to"] == p["frames"]                  # the 25-frame paper is untouched


def test_a_finished_60_file_is_read_at_the_papers_seconds(tmp_path):
    """comiccheck.stage_frames on a 60-a-second file: cuts and length stand in seconds, as at 25."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=red:s=64x36:r=60:d=1", "-f", "lavfi", "-i", "color=c=lime:s=64x36:r=60:d=1",
                    "-f", "lavfi", "-i", "color=c=blue:s=64x36:r=60:d=1",
                    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(tmp_path / "c.mp4")], check=True, timeout=120)
    rows = [row(0), row(1, "street"), row(2, "hall")]
    fr = CC.stage_frames(str(tmp_path / "c.mp4"), rows, clock(1.0, 3))
    assert fr["seconds"] == pytest.approx(3.0, abs=0.08), fr["seconds"]
    assert fr["changes"] == pytest.approx([1.0, 2.0], abs=0.06), fr["changes"]


def test_a_rate_the_stage_cannot_draw_is_said_in_the_logs_own_shape(monkeypatch):
    from whatifs import comicstage as CG
    said = []
    monkeypatch.setattr(CG, "log", lambda *a: said.append(a)); monkeypatch.setattr(CG, "_OUT_SAID", set())
    assert CG._out("24") == 60
    assert said[0][0].startswith("stage: STAGE_OUT_FPS") and said[0][1] == "WARN"

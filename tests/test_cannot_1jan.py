"""1 Jan 2027: a machine whose ffmpeg cannot do a step says so in the log and makes the film without that step; no film stops for it, nothing falls out in silence. Offline."""
import base64, os, subprocess
import cv2, numpy as np, pytest
from whatifs import cloud_paint as CP, comicstage as CG, finish as FIN, paintcut as PC, paintfilm as PF, paintshot as PS, stagejob as SJ, truecolour as TC


@pytest.fixture
def old_ffmpeg(monkeypatch):
    """An ffmpeg that does not know a word: what(words) says which; it answers as the real one does."""
    def make(what):
        real_run, real_pop = subprocess.run, subprocess.Popen; bad = lambda a: [x.replace(what, "nosuchword") if isinstance(x, str) else x for x in a] if isinstance(a, list) and a and a[0] == "ffmpeg" else a
        monkeypatch.setattr(subprocess, "Popen", type("P", (real_pop,), {"__init__": lambda s, a, *k, **w: real_pop.__init__(s, bad(a), *k, **w)}))
        return real_run
    return make


def _seg(d):
    cv2.imwrite(str(d / "a.png"), np.full((180, 320, 3), (60, 50, 70), np.uint8)); plan = PS.film([PS.place("a.png")], secs=.2, camera={"push": [1, 1]}, w=320, h=180, fps=30)
    return plan, {"from": 0, "shot_from": 0, "fps": 30, "frames": 6, "plan": plan, "finish": "x"}


@pytest.mark.parametrize("word,says", [("tetrahedral", "goes in without its finish"), ("setparams", "without its words about the colours")])
def test_a_scene_is_drawn_without_the_step_and_the_log_says_so(tmp_path, old_ffmpeg, capsys, setting, word, says):
    setting("PAINT_FINISH_ON", "TRUE"); _p, seg = _seg(tmp_path); old_ffmpeg(word); out = str(tmp_path / "o.mp4"); PF._draw_segment(seg, out, str(tmp_path)); c = cv2.VideoCapture(out); assert c.get(cv2.CAP_PROP_FRAME_COUNT) == 6 and says in capsys.readouterr().out


@pytest.mark.parametrize("word,says", [("tetrahedral", "finish"), ("setparams", "colours"), ("", "")])
def test_the_rented_machine_says_what_fell_out(tmp_path, monkeypatch, old_ffmpeg, word, says):
    plan, seg = _seg(tmp_path); monkeypatch.setattr(CP.CM, "watch", lambda *a, **k: None); word and old_ffmpeg(word)
    r = CP.paint_segment({"i": 3, "plan": plan, "seg": {k: v for k, v in seg.items() if k != "plan"}, "frames": 6, "fps": 30, "code": CG.code_words(30), "pics": {"a.png": base64.b64encode(open(tmp_path / "a.png", "rb").read()).decode()}, "mouth": [], "allow": 5.0, "until": 9e9, "finish": FIN.WORK_S})
    assert not r["fault"] and r["mp4"] and says in r["bare"] and bool(r["bare"]) is bool(word), r["bare"]
    run = CP.Segments.__new__(CP.Segments); run.r, run.out = {}, str(tmp_path); run.keep(r); assert run.r["segments"]["3"]["bare"] == r["bare"]      # it comes home with the piece
    said = []; monkeypatch.setattr(SJ, "log", lambda m, *a, **k: said.append((m, a[0]))); SJ._fell_out("F", 3, run.r["segments"]["3"]); assert said == ([(f"stage: F: segment 3 came home {r['bare']}", "WARN")] if word else [])


def test_the_short_too(tmp_path, old_ffmpeg, capsys, setting):
    setting("PAINT_FINISH_ON", "FALSE"); plan, _s = _seg(tmp_path); out = str(tmp_path / "s.mp4"); real = subprocess.run
    def run(a, *k, **w): return real([x.replace("setparams", "nosuchword") if isinstance(x, str) else x for x in a] if a[0] == "ffmpeg" else a, *k, **w)
    subprocess.run = run
    try: PC.draw([{**plan, "at": 0}], str(tmp_path), str(tmp_path / "f"), out)
    finally: subprocess.run = real
    assert cv2.VideoCapture(out).get(cv2.CAP_PROP_FRAME_COUNT) == 6 and "without its words about the colours" in capsys.readouterr().out


def test_a_full_disk_is_no_missing_word_and_is_not_drawn_twice():
    assert TC.cannot("[AVFilterGraph] No such filter: 'x'") and TC.cannot('Unable to parse option value "bt470bg"') and not TC.cannot("No space left on device") and not TC.cannot("")
    code = CG.code_words(30); bare = TC.plain(code); assert "setparams" not in " ".join(bare) and "-colorspace" not in bare and "format=yuv420p" in " ".join(bare) and "libx264" in bare and not set(bare) & set(TC.TAGS[::2]) and bare[2:] == [x for k, x in enumerate(code[2:], 2) if x not in TC.TAGS[::2] and code[k - 1] not in TC.TAGS[::2]]

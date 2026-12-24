"""STAGE 1b, row 46 (24 Dec 2026): a shot whose clip runs backwards. It is written and filmed forwards; ffmpeg turns the finished clip, free, before anybody looks at it. Stand-in makers and eyes only."""
import os, subprocess
import numpy as np, pytest
from PIL import Image
from whatifs import models as M, shorts2 as SH, storypics as SP, storyshort as ST
from tests.test_story_pics import _pic, bad, eye, fine, first, road      # noqa: F401 - fixtures
from tests.test_story_write import raw


def _brighter(path):
    """A clip of one second that grows brighter with every frame."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "nullsrc=s=72x128:r=24:d=1,geq=lum='20+8*N':cb=128:cr=128", "-f", "lavfi", "-i", "sine=duration=1", "-pix_fmt", "yuv420p", str(path)], check=True); return str(path)

def _light(path, n): return [float(np.asarray(f).mean()) for f in SP.frames(path, n)]


@pytest.mark.parametrize("said, kept", [(True, True), (False, False), (None, False)])
def test_the_field_is_a_truth_value_and_only_a_yes_is_kept(said, kept):
    r = raw(); r["beats"][0]["shots"][0]["reverse"] = said; assert (ST.shots(ST.read(r))[0].get("reverse") is True) is kept and "reverse" not in ST.shots(ST.read(raw()))[0] and '"reverse"' in ST.form()

@pytest.mark.parametrize("said", ["true", "no", 1, 0, []])
def test_anything_else_is_refused(said):
    r = raw(); r["beats"][0]["shots"][0]["reverse"] = said
    with pytest.raises(ST.Unread, match="reverse is neither true nor false"): ST.read(r)

def test_the_last_frame_comes_first_and_a_clip_that_cannot_be_turned_is_none(tmp_path):
    a = _brighter(tmp_path / "a.mp4"); (b,) = SP._back([a], 0.75, "SHST"); was, now = _light(a, 24), _light(b, 6)
    assert was == sorted(was) and now == sorted(now, reverse=True) and now[-1] == pytest.approx(was[0], abs=3) and now[0] == pytest.approx(was[23], abs=12)      # all of it, its end first: the clip is played faster to its 0.75 s after this (_fit), no end is lost (24 Dec 2026)
    assert "audio" not in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", b], capture_output=True, text=True).stdout
    p = tmp_path / "no.mp4"; p.write_bytes(b"no clip"); assert SP._back([str(p), a], 0.75, "SHST") == [b]


def _turned(st, k): ST.shots(st)[k - 1]["reverse"] = True; return ST.shots(st)[k - 1]

def test_the_look_the_judge_and_the_stranger_read_it_as_it_will_be_seen(eye, tmp_path, monkeypatch, setting):
    st = first(); x = _turned(st, 1); flat = lambda t: t.replace('"', "'"); back, forth = f"{x['end']} -> {x['start']}", f"{x['start']} -> {x['end']}"
    monkeypatch.setattr(SP, "frames", lambda path, n=None: [Image.new("RGB", (9, 16))] * 6); clip = tmp_path / "c.mp4"; clip.write_bytes(b"x")
    SP.look(str(clip), st, 1, None, "SHST"); assert flat(back) in eye.asked[-1][0] and flat(forth) not in eye.asked[-1][0]
    SP.look(_pic(tmp_path / "a.png"), st, 1, None, "SHST"); assert f'The scene: "{flat(x["start"])}"' in eye.asked[-1][0]      # its picture is the one that is filmed
    assert back in ST._plain(st) and forth not in ST._plain(st); got = []; setting("STORY_RETELL_ON", "TRUE"); monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: got.append(prompt) or "five sentences"); ST.retell(st, "SHST"); assert back in got[0] and forth not in got[0]

@pytest.fixture
def turned(monkeypatch):
    """ffmpeg stood in: which clips were turned."""
    got = []; monkeypatch.setattr(SH, "_reverse", lambda src, out, sec: got.append(src) or open(out, "wb").write(b"back:" + open(src, "rb").read()) and out); return got

def test_only_its_own_clip_is_turned_and_what_is_looked_at_is_what_goes_into_the_film(road, eye, turned, monkeypatch):
    st = first(); k = ST.filmed(st)[2]; _turned(st, k); seen = []; real = SP.look; monkeypatch.setattr(SP, "look", lambda path, s, n, sheet, ep: seen.append((n, path)) or (bad("hand") | {"faults": [("hand", "x")]} if n == k and path.endswith(".mp4") and len([1 for a, p in seen if a == k and p.endswith(".mp4")]) < 3 else real(path, s, n, sheet, ep)))
    by, go = road(st); r = go(); clips = [open(p, "rb").read() for p in r["clips"]]; assert [i for i, b in enumerate(clips, 1) if b.startswith(b"back:")] == [k]
    mine = [p for n, p in seen if n == k and p.endswith(".mp4")]; assert len(turned) == len(mine) == 3 and all("back" in os.path.basename(p) for p in mine) and "standin" in mine[-1]      # both tries of the machine and the bought one

def test_a_picture_moved_by_code_is_not_turned(road, turned):
    st = first(); k = next(k for k in range(2, len(ST.shots(st)) + 1) if k not in ST.filmed(st)); _turned(st, k); by, go = road(st, free={"gone": {("c", k)}}); r = go(); assert k in r["by_code"] and turned == [] and open(r["clips"][k - 1], "rb").read() == b"code"

def test_a_clip_that_cannot_be_turned_is_asked_for_once_more(road, monkeypatch):
    st = first(); k = ST.filmed(st)[2]; _turned(st, k); n = []
    def rev(src, out, sec):
        n.append(src)
        if len(n) == 1: raise RuntimeError("no")
        open(out, "wb").write(b"back:"); return out
    monkeypatch.setattr(SH, "_reverse", rev); by, go = road(st); r = go(); assert len(n) == 2 and open(r["clips"][k - 1], "rb").read() == b"back:" and by[1].asked == []

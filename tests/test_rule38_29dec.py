"""RULES 38: three small mends found by living three films to the public page. One test each, offline, made-up names."""
import datetime as dt
import inspect
import os
import subprocess

import pytest

from whatifs import comiccheck as CC, comicfilm as CF, comicstage as CG, paintfilm as PF


def test_a_the_check_reads_the_drawers_cut_times_with_the_reply_held(monkeypatch):
    """The drawer lengthens the last reply; the check measured the old cut times and failed a good film."""
    rows = [{"line": 0}, {"line": 1}, {"line": 2}]
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 2.0, "t1": 3.0}, {"w": "c", "t0": 4.0, "t1": 5.0}], "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}, {"first": 2, "last": 2}]}
    monkeypatch.setattr(CG, "_reply", lambda *a, **k: {"row": 0, "need_end": 3.0})
    held = CG._spans(rows, clock)[0]      # the drawer's own rate
    assert CC._spans(rows, clock) == held and held != __import__("whatifs.comicshots", fromlist=["spans"]).spans(rows, clock, __import__("whatifs.stagerows", fromlist=["FPS"]).FPS), (CC._spans(rows, clock), held)


def _scene(path, frames):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x64:r=30", "-frames:v", str(frames), "-c:v", "libx264", "-pix_fmt", "yuv420p", path], check=True)
    return path


def test_b_every_scene_in_the_join_says_its_own_length(tmp_path):
    """Joined by the length the container reports, one frame was lost at each seam."""
    parts = [_scene(str(tmp_path / f"s{k}.mp4"), n) for k, n in enumerate((31, 47, 29))]
    text = CG.joined_list(parts)
    assert [ln for ln in text.splitlines() if ln.startswith("duration ")] == [f"duration {n / 30:.9f}" for n in (31, 47, 29)], text
    assert [ln.split(" ")[0] for ln in text.splitlines()] == ["file", "duration"] * 3
    lst, out = tmp_path / "l.txt", str(tmp_path / "all.mp4"); lst.write_text(text)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "copy", "-an", out], check=True)
    n = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    assert n == "107"
    assert "joined_list(" in inspect.getsource(PF.film) and "joined_list(" in inspect.getsource(CG.film)      # both roads that join scenes


class Stop(Exception):
    pass


def test_c_a_half_written_paper_taken_up_again_is_not_counted_as_a_whole_new_script(tmp_path, monkeypatch, setting):
    setting("COMIC_ON", "TRUE")
    asked = []
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: asked.append((what, after)) or (_ for _ in ()).throw(Stop()))
    for have, stock, want in (({}, False, ""), ({"write": {}}, False, "script"), ({}, True, "script")):
        asked.clear()
        p = {"id": "SC38", "title": "t", "plan": {}, "step": "writing", **({"stock": True} if stock else {})}
        with pytest.raises(Stop): CF.make(p, str(tmp_path), dt.datetime(2026, 12, 29, 9, tzinfo=dt.timezone.utc), have=dict(have))
        assert asked == [("the script", want)], (have, stock, asked)

"""JOB 10 PART 1 (duet/tools-check): a fault found by a stranger's review of branch week-10dec-tools-s (head 744bd3e). This test targets THAT
branch's code (whatifs/clipsound.py): run it on its head, e.g. copy this file into a worktree of 744bd3e. On a tree without whatifs/clipsound.py it
fails at its first line, by construction. It FAILS on 744bd3e; the docstring says when it passes. Offline only: fal is a stand-in (media.fal_run replaced),
nothing is bought, no key is read."""
import os, subprocess, types
import pytest
from whatifs import core, media as MD, governor as G, render as RN
import importlib


def _clip(path, sec=3.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=size=320x240:rate=24:duration={sec}", "-c:v", "libx264",
                    "-preset", "ultrafast", "-pix_fmt", "yuv420p", path], check=True, timeout=120)
    return path


def _silent_video(path, sec=3.0):
    """A reply fal could send: the clip back, but with no sound track on it (a COMPLETED job: billed)."""
    return _clip(path, sec)


@pytest.mark.parametrize("reply", ["unsettled", "no_sound_track"])
def test_duet_tools_s_a_long_videos_clip_sound_that_fal_billed_is_never_bought_twice(reply, tmp_path, monkeypatch, setting):
    """Finding S-1 (a + b, sure): a long video asks for each clip's sound TWICE - clipsound.prefetch right after the asset step (episode.produce) and
    clipsound.long_pieces in the render (episode._render). A request fal took and billed but whose sound was not kept - a time-out (FalUnsettled:
    'fal may still bill the job', its Cost_Log row marked unsettled) or a COMPLETED reply with no sound track (its row written before the download) -
    leaves no file under the clip's hash, so the render's ask buys the same clip's sound again (and waits up to CLIP_SOUND_WAIT_S again). The
    ENFORCEMENT_MATRIX row says 'bought once'. Passes when the second ask buys nothing for a clip whose first request was billed (e.g. a kept
    marker under the clip's hash), and - as a control - it passes on the branch when the first reply is good (the kept FLAC is found)."""
    CS = importlib.import_module("whatifs.clipsound")      # the branch's module, inside the test: off the branch it fails here (never a collection error, never a skip)
    setting("CLIP_SOUND_ON", "TRUE"); setting("FAL_CLIP_SOUND_MODEL", "fal-ai/mmaudio-v2")
    monkeypatch.setattr(CS, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True)
    asked = []
    def fal_run(mid, args, timeout=900):
        asked.append(mid)
        if reply == "unsettled": raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes")
        return {"video": {"url": "https://fal.invalid/reply.mp4", "content_type": "video/mp4", "file_name": "mmaudio_input.mp4", "file_size": 1}}
    monkeypatch.setattr(MD, "fal_run", fal_run)
    monkeypatch.setattr(MD, "_paid_dl", lambda url, path: _silent_video(path))
    clip = _clip(str(tmp_path / "clip0.mp4"))
    shots, units, files = [{"type": "kling", "prompt": "wind over a dry lake bed"}], [{"text": "The lake is gone."}], {"clips": {0: clip}}
    CS.prefetch(shots, units, files, "EPDUETS1")                                         # the asset step's ask
    assert len(asked) == 1, asked                                                       # one request (on the branch: no sound kept, the clip keeps the code-made sound)
    job = types.SimpleNamespace(segmeta=[{"i": 0, "clip": True, "f0": 0, "nf": int(RN.fps() * 3)}], shots=shots, files=files, units=units, ep="EPDUETS1")
    CS.long_pieces(job)                                                                   # the render's ask, same film, same clip
    core.flush_costs(); rows = [r for r in core.store().rows("Cost_Log") if r.get("item") == "clip_sound" and r.get("episode_id") == "EPDUETS1"]
    assert len(asked) == 1 and len(rows) == 1, f"the same clip's sound was requested {len(asked)} times and booked {len(rows)} times ({[r.get('basis') for r in rows]})"

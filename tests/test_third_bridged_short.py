"""THIRD PR T9 (M-d) as it stands, pinned (the desk, 12 Dec 2026): in a month whose money is bridged past the reserve (governor.short_clip_s_max under
the cell SHORT_CLIP_S_MAX), an S1 or S3 Short (a paid clip every second when the month is not bridged) gives up its LAST paid clips first
(shorts2.bridge_cut): each becomes the beat's picture moved by code (a 'bridge' still). Shot 1 - the hook's first seconds - is always a paid clip,
and the loop still closes on it (the last shot is the first clip played backwards). The tests' own month (December, the shipped cells) is bridged."""
import os
import subprocess

from tests.test_v12_short import good
from whatifs import core
from whatifs import governor as G
from whatifs import media as MD
from whatifs import shorts2 as SH
from whatifs.org import shortseat as SEAT


def test_m_d_a_bridged_month_s_short_keeps_its_first_clip_and_its_loop_and_says_which_shot_is_still(monkeypatch, tmp_path):
    assert float(G.short_clip_s_max()) < core.S("SHORT_CLIP_S_MAX", float)                                     # this month is bridged
    n = [0]
    def moving(image_url, image_path, prompt, path, episode, hero=False, **k):
        n[0] += 1
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=5", "-vf", f"hue=h={47 * n[0]},scroll=vertical=0.004",
                        "-pix_fmt", "yuv420p", path], check=True)
        return path
    monkeypatch.setattr(MD, "animate", moving); rev = []; real = SH._reverse
    monkeypatch.setattr(SH, "_reverse", lambda src, o, sec: (rev.append(os.path.basename(src)), real(src, o, sec))[1])
    seen = {}
    for fmt in ("S1", "S3"):
        sc = good(fmt); wd = str(tmp_path / fmt); os.makedirs(wd)
        v = SH.voice(sc, "SHBR1", wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], fmt), sc, fmt); shots = pl["shots"]
        still = [i for i, s in enumerate(shots) if s.get("bridge")]
        assert shots[0]["type"] == "kling" and shots[0]["src"] == "picture" and not shots[0].get("bridge"), shots[0]      # shot 1, the hook: a paid clip
        assert shots[-1]["src"] == "loop" and shots[-1]["type"] == "kling" and not shots[-1].get("bridge")
        assert still == list(range(len(shots) - 1 - len(still), len(shots) - 1)), [(s["type"], s.get("src")) for s in shots]      # the LAST picture shots before the loop
        assert all(shots[i]["type"] == "still" and shots[i]["buy"] == 0 and shots[i]["move"] in SEAT.STILL_MOVES for i in still)
        m = SH.make(sc, v, pl, "SHBR1", wd)
        assert m["clips"] == len(shots) - 1 - len(still), (m["clips"], len(shots), still)                      # the loop shot and the stills are no paid clip
        assert rev[-1] == "c0.mp4" and m["loop_diff"] <= SH.LOOP_MAX, (rev, m["loop_diff"])                    # the loop closes on the first clip
        seen[fmt] = (len(shots), still)
    assert seen["S1"][1], seen                                                                                   # S1 here: one of its picture shots is moved by code

"""JOB 105 item 13: every filter chain of scenecut.join() is run once with the real ffmpeg on a tiny film - with and without the opening hook, the standing
question, the words file and the turn into the first picture (back). The file must be there, last as long as asked, and hold a picture and a sound. Offline."""
import itertools, json, shutil, subprocess
import numpy as np
import pytest
from PIL import Image
from whatifs import scenecut as SC

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg is not on this machine")

SECONDS, (W, H), RATE = 3.5, SC.SIZE, 10      # a Short's own picture size, so the hook and the question stand where they stand; over 3 s: the turn is only made for a piece longer than that


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    d = tmp_path_factory.mktemp("join"); silent, wav = str(d / "silent.mp4"), str(d / "sound.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=white:s={W}x{H}:r={RATE}:d={SECONDS},fade=t=out:st=0.5:d=1", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", silent], check=True, timeout=300)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=330:duration={SECONDS}", "-ar", "48000", wav], check=True, timeout=120)
    hook, stand = str(d / "hook.png"), str(d / "stand.png")
    ass = SC.captions([], str(d / "words.ass"), small=[(0.2, 1.5, "a kettle flies", SC.EDGE, SC.FIND_TOP, 7)], spoken=False)
    return {"dir": d, "silent": silent, "wav": wav, "hook": hook, "stand": stand, "ass": ass, "hook_box": SC.hook_overlay("BRICKS FALL ON THE BOSS", hook)[1], "stand_box": SC.stand_overlay("Did the kettle really fly away?", stand)[1]}


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height", "-of", "json", path], capture_output=True, text=True, check=True, timeout=60)
    return json.loads(r.stdout)["streams"]


def _frame(path, t, d, name):
    png = str(d / f"{name}_{t:.2f}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", png], check=True, timeout=120)
    return np.asarray(Image.open(png).convert("L"), float)


@pytest.mark.parametrize("hook,stand,ass,back", list(itertools.product((False, True), repeat=4)))
def test_every_chain_of_join_makes_a_whole_file(film, setting, capfd, hook, stand, ass, back):
    setting("SHORT_LOOP_S", "1.5")
    name = f"h{int(hook)}s{int(stand)}a{int(ass)}b{int(back)}"; out = str(film["dir"] / f"{name}.mp4")
    try:
        SC.join(film["silent"], film["wav"], film["ass"] if ass else None, out, SECONDS, hook_png=film["hook"] if hook else None, back=back, stand_png=film["stand"] if stand else None)
    except subprocess.CalledProcessError as x:
        pytest.fail(f"join() {name}: ffmpeg refused its chain ({x.returncode}): {' '.join(capfd.readouterr().err.split())[-400:]}")
    streams = _probe(out)
    kinds = [s["codec_type"] for s in streams]; assert kinds.count("video") == 1 and kinds.count("audio") == 1, kinds
    v = next(s for s in streams if s["codec_type"] == "video"); a = next(s for s in streams if s["codec_type"] == "audio")
    assert (int(v["width"]), int(v["height"])) == (W, H)
    assert abs(float(v["duration"]) - SECONDS) <= 0.15 and abs(float(a["duration"]) - SECONDS) <= 0.15, (v["duration"], a["duration"])
    at = {t: _frame(out, t, film["dir"], name) for t in (0.0, SECONDS / 2, SECONDS - 1.0 / RATE)}
    first, mid, last = (at[t][1300:1700].mean() for t in sorted(at))      # a band with no hook, question or words on it
    assert first > 200 and mid < 40, (first, mid)      # the film's own: white, then dark
    assert (last > 200) if back else (last < 40), last      # the turn: its last picture is its first one again; without it the film ends as it ends
    box = lambda f, b: f[int(b[1]) + 8:int(b[3]) - 8, int(b[0]) + 8:int(b[2]) - 8].mean()
    t0, tn = at[0.0], at[SECONDS - 1.0 / RATE]
    assert (box(t0, film["hook_box"]) < 190) == hook and (box(t0, film["stand_box"]) < 190) == stand      # on the first picture: the hook and the question where they are asked for
    if back:
        assert box(tn, film["hook_box"]) > 200 and (box(tn, film["stand_box"]) < 190) == stand      # on the last: the hook is long gone, the question still stands over the turn

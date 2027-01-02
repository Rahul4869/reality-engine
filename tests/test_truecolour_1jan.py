"""1 Jan 2027, order 8.8: what the viewer sees is the painted colour, in every piece, and every piece says how it is coded. Offline."""
import os, subprocess
import cv2, numpy as np, pytest
from whatifs import comicstage as CG, finish as FIN, joinfilm as JF, paintlive as PL, paintmove as PM, scenecut as SC, setfilm as SF, truecolour as TC

COLS = [(200, 40, 30), (40, 160, 60), (30, 60, 190), (240, 200, 150)]


def _bars(w=1920, h=1080):
    im = np.zeros((h, w, 3), np.uint8)
    for i, c in enumerate(COLS): im[:, i * w // 4:(i + 1) * w // 4] = c[::-1]
    return im


def _tags(path): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=color_range,color_space,color_transfer,color_primaries", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout.strip()
def _seen(path, y=.5):
    """The four colours as a player shows them: by BT.709, whatever is written on the file."""
    w, h = (int(v) for v in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)], capture_output=True, text=True).stdout.strip().split(",")[:2])
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "setparams=colorspace=bt709:range=tv,scale=in_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=rgb24", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(r, np.uint8).reshape(h, w, 3); return [tuple(int(v) for v in x[int(h * y), w // 8 + i * w // 4]) for i in range(4)]
def _near(got, want=COLS, by=5): return max(abs(a - b) for p, q in zip(got, want) for a, b in zip(p, q)) <= by
WHOLE = "tv,bt709,bt709,bt709"


@pytest.fixture
def bars(tmp_path): cv2.imwrite(str(tmp_path / "a.png"), _bars()); cv2.imwrite(str(tmp_path / "a.jpg"), _bars(), [1, 97]); return tmp_path


def _clip(d, name="clip.mp4", src="a.png", old=False):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "1", "-i", str(d / src), *([] if old else ["-vf", TC.CODED]), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", "-r", "24", *([] if old else TC.TAGS), str(d / name)], check=True); return str(d / name)


def test_a_scenes_pictures_keep_their_colours_from_jpeg_and_from_the_painter(bars):
    out = str(bars / "o.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "0.5", "-i", str(bars / "a.jpg"), *CG.code_words(24), out], check=True); assert _tags(out) == WHOLE and _near(_seen(out)), _seen(out)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", "24", "-i", "-", *CG.code_words(24), out], stdin=subprocess.PIPE); [p.stdin.write(_bars().tobytes()) for _ in range(6)]; p.stdin.close(); assert p.wait() == 0 and _tags(out) == WHOLE and _near(_seen(out)), _seen(out)


def test_a_clip_read_into_a_painting_and_a_clip_normed_keep_their_colours(bars):
    c = _clip(bars); got = PL.Clip(c)[3]; assert _near([tuple(int(v) for v in got[540, 240 + 480 * i][::-1]) for i in range(4)])
    jpg = str(bars / "j.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "1", "-i", str(bars / "a.jpg"), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-r", "24", jpg], check=True); got = PL.Clip(jpg)[2]; assert not TC.old(jpg) or _near([tuple(int(v) for v in got[540, 240 + 480 * i][::-1]) for i in range(4)], by=8)
    out = SF._norm(c, str(bars / "n.mp4"), 12); assert _tags(out) == WHOLE and _near(_seen(out))
    was = _clip(bars, "was.mp4", old=True); out = SF._norm(was, str(bars / "n2.mp4"), 12); assert _tags(out) == WHOLE and _near(_seen(out), _seen(was))      # a piece of a film begun before looks as it looked


def test_a_moved_picture_a_finish_and_a_join_keep_them_too(bars):
    out = str(bars / "m.mp4"); SF.moved(str(bars / "a.png"), out, .3, ("wide", "wide") if "wide" in SF.ZOOM else (next(iter(SF.ZOOM)),) * 2, 0); assert _tags(out) == WHOLE
    cube = str(bars / "s.cube"); n = 17; open(cube, "w").write(f"LUT_3D_SIZE {n}\n" + "\n".join("%.5f %.5f %.5f" % (r / 16, g / 16, b / 16) for b in range(n) for g in range(n) for r in range(n)) + "\n")      # a cube that changes nothing: what is left is the finish's own light
    def run(words): f = str(bars / "f.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "0.3", "-i", str(bars / "a.png"), *words, f], check=True); return f
    f = run(FIN.words(CG.code_words(24), cube, 1920, 1080)); png = str(bars / "g.png"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(bars / "a.png"), "-vf", FIN.graph(cube, 1920, 1080).split(",scale=out_color_matrix")[0], "-frames:v", "1", png], check=True); im = cv2.imread(png); want = [tuple(int(v) for v in im[540, 240 + 480 * i][::-1]) for i in range(4)]; assert _tags(f) == WHOLE and _near(_seen(f), want, 6), (_seen(f), want)


def test_an_old_piece_and_a_new_one_join_and_play(bars):
    """A film begun under the older code: its drawn pieces lie beside new ones and are joined as they are."""
    a, b = _clip(bars, "old.mp4", old=True), _clip(bars, "new.mp4"); l = bars / "l.txt"; l.write_text(f"file '{os.path.basename(a)}'\nfile '{os.path.basename(b)}'\n"); out = str(bars / "both.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(l), "-c", "copy", out], check=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-f", "null", "-"], capture_output=True, text=True); n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip().strip(","); assert r.returncode == 0 and not r.stderr.strip() and n == "50"      # 25 and 25


def test_a_scene_kept_from_the_older_look_is_drawn_anew_and_never_mixed(monkeypatch, tmp_path):
    """The name of a kept scene is made of everything that decides how it looks: the colours too."""
    from whatifs import paintfilm as PF
    seg = {"plan": {"layers": [], "secs": 2.0}, "fps": 24, "frames": 48}; now = PF.segment_name(seg, 1); real = open; other = tmp_path / "truecolour.py"; other.write_text("# the older look"); monkeypatch.setattr("builtins.open", lambda f, *a, **k: real(str(other) if str(f).endswith("truecolour.py") else f, *a, **k)); assert PF.segment_name(seg, 1) != now


def test_an_upright_painted_film_is_coded_so_as_well(bars, setting):
    from whatifs import paintcut as PC, paintshot as PS
    setting("PAINT_FINISH_ON", "FALSE"); cv2.imwrite(str(bars / "up.png"), _bars(360, 640)); out = str(bars / "up.mp4")
    PC.draw([{**PS.film([PS.place("up.png")], secs=.2, camera={"push": [1, 1]}, w=360, h=640, fps=30), "at": 0}], str(bars), str(bars / "up_f"), out); assert _tags(out) == WHOLE and _near(_seen(out), by=8), _seen(out)
    jpg = str(bars / "j.mp4"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "1", "-i", str(bars / "a.jpg"), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-r", "24", jpg], check=True); out = str(bars / "w.mp4"); SF._norm(jpg, out, 12); assert _tags(out) == WHOLE and _near(_seen(out))      # one that lies there from before says what it is, and is brought over


def test_a_short_says_it_too(bars):
    c = _clip(bars); w = str(bars / "s.wav"); subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=300:d=1", w], check=True); out = str(bars / "short.mp4"); ass = SC.captions([{"start": .1, "end": .5, "who": "", "words": [{"w": "so", "s": .1, "e": .5}]}], str(bars / "c.ass")); SC.join(c, w, ass, out, 1.0); assert _tags(out) == WHOLE and _near(_seen(out), by=8)


# ------------------------------------------------------------------ the long film's own road: the clip a painting comes alive with
SILENT = "scale=out_color_matrix=bt601:out_range=tv,format=yuv420p,setparams=range=unknown:color_primaries=unknown:color_trc=unknown:colorspace=unknown"
def _silent(d, name="silent.mp4"):
    """A clip as our moving-picture machine sent it until 1 Jan 2027, and as some sellers send theirs: coded by the old numbers, without a word about it."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-t", "1", "-i", str(d / "a.png"), "-vf", SILENT, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-r", "24", str(d / name)], check=True); assert "bt709" not in _tags(d / name); return str(d / name)


def test_a_silent_clip_goes_on_from_its_painting_without_a_jump_of_colour(bars):
    """Fourteen real clips of ours lay nearer to their paintings by the old numbers, all of them silent. A film half made keeps such clips."""
    got = PL.Clip(_silent(bars)); at = lambda x: [tuple(int(v) for v in x[540, 240 + 480 * i][::-1]) for i in range(4)]; assert _near(at(got[0])) and _near(at(got[3])), at(got[0])


def test_our_moving_picture_machine_says_how_its_clips_are_coded(bars, monkeypatch):
    import sys, types
    from whatifs import cloud_motion as CM
    class Writer:      # imageio's own, as far as this file uses it: raw pictures into ffmpeg, its words behind them
        def __init__(s, p, fps, codec, quality, macro_block_size, pixelformat, output_params): s.p = p; s.words = ["-r", str(fps), "-i", "-", "-an", "-vcodec", codec, "-pix_fmt", pixelformat, *output_params, p]; s.v = []
        def __enter__(s): return s
        def append_data(s, f): s.v.append(f)
        def __exit__(s, *a): h, w = s.v[0].shape[:2]; subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", *s.words], input=b"".join(f.tobytes() for f in s.v), check=True)
    v2 = types.ModuleType("imageio.v2"); v2.get_writer = lambda p, **k: Writer(p, **k); top = types.ModuleType("imageio"); top.v2 = v2; monkeypatch.setitem(sys.modules, "imageio", top); monkeypatch.setitem(sys.modules, "imageio.v2", v2)
    f = str(bars / "m.mp4"); open(f, "wb").write(CM._mp4([_bars()[..., ::-1].copy()] * 6)); assert _tags(f) == WHOLE and _near(_seen(f)), (_tags(f), _seen(f))


def test_the_film_about_the_making_shows_the_films_own_colours(bars):
    from whatifs import makingof as MO
    got = MO.Reel(_clip(bars)).at(.1); h, w = got.shape[:2]; assert _near([tuple(int(v) for v in got[h // 2, w // 8 + i * w // 4]) for i in range(4)])
    f = str(bars / "k.mp4"); p = subprocess.Popen(MO.coder(f), stdin=subprocess.PIPE); im = cv2.resize(_bars(), (MO.W, MO.H), interpolation=cv2.INTER_NEAREST)[..., ::-1]; [p.stdin.write(im.tobytes()) for _ in range(6)]; p.stdin.close(); assert p.wait() == 0
    assert _tags(f) == WHOLE and _near(_seen(f)), _seen(f)


def test_a_clip_that_says_nothing_keeps_its_colours_beside_one_that_does(tmp_path):
    """Found by the suite of 1 January: where clips of both sorts met, ffmpeg turned one of them into other colours, and a Short jumped at its loop."""
    from whatifs import badsecond as BS, ownfilm as OF, shorts2 as SH
    a, b = str(tmp_path / "a.mp4"), str(tmp_path / "b.mp4"); run = lambda *x: subprocess.run(["ffmpeg", "-y", "-v", "error", *x], check=True)
    run("-f", "lavfi", "-i", "color=c=0xC8281E:s=320x180:r=30:d=1", "-f", "lavfi", "-i", "sine=d=1", "-pix_fmt", "yuv420p", "-c:v", "libx264", a); run("-i", a, "-vf", TC.SAYS, "-an", "-c:v", "libx264", *TC.TAGS, b)
    def yuv(path, at): r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(path), "-vf", "scale=1:1", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True).stdout; return [int(x) for x in r[:3]]
    os.makedirs(tmp_path / "own"); same = lambda path, *ts: max(abs(x - y) for t in ts[1:] for x, y in zip(yuv(path, ts[0]), yuv(path, t))) <= 1
    got = OF._joined([{"key": "a", "secs": .5}, {"key": "b", "secs": .5}], {"a": [a], "b": [b]}, str(tmp_path), "k"); assert got and same(got, .1, .8), (yuv(got, .1), yuv(got, .8))
    short = str(tmp_path / "s.mp4"); run("-t", "0.3", "-i", b, "-c:v", "libx264", *TC.TAGS, short)      # a cover is as long as its stretch
    got = BS.compose(a, str(tmp_path / "c.mp4"), [{"a": .3, "b": .6, "clip": short}]); assert same(got, .1, .45, .8), [yuv(got, t) for t in (.1, .45, .8)]
    assert SH._joint(a, .5, b) < .005

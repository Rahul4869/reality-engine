"""24 Dec 2026, board L10 and S6: the look at a picture knows a wrong size, and the finished cover is asked for among eight real ones. Stand-in makers and eyes: no key, no network, no money. Whether a model sees either is NOT shown here."""
import datetime as dt, io, json, os, sys
import pytest
from PIL import Image
from whatifs import cli, core, models as M, smallwatch as SWT, storycover as COV, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import _pic, bad, eye, fine, first, road      # noqa: F401 - fixtures
from tests.test_covers_24dec import job, tale      # noqa: F401 - fixture
from tests.test_story_run import YES, _looks, _shorts, road as whole      # noqa: F401 - fixture: the real run offline

NOW = dt.datetime(2026, 12, 24, 12, tzinfo=dt.timezone.utc)
def scene(st, k): return ST.shots(st)[k - 1]["start"].replace('"', "'")
def pair(st):
    """(an earlier picture, a later one) of one place with one of its people in both."""
    return next((j, k) for k in ST.pictures(st) for j in [next((j for j in reversed(ST.pictures(st)) if j < k and ST.shots(st)[j - 1]["place"] == ST.shots(st)[k - 1]["place"] and set(ST.shots(st)[j - 1]["figures"]) & set(ST.shots(st)[k - 1]["figures"])), 0)] if j)


# ------------------------------------------------------------------ L10: a wrong size
def test_the_look_at_a_picture_asks_for_a_wrong_size_and_a_look_at_a_clip_or_a_covers_own_picture_does_not(eye, tmp_path, monkeypatch):
    st = first(); p = _pic(tmp_path / "a.png"); SP.look(p, st, 1, None, "SHZ1"); ask = eye.asked[-1][0]; assert ", size" in ask.split('"kind": "one of ')[1].split('"')[0] and " size = somebody or something in front is far too big or far too small against the others" in ask and "so small that a phone shows no face" in ask
    assert "size" in SP.SOFT and "size" not in SP.HARD and "against picture" not in ask.split(" size = ")[1]      # nothing lies before it
    monkeypatch.setattr(SP, "frames", lambda path, n=5: [Image.new("RGB", (9, 16))] * 5); clip = tmp_path / "c.mp4"; clip.write_bytes(b"clip"); SP.look(str(clip), st, 1, None, "SHZ1"); assert " size = " not in eye.asked[-1][0]
    st2 = tale("deleted"); SP.look(p, COV._alone(st2, COV.wanted(st2), COV.wanted(st2)["own"]), 1, None, "SHZ1"); assert " size = " not in eye.asked[-1][0]

def test_the_sizes_are_held_against_the_picture_before_it(road, eye):
    st = first(); j, k = pair(st); _by, go = road(st, machine=False); go(); asks = [(a, n) for a, n in eye.asked if f'The scene: "{scene(st, k)}"\n' in a and "It is picture 1." in a]; assert len(asks) == 1
    ask, n = asks[0]; assert "Picture 3 is the picture before it in the film: hold only the sizes against it." in ask and "or against picture 3, the one before it in the film" in ask and n == 3 + ("COVER" in ask)
    one = [n for a, n in eye.asked if f'The scene: "{scene(st, 1)}"\n' in a and "It is picture 1." in a]; assert one and "before it in the film" not in next(a for a, _n in eye.asked if f'The scene: "{scene(st, 1)}"\n' in a)

def test_a_wrong_size_that_a_second_look_confirms_is_drawn_again_once_and_never_holds_the_film(road, eye):
    st = first(); _j, k = pair(st); eye.says(f'The scene: "{scene(st, k)}"\n', bad("size", "the dog is as tall as the man", draw="the dog reaches to his knee")); by, go = road(st, machine=False); r = go()
    sent = [w for what, want in by[0].asked if what == "pictures" for i, w, _n in want if i == k]; assert len(sent) == 2 and sent[1].startswith("the dog reaches to his knee. ") and r["soft"][k] == ["size"] and r["bought"] >= 0      # a second try, then it stands
    sure = [(a, n) for a, n in eye.asked if 'Somebody who looked at it says: "size: the dog' in a]; assert len(sure) == 2 and all("comes the picture before it in the film, for the sizes alone" in a and n == 3 for a, n in sure)

def test_a_wrong_size_that_the_second_look_takes_back_buys_nothing(road, eye):
    st = first(); _j, k = pair(st); eye.says('says: "size:', {"broken": False, "seen": False, "wanted": True, "why": "he is a giant here"}); eye.says(f'The scene: "{scene(st, k)}"\n', bad("size", "he is as tall as a house")); by, go = road(st, machine=False); r = go()
    assert len([i for what, want in by[0].asked if what == "pictures" for i, _w, _n in want if i == k]) == 1 and k not in r["soft"]

def test_the_second_look_at_a_covers_picture_gets_the_sheet_and_not_the_small_cover(eye, tmp_path):
    st = tale("the-reply"); sheet = _pic(tmp_path / "s.png", 5, size=(400, 300)); got = []; k = COV.wanted(st)["shot"]; real = M.ask_vision
    def look(system, prompt, images, **q): got.append((prompt, images)); return bad("hand") if len(got) == 1 else {"broken": True, "seen": True, "wanted": False, "why": "six"}
    M.ask_vision = look
    try: SP.look(_pic(tmp_path / "a.png"), st, k, sheet, "SHZ2")
    finally: M.ask_vision = real
    assert "COVER" in got[0][0] and len(got[0][1]) == 3 and got[1][1][-1] == got[0][1][1] == SP._b64(Image.open(sheet), 1200)


# ------------------------------------------------------------------ S6: which would you tap
def shorts(n, channel=lambda i: f"UC{i}"): return [{"video_id": f"vid{i:08d}", "channel_id": channel(i), "views": 9_000_000 - i, "ring": "lane", "published": core.iso(NOW - dt.timedelta(days=3))} for i in range(n)]

@pytest.fixture
def page(monkeypatch, setting, tmp_path):
    """The watch list holds twelve Shorts; go(answer) lays our cover among them: (what is written down, the question, the picture)."""
    setting("STORY_BESIDE_ON", "TRUE"); g = type("G", (), {"rows": shorts(12), "sent": [], "log": []})(); monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(COV, "now_utc", lambda: NOW); monkeypatch.setattr(SWT, "safe_rows", lambda tab: g.rows); monkeypatch.setattr(COV, "log", lambda m, *a, public=None, **k: g.log.append((m, public)))
    cover = tmp_path / "cover.jpg"; Image.new("RGB", (1080, 1920), (255, 0, 0)).save(cover, quality=95); g.cover = str(cover)
    def go(answer=None, ep="SHB1"):
        def look(system, prompt, images, episode=None, roles=None):
            g.sent.append((prompt, images, roles))
            if isinstance(answer, Exception): raise answer
            return answer or {"first": g.at(), "second": 1, "why": "the red", "sees": {str(i): "all red" if i == g.at() else "another" for i in range(1, 10)}}
        monkeypatch.setattr(M, "ask_vision", look); return COV.beside(ep, g.cover)
    def at():
        """Where our red cover stands on the page that was sent, found on the picture itself."""
        import base64
        im = Image.open(io.BytesIO(base64.b64decode(g.sent[-1][1][0][1]))).convert("RGB"); w, h = 3 * COV.SMALL[0], 3 * COV.SMALL[1]; dot = lambda i: im.getpixel((12 + i % 3 * (w + 12) + w // 2, i // 3 * (h + 40) + 40 + h // 2)); red = [i + 1 for i in range(9) if dot(i)[0] > 230 and max(dot(i)[1:]) < 25]; assert len(red) == 1; return red[0]
    g.go, g.at = go, at; return g

def test_our_cover_stands_among_eight_real_ones_and_nobody_says_which_is_ours(page):
    r = page.go(); ask, images, roles = page.sent[0]; assert len(images) == 1 and roles == ("gem_flash",) and "9 covers of short videos" in ask and "ours" not in ask.lower() and "SHB1" not in ask
    assert r == {"status": "first", "why": "", "answer": {"of": 9, "sees": "all red", "pulled": "the red"}}
    assert len({(page.go(ep=f"SHB{i}"), page.at())[1] for i in range(12)}) > 3      # not always the same place

def test_what_he_taps_is_only_written_down(page):
    page.go(); ours = page.at(); other = ours % 9 + 1; third = other % 9 + 1; sees = {str(i): f"cover {i}" for i in range(1, 10)}
    assert page.go({"first": other, "second": ours, "why": "a shark", "sees": sees})["status"] == "second"; r = page.go({"first": other, "second": third, "why": "a shark", "sees": sees}); assert r["status"] == "passed over" and r["answer"]["sees"] == f"cover {ours}" and r["answer"]["pulled"] == "a shark"
    assert all(p and "shark" not in p and "cover 1" not in p and "passed" not in p and "first" not in p for _m, p in page.log)      # the public log never says what a look thought of a film that is not out

def test_one_cover_of_each_channel_first_and_only_a_videos_own_name_goes_into_an_address(page, monkeypatch):
    asked = []; monkeypatch.setattr(COV, "_public", lambda v: asked.append(v) or Image.new("RGB", (339, 510))); page.rows = shorts(12, channel=lambda i: "UCbig" if i < 9 else f"UC{i}") + [dict(shorts(1)[0], video_id="../../etc/pw", channel_id="UCx")]
    assert len(COV._theirs(NOW)) == 8 and sorted(asked)[0] == "vid00000000" and set(asked) >= {f"vid{i:08d}" for i in (0, 9, 10, 11)} and not any("/" in v for v in asked)

@pytest.mark.parametrize("what", ["few", "no answer", "half an answer", "no cover", "off"])
def test_it_never_stops_a_film(page, setting, what):
    if what == "few": page.rows = shorts(3)
    if what == "no cover": page.cover = "nowhere.jpg"
    if what == "off": setting("STORY_BESIDE_ON", "FALSE")
    r = page.go(RuntimeError("out") if what == "no answer" else {"first": 2} if what == "half an answer" else None); assert r is None if what == "off" else r["status"] == "not asked" and r["why"] and r["answer"] is None
    assert len(page.sent) == (what in ("no answer", "half an answer"))

def test_a_public_cover_is_read_from_its_public_address_and_kept_nowhere(monkeypatch, tmp_path):
    import requests
    b = io.BytesIO(); Image.new("RGB", (1080, 1920), (0, 200, 0)).save(b, "JPEG"); got = []; monkeypatch.setattr(COV, "FAKE", False); monkeypatch.chdir(tmp_path); was = set(tmp_path.rglob("*")); answers = [200, 404, None]
    def get(url, **k):
        got.append((url, k)); a = answers.pop(0)
        if a is None: raise OSError("no line")
        return type("R", (), {"status_code": a, "content": b.getvalue()})()
    monkeypatch.setattr(requests, "get", get); im = COV._public("abcdefghijk"); assert im.size == (339, 510) and im.getpixel((9, 9))[1] > 150 and COV._public("abcdefghijk") is None and COV._public("abcdefghijk") is None
    assert got[0] == ("https://i.ytimg.com/vi/abcdefghijk/oardefault.jpg", {"timeout": 10}) and set(tmp_path.rglob("*")) == was

def test_its_switch_and_its_price(setting):
    assert core.DEFAULTS["STORY_BESIDE_ON"][0] == "TRUE"; setting("STORY_BESIDE_ON", "FALSE"); assert "cover_beside" not in {x["key"] for x in STR.lines([])}
    setting("STORY_BESIDE_ON", "TRUE"); line = next(x for x in STR.lines([]) if x["key"] == "cover_beside"); assert line["inr"] == STR.look_inr()

def test_the_run_asks_once_with_the_finished_cover_and_its_row_keeps_the_answer(whole, monkeypatch, setting, capsys):
    _looks(monkeypatch, [YES]); setting("PAUSED", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE"); monkeypatch.setattr(SP, "free", lambda ep, wd: True); asked = []
    monkeypatch.setattr(COV, "beside", lambda ep, path: asked.append(os.path.isfile(path)) or {"status": "passed over", "why": "", "answer": {"of": 9, "sees": "a man", "pulled": "a shark"}})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", "--rehearse"]); cli.main(); capsys.readouterr(); r = _shorts()[0]; assert asked == [True] and r["checks"] == "pass" and json.loads(r["stranger"])["cover_beside"]["answer"]["sees"] == "a man"      # passed over, and it goes on all the same

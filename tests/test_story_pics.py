"""THE STORY ROAD, piece 2 (23 Dec 2026): the people, pictures and clips of a story. Stand-in makers and stand-in eyes only: no key, no network, no money."""
import copy, json, os, re, subprocess
import numpy as np, pytest
from PIL import Image
from whatifs import core, freemotion as FM, models as M, sellers as SL, samplekinds as SK, shorts2 as SH, storypics as SP, storyshort as ST
from tests.test_freemotion import KEYS, _rows, _starts, cloud      # noqa: F401 - fixture


def first(i=0): return copy.deepcopy(ST.first_list()[i])
def fine(**k): return dict({"count": "all whole", "faults": [], "appeal": 7, "draw": ""}, **k)
def bad(kind, what="left", **k): return fine(faults=[{"kind": kind, "what": what}], **k)
def _pic(path, n=0, size=(48, 85)):
    a = np.random.default_rng(n).integers(30, 220, (17, 10, 3), dtype=np.uint8); Image.fromarray(a).resize(size, Image.BICUBIC).save(path); return str(path)


@pytest.fixture
def eye(monkeypatch):
    """The look at a picture or a clip: say(k, answer, ...) lines up the answers of shot k, first come first served; everything else is fine."""
    class Eye:
        def __init__(self): self.asked, self.next, self.scene = [], {}, {}
        def says(self, words, *answers): self.next[words] = list(answers)
    e = Eye()
    def look(system, prompt, images, episode=None, roles=None):
        e.asked.append((prompt, len(images)))
        for w, line in e.next.items():
            if w in prompt and line: return line.pop(0) if len(line) > 1 else line[0]
        return {"best": 2} if "tries of ONE person" in prompt else fine()
    monkeypatch.setattr(M, "ask_vision", look); return e


class Maker:
    """A stand-in for one of the two makers: what it was asked, and what it does not bring home."""
    CLIPS = ()
    def __init__(self, name, wd, gone=(), tries=False): self.name, self.wd, self.gone, self.tries, self.asked, self.rows, self.bought, self.closed, self.n = name, str(wd), set(gone), tries, [], [], [], 0, 0; self.film = type("F", (), {"told": 1.25})()
    def _file(self, key, ext):
        self.n += 1; p = os.path.join(self.wd, f"{self.name}_{key}_{self.n}.{ext}".replace("-", ""))
        if ext == "png": _pic(p, self.n)
        else: open(p, "wb").write(b"clip %d" % self.n)
        self.bought.append(p); return p
    def sheets(self, figs): self.asked.append(("sheets", [f["id"] for f in figs])); return {} if "sheets" in self.gone else {f["id"]: [self._file(f["id"], "png") for _ in range(3)] for f in figs}
    def pictures(self, st, want, refs): self.asked.append(("pictures", want)); return {k: [self._file(k, "png") for _ in range(n if self.tries else 1)] for k, _w, n in want if ("p", k) not in self.gone and "pictures" not in self.gone}
    def clips(self, want, pics): self.asked.append(("clips", want)); return {k: [self._file(k, "mp4")] for k, _w, _s in want if ("c", k) not in self.gone and "clips" not in self.gone}
    def anew(self): self.asked.append(("anew", []))      # every clip of the film from this one (storypics.StandIn.anew)
    def booked(self, item): self.rows.append(item)
    def close(self): self.closed += 1


@pytest.fixture
def road(monkeypatch, tmp_path, eye):
    """make() of a story with two stand-in makers; the frames of a stand-in clip are three small pictures. No test sees what another one's film of the same name had made."""
    monkeypatch.setattr(SP, "_FILM", {}); monkeypatch.setattr(SP, "frames", lambda path, n=5: [Image.new("RGB", (9, 16), (i, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    def go(st, machine=True, **k):
        by = ([Maker("machine", tmp_path, **k.pop("free", {}))] if machine else []) + [Maker("stand-in", tmp_path, **k.pop("paid", {}))]
        monkeypatch.setattr(SP, "makers", lambda ep, wd: by); return by, lambda: SP.make(st, [2.0] * len(ST.shots(st)), "SHST", str(tmp_path / "wd"))
    return go


# ------------------------------------------------------------------ the words
def test_every_word_that_goes_out_is_plain_fits_and_passes_the_makers_own_door():
    for st in ST.first_list():
        for k, x in enumerate(ST.shots(st), 1):
            w, s, c = SP.picture_words(st, k), SP.picture_words(st, k, short=True), SP.clip_words(st, k)
            assert all(t.isascii() for t in (w, s, c)) and len(s) <= SK.text_most("pic_google") and s.startswith(x["start"][:60])
            assert SP.light(st, k) in s and s.count(". ") >= w.count(". ") - 2 and st["never"] in s, (st["id"], k)      # 24 Dec 2026: the bought maker hears the light and the whole look too, nothing is cut off
            assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": c}, "clip")[1] == "", (st["id"], k)

def test_the_picture_names_its_people_in_the_order_of_the_sheet_and_says_nobody_is_drawn_twice():
    st = first(); k = next(k for k, x in enumerate(ST.shots(st), 1) if len(x["figures"]) == 2); two = SP._who(st, ST.shots(st)[k - 1]["figures"]); w = SP.picture_words(st, k)
    assert f"from left to right: {two[0]} and {two[1]}." in w and "each ONE time" in w and "two hands" in w and SP.STYLE in w
    one = next(k for k, x in enumerate(ST.shots(st), 1) if len(x["figures"]) == 1); assert "shows one person twice, near and whole" in SP.picture_words(st, one)
    none = next(k for k, x in enumerate(ST.shots(st), 1) if not x["figures"]); w = SP.picture_words(st, none); assert "reference" not in w and SP.THING in w and SP.STYLE not in w

def test_the_light_follows_the_storys_mood_and_changes_where_it_turns():
    st = first(); st["mood"] = {"main": "PLAYFUL", "second": "TENDER", "turn_beat": 3}; n = len(st["beats"][0]["shots"]) + len(st["beats"][1]["shots"])
    assert SP.LIGHT["PLAYFUL"] in SP.picture_words(st, 1) and SP.LIGHT["PLAYFUL"] in SP.picture_words(st, n) and SP.LIGHT["TENDER"] in SP.picture_words(st, n + 1)

def test_a_clips_words_name_nobody_who_is_not_in_its_picture_and_never_a_heartbeat():
    st = first(); x = ST.shots(st)[5]; assert x["figures"] == ["SHE"]
    x["act"] = "she lifts the cup, the young man waves behind her, then her heartbeat jumps and she smiles"; x["end"] = "The cup is high; the young man is gone."
    for b in st["beats"]:
        for y in b["shots"]:
            if y["start"] == x["start"]: y.update(act=x["act"], end=x["end"])
    w = SP.clip_words(st, 6); assert "young man" not in w and "heartbeat" not in w and "She lifts the cup, then a jolt in the chest jumps and she smiles." in w and "The cup is high." in w
    for st in ST.first_list():
        for k, x in enumerate(ST.shots(st), 1):
            for f in st["figures"]:
                if f["id"] not in x["figures"]: assert SP._who(st, [f["id"]])[0].lower() not in SP.clip_words(st, k).lower(), (st["id"], k)

def test_a_look_nobody_may_have_is_in_the_words_in_the_no_words_and_in_the_question(eye, tmp_path, monkeypatch):
    st = next(s for s in ST.first_list() if s.get("never")); assert f"Never in this picture: {st['never']}." in SP.picture_words(st, 1)
    got = {}; m = SP.Machine.__new__(SP.Machine); m.ep = "SHX"; m._ask = lambda what, jobs: got.update({what: jobs}) or {}; m.pictures(st, [(1, "words", 2)], {1: "sheet.jpg"})
    no = got["edit"][0]["no"]; assert no == SP.NOT_THIS + ", " + st["never"].split(":")[0] and "blond hair" in no and "knitted sweater" not in no and got["edit"][0]["seeds"] == 2 and "cartoon, 3D render" not in no and "smiling" not in no
    SP.look(_pic(tmp_path / "a.png"), st, 1, None, "SHX"); assert "known_figure" in eye.asked[0][0] and f"here above all: {st['never']}" in eye.asked[0][0]


# ------------------------------------------------------------------ the sheets
def test_one_joined_sheet_a_shot_near_and_whole_for_one_person_side_by_side_for_two(tmp_path):
    a, b = _pic(tmp_path / "a.png", 1, (1152, 2048)), _pic(tmp_path / "b.png", 2, (1152, 2048))
    one, two = (Image.open(SP.joined(f, {"A": a, "B": b}, str(tmp_path / f"{len(f)}.jpg"))) for f in (["A"], ["A", "B"]))
    near = SP._close(Image.open(a)); wide = round(near.width * 1100 / near.height); assert one.size == (wide + round(1152 * 1100 / 2048), 1100) and two.size == (wide * 2, 1100)

def test_the_kept_people_are_never_drawn_again_and_a_new_one_is_drawn_once_the_best_of_its_tries(road, tmp_path, eye):
    st = first(); by, go = road(st); sh = SP.sheets(st, "SHST", str(tmp_path), by); new = [f["id"] for f in st["figures"] if f["id"] not in ("YOU", "SHE")]
    assert by[0].asked == [("sheets", new)] and by[1].asked == [] and sh["YOU"].endswith("you.jpg") and set(sh) == {f["id"] for f in st["figures"]}
    assert open(sh[new[0]], "rb").read() and np.array_equal(np.asarray(Image.open(sh[new[0]])), np.asarray(Image.open(by[0].bought[1])))      # the eye said: number 2

def test_somebody_nobody_can_draw_holds_the_film_before_any_picture(road):
    by, go = road(first(), free={"gone": {"sheets"}}, paid={"gone": {"sheets"}})
    with pytest.raises(SP.Held, match="nobody could draw her dad"): go()
    assert not [a for m in by for a in m.asked if a[0] != "sheets"] and by[0].closed == by[1].closed == 1


# ------------------------------------------------------------------ the look
def test_the_look_asks_for_hands_ears_arms_and_the_face_beside_the_sheet(eye, tmp_path):
    st = first(); p = _pic(tmp_path / "a.png"); r = SP.look(p, st, 3, _pic(tmp_path / "s.png", 5), "SHST"); ask, n = eye.asked[0]
    assert r == {"faults": [], "appeal": 7.0, "draw": ""} and n == 2 and "Picture 2 is the sheet" in ask and "COUNT the hands, arms, legs, ears and the fingers" in ask and "her dad" in ask
    for kind in ("hand", "finger", "arm", "ear", "face", "double", "extra_person", "not_the_same"): assert kind in ask
    eye.says("You look for faults", {"faults": [{"kind": "arm", "what": "a third arm"}, {"kind": "mood", "what": "sad"}, "x"], "appeal": "99", "draw": "one arm on the table"})
    assert SP.look(p, st, 1, None, "SHST") == {"faults": [("arm", "a third arm")], "appeal": 10.0, "draw": "one arm on the table"}

def test_a_clip_is_looked_at_four_times_a_second_with_the_sheet(eye, tmp_path):
    p = str(tmp_path / "c.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=72x128:rate=24:duration=2.5", "-pix_fmt", "yuv420p", p], check=True)
    SP.look(p, first(), 1, _pic(tmp_path / "s.png"), "SHST"); ask, n = eye.asked[0]; assert n == 3 and len(SP.frames(p)) == 10 and "Pictures 1 to 2" in ask and "10 moments of it, 4 a second" in ask and "for a moment" in ask and " -> " in ask and "still = nothing moves" in ask
    open(p, "wb").write(b"no clip"); assert SP.look(p, first(), 1, None, "SHST")["faults"][0][0] == "unseen" and len(eye.asked) == 1

@pytest.mark.parametrize("answer", [None, {}, {"faults": "none"}])
def test_a_look_that_is_out_holds_the_film_and_nothing_more_is_paid(road, eye, answer):
    eye.says("You look for faults", answer); by, go = road(first())
    with pytest.raises(SP.Held, match="gave no answer"): go()
    assert [a[0] for a in by[0].asked] == ["sheets", "pictures"] and by[1].asked == []

def test_ten_moments_stand_side_by_side_on_two_pictures_in_their_order():
    from PIL import Image
    ims = [Image.new("RGB", (720, 1280), (20 * i, 0, 0)) for i in range(10)]; a, b = SP.side_by_side(ims)
    assert a.size == (3 * SP.TILE_W, 2 * round(SP.TILE_W * 1280 / 720)) and [a.getpixel((SP.TILE_W * x + 9, y))[0] for y in (9, a.height - 9) for x in range(3)] == [0, 20, 40, 60, 80, 100] and [b.getpixel((SP.TILE_W * x + 9, 9))[0] for x in range(3)] == [120, 140, 160]

def test_an_order_for_a_clip_never_holds_a_word_that_draws_fire_and_keeps_its_edges_empty():
    st = first(); x = ST.shots(st)[0]; x["act"] = "The candle light flickers, a bell strikes, his heartbeat jumps"; w = SP.clip_words(st, 1)
    assert not re.search(r"flicker|strikes|heartbeat", w) and "glows" in w and "nothing comes in from the edges" in w and "each hand stays where it is unless it is told to move" in w


# ------------------------------------------------------------------ a fault: again, then the other maker, then held
def scene(st, k): return ST.shots(st)[k - 1]["start"].replace('"', "'")

def test_a_faulty_picture_is_made_again_with_what_to_draw_instead_in_front(road, eye):
    st = first(); k = ST.pictures(st)[1]; eye.says(f'The scene: "{scene(st, k)}"\n', bad("hand", "a third hand", draw="one hand on the bag"), fine()); by, go = road(st); r = go()
    asked = [w for what, w in by[0].asked if what == "pictures"]; assert [x[0] for x in asked[1]] == [k] and asked[1][0][1].startswith("one hand on the bag. ") and asked[1][0][1].endswith("Everybody has two arms, two hands and two ears.")
    assert by[1].asked == [] and r["again"] == 1 and r["bought"] == 0

def test_what_the_machine_cannot_make_whole_is_bought_and_a_fault_that_stays_in_three_shots_holds_the_film(road, eye):
    st = first(); k = ST.pictures(st)[1]; line = f'The scene: "{scene(st, k)}"\n'; eye.says(line, bad("arm"), bad("arm"), fine()); by, go = road(st); go()
    assert [[x[0] for x in w] for what, w in by[1].asked] == [[k]]                                          # that one picture alone, once
    for j in ST.pictures(st)[1:4]: eye.says(f'The scene: "{scene(st, j)}"\n', bad("arm", "a third arm"))      # STAGE 1 row 15: one or two such shots do without (tests/test_stage1_onebad.py)
    by, go = road(st)
    with pytest.raises(SP.Held, match=rf"a fault stays in the picture of shot {k} \(arm: a third arm\)"): go()
    assert [a[0] for a in by[0].asked].count("pictures") == 2 and [a[0] for a in by[1].asked] == ["pictures", "pictures"] and not [a for m in by for a in m.asked if a[0] == "clips"]      # no clip is paid for

def test_a_small_fault_is_made_again_once_and_then_stands(road, eye):
    st = first(); k = ST.pictures(st)[1]; eye.says(f'The scene: "{scene(st, k)}"\n', bad("melted")); by, go = road(st); r = go()
    assert [a[0] for a in by[0].asked].count("pictures") == 2 and by[1].asked == [] and r["soft"][k] == ["melted"]

def test_of_several_tries_the_whole_one_and_then_the_most_appealing_is_taken(road, eye, setting):
    setting("STORY_TRIES", "2"); st = first(); own = ST.pictures(st); hero = [k for k in own if ST.shots(st)[k - 1]["hero"]]; k = next(k for k in own if k != 1 and k not in hero)
    eye.says(f'The scene: "{scene(st, k)}"\n', bad("ear"), fine(appeal=4)); by, go = road(st, free={"tries": True}); r = go(); want = {k: n for what, w in by[0].asked if what == "pictures" for k, _w, n in w}
    assert want[1] == 3 and all(want[h] == 3 for h in hero) and want[k] == 2 and by[1].asked == [] and len([a for a in by[0].asked if a[0] == "pictures"]) == 1
    said = [{"faults": [], "appeal": 5}, {"faults": [("scene", "")], "appeal": 9}, {"faults": [], "appeal": 8}, {"faults": [("arm", "")], "appeal": 10}]; assert SP._best(said) == 2


def test_the_near_half_of_a_sheet_is_the_face_and_not_the_edges_or_the_feet(tmp_path):
    im = Image.new("RGB", (100, 200), (0, 0, 255)); im.paste((255, 0, 0), (0, 0, 9, 200)); im.paste((255, 0, 0), (91, 0, 100, 200)); im.paste((255, 0, 0), (0, 130, 100, 200)); near = np.asarray(SP._close(im))
    assert near.shape[:2] == (120, 78) and not (near[..., 0] > 0).any()

def test_a_look_that_fails_once_is_asked_once_more(eye, tmp_path):
    eye.says("You look for faults", None, bad("arm")); assert SP.look(_pic(tmp_path / "a.png"), first(), 1, None, "SHST")["faults"] == [("arm", "left")] and [("Is it really broken" in q) for q, _n in eye.asked] == [False, False, True]      # and a grave fault is looked at a second time

def test_a_kept_person_in_other_clothes_is_drawn_anew(road, tmp_path):
    st = first(); st["figures"][1]["words"] += " Tonight a red silk dress."; by, _go = road(st); sh = SP.sheets(st, "SHST", str(tmp_path), by); assert "SHE" in by[0].asked[0][1] and "cast" not in sh["SHE"] and "cast" in sh["YOU"]

def test_a_machine_that_brings_nothing_is_not_asked_a_second_time(road):
    by, go = road(first(), free={"gone": {"pictures"}}); go(); assert [a[0] for a in by[0].asked].count("pictures") == 1 and [a[0] for a in by[1].asked].count("pictures") == 1

def test_a_second_try_that_is_worse_does_not_replace_the_first(road, eye):
    st = first(); k = ST.pictures(st)[1]; eye.says(f'The scene: "{scene(st, k)}"\n', bad("melted"), fine(faults=[{"kind": "melted", "what": "a"}, {"kind": "style", "what": "b"}])); by, go = road(st); r = go()
    mine = [p for p in by[0].bought if f"machine_{k}_" in p and p.endswith(".png")]; assert len(mine) == 2 and np.array_equal(np.asarray(Image.open(r["pictures"][k - 1])), np.asarray(Image.open(mine[0])))

def test_a_faulty_clip_of_the_machine_never_goes_in_and_one_or_two_are_moved_by_code_never_bought_from_another_maker(road, eye):
    st = first(); who = ST.filmed(st)[2]; thing = next(k for k in range(2, len(ST.shots(st)) + 1) if k not in ST.filmed(st) and abs(k - who) > 1); x = lambda k: ST.shots(st)[k - 1]
    for k in (who, thing): eye.says(f'{x(k)["start"]} -> {x(k)["end"]}'.replace('"', "'"), bad("hand"), bad("hand"), fine())
    by, go = road(st); r = go(); assert not [a for a in by[1].asked if a[0] == "clips"] and sorted(r["by_code"]) == sorted([who, thing]) and r["stood_in"] == [who]      # one clip maker a film (24 Dec 2026)


# ------------------------------------------------------------------ who moves what
def test_the_machine_films_every_shot_and_the_outcome_lies_in_order(road, tmp_path):
    st = first(); by, go = road(st); r = go(); n = len(ST.shots(st)); films = [w for what, w in by[0].asked if what == "clips"]
    assert len(films) == 1 and sorted(x[0] for x in films[0]) == list(range(1, n + 1)) and r["by_code"] == [] and r["bought"] == 0 and by[1].asked == [] and r["machine_usd"] == 1.25
    assert r["clips"] == [os.path.join(str(tmp_path / "wd"), f"c{i}.mp4") for i in range(n)] and all(os.path.isfile(p) for p in r["clips"] + r["pictures"]) and len(set(open(p, "rb").read() for p in r["clips"])) == n
    assert by[0].closed == by[1].closed == 1 and by[0].rows.count("hero_clip") == n and by[0].rows.count("image") == len(ST.pictures(st)) + 2

def test_no_clip_is_asked_longer_than_the_machine_was_ever_measured(road, monkeypatch, tmp_path):
    st = first(); by, _go = road(st); SP.make(st, [9.0] + [2.0] * (len(ST.shots(st)) - 1), "SHST", str(tmp_path / "wd")); asked = dict((k, s) for w in [w for what, w in by[0].asked if what == "clips"] for k, _w, s in w); assert asked[1] == SP.CLIP_MOST_S and asked[2] == 2.2

def test_a_person_who_is_seen_over_a_second_is_never_moved_by_code(road):
    st = first(); must = ST.filmed(st); by, go = road(st, free={"gone": {"clips"}}); r = go()
    assert sorted(x[0] for x in by[1].asked[0][1]) == must and sorted(r["by_code"]) == [k for k in range(1, len(ST.shots(st)) + 1) if k not in must] and r["by_code"]
    assert all(not ST.shots(st)[k - 1]["figures"] or ST.shots(st)[k - 1]["seconds"] <= ST.ALONE_S for k in r["by_code"]) and ST.ALONE_S <= 1.0      # the desk's rule: over about a second a person is a real clip
    by, go = road(st, free={"gone": {"clips"}}, paid={"gone": {("c", k) for k in must[2:5]}})      # STAGE 1 row 15: up to two may do without their clip, never two in a row
    with pytest.raises(SP.Held, match=f"no maker gave a clip for shot {must[2]}"): go()

def test_without_the_machine_the_stand_ins_make_it_and_only_what_must_move_is_a_clip(road):
    st = first(); by, go = road(st, machine=False); go(); assert [a[0] for a in by[0].asked] == ["sheets", "pictures", "clips"] and [x[0] for x in by[0].asked[2][1]] == ST.filmed(st)
    assert all(len(w) <= SK.text_most("pic_google") for _k, w, _n in by[0].asked[1][1]) and any(SP.STYLE in w for _k, w, _n in by[0].asked[1][1])      # the whole look goes out

def test_only_the_picture_maker_takes_long_words(monkeypatch):
    monkeypatch.setattr(SK, "_key", lambda p: "k"); say = "a " * 700; assert SK._refused("pic_google", say, None, [], None) == "" and "too long" in SK._refused("pic_google", "a " * 1300, None, [], None)
    assert "too long" in SK._refused("pic_plain", say, None, [], None) and {SK.text_most(k) for k in SK.KINDS if not k.startswith(("pic_google", "pic_gpt", "music_made")) and not k.endswith(("_wide_5s", "_tall_5s", "_8s"))} == {SK.TEXT_MOST, SK.VOICE_TEXT_MOST} and SK.text_most("music_made") == SK.SONG_TEXT_MOST      # a flowing film's bought scenes carry their whole order

def test_a_picture_moved_by_code_moves_a_little_and_nothing_else(tmp_path):
    p = _pic(tmp_path / "a.png", 3, (360, 640)); out = SP.moved(p, str(tmp_path / "m.mp4"), 1.0, 1); fr = [np.asarray(f).astype(int) for f in SP.frames(out, 5)]
    r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames", "-of", "json", out], capture_output=True, text=True).stdout)["streams"][0]; assert (r["width"], r["height"], int(r["nb_frames"])) == (1080, 1920, 30)
    assert np.abs(fr[0] - fr[4]).mean() > 2; mid = lambda f, s: np.asarray(Image.fromarray(f.astype(np.uint8)).resize((round(1080 * s), round(1920 * s))).crop((round(1080 * s / 2) - 200, round(1920 * s / 2) - 200, round(1080 * s / 2) + 200, round(1920 * s / 2) + 200))).astype(int)
    fits = {s: min(np.abs(np.roll(mid(fr[0], s), dx, 1)[:, 60:-60] - mid(fr[4], 1.0)[:, 60:-60]).mean() for dx in range(-40, 41, 4)) for s in (1.0, 1.06, 1.12, 1.2, 1.3)}; assert min(fits, key=fits.get) == 1.12, fits


# ------------------------------------------------------------------ the real machine's door, with a stand-in client
def tiny():
    """A story of two shots: one person, then a thing."""
    st = first(); st["figures"] = [f for f in st["figures"] if f["id"] == "SHE"]; b = copy.deepcopy(st["beats"][1]); a = copy.deepcopy(next(x for b in st["beats"] for x in b["shots"] if x["figures"] == ["SHE"])); t = copy.deepcopy(next(x for b in st["beats"] for x in b["shots"] if not x["figures"]))
    for x in (a, t): x.pop("base", None)
    b["shots"] = [a, t]; st["beats"] = [b]; return st

def test_the_free_machine_makes_it_all_and_it_is_booked_at_nothing(cloud, monkeypatch, tmp_path, eye):
    from tests.test_free_takes import FAKES
    monkeypatch.setattr(FM, "WAIT_S", {"scene": 2, "edit": 2, "clip": 2}); monkeypatch.setattr(FM, "SEEN", {}); monkeypatch.setenv("FREE_MOTION_MING", str(tmp_path)); cloud.on(meter=1.0); real = FM._env; monkeypatch.setattr(FM, "_env", lambda: dict(real(), FREE_MOTION_MING=str(tmp_path)))
    monkeypatch.setattr(SP, "W", 232); monkeypatch.setattr(SP, "H", 416); monkeypatch.setattr(SP, "SW", 288); monkeypatch.setattr(SP, "SH", 512); monkeypatch.setattr(SP, "CW", 480); monkeypatch.setattr(SP, "CH", 832)
    monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: pytest.fail("the picture was looked at already")); monkeypatch.setattr(SL, "buy", lambda *a, **k: pytest.fail("nothing is bought"))
    st = tiny(); r = SP.make(st, [1.2, 0.8], "SHMACH", str(tmp_path / "wd")); assert r["by_code"] == [] and r["bought"] == 0 and r["machine_usd"] > 0 and FAKES
    assert sorted(m["name"] for m in _starts(cloud)) == ["edits_it", "scenes_it", "takes_it"] and all(FM.read(p)[1:3] == (480, 832) for p in r["clips"])
    core.flush_costs(); rows = [x for x in core.store().rows("Cost_Log") if x["episode_id"] == "SHMACH"]; free = [x for x in rows if x["provider"] == "modal"]; assert len(free) == 4 and all(float(x["inr"]) == 0 for x in free)
    assert sum(float(x["usd"]) for x in _rows()) == pytest.approx(r["machine_usd"], abs=0.01)

def test_words_the_machines_door_refuses_are_left_out_alone(cloud, monkeypatch, tmp_path):
    m = SP.Machine("SHW", str(tmp_path)); asked = []; monkeypatch.setattr(m.film, "clips", lambda jobs: asked.append([j["key"] for j in jobs]) or {"ok": True, "note": "", "files": []})
    monkeypatch.setattr(FM, "_words", lambda j, what: ("", "a word nobody may say" if j["key"] == "2" else "")); m._ask("clip", [{"key": k, "words": k, "secs": 2.0} for k in ("1", "2", "3")]); assert asked == [["1", "3"]]

def test_an_order_with_no_words_of_its_own_keeps_the_makers(cloud, tmp_path):
    j = [{"key": "1", "make": "edit", "words": "a boat", "refs": [_pic(tmp_path / "a.png", 1, (232, 416))], "seeds": 1, "w": 232, "h": 416}]
    send, _f, _k = FM._order("edit", j, "SHX"); assert send[0]["no"] == ""; send, _f, _k = FM._order("edit", [dict(j[0], no="a hat")], "SHX"); assert send[0]["no"] == "a hat"

def test_the_machines_are_asked_only_with_a_passed_proof_and_their_keys(cloud, monkeypatch, tmp_path, setting):
    names = lambda: [m.name for m in SP.makers("SHX", str(tmp_path))]; assert names() == ["stand-in"]
    cloud.on(); assert names() == ["machine", "stand-in"]; setting("FREE_MOTION_ON", "FALSE"); assert names() == ["stand-in"]
    cloud.on(); monkeypatch.delenv("MODAL_TOKEN_ID"); assert names() == ["stand-in"]
    cloud.on(); monkeypatch.setattr(FM, "_rows", lambda: 1 / 0); assert names() == ["stand-in"]

def test_a_film_made_again_has_not_got_its_dollars_anew(cloud, setting, tmp_path):
    cloud.on(); FM.book("SHOLD", 3.0); m = SP.Machine("SHOLD", str(tmp_path)); assert m.film.left() == pytest.approx(FM._film_usd() - 3.0); m.film.told = 0.4; assert m.film.left() == pytest.approx(FM._film_usd() - 3.4)

def test_an_order_that_has_no_time_left_in_the_job_is_not_asked(monkeypatch):
    jobs = [{"seeds": 1, "w": 768, "h": 1360, "refs": ["x"]}] * 16; monkeypatch.setattr(SH, "time_left_min", lambda: None); assert SP._time(FM, "edit", jobs)
    monkeypatch.setattr(SH, "time_left_min", lambda: 55); assert SP._time(FM, "edit", jobs); monkeypatch.setattr(SH, "time_left_min", lambda: 14); assert not SP._time(FM, "edit", jobs)


# ------------------------------------------------------------------ the money
def test_the_paid_machine_ships_off_and_goes_no_further_than_the_months_budget(setting, monkeypatch):
    from whatifs import governor as G
    assert core.DEFAULTS["FREE_MOTION_PAID_ON"][0] == "FALSE" and FM.stop_usd() == 28.0; monkeypatch.setattr(G, "production_room_inr", lambda: 1170.0); usd = core.S("USD_INR", float)
    FM.book("A", 27.0); FM.book("B", 3.0); core.flush_costs(); assert FM.stop_usd() == 28.0 and not [r for r in core.store().rows("Cost_Log") if r["provider"] == "modal"]
    setting("FREE_MOTION_PAID_ON", "TRUE"); assert FM.stop_usd() == pytest.approx(30.0 + 1170.0 / usd); FM.book("C", 2.0); core.flush_costs()
    r = [x for x in core.store().rows("Cost_Log") if x["provider"] == "modal"]; assert len(r) == 1 and float(r[0]["inr"]) == pytest.approx(2.0 * usd, abs=0.01)      # every dollar past the free credit is money of the month
    monkeypatch.setattr(G, "production_room_inr", lambda: -50.0); assert FM.stop_usd() == pytest.approx(FM.used_usd())                                                # no budget left: not one more dollar

def test_the_first_paid_dollars_are_only_what_the_credit_does_not_carry(setting):
    setting("FREE_MOTION_PAID_ON", "TRUE"); FM.book("A", 27.5); FM.book("B", 2.0); core.flush_costs(); r = [x for x in core.store().rows("Cost_Log") if x["provider"] == "modal"]
    assert len(r) == 1 and float(r[0]["inr"]) == pytest.approx(1.5 * core.S("USD_INR", float), abs=0.01)

def test_a_mistake_of_our_own_code_in_the_middle_of_the_clips_keeps_what_was_paid_too(road, eye, monkeypatch):
    """24 Dec 2026: only a film that was HELD wrote down its whole clips; one that broke on an error of ours lost them all."""
    st = first(); by, go = road(st, machine=False); real, n = SP._rounds, []
    def rounds(what, *a, **k):
        out = real(what, *a, **k)
        if what == "clip": n.append(len(out)); raise ZeroDivisionError("ours")
        return out
    monkeypatch.setattr(SP, "_rounds", rounds)
    with pytest.raises(ZeroDivisionError): go()
    d = json.load(open(os.path.join(by[0].wd, "wd", SP.PAID + ".json"))); assert len(d["pictures"]) == len(ST.pictures(st)) and len(d["clips"]) == n[0] == len(ST.filmed(st))

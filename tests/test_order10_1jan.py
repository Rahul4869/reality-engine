"""1 January 2027, order 10: what a viewer meets in the first seconds and in the telling: light enough for a phone in daylight, room where a love or a dread needs it, a giant who sounds like one. Nothing here holds a film."""
import copy, os
import cv2
import numpy as np
import pytest

from whatifs import finish as FIN, paintfilm as PF


def _night(mean=.10, seed=0):
    """A dark scene with true black ink in it, blue green red, 0 to 255."""
    rng = np.random.default_rng(seed); a = np.clip(cv2.GaussianBlur(rng.normal(0, 1, (90, 160)), (0, 0), 6), -.2, .2); a = (a - a.min()) / (a.max() - a.min()); a = a / a.mean() * mean; a[:, :10] = .008
    return (np.clip(np.stack([a * 1.25, a, a * .85], -1), 0, 1) * 255).astype(np.uint8)


def _through(pic, least):
    """(mean, the darkest hundredth) of a picture as it leaves its cube, of 255."""
    text, _g = FIN.cube([pic] * 8, least); C = np.array([list(map(float, l.split())) for l in text.splitlines()[1:]]).reshape(33, 33, 33, 3); i = np.rint(pic[..., ::-1] / 255 * 32).astype(int)
    y = C[i[..., 2], i[..., 1], i[..., 0]] @ FIN._luma() * 255; return float(y.mean()), float(np.percentile(y, 1))


# ------------------------------------------------------------------ (3) the first seconds are light enough
@pytest.mark.parametrize("mean", [.08, .12, .2])
@pytest.mark.parametrize("least", [FIN.LEAST, FIN.LEAST_DARK])
def test_the_first_seconds_are_readable_and_black_stays_black(mean, least):
    got, black = _through(_night(mean), least); assert got >= least - 5 and black < FIN.BLACK      # the cube's 33 steps a side: 5 of 255
    assert FIN.LEAST == 85 and FIN.LEAST_DARK == 65 and FIN.BLACK == 12


def test_a_scene_that_is_light_enough_and_every_later_one_keep_their_cube():
    bright = _night(.45); assert FIN.cube([bright] * 8, 85) == FIN.cube([bright] * 8) and FIN.cube([_night()] * 8, 0) == FIN.cube([_night()] * 8)


def test_the_light_belongs_to_the_first_fifteen_seconds_and_to_the_films_kind(setting):
    setting("PAINT_FINISH_ON", "TRUE"); P = {"layers": [{"pic": "a.png"}]}; plans = [dict(P), dict(P), dict(P), {}]; starts = [0, 14.9, 15.0, 3]
    assert [q.get("light") for q in FIN.first_light(plans, starts, {})] == [85, 85, None, None] and "light" not in plans[0]
    for kind, want in (("UNCANNY", 65), ("MYSTERY", 65), ("LOVE", 85)): assert FIN.first_light(plans, starts, {"paper": {"tell_kind": kind}})[0]["light"] == want
    setting("PAINT_FINISH_ON", "FALSE"); assert FIN.first_light(plans, starts, {}) == plans


def test_a_film_begun_before_goes_on_and_the_light_stands_in_the_pieces_name(setting, tmp_path):
    from tests.test_powerword_1jan import _flow_film
    setting("PAINT_FINISH_ON", "TRUE"); s, v = _flow_film(); segs = PF.segments(s, v)      # a paper and paintings of before: nothing of today is written in it
    assert segs and all((g["plan"].get("light") == 85) == (g["start_s"] < 15) for g in segs if g["plan"].get("layers"))
    old = copy.deepcopy(segs[0]); old["plan"].pop("light", None); assert PF.segment_name(old, 0) != PF.segment_name(segs[0], 0)      # drawn anew, never a dark piece under the light one's name


def test_a_dark_first_scene_is_really_drawn_lighter(setting, tmp_path):
    from whatifs import paintshot as PS
    setting("PAINT_FINISH_ON", "TRUE"); cv2.imwrite(str(tmp_path / "a.png"), cv2.resize(_night(.08), (640, 360))); plan = PS.film([PS.place("a.png")], secs=.4, camera={"push": [1, 1]}, w=640, h=360, fps=30); got = []
    for light in ({}, {"light": 85}):
        d = str(tmp_path / f"{len(light)}.mp4"); PF._draw_segment({"plan": {**plan, **light}, "from": 0, "shot_from": 0, "frames": 6, "fps": 30, "shot": 0}, d, str(tmp_path)); cap = cv2.VideoCapture(d); ok, f = cap.read(); cap.release(); assert ok; got.append(f.mean())
    assert got[1] >= 80 and got[1] > got[0] + 10


# ------------------------------------------------------------------ (1) room in the quiet kinds
def _take(gaps, sr=24000):
    """A take of words of 0.3 s with these silences between them; "..." after a word marks a stop. (wave, words, cuts)."""
    x, words, t = [], [], 0.0
    for i, (g, stop) in enumerate(gaps + [(0, False)]):
        n = int(.3 * sr); x += [.3 * np.sin(2 * np.pi * 200 * np.arange(n) / sr), np.zeros(int(g * sr))]; words.append((f"w{i}" + ("..." if stop else ""), t, t + .3)); t += .3 + g
    return np.concatenate(x).astype(np.float32), words, [0.0, t]


def _gaps(words): return [round(b[1] - a[2], 2) for a, b in zip(words, words[1:])]


@pytest.mark.parametrize("kind", ["LOVE", "UNCANNY", "MYSTERY"])
def test_a_love_and_a_dread_keep_their_pauses_and_every_other_kind_is_told_as_before(kind):
    from whatifs import breath as BR
    x, w, c = _take([(.4, False), (.8, False), (2.0, True), (.1, False), (1.6, True), (1.6, True)])
    assert np.allclose(_gaps(BR.tighten(x, 24000, w, c, kind)[1]), [.4, .45, 1.4, .1, 1.4, .45], atol=.03)
    for other in ("", "POWER", True, None): assert np.allclose(_gaps(BR.tighten(x, 24000, w, c, other)[1]), [.2, .2, .9, .1, .2, .2], atol=.03)


# ------------------------------------------------------------------ (2) the voices
def _told(rate, n=12): return [(f"w{i}", i / rate, i / rate + .9 / rate) for i in range(n)]


def test_a_slow_passage_is_told_a_little_faster_and_a_feeling_never():
    from whatifs import storyvoice as SV
    assert SV._pace_of(_told(2.0), ["calm"]) == 1.06 and 1.0 < SV._pace_of(_told(2.75), [""]) < 1.06 and SV._pace_of(_told(3.0), [""]) == 1.0
    for tone in ("awe", "dread", "in love", "tender"): assert SV._pace_of(_told(2.0), ["calm", tone]) == 1.0
    assert SV._pace_of(_told(2.0), [""], "LOVE") == SV._pace_of(_told(2.0), [""], "UNCANNY") == SV._pace_of(_told(2.0, 4), [""]) == 1.0
    held = [(w, s + (2.0 if i > 5 else 0), e + (2.0 if i > 5 else 0)) for i, (w, s, e) in enumerate(_told(3.0))]; assert SV._pace_of(held, [""]) == 1.0      # a pause is no slowness


def test_a_huge_being_and_a_name_for_the_ear_come_from_the_paper_and_the_captions_stay_right(tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF, eleven as EL, storyvoice as SV
    from tests.test_story_voice import seller
    lines = [{"say": "Then Oruzai rose out of the deep water and looked at him.", "who": ""}, {"say": "You are late, small one.", "who": "Oruzai"}]; bare = [{"name": "Hero"}, {"name": "Oruzai", "voice": "MAN"}]; full = [bare[0], {**bare[1], "huge": True, "ear": "Oh-ROO zye"}]
    was, st = CF._story(lines, bare), CF._story(lines, full); assert "ear" not in was and "huge" not in was["figures"][0]      # a paper of before: word for word as it was
    assert st["figures"][0]["huge"] is True and st["ear"] == {"Oruzai": "Oh-ROO-zye"}
    asked = seller.__wrapped__(monkeypatch, setting) if hasattr(seller, "__wrapped__") else None
    if asked is None: pytest.skip("the stand-in seller cannot be called here")
    heard = []; age = SV.age_track; monkeypatch.setattr(SV, "age_track", lambda raw, sr, rows, kinds, metas=None, **k: heard.append(kinds) or raw)
    v = SV.speak(st, "HUGE1", str(tmp_path)); sent = " ".join(a["text"] for a in asked); assert "Oh-ROO-zye" in sent and "Oruzai" not in sent
    units = v["timeline"]["units"]; assert units[0]["text"] == lines[0]["say"] and [w["w"] for w in units[0]["words"]] == lines[0]["say"].split() and heard[0]["Oruzai"] == "HUGE"


def test_the_huge_voice_is_lower_as_long_and_as_loud():
    from whatifs import storyvoice as SV
    if not SV.has_rubberband(): pytest.skip("this machine's ffmpeg has no rubberband")
    sr = 24000; t = np.arange(sr) / sr; x = (.3 * np.sin(2 * np.pi * 200 * t)).astype(np.float32); y = SV._filter_piece(x, sr, SV.AGE_FILTERS["HUGE"]); top = np.argmax(np.abs(np.fft.rfft(y))) / (len(y) / sr)
    loud = SV._filter_piece((np.sign(x) * .95).astype(np.float32), sr, SV.AGE_FILTERS["HUGE"]); assert np.abs(loud).max() <= 1.0      # never cut flat where it is written
    assert len(y) == len(x) and 158 <= top <= 166 and abs(np.sqrt(np.mean(y ** 2)) / np.sqrt(np.mean(x ** 2)) - 1) < .1


# ------------------------------------------------------------------ (5) three scenes in a row that look alike: a note
def test_the_one_look_over_the_film_names_scenes_that_look_alike_and_nothing_is_held(tmp_path, monkeypatch, setting, capsys):
    from tests.test_k52_31dec import Desk, made
    from whatifs import supervisor as SUP
    desk = Desk(); desk.answer = {**desk.answer, "alike": [[4, 5, 6], [1, 2], [2, 5, 7], "x", [7, 8, 99]]}; _p, got, S_, bought = made(tmp_path, monkeypatch, setting, desk); out = capsys.readouterr().out
    assert "3 scenes in a row that look alike: scenes 4 to 6, from second" in out and SUP.ALIKE in desk.asks[0]["prompt"] and out.count("look alike") == 1 and "5 mended" in out and len(S_) == 8 and bought and got["painted"]["sheets"]
    assert SUP.parse({"mends": []}) == {"book": {}, "mends": []}      # an answer without it, and one kept by the older code: as before


# ------------------------------------------------------------------ (6) what could be taken for something indecent
@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON")]; setting("PAINT_MEND_PAGE", "FALSE")      # these pin the page that is painted again whole; on the mending page: paintbuy.py, tests/test_paintpage_1jan.py


ODD = {"shape": ["", "the fold of the coat stands like a naked limb", "none", ""]}


@pytest.mark.parametrize("second,stays,fields", [({}, 1, 4), (ODD, 1, 3), ({"ok": False, "fault": "a hand is broken"}, 0, 3)])
def test_an_accidental_shape_is_painted_once_more_and_never_costs_the_film_its_sheet(tmp_path, monkeypatch, painted, second, stays, fields):
    from tests.test_k30_faces import deed_run
    rec, orders, asked, pictures = deed_run(tmp_path, monkeypatch, painted, [ODD, second], name=f"SHAPE{stays}{fields}{len(second)}")
    assert "Say in shape" in asked[0] and len(orders) == 2 and "picture 2 could be taken by accident for something indecent (the fold of the coat" in orders[1]
    assert rec["ready"] and open(rec["sheet_file"], "rb").read() == pictures[stays] and len(rec["fields"]) == fields, rec["fault"]


def test_with_a_mending_page_only_that_picture_goes_there_and_its_painter_is_told_plainly(tmp_path, monkeypatch, painted, setting):
    from tests.test_k30_faces import deed_run
    setting("PAINT_MEND_PAGE", "TRUE"); rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [ODD], name="SHAPEMEND")
    (m,) = rec["mend"]; assert rec["ready"] and len(orders) == 1 and len(rec["fields"]) == 3 and m["lost"] and m["name"] not in [f["name"] for f in rec["fields"]]      # no page is painted twice for one picture
    assert "outline can be misread" in m["why"] and not any(w in m["why"] for w in ("indecent", "naked", "limb stands"))      # a painter that refuses these words would refuse every picture of that page
    rec, orders, _a, _p = deed_run(tmp_path, monkeypatch, painted, [{"shape": ["a limb"] * 4}], name="SHAPEMENDALL"); assert len(orders) == 1 and len(rec["fields"]) == 4 == len(rec["mend"]) and not any(m["lost"] for m in rec["mend"])


def test_a_clean_sheet_or_an_answer_without_it_is_painted_once(tmp_path, monkeypatch, painted):
    from tests.test_k30_faces import deed_run
    for i, a in enumerate(({}, {"shape": ["", "None.", "nothing", ""]}, {"shape": "x"})): assert len(deed_run(tmp_path, monkeypatch, painted, [a], name=f"CLEAN{i}")[1]) == 1


def test_all_four_pictures_named_the_second_painting_is_kept_whole(tmp_path, monkeypatch, painted):
    from tests.test_k30_faces import deed_run
    rec, orders, _a, pictures = deed_run(tmp_path, monkeypatch, painted, [{"shape": ["a limb"] * 4}] * 2, name="SHAPEALL"); assert rec["ready"] and len(orders) == 2 and len(rec["fields"]) == 4 and open(rec["sheet_file"], "rb").read() == pictures[1]


def test_a_voice_paid_under_the_older_code_is_taken_as_it_lies_and_never_bought_again(tmp_path, setting, monkeypatch):
    """A film begun before the update: its voice is there, its paper says neither huge nor ear."""
    from whatifs import breath as BR, comicfilm as CF, storyvoice as SV
    from tests.test_story_voice import seller
    if not hasattr(seller, "__wrapped__"): pytest.skip("the stand-in seller cannot be called here")
    asked = seller.__wrapped__(monkeypatch, setting); lines = [{"say": "The lamp went out... and nobody had touched it.", "who": ""}, {"say": "Who is there?", "who": "Ann"}]; people = [{"name": "Hero"}, {"name": "Ann", "voice": "SHE"}]
    st = dict(CF._story(lines, people), power="UNCANNY"); new, pace = BR.tighten, SV._pace_of
    monkeypatch.setattr(BR, "tighten", lambda x, sr, ws, cuts, kind="": new(x, sr, ws, cuts)); monkeypatch.setattr(SV, "_pace_of", lambda *a: 1.0); one = SV.speak(st, "HALF1", str(tmp_path)); n = len(asked); wav = open(one["wav"], "rb").read(); assert n and SV.keep(one, str(tmp_path))      # laid beside the film's pieces, as the film does
    monkeypatch.setattr(BR, "tighten", new); monkeypatch.setattr(SV, "_pace_of", pace)
    two = SV.speak(st, "HALF1", str(tmp_path)); assert len(asked) == n and open(two["wav"], "rb").read() == wav and two["timeline"]["units"] == one["timeline"]["units"]


# ------------------------------------------------------------------ a body turned to us has a face (1 Jan 2027: four seconds of an empty ball in the strongest moment)
BLIND = {"eyeless": ["", "the man in the long coat", "None", ""]}


@pytest.mark.parametrize("second,stays", [({}, 1), (BLIND, 1), ({"ok": False, "fault": "a hand is broken"}, 0)])
def test_a_body_that_faces_us_without_an_eye_is_painted_once_more_and_never_held(tmp_path, monkeypatch, painted, second, stays):
    from tests.test_k30_faces import deed_run
    rec, orders, asked, pictures = deed_run(tmp_path, monkeypatch, painted, [BLIND, second], name=f"BLIND{stays}{len(second)}")
    assert 'And "eyeless"' in asked[0] and len(orders) == 2 and "field 2 (top right)" in orders[1] and "the man in the long coat: the face is seen from the side, brow and eye both clear" in orders[1]
    assert rec["ready"] and len(rec["fields"]) == 4 and open(rec["sheet_file"], "rb").read() == pictures[stays]


def test_no_answer_or_an_empty_one_on_the_eyes_buys_nothing(tmp_path, monkeypatch, painted):
    from tests.test_k30_faces import deed_run
    for i, a in enumerate(({}, {"eyeless": ["", "None.", "nobody", ""]}, {"eyeless": "x"})): assert len(deed_run(tmp_path, monkeypatch, painted, [a], name=f"EYES{i}")[1]) == 1


def test_only_where_somebody_looks_back_the_orders_say_how_the_face_is_seen(painted):
    from tests.test_k30_faces import sheets_of
    from whatifs import flowplan as FP
    wide = sheets_of("")[1]; say = "Whoever looks at what is behind them: the face is seen from the side, brow and eye both clear."; before = FP.order(wide); assert say not in before      # every other order is the very same: nothing begun is bought again
    f = [dict(x) for x in wide["fields"]]; f[0]["text"] = str(f[0].get("text") or "") + " He looks back over his shoulder."; assert say in FP.order({**wide, "fields": f})
    back = "turns it to us again within a second"
    for look in ("broad", "broad, short dark hair"):      # a head without hair and one with: two orders of their own
        for clip in (0.0, 5.0):      # the month's machine, a bought clip
            said = lambda does: FP.words({"secs": 5.0, "flow": {"who": [{"name": "Ben", "called": "the man in the grey coat", "look": look, "clothes": "a coat"}], "goes": [{"at": 0.0, "does": does}]}}, clip=clip)
            assert back in said("The man in the grey coat glances back at the wave behind him.") and back not in said("The man in the grey coat leaps over the rail.") and back not in said("The man in the grey coat turns away and hides his face.")

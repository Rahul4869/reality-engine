"""CLIP WORDS (22 Dec 2026; P1 part C): the thing in a form-D Short's picture moves by itself, in one clear motion, while the camera holds still - as
the samples its look was chosen on were bought. Every other form keeps its clips' words. Fake mode, no keys, no network."""
import pytest
from whatifs import anim as ANIM, formats as FMT, looks as LK, shortab as AB, shorts2 as SH
from tests import test_s1d_look as LT

BEGUN = "The movement has already begun in the first frame. The camera holds still. "
NEVER = " no morphing faces, no extra fingers, no text, no lip movement, no camera cuts."      # form D's own list: its look is realistic, so it never says "no realistic human skin, no glossy plastic look"


def _full(text): return text if text.endswith((".", "!", "?")) else text + "."


# ------------------------------------------------------------------ commit 1: the camera holds still
def test_a_form_d_clip_is_asked_with_a_still_camera(monkeypatch, tmp_path, setting):
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    _bought, shots, _sheet, err = LT._make(tmp_path, monkeypatch, setting, "SHCW1"); assert err is None, err
    assert LT.CLIPS
    for c in LT.CLIPS:
        assert "The camera holds still" in c["text"] and "moves around" not in c["text"] and "stays close" not in c["text"], c["text"]
        assert c["text"] == BEGUN + _full(shots[c["i"]]["picture"]) + NEVER, c["text"]


@pytest.mark.parametrize("end, said", [("a lump of water on his face", "a lump of water on his face."), ("The corn sinks.", "The corn sinks."), ("a road, ", "a road."), ("Look!", "Look!")])
def test_the_pictures_words_end_with_one_full_stop(end, said):
    assert LK.clip_words({"picture": end}) == BEGUN + said + NEVER


def test_every_other_form_keeps_its_words():
    tail = f" a kettle floats. {ANIM.AVOID}."
    assert SH._sight_motion("a kettle floats", "close") == "The thing in this picture is alive from the first frame; the camera stays close on it and moves around it." + tail
    assert SH._sight_motion("a kettle floats", "unseen") == "The thing in this picture is alive from the first frame; the camera travels through it, showing what eyes cannot see." + tail
    assert SH._sight_motion("a kettle floats") == ("The thing in this picture is alive from the first frame; the camera is the viewer's own eyes and moves as they would here - "
                                                   "stepping in, looking up, turning toward it." + tail)
    assert SH._motion_prompt("a kettle floats", "chain") == "The camera keeps moving forward from this exact frame, without a cut." + tail
    assert SH._motion_prompt("a kettle floats", "picture") == "The impossible thing is already happening in the first frame; a slow first-person move forward." + tail


def test_a_picture_that_stands_in_moves_by_its_own_words(monkeypatch, tmp_path, setting):
    """Job 54 on form D: a shot that shows its neighbour's picture seen closer is asked with the neighbour's words, never its own."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); real = SH._stills_record
    def stands(ep, eye, redo):
        a, b = [s["i"] for s in shots if s.get("src") == "picture" and s["type"] == "kling"][-2:]; at.extend((a, b))
        shots[b]["stands"] = a; return real(ep, eye, redo)
    shots, at = [], []; shape = LT.SEAT.shape
    monkeypatch.setattr(LT.SEAT, "shape", lambda *a, **k: (lambda pl: (shots.extend(pl["shots"]), pl)[1])(shape(*a, **k)))
    monkeypatch.setattr(SH, "_stills_record", stands)
    _bought, _shots, _sheet, err = LT._make(tmp_path, monkeypatch, setting, "SHCW2"); assert err is None, err
    said = {c["i"]: c["text"] for c in LT.CLIPS}; a, b = at; assert shots[a]["picture"] != shots[b]["picture"], shots[a]
    assert said[b] == said[a] and shots[b]["picture"] not in said[b], said[b]


# ------------------------------------------------------------------ commit 2: each scene's one motion, from its writer to its clip
JERK, EYE = "the updraft jerks the man upward", "water creeps over his eye"


def _sc(moves, **more):
    """The hand-written form-D Short with `moves` {scene: move} on its beats."""
    return dict(LT.SC, beats=[dict(b, **({"move": moves[i]} if i in moves else {})) for i, b in enumerate(LT.SC["beats"])], **more)


def _said(shot, move=""): return (move[0].upper() + move[1:] + ". " if move else "") + BEGUN + _full(shot["picture"]) + NEVER


def _tl(sc, s=3.8): return {"duration": round(s * len(sc["beats"]) + 0.5, 2), "units": [{"text": b["line"], "start": round(i * s, 2), "end": round(i * s + s - 0.3, 2)} for i, b in enumerate(sc["beats"])]}


def _first_pictures(sc):
    """The plan's own pictures of `sc`: [shot]."""
    return [s for s in AB.plan(sc, _tl(sc), "D")["shots"] if s.get("src") == "picture"]


def test_only_form_ds_writer_is_asked_for_a_move():
    d = FMT.short_brief("D", "if_flip")
    assert '"move": "' in d.rsplit("JSON only:", 1)[1] and "ONE physical motion" in d and "half a second" in d and "never a camera move" in d and "never a second action" in d
    for f in ("A", "B", "C", "S1", "S2", "S3"): assert '"move"' not in FMT.short_brief(f), f


def test_the_slates_writer_is_told_that_the_move_fits_its_fixed_picture():
    row = SH.launch_slate()[0]; pin = {k: str(row.get(k) or "") for k in SH.SLATE_TEXT}
    told = FMT.short_brief("D", "if_flip", fixed=pin); i = told.index(row["first_picture"])
    assert '"move"' in told[i:told.index("Write every other scene around them")] and "THAT picture" in told[i:]
    assert '"move"' not in FMT.slate_text({"title": "What If You Fell?"})                              # no fixed picture, no word about it


def test_a_beats_move_reaches_its_clips_text_whole(monkeypatch, tmp_path, setting):
    """Writer's script -> plan -> seat -> make -> the seller's door: a move whole and first; none, an empty one and one that names the camera = commit 1's words."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); moves = {0: JERK, 1: "the camera flies over the road", 2: "", 3: "the wind lifts the silver car. "}
    monkeypatch.setattr(LT, "SC", _sc(moves)); want = {0: JERK, 3: "the wind lifts the silver car"}
    _bought, shots, _sheet, err = LT._make(tmp_path, monkeypatch, setting, "SHCW3"); assert err is None, err
    assert {0, 1} <= {shots[c["i"]]["beat"] for c in LT.CLIPS}                                          # one with its move, one whose move names the camera
    for c in LT.CLIPS: assert c["text"] == _said(shots[c["i"]], want.get(shots[c["i"]]["beat"], "")), c["text"]
    for s in shots:
        if s.get("src") == "picture": assert LK.clip_words(s) == _said(s, want.get(s["beat"], "")), s        # ... and what every other scene's clip would be asked with


@pytest.mark.parametrize("move, kept", [(JERK, True), (EYE, True), ("a panel tears off the roof", True), ("the tower tilts over the road", True), (" Grit streams past him. ", True),
    ("the camera follows the man", False), ("Camera pushes in on his face", False), ("zoom into the eye of the storm", False), ("a slow zooming look at the car", False),
    ("pan across the dry fields", False), ("a dolly toward the man", False), ("the man slips and then falls", False), ("the man slips. The car rolls away", False),
    ("the wind blows " * 12, False), ("", False), (None, False), (["the man falls"], False)])
def test_a_move_is_one_motion_and_never_the_cameras(move, kept):
    assert LK.move_of({"move": move}) == (" ".join(move.split()).rstrip(".") if kept else "")


def test_a_script_without_moves_is_planned_as_before():
    was = AB.plan(LT.SC, _tl(LT.SC), "D"); assert not [s for s in was["shots"] if "doing" in s]
    for m in ("", None, "the camera circles him", 7): assert AB.plan(_sc({i: m for i in range(12)}), _tl(LT.SC), "D") == was, m
    assert valid_with(_sc({0: 7, 1: None}))                                                             # never a script held or sent back for its moves


def valid_with(sc): return SH.valid(sc, "D") == SH.valid(LT.SC, "D")


def test_a_second_picture_of_a_scene_takes_the_move_only_where_it_shows(monkeypatch):
    """P1 part A: the closer picture still shows what moves; the detail and the far picture may not - they are asked with commit 1's words."""
    monkeypatch.setattr(AB, "opening", lambda rows, *a: [(q * 1.0, q * 1.0 + 1.0, 0) for q in range(4)] + [(4.0, rows[1][1], 1)] + rows[2:])
    own = _first_pictures(_sc({0: JERK})); assert [s["beat"] for s in own][:5] == [0, 0, 0, 0, 1]
    assert [s.get("doing", "") for s in own][:5] == [JERK, JERK, "", "", ""]
    assert LK.clip_words(own[1]) == _said(own[1], JERK) and AB.SECOND_SHOT in own[1]["picture"] and LK.clip_words(own[2]) == _said(own[2])


def test_a_slates_first_move_must_show_in_its_fixed_picture():
    row = SH.launch_slate()[4]; assert "corn" in row["first_picture"]
    def first(move):
        sc = _sc({0: move}); sc["beats"][0].update(slate=row["id"], picture=row["first_picture"]); return _first_pictures(sc)[0]
    assert first("corn pours in around his legs")["doing"] == "corn pours in around his legs" and first("his arms sink under")["doing"]      # a thing of the picture, or its man
    assert "doing" not in first("lightning splits a cloud")


def test_a_picture_written_anew_leaves_its_old_move(monkeypatch, tmp_path):
    from whatifs import media as MD, models as M
    s = {"i": 1, "beat": 1, "src": "picture", "sight": True, "view": "close", "picture": "the man under a torn parachute", "said": "You fall up.", "doing": JERK}
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"picture": "a white cloud tower over dry fields"}); monkeypatch.setattr(MD, "still", lambda *a, **k: None)
    monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: {"ok": True, "why": ""})
    got = SH._picture_road(LT.SC, s, str(tmp_path / "f1.png"), "words", s["picture"], s["said"], "SHCW4", 96, 128, {}); assert got["road"] == "anew", got
    assert LK.clip_words(s) == BEGUN + "a white cloud tower over dry fields." + NEVER


def test_a_rewrite_never_loses_the_move_of_a_picture_it_keeps():
    """The free mend, the gate mend, the ear rewrite and the writer's fix all go through shorts2._carried."""
    old = _sc({0: JERK, 1: EYE, 2: "the car door swings"}); fx = _sc({2: "the man stumbles"}); fx["beats"][1]["picture"] = "a different road at night"
    out = SH._carried(old, fx)["beats"]
    assert out[0]["move"] == JERK and "move" not in out[1] and out[2]["move"] == "the man stumbles"      # kept with its picture | another picture: never the old one's move | the writer's own
    assert SH._carried(LT.SC, dict(LT.SC)) == dict(LT.SC)
    slate = _sc({0: JERK}); slate["beats"][0]["slate"] = "1-thundercloud"
    fx = _sc({0: "the man waves"}); fx["beats"][0]["picture"] = "the man on a beach"
    b = SH._carried(slate, fx)["beats"][0]; assert b["picture"] == slate["beats"][0]["picture"] and b["move"] == JERK      # a slate's first picture comes back with ITS move


# ------------------------------------------------------------------ commit 3: form D's own list of what must not happen, and a sentence that begins as one
def test_a_form_d_clip_is_never_told_against_its_own_look():
    for shot in ({"picture": "the man in the rain"}, {"picture": "the man in the rain", "doing": JERK}):
        t = LK.clip_words(shot); assert "skin" not in t and "plastic" not in t and t.endswith(NEVER), t
    old = "no morphing faces, no extra fingers, no text, no lip movement, no camera cuts, no realistic human skin, no glossy plastic look"
    assert ANIM.AVOID == old and SH._sight_motion("a kettle floats", "close").endswith(f" a kettle floats. {old}.") and SH._motion_prompt("a kettle floats", "chain").endswith(f" a kettle floats. {old}.")      # every other form and the long videos: as before


def test_a_move_begins_its_sentence_with_a_capital():
    assert LK.clip_words({"picture": "the man in the rain", "doing": JERK}).startswith("The updraft jerks the man upward. " + BEGUN)
    assert LK.clip_words({"picture": "x", "doing": "NASA's probe spins"}).startswith("NASA's probe spins. ")      # only the first letter is touched

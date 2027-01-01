"""JOB 119: the looks that job 112 found and did not build. Offline, WI_FAKE=1, no key, no net; ffmpeg makes the small files."""
import os, subprocess

import numpy as np
import pytest
from PIL import Image
from whatifs import scenecut as SC
from tests import test_sceneshort_27dec as TS


def _ff(*args): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True, timeout=300)


def _picture(path, seconds, dark=0.0):
    """A moving test picture; dark = its first seconds are black."""
    _ff("-f", "lavfi", "-i", f"testsrc2=s=1080x1920:d={seconds}:r=30", *(["-vf", f"drawbox=c=black:t=fill:enable='lt(t,{dark:g})'"] if dark else []), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", path); return path


def _sound(path, seconds, quiet_s):
    """A tone at 1 kHz (well inside what a phone plays) after `quiet_s` seconds of silence."""
    _ff("-f", "lavfi", "-i", f"sine=frequency=1000:sample_rate=48000:duration={seconds - quiet_s}", "-af", f"adelay={int(quiet_s * 1000)}:all=1,volume=0.5", "-ac", "2", path); return path


def _phone_onset(path):
    from whatifs import sound as SD
    return SD.first_second(path)["onset_s"]


def _finish_road(tmp_path, monkeypatch, quiet_s, dark=0.0):
    """_finish driven to the checks of its file with small real files; returns what the checks saw: {"out", "said", "rows"}."""
    script, voice = TS._rich_film(); c = dict(SC.pick_scenes(script, voice, n=1, learned=[])[0], ep="SHQ", hook="")
    said = SC.units(script, voice, c); total = sum(n for _a, _b, n in SC.pieces(voice, c)); first = said[0]["start"]
    late = [dict(u, start=u["start"] - first + quiet_s, end=u["end"] - first + quiet_s, words=[dict(w, s=w["s"] - first + quiet_s, e=w["e"] - first + quiet_s) for w in u["words"]]) for u in said]
    monkeypatch.setattr(SC, "units", lambda *a: [dict(u) for u in late])
    silent = _picture(str(tmp_path / "silent.mp4"), int(total) + 2, dark=dark)
    mix = _sound(str(tmp_path / "mix_src.wav"), int(total) + 2, quiet_s)
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {})
    monkeypatch.setattr(SC, "cut_sound", lambda s, parts, out, **k: mix)
    from whatifs import voiceheard as VH
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None)
    monkeypatch.setattr(SC, "captions", lambda said, path, small=(): path); monkeypatch.setattr(SC, "small_writing", lambda *a: [])
    def join(silent, sound, ass, out, seconds, hook_png=None, back=False):
        _ff("-i", silent, "-i", sound, "-map", "0:v", "-map", "1:a", "-t", f"{seconds:.3f}", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", out); return out
    monkeypatch.setattr(SC, "join", join); monkeypatch.setattr(SC, "_painted", lambda s: True)
    monkeypatch.setattr(SC, "cover_second", lambda *a: 1.0)
    from whatifs import storyrun as STR
    seen = {}
    def cover(shot, title, path):
        from whatifs.org import shortseat as SEAT
        seen["cover"] = SEAT.light_of(shot); return shot
    monkeypatch.setattr(SC, "cover", cover)
    gate = STR.gate
    def gated(ep, step, rows):
        seen.setdefault("rows", []).extend(rows); return gate(ep, step, rows)
    monkeypatch.setattr(STR, "gate", gated)
    class Reached(Exception): pass
    def look(f, text, ep):
        seen["out"] = f["path"]; return "", "it moves"
    monkeypatch.setattr(STR, "seen", look)
    from whatifs import comicfilm as CF, publicdoor as DOOR
    monkeypatch.setattr(CF, "missed", lambda *a: [])
    def stop(*a, **k): raise Reached()
    monkeypatch.setattr(DOOR, "record_stills", stop)
    with pytest.raises(Reached): SC._finish("L", {}, c, {"title": "A long title"}, script, voice, str(tmp_path), str(tmp_path), silent, TS.NOW)
    seen["said"] = SC.units(); return seen


# ------------------------------------------------------------------ point 1: the first second of a scene Short as a phone plays it
def test_a_scene_short_that_opens_on_a_hush_is_mended_so_its_first_word_opens_it(tmp_path, monkeypatch):
    seen = _finish_road(tmp_path, monkeypatch, quiet_s=1.6)
    on = _phone_onset(seen["out"])
    assert on is not None and on <= 0.1, on      # before: the file reached its checks silent for 1.6 s on a phone (onset None)


def test_a_scene_short_whose_hush_cannot_be_cut_fails_its_sound_row(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "front", lambda silent, mix, voices, said, total, wd: (silent, mix, voices, said, total, 0.0))      # nothing can be cut
    seen = _finish_road(tmp_path, monkeypatch, quiet_s=1.6)
    row = next(r for r in seen["rows"] if r[0] == "story_sound")
    assert "on a phone" in row[1]


def test_a_scene_short_that_sounds_at_once_is_not_cut(tmp_path, monkeypatch):
    seen = _finish_road(tmp_path, monkeypatch, quiet_s=0.0)
    assert _phone_onset(seen["out"]) == 0.0 and not os.path.exists(str(tmp_path / "front_mix.wav"))
    assert next(r for r in seen["rows"] if r[0] == "story_sound")[1] == ""


# ------------------------------------------------------------------ point 2: the cover frame of a scene Short
def test_a_dark_or_empty_cover_frame_of_a_scene_short_is_replaced(tmp_path, monkeypatch):
    seen = _finish_road(tmp_path, monkeypatch, quiet_s=0.0, dark=3.0)      # its chosen second (1.0) is black
    assert seen["cover"]["ok"], seen["cover"]


def test_a_cover_frame_that_reads_on_a_phone_stays(tmp_path, monkeypatch):
    shot = str(tmp_path / "c.png"); silent = _picture(str(tmp_path / "s.mp4"), 4)
    assert SC.cover_frame(silent, 4, str(tmp_path), 1.0, shot) == (1.0, "")


def test_a_black_frame_does_not_read_and_a_drawn_one_does(tmp_path):
    Image.new("RGB", (1080, 1920), (3, 3, 3)).save(str(tmp_path / "dark.png"))
    _ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:d=1:r=30", "-frames:v", "1", str(tmp_path / "busy.png"))
    assert not SC.readable(str(tmp_path / "dark.png"))["ok"] and SC.readable(str(tmp_path / "busy.png"))["ok"]


# ------------------------------------------------------------------ point 3: the first line of the words under a film
_UNDER = {"description": "What If Your Shadow Walked Off?\nThe wish behind it: \"to be seen\".\n\nOriginal story line.\n#whatif", "tags": ["shadow"]}
_FILM = {"id": "F9", "title": "What If Your Shadow Walked Off", "wish": "to be seen", "chapters": [(0, "The yard"), (60, "The lamp")],
         "promise": {"promise": "to watch a boy chase his own runaway shadow across a night town and catch it before the lamps go out", "moments": []}}


def test_a_template_first_line_under_a_film_is_written_from_its_promise(setting):
    from whatifs import comicfilm as CF
    setting("NEXT_FILM_ON", "FALSE")
    first = CF.describe(_FILM, "", _UNDER).split("\n")[0]
    assert first.startswith("To watch a boy chase his own runaway shadow") and "What If Your Shadow Walked Off" not in first, first      # before: the title again, with a question mark
    assert CF.line_faults(first, _FILM["title"]) == []


def test_a_first_line_that_keeps_the_law_of_titles_stays(setting):
    from whatifs import comicfilm as CF
    setting("NEXT_FILM_ON", "FALSE")
    own = dict(_UNDER, description="A boy's shadow leaves him on the night of the fair and takes his name along.\n\nOriginal story line.")
    assert CF.describe(_FILM, "", own).split("\n")[0] == "A boy's shadow leaves him on the night of the fair and takes his name along."


def test_without_a_promise_the_first_line_is_left_as_it_was(setting):
    from whatifs import comicfilm as CF
    setting("NEXT_FILM_ON", "FALSE")
    assert CF.describe(dict(_FILM, promise=None), "", _UNDER).split("\n")[0] == "What If Your Shadow Walked Off?"
    assert CF.line_faults("What If Your Shadow Walked Off?", _FILM["title"]) and CF.line_faults("Nothing is not something.", "x")


# ------------------------------------------------------------------ point 4: the still covers on the shelf when the loud ones failed
from tests.test_shelf_2jan import GREEN, _colour, _covers, _eye, board      # noqa: F401,E402 (board: a fixture)


def _stills(monkeypatch, drawn):
    from whatifs import paintfilm as PF
    def still(p, script, wd, k, words=None):
        f = os.path.join(wd, f"cover{k + 1}.jpg"); Image.new("RGB", (1920, 1080), GREEN).save(f, quality=95); drawn.append(k); return f
    monkeypatch.setattr(PF, "still_cover", still, raising=False)


def test_still_covers_the_shelf_taps_neither_of_give_way_to_the_next_strong_still_it_taps(board, tmp_path, monkeypatch):
    from whatifs import loudcover as LC, models as M
    seen, drawn = [], []; monkeypatch.setattr(M, "ask_vision", _eye({"green": 0}, seen)); _stills(monkeypatch, drawn)
    p = {"id": "SFSTILL", "title": "What If You Held A Rope", "cover_stills": True}; cv = _covers(tmp_path)
    LC.shelved(p, {}, str(tmp_path), cv)
    assert _colour(cv[0]) == "green" and _colour(cv[1]) == "red" and seen == ["red", "blue", "green"] and drawn == [2]      # before: red stayed first, untapped


def test_the_next_still_is_not_shown_when_a_still_was_tapped_or_the_covers_are_loud(board, tmp_path, monkeypatch):
    from whatifs import loudcover as LC, models as M
    seen, drawn = [], []; monkeypatch.setattr(M, "ask_vision", _eye({"blue": 1}, seen)); _stills(monkeypatch, drawn)
    cv = _covers(tmp_path); LC.shelved({"id": "SFSTILL2", "title": "T", "cover_stills": True}, {}, str(tmp_path), cv)
    assert _colour(cv[0]) == "blue" and drawn == []      # the tapped still goes first, as it did
    seen2 = []; monkeypatch.setattr(M, "ask_vision", _eye({}, seen2)); os.makedirs(tmp_path / "x"); cv = _covers(tmp_path / "x")
    LC.shelved({"id": "SFLOUD", "title": "T"}, {}, str(tmp_path / "x"), cv)
    assert drawn == []      # loud covers: no still is drawn for the shelf


def test_the_next_still_is_not_shown_without_money(board, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, loudcover as LC, models as M
    seen, drawn = [], []; monkeypatch.setattr(M, "ask_vision", _eye({"green": 0}, seen)); _stills(monkeypatch, drawn)
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: name != "one more still cover on the shelf")
    cv = _covers(tmp_path); LC.shelved({"id": "SFPOOR2", "title": "T", "cover_stills": True}, {}, str(tmp_path), cv)
    assert _colour(cv[0]) == "red" and drawn == []


# ------------------------------------------------------------------ point 5: a stretch still empty after the one mend
def _story():
    from whatifs import telling as TL
    n = (TL.shortest_words() + TL.too_long_words()) // 2 // 9
    return " ".join(f"The boy walks {['north', 'east', 'south', 'west'][k * 4 // n]} and the dog follows him." for k in range(n))


def _tell_road(tmp_path, name, reads, mends):
    from whatifs import comicwrite as CW, telling as TL
    from tests.test_telling_29dec import Ask, IDEA, purse
    story = _story(); parts = TL._stretches(story); assert len(parts) >= 3
    ask = Ask(telling={"telling": story}, telling_reader=list(reads), telling_mend=list(mends))
    got = TL.tell(IDEA, {}, purse(), ask, CW.Book(name, str(tmp_path / name)))
    return got, ask, parts


def _empty(n): return {"stop": "", "why": "nothing new there", "know": "", "clear": True, "stay": True, "stretches": [{"n": n, "got": "", "want": "", "new": False}]}
_FULL = {"stop": "", "why": "", "know": "", "clear": True, "stay": True, "stretches": []}


def test_a_stretch_still_empty_after_the_mend_is_told_anew_once(tmp_path, setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON"): setting(k, "TRUE")
    first = {"old": "", "new": "", "stretches": [{"n": 2, "new": "A kite falls out of the sky at his feet and the dog runs away with its string."}]}
    again = {"old": "", "new": "", "stretches": [{"n": 2, "new": "The kite drags the dog into the river, and the boy has to choose which to save."}]}
    got, ask, parts = _tell_road(tmp_path, "A1", [_empty(2), _empty(2), _FULL], [first, again])
    assert "which to save" in got and parts[0] in got and parts[2] in got      # before: the second listener's empty stretch was a note and the film went on
    assert ask.steps().count("telling_mend") == 2 and ask.steps().count("telling_reader") == 3


def test_the_stretch_told_anew_once_more_goes_only_when_the_listener_holds_on_better(tmp_path, setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON"): setting(k, "TRUE")
    first = {"old": "", "new": "", "stretches": [{"n": 2, "new": "A kite falls out of the sky at his feet and the dog runs away with its string."}]}
    again = {"old": "", "new": "", "stretches": [{"n": 2, "new": "The kite drags the dog into the river, and the boy has to choose which to save."}]}
    got, ask, _parts = _tell_road(tmp_path, "A2", [_empty(2), _empty(2), _empty(2)], [first, again])
    assert "which to save" not in got and "runs away with its string" in got and ask.steps().count("telling_mend") == 2


def test_no_second_mend_when_the_second_listener_finds_no_empty_stretch(tmp_path, setting):
    for k in ("TELL_KINDS_ON", "TELLING_ON", "PAINTED_ON"): setting(k, "TRUE")
    first = {"old": "", "new": "", "stretches": [{"n": 2, "new": "A kite falls out of the sky at his feet and the dog runs away with its string."}]}
    got, ask, _parts = _tell_road(tmp_path, "A3", [_empty(2), _FULL], [first])
    assert "runs away with its string" in got and ask.steps().count("telling_mend") == 1 and ask.steps().count("telling_reader") == 2


# ------------------------------------------------------------------ point 6: a line in the wrong voice is heard by the look that is paid anyway
def test_the_paid_look_can_name_a_line_in_the_wrong_voice_and_its_answer_is_kept():
    from whatifs import comiccheck as CC
    assert "voice of the wrong person" in CC.STRANGER_Q and "voice of the wrong person" in CC.viewer_question()
    got = CC.read_moments([{"second": 12, "wrong": "Voice of the wrong person.", "instead": "a girl's voice"}], 60)
    assert got == [{"second": 12.0, "kind": "sound", "wrong": "voice of the wrong person", "instead": "a girl's voice"}]      # before: an unknown word, dropped

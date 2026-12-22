"""RIGHT FIRST TIME 1 (22 Dec 2026, his item 1054): what the checks ask of a form-D Short after money was spent already stands in the order to its maker -
the man's body and face in every picture of him, the room a picture's words have, the seconds its first sentence takes. Fake mode, no keys, no network."""
import json
import re
import pytest
from whatifs import core, fakes as FK, formats as FMT, looks as LK, shortab as AB, shorthook as SHH, shorts2 as SH
from whatifs.org import shortseat as SEAT

OTHERS = ("S1", "S2", "S3", "A", "B", "C")
FACE = re.compile(r"\b(mouth|eyes|teeth|jaw|brow|frown\w*|smil\w+|grin\w*|face)\b")


def _script(before=""):
    return json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))


# ------------------------------------------------------------------ 1. his body and his face
def test_form_ds_writer_is_told_what_his_body_does_and_what_his_face_shows():
    """SEEN on 22 Dec: five first pictures were bought in which he stood calm in every danger - the order named the scene and said "never describe his face"."""
    d = FMT.short_brief("D", "if_flip"); pics = d.split("\nPICTURES.")[1].split("\nMOVE.")[0]; field = d.rsplit("JSON only:", 1)[1].split('"picture": "')[1].split('"')[0]
    assert "what his BODY does" in pics and "what his FACE shows" in pics and "both answering that scene's sentence" in pics and "never calm" in pics, pics
    assert "body" in field and "face" in field, field                                                    # ... and in the field he fills
    assert "never describe his face" not in d                                                            # the two would pull in different directions
    looks = next(x for x in pics.split(". ") if "never describe them" in x); assert all(w in looks for w in ("features", "hair", "build", "clothes", "sheet")), looks      # his LOOKS stay the sheet's
    for f in OTHERS: assert "his BODY" not in FMT.short_brief(f) and "his FACE" not in FMT.short_brief(f), f


def test_the_move_goes_on_from_the_picture_and_orders_no_other_action():
    """The picture names an action now, and so does the move: the brief says how they fit, or the clip is asked for two different ones."""
    move = FMT.short_brief("D", "if_flip").split("\nMOVE.")[1].split("\n")[0]
    assert "going on" in move and "never one the picture has not begun" in move, move


def test_the_offline_writer_gives_him_a_body_and_a_face_in_every_picture_of_him():
    for sc in (_script(), _script("D: your house just")):
        his = [b["picture"] for b in sc["beats"] if b.get("figure") is not False]; assert len(his) >= 6
        for p in his: assert "the man" in p and FACE.search(p), p
        for b in sc["beats"]: assert b in [x for x in sc["beats"] if x["picture"] in his] or not LK.PERSON.search(b["picture"]), b      # the others: nobody in them


# ------------------------------------------------------------------ 2. the room of a picture's words, and the camera's place in it
def _long(n, start="the man falling past the {w} with his arms flung out, mouth open, "):
    """Picture words of exactly `n` characters that name the offline Short's subject."""
    s = start.replace("{w}", "rain") + "grey roofs and bent road signs far below him " * 20; s = s[:n]; return s if s[-1] != " " else s[:-1] + "s"

def _with(sc, i, picture, **kw): return dict(sc, beats=[dict(b, picture=picture, **kw) if k == i else b for k, b in enumerate(sc["beats"])])

def _pictures(sc, fmt="D"): return [x for x in SEAT.script_issues(sc, fmt) if x.startswith("THE PICTURES:")]


def test_a_picture_longer_than_its_order_holds_goes_back_to_the_writer():
    """MEASURED on 22 Dec: row 1's first new words had 305 characters; the order held 235, and the end - his face - would have been cut in silence."""
    sc = _script(); most = LK.picture_most(); assert SEAT.script_issues(sc, "D") == []
    for i in (0, 4):
        got = _pictures(_with(sc, i, _long(305))); assert len(got) == 1 and f"scene {i + 1} has 305" in got[0] and f"at most {most} characters" in got[0], got
        assert _pictures(_with(sc, i, _long(most + 1))) and not _pictures(_with(sc, i, _long(most))), i
    free = _with(sc, 1, "the rain " + "over grey roofs and bent road signs " * 8); assert len(free["beats"][1]["picture"]) > most and not _pictures(free), "nobody in it: the man's sentence is not in its order, and there is room"
    assert _pictures(_with(sc, 1, "the rain " + "over grey roofs and bent road signs " * 20))
    long_ = _with(sc, 4, _long(305)); assert AB.story_report(long_, "D")["problems"] == [] and SHH.free_text(long_, "D", "SHRFT2", []) == []      # a word to the writer, never a hold
    assert not SH.opt_gates(dict(long_, _fmt="D", _premise="x"))                                          # ... nor a gate a rule text is refused for
    a = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: A\n")); assert not _pictures(_with(a, 3, _long(305)), "A")      # another form's pictures are not ordered so


def test_the_words_the_subject_is_put_before_count_too():
    """What is measured is what is sent: a picture that does not name the subject gets it in front (shortab.scene_picture)."""
    sc = _script(); most = LK.picture_most(); bare = _long(most, "the man falling with his arms flung out, mouth open, "); assert "rain" not in bare
    assert AB.scene_picture(sc, {"picture": bare}) == "a rain: " + bare and _pictures(_with(sc, 4, bare))


def test_the_writer_is_told_the_number_his_script_is_asked_for(setting):
    def told(**kw): return int(re.search(r'"picture": "<= (\d+) characters', FMT.short_brief("D", "if_flip", **kw)).group(1))
    first = LK.picture_most(); assert told() == first == 235
    d = FMT.short_brief("D", "if_flip"); assert "where the camera stands" in d.split("\nPICTURES.")[1].split("\nMOVE.")[0]
    row = next(r for r in SH.launch_slate() if r.get("clothes")); pin = SH.slate_fixed(dict(row, origin="slate", slate_id=row["id"]))
    assert told(fixed=pin) == LK.picture_most(clothes=row["clothes"]) < first                              # a Short with its own clothes has less room
    sc = _script(); sc["beats"][0].update(slate=row["id"], clothes=row["clothes"]); assert _pictures(_with(sc, 4, _long(first))) and not _pictures(_with(sc, 4, _long(told(fixed=pin))))
    setting("SHORT_LOOK", "A"); assert told() == LK.picture_most() > first; setting("SHORT_LOOK", "B")     # read from what the order holds, never typed
    setting("SHORT_FIRST_LIGHT", ""); assert told() == LK.picture_most() > first
    for f in OTHERS: assert "where the camera stands" not in FMT.short_brief(f) and "characters, about" not in FMT.short_brief(f), f


@pytest.mark.parametrize("figure, clothes", [(True, ""), (True, "a white space suit with ONE orange band"), (False, "")])
def test_a_picture_of_just_that_length_is_sent_whole_with_the_light_words(figure, clothes):
    from whatifs import samplekinds as SK
    light = LK.plain(core.S("SHORT_FIRST_LIGHT")); p = "x" * LK.picture_most(figure, clothes); shot = {"picture": p, "figure": figure, "clothes": clothes}
    said = LK.words(shot, light); assert said.endswith(" " + p + ". " + light) and len(said) == SK.TEXT_MOST, len(said)


def test_every_row_of_the_launch_slate_fits_its_order():
    light = LK.plain(core.S("SHORT_FIRST_LIGHT")); rows = SH.launch_slate(); assert len(rows) == 5
    for r in rows:
        shot = SH.slate_shot(r); assert len(LK.plain(r["first_picture"])) <= LK.picture_most(clothes=r.get("clothes") or ""), r["id"]
        assert LK.plain(r["first_picture"]) in LK.words(shot, light) and LK.words(shot, light).endswith(light), r["id"]


def test_a_slates_fixed_picture_is_never_sent_back():
    sc = _script(); sc["beats"][0]["slate"] = "T1"; assert not _pictures(_with(sc, 0, _long(400)))          # the code puts it back: a round paid for it repairs nothing
    assert "scene 5 has" in _pictures(_with(_with(sc, 0, _long(400)), 4, _long(305)))[0]


def test_what_is_cut_is_said_in_the_log_with_the_lost_words(monkeypatch):
    from whatifs import sellers as SL
    said, sent = [], []; monkeypatch.setattr(core, "log", lambda msg, level="INFO", *a, **k: said.append((level, msg))); monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: sent.append(text) or path)
    def buy(shot, more="", tail=""): said.clear(); sent.clear(); LK.buyer(shot, "sheet.png")(LK.words(shot) + more, "f.png", "SHRFT2L", tail=tail); return [m for lv, m in said if lv == "WARN"]
    light = core.S("SHORT_FIRST_LIGHT"); ok = {"picture": _long(LK.picture_most()), "figure": True}
    assert buy(ok, tail=light) == [] and ok["picture"] in sent[0]                                         # inside the room: whole, and no word in the log
    end = "seen from slightly below"; far = {"picture": _long(300) + ", " + end, "figure": True}
    got = buy(far, tail=light); assert len(got) == 1 and end in got[0] and end not in sent[0] and "SHRFT2L" in got[0], got      # cut as before, and what was lost is named
    got = buy(ok, SH.PICTURE_NOT_CLEAN); assert got == [] and ok["picture"] in sent[0]                    # a mend's words have room beside a picture of that length
    small = {"picture": "the man falling, arms flung out, mouth open, his tent and his bag and his lamp falling beside him, seen from slightly below", "figure": True}
    twice = SH.PICTURE_NOT_SHOWN.format(picture=small["picture"]); assert buy(small, twice) == [] and small["picture"] in sent[0]      # said twice, its first saying cut: nothing is lost
    got = buy(small, twice, light); assert len(got) == 1 and "over the subject" in got[0] and "slightly below" not in got[0], got      # ... and with the light words behind it, their end is


# ------------------------------------------------------------------ 3. the seconds of the first sentence, before a voice is bought
CLOUD = "If you parachute into a thundercloud, you can fall up."

@pytest.fixture
def live(setting):
    """The live hook cells (the suite's own setup keeps an older aim)."""
    for k in ("SHORT_HOOK_WORDS_AIM", "SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S", "SHORT_BEAT_ON", "SHORT_VOICE_D"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_WPS", "3.0"); setting("COLD_WHY", ""); return setting

def _first(sc, line): return dict(sc, beats=[dict(b, line=line) if k == 0 else b for k, b in enumerate(sc["beats"])])

def _hook(sc, fmt="D"): return [x for x in SEAT.script_issues(sc, fmt) if x.startswith("THE HOOK:")]


def test_a_first_sentence_of_ten_words_but_too_many_syllables_goes_back_before_the_voice(live):
    """Its ten words pass the word count; its fifteen syllables end at about 3.6 s on George's voice - found on 22 Dec after the voice was paid."""
    sc = _script(); assert len(CLOUD.split()) == 10 == SEAT.hook_words() and not _hook(sc)
    got = _hook(_first(sc, CLOUD)); assert len(got) == 1 and "15 syllables" in got[0] and "at most 14 syllables" in got[0], got
    assert not _hook(_first(sc, "If you jump into a thundercloud, you can fall up."))                       # the slate's own answer to it
    assert SHH.free_text(_first(sc, CLOUD), "D", "SHRFT3", []) == [] and SEAT.open_report(_first(sc, CLOUD))["problems"] == []      # a word to the writer: never a hold, the real voice still decides
    a = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: A\n")); assert "syllables" not in " ".join(_hook(_first(a, CLOUD), "A"))      # another form speaks with another voice


def test_all_five_rows_of_the_slate_end_in_time_at_georges_pace(live):
    assert LK.voice_pick() == ("voice_el_v4", "George"); rows = SH.launch_slate(); assert len(rows) == 5
    for r in rows: assert SEAT.hook_seconds(r["first_sentence"]) <= core.S("SHORT_HOOK_BY_S", float), (r["id"], SEAT.hook_seconds(r["first_sentence"]))
    assert SEAT.hook_seconds(CLOUD) > core.S("SHORT_HOOK_BY_S", float)


def test_a_slates_judged_sentence_is_never_sent_back_for_its_syllables(live):
    issues = SEAT.script_issues(_first(_script(), CLOUD), "D"); assert any(x.startswith("THE HOOK:") for x in issues)
    assert not any(x.startswith("THE HOOK:") for x in SH._slate_free(issues, {"id": "T1"}))


def test_the_pace_follows_the_voice_of_the_cell_and_a_voice_nobody_measured_gets_the_careful_one(live):
    def most(v): live("SHORT_VOICE_D", v); return SEAT.hook_syllables()
    assert most("voice_el_v4|George") == 14
    new = most("voice_el_v4|Nobody"); assert new == most("voice_el_turbo|George") == most("") == 13        # another voice, another model, an empty cell: the slowest sentence of any take
    assert all(LK.SYLLABLE_S[k] <= LK.SYLLABLE_S_UNMEASURED for k in LK.SYLLABLE_S)
    for v in LK.SYLLABLE_S: assert v.split("|")[0] in LK.VOICE_KINDS and most(v) >= 13, v


def test_the_writer_is_told_the_syllables_the_seat_asks_for(live):
    d = FMT.short_brief("D", "if_flip"); assert f"at most {SEAT.hook_syllables()} syllables" in d and "words at the guide's pace" not in d
    live("SHORT_VOICE_D", "voice_el_v4|Nobody"); assert "at most 13 syllables" in FMT.short_brief("D", "if_flip")
    for f in OTHERS: assert "syllables" not in FMT.short_brief(f) and "words at the guide's pace)" in FMT.short_brief(f), f


def test_the_two_other_writers_of_a_first_sentence_are_told_the_syllables_too(live, monkeypatch):
    """The hook lab's rewrite and the challenger's line are refused by the same count: each is told it, or its paid try is lost."""
    from whatifs import models as M
    said = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: said.append(system + prompt) or {"line": ""}); monkeypatch.setattr(M, "challenger", lambda *a, **k: True)
    for fmt, told in (("D", True), ("A", False)):
        sc = _script() if fmt == "D" else json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: A\n")); said.clear()
        SHH.rewrite(sc, "SHRFT3", fmt, 5.0); SH._first_line_contest(sc, fmt, [], {"premise": "x"}, "SHRFT3")
        assert len(said) == 2 and all(("at most 14 syllables" in x) is told for x in said), (fmt, said)


def test_the_two_sums_of_the_clock_agree_at_the_edge(live):
    for v in list(LK.SYLLABLE_S) + ["voice_el_v4|Nobody"]:
        live("SHORT_VOICE_D", v); n = SEAT.hook_syllables(); by = core.S("SHORT_HOOK_BY_S", float)
        assert SEAT.hook_seconds("man " * n) <= by < SEAT.hook_seconds("man " * (n + 1)), v


def test_a_number_in_digits_is_counted_as_it_is_spoken():
    assert SEAT.hook_seconds("In 1,000 days you are gone.") > SEAT.hook_seconds("In ten days you are gone.")

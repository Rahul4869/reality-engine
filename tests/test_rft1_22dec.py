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
        assert all(str(b.get("seen") or "").startswith("from ") and "seen from" not in b["picture"] for b in sc["beats"])      # and where the camera stands, in its own field
        for b in sc["beats"]: assert b in [x for x in sc["beats"] if x["picture"] in his] or not LK.PERSON.search(b["picture"]), b      # the others: nobody in them


# ------------------------------------------------------------------ 2. the room of a picture's words, and the camera's place in it
def _long(n, start="the man falling past the {w} with his arms flung out, mouth open, "):
    """Picture words of exactly `n` characters that name the offline Short's subject."""
    s = start.replace("{w}", "rain") + "grey roofs and bent road signs far below him " * 20; s = s[:n]; return s if s[-1] != " " else s[:-1] + "s"

def _with(sc, i, picture, **kw): return dict(sc, beats=[dict(b, **{"picture": picture, "seen": "", **kw}) if k == i else b for k, b in enumerate(sc["beats"])])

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
    row = next(r for r in SH.launch_slate() if r.get("clothes")); pin = SH.slate_fixed(dict(row, origin="slate", slate_id=row["id"]))
    assert told(fixed=pin) == LK.picture_most(clothes=row["clothes"]) < first                              # a Short with its own clothes has less room
    sc = _script(); sc["beats"][0].update(slate=row["id"], clothes=row["clothes"]); assert _pictures(_with(sc, 4, _long(first))) and not _pictures(_with(sc, 4, _long(told(fixed=pin))))
    setting("SHORT_LOOK", "A"); assert told() == LK.picture_most() > first; setting("SHORT_LOOK", "B")     # read from what the order holds, never typed
    setting("SHORT_FIRST_LIGHT", ""); assert told() == LK.picture_most() > first
    for f in OTHERS: assert "where the camera stands" not in FMT.short_brief(f) and " characters" not in FMT.short_brief(f).rsplit('"picture"', 1)[1].split('", "')[0], f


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
    assert buy(small, twice, light) == [] and light in sent[0] and sent[0].count(small["picture"]) == 1      # ... and with the light words behind it too: said once, the look's own words give way (CUTS, 22 Dec 2026)


# ------------------------------------------------------------------ 2b. ONE camera place in every order (the desk's reading, 22 Dec)
WHERE = re.compile(r"\bseen (?:slightly |steeply )?(?:from|at|close|closer|far)\b|\bsteeply from above\b|\bone detail of it filling the frame\b", re.I)

def _slate_script(row):
    sc = _script(); SH._pin_slate(sc, SH.slate_fixed(dict(row, origin="slate", slate_id=row["id"])), "SHRFT2B", "the test's script"); return sc

def _asked(sc, first=5.0):
    """The shots whose pictures a whole plan orders, its first sentence `first` seconds long: from 4.5 s on it is cut in two pictures (shortab.OPEN_SCENE_S), from 6.5 s on in more."""
    from tests.test_p1_open import _tl
    with FMT.short_using("D"): return [s for s in SH.plan(sc, _tl([first] + [4.0] * (len(sc["beats"]) - 1)), "D")["shots"] if s.get("src") == "picture"]


@pytest.mark.parametrize("first, pics, cut", [(3.3, 3, 1), (5.0, 3, 2), (3.6, 5, 2), (14.0, 5, 6)], ids=["short", "long", "five", "very_long"])
def test_no_order_of_a_whole_plan_holds_two_camera_places(setting, monkeypatch, first, pics, cut):
    """An opening scene that is cut in two pictures ordered its second as "..., seen from slightly below, seen closer and from another side"."""
    from whatifs import governor as G
    setting("SHORT_OPEN_PICS", str(pics)); monkeypatch.setattr(G, "d_clip_s", lambda now=None: 40.0); bad = []
    for sc in [_script(), _script("D: your house just")] + [_slate_script(r) for r in SH.launch_slate()]:
        asked = _asked(sc, first); assert sum(1 for s in asked if s["beat"] == 0) == cut, [s["start"] for s in asked[:4]]
        bad += [(s["i"], s["picture"]) for s in asked if len(WHERE.findall(s["picture"])) > 1]
    assert not bad, bad[:3]


def test_a_scenes_own_place_stands_behind_its_first_picture_and_the_further_ones_get_theirs():
    b = {"line": "x y z", "picture": "the man falling past the rain, mouth open", "seen": "from slightly below"}; sc = {"subject": "the rain", "beats": [b]}
    assert AB.shot_picture(sc, b) == "the man falling past the rain, mouth open, seen from slightly below"
    assert [AB.shot_picture(sc, b, n) for n in (1, 2, 3, 9)] == [b["picture"] + AB.MORE_SHOTS[n] for n in (1, 2, 3, 3)]
    assert AB.shot_picture(sc, dict(b, seen="seen from slightly below.")) == AB.shot_picture(sc, b)           # however he writes it
    twice = dict(b, picture=b["picture"] + ", seen from slightly below"); assert [AB.shot_picture(sc, twice, n) for n in (0, 1)] == [AB.shot_picture(sc, b, n) for n in (0, 1)]      # said in both fields: once
    for none in ({}, {"seen": ""}, {"seen": None}, {"seen": 3}):                                              # a scene without it: ordered as before, never held
        old = {k: v for k, v in b.items() if k != "seen"} | none; assert [AB.shot_picture(sc, old, n) for n in range(4)] == [b["picture"] + x for x in AB.MORE_SHOTS]
        s2 = _script(); s2["beats"][4] = dict({k: v for k, v in s2["beats"][4].items() if k != "seen"}, **none); assert SH.valid(s2, "D") == [] and SEAT.script_issues(s2, "D") == []


def test_a_slates_judged_picture_is_ordered_word_for_word_and_its_place_is_left_out_of_the_further_ones():
    for r in SH.launch_slate():
        sc = _slate_script(r); first, second = _asked(sc)[:2]
        assert first["picture"] == r["first_picture"] and second["beat"] == 0, r["id"]                        # frame 1: the judged words, nothing behind them
        for x in [x.strip() for x in str(r.get("seen") or "").split(";") if x.strip()]: assert r["first_picture"].count(x) == 1 and x not in second["picture"], (r["id"], x)
        kept = second["picture"].removesuffix(AB.MORE_SHOTS[1]); words = r["first_picture"].replace(",", "").replace(":", "").split(); it = iter(words)
        assert all(w in it for w in kept.replace(",", "").replace(":", "").split()), (r["id"], kept)          # nothing new, nothing moved: only words left out
    assert [bool(r.get("seen")) for r in SH.launch_slate()] == [True, False, True, False, True]


def test_the_writers_place_never_reaches_a_slates_first_picture_nor_is_it_lost_in_a_rewrite():
    row = SH.launch_slate()[1]; sc = _script(); sc["beats"][0]["seen"] = "from far away"; SH._pin_slate(sc, SH.slate_fixed(dict(row, origin="slate", slate_id=row["id"])), "SHRFT2B", "x")
    assert _asked(sc)[0]["picture"] == row["first_picture"] and "far away" not in _asked(sc)[1]["picture"]
    fx = _script(); fx["beats"][0]["seen"] = "from far away"; assert "far away" not in _asked(SH._carried(sc, fx))[1]["picture"]
    old = _script(); new = _script(); [b.pop("seen") for b in new["beats"]]; assert [b.get("seen") for b in SH._carried(old, new)["beats"]] == [b["seen"] for b in old["beats"]]      # by its picture, as the move
    new["beats"][3]["picture"] = "the man under a wholly new rain, eyes wide"; assert not SH._carried(old, new)["beats"][3].get("seen")


def test_the_place_is_counted_with_the_picture_and_the_writer_has_a_field_for_it():
    d = FMT.short_brief("D", "if_flip"); pics = d.split("\nPICTURES.")[1].split("\nMOVE.")[0]; j = d.rsplit("JSON only:", 1)[1]
    assert '"seen": "where the camera stands' in j and '"seen"' in pics and "End every picture on" not in d
    sc = _script(); most = LK.picture_most(); b = dict(sc["beats"][4], picture=_long(most - len(", seen from slightly below")), seen="from slightly below")
    assert len(AB.shot_picture(sc, b)) == most and not _pictures(_with(sc, 4, b["picture"], seen=b["seen"])) and _pictures(_with(sc, 4, b["picture"] + "s", seen=b["seen"]))
    r = next(r for r in SH.launch_slate() if r.get("seen")); t = FMT.short_brief("D", "if_flip", fixed=SH.slate_fixed(dict(r, origin="slate", slate_id=r["id"]))); assert 'it takes no "seen"' in t


def test_the_place_is_no_reason_to_think_a_picture_explains_its_line():
    """No check looser: the words of the camera's place are the code's, not what the picture shows (shortab.explains)."""
    sc = _script(); sc["beats"][4].update(line="Everything below you is gone now.", picture="the man gripping a fence, teeth clenched, in the rain", seen="from slightly below")
    s = next(s for s in _asked(sc) if s["beat"] == 4); assert s["picture"].endswith("seen from slightly below") and not AB.explains(s)


def test_a_place_that_names_him_makes_the_picture_one_of_him_in_the_plan_too():
    sc = _script(); i = next(i for i, b in enumerate(sc["beats"]) if b.get("figure") is False); sc["beats"][i]["seen"] = "from over his shoulder"
    s = next(s for s in _asked(sc) if s["beat"] == i); assert s["figure"] is LK.shows_figure(s) is True      # the plan (its price) and the buyer say the same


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
    """Its ten words pass the word count; its fifteen syllables end after 3.6 s on Darian's voice as on George's, where it was found on 22 Dec after the voice was paid."""
    sc = _script(); assert len(CLOUD.split()) == 10 == SEAT.hook_words() and not _hook(sc)
    got = _hook(_first(sc, CLOUD)); assert len(got) == 1 and "15 syllables" in got[0] and "at most 14 syllables" in got[0], got
    assert not _hook(_first(sc, "If you jump into a thundercloud, you can fall up."))                       # the slate's own answer to it
    assert SHH.free_text(_first(sc, CLOUD), "D", "SHRFT3", []) == [] and SEAT.open_report(_first(sc, CLOUD))["problems"] == []      # a word to the writer: never a hold, the real voice still decides
    a = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: A\n")); assert "syllables" not in " ".join(_hook(_first(a, CLOUD), "A"))      # another form speaks with another voice


@pytest.mark.parametrize("voice", ("Darian", "Sawyer", "Eldrin", "George"))
def test_no_row_of_the_slate_burns_a_writers_round_or_is_held_on_the_shorts_voice_or_a_stand_in(live, voice):
    """The takes of 22 Dec: on the slower voices some judged sentences end after 3.6 s. No writer's round is paid for that, and at the gate the late end alone goes on (ruling b)."""
    from whatifs import contract as CON
    live("SHORT_VOICE_D", f"voice_el_v4|{voice}"); by = core.S("SHORT_HOOK_BY_S", float); late = []
    for r in SH.launch_slate():
        sc = _slate_script(r); end = SEAT.hook_seconds(r["first_sentence"]); assert not [x for x in SH._slate_free(SEAT.script_issues(sc, "D"), {"id": r["id"]}) if x.startswith("THE HOOK:")]
        assert "short_open" not in [f for f, _w in SHH.free_text(sc, "D", "SHRFT3", [])], r["id"]
        units = [{"text": r["first_sentence"], "start": 0.2, "end": end}]; plan = {"shots": [{"start": 0.0, "end": 3.0, "type": "kling", "src": "picture"}], "promise": {"text": "THE THING", "at": 0.0}}
        got = CON.p_short_open({"ep": "SHRFT3", "short": {"script": sc, "format": "D", "open_tried": True, "units": units, "plan": plan}}); note = [x for x in SEAT.notes(sc, "D", units, plan) if "first sentence ends" in x]
        assert got[0] == "PASS" and ("MISSED" in got[1]) is bool(note) is (end > by + 1e-6), (r["id"], end, got, note)      # late = passed, with the miss in the check's text and on the row
        if end > by: late.append(r["id"][0])
    assert late == {"George": ["3", "5"], "Eldrin": ["1", "4", "3", "5"]}.get(voice, []), late


def test_a_slates_judged_sentence_is_never_sent_back_for_its_syllables(live):
    issues = SEAT.script_issues(_first(_script(), CLOUD), "D"); assert any(x.startswith("THE HOOK:") for x in issues)
    assert not any(x.startswith("THE HOOK:") for x in SH._slate_free(issues, {"id": "T1"}))


def test_the_pace_follows_the_voice_of_the_cell_and_a_voice_nobody_measured_gets_the_careful_one(live):
    def most(v): live("SHORT_VOICE_D", v); return SEAT.hook_syllables()
    assert most("voice_el_v4|George") == 13 and most("voice_el_v4|Sawyer") == 14
    new = most("voice_el_v4|Nobody"); assert new == most("voice_el_turbo|George") == most("") == 12 == most("voice_el_v4|Eldrin")        # another voice, another model, an empty cell: the slowest of all measured
    assert all(LK.SYLLABLE_S[k] <= LK.SYLLABLE_S_UNMEASURED for k in LK.SYLLABLE_S)
    for v in LK.SYLLABLE_S: assert v.split("|")[0] in LK.VOICE_KINDS and most(v) >= 12, v
    from whatifs import eleven as EL
    for name, s in (("Darian", 0.222), ("Sawyer", 0.225), ("Eldrin", 0.258)):
        for text in (name, name.lower(), EL.LASTING[name][0]): live("SHORT_VOICE_D", f"voice_el_v4|{text}"); assert LK.syllable_s() == s, text          # the cell may hold the name or the id
    assert set(EL.SHORT_PICKS) <= {k.split("|")[1] for k in LK.SYLLABLE_S}          # every voice that may speak a Short is measured


@pytest.mark.parametrize("cell", ["Darian", "gOupLcAkjEnguROwi4oS"])
def test_when_a_stand_in_speaks_the_pace_is_its_own(live, monkeypatch, cell):
    from whatifs import eleven as EL
    live("SHORT_VOICE_D", f"voice_el_v4|{cell}"); monkeypatch.setattr(EL, "_GONE", {})
    assert LK.syllable_s() == 0.222 and SEAT.hook_syllables() == 14
    EL._gone(["Darian"], "Sawyer"); assert LK.syllable_s() == 0.225
    EL._gone(["Darian", "Sawyer"], "Eldrin"); assert LK.syllable_s() == 0.258 and SEAT.hook_syllables() == 12 and "at most 12 syllables" in FMT.short_brief("D", "if_flip")


def test_the_writer_is_told_the_syllables_the_seat_asks_for(live):
    d = FMT.short_brief("D", "if_flip"); assert f"at most {SEAT.hook_syllables()} syllables" in d and "words at the guide's pace" not in d
    live("SHORT_VOICE_D", "voice_el_v4|Nobody"); assert "at most 12 syllables" in FMT.short_brief("D", "if_flip")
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

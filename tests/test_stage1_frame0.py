"""STAGE 1b, row 6 (24 Dec 2026): FRAME ZERO. The first picture is drawn and shown to a stranger who knows nothing, before a voice, another picture or a clip is paid. He does not see what is odd in it: the other opening, with its own
words, once. He misses that too: the better of the two goes on, and the film's row says it (RULES_CHECK_FILMS, row 21). Stand-in makers, eyes and voices only: no key, no network, no money."""
import copy, json, os
import pytest
from PIL import Image
from whatifs import core, manage as MG, models as M, notify as NT, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST, stranger as STRG
from tests.test_story_pics import Maker, _pic, bad, eye, fine, first      # noqa: F401 - fixtures
from tests.test_story_run import NOW, H, _shorts, go, quick, road      # noqa: F401 - fixtures

DARK = {"can": "", "odd": ""}
ASKS = "You see ONE picture"

def story():
    """The first story with another way in: its picture is another one, its words are its own."""
    st = dict(first(), id="invented-1"); plant = st["plant"]["what"]; now = ST.shots(st)[0]["start"]; ST.shots(st)[0].update(act="She turns to us.", end="The young woman looks at us.", camera="still"); st["beats"][0]["sound"]["hits"] = []      # of no list, and its first act belongs to both pictures (tests/test_hands_24dec.py)
    st["openings"] = [{"say": ST.spoken(st)[0]["say"], "screen": "", "picture": now}, {"say": "Your girlfriend feels your toothache.", "screen": "SHE FEELS IT", "picture": f"The young woman holds her cheek while he bites on ice; {plant} beside her."}]; return st

@pytest.fixture
def stranger(monkeypatch):
    """The stranger's answers in a row, the last one stays; every other look is fine."""
    s = type("S", (), {})(); s.say, s.asked = [DARK], []
    def look(system, prompt, images, episode=None, roles=None):
        if ASKS not in system: return {"best": 1} if "tries of ONE person" in prompt else fine()
        s.asked.append((system + " " + prompt, len(images))); a = s.say.pop(0) if len(s.say) > 1 else s.say[0]
        if isinstance(a, Exception): raise a
        return a
    monkeypatch.setattr(M, "ask_vision", look); return s


# ------------------------------------------------------------------ what he is asked, and what counts as understood
def test_he_is_told_nothing_and_asked_what_the_person_can_do_and_what_is_odd(stranger, tmp_path):
    st = story(); r = STRG.first(_pic(tmp_path / "a.png"), st, "SHF"); (text, n), = stranger.asked
    assert n == 1 and r["status"] == "missed" and '"can"' in text and '"odd"' in text and not ST.says(st["topic_words"], text) and st["title"] not in text

@pytest.mark.parametrize("answer, status", [
    ({"can": "she feels his pain", "odd": ""}, "named"),                                             # the topic's own word
    ({"can": "one body is hit and another body cries", "odd": ""}, "named"),                         # two telling words of the power
    ({"can": "", "odd": "a red toothbrush floats in the air"}, "named"),                             # what is odd in this picture
    ({"can": "", "odd": ""}, "missed"), ({"can": "he can walk", "odd": "it is dark"}, "missed"), ({"can": "a red toothbrush in the air", "odd": ""}, "missed")])      # the last: things named, nothing odd in them
def test_code_sets_his_answer_beside_the_power_and_the_picture(stranger, tmp_path, answer, status):
    st = story(); st.update(power="what hits his body hits another body", rule="only she", topic_words=["feel"]); ST.shots(st)[0]["start"] = "A red toothbrush floats by itself in the air of a bathroom."; stranger.say = [answer]
    r = STRG.first(_pic(tmp_path / "a.png"), st, "SHF"); assert r["status"] == status and r["answer"] == answer and (r["why"] == "") is (status == "named")

@pytest.mark.parametrize("no", [None, {}, {"frames": []}, "a word", RuntimeError("away")])
def test_no_answer_is_asked_for_once_more_and_then_a_note(stranger, tmp_path, no):
    stranger.say = [no]; r = STRG.first(_pic(tmp_path / "a.png"), story(), "SHF"); assert r["status"] == "unread" and len(stranger.asked) == 2
    stranger.asked.clear(); stranger.say = [no, {"can": "she feels it", "odd": ""}]; assert STRG.first(_pic(tmp_path / "a.png"), story(), "SHF")["status"] == "named" and len(stranger.asked) == 2


# ------------------------------------------------------------------ the first picture alone, and then make takes it
@pytest.fixture
def pics(monkeypatch, tmp_path, eye):
    """make() of a story with two stand-in makers, as test_story_pics.road has it; `road` is the whole Short here."""
    monkeypatch.setattr(SP, "frames", lambda path, n=5: [Image.new("RGB", (9, 16), (i, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    def go_(st, **k): by = [Maker("machine", tmp_path, **k.pop("free", {})), Maker("stand-in", tmp_path, **k.pop("paid", {}))]; monkeypatch.setattr(SP, "makers", lambda ep, wd: by); return by, lambda: SP.make(st, [2.0] * len(ST.shots(st)), "SHST", str(tmp_path / "wd"))
    return go_

def test_only_the_first_picture_is_drawn_and_make_neither_draws_it_nor_its_people_again(pics, stranger, tmp_path):
    st = story(); st["figures"] = [dict(f, words=f["words"] + " A new hat.") for f in st["figures"]]; stranger.say = [{"can": "she can feel it", "odd": ""}]; by, make = pics(st); wd = str(tmp_path / "wd")      # nobody of it is kept: his people are drawn too
    got, said = SP.frame_zero(st, "SHST", wd); x = ST.shots(st)[0]
    assert said["status"] == "named" and got["title"] == st["title"] and [(w, [k for k, *_ in v] if w != "sheets" else v) for w, v in by[0].asked] == [("sheets", x["figures"]), ("pictures", [1])] and by[1].asked == [] and [m.closed for m in by] == [1, 1]
    one = list(Image.open(os.path.join(wd, "first.png")).convert("RGB").getdata()); by[0].asked.clear(); r = make(); asked = [k for w, v in by[0].asked if w == "pictures" for k, *_ in v]
    assert 1 not in asked and sorted(asked) == ST.pictures(st)[1:] and not [f for w, v in by[0].asked if w == "sheets" for f in v if f in x["figures"]] and list(Image.open(r["pictures"][0]).getdata()) == one
    assert r["looked"] == len(ST.pictures(st)) + sum(1 for w, v in by[0].asked if w == "clips" for _ in v)      # the look at the first one is counted with the rest

def test_a_first_picture_of_another_text_is_not_taken(pics, stranger, tmp_path):
    st = story(); stranger.say = [{"can": "she can feel it", "odd": ""}]; by, make = pics(st); SP.frame_zero(st, "SHST", str(tmp_path / "wd")); by[0].asked.clear(); ST.shots(st)[0]["start"] = "Another first picture."; make()
    assert 1 in [k for w, v in by[0].asked if w == "pictures" for k, *_ in v]

def test_a_miss_opens_it_the_other_way_with_its_own_words(pics, stranger, tmp_path):
    st = story(); keep = copy.deepcopy(st); stranger.say = [DARK, {"can": "she can feel it", "odd": ""}]; by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); o = st["openings"][1]
    assert said["status"] == "named" and st == keep and ST.shots(got)[0]["start"] == o["picture"] and ST.spoken(got)[0]["say"] == o["say"] and got["screen"] == o["screen"] and got["opened"].startswith("opening 2 of 2")
    assert [o["picture"][:30] in v[0][1] for w, v in by[0].asked if w == "pictures"] == [False, True]

@pytest.mark.parametrize("first_, second, k", [({"can": "", "odd": "a bag, all alone"}, DARK, 0), (DARK, {"can": "", "odd": "something with a cheek"}, 1), (DARK, DARK, 0)])
def test_missed_twice_the_better_one_goes_on_and_is_the_picture_that_make_takes(pics, stranger, tmp_path, first_, second, k):
    st = story(); ST.shots(st)[0]["start"] = "The open bag of the young woman, a small ring box in it."; st["openings"][0]["picture"] = ST.shots(st)[0]["start"]; st["plant"]["what"] = ""; wd = str(tmp_path / "wd"); stranger.say = [first_, second]; by, make = pics(st)
    got, said = SP.frame_zero(st, "SHST", wd); assert said["status"] == "missed" and len(stranger.asked) == 2 and said["answer"] == (first_, second)[k] and "the better one is used" in said["why"]
    assert ST.shots(got)[0]["start"] == st["openings"][k]["picture"] and json.load(open(os.path.join(wd, "first.json")))["start"] == st["openings"][k]["picture"]; by[0].asked.clear(); pics(got)[1](); assert 1 not in [n for w, v in by[0].asked if w == "pictures" for n, *_ in v]

def test_missed_with_no_other_opening_it_says_so(pics, stranger, tmp_path):
    stranger.asked.clear(); bare = dict(story(), openings=[]); got, said = SP.frame_zero(bare, "SHSU", str(tmp_path / "wd2")); assert said["status"] == "missed" and len(stranger.asked) == 1 and "goes on with this one" in said["why"] and got is bare
    knife = story(); knife["openings"][1]["picture"] = "A knife in her hand, blood on the table."; stranger.asked.clear(); got, said = SP.frame_zero(knife, "SHSV", str(tmp_path / "wd3")); assert said["status"] == "missed" and got is knife      # an opening that would break the story (it is not safe) is none

def test_a_picture_that_cannot_be_made_whole_opens_the_other_way_too_and_is_never_shown_to_him(pics, stranger, monkeypatch, tmp_path):
    st = story(); real = SP.look; monkeypatch.setattr(SP, "look", lambda p, s, k, sh, ep: {"faults": [("hand", "six")], "appeal": 1.0, "draw": ""} if ST.shots(s)[0]["start"] == ST.shots(st)[0]["start"] else real(p, s, k, sh, ep)); stranger.say = [{"can": "she can feel it", "odd": ""}]
    _by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "wd")); assert said["status"] == "named" and len(stranger.asked) == 1 and got["opened"].startswith("opening 2")
    with pytest.raises(SP.Held, match="shot 1"): SP.frame_zero(dict(st, openings=[]), "SHST", str(tmp_path / "wd2"))

def test_the_shipped_first_story_has_another_way_in():
    st = ST.read(json.loads(ST._file("first/invisible.json"))); assert len(st["openings"]) < 2 or SP._other(st)["opened"].startswith("opening ")


# ------------------------------------------------------------------ on the road
@pytest.fixture
def told(monkeypatch):
    sent = []; monkeypatch.setattr(NT, "send", lambda k, *a, **kw: sent.append(k)); return sent

@pytest.fixture
def tale(monkeypatch):
    monkeypatch.setattr(SH, "_TRIAL", set())      # a trial Short of an earlier test has the same id, and a pause lets a trial through
    st = story(); monkeypatch.setattr(ST, "first_list", lambda: [copy.deepcopy(dict(st, id="whole-day"))]); return copy.deepcopy(st)

def test_a_first_picture_nobody_understood_holds_no_film_and_its_row_says_so(quick, tale, stranger, told):
    r = go(); row = _shorts()[0]; assert r["ok"] and [d[0] for d in quick] == ["story", "voice", "pictures", "film", "judged"] and json.loads(row["stranger"])["frame_zero"]["status"] == "missed" and len(stranger.asked) == 2
    assert "first_picture: " in next(x["note"] for x in core.store().rows("Stories") if x["short_id"] == r["id"]) and not any("understood" in str(k) for k in told)

def test_what_he_named_stands_on_the_films_row_and_the_words_of_that_opening_are_spoken(quick, tale, stranger, monkeypatch):
    from whatifs import storyvoice as SV
    monkeypatch.setattr(ST, "first_list", lambda: []); monkeypatch.setattr(ST, "shelf", lambda now=None: [copy.deepcopy(dict(tale, id="whole-day"))])      # one we wrote ahead: a story of the list keeps its first picture
    real, heard = SV.speak, []; monkeypatch.setattr(SV, "speak", lambda st, ep, wd: heard.append(ST.spoken(st)[0]["say"]) or real(st, ep, wd)); stranger.say = [DARK, {"can": "she can feel it", "odd": ""}]; r = go(); assert r["ok"] and heard == ["Your girlfriend feels your toothache."]
    assert json.loads(_shorts()[0]["stranger"])["frame_zero"]["status"] == "named" and [d[0] for d in quick] == ["story", "voice", "pictures", "film", "judged"]
    kept = [x for x in core.store().rows("Stories") if x["short_id"] == r["id"]]; assert len(kept) == 1 and ST.spoken(json.loads(kept[0]["json"]))[0]["say"] == heard[0] and "opening 2 of 2" in kept[0]["note"]

def test_a_stranger_who_does_not_answer_stops_nothing(quick, tale, stranger):
    stranger.say = [None]; r = go(); assert r["ok"] and json.loads(_shorts()[0]["stranger"])["frame_zero"]["status"] == "unread" and len(stranger.asked) == 2

def test_nothing_is_drawn_behind_a_shut_door(quick, tale, stranger, monkeypatch):
    drawn = []; monkeypatch.setattr(SP, "frame_zero", lambda st, ep, wd: drawn.append(ep) or (st, {"status": "named", "why": "", "answer": {}})); monkeypatch.setattr(MG, "paused", lambda *a: True); assert go()["skipped"] == "paused" and drawn == []
    monkeypatch.setattr(MG, "paused", lambda *a: False); left = iter([99.0, 40.0]); monkeypatch.setattr(SH, "time_left_min", lambda *a: next(left, 40.0)); monkeypatch.setattr(ST, "first", lambda now=None: story()); r = go(now=NOW + H(30)); assert r["skipped"] == "time" and len(drawn) == 1 and [d[0] for d in quick] == ["story", "story", "voice"]      # and once more after the voice

def test_a_story_that_waited_for_its_voice_is_not_shown_to_him_again(quick, tale, stranger, monkeypatch):
    from whatifs import storyvoice as SV, voice as VO
    stranger.say = [{"can": "she can feel it", "odd": ""}]; speak = SV.speak; monkeypatch.setattr(SV, "speak", lambda *a: (_ for _ in ()).throw(VO.NewVoiceOnce("away"))); assert go()["skipped"] == "voice" and len(stranger.asked) == 1
    monkeypatch.setattr(SV, "speak", speak); s = go(now=NOW + H(30)); assert s["ok"] and len(stranger.asked) == 1 and json.loads(_shorts()[0]["stranger"])["frame_zero"]["status"] == "named"

def test_his_looks_are_in_the_price_of_a_story():
    line = next(x for x in STR.lines([]) if x["key"] == "story_looks"); n = STR.MEAN; assert line["n"] == round((n["pictures"] + n["people"]) * (1 + STR.AGAIN)) + round(n["clips"] * (1 + STR.AGAIN)) + 2 and "stranger" in line["what"]

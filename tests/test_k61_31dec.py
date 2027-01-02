"""JOB K61 (31 Dec 2026): the orders a painted film sends no longer contradict themselves, speak of the small stage or name what was never sent. No key, no network."""
import base64, json, os, re
import pytest
from whatifs import breath as B, comiccheck as CC, comicwrite as CW, core, flowplan as FP, loudcover as LC, models as M, musicmade as MM, scenecut as SC, stagewrite as ST, telling as TL, tellkind as TK

FORBIDDEN = re.compile(r"\b(tired|midnight|rotten|sleepy|bored stranger|in bed)\b", re.I)
GROWTH = 1.12
# the letters of each order as it was before the job, built by the helpers below from the same stand-in data; the cover's of 1 Jan 2027, with what is still read at 168 pixels (three sharp things, a coloured ground, the eyes); the look's with the small red spots our own program makes pale; the cast's with the grown-up look of 2 Jan 2027, 250 letters longer than the round heads'
BEFORE = {"cover": 1970, "look": 2900, "ideas": 6400, "cast": 2220, "hook": 1725, "paper": 15474, "telling": 705, "stills": 2589, "music": 969}


def small(name, order):
    assert not FORBIDDEN.search(order), (name, FORBIDDEN.search(order).group(0))
    assert len(order) <= GROWTH * BEFORE[name], (name, len(order), BEFORE[name])


PEOPLE = [{"name": "Ana", "called": "the round-headed tall woman in the red coat", "look": "about 25, tall, long black hair", "clothes": "a long closed red coat, black boots"},
          {"name": "Bo", "called": "the round-headed broad man in the grey cloak", "look": "about 50, grey beard", "clothes": "a long closed grey cloak"}]


def lines(n=16):
    return [{"say": f"She lifts gate number {i} before the army and the whole harbour holds.", "who": "", "place": "harbour", "seen": f"a gate {i} rises over the army"} for i in range(n)]


def film(looks=True):
    people = [{"name": "Ana", "want": "the gate open"}, {"name": "Bo", "want": "the gate shut"}]
    painted = {"flow": {"people": [dict(x) for x in PEOPLE] if looks else [], "scenes": []}, "sheets": [], "fields": {}}
    return {"title": "Gate", "paper": {"title": "Gate", "people": people, "rule": "she lifts what she looks at"}, "lines": lines(), "painted": painted, "drawer": "stage", "rows_by_code": True}


IDEA = {"situation": "the gate hangs over the army", "hero": "her calm look", "others": "a general who drops his helmet", "place": "the harbour", "word": "", "moment": "the gate hangs over the army"}


# ------------------------------------------------------------------ 1 the thumbnail's one look
def cover_order(): return LC.order(dict(IDEA), film())


def test_the_thumbnail_order_asks_for_the_look_of_the_films_own_painter():
    order = cover_order()
    assert TK.DRAWN in order and "clean dark ink line" not in order and "NOT flat" not in order      # 2 Jan 2027: the inked look of the film's own people
    small("cover", order)


# ------------------------------------------------------------------ 2 the chooser knows the hero
def look(tmp_path, monkeypatch, script, answer_hero="no"):
    from PIL import Image
    seen = {}
    def ask(system, prompt, images, episode=None, **kw):
        seen.update(order=system + prompt, prompt=prompt, images=images)
        return {"covers": [{"n": 1, "hero": answer_hero, "fingers": "yes", "words": "", "only_words": "yes", "realistic": "no", "tells": "yes", "seen": "x"}]}
    monkeypatch.setattr(M, "ask_vision", ask)
    path = str(tmp_path / "c.png"); Image.new("RGB", (320, 180), (90, 60, 30)).save(path)
    cand = {"n": 1, "path": path, "idea": dict(IDEA), "faults": [], "facts": {}}
    LC._vision([cand], str(tmp_path), {"id": "K61"}, "sheet.jpg", script)
    return seen, [code for code, _why in cand["faults"]]


def test_the_chooser_is_told_how_the_hero_looks_and_sees_the_sheet(tmp_path, monkeypatch):
    from PIL import Image
    s = film(); os.makedirs(tmp_path / "fields")
    Image.new("RGB", (64, 64), (1, 2, 3)).save(tmp_path / "fields" / "cast_1.png")
    s["painted"].update(sheets=[{"id": "cast1", "flow": "cast", "ready": True, "fields": [{"name": "cast_1", "of": "Ana"}]}], fields={"cast_1": {"pic": "fields/cast_1.png"}})
    for l in s["lines"]: l["who"] = "Ana"
    seen, faults = look(tmp_path, monkeypatch, s)
    assert "the round-headed tall woman in the red coat" in seen["prompt"] and "our hero's own face" in seen["prompt"] and len(seen["images"]) == 2
    assert "hero" in faults and seen["images"][1][0] == "image/png"
    small("look", seen["order"])


def test_without_a_known_look_the_chooser_is_not_asked_about_the_hero(tmp_path, monkeypatch):
    seen, faults = look(tmp_path, monkeypatch, film(looks=False))
    assert "is it our hero" not in seen["prompt"] and '"hero":' not in seen["prompt"] and "hero" not in faults and len(seen["images"]) == 1


def test_a_love_story_names_both(tmp_path, monkeypatch):
    s = film(); s["paper"]["tell_kind"] = "LOVE"; monkeypatch.setattr(LC, "kind_of", lambda script: "LOVE")
    seen, _faults = look(tmp_path, monkeypatch, s)
    assert "the red coat" in seen["prompt"] and "the grey cloak" in seen["prompt"]


# ------------------------------------------------------------------ 3 one rule for the strongest
def ideas(monkeypatch, tmp_path, answers, send=None):
    s = film(); asked = []
    if send is not None: s["lines"][send]["send"] = True
    def ask(role, system, prompt, **kw):
        asked.append(system + prompt); return {"ideas": answers}
    monkeypatch.setattr(M, "ask", ask)
    return asked, LC.ideas({"id": "K61", "title": "Gate"}, s, str(tmp_path))


def idea(line, **kw): return dict({"situation": f"s{line}", "hero": f"face of {line}", "others": "o", "place": "p", "said": "", "from_line": line}, **kw)


def test_the_strongest_may_come_from_any_line_and_the_first_seconds_have_their_own_field(monkeypatch, tmp_path, setting):
    setting("CLICK_KEPT_ON", "TRUE")
    asked, got = ideas(monkeypatch, tmp_path, [idea(14), idea(1), idea(2, first_seconds=True)])
    order = asked[0]
    assert "one idea, the strongest, is built on it" not in order and "may be of any line" in order and '"first_seconds": false' in order
    assert [x["from_line"] for x in got] == [14, 2, 1] and got[1]["first_seconds"] and got[0]["at_s"] > 30.0
    small("ideas", order)


def test_a_late_line_the_writer_left_out_is_not_bought_with_another_ideas_faces(monkeypatch, tmp_path, setting):
    setting("CLICK_KEPT_ON", "TRUE")
    asked, got = ideas(monkeypatch, tmp_path, [idea(3), idea(1)], send=14)
    assert "THE SEND-ON MOMENT is line 14" in asked[0]
    assert [x["from_line"] for x in got] == [3, 1] and not any(x.get("send") for x in got) and [x["hero"] for x in got] == ["face of 3", "face of 1"]
    _asked, got = ideas(monkeypatch, tmp_path, [idea(1), idea(14)], send=14)
    assert got[1]["from_line"] == 14 and got[1]["send"] and got[1]["hero"] == "face of 14"      # K62: the send-on moment comes third, here after the one other idea


# ------------------------------------------------------------------ 4 the Short's hook writer
def hook_order(monkeypatch, seen_on_lines, does=""):
    s = {"title": "Gate", "drawer": "stage", "rows_by_code": True, "plan": {"wish": "a woman lifts a harbour gate"},
         "lines": [dict(l, seen=l["seen"] if seen_on_lines else "") for l in lines(4)],
         "rows": [{"line": i, "kind": "scene", "who": [{"person": "hero", "action": "idle"}], "things": []} for i in range(4)],
         "painted": {"shots": [{"n": 1, "lines": [1, 2], "flow": {"goes": [{"does": does}]}}] if does else []}}
    got = []
    def ask(role, prompt, system="", **kw):
        got.append(system + prompt); return {}
    SC.hook_words(s, {}, {"i": 0, "j": 3, "w": 0}, "K61", long_title="Gate", ask=ask, recent=[])
    return got[0]


def test_the_hook_writer_gets_what_is_seen_and_never_a_placeholder(monkeypatch):
    order = hook_order(monkeypatch, True)
    assert "a gate 0 rises over the army" in order and "hero idle" not in order
    assert "SEEN IN ITS FIRST TWO SECONDS" not in hook_order(monkeypatch, False)
    deed = "The woman in the red coat throws both arms up and the great harbour gate tears out of its hinges and climbs over the whole army, which stares."
    order = hook_order(monkeypatch, False, deed)
    assert "SEEN IN ITS FIRST TWO SECONDS: The woman in the red coat throws both arms up" in order and "hero idle" not in order
    small("hook", order)


# ------------------------------------------------------------------ 5 no small stage in a painted film's writing orders
def paper_order():
    return CW._system(TL.DIVIDE % 1 + CW.LINE_FORM, power=False)


def test_a_painted_film_is_told_of_no_limit_of_the_stage(setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    order = paper_order()
    for limit in ("made of what we can show", "we cannot show", "we do not own", '"make":'):
        assert limit not in order, limit
    assert "at its greatest, in any place and at any size" in order
    small("paper", order)
    telling = CW.as_painted(TL.TELL % (1400, 1600))
    assert "only places that can be drawn" not in telling and "in any place and at any size" in telling
    small("telling", telling)


def test_a_stage_film_keeps_its_limits(setting):
    setting("PAINTED_ON", "FALSE"); setting("TELLING_ON", "TRUE")
    order = paper_order()
    assert "made of what we can show" in order and "we do not own" in order and "only places that can be drawn" in CW.as_painted(TL.TELL)


# ------------------------------------------------------------------ 7 the cast sheet of fewer than four
def cast(n):
    four = [dict(PEOPLE[k % 2], name=f"P{k}", feels="eager") for k in range(n)]
    return FP.order(FP.cast_sheets(four)[0])


def test_the_extra_half_side_views_are_named_as_the_exception():
    order = cast(2)
    assert "seen from the front in each person's first picture; the exception is field 3 and 4" in order
    assert "exception is field 4," in cast(3) and "exception" not in cast(4)
    small("cast", order)


# ------------------------------------------------------------------ 8 a short take's direction
def test_a_short_takes_direction_is_whole_words_that_stand_alone():
    assert B.brief("confident, dry, full of wonder") == "[confident dry]"
    assert B.brief("awed confident, light, gently amused") == "[awed confident light]"
    assert B.brief("sure of every word") == "[sure]" and B.brief("confident, bright, energetic") == "[confident bright energetic]" and B.brief("") == ""
    for kind, mark in TK.MARKS.items():
        said = B.mark(["dread"], kind, short=True)[1:-1]
        assert "dry full" not in said and not said.endswith((" full", " gently", " of")), (kind, said)


# ------------------------------------------------------------------ 9 the judge of silent stills
def stills(painted):
    return CC._still_prompt(dict({"lines": lines(4), "clock": {}}, **({"painted": {}} if painted else {})), 40.0)


def test_the_judge_of_silent_stills_is_not_asked_about_sounds():
    order = stills(True)
    assert not re.search(r"\bsounds?\b", order.split("THE LINE SPOKEN")[0], re.I)
    assert "ONE painted film" in order and "drawn comic" not in order and "drawn comic" not in CC._eye(order)
    small("stills", CC._eye(order) + order)
    old = stills(False)
    assert "ONE drawn comic film" in old and "drawn comic" in CC._eye(old)


def test_every_closer_question_of_a_painted_film_says_painted():
    for q in (CC.WATCH_Q, CC.SURE_Q, CC.SURE_WATCH_Q):
        assert "drawn comic" in q and "drawn comic" not in CC._named(q, True) and "painted film" in CC._named(q, True) and CC._named(q, False) == q


def test_a_grave_fault_is_looked_at_once_more_in_the_films_own_words(monkeypatch):
    told = []
    monkeypatch.setattr(CC, "_second_look", lambda *a: told.append(a[-1]) or True)
    wrong = sorted(CC.GRAVE_WRONG)[0]
    for painted in (True, False):
        got = CC.confirmed("film.mp4", [{"wrong": wrong, "second": 3}], "K61", None, painted)
        assert len(got) == 1 and got[0]["sure"] is True
    assert told == [True, False]


def test_a_short_is_one_deed_with_its_own_end():
    from whatifs import scenecut as SC
    assert "one strong deed anybody understands without the film, with its own end" in SC.LOOK_SYS


# ------------------------------------------------------------------ 12 the music's list of parts
def music(total=600.0):
    paper = {"theme": "", "instruments": ["piano"], "pace": "moving", "opening": "", "open": False,
             "stretches": [[float(a), float(a + 60), "tense", "full", "fast"] for a in range(0, 600, 60)]}
    return MM._words(paper, "a drama", 1, 2, 200.0, total, {"at": 560.0, "quiet": 2, "great": False}, 300.0)


def test_no_part_of_the_music_begins_after_the_piece_ends():
    order = music()
    assert "Length: 5:00." in order
    for a, b in re.findall(r"^(\d+:\d\d) to (\d+:\d\d):", order, re.M):
        s = lambda t: int(t.split(":")[0]) * 60 + int(t.split(":")[1])
        assert s(a) < 300 and s(b) <= 300, (a, b)
    assert "At about" not in order and "one great moment" not in order
    small("music", order)


def test_a_deed_says_who_stays_as_he_is():
    from whatifs import flowplan as FP
    text = open(FP.__file__, encoding="utf-8").read()
    assert text.count("takes it in his own way, others keep standing") == 1

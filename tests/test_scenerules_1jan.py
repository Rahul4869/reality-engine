"""THE VIEWERS' RULES ON A FILM'S SCENES (1 Jan 2027; whatifs/scenerules.py): checked by code before a picture is bought. No key, no network; every scene and everybody in it is invented."""
import copy, json

import pytest

from tests.test_flowplan_30dec import LINES, answer, film
from whatifs import comicwrite as CW, flowplan as FP, paintbuy as PB, paintfilm as PF, paintpage as PG, scenerules as SR, supervisor as SUP


@pytest.fixture(autouse=True)
def rules(setting): setting("SCENE_RULES_ON", "TRUE")


PEOPLE = [{"name": "Lena", "called": "the tall woman in the green coat", "look": "thirty, black braid", "clothes": "a green coat"},
          {"name": "Kid", "called": "the small boy in the grey cap", "look": "eight", "clothes": "a grey coat", "child": True},
          {"name": "Rook", "called": "the old man with the lantern", "look": "seventy", "clothes": "a brown coat"}]
SAYS = ["The bridge sways in the storm tonight.", "Lena cuts the last rope with one blow.", "The boy holds his breath and waits.", "Then out of the fog steps Rook himself.",
        "He had once built this very bridge.", "He knew where every plank would break.", "Now he lifts his light above them.", "And the whole bridge falls behind them."]
SHED = "a rope bridge over a dark gorge at night, wet planks near, a far cliff"


def story(change=None, says=SAYS, secs=4.0, rows=None):
    """({"people", "scenes"}, the paper's rows, the clock): one scene a line, each word half a second."""
    words, spans, S_ = [], [], []
    for k, t in enumerate(says):
        w = t.split(); spans.append({"first": len(words), "last": len(words) + len(w) - 1}); words += [{"w": x, "t0": round(k * secs + i * .5, 3), "t1": round(k * secs + i * .5 + .5, 3)} for i, x in enumerate(w)]
        S_.append({"n": k + 1, "lines": [k + 1], "t0": k * secs, "t1": (k + 1) * secs, "secs": secs, "place": SHED, "who": ["Lena", "Kid"], "view": "whole bodies, from the left side",
                   "first": f"The tall woman in the green coat leans on the rail. The planks bend, picture {k + 1}.", "goes": [{"at": 0.0, "does": f"The planks swing hard to one side, picture {k + 1}."}], "hits": [{"t": k * secs + 1.0, "what": "wood_crack"}]})
        S_[-1].update(copy.deepcopy((change or {}).get(k + 1, {})))
    return {"people": copy.deepcopy(PEOPLE), "scenes": S_}, [{**{"say": t}, **((rows or {}).get(k + 1) or {})} for k, t in enumerate(says)], {"words": words, "lines": spans}


def settled(facts=None, turns=(), greatest=(), **k):
    made, rows, clock = story(**k); out, notes = SR.settle(made, SR.read({"facts": facts or {}, "turns": list(turns), "greatest": list(greatest)}), rows, clock)
    return {s["n"]: s for s in out["scenes"]}, notes


# ------------------------------------------------------------------ 1. each deed that is told is painted
@pytest.mark.parametrize("fact, asked", [({"deed": "cuts the last rope", "thing": "the rope", "seen": False}, True), ({"deed": "cuts the last rope", "thing": "the rope", "seen": True}, True),      # said to be seen, but nothing in it is a rope
                                         ({"deed": "cuts the last rope", "thing": "the planks", "seen": True}, False), ({"deed": "burns the old boat", "thing": "the boat", "seen": False}, False)])      # words that nobody speaks there
def test_a_deed_the_voice_tells_is_asked_for_in_its_picture_before_it_is_bought(fact, asked):
    S_, notes = settled({"2": fact}); s = S_[2]
    assert s["first"].startswith("This picture tells exactly this: cuts the last rope; the rope is large and clear in it. ") is asked and bool([n for n, _t in notes if n == 2]) is asked
    assert ("It is seen that this happens: cuts the last rope." in s["goes"][-1]["does"]) is (asked and not fact["seen"]) and s.get("own", False) is (fact["deed"] == "cuts the last rope")


def test_names_in_a_told_deed_become_the_words_that_point_them_out():
    S_, _n = settled({"2": {"deed": "Lena cuts the last rope", "thing": "rope"}}); assert "tells exactly this: the tall woman in the green coat cuts the last rope" in S_[2]["first"]


def test_where_not_every_scene_can_be_painted_those_with_a_deed_keep_theirs():
    deeds = range(6, 17, 2); says = SAYS * 2; made, rows, clock = story(says=says); out, _n = SR.settle(made, SR.read({"facts": {str(n): {"deed": says[n - 1].rstrip("."), "seen": True} for n in deeds}}), rows, clock)
    got = [s["n"] for s in FP.painted_ones(out["scenes"], 12)]; assert set(deeds) <= set(got) and len(got) == 12 and not set(deeds) <= {s["n"] for s in FP.painted_ones(made["scenes"], 12)}


# ------------------------------------------------------------------ 2. nothing is seen before the word that reveals it
FOG = {3: {"who": ["Kid", "Rook"], "first": "The small boy in the grey cap grips the rail. Behind him the old man with the lantern waits in the fog.", "goes": [{"at": 0.0, "does": "The small boy turns his head slowly."}, {"at": 2.0, "does": "The old man with the lantern lifts his arm."}]},
       4: {"who": ["Lena", "Rook"], "first": "The old man with the lantern stands on the last plank."}}


def test_who_comes_as_a_surprise_is_in_no_earlier_picture_and_the_cut_falls_on_the_word():
    S_, notes = settled(turns=[{"n": 4, "on": "out", "hides": "Rook"}], change=FOG)
    assert S_[3]["who"] == ["Kid"] and "lantern" not in S_[3]["first"] and "small boy" in S_[3]["first"] and [g["does"] for g in S_[3]["goes"]] == ["The small boy turns his head slowly."]
    assert (S_[3]["t1"], S_[4]["t0"], S_[3]["secs"], S_[4]["secs"]) == (12.5, 12.5, 4.5, 3.5) and S_[4]["who"] == ["Lena", "Rook"] and S_[3]["lines"] == [3, 4] and {3, 4} <= {n for n, _t in notes}
    assert S_[4]["hits"] == [{"t": 13.0, "what": "wood_crack"}]      # a sound stays on its second


def test_a_cut_that_would_make_a_scene_too_short_stays_and_whoever_was_seen_long_before_was_never_hidden():
    S_, notes = settled(turns=[{"n": 4, "on": "Rook", "hides": "Rook"}], change=FOG); assert S_[4]["t0"] == 12.0 and any("cannot fall" in t for _n, t in notes) and S_[3]["who"] == ["Kid"]      # its word is second 2.5 of 4: 1.5 would be left
    S_, notes = settled(turns=[{"n": 7, "on": "lifts", "hides": "Rook"}], change={**FOG, 5: FOG[4], 6: FOG[4], 7: FOG[4]}); assert not notes and S_[3]["who"] == ["Kid", "Rook"]


def test_a_picture_that_is_nothing_without_what_it_hides_stays_and_is_named():
    S_, notes = settled(turns=[{"n": 4, "on": "out", "hides": "the old man with the lantern"}], change={**FOG, 3: {**FOG[3], "first": "The old man with the lantern waits in the fog."}})
    assert S_[3]["first"] == "The old man with the lantern waits in the fog." and any(n == 3 and "cannot be told without it" in t for n, t in notes)


# ------------------------------------------------------------------ 3. the three greatest moments
def test_each_greatest_moment_has_a_near_picture_of_its_own():
    S_, notes = settled(greatest=[2, 6, 8], change={6: {"view": "close, from the front"}}, rows={8: {"climax": True}})
    assert all(S_[n]["own"] == "great" for n in (2, 6, 8)) and S_[3]["view"] == "from the knees up, close, from the left side" and S_[2]["view"] == "whole bodies, from the left side"      # its size stays, the scene beside it comes near
    assert S_[5]["view"] == "whole bodies, from the left side" and S_[7]["view"].startswith("from the knees up, close") and [n for n, _t in notes] == [3, 7]


def test_without_any_facts_the_papers_own_heights_are_looked_after():
    made, rows, clock = story(rows={5: {"strike": True}, 8: {"climax": True}}); out, notes = SR.settle(made, None, rows, clock); S_ = {s["n"]: s for s in out["scenes"]}
    assert S_[5]["own"] == S_[8]["own"] == "great" and S_[6]["view"].startswith("from the knees up") and len(notes) == 2


# ------------------------------------------------------------------ 4. what the voice explains is shown
def test_what_the_voice_explains_is_shown_by_the_picture_in_which_it_happened():
    was = {"first": "The planks of the bridge are laid one by one by the tall woman in the green coat.", "who": ["Lena"], "goes": [{"at": 0.0, "does": "She lays a plank."}, {"at": 2.0, "does": "It clicks into place."}]}
    S_, notes = settled({"5": {"tells": 1}, "6": {"tells": 1}}, change={1: was, 5: {"who": ["Rook"]}}, secs=12.0)      # 2 Jan 2027: half a minute and more after it was seen
    assert S_[5]["like"] == 1 and S_[5]["first"] == was["first"] and S_[5]["who"] == ["Lena"] and S_[5]["goes"] == was["goes"] and S_[5]["hits"] == [] and "like" not in S_[6] and [n for n, _t in notes] == [5]      # one picture is not seen twice in a row
    flow = {"people": PEOPLE, "scenes": [S_[n] for n in sorted(S_)]}; own = FP.painted_ones(flow["scenes"], 99); assert 5 not in [s["n"] for s in own] and len(own) == 7      # and it costs no painting
    shot = FP.shots(flow, {FP.field(s["n"]): {"pic": f"{s['n']}.png", "face": [.3, .4]} for s in own})[4]; assert shot["layers"][0]["place"] == FP.field(1) and shot["flow"]["lent"] == 1 and shot["flow"]["closer"]


def test_no_painting_comes_back_within_half_a_minute_and_an_explaining_line_keeps_its_own():
    S_, _n = settled({"5": {"tells": 1}, "6": {"tells": 1}}); assert not any("like" in s for s in S_.values()), "seen twelve seconds ago"
    assert S_[5]["own"] and S_[6]["own"] and not S_[7].get("own"); flow = [S_[n] for n in sorted(S_)]; kept = [s["n"] for s in FP.painted_ones(flow, 7)]; assert {5, 6} <= set(kept) and len(kept) == 7      # the saved paintings come from where one picture may stand
    says = SAYS + ["He had once built this very bridge.", "He knew where every plank would break.", "The fog comes back over the gorge.", "He had once built this very bridge.", "He knew where every plank would break."]
    facts = {"5": {"tells": 1}, "6": {"tells": 0}, "9": {"tells": 1}, "10": {"tells": 0}, "12": {"tells": 1}, "13": {"tells": 0}}; S_, _n = settled(facts, says=says, secs=9.0)
    assert [n for n in S_ if S_[n].get("like")] == [9], "27 s after it: no; 63 s after it: yes; 18 s after it was seen again: no"


def test_the_painting_that_is_saved_first_is_never_one_whose_scene_then_jumps_back_to_a_picture_just_seen():
    scenes = [{"n": k + 1, "t0": 60 + k * 6.0, "t1": 66 + k * 6.0, "secs": 6.0, "lines": [k + 1], "place": pl} for k, pl in enumerate(["hall", "yard", "road", "sea", "hill", "shop", "hall", "lake", "den", "lake"])]
    assert [s["n"] for s in FP.painted_ones(scenes, 9)] == [1, 2, 3, 4, 5, 6, 8, 9, 10] and len(FP.painted_ones(scenes, 7)) == 7, "the hall was seen half a minute ago, the lake a moment ago; the money still rules"


@pytest.mark.parametrize("facts, greatest", [({"5": {"tells": 1}}, []), ({"5": {"tells": 1, "seen": True}, "6": {"tells": 0, "seen": True}}, []), ({"5": {"tells": 1}, "6": {"tells": 0}}, [1]), ({"5": {"tells": 7}, "6": {"tells": 5}}, [])])
def test_one_short_scene_a_shown_memory_a_greatest_moment_and_what_comes_later_are_left_alone(facts, greatest):
    S_, _notes = settled(facts, greatest=greatest, change={1: {"view": "close"}}); assert not any("like" in s for s in S_.values())


# ------------------------------------------------------------------ 5. the state of things
def test_hour_danger_and_a_held_thing_never_jump_back_without_a_word_for_it():
    facts = {"2": {"hour": "night", "danger": 3, "holds": {"Lena": "the knife"}}, "3": {"hour": "day", "danger": 1}, "4": {"hour": "night", "danger": 3, "holds": {"Lena": "a knife"}}}
    bright = {3: {"place": "a rope bridge over a dark gorge at night, wet planks near, a far cliff Now: noon, the sun out", "first": "At noon the tall woman in the green coat leans on the rail."}}
    S_, notes = settled(facts, change=bright); s = S_[3]
    assert s["place"].endswith("Now: night, the sun out") and "noon" not in s["first"] and "those of the scene before: night." in s["first"] and "as large and as near as in the scene before" in s["first"] and len(notes) == 2      # "the" knife and "a" knife: two words for it, nothing is said
    facts["4"]["holds"] = {"Lena": "the knife"}; S_, notes = settled(facts, change=bright); assert "The tall woman in the green coat still holds the knife." in S_[3]["first"] and len(notes) == 3
    facts["3"]["why"] = "holds his breath"; S_, notes = settled(facts, change=bright); assert not notes and "At noon" in S_[3]["first"]      # the story gives its reason
    facts["3"]["why"] = "the sun rose"; assert settled(facts, change=bright)[1]      # words nobody speaks are no reason
    assert not settled(facts, change={**bright, 3: {**bright[3], "place": "a sunny field far away"}})[1]      # another place has its own hour


def test_an_answer_that_is_not_written_as_asked_changes_nothing():
    for bad in (None, [], {"facts": [1], "turns": "x", "greatest": 4}, {"facts": {"2": {"deed": 5, "danger": 9, "hour": "tea", "tells": "a", "holds": [1]}, "x": {}}, "turns": [{"n": "z"}], "greatest": [True, "q", 77]}):
        made, rows, clock = story(); out, notes = SR.settle(made, SR.read(bad), rows, clock); assert out == made and not notes


# ------------------------------------------------------------------ in the film's own road
FACTS = {"facts": {"1": {"deed": "zzz"}}, "turns": [], "greatest": [2]}


def test_the_supervisor_gives_the_facts_and_the_painter_gets_the_mended_scenes(tmp_path, monkeypatch, setting):
    setting("SCRIPT_SUPERVISOR_ON", "TRUE"); asked = []
    def ask(role, prompt, step="", system="", **k):
        if role != SUP.ROLE: return answer(prompt)
        asked.append(system); rows = [json.loads(x) for x in prompt.splitlines() if x.startswith('{"n"')]; w = rows[1]["words"].split()
        return {"greatest": [2], "deeds": [1, 2], "mends": [{"n": 2, "deed": " ".join(w[:3]), "thing": "the brass bell"}], "seen": [1, rows[-1]["n"]]}
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); painted = PF.prepare(p, script, v, wd)["painted"]
    s = painted["flow"]["scenes"][1]; assert len(asked) == 1 and asked[0].startswith(SUP.ORDER) and '"deed"' in asked[0] and painted["flow"]["rules"] and s["own"] == "great" and s["first"].startswith("This picture tells exactly this: ")
    pages = [b["text"] for b in bought if "_flow_0" in b["file"]]; assert sum("the brass bell is large and clear in it" in t for t in pages) == 1 and all(SR.APART.strip() in t for t in pages)
    assert painted["supervisor"]["facts"]["greatest"] == [2] and painted["supervisor"]["facts"]["told"] == [1, 2] and painted["flow"]["scenes"][0]["own"] is True and painted["supervisor"]["unread"] == []


def test_a_film_begun_before_keeps_the_order_its_paintings_were_bought_by(setting):
    made, _r, _c = story(); sheets = FP.scene_sheets(made["scenes"], made["people"]); SR.apart(sheets, made); assert "apart" not in sheets[0] and SR.APART not in FP.order(sheets[0])
    SR.apart(sheets, {**made, "rules": True}); assert SR.APART in FP.order(sheets[0])
    setting("SCENE_RULES_ON", "FALSE"); assert SUP.order() == SUP.ORDER


def test_each_of_six_pictures_keeps_the_words_it_had_among_four():
    made, _r, _c = story(change={n: {"first": "The planks bend and creak under them. " * 18} for n in range(1, 9)}); long = lambda pages: min(len(x) for x in FP.order(FP.scene_sheets(made["scenes"][:sum(pages)], made["people"], pages=pages)[0]).splitlines() if x.startswith("field "))
    assert long([6]) >= long([4]) > 700


# ------------------------------------------------------------------ the look at every painting
def look_of(kinds, n=4): return lambda system, prompt, images, **k: {"ok": True, "fault": "", "faces": [[[.5, .4]]] * n, "wrong": [False] * n, "deed": [True] * n, "missing": [""] * n, "misread": kinds}


@pytest.mark.parametrize("kinds, wrong, said", [(["", "faces", "", ""], None, []), (["", "body", "", ""], None, [1]), (["child", "", "", "hand"], [0], [0, 3]), (["", "", "", "none"], None, []), (["child"], None, [])])
# K83 (1 Jan 2027, his item 1931): two faces that nearly touch buy no second painting
def test_what_a_viewer_would_misread_is_named_and_a_child_at_a_grown_ups_face_never_stays(tmp_path, kinds, wrong, said):
    from PIL import Image
    files = [str(tmp_path / f"{k}.png") for k in range(4)]; [Image.new("RGB", (32, 18)).save(f) for f in files]
    made, _r, _c = story(); sheet = FP.scene_sheets(made["scenes"][:4], made["people"])[0]; ok, fault = PB._check_moment(files, sheet, look_of(kinds), "E1")
    assert ok is True and sheet.get("_wrong") == wrong and [i for i, _w in sheet.get("_deed") or []] == said and (("arm's length" in fault) is bool(wrong))


def test_the_question_is_part_of_the_one_look_and_of_no_look_at_the_people(tmp_path, setting):
    from PIL import Image
    seen = []; files = [str(tmp_path / f"{k}.png") for k in range(4)]; [Image.new("RGB", (32, 18)).save(f) for f in files]; made, _r, _c = story(); look = lambda s, prompt, i, **k: seen.append(prompt) or look_of([""] * 4)(s, prompt, i)
    wide = FP.scene_sheets(made["scenes"][:4], made["people"])[0]; tall = FP.scene_sheets(made["scenes"][:4], made["people"], tall=True)[0]; cast = dict(wide, flow="cast")
    for sh in (wide, tall, cast): PB._check_moment(files, dict(sh), look, "E1")
    setting("SCENE_RULES_ON", "FALSE"); PB._check_moment(files, dict(wide), look, "E1"); assert ["misread" in x for x in seen] == [True, True, False, False]


def test_a_misread_picture_goes_to_the_films_one_mending_page(tmp_path, monkeypatch, setting):
    setting("PAINT_MEND_PAGE", "TRUE"); monkeypatch.setattr(FP, "strongest", lambda scenes: [])      # no second pose among the fields: both faults fall on scenes of their own
    def eye(prompt):
        n = prompt.count("field_") or 4; import re
        n = int(m[1]) if (m := re.search(r"The (\d+) (?:pictures|fields) are the fields", prompt)) else 4; first = not eye.done; eye.done = eye.done or "misread" in prompt
        return look_of(["child", "hand", *[""] * (n - 2)] if first and "misread" in prompt else [""] * n, n)("", prompt, [])
    eye.done = False; p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, **k: answer(prompt), looks=eye); painted = PF.prepare(p, script, v, wd)["painted"]
    page = next(s for s in painted["sheets"] if s.get("mends")); again = [f["again"] for f in page["fields"] if not f["name"].endswith("_b")]
    assert painted["mended"] == 2 and "arm's length" in again[0] and "up to the shoulder" in again[1] and "arm's length" not in again[1] and [f.get("stands", False) for f in page["fields"]][:2] == [False, True]


def test_a_fault_of_our_own_in_the_rules_never_stops_a_film_and_no_word_of_the_story_is_in_the_public_log(monkeypatch, capsys):
    made, rows, clock = story(); facts = SR.read({"facts": {"2": {"deed": "cuts the last rope", "thing": "the rope"}}}); got = SR.checked({"id": "F1"}, made, facts, rows, clock); out = capsys.readouterr().out
    assert got["rules"] and got["scenes"][1]["first"].startswith("This picture tells") and "1 of its 8 scenes" in out and "rope" not in out
    monkeypatch.setattr(SR, "settle", lambda *a: 1 / 0); assert SR.checked({"id": "F1"}, made, facts, rows, clock) == {**made, "rules": True}


def test_the_findings_of_the_longest_film_fit_into_the_sum_the_reading_may_cost(setting):
    [setting(k, "TRUE") for k in ("SCRIPT_SUPERVISOR_ON", "PAINTED_ON", "PAINT_FLOW_ON", "PAINT_ALIVE_ON")]; prompt = "x" * 150 * 600      # a hundred and fifty scenes of six hundred letters: room is asked for what is wrong in them, no longer for a line on each
    assert SUP.answer_room(SUP.order(), prompt, 150) >= 4000 and SUP.usual_inr() <= 16.0 < SUP.most_inr() == 19.0      # with the reader of his changes (mend 7) and the prices of January 2027


def test_the_film_says_before_painting_how_many_lines_have_a_picture_of_their_own():
    S_ = [{"n": k + 1, "t0": k * 5.0, "t1": k * 5.0 + 5, "secs": 5.0, "lines": ls, "place": pl, "who": w} for k, (ls, pl, w) in enumerate([([1], "hall", ["Lena"]), ([2, 3], "hall", ["Lena"]), ([4], "yard", []), ([5], "hall", ["Kid"]), ([6], "sea", [])])]
    assert FP.counted(S_, [S_[0], S_[1], S_[2], S_[4]]) == {"lines": 6, "own": 3, "shared": 2, "lent": 1, "back": 1, "empty": 1}      # the hall comes back after the yard at once; a second empty place within the minute

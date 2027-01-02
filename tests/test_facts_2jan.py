"""2 January 2027, his 2001 to 2004: nothing in a film may contradict itself, and what happens is seen whole. The ten faults of the desk's own 31-second scene, each caught by code before a picture is paid, or impossible by the order."""
import copy
import pytest
from whatifs import acting as AC, filmfacts as F, flowplan as FP

MAN, EDDIE, SNIPER = ({"name": "Jack", "called": "the man in the dark coat", "look": "thirty, black hair", "clothes": "a dark coat", "sex": "he"},
                      {"name": "Eddie", "called": "the man in orange", "look": "forty, brown hair", "clothes": "an orange jacket", "sex": "he"},
                      {"name": "Sniper", "called": "the man with the rifle", "look": "old, white hair", "clothes": "a grey coat", "sex": "he"})
STREET = {"is": "a very wide snowy square between two rows of houses", "size": "a hundred yards from kerb to kerb", "left": "the near kerb with a low wall", "right": "the far kerb with a low wall", "far": "a house of four floors", "hour": "morning", "weather": "snow"}


@pytest.fixture
def told(monkeypatch):
    """-> find(scene, scene, ...): what does not fit together; "says" = the words spoken over a scene."""
    monkeypatch.setattr(FP, "said", lambda s, rows, clock: [(w, k * .3) for k, w in enumerate(s.get("says", "").split())])
    def find(*some, kinds=None, whole=False):
        scenes = [scene(k, x) for k, x in enumerate(some, 1)]; made = {"people": [MAN, EDDIE, SNIPER], "scenes": scenes}; find.made = made
        return [(n, k, t) for n, k, t in F.findings(made, [], {}) if not kinds or k in kinds]
    return find


def scene(n, x):
    x = copy.deepcopy(x); names = {p["name"].casefold(): [p["name"]] for p in (MAN, EDDIE, SNIPER)}; who = x.get("who", ["Jack"])
    return {"n": n, "t0": 5.0 * n - 5, "t1": 5.0 * n, "secs": 5.0, "lines": [n], "place": "the frozen square", "view": "whole bodies", "first": "He crouches there.", "goes": [{"at": 0.0, "does": "He breathes."}], "who": who,
            **{k: v for k, v in x.items() if k not in F.KEYS}, **F.read(x, who, names)}


def at(spot, body="standing", hands="", to=""): return [spot, body, hands, to]


def test_1_that_morning_has_no_evening_windows(told):
    a = {"facts": STREET, "says": "I brought him over ninety-nine times that morning", "first": "He stands before the houses, their windows lit in the evening.", "at": {"Jack": at("middle")}}
    assert "evening" in told(a, kinds=["hour"])[0][2] and not told({**a, "first": "He stands before the houses in pale light."}, kinds=["hour"])
    F.settled(told.made, [], {}); assert "no evening glow and no lit windows" in told.made["scenes"][0]["place_said"]


def test_2_a_hundred_yards_are_no_narrow_street(told):
    says = "A hundred yards from kerb to kerb and all of it ice"; assert told({"facts": {**STREET, "is": "a narrow street", "size": ""}, "says": says}, kinds=["size"]) and told({"facts": {**STREET, "size": "wide"}, "says": says}, kinds=["size"])
    assert not told({"facts": STREET, "says": says}, kinds=["size"])


def test_3_nobody_stands_somewhere_else_in_the_next_picture(told):
    a, b = {"facts": STREET, "at": {"Jack": at("middle")}}, {"at": {"Jack": at("near left")}}
    x, = told(a, b); assert x[0] == 2 and x[1] == "spot" and "middle when scene 1 ends and near left here" in x[2]
    assert not told({**a, "moves": {"Jack": ["near left", "standing"]}}, b) and not told(a, {}) and told.made["scenes"][1]["at"]["Jack"]["spot"] == "middle"      # not said = where he was
    told(a, b); s = F.settled(told.made, [], {})["scenes"][1]; assert s.get("cam") != "near" and s["at"]["Jack"]["spot"] == "middle" and not F.neighbours(told.made["scenes"], told.made["people"], {})      # the words do not say left: he stands where he was, and the picture stays whole
    told({**a, "cam": "from the left side"}, {"at": {"Jack": at("middle")}, "cam": "from the right side"}); assert F.settled(told.made, [], {})["scenes"][1]["cam"] == "from the front"
    told(a, {**b, "first": "He stands by the left wall."}); made = F.settled(told.made, [], {}); s = made["scenes"][1]; assert s["cam"] == "near" and s["view"] == F.NEAR_VIEW and s["at"]["Jack"]["spot"] == "middle" and not F.neighbours(made["scenes"], made["people"], {})


def test_4_what_he_sits_on_is_painted_in_the_place_never_round_him(told, monkeypatch):
    told({"facts": STREET, "who": ["Eddie"], "at": {"Eddie": at("right", "leaning", "", "Jack")}}); s = told.made["scenes"][0]
    assert "what carries that body there belongs to the place and is painted, empty" in F.shot_words(s, told.made["people"], ["Eddie"])
    sheet = {"how": "strong", "goes": "stays", "beats": ["He leans", "He lifts his arm"], "wears": "an orange jacket", "person": EDDIE, "flow": "act"}
    for short in (False, True): assert "no ground, no snow, no wall, no furniture under or behind" in AC._own_order(sheet, short)


def test_5_whoever_is_hit_falls_away_from_the_shot(told):
    a = {"facts": STREET, "who": ["Jack", "Sniper"], "at": {"Jack": at("middle", "running"), "Sniper": at("far middle")}, "from": ["Sniper", "Jack"], "first": "He is hit and falls.", "moves": {"Jack": ["far middle", "lying"]}}
    assert "falls TOWARDS there" in told(a, kinds=["aim"])[0][2] and not told({**a, "moves": {"Jack": ["near middle", "lying"]}}, kinds=["aim"])
    told({k: v for k, v in a.items() if k != "moves"}); assert "is hit and falls towards us" in F.shot_words(told.made["scenes"][0], told.made["people"])


def test_6_third_floor_second_window_from_the_left(told):
    a = {"facts": STREET, "says": "on the third floor in the second window from the left", "who": ["Sniper"], "first": "He waits at the top window on the left."}
    got = told(a, {"who": ["Sniper"], "first": "He aims from the first window."}, kinds=["floor"]); assert {n for n, _k, _t in got} == {1, 2} and "second window" in got[0][2] + got[1][2]      # and also in every later picture of the place
    assert not told({**a, "first": "On the third floor he waits in the second window from the left."}, kinds=["floor"])


def test_7_far_away_he_has_the_same_hair(told):
    assert "white hair" in told({"facts": STREET, "who": ["Sniper"], "first": "Far off a man with dark hair waits."}, kinds=["hair"])[0][2]
    told({"facts": STREET, "who": ["Sniper"], "cam": "from the front", "at": {"Sniper": at("far left")}}); assert "also so small with the same white hair" in F.shot_words(told.made["scenes"][0], told.made["people"]) and 'stands in "who" too' in F.say()


def test_8_six_men_are_six_and_nobody_is_there_twice(told):
    a = {"facts": STREET, "says": "You were behind the kerb with six men"}; assert told(a, kinds=["count"]) and told({**a, "first": "He crouches beside five men."}, kinds=["count"]) and not told({**a, "first": "He crouches, beside him six men."}, kinds=["count"])
    F.settled(told.made, [], {}); assert "six men are exactly six men, each another person, nobody painted twice" in F.shot_words(told.made["scenes"][0], told.made["people"])


def test_9_whoever_is_shot_is_seen_to_be_shot(told):
    hit = {"facts": STREET, "says": "and then he was shot", "first": "He kneels in the snow.", "event": {"name": "Jack is shot", "shows": ["moment", "effect"], "cause": "a rifle from the far end"}}
    got = told(hit, kinds=["event", "force"]); assert any("reaction" in t for _n, _k, t in got) and any("no mark on the cloth, no jerk and no pain, nobody goes down" in t for _n, _k, t in got)
    assert told({"says": "and then he was shot"}, kinds=["event"])      # told, and nowhere an event
    good = {**hit, "first": "He is thrown forward, mouth open in pain, a dark red patch on the back of his coat.", "goes": [{"at": 0.0, "does": "He goes down and lies still."}], "event": {"name": "Jack is shot", "shows": ["moment", "effect", "reaction"], "cause": "a rifle from the far end", "stays": "a dark red patch on the back of his coat"}}
    assert not told(good, {}, kinds=["event", "force"]); later = F.shot_words(told.made["scenes"][1], told.made["people"]); assert "the man in the dark coat still has: a dark red patch on the back of his coat" in later and F.BLOOD in later
    assert told({"says": "he slapped him", "first": "He lies still, unconscious.", "event": {"name": "the slap", "shows": ["moment", "effect", "reaction"], "cause": "a slap"}}, kinds=["force"])


def test_10_he_got_up_again_is_seen_dead_and_then_unhurt(told):
    says = "and ninety-nine times you got up again"; got = told({"says": says, "first": "He gets to his feet."}, kinds=["wonder"]); assert "nobody lies there dead" in got[0][2] and "nobody is seen unhurt" in got[0][2]
    assert not told({"first": "He lies dead in the snow."}, {"says": says, "first": "He stands there again, unhurt."}, kinds=["wonder"])
    w = lambda *q: {"event": {"name": "wonder", "shows": list(q)}}; assert "the empty place" in told(w("happens"), w("impossible"), kinds=["wonder"])[0][2] and not told(w("happens"), w("empty"), w("impossible"), kinds=["wonder"])
    late = [{}] * 6 + [w("happens"), w("empty"), w("impossible")]; assert "first thirty seconds" in told(*late, kinds=["wonder"])[0][2] and "no scene is marked as the wonder" in told(*[{}] * 8, kinds=["wonder"])[0][2]


def test_the_rest_that_may_not_jump(told):
    a = {"facts": STREET, "at": {"Jack": at("left", "sitting", "a bag in the left hand")}, "cam": "from the left side"}
    kinds = [k for _n, k, _t in told(a, {"at": {"Jack": at("left", "standing", "a rope in both hands")}, "cam": "from the right side", "hour": "night", "weather": "rain"})]; assert {"body", "hands", "cam", "hour"} <= set(kinds)
    assert not told(a, {"place": "a kitchen", "at": {"Jack": at("right")}}) and told({"says": "a red door", "first": "He stands before a green door."}, kinds=["colour"]) and told({"says": "he looked to the left"}, kinds=["side"]) and not told({"says": "only one man was left and he was right"}, kinds=["side"])


def test_the_first_picture_of_a_place_is_painted_first_and_goes_with_the_others(told, monkeypatch):
    monkeypatch.setattr(AC, "on", lambda: True); cells = [{"facts": STREET, "at": {"Jack": at("middle")}}] + [{}] * 5 + [{"place": "a kitchen"}]; told(*cells); made = F.settled(told.made, [], {}); S = F.first_whole(made["scenes"])
    a, b = FP.scene_sheets(S, made["people"], pages=[4, 4]); assert a["whole"] == [1] and not a.get("seen_whole") and b["seen_whole"][0][0] == "flow_s001" and a["places"][0][1] == b["places"][0][1]
    text = FP.order(b, [{"flow": "places", "at": [1, 2]}]); assert "THE WHOLE PLACE of field 1 and 2" in text and "a hundred yards from kerb to kerb" in text and "in the middle of the picture" in text and "shows it WHOLE" in FP.order(a)


def test_without_our_acting_nothing_is_asked_or_said(told, monkeypatch):
    monkeypatch.setattr(AC, "on", lambda: False); s = [scene(k, {"at": {}}) for k in (1, 2)]; assert F.first_whole(s) == s and "anchor" not in s[1] and not FP.scene_sheets(s, [MAN], pages=[4])[0].get("places")


# ------------------------------------------------------------------ the finished film
def test_the_one_viewer_is_asked_it_and_what_he_names_is_shown_near_once_and_free(monkeypatch):
    from whatifs import comiccheck as CC, eyemend as EYE, paintfilm as PF
    monkeypatch.setattr(AC, "on", lambda: True); q = CC.viewer_question(who="A man of 30."); assert F.UNFIT_Q in q and '"unfit": [{"second"' in q
    monkeypatch.setattr(CC, "viewer_inr", lambda s: 0.0); monkeypatch.setattr("whatifs.governor.production_room_inr", lambda *a: 99.0); monkeypatch.setattr("whatifs.setjudge.copy_of", lambda *a: "x")
    said = CC.stranger("x", "F1", 20.0, watch=lambda *a: {"about": "a man", "unfit": [{"second": 7, "what": "he stood in the middle"}, {"second": 99, "what": "no"}, {"what": "no"}], "moments": []}); assert said["unfit"] == [{"second": 7.0, "what": "he stood in the middle"}]
    plan = lambda k: {"w": 64, "h": 36, "layers": [{"pic": f"fields/{k}.png", "flow": f"old{k}"}]}; shot = lambda k: {"n": k + 1, "lines": [k + 1], "layers": [{"place": f"f{k}"}], "flow": {"goes": [], "who": []}}
    script = {"lines": [{}, {}], "painted": {"flow": {"scenes": []}, "shots": [shot(0), shot(1)], "plans": [plan(0), plan(1)]}}; faults = EYE._faults(said, True); assert [m["wrong"] for m in faults] == [EYE.UNFIT] and not EYE._faults(said, False)
    for n, x in {"is_painted": lambda s: True, "shot_times": lambda *a: [(0, 5), (5, 20)], "replan": lambda *a, **k: pytest.fail("nothing is asked")}.items(): monkeypatch.setattr(PF, n, x)
    monkeypatch.setattr("whatifs.comicfilm._keep", lambda p: None); monkeypatch.setattr(CC, "note_misfits", lambda *a: None); p = {"id": "F1", "eye": {"state": "kept"}}; before = copy.deepcopy(script["painted"]["plans"])
    EYE._pictures(p, script, {}, "", faults); now = script["painted"]; assert now["shots"][1]["flow"]["nearer"] and "nearer" not in now["shots"][0]["flow"] and now["plans"][0] == before[0] and now["plans"][1]["layers"][0]["flow"] != before[1]["layers"][0]["flow"] and p["eye"]["near"] == [7.0]
    assert F.near_in(p, script, [1]) == []      # never a second time
    monkeypatch.setattr(AC, "on", lambda: False); assert "unfit" not in CC.viewer_question(who="A man of 30.")


def test_near_is_near_the_head_and_never_outside_the_picture():
    from whatifs import ownmove as OM
    plan = {"heads": [{"who": "a", "at": [.2, .3], "r": .05}, {"who": "b", "at": [.8, .3], "r": .09}], "shots": [{"cam": [[0, .5, .5, 1.0], [4, .5, .5, 1.1]]}]}; OM.nearer(plan)
    for c in plan["shots"][0]["cam"]: e = .5 / c[3]; assert c[3] >= 1.8 and e <= c[1] <= 1 - e and e <= c[2] <= 1 - e and abs(c[1] - .8) < .1 and abs(c[2] - .3) < e


def test_the_words_of_a_picture_and_its_facts_give_a_body_one_posture():
    people = [MAN, EDDIE, SNIPER]; two = [scene(1, {"facts": STREET, "at": {"Jack": at("middle", "lying")}, "first": "Jack lies still."}), scene(2, {"first": "Jack stands again."})]
    got = F.findings({"people": people, "scenes": two}, [], {}); assert [(n, k) for n, k, _t in got] == [(2, "body")] and "standing" in got[0][2]
    fine = [scene(1, {"facts": STREET, "at": {"Jack": at("middle", "kneeling")}, "first": "Jack kneels behind the wall, Eddie lies far off."}), scene(2, {"first": "Jack still kneels."})]
    assert not F.findings({"people": people, "scenes": fine}, [], {})
    made = F.settled({"people": people, "scenes": two}, [], {}); assert made["scenes"][1]["cam"] == "near"
    said = F.shot_words(made["scenes"][1], people); assert "lying" not in said and "standing" not in said


def test_whoever_is_struck_has_the_body_of_the_words_and_his_end_counts():
    s = scene(3, {"who": ["Jack", "Sniper"], "at": {"Jack": at("middle", "running"), "Sniper": at("far left", "kneeling")}, "from": ["Sniper", "Jack"], "first": "Jack is thrown forward in pain, a dark red patch on his back.", "moves": {"Jack": ["near middle", "lying"]},
                  "event": {"name": "Jack is shot", "shows": ["moment", "effect", "reaction"], "cause": "a rifle from the far end", "stays": "a dark red patch on his back"}})
    assert "running" not in F.shot_words(s, [MAN, EDDIE, SNIPER]) and not [x for x in F.findings({"people": [MAN, EDDIE, SNIPER], "scenes": [s]}, [], {}) if x[1] == "force"]


def film_of(*scenes, said=None): return {"people": [MAN, EDDIE, SNIPER], "scenes": [scene(k, x) for k, x in enumerate(scenes, 1)]}


def kinds(made): return [(n, k) for n, k, _t in F.findings(made, [], {})]


def test_what_is_written_once_holds_until_it_changes():
    made = film_of({"facts": STREET, "cam": "from the left side", "at": {"Jack": at("middle", "kneeling", "a rope in both hands", "us")}}, {}, {"cam": "near"}, {})
    assert not [x for x in kinds(made) if x[1] != "angle"]; got = made["scenes"]; assert all(s["at"]["Jack"] == got[0]["at"]["Jack"] for s in got) and [s["cam"] for s in got] == ["from the left side"] * 2 + ["near", "from the left side"]
    assert len(F.say()) < 3900 and "Repeat nothing" in F.say()


def test_a_wide_picture_of_the_place_has_everybody_who_is_there():
    one = {"facts": STREET, "who": ["Jack", "Eddie"], "at": {"Jack": at("middle"), "Eddie": at("right", "lying")}}
    made = film_of(one, {"first": "Jack looks up."}); assert kinds(made) == [(2, "who")]
    s = F.settled(made, [], {})["scenes"][1]; assert s["who"] == ["Jack", "Eddie"] and s["at"]["Eddie"]["body"] == "lying" and "the man in orange: in the right third of the picture, lying" in F.shot_words(s, made["people"]) and not kinds(made)
    assert not kinds(film_of(one, {"cam": "near"})) and not kinds(film_of(one, {"first": "Jack looks after Eddie. Eddie runs away."}))


def test_a_shot_from_outside_is_seen_before_it_strikes():
    hit = {"facts": STREET, "who": ["Jack"], "at": {"Jack": at("middle")}, "first": "Jack is thrown forward in pain, a dark red patch on his coat, goes down and lies still.", "event": {"name": "Jack is shot", "shows": ["moment", "effect", "reaction"], "cause": "a rifle from the far end", "stays": "a dark red patch on his coat"}, "moves": {"Jack": ["middle", "lying"]}}
    made = film_of(hit); assert kinds(made) == [(1, "cause")]; assert any("what strikes is in the picture too" in x for x in F.settled(made, [], {})["scenes"][0]["as_told"])
    assert not kinds(film_of({"facts": STREET, "who": ["Sniper"], "at": {"Sniper": at("far left", "kneeling", "a rifle")}, "first": "The old man fires.", "event": {"name": "Jack is shot", "shows": ["cause"]}, "view": "near, his face"}, {**hit, "place": "the street"}))


def test_what_happens_again_and_again_leaves_its_traces(monkeypatch):
    monkeypatch.setattr(FP, "said", lambda s, rows, clock: [(w, 0) for w in s["says"].split()])
    says = "He was shot there ninety-nine times before"; made = film_of({"facts": STREET, "at": {"Jack": at("middle")}, "says": says}); assert (1, "again") in kinds(made) and any("old traces lie in the same spots" in x for x in F.settled(made, [], {})["scenes"][0]["as_told"])
    assert (1, "again") not in kinds(film_of({"facts": STREET, "at": {"Jack": at("middle")}, "says": says, "first": "He stands among many old dark marks in the snow."}))


def test_the_wonder_is_three_times_the_same_framing_and_he_rises():
    w = lambda *shows: {"name": "the wonder", "shows": list(shows)}
    made = film_of({"facts": STREET, "cam": "from the front", "view": "wide, low", "at": {"Jack": at("middle", "lying")}, "first": "Jack lies there.", "event": w("happens")}, {"who": [], "first": "The empty snow.", "cam": "from above", "event": w("empty")}, {"cam": "from the left side", "view": "whole", "at": {"Jack": at("middle", "standing")}, "first": "Jack is there again.", "event": w("impossible")})
    got = F.settled(made, [], {})["scenes"]; assert {s["cam"] for s in got} == {"from the front"} and {s["view"] for s in got} == {got[0]["view"]} and any("rising into view" in x for x in got[2]["as_told"])


def test_a_thing_the_story_lives_by_is_painted_as_that_thing_and_the_square_as_wide_as_it_is_told(monkeypatch):
    monkeypatch.setattr(FP, "said", lambda s, rows, clock: [(w, 0) for w in s["says"].split()])
    wrong = {**{k: v for k, v in STREET.items() if "kerb" not in v}, "is": "a narrow street behind a stone wall", "size": "", "near": "a stone wall"}; told = ("Behind the kerb he waits . A hundred yards from kerb to kerb", "He steps off the kerb", "He sits on the curb")
    made = film_of(*({"facts": wrong if not k else None, "first": "Jack crouches behind the stone wall.", "at": {"Jack": at("middle", "kneeling")} if not k else None, "says": t} for k, t in enumerate(told)))
    got = F.findings(made, [], {}); assert any(k == "thing" and "no wall" in t and "kerb" in t for _n, k, t in got) and any(k == "size" and "narrow" in t for _n, k, t in got)
    f = F.settled(made, [], {})["scenes"][0]["facts"]; assert "painted as a kerb; there is no wall" in F.place_words(f)
    good = film_of({"facts": {**STREET, "is": "a huge square of ice", "size": "a hundred yards from kerb to kerb", "near": "the kerb with a high ridge of snow"}, "first": "Jack kneels behind the kerb.", "at": {"Jack": at("middle", "kneeling")}, "says": told[0]}); assert not [k for _n, k, _t in F.findings(good, [], {}) if k in ("thing", "size")]


def test_a_kind_without_blood_gets_none_from_the_facts():
    hit = {"facts": STREET, "who": ["Jack"], "at": {"Jack": at("middle")}, "first": "Jack is hit, a dark red patch spreads on his coat, he falls in pain.", "marks": {"Jack": "a dark red patch on his coat"}}
    made = film_of(hit); assert F.bloodless(made, {"tell_kind": "LOVE"}) is made; assert F.BLOOD in F.shot_words(made["scenes"][0], made["people"]); w = F.shot_words(F.bloodless(made)["scenes"][0], made["people"]); assert F.BLOOD not in w and "red" not in w and "a tear in the cloth" in w and "red" not in made["scenes"][0]["first"]


def test_a_third_return_from_the_same_side_in_the_same_pose_is_taken_near():
    made = film_of({"facts": STREET, "cam": "from the front", "view": "wide", "at": {"Jack": at("middle", "sitting")}}, {"place": "another room", "facts": STREET, "at": {"Jack": at("middle")}, "cam": "from above", "view": "wide"}, {"view": "wide"}, {"view": "wide"}, {"view": "wide", "cam": "from the left side"})
    assert [(n, k) for n, k in kinds(made) if k == "angle"] == [(4, "angle")]; s = F.settled(made, [], {})["scenes"]; assert s[3]["cam"] == "near" and s[3]["taken_near"] and s[2]["cam"] == "from the front" and s[4]["cam"] == "from the left side"

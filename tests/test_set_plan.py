"""A SET (23 Dec 2026): one long film and its Shorts planned together: the form, every check of the plan with a planted fault, the two waves, the writer. Offline only; the writer's answers are stood in, nothing is paid."""
import copy, datetime as dt, json, os
import pytest
import time_machine
from whatifs import core, governor as G, models as MDL, publicdoor as DOOR, setfilm as SF, setjudge as SJ, setplan as SPL, storyshort as ST

NOW = dt.datetime(2026, 12, 28, 12, tzinfo=dt.timezone.utc)
WHO = {"id": "MIRA", "who": "the girl", "voice": "SHE", "words": "The girl: seventeen, thin, freckles, short black hair, and a huge yellow raincoat she always wears"}
FIVE = ("invisible", "float", "shoes", "the-powers", "take-back")      # by name: the order of the first list may change, and one of them bears nearly the title of an older story of conftest's
ROOMS = ["kitchen", "station", "harbour", "attic", "bridge", "market", "library", "garden"]
LINES = ["Nobody told me the station clock was mine.", "My brother hides letters under his bed.", "Tonight every window in our street went dark.", "She laughed before I said anything.", "Do not open the blue door.", "I lost my own voice on Tuesday."]
SEEN = ["Mira stares up at a huge station clock, rain on her coat", "A narrow bed, letters spread over the floor, Mira on her knees", "A dark street, one lamp, Mira on a balcony", "An old woman laughs on a bench beside Mira", "A blue door in a long corridor, a hand on its handle", "Mira opens her mouth in a full classroom, all heads turned"]

def _story(i):
    """Short i of the set: a story of the first list with the set's hero in the place of its own, and an opening of its own."""
    st = ST.read(json.loads(ST._file(os.path.join("first", FIVE[i % 5] + ".json")))); st = json.loads(json.dumps(st).replace(f'"{st["figures"][0]["id"]}"', '"MIRA"')); st["figures"][0].update(WHO); st["title"] += "" if i < 5 else " Once More"
    x = st["beats"][0]; x["shots"][0]["start"] = SEEN[i] + ", " + st["plant"]["what"]
    if x["lines"]: x["lines"][0]["say"] = LINES[i]
    else: x["lines"] = [{"who": "NARRATOR", "tone": "calm", "say": LINES[i]}]
    return st

def raw_set(parts=8, beats=5):
    """A whole set as a file holds it: six stories, a long film of 504 s with 40 new pictures, 24 that a Short shows too, 22 clips."""
    six = [_story(i) for i in range(6)]; out, n, back, clips = [], 0, 0, 0
    for k in range(parts):
        bs = []
        for j in range(beats):
            here = ROOMS[k]; shots = []; first = n + 1; a = {"seconds": 4.2, "start": f"Mira in the {here}, a lantern beside her, picture {'abcdefgh'[k] * 3} {'vwxyz'[j] * 3}", "end": f"Mira has turned to the {here} door", "act": "a sound, so she turns her head", "camera": "wide, it moves slowly", "view": ["whole", "left"]}
            if clips < 22: a["clip"] = True; clips += 1
            shots += [a, dict(a, same=first, clip=False, view=["left", "right"])]; n += 3; s, b = back % 6, 2 + back // 6
            if k and back < 24: shots.append(dict(a, clip=False, start=six[s]["beats"][b - 1]["shots"][0]["start"], end=six[s]["beats"][b - 1]["shots"][0]["end"], **{"from": f"{s + 1}.{b}"})); back += 1
            else: shots.append(dict(a, same=first, clip=False, view=["right", "whole"]))
            bs.append({"feeling": "wonder", "place": here, "figures": ["MIRA"], "lines": [{"who": "NARRATOR", "tone": "calm", "say": f"She hears the {here} breathe and waits for it to stop."}], "shots": shots, "sound": {"room": here}, "question": "What is it?", "because": "she heard it", "carry": {}})
        out.append({"name": f"The {here} listens", "eyes": "Mira" if k % 2 else "the old woman", "because": f"because the {ROOMS[k - 1]} fell silent" if k else "", "what": f"She finds the {here}", "left_out": "who was there before", "mood": ST.MOODS[k % 4], "beats": bs})
    out[-1]["beats"][-1]["lines"].append({"who": "NARRATOR", "tone": "warm", "say": "The lantern was your grandfather."}); st = six[0]
    return {"id": "lantern", "title": "The Lantern", "hero": "MIRA", "circle": "Mira, her brother and the old woman who keeps the station", "never": "", "question": {"ask": "Who lights the lantern?", "answer": "Her grandfather is the lantern.", "words": ["lantern", "grandfather"]},
            "figures": [dict(WHO)], "places": [{"id": r, "words": f"a {r} in warm evening light"} for r in ROOMS], "shorts": [{"wave": 1 if i in (1, 2, 4) else 2, "leaves": "who lit the lantern", "story": s} for i, s in enumerate(six)],
            "film": dict({k: st[k] for k in ST.FACT_KEYS}, title="What If A Lantern Knew You", topic_words=["lantern", "knew"], parts=out)}

def outline(raw):
    """The same set as its writer first hands it in: no story and no beat is written yet."""
    raw = copy.deepcopy(raw); raw["film"].update(line="The old woman knows my name.", picture="The old woman lifts a lantern in an empty hall"); raw["shorts"] = [{"wave": s["wave"], "leaves": s["leaves"], "title": s["story"]["title"], "line": LINES[i], "picture": SEEN[i], "about": f"A whole small story, number {i}, and it ends well"} for i, s in enumerate(raw["shorts"])]
    for x in raw["film"]["parts"]: del x["beats"]; x.update(seconds=63, fresh=35)
    raw["film"]["parts"][-1]["what"] += "; the lantern was her grandfather"; return raw

@pytest.fixture(scope="module")
def whole(): return raw_set()
@pytest.fixture
def raw(whole): return copy.deepcopy(whole)
@pytest.fixture(autouse=True)
def _on(setting, monkeypatch): monkeypatch.setattr(SPL, "HERO", "MIRA"); monkeypatch.setattr(SPL, "TRY_FILMS", 0); setting("SET_ON", "TRUE"); setting("STORY_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("SET_COST_MAX_INR", "5000")      # what a film costs is asked in its own test
def codes(p, before=()): return [c for c, _s in SPL.faults(p, before) if c not in SPL.SOFT]


# ------------------------------------------------------------------ the form and its checks
def test_it_ships_off_and_the_place_for_a_written_set_holds_the_first_one():
    assert core.DEFAULTS["SET_ON"][0] == "FALSE" and sorted(x for x in os.listdir(SPL.DOOR) if x.endswith(".json")) == ["set-one.json", "set-two.json"] and os.path.exists(os.path.join(SPL.DOOR, "README.md"))
    assert [core.DEFAULTS[k][0] for k in ("SET_FILM_MIN_S", "SET_FILM_MAX_S", "SET_SHORTS_MIN", "SET_PARTS_MIN", "SET_PICTURES_MOST", "SET_CLIPS_MOST", "SET_COST_MAX_INR", "SET_GO")] == ["490", "720", "5", "5", "85", "22", "976", ""]
    assert core.DEFAULTS["COMPILATION_MIN_S"][0] == "1800" and core.DEFAULTS["COMPILATION_CASES_MIN"][0] == "4"      # the monthly compilation's own cells stay what they were

def test_a_whole_set_and_its_outline_are_read_and_nothing_holds_them(raw):
    p = SPL.read(raw); fs = p["film"]["script"]; assert SPL.broken(SPL.faults(p)) == [] and p["id"] == "set-lantern" and len(ST.shots(fs)) == 120 and len(SPL.drawn(fs)) == 64 and len(SPL.clips(fs)) == 22 and [b["part"] for b in fs["beats"]][::5] == list(range(1, 9))
    q = SPL.read(outline(raw)); assert SPL.broken(SPL.faults(q)) == [] and q["film"]["script"] is None and all(s["story"] is None for s in q["shorts"])

def test_the_shot_list_says_what_is_new_and_where_each_part_begins(raw):
    p = SPL.read(raw); r = SPL.record(p); assert r["chapters"][0] == [0.0, "The kitchen listens"] and len(r["chapters"]) == 8 and r["chapters"][1][0] == pytest.approx(63) and r["shots"][1] == [4.2, 8.4, "", 1] and r["shots"][17][2] == "1.2"
    assert SJ.share_new(r["shots"], 504) == pytest.approx(96 / 120, abs=0.01); assert SPL.record(p, made={2, 3, 4, 5, 6})["shots"][17][2] == ""      # Short 1 was never made: what only it would have shown is new

def _shot(raw, k): return [s for x in raw["film"]["parts"] for b in x["beats"] for s in b["shots"]][k - 1]
PLANTS = {
    "length": lambda r: [_shot(r, k).update(seconds=3.0) for k in range(1, 121)],
    "shorts": lambda r: r["shorts"].__delitem__(slice(4, 6)),
    "waves": lambda r: [s.update(wave=2) for s in r["shorts"]],
    "because": lambda r: r["film"]["parts"][3].update(because="and then she goes on"),
    "answer": lambda r: r["film"]["parts"][-1]["beats"][-1]["lines"].pop(),
    "alike": lambda r: r["shorts"][2]["story"]["beats"][0]["lines"][0].update(say=LINES[1]),
    "hero": lambda r: r["shorts"].__setitem__(3, dict(r["shorts"][3], story=ST.first_list()[3])),
    "people": lambda r: r["shorts"][3]["story"]["figures"][0].update(words="The girl: twelve, tall, red curls, a green scarf"),
    "story": lambda r: [x.update(seconds=9.0) for b in r["shorts"][3]["story"]["beats"] for x in b["shots"]],      # far over 59.5 seconds: since items 1312 and 1313 a missing plant is a note
    "from": lambda r: _shot(r, 18).update({"from": "1.15"}),
    "new": lambda r: [s.update({"from": "1.2"}) for k in range(1, 121) for s in [_shot(r, k)] if "same" not in s and "from" not in s and k > 30],
    "stale": lambda r: [s.update(same=1, clip=False) for k in range(4, 14) for s in [_shot(r, k)]],
    "stands": lambda r: [_shot(r, k).update(view=["left"]) for k in (2, 3)],
    "clips": lambda r: _shot(r, 118).update(clip=True),
    "film": lambda r: _shot(r, 1).update({"from": "2.1"}),
    "unsafe": lambda r: _shot(r, 5).update(start="Mira holds a gun in the kitchen"),
}
@pytest.mark.parametrize("fault", sorted(PLANTS))
def test_every_planted_fault_of_a_plan_is_caught(raw, fault):
    PLANTS[fault](raw); got = codes(SPL.read(raw)); assert fault in got, got

def _pairs(raw, most=14):
    """The first `most` moments of Shorts in the middle of a part, after the first minute and before the last, each beside another Short's moment."""
    n = 0
    for k in range(1, 121):
        x, t = _shot(raw, k), 4.2 * (k - 1)
        if x.get("from") and n < most and 60 <= t and t + 4.2 <= 444 and 8 <= t % 63 <= 50: s, b = x["from"].split("."); x["beside"] = f"{int(s) % 6 + 1}.{b}"; n += 1
    return n

def test_two_moments_of_the_shorts_side_by_side_cost_no_picture(raw):
    """The desk, 23 Dec: the film keeps to what USD 3.6 of the free machine and Rs 976 carry; what the Shorts own already is shown two at a time before anything else is left out."""
    a = SPL.read(raw); n = _pairs(raw); p = SPL.read(raw); assert n == 14 and codes(p) == [] and len(SPL.drawn(p["film"]["script"])) == len(SPL.drawn(a["film"]["script"])) - 14 and SJ.share_new(SPL.record(p)["shots"], 504) == SJ.share_new(SPL.record(a)["shots"], 504)

@pytest.mark.parametrize("k,how", [(5, {}), (30, {"beside": "2.1"}), (30, {"from": "1.1"}), (30, {"seconds": 7.0}), (47, {}), (117, {}), (30, {"beside": "8.2"}), (31, {})])
def test_where_two_moments_do_not_stand_side_by_side(raw, k, how):
    """Never in the first minute, at a join or in the last minute, never the opening of a Short, never long, never a moment that is not there or a picture that comes back."""
    x = _shot(raw, 30 if k == 31 else k); x.pop("same", None); x.update({"from": "1.3", "beside": "2.4", "clip": False, "start": raw["shorts"][0]["story"]["beats"][2]["shots"][0]["start"]}, **how)
    if k == 31: _shot(raw, 32).update(same=30, clip=False)
    if how.get("beside") == "8.2":
        with pytest.raises(ST.Unread, match="beside"): SPL.read(raw)
    else: assert "beside" in codes(SPL.read(raw))

@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # its rupees are December's: from 1 January 2027 the code counts Google's doubled prices and fewer pictures fit (the sets are a retired road, SET_ON ships FALSE)
def test_todays_prices_refuse_ninety_nine_pictures_and_carry_eighty_five(raw, setting, monkeypatch):
    """The desk's figure: 22 clips at USD 3.6 of the free machine. 25 Dec 2026: the script is priced at the story writer's own model, not the cheaper one, so Rs 976 carries fewer than 85 pictures at 510 s. 30 Dec 2026: a clip's machine seconds as measured on real paintings (cloud_motion.takes_s): 79, before 74."""
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (SET_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    setting("FREE_MOTION_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); setting("SET_COST_MAX_INR", "976"); assert core.DEFAULTS["SET_FILM_USD"][0] == "3.6" and SF.price(99, 22, 510, 178)["inr"] > SF.price(85, 22, 510, 178)["inr"] > 976 >= SF.price(75, 22, 510, 178)["inr"] and SF.room(22, 510) == 79 and int(core.DEFAULTS["SET_PICTURES_MOST"][0]) == 85      # the money, not the 85, holds the pictures now
    for k in range(1, 121):
        x = _shot(raw, k)
        if x.get("same") and not x.get("clip"): x.pop("same"); x.update({"from": "1.2", "start": raw["shorts"][0]["story"]["beats"][1]["shots"][0]["start"]})
    p = SPL.read(raw); assert len(SPL.drawn(p["film"]["script"])) > 99 and "money" in codes(p)      # held, not noted (a script from a file pays no writer, so a few more than 85 fit)

def test_a_set_told_by_one_narrator_about_ten_people_stands_too(raw):
    """A hero who never speaks, one narrator, no other voice, ten people in the set: no check counts voices or people by an older set."""
    raw["figures"][0]["voice"] = ""; raw["figures"] += [{"id": f"OTHER{c}", "who": f"the {w}", "voice": "", "words": f"The {w}: sixty, broad, a red hat"} for c, w in zip("ABCDEFGHI", ("baker", "painter", "postman", "mother", "neighbour", "driver", "nurse", "boss", "guard"))]
    for s in raw["shorts"]:
        s["story"]["figures"][0]["voice"] = ""
        for l in [l for b in s["story"]["beats"] for l in b["lines"]]: l["who"] = "NARRATOR"
    p = SPL.read(raw); assert codes(p) == [] and len(p["figures"]) == 10

def test_the_answer_is_given_in_no_short_and_not_early(raw):
    r = copy.deepcopy(raw); r["shorts"][3]["story"]["beats"][4]["lines"].append({"who": "NARRATOR", "tone": "calm", "say": "Her grandfather is in the lantern."}); assert any("Short 4" in s and "gives away" in s for c, s in SPL.faults(SPL.read(r)) if c == "answer")
    raw["film"]["parts"][2]["beats"][0]["lines"].append({"who": "NARRATOR", "tone": "calm", "say": "Her grandfather is in the lantern."}); assert any("already at" in s for c, s in SPL.faults(SPL.read(raw)) if c == "answer")

def test_the_limits_of_pictures_and_of_money_hold_the_plan(raw, setting):
    p = SPL.read(raw); setting("SET_PICTURES_MOST", "64"); assert codes(p) == []; setting("SET_PICTURES_MOST", "63"); assert codes(p) == ["pictures"] and f"at most {min(63, SPL.RECIPE[0])} pictures in all" in SPL._fill(SPL.FORM); setting("SET_PICTURES_MOST", "85")      # Job 61: the writer is told the cell or the one recipe, the smaller      # new ones and those that a Short shows too, together
    setting("SET_COST_MAX_INR", "300"); said = [s for c, s in SPL.faults(p) if c == "money"]; assert len(said) == 1 and "Rs 300 is the most" in said[0] and f"at most {SF.room(22, 504)} pictures" in said[0]

@pytest.mark.parametrize("how,say", [(lambda r: _shot(r, 2).update(back=True, same=3), "same"), (lambda r: _shot(r, 119).update(back=True, same=118), "backwards"), (lambda r: _shot(r, 18).update({"from": "9.2"}), "from"), (lambda r: _shot(r, 2).update(view=["up"]), "view"),
                                     (lambda r: r.update(hero="NOBODY"), "hero"), (lambda r: r["film"]["parts"][2].pop("beats"), "beats"), (lambda r: r["shorts"][1].pop("leaves"), "leaves")])
def test_a_form_that_is_not_kept_is_refused_with_its_place(raw, how, say):
    how(raw)
    with pytest.raises(ST.Unread, match=say): SPL.read(raw)


# ------------------------------------------------------------------ the memory
def test_a_set_comes_back_from_its_rows_as_it_was(raw):
    p = SPL.read(raw); SPL.keep(p); assert SPL.current() == dict(p, over=""); SPL.keep(p); assert len(ST.rows(SPL.KIND)) == 1 and len(ST.rows(SPL.SHORT)) == 6 and len(ST.rows(SPL.PART)) == 8 and ST.rows() == []      # and no story of it is taken for one that was told
    assert max(len(r["json"]) for r in core.store().rows("Stories")) < 48000; SPL.end(p, "none: test"); assert SPL.current() is None and SPL.sets()[0]["over"] == "none: test"


# ------------------------------------------------------------------ the two waves
def _short(sid, **kw): core.store().append("Specials", [dict({"id": sid, "kind": "short", "status": "POSTED", "made": core.iso(), "sha": "x", "file": f"drive:{sid}.mp4", "yt_id": "y" + sid}, **kw)])
def _hand_out(i, **kw):
    """The story road asks for its next story and makes a Short of it."""
    st, _notes = SPL.next_story(f"SH{i}"); ST.keep(st, f"SH{i}"); _short(f"SH{i}", **kw); return st

def test_the_first_wave_goes_out_and_the_second_waits_for_a_word(raw, setting, monkeypatch):
    from whatifs import notify as NT
    told = []; monkeypatch.setattr(NT, "send", lambda k, t, **kw: told.append(k)); p = SPL.read(raw); SPL.keep(p); got = [_hand_out(i) for i in range(3)]
    assert [s["set_n"] for s in got] == [2, 3, 5] and all(s["set"] == "set-lantern" for s in got) and ST.set_of("SH1") == "set-lantern" and ST.set_waits("SH1") and SPL.next_story("SH9") is None and told == []      # the numbers are not in
    core.store().append("Ladder", [{"id": f"SH{i}", "v48": v} for i, v in enumerate((1200, 40, 900))]); assert SPL.next_story("SH9") is None and told == []      # nobody is asked
    setting("SET_GO", "set-other, set-lantern"); assert [_hand_out(i)["set_n"] for i in (3, 4, 5)] == [1, 4, 6] and SPL.next_story("SH9") is None

def test_a_set_may_be_made_in_another_order_than_its_numbers(raw):
    """The first set is numbered by the days of its week and made in another order; the long film names the numbers."""
    for s, turn in zip(raw["shorts"], (3, 2, 6, 5, 1, 4)): s.update(wave=1, turn=turn)
    SPL.keep(SPL.read(raw)); assert [_hand_out(i)["set_n"] for i in range(6)] == [5, 2, 1, 6, 4, 3]

def test_the_rule_lets_a_set_go_on(raw, monkeypatch):
    p = SPL.read(raw); SPL.keep(p); [_hand_out(i) for i in range(3)]; core.store().append("Ladder", [{"id": f"SH{i}", "v48": 5000} for i in range(3)]); seen = []
    monkeypatch.setattr(SPL, "rule", lambda v: (seen.append(v) or True, "they passed")); assert SPL.next_story("SH9")[0]["set_n"] == 1 and seen == [{"SH0": 5000, "SH1": 5000, "SH2": 5000}]

def test_a_short_that_fails_is_made_again_then_replaced_then_done_without(raw, monkeypatch):
    p = SPL.read(raw); SPL.keep(p); asked = []; other = _story(1); other["title"] = "What If The Moon Owed You Money"; other["beats"][0]["lines"][0]["say"] = "Somebody left a ladder against the moon."; other["beats"][0]["shots"][0]["start"] = "A ladder leans on the moon, " + other["plant"]["what"]
    monkeypatch.setattr(ST, "write", lambda ep, order, now: asked.append(order["say"]) or (ST.read(other), []))
    a, b = (_hand_out(i, made="", status="FAILED (x)") for i in (0, 1)); assert a["title"] == b["title"] and asked == [] and [x["from"] for x in ST.shots(p["film"]["script"])].count("2.2") == 1
    c = _hand_out(2, made="", status="FAILED (x)"); left = [x["from"] for x in ST.shots(SPL.current()["film"]["script"])]; assert not [f for f in left if f.startswith("2.")] and [f for f in left if f.startswith("3.")]      # what the lost story would have shown is new now
    assert c["title"] == other["title"] and len(asked) == 1 and "could not be made" in asked[0] and c["id"].endswith("-2b") and "grandfather" in asked[0]
    d = _hand_out(3, made="", status="FAILED (x)"); assert d["title"] == other["title"] and len(asked) == 1; q = SPL.current(); assert SPL.standing(q)[2] == ("lost", "") and _hand_out(4)["set_n"] == 3

def test_a_story_that_gives_the_answer_away_is_not_made(raw, monkeypatch):
    r = outline(raw); p = SPL.read(r); SPL.keep(p); bad = _story(1); bad["beats"][3]["lines"].append({"who": "NARRATOR", "tone": "calm", "say": "Her grandfather is the lantern."}); monkeypatch.setattr(ST, "write", lambda *a: (ST.read(bad), []))
    with pytest.raises(ST.Held, match="gives away the answer"): SPL.next_story("SH1")
    assert SPL.current()["shorts"][1]["tries"] == 1 and SPL.current()["shorts"][1]["story"] is None

def test_the_story_road_takes_the_sets_short_and_only_with_the_cell_on(raw, setting):
    """R9: with SET_ON off, a set on its rows changes nothing: the road tells its first list as before. A winner's order goes before a set."""
    SPL.keep(SPL.read(raw)); setting("SET_ON", "FALSE"); a = ST.story("SHa"); assert a["title"] == ST.first_list()[0]["title"] and "set" not in a["story"] and ST.set_of("SHa") == ""
    setting("SET_ON", "TRUE"); b = ST.story("SHb"); assert b["story"]["set_n"] == 2 and b["title"] == raw["shorts"][1]["story"]["title"] and ST.set_of("SHb") == "set-lantern"


# ------------------------------------------------------------------ the writer
def _answers(monkeypatch, *said):
    asked, left = [], list(said); monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **kw: asked.append((role, system, prompt)) or copy.deepcopy(left.pop(0))); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); return asked

def test_the_writer_plans_all_seven_at_once_with_the_limits_before_it(raw, monkeypatch, setting):
    good = outline(raw); bad = copy.deepcopy(good); bad["film"]["parts"][-1]["what"] = "She goes home"; setting("SET_COST_MAX_INR", "976"); asked = _answers(monkeypatch, bad, good); p = SPL.plan("SF1"); assert p["id"] == "set-lantern" and SPL.current()["id"] == p["id"] and len(asked) == 2
    role, system, prompt = asked[0]; assert role == "story_writer" and f"has at most {min(22, SPL.RECIPE[1])} clips" in system and f"at most {min(SPL.RECIPE[0], SF.room(min(22, SPL.RECIPE[1]), 530))} pictures in all" in system and "@@" not in system and "500 to 560 seconds" in system and ST.book() in system
    assert "does not answer its question" in asked[1][2] and "REWRITE IT ONCE" in asked[1][2] and SPL.plan.__doc__

def test_two_bad_plans_or_no_money_make_no_set(raw, monkeypatch):
    monkeypatch.setattr(ST, "first_list", list); bad = outline(raw); bad["shorts"][0]["about"] = "The lantern is her grandfather"; asked = _answers(monkeypatch, bad, "nonsense"); assert SPL.plan("SF1", NOW) is None and ST.rows(SPL.KIND) == [] and len(asked) == 2 and not SPL.may_plan(NOW + dt.timedelta(hours=23)) and SPL.may_plan(NOW + dt.timedelta(hours=25)) and SF.due(NOW) == ""      # a bad plan is paid for: once a day
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "the month is full")); assert SPL.plan("SF1") is None and len(asked) == 2

def test_the_topic_gate_is_asked_for_all_seven_before_any_story_is_written(raw, monkeypatch, tmp_path):
    from whatifs import topicgate as TPG
    good = outline(raw); poor = copy.deepcopy(good); poor["shorts"][2]["title"] = "What If Nothing Happened"; seen = []; monkeypatch.setattr(TPG, "judge", lambda t, *a, **k: seen.append(t) or (("fail", "so what?") if "Nothing" in t else ("pass", "")))
    asked = _answers(monkeypatch, poor, good); assert SPL.plan("SF1", NOW)["id"] == "set-lantern" and "Short 3: the topic gate says no to 'What If Nothing Happened' (so what?)" in asked[1][2] and len(seen) == 14 and good["film"]["title"] in seen
    monkeypatch.setattr(SPL, "DOOR", str(tmp_path)); f = copy.deepcopy(raw); f.update(id="by-hand"); f["film"]["title"] = "What If Nothing Happened"; monkeypatch.setattr(SPL, "sets", lambda: []); (tmp_path / "a.json").write_text(json.dumps(f)); assert SPL.from_file()["id"] == "set-by-hand" and SPL.plan("SF2", NOW) is None and SPL.from_file() is None and len(asked) == 2      # a file is refused once, by name; it does not start a job every two hours

def test_a_set_from_a_file_goes_through_the_same_checks_and_is_taken_once(raw, monkeypatch, tmp_path):
    monkeypatch.setattr(SPL, "DOOR", str(tmp_path)); asked = _answers(monkeypatch); bad = copy.deepcopy(raw); bad.update(id="broken"); bad["film"]["parts"][-1]["beats"][-1]["lines"].pop()
    (tmp_path / "a.json").write_text(json.dumps(bad)); (tmp_path / "b.json").write_text("{"); (tmp_path / "c.json").write_text(json.dumps(raw)); assert SPL.plan("SF1")["id"] == "set-lantern" and asked == [] and SPL.current()["film"]["script"]["beats"]; assert SPL.from_file() is None

def test_the_long_film_is_written_in_three_calls_and_only_a_faulty_part_once_more(raw, monkeypatch):
    monkeypatch.setattr(SPL, "RECIPE", (64, 22))      # Job 61: this test's film is older than the one recipe (45 and 12): its own size stands for it here
    raw["film"]["parts"][3]["beats"][0]["lines"][0]["say"] += " Subscribe, if you want to know."      # ... and a written film asks the viewer for one thing, once, a third to a half in
    r = outline(raw); r["shorts"] = copy.deepcopy(raw["shorts"]); p = SPL.read(r); p["film"]["tries"] = 0; SPL.keep(p); parts = [{"beats": x["beats"]} for x in raw["film"]["parts"]]; poor = copy.deepcopy(parts[3:6]); poor[1]["beats"][1]["shots"][0]["start"] = "Mira holds a gun"; poor[1]["beats"][1]["shots"][1].update(view=["left"]); poor[1]["beats"][1]["shots"][2] = dict(poor[1]["beats"][1]["shots"][1], view=["left"])
    asked = _answers(monkeypatch, {"parts": parts[:3]}, {"parts": poor}, {"parts": parts[6:]}, *[{"parts": x} for x in (parts[:3], parts[3:6], parts[6:])]); assert SPL.write_film(p, "SF1") and len(asked) in (4, 6)
    assert "WRITE parts 4 to 6 of 8" in asked[1][2] and "Your first shot is shot 46" in asked[1][2] and "SHORT 6, its beats" in asked[0][2] and "@@" not in asked[0][1] and '"from": "3.7"' in asked[0][1] and SPL.current()["film"]["script"] == SPL.read(raw)["film"]["script"]

def test_a_long_film_that_stays_faulty_is_not_kept(raw, monkeypatch):
    r = outline(raw); r["shorts"] = copy.deepcopy(raw["shorts"]); p = SPL.read(r); p["film"]["tries"] = 0; SPL.keep(p); _answers(monkeypatch, *["nonsense"] * 6); assert SPL.write_film(p, "SF1") is False and SPL.current()["film"]["script"] is None and SPL.current()["film"]["tries"] == 1

def test_a_picture_like_an_earlier_one_is_counted_through_the_whole_long_film():
    """25 Dec 2026: it was counted inside a block of 16 beats and never past 99, so a late shot could not be drawn from an earlier one."""
    import copy, os
    raw = json.load(open(os.path.join(SPL.DOOR, "set-two.json"), encoding="utf-8")); flat = lambda r: [x for part in r["film"]["parts"] for b in part["beats"] for x in b["shots"]]; own = [n for n, x in enumerate(flat(raw), 1) if not x.get("same") and not x.get("back") and not x.get("beside")]
    def read(late, early): r = copy.deepcopy(raw); flat(r)[late - 1]["like"] = early; return ST.like(SPL.read(r)["film"]["script"], late)
    assert own[-1] > 100; mid = next(n for n in own if n > 60)
    for late, early in ((own[2], own[0]), (mid, own[own.index(mid) - 1]), (own[-1], own[-2])): assert read(late, early) == early
    for late, early in ((own[-1], own[-1]), (own[5], own[9])):
        with pytest.raises(ST.Unread, match="like"): read(late, early)

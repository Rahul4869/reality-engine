"""FORM E "THE COUNTED EVENT" (22 Dec 2026, DUET/REPORT_FORM2.md), task 1: the second kind of Short is DATA with cells of its own, ships at 0, and its writer is told in plain
words everything its checks ask. Each rule is proven both ways. T1 is the design's own first topic, written out as the writer hands it in."""
import copy, json
import pytest
from whatifs import core, formats as FMT, looks as LK, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

T1 = {"title": "What If Yellowstone Erupted 300 Miles From You?", "subject": "Yellowstone",
      "place": "an empty street 300 miles away, seen over its rooftops, in clear daylight",
      "beats": [
          {"role": "event", "line": "If Yellowstone erupts 300 miles from you, you watch it for 23 minutes before you hear it.",
           "picture": "a flat-topped grey ash column over the far rooftops", "move": "the grey column climbs and spreads at its top", "count": "SOUND ARRIVES IN 23:28"},
          {"role": "arrival", "line": "The sound has set off at 767 miles an hour, one slow ring over the land.",
           "picture": "from high above the same land, one bright ring crossing it toward the street", "move": "the ring keeps widening over the land", "count": "SOUND ARRIVES IN 22:50", "label": "767 MPH"},
          {"role": "arrival", "line": "But the ground gets here first: the street shakes under you while the sky is still silent.",
           "picture": "the same street, dust jumping off the road", "move": "dust jumps from the shaking road", "count": "SOUND ARRIVES IN 22:08", "label": "THE GROUND SHAKES FIRST", "surprise": 1},
          {"role": "arrival", "line": "Above the rooftops the top of the column spreads until it covers half the sky.",
           "picture": "the same street, the flat cloud over half the sky", "move": "the cloud keeps spreading across the sky", "count": "SOUND ARRIVES IN 12:00", "label": "HALF THE SKY"},
          {"role": "arrival", "line": "Then the sound lands, one single bang, and every window on the street breaks at once.",
           "picture": "the same street, glass bursting out of the windows", "move": "glass flies out of the windows", "count": "SOUND ARRIVES IN 0:20", "count_to": "SOUND ARRIVES IN 0:00"},
          {"role": "arrival", "line": "What comes next is slower: the ash, and behind it the sun goes brown.",
           "picture": "the same street, a brown sun behind the ash cloud", "move": "the ash cloud slides over the sun", "count": "ASH ARRIVES IN 6 H", "label": "THE SUN GOES BROWN"},
          {"role": "arrival", "line": "Ash is not soft: it is ground glass, and a hand of it breaks a roof.",
           "picture": "the same street, a roof sagging under grey ash", "move": "the loaded roof sinks and gives way", "count": "ASH ARRIVES IN 2 H", "label": "A ROOF COMES DOWN", "surprise": 2},
          {"role": "ending", "line": "By noon your street is grey and dark as evening, and you are still 300 miles away.",
           "picture": "the same street under grey ash, dark as dusk", "move": "grey ash keeps falling on the street", "count": "ASH ARRIVES IN 1 H", "count_to": "ASH ARRIVES IN 0 H"}]}


def t1(**beat):
    """T1 again, with fields of one beat changed: t1(i=2, label="") - None takes a field out."""
    sc = copy.deepcopy(T1); i = beat.pop("i", 0)
    for k, v in beat.items():
        if v is None: sc["beats"][i].pop(k, None)
        else: sc["beats"][i][k] = v
    return sc


# ------------------------------------------------------------------ the row and its cells
def test_e_is_a_form_with_its_own_cells_and_ships_off(setting):
    e = FMT.SHORTS["E"]
    assert e["camera"] == "scenes" and e["status"] == "on" and e["figure"] is False and e["scenes"] == (7, 9) and e["surprises"] == 2 and e["caption_words"] == 3
    assert e["fits"] == ("F09_space", "F06_nature", "F03_scale") and all(f in __import__("whatifs.data", fromlist=["x"]).FAMILIES for f in e["fits"])
    assert not FMT.pace("E")                                                                                      # none of form D's shot gates: two of the five models are one take
    assert (core.DEFAULTS["SHORT_SHARE_E"][0], core.DEFAULTS["SHORT_MIN_S_E"][0], core.DEFAULTS["SHORT_MAX_S_E"][0]) == ("0", "36", "50")
    assert FMT.scenes_cells("E") == (0, 36.0, 50.0) and FMT.short_len("E") == (36.0, 50.0) and "E" not in FMT.short_shares()      # ships OFF
    setting("SHORT_SHARE_E", "20"); assert FMT.short_shares().get("E") == 20
    setting("SHORT_MIN_S_D", "10"); setting("SHORT_MAX_S_A", "99"); assert FMT.scenes_cells("E")[1:] == (36.0, 50.0)              # its OWN cells, by name


def test_e_is_never_drawn_while_it_ships_off(setting):
    for k in ("S1", "S2", "S3", "A", "B", "C"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_D", "100")
    assert {FMT.short_pick(f"SH20261226{i:04d}", ["D"] * (i % 11)) for i in range(40)} == {"D"}
    setting("SHORT_SHARE_E", "50"); assert "E" in {FMT.short_pick(f"SH20261226{i:04d}", ["D"] * 10) for i in range(5)}      # ... and can be, once a share or the turn asks it


def test_e_is_written_in_the_words_its_length_holds():
    assert FMT.word_band("E") == (108, 130)                                                  # 36 s at 3.0 words a second to 50 s at 2.6: inside its seconds at every pace of the design
    assert FMT.word_band("E", 2.0) == (108, 130)                                             # ... whatever the guide's own cell says


# ------------------------------------------------------------------ the order says what the checks ask
def test_the_order_says_everything_the_checks_ask_in_plain_words():
    b = FMT.short_brief("E", "if_event")
    for said in ('FORMAT E "THE COUNTED EVENT"', "7 to 9 SCENES", "(1) event", "(2) arrival", "(3) ending", "nobody in any of them", "never the calm before", "at least 40 percent of the frame",
                 '"count"', '"count_to"', "never back", "the same number twice", "at least 3 scenes", "at most 5 words", '"surprise": 1', '"surprise": 2', "at most 17 words", "3.6 seconds", "6.5 seconds",
                 "36 to 50 seconds", "about 108 to 130 words", "never a question", '"place"', "goes on from", "THE EXPLAINING PICTURE", "at most 60 characters", "expert word", "never an ask"):
        assert said in b, said
    j = b.split("JSON only:")[1]
    for k in ("title", "subject", "place", "beats", "role", "line", "picture", "move", "count", "count_to", "label", "surprise"): assert f'"{k}"' in j, k
    assert '"verdict"' not in j and '"promise"' not in j and '"figure"' not in j and '"stake"' not in j            # nothing is asked that the code does itself
    b.encode("ascii")


def test_the_order_asks_nothing_the_five_model_films_break():
    """RIGHT_FIRST_TIME / WINNING_RULES: the weak rules - 'you' in the first four words or in the title, one spoken number, the 3.6 s limit, the word that returns - are not in it."""
    b = FMT.short_brief("E", "if_event")
    for never in ("among its first four words", "THE TITLE speaks to the viewer too", "at most 1 spoken number", "a word of the first sentence returns", "'the man'", "first person", "eye level", "No faces of people",
                  "happens to the VIEWER", "HOOK ARCHETYPE (for the first sentence): if_flip", "STAKE (write", "FIXED BY THE CODE"):
        assert never not in b, never


def test_e_opens_one_way_and_takes_no_slate():
    assert FMT.short_hooks("E") == ("if_event",) and "begin with If" in FMT.SHORT_OPENINGS["if_event"] and "if_event" not in FMT.short_hooks("D")
    assert "E" not in FMT.SLATE_FORMS and FMT.variant_kinds("E", "if_event") == [] and SH.outcome_for("E") == ""


# ------------------------------------------------------------------ the script's checks: T1 as designed passes them all, each fault is named
def test_the_designs_own_first_topic_passes_every_check_of_its_script():
    assert SH.valid(T1, "E") == [] and AB.story_report(T1, "E")["problems"] == [] and SEAT.script_issues(T1, "E") == [], SEAT.script_issues(T1, "E")
    assert FMT.short_kept_report(T1, "E", "if_event")["problems"] == [] and SEAT.plain_report(T1, "E")["problems"] == []


def test_a_counter_that_is_missing_stops_or_turns_back_is_named():
    say = lambda sc: " | ".join(AB.story_report(sc, "E")["problems"])
    assert "scene(s) 4 have no counter" in say(t1(i=3, count=None))
    assert "turns back" in say(t1(i=3, count="SOUND ARRIVES IN 22:30"))
    assert "stands still" in say(t1(i=3, count="SOUND ARRIVES IN 22:08"))
    assert '"count_to"' in say(t1(i=7, count_to=None)) and '"count_to"' in say(t1(i=4, count_to=None))             # what it reads on the last frame, and where the first counter ends
    three = t1(i=6, count="ROOFS LEFT 40"); three["beats"][5]["count_to"] = "ASH ARRIVES IN 2 H"; three["beats"][7]["count"] = "ROOFS LEFT 9"; three["beats"][7]["count_to"] = "ROOFS LEFT 0"
    assert "changes what it counts" in say(three)                                                               # once, never twice
    up = copy.deepcopy(T1)
    for i, b in enumerate(up["beats"]): b["count"] = f"SEA LEVEL +{i * 9} M"; b.pop("count_to", None)
    up["beats"][-1]["count_to"] = "SEA LEVEL +66 M"; assert say(up) == ""                                       # T3's counter: one quantity, up


def test_too_few_headlines_a_long_headline_and_a_long_sentence_are_named():
    few = copy.deepcopy(T1)
    for b in few["beats"][3:]: b.pop("label", None)
    assert "2 headline labels (at least 3 scenes" in " | ".join(AB.story_report(few, "E")["problems"])
    assert "scene(s) 2 have a label of more than 5 words" in " | ".join(AB.story_report(t1(i=1, label="THE SOUND SETS OFF TOWARD YOUR STREET"), "E")["problems"])
    assert "scene(s) 3 have more than 17 words" in " | ".join(AB.story_report(t1(i=2, line=T1["beats"][2]["line"] + " Nobody around you has said one word yet."), "E")["problems"])
    assert "no place" in " | ".join(AB.story_report(dict(T1, place=""), "E")["problems"])


def test_a_number_may_be_spoken_where_it_stands_on_the_screen_and_only_there():
    assert SEAT.plain_report(T1, "E")["numbers"] == 0                                              # 300 and 23 (the question, the counter), 767 and 'half' (their own labels)
    r = SEAT.plain_report(t1(i=3, line="Above 40 rooftops the top of the column spreads for 90 miles, until it covers half the sky."), "E")
    assert r["numbers"] == 2 and any("numbers heard that do not stand on the screen" in p for p in r["problems"]), r
    assert SEAT.plain_report(T1)["numbers"] > 1 and SEAT.plain_report(T1)["problems"]               # every other form as before: each number counts


def test_the_first_sentence_may_end_by_six_and_a_half_seconds_and_no_later():
    units = lambda end: [{"text": T1["beats"][0]["line"], "start": 0.25, "end": end, "words": []}]
    assert SEAT.open_report(T1, units(6.4), None, "E")["problems"] == []
    late = SEAT.open_report(T1, units(6.9), None, "E")["problems"]; assert late and "limit 6.5 s" in late[0]
    assert SEAT.open_report(T1, units(6.4))["problems"]                                            # every other form as before: 12 words, 3.6 s
    long_ = t1(line="If Yellowstone erupts 300 miles from you, you will quietly watch it for 23 whole minutes before you ever hear it."); assert "limit 17" in SEAT.open_report(long_, None, None, "E")["problems"][0]


def test_no_check_of_e_asks_what_its_order_does_not():
    """The last line need not repeat a word of the first, the first need not say 'you', the title need not either: the five models do without."""
    sc = copy.deepcopy(T1); sc["title"] = "What If All the Ice on Earth Melted?"; sc["subject"] = "the ice"; sc["beats"][0]["line"] = "If all the ice on Earth melted, Florida would not flood: it would be gone."
    sc["beats"][-1]["line"] = "What is left is a new coast, far inland, and somebody opens a beach there."
    assert SEAT.script_issues(sc, "E") == [], SEAT.script_issues(sc, "E")


def test_a_counter_may_pass_through_zero_and_is_written_the_way_its_scene_wrote_it():
    r = AB.reading("OUTSIDE +2 C"); assert (r["value"], AB.shown(r, -6), AB.shown(r, 18)) == (2, "-6", "+18")
    assert AB.reading("OUTSIDE -15 C")["value"] == -15 and AB.shown(AB.reading("SOUND ARRIVES IN 23:28"), 61) == "1:01" and AB.shown(AB.reading("17:36:00 TO IMPACT"), 3661) == "1:01:01" and AB.shown(AB.reading("05:00:00 TO IMPACT"), 3661) == "01:01:01"
    assert AB.shown(AB.reading("4,000 KM AWAY"), 12345) == "12,345" and AB.shown(AB.reading("GROWS 1.5 M"), 2) == "2.0" and AB.reading("NO NUMBER") is None
    sc = {"beats": [{"count": "OUTSIDE +2 C"}, {"count": "OUTSIDE -6 C", "count_to": "OUTSIDE -15 C"}]}; run, bad = AB.counter(sc)
    assert bad == [] and [(s["from"]["value"], s["to"]["value"]) for s in run] == [(2, -6), (-6, -15)]


@pytest.mark.parametrize("before", ["", "E: If a giant moon fell into the sea, the water would leave your beach first."])
@pytest.mark.parametrize("premise", ["What if the Moon left tonight?", "What if a storm moved in?", "What if rain fell upward?", "What if your battery never ran out?"])
def test_the_offline_writer_passes_the_seat_of_form_e(premise, before):
    from whatifs import fakes as FK
    sc = json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: E\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))
    assert SH.valid(sc, "E") == [] and SEAT.script_issues(sc, "E") == [] and AB.story_report(sc, "E")["problems"] == [], (SH.valid(sc, "E"), SEAT.script_issues(sc, "E"))
    assert all(LK.move_of(b) for b in sc["beats"]), "every scene's move is one its clip is asked with"


def test_every_door_before_the_voice_reads_the_forms_own_first_sentence_limit(monkeypatch):
    """The free checks before the voice and the re-try of the opening line measure form E's first sentence with form E's two limits, never with form D's (3.6 s, 12 words)."""
    from whatifs import shorthook as SK_H, shorts2 as SH
    assert [w for c, w in SK_H.free_text(T1, "E", "SHE1") if c == "short_open"] == [] and [w for c, w in SK_H.free_text(T1, "D", "SHE1") if c == "short_open"]
    asked = []; real = SEAT.open_report
    monkeypatch.setattr(SEAT, "open_report", lambda sc, units=None, plan=None, fmt="": asked.append(fmt) or real(sc, units, plan, fmt))
    g = {"ok": False, "failed": [("short_open", "late")]}; SH._OPEN_RETRIED.discard("SHE2")
    SH._open_retry_once(T1, {"timeline": {"units": [{"text": T1["beats"][0]["line"], "start": 0.2, "end": 5.4}]}, "seconds": 44}, {"shots": [], "seconds": 44}, g, "SHE2", "E", "", [], "", {}, False, 1)
    assert asked == ["E"] and "SHE2" not in SH._OPEN_RETRIED                                                     # 5.4 s is inside form E's 6.5 s: nothing is shortened, nothing is paid

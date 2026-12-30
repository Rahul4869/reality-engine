"""v12 V2b - inside the format: the voice speaks to YOU now (counted sentence by sentence), the camera path (one place per act, eye level, one direction
of travel, judged on the render's record), the ending that is the format's own, a name chip only for a drawn character, F3 "The walk". Every rule is
proven both ways, one fault at a time; the real voice job and whole productions are run, so an unwired call is seen."""
import json, os, re, shutil
import pytest
from whatifs import core, contract as CON, formats as FMT, voice as VO, enforce as EN, fakes as FK, episode as EP, reactions as RX
from whatifs.org import inside as IN, audience as AUD, registry as REG, levers as LV, rnd as RND

OWN_IDS = ("EP209908010900", "EP209908080900", "EP209908150900", "EP209908220900", "EP209908290900", "EP209909050900", "EP209909120900")      # the whole productions of this file: ids no other test file uses (a test proves it)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ctx(text, fmt="F1"): return {"room": {"script": {"script": text}}, "d": {"format": fmt}}

# the passages of the design memo (3.1), line by line, and the figures measured with the repo's own sentence cut (the record carries them)
GOOD1 = ["[DIRECTOR] Your coffee lifts out of the cup.", "[DIRECTOR] You watch it hang there, a brown ball the size of a plum.", "[DIRECTOR] You poke it and it wobbles.",
         "[SKEPTIC] Okay, I am not cleaning that up.", "[DIRECTOR] You don't have to, because nothing in your kitchen falls any more.",
         "[DIRECTOR] You let go of the spoon and it stays where your hand left it.", "[DIRECTOR] You push off the counter by accident and your feet leave the floor.",
         "[DIRECTOR] The ceiling arrives slowly.", "[DIRECTOR] You put a hand up and stop yourself against the lamp.", "[SKEPTIC] So my whole flat is a fish tank now?",
         "[DIRECTOR] Your whole street is."]
GOOD2 = GOOD1 + ["[DIRECTOR] Gravity is the pull between any two things that have mass.", "[DIRECTOR] It is weak, and it never switches off.",
                 "[DIRECTOR] Today it has switched off.", "[DIRECTOR] Nobody knows for how long."]
GOOD2_5 = GOOD2 + ["[DIRECTOR] The last time anything like it was measured was never."]
BAD1 = ["Gravity is one of the four fundamental forces.", "It was described by Newton and later by Einstein.", "Every object with mass attracts every other object.",
        "The force gets weaker with distance.", "Astronauts in orbit are not weightless because gravity is absent.", "They are falling around the Earth all the time.",
        "Without gravity the atmosphere would drift into space.", "Nothing on the ground would stay there."]
GOOD_TRIAL = ["[DIRECTOR] You wake up and your pillow is on the ceiling.", "[DIRECTOR] You reach for it, and your arm keeps rising.",
              "[SKEPTIC] Preposterous! Gravity does not take mornings off.", "[JUDGE] Sit down, Doctor. The court has seen your pillow.",
              "[DIRECTOR] Exhibit A: every cup in your kitchen, floating at eye height.", "[WITNESS] The record shows it began at six this morning.",
              "[SKEPTIC] Then I shall prove it with Prototype No. 41.", "[SKEPTIC] Observe. I release the apple, and it falls like any apple.",
              "[DIRECTOR] It is not falling, Doctor. You are holding the string.", "[JUDGE] Mm. You at home, look at your own hands right now.",
              "[JUDGE] If they stay where you leave them, this case is yours.", "[DIRECTOR] By noon your street is full of people tied to lamp posts.",
              "[WITNESS] Nobody on record has ever needed a rope to stay home.", "[JUDGE] Here's what's true: you would last one day without the pull of the ground."]
def J(lines): return "\n".join(lines)
def no_foil(lines): return [l for l in lines if not l.startswith("[SKEPTIC]")]

@pytest.fixture
def inside(setting):
    setting("INSIDE_ON", "TRUE"); setting("VIEWER_SEAT_ON", "TRUE")
    yield
    FMT.use("")

# ------------------------------------------------------------------ 1. the beat of a line, and a unit that knows it
def test_a_heading_gives_its_own_number_or_counts_on_and_lines_before_any_heading_are_beat_0():
    text = "[DIRECTOR] Before.\n## BEAT 4\n[DIRECTOR] Four.\n\n## Notes for the editor\n[SKEPTIC] Still four.\n## beat\n[DIRECTOR] Five.\n## BEAT 9\n[DIRECTOR] Nine."
    clean, beats = IN.line_beats(text)
    assert clean == "[DIRECTOR] Before.\n[DIRECTOR] Four.\n\n[SKEPTIC] Still four.\n[DIRECTOR] Five.\n[DIRECTOR] Nine." and beats == [0, 4, 4, 4, 5, 9]      # the number written in it wins; '## Notes' is never spoken and is no beat
    c2, marks, b2 = EP._strip_beats(text); assert c2 == clean and b2 == beats and marks == [1, 2, 3, 4]                 # the episode's own strip gives the same clean text and the same beats
    assert IN.line_beats("## BEAT\n[DIRECTOR] One.\n## BEAT\n[DIRECTOR] Two.")[1] == [1, 2]                              # headings without a number count from 1

def test_a_unit_knows_the_beat_of_its_line_and_the_timeline_carries_it(tmp_path):
    from tools.rehearsal import ToneVoice
    text = "## BEAT 1\n[DIRECTOR] One. Still one.\n[SKEPTIC] Also one?\n## BEAT 2\n[DIRECTOR] Two [SKEPTIC] and a second speaker on the same line.\n## BEAT 3\n[DIRECTOR] Three."
    clean, beats = IN.line_beats(text)
    us = VO.parse_script(clean, line_beats=beats); assert [u.beat for u in us] == [1, 1, 1, 2, 2, 3] and not any("BEAT" in u.text for u in us)      # a heading is never spoken
    assert {u.beat for u in VO.parse_script(clean)} == {0} and {u.beat for u in VO.parse_script(clean, line_beats=[1])} == {0, 1}      # no list, or a list too short: beat 0
    r = VO.narrate(clean, VO.Blend("T", {"af_heart": 1.0}), str(tmp_path / "v"), seed="t", backend=ToneVoice(), line_beats=beats)
    tl = json.load(open(r.timeline_path)); assert [u["beat"] for u in tl["units"]] == [1, 1, 1, 2, 2, 3]

def test_the_reaction_tags_and_the_breathing_pauses_keep_the_beat(setting):
    setting("VIEWER_SEAT_ON", "TRUE")
    text = "## BEAT 2\n" + "\n".join(f"[DIRECTOR] [reveal] Line {k} brings a big number like {k}00." if k % 2 == 0 else "[SKEPTIC] Whoa, no way." for k in range(40))
    clean, beats = IN.line_beats(text); us = VO.parse_script(clean, line_beats=beats)
    assert {u.beat for u in RX.ensure_units(us)} == {2} and any(u.tag in ("wow", "gasp") for u in us)                  # tags changed in place, beats kept
    assert {u.beat for u in AUD.breathe(us)} == {2} and any(u.gap_before > 0 for u in us)                              # pauses placed in place, beats kept

# ------------------------------------------------------------------ 2. the measure: the passages of the memo and their measured figures
def test_the_six_passages_and_f3s_two_give_exactly_the_figures_of_the_record(inside):
    for name, lines, fmt, ins, n, share, run in (("GOOD-1", GOOD1, "F1", 10, 11, 90.9, 1), ("GOOD-2", GOOD2, "F1", 10, 15, 66.7, 4), ("GOOD-2 and a fifth", GOOD2_5, "F1", 10, 16, 62.5, 5),
                                                 ("BAD-1", BAD1, "F1", 0, 8, 0.0, 8), ("GOOD-TRIAL", GOOD_TRIAL, "F2", 9, 15, 60.0, 4),
                                                 ("F3 good", no_foil(GOOD1), "F3", 8, 9, 88.9, 1), ("F3 edge", no_foil(GOOD2), "F3", 8, 13, 61.5, 4)):
        r = IN.report(J(lines), fmt); assert (r["inside"], r["n"], r["share_pct"], r["run"]) == (ins, n, share, run), (name, r)
    assert IN.report(J(GOOD1), "F1")["problems"] == [] and IN.report(J(GOOD2), "F1")["problems"] == []                  # good: inside every rule; GOOD-2 at the run limit
    assert IN.report(J(GOOD_TRIAL), "F2")["problems"] == [] and IN.report(J(no_foil(GOOD2)), "F3")["problems"] == []    # the trial's good passage; the walk's edge passes by 1.5 points
    p = IN.report(J(GOOD2_5), "F1")["problems"]; assert len(p) == 1 and p[0].startswith("5 sentences in a row explain from outside (at most 4), from: 'Gravity is the pull"), p      # rule (b) and nothing else
    p = IN.report(J(BAD1), "F1")["problems"]
    assert p[0].startswith("only 0 of 8 sentences (0%) speak to the viewer") and p[1].startswith("8 sentences in a row") and p[2].startswith("beat 0 explains and never shows"), p

def test_the_offline_writers_as_they_wrote_before_this_batch_fail_their_floor(setting):
    """BAD-2 and BAD-TRIAL of the memo: the stand-in script as d8101c8 writes it (the switch off: byte for byte the older reply) is under the floor of
    F1 and of the trial (the experiment measured 33 to 35% and 26% on the whole productions, with the hook and the asks in them)."""
    for fmt, floor in (("F1", 50.0), ("F2", 40.0)):
        with FMT.using(fmt): text = json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]
        r = IN.report(text, fmt); assert r["n"] >= 8 and r["share_pct"] < floor and r["problems"], (fmt, r)

# ------------------------------------------------------------------ 3. what counts as inside
def test_a_you_in_the_past_is_not_inside_and_a_wish_or_an_if_is():
    for s in ("You woke up on the ceiling this morning.", "You slowly opened the door to the street.", "You noticed the cup was gone.", "You walked into the kitchen again."):
        assert IN.past(s) and not IN.is_inside(s, "DIRECTOR", "F1"), s
    for s in ("If you were on the Moon, you would weigh less.", "You wish you were taller today.", "Imagine you had wings for an hour.",
              "You need a rope to stay home.", "You speed past the bus stop.", "You exceed every limit today.", "You open the door and look up."):
        assert not IN.past(s) and IN.is_inside(s, "DIRECTOR", "F1"), s
    assert not IN.is_inside("The ceiling arrives slowly.", "DIRECTOR", "F1")

def test_the_foils_I_puts_the_viewer_inside_in_F1_and_never_in_a_trial_or_from_the_guide():
    s = "Okay, I am not cleaning that up."
    assert IN.is_inside(s, "SKEPTIC", "F1") and not IN.is_inside(s, "DIRECTOR", "F1") and not IN.is_inside(s, "SKEPTIC", "F2") and not IN.is_inside(s, "SKEPTIC", "F3")

def test_a_short_sentence_is_a_reaction_and_is_not_counted_and_a_label_is_read_by_the_voices_own_parser():
    ss = IN.sentences("[DIRECTOR] Whoa. You see it now.\n**Curious One:** I am not cleaning that up.\n[THE CURIOUS ONE]\nSo my whole flat is a fish tank?")
    assert ss == [("You see it now.", "DIRECTOR", 0), ("I am not cleaning that up.", "SKEPTIC", 0), ("So my whole flat is a fish tank?", "SKEPTIC", 0)], ss

def test_seven_counted_sentences_are_not_judged_and_eight_are(inside):
    r = IN.report(J(BAD1[:7]), "F1"); assert r["n"] == 7 and r["problems"] == []
    assert IN.report(J(BAD1), "F1")["problems"]

def test_a_beat_that_explains_before_it_shows_fails_and_one_that_shows_first_passes(inside):
    first = ["## BEAT 1"] + GOOD1[:5] + ["## BEAT 2", "[DIRECTOR] Scientists call it microgravity, and it is everywhere now."] + GOOD1[5:]
    p = IN.report(J(first), "F1")["problems"]; assert p == ["beat 2 explains before it shows: 'Scientists call it microgravity, and it is everywhere'"], p
    after = ["## BEAT 1"] + GOOD1[:5] + ["## BEAT 2"] + GOOD1[5:7] + ["[DIRECTOR] Scientists call it microgravity, and it is everywhere now."] + GOOD1[7:]
    assert IN.report(J(after), "F1")["problems"] == []

# ------------------------------------------------------------------ 4. the check, the brief, the one fix
def test_check_viewer_inside_passes_holds_and_says_na(inside, setting):
    s, ev = CON.p_viewer_inside(ctx(J(GOOD1)))
    assert s == CON.PASS and ev == "10 of 11 sentences (90.9%) inside the scene (floor 50%); the longest run from outside 1 (limit 4); no act explains before it shows", ev
    s, ev = CON.p_viewer_inside(ctx(J(BAD1))); assert s == CON.FAIL and ev.startswith("only 0 of 8 sentences (0%)"), ev
    assert CON.p_viewer_inside(ctx(J(GOOD_TRIAL), "F2"))[0] == CON.PASS and CON.p_viewer_inside(ctx(J(BAD1), "F2"))[0] == CON.FAIL
    assert CON.p_viewer_inside(ctx(J(BAD1), ""))[0] == CON.NA                                                         # no format on the episode
    setting("INSIDE_MIN_PCT_F1", "95"); assert CON.p_viewer_inside(ctx(J(GOOD1)))[0] == CON.FAIL; setting("INSIDE_MIN_PCT_F1", "50")      # the floor is the format's cell
    setting("LECTURE_MAX_F1", "3"); assert CON.p_viewer_inside(ctx(J(GOOD2)))[0] == CON.FAIL; setting("LECTURE_MAX_F1", "4")             # and so is the run limit
    setting("INSIDE_ON", "FALSE"); s, ev = CON.p_viewer_inside(ctx(J(BAD1))); assert s == CON.NA and "INSIDE_ON" in ev
    setting("INSIDE_ON", "TRUE"); setting("VIEWER_SEAT_ON", "FALSE"); assert CON.p_viewer_inside(ctx(J(BAD1)))[0] == CON.NA

def test_a_format_can_never_loosen_viewer_inside_and_its_contract_row(inside):
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert stage["viewer_inside"] == "script" and "viewer_inside" not in FMT.DEVICES
    for k in FMT.FORMATS: assert FMT.rule("viewer_inside", k) == "must", k
    r = CON.run("script", dict(ctx(J(BAD1)), ep="EPIN1"), "EPIN1", write=False)
    assert ("viewer_inside" in [f for f, _ in r["failed"]]) and not r["ok"]

def test_the_writer_is_told_the_floor_and_the_limit_of_the_format_in_the_making(inside, setting):
    assert IN.brief() == ""                                                                                            # no format in the making
    with FMT.using("F1"):
        b = IN.brief(); assert b.startswith("INSIDE THE SCENE (code counts it; a script under it goes back): at least 50% of your sentences") and "never more than 4 sentences in a row" in b
    with FMT.using("F2"): assert "at least 40%" in IN.brief() and "never more than 6 sentences" in IN.brief()
    from whatifs import room as ROOM
    with FMT.using("F1"): assert ROOM._inside_brief() == IN.brief()
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read(); assert '_format_block("writer"), _inside_brief()) if x))' in src      # in the writer's brief, beside the format's text
    setting("INSIDE_ON", "FALSE")
    with FMT.using("F1"): assert IN.brief() == ""

def test_the_one_fix_carries_the_voice_problem_and_nothing_when_inside(inside, monkeypatch, setting):
    asked = []
    monkeypatch.setattr("whatifs.models.ask", lambda *a, **k: asked.append(a[2]) or {"script": J(GOOD1)})
    with FMT.using("F1"):
        iss = IN.issues(J(BAD1)); assert len(iss) == 1 and iss[0].startswith("INSIDE THE SCENE: only 0 of 8 sentences") and iss[0].endswith("never more than 4 sentences in a row about anything but the viewer")
        sc, got = EN.fix_all({"script": J(BAD1)}, "brief", {}, "EPFIX1", "long")
        assert iss[0] in got and asked and "INSIDE FIX" in asked[0] and sc["script"] == J(GOOD1)
        assert IN.issues(J(GOOD1)) == []
        asked.clear(); sc, got = EN.fix_all({"script": J(BAD1)}, "brief", {}, "EPFIX1", "short"); assert not any("INSIDE THE SCENE" in x for x in got)      # a long video's rule only
    assert IN.issues(J(BAD1)) == []                                                                                  # no format in the making
    setting("INSIDE_ON", "FALSE")
    with FMT.using("F1"): assert IN.issues(J(BAD1)) == []

# ------------------------------------------------------------------ 5. the offline writers pass their own format's rule (and are untouched with the switch off)
def test_the_offline_writer_passes_the_voice_rule_of_its_format_and_is_byte_for_byte_the_older_one_with_the_switch_off(inside, setting):
    prompt = "Write the narration. ~300 words"
    for fmt, want in (("F1", 60.0), ("F2", 50.0)):
        with FMT.using(fmt): text = json.loads(FK.fake_reply("writer", prompt))["script"]
        r = IN.report(text, fmt); assert r["share_pct"] >= want and r["problems"] == [] and r["n"] >= 8, (fmt, r)
    setting("INSIDE_ON", "FALSE")
    with FMT.using("F1"): off = json.loads(FK.fake_reply("writer", prompt))["script"]
    lines = [l for l in FK._lines(12)]; assert all(l.split("]", 1)[1].strip() in off for l in lines if not l.startswith("[pause"))      # the older pool, word for word
    import hashlib                                                                                                      # FINISHED BY FABLE (FF5): BYTE FOR BYTE - the whole reply of the ACCEPTED code
    for fmt, pin in (("F1", "7f89d346b9210299d4cdb4fb1f7106fe0b8ca5c5c2fd4de65fef3a4c036db869"), ("F2", "b1e8705a9ccbe55bac10e288f0c010986b5c108499bfcc8e195c5d2589e250b5")):      # (5827d97, run under these fixtures), pinned
        with FMT.using(fmt): assert hashlib.sha256(FK.fake_reply("writer", prompt).encode("utf-8")).hexdigest() == pin, fmt      # a later batch that changes the stand-in BY DESIGN names this pin in its record first

# ------------------------------------------------------------------ 6. the picture half of SHOW: every beat opens on a picture
def test_a_graphic_or_real_footage_that_opens_a_beat_becomes_a_still_and_a_marked_shot_never_does(inside):
    units = [{"text": f"Line {i}.", "start": i * 3.0, "end": i * 3.0 + 2.5, "beat": b} for i, b in enumerate([1, 1, 2, 2, 3, 3, 4, 4])]
    shots = [{"type": t, "prompt": f"shot {i}", "graphic": {"kind": "counter"}} for i, t in enumerate(["still", "graphic", "graphic", "still", "stock", "still", "graphic", "still"])]
    shots[6]["promise"] = True
    with FMT.using("F1"): out = IN.open_acts(shots, units)
    assert [s["type"] for s in out] == ["still", "graphic", "still", "still", "still", "still", "graphic", "still"], out      # beats 2 and 3 open on a picture; a graphic inside a beat stays
    assert out[2].get("seat") == "a beat opens on a picture" and "graphic" not in out[2] and out[6]["type"] == "graphic"   # the marked shot is never touched
    with FMT.using("F1"): assert IN.open_acts(shots, [{k: v for k, v in u.items() if k != "beat"} for u in units]) == shots      # a timeline saved without beats: left alone
    assert IN.open_acts(shots, units) == shots                                                                         # no format in the making: left alone

def test_the_seat_and_the_beat_repair_turn_a_shot_into_a_still_with_one_helper(setting):
    setting("VIEWER_SEAT_ON", "TRUE"); setting("STYLE_LOCK", "LOCKSTYLE")
    out = [{"type": "graphic", "prompt": "", "graphic": {}, "search": "x"}]; AUD.make_still(out, [{"text": "Your cup floats."}], 0, "why", hero=True)
    assert out[0] == {"type": "still", "prompt": "Your cup floats. LOCKSTYLE", "hero": True, "seat": "why"}, out
    s = AUD.shape([{"type": "graphic", "prompt": "a graph"}], [{"text": "x", "start": 0}], {"thumb_prompt": "the promise"})
    assert s[0]["type"] == "still" and s[0]["prompt"] == "the promise. LOCKSTYLE" and s[0]["seat"] == "first picture"   # audience.shape does what it did

def test_produce_opens_every_beat_on_a_picture_after_the_seat_and_before_the_animation_director():
    import inspect
    src = inspect.getsource(EP.produce)
    a, b, c = src.index("AUD.shape(S_[\"shots\"]"), src.index("S_[\"shots\"] = shots = INS.open_acts(shots, units)"), src.index("ANIM.apply(shots, units, plan)")
    assert a < b < c                                                                                                   # D13's seat, then every beat on a picture, then the scenes are placed

# ------------------------------------------------------------------ 7. the wiring
def test_the_voice_rule_is_wired_owners_levers_protected_and_classified():
    assert REG.CHECK_OWNER["viewer_inside"] == "D13" and "whatifs/org/inside.py" in REG.DEPTS["D13"]["wraps"]
    from tools import repair as RP; assert "whatifs/org/inside.py" in RP.PROTECTED
    for k in ("INSIDE_MIN_PCT_F1", "INSIDE_MIN_PCT_F2", "INSIDE_MIN_PCT_F3"):
        assert REG.may_change("D13", k) and LV.LEVERS[k]["owner"] == "down" and (LV.LEVERS[k]["lo"], LV.LEVERS[k]["hi"], LV.LEVERS[k]["step"]) == (20, 80, 5) and LV.LEVERS[k]["checks"] == ("viewer_inside",), k
    for k in ("LECTURE_MAX_F1", "LECTURE_MAX_F2", "LECTURE_MAX_F3"):
        assert REG.may_change("D13", k) and LV.LEVERS[k]["owner"] == "up" and (LV.LEVERS[k]["lo"], LV.LEVERS[k]["hi"], LV.LEVERS[k]["step"]) == (2, 8, 1) and LV.LEVERS[k]["checks"] == ("viewer_inside",), k
    assert "viewer_inside" not in RND.ORG_CHECKS and "viewer_inside" in RND.metrics()                                 # a promise about the show (SHOW_CHECKS raised)
    assert [FMT.FORMATS[k]["inside"] for k in ("F1", "F2", "F3")] == ["INSIDE_MIN_PCT_F1", "INSIDE_MIN_PCT_F2", "INSIDE_MIN_PCT_F3"]
    assert (FMT.inside_min("F1"), FMT.inside_min("F2"), FMT.inside_min("F3"), FMT.lecture_max("F1"), FMT.lecture_max("F2"), FMT.lecture_max("F3")) == (50, 40, 60, 4, 6, 4)

def test_the_whole_productions_of_this_file_use_ids_no_other_test_file_uses():
    here = os.path.basename(__file__)
    for f in os.listdir(os.path.join(ROOT, "tests")):
        if f.endswith(".py") and f != here:
            t = open(os.path.join(ROOT, "tests", f), encoding="utf-8").read()
            for i in OWN_IDS: assert i not in t, (f, i)

# ------------------------------------------------------------------ 8. a whole F1 production: the beats reach the units, the voice is inside
def _start(monkeypatch, setting, fmt):
    from tests import test_v12_opening_e2e as E2E
    from whatifs import ladder as LAD
    E2E._start(monkeypatch, setting); setting("FORMAT_FORCE", fmt); setting("INSIDE_ON", "TRUE"); setting("ENDINGS_ON", "TRUE"); setting("CAMERA_PATH_ON", "TRUE"); LAD.override("owner", "make it anyway")

def _led(ep): return {x["feature"]: (x["status"], str(x["evidence"])) for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep}

def _writer_prompts(monkeypatch):
    """Every system prompt a writer call really sends - after the department runner put its playbook into it (a listener LAST at the doorway's taps)."""
    from whatifs import models as M_
    seen = []
    monkeypatch.setattr(M_, "ASK_TAPS", list(M_.ASK_TAPS) + [lambda task, system, prompt: (seen.append(str(system)) if str(task) == "writer" else None, system)[1]])
    return seen

def _cast_lines(prompts):
    """The cast canon items (step 6, issue 77) that reached the writer's prompts, by their Palace id."""
    from whatifs.org import canon as CANON_
    return {i for i in CANON_.cast_ids() if any(f"[{i}]" in p for p in prompts)}

def _tag_spy(monkeypatch):
    """Every speaker tag the renderer builds, with the spans it will draw (what a viewer sees as name chips)."""
    from whatifs import overlay as OV_
    made = []; real = OV_.SpeakerTag
    class Spy(real):
        def __init__(self, *a, **k): super().__init__(*a, **k); made.append(list(self.spans))
    monkeypatch.setattr(OV_, "SpeakerTag", Spy)
    return made

def test_a_whole_f1_production_carries_its_beats_to_the_units_and_speaks_to_you(monkeypatch, setting):
    from tests import test_v12_opening_e2e as E2E
    _start(monkeypatch, setting, "F1"); ep = OWN_IDS[0]; setting("CHIP_DRAWN_ONLY_ON", "TRUE"); tags = _tag_spy(monkeypatch); wp = _writer_prompts(monkeypatch)
    bought = {}; real_still = EP.M.still; laid = []; real_lay = PATH.lay
    monkeypatch.setattr(EP.M, "still", lambda prompt, path, *a, **k: (bought.__setitem__(os.path.basename(str(path)), str(prompt)), real_still(prompt, path, *a, **k))[1])      # the request that buys each picture
    monkeypatch.setattr(PATH, "lay", lambda sh: (laid.append(real_lay(sh)), laid[-1])[1])
    r = EP.produce(E2E._slot(10), episode_id=ep); led = _led(ep)
    m = re.match(r"(\d+) acts in (\d+) places", led["camera_path"][1]); assert led["camera_path"][0] == "PASS" and m and int(m.group(2)) >= 2, led["camera_path"]      # the acts are real (step 4)
    assert led["camera_shown"][0] == "PASS" and led["visual_change"][0] == "PASS", (led["camera_shown"], led["visual_change"])      # no still of another act; ctx['states'] as it was
    shots = laid[-1]; places = {(s_.get("path") or {}).get("act"): (s_.get("path") or {}).get("place") for s_ in shots if s_.get("path")}
    assert len(set(places.values())) >= 2, places                                                                        # two acts, two different place sentences
    plain_ = [i for i, s_ in enumerate(shots) if s_.get("path") and s_["type"] in ("still", "living") and not (s_.get("short") or s_.get("promise") or s_.get("anim")) and f"img{i:03d}.jpg" in bought]
    assert plain_ and all(bought[f"img{i:03d}.jpg"].startswith(PATH.sentence(shots[i]["path"]["place"])) for i in plain_), [(i, bought[f"img{i:03d}.jpg"][:80]) for i in plain_][:4]      # the sentence is in the request that buys the picture
    assert any(shots[i]["type"] == "living" for i in plain_) or not any(s_["type"] == "living" and s_.get("path") for s_ in shots)      # ... a living clip's own picture too, where one is bought
    assert tags == [] and led["living_characters"][0] == "PASS" and led["living_characters"][1].endswith("; no name chip for a character nobody sees"), (tags, led["living_characters"])      # F1: nobody is on screen, so nobody is named (step 3)
    tl = json.load(open(os.path.join(core.WORK, ep, "voice_timeline.json")))
    assert len({u["beat"] for u in tl["units"]}) >= 2, sorted({u["beat"] for u in tl["units"]})                       # the beats reach the units (the break: they never do)
    assert led["viewer_inside"][0] == "PASS" and "inside the scene (floor 50%)" in led["viewer_inside"][1], led["viewer_inside"]
    script = json.load(open(os.path.join(core.WORK, ep, "plan.json")))["room"]["script"]["script"]                  # the ending is the format's (step 2)
    asks = [CTA.is_ask(CTA._peel(l)[3]) for l in script.split("\n") if l.strip() and not l.startswith("##")]
    assert [a for a in asks if a] == ["subscribe"], asks                                                              # one subscribe ask, nothing else
    assert led["format_ending"][0] == "PASS" and led["format_ending"][1].startswith("ends on its question: ") and "asks in this video: subscribe 1" in led["format_ending"][1], led["format_ending"]
    assert "next simulation" not in script.lower() and FMT.ending_report(script, "F1")["last"].endswith("?")          # no tease; the last line a question
    assert wp and any("PALACE CITATIONS" in p for p in wp) and _cast_lines(wp) == set(), _cast_lines(wp)            # the writer's playbook is in its prompt - without the cast (step 6, issue 77)
    assert led["canon_in_brief"][0] == "PASS" and led["canon_in_brief"][1].startswith("canon given: 0 cast item(s)"), led["canon_in_brief"]      # ... and the cast is not demanded
    assert r.get("ok"), r
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

# ------------------------------------------------------------------ 9. THE ENDING IS THE FORMAT'S (3.3): an ask only where code can recognise one
from whatifs import cta as CTA, room as ROOM, prompts as P, engage as EG, format_engine as FE, overlay as OV
NOT_ASKS = ["Nothing like this has ever happened to you.", "You have never felt anything like it.", "Would you like it to stay?", "You send it spinning across the room.",
            "You want to tell your friend, but your phone is floating too.", "You cannot share it with anyone.", "You text it to your sister.",
            "Your newspaper subscription is the last normal thing left.",
            "Follow me to the roof.", "Follow me.", "Now follow me across the road.", "The air would hit like a wall.", "Raindrops hit like stones.", "You tap like mad on the glass.",
            "You press like you mean it, and the door does not move.", "You hit that like a brick wall.", "Hit like a hammer, the wind takes the door.", "Tell your friend to run.",
            "Then tell your friend and watch him laugh.", "Send it to the moon and it comes back.", "Send it to your mother.", "Text it to your sister and it arrives yesterday.",
            "Share it with nobody.", "So share the last of the water.", "Pass it on the left, the way you always do.", "Comment is useless here.",
            "You ring the bell and nobody comes.", "Ring the bell. Nobody comes.", "You press the bell on the bus.", "Hit the bell on the counter and it floats away."]
ASKS = [("Subscribe for more.", "subscribe"), ("Please subscribe.", "subscribe"), ("Don't forget to subscribe.", "subscribe"), ("Hit the subscribe button.", "subscribe"),
        ("So tap like.", "like"), ("Hit like if you would have survived that.", "like"), ("And smash that like button.", "like"),
        ("Send this to the friend who would try it.", "share"), ("Send it to a friend who asks what if at dinner.", "share"), ("Share this video with someone who would panic.", "share"),
        ("Share it with one person.", "share"), ("Forward this to someone curious.", "share"), ("Text this to your group chat.", "share"),
        ("Tell me in the comments what you would do.", "comment"), ("Drop a comment below.", "comment"), ("Follow us for more.", "comment")]

@pytest.fixture
def endings(setting):
    setting("ENDINGS_ON", "TRUE")
    yield
    FMT.use("")

def test_thirty_story_sentences_are_never_asks_and_sixteen_asks_and_every_pool_line_are(endings):
    assert [s for s in NOT_ASKS if CTA.is_ask(s)] == [] and len(NOT_ASKS) == 30
    assert [(s, k, CTA.is_ask(s)) for s, k in ASKS if CTA.is_ask(s) != k] == [] and len(ASKS) == 16
    for pools in (CTA.POOLS, CTA.TRIAL_POOLS):
        for kind, entries in pools.items():
            for entry in entries:
                for line in entry: assert CTA.is_ask(line[2]) == kind and CTA.is_ask("  " + line[2].upper() + " ") == kind, line      # a reply line goes with its ask
    assert CTA.kind_of_text("Nothing like this has ever happened to you.") == "like"                                   # the older recogniser stays for "is one there?" only
    assert CTA.is_ask("So hit the bell.") is None                                                                       # a bell alone is never an ask

def test_strip_removes_only_the_kinds_a_format_does_not_carry_and_every_ask_in_the_tail(endings):
    body = [f"[DIRECTOR] Line {i} goes on about you and the floor." for i in range(12)]
    lines = body[:4] + ["[SKEPTIC] [aside] So tap like."] + body[4:8] + ["[SKEPTIC] [aside] Please subscribe."] + body[8:] + ["[DIRECTOR] Share it with one person."]
    text = J(lines)
    out, gone = CTA.strip(text, keep=("subscribe",)); assert gone == ["[SKEPTIC] [aside] So tap like.", "[DIRECTOR] Share it with one person."] and "Please subscribe." in out
    out, gone = CTA.strip(text, keep=("subscribe",), tail_from=9); assert "[SKEPTIC] [aside] Please subscribe." in gone                     # in the tail: any kind goes
    out, gone = CTA.strip(text, keep=()); assert len(gone) == 3 and not any(CTA.is_ask(CTA._peel(l)[3]) for l in out.split("\n"))
    assert CTA.strip(text, keep=("like", "subscribe", "share")) == (text, [])                                         # the trial keeps its three
    two = CTA._fmt(*CTA.POOLS["subscribe"][0][0]) + "\n" + CTA._fmt(*CTA.POOLS["subscribe"][0][1])
    assert len(CTA.strip(J(body[:6]) + "\n" + two + "\n" + J(body[6:]), keep=())[1]) == 2                            # a two-line ask leaves no reply to nothing

def test_the_tail_is_measured_in_words_205_words_and_1275_words(endings):
    w = lambda n: "\n".join("[DIRECTOR] " + " ".join(["word"] * 5) + "." for _ in range(n // 5))
    assert FMT.tail(w(205)) == 37                       # T = min(40 s x 150 / 60 = 100, 0.12 x 205 = 24.6): the lines that begin at or after word 180.4
    assert FMT.tail(w(1275)) == 235                     # T = min(100, 153) = 100: the lines that begin at or after word 1175 (the last 40 seconds)

def test_ensure_adds_only_the_formats_kinds_never_in_the_tail_and_the_trial_as_before(endings):
    lines = [f"[DIRECTOR] [calm] Line {i} is about you and your kitchen floor today." for i in range(20)]
    text = J(lines)
    with FMT.using("F1"):
        new, added, _ = CTA.ensure(text, "EPA", "", kinds=FMT.asks(), before=FMT.tail(text)); assert added == ["subscribe"]
        sp = [l for l in new.split("\n") if l.strip()]; k = [i for i, l in enumerate(sp) if CTA.is_ask(CTA._peel(l)[3])]
        assert len(k) == 1 and k[0] < FMT.tail(new) and FMT.ending_report(new + "\n[DIRECTOR] Would you keep it?", "F1")["problems"] == []
    assert CTA.ensure(text, "EPA", "") == CTA.ensure(text, "EPA", "", kinds=None, before=None) and sorted(CTA.ensure(text, "EPA", "")[1]) == ["like", "share", "subscribe"]
    assert CTA.ensure(text, "EPA", "", kinds=(), before=3)[1] == []                                                     # F3: none
    new, added, _ = CTA.ensure(text, "EPA", "", kinds=("subscribe",), before=12)                                         # the slot search itself stops before the tail
    sp = [l for l in new.split("\n") if l.strip()]; assert added == ["subscribe"] and [i for i, l in enumerate(sp) if CTA.is_ask(CTA._peel(l)[3])][0] == 12      # after slot 11: the slot is never at or after `before` (DESIGN QUESTION 8)
    assert CTA.ensure(text, "EPA", "", kinds=("subscribe",), before=5)[1] == []                                        # no calm slot before the tail: nothing added

def test_the_room_places_only_the_formats_asks_counts_what_it_removed_and_leaves_a_trial_as_it_was(endings, setting):
    lines = [f"[DIRECTOR] [calm] Line {i} is about you and your kitchen floor today." for i in range(20)]
    text = J(lines[:5] + ["[SKEPTIC] [aside] So tap like."] + lines[5:15] + ["[DIRECTOR] [calm] Share it with one person."] + lines[15:])
    d = {}
    with FMT.using("F1"):
        sc, added, _ = ROOM._place_asks({"script": text}, d, "EPR")
        kinds = [CTA.is_ask(CTA._peel(l)[3]) for l in sc["script"].split("\n")]; assert [k for k in kinds if k] == ["subscribe"] and added == ["subscribe"]
        assert d["asks_removed"] == {"like": 1, "share": 1} and ROOM._asks_words() == "the one subscribe ask"
    d2 = {}
    with FMT.using("F2"): assert ROOM._place_asks({"script": text}, d2, "EPR") == ({"script": CTA.ensure(text, "EPR", "")[0]}, *CTA.ensure(text, "EPR", "")[1:]) and d2 == {}

def test_what_strip_leaves_and_ensure_adds_never_fails_the_check_on_the_offline_writer_and_the_thirty_sentences(endings, setting):
    for fmt in ("F1", "F3"):
        with FMT.using(fmt):
            base = json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]
            if fmt == "F3": base += "\n[DIRECTOR] You are home, and you see your street differently."
            for extra in [""] + NOT_ASKS + [s for s, _ in ASKS]:
                lines = base.split("\n"); lines.insert(len(lines) - 1, "[DIRECTOR] " + extra) if extra else None
                text = J(lines); text, _gone = CTA.strip(text, keep=FMT.asks(), tail_from=FMT.tail(text))
                text = CTA.ensure(text, "EPB", "", kinds=FMT.asks(), before=FMT.tail(text))[0]
                r = FMT.ending_report(text, fmt); assert r["problems"] == [], (fmt, extra, r)
                if extra in NOT_ASKS: assert extra in text, (fmt, extra)                                                # a story sentence survives

def test_the_last_line_of_each_ending(endings):
    pre = J(GOOD1)
    for end in ("Would you?", "Keep it?", "Would you stay?", "Keep it, or give it back?", 'Would you keep it?"'):
        assert FMT.ending_report(pre + "\n[DIRECTOR] " + end, "F1")["problems"] == [], end
    for end in ("Subscribe for more.", "Next simulation: What if the Moon left tonight?"):
        p = FMT.ending_report(pre + "\n[DIRECTOR] " + end, "F1")["problems"]; assert p and "an ask or a pointer to another video in the last seconds" in p[-1], (end, p)
    assert FMT.ending_report(pre + "\n[DIRECTOR] Your whole street is floating.", "F1")["problems"][0].startswith("the last line is not the question to the viewer")
    long_last = pre + "\n[DIRECTOR] You float above your bed and the whole house hums around you like a ship at sea all night long. Subscribe for more."
    assert FMT.tail(long_last) == len(GOOD1) + 1 and any("an ask or a pointer" in x for x in FMT.ending_report(long_last, "F1")["problems"])      # the last sentence alone, no tail line
    assert FMT.ending_report(pre + "\n[DIRECTOR] You're home.", "F3")["problems"] == []
    assert FMT.ending_report(pre + "\n[DIRECTOR] The street is quiet now.", "F3")["problems"][0].startswith("the last line is not the arrival")
    assert FMT.ending_report(pre + "\n[DIRECTOR] Are you home?", "F3")["problems"][0].startswith("the last line is not the arrival")
    assert FMT.ending_report(pre + "\n[DIRECTOR] Subscribe for more.", "F2")["problems"] == []                         # a trial: its own devices judge it

def test_check_format_ending_passes_holds_and_says_na(endings, setting):
    good = J(GOOD1 + ["[SKEPTIC] So would you keep it?"])
    c = {"room": {"script": {"script": good}}, "d": {"format": "F1", "asks_removed": {"like": 1, "share": 1}}}
    s, ev = CON.p_format_ending(c); assert s == CON.PASS and ev == "ends on its question: 'So would you keep it?'; no ask and no pointer in the tail; asks in this video: none; removed by code: 2", ev
    s, ev = CON.p_format_ending(ctx(J(GOOD1 + ["[DIRECTOR] Next simulation: What if the Moon left tonight?"]))); assert s == CON.FAIL and "pointer to another video" in ev, ev
    s, ev = CON.p_format_ending(ctx(good, "F2")); assert s == CON.NA and ev == "format F2 is a trial: its own devices judge its ending; it ends on a tease", ev      # V1c (the audit's F3): changed by design
    assert CON.p_format_ending(ctx(good, ""))[0] == CON.NA
    setting("ENDINGS_ON", "FALSE"); s, ev = CON.p_format_ending(ctx(J(GOOD1))); assert s == CON.NA and "ENDINGS_ON" in ev
    setting("ENDINGS_ON", "TRUE")
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert stage["format_ending"] == "script" and "format_ending" not in FMT.DEVICES
    for k in FMT.FORMATS: assert FMT.rule("format_ending", k) == "must"
    r = CON.run("script", dict(ctx(J(GOOD1 + ["[DIRECTOR] Subscribe for more."])), ep="EPEN1"), "EPEN1", write=False)
    assert "format_ending" in [f for f, _ in r["failed"]] and not r["ok"]
    setting("LADDER_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE")                                                   # V1c (the audit's F3): the clause says what the trial ends on
    s, ev = CON.p_format_ending(ctx(good, "F2")); assert s == CON.NA and ev.endswith("; no next topic is promised under the ladder"), ev
    setting("NEXT_TEASE_ON", "FALSE")
    s, ev = CON.p_format_ending(ctx(good, "F2")); assert s == CON.NA and ev.endswith("; no next topic is promised (NEXT_TEASE_ON is off)"), ev

def test_no_tease_under_the_ladder_or_in_a_format_that_does_not_end_on_one_and_the_older_promise_is_still_honoured(endings, setting):
    setting("NEXT_TEASE_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE")
    spine = {"next_tease": {"line": "Next simulation: the Moon leaves.", "premise": "the Moon leaves", "headline": "The Moon leaves"}}
    with FMT.using("F2"):
        setting("LADDER_ON", "FALSE"); assert ROOM.tease_on() and ROOM.tease_brief(spine)                                # a trial without the ladder ends on its tease
        pitch = [{"premise": "The Moon leaves tonight for good", "family": "y", "headline": "The Moon leaves"}]
        assert ROOM.clean_tease({"family": "x", "premise": "Your pillow floats"}, pitch)["premise"] == "The Moon leaves tonight for good"      # without the ladder: a tease
        setting("LADDER_ON", "TRUE"); assert not ROOM.tease_on() and ROOM.tease_brief(spine) == "" and ROOM.clean_tease({"family": "x", "premise": "Your pillow floats"}, pitch) == {}
        assert ROOM.ensure_tease({"script": "[DIRECTOR] Last."}, spine["next_tease"], "EPT") == {"script": "[DIRECTOR] Last."}
        s, ev = CON.p_tease({"d": {}}); assert s == CON.NA and "under the ladder no next topic is promised" in ev
    with FMT.using("F1"):
        setting("LADDER_ON", "FALSE"); assert not ROOM.tease_on()                                                     # F1 ends on its question
        setting("ENDINGS_ON", "FALSE"); assert ROOM.tease_on()                                                        # switched off: the cell alone, as before
    setting("ENDINGS_ON", "TRUE"); setting("NEXT_PREMISE", json.dumps({"premise": "What if the Moon left?", "headline": "The Moon leaves"}))
    with FMT.using("F1"):
        t = ROOM.teased_pitch({"banned": [], "recent": []}, []); assert t and t["premise"] == "What if the Moon left?"   # what the video BEFORE promised is still honoured

def test_the_writer_gets_the_asks_of_its_format_and_a_trial_byte_for_byte(endings, setting):
    old = P.WRITER.replace("@@ASKS@@", P.ASKS_ALL); assert "AUDIENCE ASKS (like, subscribe, share): write exactly three" in old
    with FMT.using("F2"): assert P.fill(P.WRITER, asks=FMT.asks_brief()) == P.fill(old)                             # the trial: the original words byte for byte
    with FMT.using("F1"):
        f1 = P.fill(P.WRITER, asks=FMT.asks_brief()); assert FMT.ONE_ASK in f1 and "AUDIENCE ASKS" not in f1
    with FMT.using("F3"):
        f3 = P.fill(P.WRITER, asks=FMT.asks_brief()); assert FMT.NO_ASK in f3 and "AUDIENCE ASKS" not in f3
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F1"): assert P.fill(P.WRITER, asks=FMT.asks_brief()) == P.fill(old)
    assert P.fill(P.WRITER, words=10) == P.fill(old, words=10)                                                         # a caller that passes no asks gets the original
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read(); assert "budget=budget_brief(d), asks=FMT.asks_brief())" in src

def test_the_rewrite_orders_engage_and_the_format_block_say_the_formats_asks_and_a_trials_text_is_byte_for_byte(endings, setting):
    setting("ENGAGE_RULES_ON", "TRUE"); setting("EMOTION_BEAT_ON", "TRUE")
    with FMT.using("F2"):
        assert ROOM._keep_asks(P.HUMANIZE) == P.HUMANIZE and ROOM._keep_asks(P.FACTFIX) == P.FACTFIX and ROOM._asks_words() == "the three audience asks"
        trial_eg = EG.brief("EPG"); trial_fe = FE.instructions("director")
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F2"): assert EG.brief("EPG") == trial_eg and FE.instructions("director") == trial_fe              # the trial: byte for byte with the switch off
    with FMT.using("F1"): off_eg, off_fe = EG.brief("EPG"), FE.instructions("writer")
    setting("ENDINGS_ON", "TRUE")
    with FMT.using("F1"):
        assert "Keep the one subscribe ask in place" in ROOM._keep_asks(P.HUMANIZE) and "the one subscribe ask; keep" in ROOM._keep_asks(P.FACTFIX)
        eg = EG.brief("EPG"); assert "AUDIENCE PROMPTS" not in eg and "in the last third, before the ending" in eg and "verdict" not in eg
        fe = FE.instructions("writer"); assert FE.ASKS_ONE in fe and "\nShorts:" not in fe and "end as this format ends, with honest uncertainty" in fe and "Audience asks: exactly three" not in fe
        assert "AUDIENCE PROMPTS" in off_eg and "Audience asks: exactly three" in off_fe                                 # F1 with the switch off: as before
    with FMT.using("F3"):
        assert "Keep no audience ask (there is none: add none) in place" in ROOM._keep_asks(P.HUMANIZE)
        assert EG.brief("EPG") == "" and FE.ASKS_NONE in FE.instructions("critic")                                       # F3: no prompts, no emotion beat

def test_the_ask_chip_shows_only_the_formats_kinds(endings, setting):
    units = [{"text": "Nothing like this has ever happened to you.", "start": 0, "end": 2}, {"text": "So tap like.", "start": 3, "end": 4},
             {"text": "Please subscribe.", "start": 5, "end": 6}]
    with FMT.using("F1"): assert [k for _, _, k in OV.CtaChip(units, 640, 360, 25).spans] == ["subscribe"]
    with FMT.using("F2"): assert [k for _, _, k in OV.CtaChip(units, 640, 360, 25).spans] == ["like", "subscribe"]
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F1"): assert [k for _, _, k in OV.CtaChip(units, 640, 360, 25).spans] == ["like", "like", "subscribe"]      # as before: 'nothing like this' too

def test_the_one_fix_carries_the_ending_and_the_offline_f1_writer_ends_on_its_question(endings, monkeypatch, setting):
    asked = []
    monkeypatch.setattr("whatifs.models.ask", lambda *a, **k: asked.append(a[2]) or {"script": J(GOOD1 + ["[DIRECTOR] Would you keep it?"])})
    with FMT.using("F1"):
        iss = FMT.ending_issues(J(GOOD1 + ["[DIRECTOR] Subscribe for more."]))
        assert len(iss) == 1 and iss[0].startswith("THE ENDING: ") and "the question to the viewer - would you keep it?" in iss[0]
        sc, got = EN.fix_all({"script": J(GOOD1 + ["[DIRECTOR] Subscribe for more."])}, "brief", {}, "EPEF", "long"); assert iss[0] in got and "ENDING FIX" in asked[0]
        last = json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"].split("\n")[-1]; assert last == "[DIRECTOR] [close] So... would you keep it?"
        assert "END ON THE QUESTION" in FMT.block("writer")
    with FMT.using("F2"): assert FMT.ending_issues(J(GOOD1 + ["[DIRECTOR] Subscribe for more."])) == [] and "would you keep it" not in json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F1"): assert FMT.ending_issues(J(GOOD1 + ["[DIRECTOR] Subscribe for more."])) == [] and "would you keep it" not in json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]

def test_the_ending_is_wired_owner_lever_classified_and_f3_has_no_emotion_beat(endings, setting):
    assert REG.CHECK_OWNER["format_ending"] == "D4" and "format_ending" not in RND.ORG_CHECKS and "format_ending" in RND.metrics()
    lv = LV.LEVERS["ENDING_FREE_S"]; assert REG.may_change("D13", "ENDING_FREE_S") and (lv["lo"], lv["hi"], lv["step"], lv["owner"], lv["checks"]) == (20, 90, 10, "down", ("format_ending",))
    assert [FMT.ending(k) for k in ("F1", "F2", "F3")] == ["question", "tease", "arrival"] and FMT.ending("") == "tease"
    assert [FMT.asks(k) for k in ("F1", "F2", "F3")] == [("subscribe",), ("like", "subscribe", "share"), ()] and FMT.asks("") == FMT.ALL_ASKS
    setting("ENDINGS_ON", "FALSE"); assert FMT.asks("F3") == FMT.ALL_ASKS
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read()
    assert 'if S("EMOTION_BEAT_ON", bool) and not (S("ENDINGS_ON", bool) and FMT.rule("emotion_beat") == "never"):' in src and FMT.rule("emotion_beat", "F3") == "never"

# ------------------------------------------------------------------ 10. A NAME IS SHOWN ONLY FOR A CHARACTER WHO IS DRAWN (3.4, issue 75)
def _art(tmp_path, chars):
    """Approved (LOCKED) character art, as the owner's cast sheets give it."""
    from whatifs import media as MD
    for c in chars:
        f = str(tmp_path / f"{c}.png"); MD.fake_image(f, 320, 180, c)
        core.store().append("Character_Sheets", [{"ts": "t", "character": c, "expression": "neutral", "hash": c, "prompt": "", "file": f, "status": "LOCKED", "approved_at": "t"}])

@pytest.fixture
def chips(setting):
    setting("CHIP_DRAWN_ONLY_ON", "TRUE")
    yield
    FMT.use("")

def test_the_format_row_says_whether_a_name_chip_may_be_shown_at_all(chips):
    assert [FMT.chips(k) for k in ("F1", "F2", "F3")] == [False, True, False] and FMT.chips("") is True and FMT.chips() is True      # no format: True
    assert core.DEFAULTS["CHIP_DRAWN_ONLY_ON"][0] == "TRUE"                                                             # the rule is on by default
    with FMT.using("F1"): assert FMT.chips() is False
    with FMT.using("F2"): assert FMT.chips() is True

def test_the_speaker_tag_draws_only_the_drawn_speakers_and_every_one_without_a_list():
    units = [{"start": 0, "end": 1, "speaker": "DIRECTOR"}, {"start": 1, "end": 2, "speaker": "SKEPTIC"}, {"start": 2, "end": 3, "speaker": "NARRATOR"}]
    assert [s for _, _, s in OV.SpeakerTag(units, 640, 360, 25).spans] == ["DIRECTOR", "SKEPTIC"]                     # without a list: as before
    assert [s for _, _, s in OV.SpeakerTag(units, 640, 360, 25, drawn={"SKEPTIC"}).spans] == ["SKEPTIC"]
    assert not OV.SpeakerTag(units, 640, 360, 25, drawn=set()).active()                                                 # nobody drawn: no chip at all

def test_check_living_characters_holds_a_name_chip_for_a_character_nobody_sees(chips, setting, tmp_path):
    s, ev = CON.p_living({"shots": [{"type": "still"}], "absent": 0, "chips": [(0.0, 2.0, "DIRECTOR")]})
    assert s == CON.FAIL and ev == "a name chip for DIRECTOR, who is never seen", ev
    s, ev = CON.p_living({"shots": [{"type": "still"}], "absent": 0, "chips": []})
    assert s == CON.PASS and ev.endswith("; no name chip for a character nobody sees"), ev
    _art(tmp_path, ("VALE",)); s, ev = CON.p_living({"shots": [{"type": "still"}], "absent": 0, "chips": [(0.0, 2.0, "DIRECTOR"), (2.0, 3.0, "SKEPTIC")]})
    assert s == CON.FAIL and ev == "a name chip for SKEPTIC, who is never seen", ev                                     # VALE (the guide) is drawn now; GRIMM is not
    assert CON.p_living({"shots": [{"type": "still"}], "absent": 0, "chips": [(0.0, 2.0, "DIRECTOR")]})[0] == CON.PASS

def test_the_chip_rule_is_silent_with_its_switch_off(setting):
    setting("CHIP_DRAWN_ONLY_ON", "FALSE")
    s, ev = CON.p_living({"shots": [{"type": "still"}], "absent": 0, "chips": [(0.0, 2.0, "DIRECTOR")]})
    assert s == CON.PASS and ev == "nobody is on screen: no cutaway of a character was made (a character without approved art is absent, never a shape)", ev      # exactly as before

def test_the_render_draws_no_chip_where_the_format_names_nobody_and_only_drawn_ones_elsewhere(chips, setting, tmp_path, monkeypatch):
    """`episode._render` decides the tag BEFORE any segment is drawn: what it builds and what it records into `job.chips` (the renderer stops right after)."""
    units = [{"start": 0.0, "end": 1.0, "speaker": "DIRECTOR", "text": "a", "tag": "none"}, {"start": 1.0, "end": 2.0, "speaker": "SKEPTIC", "text": "b", "tag": "none"}]
    class Stop(Exception): pass
    monkeypatch.setattr(EP, "atmosphere_layer", lambda *a, **k: (_ for _ in ()).throw(Stop()))                         # the overlays after the tag: stop there, before any segment
    def run():
        job = EP.Job(files={"img": {}, "clips": {}}, shots=[{"type": "still"}] * 2, units=units, vo=type("V", (), {"duration": 2.0})(), out=str(tmp_path), ep="EPCHIP", rx=[], d={})
        with pytest.raises(Stop): EP._render(job)
        return job
    tags = _tag_spy(monkeypatch)
    with FMT.using("F1"): job = run()
    assert tags == [] and job.chips == []                                                                                 # F1: no tag is built at all
    with FMT.using("F2"): job = run()
    assert tags == [[]] and job.chips == []                                                                               # the trial, nobody drawn: an empty tag, no chip
    _art(tmp_path, ("GRIMM",))
    with FMT.using("F2"): job = run()
    assert tags[-1] == [(1.0, 2.0, "SKEPTIC")] and job.chips == [(1.0, 2.0, "SKEPTIC")]                                   # only the drawn character is named; the record says so
    setting("CHIP_DRAWN_ONLY_ON", "FALSE")
    with FMT.using("F1"): job = run()
    assert tags[-1] == [(0.0, 1.0, "DIRECTOR"), (1.0, 2.0, "SKEPTIC")] and job.chips == tags[-1]                       # switched off: every voice, as before

def test_the_format_block_leaves_the_speaker_tag_sentence_out_where_no_chip_is_shown(chips, setting):
    setting("ENDINGS_ON", "TRUE")
    with FMT.using("F1"): assert FE.TAG_SENTENCE.strip() not in FE.instructions("director") and "A PRESENTER IS DRAWN OR ABSENT." in FE.instructions("director")
    with FMT.using("F3"): assert FE.TAG_SENTENCE.strip() not in FE.instructions("writer")
    with FMT.using("F2"): trial = FE.instructions("director"); assert FE.TAG_SENTENCE.strip() in trial
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F2"): assert FE.instructions("director") == trial                                                    # the trial's block byte for byte
    with FMT.using("F1"): assert FE.TAG_SENTENCE.strip() in FE.instructions("director")                                  # switched off: as before

def test_a_whole_trial_under_the_ladder_names_only_the_character_who_is_drawn(monkeypatch, setting, tmp_path):
    from tests import test_v12_opening_e2e as E2E
    _start(monkeypatch, setting, "F2"); ep = OWN_IDS[2]; setting("CHIP_DRAWN_ONLY_ON", "TRUE"); tags = _tag_spy(monkeypatch); _art(tmp_path, ("GRIMM",)); wp = _writer_prompts(monkeypatch)
    gate = []; real_run = CON.run
    monkeypatch.setattr(CON, "run", lambda stage, c, *a, **k: (gate.append(c.get("chips")) if stage == "final" else None, real_run(stage, c, *a, **k))[1])
    r = EP.produce(E2E._slot(10), episode_id=ep); led = _led(ep)
    assert tags and all(spk == "SKEPTIC" for t in tags for _, _, spk in t) and any(t for t in tags), tags                 # only the drawn character's name, and it is shown
    assert gate and gate[-1] and [tuple(c) for c in gate[-1]] == [tuple(c) for c in tags[-1]], (gate, tags)              # the gate is handed the chips the render drew
    assert led["living_characters"][0] == "PASS" and led["living_characters"][1].endswith("; no name chip for a character nobody sees"), led["living_characters"]
    script = json.load(open(os.path.join(core.WORK, ep, "plan.json")))["room"]["script"]["script"]
    assert led["end_tease"][0] == CON.NA and "next simulation" not in script.lower(), led.get("end_tease")            # no tease under the ladder (step 2)
    assert led["format_ending"] == (CON.NA, "format F2 is a trial: its own devices judge its ending; no next topic is promised under the ladder"), led["format_ending"]      # V1c (F3): changed by design
    for k in ("camera_path", "camera_shown"):
        assert led[k][0] == CON.NA and "format F2 cuts between its pictures" in led[k][1], (k, led[k])                  # the trial cuts between its pictures (step 4)
    from whatifs.org import canon as CANON_
    assert _cast_lines(wp) == set(CANON_.cast_ids()) and len(CANON_.cast_ids()) == 4, _cast_lines(wp)                  # the trial's writer is given its cast as before (step 6, issue 77)
    assert led["canon_in_brief"][0] == "PASS" and led["canon_in_brief"][1].startswith("canon given: 4 cast item(s)"), led["canon_in_brief"]
    assert r.get("ok"), r
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

# ------------------------------------------------------------------ 11. THE CAMERA PATH (3.2): one place per act, eye level, one direction, judged on the render's record
from whatifs import path as PATH, motion as MOT, render as RN, shotplan as SPL, immersion as IM
@pytest.fixture
def camera(setting):
    setting("CAMERA_PATH_ON", "TRUE"); setting("INSIDE_ON", "TRUE"); setting("ENDINGS_ON", "TRUE"); setting("IMMERSION_ON", "TRUE")
    yield
    FMT.use("")

def _lines(spec, text="Line {i} in your kitchen."):
    """units from [(beat, seconds)]: each line starts where the one before ended (the narration is the clock)."""
    out, t = [], 0.0
    for i, (b, s) in enumerate(spec): out.append({"i": i, "start": t, "end": t + s, "text": text.format(i=i), "beat": b, "speaker": "DIRECTOR", "tag": "none"}); t += s
    return out, t

def test_the_acts_join_by_length_and_by_the_allowance_the_two_worked_examples(camera):
    with FMT.using("F1"):
        u, t = _lines([(1, 30), (2, 26), (3, 26)]); a = PATH.acts([{"type": "still"}] * 3, u, t)
        assert t == 82 and [x["beat"] for x in a] == [1, 2, 3] and PATH.allowance(t) == 3                           # 82 s, 3 beats: 2 changes, allowed max(3, floor(2.05)) = 3 - nothing joins
        u, t = _lines([(b, 27) for b in range(1, 21)]); a = PATH.acts([{"type": "still"}] * 20, u, t)
        assert t == 540 and PATH.allowance(t) == 13 and len(a) == 14                                                  # nine minutes, 20 headings: 19 changes, allowed 13 - six join
        u, t = _lines([(1, 20), (2, 5), (3, 20)]); assert [(x["beat"], x["units"]) for x in PATH.acts([{"type": "still"}] * 3, u, t)] == [(1, [0, 1]), (3, [2])]      # too short: joins the act before
        u, t = _lines([(1, 5), (2, 20), (3, 20)]); assert [(x["beat"], x["units"]) for x in PATH.acts([{"type": "still"}] * 3, u, t)] == [(1, [0, 1]), (3, [2])]      # the first act joins the act after, keeps its beat
        u, t = _lines([(1, 20), (2, 12), (3, 16), (4, 12), (5, 20)]); a = PATH.acts([{"type": "still"}] * 5, u, t)
        assert t == 80 and [x["units"] for x in a] == [[0], [1], [2, 3], [4]]                                            # 4 changes, allowed 3: the SHORTEST joins the act before - of two equally short, the later
        u, t = _lines([(0, 10), (1, 20), (2, 20)]); sh = [{"type": "still", "short": {"id": "SH1"}}, {"type": "still"}, {"type": "still"}]
        assert [x["units"] for x in PATH.acts(sh, u, t)] == [[1], [2]]                                                  # the Short's footage belongs to no act

def test_the_place_of_an_act_from_the_bible_the_word_list_and_the_act_before(camera):
    u, t = _lines([(1, 20), (2, 20), (3, 20)], text="Line {i} somewhere.")
    bible = {"beats": [{"n": 1, "visual_world": "your bathroom at dawn, steam on the mirror and the cold tap running."}, {"n": 3, "visual_world": ""}]}
    a = PATH.acts([{"type": "still"}] * 3, u, t)
    assert PATH.place_of(a[0], bible, u) == "your bathroom at dawn, steam on the mirror and the"                        # the beat whose n EQUALS the act's: ten words
    assert PATH.place_of(a[0], {"beats": [{"n": 1, "visual_world": "Your bathroom."}]}, u) == "Your bathroom"            # ... without a final full stop
    u[1]["text"] = "You run down the street."; assert PATH.place_of(a[1], bible, u) == "street"                         # no such beat: the first name the word list finds
    assert PATH.place_of(a[2], bible, u, before="street") == "street" and PATH.place_of(a[2], {}, u) == "your home"      # neither: the act before; the first act: your home
    with FMT.using("F1"):
        fb = json.loads(FK.fake_reply("bible", "x"))
        assert [PATH.place_of({"beat": b, "units": []}, fb, []) for b in (1, 2, 3)] == ["your bathroom", "your kitchen", "your street"]      # the offline bible: the act under BEAT 1 gets beat 1's
    with FMT.using("F2"): assert {b["visual_world"] for b in json.loads(FK.fake_reply("bible", "x"))["beats"]} == {"v"}      # a cut format: the older reply

def test_mark_puts_first_on_the_acts_first_picture_and_one_sign_per_act_or_per_walk(camera, setting):
    u, t = _lines([(1, 20), (1, 4), (2, 3), (2, 20), (3, 20)])
    sh = [{"type": "still"}, {"type": "still"}, {"type": "reaction", "speaker": "SKEPTIC"}, {"type": "still"}, {"type": "graphic"}]
    with FMT.using("F1"):
        out, plan = PATH.mark(sh, u, t, {}, "EPM")
        assert [s["path"]["first"] for s in out] == [True, False, False, True, False] and [s["path"]["act"] for s in out] == [1, 1, 2, 2, 3]      # an act that opens on a cutaway: its first PICTURE
        assert "first" not in [k for s in out if s["path"]["act"] == 3 for k, v in s["path"].items() if v is True]       # an act with no picture has no first
        assert [p["sign"] for p in plan] == [PATH.sign_of("EPM", b, "path") for b in (1, 2, 3)] == [-1, 1, 1]               # per act, from the id and the act
        assert [s["path"]["sign"] for s in out] == [-1, -1, 1, 1, 1] and [FMT.camera(k) for k in ("F1", "F2", "F3")] == ["path", "cut", "walk"] and FMT.camera("") == "cut"
        assert 3 in EP.anchors_for(out, u, {"stills": 0}, {})                                                           # its first still is served whatever the budget
    with FMT.using("F3"): _, plan = PATH.mark(sh, u, t, {}, "EPM"); assert [p["sign"] for p in plan] == [PATH.sign_of("EPM", None, "walk")] * 3 == [1] * 3      # the walk: ONE direction
    with FMT.using("F2"): assert PATH.mark(sh, u, t, {}, "EPM") == (sh, [])                                            # a cut format: nothing
    with FMT.using("F1"): assert PATH.mark(sh, [{k: v for k, v in x.items() if k != "beat"} for x in u], t, {}, "EPM") == (sh, [])      # a timeline without beats: nothing
    setting("INSIDE_ON", "FALSE"); sh2 = [{"type": "graphic", "graphic": {}}, {"type": "still"}] + sh[2:]
    with FMT.using("F1"):
        out, _ = PATH.mark(sh2, u, t, {}, "EPM"); assert out[1]["path"]["first"] and not out[0]["path"]["first"] and 1 in EP.anchors_for(out, u, {"stills": 0}, {})      # an act that opens on a graphic
        st = [{"t0": 0, "type": "graphic", "act": 1, "src": None, "move": "", "sign": 0, "fallback": False}, {"t0": 20, "type": "still", "act": 1, "src": 1, "move": "drift", "sign": out[1]["path"]["sign"], "fallback": False}]
        assert PATH.shown_report(st, out)["problems"] == []                                                             # ... and camera_shown passes on it

def test_lay_puts_the_place_first_once_and_never_on_footage_a_promise_or_a_scene(camera):
    pm = {"act": 1, "place": "your kitchen", "sign": 1, "first": True}
    sh = [{"type": "still", "prompt": "a cup", "path": pm}, {"type": "living", "prompt": "a cup", "path": pm}, {"type": "still", "prompt": "p", "path": pm, "promise": True},
          {"type": "kling", "prompt": "k", "path": pm, "anim": {}}, {"type": "still", "prompt": "f", "short": {"id": "S"}}, {"type": "graphic", "path": pm}]
    out = PATH.lay(sh)
    assert out[0]["prompt"] == PATH.sentence("your kitchen") + "a cup" and out[1]["prompt"].startswith("ONE PLACE FOR THIS ACT: your kitchen, the same light and weather as the shot before, seen at eye level. ")
    assert [o["prompt"] for o in out[2:5]] == ["p", "k", "f"] and [o["type"] for o in out] == [s["type"] for s in sh] and PATH.lay(out) == out      # idempotent; no type changes
    assert "prompt" not in out[5]                                                                                        # a graphic is no picture

def test_eye_level_at_the_source_and_the_old_rotation_with_the_switch_off(camera, setting):
    u = [{"text": f"In your kitchen {i}."} for i in range(12)]; mk = lambda: [{"type": "still", "prompt": "x"} for _ in u]
    with FMT.using("F1"): on = SPL.assign_anchors(mk(), u, "EPE")
    assert {s["pov"]["angle"] for s in on} == {"eye level"} and {s["pov"]["lens"] for s in on} <= set(SPL.LENSES[1:4]) and all(a["pov"]["lens"] != b["pov"]["lens"] for a, b in zip(on, on[1:]))
    with FMT.using("F2"): old = SPL.assign_anchors(mk(), u, "EPE")
    setting("CAMERA_PATH_ON", "FALSE")
    with FMT.using("F1"): off = SPL.assign_anchors(mk(), u, "EPE")
    assert off == old and len({s["pov"]["angle"] for s in off}) > 1                                                     # switched off, or a cut format: the rotation it was

def test_firsts_are_served_from_the_budget_first_and_beyond_it_when_it_is_used_up():
    sh = [{"type": "still"} for _ in range(10)]
    assert EP.anchor_shots(sh, 2, 99, opening=[0, 1]) == [0, 1] and EP.anchor_shots(sh, 2, 99, opening=[0, 1], firsts=[6]) == [0, 1, 6]      # the opening took the budget: the first still is added anyway
    a = EP.anchor_shots(sh, 3, 99, opening=[0], firsts=[6]); assert 6 in a and 0 in a and len(a) == 3                   # served right after the opening, from the budget

def test_the_asset_step_buys_an_acts_first_picture_with_no_budget_left(camera, tmp_path):
    u, t = _lines([(1, 20)] * 4 + [(2, 20)] * 4)
    with FMT.using("F1"): shots, _ = PATH.mark([{"type": "still", "prompt": f"p{i}"} for i in range(8)], u, t, {}, "EPA0")
    f = EP._assets(shots, u, str(tmp_path), "EPA0", budget=0)
    assert 4 in f["anchors"] and 4 in f["img"]                                                                            # the asset step calls the one helper: act 2's first picture is made

def test_the_stills_line_carries_one_picture_an_act_beyond_the_budget(camera, setting):
    from whatifs import costguard as CG
    n = lambda: [l for l in CG.lines("long") if l["key"] == "stills"][0]["n"]
    on = n(); setting("CAMERA_PATH_ON", "FALSE"); off = n()
    assert on - off == PATH.allowance(core.S("RUNTIME_MAX_SEC", float)) + 1 == 14                                           # at most the allowance + 1 of a nine-minute video

def test_the_camera_path_is_wired_owners_levers_protected_and_classified():
    assert REG.CHECK_OWNER["camera_path"] == "D6" and REG.CHECK_OWNER["camera_shown"] == "D6" and "whatifs/path.py" in REG.DEPTS["D6"]["wraps"]
    from tools import repair as RP; assert "whatifs/path.py" in RP.PROTECTED
    a, p = LV.LEVERS["ACT_MIN_S"], LV.LEVERS["PLACE_CHANGES_PER_MIN_MAX"]
    assert REG.may_change("D6", "ACT_MIN_S") and REG.may_change("D6", "PLACE_CHANGES_PER_MIN_MAX")
    assert (a["lo"], a["hi"], a["step"], a["checks"]) == (6, 30, 2, ("camera_path",)) and (p["lo"], p["hi"], p["step"], p["owner"], p["checks"]) == (0.5, 3, 0.25, "up", ("camera_path",))
    assert all(k not in RND.ORG_CHECKS and k in RND.metrics() for k in ("camera_path", "camera_shown")) and RND.SHOW_CHECKS == 82          # RB-U1-c: 62 + 2 (DRAWN-b: short_look, look_bar) + 3 (V4b: cliffhanger, psyche_tags, short_psyche) = 67 on the U1 stack. v12 DRAWN step 1: + drawn_plan; step 2: + drawn_shown. v12 V1c step 1: + viewer_floor; step 3: + makers_line; step 4: + one_story (pins moved BY DESIGN)  # GJ-J1 (v12 V5 step 12, miss 307): + evidence_first, moved by its MEASURED value  # MG-3: 72 -> 73 MEASURED on the merged tree (94 - 21; GJ-J7 13ff9b5 compilation_words, a show check)  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)
    assert (core.DEFAULTS["CAMERA_PATH_ON"][0], core.DEFAULTS["ACT_MIN_S"][0], core.DEFAULTS["PLACE_CHANGES_PER_MIN_MAX"][0]) == ("TRUE", "12", "1.5")

def test_the_render_draws_a_path_still_from_the_pool_in_its_direction_never_pull_or_roll(camera, setting):
    import random
    seen = set()
    for k in range(200):
        for e in ("calm", "high"):
            seen.add(RN.choose_move(random.Random(k), e, avoid=random.Random(k).choice(RN.CAMERA_MOVES), pool=PATH.MOVES))
            seen.add(RN.pick_move(random.Random(k).choice(("pull", "kb_roll", "drift", "orbit")), random.Random(k + 1), e, None, pool=PATH.MOVES))
    assert seen <= set(PATH.MOVES) and "pull" not in seen and "kb_roll" not in seen
    assert RN.choose_move(random.Random(1), "calm", avoid="drift", pool=("drift",)) == "drift" and RN.choose_move(random.Random(1), "high", pool=("whip_settle", "drift")) == "whip_settle"
    assert {RN.choose_move(random.Random(k), "high", pool=("drift", "handheld", "whip_settle")[:2]) for k in range(30)} == {"drift", "handheld"}      # none of the energy's: the pool without whip_settle
    for sg in (1, -1):
        for k in range(30):
            d = RN.camera_path("drift", 10, 832, 468, 640, 360, 1.0, random.Random(k), sign=sg); assert (d[-1][0] - d[0][0]) * sg > 0
            p = RN.camera_path("push_parallax", 10, 832, 468, 640, 360, 1.0, random.Random(k), sign=sg); assert p[-1][4] * sg > 0      # the parallax follows the sign too
    a = RN.camera_path("orbit", 6, 832, 468, 640, 360, 1.0, random.Random(5)); b = RN.camera_path("orbit", 6, 832, 468, 640, 360, 1.0, random.Random(5), sign=None); assert a == b

def test_a_gentle_camera_in_a_path_format_still_draws_and_records_a_move_of_the_pool(camera, setting, tmp_path):
    import cv2, numpy as np
    setting("CAMERA_MOTION", "gentle"); img = str(tmp_path / "i.png"); cv2.imwrite(img, (np.random.default_rng(1).random((360, 640, 3)) * 255).astype(np.uint8))
    signs = []; real_cp = RN.camera_path
    import functools
    monkeypatch_ = pytest.MonkeyPatch(); monkeypatch_.setattr(RN, "camera_path", functools.wraps(real_cp)(lambda *a, **k: (signs.append(k.get("sign")), real_cp(*a, **k))[1]))
    try:
        for k in range(4):
            RN._LAST["move"] = None; RN.parallax_segment(img, str(tmp_path / f"s{k}.mp4"), 3, seed=k, energy="high", sign=-1, pool=PATH.MOVES)
            assert RN._LAST["move"] in PATH.MOVES and RN._LAST["move"] != "whip_settle"
    finally: monkeypatch_.undo()
    assert signs == [-1] * 4                                                                                             # the direction reaches the camera
    RN._LAST["move"] = None; RN.parallax_segment(img, str(tmp_path / "v87.mp4"), 3, seed=1); assert RN._LAST["move"] is None      # without a pool: the v8.7 mover, as before

def test_no_clip_runs_into_an_acts_first_picture(camera, setting):
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])                                         # the motion ladder as the code ships it
    first = {"type": "still", "path": {"act": 2, "place": "p", "sign": 1, "first": True}}
    assert not MOT.plain(first) and MOT.plain({"type": "still", "path": {"act": 2, "first": False}})
    sp = [(0.0, 2.0), (2.0, 5.0), (5.0, 8.0)]
    assert MOT.room_s(0, [{"type": "living"}, first, {"type": "still"}], sp) == 2.0 and MOT.room_s(0, [{"type": "living"}, {"type": "still"}, {"type": "still"}], sp) == 8.0
    assert MOT.carry([0.0, 2.0, 5.0, 8.0], [{"type": "living"}, first, {"type": "still"}], {0: 3.0}) == [0.0, 2.0, 5.0, 8.0]      # the clip stops at the act break
    u, t = _lines([(1, 3), (2, 6), (2, 6)])
    out = MOT.place([{"type": "living"}, first, {"type": "still"}], u, t, {"living_s": 5})
    assert "buy" not in out[0] and out[0]["type"] == "still"                                                              # a living clip asked on an act's last line of 3 s is not bought across the break
    out = MOT.place([{"type": "living"}, {"type": "still"}, {"type": "still"}], u, t, {"living_s": 5}); assert out[0].get("buy") == 5      # without the break it runs on, as before

def _render_record(tmp_path, monkeypatch, setting, fail=None, shape=None):
    """A real `episode._render` of four lines in two acts (stopped where the segments are joined): line 2 is a 0.6-second first line of act 2 with a
    picture of its own; line 3 has none. `shape(shots)` may change the marked shots before the render. Returns (job, the shots)."""
    import cv2, numpy as np
    setting("ACT_MIN_S", "1")                                                                                             # two short acts that stay two acts
    u, t = _lines([(1, 2.0), (1, 2.0), (2, 0.6), (2, 2.0)])
    files = {"img": {}, "clips": {}}
    for i in (0, 2):
        files["img"][i] = str(tmp_path / f"img{i}.png"); cv2.imwrite(files["img"][i], (np.random.default_rng(i).random((360, 640, 3)) * 255).astype(np.uint8))
    with FMT.using("F1"):
        shots, _ = PATH.mark([{"type": "still", "prompt": "x"} for _ in u], u, t, {}, "EPREC")
        if shape is not None: shape(shots)
        class Stop(Exception): pass
        monkeypatch.setattr(RN, "concat", lambda segs, path: (_ for _ in ()).throw(Stop()))
        if fail is not None:
            real = RN.parallax_segment
            monkeypatch.setattr(RN, "parallax_segment", lambda img, p, *a, **k: (_ for _ in ()).throw(RuntimeError("planted")) if f"seg{fail:03d}" in p else real(img, p, *a, **k))
        job = EP.Job(files=files, shots=shots, units=u, vo=type("V", (), {"duration": t, "wav_path": ""})(), out=str(tmp_path), ep="EPREC", rx=[], d={}, fps=RN.fps())      # v12 DRAWN-b C10: "" = no file - the mouth flaps by the older rule
        with pytest.raises(Stop): EP._render(job)
    return job, shots

def test_the_render_records_act_src_move_sign_and_a_merged_first_line_hands_its_picture_on(camera, setting, tmp_path, monkeypatch):
    job, shots = _render_record(tmp_path, monkeypatch, setting)
    by = {}
    for m in job.segmeta: by.setdefault(m["i"], []).append(m)
    assert 2 not in by                                                                                                    # the 0.6-second line has no state of its own (no sub-second flash)
    assert all(m["src"] == 2 and m["act"] == 2 and m["sign"] == shots[3]["path"]["sign"] and m["move"] in PATH.MOVES and not m["fallback"] for m in by[3]), [(m["src"], m["act"], m["sign"], m["move"], m["fallback"], shots[3]["path"]) for m in by[3]]      # ... and hands its picture on
    assert all(m["src"] == 0 and m["act"] == 1 for m in by[0] + by[1])
    st = [{"t0": m["f0"] / RN.fps(), "type": m["type"], "act": m["act"], "src": m["src"], "move": m["move"], "sign": m["sign"], "fallback": m["fallback"]} for m in job.segmeta]
    assert PATH.shown_report(st, shots)["problems"] == []

def test_a_fallback_state_is_recorded_as_one_and_judged_for_its_picture_only(camera, setting, tmp_path, monkeypatch):
    job, shots = _render_record(tmp_path, monkeypatch, setting, fail=1)
    fb = [m for m in job.segmeta if m["i"] == 1]; assert fb and all(m["fallback"] and m["move"] == "" and m["src"] == 0 for m in fb), fb
    st = [{"t0": m["f0"] / RN.fps(), "type": m["type"], "act": m["act"], "src": m["src"], "move": m["move"], "sign": m["sign"], "fallback": m["fallback"]} for m in job.segmeta]
    assert PATH.shown_report(st, shots)["problems"] == []

def test_a_re_render_draws_a_path_state_with_its_sign_and_pool_and_rewrites_the_record(camera, setting, tmp_path, monkeypatch):
    job, shots = _render_record(tmp_path, monkeypatch, setting)
    seen = []; real = RN.parallax_segment
    monkeypatch.setattr(RN, "parallax_segment", lambda *a, **k: (seen.append(k), real(*a, **k))[1]); monkeypatch.setattr(job, "rebuild_video", lambda: None)
    for m in job.segmeta: m["move"] = "pull"                                                                             # a stale record
    job.rerender_times([job.segmeta[-1]["f0"] / RN.fps() + 0.5])
    redrawn = [m for m in job.segmeta if m["move"] != "pull"]
    assert redrawn and all(m["move"] in PATH.MOVES and not m["fallback"] for m in redrawn), job.segmeta
    assert seen and all(k.get("pool") == PATH.MOVES and k.get("sign") in (1, -1) for k in seen), seen

def _path_ctx(fmt="F1"):
    u, t = _lines([(1, 20), (2, 20), (3, 20)])
    with FMT.using(fmt):
        shots, _ = PATH.mark([{"type": "still", "prompt": "x", "pov": {"angle": "eye level"}} for _ in u], u, t, {"beats": [{"n": n, "visual_world": w} for n, w in ((1, "your kitchen"), (2, "your street"), (3, "the hill"))]}, "EPCK")
    shots = PATH.lay(shots)
    return {"d": {"format": fmt, "stills": 0}, "units": u, "shots": shots, "plan": {}, "total": t}

def test_check_camera_path_passes_fails_for_each_reason_and_says_na(camera, setting, monkeypatch):
    c = _path_ctx(); s, ev = CON.p_camera_path(c)
    assert s == CON.PASS and ev == "3 acts in 3 places (2 changes in 1.0 min, at most 3): your kitchen | your street | the hill; every picture at eye level; every act opens on its own picture", ev
    c = _path_ctx(); c["shots"][1].pop("path"); s, ev = CON.p_camera_path(c); assert s == CON.FAIL and "shot 1 of act 2 has no camera-path mark" in ev, ev
    c = _path_ctx(); monkeypatch.setattr(EP, "anchors_for", lambda *a, **k: []); s, ev = CON.p_camera_path(c); assert s == CON.FAIL and "act 1 would open on a picture made for another act" in ev, ev
    monkeypatch.undo(); setting("CAMERA_PATH_ON", "TRUE")
    c = _path_ctx(); c["shots"][0]["pov"]["angle"] = "high angle looking down"; s, ev = CON.p_camera_path(c); assert s == CON.FAIL and "not at eye level: 'high angle looking down'" in ev, ev
    c = _path_ctx(); [x.pop("pov") for x in c["shots"]]; s, ev = CON.p_camera_path(c); assert s == CON.PASS and "angle not assigned by code" in ev, ev
    c = _path_ctx(); c["shots"][2]["prompt"] = "a cup"; s, ev = CON.p_camera_path(c); assert s == CON.FAIL and "shot 2 does not hold the place of act 3" in ev, ev
    c = _path_ctx(); c["units"][1]["end"] = 25.0; c["units"][2].update(start=25.0); c["shots"][2]["path"] = dict(c["shots"][2]["path"], act=9)
    c["units"].append({"i": 3, "start": 55, "end": 60, "text": "x", "beat": 9, "speaker": "DIRECTOR", "tag": "none"}); c["shots"].append(dict(c["shots"][2])); c["total"] = 60
    s, ev = CON.p_camera_path(c); assert s == CON.FAIL and "the joins did not run" in ev, ev                              # an act of 5 s beside others
    setting("CAMERA_PATH_ON", "FALSE"); s, ev = CON.p_camera_path(_path_ctx()); assert s == CON.NA and "CAMERA_PATH_ON" in ev
    setting("CAMERA_PATH_ON", "TRUE"); s, ev = CON.p_camera_path(_path_ctx("F2")); assert s == CON.NA and ev == "format F2 cuts between its pictures"
    c = _path_ctx(); c["units"] = [{k: v for k, v in x.items() if k != "beat"} for x in c["units"]]; s, ev = CON.p_camera_path(c); assert s == CON.NA and ev == "made before the camera path"
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert stage["camera_path"] == "script" and stage["camera_shown"] == "final" and "camera_path" not in FMT.DEVICES

def test_check_camera_shown_judges_what_the_render_recorded_for_each_reason(camera, setting):
    c = _path_ctx(); sg = {s["path"]["act"]: s["path"]["sign"] for s in c["shots"]}
    st = lambda **k: dict({"t0": 21.0, "t1": 25.0, "i": 1, "type": "still", "act": 2, "src": 1, "move": "drift", "sign": sg[2], "fallback": False}, **k)
    c["path_states"] = [st()]; s, ev = CON.p_camera_shown(c); assert s == CON.PASS and ev == "1 still states in 1 acts: each showed a picture of its own act, at eye level, travelling one way (drift 1)", ev
    c["path_states"] = [st(src=0)]; s, ev = CON.p_camera_shown(c); assert s == CON.FAIL and "at 21.0 s act 2 showed a picture made for act 1" in ev, ev
    c["path_states"] = [st(move="pull")]; s, ev = CON.p_camera_shown(c); assert s == CON.FAIL and "moved backwards, rolled or was not recorded: 'pull'" in ev
    c["path_states"] = [st(move="")]; assert CON.p_camera_shown(c)[0] == CON.FAIL                                         # not recorded
    c["path_states"] = [st(sign=-sg[2])]; s, ev = CON.p_camera_shown(c); assert s == CON.FAIL and "against act 2's direction" in ev, ev
    c["path_states"] = [st(move="", sign=0, fallback=True)]; assert CON.p_camera_shown(c)[0] == CON.PASS                  # a fall-back state: its picture only
    c["path_states"] = [st(move="", sign=0, fallback=True, src=0)]; assert CON.p_camera_shown(c)[0] == CON.FAIL
    c["path_states"] = [st(type="kling", src=0, move="")]; s, ev = CON.p_camera_shown(c); assert s == CON.NA and "no still state carries an act" in ev      # a clip is not judged
    c2 = _path_ctx("F2"); c2["path_states"] = [st()]; assert CON.p_camera_shown(c2)[0] == CON.NA

def test_the_director_is_told_the_path_and_the_scenes_move_with_the_viewer(camera, setting):
    with FMT.using("F1"):
        n = ROOM._immersion_notes({"immersion": {}}); assert PATH.DIRECTOR in n and IM.director_rules() not in n
        fe = FE.instructions("director"); assert ("- " + PATH.DIRECTOR) in fe and "The studio/control room is a recurring home base" not in fe and "Visualize consequences whenever" not in fe
        assert "use the studio/control room for setup, debate, and verdict; " not in fe and "Director: use scenario visualizations" in fe
    with FMT.using("F3"): assert PATH.DIRECTOR in ROOM._immersion_notes({"immersion": {}})
    with FMT.using("F2"):
        n = ROOM._immersion_notes({"immersion": {}}); assert PATH.DIRECTOR not in n and IM.director_rules() in n; trial = FE.instructions("director")
        assert "The studio/control room is a recurring home base" in trial and "use the studio/control room for setup, debate, and verdict; " in trial
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F2"): assert FE.instructions("director") == trial                                                    # the trial's block byte for byte
    setting("ENDINGS_ON", "TRUE")
    u = [{"text": f"Line {i}.", "start": i * 5.0, "end": i * 5.0 + 4, "tag": "reveal" if i == 2 else "none"} for i in range(6)]
    mk = lambda: [{"type": "kling", "prompt": "k"}, {"type": "living", "prompt": "l"}] + [{"type": "still", "prompt": "s"} for _ in range(4)]
    for fmt, kl, lv in (("F1", PATH.KLING_MOTION, "first-person eye-level view, slow breathing sway"), ("F3", PATH.KLING_MOTION, PATH.WALK_LIVING), ("F2", "first-person camera mounted", "first-person eye-level view, slow breathing sway")):
        with FMT.using(fmt): out = IM.apply(mk(), u, {}, {"kling": 1}, "EPIM")
        assert all(s["motion"].startswith(kl) for s in out if s["type"] == "kling") and all(s["motion"].startswith(lv) for s in out if s["type"] == "living"), (fmt, out)

def test_an_acts_first_picture_that_cannot_be_made_stops_the_render_and_the_retry_buys_only_it(monkeypatch, setting):
    from tests import test_v12_opening_e2e as E2E, paid_calls as PC
    _start(monkeypatch, setting, "F1"); ep = OWN_IDS[3]; got = {}; real = EP._assets
    def assets(shots, units, out, ep_, **k):
        f = real(shots, units, out, ep_, **k); acts_ = sorted({s["path"]["act"] for s in shots if s.get("path")})
        lost = next(i for i, s in enumerate(shots) if (s.get("path") or {}).get("first") and s["path"]["act"] != acts_[0] and s["type"] == "still" and i in f["img"])
        f["img"].pop(lost); got.update(shots=shots, units=units, out=out, k=k, lost=lost); return f                    # that one picture failed twice
    monkeypatch.setattr(EP, "_assets", assets)
    with pytest.raises(RuntimeError, match=r"first picture could not be made - not rendering a film that opens an act on another act's picture"):
        EP.produce(E2E._slot(10), episode_id=ep)
    have = EP._load_assets(got["out"]); assert have and got["lost"] not in have["img"] and len(have["img"]) > 3 and have["clips"]      # what was made is saved
    c = PC.watch(monkeypatch); f = real(got["shots"], got["units"], got["out"], ep, budget=got["k"]["budget"], have=have, footage=got["k"].get("footage"))
    assert got["lost"] in f["img"] and c.get("image", 0) == 1 and not c.get("clip") and not c.get("clip_kling") and not c.get("image_ref"), dict(c)      # the retry buys that one picture and nothing else
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

# ------------------------------------------------------------------ 12. F3 "THE WALK" AS A ROW AND AN ARM (3.5) and the one-voice rules (3.3 d)
from whatifs import growth as GR, manage as MG
WALK = "[DIRECTOR] You open your door.\n[DIRECTOR] The street is full of floating cups.\n[DIRECTOR] You walk on past the bakery.\n[DIRECTOR] You are home."

def test_f3_is_a_row_that_is_on_with_its_own_texts_and_f1s_rubrics(endings):
    assert FMT.FORMATS["F3"]["status"] == "on" and FMT.FORMATS["F3"]["voices"] == ("DIRECTOR",)
    with FMT.using("F3"):
        assert (FMT.block("showrunner"), FMT.block("bible"), FMT.block("writer")) == (FMT.F3_SHOWRUNNER, FMT.F3_BIBLE, FMT.F3_WRITER)
        assert FMT.rubric("drafts") == FMT.F1_DRAFTS and FMT.rubric("jokes") == FMT.F1_JOKES
    assert "Where any rule, definition or example above names the Curious One, a guest, a second role, banter or a reaction line, it does not apply" in FMT.F3_WRITER
    assert FMT.F3_WRITER.endswith("END ON THE ARRIVAL: the last line says, in one sentence to 'you', what you now see differently. No question is needed, no ask, and nothing follows it.")
    with FMT.using("F1"): assert FMT.block("writer") == FMT.F1_WRITER and "NAMES its place in three or four words ('your bathroom', 'your street')." in FMT.F1_BIBLE
    with FMT.using("F2"): assert FMT.block("writer") == ""

def test_a_voice_outside_the_row_is_found_in_every_format_that_is_not_a_trial():
    assert FMT.kept_report(WALK + "\n[SKEPTIC] Wait, what?", "F3")["other_voices"] == ["SKEPTIC"]
    assert FMT.kept_report(WALK + "\nSKEPTIC: Wait.", "F3")["problems"] == ["a voice that is not part of this format speaks: SKEPTIC"]
    assert FMT.kept_report(WALK + "\n[SKEPTIC] Wait, what?", "F1")["other_voices"] == [] and FMT.kept_report(WALK + "\n[JUDGE] Order.", "F1")["other_voices"] == ["JUDGE"]

def test_one_voice_is_never_asked_for_a_second_role_and_is_told_of_none(endings, setting):
    f1_fe = None
    with FMT.using("F1"):
        assert any("one role barely speaks" in x for x in FE.check_script(WALK)["issues"]) and not FE.one_voice()
        f1_fe = {r: FE.instructions(r) for r in ("writer", "memo", "critic")}; f1_rb = GR.rhythm_brief({"blueprint": "b", "reactions": "few", "arc": "a"})
    with FMT.using("F3"):
        assert FE.one_voice() and FE.check_script(WALK)["ok"]
        w = FE.instructions("writer")
        for gone in ("- [SKEPTIC] =", "Reaction rules:", "- Delivery tags for the Curious One", "- Write natural back-and-forth", "- Alternate speakers", "The two of them are the whole show"):
            assert gone not in w, gone
        assert "The guide is the whole show: no second voice, no announcer." in w and "Label dialogue lines [DIRECTOR]. Use unlabelled" in w and "don't force both characters" not in w
        assert "Department memo: keep your advice consistent with the faceless presenter rule." in FE.instructions("memo")
        assert "Critic: assess whether the simulation escalates visually," in FE.instructions("critic")
        rb = GR.rhythm_brief({"blueprint": "b", "reactions": "few", "arc": "a"}); assert "Curious One reaction lines" not in rb and "MUSIC ARC: a." in rb
        for role in ("writer", "bible", "director", "critic", "showrunner", "memo"):                                    # V1c (the audit's F4): NO role of the walk is told of a second voice
            assert "Curious One" not in FE.instructions(role), (role, [l for l in FE.instructions(role).split("\n") if "Curious One" in l])
        assert "The Director talks like a calm expert friend. The guide is the whole show" in w and "never a child" not in w
    assert all(x in f1_fe["writer"] for x in ("- [SKEPTIC] =", "Reaction rules:")) and "Curious One reaction lines" in f1_rb      # F1 keeps both voices
    assert "Never claim either is a real scientist or expert. The Curious One is a young adult, never a child." in f1_fe["writer"]      # ... and both sentences of F4, byte for byte
    assert "The Director talks like a calm expert friend; the Curious One like a bright, honest friend. The two of them are the whole show" in f1_fe["writer"]
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F3"): assert not FE.one_voice()
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read(); assert 'banter="none (one voice)" if FE.one_voice() else' in src

def test_the_shares_are_60_20_20_and_a_live_sheet_is_moved_once_keeping_his_own_value(setting):
    assert [core.DEFAULTS[f"FORMAT_SHARE_F{k}"][0] for k in (1, 2, 3)] == ["60", "20", "20"]
    for k, v in (("FORMAT_SHARE_F1", "70"), ("FORMAT_SHARE_F2", "30"), ("FORMAT_SHARE_F3", "0"), ("V12V2B_MOVE_DONE", "")): setting(k, v)
    assert MG.v12v2b_upgrade(core.store()) == ["FORMAT_SHARE_F1", "FORMAT_SHARE_F2", "FORMAT_SHARE_F3"] and [core.S(f"FORMAT_SHARE_F{k}") for k in (1, 2, 3)] == ["60", "20", "20"]
    setting("FORMAT_SHARE_F1", "70"); assert MG.v12v2b_upgrade(core.store()) == [] and core.S("FORMAT_SHARE_F1") == "70"      # never twice
    setting("V12V2B_MOVE_DONE", ""); setting("FORMAT_SHARE_F1", "50"); setting("FORMAT_SHARE_F3", "0")
    assert MG.v12v2b_upgrade(core.store()) == ["FORMAT_SHARE_F3"] and core.S("FORMAT_SHARE_F1") == "50"                    # his own value stays
    import inspect; assert inspect.getsource(MG).count("try: v12v2b_upgrade(st)") == 2                                  # both setup sites
    assert [x[0] for x in MG.V12V2B_FLIPS] == ["FORMAT_SHARE_F1", "FORMAT_SHARE_F2", "FORMAT_SHARE_F3"]
    setting("FORMAT_SHARE_F1", "60"); setting("FORMAT_SHARE_F2", "20"); setting("FORMAT_SHARE_F3", "20"); assert FMT.shares() == {"F1": 60, "F2": 20, "F3": 20}

def test_the_offline_writer_of_f3_is_the_guide_alone_inside_the_scene_and_ends_on_its_arrival(inside, endings, setting):
    with FMT.using("F3"): text = json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]
    us = VO.parse_script(IN.line_beats(text)[0]); assert {u.speaker for u in us} == {"DIRECTOR"}
    r = IN.report(text, "F3"); assert r["share_pct"] >= 70 and r["problems"] == [], r
    assert FMT.ending_report(text, "F3")["problems"] == [] and text.endswith("[DIRECTOR] [close] You are home, and you see your street differently.")
    setting("ENDINGS_ON", "FALSE")
    with FMT.using("F3"): assert "SKEPTIC" in json.loads(FK.fake_reply("writer", "Write the narration. ~300 words"))["script"]      # switched off: as before

def test_a_whole_f3_production_is_one_voice_one_direction_ends_on_its_arrival_and_pays_no_format_call(monkeypatch, setting):
    from tests import test_v12_opening_e2e as E2E, paid_calls as PC
    _start(monkeypatch, setting, "F3"); ep = OWN_IDS[1]; marked = []; real_mark = PATH.mark; wp = _writer_prompts(monkeypatch)
    monkeypatch.setattr(PATH, "mark", lambda *a, **k: (marked.append(real_mark(*a, **k)), marked[-1])[1])
    c = PC.watch(monkeypatch); r = EP.produce(E2E._slot(10), episode_id=ep); led = _led(ep)
    tl = json.load(open(os.path.join(core.WORK, ep, "voice_timeline.json"))); assert {u["speaker"] for u in tl["units"]} == {"DIRECTOR"}      # one voice
    assert not c.get("text:format"), dict(c)                                                                               # no paid fix asks for a second role
    assert marked and len({p["sign"] for p in marked[-1][1]}) == 1 and led["camera_shown"][0] == "PASS", (marked[-1][1] if marked else None, led["camera_shown"])      # one direction
    assert led["format_ending"][0] == "PASS" and led["format_ending"][1].startswith("ends on its arrival: "), led["format_ending"]
    assert led["viewer_inside"][0] == "PASS" and led["format_kept"][0] == "PASS", (led["viewer_inside"], led["format_kept"])
    feats = [f for f in core.store().rows("Video_Features") if f["video_key"] == ep]; assert feats and json.loads(feats[0]["arm"])["format"] == "F3"      # the arm is on record
    assert wp and any("PALACE CITATIONS" in p for p in wp) and _cast_lines(wp) == set() and led["canon_in_brief"][0] == "PASS", (_cast_lines(wp), led.get("canon_in_brief"))      # no cast for the walk's writer (step 6)
    assert r.get("ok"), r
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

# ------------------------------------------------------------------ 13. THE SMALL DECISIONS (3.6): the Short's hook handed to the writers (129), no shape for a face (177), no cast outside a trial (77)
from whatifs import ladder as LAD, opening as OPEN, hooks as HOOKS, show as SH, data as DT, truth as TR, shorts2 as SH2
from whatifs.org import palace as PAL, canon as CANON
NAMES = ("Inspector Vale", "Dr. Grimm", "Nana Rosa", "The Archivist")

def test_a_shorts_hook_is_one_function_and_its_ladder_row_keeps_the_spoken_line():
    import inspect
    units = [{"text": "[DIRECTOR] [tension]  Your coffee   lifts out of the cup. It hangs there."}, {"text": "[DIRECTOR] Second."}]
    assert OPEN.hook_of(units) == "Your coffee lifts out of the cup. It hangs there." and OPEN.hook_of([]) == ""         # the FIRST unit, brackets removed, spaces made one
    assert 'hook_of((meta.get("timeline") or {}).get("units") or [])' in inspect.getsource(OPEN.manifest)              # the opening's manifest calls it ...
    assert 'hook_line=OPN.hook_of(v["timeline"].get("units") or [])' in inspect.getsource(SH2.run)                        # ... and so does the Short when it enters the ladder
    assert core.TABS["Ladder"][-2:] == ["hook_line", "votes"]                                                                         # a new column at the END of the tab (append-only)
    assert LAD.enter({"id": "SHHK1", "premise": "p", "hook": "you_pov"}, hook_line="Your coffee lifts.") and LAD.row("SHHK1")["hook_line"] == "Your coffee lifts."
    assert LAD.enter({"id": "SHHK2", "premise": "q", "hook": "countdown"}) and LAD.row("SHHK2")["hook_line"] == ""           # entered without it: none

def test_the_room_hands_the_rows_spoken_line_to_the_writer_and_nothing_without_it():
    LAD.enter({"id": "SHHK3", "premise": "p", "hook": "you_pov"}, hook_line="  Your coffee   lifts. "); LAD.enter({"id": "SHHK4", "premise": "q", "hook": "countdown"})
    s = ROOM.first_line_brief({"ladder": "SHHK3"})
    assert s == 'FIRST LINE (proven by real viewers; fixed): begin the narration with exactly this line, word for word: "Your coffee lifts." - then go on from it; do not say it again in other words.', s
    assert "you_pov" not in s and ROOM.first_line_brief({"ladder": "SHHK4"}) == "" and ROOM.first_line_brief({}) == "" and ROOM.first_line_brief({"ladder": "NOPE"}) == ""      # a row without the line, no ladder, no such row
    src = open(os.path.join(ROOT, "whatifs", "room.py"), encoding="utf-8").read(); assert "first_line_brief(spine), GR.rhythm_brief(" in src       # in the writer's brief, right after the promise

def test_a_real_offline_short_keeps_its_spoken_first_line_and_the_long_videos_writer_is_handed_it(monkeypatch, setting, tmp_path):
    """THE ROW AS THE CODE BUILDS IT: a whole offline Short through shorts2.run (the sweep's climb), then the room of the long video about it - stopped
    right after the room. The writer is handed the Short's spoken first sentence, never its archetype's name; a script that begins with it does not
    carry it twice."""
    from tests import test_v12_opening_e2e as E2E
    E2E._start(monkeypatch, setting); ep = OWN_IDS[4]; sid = "SH" + ep[2:]
    assert E2E.climb_shipped(ep, setting) is True          # the join: the climbed Short is made on the shipped cells (K1: only a fully checked Short goes out)
    row = LAD.row(sid); man = OPEN.fetch({"ladder": sid}, str(tmp_path))
    assert row["hook_line"] and row["hook_line"] == man["hook"] and row["hook"] in FMT.SHORT_HOOKS and row["hook"] not in row["hook_line"], (row.get("hook_line"), row.get("hook"), man.get("hook"))
    wp = _writer_prompts(monkeypatch)
    monkeypatch.setattr(OPEN, "fetch", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("stopped after the room (test)")))
    with pytest.raises(RuntimeError, match="stopped after the room"): EP.produce(E2E._slot(10), episode_id=ep)
    want = f'begin the narration with exactly this line, word for word: "{row["hook_line"]}"'
    assert wp and all(want in p for p in wp) and not any(f'"{row["hook"]}"' in p for p in wp), [p[:160] for p in wp][:2]      # every writer call is handed the line
    script = f"## BEAT 1\n[DIRECTOR] [tension] {row['hook_line']}\n[DIRECTOR] You put the cup down and it stays in the air."
    out, rec = HOOKS.run_hooks(script, {}, ep, str(tmp_path), proven={"line": row["hook_line"], "short": sid})
    assert out == script and rec["applied"] and rec["status"] == "applied"                                                   # it begins with it: the guard adds nothing, the line is said once
    out2, rec2 = HOOKS.run_hooks("## BEAT 1\n[DIRECTOR] You put the cup down.", {}, ep, str(tmp_path), proven={"line": row["hook_line"], "short": sid})
    assert out2.count(row["hook_line"]) == 1 and rec2["applied"]                                                              # it does not: the insert, as before
    for f in (ep, sid): shutil.rmtree(os.path.join(core.WORK, f), ignore_errors=True)

def test_the_witness_and_the_third_thumbnail_show_no_shape_and_the_widened_rule_catches_one():
    import re
    w = next(c for c in SH.character_rows() if c["id"] == "ARCHIVIST")
    assert w["visual"] == "seen in half light between the archive shelves: round glasses, ink-stained cuffs, a tired, kind face"
    t3 = DT.STRATEGIES["thumb"]["T3_silhouette"]                                                                              # the KEY stays: a row of tab Strategies on a live Sheet
    assert t3 == "Your own hands in the near foreground, first person, reaching toward the impossible scene. No person is shown."
    rule = next(r for r in TR.RETIRED if r["id"] == "presenter_silhouette")
    for bad in ("never fully seen: a silhouette behind shelves", "Silhouetted person, rim-lit, facing the impossible scene.", "A SILHOUETTE BEHIND the glass door"):
        assert re.search(rule["pattern"], bad), bad
    for ok in ("Big readable silhouettes. Cinematic noir lighting.", w["visual"], t3): assert not re.search(rule["pattern"], ok), ok
    TR.reset(); assert TR.issues() == []                                                                                       # nothing current names such a shape

def test_the_cast_is_left_out_of_a_writers_playbook_outside_a_trial_and_is_not_demanded():
    st = core.store(); PAL.ensure_seed(st=st); CANON.ensure_cast(st)
    k = PAL.item_id("seed:fmt.case_files")      # retired since 26 Dec 2026; brought back here as the owner could, the leaving-out still holds for it
    PAL.transition(k, "proposed", "owner", "brought back for this test"); PAL.transition(k, "accepted", "owner", "brought back for this test")
    rs = PAL.rows(st); cast = set(CANON.cast_ids()); by = {r["id"]: r for r in rs}
    assert len(cast) == 4 and all(any(n in by[i]["summary"] for n in NAMES) for i in cast)                                     # each cast item names its character
    for fmt in ("F1", "F3"):
        with FMT.using(fmt):
            left = CANON.cast_left_out("D4"); assert cast <= left and left - cast == {PAL.item_id("seed:fmt.case_files")} and CANON.cast_left_out("D5") == set()   # the writers' playbook only (U1 J 175: and the seed fmt.case_files)
            pb = PAL.playbook("D4", rs=rs, st=st, leave_out=left, record=False)
            assert pb["items"] and not cast & set(pb["items"]) and not [i for i in cast if f"[{i}]" in pb["text"] or by[i]["summary"] in pb["text"]], fmt      # no cast item, by id or by its line (DESIGN QUESTION 20)
            assert CANON.required(rs, "D4")["cast"] == [] and CANON.required(rs, "D4", fmt="F2")["cast"]                         # not demanded; the format named wins
    with FMT.using("F2"):
        assert CANON.cast_left_out("D4") == set()
        pb = PAL.playbook("D4", rs=rs, st=st, leave_out=CANON.cast_left_out("D4"), record=False)
        assert cast <= set(pb["items"]) and all(n in pb["text"] for n in NAMES) and set(CANON.required(rs, "D4")["cast"]) == cast      # the trial's writer: as before
    assert CANON.cast_left_out("D4", "") == set() and CANON.cast_left_out("D4", "F1") == CANON.cast_left_out("D4", "F3") >= cast and PAL.playbook("D4", rs=rs, st=st, record=False)["items"] == PAL.playbook("D4", rs=rs, st=st, record=False, leave_out=())["items"]
    from whatifs.org import runner as RU
    import inspect; assert "leave_out=CANON.cast_left_out(dept)" in inspect.getsource(RU.run)                                   # the runner's LOAD chooses the playbook with it

def test_the_format_is_picked_before_the_writers_run_loads_its_playbook():
    import inspect
    src = inspect.getsource(EP._stage_plan)
    assert src.index('if not took and "format" not in d: d["format"] = FMT.pick(ep, d)') < src.index('with FMT.using(d.get("format") or ""):') < src.index('room = ORG.work("D4", "write"')
    from whatifs import preview as PV
    p = inspect.getsource(PV)
    assert p.index('if "format" not in d: d["format"] = FMT.pick(draft, d)') < p.index('with FMT.using(d["format"]):') < p.index('room = ORG.work("D4", "draft"')
    assert 'if "format" not in draw: draw["format"] = FMT.pick(episode, draw)' in inspect.getsource(ROOM.run_room)          # the room keeps a format it is given

# ------------------------------------------------------------------ 14. THE SWEEP AND THE REHEARSAL WALK THE INSIDE OF THE FORMAT (3.10)
def _sweep_case(ep, fmt, rows):
    """A long video's row and its ledger as the gate writes them: rows = {check: (status, evidence)}."""
    core.store().append("Episodes", [{"episode_id": ep, "status": "SCHEDULED", "draw_json": json.dumps({"format": fmt})}])
    core.store().append("Feature_Ledger", [{"ts": "t", "episode_id": ep, "stage": "script", "feature": k, "status": s, "evidence": e} for k, (s, e) in rows.items()])

GOOD_F1 = {"viewer_inside": ("PASS", "14 of 16 sentences (87.5%) inside the scene (floor 50%); the longest run from outside 1 (limit 4); no act explains before it shows"),
           "format_ending": ("PASS", "ends on its question: 'would you keep it?'; no ask and no pointer in the tail; asks in this video: subscribe 1; removed by code: 0"),
           "camera_path": ("PASS", "2 acts in 2 places (1 changes in 1.2 min, at most 3): your bathroom | your street; every picture at eye level; every act opens on its own picture"),
           "camera_shown": ("PASS", "9 still states in 2 acts: each showed a picture of its own act, at eye level, travelling one way (drift 9)")}

def test_the_sweeps_judge_says_the_inside_of_the_format_held_and_holds_an_id_where_it_was_not_walked():
    from tools import sweep as SW
    _sweep_case("EPSW1", "F1", GOOD_F1); ok, w = SW.inside_of(core, "EPSW1")
    assert ok and w == ("inside the format held: F1; 87.5% of 16 sentences inside (floor 50%); 2 acts in 2 places (1 changes in 1.2 min, at most 3): your bathroom | your street; "
                        "ends on its question: 'would you keep it?'"), w
    assert re.search(r"([\d.]+)% of \d+ sentences inside", w).group(1) == "87.5"                                       # the block's watch line reads it
    _sweep_case("EPSW2", "F1", {k: v for k, v in GOOD_F1.items() if k != "camera_shown"}); ok, w = SW.inside_of(core, "EPSW2"); assert not ok and "camera_shown missing" in w, w
    _sweep_case("EPSW3", "F1", dict(GOOD_F1, camera_path=(CON.NA, "format F1 cuts between its pictures"))); ok, w = SW.inside_of(core, "EPSW3"); assert not ok and "camera_path N/A" in w, w      # 'not applicable' outside a trial is a failure
    trial_cut = dict(camera_path=(CON.NA, "format F2 cuts between its pictures"), camera_shown=(CON.NA, "format F2 cuts between its pictures"))
    _sweep_case("EPSW4", "F2", dict(GOOD_F1, format_ending=(CON.NA, "format F2 is a trial: its own devices judge its ending; no next topic is promised under the ladder"), **trial_cut))      # V1c (F3): changed by design
    ok, w = SW.inside_of(core, "EPSW4"); assert ok and w.endswith("; the trial cuts between its pictures; no next topic is promised under the ladder") and w.startswith("inside the format held: F2;"), w
    _sweep_case("EPSW4b", "F2", dict(GOOD_F1, format_ending=(CON.NA, "format F2 is a trial: its own devices judge its ending; it ends on a tease"), **trial_cut))
    ok, w = SW.inside_of(core, "EPSW4b"); assert ok and w.endswith("; the trial cuts between its pictures; it ends on a tease"), w
    _sweep_case("EPSW4c", "F2", dict(GOOD_F1, format_ending=(CON.NA, "format F2 ends on a tease"), **trial_cut))           # the OLD words are no trial's N/A any more
    ok, w = SW.inside_of(core, "EPSW4c"); assert not ok and "format_ending N/A" in w, w
    _sweep_case("EPSW5", "F2", dict(GOOD_F1, viewer_inside=(CON.NA, "INSIDE_ON is FALSE"))); ok, w = SW.inside_of(core, "EPSW5"); assert not ok and "viewer_inside N/A" in w, w      # a trial's voice is judged too
    _sweep_case("EPSW6", "F2", dict(GOOD_F1, format_ending=(CON.NA, "ENDINGS_ON is FALSE"))); assert not SW.inside_of(core, "EPSW6")[0]                         # only 'is a trial' is a trial's N/A
    _sweep_case("EPSW7", "", GOOD_F1); ok, w = SW.inside_of(core, "EPSW7"); assert not ok and "has no format" in w, w
    s = SW.summary([{"id": "a", "outcome": "ok", "inside": "inside the format held: F1"}, {"id": "b", "outcome": "odd", "inside": "inside the format held: F1"}, {"id": "c", "outcome": "ok"}])
    assert s["format_inside_held"] == 1                                                                                   # the counter: held AND the id good

def test_the_sweep_judges_every_long_video_and_every_rehearsal_and_the_rehearsal_asserts_and_prints_it():
    import inspect
    from tools import sweep as SW, rehearsal as RH
    src = inspect.getsource(SW.one)
    assert src.count('ok_i, res["inside"] = inside_of(core, ep)') == 2                                                     # the produce mode and the rehearsal mode
    assert 'if res["outcome"] == "ok":                                              # v12 V2b: THE SWEEP WALKS THE INSIDE OF THE FORMAT' in src
    assert 'if res["outcome"] == "ok":                                              # v12 V2b: the rehearsal\'s long video judged by the sweep\'s own words too' in src
    r = inspect.getsource(RH.run)
    assert 'ok12, said12 = inside12(core12, epid); assert ok12, ("the inside of the format did not hold", said12)' in r and 'print("inside the format:", said12[:420])' in r

# ------------------------------------------------------------------ 15. ASSERTIONS THE BREAK LIST FOUND MISSING (step 8, written before the first break run; each names its break)
def test_a_past_you_is_also_any_long_ed_word_that_is_not_a_present_verb():
    """S8-07: after 'you', a word of five or more letters ending in 'ed' is a memory even when it is not in the PAST list."""
    assert "climbed" not in IN.PAST and "aimed" not in IN.PAST
    for s in ("You climbed the stairs to the roof.", "You aimed the torch at the sky."):
        assert IN.past(s) and not IN.is_inside(s, "DIRECTOR", "F1"), s

def test_open_acts_leaves_a_timeline_without_beats_and_a_switched_off_rule_alone(inside, setting):
    """S8-19, S8-21: a timeline saved without beats, or the voice rule switched off, leaves every shot as it was - even a graphic on the first line."""
    units = [{"text": f"Line {i}.", "start": i * 3.0, "end": i * 3.0 + 2.5, "beat": b} for i, b in enumerate([1, 1, 2, 2])]
    shots = [{"type": t, "prompt": f"shot {i}", "graphic": {"kind": "counter"}} for i, t in enumerate(["graphic", "still", "graphic", "still"])]
    with FMT.using("F1"):
        assert [s["type"] for s in IN.open_acts(shots, units)] == ["still", "still", "still", "still"]                  # the rule at work: both beats open on a picture
        assert IN.open_acts(shots, [{k: v for k, v in u.items() if k != "beat"} for u in units]) == shots              # no beats: left alone
        setting("INSIDE_ON", "FALSE"); assert IN.open_acts(shots, units) == shots                                       # switched off: left alone

def test_both_camera_checks_say_why_they_are_not_applicable_without_a_format(camera):
    """S8-33: an episode without a format is N/A for its own reason, never in a cut format's words."""
    c = _path_ctx(); c["d"]["format"] = ""
    for f in (CON.p_camera_path, CON.p_camera_shown):
        s, ev = f(c); assert s == CON.NA and ev.startswith("no format on this episode"), (f.__name__, ev)

def test_check_camera_path_fails_when_the_changes_of_place_are_over_the_allowance(camera):
    """S8-34: five acts of 16 s in an 80-second film are four changes of place against an allowance of 3, none shorter than ACT_MIN_S - the joins did not
    run: FAIL (the second half of rule 5; the first half, an act shorter than ACT_MIN_S, is tested above)."""
    u, t = _lines([(b, 16) for b in range(1, 6)])
    shots = [{"type": "still", "prompt": PATH.sentence(f"place {b}") + "x", "pov": {"angle": "eye level"}, "path": {"act": b, "place": f"place {b}", "sign": 1, "first": True}} for b in range(1, 6)]
    assert t == 80 and PATH.allowance(t) == 3
    s, ev = CON.p_camera_path({"d": {"format": "F1", "stills": 0}, "units": u, "shots": shots, "plan": {}, "total": t})
    assert s == CON.FAIL and "5 acts, one shorter than 12 s or more than 3 changes of place: the joins did not run" in ev, ev

def test_check_format_ending_says_why_it_is_not_applicable_without_a_format(endings):
    """S8-40: no format on the episode is N/A for its own reason (N/A alone is also what a trial's ending gives)."""
    s, ev = CON.p_format_ending(ctx(J(GOOD1), "")); assert s == CON.NA and ev.startswith("no format on this episode"), ev

def test_the_arrival_may_speak_to_you_in_the_sentence_before_the_last(endings):
    """S8-57: F3's arrival finds 'you' in the last spoken line's LAST TWO sentences - a closing word after a 'you' sentence is an arrival too."""
    assert FMT.ending_report(J(GOOD1) + "\n[DIRECTOR] You turn the last corner. Home.", "F3")["problems"] == []
    p = FMT.ending_report(J(GOOD1) + "\n[DIRECTOR] The bakery is open. The street is quiet. Home.", "F3")["problems"]
    assert p and p[0].startswith("the last line is not the arrival"), p

def test_the_ending_fix_is_silent_when_the_ending_is_the_formats_and_says_the_arrival_in_the_walk(endings):
    """S8-58, S8-59: no ENDING FIX for an ending that is the format's; F3's fix words name the arrival, never the question."""
    with FMT.using("F1"): assert FMT.ending_issues(J(GOOD1 + ["[DIRECTOR] Would you keep it?"])) == []
    with FMT.using("F3"):
        assert FMT.ending_issues(J(no_foil(GOOD1) + ["[DIRECTOR] You are home, and you see your street differently."])) == []
        iss = FMT.ending_issues(J(no_foil(GOOD1) + ["[DIRECTOR] Subscribe for more."]))
        assert len(iss) == 1 and "the arrival: one sentence to 'you' saying what you now see differently" in iss[0] and "would you keep it" not in iss[0], iss

SEVEN_ASKS = [("Tap subscribe.", "subscribe"), ("Click the subscribe button.", "subscribe"), ("Turn on the notification bell.", "subscribe"), ("Leave a like.", "like"),
              ("Thumbs up if you would stay.", "like"), ("Share the video.", "share"), ("Follow the channel.", "comment")]

def test_seven_more_asks_each_recognised_only_by_its_own_pattern(endings):
    """S8-69 to S8-75: the sixteen asks of the memo reach eight of the fifteen patterns of cta.is_ask on their own; each of these seven reaches one of the
    other seven ALONE (measured: with that one pattern taken out, the sentence is no ask) - so every pattern has an assertion of its own."""
    assert [(s, k, CTA.is_ask(s)) for s, k in SEVEN_ASKS if CTA.is_ask(s) != k] == []

def test_the_one_helper_counts_the_living_and_kling_budget_and_the_opening():
    """S8-87, S8-88: episode.anchors_for hands anchor_shots EXACTLY the asset step's arguments - the budget d['stills'] + plan['living'] + plan['kling'] and
    the opening's lines - on a shot list where either one missing gives other pictures."""
    u = [{"start": i * 5.0, "end": i * 5.0 + 4.5, "text": f"Line {i}.", "beat": 1} for i in range(14)]
    sh = [{"type": "still"} for _ in u]; sh[12] = {"type": "living"}; sh[13] = {"type": "kling"}
    op = sorted(set(ROOM.opening_units(u))); want = EP.anchor_shots(sh, 5, opening=op)
    assert want != EP.anchor_shots(sh, 3, opening=op) and want != EP.anchor_shots(sh, 5, opening=[])                   # the case tells the three apart
    assert EP.anchors_for(sh, u, {"stills": 3}, {"living": 1, "kling": 1}) == want

def test_a_re_render_clears_the_fall_back_mark_when_the_picture_is_drawn_again(camera, setting, tmp_path, monkeypatch):
    """S8-89: a state that fell back and is re-drawn whole is no fall-back any more, and the move it was drawn with is recorded (DESIGN QUESTION 21 - WHICH
    move a fall-back state is re-drawn with - was settled by the finishing pass: section 16)."""
    real = RN.parallax_segment
    job, shots = _render_record(tmp_path, monkeypatch, setting, fail=1)
    fb = [m for m in job.segmeta if m["i"] == 1]; assert fb and all(m["fallback"] for m in fb), fb
    monkeypatch.setattr(RN, "parallax_segment", real); monkeypatch.setattr(job, "rebuild_video", lambda: None)
    job.rerender_times([fb[0]["f0"] / RN.fps() + 0.1])
    again = [m for m in job.segmeta if m["i"] == 1]; assert again and all(not m["fallback"] and m["move"] for m in again), again

def test_the_sweep_holds_a_trial_whose_camera_is_not_applicable_for_another_reason():
    """S8-116: a trial's camera checks may say N/A only in the words 'cuts between its pictures'."""
    from tools import sweep as SW
    _sweep_case("EPSW8", "F2", dict(GOOD_F1, format_ending=(CON.NA, "format F2 is a trial: its own devices judge its ending; no next topic is promised under the ladder"),
                                    camera_path=(CON.NA, "the camera path is switched off (CAMERA_PATH_ON)"), camera_shown=(CON.NA, "format F2 cuts between its pictures")))      # V1c (F3): changed by design
    ok, w = SW.inside_of(core, "EPSW8"); assert not ok and "camera_path N/A" in w and "format_ending" not in w, w

def test_each_rewrite_order_is_told_the_formats_asks_where_it_is_sent(endings, setting, monkeypatch):
    """S8-77 to S8-84: every place that sends a rewrite order carrying the asks - the human editor, the lengthening, the fact fix, the retention fix (called
    here) and the Owner's Cut (inside the room) - says the format's asks (F1 the one subscribe ask, F3 none); and the room places the asks at its three call sites."""
    import inspect
    seen = []
    def ask(task, system, prompt, **k):
        seen.append((task, str(system) + " " + str(prompt)))
        return {"issues": [{"severity": "wrong", "claim": "the cup", "correction": "the mug"}]} if task == "research" else {"script": ""}
    monkeypatch.setattr(ROOM, "ask", ask); setting("FACT_CHECK_ON", "TRUE"); setting("RETENTION_GATE_ON", "TRUE")
    monkeypatch.setattr(ROOM.GR, "retention_issues", lambda *a, **k: {"ok": False, "issues": ["the promise is not named"], "max_gap": 0})
    sc = {"script": "## BEAT 1\n[DIRECTOR] You wake up and your pillow is on the ceiling."}
    for fmt, words in (("F1", "the one subscribe ask"), ("F3", "no audience ask (there is none: add none)")):
        seen.clear()
        with FMT.using(fmt):
            ROOM.humanize(sc, "EPRW"); ROOM.extend({}, sc["script"], 10, "EPRW"); ROOM.fact_check({"premise": "p"}, sc, "EPRW"); ROOM.retention_pass(sc, "brief", "promise", "EPRW")
        got = {}
        for task, text in seen: got.setdefault(task, text)
        for task in ("humanize", "length", "factfix", "retention"): assert task in got and words in got[task], (fmt, task, got.get(task, "")[:300])
    src = inspect.getsource(ROOM._run_room)
    assert src.count("_place_asks(") == 3 and '"OWNER\'S CUT FIXES (the owner\'s own taste; apply all, keep every label, tag, \'## BEAT\' line, fact and " + FMT.asks_keep() + "): "' in src

def test_both_voice_calls_of_the_plan_stage_hand_the_beats_on():
    """S8-85: the narration made again after the writer lengthened a short script carries the beats too (the plan stage's second voice call)."""
    import inspect
    src = inspect.getsource(EP._stage_plan); after = src.split("longer = ROOM.extend(")[1]
    assert src.count("line_beats=vbeats") == 2 and src.count("line_beats=beats") == 0 and "clean, beat_marks, beats = _strip_beats(script)" in after and "voiced, vbeats = MAKER.attach(clean, beats, mk)" in after and "line_beats=vbeats" in after      # v12 V1c step 3 (THE PINNED CALLS (a), a pin moved BY DESIGN): the second voice is made from the lengthened script WITH his line attached again

def test_the_asset_step_buys_an_acts_first_picture_the_repetition_guard_would_not_pick(camera, tmp_path):
    """S4-44 (MISSED by the first break run): act 2 opens on shot 2 of 8, where the repetition guard puts no picture ([0, 4] without the act's first still)
    - the asset step asks the one helper, so act 2's first picture is made with a budget of 0."""
    u, t = _lines([(1, 20)] * 2 + [(2, 20)] * 6)
    with FMT.using("F1"): shots, _ = PATH.mark([{"type": "still", "prompt": f"p{i}"} for i in range(8)], u, t, {}, "EPA2")
    assert shots[2]["path"]["first"] and shots[2]["path"]["act"] == 2 and 2 not in EP.anchor_shots(shots, 0, opening=sorted(ROOM.opening_units(u)))      # the guard alone would not pick it
    f = EP._assets(shots, u, str(tmp_path), "EPA2", budget=0)
    assert 2 in f["anchors"] and 2 in f["img"], f["anchors"]

def test_in_the_walk_the_45_percent_rule_counts_the_guides_labels_only(endings):
    """S5-06 (MISSED by the first break run): a walk whose lines are mostly the foil's carries too few of the guide's labels - every other F3 script of
    these tests has the guide alone, where both counts are the same number."""
    s = "\n".join(["[DIRECTOR] You open your door."] * 3 + ["[SKEPTIC] Wait, what is that?"] * 5)
    with FMT.using("F3"):
        r = FE.check_script(s)
        assert not r["ok"] and r["labeled"] == 3 and r["issues"] == ["only 3 of 8 spoken lines carry a [DIRECTOR] or [SKEPTIC] label (need at least 45 percent)"], r

def test_with_the_endings_switched_off_the_format_block_of_every_format_is_as_before(setting):
    """S8-96 (MISSED by the first break run): ENDINGS_ON FALSE leaves the block of F1 and F3 as it was - the Shorts line, the story engine's ending, the
    speaker tag - not only a trial's, which is its own either way."""
    setting("ENDINGS_ON", "FALSE")
    for k in ("F1", "F2", "F3"):
        with FMT.using(k): assert FE._for_format(FE.REALITY_ENGINE) == FE.REALITY_ENGINE, k

# ------------------------------------------------------------------ 16. FINISHED BY FABLE (the finishing pass, A5): the faults the audit of the build found, each test written BEFORE its fix
def _states(job):
    return [{"t0": m["f0"] / RN.fps(), "type": m["type"], "act": m["act"], "src": m["src"], "move": m["move"], "sign": m["sign"], "fallback": m["fallback"]} for m in job.segmeta]

def test_a_fall_back_state_is_re_drawn_in_its_acts_direction_and_the_record_then_passes_camera_shown(camera, setting, tmp_path, monkeypatch):
    """FF1 (DESIGN QUESTION 21, settled): a state that FELL BACK was recorded with sign 0. When the quality control re-draws it, the direction is its
    ACT's (the shot's own `path` mark), the move comes from the path's pool, and the record's sign is REWRITTEN - so that check camera_shown, which
    reads the record after the repair, does not hold the paid video for the repair itself ('travelled against its act's direction')."""
    real = RN.parallax_segment
    job, shots = _render_record(tmp_path, monkeypatch, setting, fail=1)
    fb = [m for m in job.segmeta if m["i"] == 1]; assert fb and all(m["fallback"] and m["sign"] == 0 and m["act"] == 1 for m in fb), fb
    seen = []
    monkeypatch.setattr(RN, "parallax_segment", lambda *a, **k: (seen.append(k), real(*a, **k))[1]); monkeypatch.setattr(job, "rebuild_video", lambda: None)
    job.rerender_times([fb[0]["f0"] / RN.fps() + 0.1])
    want = shots[1]["path"]["sign"]; again = [m for m in job.segmeta if m["i"] == 1]
    assert PATH.shown_report(_states(job), shots)["problems"] == [], PATH.shown_report(_states(job), shots)["problems"]      # what the final gate reads after the repair
    assert again and all(not m["fallback"] and m["sign"] == want and m["move"] in PATH.MOVES for m in again), again          # the record says what was drawn
    assert seen and all(k.get("pool") == PATH.MOVES and k.get("sign") == want for k in seen), seen                           # every re-drawn state of act 1: its direction, the pool

def test_a_re_draw_that_fails_again_is_a_fall_back_with_no_direction_on_record(camera, setting, tmp_path, monkeypatch):
    """FF1: when the re-draw itself fails, the state is a fall-back again - move '', sign 0 - and is judged for its picture only."""
    job, shots = _render_record(tmp_path, monkeypatch, setting)
    monkeypatch.setattr(RN, "parallax_segment", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("planted")))
    monkeypatch.setattr(RN, "graphic_segment", lambda *a, **k: None); monkeypatch.setattr(job, "rebuild_video", lambda: None)
    job.rerender_times([job.segmeta[0]["f0"] / RN.fps() + 0.1])
    hit = [m for m in job.segmeta if m["fallback"]]
    assert hit and all(m["move"] == "" and m["sign"] == 0 for m in hit), hit
    assert PATH.shown_report(_states(job), shots)["problems"] == []

def test_a_clip_state_of_an_act_is_re_drawn_as_a_still_in_its_acts_direction(camera, setting, tmp_path, monkeypatch):
    """FF1: a state that played a clip is recorded with sign 0 too (a clip has no code-made move). Re-drawn as a still it travels in its act's
    direction, from the pool - never backwards, never rolled."""
    real = RN.parallax_segment
    job, shots = _render_record(tmp_path, monkeypatch, setting)
    clip = [m for m in job.segmeta if m["i"] == 3]; assert clip and all(m["act"] == 2 for m in clip)
    for m in clip: m.update(type="living", clip=True, move="", sign=0)                                                  # as the render records a clip's state
    seen = []
    monkeypatch.setattr(RN, "parallax_segment", lambda *a, **k: (seen.append(k), real(*a, **k))[1]); monkeypatch.setattr(job, "rebuild_video", lambda: None)
    job.rerender_times([(clip[-1]["f0"] + clip[-1]["nf"]) / RN.fps() - 0.05])                                           # the film's last moment: only line 3's states are within a second of it
    want = shots[3]["path"]["sign"]
    assert len(seen) == len(clip) and all(k.get("pool") == PATH.MOVES and k.get("sign") == want for k in seen), seen
    assert all(m["clip"] is False and m["move"] in PATH.MOVES and m["sign"] == want and not m["fallback"] for m in clip), clip

def test_a_cutaway_whose_art_is_gone_continues_the_picture_in_its_acts_direction(camera, setting, tmp_path, monkeypatch):
    """FF2: a reaction cutaway whose character art is gone when the film is rendered continues the picture before (drawn or absent). In a camera-path
    format that picture is a still of the act: it is drawn with the act's direction and the path's pool, like every other still of the act."""
    real = RN.parallax_segment; seen = {}
    monkeypatch.setattr(RN, "parallax_segment", lambda img, p, *a, **k: (seen.setdefault(os.path.basename(p), k), real(img, p, *a, **k))[1])
    job, shots = _render_record(tmp_path, monkeypatch, setting, shape=lambda sh: sh[1].update(type="reaction", speaker="SKEPTIC"))
    cut = {n: k for n, k in seen.items() if n.startswith("seg001")}
    assert job.absent >= 1 and cut, (job.absent, sorted(seen))                                                          # nobody is drawn: the picture before continues
    assert all(k.get("pool") == PATH.MOVES and k.get("sign") == shots[1]["path"]["sign"] for k in cut.values()), cut
    rec = [m for m in job.segmeta if m["i"] == 1]; assert rec and all(m["type"] == "reaction" and m["move"] == "" and not m["fallback"] for m in rec), rec      # the record: a cutaway, as 3.2 says

# ------------------------------------------------------------------ 17. V1c STEP 0 - THE AUDIT OF V2b: F2 (no real footage inside an act), F3 (a trial's ending said as it is), F4 (one voice)
from whatifs import stock as STK
from whatifs.org import inside as INS

def test_real_footage_inside_an_act_of_a_path_format_becomes_a_picture_of_the_act(camera, monkeypatch):
    """The audit's F2, decided (a) in V1c's 3.11: a stock shot on a 3-second line that does NOT open its beat, inside act 2 - after `mark` a still with its
    act's mark (BEFORE `first` is chosen), after `lay` its place sentence; rule 6 of plan_report holds a footage shot that stayed inside an act."""
    u, t = _lines([(1, 20), (2, 12), (2, 3), (2, 12)])
    sh = [{"type": "still", "prompt": "p0"}, {"type": "still", "prompt": "p1"}, {"type": "stock", "search": "ocean waves", "stock_s": 3.0, "prompt": ""}, {"type": "still", "prompt": "p3"}]
    said = []; real_log = PATH.log; monkeypatch.setattr(PATH, "log", lambda m, *a, **k: (said.append(str(m)), real_log(m, *a, **k))[1])
    with FMT.using("F1"):
        out, plan = PATH.mark(sh, u, t, {}, "EPF2")
        assert out[2]["type"] == "still" and "search" not in out[2] and "stock_s" not in out[2] and out[2]["path"]["act"] == 2 and not out[2]["path"]["first"], out[2]
        assert out[2]["prompt"] == u[2]["text"] and out[1]["path"]["first"]                                              # its prompt is its line; act 2 opens on its own first picture
        assert any(m == "camera path: 1 shot(s) of real footage became pictures of their act" for m in said), said
        laid = PATH.lay(out); assert laid[2]["prompt"].startswith(PATH.sentence(laid[2]["path"]["place"])), laid[2]["prompt"]
        firsts = [i for i, s in enumerate(laid) if s["path"]["first"]]
        assert PATH.plan_report(laid, u, t, firsts)["problems"] == []
        stayed = [dict(s) for s in laid]; stayed[2] = dict(stayed[2], type="stock", search="ocean waves")              # the conversion gone: the footage stays inside act 2
        assert "a shot of real footage stands inside act 2" in PATH.plan_report(stayed, u, t, firsts)["problems"]
    with FMT.using("F2"): assert PATH.mark(sh, u, t, {}, "EPF2") == (sh, [])                                              # a trial: footage is the stock rules' alone (the reality anchor)
    assert 'Never "stock" in this format: real footage is another place.' in PATH.director_rules()                      # the Director is told what code does

def test_the_stock_rules_and_the_camera_path_turn_footage_into_a_picture_by_one_function(monkeypatch, setting):
    """F2: stock.own is the ONE conversion - stock.shape's own and path.mark's (the same keys go, the prompt is its own or the line)."""
    assert STK.own({"type": "stock", "search": "x", "stock_s": 3.0, "prompt": "", "unit": 4}, {"text": "The sea rises."}) == {"type": "still", "prompt": "The sea rises.", "unit": 4}
    assert STK.own({"type": "stock", "search": "x", "prompt": "a harbour"}, {"text": "Line."})["prompt"] == "a harbour"
    seen = []; real_own = STK.own; monkeypatch.setattr(STK, "own", lambda s, u: (seen.append(u.get("text")), real_own(s, u))[1])
    u, t = _lines([(1, 3), (1, 3)]); out = STK.shape([{"type": "stock", "search": "x"}, {"type": "still"}], u, t)
    assert seen == [u[0]["text"]] and out[0] == {"type": "still", "prompt": u[0]["text"]}                               # never the first picture: shape converts it with own

def test_a_whole_f1_production_turns_a_planted_footage_shot_inside_an_act_into_a_picture_of_its_act(monkeypatch, setting):
    """F2's whole production (V1c 3.11; the design review's change 4 and round 2's corrections 1 and 2): the offline Director's footage never reaches path.mark
    (open issue 199), so ONE footage shot is PLANTED - a named tool of this test - by wrapping inside.open_acts, the last step before path.mark: the FIRST
    index >= 2 whose line does not open its beat, a still without short / promise / maker. TAKE says which index the plant took (0 = the first its rule finds;
    1 = the second, when the Animation Director took the first as a scene's slot - written down, never a changed assert)."""
    from tests import test_v12_opening_e2e as E2E
    TAKE = 0
    _start(monkeypatch, setting, "F1"); ep = OWN_IDS[5]; planted = []; real_open = INS.open_acts
    def plant(shots, units):
        out = real_open(shots, units)
        cand = [i for i in range(2, min(len(out), len(units))) if units[i].get("beat") == units[i - 1].get("beat") and out[i].get("type") == "still"
                and not (out[i].get("short") or out[i].get("promise") or out[i].get("maker"))]
        i = cand[TAKE]; out[i] = dict(out[i], type="stock", search="ocean waves", stock_s=3.0); planted.append(i)
        return out
    monkeypatch.setattr(INS, "open_acts", plant)
    said = []; real_log = PATH.log; monkeypatch.setattr(PATH, "log", lambda m, *a, **k: (said.append(str(m)), real_log(m, *a, **k))[1])
    fetched = []; monkeypatch.setattr(EP.M, "stock", lambda *a, **k: (fetched.append(a), None)[1])
    gate = {}; real_run = CON.run
    monkeypatch.setattr(CON, "run", lambda stage, c, *a, **k: (gate.__setitem__(stage, c), real_run(stage, c, *a, **k))[1])
    r = EP.produce(E2E._slot(10), episode_id=ep); led = _led(ep)
    assert planted, "nothing was planted"
    i = planted[-1]; shots = gate["script"]["shots"]
    assert any(re.match(r"camera path: (\d+) shot\(s\) of real footage became pictures of their act", m) and int(re.match(r"camera path: (\d+)", m).group(1)) >= 1 for m in said), said
    assert not shots[i].get("anim"), ("the Animation Director took the planted line: set TAKE = 1 and write it down", i)
    assert shots[i]["type"] != "stock" and "search" not in shots[i] and "stock_s" not in shots[i], shots[i]
    assert PATH.sentence(shots[i]["path"]["place"]) in str(shots[i].get("prompt") or ""), shots[i].get("prompt")
    assert led["camera_path"][0] == "PASS", led["camera_path"]
    assert fetched == [], fetched                                                                                         # media.stock was never called
    assert not [s for s in (gate["final"].get("path_states") or []) if s.get("type") == "stock"], gate["final"].get("path_states")      # no state of the film is real footage
    assert r.get("ok"), r
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

def test_a_whole_trial_without_the_ladder_says_it_ends_on_a_tease_and_its_script_holds_it(monkeypatch, setting):
    """The audit's F3: the judge and the record say what the film does - a trial with LADDER_ON FALSE ends on its tease, and the ledger says so."""
    from tests import test_v12_opening_e2e as E2E
    _start(monkeypatch, setting, "F2"); ep = OWN_IDS[6]; setting("LADDER_ON", "FALSE")
    r = EP.produce(E2E._slot(10), episode_id=ep); led = _led(ep)
    assert led["format_ending"] == (CON.NA, "format F2 is a trial: its own devices judge its ending; it ends on a tease"), led["format_ending"]
    script = json.load(open(os.path.join(core.WORK, ep, "plan.json")))["room"]["script"]["script"]
    assert led["end_tease"][0] == "PASS" and "next simulation" in script.lower(), (led.get("end_tease"), script[-300:])      # ... and its script holds its tease
    assert script.lower().count("next simulation") == 1, script[-300:]      # RULING_PR1D: ONCE (code put its own tease back a second time: 106.0 s, 6 punchlines needing 7)
    assert r.get("ok"), r
    shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

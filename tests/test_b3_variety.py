"""DESK B3+ (22 Dec 2026): each form-D Short takes another OPENING, STAKE and COUNT than the Shorts just before it. The code names a repeat for the
writer's existing fix rounds (formats.variety_issues, read by short_kept_issues alone); nothing here is a gate: a repeat that is left goes on. The
picks turn too: the kind of opening asked for (shorts2.hook_for), the outcome (formats.pick_outcome) and the scene (formats.fresh_scene). Fake mode."""
import datetime as dt
import json
import re
import pytest
from whatifs import contract as CON, core, fakes as FK, formats as FMT, shorthook as SHH, shorts2 as SH
from whatifs.org import shortseat as SEAT

NOW = dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc)
KINDS = ("if_flip", "if_command", "when", "number")      # the writing ruling, 22 Dec (pin moved BY DESIGN, was five): "this_here" is out
DAYS, MINUTES = ("Day 1", "Day 3", "Day 9"), ("1 minute", "4 minutes", "9 minutes")


@pytest.fixture(autouse=True)
def _no_slate(monkeypatch, tmp_path):
    """The desk, 22 Dec: the launch slate ships five rows and goes before the bank; these tests read the bank's order."""
    (tmp_path / "slate.json").write_text("[]", encoding="utf-8"); monkeypatch.setattr(SH, "SLATE_PATH", str(tmp_path / "slate.json"))


def sc(line, stake="home", labels=DAYS, last="The kettle is still warm."):
    """A small form-D script: what the variety check reads of it (the first line, the stake, the labels, the last line)."""
    return {"title": "What If Your House Moved?", "beats": [{"role": "condition", "line": line, "picture": "p", "stake": stake}]
            + [{"role": "count", "line": f"Step {i} is here.", "picture": "p", "label": x} for i, x in enumerate(labels)]
            + [{"role": "ending", "line": last, "picture": "p", "label": labels[-1]}]}


def made(sid, s, fmt="D", hook="when", turns=None, n=0, **f):
    """The row of a made Short with script `s` on the Sheet; returned as shorts2.history() gives it."""
    core.store().append("Specials", [dict({"ts": core.iso(NOW + dt.timedelta(minutes=n)), "id": sid, "kind": "short", "title": "t", "format": fmt, "status": "POSTED",
                                           "made": core.iso(NOW + dt.timedelta(minutes=n)), "premise": "p" + sid, "hook": hook, "script": "\n".join(FMT.short_lines(s)),
                                           "turns": FMT.turns_text(s, fmt) if turns is None else turns}, **f)])
    return next(r for r in SH.history() if r["id"] == sid)


# ------------------------------------------------------------------ what a script is read as
def test_the_opening_is_read_from_the_first_sentence():
    for line, kind in (("If gravity quit, your own breath could smother you.", "if_flip"), ("If the sea leaves your beach, get uphill fast.", "if_command"),
                       ("If the sky flashes, don't go to your window.", "if_command"), ("If your night sky turns red, charge your phone.", "if_command"),
                       ("If this happens, your street floats. Run now.", "if_flip"), ("When the Sun goes out, you won't notice.", "when"),
                       ("For one second Earth stops, and you don't.", "number"), ("At minus 89, your hot tea becomes a cloud.", "number"), ("Day 3 without sleep changes you.", "number"),
                       ("This moon lets you fly if you wear wings.", "this_here"), ("What if your shadow left?", "what_if"), ("Your house just got a storm.", "plain"), ("", "")):
        assert FMT.opening_of(line) == kind, (line, FMT.opening_of(line))


def test_the_count_is_read_from_its_labels():
    for labels, kind in ((("3", "2", "1"), "countdown"), (("60 seconds", "2 minutes"), "minutes"), (("Day 1", "Day 3"), "days"), (("1 year", "40 years"), "years"),
                         (("Step 1", "Step 2"), "steps"), (("10 tonnes", "50 tonnes"), "tonnes")):
        assert FMT.count_kind(sc("If x, y.", labels=labels)) == kind, labels
    assert FMT.count_kind({"beats": [{"role": "condition", "line": "x"}]}) == "" and FMT.count_kind({}) == ""


# ------------------------------------------------------------------ the brief
def test_d_has_four_openings_and_the_brief_names_the_one_drawn():
    assert FMT.short_hooks("D") == KINDS and all(FMT.SHORT_OPENINGS[k] for k in KINDS)
    for k in KINDS:
        b = FMT.short_brief("D", k)
        assert f"HOOK ARCHETYPE (for the first sentence): {k} - {FMT.SHORT_OPENINGS[k]}" in b and "may come later in the sentence" in FMT.SHORT_OPENINGS[k]
    assert "IF THIS" not in b and "in at most six words" in b and "What if ...?" in b and "says the condition AND its answer" in b      # JOB 56: the title is the what-if question (was "NEVER a question"). The top line is no longer one fixed frame


def test_the_brief_asks_for_a_stake_and_a_count_the_last_shorts_did_not_have():
    b = FMT.short_brief("D", "when"); line = next(x for x in b.splitlines() if x.startswith("STAKE"))
    assert all(f"{k} ({w})" in line for k, w in FMT.STAKES.items()) and "COUNT:" not in line, line                       # the first Short: every stake, any count
    assert '"stake": "' in b.split("JSON only:")[1]
    made("SV1", sc("When x, y.", "life", DAYS)); made("SV2", sc("If x, y.", "body", MINUTES), n=1)
    line = next(x for x in FMT.short_brief("D", "when").splitlines() if x.startswith("STAKE"))
    assert "life (" not in line and "body (" not in line and all(f"{k} (" in line for k in ("home", "day", "sight")) and "COUNT: not in minutes" in line, line


def test_other_forms_briefs_are_unchanged():
    made("SV1", sc("If x, y.", "life"), hook="if_flip")
    for f in ("S1", "S2", "S3", "A", "B", "C"):
        b = FMT.short_brief(f, "you_pov"); assert "STAKE (" not in b and '"stake"' not in b and "you_pov - " in b, f
        s = json.loads(FK.fake_reply("short_script", f"PREMISE: What if the Moon left?\nSHORT FORMAT: {f}\n"))
        assert FMT.variety_issues(s, f, SH.history()) == [] and FMT.turns_text(s, f) == "" and FMT.free_openings(f, SH.history()) == [], f
    assert "IF THIS ..." in FMT.short_brief("A") and "IF THIS ..." in FMT.short_brief("C")


# ------------------------------------------------------------------ the check: names every fault, passes five that differ
def test_variety_names_each_fault_and_passes_five_varied_shorts():
    name = lambda s, last: [i.split(":", 1)[0] for i in FMT.variety_issues(s, "D", last)]
    five = [sc("If gravity quit, your breath could smother you.", "life", MINUTES, "So sleep beside a fan."), sc("When days last an hour, you float.", "body", DAYS, "At the poles you still weigh the same."),
            sc("At minus 89, your tea becomes a cloud.", "home", ("Step 1", "Step 2"), "Spring needs one warm week."), sc("This moon lets you fly.", "sight", ("3", "2", "1"), "The landing is the hard part."),
            sc("If the sea leaves, get uphill fast.", "day", MINUTES, "The water knows the way back.")]
    last = []
    for i, s in enumerate(five):
        assert name(s, last) == [], (i, FMT.variety_issues(s, "D", last)); last.insert(0, made(f"SV{i}", s, n=i))
    assert name(sc("If rain fell up, your roof leaves."), last) == [], "the kind before the last two is free again"
    assert name(sc("This cloud sits on your roof.", "life", DAYS), last) == ["SAME OPENING AGAIN"]                              # one of the last two
    assert name(sc("When rain falls up, your roof leaves.", "sight", DAYS), last) == ["SAME STAKE AGAIN"]
    assert name(sc("When rain falls up, your roof leaves.", "money", DAYS), last) == ["NO STAKE"] == name(sc("When rain falls up, your roof leaves.", None, DAYS), last)
    assert name(sc("When rain falls up, your roof leaves.", "home", MINUTES), last) == ["SAME COUNT AGAIN"]                       # the last one's
    assert name(sc("When days turn, you float.", "body", DAYS), last) == ["SAME THREE AGAIN"]                                     # opening, stake and count of the fourth back
    assert name(sc("When rain falls up, your roof leaves.", "home", DAYS, "So sleep beside a window."), last) == ["SAME LAST LINE AGAIN"]                       # its first three words
    assert name(sc("When rain falls up, your roof leaves.", "home", DAYS, "Night after night, the hard part."), last) == ["SAME LAST LINE AGAIN"]             # its last three words
    assert name(sc("When rain falls up, you die at home.", "home", DAYS), last) == ["NOT THE STAKE IT NAMES"]
    assert name(sc("When rain falls up, you'd be killed.", "home", DAYS), last) == ["NOT THE STAKE IT NAMES"]
    assert name(sc("When rain falls up, your house won't survive.", "home", DAYS), last) == []                                    # the house's end is the home's stake, not the viewer's life
    say = FMT.variety_issues(sc("This cloud sits on your roof.", "life", DAYS), "D", last)[0]
    assert all(k in say for k in ("if_flip", "when", "number")) and "this_here -" not in say and "if_command -" not in say, say      # the instruction names the free kinds


def test_old_rows_without_turns_never_match():
    last = [made("SV0", sc("When x, y.", "home", DAYS), turns="", script="")]                                                      # nothing on record: nothing to be like
    assert FMT.variety_issues(sc("When rain falls up, your roof leaves.", "home", DAYS), "D", last) == []
    last = [{"id": "GONE", "format": "D", "hook": "when", "script": "Your cup is warm.\nIt stays."}, "not a row"]                    # a row the Sheet no longer has
    assert FMT.variety_issues(sc("When rain falls up, your roof leaves.", "home", DAYS), "D", last) == []


def test_a_sheet_that_cannot_be_read_costs_the_short_nothing(monkeypatch):
    def boom(): raise RuntimeError("quota")
    monkeypatch.setattr(SH, "_rows", boom)
    assert FMT.variety_issues(sc("When x, y."), "D", [{"id": "SV1", "script": "If x, y."}]) == [] and "STAKE" in FMT.short_brief("D", "when")


# ------------------------------------------------------------------ never a hold
def test_variety_is_never_in_the_gate():
    s = json.loads(FK.fake_reply("short_script", "PREMISE: What if a storm moved in?\nSHORT FORMAT: D\n"))
    a = made("SV1", sc("Your street is gone.", s["beats"][0]["stake"], DAYS, "One quiet road."), hook="when"); b = made("SV2", sc("Your roof has left.", s["beats"][0]["stake"], DAYS, "One quiet roof."), hook="when", n=1)
    assert FMT.variety_issues(s, "D", [b, a]), "the script repeats the last two"
    for hook in ("when", "if_flip"):                                                                                             # 'when' = the hook asked for by BOTH of the last two: a resumed Short
        r = FMT.short_kept_report(s, "D", hook, [b, a]); assert r["problems"] == [], r["problems"]
        assert CON.p_short_kept({"ep": "SV3", "short": {"script": s, "format": "D", "hook": hook, "last": [b, a], "text_only": True}})[0] == CON.PASS
        assert not [x for x in SHH.free_text(s, "D", "SV3", [b, a], hook) if x[0] == "short_kept"]
    two = [{"id": "SA", "format": "A", "hook": "you_pov"}, {"id": "SB", "format": "S1", "hook": "you_pov"}]                       # the other forms' pair rule stands
    s1 = json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left?\nSHORT FORMAT: S1\n"))
    assert any("must rotate" in p for p in FMT.short_kept_report(s1, "S1", "you_pov", two)["problems"])


def test_a_repeat_left_after_the_rounds_goes_on_and_the_log_says_it_once(monkeypatch):
    from whatifs import models as M
    a = made("SV1", sc("If a dog barks, your cup falls.", "home", DAYS, "One quiet road."), hook="if_flip")
    stuck = json.loads(FK.fake_reply("short_script", "PREMISE: What if a storm moved in?\nSHORT FORMAT: D\n")); stuck["beats"][0].update(line="If storms visit, your house bends.", stake="home")
    asked, said, real = [], [], M.ask
    monkeypatch.setattr(M, "ask_many", lambda jobs, **k: [json.loads(json.dumps(stuck)) for _ in jobs])
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: (asked.append(prompt) or json.loads(json.dumps(stuck))) if role == "short_writer" else real(role, system, prompt, **k))
    monkeypatch.setattr(SH, "_first_line_contest", lambda s, *a_, **k: s)
    monkeypatch.setattr(SH, "log", lambda m, *a_: said.append(m))
    out = SH.write({"premise": "What if a storm moved in?", "origin": "bench"}, "D", "when", "SV2", [a])
    assert out["beats"][0]["line"] == "If storms visit, your house bends." and 1 <= len(asked) <= SH.WRITE_FIX_TRIES, len(asked)
    assert "SAME OPENING AGAIN" in asked[0] and "SAME STAKE AGAIN" in asked[0]                                                     # the existing rounds were told, one instruction a fault
    assert len([m for m in said if "SAME OPENING AGAIN" in m]) == 1, said
    assert not [x for x in SHH.free_text(out, "D", "SV2", [a], "when") if x[0] == "short_kept"]                                    # and nothing holds it


# ------------------------------------------------------------------ its row says what it was
def test_turns_is_written_and_carried_on_a_second_try():
    s = sc("When x, y.", "home", MINUTES)
    rec = {}; assert SHH.before_spend(s, "D", "SV1", [], rec) == s and rec["turns"] == "stake=home;count=minutes"                  # the first line's score is switched off here: written all the same
    rec = {}; SHH.before_spend(s, "D", "SV1", [], rec, {"turns": "stake=day;count=years"}); assert rec["turns"] == "stake=day;count=years"
    rec = {}; SHH.before_spend(s, "D", "SV1", [], rec, {"turns": ""}); assert rec["turns"] == "stake=home;count=minutes"
    rec = {}; SHH.before_spend(s, "A", "SV1", [], rec); assert "turns" not in rec
    rec = {}; assert SHH.before_spend("no script", "D", "SV1", [], rec) == "no script" and rec == {}                                # never raises
    assert core.TABS["Specials"][-5] == "turns" and core.TABS["Specials"][-6] == "steps"      # order 1 of the last rows (pin moved BY DESIGN): + run at the end; LEARN D (pin moved BY DESIGN): + trial at the end; the hit join (pin moved BY DESIGN): + follow_of at the end; JOB 57 (pin moved BY DESIGN, was [-1] and [-2]): + slate at the end, after turns


# ------------------------------------------------------------------ the picks turn
def test_outcomes_never_twice_running():
    got = []
    for _ in range(30): got.append(FMT.pick_outcome(got[::-1][:8]))
    assert not [i for i in range(29) if got[i] == got[i + 1]] and set(got) == set(FMT.OUTCOMES), got


def test_the_opening_asked_for_is_none_the_last_two_shorts_said_and_the_four_take_equal_turns():
    LINE = {"if_flip": "If x, your y.", "if_command": "If x, run.", "when": "When x, y.", "number": "For one day, x."}
    hist, got = [], []
    for i in range(500):
        k = SH.hook_for("D", hist, f"SV{i}")["level"]; got.append(k)
        assert k not in [FMT.opening_of(h["script"]) for h in hist[:2]], (i, k)
        said = KINDS[(KINDS.index(k) + 1) % 4] if i % 4 == 3 else k                                                                 # one writer in four does not do what it was asked
        hist.insert(0, {"id": f"SV{i}", "format": "D", "hook": k, "script": LINE[said]})
    assert all(95 <= got.count(k) <= 155 for k in KINDS), {k: got.count(k) for k in KINDS}


def test_fresh_scene_moves_only_the_top_five(setting):
    st = core.store(); fam = ["F09_space", "F09_space", "F01_body", "F09_space", "F06_nature", "F07_places", "F09_space"]
    st.append("Premise_Bench", [{"bench_id": f"B{i}", "added": core.iso(), "status": "READY", "premise": f"What if thing {i} came?", "family": f, "combined": str(9 - i), "src": "judge"} for i, f in enumerate(fam)])
    st.append("Premise_Bench", [{"bench_id": "BU", "added": core.iso(), "status": "USED", "premise": "pSV1", "family": "F09_space", "combined": "9"}])
    order = lambda fmt="D": [b["bench_id"] for b in FMT.fresh_scene(fmt, [dict(b) for b in st.rows("Premise_Bench") if b["status"] == "READY"])]
    same = [f"B{i}" for i in range(7)]
    assert order() == same                                                                                                       # no Short before it
    made("SV1", sc("If x, y."))
    assert order() == ["B2", "B4", "B0", "B1", "B3", "B5", "B6"] and order("A") == same and order(None) == same                    # the sixth, fresh too, waits its turn
    assert SH.pick_topic(None, fmt="D")["bench_id"] == "B2" and SH.pick_topic(None, fmt="A")["bench_id"] == "B0"
    setting("WEEK_PICKS", json.dumps({"B1": core.iso()})); assert order()[:3] == ["B1", "B2", "B4"]                               # a topic HE picked is never put behind


def test_a_bench_whose_families_cannot_be_read_keeps_its_order(monkeypatch):
    def boom(): raise RuntimeError("quota")
    monkeypatch.setattr(SH, "_rows", boom); bench = [{"bench_id": "B0", "family": "F09_space"}, {"bench_id": "B1", "family": "F01_body"}]
    assert FMT.fresh_scene("D", bench) == bench                                                                                  # never a Short lost for its topic's order


def test_the_topic_order_is_left_alone_while_cold_start_asks_for_topics(monkeypatch):
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": core.iso(), "status": "READY", "premise": p, "family": f, "combined": str(9 - i), "src": "judge"}
                                          for i, (p, f) in enumerate((("What if the Sun left?", "F09_space"), ("What if rain burned?", "F06_nature"), ("pSV1", "F09_space")))])
    made("SV1", sc("If x, y.")); assert SH.pick_topic(None, fmt="D")["bench_id"] == "B1"
    monkeypatch.setattr(SH, "_cold", lambda: "topic"); assert SH.pick_topic(None, fmt="D")["bench_id"] == "B0"


# ------------------------------------------------------------------ the offline writer
def test_the_offline_writers_shorts_differ_too():
    hist = []
    for i in range(2):
        s = json.loads(FK.fake_reply("short_script", "PREMISE: What if a storm moved in?\nSHORT FORMAT: D\n" + ("EARLIER SHORTS (format: opener): " + " | ".join(f"D: {FMT.opener(h['script'])}" for h in hist) + "\n" if hist else "")))
        assert SEAT.script_issues(s, "D", hist) == [], (i, SEAT.script_issues(s, "D", hist)); hist.insert(0, made(f"SV{i}", s, n=i))
    assert re.match(r"[a-z=;]+$", FMT.turns_text(s, "D"))

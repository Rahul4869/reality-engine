"""JOB 57 (22 Dec 2026): THE LAUNCH SLATE. The first Shorts after the restart are ideas judged beforehand, each with its own title, first picture and
first sentence (whatifs/data/launch_slate.json; these tests use rows of their own). shorts2.pick_topic takes the slate's next row after a
winner's follow-up and before his own topic and the bench; the writer is told the fixed lines and the code puts them back where a script differs; the
row's id is kept on the Short's row (Specials "slate"), so a used row never comes back and a row a judge refused twice is passed over. Fake mode."""
import datetime as dt
import json
import os
import pytest
from whatifs import core, formats as FMT, fakes as FK, shorts2 as SH, topicgate as TPG
from whatifs.org import shortseat as SEAT

SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "launch_slate.json")      # the file in the repo
NOW = dt.datetime(2026, 12, 22, 6, 0, tzinfo=dt.timezone.utc)
ROWS = [{"id": "L1", "premise": "What if rain fell upward?", "title": "What If Rain Fell Up Over Your House?",
         "first_picture": "the man on his porch as raindrops rise from the grass into a grey sky", "first_sentence": "When rain falls up, your roof goes first.",
         "count_from": "1 minute", "count_to": "1 hour"},
        {"id": "L2", "premise": "What if the Moon came twice as close?", "title": "What If the Moon Came Twice As Close to You?",
         "first_picture": "a huge moon filling the kitchen window over the sink", "first_sentence": "If the Moon doubled in size, your sea would climb.",
         "count_from": "", "count_to": ""},
        {"id": "L3", "premise": "What if your shadow could not leave you at night?", "title": "What If Your Shadow Stayed All Night?",
         "first_picture": "a dark shadow standing up from a bedroom floor", "first_sentence": "This shadow stays awake, so you never sleep alone.",
         "count_from": "10 pm", "count_to": "6 am"}]


@pytest.fixture
def slate(tmp_path, monkeypatch):
    """Point shorts2 at a slate file of the test's own; returns a writer of its rows."""
    p = tmp_path / "launch_slate.json"; monkeypatch.setattr(SH, "SLATE_PATH", str(p), raising=False)
    def put(rows): p.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    put(ROWS); return put


def _bench(*premises, src="judge"):
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": core.iso(), "status": "READY", "premise": p, "family": "F06_nature", "combined": str(9 - i), "src": src}
                                          for i, p in enumerate(premises)])


def _own(setting):
    """His own topic waits on the bench (PART O O1: the desk that reads it back)."""
    for k in ("STRATEGY_ON", "OWNER_READBACK_ON", "TWO_SCREENS_ON"): setting(k, "TRUE")
    core.store().append("Premise_Bench", [{"bench_id": "OWN1", "added": core.iso(), "status": "READY", "premise": "What if trees could walk?", "family": "F06_nature",
                                           "combined": "5", "src": "owner", "source": "owner|7"}])


def _short(sid, slate_id, made=True, status="POSTED", n=0):
    t = core.iso(NOW + dt.timedelta(minutes=n))
    core.store().append("Specials", [{"ts": t, "id": sid, "kind": "short", "title": "t", "format": "D", "status": status, "made": t if made else "",
                                      "premise": "p" + sid, "hook": "when", "script": "Line one here.\nLine two here.", "slate": slate_id}])


# ------------------------------------------------------------------ the pick
def test_a_slate_row_wins_over_his_topic_and_the_bench(slate, setting):
    _bench("What if rain burned?"); _own(setting)
    assert SH.pick_topic(None, NOW, "D") == {"premise": "What if rain fell upward?", "origin": "slate", "slate_id": "L1", **{k: ROWS[0][k] for k in SH.SLATE_TEXT}}
    slate([]); assert SH.pick_topic(None, NOW, "D")["premise"] == "What if trees could walk?"                              # the slate done: his topic as before


def test_a_winners_follow_up_wins_over_the_slate(slate):
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHWIN", "kind": "short", "title": "Win", "format": "D", "status": "POSTED", "made": core.iso(NOW),
                                      "premise": "What if snow were hot?", "script": "Snow burns.\nIt ends."}])
    t = SH.pick_topic({"video_key": "SHWIN", "premise": "What if snow were hot?"}, NOW, "D")
    assert t["origin"] == "breakout" and t["follow_of"] == "SHWIN" and "slate_id" not in t


def test_a_used_row_never_returns_also_after_a_restart(slate):
    _short("SH1", "L1")                                                                                                     # made: on the Sheet, so a restart reads it too
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L2"
    _short("SH2", "L2", status="HELD (his word: not this one)", n=1)                                                       # made and kept back: used all the same
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L3"
    _short("SH3", "L3", n=2); assert SH.pick_topic(None, NOW, "D") is None or SH.pick_topic(None, NOW, "D").get("origin") != "slate"


def test_a_row_the_gate_held_is_tried_once_more_then_passed_over_with_one_line(slate, monkeypatch):
    said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    _short("SH1", "L1", made=False, status="HELD (short_open)")
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L1" and not said                                                  # once more
    _short("SHX", "L1", made=False, status="FAILED (the voice broke)", n=1); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L1" and not said      # a job that broke off is no try (the desk, 22 Dec, 4b; BY DESIGN)
    _short("SH2", "L1", made=False, status="HELD (short_shape)", n=2)
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L2"                                                                # twice: the next row, never blocked
    assert len([m for m in said if "L1" in m]) == 1 and "refused by a judge 2 times (SH1, SH2)" in said[0], said


def test_a_bad_row_is_passed_over_never_a_stop(slate, monkeypatch):
    said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    slate([dict(ROWS[0], first_sentence="When rain falls up over every single roof in your quiet little town tonight, it goes."), ROWS[1]])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L2" and any("L1 is passed over" in m and "words" in m for m in said), said


def test_an_empty_or_broken_file_is_todays_choice_unchanged(slate, monkeypatch):
    _bench("What if rain burned?", "What if snow sang?")
    said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    want = {"premise": "What if rain burned?", "origin": "bench", "bench_id": "B0"}
    slate([]); assert SH.pick_topic(None, NOW, "D") == want and not said                                                    # empty: no word at all
    for broken in ("[{", '{"id": "L1"}', '["not a row"]'):
        said.clear(); slate(broken); assert SH.pick_topic(None, NOW, "D") == want
        assert len([m for m in said if "launch slate was not read" in m]) == 1, (broken, said)                             # one WARN line, never a crash
    said.clear(); monkeypatch.setattr(SH, "SLATE_PATH", "/nowhere/launch_slate.json", raising=False); assert SH.pick_topic(None, NOW, "D") == want
    assert len([m for m in said if "launch slate was not read" in m]) == 1


def test_another_form_leaves_the_slate_waiting(slate):
    _bench("What if rain burned?")
    assert SH.pick_topic(None, NOW, "A")["origin"] == "bench"                                                               # its fixed lines are written for form D
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "L1"                                                                # still the first row


# ------------------------------------------------------------------ the writer gets the fixed lines
def test_the_brief_tells_the_fixed_lines_and_drops_what_they_replace():
    pin = {k: ROWS[0][k] for k in SH.SLATE_TEXT}
    b = FMT.short_brief("D", "when", ["your house just"], outcome="survives", fixed=pin)
    for k in ("title", "first_sentence", "first_picture", "count_from", "count_to"): assert f'"{pin[k]}"' in b, k
    assert "WORD FOR WORD" in b and "HOOK ARCHETYPE" not in b and "STAY AWAY FROM THESE OPENERS" not in b and "OUTCOME (the code picked it" not in b
    plain = FMT.short_brief("D", "when", ["your house just"], outcome="survives")
    assert "FIXED BY THE CODE" not in plain and plain == FMT.short_brief("D", "when", ["your house just"], outcome="survives", fixed={})      # no slate: the brief as before
    assert "FIXED BY THE CODE" not in FMT.short_brief("A", "you_pov", fixed=pin)                                           # only form D's brief takes them


def test_the_script_says_the_fixed_scene_1_title_and_count(monkeypatch):
    from whatifs import models as M
    asked, said = [], []; real = M.ask_many
    monkeypatch.setattr(M, "ask_many", lambda jobs, **k: asked.extend(jobs) or real(jobs, **k))
    monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    topic = {"premise": ROWS[0]["premise"], "origin": "slate", "slate_id": "L1", **{k: ROWS[0][k] for k in SH.SLATE_TEXT}}
    out = SH.write(topic, "D", "when", "SHL1", [])
    assert out["title"] == ROWS[0]["title"] and out["beats"][0]["line"] == ROWS[0]["first_sentence"] and out["beats"][0]["picture"] == ROWS[0]["first_picture"]
    count = [b for b in out["beats"] if b.get("role") == "count"]
    assert count[0]["label"] == "1 minute" and out["beats"][-1]["label"] == "1 hour"
    assert asked and all("FIXED BY THE CODE" in j["system"] for j in asked) and len({j["prompt"] for j in asked}) == len(asked)      # the contest's scripts differ in the rest
    assert any("launch slate's" in m and "put back" in m for m in said), said                                               # free, and logged
    plain = SH.write({"premise": ROWS[0]["premise"], "origin": "bench"}, "D", "when", "SHL2", [])
    assert plain["title"] != ROWS[0]["title"] and plain["beats"][0]["line"] != ROWS[0]["first_sentence"]                     # any other topic: the writer's own


def test_the_fixed_texts_are_put_back_only_where_they_differ():
    pin = {k: ROWS[0][k] for k in SH.SLATE_TEXT}
    s = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n"))
    assert set(SH._pin_slate(s, pin, "SHL3", "x")) == {"title", "first sentence", "first picture", "count start", "count end"}
    assert SH._pin_slate(s, pin, "SHL3", "x") == []                                                                          # twice = once
    assert SH._pin_slate(s, {}, "SHL3", "x") == [] and SH._pin_slate("no script", pin, "SHL3", "x") == []                    # never raises
    no_count = dict(pin, count_from="", count_to=""); s2 = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n"))
    labels = [b.get("label") for b in s2["beats"]]; SH._pin_slate(s2, no_count, "SHL3", "x"); assert [b.get("label") for b in s2["beats"]] == labels


# ------------------------------------------------------------------ the row's checks
def test_a_row_that_breaks_the_opening_rules_is_red():
    assert all(SH.slate_issues(r) == [] for r in ROWS), [SH.slate_issues(r) for r in ROWS]
    bad = {"words": dict(ROWS[0], first_sentence="When rain falls up over all of the roofs in your quiet town, it goes."),
           "sentence": dict(ROWS[0], first_sentence="Rain falls up. Your roof goes first."),
           "greeting": dict(ROWS[0], first_sentence="Hey guys, rain now falls up today."),
           "stay-away": dict(ROWS[0], first_sentence="When rain falls up, your skin melts first."),
           "city": dict(ROWS[0], title="What If Rain Fell Up Over You in London?"),
           "statement": dict(ROWS[0], title="Rain Falls Up Over Your House"),      # the desk, 22 Dec: form D's title is the plain what-if question (JOB 56)
           "another question": dict(ROWS[0], title="Would Your Roof Survive Rain Falling Up?"),
           "long title": dict(ROWS[0], title="What If Rain Fell Up Over Your House And Then Over The Whole Long Street?"),
           "one end": dict(ROWS[0], count_to=""), "empty": dict(ROWS[0], first_picture=" "), "not ascii": dict(ROWS[0], title="What If Rain Fell Up \u2014 Over Your House?"),
           "not text": dict(ROWS[0], count_from=5)}
    for name, row in bad.items(): assert SH.slate_issues(row), name
    assert SH.slate_issues("a row") == ["the row is not an object"]


def test_the_shipped_file_passes_every_check():
    """THE CHECK ON THE DAY'S FILE: every row of the slate in the repo passes the topic gate's free step 0 and the opening rules (red here, never a
    silent stop on the day), its ids are unique, and no two rows open with the same three words (the look-alike guard would hold the second)."""
    with open(SHIPPED, encoding="utf-8") as f: raw = f.read()
    rows = json.loads(raw); assert isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
    assert raw.isascii() and "\r" not in raw
    for r in rows:
        seven = {"id", "premise", "title", "first_picture", "first_sentence", "count_from", "count_to"}
        assert seven <= set(r) <= seven | set(SH.SLATE_MORE + SH.SLATE_FILE), r.get("id")                 # the desk, 22 Dec: and what a row may bring beside them
        assert SH.slate_issues(r) == [], (r.get("id"), SH.slate_issues(r))
        assert TPG.step0(r["title"], r["first_sentence"], r["premise"])[0] == ""
    ids = [r["id"] for r in rows]; assert len(ids) == len(set(ids))
    opens = [FMT.opener(r["first_sentence"]) for r in rows]; assert len(opens) == len(set(opens)), opens
    assert SH.launch_slate(SHIPPED) == rows


def test_the_rows_of_this_test_differ_as_the_shipped_check_asks():
    opens = [FMT.opener(r["first_sentence"]) for r in ROWS]; assert len(opens) == len(set(opens))
    assert [SEAT.hook({"beats": [{"line": r["first_sentence"]}]}) for r in ROWS] == [r["first_sentence"] for r in ROWS]


# ------------------------------------------------------------------ the row keeps its id; four jobs that broke off through the real run
def test_the_shorts_row_keeps_the_slate_id_and_the_fourth_crash_moves_on(slate, setting, monkeypatch):
    from whatifs import launch as LA, looks as LK, publicdoor as DOOR, notify as NT
    setting("SHORT_NEXT_BEST_ON", "FALSE")          # the open rows, row 4 (23 Dec 2026): this test is about crashes; the offline writer's stand-in counts "1 minute, Day 2 ..." between this row's two ends, which the hard rules now rightly refuse before any voice
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "lock_state", lambda: "off")
    monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "D"); monkeypatch.setattr(LK, "ready", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, ""))
    def voice(*a, **k): raise RuntimeError("the test stops at the first spend")
    monkeypatch.setattr(SH, "voice", voice)
    seen = []
    for i in range(5):
        SH.run(force=True, publish=False, now=NOW + dt.timedelta(hours=i))
        row = [r for r in core.store().rows("Specials") if r.get("kind") == "short"][-1]; seen.append((row["slate"], row["premise"], row["status"][:6]))
    assert [s[0] for s in seen] == ["L1"] * 4 + ["L2"] and seen[0][1] == ROWS[0]["premise"] and seen[4][1] == ROWS[1]["premise"], seen      # SLATE_CRASHES (BY DESIGN; was two of any end)
    assert all(s[2] == "FAILED" for s in seen), seen


def test_origin_slate_is_an_ordinary_topic_for_its_readers():
    """The readers of a topic's origin (listed in DUET/REPORT_JOB_57.md): the brain takes "slate" as one more level, the seed adds no hints beside fixed
    lines, the ladder and the make-up count read no origin (the make-up counts the cadence's SH rows), the topic gate at the voice reads the premise."""
    import inspect
    from whatifs import brain as BR, seedbook as SEED, shorthook as SHH
    t = {"premise": ROWS[0]["premise"], "origin": "slate", "slate_id": "L1", **{k: ROWS[0][k] for k in SH.SLATE_TEXT}}
    BR.tag("SHL9", "short", title="t", premise=t["premise"], hook="when", sec=50, lead="D", origin="slate")
    assert [r["origin"] for r in core.store().rows("Video_Features") if r["video_key"] == "SHL9"] == ["slate"]
    assert SEED.hints(t) == ""
    assert 'topic.get("origin") in ("bench", "viewer", "slate")' in inspect.getsource(SH.run)                              # a slate premise that also waits on the bench is marked USED
    assert SHH.topic_held({"title": t["title"], "beats": [{"line": t["first_sentence"]}]}, "SHL9", t) == []                  # the topic gate (unproven here: its word only)
    assert core.TABS["Specials"][-4:] == ["slate", "follow_of", "trial", "run"]      # order 1 of the last rows (pin moved BY DESIGN): + run at the end; LEARN D (pin moved BY DESIGN): + trial at the end; the hit join (pin moved BY DESIGN): + follow_of at the end


def test_no_writers_round_is_paid_for_what_the_code_puts_back(monkeypatch):
    """A fixed first sentence of 10 words passes the opening rules (SHORT_HOOK_WORDS_MAX) but is above the writer's aim: the rounds are never asked to
    shorten it (the code would put it back); the short gate still judges it at the voice, where the opening retry may shorten it."""
    from whatifs import models as M
    row = dict(ROWS[0], first_sentence="When rain falls up tonight, your roof goes first, then you.")
    assert SH.slate_issues(row) == [] and len(row["first_sentence"].split()) > SEAT.hook_words()
    asked = []; real = M.ask
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: (asked.append(prompt) if role == "short_writer" else None) or real(role, system, prompt, **k))
    topic = {"premise": row["premise"], "origin": "slate", "slate_id": "L1", **{k: row[k] for k in SH.SLATE_TEXT}}
    out = SH.write(topic, "D", "when", "SHL4", [])
    assert out["beats"][0]["line"] == row["first_sentence"] and not [p for p in asked if "THE HOOK:" in p], asked
    assert any(i.startswith("THE HOOK:") for i in SEAT.script_issues(out, "D", [])) and not [i for i in SH._slate_free(SEAT.script_issues(out, "D", []), SH.slate_fixed(topic)) if i.startswith("THE HOOK:")]
    assert SH._slate_free(["THE HOOK: x", "PLAIN WORDS: y"], {}) == ["THE HOOK: x", "PLAIN WORDS: y"]                          # any other topic: every problem, as before

"""v12 B8 step 14b - the optimizer (MISS3 (c)): ONE reflective rewrite of one card's rule text a week, live only through a duel its examined judge scores.
Proven by FAKE contests, a fake site (briefs, writer, code gates, judge) and a counted `ask`: no model is called, no clock, no randomness."""
import datetime as dt
import pytest
from whatifs import core, models as MDL, costguard as CG, governor as GOV
from whatifs.core import store
from whatifs.org import learning as LRN, exam as EX

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)
NEWTEXT = "NEWTEXT: open on the stake in the first line, in plain words a stranger follows, before any background"


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def K(card, i, win="fable", lose="opus", now=NOW):
    return LRN.contest(card, f"E{i}", win, lose, "jury", "the opening names the stake in its first line", st=store(), now=now)


def widen(card, n=8, now=NOW, lose_one=False, lose=0):
    """n two-maker contests of `card`, the strong maker winning all (all but one with lose_one, all but `lose` with lose)."""
    lose = lose or (1 if lose_one else 0)
    for i in range(n): K(card, f"{card}{i}", win="opus" if i < lose else "fable", lose="fable" if i < lose else "opus", now=now)


class Rig:
    def __init__(self, mp, prefer="new", gates=(), exam=True, money=True):
        self.asks, self.judged = [], []
        mp.setattr(MDL, "ask", lambda role, *a, **k: (self.asks.append(role), {"text": NEWTEXT})[1])
        if exam is not None: mp.setattr(EX, "passes", lambda card, now=None: exam)      # None = the REAL gate (RUL-GJ J12-1: the exam of the card's judge, EXAM_OF)
        mp.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (money, "ok" if money else "paused: no room"))
        self.site = {"briefs": lambda n: [f"brief{i}" for i in range(n)], "write": lambda b, text, ep: f"{b}|{text}", "gates": lambda d: list(gates), "judge": self._judge}
        self.prefer = prefer
        for c in ("hook", "title", "short"): mp.setitem(LRN.OPT_SITES, c, self.site)

    def _judge(self, a, b, ep):
        self.judged.append(ep)
        if self.prefer == "tie": return None
        new_first = "NEWTEXT" in a
        return "first" if new_first == (self.prefer == "new") else "second"


def _rows(): return store().rows("Optimizer")


def test_the_card_with_the_widest_gap_is_optimized_first(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook"); widen("title", lose_one=True)
    assert LRN.gap(store(), NOW) == {"hook": {"n": 8, "share": 1.0}, "title": {"n": 8, "share": 0.875}}
    assert LRN._opt_order(store(), NOW) == ["hook", "title"]
    got = LRN.optimize(NOW, store())
    assert [r["card"] for r in got] == ["hook"] and rig.asks == ["optimizer"] and [r["card"] for r in _rows()] == ["hook"]      # OPT_CARDS_PER_RUN is 1: one reflection, one card


def test_a_rewrite_that_loses_its_duel_is_refused_and_the_old_card_stays(monkeypatch):
    rig = Rig(monkeypatch, prefer="old")
    LRN.card_set("hook", "an older rule text that has stood for a while now", "seed", store(), NOW - 30 * DAY)
    widen("hook")
    row = LRN.optimize(NOW, store())[0]
    assert row["state"] == "refused" and (row["wins_new"], row["wins_old"]) == (0, 6) and "the rewrite won 0 of 6" in row["reason"]
    assert LRN.card_text("hook") == "an older rule text that has stood for a while now" and len(store().rows("Card_Text")) == 1
    assert "optimizer, hook: round 1 refused - refused: the rewrite won 0 of 6" in LRN.summary(store(), NOW)
    rig.prefer = "tie"                                                                                   # a tie adopts (item 113 (4): ties or beats)
    row = LRN._opt_duel("hook", LRN.card_text("hook"), NEWTEXT, NOW + DAY)
    assert row["state"] == "adopted" and LRN.card_text("hook") == NEWTEXT and [r["state"] for r in store().rows("Card_Text")] == ["old", "live"]


def test_the_optimizer_is_a_line_of_the_cost_model():
    line = [l for l in CG._org_lines() if l["key"] == "optimizer"][0]
    assert line["n"] == 4.3 and line["unit_inr"] == 60.0 and line["inr"] == 258.0 and line["calls"] == {"text:optimizer": 1, "text:short_writer": 12, "text:jury_claude": 12}      # RUL-GJ J12-2: MEASURED on one real-adapter round (the test of the Short's site below)
    core.set_setting("OPT_ROUND_EST_INR", "100"); assert [l for l in CG._org_lines() if l["key"] == "optimizer"][0]["inr"] == 430.0
    core.set_setting("OPTIMIZER_ON", "FALSE"); assert not [l for l in CG._org_lines() if l["key"] == "optimizer"]
    assert MDL.route("optimizer")


def test_no_round_while_the_cards_judge_fails_its_exam(monkeypatch):
    rig = Rig(monkeypatch, exam=False)
    widen("short")                                                                                      # RUL-GJ J12-1: the Short's judge is the one with an exam (short -> short_script)
    assert [r["state"] for r in LRN.optimize(NOW, store())] == [] and rig.asks == [] and rig.judged == []
    assert [(r["state"], r["reason"]) for r in _rows()] == [("skipped", "the judge of short has not passed its exam: no round")]
    assert "optimizer, short: the judge of short has not passed its exam: no round" in LRN.summary(store(), NOW)
    monkeypatch.undo()                                                                                  # the real gate: no exam row of the card -> False, no call
    assert EX.passes("short_script", NOW) is False and EX.passes("hook", NOW) is False


def test_a_card_at_its_round_cap_waits(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook")
    for k in (3, 5): LRN._opt_row(store(), "hook", NOW - k * DAY, "refused", "the rewrite won 1 of 6", 1)
    assert LRN.optimize(NOW, store()) == [] and rig.asks == []
    assert "optimizer, hook: hook waits: 2 rounds in 28 days" in LRN.summary(store(), NOW)
    core.set_setting("OPT_ROUNDS_MAX", "3"); assert len(LRN.optimize(NOW, store())) == 1 and rig.asks == ["optimizer"]


def test_a_rewrite_that_breaks_a_code_gate_is_refused(monkeypatch):
    rig = Rig(monkeypatch, gates=("too_long",))
    widen("hook")
    row = LRN.optimize(NOW, store())[0]
    assert row["state"] == "refused" and row["reason"] == "broke too_long" and rig.judged == [] and LRN.card_text("hook") == "" and store().rows("Card_Text") == []


def test_no_round_when_the_governor_refuses(monkeypatch):
    rig = Rig(monkeypatch, money=False)
    widen("hook")
    assert LRN.optimize(NOW, store()) == [] and rig.asks == [] and rig.judged == []
    assert [(r["state"], r["reason"]) for r in _rows()] == [("skipped", "no room in the month for an optimizer round")]


def test_a_card_with_no_fresh_contest_gets_no_round(monkeypatch):
    rig = Rig(monkeypatch)
    widen("hook", now=NOW - 57 * DAY)
    assert LRN._opt_order(store(), NOW) == [] and LRN.optimize(NOW, store()) == [] and rig.asks == []
    assert "optimizer, hook: no fresh contest - its gap is not known" in LRN.summary(store(), NOW)
    K("hook", "fresh", now=NOW)                                                                         # one new two-maker row: the card is first in the order again
    assert LRN._opt_order(store(), NOW) == ["hook"] and len(LRN.optimize(NOW, store())) == 1 and rig.asks == ["optimizer"]


# ---------------------------------------------------------------- RUL-GJ J12: the optimizer RUNS in production (the exam of a contest card, a real Short adapter, the title site, the ISO week, the growth items)
def _open_exam(setting, card="short_script"):
    """What `EX.passes` needs: the CEO and the exam switches on, and the card's newest exam row fresh and passing (the code-planted pairs)."""
    setting("STRATEGY_ON", "TRUE"); setting("EXAM_ON", "TRUE")
    core.store().append("Exams", [{"id": f"{card}-x", "card": card, "judge": "jury_claude:sonnet:x", "chain": "", "pairs": 10, "right_both": 10, "right_one": 0, "score_pct": 100,
                                   "score_code_pct": 100, "by_flaw": "{}", "by_pair": "{}", "cost_inr": 0, "ts": "2026-11-29T06:00:00Z"}])


def _made_shorts(n, fmt="S1"):
    for i in range(n):
        core.store().append("Specials", [{"ts": f"2026-11-{10 + i:02d}T10:00:00Z", "id": f"SH{i}", "kind": "short", "title": f"T{i}", "format": fmt, "status": "POSTED", "made": f"2026-11-{10 + i:02d}T11:00:00Z",
                                          "premise": f"What if the sea left for {i + 1} days?", "hook": "you_pov"}])


def test_the_short_card_runs_a_real_round_through_the_shorts_site(monkeypatch, setting):
    from tests.paid_calls import watch
    from whatifs import shorts2 as SH
    _open_exam(setting); _made_shorts(6)
    core.store().append("Specials", [{"ts": "2026-11-30T10:00:00Z", "id": "SHX", "kind": "short", "format": "S1", "status": "POSTED", "made": "2026-11-30T11:00:00Z", "premise": "", "hook": "you_pov"},      # no premise: left out
                                     {"ts": "2026-11-30T12:00:00Z", "id": "SHY", "kind": "short", "format": "S1", "status": "HELD", "premise": "unmade premise", "hook": "you_pov"}])        # not made: left out
    assert [b["premise"] for b in SH.opt_briefs(3)] == ["What if the sea left for 6 days?", "What if the sea left for 5 days?", "What if the sea left for 4 days?"] and SH.opt_briefs(1)[0]["format"] == "S1"
    assert set(SH.opt_briefs(2)[0]) == {"premise", "format", "hook"} and len(SH.opt_briefs(99)) == 6
    widen("short"); monkeypatch.setattr(LRN, "OPT_SITES", {})                                           # the real adapter registers itself: nothing is planted, and nothing leaks to another test
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
    assert EX.passes("short_script", NOW) is True and EX.passes("short", NOW) is False                  # the real gate: a contest card is mapped to the exam of its judge
    c = watch(monkeypatch)
    got = LRN.optimize(NOW, store())
    assert len(got) == 1 and got[0]["card"] == "short" and got[0]["state"] in ("adopted", "refused"), got      # never skipped: the writer is registered and the exam is read through EXAM_OF
    assert [r["state"] for r in _rows()] in (["adopted"], ["refused"]) and LRN.OPT_SITES["short"] is SH.OPT_SITE
    n = core.S("OPT_BRIEFS", int)
    line = [l for l in CG._org_lines() if l["key"] == "optimizer"][0]
    assert dict(c) == line["calls"] == {"text:optimizer": 1, "text:short_writer": 2 * n, "text:jury_claude": 2 * n}, dict(c)      # the cost model's line is what ONE real round buys (measured with tests/paid_calls.watch)


def test_the_shorts_site_writes_with_the_text_and_names_the_gates_a_draft_breaks(monkeypatch):
    from whatifs import shorts2 as SH
    _made_shorts(2); seen = []
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **k: (seen.append((role, system, prompt)), {"title": "T", "promise": "P", "beats": [{"line": "a b c", "picture": "x", "role": "r"}]})[1])
    b = SH.opt_briefs(1)[0]
    d = SH.opt_write(b, NEWTEXT, "OPT-short-o0"); SH.opt_write(b, "", "OPT-short-n0")
    assert seen[0][0] == "short_writer" and LRN.card_block(NEWTEXT) in seen[0][1] and LRN.card_block(NEWTEXT) not in seen[1][1] and "LRN" not in seen[1][1]      # the same words for a text under trial as for the live one
    assert "PREMISE: What if the sea left for 2 days?" in seen[0][2] and 'SHORT FORMAT: S1 "' in seen[0][2] and d["_fmt"] == "S1"
    assert SH.opt_gates(d) == ["1 beats"]                                                                 # the shape gate names itself; a draft that is no object too
    assert SH.opt_gates("nope") == ["not an object"]
    monkeypatch.setattr(SH.SEAT, "script_issues", lambda sc, fmt, last=(): ["THE HOOK: too long. rewrite", "PLAIN WORDS: x"]); monkeypatch.setattr(SH, "valid", lambda sc, fmt=None: [])
    assert SH.opt_gates(d) == ["THE HOOK", "PLAIN WORDS"]


def test_the_shorts_site_judges_a_draft_by_its_own_format(setting):
    """COMPANY C4 (audit S7): the optimizer's gate checked every draft against S1's shape (at most 6 beats), so a clean A draft (8 scenes) failed after
    its 12 writes were paid and the Short rule text never improved. The draft's own format (`_fmt`, written by opt_write) is handed to `valid`."""
    import json
    from whatifs import shorts2 as SH, fakes as FK
    sc = json.loads(FK.fake_reply("short_script", "PREMISE: What if the Moon left tonight?\nSHORT FORMAT: A\n")); assert len(sc["beats"]) == 8
    clean = dict(sc, _fmt="A", _premise="What if the Moon left tonight?")
    assert SH.valid(clean) != [] and SH.opt_gates(clean) == [], SH.opt_gates(clean)          # 8 scenes are no S1 shape, and an A draft is judged as an A
    bad = dict(clean, beats=clean["beats"] * 2)                                               # 16 scenes: no A either
    assert SH.opt_gates(bad) == ["16 beats"] and SH.opt_gates(dict(clean, beats=clean["beats"][:5]))      # a broken A draft still fails


def test_the_shorts_site_never_refuses_a_draft_for_its_own_premises_short(monkeypatch, setting):
    """RUL-GJ2 L4-b: production never writes a spent premise again, so its gate's history never holds a Short of the draft's own premise - the optimizer re-writes exactly that
    premise, so the site's gate must meet every OTHER Short and never the Short the draft is a re-writing of."""
    from whatifs import shorts2 as SH, formats as FMT
    setting("VIEWER_SEAT_ON", "TRUE"); setting("SHORT_SEAT_ON", "TRUE")
    mine = {"title": "The sea left", "promise": "the sea is gone for a week", "beats": [
        {"role": "picture", "picture": "an empty seabed", "line": "Overnight the whole sea walks away from the shore."},
        {"role": "consequence", "picture": "boats on dry sand", "line": "Every boat now rests on dry sand."},
        {"role": "consequence", "picture": "fish gasping", "line": "The fish have nowhere left to swim."},
        {"role": "question", "picture": "a child on the dunes", "line": "Would you walk out to find where it went?"}]}
    other = {"beats": [{"role": "picture", "picture": "x", "line": "Under a violet sky the mountains started humming softly."}]}
    for i, (pre, sc) in enumerate((("What if the sea left for a week?", mine), ("What if the moon came down?", other))):
        core.store().append("Specials", [{"ts": f"2026-11-{10 + i:02d}T10:00:00Z", "id": f"SH{i + 1}", "kind": "short", "title": f"T{i}", "format": "S1", "status": "POSTED", "made": f"2026-11-{10 + i:02d}T11:00:00Z",
                                          "premise": pre, "hook": "you_pov", "script": FMT.short_text(sc)}])
    S1, S2 = [r for r in core.store().rows("Specials") if r["kind"] == "short"]
    name = FMT.short_kept_issues(mine, "S1", [{"id": "SH1", "format": "S1", "hook": "you_pov", "script": S1["script"]}])[0].split(":", 1)[0].strip()      # the name the gate gives the earlier-Short instruction
    assert name == "NOT THE FORMAT, OR TOO MUCH LIKE AN EARLIER SHORT" and [h["id"] for h in SH.history()] == ["SH2", "SH1"]
    draft = dict(mine, _fmt=S1["format"], _premise=S1["premise"]); assert SH.valid(draft) == []                       # the key `_premise` is no part of the shape, as `_fmt` is none
    own = SH.opt_gates(draft)
    assert name not in own                                                                                            # a re-writing of S1's premise is never "too much like" S1
    elsewhere = SH.opt_gates(dict(draft, _premise=S2["premise"]))
    assert name in elsewhere and [g for g in elsewhere if g != name] == own                                           # the gate still bites against every OTHER Short, and nothing else changed
    assert name in SH.opt_gates(dict(draft, _premise="What if the sky fell?")) and name in SH.opt_gates({k: v for k, v in draft.items() if k != "_premise"})   # a premise of no Short, or none: the whole history
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **k: dict(mine))
    brief = SH.opt_briefs(2)[1]
    assert brief["premise"] == S1["premise"] and SH.opt_write(brief, "", "OPT-short-n0")["_premise"] == brief["premise"] and SH.opt_write(brief, "", "OPT-short-n0")["_fmt"] == "S1"


def test_a_card_without_an_exam_is_skipped_and_the_next_card_runs(monkeypatch, setting):
    rig = Rig(monkeypatch, exam=None); _open_exam(setting)                                              # the REAL EX.passes, a fresh passing short_script exam
    widen("title"); widen("hook", lose_one=True); widen("short", lose=2)                                # the order: title (1.0), hook (0.875), short (0.75)
    assert LRN._opt_order(store(), NOW) == ["title", "hook", "short"]
    got = LRN.optimize(NOW, store())
    assert [r["card"] for r in got] == ["short"] and rig.asks == ["optimizer"]                          # the two cards without an exam take no round; the week's slot goes to the next card
    assert [(r["card"], r["state"], r["reason"]) for r in _rows()[:2]] == [("title", "skipped", "the judge of title has no exam (judged by code): no round"),
                                                                           ("hook", "skipped", "the judge of hook has no exam (exam.LEFT_OUT): no round")]
    assert _rows()[2]["card"] == "short" and _rows()[2]["state"] == "adopted"
    assert "optimizer, hook: the judge of hook has no exam (exam.LEFT_OUT): no round" in LRN.summary(store(), NOW)


def test_the_packager_reads_the_title_cards_text(monkeypatch):
    from whatifs import room as ROOM
    seen = []
    monkeypatch.setattr(ROOM, "ask", lambda role, system, prompt, **kw: (seen.append((role, str(system))), {"titles": ["What if pillows floated?"], "thumb_prompt": "x", "thumb_text": "UP"})[1])
    room = {"script": {"script": "## BEAT 1\n[calm] You wake up and your pillow is on the ceiling."}, "spine": {"premise": "every pillow floats", "promise": {}}}
    def system(): seen.clear(); ROOM.package(room, [("0:00", "Intro")], {"strategies": {"title": "N1_what_if", "thumb": "T1_object_scale"}}, "EPCT1"); return [s for r, s in seen if r == "packager"][0]
    assert LRN.card_block("x") not in system() and "THE CARD'S RULE" not in system()                   # no text yet: the packager's prompt is as it was
    LRN.card_set("title", "Name the stake of the video in the title before any background.", "seed", store(), NOW)
    assert "THE CARD'S RULE FOR THIS TASK (follow it, it was won in a blind duel): Name the stake of the video in the title before any background." in system()
    core.set_setting("OPTIMIZER_ON", "FALSE"); assert "THE CARD'S RULE" not in system()               # the switch off: absent


def test_the_first_daily_run_of_each_iso_week_runs_the_optimizer_once(monkeypatch):
    calls = []
    def optimize(now=None, st=None): calls.append(now); LRN._opt_row(st, "hook", now, "skipped", "x"); return []
    monkeypatch.setattr(LRN, "optimize", optimize)
    assert NOW.weekday() == 1                                                                            # a Tuesday: the old Monday rule never ran
    LRN.daily(store(), NOW); assert calls == [NOW]
    LRN.daily(store(), NOW + dt.timedelta(hours=9)); LRN.daily(store(), NOW + 5 * DAY); assert calls == [NOW]            # the same ISO week (to Sunday 6 Dec): no second run
    LRN.daily(store(), NOW + 6 * DAY); assert len(calls) == 2                                            # Monday 7 Dec: the next week's first run
    LRN.daily(store(), NOW + 13 * DAY); assert len(calls) == 3                                           # a week with no Monday run at all (a skipped tick): the next daily run still takes it


def test_the_optimizers_money_counts_as_growth_extras_and_the_flip_runs_once():
    import ast, os
    from whatifs import governor as G, manage as MG
    assert core.DEFAULTS["GROWTH_ITEMS"][0] == MG.OPT_FLIPS[0][2] and core.S("GROWTH_ITEMS").split(",")[-3:] == ["drift", "optimizer", "card_replay"]
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "OPT-short-o0", "item": "", "provider": "anthropic", "units": 1, "inr": 7.5, "basis": "measured", "role": "optimizer"}])
    assert G.month_spend_of(G._prefixes("GROWTH_ITEMS")) == 7.5                                          # the governor's growth allowance sees what the optimizer spent
    core.set_setting("GROWTH_ITEMS", MG.OPT_FLIPS[0][1]); core.set_setting("OPT_FLIPS_DONE", "")
    assert MG.opt_upgrade(store()) == ["GROWTH_ITEMS"] and core.S("GROWTH_ITEMS") == MG.OPT_FLIPS[0][2] and MG.opt_upgrade(store()) == []      # once, only on the old default
    core.set_setting("GROWTH_ITEMS", "shorts_lab,mine"); core.set_setting("OPT_FLIPS_DONE", "")
    assert MG.opt_upgrade(store()) == [] and core.S("GROWTH_ITEMS") == "shorts_lab,mine" and core.S("OPT_FLIPS_DONE")                       # a value he typed is never touched
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "manage.py"), encoding="utf-8").read()
    fns = {n.name: ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name in ("learn", "setup")}
    for name, body in fns.items(): assert body.count("try: opt_upgrade(st)") == 1 and body.find("try: drift_upgrade(st)") < body.find("try: opt_upgrade(st)"), name      # learn() and setup() run it, after the drift flip


def test_the_optimizers_route_is_capped_overhead_never_uncapped_and_never_a_videos_money():
    """FIX-GJ-ROUTE (RUL-GJ J12-7): the route `optimizer` is in costguard.OVERHEAD - the organisation's own learning, a line of _org_lines - and NOT in
    UNCAPPED (its cap is the growth allowance, extras_allowed before each round), PROTECTED or PRODUCTION: its rupees show on the organisation's line,
    never on the videos' line or the door's meter, and the door that refuses the uncapped roles at BUDGET_MAINT_RESERVE_INR answers it."""
    assert "optimizer" in CG.OVERHEAD and "optimizer" not in CG.UNCAPPED and "optimizer" not in CG.PROTECTED and "optimizer" not in CG.PRODUCTION
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "OPT-short-o0", "item": "", "provider": "anthropic", "units": 1, "inr": 12.0, "basis": "measured", "role": "optimizer"}])
    assert CG.overhead_month() == 12.0 and CG.uncapped_month() == 0.0 and CG.lines_daily().startswith("Videos Rs 0; the organisation Rs 12 of Rs "), CG.lines_daily()
    core.set_setting("RING_FENCE_ON", "TRUE"); core.set_setting("BUDGET_MAINT_RESERVE_INR", "0")                       # the door is shut: Rs 0 of Rs 0
    with pytest.raises(MDL.EnvelopeFull): MDL.ask("brief", "s", "p", want_json=False, fake_key="brief")                 # an uncapped role is refused
    MDL.LAST_BATCH.update(task="", due=False, why="")
    assert "stake" in MDL.ask("optimizer", "s", "p", want_json=False, fake_key="optimizer") and MDL.LAST_BATCH["task"] == "optimizer"      # answered, and asked as an overhead call (batch_due decided)

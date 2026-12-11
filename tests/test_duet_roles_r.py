"""DUET JOB 17 - a stranger's review of ROLES PART R (branch week-10dec-roles-r, head e64a43f). Each test here FAILS on that head: it names a fault the
review found (a Short's measure that punishes the loop, evidence that reaches no Short, a switch whose OFF is not the old behaviour, a row nothing reads).
No product code is changed by this file. See DUET/REPORT_JOB_17.md of branch duet/roles-check."""
import datetime as dt, json, os, re
import pytest
from whatifs import core
from whatifs.core import iso
from whatifs.org import learning as LRN

NOW = dt.datetime(2026, 12, 11, 9, 0, tzinfo=dt.timezone.utc)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def st(): return core.store()

@pytest.fixture(autouse=True)
def _on():
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    core.set_setting("RESULTS_DIGEST_CHARS", "800"); core.set_setting("RESULTS_DIGEST_N", "6")
    yield

def _short(i, fmt, line, yt, ts):
    st().append("Specials", [{"ts": iso(ts), "id": f"SH{i}", "kind": "short", "format": fmt, "yt_id": yt, "title": f"t{i}",
                              "script": f"{line}\nsecond line {i}", "made": iso(ts), "status": "POSTED"}])

def _reading(yt, views, engaged, subs=0):
    st().append("Analytics", [{"episode_id": yt, "yt_id": yt, "pulled": iso(NOW), "views": views, "engaged_views": engaged, "avg_view_pct": 80.0, "subs": subs}])


# ------------------------------------------------------------------ R1 / R5: "best" and "worst" are ranked on engaged views divided by views
def test_r1_the_digest_never_calls_the_breakout_short_the_worst():
    """ladder.rank and CLAUDE.md: 'never rank on engaged views divided by views (a looping Short's replays are views)'. The digest ranks on exactly that
    share, so a Short with 200,000 views and 80,000 engaged views is named the WORST beside one with 60 views, and R5 then asks research why viewers left it."""
    _short(1, "S1", "You have eight minutes before the sun goes out.", "yBIG", NOW - dt.timedelta(days=5)); _reading("yBIG", 200000, 80000, 900)
    _short(2, "S2", "Day one on Mars starts with a crack in the glass.", "ySMALL", NOW - dt.timedelta(days=4)); _reading("ySMALL", 60, 54, 0)
    LRN.results_refresh(st(), NOW); data = LRN.results_data(st())
    assert data["worst"].get("short") != "SH1", "the digest names the breakout (80,000 engaged views) the worst Short because 40% < 90% of a 60-view Short"
    assert data["best"].get("short") == "SH1"


def test_r5_research_never_asks_why_viewers_left_the_breakout():
    from whatifs.org import rnd as RND
    core.set_setting("RESEARCH_RESULTS_N", "3"); core.set_setting("RESEARCH_NO_USE_DAYS", "28")
    _short(1, "S1", "You have eight minutes before the sun goes out.", "yBIG", NOW - dt.timedelta(days=5)); _reading("yBIG", 200000, 80000, 900)
    _short(2, "S2", "Day one on Mars starts with a crack in the glass.", "ySMALL", NOW - dt.timedelta(days=4)); _reading("ySMALL", 60, 54, 0)
    LRN.results_refresh(st(), NOW)
    qs = {q[1].split("|")[0]: q for q in RND.results_questions(st(), NOW)}
    assert qs["worst"][1] != "worst|SH1", "R5's first research question of the week asks why viewers LEFT the Short that broke out"


# ------------------------------------------------------------------ R6: the viewers' verdict on a card rule
OLD_RULE = "Open on the one thing the viewer would lose, in under eight words."
NEW_RULE = "Open on a sound the viewer can hear before any word, then the loss."

def _rules(t0, t1):
    st().append(LRN.TEXT_TAB, [{"card": "short", "version": "short.1", "text": OLD_RULE, "state": "old", "ts": iso(t0)},
                               {"card": "short", "version": "short.2", "text": NEW_RULE, "state": "live", "ts": iso(t1)}])
    LRN._opt_row(st(), "short", t1, "adopted", "the new text won the duel 3-1", 1, OLD_RULE, NEW_RULE, 3, 1, 4.0)

def _made(tag, i, when, views, engaged):
    y = f"y{tag}{i}"
    st().append("Specials", [{"ts": iso(when), "made": iso(when), "id": f"SH{tag}{i}", "kind": "short", "format": "S1", "yt_id": y, "status": "POSTED", "script": "a line"}])
    st().append("Analytics", [{"episode_id": y, "yt_id": y, "pulled": iso(NOW), "views": views, "engaged_views": engaged, "subs": 1,
                               "first_json": json.dumps({"days": 3, "views": views, "engaged": engaged, "subs": 1})}])

def _r6(before, after):
    t0, t1 = NOW - dt.timedelta(days=40), NOW - dt.timedelta(days=20)
    _rules(t0, t1)
    for i in range(5): _made("B", i, t0 + dt.timedelta(days=1 + i), *before)
    for i in range(5): _made("A", i, t1 + dt.timedelta(days=1 + i), *after)

def test_r6_a_rule_whose_shorts_earned_four_times_the_engaged_views_is_not_dropped():
    """learning._short_shares ranks on engaged / views. A rule whose Shorts loop (5,000 views, 2,400 engaged in the first days) loses to the rule before
    it (1,000 views, 600 engaged): 48% < 60%, so the better rule is thrown out by the one writer."""
    core.set_setting("OPT_JUDGED_BY_VIEWERS", "TRUE"); _r6((1000, 600), (5000, 2400))
    LRN.opt_viewers(st(), NOW)
    assert LRN.card_text("short") == NEW_RULE, "the rule under which every Short earned 4x the engaged views was dropped on the share"


def test_r6_with_the_optimizer_off_the_viewers_never_rewrite_the_rule_text():
    """OPTIMIZER_ON FALSE: card_prompt gives the writers no rule text, so the Shorts made 'under' either text read neither. opt_viewers does not ask the
    switch: it judges Shorts that never read the rule and rewrites tab Card_Text (one writer) while the optimizer is off - OFF is not the old behaviour."""
    core.set_setting("OPT_JUDGED_BY_VIEWERS", "TRUE"); core.set_setting("OPTIMIZER_ON", "FALSE"); _r6((1000, 600), (1000, 400))
    n = len(st().rows(LRN.TEXT_TAB))
    assert LRN.opt_viewers(st(), NOW) == {} and len(st().rows(LRN.TEXT_TAB)) == n, "the viewers' verdict rewrote the card text with the optimizer switched off"


# ------------------------------------------------------------------ R3: a Short's drives reach the learning core - and from there no Short
def test_r3_what_the_learning_core_learns_about_a_shorts_drive_reaches_the_shorts_writer():
    """brain.update_library writes short:psyche:<drive>; palace.sync_brain mirrors it with _FAMILY's default (['D4'], ['writing']) - the LONG video's writers.
    The Shorts Studio (D14 write) never gets it: what R3 pays to learn changes no Short (and tells the long writers a Short's lesson)."""
    from whatifs.org import palace as P
    st().append("Technique_Evidence", [{"technique_id": "short:psyche:awe", "format": "short", "family": "psyche", "level": "awe", "status": "proven", "p_beats_baseline": 0.97,
                                        "n_videos": 9, "trials": 5000, "effect_pp": 4.2, "updated": "2026-11-01T00:00:00Z", "mechanism": ""}])
    P.sync_brain()
    it = P.get(P.item_id("te:short:psyche:awe"))
    assert it is not None and "D14" in it["departments"], f"the Short's drive lesson goes to {it and it['departments']}, never to the Shorts Studio"


# ------------------------------------------------------------------ R7: the losers' first lines - a column nothing reads
def test_r7_the_lost_first_lines_have_a_reader():
    """shorts2._lost_lines writes Card_Contests.lost_lines; no code under whatifs/ reads the column (the learner, a prompt, a judge). A row that changes no video."""
    readers = []
    for d, _s, fs in os.walk(os.path.join(ROOT, "whatifs")):
        for f in fs:
            if not f.endswith(".py"): continue
            p = os.path.join(d, f); txt = open(p, encoding="utf-8").read()
            for m in re.finditer(r"lost_lines", txt):
                line = txt[txt.rfind("\n", 0, m.start()) + 1: txt.find("\n", m.end())]
                if "def _lost_lines" in line or '"Card_Contests"' in line or '{"lost_lines": json.dumps' in line or "extra=_lost_lines" in line: continue
                readers.append(f"{os.path.relpath(p, ROOT)}: {line.strip()[:80]}")
    assert readers, "Card_Contests.lost_lines is written by shorts2._lost_lines and read by nothing"


# ------------------------------------------------------------------ R5: "asked less" is void for the channel's own questions
def test_r5_a_kind_marked_no_use_three_times_is_not_still_asked_first():
    """rnd._less halves a (source, kind)'s priority per 'no use' mark; rnd._pick then puts EVERY source=results question first whatever its priority.
    A results question at 9 x 0.125 = 1.1 still takes the week's slot ahead of an organisation gap at 9: the mark changes nothing for the results kind."""
    from whatifs.org import rnd as RND
    core.set_setting("RESEARCH_RESULTS_N", "3"); core.set_setting("RESEARCH_PER_WEEK", "1"); core.set_setting("FEATURE_WATCH_ON", "FALSE")
    rows = [{"id": "RA-RES", "status": "open", "urgency": "P1", "priority": 1.13, "source": "results", "kind": "technique", "ts": iso(NOW)},
            {"id": "RA-ORG", "status": "open", "urgency": "P1", "priority": 9, "source": "check", "kind": "technique", "ts": iso(NOW)}]
    assert [r["id"] for r in RND._pick(rows, NOW)] == ["RA-ORG"], "a results question halved three times still goes first: 'asked less' does nothing"


# ------------------------------------------------------------------ R4: subscribers per VIEW punish the Short that loops
def test_r4_a_looping_short_is_not_marked_down_for_its_replays():
    """ladder.rank weighs subscribers per ENGAGED view ('a replay of a looping Short is a view and never an engaged view'); R4 (strategy.short_arm_items)
    weighs subscribers per VIEW. Two formats with the same engaged views and the same subscribers per engaged view: the one whose Shorts loop (5x views)
    is marked down."""
    from whatifs.org import strategy as STR
    core.set_setting("SUBS_EVIDENCE_WEIGHT", "0.3")
    t = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
    for i in range(8):
        for fmt, views in (("S1", 10000), ("S2", 2000)):
            st().append("Ladder", [{"id": f"L{fmt}{i}", "format": fmt, "posted": iso(t + dt.timedelta(hours=2 * i + (fmt == "S2"))), "state": "READ", "evidence": "measured",
                                    "first": json.dumps({"days": 3, "engaged": 2000, "views": views, "subs": 20})}])
    items = STR.short_arm_items(); s1 = [v for a, _t, v in items if a == "S1"]; s2 = [v for a, _t, v in items if a == "S2"]
    assert abs(sum(s1) / len(s1) - sum(s2) / len(s2)) < 1.0, f"same engaged views, same subscribers per engaged view: S1 {sum(s1)/len(s1):.0f} against S2 {sum(s2)/len(s2):.0f}"

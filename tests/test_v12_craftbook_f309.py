"""v12 F-309 steps 1-4 - the craft cards (D10): every card that contests carries its four fields and an outside judge that is never a model (the check
card_fields); the mark (MEASURED / CALIBRATED / PROXY) is computed from the docket, never set; the blind jury is replayed on pairs of our own aired texts
(each video once, both orders, the audience's number never shown, only videos public after the case was filed); the case is filed first, an exact coin line
decides and code writes the verdict. Proven by FAKE rows and a fake jury: no model is called."""
import datetime as dt, re
import pytest
from whatifs import core, contract as CON, formats as FMT
from whatifs.core import store, iso
from whatifs.org import craftbook as CARDS, learning as LRN, registry as REG, rnd as RND

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
T0 = dt.datetime(2026, 10, 1, 12, 0, tzinfo=dt.timezone.utc)        # the day a replay case is filed
DAY = dt.timedelta(days=1)
_N = [0]


@pytest.fixture(autouse=True)
def loop_on(monkeypatch):
    core.set_setting("LEARN_LOOP_ON", "TRUE")
    monkeypatch.setattr(CARDS, "now_utc", lambda: NOW)          # the check reads no clock of its own: the module's clock is the test's


def _contest(card, ago=1, tab="Card_Contests"):
    row = {"ts": iso(NOW - ago * DAY), "card": card}
    if tab == "Card_Contests": row.update(id=f"CT{card}{ago}{_N[0]}", maker_win="fable", maker_lose="opus", judge="jury", reason="a reason")
    _N[0] += 1; store().append(tab, [row])


def _version(card, version, **kw):
    """A later version of a card (a NEW row); the fields are the hook seed's unless a keyword changes them."""
    base = dict(next(s for s in CARDS.SEED if s["card"] == "hook"), card=card)
    row = dict({c: "" for c in core.TABS["Cards"]}, ts=iso(NOW), version=version, by="council", **base); row.update(kw)
    store().append("Cards", [row])


def _heard(card, verdict, when, why="11 of 12 aired pairs; a coin reaches 9"):
    _N[0] += 1
    store().append("Docket", [{"id": f"DKT{_N[0]:04d}", "kind": "question", "ref": f"calib:{card}:2026-08-01", "claim": "c", "metric": "replay", "direction": "up",
                               "reading": "replay", "min_n": 12, "filed": iso(when - 90 * DAY), "due": iso(when), "verdict": verdict, "heard": iso(when),
                               "n": 12, "value": 0.9, "base": 0.75, "why": why, "moved": iso(when)}])


def _check(): return CON.p_card_fields({})


# ====================================================================== step 1: the four fields are data
def test_the_seven_seed_cards_carry_four_fields_each():
    assert [s["card"] for s in CARDS.SEED] == ["hook", "title", "short", "depth", "format", "first30", "pacing"]
    assert CARDS.seed(store(), NOW) == 7
    rows = store().rows("Cards")
    assert len(rows) == 7 and {r["by"] for r in rows} == {"build"} and {int(r["version"]) for r in rows} == {1}
    for r in rows: assert CARDS.missing(r) == [], r["card"]
    for s in CARDS.SEED: _contest(s["card"])
    assert CARDS.issues(store(), NOW) == [] and _check()[0] == CON.PASS


def test_a_card_that_contests_without_fields_fails_the_check():
    _contest("hook")
    assert CARDS.issues(store(), NOW) == ["card 'hook' contests with no four fields"]
    res, why = _check(); assert res == CON.FAIL and "card 'hook' contests with no four fields" in why
    CARDS.seed(store(), NOW); assert _check()[0] == CON.PASS
    _version("hook", 2, expert_move="", raw_material="tbd", method="", outside_judge="soon", judge_kind="model")      # five problems: the check names the first three only
    res, why = _check(); assert res == CON.FAIL and why.startswith("5 problem(s): ") and why.count(" | ") == 2 and "card 'hook'" in why


def test_a_field_of_two_words_is_no_field():
    row = dict(CARDS.SEED[0]); assert CARDS.missing(row) == []
    assert CARDS.missing(dict(row, expert_move="two words")) == ["expert_move"]
    assert CARDS.missing(dict(row, method="one two three four five")) == ["method"]                 # five words: still under the six
    assert CARDS.missing(dict(row, method="one two three four five six")) == []
    assert CARDS.missing(dict(row, raw_material="", outside_judge=None)) == ["raw_material", "outside_judge"]
    _contest("hook"); CARDS.seed(store(), NOW); _version("hook", 2, expert_move="two words")
    res, why = _check(); assert res == CON.FAIL and "its field 'expert_move' is under 6 words" in why


def test_a_model_is_never_a_cards_outside_judge():
    CARDS.seed(store(), NOW); _contest("hook"); _contest("title")
    _version("hook", 2, judge_kind="model")
    assert CARDS.issues(store(), NOW) == ["card 'hook': its outside judge is neither a code measure nor an audience number"]
    res, why = _check(); assert res == CON.FAIL and "card 'hook'" in why and "card 'title'" not in why
    assert "model" not in CARDS.JUDGE_KINDS
    _version("hook", 3, judge_kind="code"); assert CARDS.issues(store(), NOW) == [] and _check()[0] == CON.PASS      # the newest version serves


def test_an_audience_judge_names_a_number_of_the_table():
    CARDS.seed(store(), NOW); _contest("hook")
    _version("hook", 2, judge_kind="audience", metric="vibes")
    assert CARDS.issues(store(), NOW) == ["card 'hook': its outside judge names no number of the table"]
    _version("hook", 3, judge_kind="audience", metric="ret30"); assert CARDS.issues(store(), NOW) == []
    _version("hook", 4, judge_kind="code", metric="anything the code measures"); assert CARDS.issues(store(), NOW) == []


def test_the_seed_never_overwrites_a_later_version():
    assert CARDS.seed(store(), NOW) == 7
    _version("hook", 2, expert_move="a later expert move that the council wrote with care and words enough")
    assert CARDS.seed(store(), NOW) == 0 and len(store().rows("Cards")) == 8
    got = CARDS.get("hook"); assert int(got["version"]) == 2 and got["by"] == "council" and got["expert_move"].startswith("a later expert move")
    assert CARDS.get("nothing") is None


def test_switched_off_no_card_is_seeded_and_the_check_is_na():
    core.set_setting("LEARN_LOOP_ON", "FALSE")
    assert CARDS.seed(store(), NOW) == 0 and store().rows("Cards") == [] and CARDS.lines(store(), NOW) == []
    _contest("hook"); res, why = _check(); assert res == CON.NA and "switched off" in why
    core.set_setting("LEARN_LOOP_ON", "TRUE"); assert _check()[0] == CON.FAIL                       # the same contest, with the loop on: no four fields


def test_a_card_without_a_contest_holds_no_video():
    assert _check()[0] == CON.NA and CARDS.issues(store(), NOW) == []
    CARDS.seed(store(), NOW); _version("hook", 2, judge_kind="model")                              # a bad row of a card that never contests stops nothing
    res, why = _check(); assert res == CON.NA and "no card contested" in why
    _contest("hook", ago=40); assert _check()[0] == CON.NA                                           # 40 days old: outside the 28
    _contest("hook", ago=27); assert _check()[0] == CON.FAIL


def test_a_card_that_contests_in_salvos_own_tab_also_needs_its_four_fields():
    """The coordinator's ruling on GJ-J8: a card that contests only in salvo's tab Contests (V4b's challenger log) needs its four fields too."""
    _contest("depth", tab="Contests")
    assert CARDS.contesting(store(), NOW) == ["depth"] and CARDS.issues(store(), NOW) == ["card 'depth' contests with no four fields"]
    assert _check()[0] == CON.FAIL
    CARDS.seed(store(), NOW); assert _check()[0] == CON.PASS
    _version("depth", 2, judge_kind="model"); assert _check()[0] == CON.FAIL


def test_every_card_a_production_writes_to_salvos_contests_has_a_seed_row():
    """FX-G: the ruling above makes salvo's tab Contests count for card_fields, so REV1 5 ("a card typed later without its four fields is red in the
    suite, never at the gate") reaches salvo's own writers: every card name the code hands to salvo.contest has a SEED row of its family. Without one,
    the daily pass seeds nothing for it and the gate holds every video whose production contests it."""
    import glob, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(CARDS.__file__)))           # whatifs/
    names = {}
    for f in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
        src = open(f, encoding="utf-8").read(); own = os.path.basename(f) == "salvo.py"
        al = sorted(set(re.findall(r"\bsalvo as (\w+)", src)) | {"salvo"})
        pat = r"(?<![\w.])" + (r"(?:(?:" + "|".join(al) + r")\.)?" if own else r"(?:" + "|".join(al) + r")\.") + r"contest\(\s*\"([^\"]+)\""
        for c in re.findall(pat, src): names.setdefault(c, os.path.basename(f))
    assert {"hook", "depth", "short"} <= set(names), names                              # the writers as typed today: hooks.py, salvo.py (depth), shorts2.py
    seeded = {r["card"] for r in CARDS.SEED}
    for c, f in names.items(): assert CARDS.family(c) in seeded, f"{f} writes card {c!r} to salvo's tab Contests, but it has no SEED row"


def test_every_seed_metric_is_a_number_of_the_table():
    assert "ctr" in LRN.METRICS
    for r in CARDS.SEED: assert r["metric"] in LRN.METRICS, r["card"]
    assert "replay" in LRN.METRICS and LRN.READINGS["replay"] is CARDS._read_replay


def test_every_card_that_can_contest_has_a_seed_row():
    """F309 (REV1 5; RULINGS_U3g 6): every card in B8b's WRITER_OF has a SEED row of its family. WRITER_OF lives in whatifs/models.py (DESIGN_B8b 191,
    204), never in learning - read there, so a card typed later without its four fields is red in the suite. Before B8b is typed the map is absent and
    no card can contest; once typed it is never empty."""
    from whatifs import models as MOD
    from whatifs.org import craftbook as CARDS
    writers = getattr(MOD, "WRITER_OF", None)
    if writers is None: return                                                    # B8b not in the tree yet: no card has a writer, none can contest
    assert writers, "models.WRITER_OF is empty"
    seeded = {r["card"] for r in CARDS.SEED}
    for c in writers: assert CARDS.family(c) in seeded, f"card {c!r} can contest but has no SEED row"


def test_a_shorts_format_id_contests_as_the_one_card_format():
    assert FMT.SHORTS and all(CARDS.family(k) == "format" for k in FMT.SHORTS) and CARDS.family("hook") == "hook"
    _contest(next(iter(FMT.SHORTS))); assert CARDS.contesting(store(), NOW) == ["format"]
    assert CARDS.issues(store(), NOW) == ["card 'format' contests with no four fields"]
    CARDS.seed(store(), NOW); assert CARDS.issues(store(), NOW) == []


def test_the_check_card_fields_is_wired_to_its_department_and_the_gate():
    assert any(f[0] == "card_fields" and f[1] == "script" and f[2] is CON.p_card_fields for f in CON.FEATURES)
    assert REG.CHECK_OWNER["card_fields"] == "D10" and "card_fields" in RND.ORG_CHECKS


def test_learning_daily_seeds_the_cards_before_the_check_reads_them():
    _contest("hook"); assert _check()[0] == CON.FAIL
    out = LRN.daily(now=NOW)
    assert out["cards"]["seeded"] == 7 and _check()[0] == CON.PASS and len(store().rows("Cards")) == 7


# ====================================================================== step 2: the mark is computed, never set
def test_every_card_is_proxy_until_a_case_is_held():
    CARDS.seed(store(), NOW)
    assert CARDS.mark("nothing", store(), NOW) == ("NO CARD", "no four fields on record")
    assert CARDS.mark("hook", store(), NOW) == ("PROXY", "judged only by the blind jury; no case heard yet")
    assert CARDS.mark("title", store(), NOW)[0] == "PROXY" and CARDS.mark("depth", store(), NOW) == ("PROXY", "no aired text on record")
    _heard("hook", "held", NOW - 10 * DAY)
    word, why = CARDS.mark("hook", store(), NOW); assert word == "CALIBRATED" and why == "heard 2026-11-21: 11 of 12 aired pairs; a coin reaches 9"
    assert CARDS.mark("title", store(), NOW)[0] == "PROXY"


def test_a_failed_or_unanswered_case_never_lifts_the_mark():
    CARDS.seed(store(), NOW)
    _heard("hook", "unanswered", NOW - 5 * DAY, why="8 of 12 counted pairs")
    assert CARDS.mark("hook", store(), NOW) == ("PROXY", "judged only by the blind jury; no case heard yet")
    _heard("title", "failed", NOW - 5 * DAY, why="9 of 12 aired pairs; a coin reaches 9")
    assert CARDS.mark("title", store(), NOW) == ("PROXY", "9 of 12 aired pairs; a coin reaches 9")


def test_a_calibration_older_than_its_days_is_proxy_again():
    CARDS.seed(store(), NOW)
    _heard("hook", "held", NOW - 120 * DAY); assert CARDS.mark("hook", store(), NOW)[0] == "CALIBRATED"        # the 120th day still counts
    _heard("title", "held", NOW - 121 * DAY)
    assert CARDS.mark("title", store(), NOW) == ("PROXY", "its last calibration is older than 120 days")


def test_a_card_judged_by_a_code_measure_is_measured_never_proxy():
    CARDS.seed(store(), NOW); _version("hook", 2, judge_kind="code")
    assert CARDS.mark("hook", store(), NOW) == ("MEASURED", "its outside judge is a code measure")
    _heard("hook", "failed", NOW - 3 * DAY); assert CARDS.mark("hook", store(), NOW)[0] == "MEASURED"


def test_the_summary_counts_the_proxy_cards():
    CARDS.seed(store(), NOW)
    ls = CARDS.lines(store(), NOW)
    assert ls[0] == "craft cards with all four fields: 7 of 7; PROXY: 7" and len(ls) == 8 and "card hook: PROXY - judged only by the blind jury; no case heard yet" in ls
    _heard("hook", "held", NOW - 10 * DAY)
    ls = CARDS.lines(store(), NOW); assert ls[0] == "craft cards with all four fields: 7 of 7; PROXY: 6" and "card hook: CALIBRATED - heard 2026-11-21: 11 of 12 aired pairs; a coin reaches 9" in ls
    assert LRN.summary(store(), NOW)[-len(ls):] == ls                                                        # the weekly report carries the marks with no line of its own
    _version("depth", 2, method="tbd"); assert CARDS.lines(store(), NOW)[0].startswith("craft cards with all four fields: 6 of 7")


def test_one_cards_held_case_never_lifts_another_card():
    CARDS.seed(store(), NOW); _version("hook2", 1)
    _heard("hook", "held", NOW - 10 * DAY)
    assert CARDS.mark("hook", store(), NOW)[0] == "CALIBRATED" and CARDS.mark("hook2", store(), NOW)[0] == "PROXY"


def test_a_failed_case_after_a_held_one_is_proxy_again():
    CARDS.seed(store(), NOW)
    _heard("hook", "held", NOW - 100 * DAY); assert CARDS.mark("hook", store(), NOW)[0] == "CALIBRATED"
    _heard("hook", "failed", NOW - 9 * DAY, why="8 of 12 aired pairs; a coin reaches 9")           # held on day 0, failed on day 91, read on day 100
    assert CARDS.mark("hook", store(), NOW) == ("PROXY", "8 of 12 aired pairs; a coin reaches 9")
    _heard("title", "held", NOW - 50 * DAY); _heard("title", "unanswered", NOW - 5 * DAY, why="6 counted pairs")
    assert CARDS.mark("title", store(), NOW)[0] == "CALIBRATED"                                       # an unanswered case says nothing and revokes nothing


# ====================================================================== step 3: the replay
class Tap:
    def __init__(self): self.seen = []; self.judge = lambda role, parts: sorted(parts, key=lambda p: ("good" not in p[1], p[0]))      # a "good" text first; else the first letter


@pytest.fixture
def tap(monkeypatch):
    """The fake ask: a content-aware blind judge (the stock fake jury ranks the reverse of the order shown, so two orders tie). Every prompt it sees is kept."""
    t = Tap()
    def ask(role, system, prompt, **kw):
        t.seen.append((role, system, prompt))
        parts = re.findall(r"^\[([A-Z])\]\n(.*?)(?=\n\n\[[A-Z]\]\n|\Z)", prompt, re.S | re.M)
        return {"ranking": [p[0] for p in t.judge(role, parts)], "weakest_point": {}}
    monkeypatch.setattr("whatifs.models.ask", ask)
    return t


def _vid(i, ctr, pub=None, good=False, kind="long", ctr_kind=""):
    y = f"Y{i}"; st = store(); pub = pub or T0 + (i + 1) * DAY
    st.append("Episodes", [{"episode_id": f"E{i}", "title": f"{'A good' if good else 'A plain'} title number {i}", "yt_id": y}])
    st.append("Monitor48", [{"yt_id": y, "video_key": f"V{i}", "kind": kind, "published": iso(pub), "v48": 2500}])      # TINY NUMBERS: a film YouTube tested; two untested ones make no pair (tests/test_tiny_numbers_2.py)
    st.append("Analytics", [{"episode_id": f"E{i}", "yt_id": y, "ctr": ctr, "ctr_kind": ctr_kind}])


def _world(n=4):
    """n long videos after the case: in every pair the second has the higher click-through and the 'good' title (a content-aware jury agrees with the audience)."""
    for i in range(n): _vid(i, 0.02 if i % 2 == 0 else 0.05 + i / 1000.0, good=i % 2 == 1)


def _case(card="title"):
    CARDS.seed(store(), T0)
    return LRN.file("question", f"calib:{card}:{iso(T0)[:10]}", "the blind jury names the aired text the audience kept", "replay", "up", "replay", 12, T0 + 90 * DAY, st=store(), now=T0)


def _replays(): return store().rows("Replays")


def test_a_video_is_in_one_pair_only(tap):
    _case(); _vid(0, 0.02); _vid(1, 0.05, good=True); _vid(2, "", good=False); _vid(3, "", good=True)      # two videos have no readable number yet
    assert len(CARDS.replay(store(), T0 + 5 * DAY)) == 1
    store().update("Analytics", "yt_id", "Y2", {"ctr": 0.03}); store().update("Analytics", "yt_id", "Y3", {"ctr": 0.07})      # the number becomes readable a day late
    assert len(CARDS.replay(store(), T0 + 6 * DAY)) == 1
    ids = [x for r in _replays() for x in (r["a"], r["b"])]; assert sorted(ids) == ["Y0", "Y1", "Y2", "Y3"]
    ids = [x for r in _replays() for x in (r["a"], r["b"])]; assert len(ids) == len(set(ids))
    assert [(r["a"], r["b"]) for r in _replays()] == [("Y0", "Y1"), ("Y2", "Y3")]


def test_a_near_tie_of_the_audience_is_no_pair(tap):
    p = lambda i, v: (f"2026-10-0{i}T00:00:00Z", f"Y{i}", f"text {i}", v)
    assert CARDS.pairs([p(1, 0.050), p(2, 0.052)], set(), 0.1) == [] and len(CARDS.pairs([p(1, 0.05), p(2, 0.06)], set(), 0.1)) == 1
    _case(); _vid(0, 0.050); _vid(1, 0.052, good=True)
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == [] and _replays() == []


def test_the_jury_never_sees_the_audience_number(tap):
    _case(); _vid(0, 0.4142); _vid(1, 0.7071, good=True)
    rows = CARDS.replay(store(), T0 + 5 * DAY); assert len(rows) == 1 and tap.seen
    for role, system, prompt in tap.seen:
        for s in ("0.4142", "0.7071", "4142", "7071"): assert s not in system and s not in prompt
    assert any("A plain title number 0" in p for _, _, p in tap.seen) and any("A good title number 1" in p for _, _, p in tap.seen)


def test_a_replay_is_read_in_both_orders(tap):
    tap.judge = lambda role, parts: sorted(parts, key=lambda p: p[0])                  # a judge that only follows the order: the first letter first, whatever the text says
    _case(); _world(2)
    rows = CARDS.replay(store(), T0 + 5 * DAY)
    assert len(tap.seen) == 6 and len(rows) == 1 and rows[0]["pick"] == "" and rows[0]["agree"] == ""      # 3 judges x 2 orders: one point to each text - a tie, recorded, never counted
    assert _replays()[0]["pick"] == "" and _replays()[0]["agree"] == ""


def test_a_proxy_number_never_calibrates(tap):
    assert CARDS.VALUE_OF["ctr"]({"ctr": "0.05", "ctr_kind": "proxy: 72h views vs channel median"}) is None
    assert CARDS.VALUE_OF["ctr"]({"ctr": "0.05", "ctr_kind": ""}) == 0.05 and CARDS.VALUE_OF["ctr"]({"ctr": "", "ctr_kind": ""}) is None
    assert CARDS.VALUE_OF["ret30"]({"ret30": "0.41"}) == 0.41 and CARDS.VALUE_OF["ret30"]({"ret30": ""}) is None          # an empty cell is never a 0
    _case(); _vid(0, 0.02); _vid(1, 0.05, good=True, ctr_kind="proxy: 72h views vs channel median")
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == []


def test_a_video_aired_before_the_case_was_filed_is_never_paired(tap):
    _case(); _vid(0, 0.02, pub=T0 - 3 * DAY); _vid(1, 0.05, pub=T0 - 2 * DAY, good=True); _vid(2, 0.02, pub=T0 + DAY); _vid(3, 0.05, pub=T0 + 2 * DAY, good=True)
    rows = CARDS.replay(store(), T0 + 5 * DAY)
    assert [(r["a"], r["b"]) for r in rows] == [("Y2", "Y3")] and len(_replays()) == 1


def test_no_pair_is_replayed_without_an_open_case(tap):
    CARDS.seed(store(), T0); _world(4)
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == []                                # no case at all
    _heard("title", "held", T0 + 4 * DAY)                                                              # a case with a verdict is no open case
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == [] and _replays() == []


def test_the_replay_stops_at_the_days_cap_and_the_cases_cap(tap):
    _case(); _world(10)
    assert len(CARDS.replay(store(), T0 + 20 * DAY)) == 2 and len(_replays()) == 2                    # CARD_CALIB_DAY 2
    core.set_setting("CARD_CALIB_DAY", "10"); core.set_setting("CARD_CALIB_PAIRS", "3")
    assert len(CARDS.replay(store(), T0 + 20 * DAY)) == 1 and len(_replays()) == 3                    # the case holds 3: it stops there, with pairs left over
    assert CARDS.replay(store(), T0 + 21 * DAY) == [] and len(_replays()) == 3


def test_switched_off_no_jury_is_called(tap):
    _case(); _world(4)
    core.set_setting("CARD_CALIB_ON", "FALSE"); assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == [] and _replays() == []
    core.set_setting("CARD_CALIB_ON", "TRUE"); core.set_setting("LEARN_LOOP_ON", "FALSE")
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == [] and _replays() == []
    core.set_setting("LEARN_LOOP_ON", "TRUE"); assert CARDS.mark("title", store(), T0 + 5 * DAY)[0] == "PROXY"


def test_a_governor_that_refuses_means_no_call_and_no_row(tap, monkeypatch):
    asked = []
    monkeypatch.setattr("whatifs.governor.extras_allowed", lambda est, kind="extra", ref=None: asked.append((est, kind)) or (False, "paused"))      # a real (ok, reason) pair: a non-empty tuple is truthy
    _case(); _world(4)
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and tap.seen == [] and _replays() == [] and asked == [(3.0, "card_replay")]


def test_a_card_pass_that_raises_is_named_in_the_summary_and_stops_no_case(monkeypatch):
    monkeypatch.setitem(LRN.READINGS, "fixed", lambda case, st, now: {"n": 5, "value": 2.0, "base": 1.0, "why": "a test reading"})
    cid = LRN.file("question", "x:1", "a claim", "engaged_views", "up", "fixed", 3, NOW + DAY, now=NOW)
    monkeypatch.setattr(CARDS, "replay", lambda st, now: (_ for _ in ()).throw(RuntimeError("the jury exploded")))
    LRN.daily(now=NOW + 2 * DAY)
    assert next(r for r in store().rows("Docket") if r["id"] == cid)["verdict"] == "held" and core.S("LEARN_DAILY_AT") == iso(NOW + 2 * DAY)      # B8's case is heard, the pass is stamped
    assert "the jury exploded" in core.S("CARD_CALIB_ERROR")
    first = CARDS.lines(store(), NOW)[0]; assert first.startswith("card pass failed: ") and "the jury exploded" in first
    assert LRN.summary(store(), NOW)[-len(CARDS.lines(store(), NOW)):][0] == first and CARDS.mark("hook", store(), NOW)[0] == "PROXY"
    monkeypatch.setattr(CARDS, "replay", lambda st, now: [])
    LRN.daily(now=NOW + 3 * DAY); assert core.S("CARD_CALIB_ERROR") == "" and not CARDS.lines(store(), NOW)[0].startswith("card pass failed")


def test_a_judge_that_failed_one_order_makes_no_pick(tap):
    n = {}
    def judge(role, parts):
        n[role] = n.get(role, 0) + 1
        if role == "jury_claude" and n[role] == 2: raise RuntimeError("the judge was down in its second order")
        return sorted(parts, key=lambda p: ("good" not in p[1], p[0]))
    tap.judge = judge
    _case(); _world(2)
    rows = CARDS.replay(store(), T0 + 5 * DAY)
    assert len(rows) == 1 and rows[0]["pick"] == "" and rows[0]["agree"] == "" and len(tap.seen) == 6      # five readings, one point each: a position-biased tally is no pick


def test_a_second_pass_on_one_day_buys_nothing_over_the_days_cap(tap):
    _case(); _world(10)
    assert len(CARDS.replay(store(), T0 + 20 * DAY)) == 2
    assert CARDS.replay(store(), T0 + 20 * DAY) == [] and len(_replays()) == 2                         # B8's late daily pass the same day: the tab holds the day's two rows, not four
    assert len(CARDS.replay(store(), T0 + 21 * DAY)) == 2 and len(_replays()) == 4


def test_the_aired_text_of_a_card_is_read_where_it_is_on_record():
    store().append("Episodes", [{"episode_id": "E1", "title": "The Vault Nobody Opened", "yt_id": "Y1"}])
    store().append("Show_Log", [{"ts": iso(NOW), "episode_id": "E1", "opening_line": "Nobody opened the vault."}])
    assert CARDS.TEXT_OF["title"]("Y1", store()) == "The Vault Nobody Opened" and CARDS.TEXT_OF["hook"]("Y1", store()) == "Nobody opened the vault."
    assert CARDS.TEXT_OF["title"]("Y9", store()) == "" and CARDS.TEXT_OF["hook"]("Y9", store()) == "" and sorted(CARDS.TEXT_OF) == ["hook", "title"]


# ====================================================================== step 4: the case is filed first; an exact coin line decides
def _rep(cid, card, agrees):
    _N[0] += 1
    store().append("Replays", [{"ts": iso(T0 + 5 * DAY), "card": card, "case": cid, "a": f"A{_N[0]}{i}", "b": f"B{_N[0]}{i}", "a_value": 1, "b_value": 2,
                                "pick": "a" if x != "" else "", "agree": x} for i, x in enumerate(agrees)])


def _open(card): return CARDS._open_case(card, store())


def test_the_coin_line_is_the_exact_tail():
    assert CARDS.coin_line(8, 0.05) == 0.75 and CARDS.coin_line(12, 0.05) == 0.75 and CARDS.coin_line(20, 0.05) == 0.7
    assert CARDS.coin_line(12, 0.0001) > CARDS.coin_line(12, 0.05) > CARDS.coin_line(12, 0.5)


def test_ten_of_twelve_lifts_nine_of_twelve_does_not():
    CARDS.seed(store(), T0); assert CARDS.file_cases(store(), T0) == 2
    _rep(_open("hook")["id"], "hook", [1] * 10 + [0] * 2); _rep(_open("title")["id"], "title", [1] * 9 + [0] * 3)
    late = T0 + 91 * DAY
    for card in ("hook", "title"): LRN.hear(_open(card), store(), late)
    h = next(r for r in store().rows("Docket") if r["ref"].startswith("calib:hook:")); t = next(r for r in store().rows("Docket") if r["ref"].startswith("calib:title:"))
    assert h["verdict"] == "held" and t["verdict"] == "failed" and t["why"] == "9 of 12 aired pairs; a coin reaches 9"        # exactly on the line is failed
    assert CARDS.mark("hook", store(), late)[0] == "CALIBRATED"
    assert CARDS.mark("title", store(), late) == ("PROXY", "9 of 12 aired pairs; a coin reaches 9")


def test_under_twelve_counted_pairs_is_unanswered_never_failed():
    CARDS.seed(store(), T0); CARDS.file_cases(store(), T0)
    _rep(_open("hook")["id"], "hook", [0] * 8)                                                          # eight pairs, all against the jury: too few to say anything
    c = _open("hook"); one = LRN.hear(c, store(), T0 + 91 * DAY); assert one["verdict"] == "" and one["extended"]      # one extension first
    two = LRN.hear(one, store(), T0 + 91 * DAY + 20 * DAY); assert two["verdict"] == "unanswered" and int(two["n"]) == 8
    assert CARDS.mark("hook", store(), T0 + 120 * DAY) == ("PROXY", "judged only by the blind jury; no case heard yet")


def test_a_tied_jury_is_not_counted_in_n():
    CARDS.seed(store(), T0); CARDS.file_cases(store(), T0); c = _open("hook")
    assert CARDS._read_replay(c, store(), NOW) == {"n": 0, "value": None, "base": None, "why": "no counted pair yet"}
    _rep(c["id"], "hook", [1, 1, 0, "", "", "", ""])
    r = CARDS._read_replay(c, store(), NOW); assert r["n"] == 3 and r["value"] == 2 / 3 and r["base"] == CARDS.coin_line(3, 0.05)


def test_a_new_case_is_filed_only_when_none_is_open():
    CARDS.seed(store(), T0); assert CARDS.file_cases(store(), T0) == 2 and CARDS.file_cases(store(), T0 + DAY) == 0 and CARDS.file_cases(store(), T0) == 0
    cases = [r for r in store().rows("Docket") if r["ref"].startswith("calib:")]; assert len(cases) == 2 and {r["kind"] for r in cases} == {"question"}
    assert {r["metric"] for r in cases} == {"replay"} and {r["direction"] for r in cases} == {"up"} and {int(r["min_n"]) for r in cases} == {12}
    store().update("Docket", "id", _open("hook")["id"], {"verdict": "failed", "heard": iso(T0 + 91 * DAY)})        # the day after a verdict the next one is filed
    assert CARDS.file_cases(store(), T0 + 92 * DAY) == 1 and _open("hook")["ref"] == f"calib:hook:{iso(T0 + 92 * DAY)[:10]}" and _open("title")["ref"].endswith(iso(T0)[:10])


def test_a_case_is_filed_before_any_pair_of_it_is_read(tap):
    _vid(0, 0.02, pub=T0 - 5 * DAY); _vid(1, 0.05, pub=T0 - 4 * DAY, good=True)                         # two videos aired BEFORE the case
    assert CARDS.daily(store(), T0)["pairs"] == 0 and _replays() == []                                    # the case is filed first; their numbers decide nothing
    _vid(2, 0.02, pub=T0 + DAY); _vid(3, 0.05, pub=T0 + 2 * DAY, good=True)
    out = CARDS.daily(store(), T0 + 3 * DAY); assert out["pairs"] == 1 and out["filed"] == 0
    case = next(r for r in store().rows("Docket") if r["ref"].startswith("calib:title:"))
    for r in _replays():
        assert r["ts"] > case["filed"]
        for y in (r["a"], r["b"]): assert next(v for v in store().rows("Monitor48") if v["yt_id"] == y)["published"] > case["filed"]


def test_a_card_without_a_reader_gets_no_case():
    CARDS.seed(store(), T0); CARDS.file_cases(store(), T0)
    assert sorted(r["ref"].split(":")[1] for r in store().rows("Docket") if r["ref"].startswith("calib:")) == ["hook", "title"]
    for card in ("short", "depth", "format", "first30", "pacing"): assert card not in CARDS.TEXT_OF and _open(card) is None
    assert CARDS.mark("short", store(), NOW) == ("PROXY", "no aired text on record")


def test_a_heard_calib_case_moves_no_cell_and_writes_one_memo(monkeypatch):
    """TO VERIFY (f), outcome 1: MOVERS["question"] takes a ref `calib:` without raising and changes no cell, candidate or hypothesis row."""
    CARDS.seed(store(), T0); CARDS.file_cases(store(), T0); _rep(_open("hook")["id"], "hook", [1] * 11 + [0])
    wrote = []; monkeypatch.setattr(LRN.MEM, "write", lambda memo, st=None, now=None: wrote.append(memo))
    before = dict(core.settings(refresh=True)); rows_before = len(store().rows("Docket"))
    row = LRN.hear(_open("hook"), store(), T0 + 91 * DAY); LRN.MOVERS[row["kind"]](row, store(), T0 + 91 * DAY)
    assert row["verdict"] == "held" and dict(core.settings(refresh=True)) == before and len(store().rows("Docket")) == rows_before
    assert len(wrote) == 1 and wrote[0]["type"] == "performance_memo" and wrote[0]["to_depts"] == ["D1"]


def test_the_rehearsal_and_the_sweep_lay_the_cards_seed_on_their_fresh_sheet_before_the_first_produce():
    """FX-RS: the rehearsal (tools/rehearsal.py run) and the sweep's produce mode (tools/sweep.py one) call EP.produce directly on a fresh Sheet, without the production
    job's late daily pass (cli.learning_catch_up -> learning.daily -> craftbook.daily) that lays the craft cards' seed; each lays it with that seed's own call before its
    first EP.produce, or card_fields holds the long video for the card its hook lab contested (all four rehearsal pairs and the sweeps A, B, C and drawn on U3 b718037).
    FX-RS2: pinned on real call nodes (ast), so a seed kept only in a comment fails; tools/perf_atmosphere.py episode_minutes is pinned too; where the tool makes its
    fresh Sheet (`core._store = core.LocalStore(...)`), the seed comes after the last such line before the first EP.produce (a seed on a replaced Sheet is lost)."""
    import ast, inspect, textwrap
    from tools import perf_atmosphere as PA, rehearsal as RH, sweep as SW
    def at(n): return (n.lineno, n.col_offset)
    for fn, seed, first, fresh in ((RH.run, "CARDS.seed(store())", "EP.produce(slot, episode_id=epid)", False), (SW.one, "CARDS.seed(core.store())", "EP.produce(slot, episode_id=ep)", True),
                                   (PA.episode_minutes, "CARDS.seed(core.store())", "EP.produce((fz + dt.timedelta(hours=10)).strftime('%Y-%m-%dT%H:%M:%SZ'))", True)):
        nodes = list(ast.walk(ast.parse(textwrap.dedent(inspect.getsource(fn)))))
        seeds = sorted(at(n) for n in nodes if isinstance(n, ast.Call) and ast.unparse(n) == seed)
        prods = sorted((at(n), ast.unparse(n)) for n in nodes if isinstance(n, ast.Call) and ast.unparse(n.func) == "EP.produce")
        assert len(seeds) == 1 and prods and prods[0][1] == first and seeds[0] < prods[0][0], (fn.__name__, "the seed is not laid before the first EP.produce")
        stores = [at(n) for n in nodes if isinstance(n, ast.Assign) and [ast.unparse(t) for t in n.targets] == ["core._store"] and isinstance(n.value, ast.Call)
                  and ast.unparse(n.value.func) == "core.LocalStore" and at(n) < prods[0][0]]
        assert (stores or not fresh) and max(stores, default=(0, 0)) < seeds[0], (fn.__name__, "the seed is not laid after the last fresh Sheet before the first EP.produce")
    _contest("hook"); assert _check()[0] == CON.FAIL                                    # a fresh Sheet: the hook lab contested, the card has no row
    assert CARDS.seed(store()) == 7 and _check()[0] == CON.PASS                           # the tools' call on that Sheet: the check passes, unchanged

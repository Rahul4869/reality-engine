"""v12 B8b steps 1 and 2 (DESIGN_B8b, section 1) - the gap meter counts a FAIR duel: one drawn candidate a maker, named before the judge reads; a tie names
nobody; a contest has one row and one writer; no challenger runs against its own chain or for a card with no named writer. Proven by fake contests, fake
candidates and the real sites in fake mode. No clock, no unseeded randomness."""
import datetime as dt, json, random
import pytest
from whatifs import core, models as MDL
from whatifs.core import store
from whatifs.org import learning as LRN, registry as REG

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _rows(card=None):
    return [r for r in store().rows("Card_Contests") if card is None or r["card"] == card]


def _lane(monkeypatch, setting, open_=True):
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    setting("CHALLENGER_ON", "TRUE"); setting("CLAUDE_CREDIT_UNTIL", (core.now_utc() + dt.timedelta(days=60)).strftime("%Y-%m-%d"))      # 21E (Duet E2-1): holds its own clock - 60 days ahead of the test's now, outside the last-14-days taper
    for c in ("HOOK", "TITLE", "SHORT"): setting(f"CHALLENGER_SHARE_{c}", "100")
    monkeypatch.setattr(FIN, "lane", lambda now=None: {"open": True} if open_ else None); monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True)


# ---------------------------------------------------------------- step 1: the drawn-seat duel; one row a contest, one writer
def test_the_duel_is_one_drawn_seat_a_maker_never_the_best_of_many():
    sides = ["sonnet", "sonnet", "sonnet", "fable", "fable"]; key = "E1|hook"
    a, b = LRN._seat(sides, "sonnet", key), LRN._seat(sides, "fable", key)
    scores = [5.0, 5.0, 5.0, 2.0, 2.0]; scores[a] = 1.0; scores[b] = 3.0           # the writer's drawn seat is low while another of its candidates tops the judge
    assert LRN.pair(sides, scores, key) == (b, a)
    LRN.duel("hook", "E1", sides, {"scores": scores}, ["t"] * 5, st=store(), now=NOW)
    r = _rows("hook")[0]; assert (r["maker_win"], r["maker_lose"]) == ("fable", "sonnet"), r        # the challenger's drawn seat beat the writer's drawn seat, not its best


def test_the_seat_is_the_same_on_a_second_run():
    sides = ["sonnet"] * 5 + ["fable"] * 3; scores = [0.1 * i for i in range(8)]
    assert LRN.pair(sides, scores, "E7|hook") == LRN.pair(sides, scores, "E7|hook")
    assert LRN._seat(sides, "sonnet", "E7|hook") == LRN._seat(sides, "sonnet", "E7|hook")
    assert len({LRN._seat(sides, "sonnet", f"E{i}|hook") for i in range(40)}) > 1                    # drawn: the key moves the seat, it is never always the first listed


def test_one_maker_or_three_is_no_duel():
    assert LRN.pair(["a", "a"], [1, 2]) is None and LRN.pair(["a", "b", "c"], [1, 2, 3]) is None and LRN.pair([], []) is None
    assert LRN.pair(["a", "b"], [1]) is None and LRN.pair(["a", "b"], [1, 2, 3]) is None             # a broken score list is no duel
    assert LRN.pair(["a", "b"], [1, 2]) == (1, 0)


def test_a_tied_pair_names_no_winner():
    assert LRN.pair(["a", "b"], [2, 2]) is None
    assert LRN.pair(["a", "a", "b", "b"], [0.0] * 4) is None                                          # a jury that failed scores all 0: a tie
    assert LRN.pair(["a", "b"], [(True, 1.5), (True, 1.5)]) is None and LRN.pair(["a", "b"], [(True, 1.5), (False, 9.0)]) == (0, 1)


def test_a_contest_without_a_duel_is_on_record_and_out_of_the_gap():
    LRN.duel("hook", "E1", ["sonnet", "sonnet"], {"scores": [1, 2]}, ["x", "y"], judge="critic", st=store(), now=NOW)      # one maker
    LRN.duel("hook", "E2", ["sonnet", "fable"], {"scores": [3, 3]}, ["x", "y"], judge="critic", st=store(), now=NOW)       # a tie
    LRN.duel("hook", "E3", [], {}, [], judge="heuristic", st=store(), now=NOW)                                             # no judge
    rs = _rows("hook"); assert len(rs) == 3 and all(r["maker_win"] == "" == r["maker_lose"] for r in rs)
    assert LRN.gap(store(), NOW) == {} and store().rows("Docket") == []
    core.set_setting("LEARN_LOOP_ON", "FALSE")
    assert LRN.duel("hook", "E4", ["sonnet", "fable"], {"scores": [1, 2]}, ["x", "y"], st=store(), now=NOW) is None and len(_rows("hook")) == 3      # the switch off: no row, no duel


def test_an_extra_column_never_overwrites_a_maker():
    row = LRN.contest("hook", "E1", "fable", "sonnet", "jury", "why", extra={"maker_win": "sonnet", "id": "ZZ", "ts": "x", "nope": 1}, st=store(), now=NOW)
    assert row["maker_win"] == "fable" and row["id"] != "ZZ" and row["ts"] != "x" and "nope" not in row
    r = _rows("hook")[0]; assert r["maker_win"] == "fable" and r["maker_lose"] == "sonnet" and r["id"] == row["id"]


def test_a_duel_won_by_a_line_the_contest_did_not_choose_is_no_gold(monkeypatch):
    given = []; monkeypatch.setattr(LRN, "_gold", lambda row, text, st, now: given.append(text))
    sides = ["sonnet", "fable"]; texts = ["the writer's line", "the challenger's line"]; sc = {"scores": [1.0, 2.0]}      # the strong maker (fable) wins the duel with index 1
    LRN.duel("hook", "E1", sides, sc, texts, win=0, st=store(), now=NOW); assert given == [] and LRN.gap(store(), NOW)["hook"] == {"n": 1, "share": 1.0}      # counted, no gold
    LRN.duel("hook", "E2", sides, sc, texts, win=None, st=store(), now=NOW); assert given == []
    LRN.duel("hook", "E3", sides, sc, texts, win=1, st=store(), now=NOW); assert given == ["the challenger's line"]


def test_equal_makers_tie_at_half_with_three_against_ten():
    rng = random.Random(20261127); sides = ["sonnet"] * 10 + ["fable"] * 3; wins = n = 0
    for i in range(10000):
        p = LRN.pair(sides, [rng.random() for _ in sides], key=f"E{i}|hook")
        n += 1; wins += 1 if sides[p[0]] == "fable" else 0
    assert 0.47 <= wins / n <= 0.53, wins / n                                                         # 3 candidates against 10, equal makers: the share is a half, not 3/13


def test_a_card_the_meter_never_heard_of_is_counted():
    LRN.duel("first30", "E1", ["sonnet", "fable"], {"scores": [1, 2]}, ["a", "b"], st=store(), now=NOW)
    assert LRN.gap(store(), NOW) == {"first30": {"n": 1, "share": 1.0}}


def test_the_summary_names_the_chain_keys_and_the_contests_without_a_duel():
    for i in range(3): LRN.duel("short", f"E{i}", ["opus", "fable"], {"scores": [1, 2]}, ["a", "b"], st=store(), now=NOW)
    for i in range(3, 5): LRN.duel("short", f"E{i}", ["opus", "fable"], {"scores": [2, 1]}, ["a", "b"], st=store(), now=NOW)
    for i in range(5, 9): LRN.duel("short", f"E{i}", ["opus", "fable"], {"scores": [1, 1]}, ["a", "b"], st=store(), now=NOW)
    LRN.duel("title", "E1", ["sonnet", "fable"], {"scores": [(True, 1.0), (True, 1.0)]}, ["a", "b"], judge="rank_titles", st=store(), now=NOW)
    said = LRN.summary(store(), NOW)
    assert "gap, short: fable wins 3 of 5 duels against opus; 4 contests named no winner (a tie, one maker or no judge)" in said, said
    assert "gap, title: no duel yet; 1 contest named no winner (a tie, one maker or no judge); judged by code, not by a jury" in said, said
    assert not [s for s in said if "the strong maker" in s]


# ---------------------------------------------------------------- step 2: the sites name their makers; no challenger against its own chain
def test_no_challenger_call_when_both_makers_are_one_chain(monkeypatch, setting):
    _lane(monkeypatch, setting)
    assert MDL.challenger("short", "k1", NOW) and MDL.challenger("hook", "k1", NOW) and MDL.challenger("title", "k1", NOW)      # SCRIPT_MODEL opus: the Short's writer is another chain
    setting("SCRIPT_MODEL", "fable")                                                                  # the Short's writer IS the challenger's chain: the call would buy a second draft from one maker
    assert MDL.challenger("short", "k1", NOW) is False and MDL.challenger("hook", "k1", NOW) and MDL.challenger("title", "k1", NOW)
    setting("CHALLENGER_BASE_SHORT", "100"); monkeypatch.setattr(MDL, "_lane_open", lambda now=None: False)      # the base's money buys nothing either
    assert MDL.challenger("short", "k1", NOW) is False and MDL.challenger("hook", "k1", NOW) is False


def test_a_card_with_no_named_writer_gets_no_challenger(monkeypatch, setting):
    _lane(monkeypatch, setting)
    monkeypatch.setitem(core.DEFAULTS, "CHALLENGER_SHARE_ZZ", ("100", "test cell")); monkeypatch.setitem(core.DEFAULTS, "CHALLENGER_BASE_ZZ", ("100", "test cell"))
    monkeypatch.setitem(MDL.CHALLENGER_CARDS, "zz", ("CHALLENGER_SHARE_ZZ", 5)); monkeypatch.setattr(MDL, "BASE_CARDS", ("hook", "title", "short", "zz"))
    assert "zz" not in MDL.WRITER_OF and MDL.challenger("zz", "k1", NOW) is False                      # the lane open
    monkeypatch.setattr(MDL, "_lane_open", lambda now=None: False)
    assert MDL.challenger("zz", "k1", NOW) is False                                                   # the lane closed: the base branch is covered too
    assert MDL.WRITER_OF == {"hook": "hooks", "title": "packager", "short": "short_writer"} and all(w in MDL.ROUTES for w in MDL.WRITER_OF.values())


def test_a_challenger_win_is_logged_under_the_challengers_chain(monkeypatch, setting):
    from whatifs import shorts2 as SH, room2 as R2
    from whatifs.org import shortseat as SEAT
    _lane(monkeypatch, setting)
    monkeypatch.setattr(MDL, "challenger", lambda card, key, now=None: card == "short")
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"line": "Nobody noticed the clock stopped."})
    monkeypatch.setattr(R2, "jury", lambda items, rubric, ctx, ep, stage, **k: (1, {"scores": [0.0, 1.0], "notes": {0: ["the first sentence is plain"]}}))      # the fake jury prefers the challenger's line
    monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist: [])
    sc = {"title": "T", "promise": "P", "beats": [{"line": "The sea left at noon."}, {"line": "It came back at dusk."}]}
    out = SH._first_line_contest(sc, "S1", [], {"premise": "What if the sea left?"}, "EPSC1")
    assert out["beats"][0]["line"] == "Nobody noticed the clock stopped."
    r = _rows("short"); assert len(r) == 1 and (r[0]["maker_win"], r[0]["maker_lose"]) == ("fable", "opus") and r[0]["judge"] == "jury", r
    assert "plain" in r[0]["reason"] and LRN.gap(store())["short"] == {"n": 1, "share": 1.0}
    monkeypatch.setattr(R2, "jury", lambda items, rubric, ctx, ep, stage, **k: (0, {"scores": [1.0, 0.0], "notes": {}}))      # the writer's line wins: its chain is logged
    SH._first_line_contest(sc, "S1", [], {"premise": "What if the sea left?"}, "EPSC2")
    assert [(x["maker_win"], x["maker_lose"]) for x in _rows("short")][1:] == [("opus", "fable")]


def _hook_ask(chal_lines, mutate=None, critic_down=False):
    def ask(role, system, prompt, *a, **k):
        if role == "critic":
            if critic_down: raise RuntimeError("the judge is down")
            cands = json.loads(prompt.split("CANDIDATES (JSON): ", 1)[1])
            return {"scores": [{"id": c["id"], "clarity": 9.5 if c["line"] in chal_lines else 5.0, "relevance": 8.0, "curiosity": 8.0, "promise_accuracy": 9.0,
                                "unsupported_claim": False, "note": ""} for c in cands]}
        out = MDL.ask(role, system, prompt, *a, **k)
        if role == "challenger": chal_lines.update(c["line"] for c in out["candidates"])
        if role == "hooks" and mutate: mutate(out)
        return out
    return ask


_SCRIPT = "The sea leaves for a day. Nobody has written that number down. The coastline moves."


def test_a_dropped_line_never_shifts_a_maker(monkeypatch, setting):
    from whatifs import hooks as HK
    _lane(monkeypatch, setting); chal = set()
    def drop(out): out["candidates"][0]["line"] = "word " * 60                                       # the writer's first line fails validation and is dropped before the judge reads
    rec = HK.build_record(_SCRIPT, {"premise": "What if the sea left for a day?"}, "EPHD1", ask_fn=_hook_ask(chal, drop))
    assert len(chal) == 3 and len(rec["candidates"]) == 12 and len(rec["rejected"]) >= 1 and rec["scored_by"] == "judge", (len(rec["candidates"]), len(rec["rejected"]))
    assert {c["maker"] for c in rec["candidates"] if c["line"] in chal} == {"fable"} and {c["maker"] for c in rec["candidates"] if c["line"] not in chal} == {"sonnet"}
    r = _rows("hook"); assert len(r) == 1 and (r[0]["maker_win"], r[0]["maker_lose"], r[0]["judge"]) == ("fable", "sonnet", "critic"), r      # the challenger's lines top the judge: its chain won


def test_a_heuristic_hook_run_files_no_duel(monkeypatch, setting):
    from whatifs import hooks as HK
    _lane(monkeypatch, setting)
    rec = HK.build_record(_SCRIPT, {"premise": "What if the sea left for a day?"}, "EPHH1", ask_fn=_hook_ask(set(), critic_down=True))
    assert rec["scored_by"] == "heuristic"
    r = _rows("hook"); assert len(r) == 1 and r[0]["judge"] == "heuristic" and r[0]["maker_win"] == "" == r[0]["maker_lose"], r
    assert LRN.gap(store()) == {}


def test_two_titles_of_one_rank_are_a_tie_never_the_first_listed(monkeypatch, setting):
    from whatifs import packaging as PK
    _lane(monkeypatch, setting)
    pkg = {"title": "The Moon Fell Today", "thumb_text": "MOON FELL"}; sp = {"premise": "What if the sea left for a day?"}
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"titles": ["The Sea Left Today"]})            # one rank: both are natural, both score 0.0
    assert PK.natural_issues("The Moon Fell Today") == [] == PK.natural_issues("The Sea Left Today") and PK.shock_score("The Moon Fell Today") == PK.shock_score("The Sea Left Today")
    PK.variants(pkg, sp, episode="EPTT1")
    r = _rows("title"); assert len(r) == 1 and r[0]["maker_win"] == "" == r[0]["maker_lose"] and r[0]["judge"] == "rank_titles", r      # a tie names nobody, never "the title listed first"
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"titles": ["The Sea Left And Nobody Told Us"]})   # a better title of the challenger's: code names its chain
    PK.variants(pkg, sp, episode="EPTT2")
    assert [(x["maker_win"], x["maker_lose"]) for x in _rows("title")][1:] == [("fable", "sonnet")]


def test_the_challengers_prompt_holds_no_playbook():
    """The playbook reaches a prompt only for the tasks a run of registry.PROMPT names: the yardstick (task challenger, or challenger_base) is never one."""
    named = {t for runs in REG.PROMPT.values() for spec in runs.values() for t in spec["tasks"]}
    assert named and "challenger" not in named and "challenger_base" not in named
    assert MDL.route("challenger")[0] == MDL.route("challenger_base")[0] == "fable"


# ---------------------------------------------------------------- RUL-GJ J9-2b / J9-3: the title duel wins only the title applied; every run files its row
def test_the_title_duel_wins_only_the_applied_title(monkeypatch, setting):
    from whatifs import packaging as PK
    _lane(monkeypatch, setting)
    pkg = {"title": "The Moon Fell Today", "thumb_text": "MOON FELL"}; sp = {"premise": "What if the sea left for a day?"}
    better = "The Sea Left And Nobody Told Us"
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"titles": [better]})
    assert PK.rank_titles([pkg["title"], better])[0] == better                                        # the challenger's title ranks above the live one
    seen = []; real = LRN.duel
    monkeypatch.setattr(LRN, "duel", lambda *a, **k: (seen.append((a, k)), real(*a, **k))[1])
    out = PK.variants(pkg, sp, episode="EPWIN1")
    assert out[0]["title"] == pkg["title"] and better in [v["title"] for v in out[1:]]               # A is the live pair; the challenger's title came out as B or C
    (args, kw), = seen; assert args[4][kw["win"]] == pkg["title"], (args[4], kw["win"])               # the contest's own pick is the title APPLIED, never a B / C test title
    r = _rows("title")[0]; assert (r["maker_win"], r["maker_lose"]) == ("fable", "sonnet") and r["gold"] == "", r      # the challenger's title won the duel but was not applied: counted, no gold
    seen.clear(); nolive = {"title": "", "thumb_text": "MOON FELL", "titles": [pkg["title"]]}        # nothing live: A is the ranking's first
    out = PK.variants(nolive, sp, episode="EPWIN2")
    (args, kw), = seen; assert out[0]["title"] == better and args[4][kw["win"]] == better, (out, args[4], kw["win"])


def test_a_run_without_a_challenger_files_a_no_duel_row_on_card_contests_only(monkeypatch):
    from whatifs import hooks as HK, packaging as PK
    monkeypatch.setattr(MDL, "challenger", lambda *a, **k: False)                                    # the card was not drawn: no challenger line, no challenger title
    HK.build_record(_SCRIPT, {"premise": "What if the sea left for a day?"}, "EPNC1", ask_fn=_hook_ask(set()))
    PK.variants({"title": "The Moon Fell Today", "thumb_text": "MOON FELL"}, {"premise": "What if the sea left for a day?"}, episode="EPNC1")
    for card, judge in (("hook", "critic"), ("title", "rank_titles")):
        r = _rows(card); assert len(r) == 1 and r[0]["judge"] == judge and r[0]["maker_win"] == r[0]["maker_lose"] and r[0]["gold"] == "", (card, r)      # the no-duel row: no winner named
    assert LRN.gap(store(), NOW) == {} and store().rows("Contests") == []                            # out of `gap`; salvo's own tab holds a row only for a drawn challenger (launch 1752)
    said = LRN.summary(store(), NOW)
    assert "gap, hook: no duel yet; 1 contest named no winner (a tie, one maker or no judge)" in said and any(s.startswith("gap, title: no duel yet; 1 contest named no winner") for s in said), said

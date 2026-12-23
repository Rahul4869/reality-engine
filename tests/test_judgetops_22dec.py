"""Desk, 22 Dec 2026 (TOPS_BRIEF point 1; STALE_AFTER_JANUARY A1): THE FIVE NAMED TOPS CAN BE DELETED BY THEIR OWNERS, and then every film would be paid for and
never posted. A free look a week says which are still public; a gone one's place is taken by the next of the set, then by a spare; in the middle of a film's looks
too, inside the same money stop; with too few left no Short is started. The judge's version does not move. No key, no network, no money."""
import datetime as dt, json, os, pathlib, tempfile
import pytest
from whatifs import core, filmjudge as FJ, manage as MG, publicdoor as PD
try: from whatifs import judgetops as JT          # new in this job: each test fails on its own before it exists
except ImportError: JT = None
from tests.s1j_kit import make_film
from tests.test_s1d_joins import T0, YES, _looks, _made
from tests.test_s1d_look import calibrated

D = dt.timedelta(days=1)
TOPS = [t["id"] for t in FJ.load_set()["tops"]]
SPARES = json.load(open(os.path.join(os.path.dirname(FJ.SET_PATH), "judge_spares.json"), encoding="utf-8"))["spares"]
SP = [s["id"] for s in SPARES]
AD = FJ.address


_FILM = []
@pytest.fixture
def film():
    """One film for the whole file, made once - by hand: the proof's serial runner has no fixture scope and no tmp_path_factory (tests/test_v12_floor.py)."""
    if not _FILM: _FILM.append(make_film(pathlib.Path(tempfile.mkdtemp()) / "good.mp4", 60, shot=1.6))
    return _FILM[0]


@pytest.fixture
def tube(monkeypatch):
    """YouTube's answer to the free read: t.gone = the ids that are not public any more, t.down = the read fails; t.asked = the reads made."""
    class T: gone, down, asked = set(), False, []
    t = T(); t.gone = set(); t.asked = []
    monkeypatch.setattr(PD, "LEGACY", False)
    monkeypatch.setattr(JT, "_public", lambda ids: (t.asked.append(list(ids)), None if t.down else {i: i not in t.gone for i in ids})[1])
    return t


def _cards(key=""): return [r for r in core.store().rows("Owner_Actions") if key in str(r.get("dedupe_key") or "")]
def _open(key): return [r for r in _cards(key) if r.get("status") != "ANSWERED"]
def _beside(seen): return [b if a.endswith(".mp4") else a for a, b, _e in seen.pairs]      # the top's address of each pair look


# ------------------------------------------------------------------ the spares: a file of their own
def test_the_spares_are_of_other_channels_and_never_move_the_judges_version(monkeypatch):
    assert len(SP) >= 6 and len(set(SP)) == len(SP) and not set(SP) & set(TOPS)
    ch = [s["channel"] for s in SPARES]; first = {t["channel"] for t in FJ.load_set()["tops"][:FJ.PUBLISH_TOPS]}
    assert max(ch.count(c) for c in ch) <= 2 and not set(ch) & first and all(s["views"] > 0 and FJ.address(s["id"]) for s in SPARES)
    v, d = FJ.version(), FJ.design_version(); monkeypatch.setattr(JT, "SPARES_PATH", os.devnull)
    assert (FJ.version(), FJ.design_version()) == (v, d)                                              # the proof stands on judge_set.json alone
    assert [t["id"] for t in JT.usable()] == TOPS                                                    # a spares file that cannot be read: the set's own tops, as before


# ------------------------------------------------------------------ (a) the free weekly look
def test_the_look_is_one_free_request_for_the_public_state_alone(monkeypatch):
    import requests
    got = []
    class R:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"items": [{"id": "a", "status": {"privacyStatus": "public"}}, {"id": "b", "status": {"privacyStatus": "unlisted"}}]}
    monkeypatch.setattr(JT, "FAKE", False); monkeypatch.setattr(JT, "gheaders", lambda: {"Authorization": "x"})
    monkeypatch.setattr(requests, "get", lambda url, **k: got.append((url, k["params"])) or R())
    assert JT._public(["a", "b", "c"]) == {"a": True, "b": False, "c": False}                         # not in the answer = gone
    assert got == [("https://www.googleapis.com/youtube/v3/videos", {"part": "status", "id": "a,b,c"})]      # maxResults is not supported beside id (Google); no count, no title is asked for
    monkeypatch.setattr(R, "json", lambda self: {"items": []}); assert JT._public(["a", "b"]) is None      # an answer that knows none of them is no answer
    monkeypatch.setattr(requests, "get", lambda url, **k: (_ for _ in ()).throw(OSError("no line"))); assert JT._public(["a"]) is None


def test_the_tick_looks_once_a_week_and_before_it_starts_a_short(tube, setting):
    setting("PAUSED", "FALSE"); tube.gone = {TOPS[0]}
    from whatifs import shorts2 as SH; seen = []; keep = SH.due
    SH.due = lambda *a, **k: seen.append(set(JT.gone())) or False
    try: MG.tick(); MG.tick()
    finally: SH.due = keep
    assert len(tube.asked) == 1 and set(TOPS + SP) <= set(tube.asked[0]) and len(tube.asked[0]) <= 50 and seen[0] == {TOPS[0]}, (tube.asked, seen)
    t = core.now_utc(); JT.weekly(t + 6 * D); assert len(tube.asked) == 1
    JT.weekly(t + 8 * D); assert len(tube.asked) == 2


def test_a_read_that_failed_changes_nothing(tube):
    tube.gone = {TOPS[0]}; JT.weekly(T0); before = core.S("JUDGE_TOPS_STATE"); assert JT.gone() == {TOPS[0]}
    tube.down = True; JT.weekly(T0 + 8 * D); assert JT.gone() == {TOPS[0]} and json.loads(core.S("JUDGE_TOPS_STATE"))["gone"] == json.loads(before)["gone"]
    n = len(tube.asked); JT.weekly(T0 + 8 * D + dt.timedelta(minutes=30)); assert len(tube.asked) == n      # not asked again at every tick
    JT.weekly(T0 + 9 * D); assert len(tube.asked) == n + 1
    tube.down = False; tube.gone = set(); JT.weekly(T0 + 10 * D); assert JT.gone() == set()                 # public again: it has its place back


def test_he_is_told_once_when_a_top_falls_out(tube):
    JT.weekly(T0); assert not _cards("judgetop")
    tube.gone = {TOPS[1]}
    for i in range(1, 5): JT.weekly(T0 + 8 * i * D)
    c = _cards("judgetop"); assert len(c) == 1 and "sixequalsthree" in c[0]["text"] and "no longer public" in c[0]["text"], c
    tube.gone = {TOPS[1], SP[0]}; JT.weekly(T0 + 50 * D); assert len(_cards("judgetop")) == 2


def test_the_cell_switches_it_off(tube, setting):
    tube.gone = {TOPS[0]}; JT.weekly(T0); setting("JUDGE_TOPS_ON", "FALSE")
    assert JT.gone() == set() and [t["id"] for t in JT.usable()] == TOPS and JT.weekly(T0 + 30 * D) is None and len(tube.asked) == 1


# ------------------------------------------------------------------ (b) the first five that are still public
def test_a_film_is_set_beside_the_first_five_that_are_still_public(tube, monkeypatch, film):
    calibrated("D"); tube.gone = {TOPS[0], TOPS[2]}; JT.weekly(T0); _made("SJT1", film); seen = _looks(monkeypatch, [YES], ["pro"])
    s, ev = FJ.film_verdict("SJT1", "short")
    assert s == "fail" and _beside(seen) == [AD(i) for i in (TOPS[1], TOPS[3], TOPS[4], TOPS[5], SP[0])], (s, ev, seen.pairs)      # the set's order, then the spares


def test_with_all_public_the_five_are_as_typed(tube, monkeypatch, film):
    calibrated("D"); JT.weekly(T0); _made("SJT2", film); seen = _looks(monkeypatch, [YES], ["pro"]); FJ.film_verdict("SJT2", "short")
    assert _beside(seen) == [AD(i) for i in TOPS[:5]] and len(tube.asked) == 1                      # and no further look is made when every answer was read


# ------------------------------------------------------------------ (c) gone in the middle of a film's looks
def _model(monkeypatch, tube, say, dies=()):
    """The pair looks stood in by the top each shows: say = {id: (ours first, top first)}, else 'pro'; a top that is gone gives no answer. dies = {look number: id}
    that is deleted right before that look."""
    seen = []
    def pair_look(first, second, episode=None):
        n = len(seen) + 1
        if n in dict(dies): tube.gone.add(dict(dies)[n])
        ours_first = not str(first).startswith("http"); top = (second if ours_first else first).split("v=")[-1].split("/")[-1]; seen.append((top, ours_first))
        if top in tube.gone: FJ._VOID["why"] = "error"; return None
        who = dict(say).get(top, ("pro", "pro"))[0 if ours_first else 1]
        return {"better": ("first" if ours_first else "second") if who == "ours" else ("second" if ours_first else "first"), "why": "stood in"}
    monkeypatch.setattr(FJ, "pair_look", pair_look); return seen


def test_a_top_deleted_between_two_looks_is_replaced_and_what_was_read_stays(tube, monkeypatch, film):
    calibrated("D"); JT.weekly(T0); _made("SJT3", film); _looks(monkeypatch, [YES])
    seen = _model(monkeypatch, tube, {}, dies={3: TOPS[2]})
    s, ev = FJ.film_verdict("SJT3", "short")
    assert s == "fail" and seen == [(i, True) for i in (TOPS[0], TOPS[1], TOPS[2], TOPS[5], TOPS[3], TOPS[4])], (s, ev, seen)      # that pair alone is asked again, beside the next one
    assert ev["chosen"] == "0/5" and not PD._rows("SJT3", FJ.TRIED) and JT.gone() == {TOPS[2]} and len(_cards("judgetop")) == 1      # known to every later film, told once


def test_a_top_deleted_between_the_two_orders_of_its_pair_is_asked_again_in_both(tube, monkeypatch, film):
    calibrated("D"); JT.weekly(T0); _looks(monkeypatch, [YES])
    _made("SJT4", film); seen = _model(monkeypatch, tube, {TOPS[0]: ("ours", "ours"), TOPS[5]: ("ours", "ours")}, dies={2: TOPS[0]}); s, ev = FJ.film_verdict("SJT4", "short")
    assert s == "pass" and seen == [(TOPS[0], True), (TOPS[0], False), (TOPS[5], True), (TOPS[5], False)] and ev["chosen"] == "1/5", (s, seen)      # never a win made of two different Shorts
    tube.gone = set(); JT.look(); _made("SJT5", film)
    seen = _model(monkeypatch, tube, {TOPS[0]: ("ours", "ours")}, dies={2: TOPS[0]}); s, ev = FJ.film_verdict("SJT5", "short")
    assert s == "fail" and seen[2] == (TOPS[5], True) and (TOPS[5], False) not in seen and ev["chosen"] == "0/5"      # the new one won the first order: the pair is lost


def test_a_look_that_is_void_for_another_reason_is_a_try_as_before(tube, monkeypatch, film):
    calibrated("D"); JT.weekly(T0); _made("SJT6", film); seen = _looks(monkeypatch, [YES], [None]); s, ev = FJ.film_verdict("SJT6", "short")
    assert s == "void" and len(seen.pairs) == 1 and len(PD._rows("SJT6", FJ.TRIED)) == 1
    tube.down = True; tube.gone = {TOPS[0]}; _made("SJT7", film); seen = _looks(monkeypatch, [YES], [None]); s, ev = FJ.film_verdict("SJT7", "short")
    assert s == "void" and len(seen.pairs) == 1 and JT.gone() == set()                              # the free read failed: nothing changes


def test_the_looks_beside_a_spare_stay_inside_the_films_money_stop(tube, monkeypatch, film):
    calibrated("D"); JT.weekly(T0); _made("SJT8", film); _looks(monkeypatch, [YES])
    say = {i: ("ours", "pro") for i in TOPS + SP}                                                    # every pair a split: every look is bought
    seen = _model(monkeypatch, tube, say, dies={2: TOPS[0], 4: TOPS[5], 6: SP[0]})
    s, ev = FJ.film_verdict("SJT8", "short"); most = (FJ.LIVE_LOOKS + FJ.LIVE_THIRD) * FJ._worst_inr(60.0) + FJ.LIVE_PAIRS * FJ._worst_inr(60.0 + FJ.SECONDS)
    assert FJ.LIVE_LOOKS * FJ._worst_inr(60.0) + len(seen) * FJ._worst_inr(60.0 + FJ.SECONDS) <= most + 0.01, len(seen)
    assert s == "void" and len(seen) == FJ.LIVE_PAIRS and len(PD._rows("SJT8", FJ.TRIED)) == 1, (s, ev, len(seen))      # stopped at what the door was asked for, a try, never a verdict


# ------------------------------------------------------------------ (d) too few left: nothing is started
def test_with_fewer_than_five_left_no_short_is_started_and_he_gets_one_card(tube, monkeypatch, film):
    from whatifs import judgejob as JJ, shorts2 as SH
    calibrated("D"); every = TOPS + SP; tube.gone = set(every[:len(every) - 5]); JT.weekly(T0); assert PD.may_start("short")[0] is True and len(JT.usable()) == 5
    tube.gone = set(every[:len(every) - 4]); JT.weekly(T0 + 8 * D)
    for _ in range(3): ok, why = PD.may_start("short"); assert ok is False and "4" in why and "public" in why, why
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHJT"); assert r["skipped"] == "judge_void" and r["why"] == why      # before the script, nothing spent
    c = _open(PD.VOID_KEY + "|tops"); assert len(c) == 1 and c[0]["kind"] == "judge_void" and "No Short" in c[0]["text"], c
    assert PD.may_start("short", form="D")[0] is False and len(_open(PD.VOID_KEY + "|tops")) == 1
    _made("SJT9", film); seen = _looks(monkeypatch, [YES])                                            # a film made before: it waits unharmed
    for h in range(30): assert PD.sweep(T0 + h * D) == {"judged": [], "lost": []}
    assert seen == [] and PD.waited_h("SJT9") == 0.0 and not PD._rows("SJT9", FJ.TRIED) and JJ.open_films() == [] and FJ.film_verdict("SJT9", "short")[0] == "void"
    tube.gone = set(); JT.weekly(T0 + 16 * D); assert PD.may_start("short")[0] is True and not _open(PD.VOID_KEY + "|tops") and JJ.open_films() == ["SJT9"]


# ------------------------------------------------------------------ (e) the proof itself (the offline proving run: tests/test_s1j_calibrate.py's Rig)
def test_the_proof_leaves_a_gone_pair_out_says_so_and_still_passes(tube, monkeypatch, tmp_path):
    from tests.test_s1j_calibrate import Rig
    rig = Rig(monkeypatch, tmp_path); p = rig.js["pairs"]; tube.gone = {p[0]["flop"], p[1]["hit"]}
    row = rig.run(); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and ev["gone"] == sorted(tube.gone) and ev["marks"]["M8"].startswith("6/12"), ev      # 6 of its 8 pairs, over its own minimum
    assert not tube.gone & set(rig.calls) and not [k for k in rig.porder if set(k) & tube.gone]      # no look is bought of a film that is gone, nor of its pair
    assert "gone" not in json.loads(FJ.write_row("D", "fail", None, {}, 0)["evidence"])


def test_a_gone_changed_design_top_never_shuts_the_door(tube, monkeypatch, tmp_path):
    from tests.test_s1j_calibrate import Rig
    rig = Rig(monkeypatch, tmp_path); d = rig.js["design_tops"][0]["id"]; tube.gone = {d}; row = rig.run(); ev = json.loads(row["evidence"])
    assert d not in rig.calls and ev["gone"] == [d] and FJ.door_minus_design(ev)                      # M4's design part is proven on the stills (JOB 45): the door reads the rest


def test_a_proof_that_can_no_longer_reach_its_own_minimum_stops_before_any_paid_look(tube, monkeypatch, tmp_path):
    from tests.test_s1j_calibrate import Rig
    rig = Rig(monkeypatch, tmp_path); tube.gone = {TOPS[3]}
    row = rig.run(); ev = json.loads(row["evidence"])
    assert rig.n == rig.pn == 0 and row["status"] == "fail" and ev["rupees"] == 0 and ev["gone"] == [TOPS[3]] and "5 of its 6 tops" in ev["why"], ev      # its bar asks for all six: a paid run could not pass
    tube.gone = {p["flop"] for p in rig.js["pairs"][:5]}; ev = json.loads(rig.run()["evidence"]); assert rig.n == rig.pn == 0 and "3 of its 8 pairs" in ev["why"], ev


def test_a_failed_read_leaves_the_proofs_set_as_it_was_known(tube, monkeypatch, tmp_path):
    from tests.test_s1j_calibrate import Rig
    rig = Rig(monkeypatch, tmp_path); tube.down = True; tube.gone = {TOPS[3]}; row = rig.run()
    assert row["status"] == "pass" and "gone" not in json.loads(row["evidence"])

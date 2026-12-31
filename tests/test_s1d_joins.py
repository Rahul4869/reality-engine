"""STAGE 1 D12 - THE JOINS with job 26's door (whatifs/publicdoor.py, T12): the film judge's check proves the judge for ONE form and for the judge
as it is NOW, so the question a Short asks before any paid call reads the row of its OWN form (Feature_Ledger: stage public_door, feature
judge_calibrated, episode_id JUDGE-<form>) and takes a pass only for the judge's current version. Fake mode, no keys, no network."""
import pytest
from whatifs import core, publicdoor as PD, shorts2 as SH
from tests.test_s1d_clips import _d_run
from tests.test_s1d_look import _rows, calibrated


class Reached(BaseException):
    """Raised by the first step after the questions (never swallowed by an `except Exception`): reaching it = the Short was started."""


def _told(key): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == key]


def test_judge_ready_needs_the_current_version(monkeypatch):
    monkeypatch.setattr(PD, "_judge_version", lambda: "v2")                          # the judge as it is now
    from whatifs import filmjudge as FJ; monkeypatch.setattr(FJ, "version", lambda: PD._judge_version())      # JOB 39: the design row's reader (filmjudge.design_ready) asks the same judge
    assert PD.judge_ready("D") == (False, "the film judge is not calibrated for form D yet")      # never checked
    calibrated("A"); ok, why = PD.judge_ready("D")
    assert not ok and "form D" in why and PD.judge_ready("A")[0]                     # another form's pass is not form D's
    calibrated("D", version="v1"); assert PD.judge_ready("D") == (False, "the film judge changed since its last calibration")      # a pass of the judge as it WAS
    calibrated("D"); assert PD.judge_ready("D")[0] is True
    calibrated("A", status="fail"); assert PD.judge_ready("D")[0] and not PD.judge_ready("A")[0]      # a later fail of another form does not take D's pass
    calibrated("D", status="fail"); assert PD.judge_ready("D")[0] is False           # the newest row of its OWN form decides
    calibrated("D"); assert PD.judge_ready("D")[0]
    monkeypatch.setattr(PD, "_judge_version", lambda: "v3"); assert PD.judge_ready("D")[0] is False   # the judge changed after its check: unproven again
    assert PD.judge_ready()[0] is False                                              # asked without a form: the newest row of any form, as job 26 typed it


def test_a_short_asks_the_judge_of_its_own_form_before_any_paid_call(monkeypatch, tmp_path, setting):
    _d_run(monkeypatch, tmp_path, setting, judge=None)                               # form D can be made (its sheet filed); no judge is planted
    calibrated("A")                                                                  # a judge is calibrated - for another form: the first question says yes
    for _ in range(3): r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12J")
    assert r == {"ok": False, "skipped": "judge_void", "why": "the film judge is not calibrated for form D yet"}, r
    assert not [x for x in core.store().rows("Specials") if x.get("id") == "SHD12J"] and not _rows("SHD12J")      # not started: no record, nothing spent
    told = _told(PD.VOID_KEY + "|D"); assert len(told) == 1 and told[0]["status"] != "ANSWERED" and not _told(PD.VOID_KEY)      # told once, in words true of a Short
    assert "No Short" in str(told[0]) and "or video" not in str(told[0])
    calibrated("D"); monkeypatch.setattr(SH, "est_inr", lambda fmt: (_ for _ in ()).throw(Reached(fmt)))
    with pytest.raises(Reached): SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12J")      # the judge of form D is ready: the Short is started
    assert _told(PD.VOID_KEY + "|D")[0]["status"] == "ANSWERED"                      # and the line he was sent is closed by the point that saw it
    setting("SHORT_SHEET_FILE", ""); calibrated("D", status="fail"); calibrated("A")  # form D cannot be made AND its judge is not ready: the cells are said first,
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD12K"); assert r["skipped"] == "form_d", r      # he is told nothing about the judge for a Short that could not be made anyway
    assert len(_told(PD.VOID_KEY + "|D")) == 1


def test_row_ds_pace_is_read_from_the_judges_table(monkeypatch):
    """JOB 30 E2: the pace a form-D plan is held to is the film judge's own table (filmjudge.GATES), read when asked - the row keeps no copy of it."""
    from whatifs import filmjudge as FJ, formats as FMT, shortab as AB
    G, p = FJ.GATES, FMT.pace("D")
    assert (p["median_s"], p["longest_s"], p["first_s"], p["last_s"], p["third_per_10s"]) == (G["median_shot_s"], G["longest_shot_s"][1], G["first_change_s"][1], G["last_shot_s"][1], G["third_rate_per_10s"][0])
    assert set(FMT.SHORTS["D"]["pace"]) == {"explain"} and p["explain"] == FMT.SHORTS["D"]["pace"]["explain"]      # the row's own number is the one the judge's table does not hold
    assert FMT.pace("A") == {} and FMT.pace("nope") == {}                                                        # a form without a pace of its own
    pl = {"seconds": 60.0, "shots": [{"start": 1.5 * i, "end": 1.5 * (i + 1), "figure": False} for i in range(40)]}
    assert AB.pace_report(pl, "D")["problems"] == [] and len(AB.paced([{"start": 0.0, "end": 60.0, "figure": False}], "D", 60.0)) >= 1
    monkeypatch.setitem(FJ.GATES, "median_shot_s", (1.0, 1.4))                                                   # the judge's table moves: the plan's measure moves with it, with no edit here
    assert FMT.pace("D")["median_s"] == (1.0, 1.4) and any("the median shot is 1.5 s (1 to 1.4 s)" in x for x in AB.pace_report(pl, "D")["problems"])
    monkeypatch.setitem(FJ.GATES, "longest_shot_s", (None, 1.2)); assert any("one shot stays 1.5 s (at most 1.2 s)" in x for x in AB.pace_report(pl, "D")["problems"])


# ------------------------------------------------------------------ JOB 30 E2: the sweep's per-film judge (filmjudge.film_verdict, called by publicdoor.sweep)
import datetime as dt, json, os
from tests.s1j_kit import make_film, words

T0 = dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc)
YES = {"opening": 1.0, "score": 8.0, "why": "a clear count", "same_figure": True, "explaining": True, "captions_ok": True, "look_ok": True, "ends_clean": True, "design_changes": False}


def _made(sid, film, form="D", script=None, status=None, sha=None):
    """A made Short as shorts2 leaves it at the door: its master kept in Drive (the fake one), its hash on its record, no verdict yet."""
    from whatifs import publish as PUB, release as REL
    fid, _ = PUB.drive_upload(str(film), sid + ".mp4")
    core.store().append("Specials", [{"id": sid, "kind": "short", "format": form, "status": status or PD.NO_VERDICT, "ts": core.iso(T0), "made": core.iso(T0),
                                      "file": "drive:" + fid, "sha": sha or REL.sha(str(film)), "script": words(174) if script is None else script}])
    PD.record_stills(sid, "pass", {"noes": [], "inserts": []})          # MOVED BY JOB 45 (item 1): a made Short carries its stills answer (the same figure, one style); the door wants it pass


def _verdict_ev(sid): return PD._ev(PD._rows(sid, PD.VERDICT)[-1])


def _looks(monkeypatch, answers, chosen=("ours",)):
    """The model half stood in: each look takes the next answer of the list (the last one again when the list is used up) and each PAIR look the next word of
    `chosen` the same way - "ours", "pro", or None for a void one. What each was shown is kept: the list = the looks, its .pairs = the pair looks."""
    from whatifs import filmjudge as FJ
    class Seen(list): pass
    seen = Seen(); seen.pairs = []
    def look(src, seconds=FJ.SECONDS, episode=None):
        seen.append((str(src), episode)); a = answers[min(len(seen), len(answers)) - 1]
        FJ._VOID["why"] = "unread" if a is None else ""      # as the real look: it says why it was void and clears the reason of the call before (a "cap" left by an earlier test counted no try)
        return None if a is None else dict(a)
    def pair_look(first, second, episode=None):
        seen.pairs.append((str(first), str(second), episode)); c = chosen[min(len(seen.pairs), len(chosen)) - 1]
        FJ._VOID["why"] = "unread" if c is None else ""
        ours, pro = ("second", "first") if str(first).startswith("http") else ("first", "second")          # a top is shown by its address, our film as a file
        return None if c is None else {"better": ours if c == "ours" else pro, "why": "stood in"}
    monkeypatch.setattr(FJ, "look", look); monkeypatch.setattr(FJ, "pair_look", pair_look); return seen


def test_the_sweep_judges_a_made_short_once_from_its_drive_master(monkeypatch, tmp_path):
    from whatifs import filmjudge as FJ, release as REL
    monkeypatch.setattr(PD, "LEGACY", False)
    film = make_film(tmp_path / "good.mp4", 60, shot=1.6); _made("SHJ1", film); seen = _looks(monkeypatch, [YES])
    assert PD.sweep(T0) == {"judged": [], "lost": []} and seen == [] and seen.pairs == []          # no proven judge at all: nobody looks
    calibrated("A"); assert PD.sweep(T0 + dt.timedelta(hours=1))["judged"] == [] and seen == [] and seen.pairs == []    # another form's judge is not this Short's: it waits, nothing is paid
    assert PD.verdict("SHJ1")[0] == "void"
    calibrated("D"); out = PD.sweep(T0 + dt.timedelta(hours=2))
    assert out["judged"] == ["SHJ1"] and PD.verdict("SHJ1") == ("pass", REL.sha(film))             # the pass is for THIS cut: the master's own hash
    assert len(seen) == FJ.LIVE_LOOKS == 2 and len(seen.pairs) == 2 and FJ.LIVE_PAIRS == 2 * FJ.PUBLISH_TOPS == 10      # MOVED BY JOB 45 (item 4): the pair looks stop once the publish gate's verdict is decided - all ours: the first pair won both orders, 2 pair looks (it was 10) # JOB 36 item 3 (b), THE PUBLISH GATE: two looks, then ten pair looks (MOVED BY JOB 35's mend 2: it was two looks alone)
    assert all(ep == "SHJ1" for _s, ep in seen) and all(ep == "SHJ1" for _a, _b, ep in seen.pairs)                # every look's spend is booked on the Short
    small = seen[0][0]; tops = [FJ.address(t["id"]) for t in FJ.load_set()["tops"][:FJ.PUBLISH_TOPS]]
    assert [(a, b) for a, b, _ep in seen.pairs] == [x for t in tops for x in ((small, t), (t, small))][:2]       # MOVED BY JOB 45: the first 2 of that order (it was all 10) # beside the set's first 5 tops, top by top: ours shown first, then the top shown first
    assert small != str(film) and small.endswith(".mp4") and not os.path.exists(small)                             # the model sees the small copy, deleted after the looks
    ev = _verdict_ev("SHJ1")
    assert ev["judge_version"] == FJ.version() == ev["version"] and ev["rows"] == "pass" and ev["chosen"] == "1/5" and ev["scores"] == [8.0, 8.0] and ev["form"] == "D"
    assert "mark" not in ev                                                                          # MOVED BY JOB 35's mend 2: it was ev["mark"] == 6.5 - the score is a record now, never what a film is held to
    assert ev["measures"]["median_shot_s"] == 1.6 and FJ.code_gates(ev["measures"]) == []           # the code half read the MASTER (fetched from Drive: no path was handed in)
    assert PD.may_go_public("SHJ1", "R1", film, "short", T0)[0] is True                             # ... and the door now lets this cut out
    PD.sweep(T0 + dt.timedelta(hours=3)); assert len(seen) == 2 and len(seen.pairs) == 2            # MOVED BY JOB 45: 2 pair looks (it was 10) # judged ONCE: its verdict stands, no look is paid twice


def test_a_film_the_code_half_fails_is_failed_for_free(monkeypatch, tmp_path):
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(PD, "LEGACY", False); calibrated("D"); seen = _looks(monkeypatch, [YES])
    _made("SHJ2", make_film(tmp_path / "slow.mp4", 60, shot=3.4))
    assert PD.sweep(T0)["judged"] == ["SHJ2"] and PD.verdict("SHJ2")[0] == "fail" and seen == [] and seen.pairs == []   # a cut every 3.4 s: out of the judge's pace - no look is bought for it
    assert "median_shot_s" in _verdict_ev("SHJ2")["gates"]
    _made("SHJ3", make_film(tmp_path / "ok.mp4", 60, shot=1.6), script=words(60))                  # 1 word a second: the script's pace fails its gate
    assert PD.sweep(T0 + dt.timedelta(hours=1))["judged"] == ["SHJ3"] and _verdict_ev("SHJ3")["gates"] == ["words_per_s"] and seen == [] and seen.pairs == []


def test_a_pass_needs_every_row_a_settled_yes_and_the_choice_beside_the_tops(monkeypatch, tmp_path):
    """JOB 36 item 3 (b). MOVED BY JOB 35's mend 2: it was 'a pass needs both looks at the mark with every proven row' - the score mark is gone (proving run 3
    scored every pro 7 and ours 4 to 6: the score does not tell them apart). The rows first (filmjudge.publish_rows): a row both looks say no on fails the film
    and NO pair look is bought; two looks that differ buy the ONE third look and two of three decide. Then the choice beside the first 5 tops, both orders
    (filmjudge.publish_choice). MOVED BY main's judge fix (PR #27, merged into stage 1 by JOB 36): a pair seen in both orders is ONE decision - the film
    passes when it wins BOTH orders beside at least 1 of the 5 tops, and the why says so; it said 'it was chosen in k/5'."""
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(PD, "LEGACY", False); calibrated("D"); film = make_film(tmp_path / "f.mp4", 60, shot=1.6)
    no = lambda k: dict(YES, **{k: False})
    for n, (answers, looks, word) in enumerate([([no("captions_ok")], 2, "captions_ok"), ([no("explaining")], 2, "explaining"), ([no("look_ok")], 2, "look_ok"),
                                                ([no("same_figure")], 2, "figure"),                                # form D has a figure: 'the figure changes', said by both looks
                                                ([YES, no("ends_clean"), no("ends_clean")], 3, "ends_clean")]):    # the looks differ: the third look sides with the no
        sid = f"SHK{n}"; seen = _looks(monkeypatch, answers); _made(sid, film)
        assert PD.sweep(T0 + dt.timedelta(hours=n))["judged"] == [sid] and PD.verdict(sid)[0] == "fail", (n, PD.verdict(sid))
        assert len(seen) == looks and seen.pairs == [] and word in _verdict_ev(sid)["why"], (n, seen, _verdict_ev(sid))
    seen = _looks(monkeypatch, [YES, no("captions_ok"), YES]); _made("SHK7", film)                  # the looks differ and the third sides with the yes: the rows pass
    assert PD.sweep(T0 + dt.timedelta(hours=7))["judged"] == ["SHK7"] and PD.verdict("SHK7")[0] == "pass" and len(seen) == 3 and len(seen.pairs) == 2      # MOVED BY JOB 45: 2 pair looks decide it (it was 10)
    seen = _looks(monkeypatch, [dict(YES, score=2.0, same_figure=None)]); _made("SHK8", film)        # a low score is a record, never a mark; 'no figure seen' is not 'the figure changes'
    assert PD.sweep(T0 + dt.timedelta(hours=8))["judged"] == ["SHK8"] and PD.verdict("SHK8")[0] == "pass" and _verdict_ev("SHK8")["scores"] == [2.0, 2.0]
    for n, k in enumerate((0, 2, 3, 10)):                                                             # the choice: our film chosen in the first k of the 10 pair looks
        sid = f"SHC{k}"; picks = ["ours"] * k + ["pro"] * (10 - k); seen = _looks(monkeypatch, [YES], picks); _made(sid, film); want, said, asked = PD.choice_early(lambda i: picks[i])      # MOVED BY JOB 45 (item 4): the early stop's verdict (always publish_choice's) and its looks; it was publish_choice(picks) on all 10
        assert PD.sweep(T0 + dt.timedelta(hours=10 + n))["judged"] == [sid] and PD.verdict(sid)[0] == want == FJ.publish_choice(picks)[0] and len(seen.pairs) == len(asked) and _verdict_ev(sid)["chosen"] == said, (k, PD.verdict(sid))
    assert PD.verdict("SHC0")[0] == "fail" and _verdict_ev("SHC0")["why"] == "the choice: beside 5 tops it won both orders in 0/5 pairs" and PD.verdict("SHC10")[0] == "pass"      # the two ends, typed: never chosen fails, always chosen passes
    assert PD.verdict("SHC2")[0] == "pass" and _verdict_ev("SHC2")["chosen"] == "1/5"                 # both orders beside the first top: one pair won is enough (PUBLISH_PASS 1 of 5)
    seen = _looks(monkeypatch, [YES], ["ours", "pro"] * 5); _made("SHC5", film)                     # chosen every time it was shown first and never when the top was: every pair split, no pair won
    assert PD.sweep(T0 + dt.timedelta(hours=14))["judged"] == ["SHC5"] and PD.verdict("SHC5")[0] == "fail" and _verdict_ev("SHC5")["chosen"] == "0/5" and len(seen.pairs) == 10


def test_a_try_that_ends_void_is_never_a_verdict_and_is_paid_a_bounded_number_of_times(monkeypatch, tmp_path):
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(PD, "LEGACY", False); calibrated("D"); film = make_film(tmp_path / "f.mp4", 60, shot=1.6); _made("SHV1", film)
    seen = _looks(monkeypatch, [YES, None])                                                         # the second look comes back void (unread, a failed call)
    for h in range(FJ.LIVE_TRIES + 3): assert PD.sweep(T0 + dt.timedelta(hours=h))["judged"] == []
    assert PD.verdict("SHV1")[0] == "void" and len(PD._rows("SHV1", FJ.TRIED)) == FJ.LIVE_TRIES == 3, (PD.verdict("SHV1"), [PD._ev(r) for r in PD._rows("SHV1", PD.VERDICT)[-1:]], list(seen))   # tried LIVE_TRIES times and no more: a film nobody can read is not looked at for ever
    assert len(seen) == 2 + (FJ.LIVE_TRIES - 1) and seen.pairs == []                                # the first try: one good look and the void one; every later try ends at its first void look; no pair look on looks that settle nothing
    assert PD.waited_h("SHV1") == float(FJ.LIVE_TRIES + 2)                                          # its judged hours grow: the door's own end (lost and owed) still comes
    # JOB 36 item 3 (b): a HOLD is a void try too (else every tick would buy the looks again) - rows the looks do not settle, and a pair look that is void
    _made("SHV4", film); seen = _looks(monkeypatch, [YES, dict(YES, look_ok=False), dict(YES, look_ok=None)])      # the looks differ and the third has no answer on that row
    for h in range(FJ.LIVE_TRIES + 2): assert PD.sweep(T0 + dt.timedelta(hours=20 + h))["judged"] == []
    assert PD.verdict("SHV4")[0] == "void" and len(PD._rows("SHV4", FJ.TRIED)) == FJ.LIVE_TRIES and len(seen) == 3 + 2 * (FJ.LIVE_TRIES - 1) and seen.pairs == []
    _made("SHV5", film); seen = _looks(monkeypatch, [YES], ["ours", "pro", "ours", None])            # the 4th pair look is void: the buying stops at it (MOVED BY JOB 45: the first pair split, so the verdict is still open at the 4th; with "ours" twice the first pair decided it)
    for h in range(FJ.LIVE_TRIES + 2): assert PD.sweep(T0 + dt.timedelta(hours=40 + h))["judged"] == []
    assert PD.verdict("SHV5")[0] == "void" and len(PD._rows("SHV5", FJ.TRIED)) == FJ.LIVE_TRIES and len(seen) == 2 * FJ.LIVE_TRIES and len(seen.pairs) == 4 + (FJ.LIVE_TRIES - 1)
    # a long video is never judged by a judge proven on Shorts; a master that is not THE master is not judged; nor is a Short whose month has no room for the looks
    assert FJ.film_verdict("EP1", "long")[0] == "void"
    _made("SHV2", film, sha="0" * 64); seen = _looks(monkeypatch, [YES])
    s, ev = FJ.film_verdict("SHV2", "short"); assert s == "void" and "master" in ev["why"] and seen == []
    _made("SHV3", film); from whatifs import governor as G
    most = (FJ.LIVE_LOOKS + FJ.LIVE_THIRD) * FJ._worst_inr(60.0) + FJ.LIVE_PAIRS * FJ._worst_inr(60.0 + FJ.SECONDS)
    assert 200.0 < most < 203.0          # MOVED BY JOB 45 (item 2): no design look is bought any more - Rs 201.29, was 242 to 245 with the 3 design looks         # MOVED BY JOB 39 (the M4 caller patch: + the 3 design looks of our film, as many as the money door now holds): about Rs 244 at Rs 117 a dollar, was 200 to 203 (13 looks)         # MOVED BY JOB 35's mend 2: the worst case of 13 looks (3 of our film, 10 of our film beside a top's first 75 s), about Rs 201 at Rs 117 a dollar; it was LIVE_LOOKS * _worst_inr(60.0), about Rs 28
    monkeypatch.setattr(G, "production_room_inr", lambda: most - 0.01)
    s, ev = FJ.film_verdict("SHV3", "short"); assert s == "void" and "money" in ev["why"] and seen == [] and seen.pairs == [] and not PD._rows("SHV3", FJ.TRIED)      # no try is counted for a look nobody made
    monkeypatch.setattr(G, "production_room_inr", lambda: most)
    assert FJ.film_verdict("SHV3", "short")[0] == "pass" and len(seen) == 2 and len(seen.pairs) == 2          # MOVED BY JOB 45 (item 4): 2 pair looks decide it (it was 10)


def test_a_looks_cost_is_booked_on_the_film_the_live_judge_names(monkeypatch, tmp_path):
    """JOB 36 item 3 (a): main's look and pair look are ONE call (filmjudge._asked). The live judge names its Short on each (episode=) and _asked hands the
    name to models._gemini, which books the call's cost row on it. The proving run names no film: then no episode is sent at all."""
    from whatifs import filmjudge as FJ, models as M
    sent, good = [], {"opening_act": "yes", "same_figure": "yes", "explaining": "yes", "captions_ok": "yes", "look_ok": "yes", "ends_clean": "yes", "design_changes": "no", "score": 7, "why": "clear"}
    monkeypatch.setattr(FJ, "FAKE", False); monkeypatch.setattr(M, "last_call", lambda: {"role": FJ.LOOK_ROLE})
    monkeypatch.setattr(M, "_gemini", lambda role, system, prompt, mt, t, s, j, **k: sent.append(k) or json.dumps({"better": "first", "why": "clear"} if prompt == FJ.PAIR_QUESTION else good))
    f = make_film(tmp_path / "o.mp4", 6, shot=2); adr = FJ.address("abcdefghijk")
    assert FJ.look(f, 6, episode="SHE1")["score"] == 7 and FJ.pair_look(f, adr, episode="SHE1")["better"] == "first" and FJ.pair_look(adr, f, episode="SHE1")["better"] == "first"
    assert [k.get("episode") for k in sent] == ["SHE1"] * 3                                         # a look, and a pair look in both orders: each booked on the Short
    assert FJ.look(f) and FJ.look(adr) and FJ.pair_look(f, adr) and len(sent) == 6 and all("episode" not in k for k in sent[3:])      # no film named: nothing sent


def test_the_publish_gates_looks_are_in_a_form_d_shorts_estimate(setting):
    """The one cost model: a form-D Short's estimate carries the film judge's looks (the form the judge is proven for; the other forms are not judged).
    JOB 36 item 3 (d). MOVED BY JOB 35's mend 4: it was the 2 looks at the stranger's price (n 2, Rs 10.24 a 60 s Short at Rs 117 a dollar). The publish gate
    buys 13 at most: 3 looks at the proving run's MEASURED price (filmjudge._look_inr) and 10 pair looks at their ESTIMATED price (filmjudge._pair_inr: none
    is measured yet) - ONE line, its key kept (finance's Google lines read it). JOB 39 added the 3 design looks (16); MOVED BY JOB 53 item 1: JOB 45 (#38)
    took the design looks out of film_verdict (M4 moved to the stills), so the line is 13 again."""
    from whatifs import costguard as CG, filmjudge as FJ
    L = {l["key"]: l for l in CG.lines("short", fmt="D", seconds=60.0)}; n = FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_PAIRS      # MOVED BY JOB 53 item 1 (JOB 45: no design look in film_verdict): was + FJ.LIVE_DESIGN
    want = (FJ.LIVE_LOOKS + FJ.LIVE_THIRD) * FJ._look_inr() + FJ.LIVE_PAIRS * FJ._pair_inr()
    assert n == 13 and L["film_judge"]["n"] == n and L["film_judge"]["calls"] == {"video:gem_pro": n} and L["film_judge"]["inr"] == pytest.approx(want, abs=0.01)
    assert 52.0 < L["film_judge"]["inr"] < 52.9                                                     # MOVED BY JOB 53 item 1 (JOB 45 took the 3 design looks out of film_verdict): about Rs 52.41 again, was Rs 60.45; MOVED BY JOB 39 (the M4 caller patch: + 3 design looks at Rs 2.68 each): about Rs 60.45 a Short at Rs 117 a dollar; was Rs 52.40 (REPORT_JOB_35 H)
    assert len([l for l in CG.lines("short", fmt="D", seconds=60.0) if "judge" in l["key"] and "film" in l["key"]]) == 1
    assert "film_judge" not in {l["key"] for l in CG.lines("short", fmt="A", seconds=60.0)}

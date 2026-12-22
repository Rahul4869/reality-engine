"""LESSONS 1 (22 Dec 2026, BRIEFS/LESSONS_BRIEF.md point 1; NO_HANDS row 16): a refused Short teaches the next one. The reasons of the last nos of a form
(the film judge's, the finished file's, the pictures') reach the step that can mend them - the writing, the picture words, the clip words, the voice -
never in a judge's own words; after three nos in a row the next Short has another topic and another opening; the same reason three times is one card
with the true reason; a reason that has not come back in ten Shorts drops out. Fake mode, no keys, no network."""
import datetime as dt
import json
import re
import pytest
from whatifs import core, fakes as FK, filmjudge as FJ, formats as FMT, looks as LK, models as MDL, notify as NT, publicdoor as PD, samplekinds as SK, sellers as SL, shorts2 as SH
from whatifs.core import store
from tests import test_s1d_look as LT
from tests.s1j_kit import GOOD
from tests.test_s1d_clips import _d_run

NOW = dt.datetime(2027, 1, 5, 6, 0, tzinfo=dt.timezone.utc)
H = lambda n: dt.timedelta(hours=n)
TOPIC = {"premise": "What if rain fell upward?", "origin": "bench"}


def _short(sid, status="POSTED", made=True, ago=24, fmt="D", **kw):
    t = core.iso(NOW - H(ago))
    store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "title": "t", "format": fmt, "status": status, "made": t if made else "", "premise": f"What if {sid} happened?",
                                      "hook": "when", "script": "Line one here.\nLine two here."}, **kw)])

def _judged_no(sid, ago=24, fmt="D", noes=(), **ev):
    """A Short the film judge refused: its verdict on record, its row settled by the door's own code."""
    _short(sid, "AWAITING_APPROVAL", ago=ago, fmt=fmt)
    if noes: PD.record_stills(sid, "fail", {"noes": list(noes)})
    PD.record(sid, "fail", ev, "d1", "j1"); store().update("Specials", "id", sid, {"status": "FILE_HELD (film_verdict)"})

def _file_no(sid, check, said, ago=24, fmt="D"):
    """A Short the gate of its finished file kept back."""
    _short(sid, f"FILE_HELD ({check})", ago=ago, fmt=fmt)
    store().append("Feature_Ledger", [{"ts": core.iso(NOW - H(ago)), "episode_id": sid, "stage": "short_file", "feature": check, "status": "FAIL", "evidence": said, "promise": ""}])

def _prompts(monkeypatch):
    seen = []
    def many(jobs, workers=4):
        seen.extend(j["system"] + "\n" + j["prompt"] for j in jobs)
        return [json.loads(FK.fake_reply("short_script", j["prompt"])) for j in jobs]
    monkeypatch.setattr(MDL, "ask_many", many)
    real = MDL.ask
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, **k: (seen.append(f"[{role}] {system}\n{prompt}") if role == "short_writer" else None) or real(role, system, prompt, **k))
    return seen

def _dir(root, name): d = root / name; d.mkdir(); return d

def _cards(): return [r for r in store().rows("Owner_Actions") if r.get("kind") in ("slot_skipped", SH.BREAKER)]


# ------------------------------------------------------------------ (a) the reasons reach the step that can mend them
def test_the_judges_and_the_file_gates_reasons_reach_the_writer(monkeypatch):
    _judged_no("SHL1", 60, gates=["longest_shot_s"], measures={"longest_shot_s": 9.4}, why="code gates: longest_shot_s")
    _file_no("SHL2", "short_stranger", "the stranger said: a man in the rain", 30)
    seen = _prompts(monkeypatch); SH.write(TOPIC, "D", "when", "SHL9", [])
    assert len(seen) >= 3
    for p in seen:                                                                                  # each of the three scripts, and every rewrite of the winner
        assert "WHY OUR LAST SHORTS WERE STOPPED" in p, p[-900:]
        assert p.index("did not understand") < p.index("stayed on the screen too long"), p[-900:]        # newest first


def test_the_reasons_of_another_form_a_posted_short_and_his_own_word_teach_nothing(monkeypatch):
    _judged_no("SHL1", 60, fmt="A", gates=["longest_shot_s"], measures={"longest_shot_s": 9.4})
    _short("SHL2", "HELD (his word: Don't publish)"); _short("SHL3", "FILE_HELD (no film verdict)"); _short("SHL4")
    seen = _prompts(monkeypatch); SH.write(TOPIC, "D", "when", "SHL9", [])
    assert not [p for p in seen if "WERE STOPPED" in p]


def test_the_switch_takes_every_reason_out(monkeypatch, setting):
    from whatifs import lessons as LES
    _judged_no("SHL1", 60, noes=("figure",), stills="fail"); assert LES.told("write", "D") and LES.told("picture", "D")
    setting("SHORT_LESSONS_ON", "FALSE")
    assert not any(LES.told(s, "D") for s in LES.STEPS) and core.DEFAULTS["SHORT_LESSONS_ON"][0] == "TRUE"


def test_the_picture_words_and_the_clip_words_carry_their_reasons(monkeypatch, tmp_path, setting):
    """The buys themselves: what the picture maker and the clip maker are sent, inside the sellers' limit."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    clean, shots, _s, err = LT._make(_dir(tmp_path, "a"), monkeypatch, setting, "SHLP"); assert err is None, err
    clips0 = [c["text"] for c in LT.CLIPS]
    _judged_no("SHL1", 60, gates=["frame0_light", "fade"], measures={"frame0_light": 40.0, "fade": True}); _judged_no("SHL2", 30, noes=("figure",), stills="fail")
    from whatifs import lessons as LES
    fig, dark, bright = LES.FAULTS["figure"]["picture"], LES.FAULTS["dark_first"]["picture"], LES.FAULTS["fade"]["clip"]
    got, shots, _s, err = LT._make(_dir(tmp_path, "b"), monkeypatch, setting, "SHLP"); assert err is None, err
    assert len(got) == len(clean)                                                                   # nothing more is bought for it
    for a, b in zip(clean, got):
        s = shots[b["i"]]; assert len(b["text"]) <= SK.TEXT_MOST and b["text"].isascii()
        assert (fig in b["text"]) == bool(s["figure"]), b                                            # the man's reason only where he is drawn
        assert (dark in b["text"]) == (b["i"] == 0), b                                               # the first picture's light only on the first picture
        assert LK.plain(s["picture"])[:60] in b["text"], b                                          # the shot's own words stay
        if not s["figure"]: assert a["text"] == b["text"]
    assert LT.CLIPS and all(bright in c["text"] and len(c["text"]) <= SK.TEXT_MOST for c in LT.CLIPS) and not any(bright in t for t in clips0)


def test_the_voice_is_told_when_it_was_too_slow(monkeypatch, tmp_path, setting):
    setting("SHORT_VOICE_D", "voice_google|Charon")
    from whatifs import voice as VO, lessons as LES
    styles = []; real = VO.narrate
    monkeypatch.setattr(VO, "narrate", lambda *a, **k: styles.append(k["speaker_blends"][FMT.SHORT_VOICE].gstyle) or real(*a, **k))
    def speak(n):
        wd = tmp_path / n; wd.mkdir(); del styles[:]
        with FMT.short_using("D"): SH.voice(LT.SC, "SHLV" + n, str(wd))
        return styles[0]
    before = speak("a"); _judged_no("SHL1", 30, gates=["words_per_s"], measures={"words_per_s": 2.1})
    assert LES.FAULTS["voice_slow"]["voice"] not in before and speak("b").startswith(LES.FAULTS["voice_slow"]["voice"])
    PD.record("SHL1", "fail", {"gates": ["words_per_s"], "measures": {"words_per_s": 3.9}}, "d1", "j1")      # too fast is the other way round
    assert speak("c").startswith(LES.FAULTS["voice_fast"]["voice"])


def test_a_whole_run_reads_the_reasons_and_buys_with_them(monkeypatch, tmp_path, setting):
    """The live caller: shorts2.run, from the writer to the clips."""
    _d_run(monkeypatch, tmp_path, setting); monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD))
    from whatifs import lessons as LES
    _judged_no("SHL1", 60, noes=("figure",), stills="fail"); _judged_no("SHL2", 30, gates=["fade"], measures={"fade": True})
    seen = _prompts(monkeypatch); bought = []; door = SL.buy
    monkeypatch.setattr(SL, "buy", lambda kind, text, *a, **k: bought.append((kind, text)) or door(kind, text, *a, **k))
    r = SH.run(force=True, publish=False, now=NOW, episode_id="SHLRUN"); assert r["ok"], r
    assert seen and all(LES.FAULTS["figure"]["write"] in p for p in seen)
    assert [t for k, t in bought if k.startswith("pic_") and LES.FAULTS["figure"]["picture"] in t]
    clips = [t for k, t in bought if k.startswith("clip_")]; assert clips and all(LES.FAULTS["fade"]["clip"] in t for t in clips)


# ------------------------------------------------------------------ never a judge's own mark or question
def _grams(text, n=4):
    w = re.findall(r"[a-z']+", str(text).lower()); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}

def test_no_reason_is_worded_as_a_judge_words_it():
    """The writer mends the fault; it never learns the judge's question, its mark or its number."""
    from whatifs import lessons as LES, stranger as STRG, prompts as P
    from whatifs.org import look as LOOK
    asked = [FJ.QUESTION, FJ.PAIR_QUESTION, LOOK.SYSTEM, SH.STILLS_LOOK, SH.PICTURE_EYE, SH.STILLS_SYSTEM] + [q for _k, q, _l in LOOK.RUBRIC] + [str(x) for x in SH.STILLS_OWN]
    asked += [v for v in vars(STRG).values() if isinstance(v, str) and "?" in v and len(v) > 120]
    theirs = set().union(*(_grams(a) for a in asked))
    for key, f in LES.FAULTS.items():
        for step in LES.STEPS + ("say",):
            t = f.get(step) or ""
            assert not (_grams(t) & theirs), (key, step, _grams(t) & theirs)
            assert not re.search(r"\b(judge|score|mark|check|gate|yes|no look|\d)\b", t, re.I), (key, step, t)
        assert f["say"] and any(f.get(s) for s in LES.STEPS) or f.get("code"), key                    # each one can be mended by a step, or is mended by code


def test_the_judges_own_words_never_reach_a_maker(monkeypatch):
    _judged_no("SHL1", 60, why="the choice: beside 5 tops it won both orders in 1/5 pairs", chosen="1/5", said=["ZEBRA QUOTE of the look"], scores=[4.5])
    _judged_no("SHL2", 30, why="the rows: explaining is a no, ends_clean is a no", rows="fail", said=["OKAPI QUOTE"])
    seen = _prompts(monkeypatch); SH.write(TOPIC, "D", "when", "SHL9", [])
    from whatifs import lessons as LES
    for t in seen + [LES.told(s, "D") for s in LES.STEPS]:
        for word in ("ZEBRA", "OKAPI", "1/5", "4.5", "explaining", "ends_clean", "both orders", "film_verdict"): assert word not in t, (word, t[-600:])
    w = LES.told("write", "D"); assert all(LES.FAULTS[k]["write"] in w for k in ("weaker", "pictures_off", "no_ending"))      # yet every one of the three is told


def test_every_reason_the_judge_and_the_file_gate_can_give_is_known():
    """A new code gate, row or file check without a plain line is found here, not by a Short that learns nothing."""
    from whatifs import lessons as LES, contract as CON
    for k, (lo, hi) in FJ.GATES.items():
        for v, side in ((lo and lo - 1, lo), (hi and hi + 1, hi)):
            if side is not None: assert LES.of_judge({"gates": [k], "measures": {k: v}}), k
    for k in FJ.PUBLISH_ROWS + ("same_figure",): assert LES.of_judge({"why": "the rows: " + ("the figure changes between shots" if k == "same_figure" else f"{k} is a no")}), k
    for fid, stage, _p, _w in CON.FEATURES:
        if stage == "short_file": assert LES.of_check(fid, "") in LES.FAULTS, fid
    assert LES.of_judge({"gates": ["words_per_s", "fade"], "measures": {"words_per_s": None, "fade": None}}) == []      # a number nobody could read is no fault of the film


# ------------------------------------------------------------------ at most five, newest first; ten Shorts without it = out
def test_at_most_five_reasons_the_newest_first():
    from whatifs import lessons as LES
    evs = [{"gates": ["length_s"], "measures": {"length_s": 81.0}}, {"gates": ["longest_shot_s"], "measures": {"longest_shot_s": 9.0}}, {"gates": ["fade"], "measures": {"fade": True}},
           {"gates": ["frame0_light"], "measures": {"frame0_light": 40.0}}, {"why": "the rows: explaining is a no"}, {"why": "the rows: ends_clean is a no"}, {"why": "the choice: beside 5 tops it won both orders in 2/5 pairs"}]
    for n, ev in enumerate(evs): _judged_no(f"SHM{n}", 200 - 20 * n, **ev)
    assert LES.reasons("D") == ["weaker", "no_ending", "pictures_off", "dark_first", "fade"]
    _judged_no("SHM8", 10, **evs[0]); assert LES.reasons("D")[0] == "too_long" and len(LES.reasons("D")) == LES.MOST == 5      # one that comes back is the newest again


def test_a_reason_that_has_not_come_back_in_ten_shorts_drops_out():
    from whatifs import lessons as LES
    _judged_no("SHN0", 900, why="the rows: ends_clean is a no")
    for n in range(9): _short(f"SHN{n + 1}", ago=800 - 20 * n)
    _short("SHNX", "FAILED (voice)", made=False, ago=500)                                             # a crash shows no film: it is none of the ten
    assert LES.reasons("D") == ["no_ending"]
    _short("SHN10", ago=300); assert LES.reasons("D") == []


# ------------------------------------------------------------------ the pace gate's reason is kept where it was only told to him
def test_the_pace_gate_of_the_file_leaves_its_reason_on_record(monkeypatch):
    from whatifs import lessons as LES
    _short("SHK1", "MADE", ago=5); row = next(r for r in store().rows("Specials") if r["id"] == "SHK1")
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(GOOD, longest_shot_s=9.0, length_s=81.0, fade=True))
    bad = SH._film_pace("x.mp4", "", "D", "SHK1"); assert [f for f, _e in bad] == ["film_pace"]
    SH._file_hold(dict(row), {"ok": False, "failed": bad, "rows": []}, publish=False)
    assert set(LES.reasons("D")) == {"too_long", "slow_pictures", "fade"}


# ------------------------------------------------------------------ (b) after three nos in a row: another topic, another opening
@pytest.fixture
def slate(tmp_path, monkeypatch):
    p = tmp_path / "launch_slate.json"; monkeypatch.setattr(SH, "SLATE_PATH", str(p))
    row = lambda i, first: {"id": i, "premise": f"What if row {i} fell upward?", "title": "What If Rain Fell Up Over Your House?", "first_picture": "the man on his porch as raindrops rise",
                            "first_sentence": first, "count_from": "", "count_to": ""}
    rows = [row("R1", "When rain falls up, your roof goes first."), row("R2", "When the sea leaves, your street dries first."), row("R3", "If rain falls up, your roof goes first."), row("R4", "When ice burns, your hands go first.")]
    p.write_text(json.dumps(rows), encoding="utf-8"); return rows

def _three_nos(**kw):
    for n, a in enumerate((100, 90, 80)): _judged_no(f"SHT{n}", a, why="the rows: ends_clean is a no")
    if kw: store().update("Specials", "id", "SHT2", kw)

def test_after_three_nos_the_next_short_takes_another_slate_row_and_another_opening(slate):
    _short("SHT0", "FAILED (x)", made=False, ago=90, slate="R1")
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R1"                                        # one no: the row is tried again, as before
    for i, a in (("SHT1", 80), ("SHT2", 70)): _judged_no(i, a, why="the rows: ends_clean is a no")
    assert FMT.opening_of(slate[0]["first_sentence"]) == FMT.opening_of(slate[1]["first_sentence"]) == "when" != FMT.opening_of(slate[2]["first_sentence"])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R3"                                        # neither the refused row nor the refused kind of opening
    _short("SHT9", ago=10); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R1"                 # one was made since: the run is over


def test_after_three_nos_a_slate_with_one_kind_of_opening_still_gives_another_row(slate, tmp_path):
    (tmp_path / "launch_slate.json").write_text(json.dumps(slate[:2]), encoding="utf-8")
    for i in range(3): _judged_no(f"SHT{i}", 90 - i, why="the rows: ends_clean is a no")
    store().update("Specials", "id", "SHT0", {"slate": "R1", "status": "FAILED (pictures not one set (one style): held)", "made": ""})
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "R2"                                        # its first sentence is another one, if not another kind


def test_after_three_nos_a_premise_of_the_run_is_not_picked_again_and_the_opening_changes(monkeypatch):
    monkeypatch.setattr(SH, "SLATE_PATH", "none.json")
    from whatifs import premise as PRM
    bench = [{"bench_id": "B1", "premise": "What if SHT2 happened?", "src": "ai", "status": "READY"}, {"bench_id": "B2", "premise": "What if the Moon left?", "src": "ai", "status": "READY"}]
    monkeypatch.setattr(PRM, "bench_rows", lambda **k: list(bench))
    for i in range(2): _judged_no(f"SHT{i}", 90 - i, why="the rows: ends_clean is a no")
    assert SH.pick_topic(None, NOW, "D")["premise"] == "What if SHT2 happened?"
    _short("SHT2", "FAILED (pictures not one set (one style): held before its clips were bought)", made=False, ago=70)      # a stop at the pictures says nothing about its premise: it was picked again
    t = SH.pick_topic(None, NOW, "D"); assert t["premise"] == "What if the Moon left?", t
    monkeypatch.setattr(FMT, "free_openings", lambda *a, **k: ["when", "number"])
    assert {SH.hook_for("D", [], f"SHT{n}X")["level"] for n in range(12)} == {"number"}                                      # "when" opened the three
    seen = _prompts(monkeypatch); SH.write(dict(TOPIC), "D", "number", "SHL9", [])
    assert not [p for p in seen if "YOUR OPENING" in p and ": when -" in p], [p[-300:] for p in seen]                        # no script is asked for it either


# ------------------------------------------------------------------ (c) the same reason three times = one card with the true reason
def _said(monkeypatch):
    out = []; real = NT.send
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: out.append((kind, text)) or real(kind, text, *a, **k)); return out

def test_the_same_reason_three_times_in_a_row_is_said_on_the_stops_card(monkeypatch, setting):
    from whatifs import lessons as LES
    setting("REPAIR_LOOP_ON", "TRUE"); _three_nos(); said = _said(monkeypatch); monkeypatch.setattr(core, "now_utc", lambda: NOW - H(75))
    ok, why = SH.cadence(NOW - H(75)); assert not ok and "in a row" in why, why
    t = [x for k, x in said if k in (SH.BREAKER, "slot_skipped")]; assert len(t) == 1, said
    assert LES.FAULTS["no_ending"]["say"] in t[0] and "Nothing for you to do" not in t[0] and "3 of" in t[0], t[0]
    LES.tell(); assert len([1 for k, _x in said if k in (SH.BREAKER, "slot_skipped")]) == 1      # one card, not two


def test_three_different_reasons_are_told_as_before(monkeypatch, setting):
    setting("REPAIR_LOOP_ON", "TRUE")
    for n, w in enumerate(("ends_clean", "explaining", "look_ok")): _judged_no(f"SHT{n}", 100 - 10 * n, why=f"the rows: {w} is a no")
    said = _said(monkeypatch); SH.cadence(NOW - H(75))
    assert [x for k, x in said if k == SH.BREAKER and "Nothing for you to do" in x], said


def test_the_same_reason_three_times_with_good_shorts_between_is_one_card(monkeypatch):
    """The live caller: shorts2.due, asked by every tick (manage.py)."""
    from whatifs import lessons as LES
    for n in range(3): _judged_no(f"SHT{n}", 200 - 40 * n, noes=("figure",), stills="fail"); _short(f"SHG{n}", ago=190 - 40 * n)
    monkeypatch.setattr(core, "now_utc", lambda: NOW)
    said = _said(monkeypatch); SH.due(NOW); SH.due(NOW)
    t = [x for _k, x in said if LES.FAULTS["figure"]["say"] in x]; assert len(t) == 1 and "Nothing for you to do" not in t[0] and "3 of our last 6" in t[0], said
    for w in ("FILE_HELD", "film_verdict", "figure:", "stills"): assert w not in t[0]
    for r in _cards(): store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED"})
    SH.due(NOW + H(1)); assert len([x for _k, x in said if LES.FAULTS["figure"]["say"] in x]) == 1          # closed, and never sent again for the same three


def test_the_same_break_three_times_is_told_with_its_own_words(monkeypatch, setting):
    setting("REPAIR_LOOP_ON", "TRUE")
    for n in range(3): _short(f"SHT{n}", f"FAILED (the seller refused picture {n + 1}: account locked)", made=False, ago=100 - 10 * n)
    said = _said(monkeypatch); SH.cadence(NOW - H(75))
    t = [x for k, x in said if k == "slot_skipped"]; assert len(t) == 1 and "account locked" in t[0] and "Nothing for you to do" not in t[0], said


def test_three_shorts_whose_science_could_not_be_looked_up_are_one_card_that_says_so(monkeypatch, setting):
    """LESSONS 2's own danger: a search that gives its sources back no more stops every Short - he must be told that, not "Nothing for you to do"."""
    setting("REPAIR_LOOP_ON", "TRUE")
    for n in range(3): _short(f"SHT{n}", f"FAILED ({SH.NO_LOOK})", made=False, ago=100 - 10 * n)
    said = _said(monkeypatch); monkeypatch.setattr(core, "now_utc", lambda: NOW - H(75)); SH.cadence(NOW - H(75)); SH.due(NOW)
    t = [x for k, x in said if k in (SH.BREAKER, "slot_skipped")]
    assert len(t) == 1 and SH.NO_LOOK[:40] in t[0] and "Nothing for you to do" not in t[0] and "Claude" in t[0], said

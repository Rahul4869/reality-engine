"""FOUR RULINGS (22 Dec 2026, his item 1055: right means winning) - form D only, every other form as it was: "you" stands anywhere in the first sentence; a first
sentence still late after its rewrites goes on by shortseat.HOOK_LATE_S; no returning word in the last line is a note; a number its own label shows is free.
The evidence: WINNING_RULES of 22 Dec, rows 17, 18, 23. Fake mode, no keys, no network."""
import copy
import json
import re
import pytest
from whatifs import contract as CON, core, fakes as FK, formats as FMT, models as M, shorthook as SHH, shorts2 as SH
from whatifs.org import audience as AUD, shortseat as SEAT
from tests.test_s1d_clips import _d_run

OTHERS = ("S1", "S2", "S3", "A", "B", "C")


def _script(fmt="D"): return json.loads(FK.fake_reply("short_script", f"PREMISE: What if rain fell upward?\nSHORT FORMAT: {fmt}\n"))

def _slate(row):
    sc = _script(); SH._pin_slate(sc, SH.slate_fixed(dict(row, origin="slate", slate_id=row["id"])), "SHRUL", "the test's script"); return sc

def _line(sc, i, line=None, label=None):
    s = copy.deepcopy(sc); b = s["beats"][i]
    if line is not None: b["line"] = line
    if label is not None: b["label"] = label
    return s


# ------------------------------------------------------------------ a. "you" is in the first sentence, wherever it falls
PLACE = re.compile(r"first (?:second|\w+ words?)\b", re.I)

def test_no_order_of_form_d_asks_for_a_place_of_you():
    """A form-D writer reads "'you' may come later in the sentence" in its kind of opening; the rules above it said "among its first four words"."""
    briefs = [FMT.short_brief("D", k) for k in FMT.short_hooks("D")] + [FMT.short_brief("D", "when", fixed=SH.slate_fixed(dict(SH.launch_slate()[4], origin="slate", slate_id="5")))]
    for b in briefs:
        assert not [s for s in re.split(r"(?<=[.;:])\s", b) if PLACE.search(s) and re.search(r"'you'", s)], [s for s in re.split(r"(?<=[.;:])\s", b) if PLACE.search(s)]
        assert "it has 'you' or 'your' in it" in b
    for f in OTHERS: assert "(among its first four words)" in FMT.short_brief(f), f


# ------------------------------------------------------------------ b. a first sentence still late after its rewrites
def _run(monkeypatch, tmp_path, setting, ends, money=None, also=()):
    """shorts2.run on a form-D Short whose first sentence ends at `ends` s on every voice (a list: voice by voice), up to its pictures;
    at the gate runs numbered in `also` another check fails too. Returns (result, what happened)."""
    _d_run(monkeypatch, tmp_path, setting)
    for k in ("SHORT_HOOK_WORDS_AIM", "SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S"): setting(k, core.DEFAULTS[k][0])
    setting("SHORT_OPEN_RETRY_ON", "TRUE"); setting("SHORT_WPS", "3.0")
    for s in ("_OPEN_RETRIED", "_GATE_MENDED", "_EAR_HEARD"): monkeypatch.setattr(SH, s, set())
    monkeypatch.setattr(SHH, "before_spend", lambda sc, *a, **k: sc)
    got = {"voices": [], "gates": [], "asked": 0, "made": [], "log": []}; seq = list(ends) if isinstance(ends, (list, tuple)) else None
    real_v, real_g, real_f = SH.voice, CON.run, FK.fake_reply
    def voice(sc, ep, wd, *a, **k):
        v = copy.deepcopy(real_v(sc, ep, wd, *a, **k)); u = v["timeline"]["units"]; to = seq[min(len(got["voices"]), len(seq) - 1)] if seq else ends
        n = len(SEAT.hook(sc).split()); d = to - SEAT._hook_end(u, n); seen = 0; late = False
        for x in u:
            if late: x["start"] = round(x["start"] + d, 3)
            x["end"] = round(x["end"] + (d if late or seen + len(x["text"].split()) >= n else 0), 3); seen += len(x["text"].split()); late = late or seen >= n
        v["timeline"]["duration"] = round(v["timeline"]["duration"] + d, 3); got["voices"].append(sc["beats"][0]["line"]); return v
    def gate(stage, ctx, ep, *a, **k):
        r = real_g(stage, ctx, ep, *a, **k)
        if stage == "short" and not (ctx.get("short") or {}).get("text_only"):
            if len(got["gates"]) + 1 in also: r = dict(r, ok=False, failed=list(r["failed"]) + [("short_shape", "another fault")])
            got["gates"].append([f for f, _ in r["failed"]])
        return r
    def fake(key, prompt):
        if key != "short_open_line": return real_f(key, prompt)
        got["asked"] += 1; return json.dumps({"line": f"Your house just lost its roof {'again ' * got['asked']}tonight."})
    def make(sc, v, pl, *a, **k): got["made"].append((sc, pl)); raise RuntimeError("the pictures are reached")
    monkeypatch.setattr(SH, "voice", voice); monkeypatch.setattr(CON, "run", gate); monkeypatch.setattr(FK, "fake_reply", fake); monkeypatch.setattr(SH, "make", make)
    monkeypatch.setattr(SH, "_make_again", lambda *a, **k: None); log = SH.log; monkeypatch.setattr(SH, "log", lambda m, *a, **k: got["log"].append(str(m)) or log(m, *a, **k))
    if money is not None: monkeypatch.setattr(SH, "_open_retry_once", lambda *a, **k: None)      # the money door (or the clock) let no retry begin
    ep = "SHRUL" + str(ends if not seq else "S").replace(".", ""); r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id=ep)
    got["row"] = [x for x in core.store().rows("Specials") if x.get("id") == ep][-1]
    got["check"] = [x for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep and x.get("feature") == "short_open"][-1]
    return r, got

def _missed(row): return " ".join(json.loads(row.get("steps") or "{}").get("missed") or [])


def test_a_first_sentence_that_ends_at_4_9_s_is_tried_three_times_and_then_goes_on_with_its_miss_written_down(monkeypatch, tmp_path, setting):
    r, got = _run(monkeypatch, tmp_path, setting, 4.9)
    assert got["asked"] == SH.OPEN_RETRY_TRIES == 3 and got["gates"] == [["short_open"]] * 4 + [[]], got["gates"]      # 3.6 s stays the aim of the gate and of its three rewrites
    assert got["made"] and not r.get("held"), r                                                    # ... and then its pictures are reached
    assert got["check"]["status"] == "PASS" and "4.9 s" in got["check"]["evidence"] and "3.6 s" in got["check"]["evidence"] and "6.5" in got["check"]["evidence"], got["check"]
    assert "4.9 s" in _missed(got["row"]) and "3.6 s" in _missed(got["row"]), got["row"].get("steps")


def test_later_than_the_last_second_is_held_as_before(monkeypatch, tmp_path, setting):
    r, got = _run(monkeypatch, tmp_path, setting, 6.6)
    assert r["held"] and r["failed"] == ["short_open"] and not got["made"] and got["asked"] == 3 and got["gates"] == [["short_open"]] * 4, (r, got["gates"])
    assert got["row"]["status"] == "HELD (short_open)" and "ends at 6.6 s of the voice (limit 3.6 s)" in got["check"]["evidence"]


def test_a_retry_the_money_or_the_clock_refused_counts_as_tried(monkeypatch, tmp_path, setting):
    r, got = _run(monkeypatch, tmp_path, setting, 4.2, money="refused"); assert got["asked"] == 0 and got["gates"] == [["short_open"], []] and got["made"], (r, got["gates"])


def test_a_rewrite_that_ends_in_time_is_the_one_made(monkeypatch, tmp_path, setting):
    r, got = _run(monkeypatch, tmp_path, setting, [4.9, 3.3]); assert got["asked"] == 1 and got["gates"] == [["short_open"], []] and got["made"] and not _missed(got["row"]), (r, got["gates"])


def _open(sc, end, fmt="D", tried=True, **plan):
    units = [{"text": SEAT.hook(sc), "start": 0.2, "end": end}]; pl = {"shots": [{"start": 0.0, "end": 3.0, "type": "kling", "src": "picture"}], "promise": {"text": "RAIN FALLS UP", "at": 0.0}, **plan}
    return CON.p_short_open({"ep": "SHRUL", "short": {"script": sc, "format": fmt, "units": units, "plan": pl, **({"open_tried": True} if tried else {})}})

def test_only_the_end_gives_way_and_only_by_its_kind(setting):
    for k in ("SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S"): setting(k, core.DEFAULTS[k][0])
    sc = _script(); assert _open(sc, 3.4)[0] == "PASS" and _open(sc, 6.5)[0] == "PASS" and _open(sc, 6.51)[0] == "FAIL" and _open(sc, 4.9, tried=False)[0] == "FAIL"
    long = _line(sc, 0, "Your whole house just lost its old roof and nobody in your street saw it go."); assert _open(long, 4.9)[0] == "FAIL" and "words (limit" in _open(long, 4.9)[1]
    assert _open(sc, 4.9, shots=[{"start": 0.0, "end": 3.0, "type": "still", "src": "picture"}])[0] == "FAIL" and _open(sc, 4.9, promise={})[0] == "FAIL"
    assert _open(_line(sc, 0, "Welcome back to the channel, your house just lost its roof."), 4.9)[0] == "FAIL"
    for f in ("S1", "A", "C"): assert _open(_script(f), 4.9, f)[0] == "FAIL", f                       # another form: the limit holds after its rewrites too


def test_a_short_held_for_another_fault_too_is_mended_and_then_goes_on(monkeypatch, tmp_path, setting):
    """The gate mend takes a Short held for two checks; when the late end is all that is left after it, it goes on - and while another fault stands, it does not."""
    r, got = _run(monkeypatch, tmp_path, setting, 4.9, also=[1]); assert got["asked"] == 0 and got["gates"] == [["short_open", "short_shape"], ["short_open"], ["short_open"], []] and got["made"], (r, got["gates"])

def test_another_fault_that_stays_holds_it(monkeypatch, tmp_path, setting):
    r, got = _run(monkeypatch, tmp_path, setting, 4.9, also=[1, 2, 3, 4]); assert r["held"] and r["failed"] == ["short_open", "short_shape"] and not got["made"] and len(got["gates"]) == 3, (r, got["gates"])


def test_the_ears_rewrite_goes_on_by_the_same_rule(monkeypatch, tmp_path):
    """The stranger's ear missed the first version; its rewrite ends its first sentence late. No rewrite of the opening follows, so by 6.5 s the rewrite is made, later the first version."""
    from whatifs import stranger as STRG
    sc = _script(); new = dict(copy.deepcopy(sc), title="What If Rain Fell Up Tonight?"); pl = {"shots": [{"start": 0.0, "end": 3.0, "type": "kling", "src": "picture"}], "promise": {"text": "RAIN FALLS UP", "at": 0.0}, "seconds": 45.0}
    v = lambda end: {"timeline": {"units": [{"text": SEAT.hook(sc), "start": 0.2, "end": end}]}, "seconds": 45.0, "wav": "x.wav"}
    monkeypatch.setattr(STRG, "hear", lambda *a, **k: {"status": "fail", "why": "unclear", "answer": {}}); monkeypatch.setattr(STRG, "record", lambda *a, **k: ""); monkeypatch.setattr(STRG, "miss_inr", lambda *a, **k: 1.0)
    monkeypatch.setattr(M, "ask", lambda *a, **k: copy.deepcopy(new)); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_road_fits", lambda *a, **k: True); told = []
    monkeypatch.setattr(CON, "run", lambda stage, ctx, ep, **k: told.append(ctx["short"].get("open_tried")) or {"ok": bool(ctx["short"].get("open_tried")), "failed": [], "rows": []})
    for end, title, asked in ((4.9, new["title"], [True]), (6.6, sc["title"], [None])):
        told.clear(); monkeypatch.setattr(SH, "_EAR_HEARD", set()); monkeypatch.setattr(SH, "_road_again", lambda s, *a, **k: (v(end), pl, {"ok": False, "failed": [("short_open", "late")]}))
        out = SH._ear(sc, v(3.3), pl, {"ok": True, "failed": []}, "SHRULEAR", "D", "if_flip", [], str(tmp_path), {"premise": "What if rain fell upward?"}, False, {})
        assert out[0]["title"] == title and out[3]["ok"] and told == asked, (end, out[0]["title"], told)      # (6.6: the ledger's newest rows are the first version's again)


def test_the_last_second_stands_in_one_place():
    import glob, os
    root = os.path.dirname(SH.__file__); hits = [(os.path.basename(f), l.strip()[:60]) for f in glob.glob(os.path.join(root, "**", "*.py"), recursive=True) for l in open(f, encoding="utf-8") if re.search(r"HOOK_LATE_S\s*=", l)]
    assert len(hits) == 1 and SEAT.HOOK_LATE_S == 6.5, hits


# ------------------------------------------------------------------ c. the last line: a note, never a hold and never a round
NO_WAY_BACK = "And nobody on Earth ever finds out why."

@pytest.mark.parametrize("n", (3, 4))
def test_no_returning_word_in_the_last_line_is_a_note_for_form_d(n):
    sc = _line(_slate(SH.launch_slate()[n]), -1, NO_WAY_BACK); r = SEAT.shape_report(sc, "D")
    assert r["handback"] == [] and not [p for p in r["problems"] if "hand back" in p] and not [x for x in SEAT.script_issues(sc, "D") if "hand back" in x]
    assert any("last line" in x for x in SEAT.notes(sc, "D")) and not any("last line" in x for x in SEAT.notes(_script(), "D"))
    for f in ("S1", "A"):
        s = _line(_script(f), -1, NO_WAY_BACK); assert [p for p in SEAT.shape_report(s, f)["problems"] if "hand back" in p] and SEAT.notes(s, f) == [], f
    assert "a word of the first sentence returns in it" in FMT.short_brief("D")                      # the order keeps the sentence: it is free


# ------------------------------------------------------------------ d. a number its own label shows
def _numbers(sc, fmt="D"): return [p for p in SEAT.plain_report(sc, fmt)["problems"] if "number" in p]

@pytest.mark.parametrize("n", (3, 4))
def test_a_scene_may_say_the_number_its_own_label_shows(n):
    """Slate rows 4 and 5 spend the one number in the judged first sentence: the voice could never say the count the screen shows."""
    sc = _slate(SH.launch_slate()[n]); assert AUD.count_numbers(FMT.short_text(sc)) == 1 and not _numbers(sc)
    for line, label in (("After twenty seconds you are gone.", "20 S"), ("After 20 seconds you are gone.", "20 SECONDS"), ("Three seconds in, you are gone.", "3 s"), ("In three days you are gone.", "Day 3"),
                        ("Twenty-five metres down, you are gone.", "25 M"), ("One hundred and five days later you are gone.", "105 DAYS"), ("Two hundred thousand people are gone.", "200,000 PEOPLE"),
                        ("Ninety percent of it is gone.", "90%"), ("One point four million people are gone.", "1.4 MILLION"), ("Two and a half hours and you are gone.", "2.5 HOURS"), ("Fifteen hundred metres up, you are gone.", "1500 M")):
        assert not _numbers(_line(sc, 5, line, label)), (line, label)
        assert _numbers(_line(sc, 5, line, label), "A"), (line, label)                               # another form: every number counts, as before
    for line, label in (("After thirty seconds you are gone.", "20 S"), ("After twenty seconds and forty tonnes you are gone.", "20 S"), ("One point four million people are gone.", "4 MILLION"),
                        ("Two hundred people are gone.", "2 HOURS"), ("Half of it is gone.", "20 S")):
        assert _numbers(_line(sc, 5, line, label)), (line, label)                                    # a number the label does not show is the second one
    other = _line(_line(sc, 5, "You are gone.", "20 S"), 6, "After twenty seconds you are gone.", "30 S"); assert _numbers(other)      # its OWN label, not another scene's


def test_the_order_and_the_rewrite_say_so():
    d = FMT.short_brief("D"); rule = next(s for s in d.split(";") if "spoken number in the whole Short" in s); assert "its own label shows" in rule and "(the hook may say one)" not in d, rule      # one rule for a spoken number, in one place
    bad = _line(_line(_script(), 4, "After thirty seconds you are gone.", "20 S"), 5, "After forty seconds you are gone.", "21 S")
    assert any(x.startswith("PLAIN WORDS:") and "its own label shows" in x for x in SEAT.script_issues(bad, "D")), SEAT.script_issues(bad, "D")
    for f in OTHERS: assert "its own label shows" not in FMT.short_brief(f), f


def test_counting_is_what_it_was():
    for t, n in (("It takes one point four million years.", 1), ("In 1993 on day 3 you ran.", 0), ("Three of ten, then 40%.", 2), ("A dozen and a half.", 1), ("One man.", 0), ("Two hundred and five.", 1)): assert AUD.count_numbers(t) == n, t

"""v12 F301: the month's compilation - last month's cases with a NEW commentary (30+ minutes, 35%+ new speech), checked by code before upload. No keys, no network.
Most tests of this file switch the feature on with the `setting` fixture, so that they do not lean on the shipped default: COMPILATION_ON ships TRUE since F301-b (the judges of the new words, tests/test_v12_f301b.py)."""
import datetime as dt, json, os, shutil, subprocess, sys
import pytest
from whatifs import core, spinoff as SPO, publish as PUB, contract as CON, costguard as CG, governor as G, manage as MG

NOW = dt.datetime(2026, 12, 10, 12, 0, 0, tzinfo=dt.timezone.utc)
SRT = "1\n00:00:01,000 --> 00:00:03,000\nThe first line.\n\n2\n00:00:03,500 --> 00:00:05,000\nThe second line.\n"

def _case(i, month="2026-11", views=100, assets=True):
    st = core.store()
    st.append("Episodes", [{"episode_id": f"E{i}", "slot_et": f"{month}-{10 + i:02d}T20:00:00", "yt_id": f"y{i}", "title": f"Case {i}", "premise": f"What if {i}?",
                            "assets": json.dumps({"_master.mp4": f"drv{i}"} if assets else {})}])
    if views is not None: st.append("Analytics", [{"yt_id": f"y{i}", "views": views, "engaged_views": 5}])

def _four(setting):
    setting("COMPILATION_ON", "TRUE")
    for i in range(4): _case(i, views=100 * (i + 1))

def _ids(rows): return [r["episode_id"] for r in rows]

def _spy_say(monkeypatch):
    """RUL-GJ J6-3: the compilation's voice goes through `spinoff._say` (tts_gemini.synth), which the shared paid-call counter does not see - this list does: one entry per voice part bought."""
    class Said(list):
        secs = None
        def rate(self, i=0): return len(self[i].split()) / self.secs[i]                                                          # the guide's words a second on part i, as the voice measured it
    seen, real = Said(), SPO._say; seen.secs = []
    def spy(text, *a, **k): r = real(text, *a, **k); seen.append(text); seen.secs.append(float(r[1])); return r
    monkeypatch.setattr(SPO, "_say", spy)
    return seen

# ------------------------------------------------------------------ step 1, 2: the cells and last month's cases (T1)
def test_the_eight_cells_are_shipped_off_and_month_cases_are_last_months_watched_cases_strongest_first(setting):
    assert [core.DEFAULTS[k][0] for k in ("COMPILATION_ON", "COMPILATION_DAY", "COMPILATION_CASES_MIN", "COMPILATION_MIN_S", "COMPILATION_NEW_MIN", "COMPILATION_WPS",
                                          "COMPILATION_DUCK_DB", "COMPILATION_LAST_DISPATCH")] == ["TRUE", "3", "4", "1800", "0.35", "2.4", "-22", ""]      # F301-b step 9: the switch ships TRUE (it shipped FALSE until the words were judged)
    assert SPO.month_before(dt.datetime(2027, 1, 5, tzinfo=dt.timezone.utc)) == "2026-12" and SPO.month_before(NOW) == "2026-11"      # December, from a January `now`
    _case(0, views=30); _case(1, views=900); _case(2, views=500); _case(3, month="2026-10", views=999); _case(4, views=None); _case(5, month="2026-12", views=70)
    _case(6, views=0)
    assert _ids(SPO.month_cases(NOW)) == ["E1", "E2", "E0"]          # last month only; a case nobody watched is left out; the most watched first
    assert _ids(SPO.month_cases(dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc))) == ["E5"]

# ------------------------------------------------------------------ step 3: due (T2, T10)
def test_due_is_the_second_month_rule_once_a_month_with_enough_cases(setting):
    _four(setting)
    assert SPO.due(NOW) is True
    setting("COMPILATION_CASES_MIN", "5"); assert SPO.due(NOW) is False                                                         # four cases, five needed
    setting("COMPILATION_CASES_MIN", "4"); assert SPO.due(NOW) is True
    day2 =dt.datetime(2026, 12, 2, 12, tzinfo=dt.timezone.utc); assert SPO.due(day2) is False                                  # before COMPILATION_DAY
    setting("COMPILATION_LAST_DISPATCH", "2026-12-03T00:00:00Z"); assert SPO.due(NOW) is False                                  # already dispatched this month
    setting("COMPILATION_LAST_DISPATCH", "2026-11-03T00:00:00Z"); assert SPO.due(NOW) is True                                   # last month's dispatch does not count
    setting("COMPILATION_LAST_DISPATCH", ""); core.store().append("Specials", [{"ts": "2026-12-04T10:00:00Z", "id": "CM1", "kind": SPO.COMP_KIND, "status": "POSTED"}])
    assert SPO.due(NOW) is False                                                                                               # a compilation row this month
    # the first month after launch has no last month's cases: nothing is due
    assert SPO.due(dt.datetime(2026, 11, 10, tzinfo=dt.timezone.utc)) is False

def test_shipped_settings_make_the_compilation_due_and_dispatched_once_and_the_switch_off_makes_nothing(setting, monkeypatch):
    for i in range(4): _case(i, views=100 * (i + 1))                                                                            # everything else is due; the switch is the shipped TRUE (F301-b step 9 flipped it)
    monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    assert SPO.due() is True and SPO.due(NOW) is True
    sent = _frozen_tick(monkeypatch)
    assert [s for s in sent if s[1].get("kind") == "compilation"] == [("special.yml", {"kind": "compilation"})]
    setting("COMPILATION_ON", "FALSE"); setting("COMPILATION_LAST_DISPATCH", "")                                                # the FALSE case stays tested, with the fixture
    assert SPO.due() is False and SPO.due(NOW) is False
    assert SPO.compile_month() == {"ok": False, "why": "switched off"}
    sent = _frozen_tick(monkeypatch)
    assert [s for s in sent if s[1].get("kind") == "compilation"] == []

def _frozen_tick(monkeypatch):
    from whatifs import builds as BLD
    sent = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": sent.append((wf, dict(inputs))) or True)
    for mod in (core, SPO, MG): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    MG.tick()
    return sent

# ------------------------------------------------------------------ step 4: the words (T3, T4)
def test_srt_text_keeps_only_the_spoken_words():
    assert SPO.srt_text(SRT) == "The first line. The second line." and SPO.srt_text("") == "" and SPO.srt_text(None) == ""

def _w(tag, k): return " ".join(f"{tag}{chr(97 + j % 26)}" for j in range(k))

def _clean(setting, n=4):
    setting("COMPILATION_MIN_S", "400")
    words = SPO.word_plan(n); assert words == {"open": 90, "before": 23, "after": 23, "end": 110}, words
    plan = {"question": "What do these cases have in common?", "title": "A month of cases",
            "open": "Have you ever asked why the world keeps surprising us? " + _w("op", 80), "end": _w("en", 110),
            "before": [_w("b" + chr(97 + i), 25) for i in range(n)], "after": [("next " + _w("a" + chr(97 + i), 24)) if i < n - 1 else _w("z" + chr(97 + i), 25) for i in range(n)]}
    return plan, ["the film says it took a long time and nobody knew"] * n, words

def _only(probs, word):
    assert len(probs) == 1 and word in probs[0], probs

def test_script_issues_one_planted_plan_per_rule_every_rule_fires_alone(setting):
    plan, texts, words = _clean(setting)
    assert SPO.script_issues(plan, texts, words) == []                                                                          # a clean plan gives nothing
    _only(SPO.script_issues(dict(plan, before=plan["before"][:3]), texts, words), "one 'before' and one 'after' per case")
    _only(SPO.script_issues(dict(plan, question="What do these cases have in common."), texts, words), "not a question")
    _only(SPO.script_issues(dict(plan, open="Why does the world keep surprising everyone. " + _w("op", 80)), texts, words), "speak to 'you'")
    _only(SPO.script_issues(dict(plan, open="Have you ever asked " + _w("lg", 22) + ". " + _w("op", 60)), texts, words), "20 words or fewer")
    _only(SPO.script_issues(dict(plan, before=[_w("sh", 5)] + plan["before"][1:]), texts, words), "case 1: the 'before' comment is too short")
    _only(SPO.script_issues(dict(plan, after=[plan["after"][0], _w("nf", 25)] + plan["after"][2:]), texts, words), "does not open the next case")
    _only(SPO.script_issues(dict(plan, before=[plan["before"][0], plan["before"][0].upper()] + plan["before"][2:]), texts, words), "identical")
    _only(SPO.script_issues(dict(plan, before=[plan["before"][0] + " 47"] + plan["before"][1:]), texts, words), "case 1: a number the film did not say (47)")
    _only(SPO.script_issues(dict(plan, end=plan["end"] + " 1,250"), texts, words), "the opening or the ending says a number no film said")
    assert SPO.script_issues(dict(plan, before=[plan["before"][0] + " 47"] + plan["before"][1:]), ["the film says 47 of them"] + texts[1:], words) == []      # a number the film said is allowed

def test_script_issues_word_floor_fires_alone_when_every_comment_is_at_065_of_its_words(setting):
    plan, texts, words = _clean(setting)
    short = dict(plan, before=[_w("b" + chr(97 + i), 14) for i in range(4)], after=[("next " + _w("a" + chr(97 + i), 13)) if i < 3 else _w("zd", 14) for i in range(4)])
    _only(SPO.script_issues(short, texts, words), "the commentary is too short to fill the film (312 words)")

# ------------------------------------------------------------------ step 5: layout, new_report, shape_report (T5, T6)
def test_layout_keeps_the_new_speech_share_and_the_cuts_inside_each_film(setting):
    setting("COMPILATION_MIN_S", "1600")
    five = SPO.layout([420.0] * 5, [60.0] * 5, [60.0] * 5)
    assert five is not None and len(five) == 5
    new, old = sum(b + a for b, _s, _x, a in five), sum(x for _b, _s, x, _a in five)
    assert round(new / (new + old), 3) >= 0.37 and new + old >= 1600
    assert all(b <= s and s + x <= 420.0 - a + 0.011 for b, s, x, a in five)
    big = SPO.layout([420.0] * 5, [90.0] * 5, [90.0] * 5)                                                                       # the middle is near the whole film: the cut is moved to fit
    assert big is not None and all(b <= s and s + x <= 420.0 - a + 0.011 for b, s, x, a in big) and all(x >= 10.0 for _b, _s, x, _a in big)
    assert SPO.layout([300.0] * 5, [60.0] * 5, [60.0] * 5) is None                                                              # five films of 300 s cannot fill 30 minutes
    assert SPO.layout([100.0, 420.0, 420.0, 420.0, 420.0], [60.0] * 5, [60.0] * 5) is None                                      # a film shorter than its comments

def _parts(n=4, comment=60.0, case=100.0, voiced=True):
    out = []
    for i in range(n): out += [{"case": i, "kind": "comment", "s": comment, "voiced": voiced}, {"case": i, "kind": "case", "s": case, "voiced": False}, {"case": i, "kind": "comment", "s": comment, "voiced": voiced}]
    return out

def test_the_two_reports_name_every_planted_fault(setting):
    setting("COMPILATION_MIN_S", "800"); good = _parts(); file_s = 880.0
    assert SPO.new_report(good, file_s) == [] and SPO.shape_report(good, file_s) == []
    assert "new commentary is 0%" in SPO.new_report(_parts(voiced=False), file_s)[0]                                             # an unvoiced comment is no new speech
    assert "is not the file" in SPO.new_report(good, file_s * 1.05)[0]                                                          # the record is 5% off the file
    twice = [dict(p, case=0) for p in _parts(4)]
    assert SPO.shape_report(twice, file_s) == ["a case is shown twice"]
    gap = _parts(); del gap[-1]                                                                                                 # the last case has no 'after' part
    assert SPO.shape_report(gap, file_s) == ["a case is not framed by a comment before and after it"]
    assert SPO.shape_report(good, 700.0) == ["the film runs 11.7 min (needs 13)"] and "3 cases (needs 4)" in SPO.shape_report(_parts(3), 880.0)[0]

# ------------------------------------------------------------------ step 6: the writer (T14) and step 9: the money (T15)
def test_the_offline_commentary_passes_the_script_gates_for_four_five_and_six_cases():
    for n in (4, 5, 6):
        cases = [{"title": f"Case {i}", "premise": f"What if {i}?"} for i in range(n)]
        texts = [f"the film says case {i} took a long time and nobody knew" for i in range(n)]
        words = SPO.word_plan(n); plan = SPO.write_month(cases, texts, words, "CMTEST")
        assert SPO.script_issues(plan, texts, words) == [] and len(plan["before"]) == len(plan["after"]) == n and len(plan["title"]) <= 70, (n, SPO.script_issues(plan, texts, words))

def test_the_estimate_is_the_two_lines_of_the_cost_table_and_a_month_over_the_cap_is_stopped_before_any_paid_call(setting, monkeypatch, tmp_path):
    from tests import paid_calls
    _four(setting); monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: pytest.fail("nothing is downloaded before the money door"))
    c = paid_calls.watch(monkeypatch); said = _spy_say(monkeypatch)
    words = SPO.word_plan(4); secs = (words["open"] + words["end"] + 4 * (words["before"] + words["after"])) / core.S("COMPILATION_WPS", float)
    lines = CG.lines("compilation", seconds=secs, cases=4)
    assert [l["key"] for l in lines] == ["compilation_text", "compilation_voice", "compilation_judge"] and lines[0]["n"] == 1 and lines[0]["calls"] == {"text:punchup": 1} and lines[1]["unit"] == "s" and lines[1]["n"] == secs
    est = CG.total(lines); assert est > 0
    asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda e, kind="extra", ref=None: (asked.append((round(e, 2), kind)) or (False, "the month's extras are used up")))
    assert SPO.compile_month() == {"ok": False, "why": "the month's extras are used up"} and asked == [(round(est, 2), "spinoff")] and dict(c) == {} and said == []
    setting("SPINOFF_CAP_INR", "1"); assert SPO.compile_month() == {"ok": False, "why": "G0 cost"} and len(asked) == 1 and dict(c) == {} and said == []        # RUL-GJ J6-3: no voice part bought on either early stop

def test_cases_together_shorter_than_the_film_stop_before_any_paid_call(setting, monkeypatch, tmp_path):
    from tests import paid_calls
    _four(setting); monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    monkeypatch.setattr(SPO, "WORK", str(tmp_path / "work")); one = _master(tmp_path, 12)
    monkeypatch.setattr(PUB, "drive_download", lambda fid, dst: shutil.copy(one, dst) or dst)
    monkeypatch.setattr(G, "extras_allowed", lambda e, kind="extra", ref=None: (True, ""))
    c = paid_calls.watch(monkeypatch); said = _spy_say(monkeypatch)
    assert SPO.compile_month() == {"ok": False, "why": "the cases together are shorter than the film"} and dict(c) == {} and said == []        # RUL-GJ J6-3: no voice part bought

def test_a_plan_the_script_gates_stop_buys_no_voice_part_and_no_film(setting, monkeypatch, tmp_path):
    """RUL-GJ J6-3: the fourth early stop - the writer's plan fails its gates: the one text call was made, no voice part is bought, nothing is uploaded."""
    _wire(monkeypatch, tmp_path, setting)
    said = _spy_say(monkeypatch)
    monkeypatch.setattr(SPO, "write_month", lambda cases, texts, words, ep: {"question": "no question", "open": "", "before": [], "after": [], "end": ""})
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a stopped plan was uploaded"))
    r = SPO.compile_month()
    assert r["ok"] is False and "one 'before' and one 'after' per case" in r["why"] and said == []

# ------------------------------------------------------------------ step 7, 8: the cut and the whole film (T7, T8)
def _master(tmp, dur):
    p = str(tmp / f"master{dur}.mp4")
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size=640x360:rate=10:duration={dur}", "-f", "lavfi", "-i", f"sine=frequency=440:duration={dur}",
                        "-shortest", "-pix_fmt", "yuv420p", "-c:a", "aac", p], check=True, timeout=300)
    return p

def test_a_comment_cut_carries_its_voice_over_the_films_own_sound(tmp_path):
    src = _master(tmp_path, 20); wav = str(tmp_path / "v.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=880:duration=3", wav], check=True, timeout=60)
    out = SPO._comment(src, 2.0, 4.0, wav, str(tmp_path / "c.mp4"), 640, 360)
    assert os.path.exists(out) and 3.5 < SPO._dur(out) < 4.6
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split()
    assert sorted(probe) == ["audio", "video"]

def _wire(monkeypatch, tmp_path, setting, mins="1000"):
    _four(setting); _case(4, views=50)
    monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    monkeypatch.setattr(SPO, "WORK", str(tmp_path / "work"))                                                                    # the frozen clock gives every test the same record id: each test its own folder
    one = _master(tmp_path, 240); srt = tmp_path / "cap.srt"; srt.write_text(SRT, encoding="utf-8")
    core.store().append("Episodes", [{"episode_id": "E9", "slot_et": "2026-11-28T20:00:00", "yt_id": "y9", "title": "Case 9", "premise": "What if 9?",
                                      "assets": json.dumps({"_master.mp4": "drv9", "_captions.srt": "cap9"})}]); core.store().append("Analytics", [{"yt_id": "y9", "views": 700, "engaged_views": 5}])
    monkeypatch.setattr(PUB, "drive_download", lambda fid, dst: shutil.copy(str(srt) if fid.startswith("cap") else one, dst) or dst)
    monkeypatch.setattr(G, "extras_allowed", lambda e, kind="extra", ref=None: (True, ""))
    setting("COMPILATION_MIN_S", mins)
    setting("COMPILATION_WPS", "3.4")                                                                                           # the offline guide speaks 3.4 words a second (measured: 77 words = 22.8 s), the shipped cell says 2.4
    def no_card(*a, **k): pytest.fail("a card clip was made: the compilation is made of the cases' own pictures")
    monkeypatch.setattr(SPO, "_card_clip", no_card)

def test_a_compilation_is_built_from_five_cases_with_new_commentary_and_posted(setting, monkeypatch, tmp_path):
    _wire(monkeypatch, tmp_path, setting)
    r = SPO.compile_month()
    assert r["ok"] and r["status"] == "POSTED" and r["new_share"] >= 0.35 and r["minutes"] * 60 >= 1000, r
    row = core.store().rows("Specials")[-1]
    assert row["kind"] == SPO.COMP_KIND and row["format"] == "compilation" and row["status"] == "POSTED" and os.path.exists(r["path"])
    assert [x["feature"] for x in core.store().rows("Feature_Ledger") if x["stage"] == "compilation" and x["status"] == "PASS"] == ["compilation_new", "compilation_shape", "compilation_words"]

def test_a_guide_faster_than_the_cell_stops_after_its_first_part_and_sets_the_rate(setting, monkeypatch, tmp_path):
    """RUL-GJ J6-4: the shipped cell says 2.4 words a second, the offline guide speaks 3.1 to 3.4 (3.11 on the first part): the plan cannot fill the film. The rate is read on the FIRST voiced part - the rest of the voice is never bought - and the cell is set."""
    _wire(monkeypatch, tmp_path, setting); setting("COMPILATION_WPS", "2.4")
    said = _spy_say(monkeypatch)
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a film that cannot be filled was uploaded"))
    r = SPO.compile_month()
    assert r["ok"] is False and "words a second" in r["why"], r
    assert len(said) == 1, f"{len(said)} voice parts were bought; the probe stops after the first"
    cell = core.S("COMPILATION_WPS", float)                                                                                    # MEASURED: the first part (the opening + case 1's 'before') runs 3.11 words a second offline, not the 3.4 of a 77-word line
    assert abs(cell - said.rate()) <= 0.006 and 2.9 <= cell <= 3.6, (cell, said.rate())

def test_the_next_month_plans_at_the_measured_rate_and_fills_the_film(setting, monkeypatch, tmp_path):
    """RUL-GJ J6-4: the second run (the cell as the first run left it, the same masters) writes a plan the guide can speak to the film's share, and posts it."""
    _wire(monkeypatch, tmp_path, setting); setting("COMPILATION_WPS", "2.4")
    said = _spy_say(monkeypatch)
    assert SPO.compile_month()["ok"] is False and len(said) == 1
    cell = core.S("COMPILATION_WPS", float); assert abs(cell - said.rate()) <= 0.006 and 2.9 <= cell <= 3.6, (cell, said.rate())
    r = SPO.compile_month(force=True)
    assert r["ok"] and r["status"] == "POSTED" and r["new_share"] >= 0.35, r
    assert len(said) == 1 + 2 * len(SPO.month_cases())                                                                         # the first run bought one part; the second all of them (two comments per case)

def test_a_film_that_fails_its_check_is_held_kept_and_never_uploaded(setting, monkeypatch, tmp_path):
    _wire(monkeypatch, tmp_path, setting)
    monkeypatch.setattr(SPO, "new_report", lambda parts, file_s: ["planted"])
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a held film was uploaded"))
    r = SPO.compile_month()
    assert r["ok"] is False and r["status"] == "HELD" and "planted" in r["why"] and os.path.exists(r["path"])
    row = core.store().rows("Specials")[-1]; assert row["status"] == "HELD" and "planted" in row["premise"] and row["yt_id"] == ""

# ------------------------------------------------------------------ step 10: the checks, the tick, the cli (T9, T11, T13)
def test_both_checks_fail_on_a_planted_record_and_pass_on_a_good_one(setting):
    setting("COMPILATION_MIN_S", "800")
    ok = {"repeat": [], "facts": [], "floor": [], "looks": 4}                                                                   # F301-b: the third check reads what the judges said
    good = {"parts": _parts(), "file_s": 880.0, "words": ok}
    res = CON.run("compilation", good, "EPX", write=False)
    assert res["ok"] and [r["feature"] for r in res["rows"]] == ["compilation_new", "compilation_shape", "compilation_words"] and all(r["status"] == "PASS" for r in res["rows"])
    bad = CON.run("compilation", {"parts": _parts(voiced=False), "file_s": 880.0, "words": ok}, "EPX", write=False)
    assert not bad["ok"] and [f for f, _ in bad["failed"]] == ["compilation_new"]
    bad2 = CON.run("compilation", {"parts": _parts(3), "file_s": 660.0, "words": ok}, "EPX", write=False)
    assert not bad2["ok"] and [f for f, _ in bad2["failed"]] == ["compilation_shape"]
    assert CON.run("compilation", {}, "EPX", write=False)["ok"] is False                                                        # no record, no film

def test_the_tick_dispatches_the_compilation_once_when_due_and_writes_the_cell(setting, monkeypatch):
    _four(setting)
    sent = _frozen_tick(monkeypatch)
    assert [s for s in sent if s[1].get("kind") == "compilation"] == [("special.yml", {"kind": "compilation"})]
    assert core.S("COMPILATION_LAST_DISPATCH")[:7] == "2026-12"
    sent.clear(); MG.tick()
    assert [s for s in sent if s[1].get("kind") == "compilation"] == []                                                         # not again this month

def test_the_cli_runs_the_compilation_kind_with_force(monkeypatch, capsys):
    from whatifs import cli
    seen = []
    monkeypatch.setattr(SPO, "compile_month", lambda force=False, publish=True: seen.append(force) or {"ok": True, "path": "x", "minutes": 31.0})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "compilation", "--force"]); cli.main()
    assert seen == [True] and json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": True, "minutes": 31.0}

def test_the_show_check_count_and_the_registry_know_the_two_new_checks():
    from whatifs.org import rnd as RND, registry as REG
    assert RND.SHOW_CHECKS == 72 and all(k not in RND.ORG_CHECKS and k in RND.metrics() for k in ("compilation_new", "compilation_shape", "compilation_words"))
    assert REG.CHECK_OWNER["compilation_new"] == REG.CHECK_OWNER["compilation_shape"] == REG.CHECK_OWNER["compilation_words"] == "D9"        # RUL-GJ J6-1 / RUL-GJ2 J7-2: D9, whose wraps hold whatifs/spinoff.py

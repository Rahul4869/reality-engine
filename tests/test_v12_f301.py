"""v12 F301: the month's compilation - last month's cases with a NEW commentary (30+ minutes, 35%+ new speech), checked by code before upload. No keys, no network.
Most tests of this file switch the feature on with the `setting` fixture, so that they do not lean on the shipped default: COMPILATION_ON ships TRUE since F301-b (the judges of the new words, tests/test_v12_f301b.py)."""
import datetime as dt, json, os, re, shutil, subprocess, sys
import pytest
from whatifs import core, spinoff as SPO, publish as PUB, contract as CON, costguard as CG, governor as G, manage as MG

NOW = dt.datetime(2026, 12, 10, 12, 0, 0, tzinfo=dt.timezone.utc)
MEASURED_TEXT_INR = 8.89          # FX-D (TESTGAP_MG_D MED-3): compilation_text at the shipped cells for 4 cases, MEASURED on the clone: (13,000 x 2 + 5,000 x 10) / 1e6 x 117 (MOVED BY JOB 34 END: it was 7.52, the same tokens at Rs 99 a dollar - E4 counts a dollar at Rs 117)
SRT = "1\n00:00:01,000 --> 00:00:03,000\nThe first line.\n\n2\n00:00:03,500 --> 00:00:05,000\nThe second line.\n"

def _case(i, month="2026-11", views=100, assets=True, status="LIVE"):
    st = core.store()
    st.append("Episodes", [{"episode_id": f"E{i}", "slot_et": f"{month}-{10 + i:02d}T20:00:00", "yt_id": f"y{i}", "title": f"Case {i}", "premise": f"What if {i}?", "status": status,
                            "assets": json.dumps({"_master.mp4": f"drv{i}"} if assets else {})}])
    if views is not None: st.append("Analytics", [{"yt_id": f"y{i}", "views": views, "engaged_views": 5}])

def _four(setting):
    setting("COMPILATION_ON", "TRUE"); setting("UPLOAD_LOCK", "off")                                                          # FX-D (CR_MG_D 2): the upload check proved the uploads open - the channel's locks are read on this road too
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
    setting("UPLOAD_LOCK", "off")                                                                                               # FX-D (CR_MG_D 2): the upload check proved the uploads open (the shipped "unknown" keeps every public road shut)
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
    assert lines[0]["inr"] == pytest.approx(MEASURED_TEXT_INR, abs=0.01)                                                        # FX-D (TESTGAP_MG_D MED-3): the writer's line at the shipped prices, MEASURED: (13,000 tokens in x PRICE_SONNET_IN + 5,000 out x PRICE_SONNET_OUT) / 1e6 x USD_INR
    assert lines[1]["unit_inr"] == pytest.approx(CG.voice_inr(1.0), abs=1e-4) and lines[1]["unit_inr"] > 0 and lines[1]["item"] == "gemini_tts" and lines[1]["inr"] == pytest.approx(secs * CG.voice_inr(1.0), abs=0.01)      # the voice by the second at a long video's voice price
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
    def band(f):                                                                                                                # FX-D (TESTGAP_MG_D MED-2): the loudness of one tone in the cut - the film's own sound is 440 Hz, the voice 880 Hz
        e = subprocess.run(["ffmpeg", "-v", "info", "-i", out, "-af", f"bandpass=f={f}:width_type=h:w=60,volumedetect", "-f", "null", "-"], capture_output=True, text=True, timeout=120).stderr
        return float(re.search(r"mean_volume: (-?[\d.]+) dB", e).group(1))
    assert band(880) > band(440) + 10, (band(880), band(440))                                                                   # the voice is in the cut, and the film's own sound is ducked under it

def _wire(monkeypatch, tmp_path, setting, mins="1000"):
    _four(setting); _case(4, views=50)
    monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    monkeypatch.setattr(SPO, "WORK", str(tmp_path / "work"))                                                                    # the frozen clock gives every test the same record id: each test its own folder
    one = _master(tmp_path, 240); srt = tmp_path / "cap.srt"; srt.write_text(SRT, encoding="utf-8")
    core.store().append("Episodes", [{"episode_id": "E9", "slot_et": "2026-11-28T20:00:00", "yt_id": "y9", "title": "Case 9", "premise": "What if 9?", "status": "LIVE",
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
    assert RND.SHOW_CHECKS == 82 and all(k not in RND.ORG_CHECKS and k in RND.metrics() for k in ("compilation_new", "compilation_shape", "compilation_words"))  # MG-3: 72 -> 73 MEASURED on the merged tree (94 - 21; GJ-J7 13ff9b5 compilation_words, a show check)  # JOB 3: 75 -> 80 BY DESIGN (+ short_story, short_type, short_open_move, short_scenes, short_bed)
    assert REG.CHECK_OWNER["compilation_new"] == REG.CHECK_OWNER["compilation_shape"] == REG.CHECK_OWNER["compilation_words"] == "D9"        # RUL-GJ J6-1 / RUL-GJ2 J7-2: D9, whose wraps hold whatifs/spinoff.py

# ------------------------------------------------------------------ FX-D: the independent readers' findings of group D (CR_MG_D, SILENTFAIL_MG_D, TESTGAP_MG_D)
def test_a_case_he_took_down_or_youtube_flagged_never_returns_in_a_film(setting):
    """CR_MG_D 1: his take-down (HELD_BY_OWNER) keeps the yt_id, the master and the views - it is not public; nor a video the watch book holds a platform_flag row for."""
    from whatifs.org import risk as RISK
    _case(0, views=900, status="HELD_BY_OWNER"); _case(1, views=800); _case(2, views=700, status="STUCK_PRIVATE"); _case(3, views=600); _case(4, views=500, status="LIVE1")
    core.store().append("Decisions", [RISK._row({"id": "platform_flag"}, {"point": "y3", "kind": "gone", "numbers": {"vid": "y3"}}, "watch", "Case 3 is gone from YouTube", NOW)])
    assert _ids(SPO.month_cases(NOW)) == ["E1", "E4"]

def test_closed_uploads_or_a_pause_make_nothing_due_and_buy_nothing(setting, monkeypatch):
    """CR_MG_D 2 (RUL-U1g 4): the channel's two locks - one function, every road: nothing is due, nothing is downloaded or bought, and the month is given back to the tick."""
    from tests import paid_calls
    _four(setting); monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: pytest.fail("a case was downloaded while the uploads were shut"))
    c = paid_calls.watch(monkeypatch); said = _spy_say(monkeypatch)
    assert SPO.due(NOW) is True
    for cell, shut, open_ in (("UPLOAD_LOCK", "on", "off"), ("PAUSED", "TRUE", "FALSE")):
        setting(cell, shut); assert SPO.due(NOW) is False, cell
        setting("COMPILATION_LAST_DISPATCH", "2026-12-03T00:00:00Z")
        r = SPO.compile_month(force=True)                                                                                       # force passes the switch and the money door, never his locks
        assert r["ok"] is False and r["why"].startswith("not made: ") and core.S("COMPILATION_LAST_DISPATCH") == "" and dict(c) == {} and said == [], (cell, r)
        setting(cell, open_)
    assert SPO.due(NOW) is True

def test_uploads_shut_while_the_film_is_made_keep_it_off_youtube(setting, monkeypatch, tmp_path):
    """CR_MG_D 2: the locks are read again at the upload - the film is checked and kept, never uploaded."""
    _wire(monkeypatch, tmp_path, setting)
    asks = []
    monkeypatch.setattr(CON, "_channel_lock", lambda: (asks.append(1), "" if len(asks) == 1 else "the pipeline is paused")[1])
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a film was uploaded while the pipeline was paused"))
    r = SPO.compile_month()
    assert len(asks) == 2 and r["status"] == "MADE" and r["yt_id"] == "" and r["premise"] == "checked, not uploaded: the pipeline is paused", r
    row = core.store().rows("Specials")[-1]; assert row["status"] == "MADE" and row["yt_id"] == ""

def _bought(monkeypatch, tmp_path, setting, rate, thin=True):
    """The voice part of compile_month alone: gates and judges planted to pass, a guide that speaks `rate` words a second (no file is written).
    thin: every 'before' and 'after' cut to 60% (a writer that undershoots) - the first-part probe then stops."""
    _wire(monkeypatch, tmp_path, setting)
    real = SPO.write_month
    def cut(*a, **k):
        p = real(*a, **k)
        return dict(p, before=[" ".join(x.split()[:len(x.split()) * 6 // 10]) for x in p["before"]], after=[" ".join(x.split()[:len(x.split()) * 6 // 10]) for x in p["after"]]) if thin else p
    monkeypatch.setattr(SPO, "write_month", cut); monkeypatch.setattr(SPO, "script_issues", lambda *a, **k: [])
    monkeypatch.setattr(SPO, "words_facts", lambda *a, **k: []); monkeypatch.setattr(SPO, "words_floor", lambda *a, **k: ([], 4))
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("uploaded"))
    said = []
    monkeypatch.setattr(SPO, "_say", lambda text, who, path, ep: (said.append(text), (path, len(text.split()) / rate))[1])
    core.flush_log(); r = SPO.compile_month(); core.flush_log()
    return r, said, [x["message"] for x in core.store().rows("Run_Log") if x.get("level") == "WARN"]

def test_a_first_part_no_guide_could_speak_never_poisons_the_rate_cell(setting, monkeypatch, tmp_path):
    """CR_MG_D 4: a first part cut short (14.2 words a second) stops the run, and the cell keeps its value - next month's plan is not ten thousand words."""
    r, said, warns = _bought(monkeypatch, tmp_path, setting, 14.2)
    assert r["ok"] is False and "words a second" in r["why"] and len(said) == 1, r
    assert core.S("COMPILATION_WPS", float) == 3.4 and any("no guide speaks so" in w for w in warns), warns

def test_a_stop_after_the_first_part_always_sets_the_measured_rate_and_says_so(setting, monkeypatch, tmp_path):
    """SILENTFAIL_MG_D 3: the guide speaks 3.44 words a second, 0.04 off the cell - the probe stops the film, so the cell takes the measured rate and a WARN line says it."""
    r, said, warns = _bought(monkeypatch, tmp_path, setting, 3.44)
    assert r["ok"] is False and "words a second" in r["why"] and len(said) == 1, r
    assert core.S("COMPILATION_WPS", float) == 3.44 and any("COMPILATION_WPS set" in w for w in warns), warns

def test_cases_that_cannot_fill_the_film_after_the_voice_is_bought_say_so(setting, monkeypatch, tmp_path):
    """SILENTFAIL_MG_D 2: the whole voice is bought, the layout finds no film - a WARN line with the numbers, never a silent ok False."""
    monkeypatch.setattr(SPO, "layout", lambda *a, **k: None)
    monkeypatch.setattr(SPO, "fills", lambda *a, **k: True)                  # T10 (job 26): the free layout check would stop it before the voice (its own test: test_m_t10_free_first.py); this test is the voice-bought road
    r, said, warns = _bought(monkeypatch, tmp_path, setting, 3.4, thin=False)
    assert r["ok"] is False and r["why"].startswith("the cases cannot fill the film (") and len(said) == 2 * len(SPO.month_cases()), r
    assert any("stopped after its voice was bought: the cases cannot fill the film (" in w for w in warns), warns

def test_the_cli_compilation_run_writes_its_log_lines_to_the_sheet(monkeypatch, capsys):
    """SILENTFAIL_MG_D 1: the compilation's `return` skips main's own flush - its Run_Log lines (and the last cost rows) are flushed first."""
    from whatifs import cli
    core.flush_log()
    monkeypatch.setattr(SPO, "compile_month", lambda force=False, publish=True: core.log("planted: the judges refused the new words", "WARN") or {"ok": False, "why": "planted"})
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "compilation"]); cli.main()
    assert any(x["message"] == "planted: the judges refused the new words" for x in core.store().rows("Run_Log"))

def test_three_cases_stop_compile_month_before_any_paid_call(setting, monkeypatch):
    """TESTGAP_MG_D LOW-4: compile_month's own count of cases (the tick's `due` and the run read the Sheet at different times; --force does not pass it)."""
    from tests import paid_calls
    setting("COMPILATION_ON", "TRUE"); setting("UPLOAD_LOCK", "off")
    for i in range(3): _case(i, views=100)
    monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    c = paid_calls.watch(monkeypatch); said = _spy_say(monkeypatch)
    assert SPO.compile_month(force=True) == {"ok": False, "why": "needs 4 of last month's cases (have 3)"} and dict(c) == {} and said == []

def test_force_passes_the_switch_and_stops_at_the_g0_cap(setting, monkeypatch):
    """TESTGAP_MG_D LOW-7: 'switched off unless force' - force passes the switch (and the money door), never the G0 cap."""
    from tests import paid_calls
    _four(setting); setting("COMPILATION_ON", "FALSE"); setting("SPINOFF_CAP_INR", "1"); monkeypatch.setattr(SPO, "now_utc", lambda: NOW)
    c = paid_calls.watch(monkeypatch)
    assert SPO.compile_month() == {"ok": False, "why": "switched off"} and SPO.compile_month(force=True) == {"ok": False, "why": "G0 cost"} and dict(c) == {}

def test_a_compilation_or_a_case_files_film_is_no_short_upload(setting):
    """CR_MG_D 5: the risk line's short count leaves out the long Specials (the month's compilation, the Case Files countdown)."""
    from whatifs.org import strategy as STR, risk as RISK
    core.store().append("Specials", [{"ts": "2026-12-05T10:00:00Z", "id": f"S{i}", "kind": "short", "yt_id": f"s{i}"} for i in range(3)]
                        + [{"ts": "2026-12-04T10:00:00Z", "id": "CM1", "kind": "compilation", "yt_id": "c1"}, {"ts": "2026-12-04T11:00:00Z", "id": "CF1", "kind": "casefiles", "yt_id": "c2"}])
    assert STR.uploads(NOW)[1] == 3
    setting("RISK_SHORTS_28D_MAX", "2"); f = RISK.upload_mix(NOW)[0]
    assert f["fires"] and f["why"].startswith("3 short uploads in 28 days") and "compilation" not in f["why"] and "casefiles" not in f["why"], f

# ------------------------------------------------------------------ FX-D2: the review of FX-D (RVD_D: 1 MED, 3 LOW)
def _states(monkeypatch, plant):
    """FX-D2: YouTube's answer by id, planted on the existing fake (`fakes.video_states`): plant(ids, the fake's answer, read number) -> the answer."""
    from whatifs import fakes as FK
    real, reads = FK.video_states, []
    def fake(ids): reads.append(list(ids)); return plant(list(ids), real(ids), len(reads))
    monkeypatch.setattr(FK, "video_states", fake)
    return reads

def _warns(): core.flush_log(); return [x["message"] for x in core.store().rows("Run_Log") if x.get("level") == "WARN"]

def test_a_case_removed_or_made_private_on_youtube_is_read_by_id_and_left_out_of_the_film(setting, monkeypatch, tmp_path):
    """RVD_D 1 (MED): the watch book reads only the newest 20 uploads - a case YouTube removed, or he deleted or made private in Studio after that, is
    still LIVE in the Sheet. compile_month reads YouTube's record of EVERY case by id before anything is downloaded or bought: y9 private, y2 missing
    from the answer (deleted) - both out; the film is written from the four left, most watched first."""
    _wire(monkeypatch, tmp_path, setting, mins="600")
    reads = _states(monkeypatch, lambda ids, ans, k: {i: (dict(v, privacy="private") if i == "y9" else v) for i, v in ans.items() if i != "y2"})
    got, fids, dl = [], [], PUB.drive_download
    monkeypatch.setattr(PUB, "drive_download", lambda fid, dst: fids.append(fid) or dl(fid, dst))
    monkeypatch.setattr(SPO, "write_month", lambda cases, texts, words, ep: got.extend(c["yt_id"] for c in cases) or {})
    core.flush_log(); r = SPO.compile_month()
    assert got == ["y3", "y1", "y0", "y4"] and [sorted(x) for x in reads] == [["y0", "y1", "y2", "y3", "y4", "y9"]] and r["ok"] is False, (got, reads, r)
    assert not {"drv2", "drv9", "cap9"} & set(fids), fids
    w = [x for x in _warns() if "left out, not public on YouTube now" in x]
    assert len(w) == 1 and "Case 9 (it is private on YouTube)" in w[0] and "Case 2 (YouTube gave no record of it" in w[0], w

def test_an_unread_youtube_record_keeps_every_case_out_and_skips_the_month_with_a_row(setting, monkeypatch):
    """RVD_D 1 (MED), fail closed: YouTube's record not read (the real reader's None) - no case is re-used on the Sheet's word; too few left, so the
    month is skipped with a WARN line and a Specials row (SKIPPED, no yt_id) that spends it - never a silent stop, never a re-dispatch every tick."""
    from tests import paid_calls
    from whatifs.org import risk as RISK
    _four(setting)
    for mod in (core, SPO): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    monkeypatch.setattr(RISK, "_video_states", lambda ids: None)
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: pytest.fail("a case was downloaded on the Sheet's word alone"))
    c = paid_calls.watch(monkeypatch); said = _spy_say(monkeypatch); core.flush_log()
    why = "only 0 of last month's 4 cases are public on YouTube now (needs 4): no film this month"
    assert SPO.compile_month(force=True) == {"ok": False, "why": why} and dict(c) == {} and said == []
    row = core.store().rows("Specials")[-1]; assert (row["kind"], row["status"], row["yt_id"], row["premise"]) == ("compilation", "SKIPPED", "", why), row
    w = _warns(); assert any(x.endswith("skipped this month: " + why) for x in w) and any("4 of last month's cases left out" in x for x in w), w
    setting("COMPILATION_LAST_DISPATCH", ""); assert SPO.due(NOW) is False                                                     # the month is spent

def test_youtubes_word_on_each_field_keeps_a_case_out_and_the_upload_re_check_reads_it_again(setting, monkeypatch):
    """RVD_D 1, 2: every field of YouTube's answer keeps a case out (rejected, unlisted, age-restricted, blocked); the re-check at the upload reads it again."""
    for i in range(4): _case(i)
    cases = SPO.eligible(); assert SPO._on_youtube(cases) == (cases, []) and SPO._cases_left(cases) == ""
    plant = {"y0": {"upload": "rejected"}, "y1": {"privacy": "unlisted"}, "y2": {"rating": "ytAgeRestricted"}, "y3": {"blocked": ["DE"]}}
    _states(monkeypatch, lambda ids, ans, k: {i: dict(v, **plant[i]) for i, v in ans.items()})
    kept, out = SPO._on_youtube(cases)
    assert kept == [] and [(x["yt_id"], w) for x, w in out] == [("y3", "YouTube blocks it in some countries"), ("y2", "YouTube age-restricted it"),
                                                                 ("y1", "it is unlisted on YouTube"), ("y0", "YouTube says rejected")], out
    assert SPO._cases_left(cases) == "a case left the channel while the film was made (Case 3, Case 2, Case 1, Case 0)"

def test_his_take_down_while_the_film_is_made_keeps_it_off_youtube(setting, monkeypatch, tmp_path):
    """RVD_D 2 (LOW): he taps "Take it down" on a case (HELD_BY_OWNER, no lock closes) while the film is rendered - the re-check before the upload
    finds it: the film is kept (MADE, no yt_id), never uploaded with his case's footage and link."""
    _wire(monkeypatch, tmp_path, setting)
    real = CON.run
    def checks(*a, **k): core.store().update("Episodes", "episode_id", "E9", {"status": "HELD_BY_OWNER"}); return real(*a, **k)
    monkeypatch.setattr(CON, "run", checks)
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("a film was uploaded with a case he took down"))
    r = SPO.compile_month()
    assert r["status"] == "MADE" and r["yt_id"] == "" and r["premise"] == "checked, not uploaded: a case left the channel while the film was made (Case 9)", r
    row = core.store().rows("Specials")[-1]; assert row["status"] == "MADE" and row["yt_id"] == ""

def test_the_case_files_road_reads_the_same_public_guard(setting):
    """RVD_D 3 (LOW): the guard sits in `eligible` - the Case Files countdown (pick_cases), the month's cases and the tick's count read it."""
    from whatifs.org import risk as RISK
    _case(0, views=900, status="HELD_BY_OWNER"); _case(1, views=800); _case(2, views=700, status="STUCK_PRIVATE"); _case(3, views=600); _case(4, views=500, status="LIVE1"); _case(5, views=400, status="")
    core.store().append("Decisions", [RISK._row({"id": "platform_flag"}, {"point": "y3", "kind": "gone", "numbers": {"vid": "y3"}}, "watch", "Case 3 is gone from YouTube", NOW)])
    assert _ids(SPO.eligible()) == ["E4", "E1"] and sorted(_ids(SPO.pick_cases(2))) == ["E1", "E4"] and SPO.pick_cases(3) == []

def test_closed_uploads_stop_the_case_files_road_before_anything_is_bought(setting, monkeypatch):
    """RVD_D 3 (LOW): the paused Case Files road reads the channel's two locks as the compilation does - the tick dispatches nothing while they are
    shut, a forced run buys nothing and gives the month back, and the tick dispatches once they open."""
    from tests import paid_calls
    for i in range(5): _case(i, views=100 * (i + 1))
    setting("CASEFILES_ON", "TRUE"); setting("CASEFILES_DAY", "1"); setting("UPLOAD_LOCK", "on")
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: pytest.fail("a case was downloaded while the uploads were shut"))
    assert [s for s in _frozen_tick(monkeypatch) if s[1].get("kind") == "casefiles"] == []
    setting("CASEFILES_LAST_DISPATCH", "2026-12-03T00:00:00Z"); c = paid_calls.watch(monkeypatch)                            # counted from the run on (the tick's own work localizes episodes)
    assert SPO.run(force=True) == {"ok": False, "why": "not made: uploads are not confirmed open yet"} and core.S("CASEFILES_LAST_DISPATCH") == "" and dict(c) == {}
    setting("UPLOAD_LOCK", "off")
    assert [s for s in _frozen_tick(monkeypatch) if s[1].get("kind") == "casefiles"] == [("special.yml", {"kind": "casefiles"})]

def test_a_picked_case_files_case_not_public_on_youtube_skips_the_month_before_any_paid_call(setting, monkeypatch):
    """RVD_D 1, 3: the Case Files road reads YouTube's record of its picked cases by id before any paid call - one private: the month is skipped with a row."""
    from tests import paid_calls
    for i in range(5): _case(i, views=100 * (i + 1))
    setting("UPLOAD_LOCK", "off"); monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: pytest.fail("a case was downloaded"))
    _states(monkeypatch, lambda ids, ans, k: {i: (dict(v, privacy="private") if i == "y2" else v) for i, v in ans.items()})
    c = paid_calls.watch(monkeypatch); core.flush_log()
    why = "1 of the 5 picked cases are not public on YouTube now (Case 2: it is private on YouTube)"
    assert SPO.run(force=True) == {"ok": False, "why": why} and dict(c) == {}
    row = core.store().rows("Specials")[-1]; assert (row["kind"], row["status"], row["yt_id"], row["premise"]) == ("casefiles", "SKIPPED", "", why), row
    assert any(x.endswith("skipped this month: " + why) for x in _warns())

def test_a_stop_on_a_part_no_guide_could_speak_says_the_cell_is_kept(setting, monkeypatch, tmp_path):
    """RVD_D 4 (LOW): outside 1.5-4.5 the cell is kept - the returned why (cli prints it) says so, never "next month plans at the measured rate"."""
    r, said, warns = _bought(monkeypatch, tmp_path, setting, 14.2)
    assert r == {"ok": False, "why": "the first voiced part ran 14.2 words a second (a cut or padded part): no film this month; the cell is kept"} and len(said) == 1, r
    assert core.S("COMPILATION_WPS", float) == 3.4

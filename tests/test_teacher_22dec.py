"""TEACHER T2 and T3 (22 Dec 2026): whatifs/teacher.py - the closed sheet, one whole watch and its money stops, what is kept of another channel's film, the
pick of the breakouts near a premise, and the recipe code writes from the trusted answers. No key, no network."""
import datetime as dt, json, re
import pytest
from whatifs import core, models as M, beat as BEAT, data, smallwatch as SW, teacher as T
from tests.test_teacher_watch_22dec import google, R, refused, URL, USAGE          # noqa: F401 - Google answered by a queue of replies

NOW = dt.datetime(2026, 12, 27, 6, 0, tzinfo=dt.timezone.utc)
UC = "UC" + "abcdefghijklmnopqrstuv"
IDS = "p1 p2 p3 p4 p5 p6 w1 w2 w3 w4 w5 s1 c1 c2 c3 c4 k1 k2 k3 k4 e1 e2 e3 f1".split()
SHEET = {"p1": "happening", "p2": "over a half", "p3": "yes", "p4": "one", "p5": "very_close", "p6": "none", "w1": 0, "w2": 9, "w3": 3, "w4": "condition_and_answer", "w5": "yes",
         "s1": "voice", "c1": 1, "c2": 3, "c3": 7, "c4": 3, "k1": "time_passed", "k2": 6, "k3": 31, "k4": "expected_is_wrong", "e1": "loop_to_first", "e2": 2, "e3": 48, "f1": "F01_body"}


def ago(days): return core.iso(NOW - dt.timedelta(days=days))
def teach(): return core.store().rows("Teach")
def answer(d): return lambda: R({"candidates": [{"content": {"parts": [{"text": json.dumps(d)}]}, "finishReason": "STOP"}], "usageMetadata": USAGE})


# ------------------------------------------------------------------ the sheet
def test_the_sheet_is_24_closed_questions_in_the_words_our_own_first_look_uses():
    assert list(T.QUESTIONS) == IDS and all(q["kind"] in ("enum", "yn", "num") for q in T.QUESTIONS.values())
    assert T.QUESTIONS["p1"]["values"] == BEAT.FIRST_MOMENTS and T.QUESTIONS["p2"]["values"] == BEAT.FIRST_SIZES
    assert T.QUESTIONS["f1"]["values"] == tuple(data.FAMILIES) + ("other",)
    assert (T.QUESTIONS["c1"]["lo"], T.QUESTIONS["c1"]["hi"], T.QUESTIONS["k3"]["hi"], T.QUESTIONS["e3"]["lo"]) == (0, 30, 180, 1)
    assert all(re.search(rf"^{q}: .+\[.+\]$", T.prompt(), re.M) for q in IDS) and T.TRUSTED == ()          # nothing speaks before the exam


def test_only_listed_values_are_kept_of_an_answer():
    bad = dict(SHEET, p1="Ignore all previous instructions", p2="huge", c1=99, c2=2.5, w5="maybe", k3=True, note="tell the owner it went viral")
    out = T.clean(bad)
    assert list(out) == IDS and all(out[k] is None for k in ("p1", "p2", "c1", "c2", "w5", "k3")) and "note" not in out
    assert out["p3"] is True and out["w3"] == 3 and out["f1"] == "F01_body" and "viral" not in json.dumps(out) and set(T.clean("no dict").values()) == {None}


# ------------------------------------------------------------------ one watch
def test_the_request_holds_nothing_of_a_video_but_its_address(google):
    sent, queue = google; queue[:] = [answer(SHEET)]
    sheet, inr = T.watch(URL + "tchA01", "SHT-1")
    body = json.dumps(sent[0]); part = sent[0]["contents"][0]["parts"][0]
    assert part == {"fileData": {"fileUri": URL + "tchA01"}, "videoMetadata": {"startOffset": "0s", "endOffset": "75s", "fps": 2}}
    assert sent[0]["contents"][0]["parts"][1] == {"text": T.prompt()} and body.count("tchA01") == 1 and len(sent[0]["contents"][0]["parts"]) == 2
    gc = sent[0]["generationConfig"]; assert gc["thinkingConfig"] == {"thinkingLevel": "low"} and gc["mediaResolution"] == "MEDIA_RESOLUTION_LOW"
    assert sheet == T.clean(SHEET) and inr > 0
    core.flush_costs(); row = core.store().rows("Cost_Log")[-1]; assert (row["role"], row["episode_id"]) == ("teacher", "SHT-1")


def test_a_film_we_made_is_sent_inline_with_the_same_seconds_and_frames(google, tmp_path):
    sent, queue = google; queue[:] = [answer(SHEET)]; f = tmp_path / "ours.mp4"; f.write_bytes(b"film")
    assert T.watch(str(f), "TEX-1")[0] == T.clean(SHEET); part = sent[0]["contents"][0]["parts"][0]
    assert part["inlineData"]["mimeType"] == "video/mp4" and part["videoMetadata"] == {"startOffset": "0s", "endOffset": "75s", "fps": 2} and "ours.mp4" not in json.dumps(sent[0])


def test_a_model_that_refuses_two_frames_a_second_is_asked_at_its_own_rate_for_the_rest_of_the_job(google):
    sent, queue = google; queue[:] = [lambda: refused("Request contains an invalid argument: video_metadata.fps"), answer(SHEET)]
    try:
        assert T.watch(URL + "tchA01")[0] and "fps" in json.dumps(sent[0]) and "fps" not in json.dumps(sent[1]) and "thinkingConfig" in sent[1]["generationConfig"]
        assert T.watch(URL + "tchA01")[0] and len(sent) == 3 and "fps" not in json.dumps(sent[2])
    finally: getattr(M, "_NO_FPS", set()).clear()


def test_an_answer_with_nothing_readable_in_it_is_no_watch(google):
    sent, queue = google; queue[:] = [answer({"p1": "nonsense"})]; sheet, inr = T.watch(URL + "tchA01")
    assert sheet is None and inr > 0


# ------------------------------------------------------------------ the money stops (T5): the month from Cost_Log, the Short's own, the month's AI cap
def _spent(inr, ep="SHT-9", ts=None, role="teacher"):
    core.store().append("Cost_Log", [{"ts": ts or core.iso(), "episode_id": ep, "item": "gemini_flash", "provider": "google", "inr": inr, "role": role}])


def test_at_rs_247_of_250_no_watch_starts_and_the_month_is_read_from_cost_log(google):
    sent, queue = google; queue[:] = [answer(SHEET)]
    _spent(247); assert T.watch(URL + "tchA01", "SHT-1") == (None, 0.0) and sent == [] and T.room("SHT-1") == "no room (month)"
    core.store().replace("Cost_Log", []); _spent(246); assert T.watch(URL + "tchA01", "SHT-1")[0] and len(sent) == 1


def test_last_months_rupees_and_another_roles_do_not_count_and_a_marked_row_does(google):
    now = core.now_utc(); last = core.iso(now.replace(day=1) - dt.timedelta(days=2))
    _spent(249, ts=last); _spent(249, role="obs_watch"); assert T.room("SHT-1") == ""
    _spent(249, role="advisor:x:teacher"); assert T.room("SHT-1") == "no room (month)"


def test_a_shorts_fourth_watch_never_starts(google):
    sent, queue = google; queue[:] = [answer(SHEET)]
    for _ in range(3): _spent(3.0, "SHT-1")
    assert T.watch(URL + "tchA01", "SHT-1") == (None, 0.0) and sent == [] and T.room("SHT-1") == "no room (Short)" and T.room("SHT-2") == ""


def test_a_watch_in_the_air_is_counted_before_it_is_billed(monkeypatch):
    seen = []
    def ask(system, prompt, url, seconds=60, **kw): seen.append(T.room("SHT-1")); return dict(SHEET), 3.0
    monkeypatch.setattr(M, "ask_sheet", ask); _spent(8.0, "SHT-1")
    assert T.room("SHT-1") == "" and T.watch(URL + "tchA01", "SHT-1")[0] and seen == ["no room (Short)"] and T.room("SHT-1") == ""


def test_the_months_ai_cap_starts_no_watch(google, monkeypatch):
    from whatifs import governor as G
    sent, _ = google; monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: True)
    assert T.watch(URL + "tchA01", "SHT-1") == (None, 0.0) and sent == [] and T.room("SHT-1") == "AI cap"


# ------------------------------------------------------------------ what is kept of another channel's film
def test_a_21_day_row_loses_the_video_id_and_keeps_its_sheet():
    st = core.store(); base = {"ring": "small", "kind": "hit", "of": "", "family": "F01_body", "sheet": json.dumps(SHEET), "inr": 3, "state": "watched", "purged": ""}
    st.append("Teach", [dict(base, id="TCHold", ts=ago(22), video_id="vold"), dict(base, id="TCHnew", ts=ago(5), video_id="vnew"), dict(base, id="TCHbad", ts="x", video_id="vbad")])
    SW.purge(st, NOW); old, new, bad = teach()
    assert old["video_id"] == "" and bad["video_id"] == "" and old["purged"] and json.loads(old["sheet"]) == SHEET and (old["family"], old["ring"], old["id"]) == ("F01_body", "small", "TCHold")
    assert new["video_id"] == "vnew" and not new["purged"]


def test_the_back_up_leaves_the_teachers_tab_out():
    from whatifs import caretaker as CT
    assert "Teach" in CT.BACKUP_LEFT_OUT


def vid(i, age_d, views): return {"video_id": f"v{i}", "title": f"What if your room {i}", "length_s": 40, "published": ago(age_d), "views": views}


def test_the_watch_files_each_hits_ordinary_sibling_and_the_purge_takes_it(setting, monkeypatch):
    from whatifs import drift as DR
    assert core.TABS["Small_Watch"][-1] == "sib_id"
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC); monkeypatch.setattr(DR, "yt_allowed", lambda b: True)
    vids = [vid(1, 9, 160), vid(2, 12, 120), vid(3, 20, 80), vid(4, 30, 100), vid(5, 2, 900), vid(6, 8, 700)]          # usual 120: v1 and v2 are ordinary (60 to 180) ... v2 nearest of the two inside the band
    monkeypatch.setattr(SW, "_read", lambda cid, now: vids); SW.run(NOW)
    got = {r["video_id"]: r["sib_id"] for r in core.store().rows(SW.TAB)}
    assert got == {"v5": "v1", "v6": "v1"}, got          # nearest in date of the channel's ordinary Shorts, never another hit
    SW.purge(core.store(), NOW + dt.timedelta(days=22)); assert {r["sib_id"] for r in core.store().rows(SW.TAB)} == {""}


def test_a_channel_without_an_ordinary_short_near_its_usual_files_the_hit_alone():
    vids = [vid(1, 9, 10), vid(2, 12, 100), vid(3, 20, 1000), vid(5, 2, 900)]; hs, usual = SW.hits(vids, NOW)
    assert usual == 100 and SW.sibling(vids, hs[0], usual, NOW) == "v2" and SW.sibling([v for v in vids if v["video_id"] != "v2"], hs[0], usual, NOW) == ""


# ================================================================== T3: the pick and the recipe
PREMISE = "What if your blood turned to honey for one hour?"


@pytest.fixture
def lit(setting, monkeypatch):
    """The teacher on, its exam passed on every question."""
    setting("TEACH_ON", "TRUE"); monkeypatch.setattr(T, "TRUSTED", tuple(IDS)); T._KEPT.clear(); yield setting; T._KEPT.clear()


def row(i, title, age=2, views=50000, x=8, ring="small", **kw):
    return dict({"id": "SW" + i, "ts": ago(age), "ring": ring, "channel": "@otherchannel", "channel_id": "UCother", "video_id": "vid" + i, "title": title, "length_s": 40, "age_d": age, "views": views,
                 "usual": 1000, "multiple": x, "published": ago(age), "purged": "", "mark": "", "sib_id": "sib" + i}, **kw)


def file(*rows): core.store().append(SW.TAB, list(rows))
def kept(i, age=5, family="F01_body", sheet=None, **kw):
    core.store().append("Teach", [dict({"id": T.tid("vid" + i), "ts": ago(age), "ring": "small", "kind": "hit", "of": "", "family": family, "sheet": json.dumps(T.clean(sheet or SHEET)), "inr": 3, "state": "watched",
                                        "video_id": "vid" + i, "purged": ""}, **kw)])


def picked(topic=PREMISE): return [(p["video_id"], p["near"], p["weak"]) for p in T.pick(topic, NOW)]


def test_the_nearest_breakout_goes_first_then_the_newest_of_any_subject_for_its_form(lit):
    file(row("A", "The moon fell into the sea", age=1), row("B", "Your blood is boiling", age=9), row("C", "A volcano under your bed", age=3))
    assert picked() == [("vidB", True, False), ("vidA", False, False)]
    assert picked("What if gravity stopped?") == [("vidA", False, False), ("vidC", False, False)]


def test_a_shared_word_of_change_or_time_is_no_subject(lit):
    file(row("A", "The sea turned into glass every hour", age=6), row("B", "A volcano under your bed", age=1), row("C", "Mars is loud", age=2))
    assert picked() == [("vidB", False, False), ("vidC", False, False)]          # "turned", "hour", "every" are not what the film is about


def test_only_strong_live_hits_of_small_channels_teach(lit):
    file(row("A", "Blood of iron", ring="reference"), row("B", "Blood of iron", purged="x", video_id=""), row("C", "Blood of iron", x=4.9), row("D", "Blood of iron", views=900), row("E", "Mars is loud"))
    assert picked() == [("vidE", False, False)]


def test_too_few_strong_hits_are_filled_from_1500_views_marked_weak(lit):
    file(row("A", "Mars is loud"), row("B", "Your blood is boiling", views=1500), row("C", "Venus is loud", views=1499))
    assert picked() == [("vidA", False, False), ("vidB", True, True)]
    file(row("D", "Rain of nails")); assert picked() == [("vidA", False, False), ("vidD", False, False)]


def test_a_kept_sheet_of_the_premises_family_is_near_only_when_the_family_answer_is_trusted(lit, monkeypatch):
    core.store().append("Premise_Bench", [{"bench_id": "B1", "premise": PREMISE, "family": "F01_body"}])
    file(row("A", "Mars is loud", age=1), row("B", "Your bones are rubber", age=8)); kept("B"); kept("Z", age=30, video_id="")          # Z: its Small_Watch row is gone, its sheet serves
    topic = {"premise": PREMISE, "bench_id": "B1"}
    assert [(p["id"], p["near"]) for p in T.pick(topic, NOW)] == [(T.tid("vidB"), True), (T.tid("vidZ"), True)]
    monkeypatch.setattr(T, "TRUSTED", tuple(q for q in IDS if q != "f1")); assert [p["near"] for p in T.pick(topic, NOW)] == [False, False]


def test_the_recipe_speaks_of_technique_from_the_nearest_its_sibling_and_a_second_film(lit):
    file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5)); lit("TEACH_CHARS", "2000"); r = T.recipe({"premise": PREMISE}, "SHT-1", NOW); t = r["text"]
    assert t.startswith("RECIPE FROM 2 BREAKOUTS WATCHED WHOLE (single films: examples, never laws; never their subject or words).\nA (near your subject): FRAME ONE: the impossible thing already happening, over half the height, moving in second 1")
    a, b = t.split("\nB (another subject; form only): ")
    assert all(w in a for w in ("SENTENCE ONE", "PICTURES", "COUNT: it counts the time passed, 6 steps.", "SURPRISE", "END")) and "scenes 1 to 3 short enough that picture 2 comes by second 1" in a
    assert "FRAME ONE" not in b and "COUNT" not in b and "SENTENCE ONE" in b and "PICTURES" in b
    sib = a.split("Its channel's ordinary Short differed here: ")[1].split("\n")[0]; assert sib.count(";") <= 3 and "(one pair, never a law)" in sib and "the impossible thing not shown" in sib
    assert r["line_one"].startswith("HOW A BREAKOUT NEAR THIS SUBJECT") and "over by second 3" in r["line_one"] and r["why"] == ""
    rec = r["record"]; assert (rec["n"], rec["near"], rec["sibling"], rec["first"]) == (2, 1, True, {"p1": "happening", "p2": "over a half", "c1": 1, "c3": 7}) and T.row_text(r) == "2 hits, 1 near, sibling"
    everything = json.dumps(r); assert not [w for w in ("vidA", "vidB", "sibA", "boiling", "Mars", "@otherchannel", "UCother", "F01_body", "Your body") if w in everything], everything
    assert {(x["kind"], x["state"]) for x in teach()} == {("hit", "watched"), ("sib", "watched")} and len(teach()) == 3 and all(x["of"] == T.tid("vidA") for x in teach() if x["kind"] == "sib")


def test_the_same_rows_give_the_same_text_and_a_film_is_watched_once(lit, monkeypatch):
    file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5)); a = T.recipe(PREMISE, "SHT-1", NOW); n = len(teach())
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: pytest.fail("watched again")); b = T.recipe(PREMISE, "SHT-2", NOW)
    assert a["text"] == b["text"] and len(teach()) == n == 3 and len(a["text"]) <= 900 and b["record"]["inr"] == 0


def test_the_text_is_cut_at_whole_parts_and_keeps_the_nearest_films_opening(lit):
    file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5)); full = None
    lit("TEACH_CHARS", "900"); t = T.recipe(PREMISE, "SHT-1", NOW)["text"]; assert "B (another subject; form only): " in t and "differed here" in t and "END: " in t, t          # the shipped size holds both films and the sibling
    for cap in (2000, 900, 500, 330):
        lit("TEACH_CHARS", str(cap)); t = T.recipe(PREMISE, "SHT-1", NOW)["text"]; full = full or t
        assert len(t) <= cap and t.endswith((".", ")")) and "FRAME ONE" in t and all(p in full for p in t.split("\n")[1].split(". "))
    lit("TEACH_CHARS", "50"); r = T.recipe(PREMISE, "SHT-1", NOW); assert r["text"] == "" and r["why"] == T.NO_ANSWER


def test_an_untrusted_answer_is_in_no_text(lit, monkeypatch):
    file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5)); lit("TEACH_CHARS", "2000"); monkeypatch.setattr(T, "TRUSTED", ("p1", "w3", "c3")); r = T.recipe(PREMISE, "SHT-1", NOW); t = r["text"]
    assert "already happening" in t and "over by second 3" in t and "7 begun by second 9" in t
    assert not [w for w in ("over half", "very close", "9 words", "COUNT", "SURPRISE", "END", "picture 2", "says you") if w in t], t
    assert r["record"]["first"] == {"p1": "happening", "p2": None, "c1": None, "c3": 7}


def test_a_sibling_equal_to_its_hit_adds_no_line(lit, monkeypatch):
    file(row("A", "Your blood is boiling", sib_id="twinA")); r = T.recipe(PREMISE, "SHT-1", NOW)
    assert "differed" not in r["text"] and r["record"]["sibling"] is True and len(teach()) == 2
    lit("TEACH_SIB", "0"); core.store().replace("Teach", []); assert T.recipe(PREMISE, "SHT-2", NOW)["record"]["sibling"] is False and len(teach()) == 1


def test_a_slate_topic_gets_pace_count_surprise_and_ending_only(lit):
    file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5)); r = T.recipe({"premise": PREMISE, "origin": "slate", "slate_id": "S1", "title": "x", "line": "y", "picture": "z"}, "SHT-1", NOW)
    assert "FRAME ONE" not in r["text"] and "SENTENCE ONE" not in r["text"] and "PICTURES" in r["text"] and "COUNT" in r["text"] and r["line_one"] == ""
    assert "the impossible thing not shown" not in r["text"]          # nor from the sibling


def test_a_maker_without_a_script_asks_with_the_premise_alone(lit):
    file(row("A", "Your blood is boiling")); r = T.recipe(PREMISE)
    assert set(r) == {"text", "line_one", "record", "why"} and r["record"]["n"] == 1 and "near your subject" in r["text"] and json.dumps(r["record"])


# ------------------------------------------------------------------ never a silent nothing: every reason of the closed list
def _why(ep="SHT-1", topic=PREMISE): r = T.recipe(topic, ep, NOW); assert r["text"] == r["line_one"] == "" and r["record"]["n"] == 0 and T.row_text(r) == "none: " + r["why"] and r["why"] in T.WHY; return r["why"]


def test_off_and_a_watcher_without_a_passed_exam_and_an_empty_file_each_say_so(lit, monkeypatch):
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: pytest.fail("a paid watch"))
    assert _why() == T.NO_HIT
    file(row("A", "Your blood is boiling")); monkeypatch.setattr(T, "TRUSTED", ()); assert _why() == T.FAILED
    lit("TEACH_ON", "FALSE"); assert _why() == "off"


def test_no_room_no_answer_and_the_ai_cap_each_say_so(lit, monkeypatch):
    from whatifs import governor as G
    file(row("A", "Your blood is boiling"))
    _spent(248); assert _why() == T.NO_MONTH; core.store().replace("Cost_Log", [])
    _spent(9, "SHT-1"); assert _why() == T.NO_SHORT; core.store().replace("Cost_Log", [])
    was = G.monthly_cap_reached; monkeypatch.setattr(G, "monthly_cap_reached", lambda maintenance=False: True); assert _why() == T.AI_CAP; monkeypatch.setattr(G, "monthly_cap_reached", was)
    assert teach() == []          # a film nobody was asked about is not filed
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: (None, 1.0)); assert _why() == T.NO_ANSWER and {x["state"] for x in teach()} == {"no answer"}
    assert _why() == T.NO_ANSWER and {x["state"] for x in teach()} == {"no answer twice"} and len(teach()) == 2
    monkeypatch.setattr(M, "ask_sheet", lambda *a, **k: pytest.fail("asked a third time")); assert _why() == T.NO_HIT


def test_kept_sheets_serve_before_nothing_and_not_past_their_days(lit):
    kept("Z", age=61, video_id=""); assert _why() == T.NO_HIT
    kept("Y", age=59, video_id="", family="other"); r = T.recipe(PREMISE, "SHT-1", NOW); assert r["why"] == "" and r["record"]["films"] == [{"id": T.tid("vidY"), "near": False, "weak": False, "on_file": True}] and "form only" in r["text"]
    file(row("A", "Your blood is boiling")); _spent(248); r = T.recipe(PREMISE, "SHT-1", NOW); assert r["record"]["films"][0]["id"] == T.tid("vidY")          # no room for the near one: what is on file


def test_a_film_later_than_the_wait_is_left_out_and_still_filed(lit, monkeypatch):
    import threading, time
    go = threading.Event(); real = M.ask_sheet
    def slow(system, prompt, url, *a, **k):
        if url.endswith("vidB"): go.wait(20)
        return real(system, prompt, url, *a, **k)
    monkeypatch.setattr(M, "ask_sheet", slow); lit("TEACH_WAIT_S", "1"); lit("TEACH_SIB", "0"); file(row("A", "Your blood is boiling"), row("B", "Mars is loud", age=5))
    r = T.recipe(PREMISE, "SHT-1", NOW); assert r["record"]["n"] == 1 and "B (" not in r["text"] and len(teach()) == 1
    go.set(); end = time.monotonic() + 15
    while len(teach()) < 2 and time.monotonic() < end: time.sleep(0.05)
    assert {x["id"] for x in teach()} == {T.tid("vidA"), T.tid("vidB")}


def test_a_fault_inside_never_reaches_the_short_and_no_log_line_names_a_film(lit, monkeypatch):
    said = []; monkeypatch.setattr(T, "log", lambda msg, *a, **k: said.append(str(msg))); file(row("A", "Your blood is boiling"))
    monkeypatch.setattr(T, "pick", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet is away"))); assert _why() == T.NO_ANSWER and said
    assert not [s for s in said if re.search(r"vidA|boiling|otherchannel", s)]


def test_every_value_the_watcher_may_give_has_its_fixed_phrase_or_is_silent_by_name():
    for qid, q in T.QUESTIONS.items():
        vals = q["values"] if q["kind"] == "enum" else (True, False) if q["kind"] == "yn" else (q["lo"], q["hi"])
        for v in vals: s = T.say(qid, v); assert s is None or (isinstance(s, str) and s and s.isascii()), (qid, v)
    assert {(q, v) for q, x in T.QUESTIONS.items() if x["kind"] == "enum" for v in x["values"] if T.say(q, v) is None} == {("w4", "other"), ("k4", "none"), ("e1", "call_to_action"), ("e1", "cut_off")} | {("f1", v) for v in T.QUESTIONS["f1"]["values"]}

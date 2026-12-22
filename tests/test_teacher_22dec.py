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

"""The open rows, row 19 (23 Dec 2026), what the two away lives showed: a Short that waits for a topic was waiting without a word to him, and the topic judge's proof ran the daily job over its
hour. Offline."""
import datetime as dt, re, time

import pytest

from whatifs import core, manage as MG, shorts2 as SH, topicgate as TPG, topicroad as ROAD

NOW = dt.datetime(2027, 1, 20, 9, tzinfo=dt.timezone.utc)


def _told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("no_topic|")]


@pytest.fixture
def quiet(setting, monkeypatch):
    core.store().replace("Owner_Actions", []); setting("TOPIC_ROAD_ON", "TRUE"); setting("JUDGE_FROM", "2027-01-10T05:30:00Z"); monkeypatch.setattr(SH, "_rows", lambda: [])


def test_a_short_without_a_topic_says_so_once_in_four_days(quiet, setting):
    setting("JUDGE_FROM", "2027-01-19T05:30:00Z"); SH._no_topic_told(NOW); assert not _told()      # a day is no alarm
    setting("JUDGE_FROM", "2027-01-10T05:30:00Z")
    for h in (0, 6, 20): SH._no_topic_told(NOW + dt.timedelta(hours=h))
    one = _told(); assert len(one) == 1 and one[0]["text"].startswith("No new Short is started") and "over a million views" in one[0]["text"] and "60 days" in one[0]["text"] and "topic of your own" in one[0]["text"]
    SH._no_topic_told(NOW + dt.timedelta(days=4)); assert len(_told()) == 2                         # it still waits: told again after four days


def test_the_reason_is_the_one_that_holds(monkeypatch, setting):
    setting("TOPIC_ROAD_ON", "TRUE")
    monkeypatch.setattr(ROAD, "holds", lambda: False); monkeypatch.setattr(ROAD, "first_five", lambda now=None: True); assert "over a million views" in ROAD.why_none(NOW)
    monkeypatch.setattr(ROAD, "first_five", lambda now=None: False); assert "over a million" not in ROAD.why_none(NOW) and "doing well" in ROAD.why_none(NOW)
    monkeypatch.setattr(ROAD, "holds", lambda: True); assert "topic check" in ROAD.why_none(NOW)


def test_the_live_run_tells_it(quiet, monkeypatch, setting):
    from tests.test_s1d_clips import _d_run
    import pathlib, tempfile
    _d_run(monkeypatch, pathlib.Path(tempfile.mkdtemp()), setting); monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: None); r = SH.run(force=True, publish=False, now=NOW, episode_id="SHQUIET1"); assert r["skipped"] == "no topic" and len(_told()) == 1


def test_the_topic_judges_proof_waits_for_a_day_with_room(monkeypatch, setting):
    from whatifs import publicdoor as PD, governor as G
    n = []; monkeypatch.setattr(TPG, "calibrate", lambda *a, **k: n.append(1)); monkeypatch.setattr(TPG, "_rows", lambda f: []); setting("TOPIC_EXAM_OK", "TRUE"); setting("TOPIC_ROAD_ON", "TRUE"); setting("PAUSED", "FALSE")
    monkeypatch.setattr(PD, "judge_ready", lambda f=None: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setenv("WI_JOB_T0", str(time.time() - 45 * 60)); ROAD.first_proof(); assert not n      # a quarter of an hour left of its hour: tomorrow
    monkeypatch.setenv("WI_JOB_T0", str(time.time() - 20 * 60)); ROAD.first_proof(); assert n == [1]
    yml = open(".github/workflows/learn.yml", encoding="utf-8").read(); assert int(re.search(r"timeout-minutes: (\d+)", yml).group(1)) == ROAD.LEARN_JOB_MIN and ROAD.PROOF_MIN * 60 > TPG.CLOCK_STOP_S + ROAD.HELD_CLOCK_S


def test_it_is_the_last_paid_step_of_the_learning_job_and_the_job_writes_its_start():
    import inspect
    from whatifs import cli
    src = inspect.getsource(MG.learn); assert src.count("first_proof()") == 1 and src.index("PR.refill_bench()") < src.index("SEED.daily()") < src.index("first_proof()") and "WI_JOB_T0" in inspect.getsource(cli.main)


def test_the_test_worlds_search_answers_inside_its_window():
    """tools/livesim_world.py: YouTube's search keeps to publishedAfter; the world's did not, so no film of others was ever young there and no Short could start."""
    import inspect
    from tools import livesim_world as W
    w = W.World.__new__(W.World); w.young = {}; w.hot = {}; w.f = lambda k, d=None: d; t = NOW.timestamp(); after = "2027-01-06T00:00:00Z"
    ids = [x["id"]["videoId"] for x in w.found({"q": "what if", "publishedAfter": after, "maxResults": "5"}, t)]; assert len(ids) == 5
    for v in ids: assert after <= w.others(v, t)["snippet"]["publishedAt"] <= core.iso(NOW)
    assert w.others("someoldfilm", t)["snippet"]["publishedAt"] < "2027-01-01" and "self.found(q, t)" in inspect.getsource(W.World)


def test_the_test_worlds_small_channels_have_a_hit_now_and_then_and_its_writer_answers_one():
    """In that world every film of others had the same steady numbers, so the daily read of the small channels never filed one: no topic could stand near a live hit."""
    import json
    from tools import livesim_words as LW, livesim_world as W
    from whatifs import smallwatch as SW
    w = W.World.__new__(W.World); w.young = {}; w.hot = {}; w.f = lambda k, d=None: d; t = NOW.timestamp(); hit = big = read = 0
    for c in range(67):
        ids = w.newest(f"UUsmall{c}", 50, t); vids = [w.others(i, t) for i, _ in ids]; assert [v["snippet"]["publishedAt"] for v in vids] == [core.iso(dt.datetime.fromtimestamp(at, dt.timezone.utc)) for _, at in ids]
        got, usual = SW.hits([{"video_id": v["id"], "title": v["snippet"]["title"], "length_s": SW.dur_s(v["contentDetails"]["duration"]), "published": v["snippet"]["publishedAt"], "views": int(v["statistics"]["viewCount"])} for v in vids], NOW)
        read += 1; hit += len(got); big += sum(1 for g in got if float(g["views"]) >= ROAD.BIG); assert usual and usual < ROAD.BIG
    assert read == 67 and 5 <= hit <= 60 and 1 <= big < hit      # a few a fortnight, and only some of them over a million
    says = 'DEMAND SIGNALS (x): [{"video_id": "hitvid00001", "title": "What if a", "multiple": "9"}]'
    p = json.loads(LW.answer("bench", says, {"system": ""}))["premises"]; assert [x.get("source_video_id") for x in p].count("hitvid00001") == 8 and all(not x.get("source_video_id") for x in json.loads(LW.answer("bench", "none", {"system": ""}))["premises"])


def test_every_stand_in_of_the_ready_film_takes_what_the_real_step_is_given():
    """23 Dec 2026: _closer had one argument more than its stand-in; every Short of the test life broke there, and nothing named it."""
    import inspect, types
    from tools import livesim_ready as LR
    from whatifs import contract as CON
    kit = types.SimpleNamespace(small_clip=lambda: "", picture=lambda k: b""); pairs = []; was = CON.FEATURES
    try: LR.install(types.SimpleNamespace(kit=kit), None, None, lambda real, new: pairs.append((real, new)))
    finally: CON.FEATURES = was
    assert len(pairs) >= 10
    for real, new in pairs:
        p = inspect.signature(real).parameters.values(); inspect.signature(new).bind(*[1 for x in p if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD)])
    assert "still_time" in {r.__name__ for r, _ in pairs}


def test_the_weekly_refill_near_the_live_hits_asks_for_a_whole_week_of_shorts(monkeypatch, setting):
    """The two away lives: three topics a week near a live hit, five and more Shorts a week - the list ran dry and the slots passed. The same one request a week now asks for the week's Shorts."""
    from whatifs import premise as PRM, governor as G
    n = []; monkeypatch.setattr(PRM, "_bench_make", lambda want, episode: n.append(want) or ([], [])); monkeypatch.setattr(PRM, "bench_rows", lambda **k: [{"premise": f"What if {i}", "src": "original"} for i in range(12)])
    monkeypatch.setattr(PRM, "_cold_fresh", lambda: {"big"}); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 9000.0); setting("PAUSED", "FALSE")
    setting("TOPIC_ROAD_ON", "TRUE"); setting("COLD_REFILL_AT", ""); PRM.refill_bench(); setting("TOPIC_ROAD_ON", "FALSE"); setting("COLD_REFILL_AT", ""); PRM.refill_bench(); assert n == [7, PRM.COLD_REFILL_N]

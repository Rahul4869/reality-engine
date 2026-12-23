"""23 Dec 2026: no figure is made from several owners' channels (YouTube Developer Policies III.E.2: API data is added up only over channels of one owner; III.E.4.h: no new or derived
data or metrics). A hit of others is a film whose own public count passed a typed line; hits are watched and used one by one. What a single breakout teaches the writer stays. Offline."""
import datetime as dt, json, os, re

from whatifs import coldstart as COLD, core, craft as CR, demand as DM, enforce as EN, manage as MG, outlier_lab as OL, premise as PRM, shorts2 as SH, smallwatch as SW, topicroad as ROAD

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)


def vid(i, age_d, views, length=40): return {"video_id": f"v{i}", "title": f"What if your room {i}", "length_s": length, "published": core.iso(NOW - dt.timedelta(days=age_d)), "views": views}


def hit(i, views, age_d=2, **kw):
    core.store().append(SW.TAB, [dict({"id": f"SW{i}", "ts": core.iso(NOW), "ring": "small", "channel": "@y", "video_id": f"h{i}", "title": f"Your shadow walks away {i}", "length_s": 33, "age_d": age_d, "views": views,
                                       "published": core.iso(NOW - dt.timedelta(days=age_d))}, **kw)])


def test_a_big_channels_everyday_film_is_no_hit():
    """A bare line of 20,000 would file every film of a channel that always gets more: a hit also stands among the TOP_N most viewed of its channel's newest uploads - an order, as YouTube's own Popular tab shows it."""
    big = [vid(i, 1 + i * 0.25, 100_000 + i) for i in range(50)]; got = [h["video_id"] for h in SW.hits(big, NOW)]
    top = {v["video_id"] for v in sorted(big, key=lambda v: -v["views"])[:SW.TOP_N]}; assert SW.TOP_N == 15 and set(got) == top and "v0" not in got
    assert all("usual" not in h and "multiple" not in h for h in SW.hits(big, NOW))


def test_nothing_the_watch_files_is_worked_out_from_other_films(setting, monkeypatch):
    from whatifs import drift as DR
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", "UC" + "abcdefghijklmnopqrstuv"); monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda *a: None)
    monkeypatch.setattr(SW, "_read", lambda cid, now: [vid(1, 10, 100), vid(2, 12, 120), vid(3, 20, 80), vid(5, 2, 45_000)]); assert SW.run(NOW)["filed"] == 1
    w, d = core.store().rows(SW.TAB)[0], core.store().rows("Demand_Signals")[0]
    assert (w["usual"], w["multiple"], d["channel_median"], d["multiple"]) == ("", "", "", "") and float(w["views"]) == float(d["views"]) == 45_000


def test_a_row_of_before_is_read_by_its_count_alone(setting):
    setting("SMALL_WATCH_ON", "TRUE"); hit(1, 900, usual=10, multiple=90); hit(2, 25_000, usual=9_000, multiple=3); hit(3, 400_000, usual=99_000, multiple=4)
    assert [r["video_id"] for r in SW.recent(14, NOW)] == ["h3", "h2"] == [r["video_id"] for r in COLD.cold_hits(NOW)]
    assert SW.rising(NOW) == ["'Your shadow walks away 3' (400,000 views, 33 s)", "'Your shadow walks away 2' (25,000 views, 33 s)"]
    it = SW.scout_items(NOW)[0]; assert it["views"] in (400_000, "400000") and "x_median" not in it


def test_the_lab_still_watches_each_breakout_one_by_one_the_most_viewed_first(setting, monkeypatch):
    """What must not be lost: a single breakout is watched and its technique reaches the writer's cards."""
    from whatifs import governor as G, models as M, orchestra as OR
    setting("SMALL_WATCH_ON", "TRUE"); setting("OUTLIER_LAB_ON", "TRUE"); setting("OBS_LAB_ENDS_ON", "TRUE"); setting("OUTLIER_LAB_DAILY", "3"); monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(SW, "now_utc", lambda: NOW)
    hit(1, 900); hit(2, 25_000); hit(3, 400_000); monkeypatch.setattr(OR, "heavy_allowed", lambda **k: True); monkeypatch.setattr(G, "extras_allowed", lambda *a: (True, "")); filed = []
    monkeypatch.setattr(M, "ask_video", lambda s, p, url, sec: {"hook_device": "h", "why_it_works": "w"}); monkeypatch.setattr(CR, "intake_technique", lambda c, x: filed.append(c["video_id"]) or {"status": "trial"})
    assert OL.run() == ["h3", "h2"] == filed


def test_a_long_film_is_demand_from_its_own_count():
    a = {"video_id": "a", "title": "t1", "channel": "c", "views": str(CR.DEMAND_VIEWS), "published": "x"}; b = dict(a, video_id="b", views=str(CR.DEMAND_VIEWS - 1))
    assert CR.DEMAND_VIEWS == 1_000_000 and CR.file_demand([a, b]) == 1 and CR.file_demand([a, b]) == 0
    r = core.store().rows("Demand_Signals")[0]; assert (r["video_id"], r["views"], r["channel_median"], r["multiple"]) == ("a", "1000000", "", "") or (r["video_id"], float(r["views"]), r["channel_median"], r["multiple"]) == ("a", 1e6, "", "")
    assert not hasattr(CR, "channel_median") and not hasattr(CR, "outlier_rank")


def test_the_bench_is_shown_the_counts_and_a_premise_carries_its_films_own(setting):
    setting("OUTLIER_RANK_ON", "TRUE"); core.store().append("Demand_Signals", [{"ts": core.iso(NOW), "video_id": "s", "title": "small", "views": 30_000, "multiple": 90}, {"ts": core.iso(NOW), "video_id": "b", "title": "big", "views": 4_000_000, "multiple": 2}])
    t = PRM._demand_text(); assert t.index('"b"') < t.index('"s"') and "4000000" in t and "multiple" not in t and "median" not in t
    src = open(PRM.__file__, encoding="utf-8").read(); assert '"multiple"' not in src and '"channel_median"' not in src


def test_the_idea_gate_reads_the_films_count(setting):
    setting("IDEA_MIN_VIEWS", core.DEFAULTS["IDEA_MIN_VIEWS"][0]); assert "IDEA_MIN_MULTIPLE" not in core.DEFAULTS and core.S("IDEA_MIN_VIEWS", int) == SW.HIT_VIEWS == 20_000
    row = lambda **d: {"demand_json": json.dumps(d)}
    assert EN.premise_evidence(row(video_id="x", views=31_000)) == 31_000 and EN.premise_evidence(row(backed=True)) == 20_000 and EN.premise_evidence(row(video_id="x", multiple=40)) == 0
    core.store().append("Demand_Signals", [{"video_id": "x", "views": 55_000, "multiple": 40}]); assert EN.premise_evidence(row(video_id="x", multiple=40)) == 55_000      # a bench row of before: its film's own count


def test_a_premise_over_the_line_stays_backed_when_the_figures_go():
    old = core.iso(NOW - dt.timedelta(days=22)); core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": old, "status": "READY", "demand_json": json.dumps(d)} for i, d in enumerate(({"video_id": "x", "views": 31_000, "date": old}, {"video_id": "y", "views": 900, "date": old}))])
    SW.purge(core.store(), NOW); a, b = core.store().rows("Premise_Bench"); assert json.loads(a["demand_json"]) == {"backed": True} and not b["demand_json"]


def test_the_search_asks_whether_one_film_got_there():
    assert DM.score_views([DM.REACHED, 5, 5]) == 1.0 and DM.score_views([DM.REACHED - 1] * 9) == 0.0 and DM.score_views([]) == 0.0 and DM.REACHED == ROAD.BIG
    src = open(DM.__file__, encoding="utf-8").read(); assert "median(" not in src and "statistics." not in src


def test_the_writer_is_told_the_count_of_the_film_beside_his_topic():
    p = "What if the Moon left?"
    assert "has 2,400,000 views" in SH._company({"premise": p, "demand": {"video_id": "x", "views": 2_400_000}}, "SHX")
    assert "has 3,000,000 views" in SH._company({"premise": p, "near": {"id": "x", "title": "t", "views": 3e6}}, "SHX")      # the live hit the topic road found beside it
    assert "DEMAND" not in SH._company({"premise": p, "demand": {"video_id": "x", "multiple": 9}}, "SHX")


def test_the_weekly_scout_reads_each_watched_channels_three_most_viewed(setting, monkeypatch):
    class R:
        def __init__(self, j): self.j = j
        def json(self): return self.j
    views = [100, 900, 50, 700, 800, 60]
    def get(url, headers=None, params=None, timeout=0):
        if url.endswith("channels"): return R({"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "U"}}}]})
        if url.endswith("playlistItems"): return R({"items": [{"contentDetails": {"videoId": str(k)}} for k in range(6)]})
        return R({"items": [{"snippet": {"title": f"t{k}"}, "statistics": {"viewCount": str(v)}, "contentDetails": {"duration": "PT40S"}} for k, v in enumerate(views)]})
    setting("TREND_CHANNELS", "@a"); monkeypatch.setattr(MG.requests, "get", get); monkeypatch.setattr(MG, "gheaders", lambda: {})
    assert [(o["title"], o["views"]) for o in MG._outliers()] == [("t1", 900), ("t4", 800), ("t3", 700)] and all("x_median" not in o for o in MG._outliers())


def test_the_observatory_that_counts_over_channels_is_off_and_switched_off_once_on_his_sheet(setting):
    assert core.DEFAULTS["OBSERVATORY_ON"][0] == "FALSE" and not hasattr(MG, "observatory_on_move")
    st = core.store(); setting("OBSERVATORY_ON", "TRUE"); setting("OBS_OFF_DONE", ""); setting("OBS_WATCHLIST", "lane:UCobs01")
    assert MG.observatory_off_move(st) == ["OBSERVATORY_ON"] and core.S("OBSERVATORY_ON") == "FALSE" and core.S("OBS_WATCHLIST") == "lane:UCobs01" and "TRUE" in core.S("OBS_OFF_DONE")
    setting("OBSERVATORY_ON", "TRUE"); assert MG.observatory_off_move(st) == [] and core.S("OBSERVATORY_ON") == "TRUE"      # once: what is set by hand after it stays
    from whatifs import observatory as OBS
    setting("OBSERVATORY_ON", "FALSE"); assert OBS.due() is False


def test_no_live_line_divides_one_film_by_others():
    """The closed list of the ratio's old words: none is left in a live line (comments and the switched-off Observatory apart)."""
    root = os.path.dirname(core.__file__); bad = re.compile(r"channel_median\(|outlier_rank\(|x_median|times its channel's usual|x its channel|HIT_X\b|OUTLIER_MIN_MULTIPLE|S\(.IDEA_MIN_MULTIPLE")
    for f in ("smallwatch", "craft", "premise", "enforce", "demand", "manage", "shorts2", "touches", "owner_view", "contract", "outlier_lab", "coldstart", "topicroad", "owner_brief"):
        for n, l in enumerate(open(os.path.join(root, f + ".py"), encoding="utf-8"), 1): assert not bad.search(l.split("#")[0]) or "no code reads this cell any more" in l, (f, n, l[:120])

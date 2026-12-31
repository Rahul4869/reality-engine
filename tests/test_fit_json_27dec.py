"""27 Dec 2026: a record cut in its middle could not be read back (publicdoor's pass, mended there by fit). Every other stored JSON text cut by a slice at its writer is mended the same way, through core.fit_json, keeping the keys its reader needs - proved here through each writer and reader pair with a long, ordinary record."""
import datetime as dt
import json

from whatifs import core
from whatifs.core import fit_json


def test_fit_json_keeps_the_key_it_is_told_to_keep():
    ev = {"digest": "d" * 64, "big": "x" * 5000, "lst": [{"n": i} for i in range(200)]}
    s = fit_json(ev, 2000, ("digest",))
    assert len(s) <= 2000 and json.loads(s)["digest"] == "d" * 64


def test_the_cell_backstop_never_cuts_a_record_in_its_middle():
    rec = {"keep": "yes", "pad": "x" * 60000, "items": list(range(2000))}
    for cell in (core._cell(rec), core._cell(json.dumps(rec))):
        assert len(cell) <= 49000 and json.loads(cell)["keep"] == "yes"


def test_demand_json_long_evidence_still_reads_back(setting, monkeypatch):
    from whatifs import demand as DM
    setting("DEMAND_SCORE_ON", "TRUE")
    monkeypatch.setattr(DM, "_views_for", lambda q: [2000000])
    dj = {"comment_id": "c1", "video_id": "v1", "views": 123, "backed": True, "evidence": "x" * 4000}
    core.store().append("Premise_Bench", [{"bench_id": "BFIT1", "status": "READY", "headline": "A fit headline", "premise": "What if x", "combined": "5", "demand_json": json.dumps(dj)}])
    assert DM.run() == 1 and DM.run() == 0      # searched once: the kept search_score is still there to read on the second pass
    row = core.store().rows("Premise_Bench")[0]; got = json.loads(row["demand_json"])
    assert len(row["demand_json"]) <= 1500 and got["search_score"] == 1.0 and got["comment_id"] == "c1" and got["video_id"] == "v1" and got["views"] == 123 and got["backed"] is True and got["search_at"]


def test_next_premise_long_headline_still_teases(setting):
    from whatifs import room as ROOM
    setting("NEXT_TEASE_ON", "TRUE")
    premise = "What if the moon reflected every harbour light on earth at once, in one bright night?"
    rec = {"premise": premise, "headline": "The mirror moon above the harbours " + "and each lit quay answering back " * 12, "family": "F09_space_visitors", "ptype": "whatif", "set_at": core.iso()}
    core.set_setting("NEXT_PREMISE", fit_json(rec, 600, ("premise", "headline", "family", "ptype", "set_at")))      # the writer's own call in episode._finish
    assert len(core.S("NEXT_PREMISE")) <= 600 and json.loads(core.S("NEXT_PREMISE"))["premise"] == premise
    pitch = ROOM.teased_pitch({"banned": [], "recent": []}, [])
    assert pitch and pitch["premise"] == premise and pitch["family"] == "F09_space_visitors"


def test_shots_json_long_film_still_reads_back():
    shots = [{"t": float(i), "type": "still"} for i in range(3000)]
    s = fit_json(shots, 20000)      # the writer's own call in episode._finish; the reader is manage's retention map (json.loads or [])
    got = json.loads(s)
    assert len(s) <= 20000 and len(got) > 300 and got[0] == {"t": 0.0, "type": "still"} and got[-1]["type"] == "still"


def test_plan_json_long_plan_still_reads_back():
    from whatifs import show as SHOW
    plan = {"charge": "Did the moon cause the tides?", "intensity": 3,
            "verdict": {"winner": "vale", "style": "clear ruling", "detail": "the tide tables decide it"},
            "jury_prompts": [{"kind": "prediction", "text": "Will the tide turn at dawn?"}],
            "exhibits": [{"id": "A", "kind": "DATA", "what": "tide records", "source": "NOAA 2023", "objection": "the wind did it"}],
            "demand_evidence": {"big": "x" * 25000}, "meter_swings": [{"after": "A", "side": "vale", "n": 2}] * 60}
    SHOW.log_plan("EPFIT1", plan, [])
    row = core.store().rows("Show_Log")[-1]; s = row["plan_json"]; got = json.loads(s)
    assert len(s) <= 20000 and got["verdict"]["style"] == "clear ruling" and got["charge"] == plan["charge"] and got["exhibits"][0]["kind"] == "DATA"
    assert SHOW.recent_styles(3, [row]) == ["clear ruling"] and SHOW.recent_prompts(6, [row]) == ["Will the tide turn at dawn?"]


def test_results_digest_long_json_still_reads_back(setting):
    from whatifs.org import learning as LRN
    setting("RESULTS_DIGEST_CHARS", "800"); setting("RESULTS_DIGEST_N", "300")
    now = core.now_utc()
    core.store().append("Specials", [{"ts": core.iso(now - dt.timedelta(days=i)), "id": f"SHFIT{i}", "kind": "short", "premise": f"topic {i}", "title": f"Title {i}", "yt_id": f"yt{i}", "script": f"First spoken line {i} " + "word " * 30 + "\nsecond line"} for i in range(250)])
    core.store().append("Analytics", [{"episode_id": "SHFIT0", "yt_id": "yt0", "views": "1000", "engaged_views": "900", "avg_view_pct": "80", "subs": "10"},
                                      {"episode_id": "SHFIT1", "yt_id": "yt1", "views": "1000", "engaged_views": "100", "avg_view_pct": "40", "subs": "1"}])
    LRN.results_refresh(core.store(), now)
    row = core.store().rows("Results_Digest")[-1]; data = LRN.results_data(core.store())
    assert len(row["json"]) <= 45000 and data and data["measured"] == 2 and len(data["videos"]) > 100 and data["best"].get("short") and "read" in data


def test_candidate_how_and_sources_long_still_read_back(setting):
    from whatifs.org import council as COUNCIL
    from whatifs.org import strategy as STR
    src = [{"url": f"https://example.com/source-{i}-with-a-long-path", "date": "2026-12-01"} for i in range(30)]
    c = {"kind": "machine", "title": "A fitted trial", "sources": src, "filed_by": "test",
         "how": {"lever_class": "Z", "target": "SOME_CELL", "value": "5", "metric": "shorts_engaged_first_days", "owner": "up", "what": "a short what", "count": {"a": 3, "n": 5}, "detail": "x" * 5000},
         "policy": {"url": "https://support.google.com/youtube/answer/123", "date": "2026-12-01", "sentence": "This policy sentence is certainly long enough to pass the reading."}}
    row = STR.file(c, core.now_utc(), core.store())
    assert len(row["how"]) <= 2000 and len(row["sources"]) <= 1000
    how = STR._js(row["how"], {})
    assert how["lever_class"] == "Z" and how["target"] == "SOME_CELL" and how["value"] == "5" and how["count"] == {"a": 3, "n": 5}      # parked: nothing in the pipeline can execute it yet, so the Council reads its sources back
    sources = json.loads(row["sources"])
    assert sources and all(x.get("url") and x.get("date") for x in sources)
    parked = COUNCIL._parked(core.store(), core.now_utc())
    assert parked and parked[0]["evidence"] and parked[0]["evidence"][0]["url"] == src[0]["url"]


def test_trend_detail_long_patterns_still_read_back(setting, monkeypatch):
    from whatifs import manage as MG
    from whatifs import notdone as ND
    from whatifs import drift as DR
    from whatifs import models as MD
    from whatifs import playbook as PB
    setting("SMALL_WATCH_ON", "FALSE")
    monkeypatch.setattr(MG, "discover_models", lambda: {})
    monkeypatch.setattr(DR, "run", lambda *a, **k: None)
    monkeypatch.setattr(MD, "learn_paused", lambda *a, **k: False)
    monkeypatch.setattr(PB, "ensure_seed", lambda *a, **k: None)
    monkeypatch.setattr(PB, "research", lambda *a, **k: None)
    rep = {"exploding": [{"title": "Some hit", "channel": "chan", "patterns": {"hook": "on-camera presenter opens looking straight at the camera " + "and explains the wonder " * 40, "sound": "soft music bed " + "tone " * 120}}], "rules_for_room": [], "rising_angles": [], "platform_changes": []}
    monkeypatch.setattr(MG, "ask", lambda *a, **k: rep)
    MG.trend_scout()
    row = next(r for r in core.store().rows("Trend_Brief") if r.get("kind") == "exploding")
    assert len(row["detail"]) <= 900 and json.loads(row["detail"])["hook"].startswith("on-camera presenter")
    tech = ND._tech("Trend_Brief", row)
    assert tech.startswith("on-camera presenter") and ND.mark(tech)[0] == ND.NEEDS


def test_cost_summary_long_json_still_reads_back(setting):
    from whatifs import costguard as CG
    from whatifs.org import finance as FIN
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "EPFIT9", "item": "hero_clip", "provider": "fal", "units": 5, "inr": 0},
                                     {"ts": core.iso(), "episode_id": "EPFIT9", "item": "mystery_item_x", "provider": "fal", "units": 2, "inr": 0}])
    L = [{"item": "hero_clip", "stage": "visuals", "n": 1, "inr": 10.0}] + [{"item": f"still_{i}", "stage": "visuals", "n": 1, "inr": 1.0} for i in range(120)]
    out = CG.reconcile("EPFIT9", L, "long")
    row = next(r for r in core.store().rows("Cost_Log") if r.get("item") == "cost_lines_summary")
    kind, d = FIN._summary(row)
    assert out and len(row["role"]) <= 900 and kind == "long" and d is not None and d["unlisted"] == ["mystery_item_x"] and any("hero_clip" in x for x in d["over"])

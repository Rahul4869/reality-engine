"""III.E.4, the rest (part 2): every other field that came from the YouTube Data API is emptied at 21 days; our words, verdicts and seen marks stay."""
import csv
import datetime as dt
import io
import json
import os
import zipfile

from whatifs import caretaker as CT, core, demand as DM, enforce as EN, notdone as ND, outlier_lab as OL, research as RS, smallwatch as SW
from whatifs.org import council as COUNCIL

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
VID = "abcdefghij1"
URL = "https://www.youtube.com/watch?v=" + VID
OLD = core.iso(NOW - dt.timedelta(days=22))
YOUNG = core.iso(NOW - dt.timedelta(days=20))


def put(tab, *rows):
    core.store().append(tab, list(rows))


def rows(tab):
    return core.store().rows(tab)


def purge():
    SW.purge(core.store(), NOW)


def test_technique_rows_keep_our_words_and_lose_the_videos(setting):
    base = {"video_id": VID, "title": "their title", "channel": "@them", "views": 900, "source_url": URL, "hook_device": "our hook", "evidence": "a paraphrased comment", "value_case": "our verdict"}
    put("Technique_Library", dict(base, ts=OLD), dict(base, ts=YOUNG), dict(base, ts=OLD, channel="owner", video_id="TC001", source_url="owner upload"))
    purge()
    a, b, c = rows("Technique_Library")
    assert [a[k] for k in ("title", "channel", "views", "source_url", "evidence")] == [""] * 5 and a["video_id"] == SW.id_mark(VID), a
    assert a["hook_device"] == "our hook" and a["value_case"] == "our verdict" and b["title"] == "their title" and c["video_id"] == "TC001" and c["title"] == "their title"


def test_an_outlier_already_watched_is_not_watched_or_paid_for_again(setting, monkeypatch):
    put("Outlier_Lab", {"ts": OLD, "video_id": VID, "title": "their title", "status": "trial"})
    purge()
    r = rows("Outlier_Lab")[0]
    assert r["title"] == "" and r["video_id"] == SW.id_mark(VID) and VID not in json.dumps(r) and r["status"] == "trial"
    setting("OUTLIER_LAB_ON", "TRUE"); setting("OBS_LAB_ENDS_ON", "FALSE")
    from whatifs import orchestra as OR
    monkeypatch.setattr(OR, "heavy_allowed", lambda **k: True)
    monkeypatch.setattr(OL, "_search", lambda: [{"id": VID, "title": "their title"}, {"id": "newvideo001", "title": "another"}])
    from whatifs import governor as G, models as M
    monkeypatch.setattr(G, "extras_allowed", lambda *a: (True, ""))
    watched = []
    monkeypatch.setattr(M, "ask_video", lambda s, p, url, sec: watched.append(url) or {})
    assert OL.run() == ["newvideo001"] and watched == ["https://www.youtube.com/watch?v=newvideo001"]      # the new one is watched, the seen one never


def test_the_trend_brief_loses_the_other_video_and_channel_and_a_told_line_stamps_its_own_row():
    put("Trend_Brief", {"week": "2026-W47", "kind": "exploding", "item": "their title", "detail": '{"hook": "one"}', "source": "@them"},
        {"week": "2026-W47", "kind": "exploding", "item": "their second", "detail": '{"hook": "two"}', "source": "@other"},
        {"week": "2026-W47", "kind": "rule", "item": "our rule", "detail": "", "source": "trend scout"},
        {"week": "2026-W51", "kind": "exploding", "item": "new", "detail": "{}", "source": "@them"})
    purge()
    a, b, c, d = rows("Trend_Brief")
    assert (a["item"], a["source"], b["item"]) == ("", "", "") and a["detail"] == '{"hook": "one"}' and c["item"] == "our rule" and d["item"] == "new"
    assert ND._key("Trend_Brief", a) != ND._key("Trend_Brief", b)


def test_research_brief_signals_lose_youtube_figures_and_keep_ours():
    put("Research_Brief", {"kind": "signal", "ref": "S1", "item": "their title", "detail": "youtube_search | what if | 900 views | published 2026-11-01", "source_url": URL, "observed_at": OLD},
        {"kind": "signal", "ref": "S2", "item": "a question", "detail": "qa_question | physics | 9 views | published x", "source_url": "https://physics.stackexchange.com/q/1", "observed_at": OLD},
        {"kind": "candidate", "ref": "C1", "item": "our premise", "detail": json.dumps({"signals": "S1: 900 views", "need": "our need"}), "source_url": URL, "observed_at": OLD})
    purge()
    a, b, c = rows("Research_Brief")
    assert (a["item"], a["source_url"], a["detail"]) == ("", "", "youtube_search | what if") and b["item"] == "a question" and b["source_url"].startswith("https://physics")
    assert c["item"] == "our premise" and c["source_url"] == "" and json.loads(c["detail"]) == {"signals": "", "need": "our need"}
    text = RS.text_for_room(rows("Research_Brief"))
    assert "[S1]" not in text and "a question" in text


def test_a_bench_premise_keeps_its_verdict_passes_the_idea_gate_and_is_not_searched_again(setting, monkeypatch):
    setting("IDEA_MIN_VIEWS", "20000"); setting("DEMAND_WEIGHT", "1"); setting("DEMAND_SCORE_ON", "TRUE")
    dj = {"video_id": VID, "multiple": 9, "channel_median": 100, "date": OLD, "search_score": 0.5, "search_q": "our headline", "search_at": OLD}
    put("Premise_Bench", {"bench_id": "B1", "added": OLD, "status": "READY", "headline": "our headline", "combined": "8.5", "demand_json": json.dumps(dj)},
        {"bench_id": "B2", "added": OLD, "status": "READY", "headline": "weak", "combined": "7", "demand_json": json.dumps({"video_id": VID, "multiple": 2})})
    purge()
    a, b = rows("Premise_Bench")
    assert json.loads(a["demand_json"]) == {"search_q": "our headline", "search_at": OLD, "backed": True} and float(a["combined"]) == 8.0, a
    assert EN.premise_evidence(a) == 20000.0 and EN.premise_evidence(b) == 0.0
    monkeypatch.setattr(DM, "_views_for", lambda q: (_ for _ in ()).throw(AssertionError(f"searched again: {q}")) if q == "our headline" else [])
    DM.run()


def test_agenda_candidates_memos_and_playbook_lose_the_address_id_and_title():
    q = f"The video 'their title' (YouTube id {VID}) far outperformed its channel this fortnight. Which technique would work?"
    put("Research_Agenda", {"id": "R1", "ts": OLD, "source": "outlier", "ref": VID, "question": q})
    put("Candidates", {"id": "CAN-1", "ts": OLD, "filed_by": "observatory", "title": "Observatory: a trait", "how": json.dumps({"value": {"source_url": URL}}),
                       "sources": json.dumps([{"url": URL, "date": "2026-11-01"}])})
    put("Memos", {"id": "M1", "created": OLD, "subject": q[:60], "body": json.dumps({"question": q, "gap": {"source": "outlier", "ref": VID}}),
                  "evidence": json.dumps([{"source": "a counted hit", "url": URL, "date": "2026-11-01"}])})
    put("Playbook", {"rule_id": "P1", "added": OLD, "rule": "our rule", "source": URL})
    put("Owner_Briefs", {"ts": OLD, "id": "OB1", "premise": "his idea", "demand": "0.61"})
    purge()
    a = rows("Research_Agenda")[0]
    assert a["ref"] == SW.id_mark(VID) and "their title" not in a["question"] and "Which technique would work?" in a["question"]
    for tab in ("Research_Agenda", "Candidates", "Memos", "Playbook"):
        text = json.dumps(rows(tab))
        assert VID not in text and "their title" not in text, (tab, text)
    m = rows("Memos")[0]; assert json.loads(m["body"])["gap"]["ref"] == SW.id_mark(VID) and json.loads(m["evidence"])[0]["url"].startswith("https://")
    c = rows("Candidates")[0]; assert json.loads(c["sources"])[0]["url"].startswith("https://") and json.loads(c["how"])["value"]["source_url"].startswith("https://")
    assert rows("Owner_Briefs")[0]["demand"] == "" and rows("Owner_Briefs")[0]["premise"] == "his idea" and rows("Playbook")[0]["rule"] == "our rule"


def test_the_handle_ids_from_the_api_are_fetched_again_within_three_weeks(setting):
    setting("SMALL_WATCH_IDS", "")
    SW.resolve([("small", "@abc")])
    day = SW._cache()["_at"]
    SW.purge(core.store(), dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=5)); assert "@abc" in SW._cache()
    SW.purge(core.store(), dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc) + dt.timedelta(days=22)); assert core.S("SMALL_WATCH_IDS") == ""
    setting("SMALL_WATCH_IDS", "@old=UCx"); SW.purge(core.store(), NOW); assert core.S("SMALL_WATCH_IDS") == ""


def test_the_palace_title_of_a_researched_fact_never_holds_the_other_videos_title():
    q = f"The video 'their title' (YouTube id {VID}) far outperformed its channel this fortnight. Which technique?"
    rm = {"id": "M1", "created": "2026-12-01T00:00:00Z", "links": {}, "evidence": [], "body": {"question": q, "findings": ["f"], "target_depts": ["D4"], "kind": "technique"}}
    item = COUNCIL._fact_item(rm, {"id": "M2"}, NOW)
    assert "their title" not in item["title"] and VID not in item["title"]


def test_a_new_zip_holds_no_address_in_candidates_memos_playbook_or_the_demand_score(tmp_path, monkeypatch):
    monkeypatch.setenv("WI_WORK", str(tmp_path))
    put("Candidates", {"id": "CAN-1", "ts": YOUNG, "filed_by": "observatory", "sources": json.dumps([{"url": URL, "date": "d"}])})
    put("Memos", {"id": "M1", "created": YOUNG, "evidence": json.dumps([{"source": "a counted hit", "url": URL}])})
    put("Playbook", {"rule_id": "P1", "added": YOUNG, "source": URL})
    put("Owner_Briefs", {"ts": YOUNG, "id": "OB1", "demand": "0.61"})
    z = zipfile.ZipFile(os.path.join(str(tmp_path), CT.backup(NOW)))
    for tab in ("Candidates", "Memos", "Playbook"):
        assert VID not in z.read(f"{tab}.csv").decode("utf-8"), tab
    assert list(csv.DictReader(io.StringIO(z.read("Owner_Briefs.csv").decode("utf-8"))))[0]["demand"] == ""
    assert VID in rows("Candidates")[0]["sources"]                                       # the Sheet itself keeps it until it is 21 days old

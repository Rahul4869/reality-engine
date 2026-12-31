"""III.E.4, part 3: the research brief's Drive copy (kept for good) holds nothing from the YouTube API, and an open brief's demand score goes at 21 days."""
import datetime as dt
import json

from whatifs import core, publish as PUB, research as RS, smallwatch as SW

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)


def brief():
    yt = {"id": "S1", "kind": "youtube_search", "query": "what if", "title": "their title", "url": "https://www.youtube.com/watch?v=abcdefghij1", "observed_at": "2026-12-19T06:00:00Z",
          "published": "2026-12-01", "metrics": {"views": 987654, "window_days": 10}}
    qa = {"id": "S2", "kind": "qa_question", "query": "physics", "title": "why is the sky dark", "url": "https://physics.stackexchange.com/q/1", "observed_at": "2026-12-19T06:00:00Z",
          "published": "", "metrics": {"views": 12, "score": 3, "answers": 1}}
    seen = [{"id": s["id"], "source": s["kind"], "title": s["title"], "url": s["url"], "observed_at": s["observed_at"], "signal": RS._metric_text(s), "query": s["query"]} for s in (yt, qa)]
    return {"brief_id": "RB1", "date": "2026-12-19", "created": "2026-12-19T06:00:00Z", "completeness": "complete", "notes": [], "sources": [], "signals": [yt, qa],
            "candidates": [{"rank": 1, "premise": "our premise", "evidence_strength": "direct", "supported_claims": [], "claims_removed": [], "note": "", "observed": seen,
                            "ai_interpretation": {"audience_need": "our need", "click_emotion": "awe", "channel_fit": "good"}}]}


def test_the_drive_copy_of_the_research_brief_holds_nothing_of_youtube(tmp_path, monkeypatch, setting):
    setting("REVIEW_TO_DRIVE", "TRUE"); sent = {}
    monkeypatch.setattr(RS, "FAKE", False)
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, **k: sent.update({name: open(path, encoding="utf-8").read()}) or ("id", "url"))
    RS.save_brief(brief(), out_dir=str(tmp_path))
    text = sent["research_2026-12-19.md"]
    for theirs in ("their title", "abcdefghij1", "987,654", "987654"):
        assert theirs not in text, theirs
    for ours in ("our premise", "our need", "why is the sky dark", "physics.stackexchange.com", "[S1] (youtube_search) what if"):
        assert ours in text, ours
    assert "their title" in (tmp_path / "research_2026-12-19.md").read_text(encoding="utf-8")      # the run's own working file is as before
    assert any(r["item"] == "their title" for r in core.store().rows("Research_Brief"))            # and the Sheet row, until it is 21 days old


def test_the_open_briefs_demand_score_goes_at_three_weeks(setting):
    def state(days): setting("WA_BRIEF", json.dumps({"active": True, "idea": "his idea", "demand": 0.6, "demand_for": "his idea", "started": core.iso(NOW - dt.timedelta(days=days))}))
    state(20); SW.purge(core.store(), NOW); assert json.loads(core.S("WA_BRIEF"))["demand"] == 0.6
    state(22); SW.purge(core.store(), NOW)
    s = json.loads(core.S("WA_BRIEF")); assert "demand" not in s and "demand_for" not in s and s["idea"] == "his idea"

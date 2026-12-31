"""UPDATE 1 U1 + U3 + U4 (13 Dec 2026): the weekly scout's model really sees the measured outliers, the small channels' hits, the science chart and
Trends, each its share of the 40 items; its search words, the technique study's and the lab's are cells with the niche's own words; the lab watches
the small channels' hits as an extra that yields first."""
import json

from whatifs import core, craft as CR, manage as M, outlier_lab as OL


def test_each_source_gets_its_share_of_the_40_items_and_none_falls_past_the_cut():
    found = [{"q": i} for i in range(40)]; outl = [{"o": i} for i in range(8)]; small = [{"s": i} for i in range(15)]; chart = [{"c": i} for i in range(15)]; gtr = [{"g": 1}]
    api = M._scout_items([outl, small, chart, gtr, found])
    assert len(api) == 40 and api[:5] == [outl[0], small[0], chart[0], gtr[0], found[0]]
    assert all(o in api for o in outl) and sum(1 for x in api if "s" in x) >= 10 and sum(1 for x in api if "c" in x) >= 10 and gtr[0] in api
    assert M._scout_items([[], [1, 2]]) == [1, 2]


class _R:
    def __init__(self, j=None, text=""): self._j = j or {}; self.text = text
    def json(self): return self._j


import pytest

@pytest.mark.parametrize("stories", ["FALSE", "TRUE"])
def test_the_weekly_scout_sends_every_source_to_its_model_and_searches_the_niches_words(setting, monkeypatch, stories):
    """While every Short is a story the science chart is neither read nor paid for (help desk 4, 25 Dec 2026); the rest of the watch stays."""
    setting("STORY_ON", stories); setting("SMALL_WATCH_ON", "TRUE"); setting("SCOUT_QUERIES", "what if you|what if earth")
    qs, prompts = [], []
    def get(url, headers=None, params=None, timeout=None):
        params = params or {}
        if url.endswith("/search"): qs.append(params.get("q")); return _R({"items": [{"id": {"videoId": f"v{i}"}} for i in range(10)]})
        if url.endswith("/videos") and params.get("chart"):
            return _R({"items": [{"snippet": {"title": f"chart {i}", "channelTitle": "c"}, "statistics": {"viewCount": "9"}} for i in range(15)]})
        if url.endswith("/videos"):
            return _R({"items": [{"snippet": {"title": f"found {i}", "channelTitle": "c"}, "statistics": {"viewCount": "9"}, "contentDetails": {"duration": "PT40S"}} for i in range(10)]})
        return _R(text="<title>x</title>" + "".join(f"<title>trend {i}</title>" for i in range(20)))
    from whatifs import drift as DR, smallwatch as SW, playbook as PB
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M.requests, "get", get); monkeypatch.setattr(M, "gheaders", lambda: {})
    monkeypatch.setattr(M, "discover_models", lambda: {}); monkeypatch.setattr(DR, "run", lambda *a, **k: None)
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda *a, **k: None); monkeypatch.setattr(DR, "yt_seen", lambda *a, **k: None)
    monkeypatch.setattr(M, "_outliers", lambda: [{"title": f"outlier {i}", "views": 4} for i in range(8)])
    monkeypatch.setattr(SW, "scout_items", lambda now=None, n=15: [{"small_channel_hit": True, "title": f"small {i}"} for i in range(6)])
    monkeypatch.setattr(CR, "research_techniques", lambda: 0); monkeypatch.setattr(PB, "ensure_seed", lambda *a, **k: None); monkeypatch.setattr(PB, "research", lambda *a, **k: None)
    monkeypatch.setattr(M, "ask", lambda role, prompt, *a, **k: prompts.append(prompt) or {})
    M.trend_scout()
    assert qs == ["what if you", "what if earth"], qs
    t = prompts[0]
    for w in ("outlier 7", "small 5", "trend 3", "found 0"): assert w in t, w
    assert ("chart 0" in t) is (stories == "FALSE")


def test_the_search_words_ship_as_cells_with_the_niches_own_words():
    assert core.DEFAULTS["SCOUT_QUERIES"][0] == "what if you|what if your|what if you could|what if you woke up|what if you were the only|what if you had"      # 26 Dec 2026: long stories
    assert core.DEFAULTS["TECHNIQUE_QUERY"][0] == "what if you" and core.DEFAULTS["OUTLIER_LAB_QUERY"][0] == "what if you"


def test_the_technique_study_searches_its_cell(setting, monkeypatch):
    setting("TECHNIQUE_QUERY", "what if your")
    seen = []
    from whatifs import drift as DR
    monkeypatch.setattr(CR, "FAKE", False); monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda *a, **k: None)
    monkeypatch.setattr(CR, "_yt", lambda path, params: seen.append((path, params.get("q"))) or {"items": []})
    CR.fetch_videos(2)
    assert [q for p, q in seen if p == "search"] == ["what if your", "what if your"], seen


def test_the_lab_watches_the_small_channels_hits_as_an_extra_that_yields_first(setting, monkeypatch):
    setting("OBS_LAB_ENDS_ON", "TRUE"); setting("SMALL_WATCH_ON", "TRUE"); setting("OUTLIER_LAB_ON", "TRUE"); setting("ORCHESTRA_RELEASE_GUARD_H", "0")
    from whatifs import smallwatch as SW, governor as G, models as MD
    monkeypatch.setattr(SW, "recent", lambda days=7, now=None: [{"video_id": "h1", "title": "Your bath boils"}, {"video_id": "h2", "title": "Your sky froze"}])
    asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind="extra", ref=None: (asked.append((round(est, 2), kind)) or len(asked) < 2, "the month's production first"))
    monkeypatch.setattr(MD, "ask_video", lambda *a, **k: None)
    done = OL.run()
    assert done == ["h1"] and asked == [(2.3, "outlier"), (2.3, "outlier")], (done, asked)      # Rs 2.3 a watched minute; the second yields
    setting("SMALL_WATCH_ON", "FALSE"); assert OL.run() == []


def test_the_lab_as_built_still_searches_with_the_wide_search_ended_off(setting, monkeypatch):
    setting("OBS_LAB_ENDS_ON", "FALSE"); setting("ORCHESTRA_RELEASE_GUARD_H", "0")
    from whatifs import models as MD
    monkeypatch.setattr(MD, "ask_video", lambda *a, **k: None)
    assert OL.run() == ["FAKEvid1"]


def test_the_month_table_cells_are_unchanged_by_the_lab(setting):
    assert core.DEFAULTS["GROWTH_ALLOWANCE_INR"][0] == "700" and core.DEFAULTS["OBSERVATORY_ON"][0] == "FALSE"      # 23 Dec 2026: the Observatory ships off (tests/test_viewers_23dec.py)
    assert json.loads(json.dumps(OL.watch_inr())) == 2.3

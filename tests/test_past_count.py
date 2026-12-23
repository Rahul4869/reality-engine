"""tools/past_count.py: how much of an old account's lifetime views belongs to films that are no longer there. Read only; a channel is a number in the log."""
import datetime as dt, importlib.util, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 12, 23, 16, 0, tzinfo=dt.timezone.utc)

def load():
    s = importlib.util.spec_from_file_location("past_count", os.path.join(HERE, "tools", "past_count.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def web(chan):
    """chan: {name: (opened, lifetime views, [(day, views, seconds)])}; "mine" = our own."""
    def get(what, **q):
        if what == "channels":
            h = "mine" if q.get("mine") else q["forHandle"].lstrip("@")
            if h not in chan: return {"items": []}
            return {"items": [{"id": "UC" + h, "snippet": {"publishedAt": chan[h][0] + "T00:00:00Z", "title": h}, "statistics": {"viewCount": str(chan[h][1]), "videoCount": str(len(chan[h][2]))}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + h}}}]}
        if what == "playlistItems":
            h = q["playlistId"][2:]; a = int(q.get("pageToken") or 0); n = len(chan[h][2]); out = {"items": [{"contentDetails": {"videoId": f"{h}.{i}", "videoPublishedAt": chan[h][2][i][0] + "T00:00:00Z"}} for i in range(a, min(n, a + 50))]}
            if a + 50 < n: out["nextPageToken"] = str(a + 50)
            return out
        out = []
        for x in q["id"].split(","):
            h, i = x.rsplit(".", 1); d, v, s = chan[h][2][int(i)]; out.append({"id": x, "snippet": {"categoryId": "27", "publishedAt": d + "T00:00:00Z", "title": "SECRET TITLE"}, "contentDetails": {"duration": f"PT{s}S"}, "statistics": {"viewCount": str(v)}})
        return {"items": out}
    return get

def test_the_views_of_films_that_are_gone_are_the_difference():
    r = load().count(["", "@old"], web({"mine": ("2014-02-02", 2630, [("2026-11-09", 291, 20)]), "old": ("2016-05-01", 50_000, [("2019-01-01", 4000, 400), ("2026-12-01", 1000, 30)])}), NOW)
    a, b = r["rows"]; assert a["gone"] == 2339 and b["gone"] == 45_000 and b["opened"] == "2016-05" and b["oldest"] == "2019-01"

def test_what_was_up_before_the_present_series_is_part_of_the_past():
    films = [("2019-01-01", 4000, 400), ("2019-02-01", 500, 400)] + [(f"2026-12-{d:02d}", 1000, 30) for d in range(1, 11)]
    b = load().count(["@old"], web({"old": ("2016-05-01", 20_000, films)}), NOW)["rows"][0]
    assert b["before"] == 4500 and b["start"] == "2026-12" and b["films"] == 10 and b["pass"] == 10      # a break of 180 days or more: the present series starts after the last one

def test_all_pages_are_read_and_a_missing_channel_stops_nothing():
    films = [("2026-12-01", 10, 30)] * 120; r = load().count(["@none", "@many"], web({"many": ("2020-01-01", 1200, films)}), NOW)
    assert r["rows"][0] is None and r["rows"][1]["listed"] == 1200 and r["units"] == 1 + 1 + 3 + 3

def test_it_stops_at_its_own_limit():
    r = load().count(["@a", "@a"], web({"a": ("2020-01-01", 10, [("2026-12-01", 10, 30)])}), NOW, limit=4); assert r["stopped"] and len(r["rows"]) == 1

def test_the_log_holds_no_name_no_title_and_no_exact_number():
    M = load(); t = M.report(M.count(["", "@old"], web({"mine": ("2014-02-02", 2630, []), "old": ("2016-05-01", 51_234, [("2019-01-01", 4321, 400)])}), NOW))
    for x in ("old ", "@", "SECRET", "UC", "51,234", "51234", "4321", "4,321"): assert x not in t.replace("oldest", ""), x
    assert "51,000" in t and "2016-05" in t

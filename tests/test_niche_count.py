"""tools/niche_count.py: how many Shorts of small channels pass YouTube's first test, early December beside 19-23 December. Read only, counts only."""
import datetime as dt, importlib.util, os
import pytest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOW = dt.datetime(2026, 12, 25, 12, 0, tzinfo=dt.timezone.utc)

def load():
    s = importlib.util.spec_from_file_location("niche_count", os.path.join(HERE, "tools", "niche_count.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

class YouTube:
    """The three calls the count makes. films: {channel: [(day of December, views, seconds)]}."""
    def __init__(self, films, subs, gone=()): self.films, self.subs, self.gone, self.calls = films, subs, set(gone), []
    def __call__(self, what, **q):
        self.calls.append((what, q))
        if what == "channels":
            h = q["forHandle"].lstrip("@")
            if h in self.gone: return {"items": []}
            return {"items": [{"id": "UC" + h, "statistics": {"subscriberCount": str(self.subs[h])}, "contentDetails": {"relatedPlaylists": {"uploads": "UU" + h}}}]}
        if what == "playlistItems":
            h = q["playlistId"][2:]; rows = sorted(enumerate(self.films[h]), key=lambda r: -r[1][0]); a = int(q.get("pageToken") or 0); page = rows[a:a + 50]
            out = {"items": [{"contentDetails": {"videoId": f"{h}.{i}", "videoPublishedAt": f"2026-12-{f[0]:02d}T10:00:00Z" if f[0] > 0 else "2026-11-20T10:00:00Z"}} for i, f in page]}
            if a + 50 < len(rows): out["nextPageToken"] = str(a + 50)
            return out
        out = []
        for x in q["id"].split(","):
            h, i = x.rsplit(".", 1); d, v, s = self.films[h][int(i)]
            out.append({"id": x, "contentDetails": {"duration": f"PT{s}S"}, "statistics": {} if v is None else {"viewCount": str(v)}})
        return {"items": out}

def test_the_two_windows_are_counted_apart():
    m = load(); yt = YouTube({"a": [(2, 1500, 30), (12, 10, 30), (15, 5000, 30), (20, 899, 30), (23, 900, 30), (24, 9000, 30)]}, {"a": 500})
    r = m.count([("@a", None)], yt, NOW)
    assert (r["all"]["A"]["n"], r["all"]["A"]["pass"]) == (2, 1) and (r["all"]["B"]["n"], r["all"]["B"]["pass"]) == (2, 1)      # 23 Dec 10:00 is 50 hours old at 25 Dec 12:00; 15 and 24 Dec stand in no window

def test_a_film_of_the_23rd_counts_once_it_is_two_days_old():
    m = load(); yt = YouTube({"a": [(23, 900, 30)]}, {"a": 500})
    assert m.count([("@a", None)], yt, NOW)["all"]["B"] == {"n": 1, "pass": 1, "none": 0}
    assert m.count([("@a", None)], yt, NOW - dt.timedelta(hours=3))["all"]["B"]["n"] == 0

def test_a_big_channel_is_left_out_and_the_lists_own_number_decides_the_size():
    m = load(); yt = YouTube({"big": [(2, 5000, 30)], "grew": [(2, 5000, 30)], "tiny": [(2, 3, 30)]}, {"big": 50_000, "grew": 90_000, "tiny": 40})
    r = m.count([("@big", None), ("@grew", 80.0), ("@tiny", None)], yt, NOW)
    assert r["all"]["A"] == {"n": 2, "pass": 1, "none": 1} and r["under100"]["A"] == {"n": 2, "pass": 1, "none": 1}      # grew had 80 subscribers before its hit: never judged by what came of it

def test_a_long_video_and_a_film_without_a_number_are_not_counted():
    m = load(); yt = YouTube({"a": [(2, 5000, 600), (3, None, 30), (4, 950, 30)]}, {"a": 500}); r = m.count([("@a", None)], yt, NOW)
    assert r["all"]["A"] == {"n": 1, "pass": 1, "none": 0} and r["unsaid"] == 1

def test_more_than_fifty_uploads_are_read_back_to_the_first_of_december_and_no_further():
    m = load(); yt = YouTube({"a": [(1 + i % 23, 1000, 30) for i in range(120)] + [(0, 1000, 30)] * 200}, {"a": 500}); r = m.count([("@a", None)], yt, NOW)
    assert r["all"]["A"]["n"] == sum(1 for i in range(120) if 1 <= 1 + i % 23 <= 12) and sum(1 for c in yt.calls if c[0] == "playlistItems") == 3

def test_a_channel_that_is_gone_is_told_and_stops_nothing():
    m = load(); yt = YouTube({"a": [(2, 5000, 30)]}, {"a": 500}, gone=["b"]); r = m.count([("@b", None), ("@a", None)], yt, NOW)
    assert r["gone"] == 1 and r["read"] == 1 and r["all"]["A"]["n"] == 1

def test_it_stops_at_its_own_limit_of_units_and_says_so():
    m = load(); yt = YouTube({f"c{i}": [(2, 5000, 30)] for i in range(40)}, {f"c{i}": 500 for i in range(40)})
    r = m.count([(f"@c{i}", None) for i in range(40)], yt, NOW, limit=30)
    assert r["units"] <= 30 and r["stopped"] and "STOPPED" in m.report(r)

def test_the_report_names_no_channel_and_no_film():
    m = load(); yt = YouTube({"secretname": [(2, 5000, 30), (20, 3, 30)]}, {"secretname": 50}); t = m.report(m.count([("@secretname", None)], yt, NOW))
    assert "secretname" not in t.lower() and "http" not in t and "1 of 1" in t

def test_a_refusal_of_youtube_never_prints_the_channel():
    m = load()
    def bad(what, **q): raise RuntimeError("HTTP 403 for @secretname")
    t = m.report(m.count([("@secretname", None)], bad, NOW)); assert "secretname" not in t and "refused 1 (HTTP 403)" in t

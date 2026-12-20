"""DUET JOB 38 - STAGE 1C (20 Dec 2026): five gaps found on 20 Dec. Each item's tests are RED on the code before its commit and GREEN after.
Fake mode only (WI_FAKE=1): no key, no network, nothing bought."""
import datetime as dt
from whatifs import ypp

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.timezone.utc)


# ---------------- 1 (G1): Shorts views read in any case. Google's dimension docs list creatorContentType's value as SHORTS; rows typed either way
# count their views as Shorts views and leave their minutes out of the long-form hours.
def _reply(kind):
    def q(start, end, metrics, dims="creatorContentType"):
        if "Minutes" in metrics: return {"rows": [["videoOnDemand", 600.0, 3, 1], [kind, 6000.0, 2, 0]]}
        return {"rows": [[kind, 900], ["videoOnDemand", 40]]}
    return q


def test_1_shorts_rows_in_upper_case_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("SHORTS"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p      # 600 long-form minutes = 10 h; the 6000 Shorts minutes stay out


def test_1_shorts_rows_in_lower_case_still_count_as_shorts(monkeypatch):
    monkeypatch.setattr(ypp, "_query", _reply("shorts"))
    p = ypp.progress(NOW)
    assert p["shorts_views_90d"] == 900 and p["hours"] == 10.0 and p["subs"] == 4, p

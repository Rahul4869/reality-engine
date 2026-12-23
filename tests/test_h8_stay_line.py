"""H8 (the open rows, row 21, 23 Dec 2026): does staying bring a push? From 20 read Shorts on, "What we learned" says in one line how closely the share of viewers who stayed and the views
of the third day go together. It is said, never acted on. Offline, Rs 0."""
import datetime as dt, inspect, json

import pytest

from whatifs import brain as BR, core, digests as DG

NOW = dt.datetime(2027, 2, 20, 6, 0, tzinfo=dt.timezone.utc)
Q = "Do viewers who stay bring more views"


@pytest.fixture(autouse=True)
def resumed(setting): setting("JUDGE_FROM", "2027-01-01T00:00:00Z"); setting("JUDGED_ON", "TRUE")


def film(i, stay, day3, views=1000, days=20, kind="short"):
    y = f"y{i}"; up = core.iso(NOW - dt.timedelta(days=days)); marks = {"1": [1.0, 50]}
    if day3 is not None: marks["3"] = [3.0, day3]
    core.store().append("Lifetime", [{"yt_id": y, "video_key": f"S{i}", "kind": kind, "published": up, "marks": json.dumps(marks), "days": "[]", "covered": 18}])
    core.store().append("Analytics", [{"episode_id": f"S{i}", "yt_id": y, "views": views, "days": 18, "first_json": json.dumps({"views": views, "engaged": round(views * stay)})}])


def said(): return [l for l in DG.learned().splitlines() if Q in l]


def test_under_twenty_read_shorts_nothing_is_said():
    for i in range(19): film(i, 0.30 + i / 100, 100 + 90 * i)
    film(50, 0.9, 9000, days=80); film(51, 0.9, None); film(52, 0.9, 9000, views=10); film(53, 0.9, 9000, kind="long")      # before his Resume; no third day; ten viewers; a long video
    assert said() == []; film(60, 0.60, 5000); line, = said(); assert "20 Shorts" in line


def test_a_clear_link_is_said_in_plain_words():
    for i in range(24): film(i, 0.30 + i / 100, 100 + 90 * i)
    line, = said(); assert f"{Q}? Yes, clearly" in line and "24 Shorts" in line and "1.00" in line


def test_no_link_and_a_link_the_wrong_way_are_said_too():
    for i in range(24): film(i, 0.30 + i / 100, 500 + (i * 7 % 24) * 10)
    line, = said(); assert f"{Q}? Not that we can see" in line
    for r in core.store().rows("Lifetime"): core.store().update("Lifetime", "yt_id", r["yt_id"], {"marks": json.dumps({"3": [3.0, 9000 - 90 * int(r["yt_id"][1:])]})})
    line, = said(); assert f"{Q}? The other way round" in line and "-1.00" in line


def test_equal_numbers_share_their_rank_and_all_equal_says_nothing_is_seen():
    for i in range(24): film(i, 0.40 if i < 12 else 0.60, 300 if i < 12 else 900)
    line, = said(); assert "1.00" in line
    for r in core.store().rows("Lifetime"): core.store().update("Lifetime", "yt_id", r["yt_id"], {"marks": json.dumps({"3": [3.0, 700]})})
    line, = said(); assert "Not that we can see" in line


def test_it_acts_on_nothing():
    import pathlib
    root = pathlib.Path(BR.__file__).parent; users = sorted(p.name for p in root.rglob("*.py") if "stay_line" in p.read_text(encoding="utf-8")); assert users == ["brain.py", "digests.py"]
    assert "stay_line" in inspect.getsource(DG.learned)

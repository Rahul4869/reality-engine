"""Row B7 (24 Dec 2026): the daily look for vanished films reads only what is public since the new channel began (cell JUDGE_FROM). A film of the old channel that is deleted, made private or limited
opens no card and closes no upload; one of the new channel does as before. Offline."""
import datetime as dt
import pytest

from whatifs import core
from whatifs.org import risk as RISK

BEGAN = dt.datetime(2026, 12, 24, 1, tzinfo=dt.timezone.utc); NOW = BEGAN + dt.timedelta(days=10); DAY = dt.timedelta(days=1)


@pytest.fixture
def films(monkeypatch, setting):
    """Three films of the old channel, three of the new one; `gone` = the ids YouTube does not know, `odd` = what it says of others, `asked` = the ids it was asked for."""
    setting("UPLOAD_LOCK", "off"); setting("JUDGE_FROM", core.iso(BEGAN)); gone, odd, asked = set(), {}, []; st = core.store()
    st.append("Specials", [{"id": f"OLD{i}", "kind": "short", "ts": core.iso(BEGAN - (i + 2) * DAY), "made": core.iso(BEGAN - (i + 2) * DAY), "title": f"Old film {i}", "yt_id": f"o{i}", "status": "POSTED"} for i in range(3)])
    st.append("Episodes", [{"episode_id": "EPOLD", "title": "Old long film", "status": "LIVE", "yt_id": "oL", "slot_et": core.iso(BEGAN - 20 * DAY)}])
    st.append("Specials", [{"id": f"NEW{i}", "kind": "short", "ts": core.iso(BEGAN + i * DAY), "made": core.iso(BEGAN + i * DAY), "title": f"New film {i}", "yt_id": f"n{i}", "status": "POSTED"} for i in range(3)])
    st.append("Monitor48", [{"yt_id": f"{c}{i}", "v24": "90"} for c in "on" for i in range(3)])
    ok = {"upload": "processed", "reason": "", "rating": "", "blocked": [], "privacy": "public"}
    monkeypatch.setattr(RISK, "_video_states", lambda ids: asked.append(list(ids)) or {i: dict(ok, **odd.get(i, {})) for i in ids if i not in gone}); return gone, odd, asked


def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") in ("risk_gone", "risk_lock", "film_changed")]
def _look(when): RISK.run(when, only=("platform_flag",))


def test_an_old_channels_film_that_is_gone_private_or_refused_opens_no_card_and_closes_nothing(films):
    gone, odd, asked = films; gone |= {"o0", "oL"}; odd["o1"] = {"privacy": "private"}; odd["o2"] = {"upload": "rejected", "reason": "duplicate"}
    _look(NOW); assert not _cards() and core.S("UPLOAD_LOCK") == "off", _cards()
    assert sorted(asked[0]) == ["n0", "n1", "n2"]                                          # the old ones are not even asked for


def test_a_new_channels_film_that_is_gone_is_told_as_before(films):
    gone, odd, _a = films; gone.add("n1"); odd["n2"] = {"upload": "rejected", "reason": "duplicate"}; _look(NOW); c = _cards()
    assert {r["kind"] for r in c} == {"risk_gone", "risk_lock"} and any("New film 1" in r["text"] for r in c) and core.S("UPLOAD_LOCK") == "on"


def test_a_film_made_before_the_new_channel_and_posted_on_it_counts_by_the_hour_it_went_public(films):
    gone, _o, asked = films; st = core.store()
    st.append("Specials", [{"id": "SHOES", "kind": "short", "ts": core.iso(BEGAN - DAY), "made": core.iso(BEGAN - DAY), "title": "The shoes", "yt_id": "s1", "status": "POSTED"}])
    st.append("Ladder", [{"id": "SHOES", "topic": "SHOES", "yt_id": "s1", "posted": core.iso(BEGAN + DAY), "state": "POSTED"}])
    gone.add("s1"); _look(NOW); assert "s1" in asked[0] and ["The shoes" in r["text"] for r in _cards()] == [True]


def test_with_no_beginning_written_down_every_film_is_looked_at_as_before(films, setting):
    gone, _o, _a = films; setting("JUDGE_FROM", ""); gone.add("o0"); _look(NOW); assert [r["kind"] for r in _cards()] == ["risk_gone"]

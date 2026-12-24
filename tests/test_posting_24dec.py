"""24 Dec 2026, the posting side of the new channel (gap rows B7, A8, B10, B2, B6, A7). No key, no network, no money."""
import datetime as dt, json
import pytest
from whatifs import core, hdgate as HG, ladder as LAD, launch as LA, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH, storycold as COLD
from whatifs.org import risk as RISK

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); D, H = dt.timedelta(days=1), dt.timedelta(hours=1); z = core.iso


@pytest.fixture(autouse=True)
def _clean(): PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

def cards(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def rows(tab, **k): return [r for r in core.store().rows(tab) if all(str(r.get(a)) == str(b) for a, b in k.items())]


# ------------------------------------------------------------------ B7: the old channel's films close nothing here
@pytest.fixture
def look(monkeypatch, setting):
    """OLD was public before our first Resume, NEW was made before it and public after it; gone = what YouTube does not show our key."""
    setting("UPLOAD_LOCK", "off"); setting("JUDGE_FROM", z(NOW - 5 * D)); gone = set(); film = lambda k, made: {"id": k, "kind": "short", "ts": z(made), "made": z(made), "title": f"Film {k}", "yt_id": "y" + k, "status": "POSTED"}
    core.store().append("Specials", [film("OLD", NOW - 40 * D), film("OLD2", NOW - 41 * D), film("NEW", NOW - 6 * D)]); core.store().append(LAD.TAB, [{"id": "NEW", "yt_id": "yNEW", "state": "POSTED", "posted": z(NOW - 3 * D)}])
    ok = {"upload": "processed", "reason": "", "rating": "", "blocked": [], "privacy": "public"}; monkeypatch.setattr(RISK, "_video_states", lambda ids: {i: dict(ok) for i in ids if i not in gone}); return gone

def _look(when=NOW): RISK.run(when, only=("platform_flag",))

def test_b7_an_old_film_taken_down_on_the_old_channel_is_no_finding_and_a_new_one_is(look):
    look.add("yOLD"); _look(); assert not cards("risk_gone") and not rows("Decisions", key="platform_flag") and core.S("UPLOAD_LOCK") == "off"
    look.add("yNEW"); _look(NOW + D); c, = cards("risk_gone"); assert "Film NEW" in c["text"]      # made before the Resume, public after it: ours

def test_b7_the_only_film_of_the_new_channel_is_still_missed_when_it_is_gone(look):
    """The old films are still asked for: that YouTube knows them proves that it answered."""
    look.add("yNEW"); _look(); assert len(cards("risk_gone")) == 1

def test_b7_a_card_from_before_the_move_closes_nothing_once_the_date_is_there(look, setting):
    setting("JUDGE_FROM", ""); look.add("yOLD"); _look(); c, = cards("risk_gone")
    setting("JUDGE_FROM", z(NOW)); RISK._gone_default(c); assert core.S("UPLOAD_LOCK") == "off"
    setting("JUDGE_FROM", ""); RISK._gone_default(c); assert core.S("UPLOAD_LOCK") == "on"

def test_b7_a_marked_channel_and_no_date_yet_nothing_of_ours_is_out_on_it(look, setting): setting("JUDGE_FROM", ""); setting("YT_CHANNEL_MARK", "x" * 16); look.update(("yOLD", "yNEW")); _look(); assert not cards("risk_gone")

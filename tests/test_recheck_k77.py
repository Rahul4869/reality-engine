"""RECHECK K77: the second reading of the one look at YouTube a round. Fake writers only; nothing is sent."""
import datetime as dt
from whatifs import core, publish as PUB, seo as SEO

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 20, 15, 0, tzinfo=UTC)
H = dt.timedelta(hours=1)
DAY = dt.timedelta(days=1)

def plant(fid, vid, when, title, premise):
    core.store().append("Specials", [{"ts": core.iso(when), "id": fid, "kind": "story", "title": title, "format": "",
                                      "yt_id": vid, "status": "POSTED", "premise": premise}])
    PUB._fake_put("youtube", vid, sent={"snippet": {"title": title, "description": f"{title}\nits own words\n\n#whatif", "tags": [], "categoryId": "24"},
                                        "status": {"privacyStatus": "public"}})

def line_of(vid):
    return next(l for l in PUB.yt_read(vid)["description"].split("\n") if l.startswith("The next film:"))

def test_the_line_written_after_the_fresh_read_names_the_short_as_the_line_compared(setting):
    setting("NEXT_FILM_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("YT_QUOTA_ON", "TRUE")
    from whatifs import drift as DR
    plant("SHORT1", "VIDS1", T0, "Singing kettle", "a kettle sings lies")
    plant("SHORT2", "VIDS2", T0 + DAY, "Lying kettle", "kettle sings lies at home")
    assert SEO.link_next(T0 + DAY + H) == 1
    assert line_of("VIDS1") == "The next film: Lying kettle (on this channel)"      # under a Short the film is named: an address is dead there
    spent = DR.yt_count("main", T0 + 2 * DAY)
    assert SEO.link_next(T0 + 2 * DAY + 2 * H) == 0                                 # a day on: the line stands, nothing is written again
    assert DR.yt_count("main", T0 + 2 * DAY) == spent

def test_a_round_that_github_stops_keeps_what_it_had_no_time_to_look_at(monkeypatch):
    import pytest
    from whatifs import cli
    t = [0.0]; monkeypatch.setattr(PUB, "_clock", lambda: t[0])
    def leave(code): raise SystemExit(code)
    monkeypatch.setattr(cli.os, "_exit", leave); monkeypatch.setattr(cli, "flush_log", lambda: None)
    PUB.round_start(); t[0] = PUB.LOOK_S + 1.0                                  # 11 minutes are gone
    assert PUB.look_later("vidLATE") is True
    with pytest.raises(SystemExit): cli._on_stop(15, None)                      # the job's 15 minutes: GitHub sends SIGTERM, the process leaves at once
    PUB.ROUND.clear(); PUB.round_start()
    try: assert PUB.ROUND["owed"] == ["vidLATE"]                                # it comes first in the next round
    finally: PUB.ROUND.clear()

def test_a_broken_look_state_cell_never_stops_the_round_before_it_publishes(setting):
    for bad in ('{"day":{"vid1":[]}}', '{"day":{"vid1":null}}'):                   # a cell edited by hand, or a Sheet put back: cli calls round_start outside its try
        setting("LOOK_STATE", bad)
        try:
            PUB.round_start()
            assert PUB.ROUND["day"] == {} and PUB.ROUND["owed"] == [] and "t0" in PUB.ROUND
        finally: PUB.ROUND.clear()

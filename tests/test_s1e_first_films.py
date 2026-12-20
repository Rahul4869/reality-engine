"""JOB 30 E8 (the desk, 18 Dec 2026): THE FIRST FILMS GO TO HIM WITH SOUND - and this is NOT a manual gate. The ONE message of a ready Short
(touches.eye_card: Good / Don't publish, his silence posts what the gate passed) already carries the finished film itself, sound and all, as a
link in his private Drive. For the first 3 form-D Shorts it also says which of the three this is, the hour it goes public (India time) and the
public address of one top Short of the niche this week (the small channels' watch) to set beside it. Every other Short keeps the card as it
was. Fake mode; Drive is stubbed; no key."""
import datetime as dt, json
import pytest
from whatifs import core, notify as NT, touches as TO, looks as LK, smallwatch as SW
from tests.test_partb_to import clock                                   # noqa: F401 - the one clock every module reads
from tests.test_v12_owner import _short8, _GATES8, _SC8

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 21, 6, 10, tzinfo=UTC)                     # 11:40 am on 21 Dec in India


def _hit(vid, mult, age_d=2, ring="small", purged=""):
    core.store().append(SW.TAB, [{"id": "W" + vid[:6] + str(mult), "ts": core.iso(NOW), "ring": ring, "channel": "another channel", "channel_id": "a-made-up-id",
                                  "video_id": vid, "title": "another channel's title", "length_s": "38", "age_d": str(age_d), "views": "90000", "usual": "10000",
                                  "multiple": str(mult), "published": core.iso(NOW - dt.timedelta(days=age_d)), "purged": purged, "mark": ""}])

def _d_made(n):
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=k + 1)), "id": f"SHOLD{k}", "kind": "short", "title": "an earlier one", "format": "D",
                                      "status": "POSTED", "made": core.iso(NOW - dt.timedelta(days=k + 1)), "yt_id": f"y{k}"} for k in range(n)])

def _card(monkeypatch, setting, clock, sid, fmt="D"):
    clock[0] = NOW
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid=sid)
    setting("SHORT_EYE_ON", "TRUE"); setting("OWNER_VERDICT_ON", "TRUE"); setting("RELEASE_SHEET_ON", "TRUE")
    core.store().update("Specials", "id", sid, {"format": fmt})
    SH._hand_over({"id": sid, "format": fmt}, _SC8, "x.mp4", None, 5, core.now_utc(), gates=_GATES8)
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid]
    assert len(cards) == 1 and cards[0]["kind"] == "special_ready", cards
    return cards[0], posted

PLAIN = "Your new Short 'You wake up at noon' is ready, nothing is posted yet: Good posts it, Don't publish keeps it off every platform."


def test_the_first_form_d_short_reaches_him_with_the_film_its_hour_and_a_top_short(monkeypatch, setting, clock):
    _hit("abcDEF12345", 9.4); _hit("zzzzzzzzzzz", 4.0)
    sid = "SH209912210600"; c, posted = _card(monkeypatch, setting, clock, sid); t = c["text"]
    assert t.startswith(PLAIN) and json.loads(c["buttons"]) == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]], t      # the same ONE message, the same two optional taps
    assert "https://drive.google.com/file/d/f8c/view" in t and "play it with the sound on" in t, t      # the film itself, with its sound
    assert "This is Short 1 of the first 3 in the new form" in t and LK.FIRST_D == 3, t
    assert "It goes public Tue 22 Dec, 11:40 am (India time) unless you tap Don't publish." in t, t   # the hour: 24 hours on, in his time
    assert NT.his_time(c["expires_at"]) == "Tue 22 Dec, 11:40 am"                                     # ... and it is the hour the card's own clock ends
    assert "Beside it, a top Short of this niche this week (9x its channel's usual): https://www.youtube.com/shorts/abcDEF12345" in t and "zzzzzzzzzzz" not in t, t
    assert "another channel's title" not in t                                                         # other people's words never reach his card
    assert c["default_action"] == "posted after 24 hours when its checks passed" and "If you do nothing for 24 hours it is posted by your silence" in t
    clock[0] = NOW + dt.timedelta(hours=25); NT.expire_defaults(now=clock[0]); assert posted == [sid], posted      # NOT a manual gate: his silence posts what the gate passed

def test_the_second_and_the_third_say_their_number_and_the_fourth_is_the_card_as_it_was(monkeypatch, setting, clock):
    _hit("abcDEF12345", 9.4); _d_made(1)                                                              # one form-D Short is already made
    for n, sid in ((2, "SH209912210601"), (3, "SH209912210602")):
        c, _ = _card(monkeypatch, setting, clock, sid)
        assert f"This is Short {n} of the first 3 in the new form" in c["text"], c["text"]
        core.store().update("Specials", "id", sid, {"status": "POSTED", "yt_id": "y" + sid})
    assert sum(1 for r in core.store().rows("Specials") if r.get("format") == "D") == 3            # the three firsts are made: the next one is an ordinary Short
    c, _ = _card(monkeypatch, setting, clock, "SH209912210604")
    assert "of the first 3" not in c["text"] and "youtube.com/shorts" not in c["text"] and "It goes public" not in c["text"] and c["text"].startswith(PLAIN), c["text"]

def test_a_short_of_another_form_keeps_the_card_as_it_was(monkeypatch, setting, clock):
    _hit("abcDEF12345", 9.4)
    c, _ = _card(monkeypatch, setting, clock, "SH209912210605", fmt="A")
    assert "of the first 3" not in c["text"] and "youtube.com/shorts" not in c["text"] and "It goes public" not in c["text"], c["text"]
    assert TO.first_films("SHX", "A", 24) == "" and TO.first_films("SHX", "", 24) == ""

def test_with_no_hit_on_file_the_card_says_so_and_makes_no_address_up(monkeypatch, setting, clock):
    c, _ = _card(monkeypatch, setting, clock, "SH209912210606"); t = c["text"]
    assert "This is Short 1 of the first 3 in the new form" in t and "It goes public Tue 22 Dec, 11:40 am (India time)" in t
    assert "No top Short of the niche is on file this week to set beside it." in t and "youtube.com" not in t, t

def test_only_a_clean_public_id_of_this_weeks_watch_becomes_an_address(monkeypatch, setting, clock):
    clock[0] = NOW
    _hit("purgedPURGED", 50.0, purged=core.iso(NOW)); _hit("referenceREF", 40.0, ring="reference"); _hit("old_old_old1", 30.0, age_d=SW.DAYS + 3)
    _hit("bad id/../x?y=1", 20.0); _hit("goodGOOD_-1", 6.6)
    line = TO.first_films("SHX", "D", 24)
    assert "https://www.youtube.com/shorts/goodGOOD_-1" in line and "(7x its channel's usual)" in line, line
    assert not any(x in line for x in ("purgedPURGED", "referenceREF", "old_old_old1", "bad id", "../")), line

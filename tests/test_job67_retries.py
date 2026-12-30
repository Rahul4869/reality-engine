"""Job 67 part 9 (25 Dec 2026): AN UPLOAD THAT DID NOT GET THROUGH. The ticks come about an hour apart, and after RELEASE_TRIES_MAX (3) tries a platform
was given up for that film: YouTube or Meta away for an afternoon cost a finished, paid film. True now: (a) an error that says nothing against the film (no
connection, 408, 429, 5xx, a dead sign-in, Meta's temporary codes 1, 2, 4, 17 and 341) is no counted try once the quick tries are used up - the film waits
("waiting: " in its note, so shut_out counts it) and is tried again every six hours, and before each try the channel is asked whether an earlier answer that
was lost was a yes; (b) a plain no (400 and the like) ends after its tries as before; (c) a platform that took a later film of ours meanwhile says it is this
film: it ends, and he is told; (d) a film of the present channel (made after cell JUDGE_FROM) that YouTube never had is sent however old it is, one of the
time before stays where it is, and one that is out on YouTube gets no late Reel weeks after. Offline (WI_FAKE=1); the harness is tests/test_k2_losses.py's."""
import datetime as dt
import pytest, requests
from whatifs import core, release as REL, publish as PUB, launch as LA, publicdoor as DOOR
from tests.test_v12_release import _recs, _row, NOW, H, _no_faults      # noqa: F401 (the last is a fixture)
from tests.test_k2_losses import short, clip      # noqa: F401 - fixtures: a made Short whose every check passed, nothing rendered

DAY = dt.timedelta(days=1)
META_DOWN = "IG container: {'error': {'message': 'An unexpected error has occurred. Please retry your request later.', 'type': 'OAuthException', 'is_transient': True, 'code': %d}}"

def _ups(monkeypatch, name, back, fail, only=""):
    """Every call of publish.<name> with the time of its pass; before `back` it raises what fail(n) gives (n = the how-manieth pass), from then on the stand-in answers."""
    real = getattr(PUB, name); clock = [NOW]; calls = []
    def go(*a, **k):
        t = clock[0]; calls.append(t); n = len(set(calls))
        if t < back and only in str(k.get("video_path") or (a[0] if a else "")): fail(n, k)
        return real(*a, **k)
    monkeypatch.setattr(PUB, name, go); return clock, calls

def _film(short, sid, now=NOW):
    """A Short with the film judge's pass, handed to Publishing at `now`, and uploads proven open (tests/test_k2_losses.py _passed_but_away)."""
    short(sid, now=now, waits=False); DOOR.record(sid, "pass", {}, _row(sid)["sha"], "j1"); assert "passed" in LA.upload_check() and LA.uploads_open(); return sid

def _ticks(clock, hours):
    for h in hours: clock[0] = NOW + h * H; REL.settle(NOW + h * H)

def _raise(e): raise e

@pytest.mark.parametrize("e, passing", [(requests.ConnectionError("Max retries exceeded"), True), (requests.ReadTimeout("read timed out"), True),
                                        (RuntimeError("YouTube start 503: backend error"), True), (RuntimeError("YouTube chunk 502: bad gateway"), True),
                                        (RuntimeError("YouTube start 429: rateLimitExceeded"), True), (RuntimeError("HTTP 408"), True), (requests.HTTPError("500 Server Error: x"), True),
                                        (core.GoogleSignInDead("invalid_grant"), True), (RuntimeError("YouTube start 401: authError"), True),
                                        *[(RuntimeError(META_DOWN % c), True) for c in (1, 2, 4, 17, 341)],
                                        (RuntimeError("YouTube start 400: invalidTitle (offline stand-in)"), False), (RuntimeError(META_DOWN % 100), False),
                                        (RuntimeError("IG container: offline fault"), False), (RuntimeError("FB upload: {'error': {'message': 'bad', 'code': 6000, 'error_subcode': 2}}"), False)])
def test_what_says_nothing_against_the_film(e, passing):
    assert REL._passing(e) is passing, e

def test_youtube_away_for_26_hours_costs_at_most_eight_tries_and_the_film_is_public_once(monkeypatch, short):
    looks = []; real_look = REL._look_for; monkeypatch.setattr(REL, "_look_for", lambda row, rec, now: looks.append(now) or real_look(row, rec, now))
    clock, calls = _ups(monkeypatch, "yt_upload", NOW + 26 * H, lambda n, k: _raise(RuntimeError("YouTube start 503: backend error") if n % 2 else requests.ConnectionError("Connection aborted")))
    sid = _film(short, "SHP901"); _ticks(clock, range(0, 8))
    y = _recs(sid)["youtube"]; assert y["state"] == REL.RETRY and not y["native_id"] and str(y["note"]).startswith("waiting: "), y      # the quick tries are used up: it waits
    assert sid in REL.shut_out(NOW + 7 * H) and sorted(set(calls)) == [NOW, NOW + H, NOW + 2 * H]                                  # three quick tries, then six hours
    _ticks(clock, range(8, 31))
    y = _recs(sid)["youtube"]; tries = sorted(set(calls))
    assert len(tries) <= 8 and y["native_id"] and _row(sid)["yt_id"] == y["native_id"] and _row(sid)["status"] == "POSTED", (tries, y)
    assert [t for t in tries if t >= NOW + 26 * H] == [NOW + 26 * H] and calls.count(NOW + 26 * H) == 1                          # public once
    assert all(t in looks for t in tries), (tries, looks)                                                                         # the channel was asked before every try
    assert all((b - a) >= 6 * H for a, b in zip(tries[2:], tries[3:])), tries                                                     # every six hours once the quick tries are used up

def test_a_lost_yes_is_found_before_the_next_try_and_it_never_goes_up_twice(monkeypatch, short):
    real = PUB.yt_upload; clock = [NOW]; calls = []
    def up(*a, **k):
        calls.append(clock[0])
        if clock[0] < NOW + 8 * H: raise RuntimeError("YouTube start 503: backend error")
        real(*a, **k); raise requests.ConnectionError("the answer was lost")                 # it went up; its answer never came back
    monkeypatch.setattr(PUB, "yt_upload", up); sid = _film(short, "SHP902"); _ticks(clock, range(0, 20))
    assert calls == [NOW, NOW + H, NOW + 2 * H, NOW + 8 * H] and _recs(sid)["youtube"]["native_id"] and _row(sid)["yt_id"], (calls, _recs(sid)["youtube"])

def test_instagram_away_for_26_hours_in_its_three_ways_costs_at_most_eight_tries_and_one_reel(monkeypatch, short):
    def fail(n, k):
        if n % 3 == 1: raise requests.ConnectionError("Max retries exceeded with url")
        if n % 3 == 2: raise RuntimeError(META_DOWN % (2, 341, 4, 17, 1)[n // 3 % 5])
        raise RuntimeError("Meta upload 503: {'error': {'message': 'Service Unavailable'}}")      # the file's own upload (rupload)
    clock, calls = _ups(monkeypatch, "ig_reel", NOW + 26 * H, fail)
    sid = _film(short, "SHP903"); _ticks(clock, range(0, 31))
    ig = _recs(sid)["instagram"]; tries = sorted(set(calls))
    assert ig["native_id"] and _row(sid)["ig"] == ig["native_id"] and len(tries) <= 8, (tries, ig)
    assert [t for t in tries if t >= NOW + 26 * H] == [NOW + 26 * H] and calls.count(NOW + 26 * H) == 1 and _recs(sid)["youtube"]["native_id"]

def test_a_plain_no_to_the_film_ends_after_three_tries(monkeypatch, short):
    clock, calls = _ups(monkeypatch, "yt_upload", NOW + 99 * DAY, lambda n, k: _raise(RuntimeError('YouTube start 400: {"error": {"errors": [{"reason": "invalidTitle"}]}}')))
    sid = _film(short, "SHP904"); _ticks(clock, range(0, 30))
    assert sorted(set(calls)) == [NOW, NOW + H, NOW + 2 * H] and _recs(sid)["youtube"]["state"] == REL.FAILED and sid not in REL.shut_out(NOW + 3 * H)

def test_a_later_film_got_through_meanwhile_so_it_is_this_film_it_ends_and_he_is_told(monkeypatch, short, setting):
    setting("ORG_SINCE", "2026-01-01T00:00:00Z"); setting("REPAIR_LOOP_ON", "TRUE")
    clock, calls = _ups(monkeypatch, "yt_upload", NOW + 99 * DAY, lambda n, k: _raise(RuntimeError("YouTube start 503: backend error")), only="SHP905")
    sid = _film(short, "SHP905"); _ticks(clock, range(0, 4))
    assert _recs(sid)["youtube"]["state"] == REL.RETRY
    REL._save("SHP9LATER", "youtube", NOW + 5 * H, native_id="FAKE_LATER", state=REL.DONE, checked=core.iso(NOW + 5 * H))      # YouTube took a later film of ours
    _ticks(clock, range(5, 20))
    y = _recs(sid)["youtube"]; mine = sorted({t for t in calls})
    assert y["state"] == REL.FAILED and "later film" in y["note"] and mine[-1] == NOW + 8 * H, (y, mine)
    assert REL.missing(sid) == ["youtube"] and REL._missing_memo(sid)                                                              # told: the memo of a film that never went up

def test_a_door_shut_for_forty_days_costs_no_film_of_the_present_channel(monkeypatch, short, setting):
    setting("JUDGE_FROM", core.iso(NOW - DAY))
    clock, calls = _ups(monkeypatch, "yt_upload", NOW + 40 * DAY, lambda n, k: _raise(core.GoogleSignInDead("invalid_grant: the channel's key is dead")))
    sid = _film(short, "SHP906"); _ticks(clock, range(0, 35 * 24, 6))
    assert not _recs(sid)["youtube"]["native_id"] and sid in REL.shut_out(NOW + 35 * DAY)                                      # it still waits for YouTube, and counts so
    _ticks(clock, range(35 * 24, 41 * 24, 6))
    assert _recs(sid)["youtube"]["native_id"] and _row(sid)["yt_id"] and calls.count(NOW + 40 * DAY) == 1

def test_a_film_that_waited_forty_days_for_uploads_to_open_goes_out(monkeypatch, short, setting):
    setting("JUDGE_FROM", core.iso(NOW - DAY)); sid = _film(short, "SHP906B")
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); REL.settle(NOW); assert not _recs(sid)["youtube"]["native_id"]
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    assert REL.settle(NOW + 40 * DAY) == [sid] and _recs(sid)["youtube"]["native_id"] and _row(sid)["yt_id"]

def test_an_old_film_of_the_time_before_stays_where_it_is(monkeypatch, short, setting):
    setting("JUDGE_FROM", core.iso(NOW + DAY)); sid = _film(short, "SHP907")
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); REL.settle(NOW)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    assert REL.settle(NOW + 40 * DAY) == [] and not _recs(sid)["youtube"]["native_id"]                                       # of the channel before: it stays where it is

def test_a_film_out_on_youtube_gets_no_late_reel_weeks_after(monkeypatch, short, setting):
    setting("JUDGE_FROM", core.iso(NOW - DAY)); PUB.FAKE_FAULTS["instagram"] = {"fail": True}; sid = _film(short, "SHP908"); REL.settle(NOW)
    assert _recs(sid)["youtube"]["native_id"] and _recs(sid)["instagram"]["state"] == REL.RETRY
    PUB.FAKE_FAULTS.clear(); clock, calls = _ups(monkeypatch, "ig_reel", NOW, lambda n, k: None)
    assert REL.settle(NOW + 40 * DAY) == [] and calls == [] and not _recs(sid)["instagram"]["native_id"]                      # weeks after: no late Reel

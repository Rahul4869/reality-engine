"""M9c: a pause holds every film that is not public yet. A film the program dated loses its date and gets a new one after the pause; a film a
person uploaded or dated is left alone. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, sys
from whatifs import core, comicfilm as CF, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB, shown as SHOWN

NOW = dt.datetime(2027, 3, 1, 12, 0, tzinfo=dt.timezone.utc)
HELD = "PAUSED (the pause took its date)"


def _world(monkeypatch, refuse=(), youtube=None):
    """A made-up YouTube: what it holds for each video, and what it was asked. The clock stands at NOW."""
    for mod in (MG, CF, SHOWN, DOOR, NT, core): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    yt = dict(youtube or {}); asked = []
    def private(vid, privacy):
        asked.append((vid, privacy))
        if vid in refuse: return False
        yt[vid] = {"privacyStatus": privacy}; return True
    def schedule(vid, at):
        asked.append((vid, at))
        if vid in refuse: return False
        yt[vid] = {"privacyStatus": "private", "publishAt": at}; return True
    monkeypatch.setattr(PUB, "yt_set_privacy", private)
    monkeypatch.setattr(PUB, "yt_schedule", schedule)
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: dict(yt.get(vid) or {"privacyStatus": "private"}))
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    return yt, asked

def _at(days, hour=17): return core.iso((NOW + dt.timedelta(days=days)).replace(hour=hour, minute=0))

def _film(fid, days, status="POSTED", **record):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "title": f"Title of {fid}", "status": status, "yt_id": "v" + fid, "ts": core.iso(NOW - dt.timedelta(days=1))}])
    CF._try(fid, dict({"at": _at(days)}, **record), NOW)

def _row(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)
def _ep(ep): return next(r for r in core.store().rows("Episodes") if r["episode_id"] == ep)
def _episode(ep, days): core.store().append("Episodes", [{"episode_id": ep, "status": "SCHEDULED", "title": f"Title of {ep}", "yt_id": "v" + ep, "slot_et": _at(days)}])
def _cards(ref): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"uploads_private|pause|{ref}"]
def _day(t): return core.parse_iso(t).astimezone(MG.ET).date()


def test_a_pause_takes_the_date_off_every_film_the_program_dated(monkeypatch, setting):
    yt, asked = _world(monkeypatch)
    _film("SC1", 2); _film("SC2", 40, hand={"by": "program", "state": "done"}); _episode("EP1", 3)
    setting("PAUSED", "TRUE")
    assert MG.hold_scheduled("paused") == 3
    assert sorted(asked) == [("vEP1", "private"), ("vSC1", "private"), ("vSC2", "private")]
    assert _row("SC1")["status"] == HELD and CF._tried("SC1")["at"] == "" and CF._tried("SC1")["was"] == _at(2)
    assert _ep("EP1")["status"] == "HELD" and "held: paused" in _ep("EP1")["notes"]
    assert MG.hold_scheduled("paused") == 0 and len(asked) == 3                 # held once, never asked again

def test_a_film_a_person_uploaded_or_dated_and_one_that_is_public_are_left_alone(monkeypatch, setting):
    yt, asked = _world(monkeypatch, youtube={"vSC3": {"privacyStatus": "private", "publishAt": _at(9)}, "vSC4": {"privacyStatus": "public"},
                                             "vEP2": {"privacyStatus": "private", "publishAt": _at(8)}})
    _film("SC1", 2, hand={"by": "person", "state": "done"}); _film("SC2", 2, hand={"by": "person", "his_hour": True})
    _film("SC3", 2); _film("SC4", 2); _film("SC5", -2); _episode("EP2", 3)           # SC3 and EP2: YouTube holds another hour than ours
    setting("PAUSED", "TRUE")
    assert MG.hold_scheduled("paused") == 0 and asked == []

def test_a_pause_that_ends_before_a_films_hour_changes_nothing_for_it(monkeypatch, setting):
    yt, asked = _world(monkeypatch)
    _film("SC1", 1); _film("SC2", 20); _episode("EP1", 2); _episode("EP2", 21)
    setting("PAUSED_UNTIL", _at(7))
    assert MG.hold_scheduled("policy watch") == 2
    assert sorted(v for v, _p in asked) == ["vEP1", "vSC1"] and _row("SC2")["status"] == "POSTED" and _ep("EP2")["status"] == "SCHEDULED"
    setting("PAUSED", "TRUE")                                                  # and then he pauses until he says: now all of them
    assert MG.hold_scheduled("paused") == 2 and _row("SC2")["status"] == HELD

def test_a_refusal_is_one_card_with_the_title_and_what_to_tap_and_it_leaves_when_it_works(monkeypatch, setting):
    refuse = {"vSC1", "vEP1"}
    yt, asked = _world(monkeypatch, refuse=refuse)
    _film("SC1", 2); _episode("EP1", 3); setting("PAUSED", "TRUE")
    MG.hold_scheduled("paused"); MG.hold_scheduled("paused")
    for ref, vid in (("SC1", "vSC1"), ("EP1", "vEP1")):
        card = _cards(ref)
        assert len(card) == 1 and f"Title of {ref}" in card[0]["text"], card
        for word in ("YouTube Studio", "Visibility", "Private", "Save", f"studio.youtube.com/video/{vid}/edit"): assert word in card[0]["text"], word
        assert "after your Resume" not in card[0]["text"]                      # the pause's own rewording of hours must not touch it
    assert _row("SC1")["status"] == "POSTED" and CF._tried("SC1")["at"] == _at(2)
    refuse.clear()
    assert MG.hold_scheduled("paused") == 2
    assert [r["status"] for r in _cards("SC1") + _cards("EP1")] == ["ANSWERED", "ANSWERED"]

def test_after_the_pause_each_film_gets_the_next_free_day_in_the_old_order_never_two_on_one_day(monkeypatch, setting):
    yt, asked = _world(monkeypatch)
    _film("SC2", 3); _film("SC1", 1); _film("SC3", 30)
    setting("PAUSED", "TRUE"); assert MG.hold_scheduled("paused") == 3
    later = NOW + dt.timedelta(days=10)
    for mod in (MG, CF, SHOWN, DOOR, NT, core): monkeypatch.setattr(mod, "now_utc", lambda: later)
    _episode("EP1", 11)                                                          # an older road's film already stands on the next day
    setting("PAUSED", "FALSE")
    assert CF.resume_dated(later) == 3
    new = [CF._tried(f)["at"] for f in ("SC1", "SC2", "SC3")]
    assert new == sorted(new) and len({_day(t) for t in new}) == 3 and _day(_at(11)) not in {_day(t) for t in new}, new
    assert all(core.parse_iso(t) > later for t in new) and new[2] == _at(30)      # one whose own hour is still ahead and free keeps it
    for f, t in zip(("SC1", "SC2", "SC3"), new): assert _row(f)["status"] == "POSTED" and yt["v" + f] == {"privacyStatus": "private", "publishAt": t}
    assert CF.resume_dated(later) == 0

def test_a_resume_keeps_an_hour_he_gave_and_waits_for_the_judges_pass(monkeypatch, setting):
    yt, asked = _world(monkeypatch)
    _film("SC1", 1); _film("SC2", 2)
    setting("PAUSED", "TRUE"); MG.hold_scheduled("paused")
    yt["vSC1"] = {"privacyStatus": "private", "publishAt": _at(5)}                # he dated it himself during the pause
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (False, "no film verdict"))
    setting("PAUSED", "FALSE"); del asked[:]
    assert CF.resume_dated(NOW) == 0 and asked == []
    assert CF._tried("SC1")["at"] == _at(5) and _row("SC1")["status"] == "POSTED" and _row("SC2")["status"] == HELD

def test_a_held_film_is_read_as_not_public_and_still_holds_its_place_in_the_month(monkeypatch, setting):
    _world(monkeypatch)
    _film("SC1", 1); setting("PAUSED", "TRUE"); MG.hold_scheduled("paused")
    assert SHOWN.public_hours([_row("SC1")], NOW + dt.timedelta(days=60)) == {} and SHOWN.long_films(NOW + dt.timedelta(days=60)) == []
    assert DOOR._comps_public("2027-02", "setfilm", "", "comic") == 1
    from whatifs import governor as G
    core.store().update("Specials", "id", "SC1", {"ts": core.iso(NOW)})
    assert G.long_first() is False or G.long_videos_this_month(NOW) == 1          # no second film is made in its place

def test_the_tap_holds_at_once_the_quiet_pass_holds_and_the_tick_resumes(monkeypatch, setting):
    yt, asked = _world(monkeypatch)
    _film("SC1", 2)
    from whatifs import dash as DS
    ok, note = DS.route("PAUSE")
    assert ok and _row("SC1")["status"] == HELD, (ok, note)
    core.store().update("Specials", "id", "SC1", {"status": "POSTED"}); CF._try("SC1", dict(CF._tried("SC1"), at=_at(2)), NOW)
    from whatifs import cli, quietday as QD
    monkeypatch.setattr(QD, "light", lambda now=None: True)
    monkeypatch.setattr(sys, "argv", ["cli", "tick"]); del asked[:]
    cli.main()
    assert asked == [("vSC1", "private")]
    src = open(MG.__file__, encoding="utf-8").read()
    assert 0 < src.find("\n    resume_held()\n") < src.find("CFR.resume_dated()")

def test_the_words_say_a_pause_holds_every_film_that_is_not_public_yet():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    def read(rel): return open(os.path.join(root, *rel.split("/")), encoding="utf-8").read()
    for text in (core.DEFAULTS["PAUSED"][1], read("docs/CURRENT/OWNER_HELP.md"), read("docs/CURRENT/MANUAL.md"), read("docs/CURRENT/START_HERE.md")):
        assert "every film that is not public yet" in " ".join(text.split()).lower()
    page = read("mission_control/mission_control.html")
    assert page.lower().count("every film that is not public yet") >= 4 and "still goes public" not in page and "may still go public" not in page

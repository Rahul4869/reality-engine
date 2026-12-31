"""K30: nothing goes public that was not meant to (the sending side of the long films, the channel mark, the wake of a Short). Offline, WI_FAKE=1. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os

import pytest
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, setplan as SPL, spinoff as SPO, telling as TL

NOW = dt.datetime(2027, 1, 1, 5, 7, tzinfo=dt.timezone.utc)
LATER = NOW + dt.timedelta(days=2)


@pytest.fixture
def roads(monkeypatch, setting, tmp_path):
    """Every upload is noted, none leaves; a begun film's job can be told to wait or to finish."""
    from whatifs import governor as G
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("TELL_KINDS_ON", "TRUE"); setting("COMIC_ON", "FALSE"); setting("PAINT_FIRST_PRIVATE", "FALSE"); went = []
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w"))
    monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "sha-" + row["id"]))
    def back(p, wd, what="rec"):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
        return {what: 1}
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "sweep_old", lambda now: None)
    monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["tag"]))
    monkeypatch.setattr(CF, "_went", lambda row, got, *a, **k: (core.store().update("Specials", "id", row["id"], got), got)[1])
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: went.append(("upload", k.get("privacy"), k.get("publish_at"))) or "vid1")
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: went.append(("public road", None, k.get("publish_at"))) or {"status": "POSTED", "yt_id": "vid2"})
    monkeypatch.setattr(DOOR, "verdict", lambda *a, **k: ("pass", {})); monkeypatch.setattr(DOOR, "youtube_refuses", lambda *a: False); monkeypatch.setattr(DOOR, "month_full", lambda *a: False)
    monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    return went


def _paper(fid="SC1", **kw):      # told by the present law: since K37 no other paper of a painted film is begun or filmed
    SPL._row(CF.PAPER, fid, NOW, json=json.dumps(dict({"id": fid, "title": "Title One", "idea": "", "step": "voice", "jobs": 0, "begun": core.iso(NOW), "plan": {}, "told_by": TL.mark()}, **kw)))


def _made(fid="SC1"): SPL._row(CF.PAPER, fid, NOW, short_id=f"made: {fid}")


def _row(fid="SC1", status=DOOR.NO_VERDICT):
    row = {"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": "comic", "title": "Title One", "status": status, "yt_id": "", "sec": "500", "file": "drive:f"}
    core.store().append("Specials", [row]); return row


def _jobs(monkeypatch, *outcomes):
    """The job of the film, call by call: "wait" or "made"."""
    left = list(outcomes)
    def make(p, wd, now):
        if left.pop(0) == "wait": raise CF.Waits("its check gave no verdict yet")
        return _row(p["id"])
    monkeypatch.setattr(CF, "make", make)


def test_a_film_begun_by_hand_and_finished_by_a_later_job_goes_up_private(roads, monkeypatch, setting):
    _paper(); _jobs(monkeypatch, "wait", "made")
    CF._film(NOW, True)                          # by hand, COMIC_ON FALSE
    setting("COMIC_ON", "TRUE")
    CF._film(LATER, False)                       # a scheduled job ends it
    assert roads == [("upload", "private", None)]


def test_a_put_back_send_of_a_hand_film_stays_private(roads, monkeypatch, setting):
    from whatifs import drift as DR
    _paper(); _jobs(monkeypatch, "made"); ok = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("no request was sent")))
    CF._film(NOW, True)
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_upload", ok)
    CF.run(LATER)                                # the scheduled job sends it
    assert roads == [("upload", "private", None)]


def test_a_hand_send_that_is_put_back_is_kept_private_on_the_paper(roads, monkeypatch, setting):
    """A passed film that waited, sent by a hand job: the paper takes it over."""
    from whatifs import drift as DR
    _paper(); _made(); _row(); ok = PUB.yt_upload
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("no request was sent")))
    CF.send(CF.unsent(NOW), True, NOW)
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_upload", ok)
    CF.run(LATER)
    assert roads == [("upload", "private", None)]


def test_a_held_hand_film_taken_up_again_stays_private(roads, monkeypatch, setting):
    setting("COMIC_ON", "TRUE"); _paper(private=True); _made(); _row(status="HELD (YouTube took no request for 3 days)")
    CF._try("SC1", {"n": 0, "yt_no": True, "first": core.iso(NOW)}, NOW)
    CF._take_up(NOW)
    CF.run(LATER); CF.run(LATER + dt.timedelta(days=1, hours=1))
    assert roads == [("upload", "private", None)]


def test_an_automatic_film_still_goes_the_public_road(roads, monkeypatch, setting):
    setting("COMIC_ON", "TRUE"); _paper(); _jobs(monkeypatch, "wait", "made")
    CF._film(NOW, False); CF._film(LATER, False)
    assert [r[0] for r in roads] == ["public road"]


def test_the_first_painted_film_put_back_and_taken_up_again_stays_private(roads, setting):
    """K25's answer is asked again when the record of the upload under way holds none."""
    setting("COMIC_ON", "TRUE"); setting("PAINT_FIRST_PRIVATE", "TRUE"); _row(status=CF.SENDING); SPL._row(CF.REC, "SC1", NOW, json=json.dumps({"drawer": "painted"}))
    CF._try("SC1", {"n": 0, "yt_no": True, "again": True, "first": core.iso(NOW), "after": core.iso(NOW)}, NOW)
    CF.run(LATER)
    assert roads == [("upload", "private", None)]


# ------------------------------------------------------------------ G2: no channel mark, no upload
@pytest.fixture
def one_key(monkeypatch, setting, tmp_path):
    """The one old key, the real guard before every upload."""
    monkeypatch.delenv("G_REFRESH_YT", raising=False); setting("YT_CHANNEL_MARK", "")
    path = tmp_path / "f.mp4"; path.write_bytes(b"x" * 64); PUB.FAKE_FAULTS.pop("youtube", None)
    yield str(path)
    PUB.FAKE_FAULTS.pop("youtube", None)


def test_no_channel_mark_no_upload(one_key):
    from whatifs import drift as DR
    with pytest.raises(DR.QuotaHeld):
        PUB.yt_upload(one_key, "Title One", "words", ["t"], privacy="private")


def test_youtube_not_saying_the_channel_is_a_wait(one_key, setting):
    from whatifs import drift as DR
    setting("YT_CHANNEL_MARK", PUB.channel_print()); PUB.FAKE_FAULTS["youtube"] = {"channel": "mute"}
    with pytest.raises(DR.QuotaHeld):
        PUB.yt_upload(one_key, "Title One", "words", ["t"], privacy="private")


def test_a_film_that_waits_for_the_mark_is_never_given_up_and_raises_no_alarm(one_key, setting, monkeypatch, tmp_path):
    from whatifs import notify as NT
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(REL, "master", lambda row: (one_key, "sha-a"))
    def back(p, wd, what="rec"):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["t"]))
    _row(); cards = len(NT.open_rows())
    for days in (0, 4, 30):
        row = next(r for r in core.store().rows("Specials") if r["id"] == "SC1")
        assert CF.send(row, True, NOW + dt.timedelta(days=days)) == {"status": DOOR.NO_VERDICT}
    assert next(r for r in core.store().rows("Specials") if r["id"] == "SC1")["status"] == DOOR.NO_VERDICT and len(NT.open_rows()) == cards


def test_shorts_that_wait_for_the_mark_get_no_card(one_key, setting):
    from whatifs import notify as NT
    then = core.iso(NOW - dt.timedelta(days=2))
    core.store().append("Specials", [{"ts": then, "made": then, "id": "SH1", "kind": "short", "status": "LIVE", "yt_id": ""}])
    core.store().append(REL.TAB, [{"ts": then, "id": "SH1", "platform": "youtube", "state": REL.RETRY, "native_id": "", "note": "waiting: no YouTube channel is marked yet"}])
    cards = len(NT.open_rows()); REL.way_up_tell(NOW)
    assert REL.shut_out(NOW) == ["SH1"] and len(NT.open_rows()) == cards


def _passed(fid="SC1", **kw):
    row = _row(fid); DOOR.record(fid, "pass", digest="sha-" + fid)
    if kw: core.store().update("Specials", "id", fid, kw)
    return row


def test_a_wait_for_the_mark_hands_no_film_to_his_phone(one_key, setting):
    from whatifs import notify as NT
    setting("POST_BY_HAND_ON", "TRUE"); _passed(); cards = len(NT.open_rows())
    assert REL.by_phone(core.now_utc() + dt.timedelta(days=3)) == 0 and len(NT.open_rows()) == cards
    assert core.store().rows("Specials")[0]["status"] == DOOR.NO_VERDICT


def test_a_silent_youtube_under_the_new_key_is_no_meant_wait(one_key, monkeypatch):
    from whatifs import drift as DR
    monkeypatch.setenv("G_REFRESH_YT", "fake-rt"); PUB.FAKE_FAULTS["youtube"] = {"channel": "mute"}
    with pytest.raises(DR.QuotaHeld) as x:
        PUB.yt_upload(one_key, "Title One", "words", ["t"], privacy="private")
    assert not getattr(x.value, "meant", False)      # its clock runs and after WAIT_D days he hears of it


# ------------------------------------------------------------------ G3: no free hour is never "public at once"
@pytest.mark.parametrize("by_hand", ["", "public"])
def test_no_free_hour_is_a_wait_never_public_at_once(roads, monkeypatch, setting, by_hand):
    from whatifs import notify as NT
    setting("COMIC_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE"); setting("LONG_BY_HAND", by_hand); _passed()
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass")); monkeypatch.setattr(CF, "_hand_over", lambda *a: roads.append(("card", None, "his hour")) or {"status": "x"})
    monkeypatch.setattr(CF, "publish_slot", lambda now, but="": None)
    assert CF.send(CF.unsent(NOW), False, NOW) == {"status": DOOR.NO_VERDICT} and roads == []
    assert CF.unsent(NOW) is None      # the next film is made meanwhile
    cards = len(NT.open_rows()); assert REL.by_phone(core.now_utc() + dt.timedelta(days=3)) == 0 and len(NT.open_rows()) == cards      # and nobody is told to put it up at once
    monkeypatch.setattr(CF, "publish_slot", lambda now, but="": core.iso(LATER + dt.timedelta(hours=5)))
    CF.run(LATER)
    assert [r[0] for r in roads] == ["card" if by_hand else "public road"] and roads[0][2]


def test_a_film_put_up_by_hand_with_no_free_hour_stays_hidden(roads, monkeypatch, setting):
    from whatifs import hdgate as HG
    opened = []
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "private"}); monkeypatch.setattr(PUB, "yt_finish", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_schedule", lambda *a: opened.append(a) or True); monkeypatch.setattr(HG, "enter", lambda *a, **k: opened.append(a)); monkeypatch.setattr(HG, "go_public", lambda *a, **k: opened.append(a) or (True, ""))
    monkeypatch.setattr(CF, "publish_slot", lambda now, but="": None)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass"))
    row = _passed(yt_id="vidH")
    assert CF._finish(dict(row, yt_id="vidH"), {"state": "found"}, NOW) is False and opened == []


# ------------------------------------------------------------------ K27: the wake opens nothing that was closed while the Short was down
from tests.test_k27_reach import film, wake_short, short, stories, trials, led, privacy, SID, T0, H, M      # noqa: E402,F401


@pytest.fixture
def woken(setting):
    PUB.FAKE_FAULTS.clear(); setting("UPLOAD_LOCK", "off"); yield f"FAKE_{SID}.mp4"; PUB.FAKE_FAULTS.clear()


@pytest.mark.parametrize("what", ["his_take_down", "risk_lock|strike|", "copyright_claim|", "risk_gone|", "kids|", "made_for_kids"])
def test_a_short_closed_or_marked_while_it_is_down_is_not_opened(film, woken, what):
    from whatifs import factafter as FA, reachhelps as RH
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID and privacy() == "private"
    if what == "his_take_down": assert FA._answer({"dedupe_key": f"fact_wrong|{woken}|ab"}, f"FACT DOWN {woken}").startswith("done")
    elif what == "made_for_kids": PUB.FAKE_FAULTS["youtube"].setdefault("video", {})[woken] = {"kids": True}
    else: core.store().append("Owner_Actions", [{"id": "A9", "kind": "risk_lock", "status": "OPEN", "dedupe_key": what + woken}])
    RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    assert privacy() == "private" and led("wake|youtube")[-1] == "left" and not RH.waking()
    assert [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"uploads_private|wake|{SID}"]      # he is told, with its link


def test_a_short_seen_public_and_then_closed_by_a_person_stays_closed(film, woken):
    from whatifs import reachhelps as RH
    wake_short(film); RH.wake(T0 + 25 * H); RH.restore(T0 + 26 * H); assert privacy() == "public"
    PUB.yt_set_privacy(woken, "private")      # a person, half an hour later
    RH.restore(T0 + 26 * H + 30 * M)
    assert privacy() == "private" and led("wake|youtube")[-1] == "left"


def test_a_short_he_took_down_gets_no_story_and_no_second_opening(film, woken):
    from whatifs.org import risk as RISK
    from whatifs import reachhelps as RH
    short(film, platforms=("youtube", "instagram", "facebook")); RISK.his_own(woken)
    RH.work(T0 + H); RH.work(T0 + 25 * H)
    ig, fb = stories(); assert ig == fb == [] and trials() == []


# ------------------------------------------------------------------ a film meant private is never handed to his phone to be put up public
@pytest.mark.parametrize("why", ["paper", "sent_private", "first_painted"])
def test_his_phone_is_never_told_to_publish_a_private_film(roads, setting, why):
    from whatifs import notify as NT
    setting("POST_BY_HAND_ON", "TRUE"); setting("LONG_BY_HAND", ""); setting("YT_CHANNEL_MARK", "x" * 16); _passed(status="HELD (its upload broke 3 times)")
    if why == "paper": _paper(private=True)
    elif why == "sent_private": CF._try("SC1", {"private": True}, NOW)
    else:
        setting("PAINT_FIRST_PRIVATE", "TRUE"); SPL._row(CF.REC, "SC1", NOW, json=json.dumps({"painted": 1}))
    cards = len(NT.open_rows())
    assert REL.by_phone(core.now_utc() + dt.timedelta(days=3)) == 0 and len(NT.open_rows()) == cards

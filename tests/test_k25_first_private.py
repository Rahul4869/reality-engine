"""K25: the first painted film the program uploads stays private; a person opens it. Offline, WI_FAKE=1."""
import datetime as dt, hashlib, json, os

import pytest
from whatifs import comicfilm as CF, core, publish as PUB, release as REL, setfilm as SF, setplan as SPL, spinoff as SPO

NOW = dt.datetime(2026, 12, 31, 5, 7, tzinfo=dt.timezone.utc)


@pytest.fixture
def roads(monkeypatch, setting, tmp_path):
    setting("PAINTED_ON", "TRUE"); setting("COMIC_ON", "TRUE"); went = []
    setting("YT_CHANNEL_MARK", hashlib.sha256(b"ours").hexdigest()[:16])      # a home channel is marked: without one no film is sent (K31)
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w"))
    monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "sha-" + row["id"]))
    def back(p, wd, what):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
        return {what: 1}
    monkeypatch.setattr(SF, "_back", back)
    monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["tag"]))
    monkeypatch.setattr(CF, "_went", lambda row, got, *a, **k: (core.store().update("Specials", "id", row["id"], got), got)[1])
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: went.append(("upload", k.get("privacy"), k.get("publish_at"))) or "vid1")
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: went.append(("public road", None, k.get("publish_at"))) or {"status": "POSTED", "yt_id": "vid2"})
    return went


def _film(fid, drawer="painted", yt_id=""):
    row = {"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": "comic", "title": "Title One", "status": "NO_VERDICT", "yt_id": yt_id, "sec": "500"}
    core.store().append("Specials", [row]); SPL._row(CF.REC, fid, NOW, json=json.dumps({"drawer": drawer}))
    return row


def test_the_first_painted_film_is_uploaded_private(roads):
    got = CF.send(_film("SC1"), False, NOW)
    assert roads == [("upload", "private", None)] and got["status"].startswith("PRIVATE")


def test_an_older_look_that_is_up_does_not_count_as_the_first_painted_film(roads):
    _film("SC0", drawer="stage", yt_id="old")
    CF.send(_film("SC1"), False, NOW)
    assert roads == [("upload", "private", None)]


def test_the_first_film_of_our_own_3d_kit_is_private_though_a_painted_one_is_public(roads):
    """2 Jan 2027: a painted film that is public says nothing about the 3D kit's first one, nor a 3D one about the painters'."""
    from whatifs import publicdoor as DOOR
    def public(fid, drawer): _film(fid, drawer=drawer, yt_id="v" + fid); core.store().update("Specials", "id", fid, {"status": "POSTED"}); DOOR.record(fid, "pass", digest="sha-" + fid)
    public("SC0", "painted"); got = CF.send(_film("SC1", drawer="kit3d"), False, NOW); assert roads == [("upload", "private", None)] and got["status"].startswith("PRIVATE")
    _film("SC2", drawer="kit3d"); assert CF._first_painted("SC2")      # the first one is up, not yet public: the second waits for a look too
    public("SC3", "kit3d"); assert not CF._first_painted("SC2")
    for r in core.store().rows("Specials"): core.store().update("Specials", "id", r["id"], {"status": "PRIVATE"}) if r["id"] == "SC0" else None
    _film("SC4"); assert CF._first_painted("SC4")


def test_the_first_film_is_opened_by_itself_only_in_the_earned_step(roads, monkeypatch, setting):
    from whatifs import handback as HB, publicdoor as DOOR
    CF.send(_film("SC1", drawer="kit3d"), False, NOW); DOOR.record("SC1", "pass", digest=CF._tried("SC1")["sha"]); dated = []
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"privacyStatus": "private"}); monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: dated.append(vid) or True); later = NOW + dt.timedelta(hours=49)
    monkeypatch.setattr(HB, "program", lambda *a, **k: False); assert CF.first_wait(later) == 0 and dated == []      # the step fell back: a person opens it
    monkeypatch.setattr(HB, "program", lambda *a, **k: True); assert CF.first_wait(later) == 1 and dated == ["vid1"]


def test_the_second_painted_film_goes_the_public_road(roads):
    from whatifs import publicdoor as DOOR
    _film("SC0", yt_id="old"); core.store().update("Specials", "id", "SC0", {"status": "POSTED"}); DOOR.record("SC0", "pass", digest="d0")      # job 91 (2): the first one passed and went the ordinary road
    CF.send(_film("SC1"), False, NOW)
    assert [r[0] for r in roads] == ["public road"] and roads[0][2]


def test_the_cell_off_is_the_road_of_before(roads, setting):
    setting("PAINT_FIRST_PRIVATE", "FALSE")
    CF.send(_film("SC1"), False, NOW)
    assert [r[0] for r in roads] == ["public road"]


@pytest.fixture
def refused(monkeypatch, setting, tmp_path):
    """A begun film whose next paid call the month's money refuses."""
    from whatifs import governor as G
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(CF, "WORK", str(tmp_path / "w"))
    monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(CF, "make", lambda *a, **k: (_ for _ in ()).throw(CF.Waits("money: paused: the month is at 92% of the cap (guard 90%)")))


@pytest.mark.parametrize("now,until", [(dt.datetime(2026, 12, 31, 22, 37), dt.datetime(2027, 1, 1, 0, 0)), (dt.datetime(2026, 12, 30, 9, 7), dt.datetime(2026, 12, 31, 9, 7))])
def test_a_wait_for_money_ends_when_the_new_month_begins(refused, now, until):
    now = now.replace(tzinfo=dt.timezone.utc); SPL._row(CF.PAPER, "SC1", now, json=json.dumps({"id": "SC1", "title": "Title One", "idea": "", "step": "voice", "jobs": 0, "begun": core.iso(now), "plan": {}}))
    assert not CF._film(now, False)["ok"]
    assert CF._js(CF.ST.rows(CF.PAPER)[-1])["after"] == core.iso(until.replace(tzinfo=dt.timezone.utc))

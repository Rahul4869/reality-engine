"""Job 64 part 2 (24 Dec 2026): a film that is already public is never announced as ready, and a notice that waits closes itself when its film goes public or is dropped. Offline."""
import pytest
from whatifs import core, notify as NT, settle as SET
from whatifs.specials import REMADE

z = core.iso
def short(sid, status, yt=""): core.store().append("Specials", [{"ts": z(), "id": sid, "kind": "short", "title": f"Film {sid}", "format": "D", "yt_id": yt, "status": status, "made": z()}])
def long_(ep, status, yt=""): core.store().append("Episodes", [{"episode_id": ep, "title": f"Film {ep}", "slot_et": z(), "status": status, "yt_id": yt}])
def ready(ep, kind="special_ready"): return NT.send(kind, f"Your new Short is ready. Film {ep}.", [("Approve", f"SPECIAL APPROVE {ep}")], tier="now", urgent=True, episode=ep, default="posted after 3 hours", expires_h=3, dedupe_key=f"special|{ep}")
def row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
def opened(ep): return [r for r in NT.open_rows() if r.get("episode_id") == ep]
def tick(monkeypatch):
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); NT.tick()


@pytest.mark.parametrize("kind", NT.GOES_OUT + ("special_review",))
def test_a_public_film_is_never_announced_as_ready(kind):
    short("SHP", "POSTED", "ySHP"); long_("EPP", "LIVE", "yEPP")
    assert ready("SHP", kind) == "" and ready("EPP", kind) == "" and opened("SHP") == opened("EPP") == []


def test_a_film_that_waits_is_still_announced():
    short("SHW", "AWAITING_APPROVAL", "ySHW"); assert ready("SHW") and len(opened("SHW")) == 1


@pytest.mark.parametrize("status,yt,said", [("POSTED", "ySH1", "public"), (REMADE, "", "dropped"), ("HELD_BY_OWNER", "", "dropped"), ("FAILED (the upload broke off)", "", "dropped"), ("KILLED", "", "dropped")])
def test_the_ready_notice_closes_itself_when_its_short_goes_public_or_is_dropped(monkeypatch, status, yt, said):
    short("SH1", "AWAITING_APPROVAL", "ySH1"); aid = ready("SH1"); assert row(aid)["status"] == "OPEN"
    core.store().update("Specials", "id", "SH1", {"status": status, "yt_id": yt}); tick(monkeypatch)
    r = row(aid); assert r["status"] == "ANSWERED" and said in r["answer"], r


def test_a_long_film_s_notice_closes_too_when_it_went_public(monkeypatch):
    long_("EP1", "READY", "yEP1"); aid = ready("EP1", "creative_review"); core.store().update("Episodes", "episode_id", "EP1", {"status": "LIVE"}); tick(monkeypatch)
    assert row(aid)["status"] == "ANSWERED"


def test_a_short_kept_by_its_checks_keeps_its_card():
    """Kept, not refused: the film may still go out on his tap - its card stays."""
    short("SHK", "AWAITING_APPROVAL", "ySHK"); aid = ready("SHK", "special_review"); core.store().update("Specials", "id", "SHK", {"status": "HELD (not checked)"})
    assert SET.settled(row(aid)) == "" and NT.gone(row(aid)) == ""


def test_a_long_film_on_its_clock_is_not_public_yet():
    """The HD gate writes the hour it is to go public; until that hour comes it waits, and its card is sent."""
    long_("EPS", "SCHEDULED", "yEPS"); core.store().update("Episodes", "episode_id", "EPS", {"public_at": core.iso(core.now_utc() + __import__("datetime").timedelta(hours=5))})
    assert ready("EPS", "creative_review") and len(opened("EPS")) == 1

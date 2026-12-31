"""Desk P2, 22 Dec 2026, mend 3 (his items 766 and 768: his taps are optional, the pipeline settles its own matters). On main two long videos held by
their own checks stopped every new one until he clicked. Now a held one never blocks: 6 h after its slot has passed it is closed as not passed - never
uploaded, nothing paid - and its place is made again by the month's make-up; so is one the film judge failed, whose place main never counted as lost.
And a film held without a verdict owns its slot: no second one is made and paid for it. Fake mode, the clock planted."""
import datetime as dt
import pytest
from whatifs import contract as CON, core, episode as EP, makeup as MU, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB

NOW = dt.datetime(2026, 12, 16, 12, 0, tzinfo=dt.timezone.utc)
SOON = NOW + dt.timedelta(hours=5)


def z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def at(hours): return z(NOW + dt.timedelta(hours=hours))
def rows(): return core.store().rows("Episodes")
def row(ep): return next(e for e in rows() if e["episode_id"] == ep)
def long_(ep, status, slot, **k): core.store().append("Episodes", [dict({"episode_id": ep, "title": f"Film {ep}", "status": status, "slot_et": slot, "notes": "QC hold: planted"}, **k)])
def told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("held_settled|")]


@pytest.fixture
def slot(monkeypatch, setting):
    b = {"start": True, "paid": [], "mail": []}
    for m in (MG, MU): monkeypatch.setattr(m, "now_utc", lambda: NOW)
    monkeypatch.setattr(MG, "next_slots", lambda n=4: [SOON]); monkeypatch.setattr(MG, "_makeup_slots", lambda eps: []); monkeypatch.setattr(MG.G, "can_start_episode", lambda: (True, ""))
    monkeypatch.setattr(DOOR, "may_start", lambda kind, now=None, form=None, **k: (b["start"], "planted"))
    monkeypatch.setattr(NT, "mail", lambda *a, **k: b["mail"].append(a)); monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: b["paid"].append("upload")); monkeypatch.setattr(EP, "produce", lambda *a, **k: b["paid"].append("produce"))
    return b


def test_held_long_videos_never_stop_the_next_one(slot):
    for i in range(3): long_(f"EPH{i}", "HOLD_QC", at(24 * (i + 2)))
    assert MG._produce_slot(rows()) == z(SOON) and not slot["mail"]
    assert {e["status"] for e in rows()} == {"HOLD_QC"}                              # their slots are ahead: his Fix and Drop it still work


def test_a_strict_rule_he_sets_himself_still_holds(slot, setting):
    setting("HOLD_BLOCK_AFTER", "1"); long_("EPH1", "HOLD_QC", at(48))
    assert MG._produce_slot(rows()) is None and slot["mail"]


def test_a_held_one_settles_by_itself_after_its_slot_and_its_place_is_owed(slot, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    long_("EPOLD", "HOLD_QC", at(-7)); long_("EPNEW", "HOLD_QC", at(-5)); CON.owner_card("EPOLD", "final", [("black_frames", "planted")], "Nothing was uploaded.")
    assert MU.long_lost("2026-12", now=NOW) >= 2; lost = MU.long_lost("2026-12", now=NOW)
    for _ in range(3): MG._produce_slot(rows())
    e = row("EPOLD"); assert e["status"] == "DROPPED" and "not posted" in e["notes"] and e["notes"].startswith("QC hold: planted") and row("EPNEW")["status"] == "HOLD_QC"
    assert MU.long_lost("2026-12", now=NOW) == lost and not slot["paid"]             # still a lost place, made again when the month allows it
    line, = told(); assert "Film EPOLD" in line["text"] and "not posted" in line["text"] and line["buttons"] == "[]"
    CON.hold_sweep(); assert not [r for r in NT.open_rows() if r.get("kind") == "contract_hold"]      # its card leaves with it


def test_the_launch_pair_keeps_its_own_clock(slot, setting):
    setting("SALVO_FLAGSHIP", "EPF"); long_("EPF", "HOLD_QC", at(-30)); MG._produce_slot(rows())
    assert row("EPF")["status"] == "HOLD_QC" and not told()


def test_a_film_the_judge_failed_is_a_lost_place_and_one_with_no_verdict_waits_for_the_judge(slot, monkeypatch):
    says = {"EPFAIL": "fail", "EPVOID": "void", "EPPASS": "pass"}; monkeypatch.setattr(DOOR, "verdict", lambda ep: (says.get(ep, "void"), {}))
    for i, ep in enumerate(says): long_(ep, DOOR.NO_VERDICT, at(-24 * (i + 1)), yt_id=f"VID{i}")
    before = MU.long_lost("2026-12", now=NOW); MG._produce_slot(rows())
    assert row("EPFAIL")["status"] == "DROPPED" and row("EPVOID")["status"] == row("EPPASS")["status"] == DOOR.NO_VERDICT and not slot["paid"]
    assert MU.long_lost("2026-12", now=NOW) == before + 1


def test_a_film_held_without_a_verdict_owns_its_slot(slot):
    long_("EPV", DOOR.NO_VERDICT, z(SOON), yt_id="VIDV")
    assert MG._produce_slot(rows()) is None                                          # no second film is paid for that slot ...
    assert EP._slot_taken(core.store(), z(SOON))["episode_id"] == "EPV"              # ... by a hand start either
    from whatifs import preprod as PP
    assert PP._slot_taken(SOON)                                                      # (true on main already: pre-production counts a row of any status)


def test_nothing_starts_while_no_judge_can_pass_a_long_video(slot):
    slot["start"] = False; long_("EPOLD", "HOLD_QC", at(-7))
    assert MG._produce_slot(rows()) is None and row("EPOLD")["status"] == "DROPPED" and not slot["paid"]


def test_the_hold_mail_says_the_next_videos_go_ahead(slot, setting, monkeypatch, tmp_path):
    from whatifs import checkpoint as CK
    sent = []; monkeypatch.setattr(NT, "mail", lambda kind, subject, html="", **k: sent.append(html)); monkeypatch.setattr(CK, "save", lambda *a, **k: None)
    long_("EPM", "QC", at(20)); EP._hold(core.store(), "EPM", str(tmp_path), {"ok": False, "problems": [{"code": "black", "detail": "3.1s"}]}, [], False)
    assert "New videos go ahead meanwhile" in sent[-1] and "closed by itself" in sent[-1], sent[-1]

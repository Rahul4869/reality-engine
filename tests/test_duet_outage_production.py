"""JOB 15 (every outside service fails in every way): WHAT HAPPENS TO THE VIDEO AND TO THE MONTH. A long video whose upload is refused at the very
end of its production (the repo's own fault switch publish.FAKE_FAULTS["youtube"]["fail"]), then the service back: is it resumed, is anything bought
twice, is it ever published half-checked? And above it: the tick's slot rule through an outage (manage._produce_slot), and the one note he gets after
failed tries (manage.failure_watch). Offline (WI_FAKE=1); the whole production runs twice in the first test (about five minutes)."""
import datetime as dt, pytest
from whatifs import core, publish as PUB, manage as MG
from whatifs.core import S
from tests import paid_calls as PC, duet_outage_kit as K

PAID = ("image", "image_premium", "image_ref", "clip", "clip_kling", "voice_job", "restyle", "vision")


@pytest.fixture(autouse=True)
def _clean_faults():
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


def _slot_rows(slot, n_failed):
    return [{"episode_id": f"EPF{i}", "slot_et": slot, "status": "FAILED", "notes": "all models failed for bench: Claude 401 | attempts=1", "updated": core.iso()} for i in range(n_failed)]


def test_a_slot_whose_two_tries_failed_in_an_outage_is_given_up_with_a_day_left(monkeypatch):
    """FAULT (the month loses a long video to a one-hour outage): production starts PRODUCE_AHEAD_HOURS (30 h) before a slot and a failed try is
    started again at the next tick, so an outage of about an hour spends both tries (manage.py _produce_slot: `tries < 2`, then `if tries >= 2:
    continue`). The slot is then given up although a whole day is left before it; the failed try is adopted only by the NEXT week's slot - this
    week publishes no long video and the month misses its count."""
    now = core.now_utc(); slot = MG.next_slots(1, after=now + dt.timedelta(hours=20))[0]
    monkeypatch.setattr(MG, "now_utc", lambda: slot - dt.timedelta(hours=24))
    monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None: [slot, slot + dt.timedelta(days=7)])
    monkeypatch.setattr(MG.G, "can_start_episode", lambda: (True, ""))
    s = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert MG._produce_slot(_slot_rows(s, 1)) == s, "control: with one failed try the slot is started again"
    eps = _slot_rows(s, 2)
    got = MG._produce_slot(eps)
    print(f"JOB15 month: slot {s}, 24 h ahead, two failed tries -> {got!r}")
    assert got == s, f"the slot {s} is given up 24 hours before it after two failed tries in an outage (returned {got!r})"


def test_the_failed_tries_note_says_what_failed(monkeypatch):
    """FAULT (he is told that something stopped, never what): three failed tries in a row bring ONE mail in three days (manage.failure_watch) - but
    its lines are only 'A video: stopped before it was finished' (manage.py _failed_words, FACE2 T6): not that Anthropic refused the key or that fal
    ran out of money, and no Recharge or key link to tap. He cannot act on it."""
    for i in range(3):
        core.store().append("Episodes", [{"episode_id": f"EPF{i}", "slot_et": f"2026-12-1{i}T14:00:00Z", "status": "FAILED", "title": f"Video {i}",
                                          "notes": "all models failed for bench: Claude 401: invalid x-api-key | attempts=2", "updated": core.iso()}])
    mails = []
    monkeypatch.setattr(MG.NT, "mail", lambda kind, subject, html=None, **k: mails.append((kind, subject, html or k.get("html"))) or "A1")
    MG.failure_watch(); MG.failure_watch()
    print(f"JOB15 failed tries note: {mails}")
    assert len(mails) == 1, f"{len(mails)} mails for one run of failures"
    body = str(mails[0][2]).lower()
    assert any(w in body for w in ("anthropic", "claude", "key", "recharge")), f"the note does not say what failed: {mails[0][2]}"

"""Job 91 (1): WARNINGS THAT ARRIVE. Meta's reason for a refused message reaches its WA_Outbox row; in a pause, after the quiet hours, the queued
cards of a balance, a key or a credit that ends and of a stopped pipeline are delivered; such a card may start a WhatsApp message, one a day for
all of them together."""
import datetime as dt, json, os, re, shutil, subprocess
import pytest
from whatifs import core, notify as NT, wa as WA, manage as MG
from tests.test_v94b import _enc, KEY
from tests.test_v12_owner import _wire, _mailbox, _window

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_worker_passes_metas_code_and_title_on():
    if not shutil.which("node"): pytest.skip("node not installed")
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "--test-name-pattern", "JOB91-1", "mission_control/test_worker.mjs"],
                       capture_output=True, text=True, timeout=120, cwd=ROOT)
    out = r.stdout + r.stderr
    assert r.returncode == 0 and re.search(r"(?m)^# pass 1$", out) and re.search(r"(?m)^# fail 0$", out), out[-800:]


def test_the_reason_of_a_refused_message_is_written_on_its_row(monkeypatch):
    monkeypatch.setenv("WA_RELAY_KEY", KEY); lines = []
    monkeypatch.setattr(WA, "log", lambda m, lvl="INFO", *a, **k: lines.append(m))
    st = core.store(); st.append("WA_Outbox", [{"ts": core.iso(), "wamid": "wamid.X1", "action_id": "A1", "kind": "alarm", "status": "sent"}])
    WA.handle_inbound(json.dumps(_enc({"messages": [], "statuses": [{"id": "wamid.X1", "status": "failed", "code": 131047, "title": "Re-engagement message"}]})))
    row = next(r for r in st.rows("WA_Outbox") if r["wamid"] == "wamid.X1")
    assert (row["status"], row["error_code"], row["error_title"]) == ("failed", "131047", "Re-engagement message")
    assert [m for m in lines if "131047" in m] == ["WhatsApp marked a message failed: code 131047, Re-engagement message"]      # one line


def _queued(kind, text):
    aid = NT.send(kind, text, tier="now", default="nothing changes", dedupe_key=f"{kind}|job91")
    core.store().update("Owner_Actions", "id", aid, {"status": "QUEUED"}); return aid


def _status(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["status"]


def test_a_pause_delivers_the_money_and_key_cards_only_after_the_quiet_hours(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("NOTIFY_NOW_MAX_PER_DAY", "5"); _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False)
    quiet = [True]; monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: quiet[0])
    money = _queued("recharge", "Recharge fal: the balance is at USD 0.")
    other = _queued("title_pick", "Pick a title for the next film.")
    setting("PAUSED", "TRUE")
    assert MG.tick()["action"] == "paused" and _status(money) == "QUEUED"                  # in the quiet hours nothing goes
    quiet[0] = False
    assert MG.tick()["action"] == "paused"
    assert _status(money) == "OPEN" and _status(other) == "QUEUED"                         # the money card arrives, the rest waits for the pause's end
    assert any("Recharge fal" in s for s in box)


def test_one_whatsapp_message_a_day_for_all_the_warnings_together(monkeypatch, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # the count of each kind's own roads; the law of few messages (1 Jan 2027, item 1882, it ships TRUE) has tests/test_messages_1jan.py
    setting("TWO_SCREENS_ON", "TRUE"); setting("NOTIFY_NOW_MAX_PER_DAY", "5"); bodies = _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    NT.send("recharge", "Recharge fal: the balance is at USD 0.", tier="now", default="nothing changes", dedupe_key="recharge|fal|job91")
    NT.send("credit_expiry", "The free credit ends on Friday.", tier="now", default="nothing changes", dedupe_key="credit_expiry|job91")
    told = [r for r in core.store().rows("WA_Outbox") if r.get("wamid")]
    assert len(bodies) == 1 and len(told) == 1                                              # the first one starts a message, the second waits for tomorrow
    NT.send("title_pick", "Pick a title.", tier="now", default="nothing changes", dedupe_key="title_pick|job91")
    assert len(bodies) == 1                                                                 # an ordinary card still starts none

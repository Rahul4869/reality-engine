"""WHATSAPP AT ITS TRUE PRICE, AND ITS ACCOUNT'S CURRENCY (22 Dec 2026). Meta's rupee rate file for India: a delivered utility or service message Rs 0.115, with
India's 18% GST Rs 0.136 - not the made-up Rs 1.0 that would have stopped his "Needs you" list from the 100th message of a month. From 1 January 2027 Meta may no
longer deliver for accounts of Indian businesses that are not in rupees: the pipeline reads its own account's currency. Each test was RED on the commit before. Fake mode, no live call."""
import pytest
import requests

from whatifs import core, costguard as CG, dash as DS, manage as MG, notify as NT, publish as PUB, settle as SET, wa as WA
from whatifs.core import iso

ACCOUNT = "100200300400500"      # an invented id: it must reach no log and no card

def st(): return core.store()
def _live(): return {r.get("key"): str(r.get("value", "")) for r in st().rows("Settings")}
def _booked(n, inr=1.0, basis="template"): st().append("Cost_Log", [{"ts": iso(), "episode_id": "owner", "item": "whatsapp", "provider": "meta", "units": 1, "inr": inr, "role": "needs", "basis": basis}] * n)

@pytest.fixture
def out(setting, monkeypatch):
    """His two screens on, one decision waiting, the wire and the mail recorded."""
    setting("TWO_SCREENS_ON", "TRUE"); setting("NEEDS_LIST_ON", "TRUE"); setting("SETTLE_ON", "TRUE"); sent = []
    monkeypatch.setattr(WA, "_wire", lambda body: sent.append(("whatsapp", body)) or f"wamid.T{len(sent)}"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": sent.append(("mail", str(subj))) or True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); return sent

def _decision(): return NT.send("org_lever", "The month's plan needs your OK.", [("Approve", "APPROVE x")])

# ------------------------------------------------------------------ a, b. the price and its one-time move
def test_the_price_is_metas_rate_with_indias_gst():
    assert core.DEFAULTS["PRICE_WA_UTILITY_INR"][0] == core.DEFAULTS["PRICE_WA_SERVICE_INR"][0] == "0.14" and round(0.115 * 1.18, 2) == 0.14
    assert all("0.115" in core.DEFAULTS[k][1] and "GST" in core.DEFAULTS[k][1] and "CEILING" not in core.DEFAULTS[k][1] for k in ("PRICE_WA_UTILITY_INR", "PRICE_WA_SERVICE_INR"))

@pytest.mark.parametrize("written", ["1.0", "1", "1.00"])
def test_a_cell_that_holds_one_moves_once(written, monkeypatch):
    said = []; monkeypatch.setattr(MG, "log", lambda m, lvl="INFO": said.append((lvl, m)))
    for k in ("PRICE_WA_UTILITY_INR", "PRICE_WA_SERVICE_INR"): core.set_setting(k, written)
    assert MG.waprice_upgrade(st()) == ["PRICE_WA_UTILITY_INR", "PRICE_WA_SERVICE_INR"] and _live()["PRICE_WA_UTILITY_INR"] == _live()["PRICE_WA_SERVICE_INR"] == "0.14"
    core.set_setting("PRICE_WA_UTILITY_INR", "1"); assert MG.waprice_upgrade(st()) == [] and _live()["PRICE_WA_UTILITY_INR"] == "1"      # run once: a 1 he types later is his
    assert [lvl for lvl, _m in said] == ["INFO"]

def test_a_price_he_typed_stays(monkeypatch):
    said = []; monkeypatch.setattr(MG, "log", lambda m, lvl="INFO": said.append((lvl, m)))
    core.set_setting("PRICE_WA_UTILITY_INR", "2.5"); core.set_setting("PRICE_WA_SERVICE_INR", "1.0")
    assert MG.waprice_upgrade(st()) == ["PRICE_WA_SERVICE_INR"] and _live()["PRICE_WA_UTILITY_INR"] == "2.5"
    assert [m for lvl, m in said if lvl == "WARN" and "2.5" in m and "PRICE_WA_UTILITY_INR" in m], said

def test_the_move_runs_at_both_places_where_the_others_do():
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: waprice_upgrade(st)") == src.count("try: usdinr_upgrade(st)") == 2

# ------------------------------------------------------------------ c. the stop counts the messages at today's price
def test_december_booked_at_one_rupee_does_not_keep_his_list_quiet(out, setting):
    """150 delivered templates stand in Cost_Log at Rs 1.0 = Rs 150 booked against his Rs 100: the list was dead to the 31st."""
    _booked(150); core.set_setting("PRICE_WA_UTILITY_INR", "1.0"); assert WA.over_cap()
    MG.waprice_upgrade(st()); core.set_setting("WA_LAST_INBOUND_AT", ""); _decision(); out.clear()
    m = CG.owner_messages(); assert (m["templates"], m["spent"]) == (150, 21.0) and not WA.over_cap(), m
    assert WA.push("needs") and [k for k, _b in out] == ["whatsapp"] and not [r for r in st().rows("Owner_Actions") if r["kind"] == "wa_cap"]
    assert len([r for r in st().rows("Cost_Log") if r.get("item") == "whatsapp" and float(r["inr"]) == 1.0]) == 150      # the rows are the record: not rewritten

def test_800_templates_stop_the_list_and_one_row_says_so(out):
    _booked(800, 0.1); _decision(); out.clear()                                    # Rs 80 booked: only the count at today's price reaches his Rs 100
    assert CG.owner_messages()["spent"] == 112.0 and WA.over_cap() and WA.push("needs") == WA.push("morning", text="Morning") == "" and out == []
    assert len([r for r in st().rows("Owner_Actions") if r["kind"] == "wa_cap"]) == 1

def test_only_the_replies_above_the_free_ones_cost(setting):
    setting("WA_SERVICE_FREE_PER_MONTH", "10"); _booked(10, 0, "service"); assert CG.owner_messages()["spent"] == 0
    _booked(5, 1.0, "service"); m = CG.owner_messages(); assert (m["spent"], m["replies"], m["free_left"]) == (0.7, 15, 0), m

# ------------------------------------------------------------------ d. the account's currency
class _Reply:
    def __init__(self, body, code=200): self.body, self.status_code = body, code
    def json(self): return self.body

@pytest.fixture
def meta(out, monkeypatch):
    """Meta's answer, planted; every call recorded."""
    monkeypatch.setenv("WA_TOKEN", "t"); monkeypatch.setenv("WA_WABA_ID", ACCOUNT)
    class M: pass
    M.calls, M.said, M.body, M.code = [], [], {"currency": "INR", "id": ACCOUNT}, 200
    def get(url, **k):
        M.calls.append((url, k))
        if isinstance(M.body, Exception): raise M.body
        return _Reply(M.body, M.code)
    monkeypatch.setattr(requests, "post", lambda *a, **k: pytest.fail("nothing is ever sent to Meta here: the currency is only read"))
    monkeypatch.setattr(WA, "log", lambda m, lvl="INFO": M.said.append((lvl, str(m)))); M.look = lambda: WA.currency_watch(get=get); return M

def _cards(): return [r for r in st().rows("Owner_Actions") if r["kind"] == "wa_currency"]

def test_an_account_in_rupees_says_nothing_and_is_read_every_day(meta, out):
    assert meta.look() == "INR" and _cards() == [] and out == [] and len(meta.calls) == 1
    url, k = meta.calls[0]; assert url == f"https://graph.facebook.com/{core.S('WA_GRAPH_VERSION')}/{ACCOUNT}" and k["params"] == {"fields": "currency"} and k["headers"] == {"Authorization": "Bearer t"}
    assert meta.look() == "INR" and len(meta.calls) == 2 and _cards() == [] and out == [] and meta.said == []      # one free read a daily job, no line for a good one

def test_dollars_are_one_card_by_mail_and_dashboard_and_never_said_twice(meta, out, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # the mail of before item 1882 (1 Jan 2027): under the law this card stands on the dashboard alone (notify.ON_BOARD)
    meta.body = {"currency": "USD", "id": ACCOUNT}; assert meta.look() == "USD"
    c = _cards(); assert len(c) == 1 and "USD" in c[0]["text"] and "1 January 2027" in c[0]["text"] and ACCOUNT not in str(c[0]), c
    assert "say yes in your chat" in NT.phone_lines(c[0]["text"], 3, 300)[0][1]                                        # a mail and a phone show its first lines only: what he does stands there
    assert [x for k, x in out if k == "mail"] and c[0]["id"] in {r["id"] for r in NT.waiting()} and c[0]["id"] in str(DS.build_snapshot()["needs"]) and c[0]["expires_at"] == ""
    n = len(out); meta.look(); assert len(_cards()) == 1 and len(out) == n                     # a second read: none
    st().update("Owner_Actions", "id", c[0]["id"], {"status": "ANSWERED", "answer": "OK"})
    meta.look(); assert [r["status"] for r in _cards()] == ["ANSWERED"] and len(out) == n       # he tapped Done: not said again while it stands
    assert not [m for _l, m in meta.said if ACCOUNT in m]

def test_the_card_leaves_by_itself_when_the_account_is_in_rupees(meta):
    meta.body = {"currency": "USD"}; meta.look(); assert SET.run() == 0 and len(NT.waiting()) == 1
    meta.body = {"currency": "INR"}; meta.look(); assert SET.run() == 1 and _cards()[0]["status"] == "ANSWERED"

@pytest.mark.parametrize("body, code", [({"id": ACCOUNT}, 200), ({"error": {"code": 100, "message": f"Unsupported get request. Object with ID '{ACCOUNT}' does not exist"}}, 400),
                                        (requests.ConnectionError(f"https://graph.facebook.com/v27.0/{ACCOUNT}?fields=currency"), 0), ([], 200), ({"currency": None}, 200)],
                         ids=["no_field", "an_error", "no_line", "not_an_answer", "empty"])
def test_what_cannot_be_read_is_one_log_line_and_no_card(meta, out, body, code):
    meta.body, meta.code = body, code; assert meta.look() == "" and _cards() == [] and out == []
    assert len(meta.said) == 1 and "currency" in meta.said[0][1] and not any(c in meta.said[0][1] for c in (ACCOUNT, "graph.facebook")), meta.said


def test_with_no_key_it_is_one_line_too_and_no_call(meta, monkeypatch):
    monkeypatch.delenv("WA_WABA_ID"); assert meta.look() == "" and meta.calls == [] and len(meta.said) == 1

def test_the_daily_job_reads_it_in_a_pause_too(setting, monkeypatch):
    seen = []; monkeypatch.setattr(WA, "currency_watch", lambda *a, **k: seen.append(1)); setting("PAUSED", "TRUE"); MG.learn(); MG.learn(); assert seen == [1, 1]      # once each daily job

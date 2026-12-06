"""PATCH2 lane S (self-growing): PATCH2's fixes to PATCH1's self-growing lane, each with a test that fails when the fix is put back. S1: a model id is
found WHOLE on a price page (drift.near). S2: a changed retirement date is marked as said only when the card that stands holds it (steward.watch).
S4: a price fault inside the timeout row's guard never replaces the timeout (models._unread_row); the no-replacement mark is cleared when a
replacement appears, so a later loss of that replacement is said again (steward.watch). Fake mode, no network, no sleep, every clock passed in.
Benches copied from tests/test_patch1_selfgrow.py and tests/test_patch1_money.py."""
import datetime as dt, json
import pytest, requests
from whatifs import core, steward as ST, notify as NT, publish as PUB, drift as DR, models as M

UTC = dt.timezone.utc
T0 = dt.datetime(2026, 12, 2, 6, 0, tzinfo=UTC)                         # a Wednesday of ISO week 2026-W49
D = dt.timedelta(days=1)
HERO = "fal-ai/kling-video/v2.5-turbo/pro/image-to-video"
STILL = "fal-ai/flux/schnell"
ALT = "fal-ai/flux/dev"                                                  # a second still rung (the S4 test adds it to the ladder)
LADDER = json.dumps({"hero": [{"id": HERO, "usd": 0.35}], "living": [{"id": "code-motion", "usd": 0}], "still": [{"id": STILL, "usd": 0.006}], "premium": [{"id": "fal-ai/flux-pro/v1.1", "usd": 0.08}]})
URL = "https://platform.claude.com/docs/en/about-claude/pricing"
PRICED = "For 5s video your request will cost $0.35"


@pytest.fixture(autouse=True)
def _bench(setting, monkeypatch):
    setting("MODEL_LADDERS", LADDER); setting("FAL_HERO_MODEL", HERO); setting("PRICE_KLING_USD", "0.35"); setting("FAL_STILL_MODEL", STILL)
    setting("MODEL_STEWARD_ON", "TRUE"); setting("MODEL_UPGRADE_SCOUT_ON", "TRUE"); setting("MODEL_AUTO_UPGRADE_ON", "TRUE"); setting("MODEL_SCOUT_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)


def _keyed(key): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == key]


def _plain(url): return "" if "explore" in url else PRICED              # fal's listing is empty; every model page states a price and no date


def _dated(day):
    """fal's pages with ONE retirement notice, on the still model's own page (the words steward.parse_page reads)."""
    return lambda url: "" if "explore" in url else (f"<h5>This endpoint will be deprecated on {day}.</h5>" if url.endswith(STILL) else PRICED)


def _dead_still(setting): setting("MODEL_HEALTH", json.dumps({STILL: {"status": "dead", "note": "fal submit 404: application not found"}}))


def _cost_rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]


# ------------------------------------------------------------------ S1: the id is found whole
def test_a_model_id_is_found_whole_on_a_price_page():
    """drift.near: an id that is the START of a longer id ("acme-opus-5" in "acme-opus-5-5") never takes that row's prices - with PATCH1's bare
    substring it did, and verify_price kept the neighbour model's price. The id at the end of a longer id is no match either; a dated row of the
    same id, and the id in quotes, still count."""
    short, whole = "acme-opus-5", "acme-opus-5-5"
    page = "Model | Input | Output\n" + whole + " | $5 / MTok | $25 / MTok"
    assert DR.near(page, [whole], 5, 25) is True
    assert DR.near(page, [short], 5, 25) is False                                                       # the prefix id on the longer id's row
    assert DR.near("acme-opus-5.5 | $5 | $25", [short], 5, 25) is False and DR.near("acme-flash-lite | $1 | $4", ["acme-flash"], 1, 4) is False
    assert DR.near("big-acme-opus-5 | $5 | $25", [short], 5, 25) is False
    assert DR.near("`acme-opus-5` | $5 | $25", [short], 5, 25) is True and DR.near("acme-opus-5-20261001 | $5 | $25", [short], 5, 25) is True
    ok = {"in": 5, "out": 25, "url": URL}
    assert DR.verify_price(short, ok, fetch=lambda u: page) is None and DR.verify_price(whole, ok, fetch=lambda u: page)["out"] == 25


# ------------------------------------------------------------------ S2: a new retirement date while the first card is still open
def test_a_new_retirement_date_is_said_even_when_the_old_card_was_still_open(setting):
    """steward.watch: the first 'no replacement' card (the model is dead) is still OPEN when fal states a retirement date. notify returns that open
    row and writes nothing, so the date is NOT marked as said (PATCH1 marked it, and the date was never said). Once the old card is answered, the
    next watch says the date - one new row - and says it once."""
    _dead_still(setting)
    ST.watch(fetch=_plain, now=T0)
    rows = _keyed(f"noreplace|{STILL}")
    assert len(rows) == 1 and rows[0]["status"] == "OPEN" and ST.health()[STILL]["noreplace"] == "dead", rows
    ST.watch(fetch=_dated("December 10, 2026"), now=T0 + D)                                             # 7 days ahead: inside MODEL_SWITCH_LEAD_DAYS
    assert len(_keyed(f"noreplace|{STILL}")) == 1 and ST.health()[STILL]["noreplace"] == "dead", (_keyed(f"noreplace|{STILL}"), ST.health()[STILL])
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "ANSWERED", "answer": "Discuss"})
    ST.watch(fetch=_dated("December 10, 2026"), now=T0 + 2 * D)
    rows = _keyed(f"noreplace|{STILL}")
    assert len(rows) == 2 and "retires on 2026-12-10" in rows[1]["text"] and ST.health()[STILL]["noreplace"] == "2026-12-10", (rows, ST.health()[STILL])
    ST.watch(fetch=_dated("December 10, 2026"), now=T0 + 3 * D)
    assert len(_keyed(f"noreplace|{STILL}")) == 2                                                       # said once


# ------------------------------------------------------------------ S4: the two PATCH1 guards that had no failing test
def test_the_no_replacement_mark_is_cleared_when_a_replacement_appears(setting):
    """steward.watch (PATCH1 C2, `e.pop("noreplace")`): a dead still model with no next rung is said once; a next rung appears - a plan is made and
    the mark is cleared; that rung stops working too - the dead model with no replacement is said AGAIN (with the mark kept it never was)."""
    _dead_still(setting)
    ST.watch(fetch=_plain, now=T0)
    rows = _keyed(f"noreplace|{STILL}")
    assert len(rows) == 1 and ST.health()[STILL]["noreplace"] == "dead", rows
    core.store().update("Owner_Actions", "id", rows[0]["id"], {"status": "ANSWERED", "answer": "Discuss"})
    setting("MODEL_LADDERS", json.dumps({**json.loads(LADDER), "still": [{"id": STILL, "usd": 0.006}, {"id": ALT, "usd": 0.006}]}))
    s = ST.watch(fetch=_plain, now=T0 + 7 * D)
    assert s["planned"]["still"]["to"] == ALT and "noreplace" not in ST.health()[STILL], (s, ST.health()[STILL])
    h = ST.health(); h[ALT]["status"] = "dead"; ST._save(h)                                             # the new rung stops working as well
    ST.watch(fetch=_plain, now=T0 + 14 * D)
    rows = _keyed(f"noreplace|{STILL}")
    assert len(rows) == 2 and rows[1]["status"] == "OPEN" and ST.health()[STILL]["noreplace"] == "dead", (rows, ST.health()[STILL])


def test_a_timeout_row_whose_price_cannot_be_read_never_hides_the_timeout(monkeypatch):
    """models._unread_row "never raises" (PATCH1 A2): a Claude call times out on the read and the price look-up of its timeout row raises - the
    caller still gets the ReadTimeout (never the price error) and no row is written; a Cost_Log that cannot be written is swallowed the same way."""
    def timed_out(body, headers): raise requests.exceptions.ReadTimeout("read timed out")
    monkeypatch.setattr(M, "_post", timed_out); monkeypatch.setattr(M, "model", lambda role: "fake-sonnet-1")
    monkeypatch.setattr(M, "claude_usd", lambda *a, **k: 1 / 0)
    with pytest.raises(requests.exceptions.ReadTimeout): M._claude("sonnet", "sys", "p " * 800, 500, None, False, "EPU1")
    assert _cost_rows("EPU1") == []
    def down(*a, **k): raise RuntimeError("the cost log is down")
    monkeypatch.setattr(M, "cost", down)
    assert M._unread_row("claude_sonnet", "anthropic", 0.01, "EPU1", "fake-sonnet-1", 400) is None

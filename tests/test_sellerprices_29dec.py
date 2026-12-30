"""Seller price pages (29 Dec 2026): Anthropic's public pricing page, read weekly under Google's laws: a rise at
once, a fall on two days, a deep fall by his tap, a bad page costs nothing and is told after three days. The voice
seller's list is read by the tool scout under the same laws."""
import datetime as dt, json, os, sys
import pytest
from whatifs import core
from whatifs.core import S

UTC = dt.timezone.utc
MON = dt.datetime(2026, 12, 28, 6, 0, tzinfo=UTC)
NEXT_MON = dt.datetime(2027, 1, 4, 6, 0, tzinfo=UTC)
OPUS = "claude" + "-" + "opus-5-5"
SONNET = "claude" + "-" + "sonnet-5-5"
HAIKU = "claude" + "-" + "haiku-5-5"

REAL_PRICING = """
## Model pricing
The following table shows pricing for all Claude models:
| Model | Base input tokens | 5m cache writes | 1h cache writes | Cache hits and refreshes | Output tokens |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Claude Fable 5.2 | $8 / MTok | $10 / MTok | $16 / MTok | $0.20 / MTok<sup>1</sup> | $40 / MTok |
| Claude Mythos 5.2 ([limited availability](https://support.claude.com/articles/14604842)) | $8 / MTok | $10 / MTok | $16 / MTok | $0.20 / MTok<sup>1</sup> | $40 / MTok |
| Claude Fable 5.1 | $10 / MTok | $12.50 / MTok | $20 / MTok | $0.25 / MTok<sup>1</sup> | $50 / MTok |
| Claude Mythos 5.1 ([limited availability](https://support.claude.com/articles/14604842)) | $10 / MTok | $12.50 / MTok | $20 / MTok | $0.25 / MTok<sup>1</sup> | $50 / MTok |
| Claude Fable 5 | $10 / MTok | $12.50 / MTok | $20 / MTok | $1 / MTok | $50 / MTok |
| Claude Mythos 5 ([limited availability](https://support.claude.com/articles/14604842)) | $10 / MTok | $12.50 / MTok | $20 / MTok | $1 / MTok | $50 / MTok |
| Claude Opus 5.6 | $4 / MTok | $5 / MTok | $8 / MTok | $0.20 / MTok<sup>2</sup> | $20 / MTok |
| Claude Opus 5.5 | $4 / MTok | $5 / MTok | $8 / MTok | $0.20 / MTok<sup>2</sup> | $20 / MTok |
| Claude Opus 5 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Opus 4.8 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Opus 4.7 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Opus 4.6 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Opus 4.5 | $5 / MTok | $6.25 / MTok | $10 / MTok | $0.50 / MTok | $25 / MTok |
| Claude Opus 4.1 ([retired, except on Claude Models on Google Cloud (Google managed) and Bedrock](https://platform.claude.com/docs/en/about-claude/model-deprecations)) | $15 / MTok | $18.75 / MTok | $30 / MTok | $1.50 / MTok | $75 / MTok |
| Claude Opus 4 ([retired, except on Claude Models on Google Cloud (Google managed)](https://platform.claude.com/docs/en/about-claude/model-deprecations)) | $15 / MTok | $18.75 / MTok | $30 / MTok | $1.50 / MTok | $75 / MTok |
| Claude Sonnet 5.6 | $2 / MTok | $2.50 / MTok | $4 / MTok | $0.10 / MTok<sup>2</sup> | $10 / MTok |
| Claude Sonnet 5.5 | $2 / MTok | $2.50 / MTok | $4 / MTok | $0.10 / MTok<sup>2</sup> | $10 / MTok |
| Claude Sonnet 5 | $2 / MTok<sup>3</sup> | $2.50 / MTok | $4 / MTok | $0.20 / MTok | $10 / MTok<sup>3</sup> |
| Claude Sonnet 4.6 | $3 / MTok | $3.75 / MTok | $6 / MTok | $0.30 / MTok | $15 / MTok |
| Claude Sonnet 4.5 ([retired, except on Amazon Bedrock (bedrock-runtime)](https://platform.claude.com/docs/en/about-claude/model-deprecations)) | $3 / MTok | $3.75 / MTok | $6 / MTok | $0.30 / MTok | $15 / MTok |
| Claude Sonnet 4 ([retired, except on Claude Models on Google Cloud (Google managed)](https://platform.claude.com/docs/en/about-claude/model-deprecations)) | $3 / MTok | $3.75 / MTok | $6 / MTok | $0.30 / MTok | $15 / MTok |
| Claude Haiku 5.5 (for prompts up to 100,000 tokens) | $0.10 / MTok | $0.125 / MTok | $0.20 / MTok | $0.01 / MTok | $0.50 / MTok |
| Claude Haiku 5.5 (for prompts over 100,000 tokens) | $0.50 / MTok | $0.625 / MTok | $1 / MTok | $0.05 / MTok | $2.50 / MTok |
| Claude Haiku 4.5 | $1 / MTok | $1.25 / MTok | $2 / MTok | $0.10 / MTok | $5 / MTok |
"""


def at(t):
    for m in [m for k, m in sys.modules.items() if k.startswith("whatifs") and hasattr(m, "now_utc")]:
        m.now_utc = lambda t=t: t


def _mrow(name, v):
    return (f"| {name} | ${v[0]:g} / MTok | ${v[2]:g} / MTok | ${v[3]:g} / MTok | ${v[4]:g} / MTok | ${v[1]:g} / MTok |")


def anth_page(opus=None, sonnet=None, haiku=None):
    o = opus or (4.0, 20.0, 5.0, 8.0, 0.2)
    s = sonnet or (2.0, 10.0, 2.5, 4.0, 0.1)
    h = haiku or (0.1, 0.5, 0.125, 0.2, 0.01)
    done = set()
    out = []
    for line in REAL_PRICING.splitlines():
        if line.startswith("| Claude Opus 5.5 |") and "Opus" not in done:
            out.append(_mrow("Claude Opus 5.5", o)); done.add("Opus")
        elif line.startswith("| Claude Sonnet 5.5 |") and "Sonnet" not in done:
            out.append(_mrow("Claude Sonnet 5.5", s)); done.add("Sonnet")
        elif line.startswith("| Claude Haiku 5.5 ") and "Haiku" not in done:
            out.append(_mrow("Claude Haiku 5.5", h)); done.add("Haiku")
        else:
            out.append(line)
    return "# Pricing\n\n" + "\n".join(out) + "\n"


def told(kind="scout_price"):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


@pytest.fixture
def seller(monkeypatch, setting):
    from whatifs import drift as DR, models as M
    setting("DRIFT_ON", "TRUE")
    monkeypatch.setenv("ANTHROPIC_KEY", "made-up"); monkeypatch.setenv("FAL_KEY", "made-up")
    core.store().replace("Models", [{"role": "opus", "provider": "anthropic", "model": OPUS, "chosen_at": "t"},
                                    {"role": "sonnet", "provider": "anthropic", "model": SONNET, "chosen_at": "t"},
                                    {"role": "haiku", "provider": "anthropic", "model": HAIKU, "chosen_at": "t"}])
    core.store().replace("Settings", [r for r in core.store().rows("Settings") if r.get("key") not in ("MODEL_PRICES",)])
    rows = {OPUS: {"in": 4.0, "out": 20.0, "read": .05, "w5": 1.25, "w1h": 2.0},
            SONNET: {"in": 2.0, "out": 10.0, "read": .05, "w5": 1.25, "w1h": 2.0},
            HAIKU: {"in": .1, "out": .5, "read": .1, "w5": 1.25, "w1h": 2.0}}
    setting("MODEL_PRICES", json.dumps(rows)); setting("PRICE_BATCH_DISCOUNT", "0.5")
    state = {"anth": anth_page(), "asked": 0}
    def fetch(url):
        state["asked"] += 1
        state.setdefault("urls", []).append(url)
        if "platform.claude.com" in url:
            if not url.endswith(".md"): raise OSError("not the markdown form: " + url)
            if state["anth"] is None: raise OSError("no page")
            return state["anth"]
        raise OSError("unknown page " + url)
    monkeypatch.setattr("whatifs.sellerprices._fetch", fetch)
    return state


def look(t, now=MON):
    from whatifs import sellerprices as SP
    at(now)
    return SP.read(now)


def test_anthropic_prices_are_read_and_take_a_rise_at_once(seller, monkeypatch):
    from whatifs import sellerprices as SP, models as M
    assert look(MON) == ""
    assert all(u.endswith(".md") for u in seller["urls"] if "claude.com" in u), seller["urls"]
    p = M.prices("opus", OPUS)
    assert (p["in"], p["out"], p["read"], p["w5"], p["w1h"]) == pytest.approx((4.0, 20.0, .05, 1.25, 2.0))
    assert S("PRICE_ELEVEN_V4_USD_1K", float) == pytest.approx(.08) and S("PRICE_ELEVEN_TURBO_USD_1K", float) == pytest.approx(.04)
    # The next weekly reading: Anthropic's Opus up counts at once.
    seller["anth"] = anth_page(opus=(5.0, 25.0, 6.25, 10.0, .5))
    said = look(NEXT_MON, NEXT_MON)
    assert "Opus" in said or "opus" in said.lower()
    p = M.prices("opus", OPUS)
    assert (p["in"], p["out"]) == pytest.approx((5.0, 25.0))
    assert S("PRICE_OPUS_IN", float) == pytest.approx(5.0) and S("PRICE_OPUS_OUT", float) == pytest.approx(25.0)
    assert len(told()) >= 1


def test_a_bad_page_changes_nothing_and_is_told_after_three_silent_days(seller, monkeypatch):
    from whatifs import sellerprices as SP, models as M
    look(MON)
    before = M.prices("sonnet", SONNET)
    seller["anth"] = None
    for d in (4, 5, 6):
        day = dt.datetime(2027, 1, d, 6, tzinfo=UTC)
        assert look(day, day) == "" and not told()
    assert M.prices("sonnet", SONNET) == before
    day = dt.datetime(2027, 1, 7, 6, tzinfo=UTC)
    look(day, day)
    cards = [r for r in told() if "three days" in r["text"]]
    assert cards and "Anthropic" in cards[0]["text"]


def test_a_deep_fall_is_his_tap_and_his_yes_takes_it_over_at_the_next_reading(seller, monkeypatch):
    from whatifs import sellerprices as SP, models as M, notify as NT
    # First reading establishes the shipped baseline.
    look(MON)
    seller["anth"] = anth_page(opus=(1.0, 5.0, 1.25, 2.0, .1))       # 75% less
    for d in range(4, 11):
        day = dt.datetime(2027, 1, d, 6, tzinfo=UTC)
        look(day, day)
    cards = [r for r in told() if "Opus" in r["text"] and "less" in r["text"]]
    assert cards, [r["text"] for r in told()]
    c = cards[0]
    assert M.prices("opus", OPUS)["in"] == pytest.approx(4.0)       # not taken by itself
    yes = next(v for _l, v in json.loads(c["buttons"]) if v.endswith("YES"))
    NT.answer(c["id"], yes)
    look(dt.datetime(2027, 1, 11, 8, tzinfo=UTC), dt.datetime(2027, 1, 11, 8, tzinfo=UTC))
    assert M.prices("opus", OPUS)["in"] == pytest.approx(1.0)


def test_read_is_weekly_and_requires_the_sellers_key(seller, monkeypatch):
    from whatifs import sellerprices as SP
    look(MON); n = seller["asked"]
    look(dt.datetime(2026, 12, 29, 6, tzinfo=UTC), dt.datetime(2026, 12, 29, 6, tzinfo=UTC))
    assert seller["asked"] == n
    monkeypatch.delenv("ANTHROPIC_KEY"); monkeypatch.delenv("FAL_KEY")
    day = dt.datetime(2027, 1, 5, 6, tzinfo=UTC)
    assert SP.read(day) == "" and seller["asked"] == n


def test_a_batch_phrase_does_not_change_the_batch_discount(seller, monkeypatch):
    from whatifs.core import S
    before = S("PRICE_BATCH_DISCOUNT", float)
    seller["anth"] = "# Pricing\n\nBatch API: 90% off the standard price.\n"
    look(MON)
    assert S("PRICE_BATCH_DISCOUNT", float) == before


def test_an_unreadable_MODEL_PRICES_is_not_replaced_by_one_row(seller, monkeypatch):
    from whatifs.core import S
    from whatifs import core
    core.set_setting("MODEL_PRICES", "not json at all")
    look(MON)
    assert S("MODEL_PRICES", str) == "not json at all"


def test_a_dated_model_id_and_a_linked_name_are_found_on_the_page():
    from whatifs import sellerprices as SP
    page = anth_page()
    assert SP.anthropic_page(page, HAIKU + "-20261101")["in"] == pytest.approx(0.1)
    linked = page.replace("| Claude Opus 5.5 |", "| [Claude Opus 5.5](https://platform.claude.com/x) |")
    assert SP.anthropic_page(linked, OPUS)["out"] == pytest.approx(20.0)

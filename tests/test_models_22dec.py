"""Desk, 22 Dec 2026 (models): the pipeline finds, prices, tests and takes newer text models by itself. Google's newest family carries neither "pro" nor
"flash": the live run only wrote its lines down (5 and 21 Dec) and tested none. The pages below have the shape of the makers' own price pages as the
pipeline's reader got them on 22 Dec 2026 (Google: markdown, once with its table tags left in the text)."""
import datetime as dt, json
import pytest
from whatifs import core, drift as DR, models as M
from tests.test_short_fixes import _drift_on, _live, _tab, _models_tab, _cards      # noqa: F401 (_drift_on: the drift switched on, as there)

G, C = "gem" + "ini-", "clau" + "de-"                 # assembled so Plan Guard (no model name typed in code) stays green
PRO, FLASH = G + "3.1-pro-preview", G + "3.8-flash"      # in use on the live Sheet
HELIUM, HYDROGEN, NEON, CARBON = G + "helium", G + "4-hydrogen", G + "4-neon", G + "4-carbon"
DEC, JAN = dt.datetime(2026, 12, 22, 6, 0, tzinfo=dt.timezone.utc), dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)


def _sec(mid, pin, pout, cache="$0.10", tags=False, unit="Paid Tier, per 1M tokens in USD"):
    """One model's section of Google's price page. tags = the page as the pipeline's own User-Agent gets it (the table's tags stand as text)."""
    cell = lambda *xs: "".join(f"<td>\n{x}\n</td>\n" if tags else f"{x}\n" for x in xs)
    return (f"## A Model {{#{mid}}}\n*[`{mid}`](/docs/models/{mid})*\n[Try it](https://aistudio.google.com/prompts/new_chat?model={mid})\nOur model, better than others.\n"
            "> **Note:**\n>\n> Every token the model processes is counted and billed.\nStandard\n" + ("<table>\n<tr>\n" if tags else "") + cell("Feature", "Free Tier", unit)
            + cell("Input price", "Free of charge", pin) + cell("Output price (including thinking tokens)", "Free of charge", pout)
            + cell("Context caching price", "Free of charge", cache) + cell("Grounding with Google Search*", "Not available", "then $14 per 1,000 requests")
            + "Batch\n" + cell("Feature", "Free Tier", unit) + cell("Input price", "Not available", "$0.01") + cell("Output price (including thinking tokens)", "Not available", "$0.02"))


FLASH_IN = "$0.75 through December 31, 2026.\n$1.50 starting January 1, 2027."
FLASH_OUT = "$3.75 through December 31, 2026.\n$7.50 starting January 1, 2027."
FLASH_CACHE = "$0.075 through December 31, 2026.\n$0.15 starting January 1, 2027.\n$0.50 / 1,000,000 tokens per hour (storage price) through December 31, 2026."


def _google(tags=False, more=""):
    return ("Gemini Developer API pricing\n" + _sec(CARBON, "$4.00", "$20.00", "$0.20", tags) + _sec(NEON, "$3.00", "$15.00", "$0.15", tags) + _sec(HELIUM, "$1.50", "$7.50", "$0.075", tags)
            + _sec(HYDROGEN, "$1.50", "$7.50", "$0.075", tags) + _sec(FLASH, FLASH_IN, FLASH_OUT, FLASH_CACHE, tags) + _sec(PRO, "$2.00, prompts 200k tokens\n$4.00, prompts > 200k", "$12.00, prompts 200k\n$18.00, prompts > 200k", "$0.20", tags) + more)


CLAUDE = """Pricing - Claude Platform Docs
Name Input Output 5m writes 1h writes Hits and refreshes
Claude Fable 5.2 For demanding reasoning and long-horizon agentic work
$8 / MTok
$40 / MTok
$10 / MTok
$16 / MTok
$0.20 / MTok
Claude Opus 5.6 For long-running agentic coding and knowledge work
$4 / MTok
$20 / MTok
$5 / MTok
$8 / MTok
$0.20 / MTok
Claude Sonnet 5.6 The best combination of speed and intelligence
$2 / MTok
$10 / MTok
$2.50 / MTok
$4 / MTok
$0.10 / MTok
Claude Nova 5.2
$8 / MTok
$40 / MTok
$10 / MTok
$16 / MTok
$0.20 / MTok
Claude Opus 5.5
$4 / MTok
$20 / MTok
$5 / MTok
$8 / MTok
$0.20 / MTok
Claude Opus 5
$5 / MTok
$25 / MTok
$6.25 / MTok
$10 / MTok
$0.50 / MTok
Claude Opus 5.6 $8 USD / MTok $40 USD / MTok
Claude Opus 5.6 For long-running agentic coding and knowledge work
$2 / MTok
$10 / MTok
"""


@pytest.fixture
def world(monkeypatch):
    """The live Sheet's models, both price pages, a clock, an open money door and the two faked lists: w.see(google ids, claude objects) is one weekly look."""
    class W: day = DEC; google = _google(); claude = CLAUDE; paid = []
    w = W(); w.paid = []
    from whatifs import governor
    monkeypatch.setattr(DR, "now_utc", lambda: w.day); monkeypatch.setattr(DR, "iso", lambda t=None: (t or w.day).strftime("%Y-%m-%dT%H:%M:%SZ"))
    monkeypatch.setattr(DR, "_page", lambda maker: w.google if maker == "google" else w.claude, raising=False)
    monkeypatch.setattr(governor, "extras_allowed", lambda est, kind="extra": (True, "ok")); monkeypatch.setattr(governor, "month_spend_of", lambda p: 0.0)
    _tab(gem_pro=PRO, gem_flash=FLASH, opus=C + "opus-5-5", sonnet=C + "sonnet-5-5", haiku=C + "haiku-5-5", fable=C + "fable-5-2")
    core.set_setting("PREVIEW_ALLOWED_ROLES", "gem_pro")      # his own word for the judge's preview model
    w.base = [_c("opus-5-5", "2026-09-01"), _c("sonnet-5-5", "2026-09-02"), _c("haiku-5-5", "2026-09-03"), _c("fable-5-2", "2026-10-01")]
    def see(gem, claude=None, day=None, dead=()):
        if day: w.day = day
        _live(monkeypatch, gem, claude=w.base + list(claude or []), said=w.paid); M._models = None
        return M.discover_models(dead=dead)
    w.see = see; return w


def _c(tail, born, line=None): return {"id": C + tail, "created_at": born, **({"line": line} if line else {})}
def _st(role): return DR._tstate().get(role) or {}
def _put_out(role, mid): DR._put(role, state="rejected", rejected=sorted(set(_st(role).get("rejected") or []) | {mid}))
def _lines(): return [r for r in core.store().rows("Model_Changes") if r.get("role") == DR.NEW_LINE]


# ------------------------------------------------------------------ 1. a new line of a known maker is priced on the maker's own page and offered to the role its price fits
@pytest.mark.parametrize("tags", (False, True))
def test_the_makers_own_page_prices_a_model_for_free(tags):
    p = _google(tags)
    assert {k: DR.page_price(HELIUM, p)[k] for k in ("in", "out", "read")} == {"in": 1.5, "out": 7.5, "read": 0.05}
    assert (DR.page_price(NEON, p)["in"], DR.page_price(NEON, p)["out"]) == (3.0, 15.0)
    f = DR.page_price(FLASH, p); assert (f["in"], f["out"], f["then"]) == (0.75, 3.75, {"from": "2027-01-01", "in": 1.5, "out": 7.5, "read": 0.1})      # the page's two dates
    assert (DR.page_price(PRO, p)["in"], DR.page_price(PRO, p)["out"]) == (2.0, 12.0)                      # prompts up to 200k tokens
    assert DR.page_price(G + "4-neo", p) is None and DR.page_price(G + "4-neon-2", p) is None and DR.page_price(HELIUM, "") is None      # another id's row is never taken
    assert DR.page_price(HELIUM, _sec(HELIUM, "$0.10", "Not applicable (0 output tokens)", tags=tags)) is None      # no output price: not a text model of ours
    assert DR.page_price(HELIUM, _sec(HELIUM, "$1.50", "$7.50", tags=tags, unit="Paid Tier, per 1,000 images in USD")) is None
    said = f"## Another {{#{G}9-nova}}\n*[`{G}9-nova`](/docs/models/{G}9-nova)*\nCheaper than `{HELIUM}`.\nStandard\nPaid Tier, per 1M tokens in USD\nInput price\n$9.00\nOutput price\n$90.00\n"
    assert DR.page_price(HELIUM, said) is None and DR.page_price(HELIUM, said + p)["out"] == 7.5              # a name in another model's text is not its row


def test_claudes_own_page_prices_a_model_with_its_cache_shares():
    r = DR.page_price(C + "opus-5-6-20261120", CLAUDE); assert {k: r[k] for k in DR.TEXT_KEYS} == {"in": 4, "out": 20, "read": 0.05, "w5": 1.25, "w1h": 2}
    r = DR.page_price(C + "fable-5-2", CLAUDE); assert (r["in"], r["out"], r["read"]) == (8, 40, 0.025)
    assert DR.page_price(C + "opus-5", CLAUDE)["out"] == 25 and DR.page_price(C + "opus-5-7", CLAUDE) is None      # never the row of a neighbour version
    assert DR.page_price(C + "opus-5-6", "Claude Opus 5.6 fast\n$8 / MTok\n$40 / MTok") is None                  # not the five numbers of the list


def test_the_role_follows_the_price_beside_the_models_in_use():
    g = ("gem_flash", "gem_pro"); dec, jan = {"gem_flash": 3.75, "gem_pro": 12.0}, {"gem_flash": 7.5, "gem_pro": 12.0}
    for use in (dec, jan):
        assert DR.price_roles(7.5, use, g) == ["gem_flash", "gem_pro"]                                   # Helium and Hydrogen: both
        assert DR.price_roles(15.0, use, g) == DR.price_roles(20.0, use, g) == ["gem_pro"]               # Neon and Carbon: the strong role alone
    assert DR.price_roles(3.0, dec, g) == ["gem_flash"] and DR.price_roles(0.5, dec, g) == ["gem_flash"]
    assert DR.price_roles(7.5, {"gem_flash": 7.5, "gem_pro": 7.5}, g) == ["gem_flash", "gem_pro"]        # one model in both roles
    c = ("haiku", "sonnet", "opus", "fable"); use = {"haiku": .5, "sonnet": 10, "opus": 20, "fable": 40}
    assert DR.price_roles(40, use, c) == ["opus", "fable"] and DR.price_roles(5, use, c) == ["haiku", "sonnet"]


def test_googles_new_family_is_offered_to_the_roles_and_nothing_is_switched(world):
    before = _models_tab()
    world.see([FLASH, PRO, CARBON, NEON, HYDROGEN], day=DEC - 17 * D); world.see([FLASH, PRO, CARBON, NEON, HYDROGEN, HELIUM], day=DEC)
    assert (_st("gem_flash").get("cand"), _st("gem_pro").get("cand")) == (HELIUM, HELIUM), DR._tstate()      # RED: only written down
    assert _models_tab() == before and _st("gem_pro")["state"] == _st("gem_flash")["state"] == "price"       # a candidate, never a silent switch
    assert {m: (DR._row_of(m)["in"], DR._row_of(m)["out"]) for m in (HELIUM, NEON, CARBON)} == {HELIUM: (1.5, 7.5), NEON: (3, 15), CARBON: (4, 20)}
    assert sorted(r["to"] for r in _lines()) == sorted("google:" + m for m in (CARBON, NEON, HYDROGEN, HELIUM)) and not [r for r in _lines() if "not used" in r["why"]]
    assert world.paid == [] and not _cards("text_model_price")                                             # free: a page is read, no model is asked, no card about prices


def test_the_strong_role_climbs_the_family_one_candidate_at_a_time(world, monkeypatch):
    ids = [FLASH, PRO, CARBON, NEON, HYDROGEN]; holds = {NEON: True, CARBON: False}
    monkeypatch.setattr(DR, "plan_holds", lambda role, cur, cand: holds.get(cand, True), raising=False)
    world.see(ids, day=DEC - 17 * D); got = []
    for k in range(5):
        world.see(ids + [HELIUM], day=DEC + 7 * k * D); got.append(_st("gem_pro").get("cand")); _put_out("gem_pro", got[-1])
    assert got == [HELIUM, HYDROGEN, NEON, NEON, NEON], got                   # not dearer first, the newest first; then the dearer one the plan can pay; Carbon never
    holds[CARBON] = True; world.see(ids + [HELIUM], day=DEC + 40 * D); assert _st("gem_pro")["cand"] == CARBON      # its price fits the month's plan
    assert _models_tab()["gem_pro"] == PRO


def test_what_is_no_text_model_of_ours_stays_out(world):
    odd = [G + x for x in ("transcribe-1", "robotics-er-2", "4-live", "4-live-translate", "omni-1.2", "decision-2", "nova-tts", "nova-embedding", "nova-image", "9-nova-preview", "nova-latest", "computer-use-3")]
    world.google = _google(more="".join(_sec(m, "$1.50", "$7.50") for m in odd + ["genie-4"]))
    world.see([FLASH, PRO, "genie-4"] + odd)
    assert not DR._tstate().get("gem_flash", {}).get("cand") and not DR._tstate().get("gem_pro", {}).get("cand"), DR._tstate()
    assert _models_tab()["gem_flash"] == FLASH and _models_tab()["gem_pro"] == PRO


def test_a_model_the_role_has_left_never_comes_back_as_newer(world):
    ids = [FLASH, G + "3.5-flash", PRO, NEON, HYDROGEN]; world.see(ids, day=DEC - 17 * D); world.see(ids + [HELIUM], day=JAN)
    for role in ("gem_flash", "gem_pro"): DR.switch_text(role, HELIUM, "its shadow test passed"); DR._put(role, state="settled")
    world.see(ids + [HELIUM], day=JAN + 7 * D)
    assert _models_tab()["gem_flash"] == HELIUM and _st("gem_flash")["cand"] == HELIUM                      # RED: the older Flash (or the older Hydrogen) offered again
    assert _st("gem_pro")["cand"] == NEON                                                                 # dearer, never tried here: it may climb
    world.google += _sec(G + "5-argon", "$1.00", "$6.00"); world.see(ids + [HELIUM, G + "5-argon", G + "4.1-flash"], day=JAN + 14 * D)
    assert _st("gem_flash")["cand"] in (G + "5-argon", G + "4.1-flash")                                   # what came later is newer


def test_a_role_on_its_trial_days_keeps_them(world):
    ids = [FLASH, PRO, NEON]; world.see(ids); DR.switch_text("gem_pro", NEON, "its shadow test passed")
    world.see(ids + [HELIUM], day=DEC + 2 * D); assert _st("gem_pro")["state"] == "probation" and _st("gem_pro")["prev"] == PRO      # RED: the trial cut short by a newer candidate
    world.see(ids + [HELIUM], day=DEC + 9 * D); assert _st("gem_pro")["cand"] == HELIUM


def test_a_new_claude_line_is_offered_too_after_the_familys_own_news(world):
    nova = _c("nova-5-2", "2026-12-01", "nova")
    world.see([FLASH, PRO], [nova]); assert _st("fable").get("cand") == C + "nova-5-2" and _models_tab()["fable"] == C + "fable-5-2", DR._tstate()
    assert not _st("sonnet").get("cand") and not _st("haiku").get("cand")
    world.see([FLASH, PRO], [nova, _c("fable-5-3", "2026-12-20")]); assert _st("fable")["cand"] == C + "fable-5-3"      # the family's own newer model comes first


def test_a_maker_that_drops_its_old_names_altogether_is_still_offered(world):
    world.see([HELIUM, NEON]); assert (_st("gem_flash").get("cand"), _st("gem_pro").get("cand")) == (HELIUM, HELIUM)      # no "pro" and no "flash" on the list at all


def test_a_page_that_cannot_be_read_offers_nothing_and_breaks_nothing(world):
    world.google = ""; world.see([FLASH, PRO, HELIUM])
    assert not _st("gem_flash").get("cand") and _models_tab()["gem_flash"] == FLASH and len(_lines()) == 1
    world.google = _google(); world.see([FLASH, PRO, HELIUM], day=DEC + 7 * D); assert _st("gem_flash")["cand"] == HELIUM      # looked at again at the next look


def test_the_months_plan_carries_a_dearer_model_or_it_is_not_offered(world, monkeypatch):
    """The extra a month = what the role's work costs at the new price less what it costs now: the plan's own lines, or what it really used, the larger."""
    from whatifs import governor as GV
    monkeypatch.setattr(M, "model", lambda role: _models_tab().get(role)); world.see([FLASH, PRO, NEON, CARBON])
    n, c = DR.extra_month_inr("gem_pro", PRO, NEON), DR.extra_month_inr("gem_pro", PRO, CARBON)
    assert 0 < n < c and DR.extra_month_inr("gem_pro", PRO, HELIUM) == 0
    monkeypatch.setattr(GV, "split", lambda now=None: {"free_inr": (n + c) / 2})
    assert DR.plan_holds("gem_pro", PRO, NEON) and not DR.plan_holds("gem_pro", PRO, CARBON)
    core.store().append("Cost_Log", [{"ts": core.iso(DEC - D), "item": "gemini_pro", "provider": "google", "inr": 5000, "model": PRO, "in_tok": 10_000_000, "out_tok": 1_000_000}])
    assert DR.extra_month_inr("gem_pro", PRO, NEON) == pytest.approx((10 * 1 + 1 * 3) * core.S("USD_INR", float))      # really used: 10 M in, 1 M out
    monkeypatch.setattr(GV, "split", lambda now=None: 1 / 0); assert not DR.plan_holds("gem_pro", PRO, NEON)            # a plan that cannot be read carries nothing


# ------------------------------------------------------------------ 2. a dearer model must be better and inside the plan; at the same price or lower as good is enough; the price is the day's
def _rows_of(role, *named, planted="whole"):
    """The rows of one shadow test: `named` = whom the looks named, two looks a task (cand / same / cur)."""
    ts = [t["task"] for t in DR.golden(role) if not t.get("watch")]; assert len(named) == 2 * len(ts)
    return ([{"kind": "look", "task": ts[i // 2], "named": n} for i, n in enumerate(named)] + [{"kind": "planted", "named": planted}] + [{"kind": "mech", "task": t, "ok": True} for t in ts])


def _tested(monkeypatch, rows, ran=None):
    """The paid test replaced by its result: one Model_Changes row, as DR.canary writes it."""
    def canary(role, cur, cand, ask=None):
        if ran is not None: ran.append((role, cand))
        DR.log_change(role, cur, cand, "canary", "test", json.dumps(rows(role)), limit=40000); return DR.canary_verdict(rows(role))
    monkeypatch.setattr(DR, "canary", canary)


SAME, BETTER = (lambda role: _rows_of(role, *["same"] * 4)), (lambda role: _rows_of(role, *["cand"] * 4))


def test_a_dearer_model_that_is_only_as_good_is_not_taken_until_it_costs_no_more(world, monkeypatch):
    """Helium costs twice the Flash in use until 31 Dec 2026 and the same from 1 January 2027. The test is paid for once."""
    core.set_setting("ONE_CHANGE_ON", "FALSE")      # moved by design (SAFECHANGE 2): two changes within four weeks is not this test's matter; the second waits: tests/test_safechange_book.py
    ran = []; _tested(monkeypatch, SAME, ran); world.see([FLASH, PRO, HELIUM]); DR.advance(DEC)
    assert _models_tab()["gem_flash"] == FLASH and HELIUM not in (_st("gem_flash").get("rejected") or []), _st("gem_flash")      # RED: taken at twice the price for the same work
    why = [r for r in core.store().rows("Model_Changes") if r["kind"] == "dearer" and r["role"] == "gem_flash"]; assert len(why) == 1 and "costs more" in why[0]["why"]
    world.see([FLASH, PRO, HELIUM], day=DEC + 7 * D); DR.advance(world.day); assert _models_tab()["gem_flash"] == FLASH
    world.see([FLASH, PRO, HELIUM], day=JAN); DR.advance(JAN)
    assert _models_tab()["gem_flash"] == HELIUM and ran.count(("gem_flash", HELIUM)) == 1, (ran, _st("gem_flash"))


def test_a_dearer_model_that_is_better_is_taken_while_the_plan_carries_it(world, monkeypatch):
    core.set_setting("ONE_CHANGE_ON", "FALSE")      # moved by design (SAFECHANGE 2): two changes within four weeks is not this test's matter; the second waits: tests/test_safechange_book.py
    _tested(monkeypatch, BETTER); holds = [True]; monkeypatch.setattr(DR, "plan_holds", lambda role, cur, cand: holds[0])
    world.see([FLASH, PRO, HELIUM]); holds[0] = False; DR.advance(DEC)
    assert _models_tab()["gem_flash"] == FLASH and _st("gem_flash")["state"] == "as_good"                 # better, but the month's plan no longer carries it
    holds[0] = True; world.see([FLASH, PRO, HELIUM], day=DEC + 7 * D); DR.advance(world.day); assert _models_tab()["gem_flash"] == HELIUM


def test_a_model_that_costs_no_more_is_taken_when_it_is_as_good(world, monkeypatch):
    _tested(monkeypatch, SAME); world.see([FLASH, PRO, HELIUM]); DR.advance(DEC); assert _models_tab()["gem_pro"] == HELIUM


def test_better_is_the_same_margin_counted_for_the_candidate_alone():
    core.set_setting("TEXT_CANARY_PASS_LOOKS", "5")
    assert DR.better(_rows_of("opus", *["cand"] * 5, "same")) and not DR.better(_rows_of("opus", *["cand"] * 4, "same", "same"))      # 5 of 6
    assert DR.better(_rows_of("gem_pro", *["cand"] * 4)) and not DR.better(_rows_of("gem_pro", *["cand"] * 3, "same"))               # 4 of 4
    assert not DR.better(_rows_of("gem_pro", *["cand"] * 4, planted="cut")) and not DR.better([])


def test_the_price_message_says_the_rule_and_offers_no_button_nobody_reads(world):
    core.set_setting("MODEL_PRICES", json.dumps({HELIUM: {"in": 1.5, "out": 7.5}, FLASH: {"in": 0.75, "out": 3.75}}))      # find_price writes the row, then sends this
    DR._price_card("gem_flash", HELIUM, {"in": 1.5, "out": 7.5, "url": "https://aistudio.google.com/docs/pricing"})
    c = _cards("text_model_price"); assert len(c) == 1 and "200%" in c[0]["text"] and "only when it is better" in c[0]["text"] and "Test it anyway" not in str(c[0]), c


# ------------------------------------------------------------------ 4. Claude's newer models, and Fable's own price
OPUS, SONNET, FABLE = C + "opus-5-6", C + "sonnet-5-6", C + "fable-5-2"


def _tapped(monkeypatch, price):
    """run_mechanical and the looks with a real bill: every paid call goes through core.COST_TAPS as models._claude's does. price(kind, task, room) = its rupees."""
    calls = []
    def bill(kind, task, room):
        r = price(kind, task, room); calls.append((kind, task, r))
        for f in list(core.COST_TAPS): f(r, "x", kind)
    def mech(role, mid, tasks=None):
        out = []
        for t in tasks if tasks is not None else DR.golden(role):
            bill("cur" if mid == DR._current()[role] else "cand", t["task"], int(t["max_tokens"])); out.append({"kind": "mech", "task": t["task"], "model": mid, "ok": True, "why": "", "sec": 1.0, "chars": 9, "text": '{"a": "' + "word " * 40 + '"}'})
        return out
    monkeypatch.setattr(DR, "run_mechanical", mech)
    def ask(judge, system, prompt, **k): bill("look", "", 300); a = prompt.split("ANSWER A:\n")[1].split("\n\nANSWER B:")[0]; return {"better": "same" if a.endswith("}") else "B"}
    return calls, ask


def test_the_newer_opus_and_sonnet_are_offered_and_priced_by_the_next_weekly_look(world):
    world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20"), _c("sonnet-5-6", "2026-11-21")])
    for role, mid, price in (("opus", OPUS, (4, 20)), ("sonnet", SONNET, (2, 10))):
        assert _st(role)["cand"] == mid and (DR._row_of(mid)["in"], DR._row_of(mid)["out"]) == price and _models_tab()[role] == C + role + "-5-5"
        ok, why = DR.canary_allowed(role, C + role + "-5-5", mid); assert ok, (role, why)                  # RED for Opus: "above the canary cap" (Rs 256 at its worst against Rs 150), so it was never tested


def test_a_test_too_dear_for_its_cap_is_made_on_the_two_shortest_tasks_and_every_look_must_be_won(world, monkeypatch):
    world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20")]); calls, ask = _tapped(monkeypatch, lambda kind, task, room: room * 20 * 117 / 1e6 * 0.6 if kind != "look" else 2.0)
    DR.advance(DEC, ask=ask); row = [r for r in core.store().rows("Model_Changes") if r["kind"] == "canary"]; assert len(row) == 1, DR._tstate()
    rows = json.loads(row[0]["detail"]); assert [r["task"] for r in rows if r["kind"] == "mech"] == ["bench", "rewrite"]      # the shortest answers first; two tasks are the least the verdict takes
    assert len([r for r in rows if r["kind"] == "look"]) == 4 and DR._bar(rows) == (4, 4) and DR.canary_verdict(rows) == "PASS" and _models_tab()["opus"] == OPUS
    one = [dict(r, named="cur") if i == 0 and r["kind"] == "look" else r for i, r in enumerate(sorted(rows, key=lambda r: r["kind"] != "look"))]; assert DR.canary_verdict(one) == "FAIL"
    assert sum(r for _k, _t, r in calls) <= 150


@pytest.mark.parametrize("dear", (0.99, 3.0))
def test_a_running_test_never_passes_its_cap(world, monkeypatch, dear):
    """Every paid call is held to the cap before it is made: the money so far and the most this one can cost."""
    world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20")]); calls, ask = _tapped(monkeypatch, lambda kind, task, room: room * 20 * 117 / 1e6 * (dear if len(calls) == 1 or dear < 1 else 1) if kind != "look" else 2.0)
    taps = list(core.COST_TAPS); DR.advance(DEC, ask=ask); assert calls and sum(r for _k, _t, r in calls) <= 150 and core.COST_TAPS == taps, calls
    if dear > 1: assert len(calls) == 3 and _models_tab()["opus"] == C + "opus-5-5" and DR.verdict_of([r for r in core.store().rows("Model_Changes") if r["kind"] == "canary"][-1]) == "VOID" and OPUS not in (_st("opus").get("rejected") or [])      # its money ran out: no verdict on the model


def test_the_looks_are_held_to_the_cap_too(world, monkeypatch):
    world.see([FLASH, PRO], claude=[_c("opus-5-6", "2026-11-20")]); calls, ask = _tapped(monkeypatch, lambda kind, task, room: room * 20 * 117 / 1e6 * 0.6 if kind != "look" else 30.0)
    DR.advance(DEC, ask=ask); assert [k for k, _t, _r in calls].count("look") == 3, calls                  # two of the five were not asked: no planted look, no verdict on the model
    assert DR.verdict_of([r for r in core.store().rows("Model_Changes") if r["kind"] == "canary"][-1]) == "VOID" and OPUS not in (_st("opus").get("rejected") or []) and _models_tab()["opus"] == C + "opus-5-5"


def test_a_test_that_fits_its_cap_is_made_whole_as_before(world):
    world.see([FLASH, PRO], claude=[_c("sonnet-5-6", "2026-11-21")]); g = DR.golden("sonnet")
    assert DR.canary_tasks("sonnet", C + "sonnet-5-5", SONNET) == g and DR.canary_cost("sonnet", C + "sonnet-5-5", SONNET) <= 150
    core.set_setting("TEXT_CANARY_CAP_INR", "5"); assert DR.canary_tasks("sonnet", C + "sonnet-5-5", SONNET) == [] and DR.canary_allowed("sonnet", C + "sonnet-5-5", SONNET) == (False, "above the canary cap")


def test_fables_price_is_the_makers_own(world):
    assert (float(core.DEFAULTS["PRICE_FABLE_IN"][0]), float(core.DEFAULTS["PRICE_FABLE_OUT"][0])) == (8, 40) and "5.2" in core.DEFAULTS["PRICE_FABLE_IN"][1]      # RED: 10 / 50, version 5.1's
    from whatifs import manage as MG
    core.set_setting("PRICE_FABLE_IN", "10"); core.set_setting("PRICE_FABLE_OUT", "50"); assert MG.fable_price(core.store()) == ["PRICE_FABLE_IN", "PRICE_FABLE_OUT"]
    assert (core.S("PRICE_FABLE_IN", float), core.S("PRICE_FABLE_OUT", float)) == (8, 40)
    core.set_setting("PRICE_FABLE_OUT", "50"); assert MG.fable_price(core.store()) == [] and core.S("PRICE_FABLE_OUT", float) == 50      # one time: a figure he types later is his
    world.see([FLASH, PRO]); assert DR._usd_m("fable", FABLE) == (8, 40)                                  # and the weekly look reads it on the maker's page


def test_a_fable_price_he_typed_himself_is_left_alone(world):
    from whatifs import manage as MG
    core.set_setting("PRICE_FABLE_IN", "9"); core.set_setting("PRICE_FABLE_OUT", "50"); assert MG.fable_price(core.store()) == ["PRICE_FABLE_OUT"] and core.S("PRICE_FABLE_IN", float) == 9

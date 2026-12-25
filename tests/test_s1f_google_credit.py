"""Help desk 3 ruling 9 (19 Dec 2026; his items 826-830: Gemini Ultra from January, its USD 40 a month of Google developer credit used in full):
THE GOOGLE CREDIT LINE - the lines billed wholly by Google (DUET/FIT_JOB_34A.md section 4, A3) are covered up to his claimed credit a month,
modelled on the Claude credit's cover (org/finance.cover), in his own spend and in the month's plan, so the bridge stops cutting motion for money
the credit pays. (a) its cell GOOGLE_CREDIT_MONTH_INR is 0 until his ONE claim tap; (b) a Google billing or quota error (Google pauses the credit
when the USD 5 prepaid reaches 0) counts it 0 at once and tells him in one plain line; a call that works again lifts the pause; (c) motion seconds
are never cut silently - the money line (governor.yield_tell, every tick) names them. F5 (help desk 3 audit): a form-D picture is planned at its
measured price, USD 0.0503 (the mean of 14 measured sample_pic_google rows of 18 Dec 2026), the money doors keep the maker's bound.
Fake mode, no keys, no network."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, costguard as CG, notify as NT, steward as STW, looks as LK, samplekinds as SK
from whatifs.org import finance as FIN
from tests.test_tools_partb_money import _clock, _real_clock_after      # noqa: F401

NOW = dt.datetime(2027, 1, 10, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture
def jan(setting, monkeypatch):
    _clock(monkeypatch, NOW)                                                                 # P1 B: the planted clock that is put back - a module first imported under a bare lambda kept 10 Jan 2027 for every later test (test_docs_current read January's voice price)
    setting("ACCOUNT_FAULT_ON", "TRUE"); setting("GOOGLE_CREDIT_PAUSED", ""); setting("GOOGLE_CREDIT_PROVEN_AT", "2027-01-05T06:00:00Z"); FIN.forget(); STW._ANSWERED.discard("google")
    return setting

def _row(provider, inr, day="2027-01-05", basis="measured", item="gemini_pro"):
    core.store().append("Cost_Log", [{"ts": f"{day}T08:00:00Z", "episode_id": "EP1", "item": item, "provider": provider, "units": 1, "inr": inr, "basis": basis}])
    FIN.forget(); core._base["v"] = None

def _card(kind):
    return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind and r.get("status") in ("OPEN", "QUEUED")]


def test_a_the_cell_is_0_until_his_claim_and_then_nothing_is_counted(jan):
    assert core.DEFAULTS["GOOGLE_CREDIT_MONTH_INR"][0] == "0" and FIN.google_credit_inr() == 0.0
    _row("google", 120.0)
    assert FIN.google_cover(NOW) == 0.0
    p = G.plan_parts(); assert p["google_inr"] == 0.0 and p["room"] == pytest.approx(G.month_room_inr())


def test_the_google_lines_are_the_wholly_google_billed_ones():
    sd = {l["key"]: l for l in CG.lines("short", fmt="D")}; lg = {l["key"]: l for l in CG.lines("long")}
    want_s = sum(sd[k]["inr"] for k in ("pictures", "stranger", "stranger_ear", "short_hook_score", "film_judge") if k in sd)
    want_l = sum(lg[k]["inr"] for k in ("start_frames", "stranger", "stranger_ear", "drawn_judge", "drawn_turn") if k in lg)
    assert FIN.google_line_inr(list(sd.values())) == pytest.approx(want_s, abs=0.01) and want_s > 0
    assert FIN.google_line_inr(list(lg.values())) == pytest.approx(want_l, abs=0.01) and want_l > 0
    for f in ("A", "B"):                                                                      # another form's pictures are fal's stills: never counted
        assert "pictures" not in {l["key"] for l in CG.lines("short", fmt=f) if FIN.google_line_inr([l])}


def test_after_his_claim_his_spend_and_the_plan_count_the_credit(jan):
    jan("GOOGLE_CREDIT_MONTH_INR", "4680")
    _row("google", 100.0); _row("anthropic", 50.0); _row("google", 70.0, basis="summary"); _row("google", 40.0, day="2026-12-30")
    assert FIN.google_cover(NOW) == pytest.approx(100.0)                                      # this month's own Google rows only
    base = G.month_spend()
    assert G.own_spend_inr(NOW) == pytest.approx(base - FIN.cover(NOW) - FIN.wide_cover(NOW) - 100.0)
    jan("GOOGLE_CREDIT_MONTH_INR", "60"); FIN.forget(); assert FIN.google_cover(NOW) == pytest.approx(60.0)          # at most the credit
    jan("GOOGLE_CREDIT_MONTH_INR", "4680"); FIN.forget()
    p = G.plan_parts(); room = G.month_room_inr()
    gs, gl = G.google_parts()
    assert p["google_inr"] == pytest.approx(min(4680.0, p["n_short"] * gs + p["n_long"] * gl), abs=0.05) and p["google_inr"] > 0
    assert p["room"] == pytest.approx(room + p["google_inr"], abs=0.05)
    jan("GOOGLE_CREDIT_MONTH_INR", "0"); q = G.plan_parts()
    assert q["left"] == pytest.approx(p["left"] - p["google_inr"], abs=0.05)                  # the credit is money the month's plan does not take from his cap


def test_b_a_google_billing_error_counts_it_0_at_once_and_tells_him_once(jan):
    jan("GOOGLE_CREDIT_MONTH_INR", "4680")
    err = RuntimeError("429 RESOURCE_EXHAUSTED: You exceeded your current quota, please check your plan and billing details.")
    STW.tell_account("google", err)
    assert str(core.S("GOOGLE_CREDIT_PAUSED") or "").strip() and FIN.google_credit_inr() == 0.0 and G.plan_parts()["google_inr"] == 0.0
    STW.tell_account("google", err)
    rows = _card("recharge"); assert len(rows) == 1, rows                                    # one line, not two
    t = rows[0]["text"]
    assert "Google paused your Gemini Ultra credit" in t and "counts it as Rs 0" in t and "USD 5" in t, t
    STW.account_ok("google")                                                                  # a Google call works again: the prepaid is above 0
    assert not str(core.S("GOOGLE_CREDIT_PAUSED") or "").strip() and FIN.google_credit_inr() == 4680.0 and not _card("recharge")


def test_b_no_pause_without_a_claimed_credit_and_not_for_a_model_fault(jan):
    STW.tell_account("google", RuntimeError("429 please check your plan and billing details"))
    assert not str(core.S("GOOGLE_CREDIT_PAUSED") or "").strip()                              # nothing claimed: nothing to pause, nothing said about a credit
    jan("GOOGLE_CREDIT_MONTH_INR", "4680")
    STW.tell_account("google", RuntimeError("500 internal error"))
    assert not str(core.S("GOOGLE_CREDIT_PAUSED") or "").strip() and FIN.google_credit_inr() == 4680.0


def test_a_his_claim_tap_sets_the_credit_and_nothing_else_does(jan):
    jan("GOOGLE_CREDIT_CARD_FROM", "2027-01-01")      # item 1414: it ships as never
    assert FIN.google_card(dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)) == ""       # before January: no card
    aid = FIN.google_card(NOW); assert aid and FIN.google_card(NOW) == ""                       # once
    row = _card("google_credit")[0]
    assert "Gemini Ultra" in row["text"] and "Auto-apply" in row["text"] and "USD 5" in row["text"], row["text"]
    btn = json.loads(row["buttons"])[0]
    assert btn == ["Google credit added", "GCREDIT 40"] and len(btn[0]) <= 20
    assert NT.answer(row["id"], "GCREDIT 40", who="wa").startswith(NT.UNDONE) and core.S("GOOGLE_CREDIT_MONTH_INR", float) == 0.0      # only from his dashboard
    row = _card("google_credit")[0]
    out = NT.answer(row["id"], "GCREDIT 40", who="dash")
    assert core.S("GOOGLE_CREDIT_MONTH_INR", float) == round(40 * core.S("USD_INR", float)), out
    assert "Rs 4,680" in out, out


def test_c_a_motion_cut_is_always_told(monkeypatch):
    import inspect
    assert "yield_tell(now)" in inspect.getsource(G.split_tell)                               # every tick
    br = {"gap_inr": 900.0, "reserve_inr": 300.0, "cut_s": 10.0, "clip_s_was": 25.0, "clip_s_max": 15.0, "short_inr": 0.0, "line": 0.03}
    monkeypatch.setattr(G, "yields", lambda now=None: {"off": frozenset(), "bridge": br, "fits": True, "line": 0.03, "variety_usd": 0.0, "hero": 0.035, "step": 0, "short_inr": 600.0})
    sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append(text) or "x")
    G.yield_tell()
    assert sent and "at most 15 s of moving clip in every Short, not 25" in sent[0], sent


def test_f5_a_form_d_picture_is_planned_at_its_measured_price_and_bought_at_its_bound():
    assert LK.MEASURED_USD == {"pic_google": 0.0503}
    assert LK.plan_usd() == 0.0503 and LK.usd() == SK.KINDS["pic_google"]["bound"] == 0.06     # the doors keep the bound
    pics = next(l for l in CG.lines("short", fmt="D") if l["key"] == "pictures")
    assert pics["unit_inr"] == pytest.approx(max(0.0503, LK.plan_usd(False)) * core.S("USD_INR", float), abs=0.001), pics

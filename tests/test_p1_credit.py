"""P1 B - HIS GOOGLE CREDIT COUNTS ONLY WHEN GOOGLE'S BILL SHOWS IT (22 Dec 2026), and January's one raise 23 -> 27. A claim alone counted Rs 4,680
every month for ever: where Google bills his card all the same no error comes, and up to that much was spent past the month. Fake mode, no keys."""
import json
from whatifs import core, governor as G, notify as NT, push as PU, steward as STW
from whatifs.org import finance as FIN
from tests.test_p1_share import month, T, _iso, _price, _room_for, _december_good, _real_clock_after      # noqa: F401 - his Sheet, form D alone, a planted clock


def _claim(month, when="2027-01-02 06:00"):
    month.setting("GOOGLE_CREDIT_CARD_FROM", "2027-01-01"); month.at(when); aid = FIN.google_card(month.now); row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    out = NT.answer(aid, FIN.GOOGLE_CHOICE, who="dash"); assert "Rs 4,680" in out and "once Google's bill shows it" in out, out
    core.store().update("Owner_Actions", "id", aid, {"answered_at": _iso(month.now)}); month.fresh(); return row

def _open(kind="google_proof"): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind and r.get("status") in ("OPEN", "QUEUED")]

def _prove(month, when="2027-01-05 06:00", choice="GPROOF YES"):
    month.at(when); aid = FIN.google_proof_card(month.now); assert aid, when; out = NT.answer(aid, choice, who="dash"); month.fresh(); return out


def test_a_claim_alone_counts_0(month):
    row = _claim(month); assert "from then on" not in row["text"] and "once Google's bill shows it" in row["text"]
    assert core.S("GOOGLE_CREDIT_MONTH_INR", float) == 4680.0 and FIN.google_credit_inr(month.now) == 0.0 == FIN.google_cover(month.now)
    assert G.motion_share()["ahead_inr"] == 0.0 and G.plan_parts()["google_inr"] == 0.0


def test_no_ultra_no_change(month):
    month.at("2027-01-10 06:00"); a = (G.motion_share(), G.plan_parts(), G.split()); assert FIN.google_proof_card(month.now) == "" and not _open()
    month.setting("GOOGLE_CREDIT_PROVEN_AT", "2027-01-05T06:00:00Z"); month.fresh(); assert (G.motion_share(), G.plan_parts(), G.split()) == a      # a proof of no credit is worth nothing


def test_the_proof_is_asked_3_days_after_the_claim_and_counts_on_his_yes(month):
    _claim(month); now = month.at("2027-01-04 06:00"); assert FIN.google_proof_card(now) == ""
    now = month.at("2027-01-05 06:00"); aid = FIN.google_proof_card(now); assert aid and FIN.google_proof_card(now) == "" and len(_open()) == 1      # one card, not two
    row = _open()[0]; assert json.loads(row["buttons"]) == [["Yes", "GPROOF YES"], ["No or not sure", "GPROOF NO"]] and "billing page" in row["text"] and "Rs 0" in row["text"], row
    assert NT.answer(aid, "GPROOF YES", who="wa").startswith(NT.UNDONE) and FIN.google_credit_inr(now) == 0.0 and len(_open()) == 1          # only from his dashboard, as the claim
    base = G.motion_share(); out = NT.answer(aid, "GPROOF YES", who="dash"); assert "January" in out and "Rs 4,680" in out, out
    assert core.S("GOOGLE_CREDIT_PROVEN_AT").startswith("2027-01-05") and FIN.google_credit_inr(now) == 4680.0
    sh = G.share_now(); assert sh["ahead_inr"] > 0 and sh["clips"] > base["clips"] and FIN.google_proof_card(now) == ""                     # the money goes into the clips at once; nothing more is asked


def test_a_no_counts_nothing_and_is_asked_again_at_most_three_times(month):
    _claim(month); assert "no Google credit" in _prove(month, choice="GPROOF NO") and FIN.google_credit_inr(month.now) == 0.0
    month.at("2027-01-08 06:00"); assert FIN.google_proof_card(month.now) == ""
    _prove(month, "2027-01-09 06:30", "GPROOF NO"); _prove(month, "2027-01-13 07:00", "GPROOF NO"); month.at("2027-01-20 06:00"); assert FIN.google_proof_card(month.now) == ""


def test_proof_counts_in_its_calendar_month_only(month):
    _claim(month); _prove(month, "2027-01-29 06:00"); month.at("2027-01-31 23:00"); assert FIN.google_credit_inr(month.now) == 4680.0
    now = month.at("2027-02-01 01:00"); assert FIN.google_credit_inr(now) == 0.0 == FIN.google_credit_inr()                                # three days old, another month: 0
    assert FIN.google_proof_card(now) == ""; assert "February" in _prove(month, "2027-02-04 06:00") and FIN.google_credit_inr(month.now) == 4680.0


def test_a_card_of_last_month_proves_nothing(month):
    _claim(month); month.at("2027-01-30 06:00"); aid = FIN.google_proof_card(month.now); month.at("2027-02-01 06:00")
    out = NT.answer(aid, "GPROOF YES", who="dash"); assert "another month" in out or out.startswith(NT.UNDONE) or not core.S("GOOGLE_CREDIT_PROVEN_AT"), out
    assert not str(core.S("GOOGLE_CREDIT_PROVEN_AT") or "") and FIN.google_credit_inr(month.now) == 0.0


def test_a_billing_error_before_the_proof_is_told_as_any_other(month):
    _claim(month); err = RuntimeError("429 please check your plan and billing details")
    assert FIN.google_pause(err, month.now) is False and not str(core.S("GOOGLE_CREDIT_PAUSED") or "")                                     # nothing is counted: nothing to pause, no word of a credit
    _prove(month); assert FIN.google_pause(err, month.now) is True and FIN.google_credit_inr(month.now) == 0.0
    STW.account_ok("google") if not FIN.google_unpause() else None; assert FIN.google_credit_inr(month.now) == 4680.0


# ------------------------------------------------------------------ January's one raise
def _january(month, clips_at_27, day="2027-01-10 08:00"):
    """January decided at 23, his credit claimed and proven, and the room that gives `clips_at_27` clips a Short at 27."""
    month.at("2027-01-01 08:00"); assert PU.jan_count() == 23 and str(PU.jan_decision()["status"]) == "23"
    month.setting("GOOGLE_CREDIT_MONTH_INR", "4680"); month.setting("GOOGLE_CREDIT_PROVEN_AT", day[:10] + "T06:00:00Z"); now = month.at(day)
    month.room(1e6); ahead = G.motion_share(now, 27)["ahead_inr"]; month.room(_room_for(_price(clips_at_27) + 1, 27, now) - ahead); month.fresh(); PU._RAISE_NO.clear(); return now

def test_jan_raise_needs_proof_by_15_and_9_clips(month):
    _january(month, 8); assert PU.jan_count() == 23 and PU.jan_decision(PU.JAN_RAISE) is None                                             # eight clips at 27: the money stays in the clips
    _january(month, 9); assert PU.jan_count() == 27 and PU.jan_count() == 27                                                       # nine: raised, once
    rows = [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "push" and r.get("feature") in ("jan_count", "jan_raise")]
    assert [(r["feature"], r["status"]) for r in rows] == [("jan_count", "23"), ("jan_raise", "27")] and json.loads(rows[1]["evidence"])["clips_at_27"] == 9
    said = [t for t in month.told("strategy") if "27 Shorts now" in t]; assert len(said) == 1 and "9 moving clips" in said[0], said
    month.at("2027-02-03 08:00"); assert PU.jan_count() == 27                                                                           # January's count as February's carry reads it

def test_jan_raise_not_on_a_proof_after_the_15th_and_not_without_one(month):
    _january(month, 12, "2027-01-16 08:00"); assert PU.jan_raise(month.now) is None and PU.jan_count() == 23                              # stamped on the 16th
    month.setting("GOOGLE_CREDIT_PROVEN_AT", ""); month.fresh(); assert PU.jan_raise(month.now) is None and PU.jan_count() == 23
    month.setting("GOOGLE_CREDIT_PROVEN_AT", "2027-01-15T20:00:00Z"); month.fresh(); assert PU.jan_count() == 27                          # stamped on the 15th, read at the next tick

def test_jan_raise_his_own_cells_win(month):
    _january(month, 12); month.setting("PUSH_MONTH_SHORTS", '{"2027-01": 25}'); month.fresh(); assert PU.jan_raise(month.now) is None
    month.setting("PUSH_MONTH_SHORTS", ""); month.setting("PUSH_SHORTS_PER_WEEK", "4"); month.fresh(); assert PU.jan_raise(month.now) is None


def test_his_credit_tap_prints_no_figure(month, capsys):
    _claim(month); out = capsys.readouterr().out
    assert "his Google credit tap" in out and "4680" not in out and "4,680" not in out, out
    core.flush_log(); assert "GOOGLE_CREDIT_MONTH_INR 4680" in " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))

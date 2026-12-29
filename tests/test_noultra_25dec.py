"""L127 (25 Dec 2026; he dropped Google AI Ultra, his item 1414): a one-time move takes the plan of Rs 6,500 off his Sheet and leaves the date of the free Google credit's claim card alone; no word he reads holds
"Ultra" or "6,500"; no limit moves; the freed money is his, not the pipeline's. Fake mode, the clock planted on 2 January 2027, no keys."""
import json, pathlib, re
from whatifs import allin as AI, cellmoves as CM, core, governor as G, manage as MG, notify as NT, plain as PL
from tests.test_money_screen import T, _acts, _page, _spent, _tap, his      # noqa: F401

MINE = "Rs 13,500 of your Rs 20,000 are the pipeline's; the rest is yours."
BAD = re.compile(r"ultra|6,500", re.I)

def _january(box, monkeypatch):
    """His Sheet as it is: the tap made in December, the plan of Ultra and the claim card's date standing; the clock on 2 January 2027."""
    _tap(); core.set_setting("OWN_PLANS_INR", "2027-01=6500"); core.set_setting("GOOGLE_CREDIT_CARD_FROM", "2027-01-01"); box["now"] = T("2027-01-02 06:00")
    monkeypatch.setenv("GITHUB_SHA", "a" * 40); monkeypatch.setenv("GITHUB_REF", "refs/heads/main")

def _cells(): return {r["key"]: str(r["value"]) for r in core.store().rows("Settings")}
def _limits(): return G.cap_inr(), G.cells_most_inr(), core.S("BUDGET_ALL_IN_INR"), core.S("GITHUB_MONTH_MOST_INR"), core.S("BUDGET_FLOOR_INR"), core.S("BUDGET_CEILING_INR"), core.S("MONTH_CAP_OVERRIDES")


def test_the_first_job_takes_the_plan_off_his_sheet_and_no_limit_moves(his, monkeypatch):
    _january(his, monkeypatch); before = _limits()
    assert CM.first_job("tick") is True
    assert core.S("OWN_PLANS_INR") == "2027-01=0" and core.S("GOOGLE_CREDIT_CARD_FROM") == "2027-01-01", (core.S("OWN_PLANS_INR"), core.S("GOOGLE_CREDIT_CARD_FROM"))
    assert _limits() == before and before == (13250.0, 13250, "13500", "250", "13250", "13250", "2026-12=15203"), (before, _limits())
    core.flush_log(); assert "2027-01=6500" in " ".join(str(r.get("message")) for r in core.store().rows("Run_Log"))      # the old value is kept in his log
    stood = _cells(); assert MG.noultra_upgrade(core.store()) == [] and _cells() == stood                                  # never twice

def test_the_move_touches_its_own_cells_only_and_leaves_what_he_changed(his, monkeypatch):
    _january(his, monkeypatch); before = _cells()
    assert MG.noultra_upgrade(core.store()) == ["OWN_PLANS_INR"]; after = _cells()
    assert {k for k in after if after[k] != before.get(k)} == {"OWN_PLANS_INR", "NOULTRA_FLIPS_DONE"} and after["GOOGLE_CREDIT_CARD_FROM"] == "2027-01-01"
    for k, v in (("NOULTRA_FLIPS_DONE", ""), ("OWN_PLANS_INR", ""), ("GOOGLE_CREDIT_CARD_FROM", "2027-03-01")): core.set_setting(k, v)
    assert MG.noultra_upgrade(core.store()) == [] and core.S("OWN_PLANS_INR") == "" and core.S("GOOGLE_CREDIT_CARD_FROM") == "2027-03-01"      # an empty cell and a date of his own stay
    core.set_setting("MONEY_SCREEN_DONE", ""); core.store().replace("Settings", [r for r in core.store().rows("Settings") if r["key"] != "OWN_PLANS_INR"]); core._settings_cache = None
    MG.money_screen_move(core.store()); assert core.S("OWN_PLANS_INR") == "", core.S("OWN_PLANS_INR")                       # the money screen's own move puts no 6500 back

def test_a_sheet_that_ran_the_update_before_gets_the_claim_cards_day_back_once(his, monkeypatch):
    """Update 3 (pull request 79) wrote "never" into GOOGLE_CREDIT_CARD_FROM and stamped its move: the new default alone would never reach that cell."""
    from whatifs.org import finance as FIN
    _january(his, monkeypatch)
    for k, v in (("OWN_PLANS_INR", "2027-01=0"), ("GOOGLE_CREDIT_CARD_FROM", "9999-01-01"), ("NOULTRA_FLIPS_DONE", "2026-12-28T15:00:00Z wrote OWN_PLANS_INR,GOOGLE_CREDIT_CARD_FROM")): core.set_setting(k, v)
    before = _cells(); assert MG.creditcard_upgrade(core.store()) == ["GOOGLE_CREDIT_CARD_FROM"]; after = _cells()
    assert {k for k in after if after[k] != before.get(k)} == {"GOOGLE_CREDIT_CARD_FROM", "CREDITCARD_FLIPS_DONE"} and after["GOOGLE_CREDIT_CARD_FROM"] == "2026-12-31"
    assert FIN.google_card(his["now"])                                                                                     # and the card goes out
    core.set_setting("GOOGLE_CREDIT_CARD_FROM", "9999-01-01"); assert MG.creditcard_upgrade(core.store()) == [] and core.S("GOOGLE_CREDIT_CARD_FROM") == "9999-01-01"      # once: a "never" typed later stays
    core.set_setting("CREDITCARD_FLIPS_DONE", ""); core.set_setting("GOOGLE_CREDIT_CARD_FROM", "2027-03-01"); assert MG.creditcard_upgrade(core.store()) == [] and core.S("GOOGLE_CREDIT_CARD_FROM") == "2027-03-01"

def test_the_first_job_after_the_merge_does_it(his, monkeypatch):
    _january(his, monkeypatch); core.set_setting("GOOGLE_CREDIT_CARD_FROM", "9999-01-01"); core.set_setting("NOULTRA_FLIPS_DONE", "2026-12-28T15:00:00Z wrote none")
    assert CM.first_job("tick") is True and core.S("GOOGLE_CREDIT_CARD_FROM") == "2026-12-31"

def test_the_google_credit_card_goes_out_from_its_day_and_no_ultra(his, monkeypatch):
    from whatifs.org import finance as FIN
    assert core.DEFAULTS["GOOGLE_CREDIT_CARD_FROM"][0] == "2026-12-31"
    _january(his, monkeypatch); CM.first_job("tick")
    his["now"] = T("2027-01-02 06:00"); assert FIN.google_card(his["now"]) and FIN.google_card(his["now"]) == ""
    for when in ("2027-01-05 06:00", "2027-02-04 06:00"):
        his["now"] = T(when); assert FIN.google_card(his["now"]) == "" and FIN.google_proof_card(his["now"]) == "", when
        FIN.month_card(his["now"])
    assert len(_acts("google_credit")) == 1 and not _acts("google_proof")
    assert not [r for r in _acts("month_card") if "credit" in r["text"].lower()], _acts("month_card")

def test_googles_pause_card_never_goes_out_while_no_credit_is_set(his):
    from whatifs.org import finance as FIN
    his["now"] = T("2027-01-05 06:00"); core.set_setting("GOOGLE_CREDIT_MONTH_INR", "0"); core.set_setting("GOOGLE_CREDIT_PROVEN_AT", "2027-01-05T05:00:00Z")
    assert FIN.google_pause(RuntimeError("402 payment required: billing"), his["now"]) is False and not _acts("recharge") and not str(core.S("GOOGLE_CREDIT_PAUSED") or "")

def test_the_money_page_the_cards_and_the_mails_say_the_pipelines_part_and_no_ultra(his, monkeypatch, setting, tmp_path):
    from whatifs import caretaker as CT, costguard as CG
    from whatifs.org import finance as FIN
    _january(his, monkeypatch); CM.first_job("tick"); _spent(his, 9500); monkeypatch.setattr(NT, "_digest_due", lambda now=None: True)
    FIN.google_card(his["now"]); FIN.month_card(his["now"]); CT.advisor(his["now"]); CG.spend_monitor()
    p = AI.month_parts(his["now"]); by = {x["id"]: x for x in p["parts"]}
    assert set(by) == {"ai", "github", "yours"} and by["yours"]["note"] == MINE and by["yours"]["most"] == 6500 and p["most"] == p["total"] == 20000, p
    assert AI.month_sum(his["now"]) == "Your Rs 20,000 for January: AI and services Rs 13,250, GitHub's machines at most Rs 250. " + MINE, AI.month_sum(his["now"])
    assert MINE in AI.card_text() and MINE in AI.done_text()
    _snap, page = _page(None, tmp_path, "noultra", monkeypatch, setting)
    cards = [str(r.get("text")) for r in core.store().rows("Owner_Actions")]
    words = [json.dumps(PL.words(r)) for r in core.store().rows("Owner_Actions")]
    seen = [page["money"], page["home"], AI.card_text(), AI.done_text(), AI.month_sum(his["now"])] + AI.month_lines(his["now"]) + cards + words
    assert len(cards) >= 2 and "the rest is yours" in page["money"]
    assert not [(BAD.search(s).group(0), s[max(0, BAD.search(s).start() - 120):BAD.search(s).start() + 60]) for s in seen if BAD.search(s)]

def test_a_month_before_the_tap_keeps_what_waits_apart_from_what_is_his(his):
    core.set_setting("OWN_PLANS_INR", ""); AI.card(); his["now"] = T("2027-01-05 06:00"); p = AI.month_parts(his["now"])
    assert {x["id"]: x["most"] for x in p["parts"]} == {"ai": 9260, "github": 250, "rest": 3990, "yours": 6500}, p
    assert AI.month_sum(his["now"]).endswith(", kept for your Rs 20,000 tap Rs 3,990. " + MINE), AI.month_sum(his["now"])

def test_the_seeded_words_and_the_requests_titles_hold_no_ultra():
    root = pathlib.Path(__file__).resolve().parents[1]
    from whatifs import truth
    row = next(x for x in json.loads((root / "whatifs/org/seed/owner.json").read_text(encoding="utf-8"))["items"] if x["key"] == "owner.budget_all_in")
    said = json.dumps(row) + PL.words({"kind": "google_credit", "text": "t", "buttons": "[]"})["title"] + next(r["truth"] for r in truth.RETIRED if r["id"] == "old_month_cap")
    assert not BAD.search(said), said

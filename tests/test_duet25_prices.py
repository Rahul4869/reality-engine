"""JOB 25 PART A (7), prices with a date: Google's page and docs/CURRENT/PLATFORM_FACTS.md (row of 2026-11-13) say the Gemini Flash text price
doubles on 1 Jan 2027, and the cells PRICE_GEM_FLASH_IN_2027 / _OUT_2027 (and TTS _2027) hold it; models._flash_cells and tts_gemini switch on that
day. These red tests show the estimates and notes that still read the 2026 cells after the step. Fake mode, faked clock."""
import datetime as dt

import time_machine

from whatifs import core, costguard as CG, models as M, shorts2 as SH, media as MD, scout as SC

JAN2 = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc)


def test_short_first_line_judge_is_budgeted_at_half_its_january_price():
    """From 1 Jan 2027 each Short's first-line judge call is planned at the December Flash price, so the month's plan counts half of what Google bills."""
    with time_machine.travel(JAN2, tick=False):
        pin, pout = M._flash_cells()                                           # the code's own Flash price of the day: 1.5 / 7.5
        assert (pin, pout) == (1.5, 7.5), (pin, pout)
        t = CG.HOOK_JUDGE_TOK
        want = round((t[0] * pin + t[1] * pout) / 1e6 * core.S("USD_INR", float), 4)
        got = CG.hook_call_inr("judge")
        assert abs(got - want) < 1e-6, f"the judge line is planned at Rs {got} a call on 2 Jan 2027; at the Flash price of the day it is Rs {want}"


def test_short_picture_look_door_asks_for_half_the_january_money(monkeypatch):
    """From 1 Jan 2027 the money door of a Short's picture looks is asked for the December Flash price, so it can let looks through that the month cannot pay."""
    asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est: asked.append(est) or (True, "ok"))
    monkeypatch.setattr(MD, "still_usd", lambda w, h: 0.0)                     # only the looks are weighed here
    with time_machine.travel(JAN2, tick=False):
        pin, pout = M._flash_cells()
        look = (pin + pout) * 4000 / 1e6 * core.S("USD_INR", float)
        SH._picture_door([{"i": 0, "src": "picture"}], "DUET25P", False, 1080, 1920)
    want = (1 + SH.PICTURE_FIX_TRIES) * look
    assert asked and abs(asked[0] - want) < 0.01, f"the door was asked for Rs {asked[0]:.2f} on 2 Jan 2027; at the Flash price of the day it is Rs {want:.2f}"


def test_scout_calls_a_cheaper_voice_dearer_after_the_january_step(setting):
    """From 1 Jan 2027 the weekly scout compares a new voice model with the December voice price, so a cheaper voice is reported to him as dearer."""
    setting("SCOUT_CATEGORIES", "text-to-speech")
    with time_machine.travel(JAN2, tick=False):
        from whatifs import tts_gemini as TG
        in_use = TG.price_out() * 25 / 1e6                                      # USD a second of speech at the price of the day (18 a million audio tokens)
        cand = round(in_use * 0.8, 8)                                           # a candidate 20% under it
        note = SC.vs_price("text-to-speech", {"unit_price": cand, "unit": "second"})
    assert "under" in note, f"a voice at USD {cand} a second (20% under the USD {in_use:.6g} in use on 2 Jan 2027) is noted as: {note}"

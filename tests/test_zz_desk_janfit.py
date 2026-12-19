"""DESK SCRATCH (19 Dec, help desk 3 rulings 6.1, 7.2, 8.1): January's fit at form D's own 25 s hero and the 5 s floor - the tap made, every tool
on (ElevenLabs voice, challengers), nothing yielding, the reserve kept, December's unspent Rs 4,000 carried by rollover_month on 1 Jan (with
ruling 6.2 in: the carry takes only what the plan leaves free), private (cells 10,710) and public (GitHub's most Rs 250, cells 13,250, item 892),
with and without Ultra's USD 40 (Rs 4,680) counted against the wholly Google-billed lines. Prints only; re-run: WI_FAKE=1 pytest this -q -s."""
import pytest
from whatifs import core, governor as G, costguard as CG, formats as FMT, clips as CL, models as M, allin as AI
from tests.test_m_allin_tap import his, _card, _tap, _at   # noqa: F401  (the tap test's own fixture and helpers)

G_SHORT = ("pictures", "stranger", "stranger_ear", "short_hook_score", "film_judge")
G_LONG = ("start_frames", "stranger", "stranger_ear", "drawn_judge", "drawn_turn")
CREDIT_INR = 40 * 117
REAL_FUND = G.breakout_fund_inr

def _gsum(L, keys): return sum(l["inr"] for l in L if l["key"] in keys)

def _set(**kv):
    st = core.store(); keep = [r for r in st.rows("Settings") if r["key"] not in kv]
    st.replace("Settings", keep + [{"key": k, "value": str(v), "note": ""} for k, v in kv.items()]); core._settings_cache = None

@pytest.mark.parametrize("public", [False, True])
def test_january(his, monkeypatch, public):
    if public: monkeypatch.setattr(AI, "CELLS", tuple((k, {"GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250"}.get(k, v)) for k, v in AI.CELLS))
    monkeypatch.setattr(M, "challenger_share", lambda card, now=None: 100.0)      # challengers on, as FIT_JOB_34A (the lane open to 10 Jan)
    monkeypatch.setenv("FAL_KEY", "fake-not-a-key")                                # ElevenLabs speaks (fake mode: no call is made)
    monkeypatch.setattr(FMT, "plan_shares", lambda: {"D": 100})                    # form D = 100
    monkeypatch.setattr(G, "breakout_fund_inr", REAL_FUND)                         # the carry as rollover_month sets it
    _set(VOICE_ENGINE_PICK="eleven", CHALLENGER_ON="TRUE")
    _tap(_card())
    for n in (23, 27):
        monkeypatch.setattr(G, "push_shorts", lambda n_short, now=None, n=n: n)    # the count planted (FIT_JOB_34.md section 6)
        _set(LAST_MONTH_CAP_INR=15203, LAST_MONTH_SPEND_INR=15203 - 4000, BREAKOUT_FUND_MONTH="", QUALITY_FUND_MONTH="")
        _at(his, "2027-01-01 06:00"); G.rollover_month(); core._settings_cache = None
        carry = core.S("BREAKOUT_FUND_INR", float) + core.S("QUALITY_FUND_INR", float)
        for clip in (25.0, 5.0):
            with G.assume((), None, clip):
                p = G.plan_parts(); hero = CL.hero_usd_s()
                gs = _gsum(CG.lines("short", fmt="D"), G_SHORT); gl = _gsum(CG.lines("long"), G_LONG)
            plan = (p["room"] - p["reserve"] - p["left"]) + p["secs"] * hero * p["u"]
            used = min(CREDIT_INR, n * gs + p["n_long"] * gl)
            print(f"\npublic={public} n={n} clip={clip:.0f} cap={G.cap_inr():.0f} carry={carry:.0f} room={p['room']:.0f} plan={plan:.0f} "
                  f"gap_no_credit={plan + p['reserve'] - p['room']:+.0f} credit={used:.0f} gap_with_credit={plan - used + p['reserve'] - p['room']:+.0f}")

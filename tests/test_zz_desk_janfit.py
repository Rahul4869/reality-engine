"""DESK SCRATCH (19 Dec, help desk 3 ruling 6.1): January's fit at form D's own 25 s hero (and the 5 s floor), the 1 Jan carry planted, Ultra's
USD 40 counted against the wholly Google-billed lines, the reserve kept. Prints only. NOT for the repository."""
import pytest
from whatifs import core, governor as G, costguard as CG, formats as FMT, clips as CL
from tests.test_m_allin_tap import his, _card, _tap, _at   # noqa: F401  (the tap test's own fixture and helpers)

G_SHORT = ("pictures", "stranger", "stranger_ear", "short_hook_score", "film_judge")
G_LONG = ("start_frames", "stranger", "stranger_ear", "drawn_judge", "drawn_turn")
CREDIT_INR = 40 * 117

def _gsum(L, keys): return sum(l["inr"] for l in L if l["key"] in keys)

@pytest.mark.parametrize("public", [False, True])
@pytest.mark.parametrize("fund", [0.0, 1000.0])
def test_january(his, monkeypatch, fund, public):
    from whatifs import allin as AI
    if public: monkeypatch.setattr(AI, "CELLS", tuple((k, {"GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250"}.get(k, v)) for k, v in AI.CELLS))   # item 892: the repo public through January
    monkeypatch.setattr(FMT, "plan_shares", lambda: {"D": 100})                   # form D = 100, as DUET/FIT_JOB_34A.md
    from whatifs import models as M; monkeypatch.setattr(M, "challenger_share", lambda card, now=None: 100.0)   # challengers on, as FIT (lane open to 10 Jan)
    monkeypatch.setenv("FAL_KEY", "fake-not-a-key")                                  # every tool on (FIT_JOB_34.md section 1): ElevenLabs speaks; fake mode, no call
    st = core.store(); st.replace("Settings", st.rows("Settings") + [{"key": "VOICE_ENGINE_PICK", "value": "eleven", "note": ""}, {"key": "CHALLENGER_ON", "value": "TRUE", "note": ""}]); core._settings_cache = None
    _tap(_card()); _at(his, "2027-01-01 06:00"); his["fund"] = fund
    for n in (23, 27):
        monkeypatch.setattr(G, "push_shorts", lambda n_short, now=None, n=n: n)    # the count planted, as FIT_JOB_34.md section 6
        for clip in (25.0, 5.0):
            with G.assume((), None, clip):
                p = G.plan_parts(); hero = CL.hero_usd_s()
                gs = _gsum(CG.lines("short", fmt="D"), G_SHORT); gl = _gsum(CG.lines("long"), G_LONG); one = CG.total(CG.lines("short", fmt="D")); lg = CG.total(CG.lines("long"))
            plan = (p["room"] - p["reserve"] - p["left"]) + p["secs"] * hero * p["u"]
            goog = n * gs + p["n_long"] * gl; used = min(CREDIT_INR, goog); cash = plan - used
            print(f"\npublic={public} fund={fund:.0f} n={n} clip={clip:.0f} long={p['n_long']} cap={G.cap_inr():.0f} room={p['room']:.0f} res={p['reserve']:.0f} "
                  f"hero_usd_s={hero} one_short={one:.2f} one_long={lg:.2f} plan={plan:.0f} gap_no_credit={plan + p['reserve'] - p['room']:+.0f} "
                  f"google={goog:.0f} credit_used={used:.0f} cash={cash:.0f} gap_with_credit={cash + p['reserve'] - p['room']:+.0f}")

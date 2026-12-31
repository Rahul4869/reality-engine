"""MR-U1e: the month's plan AS SHIPPED pays the hero clip the channel is built on (tools/rehearsal.py:160 at the shipped defaults, look bar on, drawn arm on)."""
import pytest, time_machine
from whatifs import allin as AI, core, clips as CL, governor as G, costguard as CG
from tests import conftest as CF

PINNED = [k for d in (CF.OLD_CLIPS, CF.OLD_MOTION, CF.OLD_INSIDE, CF.OLD_VIEW, CF.OLD_STRATEGY, CF.OLD_DRAWN, CF.OLD_LOOK, CF.OLD_LIVING, CF.OLD_SCREENS, CF.OLD_V4B, CF.OLD_V4C, CF.OLD_OBS, CF.OLD_COUNCIL, CF.OLD_REPAIR, CF.OLD_LEARN, CF.OLD_TURN)      # v12 F305: the turned look's switch as shipped (TYPED_GJ_J5)
          for k in d if not k.endswith("_FLIPS_DONE")] + ["FORMAT_FORCE", "LADDER_ON", "DEEP_TRIAL_ON", "CREATIVE_REVIEW_FIRST_N", "MONTH_CAP_OVERRIDES"]

@pytest.mark.parametrize("drawn", ["25", "force"])                     # 25 = shipped; force = the rehearsal's set-up (RUL-GJ2 J4-2: its one video forced into the arm, the month at the shipped share)
@pytest.mark.parametrize("day, pays", [("2026-12-16", True), ("2027-01-16", False)])      # THE CALENDAR (22 Dec 2026): the seed limit was measured at December's price of Google's Flash, which doubles on 1 January 2027 (manage.N3_PRICES, "then")
def test_the_shipped_months_plan_pays_the_hero_model(setting, drawn, day, pays):
    with time_machine.travel(core.parse_iso(day + "T12:00:00Z"), tick=False): _the_plan_and_the_hero(setting, drawn, pays)

def _the_plan_and_the_hero(setting, drawn, pays):
    for k in PINNED:
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])        # undo the older tests' pins: the cells as the code ships them
    setting("DRAWN_SHARE_PCT", "25" if drawn == "force" else drawn); setting("DRAWN_ARM_FORCE", "EP209912312359" if drawn == "force" else "")
    L = CG.lines("long"); keys = {l["key"] for l in L}
    assert {"look", "drawn_scenes", "hero_clips"} <= keys, keys       # the full-quality plan: look bar and drawn scenes are in the estimate
    pk = CL.choice(); line = G.line_usd_s()
    assert pk and pk["row"]["id"] == core.DEFAULTS["FAL_HERO_MODEL"][0] and pk["fits"] is pays, (line, pk and pk["why"])
    assert (line + 1e-9 >= CL.usd_s(pk["row"])) is pays and G.split()["fits"], (line, G.split())
    if pays: return
    for k, v in AI.cells(False):                                       # from that day the hero is paid at the limit his own tap writes - the smaller of its two, for a private repository
        if k in ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR"): setting(k, v)
    pk = CL.choice(); line = G.line_usd_s(); assert pk["row"]["id"] == core.DEFAULTS["FAL_HERO_MODEL"][0] and pk["fits"] and line + 1e-9 >= CL.usd_s(pk["row"]) and G.split()["fits"], (line, pk["why"])

@pytest.mark.parametrize("drawn", ["25", "force"])                     # 25 = shipped; force = the rehearsal's set-up (RUL-GJ2 J4-2: its one video forced into the arm, the month at the shipped share)
def test_the_months_plan_still_pays_the_hero_model_when_the_voice_price_doubles(setting, monkeypatch, drawn):      # RUL-PR1C: tts_gemini.py:39 doubles the voice price on 1 Jan 2027
    import datetime as dt
    from whatifs import tts_gemini as TG
    for k in PINNED:
        if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])
    setting("DRAWN_SHARE_PCT", "25" if drawn == "force" else drawn); setting("DRAWN_ARM_FORCE", "EP209912312359" if drawn == "force" else ""); monkeypatch.setattr(TG, "now_utc", lambda: dt.datetime(2027, 1, 1, 12, tzinfo=dt.timezone.utc))
    setting("BUDGET_FLOOR_INR", core.DEFAULTS["BUDGET_FLOOR_INR"][0]); setting("BUDGET_CEILING_INR", core.DEFAULTS["BUDGET_CEILING_INR"][0])       # the tools join part B (h6): January at the SEED, the standing need (Rs 6,370: 4 long videos + 12 Shorts with every tool on pay the hero); JOIN4 had set his Rs 5,800 when the seed was 5350 and 8 Shorts. His live 5,800 with 12 Shorts is the budget card's case: tests/test_tools_partb_money.py
    assert TG.price_out() == core.S("PRICE_GEM_TTS_OUT_2027", float)
    pk = CL.choice(); line = G.line_usd_s()
    # MOVED BY JOB 34 END (E4: a dollar is Rs 117): at the SEED (Rs 6,370) the doubled voice no longer leaves the hero its price (the line is USD 0.0345 a
    # second, the hero USD 0.035; at Rs 99 it did). No limit is raised by code: the cells after his one tap (Rs 10,710, this test's own Sheet) pay it.
    assert pk and pk["row"]["id"] == core.DEFAULTS["FAL_HERO_MODEL"][0] and not pk["fits"] and line < CL.usd_s(pk["row"]), (line, pk and pk["why"])
    setting("BUDGET_FLOOR_INR", "10710"); setting("BUDGET_CEILING_INR", "10710"); pk = CL.choice(); line = G.line_usd_s()
    assert pk and pk["row"]["id"] == core.DEFAULTS["FAL_HERO_MODEL"][0] and pk["fits"] and line + 1e-9 >= CL.usd_s(pk["row"]), (line, pk and pk["why"])

"""v12 B9 part l (RULINGS_U3l 7, U3m A) - HIS REFUSAL REACHES THE RETELL OF A WHOLE PRODUCTION: a line of his that `take` cannot use is carried by the plan
(`S0["maker_no"]`, saved in plan.json) to `_finish`, which hands it to `MAKER.retell` and to the final gate's context. The source pin
(test_v12_desk9_6.py::test_the_plan_and_the_gate_carry_the_refusal) proves the TEXT; this one proves the hand-off of one fake whole production.
SERIAL-LONG (one whole fake production: minutes). No clock seam beyond the wall clock the production reads itself, no randomness."""
import json
from tests.test_v12_floor import _mkrow
from whatifs import contract as CON, core, episode as EP, maker as MK, notify as NT

EP_ID = "EP209912290905"                                   # an id no other test file uses (RUL-U3A: the id five minutes earlier the same day is test_v12_floor.py's OWN_IDS)
BAD = "Subscribe for more."                                # a line of his that `take` refuses (it asks the viewer to subscribe)

def test_his_refusal_reaches_the_retell_of_a_whole_production(monkeypatch, setting):
    from tests import test_v12_opening_e2e as E2E
    from tests.conftest import OLD_CLIPS, OLD_MOTION, OLD_INSIDE, OLD_VIEW, OLD_DRAWN, OLD_LIVING
    from tools.sweep import climb
    from whatifs import ladder as LAD
    ep = EP_ID; sid = "SH" + ep[2:]
    E2E._start(monkeypatch, setting)
    for k, v in list(OLD_CLIPS.items()) + list(OLD_MOTION.items()) + list(OLD_INSIDE.items()) + list(OLD_VIEW.items()) + list(OLD_DRAWN.items()) + list(OLD_LIVING.items()): setting(k, v)
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])
    setting("MONTH_CAP_OVERRIDES", "")
    for k, v in (("FORMAT_FORCE", "F1"), ("INSIDE_ON", "TRUE"), ("ENDINGS_ON", "TRUE"), ("CAMERA_PATH_ON", "TRUE"), ("OWNER_VERDICT_ON", "TRUE"), ("MAKER_LINE_ON", "TRUE"),
                 ("ONE_STORY_ON", "TRUE"), ("DESK_CLOCK_ON", "TRUE"), ("STRATEGY_ON", "TRUE"), ("TWO_SCREENS_ON", "TRUE")): setting(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    assert climb(core, ep) is True
    core.store().append("Owner_Verdicts", [_mkrow(sid, LAD.row(sid)["topic"], BAD, core.iso())])      # one refusal of his, planted: `take` cannot use it
    told = []; real_retell = MK.retell
    monkeypatch.setattr(MK, "retell", lambda no: (told.append(no), real_retell(no))[1])             # records what `_finish` hands to the retell
    gate = {}; real_run = CON.run
    monkeypatch.setattr(CON, "run", lambda stage, ctx, *a, **k: (gate.setdefault(stage, ctx), real_run(stage, ctx, *a, **k))[1])      # records the context `_finish` builds
    r = EP.produce(E2E._slot(10), episode_id=ep); assert r.get("ok"), r
    refusal = {"ref": sid, "why": MK.ASK_WHY, "sha": MK._sha(BAD)}
    _out, S_, _units = E2E._plan(ep)
    assert S_["maker"] is None and S_["maker_no"] == refusal, S_.get("maker_no")                    # the plan carries it (and a resume reads it from plan.json)
    assert told == [refusal], told                                                                  # `_finish` handed it to the retell
    assert gate["final"]["maker_no"] == refusal and not gate["final"].get("maker"), gate["final"].get("maker_no")      # and put it into the final gate's context
    assert refusal["why"] in json.dumps(gate["final"]["maker_no"]) and gate["final"].get("maker_told"), gate["final"].get("maker_told")      # the reason is his; he was told
    led = {x["feature"]: x["status"] for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep and x.get("stage") == "final"}
    assert led["makers_line"] == CON.PASS, led.get("makers_line")                                   # he was told: the check passes

def test_the_production_id_of_this_file_is_used_by_no_other_test_file():
    """RUL-U3G (READERS_U3G_tg F4): EP_ID and the Short id built from it ("SH" + EP_ID[2:]) belong to this file alone - test_v12_floor.py's
    scan guards only the floor's own ids (the shared id RUL-U3A 6 fixed). The form of test_v12_money.py's own-id test."""
    import glob
    import os
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.py")):
        if os.path.basename(f) == os.path.basename(__file__): continue
        with open(f, encoding="utf-8") as fh: src = fh.read()
        assert EP_ID[2:] not in src, (os.path.basename(f), EP_ID)

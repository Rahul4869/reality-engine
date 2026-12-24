import sys
from tests.test_v12_u1fix_234 import *
from tests.test_v12_u1fix_234 import _run_at,_sent
from whatifs import digests as DG, notify as NT
def test_dbg(monkeypatch, setting):
    real=DG._due_again
    def spy(rows,now,day):
        r=real(rows,now,day); print("DUE",[(x.get("id"),x.get("kind"),x.get("delivered_at"),x.get("expires_at"),[y.get("id") for y in x.get("rows") or []]) for x in rows],"->",r); return r
    monkeypatch.setattr(DG,"_due_again",spy)
    _run_at(monkeypatch, setting, 18, 20)
    for r in core.store().rows("Owner_Actions"): print("ROW",{k:v for k,v in r.items() if v})
    for r in core.store().rows("WA_Outbox"): print("OUT",{k:str(v)[:80] for k,v in r.items() if v})
    print("SAID",core.S("NEEDS_SAID"),core.S("NEEDS_SENT"),core.S("DIGEST_DAILY_SENT")); assert 0
def test_carry(setting):
    from whatifs import storyrun as RUN, governor as G, looks as LK
    setting("STORY_FILM_MAX_INR", "450"); print("CARRY",RUN.carried(),G.TRIAL_END_INR,G.TRIAL_ORDER_INR,G._after_inr(),LK.plan_usd(),RUN.AGAIN,core.S("USD_INR"),{x["key"]:round(x["inr"],2) for x in RUN.lines([])}); assert 0

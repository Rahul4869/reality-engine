"""FREED RUPEES FIND WORK: what the borrowed machine's free clips did not cost goes to better first lines, then to further Shorts, then to a reserve. See docs/CURRENT/SYSTEM.md."""
# The last rows, order 7 (23 Dec 2026). freemotion.freed_inr() is the one source of the figure: 0 while that machine is not proven or switched off, and it only looks back at this month. Left alone, the
# clips' share (governor.motion_share) would turn that money into more clips by itself; so governor.production_room_inr leaves out what is not given out here (held_inr). Nothing here raises a cap:
# the money is the month's own, already inside it, and every money door asks as before. Cell FREED_WORK_ON (FALSE = it all stays unspent).
from __future__ import annotations
import calendar

from whatifs.core import S, log, now_utc, scrub

TRIES = 3            # a better opening: the first line may be written again so often while it is under the hook judge's bar (shorthook)
_PRICING = []        # not empty while a further Short is priced: the lines then ask for no freed try, or the two would ask each other for ever


def saved_inr():
    try: from whatifs import freemotion as FM            # not in every tree yet: no machine, nothing saved
    except ImportError: return 0.0
    return max(0.0, float(FM.freed_inr()))


def _base(now):
    """(the month's own count of Shorts, how many of them are made)."""
    from whatifs import makeup as MU, push as PU, shorts2 as SH
    return PU.terms(now, max(1, S("SHORTS_PER_WEEK", int)), max(1, S("SHORTS_PER_MONTH", int)))[1] + (MU.carried(f"{now:%Y-%m}")[0] if MU.on() else 0), SH.made_this_month(now)


def _one():
    from whatifs import costguard as CG
    return CG.hook_call_inr("judge") + CG.hook_call_inr("rewrite")


def _openings(saved, now):
    """(tries the next Short's first line gets beyond the cell, rupees the openings take: what such tries cost this month and what the Shorts still owed may cost)."""
    from whatifs import shorts2 as SH
    cell = max(0, S("SHORT_HOOK_TRIES", int)); up = max(0, TRIES - cell) if S("SHORT_HOOK_SCORE_ON", bool) else 0; one = _one(); n, made = _base(now); owed = max(0, n - made)
    def more(r):
        try: return max(0, int(float(r.get("hook_tries") or 0)) - cell)
        except (TypeError, ValueError): return 0
    used = one * sum(more(r) for r in SH._rows() if str(r.get("ts") or "").startswith(f"{now:%Y-%m}")); t = min(up, int(max(0.0, saved - used) / max(1, owed) // one + 1e-9)) if one > 0 else 0
    return t, min(saved, used + owed * t * one)


def _whole():
    """What one further Short costs at the MOST clips a Short may have, its first line's tries with it: it never lives on the clips of the others."""
    from whatifs import costguard as CG, governor as G, looks as LK
    _PRICING.append(1)
    try:
        with G.assume((), None, float(max(1, S("SHORT_CLIPS_MOST", int)) * LK.clip_s())): return CG.total(CG.lines("short", fmt="D")) + TRIES * _one()
    finally: _PRICING.pop()


def plan(now=None):
    """The freed money of this month and where it goes, in the order of the ruling: {saved_inr, tries, openings_inr, shorts, short_inr, reserve_inr}. Never more than one planned Short a day of the month."""
    now = now or now_utc(); saved = saved_inr(); out = {"saved_inr": saved, "tries": 0, "openings_inr": 0.0, "shorts": 0, "short_inr": 0.0, "reserve_inr": saved}
    if saved <= 0 or not S("FREED_WORK_ON", bool): return out
    from whatifs import governor as G, makeup as MU
    out["tries"], out["openings_inr"] = _openings(saved, now); left = saved - out["openings_inr"]
    if G.motion_on() and MU.on():
        out["short_inr"] = _whole(); out["shorts"] = max(0, min(calendar.monthrange(now.year, now.month)[1] - _base(now)[0], int(left // out["short_inr"])))
    out["reserve_inr"] = max(0.0, left - out["shorts"] * out["short_inr"]); return out


def tries(now=None):
    """The tries the freed money gives the next Short's first line beyond the cell SHORT_HOOK_TRIES (shorthook asks; costguard counts them)."""
    if _PRICING: return 0
    saved = saved_inr(); return _openings(saved, now or now_utc())[0] if saved > 0 and S("FREED_WORK_ON", bool) else 0


def more(now=None):
    """How many further Shorts the freed money pays in the month of `now` (makeup's count and the clips' share ask); a month that is over gets none."""
    now = now or now_utc(); real = now_utc(); return plan(now)["shorts"] if saved_inr() > 0 and (now.year, now.month) == (real.year, real.month) else 0


def held_inr():
    """What production may NOT plan with: the freed money that is given no work. A plan that cannot be made holds it all."""
    saved = saved_inr()
    if saved <= 0 or _PRICING: return saved              # 0, or all of it while a Short is priced: a price asks the month's room itself (claude_allowed)
    try: return plan()["reserve_inr"]
    except Exception as e: log(f"the freed money's plan was not made, it all stays unspent: {scrub(e)[:120]}", "WARN"); return saved


def week(now=None):
    """The one line of the weekly mail (digests.own_lines); [] while nothing was saved."""
    p = plan(now)
    if p["saved_inr"] < 1: return []
    n = p["shorts"]; return [f"Clips the borrowed machine made for free have saved Rs {p['saved_inr']:,.0f} this month: Rs {p['openings_inr']:,.0f} goes to better first lines, "
                             f"Rs {n * p['short_inr']:,.0f} to {n} more Short{'' if n == 1 else 's'}, Rs {p['reserve_inr']:,.0f} stays in reserve."]

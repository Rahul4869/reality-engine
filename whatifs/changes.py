"""The one book of what the machine changed by itself, and the watch that reads its Shorts before and after. See docs/CURRENT/SYSTEM.md."""
# SAFECHANGE (desk, 22 Dec 2026). The book is tab Model_Changes: every automatic move of a text model, a judge or a maker is a row there already; a change of
# the organisation that reaches a Short is one more (kind "lever"). A row is ON TRIAL until LOOK_MAX Shorts made after it were judged or TRIAL_DAYS passed.
# THE WATCH: the first LOOK_MIN to LOOK_MAX Shorts after a change against at most BEFORE_MAX before it, read once with every new Short. Two measures, both
# from rows that exist: did the film judge pass it at the first try (a Short held at its own gates never got that far: not passed; a crash says nothing), and
# the share of its pictures that were made again. A fall is CLEAR when chance alone (exact permutation test, one side) makes one so large less often than
# FALL_P. MEASURED with tests/test_safechange_watch.py: a change that changes nothing is undone about 1 time in 20 over all its looks and both measures.
# Views are never read here: far too noisy at 5 to 10 Shorts. A judge is never taken back because films fail (that would loosen a check).
# ONE CHANGE AT A TIME (may_start): all that changes by itself asks here before it starts, and before a test of it is paid for. While another change is on trial it
# waits, the oldest asker first (cell CHANGE_QUEUE); one that no longer asks is forgotten. Never asked for a model its maker stopped serving, nor for his own tap.
from __future__ import annotations
import datetime as dt, json, math
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

TAB = "Model_Changes"
LOOK_MIN, LOOK_MAX, BEFORE_MIN, BEFORE_MAX, TRIAL_DAYS = 5, 10, 5, 20, 28
FALL_P = {"judge": 0.025, "pictures": 0.01}
MOVES = ("", "switch", "lever", "trial")        # the kinds of row that ARE a change ("" = the Model Steward's; "trial" = the learning part's, judged by its own rule); a "rollback" row ends one
KEPT, BACK, GONE = "kept", "went back", "replaced"


def on(): return S("SHORT_WATCH_ON", bool)

def _at(r): return parse_iso(r.get("ts")) if r.get("ts") else None

def _js(v):
    try: x = json.loads(v or "{}")
    except (TypeError, ValueError): x = {}
    return x if isinstance(x, dict) else {}


# ---- THE BOOK
def reaches_a_short(key):
    """Does this lever change how a Short is MADE? (How many are made, SHORTS_PER_*, changes no Short.)"""
    return str(key).startswith("SHORT_")

def note(role, frm, to, why, kind, detail, now, st=None):
    """One more line of the book: a change that no other code writes into it."""
    (st or store()).append(TAB, [{"ts": iso(now), "role": role, "from": frm, "to": to, "why": str(why)[:300], "kind": kind, "detail": detail}])

def note_lever(row, why, now, st=None):
    """execute._applied: a change of the organisation that reaches a Short is a line of the book."""
    if (on() or S("ONE_CHANGE_ON", bool)) and row.get("lever_class") == "B" and reaches_a_short(row.get("target")): note(row["target"], row["old"], row["new"], why, "lever", row["id"], now, st)

def close(row, state, now, st=None):
    """The end of a change: kept, went back or replaced - on its own row, with the day."""
    row.update(state=state, closed=iso(now))
    return (st or store()).update_where(TAB, {"ts": row["ts"], "role": row["role"], "to": row["to"]}, {"state": state, "closed": row["closed"]})

def went_back(role, mid, now=None, st=None):
    """drift.roll_back, steward.switch: the change that brought `mid` in is over, whoever took it back."""
    st = st or store(); now = now or now_utc()
    r = next((r for r in reversed(st.rows(TAB)) if r.get("role") == role and r.get("to") == mid and str(r.get("kind") or "") in MOVES and not r.get("state")), None)
    if r: close(r, BACK, now, st)

def _days(r):
    """How long a change is on trial at most: the clip maker of the long videos ("living") is in no Short, so its own week of probation is all there is."""
    return S("TEXT_PROBATION_DAYS", float) if r.get("role") == "living" else TRIAL_DAYS

def on_trial(now=None, st=None):
    """The changes not settled yet, oldest first. A row older than its days is over."""
    now = now or now_utc(); out = []
    for r in (st or store()).rows(TAB):
        t = _at(r)
        if str(r.get("kind") or "") in MOVES and not r.get("state") and r.get("to") and t and t <= now < t + dt.timedelta(days=_days(r)): out.append(r)
    return sorted(out, key=_at)

ASKS_DAYS = 8                                   # one that asked last longer ago than this (the slowest asker asks once a week) wants nothing any more

def may_start(key, now=None, st=None):
    """(ok, why): may the change `key` start now? False = another one is on trial, or somebody asked before it; it is on the waiting list then and asks again at its next run."""
    if not S("ONE_CHANGE_ON", bool): return True, ""
    now = now or now_utc(); q = _js(S("CHANGE_QUEUE")); was = json.dumps(q, sort_keys=True); day = now.date().isoformat()
    q = {k: v for k, v in q.items() if k == key or isinstance(v, list) and len(v) == 2 and now - (parse_iso(v[1]) or now) <= dt.timedelta(days=ASKS_DAYS)}
    busy = next(iter(on_trial(now, st)), None); first = q[key][0] if key in q else iso(now)
    ahead = min((k for k in q if k != key and q[k][0] < first), key=lambda k: q[k][0], default="")
    if busy or ahead: q[key] = [first, q[key][1] if key in q and q[key][1][:10] == day else iso(now)]      # a cell is written once a day at most, not at every tick
    else: q.pop(key, None)
    if json.dumps(q, sort_keys=True) != was: set_setting("CHANGE_QUEUE", json.dumps(q, sort_keys=True))
    if busy: return False, f"one change at a time: {busy['role']} changed on {str(busy['ts'])[:10]} and is still on trial"
    if ahead: return False, f"one change at a time: {ahead} has waited longer"
    return True, ""

def in_use(c):
    """The model or value that stands now where this change was made; None = it cannot be read."""
    from whatifs import drift as DR, steward as STW
    if c.get("kind") == "trial": return str(c["to"])
    if c.get("kind") == "lever": return str(S(c["role"]))
    return STW.current(c["role"]) if c["role"] in STW.ROLE_SETTINGS else DR._current().get(c["role"])


# ---- WHAT THE SHORTS SAY
def shorts(st=None):
    """[{id, at, passed: True / False / None (nobody judged it), judge: the judge's version, again: share of its pictures made again or None, old: the role an older
    model worked in (a second try)}], oldest first."""
    from whatifs import publicdoor as PD, shorts2 as S2
    st = st or store(); word, pics = {}, {}
    for r in st.rows("Feature_Ledger"):
        s = str(r.get("status") or "").strip().lower()
        if (r.get("stage"), r.get("feature")) == (PD.STAGE, PD.VERDICT) and s in ("pass", "fail"): word.setdefault(str(r.get("episode_id")), (s == "pass", str(PD._ev(r).get("judge_version") or "")))      # the FIRST word
    for r in st.rows("Cost_Log"):
        if str(r.get("item") or "").startswith("image"):
            p = pics.setdefault(str(r.get("episode_id")), [0, 0]); p[0] += 1; p[1] += str(r.get("role") or "").startswith(S2.PICTURE_MEND + ":")
    out = []
    for r in st.rows("Specials"):
        sid, t = str(r.get("id") or ""), _at(r)
        if r.get("kind") != "short" or not t or sid.startswith(PD.SAMPLE): continue
        passed, judge = word.get(sid) or ((False, "") if "h" in [v for v in _js(r.get("steps")).values() if isinstance(v, str)] else (None, ""))
        n, again = pics.get(sid, (0, 0)); out.append({"id": sid, "at": t, "passed": passed, "judge": judge, "again": round(again / n, 2) if n else None, "old": str(_js(r.get("steps")).get("old") or "")})
    return sorted(out, key=lambda s: s["at"])

def chance(before, after):
    """How often chance alone would put values as bad as `after` (higher = worse) into the newest places, all of them being of one kind: the exact share of
    all ways to choose them (one side). Values are read in hundredths. For yes / no values this is Fisher's exact test."""
    import numpy as np
    v = [int(round(100 * float(x))) for x in list(before) + list(after)]; k = len(after); g = math.gcd(*v) or 1; v = [x // g for x in v]
    want, top = sum(v[len(before):]), sum(sorted(v)[-k:]); ways = np.zeros((k + 1, top + 1)); ways[0, 0] = 1.0
    for x in v:
        if x: ways[1:, x:] += ways[:-1, :-x].copy()
        else: ways[1:] += ways[:-1].copy()
    return float(ways[k, want:].sum() / math.comb(len(v), k))

def _spans(now, st):
    """The times a change ruled that then went back: its Shorts are no measure for anybody else."""
    return [(_at(r), parse_iso(r.get("closed")) or now) for r in st.rows(TAB) if r.get("state") == BACK and _at(r)]

def read(c, films, now=None, st=None):
    """{"judge": {...}, "pictures": {...}} for one change: n / n0 = Shorts after / before, good / good0 or bad / bad0, p and fell. Like with like: only films of
    the newest judge's version are compared, and pictures only while the same eye looked at them."""
    st = st or store(); now = now or now_utc(); t = _at(c); bad = [(a, b) for a, b in _spans(now, st) if a != t]
    films = [s for s in films if not any(a <= s["at"] < b for a, b in bad)]; old, new = [s for s in films if s["at"] < t], [s for s in films if s["at"] >= t and s.get("old") != c["role"]]      # a second try was made by the OLD one
    jv = next((s["judge"] for s in reversed(films) if s["judge"]), "")
    eye = max([_at(r) for r in st.rows(TAB) if r.get("role") == "gem_flash" and str(r.get("kind") or "") in ("switch", "rollback") and _at(r)] or [dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)])
    val = {"judge": lambda s: None if s["passed"] is None or (s["judge"] and s["judge"] != jv) else float(not s["passed"]), "pictures": lambda s: s["again"] if s["at"] >= eye else None}
    out = {}
    for m, f in val.items():
        b = [x for x in map(f, old) if x is not None][-BEFORE_MAX:]; a = [x for x in map(f, new) if x is not None][:LOOK_MAX]
        p = chance(b, a) if len(a) >= LOOK_MIN and len(b) >= BEFORE_MIN else None
        out[m] = {"n": len(a), "n0": len(b), "p": p, "fell": p is not None and p <= FALL_P[m]}
        if m == "judge": out[m].update(good=len(a) - int(sum(a)), good0=len(b) - int(sum(b)))
        else: out[m].update(bad=sum(a) / len(a) if a else 0.0, bad0=sum(b) / len(b) if b else 0.0)
    return out

def words(got):
    """Why, in his words, with the numbers."""
    j, p = got["judge"], got["pictures"]
    if j["fell"]: return f"the film judge passed {j['good']} of the {j['n']} Shorts made since at the first try, before it was {j['good0']} of {j['n0']}"
    return f"{100 * p['bad']:.0f} of 100 pictures were made again in the {p['n']} Shorts since, before it was {100 * p['bad0']:.0f} of 100"


# ---- ONCE MORE WITH THE OLD ONE (point 3)
def use_old(c):
    """From here on this process works with the model or maker that stood before the change `c`; None = with the one in use again. The Sheet is never touched."""
    from whatifs import core, models as M, steward as STW
    M.OLDER.clear(); core.FOR_RUN.clear()
    if not c: return
    if c["role"] not in STW.ROLE_SETTINGS: M.OLDER[c["role"]] = c["from"]; return
    key, price = STW.ROLE_SETTINGS[c["role"]]; e = STW._entry(c["role"], c["from"]); core.FOR_RUN[key] = e["id"]
    if price and e.get("usd") is not None: core.FOR_RUN[price] = str(e["usd"])

def old_failed(role):
    """The older model of a second try gave no answer: the one in use goes on from here. True = it was that one."""
    from whatifs import core, models as M, steward as STW
    if role in M.OLDER or STW.ROLE_SETTINGS.get(role, ("",))[0] in core.FOR_RUN: use_old(None); return True
    return False

AGAIN_DAYS = 14                                 # a refused topic older than this is given up

def second_try(now=None, waits=None):
    """{"row": the Short the film judge refused while a writing or picture model was on trial, "change": that change} - its topic is made once more with the old one;
    {} = nothing to make again. `waits` = a Short that waited for its voice: was it such a second try? A change that went back meanwhile needs no older model."""
    if not S("OLD_MODEL_RETRY_ON", bool): return {}
    st = store(); now = now or now_utc(); mine = [c for c in reversed(on_trial(now, st)) if c.get("kind") not in ("lever", "trial") and c["role"] != "living" and can_go_back(c, st)]
    if waits:
        s = _js(waits.get("steps")); c = next((c for c in mine if c["role"] == s.get("old")), None)
        return {"row": {"id": s["again_of"]}, "change": c, "old": s.get("old")} if s.get("again_of") else {}
    over = [r for r in st.rows(TAB) if r.get("state") == BACK and r.get("kind") not in ("lever", "trial") and (parse_iso(r.get("closed")) or now) > now - dt.timedelta(days=AGAIN_DAYS)]
    films = [r for r in st.rows("Specials") if r.get("kind") == "short"]; done = {str(_js(r.get("steps")).get("again_of") or "") for r in films}
    for r in reversed(films):
        t = _at(r)
        if not str(r.get("status") or "").startswith("FILE_HELD (film_verdict)") or not t or now - t > dt.timedelta(days=AGAIN_DAYS) or r["id"] in done or _js(r.get("steps")).get("again_of"): continue
        c = next((c for c in mine if _at(c) <= t), None)
        if c or any(_at(x) and _at(x) <= t < (parse_iso(x.get("closed")) or now) for x in over): return {"row": r, "change": c, "old": (c or {}).get("role") or ""}
    return {}


# ---- THE WAY BACK
def can_go_back(c, st=None):
    """Is there something to go back to? A retired model is not, and a judge never goes back because films fail."""
    from whatifs import drift as DR, steward as STW
    role = c["role"]
    if c.get("kind") == "trial" or in_use(c) != str(c["to"]): return False
    if c.get("kind") == "lever":
        from whatifs.org import execute as EX
        return (EX._get(c["detail"], st or store()) or {}).get("state") in ("applied", "verified")
    if role in DR.PROOFS or not c.get("from"): return False
    if role in STW.ROLE_SETTINGS: return STW.usable(c["from"])
    s = DR._tstate().get(role) or {}
    return (s.get("prev") or s.get("was")) == c["from"] and not s.get("prev_retired") and not DR.not_found(role, c["from"])

def take_back(c, why, now=None, st=None):
    """The old one is back, by the road that brought the new one; ONE line to him. Raises when it is not back (the watch asks again at its next reading)."""
    from whatifs import drift as DR, steward as STW, notify as NT
    st = st or store(); now = now or now_utc(); role = c["role"]
    if c.get("kind") == "lever":
        from whatifs.org import execute as EX
        t = EX.MEM.get(c["detail"], st) or {}
        if EX.undo_for(c["detail"], why, st, now) != "rolled_back": raise RuntimeError(f"{role} was not put back")
        NT.send("drift", f"A change to the Shorts was taken back: {c.get('why') or t.get('subject') or 'an own change of the pipeline'}. {why[:1].upper()}{why[1:]}. ({role} is {c['from'] or 'empty'} again.)", [], tier="week",
                default="the older setting stays", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"back|{c['detail']}")
    elif role in STW.ROLE_SETTINGS:
        h = STW.health(); h.setdefault(c["to"], {}).update(status="failing", note=f"taken back: {why}"[:160], checked=iso(now)); STW._save(h)      # the weekly pick never takes it again
        if STW.switch(role, STW._entry(role, c["from"]), why, kind="rollback") != c["from"]: raise RuntimeError(f"{role} was not put back")
    else:
        DR._put(role, prev=c["from"], cand=c["to"])
        if DR.roll_back(role, why) != "rolled back": raise RuntimeError(f"{role} was not put back")
    close(c, BACK, now, st); log(f"changes: {role} is back on {c['from']}: {why}", "WARN")

def watch(now=None, st=None):
    """org/risk.WATCH "short_results", once a day: settles what is over, then one finding at most - the newest change that can go back, when the Shorts made since a
    change on trial fell clearly."""
    st = st or store(); now = now or now_utc(); mine = on_trial(now, st)
    for r in st.rows(TAB):                                         # its days are over: it stayed
        t = _at(r)
        if str(r.get("kind") or "") in MOVES and not r.get("state") and r.get("to") and t and dt.timedelta(days=_days(r)) <= now - t < dt.timedelta(days=3 * TRIAL_DAYS): close(r, KEPT if in_use(r) == str(r["to"]) else GONE, now, st)
    if not mine: return []
    films = shorts(st)
    for c in reversed(mine):
        if in_use(c) != str(c["to"]): close(c, GONE, now, st); continue
        got = read(c, films, now, st)
        if any(m["fell"] for m in got.values()):
            back = next((x for x in reversed(mine) if not x.get("state") and can_go_back(x, st)), None)      # the NEWEST change: a fall that shows only now came with it
            if back is None: continue
            return [{"fires": True, "point": f"{back['role']}|{back['ts']}", "kind": "short_fall", "why": f"{back['role']}: {words(got)}", "said": words(got), "change": back,
                     "numbers": {"role": back["role"], "from": back["from"], "to": back["to"], "read": got}}]
        if got["judge"]["n"] >= LOOK_MAX: close(c, KEPT, now, st)
    return []

"""The story orders of the Shorts: when the running order stops being tested by YouTube, one other order of telling inside the same form is tried beside it, and its own views keep or rest it. See docs/CURRENT/SYSTEM.md."""
# YEARS part 5 (22 Dec 2026). An order is ONE paragraph in ONE marked place of the form's brief (formats.TELLING). The form's beats, its look, its pace, its captions, its judge and every
# check stay as they are, so no proof is paid for again. A model proposes, form_ok refuses for nothing what reaches past the telling, and the views decide - never he, never a model.
from __future__ import annotations
import datetime as dt, json, re
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

TAB, OWN = "Forms", "own"          # own = the form's own order, the brief as it stands: it always lives
N = 10                             # Shorts of each side with their 48 hours read before a verdict, and the newest ones that may not all be untested
BESIDE = 2                         # an order with none of N tested rests when the one beside it had this many
TURNS = (True, False, False, True) # which of four Shorts are told the new way: half of them, and never in step with a rule that is told to every second Short (the learning's own trial)
RETURN_DAYS, TRIAL_DAYS, ASK_DAYS, SAID_DAYS = 180, 180, 14, 35      # a rested order may return once; a trial nobody can answer ends; a refused ask waits; his line names an event this long
WORDS = (25, 120)
ALIKE = 0.6                        # this share of words in common = the same order again
KEYS = {"beats", "label", "telling"}
# what an order may not touch: words code can recognise as the look, the sound or the frame (a refused proposal costs nothing, so an ordinary use of one is no loss)
REACHES = re.compile(r"\b(camera|lens|zoom\w*|drone|footage|cartoon\w*|anime|animat\w*|style|palette|colou?rs?|font|captions?|subtitles?|voice-?overs?|voices?|narrators?|music|soundtrack|"
                     r"thumbnails?|logo|title|split[- ]screen|host|presenter|celebrit\w+|subscribe|channel|hashtags?|link)\b", re.I)

def on(): return S("FORM_ORDERS_ON", bool)
def _rows(form=None, st=None): return [r for r in (st or store()).rows(TAB) if form is None or r.get("form") == form]
def _at(r, k): return parse_iso(r.get(k))
def _days(now, t): return (now - t).total_seconds() / 86400 if t else 1e9
def _words(t): return set(re.findall(r"[a-z]{3,}", str(t or "").lower()))
def _alive(rs): return [r for r in rs if r.get("state") == "alive"]
def _trial(rs): return next((r for r in rs if r.get("state") == "trial"), None)
def _lead(rs): return next((r["id"] for r in _alive(rs) if r.get("lead") == "YES"), OWN)

def _form():
    """The running form: the one with the largest share, when it is told in scenes (the marked place stands in their brief); "" else."""
    from whatifs import formats as FMT
    sh = FMT.short_shares(); f = max(sh, key=sh.get) if sh else ""
    return f if f and FMT.SHORTS[f]["camera"] == "scenes" else ""

def form_ok(o, form):
    """Why a proposed order may not be tried ("" = it may). It is held to values that stand in the rows of formats.SHORTS, to the form's own beats and label (its checks and its judge
    read them), to one plain paragraph of WORDS words that touches neither look, sound nor frame, and to an order this form has not had."""
    from whatifs import formats as FMT
    if not isinstance(o, dict): return "not an order"
    more = sorted(set(o) - KEYS)
    if more: return f"it asks for more than a telling: {', '.join(map(str, more))[:60]}"
    row = FMT.SHORTS[form]; beats = [str(b) for b in o.get("beats") or []] if isinstance(o.get("beats"), list) else []
    odd = next((b for b in beats if b not in {x for r in FMT.SHORTS.values() for x in (*r["beats"], *r.get("turn", ()))}), None)
    if odd is not None: return f"unknown beat '{odd[:30]}'"
    if beats != list(row["beats"]): return f"form {form}'s checks read its own beats: {', '.join(row['beats'])}"
    if o.get("label") != row.get("label"): return f"form {form}'s label is '{row.get('label')}'"
    t = o.get("telling"); t = " ".join(t.split()) if isinstance(t, str) else ""; n = len(t.split())
    if not WORDS[0] <= n <= WORDS[1]: return f"{n} words, not {WORDS[0]} to {WORDS[1]}"
    if not t.isascii() or re.search(r"[{}<>\[\]`\"]|https?:|www\.", t): return "not one plain paragraph"
    m = REACHES.search(t)
    if m: return f"it reaches past the telling: '{m.group(0)}'"
    mine = _words(t)
    for name, other in [(f"form {form}'s own", FMT.SHORT_BRIEF[form])] + [(f"order {r['id']}", r.get("telling")) for r in _rows(form) if r.get("telling")]:
        w = _words(other)
        if w and len(mine & w) / len(mine | w) >= ALIKE: return f"a copy of {name}"
    return ""

def _cadence(form, st, since=None):
    """The rows of tab Specials that took a turn, oldest first: Shorts of this form the cadence made (no launch slate row, no winner's follow-up, no push Short), held ones too."""
    out = [r for r in st.rows("Specials") if r.get("kind") == "short" and r.get("format") == form and not str(r.get("slate") or "").strip() and not str(r.get("id") or "").startswith(("BRK", "PSH"))]
    return [r for r in out if since is None or (_at(r, "ts") or since) > since]

def _told(form, tid, st, since=None, now=None):
    """[tested by YouTube?] of the public Shorts of this form told in this order whose second day is read, oldest first (lifetime.step: 2 or 3 = tested)."""
    from whatifs import lifetime as LIFE
    now = now or now_utc(); life = {str(r.get("video_key") or ""): r for r in st.rows(LIFE.TAB)}; out = []
    for s in _cadence(form, st, since):
        r = life.get(str(s.get("id") or "-")); t = _at(r, "published") if r else None
        if not t or str(s.get("telling") or OWN) != tid: continue
        k = LIFE.step(LIFE._js(r.get("marks")), LIFE._js(r.get("days") or "[]"), int(LIFE._n(r.get("covered"))), _days(now, t), r.get("kind") or "short")["step"]
        if k: out.append(k in (2, 3))
    return out

def due(form, now=None, st=None):
    """Why the running order needs a trial beside it ("" = it does not): none of its N newest read Shorts was tested, or it is tired (coldstart.form_tired). Shorts from before his last
    Resume never count. Not inside FORM_TRY_DAYS of the last trial's start, not within ASK_DAYS of a refused ask, and never while a proven second form (the learning's
    turn of the forms, coldstart.second_form) still has its own Shorts to show: one change at a time."""
    from whatifs import coldstart as COLD
    now = now or now_utc(); st = st or store(); rs = _rows(form, st); began = [_at(r, "started") for r in rs if r.get("state") != "refused"]; asked = [_at(r, "started") for r in rs if r.get("state") == "refused"]
    if _trial(rs) or any(_days(now, t) < S("FORM_TRY_DAYS", int) for t in began if t) or any(_days(now, t) < ASK_DAYS for t in asked if t): return ""
    alt = getattr(COLD, "second_form", lambda f: "")(form)
    if alt and len(COLD.form_rows(alt)) < N: return ""
    told = _told(form, _lead(rs), st, parse_iso(S("RESUMED_AT")), now); t = COLD.form_tired(told)
    if len(told) >= N and not any(told[-N:]): return f"0 of the newest {N} Shorts were tested by YouTube"
    return f"tired: {t['now']} of {t['n']} Shorts tested, {t['before']} of {t['n']} before" if t["on"] else ""

def _ask(form, why, now, st):
    """The one paid call: the strong writer proposes up to three orders, its best first. It is given the form's own brief, our own orders and our own numbers - never another channel's
    words or titles. Returns the first that form_ok passes, None when nothing may be asked now or nothing passed (that ask is on record and waits ASK_DAYS)."""
    from whatifs import formats as FMT, governor as G, models as M, prompts as P
    ok, no = G.extras_allowed(S("FORM_ORDER_EST_INR", float))
    if not ok: log(f"story orders: form {form} needs a new one ({why}) - not asked: {no}"); return None
    rs = _rows(form, st); had = [f"{r['id']} ({r.get('state')}, {r.get('numbers') or 'no numbers'}): {r.get('telling')}" for r in rs if r.get("telling")]
    try:
        with M.cost_as("optimizer"):      # its row counts inside the growth allowance: "optimizer" stands in his cell GROWTH_ITEMS, so no cell of his is written for it
            a = M.ask("story_order", P.STORY_ORDER, P.fill(P.STORY_ORDER_ASK, form=FMT.SHORT_BRIEF[form], beats=json.dumps(list(FMT.SHORTS[form]["beats"])), label=FMT.SHORTS[form].get("label") or "",
                      why=why, had="\n".join(had) or "(none yet)"), fake_key="story_order", max_tokens=2500, temperature=0.9)
    except Exception as e: log(f"story orders: the ask failed, form {form} goes on: {scrub(e)[:160]}", "WARN"); return None
    said = (a or {}).get("orders") if isinstance(a, dict) else None; nos = []
    for o in (said if isinstance(said, list) else [])[:3]:
        bad = form_ok(o, form)
        if not bad: return {"telling": " ".join(o["telling"].split())}
        nos.append(bad)
    st.append(TAB, [{"id": _new(st), "form": form, "state": "refused", "started": iso(now), "note": ("; ".join(nos) or "no order in the answer")[:300]}])
    log(f"story orders: nothing the model proposed may be tried ({'; '.join(nos)[:200] or 'no order in the answer'}) - form {form} goes on", "WARN"); return None

def _new(st): return f"T{1 + max([int(m.group(1)) for m in (re.match(r'T(\d+)$', str(r.get('id') or '')) for r in st.rows(TAB)) if m] or [0])}"

def _start(form, why, now, st):
    """One trial: a rested order whose half year is over returns (once, for nothing), else a new one is asked for. With FORM_LIVE_MAX orders alive the weakest that does not lead rests first."""
    rs = _rows(form, st); lead = _lead(rs); note = f"started: {why}"
    back = next((r for r in rs if r.get("state") == "rest" and not r.get("returned") and _days(now, _at(r, "ended")) >= RETURN_DAYS), None)
    new = None if back else _ask(form, why, now, st)
    if not back and not new: return ""
    live = [r for r in _alive(rs) if r["id"] != lead]
    if live and len(_alive(rs)) + 2 > max(2, S("FORM_LIVE_MAX", int)):      # + the form's own and the new one
        share = {r["id"]: (sum(x[-N:]) / max(1, len(x[-N:])), str(r.get("started"))) for r in live for x in [_told(form, r["id"], st, None, now)]}; w = min(live, key=lambda r: share[r["id"]])
        st.update(TAB, "id", w["id"], {"state": "rest", "ended": iso(now), "note": f"rested to make room: {share[w['id']][0]:.0%} of its newest Shorts were tested"})
    if back: tid = back["id"]; st.update(TAB, "id", tid, {"state": "trial", "started": iso(now), "ended": "", "beside": lead, "returned": "YES", "numbers": "", "note": note})
    else: tid = _new(st); st.append(TAB, [{"id": tid, "form": form, "telling": new["telling"], "state": "trial", "started": iso(now), "beside": lead, "note": note}])
    log(f"story orders: order {tid} is tried beside {lead} in form {form} ({why})", "WARN"); return tid

def _judge(form, now, st):
    """The verdict of the running trial once N Shorts of each side are read: none tested beside BESIDE or more = it rests; else it lives, and the side with more tested Shorts leads."""
    from whatifs import growth as GR
    rs = _rows(form, st); t = _trial(rs)
    if t is None: return ""
    since = _at(t, "started"); beside = t.get("beside") or OWN; a, b = (_told(form, x, st, since, now)[:N] for x in (t["id"], beside))
    if min(len(a), len(b)) < N:
        if _days(now, since) < TRIAL_DAYS: return ""
        st.update(TAB, "id", t["id"], {"state": "rest", "ended": iso(now), "note": f"unanswered in {TRIAL_DAYS} days: {len(a)} and {len(b)} Shorts read"}); return "rest"
    c, p = sum(a), sum(b); rest = c == 0 and p >= BESIDE; lead = not rest and c > p
    if lead:
        for r in _alive(rs):
            if r.get("lead"): st.update(TAB, "id", r["id"], {"lead": ""})
    say = f"{c} of {N} tested, {p} of {N} beside it: " + ("rested" if rest else "it leads" if lead else "both stay")
    st.update(TAB, "id", t["id"], {"state": "rest" if rest else "alive", "ended": iso(now), "lead": "YES" if lead else "", "numbers": json.dumps({"told": c, "beside": p, "n": N}), "note": say})
    GR.log_change("story order", "rolled_back" if rest else "kept", t["id"], beside, c - p, say); log(f"story orders: {t['id']} in form {form}: {say}", "WARN"); return "rest" if rest else "alive"

def daily(now=None, st=None):
    """The daily learning run (manage.learn): the running trial judged, or one started when the running order is failing or tired. At most one paid call (_ask), never in a pause."""
    from whatifs.manage import paused
    form = _form() if on() else ""
    if not form: return ""
    now = now or now_utc(); st = st or store()
    if _trial(_rows(form, st)): return _judge(form, now, st)
    why = "" if paused() else due(form, now, st)
    return _start(form, why, now, st) if why else ""

def turn(form):
    """The order of the cadence's next Short (shorts2.run): its id, "" = the form's own. On trial: half of the Shorts (TURNS). Else the leading order tells four of five and
    the other living ones share the fifth. A reading that fails is the form's own order: it never stops a Short."""
    if not on(): return ""
    try:
        st = store(); rs = _rows(form, st); t = _trial(rs)
        if t: pick = t["id"] if TURNS[len(_cadence(form, st, _at(t, "started"))) % len(TURNS)] else t.get("beside") or OWN
        else:
            lead = _lead(rs); rest = [x for x in [OWN] + [r["id"] for r in _alive(rs)] if x != lead]; ends = [e for e in (_at(r, "ended") for r in rs) if e]
            n = len(_cadence(form, st, max(ends))) if ends and rest else 0; pick = rest[n // 5 % len(rest)] if rest and n % 5 == 4 else lead
        return "" if pick == OWN else pick
    except Exception as e: log(f"story orders: whose turn it is was not read ({scrub(e)[:100]}) - form {form}'s own order", "WARN"); return ""

def telling(tid, form=None):
    """The paragraph of an order as the writer is told it; "" for the form's own, for another form's and for one that cannot be read."""
    if not tid: return ""
    try: return next((str(r.get("telling") or "") for r in _rows(form) if r.get("id") == tid), "")
    except Exception as e: log(f"story orders: {tid} was not read ({scrub(e)[:100]})", "WARN"); return ""

def of(short_id):
    """The order a made Short was told in: a winner's follow-up is told as its winner was."""
    try: return next((str(r.get("telling") or "") for r in store().rows("Specials") if short_id and r.get("id") == short_id), "")
    except Exception as e: log(f"story orders: the winner's order was not read ({scrub(e)[:100]})", "WARN"); return ""

def line(now=None):
    """Their part of his monthly line (years.line): how many live, the trial that runs, and what was decided or refused in the last SAID_DAYS days."""
    from whatifs import formats as FMT
    now = now or now_utc(); st = store(); rs = _rows(st=st); n = max(1, len(FMT.short_shares())) + len(_alive(rs)); t = _trial(rs); out = f"Story orders alive: {n}"
    if t: out += "; one more is on trial ({} of {} and {} of {} Shorts read)".format(*(v for x in (t["id"], t.get("beside") or OWN) for v in (min(N, len(_told(t["form"], x, st, _at(t, "started"), now))), N)))
    out += "."; day = lambda r, k: f"{_at(r, k).day} {_at(r, k):%B}"
    for r in rs:
        if r.get("state") == "refused" and _days(now, _at(r, "started")) <= SAID_DAYS and r is [x for x in rs if x.get("state") == "refused"][-1]:
            out += f" On {day(r, 'started')} a new order was asked for and refused, so form {r['form']} goes on."
        elif r.get("numbers") and r.get("state") in ("alive", "rest") and _days(now, _at(r, "ended")) <= SAID_DAYS:
            v = json.loads(r["numbers"]); what = "rests" if r["state"] == "rest" else "leads now" if r.get("lead") else "stays beside the usual one"
            out += f" On {day(r, 'ended')} the order on trial was judged and {what}: YouTube tested {v['told']} of {v['n']} of its Shorts and {v['beside']} of {v['n']} of the usual ones."
    return out

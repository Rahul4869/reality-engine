"""The seed: 30 measured-pattern Short topics loaded once onto the premise bench as priors, through every gate a topic passes today. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os
from whatifs.core import S, log, store, iso, now_utc, set_setting, scrub

# THE SEED (desk ruling, 12 Dec 2026): an outside review measured which what-if Shorts broke out (19 of 2 channels, Oct-Dec 2026). Its Top 30 topics are
# re-typed in whatifs/seedbook.json; its counted title habits are Palace founding items (whatifs/org/seed/title_habits.json). A PRIOR, never a rule:
# every gate that judges a topic still judges a seed, and our own audience's results overrule it as soon as they exist.
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seedbook.json")
TOP = 30                     # only the review's "Top 30" may load: 31-40 (RISK or weaker) never - a higher rank or a risk mark is refused by topics()
SRC = "seed"                 # Premise_Bench src of a seed row (its bench_id is SD + the rank)
WAIT = "WAITING"             # a loaded seed before the two blind judges answered. Not CANDIDATE: the bench refill takes a CANDIDATE row as a viewer's question
COST_AS = "seed_judge"       # the Cost_Log role prefix of the one-time judging (models.cost_as): "seed_judge:<judge role>"
EPISODE = "SEED"          # the Cost_Log and Premise_Scores episode of that judging: the month's read-out shows it once, on its own line
TRIES = 3                    # a seed whose two judges did not BOTH answer waits for the next run; after this many runs it leaves the waiting list as JUDGED
TAB = "Premise_Bench"
LENGTH_Q = ("Do longer Shorts win in our niche? All 19 measured breakout what-if Shorts ran 2:05-2:58; none of 61 under 95 s broke out (2 weak channels; "
            "the cause is not shown). Measure our Shorts by length and the niche's top Shorts monthly; if it holds, lengthen our Shorts and tell the owner.")      # JOINB J8 (S-3): the length is the desk's choice, told (item 605); no build is proposed

def _doc():
    with open(DATA, encoding="utf-8") as f: return json.load(f)

def topics(doc=None):
    """The seed topics, best rank first: rank 1 to TOP, format A or B, a premise, no risk mark - anything else in the file is refused here (one per rank)."""
    out, seen = [], set()
    for t in (doc if doc is not None else _doc()).get("topics") or []:
        try: r = int(t.get("rank"))
        except (TypeError, ValueError): continue
        if not 1 <= r <= TOP or t.get("risk") or t.get("format") not in ("A", "B") or not str(t.get("premise") or "").strip() or r in seen: continue
        seen.add(r); out.append(dict(t, rank=r))
    return sorted(out, key=lambda t: t["rank"])

def bench_id(rank): return f"SD{int(rank):02d}"

def topic_of(bid, doc=None):
    """The seed topic of a bench id (SD01 ... SD30), or None."""
    return next((t for t in topics(doc) if bench_id(t["rank"]) == str(bid or "")), None)

def _gates(t, known, banned):
    """'' or why the seed is refused - the code gates a bench premise passes today: a Banned phrase, an advertiser-risk word (packaging.ad_risk), a policy
    word or an injection text (community.BAD / triage), and likeness to a past topic (premise.similar, the bench's own rule)."""
    from whatifs.packaging import ad_risk
    from whatifs.community import BAD, triage
    from whatifs.premise import similar
    p = str(t["premise"]); txt = p + " " + str(t.get("question") or "")
    hit = next((b for b in banned if b and b.lower() in txt.lower()), "")
    if hit: return f"a banned phrase ('{hit}')"
    if ad_risk(txt): return "an advertiser-risk word"
    if BAD.search(txt) or triage(txt) == "spam_risk": return "a policy word or an injection text"
    like = next((o for o in known if o and similar(p, [o])), "")
    return f"too like a past topic ('{' '.join(str(like).split())[:60]}')" if like else ""

def _known(st, skip=""):
    """Every topic the channel has: long videos (premise, else title), Shorts (premise) and the bench's premises (the row `skip` aside)."""
    return ([e.get("premise") or e.get("title") for e in st.rows("Episodes")] + [s.get("premise") for s in st.rows("Specials")]
            + [r.get("premise") for r in st.rows(TAB) if str(r.get("bench_id") or "") != skip])

def _note(t):
    o = t.get("occasion") or {}
    return (f"seed rank {t['rank']} of {TOP}, format {t['format']}, rules {','.join(str(x) for x in t.get('rules') or [])}"
            + (f"; occasion {o.get('name')} UNCHECKED (it times the topic only where the pipeline's own calendar confirms its date)" if o else ""))[:300]

def _row(t, now):
    from whatifs.data import FAMILIES, FAMILY_PTYPE
    fam = t.get("family") if t.get("family") in FAMILIES else ""
    return {"bench_id": bench_id(t["rank"]), "added": iso(now), "status": WAIT, "premise": " ".join(str(t["premise"]).split())[:200],
            "headline": str(t.get("question") or t["premise"])[:90], "family": fam, "ptype": FAMILY_PTYPE.get(fam, "collective"), "claude_score": "",
            "gemini_score": "", "combined": "", "criteria_json": "{}", "source": "seed-" + now.strftime("%Y-%m"), "episode_id": "", "used_at": "",
            "note": _note(t), "src": SRC, "demand_json": "{}"}

def load(st=None, now=None, doc=None):
    """ONCE (cell SEED_DONE; SEED_ON): every seed topic that passes the code gates is ADDED to tab Premise_Bench as a WAITING row (src seed, bench_id SD<rank>);
    a row of his Sheet is never changed. A seed already on the bench is skipped, so a load cut off half-way finishes on the next run without a second row.
    Returns {"added": [...], "refused": [...]} or None when it is off or done."""
    if not S("SEED_ON", bool) or str(S("SEED_DONE") or "").strip(): return None
    st = st or store(); now = now or now_utc()
    have = {str(r.get("bench_id") or "") for r in st.rows(TAB)}
    banned = [str(r.get("phrase") or "") for r in st.rows("Banned")]
    new, refused = [], []
    for t in topics(doc):
        bid = bench_id(t["rank"])
        if bid in have: continue
        why = _gates(t, _known(st, bid) + [n["premise"] for n in new], banned)
        if why: refused.append(f"{bid} {why}"); continue
        new.append(_row(t, now))
    if new: st.append(TAB, new)
    set_setting("SEED_DONE", (f"{iso(now)} added {len(new)}, refused {len(refused)}" + (": " + "; ".join(refused) if refused else ""))[:900])
    log(f"seed: {len(new)} topic(s) added to the premise bench to wait for its two blind judges" + (f"; refused by the gates: {'; '.join(refused)}" if refused else ""))
    return {"added": [r["bench_id"] for r in new], "refused": refused}

def _tries(note):
    try: return int(str(note or "").split("judge tries ", 1)[1].split()[0])
    except (IndexError, ValueError): return 0

def judge(st=None, now=None):
    """The WAITING seeds, judged by the bench's own two blind judges (premise.score: the same criteria, the advertiser cap, the bar PREMISE_MIN_SCORE, BOTH
    judges) in one pass, under the bench refill's money door (the month's room covers the next video plus PREMISE_BENCH_EST_INR; else they wait and nothing
    else is held). The code gates run again first (the channel's past may have grown). Kept -> READY; below the bar or refused -> JUDGED; a judge that did
    not answer -> the seed waits (at most TRIES runs). Cost_Log role "seed_judge:<role>". Returns a summary or None."""
    if not S("SEED_ON", bool): return None
    st = st or store(); now = now or now_utc()
    wait = [r for r in st.rows(TAB) if r.get("src") == SRC and r.get("status") == WAIT]
    if not wait: return None
    from whatifs.manage import paused
    if paused():                                              # JOINB J2 (S-2; the desk's ruling): nothing is paid while the channel is paused - the judging runs at the first
        log(f"seed: {len(wait)} topic(s) wait for the judges - the channel is paused; they are judged at the first run after his Resume")      # tick after his Resume / Start (manage.tick), before the first pick
        return {"waiting": len(wait), "door": "paused"}
    from whatifs import governor as G, premise as PRM, models as M
    room = G.production_room_inr(); need = G.min_episode_cost_inr() * S("BUDGET_SAFETY_MARGIN", float) + S("PREMISE_BENCH_EST_INR", float)
    if room < need:
        log(f"seed: {len(wait)} topic(s) wait for the judges - the month's room (Rs {room:.0f}) is kept for videos (needs Rs {need:.0f})", "WARN")
        return {"waiting": len(wait), "door": "closed"}
    banned = [str(r.get("phrase") or "") for r in st.rows("Banned")]
    past = [e.get("premise") or e.get("title") for e in st.rows("Episodes") if e.get("premise") or e.get("title")]
    cands, out = [], {"ready": [], "judged": [], "waiting": []}
    for r in wait:
        t = topic_of(r.get("bench_id")) or {"premise": r.get("premise"), "question": r.get("headline")}
        why = _gates(t, _known(st, r["bench_id"]), banned)
        if why:
            st.update(TAB, "bench_id", r["bench_id"], {"status": "JUDGED", "note": (str(r.get("note") or "") + f"; refused at judging: {why}")[:300]}); out["judged"].append(r["bench_id"]); continue
        cands.append({"premise": r["premise"], "headline": r.get("headline") or r["premise"], "_row": r})
    if cands:
        with M.cost_as(COST_AS): PRM.score(cands, past[-25:], EPISODE)
        PRM.log_scores(cands, EPISODE, 0, "seed")
    for c in cands:
        r = c["_row"]; both = c.get("judges") == "both"; n = _tries(r.get("note")) + 1
        sc = {"claude_score": c.get("claude", ""), "gemini_score": c.get("gemini", ""), "combined": c.get("combined", ""), "criteria_json": json.dumps(c.get("criteria") or {})}
        if both:
            ok = float(c.get("combined") or 0) >= S("PREMISE_MIN_SCORE", float)
            st.update(TAB, "bench_id", r["bench_id"], dict(sc, status="READY" if ok else "JUDGED")); out["ready" if ok else "judged"].append(r["bench_id"])
        elif n >= TRIES:
            st.update(TAB, "bench_id", r["bench_id"], dict(sc, status="JUDGED", note=(str(r.get("note") or "").split("; judge tries ")[0] + f"; judge tries {n}: the two judges did not both answer")[:300]))
            out["judged"].append(r["bench_id"])
        else:
            st.update(TAB, "bench_id", r["bench_id"], {"note": (str(r.get("note") or "").split("; judge tries ")[0] + f"; judge tries {n}")[:300]}); out["waiting"].append(r["bench_id"])
    log(f"seed: judged by the bench's two blind judges - {len(out['ready'])} ready, {len(out['judged'])} below the bar or refused, {len(out['waiting'])} still waiting")
    return out

def daily(st=None, now=None):
    """The daily learning job's and Setup's step: load once, then judge whatever waits. Never raises."""
    res = {}
    for name, fn in (("load", load), ("judge", judge)):
        try: res[name] = fn(st, now)
        except Exception as e: log(f"seed: the {name} step failed ({scrub(e)[:160]}) - the next run goes on from where it stopped", "WARN")
    return res

# ------------------------------------------------------------------ the prior on the bench's order (premise.bench_rows) and the writers' hints
def own_results(st=None):
    """Do our own Shorts have results yet? True once BREAKOUT_MIN_HISTORY Shorts on the Ladder that YouTube tested (lifetime.judged) have a 48-hour reading (tab Monitor48, v48) - the channel's usual
    that breakout.short_winner measures against. From then on the seed's prior is 0: our own audience overrules it."""
    st = st or store()
    from whatifs import ladder as LAD, lifetime as LIFE
    own = {str(x.get("id") or "") for x in st.rows(LAD.TAB)} - {""}
    n = sum(1 for m in st.rows("Monitor48") if m.get("kind") == "short" and str(m.get("v48") or "").strip() != "" and str(m.get("video_key") or "") in own
            and LIFE.judged(m["v48"], m.get("published")) in LIFE.COUNTS)
    return n >= max(1, S("BREAKOUT_MIN_HISTORY", int))

def timed(t, now=None):
    """(date, name) when the seed's occasion is one the pipeline's own calendar knows (occasions.OCCASIONS) and falls inside its next OCCASION_AHEAD_DAYS
    days (occasions.ahead), else None: an unchecked occasion times nothing, and one that has passed is gone."""
    k = str(((t or {}).get("occasion") or {}).get("key") or "")
    if not k: return None
    from whatifs import occasions as OCC
    return next(((d, name) for d, key, name in OCC.ahead(now) if key == k), None)

def priors(rows, now=None, st=None):
    """{bench_id: prior} for the READY seed rows among `rows`: SEED_PRIOR_MAX x (31 - rank) / 30 added to the judged score in the bench's order (rank 1 the most);
    a seed whose occasion the calendar confirms ahead gets SEED_PRIOR_MAX x 31 / 30, the most of all. {} when the seed is off, when no seed is among the rows,
    or once our own Shorts have results (own_results)."""
    seeds = [r for r in rows if r.get("src") == SRC]
    if not seeds or not S("SEED_ON", bool): return {}
    mx = max(0.0, S("SEED_PRIOR_MAX", float))
    if not mx or own_results(st): return {}
    by = {bench_id(t["rank"]): t for t in topics()}; out = {}
    for r in seeds:
        t = by.get(str(r.get("bench_id") or ""))
        if t: out[r["bench_id"]] = round(mx * ((TOP + 1) if timed(t, now) else (TOP + 1 - t["rank"])) / TOP, 4)
    return out

def hints(topic, now=None):
    """The seed's hints for the Short's writers ('' for anything else): its two first-line ideas, its first-second picture and the counted habits it carries -
    IDEAS, never fixed text - and its occasion only where the calendar confirms it ahead. A seed's first day only: a series' later day gets none."""
    try:
        if not S("SEED_ON", bool) or (topic or {}).get("origin") != "bench" or topic.get("series"): return ""
        t = topic_of(topic.get("bench_id"))
        if not t: return ""
        rules = _doc().get("rules") or {}
        carried = [rules[str(x)] for x in t.get("rules") or [] if str(x) in rules]
        occ = timed(t, now)
        txt = ("SEED HINTS (from Shorts that broke out on other channels - ideas only, never fixed text: write your own lines): first-line ideas: "
               + " / ".join(f"'{x}'" for x in (t.get("first_lines") or [])[:2]) + f"; the first second could show: {t.get('picture')}"
               + (f"; it carries: {'; '.join(carried)}" if carried else "")
               + (f"; an occasion near: {occ[1]} on {occ[0]:%a %d %b} - an angle may use it, never the title" if occ else "") + ".")
        return txt[:700] + "\n"
    except Exception as e:
        log(f"seed hints not read: {scrub(e)[:120]}", "WARN"); return ""

def questions(st=None, now=None):
    """The research agenda's ONE open question from the seed (rnd.gaps): the length of a Short, for the strategy (D1) and the Shorts Studio (D14). [] when off."""
    if not S("SEED_ON", bool): return []
    return [("seed", "length", LENGTH_Q, "technique", ["D1", "D14"], "P2", 3)]

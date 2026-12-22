"""The work the free Claude credit does before it ends: the door with its own stops, the rows it keeps, and what the live run takes from them by itself. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, threading, time, uuid
from whatifs import core
from whatifs.core import S, FAKE, COST_TAPS, flush_costs, flush_log, iso, log, now_utc, parse_iso, safe_append, safe_rows, scrub, set_setting, store

# BATTLE part B (22 Dec 2026). Every paid call carries an id that starts CRD-win- (finance.WIDE_PREFIX): Claude models only, always direct, covered by the credit, never his money.
# Its own stop beside the credit's: WIN_USD_MOST in all (never above EVER_USD, whatever the cell says) and one for each run; both 0 = off. A run is started by hand only.
TAB, LANE, EVER_USD = "Win_Rows", "win", 165.0
PARTS = {"exam": 25.0, "topics": 30.0, "openings": 45.0, "scripts": 45.0, "repairs": 20.0}      # the most a part may cost in USD over ALL its runs, whatever is typed (their sum is EVER_USD)
SHORTS_TO_GO = 32            # the Shorts from 26 December to 31 January: the topics that get an opening and a script, strongest first
WORKERS = 6                  # calls side by side; the stop keeps room for so many of the dearest call seen
LEASE_MIN, BEAT_S = 20, 240  # a run that has not said it lives for so long is over; how often it says so (and the door is asked anew)
LIMIT = re.compile(r"usage limits?|spend(?:ing)? limit|credit balance|balance (?:is )?too low|out of credit|payment required|\b402\b", re.I)

class Shut(RuntimeError):
    """The door does not open, or has closed: nothing more is paid in this run; what was made is kept and a later run goes on from it."""

_RUN = {}; _LOCK = threading.RLock()

def prefix():
    from whatifs.org import finance as FIN
    return f"{FIN.WIDE_PREFIX}-{LANE}-"

def mine(episode): return str(episode or "").startswith(prefix())
def running(): return bool(_RUN)
def eid(tag, now=None): return f"{prefix()}{(now or now_utc()):%Y%m%d}-{_RUN.get('part', 'none')}-{tag}"

# ------------------------------------------------------------------ the rows
def rows(part=None, state=None): return [r for r in safe_rows(TAB) if (part is None or r.get("part") == part) and (state is None or r.get("state") == state)]
def body(r):
    try: d = json.loads((r or {}).get("body") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def put(part, rid, state, body_=None, rank="", premise=""):
    row = {"ts": iso(), "id": str(rid), "part": part, "state": state, "rank": rank, "premise": premise, "body": json.dumps(body_ or {}, ensure_ascii=False, separators=(",", ":")), "run": _RUN.get("id", ""), "used_by": ""}
    if not safe_append(TAB, [row]): raise Shut("its rows cannot be written: nothing more is paid for")      # an answer that cannot be kept would be paid again
    return row

# ------------------------------------------------------------------ the door
def _usd(inr): return float(inr or 0) / (S("USD_INR", float) or 117.0)

def spent_usd(part=None):
    """What this work (or one part of it) has cost in all, in USD: its Cost_Log rows, and the full cap of every repair drill that is still out (its bill comes when it ends)."""
    t = 0.0; of = lambda i: part is None or str(i).split("-")[3:4] == [part]
    for r in store().rows("Cost_Log"):
        if mine(r.get("episode_id")) and of(r["episode_id"]) and r.get("provider") == "anthropic" and r.get("basis") != "summary":
            try: t += float(r.get("inr") or 0)
            except (TypeError, ValueError): continue
    return round(_usd(t) + sum(float(body(r).get("cap") or 0) for r in (rows("drill", "OUT") if part in (None, "repairs") else [])), 4)

def why_shut(now=None, pause_ok=False):
    """The first reason the door stays shut, or "". `pause_ok` = the desk's own word, given with the start by hand, that this may run while the pipeline is paused."""
    from whatifs.org import finance as FIN
    now = now or now_utc()
    if S("WIN_USD_MOST", float) <= 0: return "WIN_USD_MOST is 0: this work is switched off"
    FIN.forget(); why = FIN.wide_why(now, pause_ok=pause_ok)
    if why: return why
    line = FIN._open_lines(now)[0]; end = dt.datetime.fromisoformat(str(line["until"])[:10] + "T23:59:59+00:00")
    if end - now < dt.timedelta(days=1): return "the credit's line ends within a day"
    if _line_left(line) <= 0: return "the credit's line is used up to its floor"
    return ""

def _line_left(line): return round(_usd(float(line["left_inr"]) - S("CREDIT_FLOOR_INR", float)), 2)

def _lease():
    try: d = json.loads(S("WIN_LEASE") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def _fresh(): core._settings_cache = None

def open_run(part, usd=None, pause_ok=False, now=None):
    """Open the door for ONE run of `part` or raise Shut with the reason. Its stop is the smallest of what is typed (else the cell WIN_RUN_USD_MOST), the part's own
    most, what WIN_USD_MOST leaves and what the credit's line has left. A second start while a run lives is refused."""
    from whatifs.org import finance as FIN
    if part not in PARTS: raise Shut(f"no such part: {part}")
    if running(): raise Shut("a run is open in this process already")
    _fresh(); now = now or now_utc(); why = why_shut(now, pause_ok)
    if why: raise Shut(why)
    ask = float(usd or 0) or S("WIN_RUN_USD_MOST", float)
    if ask <= 0: raise Shut("no stop is set for this run (WIN_RUN_USD_MOST is 0)")
    used = spent_usd(); left = min(EVER_USD, S("WIN_USD_MOST", float)) - used
    if left <= 0: raise Shut(f"the stop of all runs together is reached (USD {used:.2f} used)")
    own = PARTS[part] - spent_usd(part)
    if own <= 0: raise Shut(f"the most this part may cost is used (USD {PARTS[part]:.0f})")
    le = _lease(); at = parse_iso(str(le.get("at") or ""))
    if at and now - at < dt.timedelta(minutes=LEASE_MIN): raise Shut(f"a run of {le.get('part')} is under way (it said so at {le.get('at')}): a second start is refused")
    store().ensure_tabs()                                          # an older Sheet gets the tab and the column before anything is paid for
    rid = os.environ.get("GITHUB_RUN_ID") or uuid.uuid4().hex[:10]
    set_setting("WIN_LEASE", json.dumps({"run": rid, "part": part, "at": iso(now)}))
    if not FAKE: time.sleep(5)
    _fresh()
    if _lease().get("run") != rid: raise Shut("another start took the door in the same moment: this one is refused")
    _RUN.update(id=rid, part=part, pause_ok=pause_ok, most=round(min(ask, own, left, _line_left(FIN._open_lines(now)[0])), 2), spent=0.0, worst=0.10, calls=0,
                google_most=max(0.0, S("WIN_GOOGLE_INR_MOST", float)), google=0.0, stop="", beat=time.monotonic())
    if _tap not in COST_TAPS: COST_TAPS.append(_tap)
    core.LOG_PRIVATE[0] = True
    return dict(_RUN)

def close_run():
    with _LOCK:
        out = dict(_RUN); _RUN.clear()
    core.LOG_PRIVATE[0] = False
    if _tap in COST_TAPS: COST_TAPS.remove(_tap)
    if out:
        flush_costs()
        if _lease().get("run") == out["id"]: set_setting("WIN_LEASE", "")
    return out

def _tap(inr, provider, item):
    with _LOCK:
        if not _RUN: return
        if provider == "anthropic": u = _usd(inr); _RUN["spent"] += u; _RUN["calls"] += 1; _RUN["worst"] = max(_RUN["worst"], u)
        elif str(provider).startswith(("google", "gemini")): _RUN["google"] += float(inr or 0)

def check(episode):
    """Asked before EVERY paid call of this work (models._wide_door): raises Shut once the run's stop is near (room is kept for the calls under way), the provider said
    its limit is reached, or the door closed meanwhile."""
    with _LOCK:
        if not _RUN: raise Shut("no run is open: a call of this work is made only inside one")
        if not _RUN["stop"] and _RUN["spent"] + WORKERS * _RUN["worst"] > _RUN["most"]: _RUN["stop"] = f"this run's stop of USD {_RUN['most']:.2f} is reached"
        if not _RUN["stop"] and time.monotonic() - _RUN["beat"] > BEAT_S:
            _RUN["beat"] = time.monotonic(); _fresh(); _RUN["stop"] = why_shut(None, _RUN["pause_ok"])
            set_setting("WIN_LEASE", json.dumps({"run": _RUN["id"], "part": _RUN["part"], "at": iso()}))
        if _RUN["stop"]: raise Shut(_RUN["stop"])

def heard(err):
    """A call of this work failed: when the provider says its spend limit or balance is reached the run ends cleanly, to go on later. No card is written: nothing is asked of him."""
    with _LOCK:
        if _RUN and not _RUN["stop"] and LIMIT.search(str(err)): _RUN["stop"] = "the provider says its spend limit is reached"

def google(episode):
    """May a call of this work ask Google? Only a run whose own Google stop (WIN_GOOGLE_INR_MOST, 0 = never) is above what it used."""
    with _LOCK: return bool(mine(episode) and _RUN and _RUN["google_most"] > _RUN["google"])

def unjudged(): return "" if _RUN.get("google_most") else "Google's stop is 0: no judge of the second model family looked (the topic gate's model half, the jury's two Google judges)"

def judges(js, episode):
    """The blind jury's judges for a script of this work: without Google every one of them would be the same Claude model - then it is asked once, not three times."""
    if not mine(episode) or google(episode): return js
    from whatifs import models as M
    return tuple(j for j in js if M.starts_on_claude(M.route(j[0])[0])) or js[-1:]

# ------------------------------------------------------------------ a run, started by hand (whatifs/cli.py win; .github/workflows/research.yml; the drills: bakeoff.yml)
def run(part, usd=None, usd_all=None, pause_ok=False, half=1):
    """One run of one part: it goes on where the last one stopped. Prints counts and money, never a title, a premise or a line (the logs are public). Returns the exit code."""
    from whatifs import models as M, winparts as WP
    if usd_all not in (None, ""): set_setting("WIN_USD_MOST", f"{min(EVER_USD, max(0.0, float(usd_all))):g}"); _fresh()
    if part == "status": print("WIN: " + status(pause_ok)); return 0
    try: r = open_run(part, usd, pause_ok)
    except Shut as e: print(f"WIN {part}: refused - {scrub(str(e))}"); return 3
    print(f"WIN {part}: open, at most USD {r['most']:.2f} in this run"); said, code = [], 0; none = "" if part == "repairs" else unjudged()
    try: said = WP.RUNS[part](half) or []
    except (Shut, M.LaneClosed) as e:
        said = [f"stopped: {scrub(_RUN.get('stop') or str(e))}. What was made is kept; the next start goes on from it"]; code = 0 if _RUN.get("stop") or (isinstance(e, Shut) and part != "repairs") else 3 if isinstance(e, Shut) else 1      # a second start of the drills is refused, not ended
    except Exception as e: log(f"win {part}: {type(e).__name__}: {scrub(str(e))[:300]}", "ERROR", eid(part)); said = [f"it broke off ({type(e).__name__}; the words are in the Run_Log). What was made is kept"]; code = 1
    finally: out = close_run(); flush_log()
    for x in said + ([none] if none else []): print(f"WIN {part}: {x}")
    print(f"WIN {part}: USD {out.get('spent', 0):.2f} in {out.get('calls', 0)} calls; USD {spent_usd():.2f} of {min(EVER_USD, S('WIN_USD_MOST', float)):.2f} in all")
    return code

def status(pause_ok=False):
    n = {}
    for r in rows(): k = f"{r.get('part')} {r.get('state')}"; n[k] = n.get(k, 0) + 1
    return (f"the door is {'shut: ' + w if (w := why_shut(None, pause_ok)) else 'open'}; USD {spent_usd():.2f} of {min(EVER_USD, S('WIN_USD_MOST', float)):.2f} used; "
            + (", ".join(f"{k} {v}" for k, v in sorted(n.items())) or "no rows yet"))

# ------------------------------------------------------------------ THE LIVE RUN takes what was made (shorts2.pick_topic, shorts2.write, premise.bench_rows); no row = as before
def on(): return S("WIN_TAKE_ON", bool)
def _low(x): return " ".join(str(x or "").lower().split())

def prep(b):
    """What this work wrote on a bench row (column `prep`): {"rank", "undated", "facts"}; {} for every other row."""
    try: d = json.loads(b.get("prep") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def rank(b):
    """The place a bench row won in the duels (1 = the strongest), or None: bench_rows puts ranked rows first, in this order."""
    r = prep(b).get("rank") if on() else None
    return int(r) if isinstance(r, (int, float)) and r >= 1 else None

FROM_OPENING = ("title", "first_sentence", "first_picture")
def dress(topic, fmt=None):
    """The topic as the live run picked it, with its prepared opening (title, first sentence, first picture: fixed for the writer as a launch slate's are; the five
    first pictures and the facts: told to him) when one waits for this premise. Else the topic, unchanged."""
    from whatifs import formats as FMT
    if not topic or not on() or topic.get("slate_id") or (fmt is not None and fmt not in FMT.SLATE_FORMS): return topic
    k = _low(topic.get("premise")); f = next((prep(b).get("facts") for b in safe_rows("Premise_Bench") if _low(b.get("premise")) == k and prep(b).get("facts")), "")
    r = next((r for r in reversed(rows()) if r.get("part") in ("opening", "follow") and r.get("state") == "READY" and _low(r.get("premise")) == k), None); d = body(r)
    if not r or not all(str(d.get(x) or "").strip() for x in FROM_OPENING): return dict(topic, facts=f) if f else topic
    return dict(topic, prep=r["id"], pictures=[str(x) for x in d.get("pictures") or []][:5], **{x: str(d[x]).strip() for x in FROM_OPENING}, **({"facts": d.get("facts") or f} if d.get("facts") or f else {}))

def told(topic):
    """The writer's lines about a prepared topic: the five first pictures; and the facts where no fixed opening carries them."""
    t = topic if isinstance(topic, dict) else {}; out = ""
    if t.get("prep") and t.get("pictures"): out += "THE FIRST FIVE PICTURES (judged beside real hits; scenes 1 to 5 take them in this order, each another picture; change one only where your line cannot stand on it): " + " | ".join(f"{i + 1}. {p}" for i, p in enumerate(t["pictures"])) + "\n"
    if t.get("facts") and not t.get("prep") and not t.get("slate_id"): out += f"FACTS (checked, with their sources; say nothing stronger): {t['facts']}\n"
    return out

def variants(n, episode):
    """How many scripts are written for one Short: eight for the main script of this work, three for a follow-up; for every other Short the live number."""
    return n if not mine(episode) else 3 if "-F" in str(episode)[len(prefix()):] else 8

_TALLY = []                  # this run's scripts, each as the list of the rules that refused it at the first try ([] = none did)
def tally(outs, fmt, hist, pin, episode):
    from whatifs import shorts2 as SH, formats as FMT
    for o in outs:
        bad = SH.valid(o, fmt) or FMT.rota_free(SH._slate_free(SH.SEAT.script_issues(o, fmt, hist), pin))
        with _LOCK: _TALLY.append([re.sub(r"\d+", "N", str(x).split(":")[0])[:60].strip() for x in bad])

def script(topic, fmt, hist, episode):
    """The script that waits for this topic, or None (the live writer writes, as before). It passes the NEWEST rules once more before its voice is bought: its shape and
    every measured problem the writer would be asked to mend. One the short gate held is not handed over again; one whose job broke off is."""
    from whatifs import shorts2 as SH, formats as FMT
    if not on() or mine(episode) or not topic or fmt not in FMT.SLATE_FORMS: return None
    k = _low(topic.get("premise")); by = {str(r.get("id")): r for r in SH._rows()}
    free = lambda r: r.get("state") == "READY" or (r.get("state") == "TAKEN" and str(r.get("used_by")) in by and SH._failed(by[str(r["used_by"])]))
    r = next((r for r in reversed(rows()) if r.get("part") in ("script", "follow") and free(r) and _low(r.get("premise")) == k), None); sc = body(r).get("script")
    if not isinstance(sc, dict): return None
    from whatifs.org import runner as ORG
    no = ORG._adoptable(store(), "D14", proof(sc))[1] if ORG.on() else ""      # the department's gate takes a script made ahead only with the proof of the run that wrote it
    if no: log(f"the prepared script {r['id']} has no proof of its run ({no}): the live writer writes", "WARN", episode, public="a prepared script has no proof of its run: the live writer writes"); return None
    if topic.get("origin") == "breakout" and topic.get("frame"): sc["subjects_used"] = [topic["frame"]] + [u for u in (topic.get("used") or []) if u != topic["frame"]]
    bad = SH.valid(sc, fmt) or FMT.rota_free(SH._slate_free(SH.SEAT.script_issues(sc, fmt, hist), SH.slate_fixed(topic)))
    if bad:
        store().update(TAB, "id", r["id"], {"state": "OLD", "used_by": episode}); log(f"the prepared script {r['id']} does not pass today's rules ({'; '.join(bad)[:200]}): the live writer writes", "WARN", episode, public="a prepared script does not pass today's rules: the live writer writes"); return None
    store().update(TAB, "id", r["id"], {"state": "TAKEN", "used_by": episode}); log(f"the prepared script {r['id']} is taken: nothing is paid for a writer", "INFO", episode)
    return dict(sc, _write=dict(sc.get("_write") or {}, prepared=r["id"]))

def proof(sc):
    """The department run that wrote a prepared script (its Sessions id), carried over to the Short that takes it (runner.work adopt=); None for no such script."""
    return ((sc or {}).get("_write") or {}).get("session") or None

def follow(premise, spent):
    """The follow-up made ready for a Short of this premise, as shorts2._new_subject hands one over ({"premise", "bench_id"}), or None. The first that is not told yet."""
    if not on(): return None
    k = _low(premise); r = next((r for r in rows("follow", "READY") if _low(body(r).get("parent")) == k and _low(r.get("premise")) not in {_low(x) for x in spent}), None)
    return {"premise": r["premise"], "bench_id": r["id"], "src": "original", "combined": body(r).get("combined", "")} if r else None

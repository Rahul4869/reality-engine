"""Machine time: the month's GitHub machine minutes counted from job times, the warnings before the monthly limit and the room check before big jobs. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, math, datetime as dt
from whatifs.core import S, set_setting, env, log, now_utc, iso, parse_iso, FAKE, scrub

API = "https://api.github.com"
MARGIN = 0.30          # USD kept aside for what the count cannot see (no token of the pipeline reads his billing page)
CAP = 30               # job-list calls in one pass at most; the rest waits for the next tick (the count is then "behind" and holds nothing)
FRESH_H = 3            # a count older than this many hours holds nothing
TEST_WF = ("Checks", "Claude build", "Repair Bot")
# M11 (the private repository): USD on the 2-core machine until the count has measured the bitten check and the whole suite (900 minutes on six machines); constants, so an old Sheet cell changes nothing
EST_PRIVATE = {"bitten": 0.36, "suite": 5.4, "lookahead": 0.12, "study": 0.01}
POSTING_KINDS = ("repair", "build", "suite", "lookahead", "study")          # none of these starts when the rest of the month's films and Shorts need the minutes
POSTING = "posting comes first"
LOOKAHEAD_DAYS = (3, 9)          # from the day of lookahead.yml's cron, a week
BUTTONS = [("Budget +5 USD", "RAISE5"), ("Budget -5 USD", "LOWER5")]
WORDS = {"produce": "The next long video", "short": "The next Short", "build": "A change you ordered", "repair": "A code repair", "stage": "The long film's drawing",
         "lookahead": "The monthly look ahead", "study": "A hit film's study"}
RAISED = ("When you raise GitHub's budget, tap I raised it for GitHub on the dashboard and type the US dollars you added: the pipeline cannot read "
          "GitHub's budget itself.")      # T14 (F73): a raise of any figure is told by "I raised it" (dash.funded), never by USD 5 taps; T14b (job 26): the dollars added, not a total
OVER = ("If you raised GitHub's budget, tap I raised it for GitHub on the dashboard and type the US dollars you added: the pipeline cannot read "
        "GitHub's budget itself.")      # T14b (job 26): "over" goes when GitHub still runs past the counted limit - often because he raised already
TAPS = "<p>The Budget +5 USD and Budget -5 USD taps move the count by USD 5 only; a raise of another amount is told with I raised it.</p>"      # T14b: on every card that carries the two taps
PAY = "<p>To have it made now GitHub needs a payment method with a monthly budget for Actions. " + RAISED + "</p>"


def _h():
    tok = env("GH_ACTIONS_TOKEN") or env("GH_TOKEN") or env("GH_MERGE_TOKEN")      # the run's own token first: it reads Actions; the merge token may not
    return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}

def _get(path, **params):
    import requests
    r = requests.get(API + "/repos/" + env("GH_REPO") + path, headers=_h(), params=params, timeout=30)
    if r.status_code >= 300: raise RuntimeError(f"GitHub answered {r.status_code} for {path}")
    return r.json()

def _pairs(key):
    """The cell "a=1,b=2" as {name: number}; a name the cell lacks or spells badly keeps the shipped value."""
    from whatifs.core import DEFAULTS
    out = {}
    for text in (DEFAULTS[key][0], str(S(key) or "")):
        for part in text.split(","):
            k, _, v = part.partition("=")
            try: out[k.strip()] = float(v)
            except ValueError: pass
    return out

def _mean(xs):
    xs = [float(x) for x in xs or [] if isinstance(x, (int, float))]
    return sum(xs) / len(xs) if xs else 0.0

def _day(d): return f"{d.day} {d:%b}"
def _when(t):
    from whatifs.notify import his_time      # JOIN3 P3 (his item 638): his time, never a UTC clock
    return his_time(t)

FILMS_WF = ("Films", "Special reel")      # special.yml's name, and the name its runs of before 31 Dec 2026 still carry

DRAW_WF = ("Stage", "Own movement", "3D kit")      # a long film's drawing: stage.yml, and our own movement (ownmove.yml, six machines a film; 1 Jan 2027)

def klass(wf, job):
    """Which share of the month a job's minutes belong to: "test" (a change's tests and builds), "prod" (a long video, a Short, a fix), "stage" (the drawing of a long film, its own share) or "base"."""
    if wf in DRAW_WF: return "stage"
    if wf in TEST_WF: return "test"
    if (wf == "Pipeline" and str(job).startswith("produce")) or (wf in FILMS_WF and job == "special") or wf == "Fix held video": return "prod"
    return "base"

def _minutes(job, since, now=None, first=None):
    """GitHub's billed minutes of one job: 0 unless it ran on GitHub's own machines, started at or after `since` and (with `first`, R6) ended - or
    runs now - at or after `first`: each job counts in the month it ended; else rounded up, at least 1."""
    st = parse_iso(job.get("started_at"))
    if str(job.get("runner_group_name") or "") != "GitHub Actions" or not st or st < since: return 0
    end = parse_iso(job.get("completed_at")) or now or now_utc()
    if first and end < first: return 0
    return max(1, math.ceil((end - st).total_seconds() / 60))

_VIS = []      # the run's ONE read of the code's visibility (repo_public), kept for the rest of the run

def repo_public():
    """Help desk 3 ruling 8.3 (19 Dec 2026; his item 892): the ONE read of the code's visibility on GitHub, kept for the run - True public, False
    private, None not read. It feeds the machine count (billed, F1) and the GitHub cell of his one tap (allin.cells); None counts as private, the
    careful side. Fake mode reads the cell REPO_VISIBILITY only. A read is written to REPO_VISIBILITY (the dashboard's line, the next run); a read
    that fails keeps the last one written."""
    if _VIS: return _VIS[0]
    seen = {"public": True, "private": False}.get(str(S("REPO_VISIBILITY") or "").strip().lower())
    if not FAKE:
        try:
            j = _get("")
            v = str(j.get("visibility") or "").lower()
            if v not in ("public", "private") and isinstance(j.get("private"), bool): v = "private" if j["private"] else "public"
            if v in ("public", "private"):
                if seen is not (v == "public"):
                    if seen and v == "private": set_setting("REPO_PRIVATE_FROM", now_utc().strftime("%Y-%m-%d"))      # A10 (24 Dec 2026): GitHub's money is kept out for the private days only (allin._private_most)
                    set_setting("REPO_VISIBILITY", v)
                seen = v == "public"
            else: log("the code's visibility: GitHub's answer has no visibility - the last read stands", "WARN")
        except Exception as e: log(f"the code's visibility was not read ({scrub(e)[:100]}) - the last read stands", "WARN")
        _VIS.append(seen)                                  # live: one read a run; fake mode reads the cell each time (a test's planted state never leaks into the next)
    return seen

def billed(job, since, now=None, first=None):
    """USD one job costs: its billed minutes at the rate of its machine (MACHINE_RATES: std = 2-core, slim = 1-core). F1 (ruling 8.3): while the code
    is public GitHub's standard machines cost nothing ("free and unlimited on public repositories", docs.github.com GitHub-hosted runners
    reference, read 19 Dec 2026); the 1-core slim machine is not proven free there and is still counted."""
    slim = "ubuntu-slim" in (job.get("labels") or [])
    if not slim and repo_public(): return 0.0
    return _minutes(job, since, now, first) * _pairs("MACHINE_RATES")["slim" if slim else "std"]

def _since(now):
    first = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return max(first, parse_iso(S("MACHINE_COUNT_FROM")) or first)

def _blank(m, day):
    return {"m": m, "day": day, "done": {}, "usd": {"base": 0.0, "prod": 0.0, "test": 0.0, "stage": 0.0}, "days": {}, "live": 0.0,
            "avg": {"produce": [], "short": [], "checks": [], "stage": []}, "at": "", "behind": False, "err": "", "last": {}}

def _state(now):
    """The count's cell as a dict; unreadable or empty = a fresh one. A new month starts usd again; `last` keeps the old month's usd; the open day and
    `done` stay (R6: a run of the old month's last hours is still listed, each job counted in the month it ended); avg and days stay (the newest 9 days).
    `done` is keyed "run id:attempt" (a key of an older cell without ":" is attempt 1)."""
    m = now.strftime("%Y-%m"); fresh = _blank(m, _since(now).date().isoformat())
    try: st = json.loads(S("MACHINE_TIME_STATE") or "{}")
    except ValueError: st = {}
    if not isinstance(st, dict) or not st.get("m"): return fresh
    st = {**fresh, **st}
    if not all(isinstance(st[k], dict) for k in ("done", "usd", "days", "avg", "last")): return fresh
    st["done"] = {(k if ":" in k else f"{k}:1"): v for k, v in st["done"].items()}
    if st["m"] != m:
        cf = parse_iso(S("MACHINE_COUNT_FROM")); day = max(str(st.get("day") or fresh["day"]), cf.date().isoformat()) if cf else str(st.get("day") or fresh["day"])
        st = {**fresh, "day": day, "done": {k: v for k, v in st["done"].items() if v >= _before(day)}, "last": dict(st["usd"]), "avg": st["avg"], "days": st["days"],
              "err": st.get("err", "")}
    st["days"] = {d: st["days"][d] for d in sorted(st["days"])[-9:]}
    return st

def _before(day):
    """The day before an ISO day, as ISO: every pass lists again from it (R6: a run GitHub lists late is still found)."""
    return (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()

def _need(st):
    est = _pairs("MACHINE_EST_USD"); a = st["avg"]; checks = _mean(a.get("checks")) or est["checks"]
    suite = _mean(a.get("checks")) or EST_PRIVATE["suite"]
    if _private(): checks = _mean(a.get("bitten")) or EST_PRIVATE["bitten"]          # M11: the check of a repair or a build is then the bitten tests
    return {"produce": _mean(a.get("produce")) or est["produce"], "short": _mean(a.get("short")) or est["short"], "checks": checks, "build": est["build"] + checks,
            "stage": 0.0 if _stage_free() else _mean(a.get("stage")) or est["stage"], "suite": suite, "lookahead": EST_PRIVATE["lookahead"], "study": EST_PRIVATE["study"]}

def _private():
    """Was the code last read as private (cell REPO_VISIBILITY, as repo_public writes it)?"""
    return str(S("REPO_VISIBILITY") or "").strip().lower() == "private"

def _stage_free():
    """Does a drawing cost no minute of GitHub: the code is public (the last read), or it is drawn on Modal (stagejob.where)? Our own movement is never drawn on Modal: free only while the code is public."""
    from whatifs import movers as MV, stagejob as SJ
    seen = str(S("REPO_VISIBILITY") or "").strip().lower(); return seen == "public" or not MV.whole() and SJ.where(False if seen == "private" else None) == "modal"

def _stage_left(now, each):
    """The drawing's own share: `each` for every long film still planned this month."""
    if each <= 0: return 0.0
    try:
        from whatifs import governor as G
        return G.long_kept(now) * each if G.long_first() else 0.0
    except Exception as e: log(f"machine time: the films still planned were not read ({scrub(e)[:100]}) - no drawing's share is held", "WARN"); return 0.0

def _expect(wf, jobs, need):
    """What a run not finished yet is expected to cost in all: a long video, a Short or a change's tests; 0 for the clock's small jobs. Only jobs that
    have started count (a produce job the tick may still skip is not a long video)."""
    ks = {klass(wf, str(j.get("name") or "")) for j in jobs if j.get("status") == "in_progress" or (j.get("status") == "completed" and j.get("conclusion") != "skipped")}
    if "stage" in ks: return need["stage"]
    if "prod" in ks: return need["short"] if wf in FILMS_WF else need["produce"]
    if "test" in ks and wf == "Checks" and _private() and any(str(j.get("name") or "").startswith("guard_and_rehearsal") and j.get("conclusion") != "skipped" for j in jobs): return need["suite"]
    if "test" in ks: return need["checks"] if wf == "Checks" else need["build"]
    return 0.0

STUCK_DAYS = 3      # a run GitHub still lists as unfinished after this many days is stuck, not working: GitHub ends a job after 6 hours (docs.github.com, Actions limits, read 22 Dec 2026)
                    # and one run of 7 Dec stood "queued" for 15 days. It held the open day, so `done` was never pruned and grew towards the 49,000 characters core._cell keeps of a cell

def count(now=None):
    """One pass over the runs GitHub lists from the day before the first day not yet complete to today (CAP job-list calls at most), then ONE write
    of the cell. R6: a run is counted once for each attempt (done keys "run id:attempt"), each job in the month it ended - a run listed late, re-run
    or running across the 1st is counted all the same, and the month's count only ever grows.
    A missing token or GH_REPO raises: each_tick records it, so a count that never runs is told."""
    if FAKE: return None
    if not (env("GH_REPO") and (env("GH_ACTIONS_TOKEN") or env("GH_TOKEN") or env("GH_MERGE_TOKEN"))): raise RuntimeError("no GitHub token or GH_REPO in this job")
    now = now or now_utc(); st = _state(now); need = _need(st)
    first = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0); since = parse_iso(S("MACHINE_COUNT_FROM")) or first - dt.timedelta(days=31)
    done, usd, days, avg = st["done"], st["usd"], st["days"], st["avg"]
    calls, live, open_day, behind = 0, 0.0, None, False
    d, today = dt.date.fromisoformat(_before(st["day"])), now.date()
    while d <= today and not behind:
        runs, page = [], 1
        while True:
            got = _get("/actions/runs", created=d.isoformat(), per_page=100, page=page).get("workflow_runs") or []
            runs += got
            if len(got) < 100: break
            page += 1
        for run in sorted(runs, key=lambda r: str(r.get("created_at") or "")):
            rid = str(run.get("id")); n = int(run.get("run_attempt") or 1)
            if f"{rid}:{n}" in done: continue
            if run.get("status") == "completed" and run.get("conclusion") == "skipped": done.update({f"{rid}:{a}": d.isoformat() for a in range(1, n + 1)}); continue
            if calls >= CAP: behind = True; open_day = open_day or d; break
            jobs = _get(f"/actions/runs/{rid}/jobs", filter="all", per_page=100).get("jobs") or []; calls += 1
            jobs = [j for j in jobs if f"{rid}:{int(j.get('run_attempt') or n)}" not in done]          # R6: an attempt already counted is never counted again
            wf = str(run.get("name") or "")
            stuck = run.get("status") != "completed" and (now - (parse_iso(run.get("run_started_at") or run.get("created_at")) or now)).total_seconds() > STUCK_DAYS * 86400
            if stuck: jobs = [j for j in jobs if j.get("status") == "completed"]      # what it finished is counted, once, below; the rest never ran
            elif run.get("status") != "completed":
                live += max(sum(billed(j, since, now, first) for j in jobs if j.get("started_at")), _expect(wf, jobs, need)); open_day = open_day or d; continue
            mins, total = 0, 0.0
            for j in jobs:
                name = str(j.get("name") or ""); k = klass(wf, name); c = billed(j, since, now, first)
                usd[k] = round(usd.get(k, 0.0) + c, 4); mins += _minutes(j, since, now, first); total += c
                jd = str(j.get("completed_at") or j.get("started_at") or d.isoformat())[:10]
                row = days.setdefault(jd, {"base": 0.0, "prod": 0.0, "test": 0.0, "stage": 0.0}); row[k] = round(row.get(k, 0.0) + c, 4)
                if c and j.get("conclusion") == "success" and wf == "Pipeline" and name.startswith("produce"): avg["produce"] = (avg.get("produce", []) + [round(c, 4)])[-3:]
                if c and j.get("conclusion") == "success" and wf in FILMS_WF and name == "special": avg["short"] = (avg.get("short", []) + [round(c, 4)])[-3:]
            if wf == "Checks" and run.get("conclusion") in ("success", "failure"):
                key = "bitten" if any(str(j.get("name") or "") == "bitten" and j.get("conclusion") != "skipped" for j in jobs) else "checks"
                if mins >= (5 if key == "bitten" else 60): avg[key] = (avg.get(key, []) + [round(total, 4)])[-3:]
            if wf in DRAW_WF and run.get("conclusion") == "success" and total: avg["stage"] = (avg.get("stage", []) + [round(total, 4)])[-3:]
            done.update({f"{rid}:{a}": d.isoformat() for a in range(1, n + 1)})
        d += dt.timedelta(days=1)
    st["day"] = (open_day or today).isoformat()
    st["done"] = {k: v for k, v in done.items() if v >= _before(st["day"])}
    st["days"] = {k: days[k] for k in sorted(days)[-9:]}
    st.update(live=round(live, 4), at=iso(now), behind=behind, err="")
    set_setting("MACHINE_TIME_STATE", json.dumps(st, separators=(",", ":"), sort_keys=True))
    return st

def reading(now=None):
    """The count as the dashboard, the gates and the warnings read it - pure, from the cell, never the network."""
    now = now or now_utc(); st = _state(now); est = _pairs("MACHINE_EST_USD"); today = now.date()
    renew = (today.replace(day=28) + dt.timedelta(days=4)).replace(day=1); days_left = (renew - today).days
    used = sum(float(v) for v in st["usd"].values()); live = float(st.get("live") or 0); limit = S("MACHINE_LIMIT_USD", float)
    left = limit - used - live
    whole = [st["days"][k] for k in sorted(st["days"]) if k < st["day"] and k < today.isoformat()][-7:]
    base_day = _mean([x.get("base", 0.0) for x in whole]) if len(whole) >= 2 else est["base_day"]
    pace = _mean([sum(float(v) for v in x.values()) for x in whole]) if len(whole) >= 2 else 0.0
    reserve = days_left * base_day + MARGIN
    wall = today + dt.timedelta(days=int(max(left, 0.0) / pace)) if pace > 0 else None
    wall = wall if wall and wall < renew else None
    last_prod = float((st.get("last") or {}).get("prod") or 0)
    prod_left = days_left / (renew - today.replace(day=1)).days * (last_prod if last_prod > 0 else est["prod_month"])
    at = parse_iso(st.get("at")); fresh = bool(at) and (now - at).total_seconds() <= FRESH_H * 3600 and not st.get("behind")
    if fresh:
        line = (f"Machine time (GitHub): USD {used:.2f} of {limit:.2f} used this month" + (f", USD {live:.2f} more running now" if live >= 0.005 else "")
                + f". The clock and your taps need about USD {reserve:.2f} more until {_day(renew)}."
                + (f" At this pace the limit is reached on {_day(wall)}." if wall else (" At this pace it lasts the month." if pace > 0 else "")))
    else: line = f"Machine time (GitHub): last counted {_when(at)}: too old to act on." if at and not st.get("behind") else "Machine time (GitHub): not counted yet."
    sent = str(S("MACHINE_WARN_SENT") or "").split(",")
    tag = "Held" if any(t.startswith(now.strftime("%Y-%m") + ":held:") for t in sent) else ("Low" if fresh and (left < reserve or wall) else "")
    need = _need(st)
    return {"used": used, "live": live, "limit": limit, "left": left, "days_left": days_left, "base_day": base_day, "reserve": reserve, "pace": pace,
            "stage_left": _stage_left(now, need["stage"]), "wall": wall, "need": need, "prod_left": prod_left, "renew": renew, "fresh": fresh, "err": st.get("err", ""), "line": line, "tag": tag,
            "src": "GitHub Actions job times, counted by the pipeline"}

INCLUDED = 12.0        # USD of machine time a month his GitHub plan includes (the limit's own words in core.py: "the included 12 plus the owner's own GitHub budget")

def _bill():
    try: b = json.loads(S("GITHUB_BILL") or "{}")
    except ValueError: b = {}
    return b if isinstance(b, dict) else {}

def read_bill(now=None):
    """MONEY SCREEN (his item 1014): GitHub's OWN bill of the month (what it charges for Actions after every discount), once a UTC day, into the cell
    GITHUB_BILL. Only a token of his with the account permission "Plan: read" may read it; refused, the pipeline's count is shown, marked counted.
    Shown only: no gate, hold or limit reads it."""
    tok = env("GH_MERGE_TOKEN"); now = now or now_utc(); day = now.date().isoformat(); b = _bill()
    if FAKE or not tok or "/" not in str(env("GH_REPO") or "") or b.get("tried") == day: return None
    import requests
    b["tried"] = day
    r = requests.get(f"{API}/users/{env('GH_REPO').split('/')[0]}/settings/billing/usage", params={"year": now.year, "month": now.month}, timeout=30,
                     headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    if r.status_code == 200:
        items = [x for x in (r.json().get("usageItems") or []) if str(x.get("product") or "").lower() == "actions"]
        b.update(m=now.strftime("%Y-%m"), usd=round(sum(float(x.get("netAmount") or 0) for x in items), 4), at=iso(now))
    else: log(f"GitHub's own bill was not read (GitHub answered {r.status_code}) - the pipeline's count is shown, marked counted")
    set_setting("GITHUB_BILL", json.dumps(b, separators=(",", ":"), sort_keys=True))
    return b

def month_cost(now=None):
    """What GitHub's machines cost HIM this month: {"usd", "since", "at", "real"} - its own bill when this month's was read (with the days counted after
    it, none while the code is public: GitHub charged USD 0.00 for every machine on 19, 20 and 21 Dec 2026, the first whole days it was), else the
    count less the USD 12 his plan includes; at "" = nothing read. Pure, from the cells."""
    now = now or now_utc(); b = _bill(); st = _state(now)
    if b.get("m") == now.strftime("%Y-%m") and b.get("at"):
        return {"usd": float(b.get("usd") or 0), "at": b["at"], "real": True,
                "since": 0.0 if repo_public() is True else sum(float(v) for d, x in st["days"].items() if d > str(b["at"])[:10] for v in x.values())}
    return {"usd": max(0.0, sum(float(v) for v in st["usd"].values()) + float(st.get("live") or 0) - INCLUDED), "since": 0.0, "at": str(st.get("at") or ""), "real": False}

def shown(now=None):
    """The reading as his screens show it, never a gate's: once GitHub's own bill of this month was read, what is used is that bill, the USD 12 his plan
    includes and the days counted since it; without one it is the count itself."""
    r = reading(now); c = month_cost(now)
    if not (c["real"] and r["fresh"]): return r
    used = (INCLUDED if c["usd"] > 0 else min(INCLUDED, r["used"])) + c["usd"] + c["since"]; left = r["limit"] - used - r["live"]
    return dict(r, used=used, left=left, wall=None, tag=r["tag"] if r["tag"] == "Held" else ("Low" if left < r["reserve"] else ""),
                line=f"Machine time (GitHub): USD {used:.2f} of {r['limit']:.2f} used this month. The clock and your taps need about USD {r['reserve']:.2f} more until {_day(r['renew'])}.",
                src=f"GitHub's own bill, read {_when(c['at'])}" + (", and the days counted since" if c["since"] else ""))

def posting_need(r, now):
    """(USD, long films, Shorts): what the rest of the month's posting still needs on a private repository - the clock and releases (the reading's reserve), each long film
    still planned with its drawing, and each Short of the month not yet made."""
    from whatifs import governor as G, makeup as MU, shorts2 as SH2, storyshort as STY
    films, shorts = max(0, G.long_kept(now)), 0
    if S("SHORTS_TRACK_ON", bool):
        plan = MU.month_count(now.strftime("%Y-%m"), now) if MU.on() or STY.on() else max(1, S("SHORTS_PER_MONTH", int))
        shorts = max(0, plan - SH2.made_this_month(now))
    return r["reserve"] + films * (r["need"]["produce"] + r["need"]["stage"]) + shorts * r["need"]["short"], films, shorts

def room(kind, now=None):
    """(ok, why) before a big job starts - kind produce | short | stage | build | repair, or suite | lookahead | study. A Short and a change keep the drawing's share of the long films still planned too. Open whenever the count is not fresh (no count, an old one, one still
    catching up) or more is used than the limit (GitHub then plainly does not block); shut only when what is left cannot carry the job AND keep the
    clock's share (and, for a change, the month's remaining videos' share). The clock, his taps and releases are never held.
    M11, a private repository: POSTING COMES FIRST - a repair, a build, the whole suite, the look ahead and a hit study start only while what is left after them still carries
    posting_need, also when more is used than the limit; the whole suite never starts on a count that is not fresh."""
    now = now or now_utc(); r = reading(now); first = kind in POSTING_KINDS and _private()
    if not r["fresh"]: return (False, "this month's machine time was not counted lately") if kind == "suite" else (True, "")
    if r["used"] > r["limit"] + 0.5 and not first: return True, ""
    need = r["need"]["build" if kind == "repair" else kind]; films = r["stage_left"] if kind in ("short", "build") else 0.0
    if first:
        post, n, shorts = posting_need(r, now)
        if r["left"] - need < post:
            return False, (f"USD {max(r['left'], 0.0):.2f} of machine time is left this month and the {n} long films and {shorts} Shorts still planned, "
                           f"with the clock, need about USD {post:.2f}: {POSTING}")
    keep = r["reserve"] + films + (r["prod_left"] if kind == "build" else 0.0)
    if r["left"] - need >= keep: return True, ""
    who = "the clock and this month's videos need" if kind == "build" else "the clock and the long films' drawing need" if films else "the clock needs"
    return False, f"USD {r['left']:.2f} of machine time is left this month; this needs about USD {need:.2f} and {who} USD {keep:.2f} until {_day(r['renew'])}" + (f": {POSTING}" if first else "")

def suite_full(now=None):
    """May the whole suite be asked for on a private repository? Only from money the month's posting does not need; anything unread = no. Public: Checks runs it by itself."""
    try: return repo_public() is False and room("suite", now)[0]
    except Exception as e: log(f"the whole suite is not asked for, the month could not be read ({scrub(e)[:120]})", "WARN"); return False

def look_ahead(now=None):
    """The monthly look ahead of a private repository: its schedule starts no machine there (lookahead.yml), so the tick starts it, once a month from the 3rd to the 9th, on a fresh count, when the posts do not need the time."""
    now = now or now_utc(); tag = f"{now:%Y-%m}:ahead"
    sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t]
    if not _private() or not LOOKAHEAD_DAYS[0] <= now.day <= LOOKAHEAD_DAYS[1] or tag in sent or not reading(now)["fresh"]: return
    ok, why = room("lookahead", now)
    if not ok: held("lookahead", why); return
    from whatifs import builds as BLD
    if BLD.dispatch("lookahead.yml", {}):
        sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t]
        set_setting("MACHINE_WARN_SENT", ",".join((sent + [tag])[-24:]))

def held(kind, why, keep=None):
    """A job held for machine time: an order of his (`keep`) is kept in MACHINE_HELD_BUILDS (newest 5) for the tick to start when room is back; he is
    told once a month a kind - a long video or a Short first by the alarm (e-mail, WhatsApp and dashboard at once). Never raises."""
    try:
        now = now_utc(); m = now.strftime("%Y-%m")
        if keep is not None:
            try: kept = json.loads(S("MACHINE_HELD_BUILDS") or "[]")
            except ValueError: kept = []
            kept = kept if isinstance(kept, list) else []
            if keep not in kept: set_setting("MACHINE_HELD_BUILDS", json.dumps((kept + [keep])[-5:]))
        first = POSTING in str(why)          # M11: one message a month says it for every kind that waits for the posting
        sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t]; tag = f"{m}:held:{'posting' if first else kind}"
        if tag in sent: return
        from whatifs import notify as NT
        words, renew = WORDS.get(kind, "A job"), _day(reading(now)["renew"])
        again = (f"It starts by itself as soon as there is room, on {renew} at the latest." if kind in ("produce", "short") or keep is not None
                 else f"It is asked for again by itself once there is room, on {renew} at the latest.")
        html = f"<p>{words} is held for machine time: {why}.</p><p>{again} Videos already made are released as planned; the dashboard and WhatsApp keep working.</p>" + PAY + TAPS
        if first:
            html = (f"<p>Posting comes first. {why}.</p><p>So no repair, build, look ahead or hit study starts for now. Films and Shorts are made and posted as planned. "
                    f"What waits is asked for again once there is room, on {renew} at the latest.</p>" + PAY + TAPS)
        if kind in ("produce", "short"): NT.mail("pipeline_stop", "Held for machine time", html, dedupe_key=f"pipeline_stop|machine|{m}")
        NT.mail("machine_time", "Repairs and builds wait: posting comes first" if first else f"{words} is held for machine time", html, buttons=BUTTONS, dedupe_key=f"machine_time|{m}|held|{kind}")
        set_setting("MACHINE_WARN_SENT", ",".join((sent + [tag])[-24:]))
    except Exception as x: log(f"machine time: a hold was not told ({scrub(x)[:160]}); it is told at the next hold", "WARN")

def watch(now=None):
    """The month's messages, each once (tags in MACHINE_WARN_SENT, as costguard.spend_monitor keeps SPEND_WARN_SENT): each percentage of the limit
    passed, the day the limit is reached at this pace, the clock itself at risk (an alarm), more used than the pipeline's limit; and a count that has
    failed for a day. Each message in its own try. Returns the tags sent now."""
    from whatifs import notify as NT
    now = now or now_utc(); m = now.strftime("%Y-%m"); r = reading(now); day = now.date().isoformat()
    sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t and (":blind:" not in t or t.endswith(day))]; new = []      # R3: an old day's blind tag is let go, so it never pushes out a month's tag
    def tell(tag, send):
        if f"{m}:{tag}" in sent: return
        try: send(); new.append(f"{m}:{tag}")
        except Exception as x: log(f"machine time: a message was not sent ({scrub(x)[:120]}); it is tried again at the next tick", "WARN")
    if not r["fresh"]:
        err = parse_iso(r["err"])
        if err and (now - err).total_seconds() > 24 * 3600:                                    # R3: once a UTC day, kept in MACHINE_WARN_SENT like the others
            tell(f"blind:{day}", lambda: NT.mail("machine_time", "Machine time could not be counted", f"<p>The pipeline has not been able to count GitHub's machine time since {_when(err)}. "
                 "Nothing is held while it cannot count: every job runs as usual, and the count is tried again at every tick.</p>", dedupe_key=f"machine_time|blind|{day}"))
        if new: set_setting("MACHINE_WARN_SENT", ",".join((sent + new)[-24:]))
        return new
    html = f"<p>{r['line']}</p>"
    for p in sorted(int(x) for x in str(S("MACHINE_WARN_PCTS") or "").split(",") if x.strip().isdigit()):
        if r["used"] >= r["limit"] * p / 100:
            tell(str(p), lambda p=p: NT.mail("machine_time", f"Machine time: {p}% of this month's USD {r['limit']:.0f} used", html + TAPS, buttons=BUTTONS, dedupe_key=f"machine_time|{m}|{p}"))
    if r["wall"]:
        tell("pace", lambda: NT.mail("machine_time", f"Machine time runs out on {_day(r['wall'])} at this pace", html + PAY + TAPS, buttons=BUTTONS, dedupe_key=f"machine_time|{m}|pace"))
    if r["left"] < r["reserve"] and r["used"] <= r["limit"] + 0.5:          # past the limit + 0.5 GitHub plainly does not stop the jobs: "over" says so instead
        stop = r["wall"] or min(now.date() + dt.timedelta(days=int(max(r["left"], 0.0) / max(r["base_day"], 0.01))), r["renew"] - dt.timedelta(days=1))
        tell("base", lambda: NT.mail("pipeline_stop", "Machine time is nearly used", f"<p>By the limit the pipeline counts with USD {r['limit']:g}, only USD {max(r['left'], 0.0):.2f} of machine time is left this month, and the clock and "
                                     f"your taps alone need about USD {r['reserve']:.2f} until {_day(r['renew'])}. At this pace every job stops on about {_day(stop)}, when GitHub's "
                                     "limit is reached: the clock, releases, the dashboard and WhatsApp too, until the 1st.</p>" + PAY, dedupe_key=f"pipeline_stop|machine_base|{m}"))
    elif r["left"] >= r["reserve"]:                                    # T28 of job 26: room for the clock again - its alarm closes by itself (past the limit, "over" speaks and it stays)
        try:
            from whatifs import notify as NT28
            NT28.cleared("pipeline_stop|machine_base|", f"by the limit of USD {r['limit']:g} there is room for the clock until {_day(r['renew'])}")
        except Exception as x: log(f"machine time: the base alarm was not closed ({scrub(x)[:120]})", "WARN")
    if r["used"] > r["limit"] + 0.5:
        tell("over", lambda: NT.mail("machine_time", "More machine time is used than the pipeline's limit", "<p>GitHub still runs jobs, so nothing is held. " + OVER + "</p>" + TAPS, buttons=BUTTONS, dedupe_key=f"machine_time|{m}|over"))
    if new: set_setting("MACHINE_WARN_SENT", ",".join((sent + new)[-24:]))
    return new

def settled(row, now=None):
    """T28 of job 26 (settle.TESTS): a machine-time line that is no longer true - a past month's; a percent of TODAY's limit no longer passed (its tag
    leaves MACHINE_WARN_SENT, so it can fire again at the new limit); a pace whose day passed with room left or that the reading no longer foresees;
    "over" once used + live is within the limit; "held" once room(kind) is back; a limit row once a newer one exists. A count that is not fresh settles nothing."""
    import re
    now = now or now_utc(); k = str(row.get("dedupe_key") or "").split("|")
    if len(k) < 3 or k[0] != "machine_time": return ""
    if k[1] == "limit":
        from whatifs.core import store
        t = str(row.get("created") or "")
        return "a newer limit was set" if any(str(o.get("dedupe_key") or "").startswith("machine_time|limit|") and str(o.get("created") or "") > t
                                             for o in store().rows("Owner_Actions")) else ""
    m = now.strftime("%Y-%m")
    if k[1] < m: return "its month is over"
    if k[1] != m: return ""
    r = reading(now)
    if not r["fresh"]: return ""
    tag = k[2]
    if tag.isdigit():
        if r["used"] >= r["limit"] * int(tag) / 100: return ""
        sent = [t for t in str(S("MACHINE_WARN_SENT") or "").split(",") if t and t != f"{m}:{tag}"]
        set_setting("MACHINE_WARN_SENT", ",".join(sent))
        return f"under {tag}% of today's limit of USD {r['limit']:g}"
    if tag == "pace":
        d = re.search(r"runs out on (\d{1,2}) ([A-Z][a-z]{2})", str(row.get("text") or ""))
        if r["wall"] is None: return "at this pace the limit is no longer reached this month"
        if d:
            try: named = dt.datetime.strptime(f"{d.group(1)} {d.group(2)} {now.year}", "%d %b %Y").date()
            except ValueError: named = None
            if named and named < now.date() and r["left"] > 0: return "its day passed with room left"
        return ""
    if tag == "over": return "the use is within the limit again" if r["used"] + r["live"] <= r["limit"] else ""
    if tag == "held" and len(k) > 3: return "there is room again" if room(k[3], now)[0] else ""
    return ""

def _answer(row, choice):
    """His Budget +5 USD / Budget -5 USD taps: the limit the pipeline counts with moves by USD 5, never under the included 12. They spend nothing."""
    c = str(choice).strip().upper()
    if c not in ("RAISE5", "LOWER5"): return "recorded"
    x = max(12.0, S("MACHINE_LIMIT_USD", float) + (5 if c == "RAISE5" else -5)); set_setting("MACHINE_LIMIT_USD", f"{x:g}")
    msg = f"The pipeline now counts with USD {x:g} a month."
    try:                                                                      # one tap a row: a fresh row at once, so a further USD 5 is one more tap
        from whatifs import notify as NT
        NT.send("machine_time", msg + " Tap again for each further USD 5.", BUTTONS, tier="week", dedupe_key=f"machine_time|limit|{x:g}|{iso()}")
    except Exception as e: log(f"machine time: the next tap's row was not written ({scrub(e)[:120]})", "WARN")
    return msg

def register():
    from whatifs import notify as NT
    NT.register("machine_time", on_answer=_answer)

def each_tick(now=None):
    """The tick's one call: count, then the month's messages, then one change of his that waited for machine time is started when room is back."""
    now = now or now_utc()
    try: count(now)
    except Exception as x:
        log(f"machine time not counted: {scrub(x)[:160]}", "WARN")
        try:
            st = _state(now)
            if not st.get("err"): st["err"] = iso(now); set_setting("MACHINE_TIME_STATE", json.dumps(st, separators=(",", ":"), sort_keys=True))
        except Exception as y: log(f"machine time: the failed count was not recorded ({scrub(y)[:120]})", "WARN")
    try: read_bill(now)
    except Exception as x: log(f"GitHub's own bill was not read ({type(x).__name__}) - the pipeline's count is shown", "WARN")
    try: watch(now)
    except Exception as x: log(f"machine time messages skipped: {scrub(x)[:160]}", "WARN")
    try:
        kept = json.loads(S("MACHINE_HELD_BUILDS") or "[]")
        if isinstance(kept, list) and kept and S("BUILDS_ON", bool) and room("build", now)[0]:
            from whatifs import builds as BLD, core, manage as MG
            if core.settings(refresh=True) and MG.paused(): pass      # MEND 3 (the read of 22 Dec): the paused tick comes here too - as builds.start_waiting, his order stays kept; a pause that cannot be read raises: not started
            elif BLD.dispatch("claude-build.yml", kept[0]): set_setting("MACHINE_HELD_BUILDS", json.dumps(kept[1:]))
    except Exception as x: log(f"machine time: a held change was not started ({scrub(x)[:160]})", "WARN")
    try: look_ahead(now)
    except Exception as x: log(f"machine time: the look ahead was not started ({scrub(x)[:160]})", "WARN")
    try:                                                    # item 630 (TOOLS I2, AMENDMENT 1): a build that waited for the 1st starts at the first tick of a later month, through the build money door again
        from whatifs import builds as BLD
        BLD.start_waiting(now)
    except Exception as x: log(f"a build waiting for the 1st was not started ({scrub(x)[:160]})", "WARN")

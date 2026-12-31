"""End dates of the sellers' pages: the monthly table and at most one repair build a month, bought only for a thing in use that ends or an error that keeps stopping. It sends no card of its own (a price and an ending key have theirs: whatifs/googleprices.py, whatifs/caretaker.py). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, email.utils, hashlib, html, json, os, re, glob, urllib.parse
from whatifs.core import S, log, set_setting, now_utc, scrub, store, env, FAKE
from whatifs import comebacks as CB, drift as DR

DUE_DAYS = 60                                     # a language version, a model or a service in use that ends within this many days buys the month's one repair build
ERR_WINDOW, ERR_DAYS = 31, 3                      # ... as does the same error that stopped a job or held a film on this many of so many days, with no repair of it
SENT_DAYS = 7                                     # a repair started this short a time ago with no pull request yet is under way (tools/repair.py's 'fresh')
REPORT_MOST = 10                                  # lines that only warn: this many kinds in the month's report
NODE_API = "https://endoflife.date/api/nodejs.json"
CLAUDE_PAGE = "https://platform.claude.com/docs/en/about-claude/model-deprecations.md"
GRAPH_PAGE = "https://developers.facebook.com/documentation/development/graph-api/changelog"
# the first line of a log row that says a job stopped or a film was held (ERROR); 'the job broke' is said at WARN by the jobs that never raise
_STOPS = re.compile(r"^(?:\S+ crashed: |episode failed: |pre-flight (?:failed|FAILED): |release of \S+ refused: |[^:]+: the (?:design )?run broke: )")
_BROKE = re.compile(r"^[^:]*: (?:the job broke\b|no paper was written ahead:|this visit did not take it on:)")
# RULES 3: a fault from outside (an empty balance, a dead sign-in, a missing key, a seller's refusals) never buys a repair build: it has its own card
_OUTSIDE = re.compile(r"invalid_grant|GoogleSignInDead|credit (?:is empty|exhausted)|MISSING \(GitHub Actions secret\)|busy after retries|uploadLimitExceeded|quotaExceeded|budget cap")
_ASKED = set()                                    # the pages this monthly run asked: a miss of a page no longer asked leaves the record
TRY_DAYS = 3                                      # a page that does not answer is tried again on the next days' ticks, at most this many days, then said once in the monthly mail
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_MDY = re.compile(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})")
_ISO = re.compile(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})")
_MDAYS = {n: i for i, n in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"), 1)}
_ABR = {k[:3]: v for k, v in _MDAYS.items()}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_date(s):
    """A date written as 2027-03-31, 31 March 2027 or March 31, 2027, as YYYY-MM-DD; None when it is none (an end date that cannot be read is no end date)."""
    s = str(s or "").strip()
    if _DATE.fullmatch(s):
        try: dt.date.fromisoformat(s)
        except ValueError: return None
        return s
    m = _MDY.fullmatch(s)
    if m:
        mon = _MDAYS.get(m.group(2).lower()) or _ABR.get(m.group(2).lower()[:3])
        if mon:
            try: return dt.date(int(m.group(3)), mon, int(m.group(1))).isoformat()
            except ValueError: return None
    m = _ISO.fullmatch(s)
    if m:
        mon = _MDAYS.get(m.group(1).lower()) or _ABR.get(m.group(1).lower()[:3])
        if mon:
            try: return dt.date(int(m.group(3)), mon, int(m.group(2))).isoformat()
            except ValueError: return None
    return None


def api_url():
    """The endoflife API address, from the cell's default."""
    return str(S("END_OF_LIFE_API") or "https://endoflife.date/api/python.json")


def _get(url):
    """One read of the endoflife API (requests, as the other fetches)."""
    import requests
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    return r.json()


def wf_files(root=ROOT):
    """The workflow files, as they stand."""
    return sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.yml")))


def _miss_state():
    try: v = json.loads(str(S("ENDDATE_MISS") or "{}"))
    except ValueError: return {}
    return v if isinstance(v, dict) else {}


def _miss_save(v):
    set_setting("ENDDATE_MISS", json.dumps(v, separators=(",", ":")))


def _missed(v):
    """{page: [the days it was tried]} of the miss record."""
    return dict(v.get("urls") or ({v["url"]: v.get("days") or []} if v.get("url") else {}))


def _miss_of(urls, last):
    """The record of these pages. "days" = of the page tried the fewest times, so every page gets its TRY_DAYS tries."""
    return {"url": last, "days": min(urls.values(), key=len), "told": False, "urls": urls}


def miss(url=None, now=None):
    """The miss record: {"url", "days", "told", "urls"} for the pages that did not answer ({} when all answered)."""
    v = _miss_state()
    if url is not None:
        day = (now or now_utc()).strftime("%Y-%m-%d")
        urls = {} if v.get("told") else _missed(v)          # one count for the run of bad days; one already said starts again
        urls[url] = sorted({*urls.get(url, []), day})
        v = _miss_of(urls, url); _miss_save(v)
    return v


def miss_pending():
    """A page still to be retried: tried, not yet said in the monthly mail."""
    v = _miss_state()
    return bool(v.get("url") and v.get("days") and not v.get("told"))


def miss_clear(url=None):
    """The page answered: it leaves the miss record; the other pages stay."""
    v = _miss_state(); urls = _missed(v)
    if not v or (url is not None and url not in urls): return
    urls.pop(url, None)
    if url is None or not urls: return _miss_save({})
    _miss_save(dict(_miss_of(urls, sorted(urls)[-1]), told=bool(v.get("told"))))


def retry_due(now=None):
    """Tried on an earlier day, not yet three tries and not yet told: the next tick tries again."""
    v = _miss_state(); now = now or now_utc()
    return bool(v.get("days") and not v.get("told") and len(v["days"]) < TRY_DAYS and v["days"][-1] < now.strftime("%Y-%m-%d"))


def _cycles(j):
    """{version: "YYYY-MM-DD"} of an endoflife answer (a list or a dict); a date that cannot be read is left out."""
    if isinstance(j, dict): pairs = list(j.items())
    elif isinstance(j, list): pairs = [(str(x.get("cycle") or x.get("version") or ""), x) for x in j if isinstance(x, dict)]
    else: return {}
    out = {}
    for k, v in pairs:
        s = parse_date(str((v.get("end") or v.get("eol") or "") if isinstance(v, dict) else v or ""))
        if s: out[str(k)] = s
    return out


def python_ends(fetch=None, now=None):
    """{version: "YYYY-MM-DD"} of the Python versions, from the endoflife API (a fetch, or the stored table).
    A page that does not answer, or gives not one date, keeps the dates last read and records the day tried."""
    if fetch is None: return _stored_ends()
    _ASKED.add(api_url())
    try:
        out = _cycles(fetch(api_url()))
        if not out: raise ValueError("no end date in the answer")
    except Exception as e:
        log(f"the sellers' page did not answer for the python list ({type(e).__name__}: {str(e)[:80]}): tried again on the next tick, at most three days", "WARN")
        miss(api_url(), now)
        return _stored_ends()
    miss_clear(api_url())
    return out


def _read(url, headers=None):
    """One free read of a seller's page: (its text, its reply headers in lower case)."""
    import requests
    r = requests.get(url, timeout=30, headers=dict({"User-Agent": "RealityEngine-enddates/1.0"}, **(headers or {})))
    r.raise_for_status()
    return r.text, {k.lower(): v for k, v in r.headers.items()}


_READ0 = _read          # the real reader, so fake mode can tell it from a test's stand-in


def _page(read, url, parse, now=None, headers=None):
    """parse(text, reply headers) of one seller's page. None = not read (offline), or it did not answer or has a form we do not know: a miss, never "no end"."""
    if read is None: return None
    _ASKED.add(url)
    try:
        out = parse(*read(url, headers))
        if out is None: raise ValueError("a form we do not know")
    except Exception as e:
        log(f"the sellers' page {url} was not read ({type(e).__name__}: {str(e)[:80]}): tried again on the next tick, at most three days", "WARN")
        miss(url, now)
        return None
    miss_clear(url)
    return out


def _stored_ends():
    """The python end dates the table already holds."""
    try: rows = json.loads(str(S("END_DATES") or "[]"))
    except ValueError: return {}
    out = {}
    for r in rows:
        name = str(r.get("name") or "")
        if name.startswith("Python ") and str(r.get("end") or ""):
            out[name.replace("Python ", "", 1)] = str(r.get("end") or "")
    return out


def _stored_rows():
    try: rows = json.loads(str(S("END_DATES") or "[]"))
    except ValueError: return []
    return rows if isinstance(rows, list) else []


def claude_ends(text, ids):
    """{id: day} from Anthropic's table of model status. "Not sooner than ..." and "To be announced" are no end date. None = no such table."""
    from whatifs import sellerprices as SP
    col = name = None; found = False; out = {}
    for line in str(text or "").splitlines():
        if not line.strip().startswith("|"): col = None; continue
        cells = [SP._md_clean(c).strip(" `*") for c in line.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "api model name" in low:
            name = low.index("api model name"); col = next((i for i, c in enumerate(low) if "retirement" in c), None)
            found = found or col is not None
        elif col is not None and len(cells) > max(col, name) and (day := parse_date(cells[col])):
            for mid in ids:          # an id and its dated snapshot are one model
                if cells[name] == mid or re.fullmatch(re.escape(mid) + r"-\d{8}", cells[name]) or re.fullmatch(re.escape(cells[name]) + r"-\d{8}", mid): out[mid] = day
    return out if found else None


def google_ends(text, ids):
    """{id: day} from Google's page of ending models (drift.ends_of reads a row). None = a form we do not know."""
    lines = DR._lines(text); got = {mid: DR.ends_of(lines, mid) for mid in ids}
    return None if None in got.values() else {mid: day for mid, day in got.items() if day}


def graph_ends(text):
    """{version: day} from Meta's table of Graph versions (version, introduced, available until; "TBD" = no end). None = no such table."""
    d = r"[A-Z][a-z]+ \d{1,2}, \d{4}"; out = {}
    rows = re.findall(r"\b(v\d+\.\d+)\b\W{0,5}" + d + r"\W{0,5}(" + d + r"|TBD)", str(text or ""))
    for v, end in rows: out.setdefault(v, parse_date(end) or "")          # the first table is the Graph API's own
    return out if rows else None


def _seller(mid):
    mid = str(mid)
    return "anthropic" if mid.startswith("claude") else "google" if mid.startswith("gemini") else "fal" if "/" in mid else ""


def used_models():
    """{model id: its seller} of the models the program uses: tab Models (Claude, Gemini), the model cells, the makers and the voice's sounds."""
    from whatifs import facts_watch as FW, eleven as EL, tts_gemini as TG
    out = {str(m): "google" if str(r).startswith("gem_") else "anthropic" for r, m in DR._current().items()}
    ids = [*FW._in_use(), EL.model_id(), EL.SFX, EL.MUSIC]
    if S("SHORT_VOICE_PRO_ON", bool): ids.append(TG.find_pro() or "")
    for mid in ids:
        if mid not in out and _seller(mid): out[mid] = _seller(mid)
    return out


def _known(page):
    """steward.parse_page's answer; None for a page it could not read."""
    return None if page["status"] == "unread" else page


def model_ends(now=None, read=None, named=None):
    """{model id: "YYYY-MM-DD"} of the models named, each as its seller says it: Anthropic's and Google's pages of ending models, fal's list and each
    model's own fal page. Only a date really given counts. Offline the list is the stand-in's and no page is read."""
    from whatifs import scout as SC, steward as SW
    named = used_models() if named is None else named
    of = lambda s: sorted(m for m, seller in named.items() if seller == s)
    claude, google, fal = of("anthropic"), of("google"), of("fal")
    out = {}
    if claude: out.update(_page(read, CLAUDE_PAGE, lambda t, h: claude_ends(t, claude), now) or {})
    if google: out.update(_page(read, DR.ENDS_PAGE, lambda t, h: google_ends(t, google), now) or {})
    listed = []
    if read is not None:
        url = SC.FAL + "/models?" + urllib.parse.urlencode([("endpoint_id", m) for m in fal[:50]])
        listed = _page(read, url, lambda t, h: json.loads(t).get("models"), now) or []
    else:
        _ASKED.add(SC.FAL + "/models")
        try:
            listed = [m for c in SC.categories() for m in SC.fal_catalog(c)]
            miss_clear(SC.FAL + "/models")
        except Exception as e:
            log(f"the seller's model list did not answer ({type(e).__name__}: {str(e)[:80]})", "WARN")
            miss(SC.FAL + "/models", now)
    cat = {str(m.get("endpoint_id") or ""): m.get("metadata") or {} for m in listed}
    gone = set()
    for mid in fal:
        md = cat.get(mid) or {}
        if str(md.get("status") or "") == "deprecated": gone.add(mid)
        for key in ("end", "eol", "sunset", "deprecated_at", "deprecation_date", "ends_at"):
            d = parse_date(str(md.get(key) or ""))
            if d: out[mid] = d; break
    said = {}          # the model's own page: "This endpoint will be deprecated on ..." (steward.parse_page)
    for mid in fal:
        got = _page(read, f"https://fal.ai/models/{mid}", lambda t, h: _known(SW.parse_page(t, mid)), now)
        if not got: continue
        if got["retire_on"]: said[mid] = got["retire_on"]
        if got["status"] == "dead": gone.add(mid)
    days = list(said.values()); shared = {d for d in days if days.count(d) >= max(2, S("MODEL_SHARED_DATE_MAX", int))}      # one date on many pages is the site's own notice (steward.watch)
    out.update({m: d for m, d in said.items() if d not in shared})
    note([f"{m}: fal says it is deprecated and gives no end date" for m in sorted(gone - set(out))]
         + [f"the fal pages of {', '.join(sorted(m for m in said if said[m] == d))} all show {d}: taken for a notice of the whole site, so no build" for d in sorted(shared)], now)
    return out


def _http_day(value):
    """The day of a reply header's date ("Fri, 10 Mar 2028 00:00:00 GMT"); "" = no header; None = not a date."""
    if not value: return ""
    try: return email.utils.parsedate_to_datetime(value).date().isoformat()
    except (TypeError, ValueError): return None


def service_rows(now=None, read=None):
    """The services in use that name a version with an end: Meta's Graph (Facebook / Instagram, WhatsApp) and GitHub's REST API (its Sunset header)."""
    from whatifs import publish as PUB, wa as WA, builds as BLD, facts_watch as FW
    rows = []
    graph = [("META_GRAPH_VERSION", "Facebook / Instagram", PUB.graph_version())] if PUB._meta_key() else []
    if WA.configured(): graph.append(("WA_GRAPH_VERSION", "WhatsApp", str(S("WA_GRAPH_VERSION") or "").strip()))
    if graph:
        ends = _page(read, GRAPH_PAGE, lambda t, h: graph_ends(FW._text(t)), now) or {}
        for cell, who, v in graph: rows.append({"name": f"Meta Graph {v} ({who})", "where": f"cell {cell}", "end": ends.get(v, ""), "source": GRAPH_PAGE})
    head = BLD._h(); url = BLD.API + "/meta"
    if head["Authorization"] == "Bearer None": head.pop("Authorization")
    end = _page(read, url, lambda t, h: _http_day(h.get("sunset")), now, head)
    rows.append({"name": f"GitHub REST API {head['X-GitHub-Api-Version']}", "where": "X-GitHub-Api-Version in whatifs/builds.py, machine_time.py, notify.py",
                 "end": end or "", "source": url})
    return rows


def scan(fetch=None, now=None, pages=None):
    """The table rows: one per language version, runner image, action, service and model, (name, where used, end date, source link).
    A model that only a price row names is listed with used false: it buys no build."""
    pythons, nodes, images, acts = {}, {}, {}, {}
    for f in wf_files():
        try: t = open(f, encoding="utf-8").read()
        except OSError: continue
        f = ".github/workflows/" + os.path.basename(f)
        for v in re.findall(r'python-version:\s*"?([\d.]+)"?', t): pythons.setdefault(v, []).append(f)
        for v in re.findall(r'node-version:\s*"?([\d.]+)"?', t): nodes.setdefault(v, []).append(f)
        for img in re.findall(r'runs-on:\s*(\S+)', t): images.setdefault(img, []).append(f)
        for a in re.findall(r'uses:\s*(\S+)', t):
            if not a.startswith("./"): acts.setdefault(a, []).append(f)
    ends = python_ends(fetch, now)
    nends = (_page(pages, NODE_API, lambda t, h: _cycles(json.loads(t)) or None, now) if nodes else None) or {}
    used = used_models()
    named = {**{m: _seller(m) for m in DR._mrows() if _seller(m)}, **used}
    try: mends = model_ends(now, pages, named)
    except Exception as e: log(f"the models' end dates were not read ({scrub(e)[:120]})", "WARN"); mends = {}
    rows = []
    for v in sorted(pythons):
        rows.append({"name": f"Python {v}", "where": f"actions/setup-python in {','.join(pythons[v])}", "end": ends.get(v, ""), "source": api_url()})
    for v in sorted(nodes):
        rows.append({"name": f"Node {v}", "where": f"actions/setup-node in {','.join(nodes[v])}", "end": nends.get(v.split(".")[0], ""), "source": NODE_API})
    for img in sorted(images):
        rows.append({"name": img, "where": f"runs-on in {','.join(images[img])}", "end": "", "source": ""})
    for a in sorted(acts):
        rows.append({"name": a, "where": f"uses in {','.join(acts[a])}", "end": "", "source": ""})
    rows += service_rows(now, pages)
    seen = {r["name"] for r in rows}
    for mid in sorted(named):
        if mid in seen: continue
        seller = named[mid]
        source = CLAUDE_PAGE if seller == "anthropic" else DR.ENDS_PAGE if seller == "google" else f"https://fal.ai/models/{mid}"
        row = {"name": mid, "where": "tab Models and the model cells of whatifs/core.py", "end": mends.get(mid, ""), "source": source}
        if mid not in used: row.update(where="only a price row names it (not in use)", used=False)
        rows.append(row)
    return rows


def table(fetch=None, now=None, pages=None):
    """The table, written to the cell END_DATES. An end date last read stands until a fresher read replaces it; a thing no longer used leaves the table."""
    rows = scan(fetch=fetch, now=now, pages=pages)
    by = {r["name"]: r for r in rows}
    for r in _stored_rows():
        name = str(r.get("name") or "")
        if name not in by or not parse_date(str(r.get("end") or "")): continue
        if not parse_date(str(by[name].get("end") or "")):  # a fresher read found no date: the date last read stands
            by[name].update(end=str(r.get("end") or ""), source=str(r.get("source") or by[name].get("source") or ""))
    set_setting("END_DATES", json.dumps(rows, separators=(",", ":")))
    return rows


def due(now=None):
    """The end dates inside DUE_DAYS, nearest first: [{name, where, end, source, days}]. An unreadable end is no end date and never appears."""
    now = now or now_utc(); out = []
    for r in _stored_rows():
        d = parse_date(str(r.get("end") or ""))
        if not d or r.get("used") is False: continue
        try: left = (dt.date.fromisoformat(d) - now.date()).days
        except ValueError: continue
        if 0 <= left <= DUE_DAYS:
            out.append({"name": str(r.get("name") or ""), "where": str(r.get("where") or ""), "end": d,
                        "source": str(r.get("source") or ""), "days": left})
    return sorted(out, key=lambda x: (x["days"], x["name"]))


def grep_line(name):
    """file:line naming the thing, from a grep of whatifs/models.py and whatifs/core.py ("" when neither names it)."""
    for rel in ("whatifs/models.py", "whatifs/core.py"):
        try: lines = open(os.path.join(ROOT, rel), encoding="utf-8").read().splitlines()
        except OSError: continue
        for i, ln in enumerate(lines, 1):
            if name and name in ln: return f"{rel}:{i}"
    return ""


def _outside(line):
    from whatifs import steward as SW
    return bool(_OUTSIDE.search(line) or SW.account_fault(line) or DR.weather(line))


def month_lines(now=None):
    """The WARN and ERROR lines of the last ERR_WINDOW days, alike ones together (their first lines, without numbers and ids):
    [{key, line, days, stop, words}]. stop = the line says a job stopped or a film was held; words = what it says went wrong."""
    now = now or now_utc()
    since, today = (now.date() - dt.timedelta(days=ERR_WINDOW - 1)).isoformat(), now.date().isoformat()
    g = {}
    for r in store().rows("Run_Log"):
        level, day = r.get("level"), str(r.get("ts") or "")[:10]
        if level not in ("WARN", "ERROR") or not since <= day <= today: continue
        line = str(r.get("message") or "").split("\n", 1)[0].strip(); key = CB.norm(line)
        if not key: continue
        m = _BROKE.match(line) or (_STOPS.match(line) if level == "ERROR" else None)
        x = g.setdefault(key, {"key": key, "days": set(), "stop": False, "words": ""})
        x["days"].add(day); x["line"] = line
        if m and not _outside(line): x.update(stop=True, words=line[m.end():].strip(" :("))
    return list(g.values())


# rule 3 of the one count: what a seller or a sign-in does to us - money, keys, refusals for a day - has its own card and buys no repair
_FROM_OUTSIDE = re.compile(r"credit is empty|quota|rate limit|overloaded|uploadLimitExceeded|monthly budget|budget cap|Google sign-in failed|invalid_grant|signindead|sign-in has ended|payment required|balance (?:is )?too low|balance or quota|"
                           r"\b(?:answered|status|http|Server Error|Client Error)[ :=]*(?:401|402|403|429|5\d\d)\b|\b(?:401|402|403|429|5\d\d) (?:Server|Client) Error", re.I)

def outside(line):
    """Did the fault come from outside the code: an empty balance, a dead key or sign-in, a seller's day of refusals, a line that dropped?"""
    from whatifs import steward as STW
    t = " " + str(line).lower()
    return bool(_FROM_OUTSIDE.search(line) or DR.weather(RuntimeError(line)) or any(w in t for w in (*STW._MONEY_WORDS, *STW._KEY_WORDS)))


def tag_of(key):
    """The sign a repair of this error carries in its pull request."""
    return "sig" + hashlib.md5(key.encode("utf-8")).hexdigest()[:10]


def _speaks_of(text, words):
    """Does a traceback or a spec hold this error's own line ('RuntimeError: <words>')?"""
    words = CB.norm(words)
    return bool(words) and any(x == words or x.endswith(": " + words) for x in map(CB.norm, str(text).split("\n")))


def _unrepaired(g, now, pulls):
    """The days of this stopping error that no repair answers: [] while one is under way, after a merged one only the days since its merge.
    None = one was started and GitHub did not say what became of it. Read: tools/repair.py's Run_Log rows, this look's history, the waiting builds, GitHub."""
    from tools.repair import ATTEMPT
    from whatifs import builds as BLD
    from whatifs.repairread import FAULT
    days = sorted(g["days"]); tags = {tag_of(g["key"])}
    said = [(str(r.get("ts") or "")[:10], str(r.get("message") or "")) for r in store().rows("Run_Log")]
    tags |= {m[len(FAULT):].split(":")[0] for _, m in said if m.startswith(FAULT) and _speaks_of(m, g["words"])}
    if any(t in spec or _speaks_of(spec, g["words"]) for spec in (str((x.get("inputs") or {}).get("spec") or "") for x in BLD.waiting()) for t in tags): return []
    started = [str(h.get("at") or "") for h in _stored_rows_hist() if h.get("tag") in tags]
    started += [day for day, m in said if m.startswith(tuple(p + t for p in (ATTEMPT, FAULT) for t in tags))]
    if not started: return days
    prs = pulls()
    if prs is None: return None
    mine = [p for p in prs if any(t in str(p.get("body") or "") for t in tags)]
    if any(p.get("state") == "open" for p in mine): return []
    merged = [str(p["merged_at"])[:10] for p in mine if p.get("merged_at")]
    if merged: return [d for d in days if d > max(merged)]
    return [] if max(started) > (now.date() - dt.timedelta(days=SENT_DAYS)).isoformat() else days


def _pulls_url():
    from whatifs import builds as BLD
    return f"{BLD.API}/repos/{env('GH_REPO')}/pulls"


def _pulls(now):
    """The newest 100 pull requests, one free read; None = GitHub did not answer (a miss: asked again the next day)."""
    from whatifs import builds as BLD
    try:
        if FAKE:
            got = list(BLD.FAKE_GH["pulls"].values())
            if "refused" in got: raise OSError("refused")
        else:
            import requests
            r = BLD.either(lambda h: requests.get(_pulls_url(), headers=h, params={"state": "all", "sort": "updated", "direction": "desc", "per_page": 100}, timeout=30))
            r.raise_for_status(); got = r.json()
            if not isinstance(got, list): raise ValueError("no list")
    except Exception as e:
        log(f"GitHub's pull requests were not read ({scrub(e)[:120]})", "WARN")
        miss(_pulls_url(), now)
        return None
    miss_clear(_pulls_url())
    return got


def _report(lines, now):
    """The lines that only warn, into the month's report (once a month), the most days first."""
    head = f"Run log {now:%Y-%m}:"
    if any(str(n.get("text") or "").startswith(head) for n in notes()): return
    warned = sorted((g for g in lines if not g["stop"]), key=lambda g: (-len(g["days"]), g["key"]))
    out = [f"{head} warned on {len(g['days'])} of the last {ERR_WINDOW} days: {html.escape(g['line'][:200], quote=False)}" for g in warned[:REPORT_MOST]]
    if len(warned) > REPORT_MOST: out.append(f"{head} and {len(warned) - REPORT_MOST} more kinds of warning, in tab Run_Log")
    note(out, now)


def start_monthly(now=None, request=None):
    """At most ONE repair build a month, started by this look itself, and only for a reason: the nearest thing in use that ends inside DUE_DAYS, else the
    error that stopped a job or held a film on ERR_DAYS of the last ERR_WINDOW days with no repair under way or merged since. A warning buys nothing.
    The month's start is written to the store BEFORE the build is asked, so a killed job never starts it twice. When the build door held it, its own card
    tells the owner and nothing more is sent. Returns {"name", "spec", "ok"} or "" when nothing is bought."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    started = str(S("NEWEST_STARTED") or "")
    if started[:7] == mk and "|" in started: miss_clear(_pulls_url()); return ""
    lines = month_lines(now)
    _report(lines, now)
    hist = _stored_rows_hist()
    def spent(name):
        """Two builds were started for it and it is still there: a note in the monthly mail, never a third build."""
        if sum(1 for h in hist if h.get("name") == name and h.get("ok") is not False) < 2: return False
        note(f"still there after two repair builds, so no third one is started: {html.escape(name[:160])}", now)
        return True
    item = next((x for x in due(now) if not spent(x["name"])), None)
    bad, unread, got = None, False, []
    def pulls():
        if not got: got.append(_pulls(now))
        return got[0]
    if item is None:
        for g in sorted((x for x in lines if x["stop"] and len(x["days"]) >= ERR_DAYS), key=lambda x: (-len(x["days"]), x["key"])):
            if spent(g["key"][:200]) or outside(g["line"]): continue
            days = _unrepaired(g, now, pulls)
            if days is None: unread = True
            elif len(days) >= ERR_DAYS: bad = (g, days); break
    if not got: miss_clear(_pulls_url())          # not asked: a miss of an earlier day is not waited for
    if item is None:
        if bad is None:
            log(f"monthly look: no repair build - nothing in use ends within {DUE_DAYS} days and no unrepaired error stopped a job or held a film on {ERR_DAYS} "
                f"of the last {ERR_WINDOW} days" + (" (GitHub did not say what became of a repair: asked again)" if unread else ""))
            return ""
        g, days = bad
        item = {"name": g["key"][:200], "where": "Run_Log", "end": "", "source": "", "days": 0, "tag": tag_of(g["key"])}
    line = grep_line(item["name"])
    if item["end"]:
        what = (f"The monthly look found that {item['name']} ends on {item['end']} (in {item['days']} days), read on the sellers' page "
                f"{item['source'] or 'its own page'}. It is named at {line or item['where']} and used where the table says: {item['where']}.")
    else:
        what = (f"The monthly look found that the same error stopped a job or held a film on {len(days)} of the last {ERR_WINDOW} days (last on "
                f"{', '.join(days[-3:])}), with no repair of it under way or merged since. The error, as it stands in the Run_Log: {scrub(g['line'])[:600]}. "
                f"Put this tag in the pull request body so that this fault is known again: {item['tag']}.")
    spec = ("REPAIR. " + what + " Mend the cause" + (" before that date with what replaces it," if item["end"] else ",") + " never by leaving out or shrinking what failed. "
            "A new model only by the usual exam and two days' rule; no price and no limit is raised.")
    hist.append({"name": item["name"], "where": item["where"], "end": item["end"], "source": item["source"],
                 "at": now.strftime("%Y-%m-%d"), "line": line, **({"tag": item["tag"]} if item.get("tag") else {})})
    set_setting("END_DATE_REPAIRS", json.dumps(hist[-60:], separators=(",", ":")))
    set_setting("NEWEST_STARTED", f"{mk}|{item['name']}")          # before the start: a killed job never starts it twice
    fn = request
    if fn is None:
        from whatifs import builds as BLD
        fn = BLD.request_build
    ok = bool(fn(spec, "repair"))
    if not ok:
        hist[-1]["ok"] = False      # nothing was built: no try
        set_setting("END_DATE_REPAIRS", json.dumps(hist[-60:], separators=(",", ":")))
        try:
            from whatifs import builds as BLD
            if BLD.LAST.get("held"):
                log("the monthly repair build waits for the 1st (held by the build money door): its own card tells the owner; nothing more is sent")
        except Exception:
            pass
        log(f"the monthly repair build for {item['name'][:120]} was not started; the look tries again next month", "WARN")
    return {"name": item["name"], "spec": spec, "ok": ok}


def _stored_rows_hist():
    try: v = json.loads(str(S("END_DATE_REPAIRS") or "[]"))
    except ValueError: return []
    return v if isinstance(v, list) else []


def notes():
    try: v = json.loads(str(S("NEWEST_NOTES") or "[]"))
    except ValueError: return []
    return v if isinstance(v, list) else []


def note(text, now=None):
    """One line (or a list of lines) for the monthly mail, written in the store in one write (dedupe by its words); the last 60 lines are kept (one cell)."""
    now = now or now_utc(); have = notes(); n0 = len(have)
    for t in ([text] if isinstance(text, str) else text):
        t = str(t or "").strip()
        if t and not any(str(n.get("text") or "") == t for n in have):
            have.append({"text": t, "month": now.strftime("%Y-%m"), "mailed": False})
    if len(have) > n0:
        have = have[-60:]
        set_setting("NEWEST_NOTES", json.dumps(have, separators=(",", ":")))
    return have


def monthly_mail(now=None):
    """The month's lines in ONE monthly mail (kind monthly_brief, dedupe newest_mail|YYYY-MM): new models that need nothing of him, and a page that did not answer.
    Said once: the lines are marked mailed in the store before the next tick can read them again."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    have = notes()
    pending = [n for n in have if not n.get("mailed")]
    if not pending: return ""
    from whatifs import notify as NT
    lines = [str(n.get("text") or "") for n in pending]
    html = "<p>Newest look this month:</p><ul>" + "".join(f"<li>{ln}</li>" for ln in lines) + "</ul><p>Nothing here needs you.</p>"
    for n in pending: n["mailed"] = True
    set_setting("NEWEST_NOTES", json.dumps(have, separators=(",", ":")))    # before sending: a killed job never mails twice
    return NT.mail("monthly_brief", "Newest look", html, dedupe_key=f"newest_mail|{mk}")


def after_miss(now=None):
    """Three days tried and the page still did not answer: said once in the monthly mail (a note, then the mail), and the miss marked told."""
    now = now or now_utc(); v = _miss_state()
    if not v.get("days") or len(v["days"]) < TRY_DAYS or v.get("told"): return ""
    note([f"the sellers' page {u} did not answer on {', '.join(d)}; its end dates stand as last read" for u, d in _missed(v).items()], now)
    v = dict(v, told=True); _miss_save(v)
    return monthly_mail(now)


def monthly(now=None, fetch=None, pages=None):
    """The monthly run: read the sellers' pages (the endoflife API for the language versions, the model and service pages), write the one table.
    fetch reads the Python list, pages(url, headers) every other page. Offline (FAKE) no page is read: the table stands as last read. Returns the table rows."""
    now = now or now_utc()
    fetcher = fetch if fetch is not None else (None if FAKE else _get)
    reader = pages if pages is not None else (None if FAKE and _read is _READ0 else _read)
    _ASKED.clear()
    rows = table(fetch=fetcher, now=now, pages=reader)
    for url in list(_missed(_miss_state())):          # a page no longer asked (its thing is no longer used) is not waited for
        if url not in _ASKED and url != _pulls_url(): miss_clear(url)
    return rows

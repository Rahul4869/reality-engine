"""End dates of the sellers' pages: the monthly table and one repair build a month started by this look. It sends no card of its own: a price he must agree to
has its card (whatifs/googleprices.py:_ask) and a key that ends has its card (whatifs/caretaker.py:expiry_check). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, glob
from whatifs.core import S, log, set_setting, now_utc, scrub, FAKE

DUE_DAYS = 45                                     # a model or service of ours ending within this many days starts the month's one repair build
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


def miss(url=None, now=None):
    """The miss record: {"url", "days": [the days tried], "told"} for the page that did not answer ({} when it answered)."""
    v = _miss_state()
    if url is not None:
        day = (now or now_utc()).strftime("%Y-%m-%d")
        cur = dict(v, url=url) if v.get("days") and not v.get("told") else {"url": url, "days": [], "told": False}      # one count for the run of bad days; one already said starts again
        if day not in cur["days"]: cur["days"] = sorted([*cur["days"], day])
        v = cur; _miss_save(v)
    return v


def miss_pending():
    """A page still to be retried: tried, not yet said in the monthly mail."""
    v = _miss_state()
    return bool(v.get("url") and v.get("days") and not v.get("told"))


def miss_clear(url=None):
    """The page answered: its miss record leaves the cell."""
    v = _miss_state()
    if v and (url is None or v.get("url") == url): _miss_save({})


def retry_due(now=None):
    """Tried on an earlier day, not yet three tries and not yet told: the next tick tries again."""
    v = _miss_state(); now = now or now_utc()
    return bool(v.get("days") and not v.get("told") and len(v["days"]) < TRY_DAYS and v["days"][-1] < now.strftime("%Y-%m-%d"))


def python_ends(fetch=None, now=None):
    """{version: "YYYY-MM-DD"} of the Python versions, from the endoflife API (a fetch, or the stored table). The API answers a list or a dict.
    A page that does not answer keeps the dates last read and records the day tried; a date that cannot be read is left out."""
    if fetch is not None:
        try: j = fetch(api_url())
        except Exception as e:
            log(f"the sellers' page did not answer for the python list ({type(e).__name__}: {str(e)[:80]}): tried again on the next tick, at most three days", "WARN")
            miss(api_url(), now)
            return _stored_ends()
        miss_clear(api_url())
    else: j = _stored_ends()
    out = {}
    if isinstance(j, dict): pairs = list(j.items())
    elif isinstance(j, list): pairs = [(str(x.get("cycle") or x.get("version") or ""), x) for x in j if isinstance(x, dict)]
    else: return out
    for k, v in pairs:
        s = ""
        if isinstance(v, dict): s = str(v.get("end") or v.get("eol") or "")
        else: s = str(v or "")
        s = parse_date(s)
        if s: out[str(k)] = s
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


def model_ends(now=None):
    """{model id: "YYYY-MM-DD"} of our models, from the seller's own listing (fal): only a date the listing really holds counts.
    Offline the listing is the stand-in's, which holds no end dates for our models."""
    out = {}
    try:
        from whatifs import scout as SC
        ids = []
        for k in ("FAL_STILL_MODEL", "FAL_HERO_MODEL", "FAL_LIVING_MODEL", "FAL_IMAGE_MODEL"):
            v = str(S(k) or "").strip()
            if v and v not in ids: ids.append(v)
        cat = {}
        for c in SC.categories():
            for m in SC.fal_catalog(c): cat[str(m.get("endpoint_id") or "")] = m
        miss_clear(SC.FAL + "/models")
        for mid in ids:
            md = (cat.get(mid) or {}).get("metadata") or {}
            for key in ("end", "eol", "sunset", "deprecated_at", "deprecation_date", "ends_at"):
                d = parse_date(str(md.get(key) or ""))
                if d: out[mid] = d; break
    except Exception as e:
        from whatifs import scout as SC
        log(f"the seller's model list did not answer ({type(e).__name__}: {str(e)[:80]})", "WARN")
        miss(SC.FAL + "/models", now)
    return out


def scan(fetch=None, now=None):
    """The table rows: one per python version, runner image, action and our model, (name, where used, end date, source link)."""
    pythons, images, acts = {}, {}, {}
    for f in wf_files():
        try: t = open(f, encoding="utf-8").read()
        except OSError: continue
        f = ".github/workflows/" + os.path.basename(f)
        for v in re.findall(r'python-version:\s*"?([\d.]+)"?', t): pythons.setdefault(v, []).append(f)
        for img in re.findall(r'runs-on:\s*(\S+)', t): images.setdefault(img, []).append(f)
        for a in re.findall(r'uses:\s*(\S+)', t):
            if not a.startswith("./"): acts.setdefault(a, []).append(f)
    ends = python_ends(fetch, now) if fetch is not None else _stored_ends()
    try: mends = model_ends(now)
    except Exception: mends = {}
    rows = []
    for v in sorted(pythons):
        rows.append({"name": f"Python {v}", "where": f"actions/setup-python in {','.join(pythons[v])}", "end": ends.get(v, ""), "source": api_url()})
    for img in sorted(images):
        rows.append({"name": img, "where": f"runs-on in {','.join(images[img])}", "end": "", "source": ""})
    for a in sorted(acts):
        rows.append({"name": a, "where": f"uses in {','.join(acts[a])}", "end": "", "source": ""})
    seen = {r["name"] for r in rows}
    for mid in sorted(set(mends) | {str(S(k) or "").strip() for k in ("FAL_STILL_MODEL", "FAL_HERO_MODEL", "FAL_LIVING_MODEL", "FAL_IMAGE_MODEL")}):
        if mid and mid not in seen:
            rows.append({"name": mid, "where": "the model cells of whatifs/core.py", "end": mends.get(mid, ""),
                         "source": f"https://fal.ai/models/{mid}"}); seen.add(mid)
    return rows


def table(fetch=None, now=None):
    """The table, written to the cell END_DATES. An end date last read stands until a fresher read replaces it; a thing no longer used leaves the table."""
    rows = scan(fetch=fetch, now=now)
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
        if not d: continue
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


def _worst_fault(now=None):
    try: rows = json.loads(str(S("COMEBACKS") or "[]"))
    except ValueError: rows = []
    if not isinstance(rows, list) or not rows:
        from whatifs import comebacks as CB
        rows = CB.faults(now)
    if not rows: return None
    return max(rows, key=lambda f: (len(f.get("days") or []), str(f.get("name") or "")))


def start_monthly(now=None, request=None):
    """At most ONE repair build a month, started by this look itself: the nearest ending model or service (inside DUE_DAYS), else the fault that came back most often.
    The month's start is written to the store BEFORE the build is asked, so a killed job never starts it twice. When the build door held it, its own card
    tells the owner and nothing more is sent. Returns {"name", "spec", "ok"} or "" when nothing is due this month."""
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    started = str(S("NEWEST_STARTED") or "")
    if started[:7] == mk and "|" in started: return ""
    item = due(now)[0] if due(now) else None
    fault = None
    if item is None:
        fault = _worst_fault(now)
        if fault is None: return ""
        item = {"name": str(fault.get("name") or ""), "where": "Run_Log", "end": "", "source": "", "days": 0}
    line = grep_line(item["name"])
    if item["end"]:
        what = (f"The monthly look found that {item['name']} ends on {item['end']} (in {item['days']} days), read on the sellers' page "
                f"{item['source'] or 'its own page'}. It is named at {line or item['where']} and used where the table says: {item['where']}.")
    else:
        ex = scrub("; ".join(str(x)[:300] for x in (fault.get("examples") or [])[:3]))
        what = (f"The monthly look found no model or service of ours ending within {DUE_DAYS} days, so it starts the fault that came back most often instead: "
                f"{item['name']} (seen on {len(fault.get('days') or [])} days, never three in a row; examples: {ex}). It stands in the Run_Log, counted by whatifs/comebacks.py.")
    spec = ("REPAIR. " + what + " Fix it the usual way: the exam and the two days' rule, no price and no limit is raised. "
            "Change nothing by itself: no model, price or limit moves without the usual exam and the two days' rule.")
    hist = _stored_rows_hist()
    hist.append({"name": item["name"], "where": item["where"], "end": item["end"], "source": item["source"],
                 "at": now.strftime("%Y-%m-%d"), "line": line})
    set_setting("END_DATE_REPAIRS", json.dumps(hist, separators=(",", ":")))
    set_setting("NEWEST_STARTED", f"{mk}|{item['name']}")          # before the start: a killed job never starts it twice
    fn = request
    if fn is None:
        from whatifs import builds as BLD
        fn = BLD.request_build
    ok = bool(fn(spec, "repair"))
    if not ok:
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
    note(f"the sellers' page {v.get('url')} did not answer on {', '.join(v['days'])}; its end dates stand as last read", now)
    v = dict(v, told=True); _miss_save(v)
    return monthly_mail(now)


def monthly(now=None, fetch=None):
    """The monthly run: read the sellers' pages (the endoflife API for the Python version, fal's list for our models), write the one table.
    Offline (FAKE) no page is read: the table stands as last read. Returns the table rows."""
    now = now or now_utc()
    fetcher = fetch if fetch is not None else (None if FAKE else _get)
    return table(fetch=fetcher, now=now)

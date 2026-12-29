"""Faults that come back: a fault seen on several days, counted once a month for the monthly look. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
from whatifs.core import store, set_setting, now_utc

WINDOW_DAYS = 31                                # only the last month's lines: a fault that was mended does not start a build again
MIN_DAYS = 5                                  # a fault is counted only when it is seen on at least this many different days
BACK = 3                                    # the rule: the same fault three times in a row is not a fault that comes back
_ID = re.compile(r"\b[A-Z]{2,}\d{2,}\b")
_NUM = re.compile(r"\d+")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_LEVELS = ("WARN", "ERROR")


def norm(msg):
    """The words of a log line without numbers, ids and dates."""
    t = str(msg or "")
    t = _DATE.sub(" ", t)
    t = _ID.sub(" ", t)
    t = _NUM.sub(" ", t)
    return " ".join(t.split())


def _rows():
    return store().rows("Run_Log")


def faults(now=None):
    """The counted faults: [{name, days, examples}] - a group of the WARN/ERROR lines' words, on at least MIN_DAYS days, never three times in a row."""
    g = {}
    since = ((now or now_utc()).date() - dt.timedelta(days=WINDOW_DAYS)).isoformat()
    for r in _rows():
        if r.get("level") not in _LEVELS: continue
        m = norm(r.get("message") or "")
        if not m: continue
        day = str(r.get("ts") or "")[:10]
        if not _DATE.fullmatch(day) or day < since: continue
        g.setdefault(m, []).append((day, str(r.get("message") or "")))
    out = []
    for m, hits in g.items():
        days = sorted({d for d, _ in hits})
        if len(days) < MIN_DAYS: continue
        run = 1
        three = False
        for a, b in zip(days, days[1:]):
            run = run + 1 if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days == 1 else 1
            if run >= BACK:
                three = True
                break
        if three: continue
        out.append({"name": m, "days": days, "examples": [x[1] for x in hits[:3]]})
    return out


def monthly(now=None):
    """Once a month: count the faults that came back in the last month (the words, the days, three examples) and keep them in the cell COMEBACKS,
    in place of the month before's. The monthly look itself decides what starts from them (whatifs/enddates.py:start_monthly)."""
    have = sorted(faults(now or now_utc()), key=lambda f: -len(f["days"]))[:10]
    have = [dict(f, name=f["name"][:300], examples=[x[:300] for x in f["examples"]]) for f in have]      # one cell
    set_setting("COMEBACKS", json.dumps(have, separators=(",", ":")))
    return have

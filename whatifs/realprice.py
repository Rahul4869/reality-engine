"""The pipeline corrects its own prices from the real bills (the Cost_Log rows of the real calls). See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json

from whatifs.core import S, log, store


REAL_BASIS = ("measured", "measured_batch", "measured_flex")
CACHE = {}      # the one read of the Cost_Log tab: {"t": <time>, "rows": [...]}; read at most every 10 minutes


def _now():
    from whatifs.core import now_utc
    return now_utc()


def _tab_rows():
    """The Cost_Log rows of the last 60 days, read once per process and at most every 10 minutes."""
    t = CACHE.get("t")
    now = _now()
    st = store()
    if t is None or (now - t).total_seconds() >= 600 or st is not CACHE.get("store"):
        rows = []
        try:
            rows = st.rows("Cost_Log")
        except Exception:
            rows = []
        from whatifs.core import parse_iso
        cutoff = now - dt.timedelta(days=60)
        kept = []
        for r in rows:
            ts = parse_iso(str(r.get("ts") or ""))
            if ts is not None and ts >= cutoff:
                kept.append(r)
        CACHE["t"] = now
        CACHE["rows"] = kept
        CACHE["store"] = st
    return CACHE["rows"]


def _week():
    from whatifs.core import now_utc
    t = now_utc()
    return f"{t.year}-W{t.isocalendar()[1]:02d}"


def _warned_map():
    raw = str(S("REALPRICE_WARN", str) or "")
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else {}
    except Exception:
        return {}


def _warned(step):
    return str(_warned_map().get(step)) == f"{step}|{_week()}"


def _warn(step):
    from whatifs.core import set_setting
    w = f"{step}|{_week()}"
    if not _warned(step):
        m = _warned_map()
        m[step] = w
        set_setting("REALPRICE_WARN", json.dumps(m))
        log(f"real price: the usual of {step} is more than 1.5 times its guess", "WARN")


def _rows_for(step):
    """The Cost_Log rows that say `step` (its role "step:task", its id "<film>|step") and are real (measured, measured_batch or measured_flex)."""
    out = []
    for r in _tab_rows():
        role = str(r.get("role") or "")
        ep = str(r.get("episode_id") or "")
        tail = ep.split("|")[-1] if "|" in ep else ep
        if not (role == step or role.startswith(step + ":") or tail == step):
            continue
        if str(r.get("basis") or "") not in REAL_BASIS:
            continue
        out.append(r)
    return out


def middle(step, guess, most, films=3):
    """The middle of what ONE call of this step cost in the last `films` real films, once so many exist; before that the guess; never over `most`, what its money door keeps."""
    by, order = {}, []
    for r in sorted(_rows_for(step), key=lambda r: str(r.get("ts") or "")):
        film = str(r.get("episode_id") or "").split("|")[0]
        try: inr = float(r.get("inr") or 0)
        except (TypeError, ValueError): continue
        if inr <= 0: continue
        if film not in by: order.append(film)
        by.setdefault(film, []).append(inr)
    if len(order) < films: return min(float(guess), float(most))
    last = sorted(x for f in order[-films:] for x in by[f]); n = len(last)
    return min(float(most), (last[n // 2] + last[(n - 1) // 2]) / 2)


def usual(step, guess):
    """The mean rupees of the last three real FILMS that made this step (all calls of the step in one film added), once three exist; before that the guess.
    Never under 0.7 times and never over 3 times the guess; more than 1.5 times = one WARN line, once a week."""
    guess = float(guess or 0)
    films, order = {}, []
    for r in sorted(_rows_for(step), key=lambda r: str(r.get("ts") or "")):
        ep = str(r.get("episode_id") or "")
        film = ep.split("|")[0] if "|" in ep else ep
        if film not in films:
            order.append(film)
            films[film] = 0.0
        try:      # an order booked at half price says the step's FULL price: the callers halve it themselves where it may wait
            films[film] += float(r.get("inr") or 0) / ((S("PRICE_BATCH_DISCOUNT", float) or 1.0) if r.get("basis") == "measured_batch" else 1.0)
        except (TypeError, ValueError):
            continue
    last = order[-3:]
    if len(last) >= 3:
        raw = sum(films[e] for e in last) / len(last)
    else:
        raw = guess
    if guess > 0:
        if raw > 1.5 * guess and not _warned(step):
            _warn(step)
        raw = min(max(raw, 0.7 * guess), 3.0 * guess)
    return raw

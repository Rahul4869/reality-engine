"""What a dollar costs him in rupees, read once a day from the European Central Bank's free file. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 14 (23 Dec 2026): USD_INR was typed at 117. Every rupee the pipeline counts is dollars times that cell.
from __future__ import annotations
import re
import requests
from whatifs.core import S, FAKE, log, now_utc, scrub, set_setting

ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"                      # the bank's own file: euros to dollars and euros to rupees, each working day
SECOND = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=INR"                      # the same bank's figures by another door; neither asks for a key
DAY_RATE, DAY_COST = 92.2, 117.0      # 18 Dec 2026: what the bank said, and what the desk found his card really pays (its fee, both taxes and a margin; core.DEFAULTS["USD_INR"])
MISS, FAR = 1.03, 0.15                # no answer = the last good figure and 3%; a rate further than this from the last good one is a wrong reading, not a rate

def _ecb():
    r = requests.get(ECB, timeout=20); g = {c: float(v) for c, v in re.findall(r"currency='([A-Z]{3})' rate='([0-9.]+)'", r.text)}
    return g["INR"] / g["USD"]

def _second(): return float(requests.get(SECOND, timeout=20).json()["rates"]["INR"])

def bank(last):
    """Rupees for a dollar at the bank today, or None when neither door gives a figure near the last good one."""
    if FAKE: return DAY_RATE
    for f in (_ecb, _second):
        try: v = f()
        except Exception as e: log(f"the day's dollar rate was not read: {scrub(e)[:100]}", "WARN"); continue
        if abs(v / last - 1) <= FAR: return v
        log(f"a dollar rate of {v:.2f} is too far from {last:.2f}: not used", "WARN")
    return None

def daily(now=None):
    """Writes USD_INR once a day. DOLLAR_READ keeps "day|bank's last good rate|what was written|read or missed", so a figure he typed himself is known: it stays, every day, while it is the higher one
    (the third part is the pipeline's OWN figure, never his)."""
    if not S("DOLLAR_DAILY_ON", bool): return None
    day = (now or now_utc()).strftime("%Y-%m-%d"); p = (str(S("DOLLAR_READ") or "").split("|") + [""] * 4)[:4]
    if p[0] == day and p[3] == "read": return None
    try: last = float(p[1]) or DAY_RATE
    except ValueError: last = DAY_RATE
    v = bank(last); cost = (v or last) * DAY_COST / DAY_RATE * (1.0 if v else MISS); cost = max(round(cost, 1), S("DOLLAR_LEAST_INR", float))
    have = S("USD_INR", float); ours = cost
    if f"{have:g}" not in (p[2], f"{DAY_COST:g}"): cost = max(cost, have)
    if cost != have: set_setting("USD_INR", f"{cost:g}"); log(f"a dollar is counted at Rs {cost:g} (was {have:g})" + ("" if v else ": no bank answered, so 3% is added until one does"))
    set_setting("DOLLAR_READ", f"{day}|{v or last:.4f}|{ours:g}|{'read' if v else 'missed'}"); return cost

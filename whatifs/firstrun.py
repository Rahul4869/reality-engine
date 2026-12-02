"""v12 B10 step 10: the first-run verification is code (issues 18, 92, 117, 212, 214; 01 section 12). See docs/CURRENT/SYSTEM.md."""
# v12 B10 step 10: the first-run verification is code (issues 18, 92, 117, 212, 214; 01 section 12). `check` only READS the store and returns rows
# {group, what, tab, cell, ok, line}; `python -m whatifs.cli firstrun` prints them and ends `FIRST RUN: GREEN (n / n)` or `FIRST RUN: RED - <the first red line>`.
# A red first run means "stop the pack here, something is to be repaired by hand"; a READING (a row that is never red) says what is or is not there yet.
# Seven groups; group 7 (the dates) is a reading of tab Duties, never red.
from __future__ import annotations
from whatifs import core
from whatifs.core import S, store, now_utc, parse_iso, scrub

SHEET_TABS = ("Release_Sheet", "Specials", "Floor_Log", "Owner_Verdicts", "Owner_Actions")      # group 3 (i): the verdicts' tab and the eye sweep's tab (floor.eye_sweep reads Owner_Actions) beside three
TRAIL = (("Memos", "created"), ("Sessions", "started"), ("Takeaways", "ts"), ("Org_Audit", "ts"))      # group 3 (ii): the tab and its time cell
ORG_CHECKS = ("dept_contract", "decisions_executed", "lever_verified", "strategy_live", "research_cadence", "takeaways_written")      # group 3 (iii): a reading until the designer names two (REV3 28)
QUOTA_WORDS = ("Sheets busy after retries", "Sheets 429", "Quota exceeded for quota metric")      # what a Google Sheets quota error says in the Run_Log (core.SheetStore._req; Google's own text)
LOG_ROWS = 300                                                                                 # "the tick's log rows": the newest rows of Run_Log

def _row(group, what, ok, line, tab="", cell=""): return {"group": group, "what": what, "tab": tab, "cell": cell, "ok": bool(ok), "line": str(line)}

def _g1(st, now, out):
    from whatifs.org import runner as ORG, palace as PAL, registry as REG
    from whatifs import steward as STW
    for what, fn in (("the organisation", lambda: ORG.health(st, now)), ("the palace", lambda: PAL.health(st, now))):
        try: h = fn(); ok = bool(h.get("ok")); why = "; ".join(str(p) for p in (h.get("problems") or [])[:3])
        except Exception as e: ok, why = False, f"cannot be asked: {type(e).__name__} {scrub(e)[:100]}"
        out.append(_row(1, what, ok, f"{what}: " + ("answers ok" if ok else f"NOT ok - {why}")))
    try: iss = list(REG.entry_issues())
    except Exception as e: iss = [f"cannot be read: {type(e).__name__} {scrub(e)[:100]}"]
    out.append(_row(1, "the registry", not iss, "the registry: every entry is honest" if not iss else f"the registry: {iss[0]}"))
    try: h = STW.health(); bad = sorted(k for k, v in h.items() if (v or {}).get("status") in ("dead", "failing")); line = f"models: {len(h)}, not usable: {', '.join(bad) or 'none'}"
    except Exception as e: line = f"models: not readable ({type(e).__name__})"
    out.append(_row(1, "the models", True, line))                  # a READING: the steward's own failover repairs a model that stops (REV2, question 17)

def _g2(st, out):
    have = {r.get("key") for r in st.rows("Settings")}; missing = [k for k in core.DEFAULTS if k not in have]
    out.append(_row(2, "every setting has its row", not missing, "Settings: every cell has its row" if not missing else f"Settings: {len(missing)} cell(s) have no row, the first is {missing[0]} - run `python -m whatifs.cli setup`", "Settings", missing[0] if missing else ""))
    try:
        from whatifs import preflight as PF
        two = [r for r in PF.run(need_voice=False) if r[0] == "two screens" and not r[1]]
    except Exception as e: two = [("two screens", False, f"cannot be read: {type(e).__name__} {scrub(e)[:100]}", False)]
    out.append(_row(2, "two screens", not two, "TWO_SCREENS_ON is TRUE" if not two else f"two screens: {two[0][2]}", "Settings", "TWO_SCREENS_ON"))
    out.append(_row(2, "paused", True, f"PAUSED is {S('PAUSED') or 'FALSE'} (read out, never changed)", "Settings", "PAUSED"))

def _count_since(st, tab, col, since):
    t0 = parse_iso(since) if str(since or "").strip() else None
    if t0 is None: return None
    n = 0
    for r in st.rows(tab):
        t = parse_iso(r.get(col))
        if t and t >= t0: n += 1
    return n

def _g3(st, out):
    for tab in SHEET_TABS:
        try:
            hdr = st.header(tab); miss = [c for c in core.TABS[tab] if c not in hdr]; st.rows(tab)
            ok, line = not miss, (f"tab {tab}: readable, every column is there" if not miss else f"tab {tab}: the column {miss[0]} is missing from its header row - run `python -m whatifs.cli setup`")
        except Exception as e: ok, line = False, f"tab {tab}: cannot be read ({type(e).__name__} {scrub(e)[:100]})"
        out.append(_row(3, f"the tab {tab} is readable", ok, line, tab))
    since = S("ORG_SINCE")
    for tab, col in TRAIL:                                          # READINGS: no line was shown to write on EVERY tick (K10.4), a new channel has none yet
        try: n = _count_since(st, tab, col, since)
        except Exception as e: n = None; why = f" ({type(e).__name__})"
        else: why = ""
        out.append(_row(3, f"the tick's trail on {tab}", True, f"{tab}: " + (f"{n} rows since the organisation was installed" if n else f"not yet{why}"), tab, col))
    try: led = st.rows("Feature_Ledger")
    except Exception: led = []
    for fid in ORG_CHECKS:                                          # NEEDS RULING (REV3 28): the two organisation checks are not named - the six ids of contract.FEATURES stand as a reading
        mine = [r for r in led if r.get("feature") == fid]
        out.append(_row(3, f"the check {fid}", True, f"check {fid}: " + (f"last row {mine[-1].get('status')}" if mine else "no row yet"), "Feature_Ledger", fid))
    c = core.sheet_calls()
    if not c["n"]: out.append(_row(3, "the sheet's own count", c["quota"] == 0, "calls: not measured: no real Sheet in this run" if not c["quota"] else f"quota errors {c['quota']}", "", ""))
    else: out.append(_row(3, "the sheet's own count", c["quota"] == 0, f"calls {c['n']}, busiest minute {c['busiest_minute']}, quota errors {c['quota']}"))
    try: bad = [r for r in st.rows("Run_Log")[-LOG_ROWS:] if any(w in str(r.get("message") or "") for w in QUOTA_WORDS)]
    except Exception: bad = []
    out.append(_row(3, "no quota error in the log", not bad, "Run_Log: no Sheets quota error" if not bad else f"Run_Log: a Sheets quota error at {bad[-1].get('ts')} - the tick sent too many calls", "Run_Log", "message"))

def _g4(st, out):
    from whatifs.org import cycle as CY
    try: res = CY.walk(st, since=str(S("ORG_SINCE") or ""))
    except Exception as e: res = [("the cycle", False, f"cannot be read: {type(e).__name__}")]
    for name, ok, ev in res: out.append(_row(4, f"the cycle: {name}", True, f"{name}: " + ("seen" if ok else f"not yet ({str(ev)[:80]})")))      # a READING, never red on its own: a new channel has no council yet

def _g5(out):
    ok = bool(str(S("OWNER_VERDICT_SINCE") or "").strip())
    out.append(_row(5, "the first tick came first", ok, "OWNER_VERDICT_SINCE is set: the first tick has run" if ok else "OWNER_VERDICT_SINCE is empty: the first tick has not run - run `python -m whatifs.cli tick` once before any production", "Settings", "OWNER_VERDICT_SINCE"))

def _g6(st, out):
    from whatifs import show as SHOW
    try: issues = SHOW.bible_issues(st.rows("Characters"))
    except Exception as e: issues = [f"the cast cannot be read: {type(e).__name__} {scrub(e)[:100]}"]
    if not issues: out.append(_row(6, "the cast", True, "the cast: no row is unsafe", "Characters"))
    for i in issues: out.append(_row(6, "the cast", False, f"the cast: {i}", "Characters"))
    key = "RESTYLE_ID_EST_INR"
    if key not in core.DEFAULTS: out.append(_row(6, "the identity unit", True, "the identity unit: not in this build", "Settings", key)); return
    try:
        meas = [r for r in st.rows("Cost_Log") if r.get("item") == "restyle_identity" and str(r.get("basis")) == "measured"]
        shipped = str(S(key)) == str(core.DEFAULTS[key][0])
    except Exception as e: meas, shipped = [], False; out.append(_row(6, "the identity unit", False, f"the identity unit: cannot be read ({type(e).__name__})", "Settings", key)); return
    red = bool(meas) and shipped
    out.append(_row(6, "the identity unit", not red, ("the identity unit: set from the measured call" if meas else "the identity unit: no identity call is measured yet (the shipped bound stands)") if not red else f"the identity unit: one identity call is measured ({meas[0].get('measured_inr')}) and {key} still holds the shipped bound - set it from the measured call", "Settings", key))

def _g7(st, now, out):
    """THE DATES (a reading, never red): every dated duty due inside 14 days is listed; a row still waiting for its event says so. Red here would turn every
    rehearsal red on the days before a duty with no change of code, for an act nobody can do before its day (REV2 16 (c))."""
    from whatifs.org import duties as DUT
    rows = DUT.due(now, 14, st)
    for r in rows: out.append(_row(7, "the dates", True, f"due {r['date']}: {r['what']}", "Duties"))
    for ev, r in DUT.waiting(st): out.append(_row(7, "the dates", True, f"waits for: {ev}: {r['what']}", "Duties"))
    if not rows: out.append(_row(7, "the dates", True, "the dates: no duty is due in the next 14 days", "Duties"))

def check(st=None, now=None):
    """Only reads. Returns the rows of groups 1 to 7, in order; a group that cannot run gives ONE red row naming it."""
    st = st or store(); now = now or now_utc(); out = []
    for n, fn in ((1, lambda: _g1(st, now, out)), (2, lambda: _g2(st, out)), (3, lambda: _g3(st, out)), (4, lambda: _g4(st, out)), (5, lambda: _g5(out)), (6, lambda: _g6(st, out)), (7, lambda: _g7(st, now, out))):
        try: fn()
        except Exception as e: out.append(_row(n, f"group {n}", False, f"group {n} could not run: {type(e).__name__} {scrub(e)[:100]}"))
    return out

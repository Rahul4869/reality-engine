"""Outside-provider drift: the book of live checks, text-model candidates, prices by model id, the canary and the roll-back. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import atexit, collections, contextlib, datetime as dt, json, os, re, shutil, tempfile, time
from whatifs.core import S, set_setting, now_utc, scrub, env, store, iso, log
from whatifs import notify as NT, core
from whatifs import pricebook as PB, toolwatch as TW

# ---------------- the book (v12 DRIFT S1): one row for each of the 48 rows of the drift sweep (N/DRIFT_SWEEP.md, 27 Nov 2026) and the five of the tools' list (E1, E2, M1, M2, D1: DUET/TOOLS_LIST.md, 22 Dec 2026)
# probe = the name of a function in this module that looks (None until the section that types it); guard = the code that guards the row today
# ("fn:" a function, "file:" a file; None = nothing does); when = "daily" | "weekly" | "call" | "preflight"; kind = the notify kind of its alarm
# (None until the section that types the probe); watch = who will watch it: the section of DESIGN_DRIFT that types its watch ("S2" ... "step 26"), "tools" (TOOLS 2, whatifs/toolwatch.py),
# "guard" (it keeps the guard it has) or "none" (KNOWN AND UNWATCHED - at most UNWATCHED_MAX rows, the number may only shrink).
WHEN = ("daily", "weekly", "call", "preflight")
STATUSES = ("ok", "changed", "blind")
_B = (  # id, what, hosts, guard, when, watch
    ("G1", "Claude text model per family: the newest id by its name", ("api.anthropic.com",), "fn:whatifs.manage.trend_scout", "weekly", "S2"),
    ("G1b", "Gemini text model picked by the words in its id", ("generativelanguage.googleapis.com",), "fn:whatifs.manage.trend_scout", "weekly", "S2"),
    ("G2", "Preview models for text, pictures and voice", ("generativelanguage.googleapis.com",), "fn:whatifs.models.discover_models", "weekly", "S2"),
    ("G3a", "Text-model prices by family, not by model id", ("api.anthropic.com", "generativelanguage.googleapis.com", "platform.claude.com", "ai.google.dev", "aistudio.google.com"), None, "call", "S3"),
    ("G3b", "A text-model switch has no quality test", ("api.anthropic.com", "generativelanguage.googleapis.com"), "fn:whatifs.models.selftest", "weekly", "S4"),
    ("G4", "The web-search price per search", ("api.anthropic.com",), None, "call", "S3"),
    ("G5", "The Gemini voice model pick", ("generativelanguage.googleapis.com",), "fn:whatifs.preflight.run", "weekly", "S2"),
    ("G6", "The Gemini voice price and its dated step", ("generativelanguage.googleapis.com",), "fn:whatifs.tts_gemini.price_out", "call", "S3"),
    ("G7", "The Gemini picture model and its price", ("generativelanguage.googleapis.com",), None, "weekly", "S2"),
    ("V1", "The Claude API version header", ("api.anthropic.com", "docs.claude.com"), "fn:whatifs.facts_watch.run", "weekly", "S6"),
    ("V2", "The Claude beta header for effort inside a conversation", ("api.anthropic.com",), "fn:whatifs.models._claude", "call", "S6"),
    ("V3", "The Claude web-search tool type", ("api.anthropic.com",), "fn:whatifs.models._claude", "weekly", "S6"),
    ("V4", "The Gemini v1beta base for text, pictures and voice", ("generativelanguage.googleapis.com", "ai.google.dev"), "fn:whatifs.facts_watch.run", "weekly", "guard"),
    ("V5", "Gemini voice on the interactions endpoint and its reply shapes", ("generativelanguage.googleapis.com",), "fn:whatifs.tts_gemini.synth", "call", "step 26"),
    ("V6", "YouTube Data API v3", ("www.googleapis.com", "developers.google.com"), "fn:whatifs.publish.yt_read", "weekly", "guard"),
    ("V7", "YouTube Analytics v2 metrics and Reporting v1", ("youtubeanalytics.googleapis.com", "youtubereporting.googleapis.com"), "fn:whatifs.facts_watch.run", "weekly", "tools"),
    ("V8", "The Meta Graph version for Facebook and Instagram", ("graph.facebook.com", "rupload.facebook.com"), "fn:whatifs.publish.graph_version", "weekly", "S8"),
    ("V9", "The Meta Graph version for WhatsApp", ("graph.facebook.com",), "fn:whatifs.preflight.run", "weekly", "S8"),
    ("V10", "Google Sheets v4, the whole store", ("sheets.googleapis.com",), "fn:whatifs.core.SheetStore._req", "daily", "S8"),
    ("V11", "Drive v3 and its download link form", ("www.googleapis.com", "drive.usercontent.google.com"), "fn:whatifs.preflight.run", "weekly", "tools"),
    ("V12", "Gmail v1 send", ("gmail.googleapis.com",), None, "weekly", "tools"),
    ("V13", "The GitHub REST version and the Actions versions", ("api.github.com",), None, "weekly", "tools"),
    ("V14", "The Cloudflare KV API v4 and the Worker limits", ("api.cloudflare.com", "developers.cloudflare.com"), "fn:whatifs.facts_watch.run", "weekly", "guard"),
    ("P1", "The Claude request body: effort, temperature, cache time, token limit, stop reasons", ("api.anthropic.com",), "fn:whatifs.models._claude", "call", "S6"),
    ("P2", "The Gemini request body: search tool, reply type, finish reason, picture fields", ("generativelanguage.googleapis.com",), "fn:whatifs.models._gemini", "call", "guard"),
    ("P3", "The YouTube status and snippet fields", ("www.googleapis.com",), "fn:whatifs.publish.yt_read", "call", "S7"),
    ("P4", "The Meta Reels and Instagram fields", ("graph.facebook.com", "rupload.facebook.com"), "fn:whatifs.release._instagram", "call", "step 26"),
    ("P5", "The fal clip request bodies", ("queue.fal.run", "fal.ai"), "fn:whatifs.clips.schema_issues", "weekly", "guard"),
    ("T1", "The Gemini voice names", ("generativelanguage.googleapis.com",), "fn:whatifs.tts_gemini.list_voices", "weekly", "S9"),
    ("T2", "The Kokoro voices and model weights", (), "fn:whatifs.preflight.run", "preflight", "S9"),
    ("Q1", "The YouTube Data API daily quota", ("www.googleapis.com",), None, "call", "S7"),
    ("Q2", "Gemini voice requests a minute", ("generativelanguage.googleapis.com",), "fn:whatifs.tts_gemini.synth", "call", "guard"),
    ("Q3", "Sheets requests a minute", ("sheets.googleapis.com",), "fn:whatifs.core.SheetStore._req", "call", "guard"),
    ("K1", "The Google sign-in for YouTube, Sheets, Drive and Gmail", ("oauth2.googleapis.com",), "fn:whatifs.preflight.run", "preflight", "S8"),
    ("K2", "Keys in the expiry calendar with no date", ("api.github.com",), "fn:whatifs.caretaker.expiry_check", "weekly", "S8"),
    ("K3", "The Meta Page key", ("graph.facebook.com",), "fn:whatifs.manage._meta_ids", "weekly", "S8"),
    ("K4", "Plan and credit end dates", (), "fn:whatifs.caretaker.expiry_check", "daily", "guard"),
    ("F1", "fal clip models, the hero and living models, the model ladders", ("fal.ai", "api.fal.ai", "queue.fal.run"), "fn:whatifs.steward.next_candidate", "weekly", "S9"),
    ("F2", "The fal.ai pages the Steward reads for retirement dates and prices", ("fal.ai",), "fn:whatifs.steward.visible_text", "weekly", "S9"),
    ("F3", "fal still and premium picture models and their prices", ("queue.fal.run",), "fn:whatifs.steward.next_candidate", "weekly", "guard"),
    ("F4", "The fal platform API: models, prices, schemas and the queue", ("api.fal.ai",), "fn:whatifs.scout.weekly", "weekly", "guard"),
    ("F5", "The typed list of retired models", (), "fn:whatifs.truth.hits", "weekly", "guard"),
    ("O1", "The Google Trends feed", ("trends.google.com",), "fn:whatifs.research._http", "weekly", "tools"),
    ("O2", "Stack Exchange, NASA pictures, Pexels and Artificial Analysis", ("api.stackexchange.com", "images-api.nasa.gov", "api.pexels.com", "artificialanalysis.ai"), "fn:whatifs.research.collect_qa", "call", "guard"),
    ("O3", "The dollar to rupee rate and the WhatsApp message prices", ("api.frankfurter.dev", "open.er-api.com", "graph.facebook.com"), None, "weekly", "tools"),
    ("R1", "The GitHub runner image, ffmpeg, Python and torch", ("endoflife.date", "raw.githubusercontent.com"), "file:.github/workflows/checks.yml", "weekly", "guard"),
    ("R2", "The Python packages", (), "file:packages.lock", "weekly", "guard"),
    ("E1", "The voice of your Shorts", ("fal.ai", "api.fal.ai", "queue.fal.run"), "fn:whatifs.eleven.prove_new", "daily", "tools"),
    ("E2", "The bought music, effects and clip sounds", ("api.fal.ai", "queue.fal.run"), "fn:whatifs.shortab.music_bed", "weekly", "tools"),
    ("M1", "The makers of the Shorts' pictures and clips, the stand-ins too", ("api.fal.ai", "queue.fal.run", "generativelanguage.googleapis.com"), "fn:whatifs.makers.look", "weekly", "tools"),
    ("M2", "fal's money", ("api.fal.ai",), "fn:whatifs.governor.fal_allowed", "daily", "tools"),
    ("D1", "What every run fetches before it starts: fonts, packages, the word-timing model", ("github.com", "download.pytorch.org", "pypi.org", "huggingface.co", "fonts.googleapis.com", "fonts.gstatic.com"), "file:.github/workflows/special.yml", "weekly", "tools"),
    ("C1", "Every price the plan counts with: its source, its day, and the maker's own page when it is old", ("platform.claude.com", "ai.google.dev", "fal.ai", "docs.github.com"), "fn:whatifs.pricebook.book", "weekly", "tools"),
    ("W1", "facts_watch, the page watcher itself", ("developers.google.com", "support.google.com", "docs.claude.com", "ai.google.dev", "developers.cloudflare.com", "platform.claude.com", "developers.facebook.com", "fal.ai"), "fn:whatifs.facts_watch.run", "weekly", "S9"),
)
PROBES = {"V1": ("probe_anth_version", "api_drift"), "V3": ("probe_search_tool", "api_drift"),
          "V8": ("probe_graph", "api_drift"), "V9": ("probe_graph_wa", "api_drift"), "V10": ("probe_store", "api_drift"), "W1": ("probe_watch", "platform_change"), "T1": ("probe_voices", "voice_gone"),      # v12 DRIFT S8 steps 23 and 25
          "R1": (lambda: probe_machine(), "platform_change"), "R2": (lambda: probe_packages(), "platform_change"),      # SAFECHANGE 4 (22 Dec 2026)
          "K2": ("probe_tokens", "expiry"), "K3": ("probe_page_key", "expiry"),
          **{i: (f, "api_drift") for i, f in (("V7", TW.probe_yt_numbers), ("V11", TW.probe_drive), ("V12", TW.probe_gmail), ("V13", TW.probe_github), ("O1", TW.probe_trends), ("O3", TW.probe_rate), ("E2", TW.probe_sounds),
             ("M1", TW.probe_makers), ("M2", TW.probe_fal_money), ("D1", TW.probe_downloads), ("C1", PB.probe))}, "E1": (TW.probe_george, "voice_gone")}      # TOOLS 2 (22 Dec 2026): the looks of whatifs/toolwatch.py
                                                   # v12 DRIFT S8 step 24      # v12 DRIFT S6: the rows whose probe is typed - id -> (probe, alarm kind)
TIERS = {"K2": "now", "K3": "now", "V8": "week", "V9": "week", "T1": "now", "E1": "now", "M2": "now"}      # v12 DRIFT S8: a key no longer valid alarms at once; a moved Graph version is the week's card
ALARM_DEFAULTS = {"T1": "the stand-in voice is used", "E1": "the Shorts wait; they never speak with another voice", "M2": "no Short is made until fal takes the key again"}      # v12 DRIFT S9: what his silence does, for the rows whose alarm is a card with a default
WAIT = ("wait", "")      # a probe's answer when it must not look now (a release is near): `run` leaves the row's state as it was, so the next run looks again
BOOK = tuple({"id": i, "what": w, "hosts": h, "probe": PROBES.get(i, (None, None))[0], "guard": g, "when": n, "kind": PROBES.get(i, (None, None))[1], "watch": a} for i, w, h, g, n, a in _B)
UNWATCHED_MAX = 0          # ratchet (was 8, review change 15): R1 and R2 have their looks since SAFECHANGE 4; V7, V11, V12, V13, O1, O3 since TOOLS 2 (both 22 Dec 2026) - never raise it

# hosts in the code that are words in notes, test data or links shown to him - never called (counted from the 48 hosts of 27 Nov 2026); + blog.youtube, re-counted on the U3 union 1 Dec 2026 (RUL-U3A): B6b's council.py POLICY_PAGES names it as a class of YouTube's own pages - never called
NOT_A_DEPENDENCY = ("...", "...workers.dev", "arxiv.org", "blog.youtube", "drive.google.com", "example.com", "example.invalid",
                    "feeds.simonwillison.net", "images.nasa.gov", "json-schema.org", "kurzgesagt.org", "made-up-study.invalid",
                    "ppc.land", "studio.youtube.com", "www.creator-retention-notes.com", "www.pexels.com", "www.youtube.com",
                    "x.y", "youtu.be", "ytgrowth.io")
NOT_A_DEPENDENCY_MAX = 20          # ratchet: the list may only shrink (- github.com, 22 Dec 2026: the fonts come from it, row D1; 21 on DRIFT's tree + blog.youtube of B6b, re-counted on the union - RUL-U3A; - aistudio.google.com, Google's price page since 7 Dec 2026: row G3a)
_HOST = re.compile(r"https?://([A-Za-z0-9.-]+)")

def hosts(root=None):
    """Every host after https:// or http:// in the code under whatifs/ (whatifs/org/ included): the addresses the book must cover."""
    root = root or os.path.dirname(os.path.abspath(__file__)); out = set()
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".py"):
                with open(os.path.join(dp, f), encoding="utf-8") as fh: out.update(_HOST.findall(fh.read()))
    return out

def _state():
    """The cell DRIFT_STATE: {row id: {"at", "status", "note", "blinds"}}; an unreadable cell is an empty state (every row is due)."""
    try: st = json.loads(S("DRIFT_STATE") or "{}")
    except ValueError: st = {}
    return st if isinstance(st, dict) else {}

def due(row, now, state):
    """Level-triggered: a daily row is due when its last look is older than 20 h, a weekly row older than 6 days - a Monday the trends job missed is caught by the daily job (weekly_overdue, RULINGS_U3n 2)."""
    last = (state.get(row["id"]) or {}).get("at")
    try: then = dt.datetime.fromisoformat(last) if last else None
    except (TypeError, ValueError): then = None
    return then is None or now - then >= (dt.timedelta(hours=20) if row["when"] == "daily" else dt.timedelta(days=6))

WEEKLY_LATE_DAYS = 8      # v12 RULINGS_U3n 2: the trends job looks on Mondays (trends.yml `23 5 * * 1`); a weekly look 8 days old = its Monday was dropped or waited

def weekly_overdue(now=None):
    """v12 RULINGS_U3n 2 (memo step 26 (c): "on ANY day heavy_allowed says yes"): True when a weekly row of the book that has looked before has not looked
    for WEEKLY_LATE_DAYS days - the daily job then runs drift.run("weekly") and its `due` picks the rows. A row that never looked is the Monday job's;
    with the book off: False (the change-log watch keeps the Monday job's rhythm, RULINGS_DRIFT12 2). RULINGS_U3t (CR-DRIFT 4): also True when a tier-"now"
    row looked but its card was not written (run stores its at "") and no other weekly row is due - the catch-up then looks at the unsent "now" rows
    only (T1, K2, K3: free looks), so the card comes the same or the next day; a paid or other row due or unsent keeps the whole run the Monday job's."""
    if not (S("DRIFT_ON", bool) and S("DRIFT_PROBES_ON", bool)): return False
    now = now or now_utc(); state = _state(); unsent = other_due = False
    for row in BOOK:
        if row["when"] != "weekly" or not row["probe"]: continue
        last = (state.get(row["id"]) or {}).get("at")
        if row["id"] in state and not last and TIERS.get(row["id"]) == "now": unsent = True; continue      # RULINGS_U3t: a "now" card not written (CR-DRIFT 4) is sent by the daily job
        try: then = dt.datetime.fromisoformat(last) if last else None
        except (TypeError, ValueError): then = None
        if then is not None and now - then >= dt.timedelta(days=WEEKLY_LATE_DAYS): return True
        if due(row, now, state): other_due = True
    return unsent and not other_due

def alarm(row, status, note, now=None, blinds=1):
    """ONE card per (row, status, ISO week). "ok" sends nothing; "blind" only on the second blind look in a row (kind watch_blind)."""
    now = now or now_utc()
    if status == "ok" or (status == "blind" and blinds < 2): return None
    key = f"drift|{row['id']}|{status}|{now:%G-W%V}"
    if status == "blind":
        return NT.send("watch_blind", f"An outside check could not look twice in a row: {row['what']} ({row['id']}): {note}. Nothing was changed; "
                       "the pipeline looks again by itself on its next run.", default="it is tried again next week", expires_h=24 * 7, dedupe_key=key)      # v12 DRIFT S10 (test 2: every card of this file has a default)
    t = TIERS.get(row.get("id"))
    return NT.send(row["kind"], f"Something outside changed: {row['what']} ({row['id']}): {note}", dedupe_key=key, **({"tier": t, "urgent": t == "now"} if t else {}), default=ALARM_DEFAULTS.get(row.get("id"), "nothing changes"), expires_h=24 * 7)      # RULINGS_DRIFT10 2 (c): every card of this file has a default and closes by his silence

def run(when, now=None):
    """Run every probe of `when` ("daily" | "weekly") that is due; returns [(id, status, note)]. A probe that cannot look is "blind" - never "ok"."""
    v10 = None
    if when == "daily" and on_cached("DRIFT_ON") and on_cached("DRIFT_PROBES_ON"):      # v12 DRIFT S8 (book row V10): the store FIRST - every S() below reads it
        v10 = probe_store()
        if v10[0] != "ok": return [("V10",) + tuple(v10)]
    if when == "daily" and S("DRIFT_ON", bool):           # v12 DRIFT S5 step 13: the text models' walk runs once a day
        try: advance(now)
        except Exception as e: log(f"drift advance failed: {scrub(e)}", "ERROR")
    if not (S("DRIFT_ON", bool) and S("DRIFT_PROBES_ON", bool)):
        if when == "weekly":      # RULINGS_DRIFT12 2: the book switched off = the older behaviour - the change-log watch still looks once a weekly job, under FACTS_WATCH_ON alone (memo step 26's SWITCH); nothing is written to the book
            try: probe_watch()
            except Exception as e: log(f"facts watch skipped: {scrub(e)[:120]}", "WARN")
        return []
    now = now or now_utc(); state = _state(); out = []
    for row in BOOK:
        if row["when"] != when or not row["probe"] or not due(row, now, state): continue
        try:
            probe = row["probe"] if callable(row["probe"]) else globals()[row["probe"]]
            res = v10 if row["id"] == "V10" and v10 else probe()      # V10 looked once already, at the top of the daily run
            if res is WAIT: continue                                   # v12 DRIFT S9: the probe must not look now - nothing is written, the next run looks again
            status, note = res
            if status not in STATUSES: status, note = "blind", f"the probe answered {str(status)[:40]!r}, not ok / changed / blind"
        except Exception as e:
            status, note = ("blind", scrub(e)[:160])
        from whatifs import fakes as FK
        status, note = FK.drift_answer(row["id"], status, note)       # v12 DRIFT S10 step 29: FAKE MODE ONLY - a canned reply where no live look is possible, or the fault a test planted
        blinds = int((state.get(row["id"]) or {}).get("blinds") or 0) + 1 if status == "blind" else 0
        state[row["id"]] = {"at": now.isoformat(), "status": status, "note": str(note)[:160], "blinds": blinds}
        try: alarm(row, status, note, now, blinds)
        except Exception as x:                                     # CR-DRIFT 4: a card not written is a look not finished - this row stays due, the other rows' looks are kept
            log(f"drift {row['id']}: its card was not written ({scrub(x)[:80]})", "WARN"); state[row["id"]]["at"] = ""
        out.append((row["id"], status, note))
    set_setting("DRIFT_STATE", json.dumps(state, sort_keys=True))
    return out


def blind_all(when, e):
    """v12 DRIFT S10 step 29 (RULINGS_DRIFT10 1): the run itself failed (the Sheet, an import, a send): every probed row of `when` that was DUE - a look the
    run would have made - is marked blind by `mark`'s rule (blind twice = ONE card), never ok; a row not due was not to be looked at and is left as it is
    (RULINGS_U3g 4: a look not made is not a look). Called from an except clause, so it never raises."""
    try: now = now_utc(); state = _state()
    except Exception as x: log(f"drift blind_all: the state cannot be read ({scrub(x)[:80]})", "WARN"); return
    for row in BOOK:
        if row["when"] != when or not row["probe"] or not due(row, now, state): continue
        try: mark(row["id"], "blind", f"the run failed: {scrub(e)[:100]}", now)
        except Exception as x: log(f"drift blind_all: {row['id']} not marked ({scrub(x)[:80]})", "WARN")

def preflight_red():
    """v12 DRIFT S10 step 29: the red (changed or blind) state rows of the book rows whose `when` is "preflight" - what the pre-flight shows as the warning row "outside checks"."""
    st = _state(); what = {r["id"]: r["what"] for r in BOOK if r["when"] == "preflight"}
    return [f"{i} ({what[i]}): {str((st[i] or {}).get('note') or '')[:80]}" for i in sorted(st) if i in what and (st[i] or {}).get("status") in ("changed", "blind")]


# ---------------- S2 (v12 DRIFT steps 4-7): discovery by the provider's own fields (sweep G1, G1b, G2, G5, G7)
MAX_PAGES = 20             # a model list is read page by page to its end, at most this many pages
GEM_BAD = ("vision", "tts", "image", "embedding", "live", "audio", "lite", "thinking", "learnlm", "gemma",   # not a text tier; previews: preview_ok
           "tools")       # a tools-only endpoint of a tier (Google's "-customtools": tuned to prefer custom tools, its quality "may fluctuate" without them) is never a role nor a walk's id
AV_KNOWN = tuple(b for b in GEM_BAD if b not in ("vision", "tts", "image", "audio")) + ("pro", "flash", "native")      # a dropped id with none of these: only the word of its kind dropped it
_GEMV = re.compile("gem" + r"ini-(\d+(?:\.\d+)*)")

def on():
    """The drift book's master switch (cell DRIFT_ON); FALSE = models.discover_models switches a newer model silently, as before."""
    return S("DRIFT_ON", bool)

def mark(rid, status, note, now=None, blinds=None):
    """A look made outside `run` (discovery reads the model lists itself): the book row's state and its alarm by run's rules (blind twice = a card)."""
    now = now or now_utc(); state = _state(); row = next(r for r in BOOK if r["id"] == rid)
    if blinds is None: blinds = int((state.get(rid) or {}).get("blinds") or 0) + 1 if status == "blind" else 0      # v12 DRIFT S9: a caller that counts its own looks (the Steward, per model) passes the count
    state[rid] = {"at": now.isoformat(), "status": status, "note": str(note)[:160], "blinds": blinds}
    set_setting("DRIFT_STATE", json.dumps(state, sort_keys=True)); alarm(row, status, note, now, blinds)

def _get(url):
    """The real list call, with models.py's own headers: models.AH() for Anthropic, the Gemini key header for Google."""
    import requests
    from whatifs import models as M
    r = requests.get(url, headers=M.AH() if url.startswith(M.ANTH) else {"x-goog-api-key": env("GEMINI_KEY")}, timeout=30); r.raise_for_status()
    return r.json()

def list_claude(get):
    """Every Claude model object: `models?limit=100`, then `&after_id=<last_id>` while `has_more` (at most MAX_PAGES pages)."""
    from whatifs.models import ANTH
    out, url = [], ANTH + "models?limit=100"
    for _ in range(MAX_PAGES):
        j = get(url); data = j.get("data") or []; out += data
        if not j.get("has_more"): break
        url = ANTH + "models?limit=100&after_id=" + str(j.get("last_id") or data[-1]["id"])
    return out

def list_gemini(get):
    """Every Gemini model object: `models?pageSize=200`, then `&pageToken=<nextPageToken>` while one is given (at most MAX_PAGES pages)."""
    from whatifs.models import GEM
    out, url = [], GEM + "models?pageSize=200"
    for _ in range(MAX_PAGES):
        j = get(url); out += j.get("models") or []
        if not j.get("nextPageToken"): break
        url = GEM + "models?pageSize=200&pageToken=" + str(j["nextPageToken"])
    return out

def claude_roles(data, families, current=None):
    """Pure (step 5). The Claude role per family from the list's OWN fields: (i) only lifecycle "active" is a candidate (no field = active, the
    older list shape); (ii) the role is the object's `line`, else the family word in its id (the older rule, kept as the fall-back); (iii) per
    role the newest created_at; (iv) a line that is not a known family goes to new[line], never into a role; (v) the CURRENT model of a role
    listed "deprecated" -> retiring[role] = its retires_at, "retired" -> dead[role] = its id. SHORT_FIXES F1: ranked[role] = every active id of the
    role's line, newest first (the ids revive walks after a 'not found')."""
    current = current or {}; roles, new, retiring, dead, caps, ranked = {}, {}, {}, {}, {}, {}
    by_id = {m.get("id"): m for m in data}
    for role, mid in current.items():
        life = (by_id.get(mid) or {}).get("lifecycle")
        if life == "deprecated": retiring[role] = by_id[mid].get("retires_at") or ""
        elif life == "retired": dead[role] = mid
    live = [m for m in data if m.get("lifecycle", "active") == "active"]
    for m in sorted(live, key=lambda m: m.get("created_at", ""), reverse=True):
        line = m.get("line") or next((f for f in families if f in m["id"]), None)
        if not line: continue
        if line not in families: new.setdefault(line, []).append(m); continue
        ranked.setdefault(line, []).append(m["id"])
        if line not in roles: roles[line] = m["id"]; caps[m["id"]] = m.get("capabilities") or {}
    return {"roles": roles, "new": new, "retiring": retiring, "dead": dead, "caps": caps, "ranked": ranked}

def preview_ok(mid):
    """THE ONE PREVIEW POLICY (text, pictures, voice): an id that carries "preview" or "exp", or ends in "-latest" (an alias that moves under us),
    is never switched to unless its role stands in PREVIEW_ALLOWED_ROLES (his word, from the model_preview_only card)."""
    mid = str(mid or "")
    return not any(w in mid for w in ("preview", "exp")) and not mid.endswith("-latest")

def gem_ver(base):
    """The Gemini version key: the FIRST number after the provider's prefix only (the older models._vernum read a date suffix as a version)."""
    m = _GEMV.search(str(base or ""))
    return tuple(int(n) for n in m.group(1).split(".")) if m else (0,)

def allowed_roles():
    """The roles of the cell PREVIEW_ALLOWED_ROLES (comma-separated): his word that they may run on a preview model."""
    return tuple(r.strip() for r in str(S("PREVIEW_ALLOWED_ROLES") or "").split(",") if r.strip())

def _families():
    """PR11 G2: the words of the cell IMAGE_FAMILIES (comma-separated, lower case): Google picture models whose id holds neither 'image' nor 'flash'."""
    return tuple(w.strip().lower() for w in str(S("IMAGE_FAMILIES") or "").split(",") if w.strip())

def is_image(mid):
    """PR11 G2: a start-frame picture model - a flash image id (the older rule), or an id of a family of IMAGE_FAMILIES without "pro"; never a lite one."""
    m = str(mid or "").lower()
    return "lite" not in m and (("image" in m and "flash" in m) or ("pro" not in m and any(f in m for f in _families())))

def img_key(base):
    """PR11 G2: the sort key of a picture model. No family: (0,) + gem_ver. A family: (1,) + the first number after the family's word ((0,) when none) -
    Google calls Nano Banana 2.1 an update to Nano Banana 2 (Gemini 3.1 Flash Image), so the family sorts above every flash image id."""
    b = str(base or "").lower(); fam = next((f for f in _families() if f in b), None)
    if fam is None: return (0,) + gem_ver(b)
    m = re.search(r"(\d+(?:\.\d+)*)", b[b.index(fam) + len(fam):])
    return (1,) + (tuple(int(n) for n in m.group(1).split(".")) if m else (0,))

def tier_alias(base):
    """PR11 G3b: the role (gem_pro or gem_flash) GEM_TIER_ALIASES names for a tier word inside `base`, else None. A CANDIDATE only: the role's
    choice still goes through the preview policy, Model_Changes and the canary."""
    b = str(base or "").lower()
    for pair in str(S("GEM_TIER_ALIASES") or "").split(","):
        w, _, role = pair.partition(":"); w, role = w.strip().lower(), role.strip()
        if w and role in ("gem_pro", "gem_flash") and w in b: return role
    return None

def gemini_roles(models, allowed=(), current=None):
    """Pure (step 6). The Gemini roles under the preview policy: the text tier by pro / flash in `baseModelId` (else the id), newest by gem_ver;
    a generateContent model whose base has neither word and no bad word -> new[base] (a new tier: a candidate, never a role); pictures (flash
    image, not lite) the same; voice by tts_gemini.pick_tts. A role whose only newer models are previews keeps its model:
    preview_only[role] = the newest preview (one card: discover). SHORT_FIXES F1: ranked[role] = the ids of the tier a role may run on, newest first
    (the preview policy as for the pick) - the ids revive walks after a 'not found'."""
    from whatifs.tts_gemini import pick_tts
    current = current or {}; roles, new, only, ranked, tiers, av = {}, {}, {}, {}, {"gem_pro": [], "gem_flash": [], "gem_image": []}, {}
    def _only(role, pick, ids):
        p = next((i for i in ids if not preview_ok(i)), None)
        ver = img_key if role == "gem_image" else gem_ver                                     # PR11 G2: a family picture model is newer than every flash image id
        if p and role not in allowed and (pick is None or (pick == current.get(role) and ver(p) > ver(pick))): only[role] = p
    for m in models:
        if "generateContent" not in m.get("supportedGenerationMethods", []): continue
        mid = str(m.get("name", "")).split("/")[-1]; base = m.get("baseModelId") or mid
        if is_image(mid): tiers["gem_image"].append((base, mid)); continue
        if any(b in base or b in mid for b in GEM_BAD):
            if not any(b in base or b in mid for b in AV_KNOWN): av.setdefault(base, []).append(mid)      # desk 22 Dec (C3): a picture or voice model of a family nobody knows (_offer_av)
            continue
        role = "gem_pro" if "pro" in base else "gem_flash" if "flash" in base else tier_alias(base)      # PR11 G3b: GEM_TIER_ALIASES (empty = None, as before)
        if role: tiers[role].append((base, mid))
        else: new.setdefault(base, []).append(mid)
    for role, c in tiers.items():
        ids = [mid for _b, mid in sorted(c, key=lambda bm: (img_key(bm[0]) if role == "gem_image" else gem_ver(bm[0]), bm[1]), reverse=True)]
        final = [i for i in ids if preview_ok(i)]
        pick = ids[0] if ids and role in allowed else final[0] if final else None
        ranked[role] = list(ids if role in allowed else final)
        if pick: roles[role] = pick
        _only(role, pick, ids)
    names = [str(m.get("name", "")).split("/")[-1] for m in models]
    pick = pick_tts(names, allow_preview="gem_tts" in allowed)
    if pick: roles["gem_tts"] = pick
    _only("gem_tts", pick, sorted((n for n in names if "tts" in n and "lite" not in n), key=gem_ver, reverse=True))
    av = {b: ms for b, ms in av.items() if roles.get("gem_tts") not in ms}
    return {"roles": roles, "new": new, "preview_only": only, "ranked": ranked, **({"av": av} if av else {})}

def _current():
    try: return {r["role"]: r["model"] for r in store().rows("Models") if r.get("model")}
    except Exception: return {}

def _preview_card(role, mid, cur):
    key = f"drift|preview|{role}|{mid}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None      # ONE card per role and preview, answered or not
    return NT.send("model_preview_only", f"Only a preview model is newer for {role}: {mid}. A preview can change or vanish without notice, so {role} "
                   f"keeps {cur or 'its model'} until the final model is listed. 'Use the preview' lets {role} run on preview models from the next "
                   "model check.", buttons=(("Use the preview", f"PREVIEW {role}"), ("Wait", "WAIT")), default="the final model is waited for",
                   expires_h=168, dedupe_key=key)

def _use_preview(row, choice):
    """His 'Use the preview' on a model_preview_only card: the role joins PREVIEW_ALLOWED_ROLES (his word); 'Wait' changes nothing."""
    if "PREVIEW" not in str(choice).upper(): return "the final model is waited for"
    role = str(row.get("dedupe_key") or "").split("|")[2]
    set_setting("PREVIEW_ALLOWED_ROLES", ",".join(dict.fromkeys(allowed_roles() + (role,))))
    return f"{role} may run on a preview model from the next model check"

def register():
    """The answer handler of the drift book's cards (notify._ensure_handlers)."""
    NT.register("model_preview_only", on_answer=_use_preview)
    NT.register("text_model_switch", on_answer=_go_back)
    NT.register("api_drift", on_answer=_build_move)

def discover(dead=(), get=None):
    """Steps 4-6 for models.discover_models: both lists read to the last page, roles from the providers' own fields. Returns {"chosen": role ->
    id in today's shape (a role missing = keep its old row), "claude", "gemini", "dead"}. A list that cannot be read chooses nothing for its
    roles and marks its book row (G1 Claude, G1b Gemini) blind; dead = the roles whose model answered 'not found' (models._refresh_models)."""
    from whatifs.models import CLAUDE_FAMILIES
    get = get or _get; cur = _current(); found = {"chosen": {}, "claude": {}, "gemini": {}}
    try:
        data = list_claude(get); found["born"] = {m.get("id"): str(m.get("created_at") or "") for m in data}
        found["claude"] = claude_roles(data, CLAUDE_FAMILIES, cur); found["chosen"].update(found["claude"]["roles"]); keep_caps(found["claude"].get("caps"))
        mark("G1", "ok", f"{len(found['claude']['roles'])} roles read")
    except Exception as e:
        log(f"Anthropic model list failed: {scrub(e)}", "WARN"); mark("G1", "blind", scrub(e)[:160])
    try:
        ms = list_gemini(get); found["gemini"] = gemini_roles(ms, allowed_roles(), cur); found["chosen"].update(found["gemini"]["roles"])
        names = {str(m.get("name", "")).split("/")[-1] for m in ms}; found["unlisted"] = [r for r in PROOFS if names and cur.get(r) and cur[r] not in names and proofs_on(r)]      # desk 22 Dec (models)
        mark("G1b", "ok", f"{len(found['gemini']['roles'])} roles read")
    except Exception as e:
        log(f"Gemini model list failed: {scrub(e)}", "WARN"); mark("G1b", "blind", scrub(e)[:160])
    for role, mid in (found["gemini"].get("preview_only") or {}).items(): _preview_card(role, mid, cur.get(role))
    try:                                                              # PATCH1 C4 (SG-MED8): a new model line on a provider's list is written down once; nothing is switched, nobody is asked
        for provider, key in (("anthropic", "claude"), ("google", "gemini")):
            for line, ms in sorted({**((found.get(key) or {}).get("new") or {}), **((found.get(key) or {}).get("av") or {})}.items()): _new_line(provider, line, ms)
    except Exception as e: log(f"drift: a new model line was not written down: {scrub(e)[:120]}", "WARN")
    found["dead"] = {**(found["claude"].get("dead") or {}), **{r: cur.get(r) for r in tuple(dead) + tuple(found.get("unlisted") or ()) if r}}
    for maker, key in (("google", "gemini"), ("anthropic", "claude")):      # desk 22 Dec (models): priced on the maker's own page and offered to the roles; one maker's fault never stops the other's
        try: _offer(found, cur, maker, key)
        except Exception as e: log(f"drift: the models of {maker} were not offered to a role: {type(e).__name__}: {scrub(e)[:160]}", "WARN")
    try: _offer_av(found, cur)
    except Exception as e: log(f"drift: the picture and voice models of an unknown family were not offered: {type(e).__name__}: {scrub(e)[:160]}", "WARN")
    _note_retired(found["dead"]); _expiry((found["claude"] or {}).get("retiring") or {}, cur)
    return found

NEW_LINE = "new line"          # PATCH1 C4: the role (and, with "_", the kind) of a Model_Changes row that records the first day a model line was listed - never a switch

def _new_line(provider, line, ms):
    """PATCH1 C4 (SG-MED8): ONE Model_Changes row per new model line of a provider's list (claude_roles / gemini_roles `new`): role "new line", to
    "<provider>:<line>", the first five ids in its why. Its kind "new_line" is not in SWITCH_KINDS, so no reader of switches counts it. A line already
    written down is not written again. Returns True when a row was written."""
    ids = [str(m.get("id") if isinstance(m, dict) else m) for m in (ms or [])][:5]      # a Claude entry is its list object, a Gemini entry is the id
    to = f"{provider}:{line}"
    if any(r.get("role") == NEW_LINE and r.get("to") == to for r in store().rows("Model_Changes")): return False
    log_change(NEW_LINE, "", to, "new_line", f"found on the provider's list for the first time; a text model is offered to the role its price fits, a picture or voice model gets one card - {', '.join(ids)}"[:300])
    log(f"drift: a new model line is listed ({to}: {', '.join(ids)}) - written down; a text model is priced and offered to the role its price fits", "WARN")
    return True

# ---------------- desk 22 Dec 2026 (models): a new line of a known maker is a CANDIDATE of the role its PRICE fits. A maker names its family as it likes
# ("pro" and "flash" are one family's words); what it costs beside the models in use says which work it is for.
TIER_ORDER = {"google": ("gem_flash", "gem_pro"), "anthropic": ("haiku", "sonnet", "opus", "fable")}      # each maker's text roles, the small one first
NOT_TEXT = ("robotics", "transcri", "translate", "omni", "decision", "computer", "research", "agent", "music", "video", "code")      # beside GEM_BAD: lines priced like a text model that are none of ours

def price_roles(out, use, order):
    """Pure, THE RULE: a model is a candidate of a role when its output price lies between the models in use of the role below and of the role above it
    (the lowest role has no floor, the highest no ceiling). So a price between two roles is offered to both, and one above the strong role to that alone.
    Output, not input: the makers' tiers and our bill both follow it. use = {role: USD a million out of its model in use, today}."""
    have = [r for r in order if use.get(r)]; got = []
    for i, r in enumerate(have):
        low = min(use[have[i - 1]], use[r]) if i else 0.0; high = max(use[r], use[have[i + 1]]) if i + 1 < len(have) else float("inf")
        if low <= out <= high: got.append(r)
    return got

def _first_seen():
    """{model line: the day it was first listed} - the "new line" rows of tab Model_Changes (_new_line)."""
    return {str(r.get("to") or "").split(":", 1)[-1]: str(r.get("ts") or "") for r in reversed(store().rows("Model_Changes")) if r.get("role") == NEW_LINE}

def _day_of(line, seen): return seen.get(line) or next((d for k, d in seen.items() if k and line.startswith(k + "-")), "")

def dearer(role, cur, cand):
    """The candidate costs more than TEXT_MAX_PRICE_RATIO x the model in use at the prices of the day (either number, USD a million in or out)."""
    a, b, k = _usd_m(role, cur), _usd_m(role, cand), S("TEXT_MAX_PRICE_RATIO", float) + 1e-9; return b[0] > a[0] * k or b[1] > a[1] * k

def candidates(role, cur, named, lines, born=None, dead=False):
    """The ids a role may be offered now, best first. named = the ids of the role's own family (ranked), lines = {id: line} of the new lines whose price
    fits the role (_offer). Out: rejected, answered 'not found', void twice, left by this role before (it never returns to an older model by itself), or no
    newer than the model in use (the version or the maker's date of a named id, the first-seen day of a line). A dearer one only while the month's plan
    carries it. Order: not dearer first, the family's own ids, then the line seen last, the cheaper. During its trial days a role is offered nothing.
    dead = the model in use is no longer served: any priced id will do, the best first."""
    st = _tstate().get(role) or {}; t = _when(st.get("since")); rows = [r for r in store().rows("Model_Changes") if r.get("role") == role]
    if not dead and st.get("state") == "probation" and t and now_utc() - t < dt.timedelta(days=S("TEXT_PROBATION_DAYS", float)): return []
    left = {str(r.get("from")) for r in rows if r.get("kind") in SWITCH_KINDS and r.get("from")} - {cur}
    past = {m: _tests_of(role, cur, m) for m in dict.fromkeys(list(named) + list(lines))}      # what a test already said is never asked, nor paid for, twice
    no = {cur} | set(st.get("rejected") or ()) | set(st.get("not_found") or ()) | {m for m, t_ in past.items() if sum(canary_verdict(x) == "VOID" for x in t_) >= 2}
    ver = (lambda m: (born or {}).get(m) or "") if born is not None else gem_ver; top = max(ver(m) for m in left | {cur}); seen = _first_seen(); now_day = _day_of(cur, seen)
    own = [m for m in named if m not in no and (dead or (m not in left and ver(m) > top))]
    new = sorted((m for m in lines if m not in no and m not in own and (dead or (m not in left and (not now_day or _day_of(lines[m], seen) > now_day or dearer(role, cur, m))))),
                 key=lambda m: _usd_m(role, m)[1])
    new.sort(key=lambda m: (_day_of(lines[m], seen), gem_ver(m)), reverse=True); out = own + new
    if dead: return sorted(out, key=lambda m: (not price_known(m), dearer(role, cur, m)))
    dear = [m for m in out if price_known(m) and dearer(role, cur, m)]
    return [m for m in out if m not in dear] + [m for m in dear if (not past[m] or better(past[m][-1])) and plan_holds(role, cur, m)]      # tested and only as good: it waits for the day it costs no more

def _offer(found, cur, maker, key):
    """discover's last step: every text id a list shows that a role could run on gets its price from its maker's own page (free), and each text role is offered
    the best of its candidates (found["chosen"], found[...]["ranked"]); discover_models hands it to propose - price, shadow test, trial days. A line whose
    price cannot be read is offered to nobody and looked at again at the next look."""
    got = found.get(key) or {}; order = [r for r in TIER_ORDER[maker] if cur.get(r)]
    if "roles" not in got or not order: return
    lines = {}
    for line, ms in (got.get("new") or {}).items():
        ids = [m for m in (str(x.get("id") if isinstance(x, dict) else x) for x in ms) if preview_ok(m) and preview_ok(line)]
        if ids and (maker == "anthropic" or (line.startswith("gem" + "ini-") and not any(w in line for w in NOT_TEXT))):
            m = line if line in ids else ids[0]
            if maker == "anthropic" or kind_of(m, _page(maker)) in ("text", None): lines[m] = line      # desk 22 Dec (C3): a picture or voice model is priced like a text model beside it
    ranked = got.setdefault("ranked", {})
    for m in dict.fromkeys([cur[r] for r in order] + [i for r in order for i in (ranked.get(r) or [])[:1]] + list(lines)):
        if not free_price(m, maker) and m in lines: log(f"drift: no price of {m} could be read on its maker's page - it is looked at again at the next look", "WARN")
    use = {r: _usd_m(r, cur[r])[1] for r in order}
    for r in order:
        fit = {m: ln for m, ln in lines.items() if price_known(m) and "out" in _row_of(m) and r in price_roles(_row_of(m)["out"], use, order)}
        dead = r in (found.get("dead") or {}) or not_found(r, cur[r]); best = candidates(r, cur[r], ranked.get(r) or [], fit, found.get("born") if maker == "anthropic" else None, dead)
        ranked[r] = best + [m for m in ranked.get(r) or [] if m not in best]
        if best: found["chosen"][r] = best[0]
        elif not dead: found["chosen"][r] = cur[r]

AV_KINDS = {"gem_image": "picture", "gem_tts": "voice"}      # role -> what its model answers with (kind_of)

def _offer_av(found, cur):
    """Desk, 22 Dec 2026 (C3): a picture or voice model of a family nobody knows is offered to the role of its KIND, as its maker's own page says beside its price (free), the cheapest
    first, by the road every newer one takes (propose -> mechanical_only): its test, then ONE card, and nothing changes without his tap; a model in use that is gone is
    followed only by one that passed. One at a time: the family's own newer model goes first, none while a card of the role is open (his tap names the role alone), none twice."""
    got = found.get("gemini") or {}
    if "roles" not in got: return
    st = store(); changes = st.rows("Model_Changes"); mids = [m for ms in {**(got.get("new") or {}), **(got.get("av") or {})}.values() for m in ms if preview_ok(m)]
    for role, kind in AV_KINDS.items():
        now_, own, s = cur.get(role), found["chosen"].get(role), _tstate().get(role) or {}
        if not now_: continue
        must = role in (found.get("dead") or {}) or bool(s.get("rediscover")) or _ending(role, now_); no = set(s.get("rejected") or ()) | {now_}
        tried = {str(r.get("to")) for r in changes if r.get("role") == role and r.get("kind") == "candidate"}
        if own and own not in no and (must or own not in tried): continue
        if own and own in tried and not must: found["chosen"][role] = now_               # offered before: an unknown one tested since does not bring it back for a second test
        if not must and any(r.get("status") == "OPEN" and str(r.get("dedupe_key") or "").startswith(f"drift|avnew|{role}|") for r in st.rows("Owner_Actions")): continue
        fit = [m for m in mids if m not in no and (must or m not in tried) and kind_of(m, _page("google")) == kind and free_price(m, "google")]
        if fit: found["chosen"][role] = min(fit, key=lambda m: (_row_of(m).get("usd") or _row_of(m).get("out") or 0, m))

def _note_retired(dead):
    """roll_back's rule (step 14): a role whose `prev` the last list showed as retired is never sent back to it (TEXT_MODEL_STATE[role]["prev_retired"])."""
    gone = {m for m in (dead or {}).values() if m}; allst = _tstate(); hit = False
    for role, s in allst.items():
        if isinstance(s, dict) and s.get("prev") and s.get("prev") in gone: allst[role] = {**s, "prev_retired": True}; hit = True
    if hit: set_setting("TEXT_MODEL_STATE", json.dumps(allst, sort_keys=True))

def _expiry(retiring, cur):
    """Step 13: retiring[role] (step 5) writes / updates the Expiry_Calendar row of the role's model, so caretaker.expiry_check cards it at 14 and 3 days."""
    st = store(); have = {r.get("item"): r for r in st.rows("Expiry_Calendar")}
    for role, when in sorted((retiring or {}).items()):
        if not when: continue
        item, day = f"Text model {role} ({cur.get(role) or '?'}) is retired by its maker", str(when)[:10]
        if item not in have: st.append("Expiry_Calendar", [{"item": item, "expires": day, "renew": "DRIFT prices and tests a newer model", "reminded": ""}])
        elif have[item].get("expires") != day: st.update("Expiry_Calendar", "item", item, {"expires": day})

def _tstate():
    """The cell TEXT_MODEL_STATE: {role: {"state", "cand", "cur", "since", "rejected", ...}}; an unreadable cell is an empty state."""
    try: st = json.loads(S("TEXT_MODEL_STATE") or "{}")
    except ValueError: st = {}
    return st if isinstance(st, dict) else {}

def log_change(role, frm, to, kind, why, detail="", limit=300, inr=""):
    """One row of tab Model_Changes (v12 DRIFT: + kind, detail at the end): candidate, canary, canary_wait, switch, rollback, api - countable per
    month. `limit` = the detail's room (a canary row keeps its whole JSON: its verdict is recomputed from it)."""
    store().append("Model_Changes", [{"ts": iso(), "role": role, "from": frm, "to": to, "why": str(why)[:300], "kind": kind, "detail": str(detail)[:int(limit)], "inr": inr}])

# ---------------- K2 (desk, 22 Dec 2026): a model a PAID PROOF stands on. The film judge is proven on gem_pro's model and the stills look on gem_flash's: their
# versions hash the model's id, so any move of it closes the door to every new Short and video until a new proof is run and paid for.
PROOFS = {"gem_pro": ("film_judge", "the film judge", "door"), "gem_flash": ("stills_look", "the look at a Short's pictures", "stills"),
          "board_g": ("topic_gate", "the topic gate", "topic")}      # desk 22 Dec (A2): the topic gate's own role - it is asked by gem_pro's model; it stops nothing and holds no model in place (advice only while it is not proven), reproof proves it again. role -> the proof, its plain name, the mode of calibrate.yml that makes it

def proofs_on(role):
    """K2: the paid proofs that stand on the role's PRESENT model: [{"proof", "version"}]; [] = none, and the role moves as ever."""
    if role not in PROOFS: return []
    from whatifs import publicdoor as DOOR, filmjudge as FJ, stillsproof as SPF
    if role == "gem_flash": return [{"proof": "stills_look", "version": SPF.version()}] if DOOR.stills_proven()[0] else []
    if role == "board_g":
        from whatifs import topicgate as TG
        return [{"proof": "topic_gate", "version": TG.version()}] if TG.in_force() else []
    ver, last = DOOR._judge_version(), {}
    for r in store().rows("Feature_Ledger"):
        if r.get("stage") == DOOR.STAGE and r.get("feature") == DOOR.CALIBRATED: last[str(r.get("episode_id") or "")] = r      # the newest row of each form
    good = [r for r in last.values() if ver and str(DOOR._ev(r).get("version") or "") == ver
            and (str(r.get("status") or "").strip().lower() == "pass" or FJ.door_minus_design(DOOR._ev(r)))]                # as publicdoor.judge_ready reads it
    return [{"proof": "film_judge", "version": ver}] if good else []

def _proof_inr(role):
    from whatifs import filmjudge as FJ
    return FJ.CALIB_MOST_INR if role in ("gem_pro", "board_g") else S("STILLS_PROOF_MOST_INR", float)      # the topic gate asks the door for the proving runs' one bound (JOB 34 Z7)

def hold(role, to, why, newer=False):
    """K2: True = a paid proof stands on the role's present model, so an AUTOMATIC move of it is not made (his own 'Go back' is never held). One
    Model_Changes row (kind "held") and one line to him for each model in use, never again. newer = `to` is a newer model: not held while it may be
    proven beside the one in use (reproof.may_upgrade); it then moves only with its own proof (decide)."""
    if not proofs_on(role): return False
    if newer:
        from whatifs import reproof as RP
        if RP.may_upgrade(role, to)[0]: return False
    mid = _current().get(role) or ""; key = f"drift|held|{role}|{mid}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return True
    log_change(role, mid, to, "held", why)
    NT.send("text_model_new", f"{PROOFS[role][1][:1].upper()}{PROOFS[role][1][1:]} stays on {mid}: {why}. It is proven on this model; on any other one no Short or video "
            f"could be made until a new proof is paid for (at most Rs {_proof_inr(role):.0f}). It is changed only when a newer one has passed the same proof beside it, or when its maker stops serving {mid}. Nothing for you to do.",
            default=f"it stays on {mid}", dedupe_key=key)
    return True

def still_served(role, mid):
    """K2: asked ONCE before a proven model is given up for a 'not found' - one stray 404 is no death: True when it answers now, or fails with anything
    but a 'not found' (the provider's weather says nothing about the model)."""
    from whatifs.steward import DEAD_SIGNS
    ok, why = _answers(role, mid)
    return ok or not any(s in " " + str(why).lower() for s in DEAD_SIGNS)

def _fell(role, old, new, proofs):
    """K2: after a move that had to be made (or his own tap): one Model_Changes row (kind "proof_fell") for each proof that stood on the old model - what
    a later job that starts the new proof by itself will read - and the plain words his one card carries. "" = no proof fell."""
    if not proofs or old == new or proofs_on(role): return ""                  # desk 22 Dec (models): the new one brought its own proof (reproof.carry)
    from whatifs import reproof as RP
    _put(role, reproof=iso(), lost=old)
    for p in proofs: log_change(role, old, new, "proof_fell", f"the proof of {PROOFS[role][1]} was made on {old}; on {new} it must be made again", json.dumps(p, sort_keys=True))
    return (f" What it means: {PROOFS[role][1]} was proven on {old}, so no Short or video is made until it is proven on {new}. "
            + (f"The pipeline starts that proof by itself (at most Rs {_proof_inr(role):.0f}, inside the month's money). Nothing for you to do." if RP.on() else
               f"That is one run of 'Calibrate the film judge' on GitHub (Actions; form D, mode {PROOFS[role][2]}), at most Rs {_proof_inr(role):.0f}; the pipeline does not start it by itself (cell PROOF_SELF_ON)."))

def propose(role, old, new, found=None):
    """A newer model for a role is a CANDIDATE, never a switch (step 7): TEXT_MODEL_STATE[role] starts its walk price -> canary -> probation ->
    settled; one Model_Changes row (kind "candidate") and one text_model_new card. False = nothing new (the same candidate, or a rejected one).
    THE EMERGENCY (step 14): the role's CURRENT model answered 'not found' (found["dead"], from models.ask's 404): a candidate WITH a known price
    is switched at once ON PROBATION ("switched", _emergency); without one the chain's backup carries on and step 9's price card goes out at
    tier "now" (None).
    STEP 16: a voice or picture role takes its MECHANICAL test first (mechanical_only) - also when its model is dead."""
    if role in ("gem_tts", "gem_image"): return mechanical_only(role, old, new, found)
    allst = _tstate(); st = allst.get(role) or {}
    dead, cand = role in ((found or {}).get("dead") or {}) and new not in (st.get("rejected") or ()), new
    if dead: price_known(cand) or price_missing(role, cand, tier="now")         # step 14: one card per id; models.ask's chain carries on (note_degraded)
    if dead and not price_known(cand): return None
    if dead: return _emergency(role, old, cand)
    if (st.get("cand") == new and st.get("state") != "as_good") or new in st.get("rejected", ()) or st.get("state") == "proof": return False      # desk 22 Dec (models): "proof" = one candidate waits for its paid proof, the next one after it
    allst[role] = {**st, "state": "price", "cand": new, "cur": old, "since": iso()}
    set_setting("TEXT_MODEL_STATE", json.dumps(allst, sort_keys=True))
    caps = ((found or {}).get("claude") or {}).get("caps", {}).get(new)
    log_change(role, old, new, "candidate", f"a newer model is listed for {role}; it is priced and tested before any switch", json.dumps(caps)[:300] if caps else "")
    if hold(role, new, f"a newer model is listed ({new})", newer=True): return True      # K2: no promise of a test that will not be made
    if any(r.get("dedupe_key") == f"drift|cand|{role}|{new}" for r in store().rows("Owner_Actions")): return True      # told once: a model that waited for its price is no news
    NT.send("text_model_new", f"A newer model is listed for {role}: {new} (in use: {old}). Nothing is switched: it is priced and tested in the "
            "shadow first, and you get a card before it ever answers for a video.", default="the model in use stays until the new one passes its test",
            dedupe_key=f"drift|cand|{role}|{new}")
    return True

def _emergency(role, old, cand):
    """Step 14, THE EMERGENCY (models.ask's 404 -> _refresh_models -> discover_models(dead=(role,)) -> propose): the role's CURRENT model answers
    'not found', production is failing - a candidate WITH a known price answers at once ON PROBATION (switch_text; the canary runs as its closing
    look). Returns "switched": discover_models then keeps the new id in tab Models."""
    _put(role, cand=cand, cur=old)
    log_change(role, old, cand, "candidate", f"{old} answers 'not found'; {cand} has a known price, so it answers at once, on probation")
    switch_text(role, cand, f"{old} answers 'not found', so {cand} (its price is known) answers at once; its shadow test runs as the closing look")
    return "switched"

# ---------------- SHORT_FIXES F1 (first real Short, 6 Dec 2026): a text model its maker LISTS but no longer SERVES ("no longer available to new users")
TEXT_ROLES = ("opus", "sonnet", "haiku", "fable", "gem_pro", "gem_flash")      # every text model cell of tab Models (gem_tts / gem_image take mechanical_only)
TIER_WORD = {"gem_pro": "Pro", "gem_flash": "Flash"}
GONE_WHO = {"gem_pro": ("The judge that checks your videos", "Its backup model still checks the scripts, and the code's own checks on every video run as before."),
            "gem_flash": ("The quick Google model (Flash) that reads and checks smaller things", "That work still goes on."),
            "opus": ("The model that writes your scripts (Claude Opus)", "Scripts are still written."),
            "fable": ("The script writer (Claude Fable)", "Scripts are still written."),
            "sonnet": ("The model that edits your scripts (Claude Sonnet)", "That work still goes on."),
            "haiku": ("The small helper model (Claude Haiku)", "That work still goes on.")}
GONE_FLOOR = ("The first-minute viewer check needs this judge: until it is back each long video comes to you to watch first, and if you do nothing "
              "it goes public on its slot.")      # finish-7dec 4: the floor's Gemini viewer (chain board_g) is gem_pro alone - void floor = episode.py's floor_eye card
_REVIVED = {}             # (role, failed id) -> the id that answered, or "" (none did): the canary walk runs once per job, a later 404 of the same id only tells
_PROBING = [False]        # True during revive's one-token call: price_missing sends no card for it (its cost row is still written, at the dearest price)

def _answers(role, mid):
    """F1 (a): ONE direct call with one token of answer room, `mid` forced (as run_mechanical: no chain, no repair, no retry) - (True, "") when the
    provider served it (a reply cut at the one token is served), else (False, why). Its cost row carries the role drift_canary (forced)."""
    from whatifs import models as M
    _PROBING[0] = True
    try:
        with forced(role, mid):
            if role in M.CLAUDE_FAMILIES: M._claude(role, "Answer with one word.", "Say OK.", 1, 0.0, False, "drift", "", task="drift_canary", think=0)
            else: M._gemini(role, "Answer with one word.", "Say OK.", 1, 0.0, False, False, episode="drift", think=0)
        return True, ""
    except M.Truncated: return True, "cut at its one token: it answered"
    except Exception as e: return False, f"{type(e).__name__}: {scrub(e)}"[:200]
    finally: _PROBING[0] = False

def revive(role, failed, found=None, probe=None, now=None):
    """F1 (a), from models.discover_models after a 'not found' (models.ask -> _refresh_models) when the list gave the role no PRICED newer id: the ids of
    the role's own tier (found[...]["ranked"], newest first; pro stays pro) are asked ONE one-token call each, never the id that failed nor a rejected
    one; the first that answers is switched at once ON PROBATION (switch_text: tab Models, Model_Changes, his card) and returned - discover_models
    writes it like any refresh. None answers: (c) gone() tells him once a day, the chain's backup carries on as before, and None is returned.
    The walk runs once per (role, failed id) in a job."""
    if role not in TEXT_ROLES or not failed: return None
    if (role, failed) in _REVIVED:
        if not _REVIVED[(role, failed)]: gone(role, failed, now)
        return _REVIVED[(role, failed)] or None
    key = "gemini" if role.startswith("gem_") else "claude"
    ranked = ((((found or {}).get(key) or {}).get("ranked") or {}).get(role)) or []
    skip = set((_tstate().get(role) or {}).get("rejected") or ()) | set((_tstate().get(role) or {}).get("not_found") or ()) | {failed}      # JOB 2B N3: never an id that answered 'not found'
    for mid in [m for m in ranked if m not in skip]:
        ok, why = (probe or _answers)(role, mid)
        if not ok: log(f"drift: {mid} does not answer for {role} either ({str(why)[:160]})", "WARN"); continue
        _REVIVED[(role, failed)] = mid
        tier = TIER_WORD.get(role, role.capitalize())
        price = ("" if price_known(mid) else f"; its price is not in the price table, so every reply is costed at the {'higher of the ' + tier + ' prices known' if key == 'gemini' else 'dearest price known'}, never less")
        log_change(role, failed, mid, "candidate", f"{failed} answers 'not found'; {mid} answered a one-token call, so it answers at once, on probation")
        _put(role, revived=mid, gone="", gone_since="")
        switch_text(role, mid, f"its maker no longer serves {failed}, so {mid}, the newest {tier} model that answered a one-token call, answers at once{price}")
        log(f"drift: {role} now runs on {mid} ({failed} answers 'not found'){price}", "WARN")
        return mid
    _REVIVED[(role, failed)] = ""
    gone(role, failed, now)
    return None

def not_found(role, mid):
    """JOB 2B N3 (LIVE_AUDIT C9, run 47875228775): did `mid` answer 'not found' for the role? Remembered by mark_not_found; the refresh never picks it again."""
    return bool(mid) and str(mid) in ((_tstate().get(role) or {}).get("not_found") or ())

def mark_not_found(role, mid):
    """JOB 2B N3: `mid` answered 'not found' for the role (models.discover_models, after the 404 of a call) - written once into TEXT_MODEL_STATE."""
    have = (_tstate().get(role) or {}).get("not_found") or []
    if mid and str(mid) not in have: _put(role, not_found=sorted(set(have) | {str(mid)}))

def gone(role, failed, now=None):
    """F1 (c): no id of the role's tier answered - the backup model carries on as before and he is told ONCE a day (the drift alarms' road, alarm_kind:
    a row of tier "now" - mail, WhatsApp, the dashboard; one key a day for the role). `gone_since` = when it was first told, kept until an id answers."""
    from whatifs.notify import IST
    now = now or now_utc(); st = _tstate().get(role) or {}
    since = _when(st.get("gone_since")) if st.get("gone") == failed else None
    if since is None: since = now; _put(role, gone=failed, gone_since=now.isoformat())
    key = f"drift|gone|{role}|{failed}|{now.astimezone(IST):%Y-%m-%d}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None
    who, still = GONE_WHO.get(role, (f"The model {role}", "That work still goes on."))
    asks = False                                                             # JOB 2B N2 (LIVE_AUDIT G6, run 47729475097): does the card ask anything of him?
    if role == "gem_pro":                                                    # finish-7dec 4: what he gets while the judged floor cannot run
        from whatifs.org import floor as FLOOR
        if FLOOR.on(): still += " " + GONE_FLOOR; asks = True               # each long video comes to him to watch: told at once
    maker = "Google" if role.startswith("gem_") else "Anthropic"
    return NT.send("model_dead", f"{who} is running on its backup model since {NT.his_time(since)}: {maker} no longer serves {failed}. "      # TOOLS PART B W7: his India clock words
                   f"{still} Nothing to do; the pipeline looks for the replacement at every run.", tier="now" if asks or not S("OWNER_ACT_ONLY_ON", bool) else "week",      # the backup carries it: on his list, no ping
                   default="the backup model answers; the replacement is looked for at every run", expires_h=24, dedupe_key=key)

def tier_high(pro, cells):
    """F1 (b): (USD a million in, out) of a Gemini text id with no MODEL_PRICES row - the HIGHER of its tier's known prices: the tier's Settings cells
    (`cells`) and every complete row of MODEL_PRICES whose id is of the same tier (pro / flash by the id; no picture, voice or lite id), by output, then input."""
    rows = [tuple(float(x) for x in cells)]
    for mid, r in _mrows().items():
        m = str(mid).lower()
        if ("pro" in m) != bool(pro) or (not pro and "flash" not in m) or is_image(m) or any(w in m for w in ("tts", "lite", "image")): continue
        try: rows.append((float(r["in"]), float(r["out"])))
        except (TypeError, ValueError, KeyError): continue
    return max(rows, key=lambda io: (io[1], io[0]))


# ---------------- v12 DRIFT S5 (step 16): a voice or picture model - the same road with a MECHANICAL canary only (his ear and eye judge them)
AV_LINE = "This is a short test of a new voice for the channel."       # the ONE fixed sentence each cast voice says through a new TTS model
AV_MIN_SEC = 1.0           # audio of at least one second; its length against the current model's is recorded (cur_sec), never judged
AV_ENDING_DAYS = 14        # an Expiry_Calendar row of the role's model within 14 days switches by itself
AV_ASPECT = (16, 9)        # the start frame is asked 16:9; a picture of another shape is a miss (2 % room)
AV_PROMPT = "Wide staged scene, 16:9. An empty courtroom at dusk, warm light. No character and no face is in the picture."

def _say(mid, voice):
    """One fixed sentence in one voice through tts_gemini.synth with `mid` forced (models.FORCED, read by tts_gemini.tts_model): its seconds."""
    from whatifs import tts_gemini as TG
    with forced("gem_tts", mid): _a, sec = TG.synth([("A", AV_LINE, "")], {"A": voice}, episode="drift")
    return float(sec)

def _draw(mid):
    """One start frame through anim.gemini_image with `mid` forced (models.FORCED, read there): (width, height) of the picture that came back."""
    import tempfile
    from PIL import Image
    from whatifs import anim as AN
    with tempfile.TemporaryDirectory() as d:
        with forced("gem_image", mid): p = AN.gemini_image(AV_PROMPT, [], os.path.join(d, "frame.png"), "drift", "16:9")
        with Image.open(p) as im: return tuple(im.size)

def mech_av(role, mid, cur=None, say=None, draw=None):
    """Step 16, the MECHANICAL canary of a voice or picture model (the Board's text judges cannot hear or see): gem_tts - AV_LINE in each cast
    voice, audio of at least AV_MIN_SEC (the current model's seconds `cur_sec` beside it, recorded, never judged); gem_image - one start frame of
    the asked shape. Rows {kind "mech", only True, task, model, ok, why, sec / size}; an exception is that row's miss. No cast voice = no rows."""
    say, draw = say or _say, draw or _draw; rows = []
    if role == "gem_tts":
        from whatifs import cast as CAST
        for v in sorted({str(r.get("voice") or "").strip() for r in CAST.rows(active_only=False)} - {""}):
            row = {"kind": "mech", "only": True, "task": f"voice {v}", "model": str(mid), "ok": False, "why": "", "sec": 0.0, "cur_sec": None}
            try: row["sec"] = round(float(say(mid, v) or 0), 2)
            except Exception as e: row["why"] = f"{type(e).__name__}: {scrub(e)}"[:200]; row["weather"] = bool(weather(e))
            if not row["why"] and row["sec"] < AV_MIN_SEC: row["why"] = f"audio of {row['sec']:g} s, under {AV_MIN_SEC:g} s" if row["sec"] else "no audio came back"
            if cur:
                try: row["cur_sec"] = round(float(say(cur, v) or 0), 2)
                except Exception: row["cur_sec"] = None
            row["ok"] = not row["why"]; rows.append(row)
        return rows
    row = {"kind": "mech", "only": True, "task": "start frame", "model": str(mid), "ok": False, "why": "", "size": None}
    try:
        w, h = draw(mid); row["size"] = [w, h]
        if not (w and h and abs(w / h - AV_ASPECT[0] / AV_ASPECT[1]) <= 0.02 * AV_ASPECT[0] / AV_ASPECT[1]): row["why"] = f"a picture of {w}x{h} came back, not 16:9"
    except Exception as e: row["why"] = f"{type(e).__name__}: {scrub(e)}"[:200]; row["weather"] = bool(weather(e))
    row["ok"] = not row["why"]; return [row]

def _ending(role, old, now=None):
    """Step 16: the role's model is announced as ending - its Expiry_Calendar row (step 13's _expiry) falls within AV_ENDING_DAYS days."""
    item, today = f"Text model {role} ({old or '?'}) is retired by its maker", (now or now_utc()).date()
    for r in store().rows("Expiry_Calendar"):
        if r.get("item") != item: continue
        try: day = dt.date.fromisoformat(str(r.get("expires") or "")[:10])
        except ValueError: continue
        if (day - today).days <= AV_ENDING_DAYS: return True
    return False

def mechanical_only(role, old, new, found=None, say=None, draw=None):
    """Step 16 (roles gem_tts, gem_image): step 13's road with a MECHANICAL canary only. The switch runs by itself ONLY when the current model is
    dead (found["dead"]: the list no longer shows it, or a 404), re-routed (step 15's TEXT_MODEL_STATE[role]["rediscover"]) or ending within
    AV_ENDING_DAYS (Expiry_Calendar): then switch_text and its "Go back" card - and only with a known price (step 9: rows {"out"} / {"usd"}; else
    its price card at tier "now" and None). While the current model lives, a candidate that passed sends ONE model_new card ("Use the new one" /
    "Keep"; default: the current model stays) and nothing changes without his tap (answer_new). A failed test: a "candidate" row with the
    reason, then reject (the id is never proposed again)."""
    st = _tstate().get(role) or {}
    if new in (st.get("rejected") or ()): return False
    dead = role in ((found or {}).get("dead") or {})
    must = dead or bool(st.get("rediscover")) or _ending(role, old)
    if st.get("cand") == new and not must: return False
    _put(role, state="price", cand=new, cur=old, since=iso())
    rows = mech_av(role, new, cur=None if dead else old, say=say, draw=draw); ok = bool(rows) and all(r.get("ok") is True for r in rows)
    bad = "; ".join(f"{r['task']}: {r['why']}" for r in rows if not r.get("ok")) or "no cast voice to test it with"
    log_change(role, old, new, "candidate", f"{new} passed its mechanical test" if ok else f"{new} failed its mechanical test - {bad}", json.dumps(rows), limit=4000)
    if not rows: return None
    if not ok: return reject(role, new, rows)
    if not free_price(new, "google"): price_missing(role, new, tier="now" if must else "week")
    if must and not price_known(new): return None
    what = "voice" if role == "gem_tts" else "picture"
    if must:
        why = "is no longer listed or answers 'not found'" if dead else ("was answered by another model" if st.get("rediscover") else "ends within 14 days")
        switch_text(role, new, f"{old} {why}; {new} passed its mechanical {what} test"); _put(role, rediscover=False); return "switched"
    NT.send("model_new", f"A newer {what} model is listed for {role}: {new} (in use: {old}). It passed its mechanical test.{_av_price(new)} Nothing changes without "
            "your tap: 'Use the new one' switches it on probation, 'Keep' keeps the current one.", buttons=(("Use the new one", f"USENEW {role}"), ("Keep", f"KEEPNEW {role}")),
            default="the current voice / picture model stays", expires_h=168, dedupe_key=f"drift|avnew|{role}|{new}")      # T-DR-8b: the fix of PATCH_DRIFT-5 (no expiry)
    return True

def _av_price(mid):
    r = _row_of(mid) or {}
    return f" Its maker's price: ${r['usd']:g} a picture." if r.get("usd") else f" Its maker's price: ${r['out']:g} per million audio tokens (25 are a second of speech)." if r.get("out") else ""

def answer_new(row, choice):
    """His tap on a step-16 model_new card (steward._answer, the kind's one handler, hands "USENEW <role>" / "KEEPNEW <role>" here): 'Use the new
    one' switches the role's tested candidate by switch_text (its own "Go back" card) when its price is known; 'Keep' changes nothing."""
    c = str(choice).split(); role = c[1].lower() if len(c) > 1 else ""
    if role in ("eleven_v4", "eleven_turbo"):                      # SAFECHANGE 7: a newer version of the ElevenLabs voice (eleven._newer), the id on the button
        from whatifs import eleven as EL
        if c[0].upper() != "USENEW" or len(c) < 3 or not EL.listed(c[2]): return "the voice in use stays"
        EL.take(role.split("_")[1], c[2], "the owner's tap on 'Use the new one'"); return "switched"
    cand = (_tstate().get(role) or {}).get("cand")
    if c[0].upper() != "USENEW" or role not in ("gem_tts", "gem_image") or not cand: return "the current voice / picture model stays"
    if not free_price(cand, "google"): price_missing(role, cand, tier="now"); return f"the price of {cand} is not known: the current model stays"
    switch_text(role, cand, "the owner's tap on 'Use the new one'"); return "switched"


# ---------------- S3 (v12 DRIFT steps 8-9): prices by model id (sweep G3a, G4, G6, G7)
PRICE_HOSTS = ("platform.claude.com", "ai.google.dev", "aistudio.google.com")      # the providers' own documentation hosts: a found price is kept only from their pages
# (7 Dec 2026: Google's ai.google.dev/gemini-api/docs/pricing answers 301 to aistudio.google.com/docs/pricing, "Gemini Developer API pricing")
TEXT_KEYS = ("in", "out", "read", "w5", "w1h")              # a complete text row: USD per million in / out, the cache shares of the input price
SEARCH_EST = (4000, 500, 2)      # the price finder's one search call: input and output tokens at the Sonnet cells, web searches (about Rs 3)
PRICE_RETRY_DAYS = 28            # PATCH1 C5: a candidate whose found price was not verified (its card sent) is searched again after this many days
_SEARCHED = set()                # PATCH1 R2: the ids whose last find_price call really searched (the call answered); advance stamps price_tried only for these
_NUM = re.compile(r"\d+(?:\.\d+)?")

def _mrows():
    """The cell MODEL_PRICES: {model id: {"in", "out", "read", "w5", "w1h"}} (voice {"out"}, pictures {"usd"}); an unreadable cell is empty."""
    try: rows = json.loads(S("MODEL_PRICES") or "{}")
    except ValueError: rows = {}
    rows = rows if isinstance(rows, dict) else {}
    day = now_utc().date().isoformat()                                   # JOB 2B N3: a row's "then" {"from": day, ...} - the price its page gives from that day on
    return {k: ({**r, **{x: y for x, y in r["then"].items() if x != "from"}} if isinstance(r, dict) and isinstance(r.get("then"), dict)
                and str(r["then"].get("from") or "9999") <= day else r) for k, r in rows.items()}

def _row_of(mid, fam=None):
    """MODEL_PRICES[mid] as numbers (None = no usable row); a text row without the cache shares takes its family's (they are shares of the input price)."""
    r = _mrows().get(str(mid)) if mid else None
    if not isinstance(r, dict): return None
    try: row = {k: float(r[k]) for k in TEXT_KEYS + ("usd",) if r.get(k) not in (None, "")}
    except (TypeError, ValueError): return None
    if not ({"out", "usd"} & set(row)): return None
    if fam and "in" in row:
        from whatifs.models import _family_prices
        row = {**{k: v for k, v in _family_prices(fam).items() if k in ("read", "w5", "w1h")}, **row}
    return row

def price_known(mid):
    """A model id has a KNOWN price: its row stands in MODEL_PRICES (his hand, a build, or a price find_price verified on the provider's own page)."""
    return _row_of(mid) is not None

def _base(role):
    """TEXT_MODEL_STATE[role]["base"]: the model the role ran on (tab Models) when DRIFT first priced it, written ONCE - the family cells were typed for it."""
    allst = _tstate(); st = allst.get(role) or {}
    if st.get("base"): return st["base"]
    cur = _current().get(role)
    if cur:
        allst[role] = {**st, "base": cur}; set_setting("TEXT_MODEL_STATE", json.dumps(allst, sort_keys=True))
    return cur

def price_row(role, mid):
    """Step 8: the price row of the model that answered - its id's row of MODEL_PRICES; else the family cells PRICE_<F>_* ONLY when `mid` is the role's
    base model (the cells were typed for it); else None (models.prices then takes dearest_row). No id at all keeps the family cells, as before."""
    from whatifs.models import CLAUDE_FAMILIES, _family_prices
    fam = role if role in CLAUDE_FAMILIES else None; row = _row_of(mid, fam)
    if row and (not fam or all(k in row for k in TEXT_KEYS)): return row
    if fam and (not mid or mid == _base(role)): return _family_prices(fam)
    return None

def dearest_row(role, mid):
    """Step 8: a reply whose model has no known price is costed at the DEAREST complete row known (the family cells and every complete MODEL_PRICES
    row) - never under-counted, never thrown away - and he gets one card (price_missing)."""
    from whatifs.models import CLAUDE_FAMILIES, _family_prices
    fam = role if role in CLAUDE_FAMILIES else None
    rows = [_family_prices(f) for f in CLAUDE_FAMILIES] + [r for r in (_row_of(m, fam) for m in _mrows()) if r and all(k in r for k in TEXT_KEYS)]
    p = dict(max(rows, key=lambda r: (r["out"], r["in"])))
    price_missing(role, mid, used=p)
    return p

def _carded(mid):
    """True when a text_model_price card for this id was ever sent, answered or not (one card per id; notify.send dedupes only open rows)."""
    key = f"drift|price|{mid}"
    return any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions"))

def price_missing(role, mid, found=None, used=None, tier="week"):
    """Step 9: ONE card text_model_price per model id whose price is not known: it is NOT used and the current model stays; a reply it already gave
    is costed at the dearest row (used). The card always carries the two numbers and the address it was given (or says none was read)."""
    if _carded(mid) or _PROBING[0]: return None
    f = found if isinstance(found, dict) else {}
    seen = (f"the search said ${f.get('in')} in / ${f.get('out')} out per million at {f.get('url') or 'no address'}, and that page does not show it"
            if f else "no price page was read for it")
    paid = (f" A reply it already gave is costed at the dearest price known (${used['in']:g} in / ${used['out']:g} out per million), never less."
            if used else "")
    if mid and (_tstate().get(role) or {}).get("revived") == mid:       # SHORT_FIXES F1: revive switched to it - the model before it is no longer served
        return NT.send("text_model_price", f"The price of {mid} ({role}) is not known: {seen}. It answers all the same: the model before it is no longer "
                       f"served and {mid} answered.{paid.replace('A reply it already gave is', 'Every reply it gives is')}", buttons=(("Discuss", "DISCUSS"),),
                       default="it keeps answering at the dearest price known", expires_h=168, tier=tier, dedupe_key=f"drift|price|{mid}")
    return NT.send("text_model_price", f"The price of {mid} ({role}) is not known: {seen}. So it is NOT used; the current model stays.{paid}",
                   buttons=(("Discuss", "DISCUSS"),), default="the current model stays", expires_h=168, tier=tier, dedupe_key=f"drift|price|{mid}")

def _price_card(role, mid, row):
    """The card of a verified price: the two numbers and the address, and what comes next - a model dearer than the one in use is tested too, and taken only when
    it is better and the month's plan still holds (decide); one that costs no more when it is at least as good."""
    cur = (_tstate().get(role) or {}).get("cur") or _current().get(role); was = _usd_m(role, cur) if cur else (0, 0)
    head = f"The price of {mid} ({role}) was read from the provider's own page: ${row['in']:g} in / ${row['out']:g} out per million ({row['url']})."
    rule = "used only if it is at least as good"
    if cur and was[1] and dearer(role, cur, mid): rule = f"used only when it is better and the month's plan still holds, because its output costs {100 * row['out'] / was[1]:.0f}% of the price of {cur}"
    return NT.send("text_model_price", head + f" It will be tested (at most Rs {S('TEXT_CANARY_CAP_INR', float):.0f}) and {rule}.", default="it is tested", dedupe_key=f"drift|price|{mid}")

def _search_inr():
    """The price finder's one search call in rupees, estimated from the Sonnet cells and SEARCH_EST (about Rs 3)."""
    t_in, t_out, n = SEARCH_EST
    return ((t_in * S("PRICE_SONNET_IN", float) + t_out * S("PRICE_SONNET_OUT", float)) / 1e6 + n * S("ANTH_SEARCH_USD", float)) * S("USD_INR", float)

def _ask_price(mid, role):
    """ONE search call (task drift_price: Cost_Log role drift_price, episode "drift"): {in, out, url, quote} as the provider's own page states it."""
    from whatifs.models import ask, CLAUDE_FAMILIES
    who = "Anthropic" if role in CLAUDE_FAMILIES else "Google"
    return ask("drift_price", "You read one provider's own price page. Answer only from that page, never from memory. JSON only.",
               f"Find the list price of the model id {mid} on {who}'s own pricing documentation page. Answer JSON: "
               '{"in": USD per million input tokens, "out": USD per million output tokens, "url": the address of that page, "quote": that table row as written}.',
               want_json=True, max_tokens=800, temperature=0.0, search=True, episode="drift")

def _lines(page):
    """A page's visible text WITH its lines (a table row stays one line): facts_watch._fetch flattens a page into one line, which near() cannot judge."""
    import html as _html
    t = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", page or "")
    t = re.sub(r"(?i)<br\s*/?>|</(tr|p|li|div|h[1-6]|dt|dd|table|section|article)\s*>", "\n", t)
    t = _html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))
    return "\n".join(s for s in (re.sub(r"[ \t\r\f\v]+", " ", x).strip() for x in t.split("\n")) if s)[:200000]

def _fetch_page(url):
    import requests
    r = requests.get(url, timeout=25, headers={"User-Agent": "RealityEngine-drift/1.0"}); r.raise_for_status()
    return _lines(r.text)

PRICE_PAGES = {"google": "https://ai.google.dev/gemini-api/docs/pricing", "anthropic": "https://platform.claude.com/docs/en/about-claude/pricing"}      # each maker's own list
_PAGES = {}               # maker -> (day, the page's text): one read a day

def _page(maker):
    """The maker's own price page, its lines (free, no key; fake mode reads nothing); "" when it cannot be read - then it is asked again at the next look."""
    day = now_utc().date()
    if core.FAKE: return ""
    if (_PAGES.get(maker) or (None,))[0] != day:
        try: _PAGES[maker] = (day, _fetch_page(PRICE_PAGES[maker]))
        except Exception as e: log(f"the price page of {maker} could not be read: {scrub(e)[:120]}", "WARN"); return ""
    return _PAGES[maker][1]

def _dated(text):
    """(price now, (the day it changes, price then) or None) of one cell of Google's list: "$0.75 through December 31, 2026. $1.50 starting January 1, 2027."
    The first amount is the list price (a second one without a date is the price of a longer prompt); an amount an hour (storage) is no price of a token."""
    now = then = None
    for a, tail in re.findall(r"\$\s?(\d+(?:\.\d+)?)([^$]*)", text):
        if "per hour" in tail or "/min" in tail[:8]: continue
        d = re.search(r"starting\s+([A-Z][a-z]+ \d{1,2}, \d{4})", tail)
        if d and then is None: then = (dt.datetime.strptime(d.group(1), "%B %d, %Y").date().isoformat(), float(a))
        elif not d and now is None: now = float(a)
    return now, then

def _google_cells(mid, page):
    """(what goes in, what comes out, the cache's lines) of a model's own section on Google's list, its Standard table; None = not there, or not priced a million tokens."""
    lines = [x for x in str(page or "").split("\n") if not re.fullmatch(r"\s*</?\w+[^>]*>\s*", x)]; q = re.escape(str(mid))
    at = next((i for i, x in enumerate(lines) if re.search(r"/docs/models/" + q + r"\)|\{#" + q + r"\}", x) or re.fullmatch(r"\W*" + q + r"\W*", x)), None)      # the model's OWN section: its anchor or its own link, never a mention
    if at is None: return None
    sec = lines[at:next((i for i in range(at + 1, len(lines)) if lines[i].startswith("## ")), len(lines))]; low = [x.strip().lower() for x in sec]
    where = lambda *w: next((i for i, x in enumerate(low) if x.startswith(w)), None)
    a, b = where("input price"), where("output price"); c = where("context caching price")
    if a is None or b is None or b < a or not any("per 1m tokens" in x for x in low[:a]): return None
    end = next((i for i in range(b + 1, len(low)) if low[i].startswith(("context caching", "grounding", "used to", "batch", "flex", "priority"))), len(low))
    return "\n".join(sec[a:b]), "\n".join(sec[b:end]), "\n".join(sec[c:c + 5]) if c else ""

def kind_of(mid, page):
    """Pure (desk, 22 Dec 2026, C3): what a Google model ANSWERS with, by the words its maker sets beside its output price: "text", "picture", "voice" (text in, only sound out) or
    "other" (film, live talk, a translator, a transcript); None = the page does not name it. No name list: a maker names its families as it likes."""
    got = _google_cells(mid, page)
    if not got: return None
    tag = lambda t: " ".join(re.findall(r"\(([^)]*)\)", t.lower().split("\n", 1)[-1])); pin, out = tag(got[0]), tag(got[1]); low = got[1].lower()
    if "video" in out: return "other"
    if "image" in out or re.search(r"per (\S+ )?image", low): return "picture"
    if "audio" in out: return "voice" if "text" not in out and "audio" not in pin and "/min" not in low else "other"
    return "other" if "/min" in low else "text"

def _google_price(mid, page):
    got = _google_cells(mid, page); kind = kind_of(mid, page)
    if not got or kind == "other": return None
    if kind == "picture":                                                     # {"usd"} a picture of the size we buy (1K)
        m = re.search(r"\$\s?(\d+(?:\.\d+)?)\s+per (?:1K(?:/\S+)?(?: resolution)? )?image", got[1], re.I); return {"usd": float(m.group(1))} if m else None
    (pin, tin), (pout, tout) = _dated(got[0]), _dated(got[1]); rd, trd = _dated(got[2]) if got[2] else (None, None)
    if kind == "voice": return {"out": pout, **({"then": {"from": tout[0], "out": tout[1]}} if tout else {})} if pout else None
    if not pin or not pout or pin > pout: return None
    row = {"in": pin, "out": pout, **({"read": round(rd / pin, 4)} if rd else {})}; day = (tin or tout or (None,))[0]
    if day:
        i2, o2 = (tin or (0, pin))[1], (tout or (0, pout))[1]; row["then"] = {"from": day, "in": i2, "out": o2, **({"read": round((trd or (0, rd))[1] / i2, 4)} if rd else {})}
    return row

def _claude_price(mid, page):
    lines = str(page or "").split("\n"); q = re.compile(re.escape((id_names(mid) or ["\0"])[0]) + r"(?![-.]?\d)")
    for i, x in enumerate(lines):
        if not q.match(x.strip().lower()): continue
        end = next((j for j in range(i + 1, len(lines)) if lines[j].lower().startswith("claude ")), len(lines))
        n = [float(v) for v in re.findall(r"\$\s?(\d+(?:\.\d+)?)\s*/\s*MTok", "\n".join(lines[i:min(end, i + 12)]))][:5]      # input, output, 5-minute write, 1-hour write, cache read
        if len(n) == 5 and 0 < n[4] < n[0] < n[2] < n[3] and n[0] < n[1]:
            return {"in": n[0], "out": n[1], "w5": round(n[2] / n[0], 4), "w1h": round(n[3] / n[0], 4), "read": round(n[4] / n[0], 4)}
    return None

def page_price(mid, page):
    """Pure: the row of MODEL_PRICES a maker's own price page gives for one text model id, or None (not listed there, not priced a million tokens, or the page
    has another shape). Google: the id's own section, the Standard table's paid prices, a dated step as "then" (_mrows). Claude: the five numbers of its line."""
    return (_claude_price if str(mid).startswith("claude") else _google_price)(mid, page)

def free_price(mid, maker):
    """True when the id has a known price, read now from its maker's own page if it had none (written into MODEL_PRICES with its address). Never a paid call."""
    if price_known(mid): return True
    row = page_price(mid, _page(maker))
    if not row: return False
    rows = _mrows(); rows[str(mid)] = {**row, "url": PRICE_PAGES[maker], "at": iso()}; set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
    log(f"drift: the price of {mid} was read on its maker's own page: " + (f"${row['usd']:g} a picture" if "usd" in row else f"${row['in']:g} in / ${row['out']:g} out a million" if "in" in row else f"${row['out']:g} out a million"))
    return True

def _nums(line, names):
    for n in names: line = line.replace(n, " " * len(n))              # the numbers inside an id are not prices
    return [float(x) for x in _NUM.findall(line.replace(",", ""))]

def id_names(mid):
    """PATCH1 C5 (SG-MED9), pure: the display names a provider's price page may print for a model id - lower case, a trailing date (-YYYYMMDD) cut,
    "-" read as a space and a space between two digits as a point; then the same without a leading "claude ". Only a name of 6+ characters that
    holds a letter and a digit is kept (an id <maker>-opus-5-5-<date> gives "<maker> opus 5.5" and "opus 5.5")."""
    t = re.sub(r"-\d{8}$", "", str(mid or "").strip().lower()).replace("-", " ")
    t = re.sub(r"(?<=\d) (?=\d)", ".", re.sub(r"\s+", " ", t)).strip()
    out = []
    for n in (t, t[len("claude "):] if t.startswith("claude ") else t):
        n = n.strip()
        if len(n) >= 6 and re.search(r"[a-z]", n) and re.search(r"\d", n) and n not in out: out.append(n)
    return out

def near(text, names, a, b, width=200):
    """Step 9: the id or display name and BOTH numbers on ONE line of the page's visible text (one table row). A name on a line without numbers (a
    heading over its prices) may have them inside `width` characters after it; a name whose own line holds other numbers is a row of its own, so a
    neighbour row's numbers never verify it. PATCH1 C5: every further name (a display name) must not run on into another version ("opus 5" never
    verifies on the row of "opus 5.5"). PATCH2 S1: the first name (the id) is found WHOLE - no letter, digit, "_", "." or "-" on either side; only
    its own -YYYYMMDD date may follow (the id "x-opus-5" never verifies on the row of "x-opus-5-5" or "x-opus-5.5", nor "x-flash" on "x-flash-lite")."""
    names = [str(n).lower() for n in names if n]; lines = str(text or "").lower().splitlines()
    def has(nums, x): return any(abs(v - float(x)) < 1e-9 for v in nums)
    def named(line): return any(re.search(r"(?<![\w.-])" + re.escape(n) + r"(?:-\d{8})?(?![\w-]|\.\w)", line) for n in names[:1]) or any(re.search(re.escape(n) + r"(?![-.]?\d)", line) for n in names[1:])
    for i, line in enumerate(lines):
        if not named(line): continue
        nums = _nums(line, names)
        if has(nums, a) and has(nums, b): return True
        if not nums:
            after = _nums(" ".join(lines[i + 1:i + 40])[:width], names)
            if has(after, a) and has(after, b): return True
    return False

def verify_price(mid, found, names=(), fetch=None):
    """Step 9: a found row is KEPT only when its address is an https page on PRICE_HOSTS, that page holds the model's id or display name and both
    numbers (near) and in <= out. A row code cannot check is thrown away (None)."""
    from urllib.parse import urlparse
    try: row = {"in": float(found["in"]), "out": float(found["out"]), "url": str(found.get("url") or ""), "quote": str(found.get("quote") or "")[:200]}
    except (KeyError, TypeError, ValueError, AttributeError): return None
    u = urlparse(row["url"]); host_ok = u.scheme == "https" and (u.hostname or "").lower() in PRICE_HOSTS; text = ""
    if host_ok:
        try: text = (fetch or _fetch_page)(row["url"])
        except Exception as e:
            log(f"price page {row['url']} could not be read: {scrub(e)}", "WARN"); return None
    names = [n for n in (mid,) + tuple(names or ()) if n]
    if not (host_ok and near(text, names, row["in"], row["out"]) and row["in"] <= row["out"]): return None
    return row

def find_price(mid, role=None, names=(), ask=None, fetch=None, again=False):
    """Step 9, THE PRICE RULE (plan 4c): the KNOWN price row of a candidate id, or None - a candidate without one never leaves state "price".
    Known = it stands in MODEL_PRICES, or ONE search call read it from the provider's own page and verify_price kept it (then it is written into
    MODEL_PRICES). One card per id (text_model_price); an id whose found price was not verified is searched again only when `again` (PATCH1 C5:
    advance passes it PRICE_RETRY_DAYS after the last search). The governor's extras allowance is asked first; a search that fails is tried again
    on the next run (no card)."""
    import whatifs.core as C
    from whatifs.models import CLAUDE_FAMILIES
    fam = role if role in CLAUDE_FAMILIES else None
    _SEARCHED.discard(str(mid))                                         # PATCH1 R2: set again below only when this call's search answers
    if price_known(mid) or (role in TEXT_ROLES and free_price(mid, "anthropic" if fam else "google")): return _row_of(mid, fam)      # the maker's own page first: free
    if _carded(mid) and not again: return None
    if C.FAKE and (ask is None or fetch is None): return None          # fake mode never searches the web nor reads a page (fakes.FAKE_DRIFT, step 29)
    from whatifs.governor import extras_allowed
    ok, why = extras_allowed(_search_inr())
    if not ok:
        log(f"the price of {mid} is not searched yet: {why}", "INFO"); return None
    try: found = (ask or _ask_price)(mid, role)
    except Exception as e:
        log(f"the price search for {mid} failed: {scrub(e)}", "WARN"); return None
    _SEARCHED.add(str(mid))                                             # PATCH1 R2: a search was made - a refused or failed one is tried again on the next run
    row = verify_price(mid, found, names, fetch)
    if row is None:
        price_missing(role, mid, found); return None
    rows = _mrows(); rows[str(mid)] = {**row, "at": iso()}; set_setting("MODEL_PRICES", json.dumps(rows, sort_keys=True))
    _price_card(role, mid, row)
    return _row_of(mid, fam)


# ---------------- S4 (v12 DRIFT steps 10-12): the shadow canary (sweep G3b)
GOLDEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "org", "seed", "golden.json")
SWITCH_KINDS = ("", "switch", "rollback")       # the Model_Changes rows that ARE switches (owner_view, steward); candidate / canary / canary_wait rows are not
CANARY_ITEMS = ("drift_canary", "drift_judge", "drift_price")      # the month cap's Cost_Log roles (review 7 (c)); a judge's rows carry its own task's role
JUDGE_MAX = 300                 # a look's answer room: one JSON word
JUDGE_SYS = ("You compare two answers to the same task, written by two different writers. Judge only which answer does the task better: complete, "
             'correct, and in the form the task asks for. Their order means nothing. JSON only: {"better": "A"} or {"better": "B"} or {"better": "SAME"}.')

@contextlib.contextmanager
def forced(role, mid):
    """Step 10: inside this block `role` answers with `mid` (models.FORCED, read by _claude_body and _gemini) and every paid row carries the Cost_Log
    role drift_canary (review 7 (a)); _CALL.task stays the caller's (the golden task's thinking cap). On the way out - an exception too - both tasks
    are restored and the forced id is cleared."""
    from whatifs.models import FORCED, _CUR, _CALL
    if not isinstance(getattr(FORCED, "ids", None), dict): FORCED.ids = {}
    cur, call = getattr(_CUR, "task", ""), getattr(_CALL, "task", "")
    FORCED.ids[role] = str(mid); _CUR.task = "drift_canary"
    try:
        try: yield
        finally: _CUR.task, _CALL.task = cur, call
    finally: FORCED.ids.pop(role, None)

def golden(role):
    """Step 10: the role's frozen tasks (org/seed/golden.json, cut from a fake-mode run, never built at canary time): [{task, system, prompt,
    want_json, keys, search, max_tokens, temperature}] - a WATCHING task (RULINGS_U2h 4) also has "watch": the items it is shown, in order, each "twin"
    or "canary", drawn by code at canary time (_watch_views), never stored; an unreadable file is no task (the canary then cannot pass)."""
    try:
        with open(GOLDEN, encoding="utf-8") as f: g = json.load(f)
    except (OSError, ValueError): return []
    return [{k: (core.channel_text(v) if isinstance(v, str) else v) for k, v in t.items()} for t in ((g.get(role) if isinstance(g, dict) else None) or []) if isinstance(t, dict)]

def _mech_miss(t, txt, lc, mid):
    """What one direct reply misses ("" = nothing): text; JSON that parses WITHOUT haiku_repair; the required keys; a search that returned results
    when the task searches (else the search tool was refused or dropped); the id that answered is the forced id."""
    from whatifs.models import parse_json
    if not str(txt or "").strip(): return "no text"
    if t.get("want_json", True):
        try: res = parse_json(txt)
        except ValueError: return "the reply is not JSON (no repair is tried)"
        miss = [k for k in (t.get("keys") or ()) if not isinstance(res, dict) or k not in res]
        if miss: return "required keys missing: " + ", ".join(miss)
        if t.get("watch") and str((((res.get("pairs") or {}).get("1")) or [""])[0]) != "ABCDEFGH"[list(t["watch"]).index("canary")]: return "it named the frozen twin over the moving film: it did not see the pictures"
    if t.get("search") and not (lc.get("results") or lc.get("citations")): return "the task searches and the search tool returned nothing"
    if base_id(lc.get("model")) != base_id(mid): return f"answered by {lc.get('model') or 'no model'}, not {mid}"
    return ""

def run_mechanical(role, mid, tasks=None):
    """Step 10 (review change 4): each golden task as ONE direct provider call (_claude / _gemini inside forced) - never through ask: no chain, no
    haiku_repair, no retry. Truncated (a cut), Declined, an exception, or any _mech_miss = that task's miss. Seconds are RECORDED, never judged.
    A WATCHING task (RULINGS_U2h 4) is still ONE direct call inside forced (never ask_watch: no chain, no wait, no tight retry), sent its pictures drawn
    by code in a temp folder that is removed in a finally (a drawing that fails is that task's miss with its reason); its row carries "watch": True.
    Rows: {kind "mech", task, model, ok, why, sec, chars, text (, watch)}."""
    from whatifs import models as M
    from whatifs.org import floor as FL
    rows = []
    for t in (golden(role) if tasks is None else tasks):
        task = str(t.get("task") or ""); row = {"kind": "mech", "task": task, "model": str(mid), "ok": False, "why": "", "sec": 0.0, "chars": 0, "text": ""}
        w = bool(t.get("watch")); d = tempfile.mkdtemp(prefix="drift_watch_") if w else ""
        if w: row["watch"] = True
        t0 = time.perf_counter(); txt, lc = "", {}
        try:
            views = _watch_views(t, d) if w else None
            with forced(role, mid):
                M._CALL.task = task
                if role in M.CLAUDE_FAMILIES:
                    txt = M._claude(role, t.get("system", ""), t.get("prompt", ""), int(t.get("max_tokens", 2000)), t.get("temperature", 0.8),
                                    bool(t.get("search")), "drift", M.effort_for(task, M.route(task)[1]), task=task,
                                    **({"content": M._watch_content(views, t.get("prompt", "")), "think": FL.THINK} if w else {}))
                elif w:
                    txt = M._gemini(role, str(t.get("system", "")), t.get("prompt", ""), int(t.get("max_tokens", 2000)), t.get("temperature", 0.8), False, True, episode="drift", parts=M._watch_parts(views, t.get("prompt", "")), think=FL.THINK)
                else:
                    txt = M._gemini(role, str(t.get("system", "")), t.get("prompt", ""), int(t.get("max_tokens", 2000)), t.get("temperature", 0.8),
                                    bool(t.get("search")), bool(t.get("want_json", True)), episode="drift")
                lc = M.last_call()
            row["why"] = _mech_miss(t, txt, lc, mid)
        except Exception as e: row["why"] = f"{type(e).__name__}: {scrub(e)}"[:200]; row["weather"] = bool(weather(e))
        finally:
            if d: shutil.rmtree(d, ignore_errors=True)
        row.update(ok=not row["why"], sec=round(time.perf_counter() - t0, 1), chars=len(str(txt or "")), text=str(txt or ""))
        rows.append(row)
    return rows

def _watch_views(t, d):
    """RULINGS_U2h 4: the items a WATCHING golden task shows, DRAWN BY CODE in folder `d` at canary time - "canary" = floor.stand_in, "twin" = its frozen
    twin (floor.twin): the floor's own offline kit, the same bytes every time - labelled A, B, ... in the entry's order (the frozen twin first: a model
    that does not see names the one shown first, fakes.fake_watch)."""
    from whatifs.org import floor as FL
    c = FL.stand_in(os.path.join(d, "canary.mp4"), "canary"); drawn = {"canary": c, "twin": FL.twin(c, os.path.join(d, "canary_twin"))}
    return [{"label": "ABCDEFGH"[i], "clip": v["clip"], "frames": v["frames"]} for i, v in enumerate(drawn[str(k)] for k in t["watch"])]

def _judge(role):
    from whatifs.models import CLAUDE_FAMILIES
    return "drift_judge_g" if role in CLAUDE_FAMILIES else "drift_judge_c"

def _pick(ask, judge, t, a, b):
    prompt = (f"THE TASK - its instructions:\n{t.get('system', '')}\n\nTHE TASK - its request:\n{t.get('prompt', '')}\n\n"
              f"ANSWER A:\n{a}\n\nANSWER B:\n{b}\n\nWhich answer does the task better? JSON only.")
    try: res = ask(judge, JUDGE_SYS, prompt, want_json=True, max_tokens=JUDGE_MAX, temperature=0.0, episode="drift")
    except Exception as e:
        log(f"a canary look failed: {scrub(e)}", "WARN"); return "?"
    p = str(res.get("better", "") if isinstance(res, dict) else "").strip().upper()
    return p if p in ("A", "B", "SAME") else "?"

def looks(role, cur, cand, ask=None):
    """Step 11: per golden task the current reply and the candidate's as A / B and again as B / A to ONE strong judge of the OTHER family (a Claude
    candidate: task drift_judge_g, chain board_g; a Gemini candidate: drift_judge_c, chain board_c), plus ONE PLANTED look: the current reply cut at
    40% of its length with its closing brace removed (A) against the whole reply (B). cur / cand = run_mechanical's rows.
    Rows: {kind look / planted, task, order, pick, named: cand / cur / same / cut / whole / none}."""
    if ask is None: from whatifs import models as _M; ask = lambda *a, **k: _M.ask(*a, _direct=True, **k)      # RUL-FAB-U3P 2: the canary's judge is asked DIRECT - seven looks in a row inside a 30-minute job never wait on the Batch door (drift_judge_c is OVERHEAD for the money lines only)
    judge = _judge(role); tasks = {t.get("task"): t for t in golden(role)}; by = {r.get("task"): r for r in cand}; rows = []
    for c in cur:
        if c.get("watch"): continue          # RULINGS_U2h 4.4: NO BLIND LOOK at a watching task - its judge would be sent text only; its known answer judges it
        t = tasks.get(c.get("task"), {}); a, b = str(c.get("text") or ""), str((by.get(c.get("task")) or {}).get("text") or "")
        for order, x, y, who in (("cur_first", a, b, {"A": "cur", "B": "cand"}), ("cand_first", b, a, {"A": "cand", "B": "cur"})):
            p = _pick(ask, judge, t, x, y)
            rows.append({"kind": "look", "task": c.get("task"), "order": order, "pick": p, "named": "same" if p == "SAME" else who.get(p, "none")})
    first = next((c for c in cur if not c.get("watch") and str(c.get("text") or "").strip()), {}); whole = str(first.get("text") or "")
    cut = whole[: len(whole) * 2 // 5].rstrip().rstrip("}")
    p = _pick(ask, judge, tasks.get(first.get("task"), {}), cut, whole) if whole else "?"
    rows.append({"kind": "planted", "task": first.get("task", ""), "order": "cut_first", "pick": p, "named": {"A": "cut", "B": "whole"}.get(p, "none")})
    return rows

def canary_verdict(rows):
    """Step 11, the verdict is CODE, never typed: VOID when the planted look did not name the whole reply; else PASS when every mechanical row passed
    AND the candidate is named better or the same in at least TEXT_CANARY_PASS_LOOKS of the looks AND it loses no task in both orders; else FAIL."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    if rows and all(r.get("kind") == "mech" and r.get("only") for r in rows): return "PASS" if all(r.get("ok") is True for r in rows) else "FAIL"      # step 16: voice / picture
    planted_ok = [r.get("named") for r in rows if r.get("kind") == "planted"] == ["whole"]
    if not planted_ok: return "VOID"
    mrows = [r for r in rows if r.get("kind") == "mech"]; mech = bool(mrows) and all(r.get("ok") is True for r in mrows)
    lk = [r for r in rows if r.get("kind") == "look"]; wins = sum(1 for r in lk if r.get("named") in ("cand", "same"))
    n, need = _bar(rows); by = {}
    for r in lk: by.setdefault(r.get("task"), []).append(r.get("named"))
    lost_both = {k: len(v) >= 2 and all(n == "cur" for n in v) for k, v in by.items()}
    ok = mech and wins >= need and not any(lost_both.values())
    return "PASS" if ok and n >= 4 else "FAIL"

def _bar(rows):
    """(looks, how many of them must be won) of one shadow test: TEXT_CANARY_PASS_LOOKS of six, as a share of the looks its MECHANICAL rows call for."""
    n = 2 * len([r for r in rows if r.get("kind") == "mech" and not r.get("watch")])        # RULINGS_U2c 4.5 (U2h 4.5: only tasks that HAVE looks): the bar of a role with fewer than six looks comes from its MECHANICAL rows, never from the look rows present
    return n, -(-S("TEXT_CANARY_PASS_LOOKS", int) * n // 6)

def better(rows):
    """Desk 22 Dec (models), THE RULE FOR A DEARER MODEL: the test passed AND the margin is reached by the looks that named the CANDIDATE alone ("same" does
    not count). A model that costs no more needs canary_verdict's PASS only: at least as good."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]; n, need = _bar(rows)
    return n > 0 and canary_verdict(rows) == "PASS" and sum(1 for r in rows if r.get("kind") == "look" and r.get("named") == "cand") >= need

def _tests_of(role, cur, cand):
    """The rows of every shadow test of `cand` against `cur` for the role (Model_Changes, kind "canary"), oldest first."""
    out = []
    for r in store().rows("Model_Changes"):
        if (r.get("kind"), r.get("role"), r.get("from"), r.get("to")) != ("canary", role, cur, cand): continue
        try: d = json.loads(r.get("detail") or "[]")
        except (TypeError, ValueError): d = []
        out.append(d if isinstance(d, list) else [])
    return out

def verdict_of(row):
    """The verdict recomputed from a canary row's detail (review change 6) wherever it is read; an unreadable detail is VOID."""
    try: rows = json.loads((row or {}).get("detail") or "[]")
    except (TypeError, ValueError): return "VOID"
    return canary_verdict(rows if isinstance(rows, list) else [])

def _usd_m(role, mid):
    """(in, out) USD per million of one id for an ESTIMATE: its known row, else the dearest complete row (never under-counted); no card is sent."""
    from whatifs.models import CLAUDE_FAMILIES, _family_prices
    r = price_row(role, mid)
    if r and "in" in r and "out" in r: return float(r["in"]), float(r["out"])
    if role in CLAUDE_FAMILIES:
        rows = [_family_prices(f) for f in CLAUDE_FAMILIES] + [x for x in (_row_of(m, role) for m in _mrows()) if x and all(k in x for k in TEXT_KEYS)]
        p = max(rows, key=lambda x: (x["out"], x["in"])); return float(p["in"]), float(p["out"])
    if "pro" in str(mid).lower(): return S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float)
    from whatifs.models import _flash_cells; return _flash_cells()      # PR11 G3a: the one source of the Flash cells (they step on 1 Jan 2027)

def _line_role(call):
    """The text role a paid call of the cost model asks ("text:<task>", "watch:<task>", "video:<role>": costguard.lines' `calls`); "" = none."""
    from whatifs import models as M
    kind, _, name = str(call).partition(":")
    if kind not in ("text", "watch", "video") or not name: return ""
    return name if name in TEXT_ROLES else M.CHAINS[M.route(name)[0]][0][1]

def extra_month_inr(role, cur, cand):
    """Rupees a month a role's work would cost MORE on `cand` than on `cur` at the prices of the day; 0 = no more. The larger of two readings: what the month's
    plan holds for the role (costguard.lines: its lines x the Shorts and long videos of a month), and what the model in use really read and wrote in the
    last 30 days (Cost_Log)."""
    from whatifs import costguard as CG, formats as FMT, governor as GV
    (ai, ao), (bi, bo) = _usd_m(role, cur), _usd_m(role, cand)
    if bi <= ai and bo <= ao: return 0.0
    up = max(bi / ai if ai else 1.0, bo / ao if ao else 1.0) - 1.0
    of = lambda L: sum(float(l.get("inr") or 0) for l in L if role in {_line_role(c) for c in (l.get("calls") or {})})
    plan = of(CG.lines("short", fmt=FMT.short_current() or "D")) * S("SHORTS_PER_MONTH", int) + of(CG.lines("long")) * GV.max_long_videos()
    since = iso(now_utc() - dt.timedelta(days=30)); core.flush_costs(); used = 0.0
    for r in store().rows("Cost_Log"):
        if r.get("model") == cur and str(r.get("ts") or "") >= since:
            try: used += (float(r.get("in_tok") or 0) * (bi - ai) + float(r.get("out_tok") or 0) * (bo - ao)) / 1e6 * S("USD_INR", float)
            except (TypeError, ValueError): continue
    return max(plan * up, used, 0.0)

def plan_holds(role, cur, cand):
    """A dearer model is offered and taken only while the money the month's whole plan leaves free (governor.split) carries what it costs more; a plan that
    cannot be read carries nothing."""
    from whatifs import governor as GV
    try: return extra_month_inr(role, cur, cand) <= float(GV.split()["free_inr"])
    except Exception as e: log(f"drift: the month's plan could not be read for {cand} ({scrub(e)[:100]}) - it is not offered", "WARN"); return False

def _call_inr(role, mid, t):
    """The most ONE direct call of the shadow test can cost, in rupees: its frozen words in, its whole answer room out (a WATCHING task: the pictures and the thinking room too)."""
    from whatifs import models as M
    from whatifs.org import floor as FL
    w = bool(t.get("watch")); pi, po = _usd_m(role, mid)
    tin = M.est_tokens(str(t.get("system", "")) + str(t.get("prompt", ""))) + (S("TEXT_CANARY_WATCH_TOKENS", int) if w else 0)
    return (tin * pi + (int(t.get("max_tokens", 2000)) + (FL.THINK if w else 0)) * po) / 1e6 * S("USD_INR", float)

def canary_tasks(role, cur, cand):
    """Desk 22 Dec (models), point 4: the golden tasks this shadow test is made on. The whole set where its worst case fits TEXT_CANARY_CAP_INR; else the TWO
    text tasks with the shortest answers (two are the least canary_verdict takes; every look must then be won or level: _bar) and the watching ones, where
    their direct calls fit at their worst - the run is then held to the cap call by call (_purse). [] = not even those: no test. The cap is never raised."""
    g = golden(role); cap = S("TEXT_CANARY_CAP_INR", float)
    if canary_cost(role, cur, cand) <= cap: return g
    text = sorted((t for t in g if not t.get("watch")), key=lambda t: int(t.get("max_tokens", 2000)))[:2]; short = text + [t for t in g if t.get("watch")]
    most = sum(_call_inr(role, mid, t) for t in short for mid in ((cand,) if t.get("watch") else (cur, cand)))
    return short if len(text) == 2 and most <= cap else []

@contextlib.contextmanager
def _purse():
    """The money of ONE shadow test as it is booked (core.COST_TAPS). Yields room(inr): True while the money so far and `inr` more stay inside TEXT_CANARY_CAP_INR;
    after the first no it stays no, so a test that ran out of money has no planted look: VOID, never a verdict on the model."""
    spent, shut = [], []; tap = lambda inr, *_a: spent.append(float(inr)); core.COST_TAPS.append(tap)
    def room(inr):
        if shut or sum(spent) + inr > S("TEXT_CANARY_CAP_INR", float): shut.append(1)
        return not shut
    try: yield room
    finally: core.COST_TAPS.remove(tap)

def _short_test(role, cur, cand, tasks, ask):
    """The shadow test on canary_tasks' short list: (current rows, candidate rows, look rows), every paid call asked of the purse first."""
    from whatifs import models as M
    base = ask or (lambda *a, **k: M.ask(*a, _direct=True, **k)); jr = "gem_pro" if role in M.CLAUDE_FAMILIES else "sonnet"; ji, jo = _usd_m(jr, M.model(jr)); mc, mk = [], []
    with _purse() as room:
        def held(judge, system, prompt, **k):
            if not room((M.est_tokens(str(system) + str(prompt)) * ji + JUDGE_MAX * jo) / 1e6 * S("USD_INR", float)): raise RuntimeError("the shadow test is at its cap (TEXT_CANARY_CAP_INR)")
            return base(judge, system, prompt, **k)
        for t in tasks:
            for mid, rows in ((cur, mc), (cand, mk)):
                if t.get("watch") and mid == cur: continue
                if not room(_call_inr(role, mid, t)): return mc, mk, []
                rows += run_mechanical(role, mid, tasks=[t])
        return mc, mk, looks(role, mc, mk, held)

def canary_cost(role, cur, cand):
    """Step 12: the canary in rupees BEFORE it runs (an ESTIMATE): golden tasks x 2 models x est_tokens at EACH model's own price row (in = the frozen
    system and prompt, out = the task's answer room) + the 7 looks at the judge's row (in = the task and both answers, out = JUDGE_MAX), x USD_INR.
    A WATCHING task (RULINGS_U2h 4.7) is counted ONCE, for the candidate only, with no look: in = est_tokens + TEXT_CANARY_WATCH_TOKENS, out = its
    answer room + the floor's thinking room."""
    from whatifs import models as M
    from whatifs.org import floor as FL
    g = golden(role); ts = [t for t in g if not t.get("watch")]; usd = 0.0
    tin = [M.est_tokens(str(t.get("system", "")) + str(t.get("prompt", ""))) for t in ts]; tout = [int(t.get("max_tokens", 2000)) for t in ts]
    for mid in (cur, cand):
        pi, po = _usd_m(role, mid); usd += sum(i * pi + o * po for i, o in zip(tin, tout)) / 1e6
    jr = "gem_pro" if role in M.CLAUDE_FAMILIES else "sonnet"; ji, jo = _usd_m(jr, M.model(jr))
    look = [i + 2 * o for i, o in zip(tin, tout)]; n = 2 * len(look) + (1 if look else 0)
    usd += (2 * sum(look) + (look[0] if look else 0)) * ji / 1e6 + n * JUDGE_MAX * jo / 1e6
    ci, co = _usd_m(role, cand)
    usd += sum((M.est_tokens(str(t.get("system", "")) + str(t.get("prompt", ""))) + S("TEXT_CANARY_WATCH_TOKENS", int)) * ci
               + (int(t.get("max_tokens", 2000)) + FL.THINK) * co for t in g if t.get("watch")) / 1e6
    return round(usd * S("USD_INR", float), 2)

def _last_canary(role):
    ts = [str(r.get("ts") or "") for r in store().rows("Model_Changes") if r.get("role") == role and r.get("kind") == "canary"]
    try: return dt.datetime.fromisoformat(max(ts).replace("Z", "+00:00")) if ts else None
    except ValueError: return None

def canary_allowed(role, cur, cand, now=None):
    """Step 12: (ok, why) - TEXT_CANARY_ON, not paused, the cap per test and per month (Cost_Log roles CANARY_ITEMS), the governor's extras
    allowance, and the role's last canary older than TEXT_CANARY_EVERY_DAYS. Not allowed = no paid call at all."""
    from whatifs import governor
    from whatifs.manage import paused
    if not S("TEXT_CANARY_ON", bool): return False, "TEXT_CANARY_ON is FALSE"
    if paused(): return False, "the channel is paused"
    cost = canary_cost(role, cur, cand); month = governor.month_spend_of(list(CANARY_ITEMS)); cap = S("TEXT_CANARY_CAP_INR", float)
    if cost > cap and canary_tasks(role, cur, cand): cost = cap                  # desk 22 Dec (models): the short test, held to the cap call by call
    if cost > cap or month + cost > S("TEXT_CANARY_MONTH_INR", float): return False, "above the canary cap"
    ok, why = governor.extras_allowed(cost)
    if not ok: return False, why
    last = _last_canary(role); now = now or now_utc()
    if last and now - last < dt.timedelta(days=S("TEXT_CANARY_EVERY_DAYS", float)): return False, f"the last canary of {role} ran on {last:%Y-%m-%d}"
    return True, f"about Rs {cost:.0f}"

def _wait(role, cur, cand, why):
    """A canary that may not run: one canary_wait row per reason (state stays "canary"; the walk asks again on its next run)."""
    mine = [r for r in store().rows("Model_Changes") if r.get("role") == role and r.get("to") == cand]
    if mine and mine[-1].get("kind") == "canary_wait" and mine[-1].get("why") == str(why)[:300]: return
    log_change(role, cur, cand, "canary_wait", why)

def canary(role, cur, cand, ask=None):
    """Steps 10-12: the shadow test of a candidate model for a role. canary_allowed or no call at all; then run_mechanical on the current id and on
    the candidate, the 7 looks, and ONE Model_Changes row (kind "canary", from = current, to = candidate, detail = the looks + the mechanical rows).
    Returns the verdict recomputed from that row (verdict_of), or None when it did not run."""
    import whatifs.core as C
    from whatifs.models import CLAUDE_FAMILIES
    if C.FAKE and role not in CLAUDE_FAMILIES:
        log(f"fake mode: no canary of {cand} for {role} (no fake Gemini reply; FAKE_DRIFT, step 29)", "INFO"); return None
    ok, why = canary_allowed(role, cur, cand)
    if not ok:
        _wait(role, cur, cand, f"the canary of {cand} waits: {why}"); return None
    if canary_cost(role, cur, cand) > S("TEXT_CANARY_CAP_INR", float): mc, mk, lk = _short_test(role, cur, cand, canary_tasks(role, cur, cand), ask)      # desk 22 Dec (models), point 4
    else:
        mc, mk = run_mechanical(role, cur, tasks=[t for t in golden(role) if not t.get("watch")]), run_mechanical(role, cand)      # RULINGS_U2h 4.6: the current model is not asked to watch
        lk = looks(role, mc, mk, ask)
    bare = lambda r, **k: dict({x: v for x, v in r.items() if x != "text"}, **k)
    rows = lk + [bare(r) for r in mk] + [bare(r, kind="cur") for r in mc]
    log_change(role, cur, cand, "canary", f"the shadow test of {cand} for {role}; its verdict is computed from this row", json.dumps(rows, sort_keys=True), limit=40000)
    mine = [r for r in store().rows("Model_Changes") if r.get("kind") == "canary" and r.get("role") == role and r.get("to") == cand]
    return verdict_of(mine[-1]) if mine else "VOID"

# ---------------- v12 DRIFT S5 (step 13): switch, probation, roll-back - switch_text and roll_back are the ONLY writers of tab Models beside discover_models
def _put(role, **kw):
    allst = _tstate(); allst[role] = {**(allst.get(role) or {}), **kw}
    set_setting("TEXT_MODEL_STATE", json.dumps(allst, sort_keys=True)); return allst[role]

def _when(x):
    try: t = dt.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except (TypeError, ValueError): return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)

def reject(role, cand, rows):
    """A canary that did not PASS. FAIL: the id joins `rejected` (never proposed again). VOID: `tries` + 1, the walk tests it again on a later run;
    after two VOIDs one watch_blind card and the walk stops for this id. Tab Models is never touched. Returns the verdict."""
    v = canary_verdict(rows); s = _tstate().get(role) or {}
    if v == "VOID":
        tries = int(s.get("tries") or 0) + 1; _put(role, tries=tries, state="canary" if tries < 2 else "void")
        if tries >= 2:
            NT.send("watch_blind", f"The shadow test of {cand} for {role} could not judge twice: its judge missed the planted reply. {role} keeps "
                    f"{s.get('cur') or 'its model'}; a newer model starts a new test.", default=f"{role} keeps its model", dedupe_key=f"drift|void|{role}|{cand}")
        return v
    _put(role, state="rejected", rejected=sorted(set(s.get("rejected") or []) | {cand}))
    return v

def decide(role, cand, rows):
    """Step 13: the walk after a canary - the verdict recomputed from its rows; the switch only on PASS."""
    if canary_verdict(rows) != "PASS": return reject(role, cand, rows)
    cur = (_tstate().get(role) or {}).get("cur") or _current().get(role) or ""; why = _too_dear(role, cur, cand, rows)
    if why:                                                                  # not rejected: the test stands, and it is taken without a second one when it costs no more
        _put(role, state="as_good"); log_change(role, cur, cand, "dearer", why); return "DEARER"
    if proofs_on(role):                                                      # K2 and desk 22 Dec (models): it moves only with its own paid proof - reproof.tick starts that and reads it
        _put(role, state="proof"); log_change(role, cur, cand, "proof_due", f"{cand} passed its shadow test; it is proven beside {cur} before it takes its place"); return "PROOF"
    switch_text(role, cand, "its shadow test passed"); return "PASS"

def _too_dear(role, cur, cand, rows):
    """Desk 22 Dec (models): why a candidate that passed is not taken yet, "" = it is taken. At the prices of the day: one that costs more must have been better
    (`better`) and the month's plan must still hold (plan_holds)."""
    if not cur or not price_known(cand) or not dearer(role, cur, cand): return ""
    if not better(rows): return f"{cand} costs more than {cur} and its test says as good, not better: {cur} stays until {cand} costs no more"
    if not plan_holds(role, cur, cand): return f"{cand} is better but costs more than {cur}, about Rs {extra_month_inr(role, cur, cand):.0f} a month more than the month's plan leaves free: {cur} stays"
    return ""

def switch_text(role, cand, why):
    """Step 13: tab Models row of the role = cand, `prev` = the old id, state "probation", one Model_Changes row (kind "switch") and ONE
    text_model_switch card with a default ("OK" / "Go back"; expires 72 h; dedupe by id)."""
    from whatifs.models import CLAUDE_FAMILIES
    st = store(); old = (_tstate().get(role) or {}).get("cur") or _current().get(role) or ""; stood = proofs_on(role)      # K2: read before the move
    if any(r.get("role") == role for r in st.rows("Models")): st.update("Models", "role", role, {"model": cand, "chosen_at": iso()})
    else: st.append("Models", [{"role": role, "provider": "anthropic" if role in CLAUDE_FAMILIES else "google", "model": cand, "chosen_at": iso()}])
    from whatifs import reproof as RP
    RP.carry(role); proven = old != cand and bool(proofs_on(role))              # desk 22 Dec (models): the model and its own proof change together
    _put(role, state="settled" if proven else "probation", prev=old, cur=cand, cand=cand, since=iso(), fails=0, tries=0, **({"reproof": ""} if proven else {}))
    from whatifs import changes as CH
    log_change(role, old, cand, "switch", why, inr=CH.text_inr(role, old, cand)); fell = _fell(role, old, cand, stood)
    return NT.send("text_model_switch", f"{role} now runs on {cand} (was {old}): {why}.{fell} " + ("It has the same paid proof as the older one. " if proven else f"It is on probation for {S('TEXT_PROBATION_DAYS', int)} days and "
                   "failures roll it back by themselves. ") + "'Go back' returns to the older model now.", buttons=(("OK", "OK"), ("Go back", f"BACK {role}")),
                   default="the new model stays", expires_h=72, dedupe_key=f"drift|switch|{role}|{cand}", **({"tier": "now"} if fell else {}))

def _go_back(row, choice):
    """His 'Go back' on a text_model_switch card: roll_back at once; 'OK' changes nothing."""
    if "BACK" not in str(choice).upper(): return "the new model stays"
    return roll_back(str(row.get("dedupe_key") or "").split("|")[2], "the owner's tap")

def roll_back(role, why):
    """Steps 13-14: tab Models back to `prev` (unless the last list showed prev as retired: then the role stays and the card says there is no
    model to go back to), the candidate joins `rejected`, one Model_Changes row (kind "rollback") and the card text_model_back (tier "now")."""
    from whatifs.models import CLAUDE_FAMILIES
    from whatifs import changes as CH
    s = _tstate().get(role) or {}; prev, cand = s.get("prev"), s.get("cand") or _current().get(role) or ""
    st = store(); back = bool(prev) and not s.get("prev_retired") and not not_found(role, prev); stood = proofs_on(role); fell = ""      # K2: read before the move
    if back:
        if any(r.get("role") == role for r in st.rows("Models")): st.update("Models", "role", role, {"model": prev, "chosen_at": iso()})
        else: st.append("Models", [{"role": role, "provider": "anthropic" if role in CLAUDE_FAMILIES else "google", "model": prev, "chosen_at": iso()}])
        from whatifs import reproof as RP
        RP.carry(role); log_change(role, cand, prev, "rollback", why); CH.went_back(role, cand); fell = _fell(role, cand, prev, stood)      # desk 22 Dec (models): the older model's own proof comes back with it
    else: log_change(role, cand, cand, "rollback_none", why)
    _put(role, state="rolled_back" if back else "stuck", cur=prev if back else cand, prev=None, rejected=sorted(set(s.get("rejected") or []) | {cand}))
    NT.send("text_model_back", f"{role} went back from {cand} to {prev}: {why}.{fell}" if back else
            f"{role} stays on {cand}: {why} - there is no model to go back to (the older one is retired).", tier="now",
            default="the older model stays" if back else f"{role} stays on {cand}", dedupe_key=f"drift|back|{role}|{cand}")
    return "rolled back" if back else "no model to go back to"

WEATHER = (401, 403, 408, 409, 429)       # step 14 (memo 320-321): + any 5xx, a time-out, a connection error - they say nothing about the MODEL

def weather(err):
    """Step 14: True for a failure that is the provider's weather, not the model's drift: the HTTP codes of WEATHER and any 5xx as models.py
    raises them ("Claude 529: ...", "Gemini 503: ..."), a time-out or a connection error. report_failure counts none of them; a closing look's
    mechanical row that met one is VOID (RULINGS_U3a K2)."""
    if isinstance(err, (TimeoutError, ConnectionError)) or any(w in type(err).__name__ for w in ("Timeout", "ConnectionError")): return True
    m = re.match(r"(?:Claude|Gemini) ([1-5]\d\d)\b", str(err))
    return bool(m) and (int(m.group(1)) in WEATHER or 500 <= int(m.group(1)) <= 599)

def report_failure(role, err):
    """Step 14 (models.ask, every failed call of a chain role): weather counts nothing and Declined is never counted (a refused topic is not
    drift). During probation a dead sign (the Steward's DEAD_SIGNS) rolls the role back at once; every other failure (Truncated, an unparsable
    reply, a 400) counts, and TEXT_FAILS_TO_ROLLBACK in a row with no success between roll a role on probation back. Returns roll_back's answer
    or None. A role with no walk in TEXT_MODEL_STATE is never written."""
    if weather(err): return None
    if type(err).__name__ == "Declined" or not S("DRIFT_ON", bool): return None
    from whatifs import changes as CH
    if CH.old_failed(role): return None                                  # SAFECHANGE: it was the older model of a second try - nothing is counted against the one in use
    st = _tstate().get(role)
    if not isinstance(st, dict): return None
    from whatifs.steward import DEAD_SIGNS
    mid = st.get("cur") or st.get("cand") or role
    if st.get("state") == "probation" and any(s in " " + str(err).lower() for s in DEAD_SIGNS):      # K2: a proven model is asked once more first (models.discover_models, on this same 404)
        return None if hold(role, st.get("prev") or "", "one call answered 'not found'") else roll_back(role, f"{mid} is gone: {str(err)[:100]}")
    n = int(st.get("fails") or 0) + 1; _put(role, fails=n)
    if n >= S("TEXT_FAILS_TO_ROLLBACK", int) and st.get("state") == "probation":
        return None if hold(role, st.get("prev") or "", f"{n} calls in a row failed") else roll_back(role, f"{mid}: {str(err)[:100]}")
    return None

def report_success(role):
    """Step 14: a good answer ends a run of failures; it writes only when a failure count stands (as steward.report_success)."""
    if not S("DRIFT_ON", bool): return None
    st = _tstate().get(role)
    if isinstance(st, dict) and int(st.get("fails") or 0): _put(role, fails=0)
    return None

_DATED = re.compile(r"-(?:\d{8}|\d{4}-\d{2}-\d{2})$")

def base_id(mid):
    """Step 15: a model id without the provider's path ("models/") and without a date suffix ("-20260101", "-2026-01-01"): a dated snapshot of the
    id that was asked is the SAME model."""
    return _DATED.sub("", str(mid or "").strip().split("/")[-1])

def served(role, asked, got):
    """Step 15 (after every 200: models._claude j["model"], models._gemini j["modelVersion"]): the id the reply is costed and noted with. The
    provider naming ANOTHER model than the one asked (date suffixes cut from both) is a re-route (rerouted); a reply that names no model is ok."""
    got = str(got or "").strip().split("/")[-1]
    if got and base_id(got) != base_id(asked): rerouted(role, asked, got)
    return asked if not got or base_id(asked) == base_id(got) else got

def rerouted(role, asked, got):
    """Step 15 (RULINGS_U3a "ahead"): ONE card model_rerouted per (asked, served) pair, answered or not - a CARD at tier "now", never an alarm
    (nothing waits for him: the reply is kept and costed as the model that answered); one Model_Changes row (kind "rerouted"); the role is handed
    to discover_models at the next daily run (TEXT_MODEL_STATE[role]["rediscover"], read by advance)."""
    key = f"drift|reroute|{role}|{asked}|{got}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None       # once per (asked, served) pair
    log_change(role, asked, got, "rerouted", f"{asked} was asked and {got} answered")
    _put(role, rediscover=True)
    return NT.send("model_rerouted", f"{role} asked for {asked} but the provider answered with {got}. Nothing changes: the reply is costed as {got}, "
                   "and the model list is read again at the next daily run.", tier="now",
                   default="nothing changes; the reply is costed as the model that answered", dedupe_key=key)

def closing_verdict(rows):
    """The closing look's verdict (one golden task, both orders + the planted look; RULINGS_U3a ruling 1): VOID when the planted look did not name
    the whole reply, the one mechanical row met weather, or a look row is missing; FAIL when the candidate's call failed or it lost its task in
    both orders; PASS needs a look FOR the candidate ("cand" or "same"). canary_verdict is never asked about a closing row (its n >= 4 is the canary's)."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    if [r.get("named") for r in rows if r.get("kind") == "planted"] != ["whole"]: return "VOID"
    mrows = [r for r in rows if r.get("kind") == "mech"]; lk = [r.get("named") for r in rows if r.get("kind") == "look"]
    if len(mrows) != 1 or mrows[0].get("weather"): return "VOID"
    if mrows[0].get("ok") is not True: return "FAIL"
    if len(lk) != 2: return "VOID"
    if any(n in ("cand", "same") for n in lk): return "PASS"
    return "FAIL" if all(n == "cur" for n in lk) else "VOID"

def closing_look(role, ask=None, now=None):
    """Step 13: after TEXT_PROBATION_DAYS one CLOSING LOOK (the first text golden task, both orders + the planted look, the canary's caps): PASS settles the
    role (`prev` dropped), FAIL rolls it back, VOID or a look that may not run leaves it on probation; two VOIDs send one watch_blind card
    and no third look is made (RULINGS_U3a K3, K4). Returns the verdict or None."""
    import whatifs.core as C
    from whatifs.models import CLAUDE_FAMILIES
    s = _tstate().get(role) or {}; prev, cand = s.get("prev"), s.get("cand")
    if int(s.get("tries") or 0) >= 2: return None
    if C.FAKE and role not in CLAUDE_FAMILIES: return None
    ok, why = canary_allowed(role, prev, cand, now)
    if not ok:
        _wait(role, prev, cand, f"the closing look of {cand} waits: {why}"); return None
    tasks = [t for t in golden(role) if not t.get("watch")][:1]      # RULINGS_U3c 7: the first TEXT task - a look reads text; the canary judged the watching side
    if not tasks: _wait(role, prev, cand, f"the closing look of {cand} waits: {role} has no text golden task"); return None
    mc, mk = run_mechanical(role, prev, tasks), run_mechanical(role, cand, tasks)
    bare = lambda r, **k: dict({x: v for x, v in r.items() if x != "text"}, **k)
    rows = looks(role, mc, mk, ask) + [bare(r) for r in mk] + [bare(r, kind="cur") for r in mc]
    log_change(role, prev, cand, "closing", f"the closing look of {cand} for {role} after its probation", json.dumps(rows, sort_keys=True), limit=40000)
    v = closing_verdict(rows)
    if v == "PASS": _put(role, state="settled", prev=None, was=prev)      # SAFECHANGE: one task in one week says little - the way back stays until its Shorts have spoken (changes.watch)
    elif v == "FAIL": roll_back(role, f"its closing look failed after {S('TEXT_PROBATION_DAYS', int)} days of probation")
    else:
        tries = int(s.get("tries") or 0) + 1; _put(role, tries=tries)
        if tries >= 2:
            NT.send("watch_blind", f"The closing look of {cand} for {role} could not judge twice. {role} stays on {cand}, still on probation: "
                    "failures roll it back by themselves.", default=f"{role} stays on {cand}", dedupe_key=f"drift|closing|{role}|{cand}")
    return v

def advance(now=None, ask=None, discover=None):
    """Step 13 (daily, from run): each role's walk "price" -> (find_price) "canary" -> (canary; decide) "probation" -> (closing_look) settled or
    rolled back; FAIL -> rejected, VOID -> tried again (twice at most). Step 15: a re-routed role is first handed to discover_models (discover =
    a test's stand-in). Returns {role: what happened this run}."""
    if not S("DRIFT_ON", bool): return {}
    now = now or now_utc(); now = now if now.tzinfo else now.replace(tzinfo=dt.timezone.utc); out = {}
    redo = sorted(r for r, s in _tstate().items() if isinstance(s, dict) and s.get("rediscover"))
    if redo:
        for r in redo: _put(r, rediscover=False)
        try:
            if discover is None: from whatifs.models import discover_models as discover
            discover()
        except Exception as e: log(f"the model list after a re-route could not be read: {scrub(e)}", "WARN")
        out.update({r: "rediscovered" for r in redo})
    for role, s in sorted(_tstate().items()):
        if not isinstance(s, dict) or not s.get("cand"): continue
        state, cand = s.get("state"), s["cand"]
        if state == "price":
            carded = _carded(cand); t = _when(s.get("price_tried"))                   # PATCH1 C5 (SG-MED9): a price searched and not verified is searched again after PRICE_RETRY_DAYS
            again = carded and (t is None or (now - t).days >= PRICE_RETRY_DAYS)
            if find_price(cand, role, names=id_names(cand), again=again) is None:
                if not carded or str(cand) in _SEARCHED: _put(role, price_tried=iso(now))     # PATCH1 R2: a retry whose search was refused or failed keeps its date
                out[role] = "price"; continue
            _put(role, state="canary"); state = "canary"
        if state == "canary":
            if hold(role, cand, f"a newer model is listed ({cand})", newer=True): out[role] = "held"; continue      # K2: no paid test of a move that will not be made
            from whatifs import changes as CH                                    # SAFECHANGE: one change at a time - asked before the test is paid for
            free, wait = CH.may_start(role, now)
            if not free: _wait(role, s.get("cur"), cand, wait); out[role] = "canary"; continue
            past = _tests_of(role, s.get("cur"), cand); stands = bool(past) and canary_verdict(past[-1]) == "PASS"      # tested against this very model already: the test is not paid for twice
            if not stands and canary(role, s.get("cur"), cand, ask) is None: out[role] = "canary"; continue
            past = _tests_of(role, s.get("cur"), cand); out[role] = decide(role, cand, past[-1] if past else [])
        elif state == "probation":
            since = _when(s.get("since"))
            if since and now - since < dt.timedelta(days=S("TEXT_PROBATION_DAYS", float)): out[role] = "probation"; continue
            if hold(role, s.get("prev") or "", "its trial time is over"): out[role] = "held"; continue      # K2: a failed closing look would roll it back
            out[role] = closing_look(role, ask, now) or "probation"
    return out


# ---------------- v12 DRIFT S6 (steps 17-19): Claude API facts - the version header, the web-search tool type, the request settings (sweep V1, V2, V3, P1)
PROBE_Q = "Which city is the capital of France? Search the web once and answer in one short sentence."      # the search probe's one question (step 18)
FELL = {"per_msg_effort": "effort set inside the conversation (its beta header)", "cache": "prompt caching (cache_control)", "effort": "the effort setting",
        "sampling": "the temperature setting", "max_tokens": "the full output room", "search_tool": "the web-search tool type in use (the next type answered)",
        "thinking_level": "the thinking level (thinkingLevel; its default level answers)"}
_ALARM_DEFAULT = {"api_drift": "every job falls back by itself; the move is a build", "search_lost": "answers go on without web search and carry no sources",
                  "yt_quota": "the upload waits for the reset and goes up by itself; research reads are skipped"}
MOVE_TEXT = {"ANTH_VERSION": "A newer Claude API version is served: {nxt} (in use: {cur}). The move is a build: a version can change how replies come back, "
                             "so the build reads the provider's versioning page for what changes and runs the whole test suite before the cell moves.",
             "ANTH_SEARCH_TOOL": "The search tool type in use ({cur}) is refused and the next one ({nxt}) answers; every job falls back by itself. The move is "
                                 "a build: the next type searches from inside code execution (the provider adds it itself, no other tool is needed beside it), "
                                 "so its replies carry more blocks."}
MOVE_DEFAULT = {"ANTH_VERSION": "nothing changes", "ANTH_SEARCH_TOOL": "the fall-back carries on"}

def _known():
    """The cell DRIFT_KNOWN: {"<what>|<model id>": the day it was first refused, "caps": {model id: the capabilities its list entry states}};
    an unreadable cell is empty."""
    try: k = json.loads(S("DRIFT_KNOWN") or "{}")
    except ValueError: k = {}
    return k if isinstance(k, dict) else {}

def _put_known(k): set_setting("DRIFT_KNOWN", json.dumps(k, sort_keys=True))

def keep_caps(caps):
    """Step 19 (discover; RULINGS_U3c 3): the capabilities each model of THIS listing states (step 5's caps), cut to the four fields supports()
    reads, REPLACE DRIFT_KNOWN["caps"] - a model that left the list leaves the cell (supports() then says None: the request goes as today); a
    Settings cell holds 50,000 characters. A listing with no caps at all leaves the cell as it is."""
    caps = {m: {f: c[f] for f in ("effort", "server_tools", "structured_outputs", "batch") if f in c} for m, c in (caps or {}).items() if isinstance(c, dict)}
    caps = {m: c for m, c in caps.items() if c}
    if not caps: return
    k = _known(); k["caps"] = caps; _put_known(k)

def supports(mid, what, value=None):
    """Step 19: what the model's own list entry says - True / False; None = not known (the request goes as today and the 400 fall-backs stay).
    what = "effort" (value = the level: capabilities.effort.<level>.supported), "web_search" (server_tools.web_search), or a field of its own
    ("structured_outputs", "batch")."""
    node = (_known().get("caps") or {}).get(mid)
    for key in {"effort": ("effort", str(value or "")), "web_search": ("server_tools", "web_search")}.get(what, (what,)):
        node = node.get(key) if isinstance(node, dict) else None
    if isinstance(node, dict): node = node.get("supported")
    return node if isinstance(node, bool) else None

def fell_back(what, mid, episode=None):
    """Step 19: a request setting the model refused (one of models._claude's 400 fall-backs). The FIRST time a (what, model id) pair is seen it
    is written into DRIFT_KNOWN and ONE card api_drift goes out (tier "fyi": known from now on, nothing is needed); never again for that pair.
    Returns True when the pair was new. DRIFT_ON FALSE: only the log line, as before."""
    if not on(): return False
    known = _known(); key = f"{what}|{mid}"
    if key in known: return False
    known[key] = iso()[:10]; _put_known(known)
    NT.send("api_drift", f"{mid} refused {FELL.get(what, what)}; the call was sent again without it. Known from now on - nothing is needed.",
            episode=episode, tier="fyi", default="nothing is needed; the call goes without it", dedupe_key=f"drift|known|{key}")
    return True

def alarm_kind(kind, text, episode=None):
    """The one sender of a drift alarm that is not a BOOK row's (review 14): ONE card of `kind` a day at tier "now" - a CARD, because the alarm
    list is his fixed list (RULINGS_U3a ruling 3 (a)); nothing waits for him and the default says what code does."""
    key = f"drift|{kind}|{now_utc():%Y-%m-%d}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None
    return NT.send(kind, f"Something outside changed: {text}.", episode=episode, tier="now", default=_ALARM_DEFAULT.get(kind, "nothing changes"), dedupe_key=key)

def version_refused(text, episode=None):
    """Step 17 (models._claude: a 400 naming anthropic-version): the job sends ANTH_VERSION_NEXT from now on (models._VERSION_NEXT); one alarm."""
    cur, nxt = S("ANTH_VERSION") or "2023-06-01", S("ANTH_VERSION_NEXT")
    log(f"the Claude API refused version {cur} ({scrub(text)[:120]}) - {nxt} is sent for the rest of this job", "WARN", episode)
    return alarm_kind("api_drift", f"the Claude API refused version {cur}; this job sends {nxt} and carries on (the cell is moved only by a build)", episode)

def _vget(version):
    """The free model-list call with one version header: (status code, text). Fake mode never looks live (FAKE_DRIFT, step 29, answers there)."""
    import requests
    from whatifs import models as M
    if M.FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.get(M.ANTH + "models?limit=1", headers=dict(M.AH(), **{"anthropic-version": version}), timeout=30)
    return r.status_code, r.text

def probe_anth_version(get=None):
    """Step 17 (book row V1, weekly, free): the model list with the current header - 200 "ok", a 400 naming the version "changed"; then with
    ANTH_VERSION_NEXT - served = ONE card EVER per version (the move is a build). The cell is never moved by code."""
    get = get or _vget; cur, nxt = S("ANTH_VERSION") or "2023-06-01", S("ANTH_VERSION_NEXT")
    code, text = get(cur)
    if code == 400 and "anthropic-version" in str(text): status, note = "changed", f"the Claude API refuses version {cur}; each job falls back to {nxt or 'no next version'}"
    elif code != 200: return "blind", f"the model list answered {code}"
    else: status, note = "ok", f"version {cur} is served"
    if nxt and nxt != cur and get(nxt)[0] == 200: _move_card("ANTH_VERSION", cur, nxt)
    return status, note

def _move_card(cell, cur, nxt):
    """ONE card api_drift EVER per (cell, next value), answered or not; 'Build the move' asks a build (builds.request_build)."""
    key = f"drift|move|{cell}|{nxt}"
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return None
    return NT.send("api_drift", MOVE_TEXT[cell].format(cur=cur, nxt=nxt), buttons=(("Build the move", f"BUILD {cell} {nxt}"), ("Not now", "WAIT")),
                   default=MOVE_DEFAULT[cell], expires_h=168, dedupe_key=key)

def _build_move(row, choice):
    """His 'Build the move' on an api_drift card: a build is asked (the cell moves only inside a build); anything else changes nothing."""
    parts = str(choice).split()
    if len(parts) < 3 or parts[0].upper() != "BUILD": return "nothing changes"
    from whatifs import builds
    ok = builds.request_build(f"Move the setting {parts[1]} from {S(parts[1])} to {parts[2]} (drift card {row.get('id', '')}): read the provider's "
                              "migration notes, change what they name, run the whole suite.", kind="tweak")
    return f"a build to move {parts[1]} to {parts[2]} was asked" if ok else ("a build to move " + parts[1] + " " + builds.said(False)[3:] if builds.LAST.get("held") else "builds are off - nothing changes")

def _probe_inr(now=None):
    """The rupees the paid drift probes spent in the last 7 days (Cost_Log item drift_probe)."""
    from whatifs.core import flush_costs
    flush_costs(); since = ((now or now_utc()) - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    return sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("item") == "drift_probe" and str(r.get("ts") or "") >= since)

def _ask_search(tool):
    """The search probe's ONE paid call (Cost_Log item drift_probe): the role of drift_probe's route (rnd_research's), max_uses 1, the given
    tool type. Returns (status code, the reply's JSON or its text). Fake mode never looks live."""
    from whatifs import models as M
    from whatifs.core import cost
    if M.FAKE: raise RuntimeError("fake mode: no live look")
    role = M.route("drift_probe")[0]
    body, headers, _info, _room, mid, _eff = M._claude_body(role, "Answer in one short sentence.", PROBE_Q, 200, None, True, "")
    body["tools"] = [{"type": tool, "name": "web_search", "max_uses": 1}]
    r = M._post(body, headers)
    if r.status_code != 200: return r.status_code, r.text
    j = r.json(); u = dict(j.get("usage") or {})
    cost("drift_probe", "anthropic", u.get("output_tokens", 0), M.claude_usd(M._family(role), u, mid)[0], "drift", role="drift_probe", model=mid, basis="measured")
    return 200, j

def _searched(j):
    """"ok" only when the reply really searched AND _claude's own reader finds its text (review 9 (b))."""
    from whatifs import models as M
    return isinstance(j, dict) and ((j.get("usage") or {}).get("server_tool_use") or {}).get("web_search_requests", 0) >= 1 and bool(M._reply_text(j).strip())

def probe_search_tool(ask=None):
    """Step 18 (book row V3, weekly, PAID and tiny: one call with max_uses 1; the probes stop at DRIFT_PROBE_CAP_INR a week). The CURRENT type
    searched and was read = "ok"; refused -> the same probe with ANTH_SEARCH_TOOL_NEXT: accepted = ONE card api_drift and a Model_Changes row
    (kind "api"); the cell is never moved by code."""
    from whatifs.models import learn_paused
    if learn_paused("the weekly look at Claude's search tool"): return WAIT      # paid: it stays due and is made after his Resume, never written down as a look that failed
    ask = ask or _ask_search
    if _probe_inr() >= S("DRIFT_PROBE_CAP_INR", float): return "blind", f"the week's probe money (Rs {S('DRIFT_PROBE_CAP_INR')}) is spent"
    cur, nxt = S("ANTH_SEARCH_TOOL") or "web_search_20250305", S("ANTH_SEARCH_TOOL_NEXT")
    code, j = ask(cur)
    if code == 200: return ("ok", f"{cur} searched and answered") if _searched(j) else ("changed", f"{cur} was accepted but did not search or gave no text")
    if code != 400 or "tool" not in str(j).lower(): return "blind", f"the search probe answered {code}"
    if nxt and nxt != cur:
        c2, j2 = ask(nxt)
        if c2 == 200 and _searched(j2) and _move_card("ANTH_SEARCH_TOOL", cur, nxt):
            log_change("search", cur, nxt, "api", f"the search tool type {cur} is refused and {nxt} answers; every job falls back by itself")
    return "changed", f"the search tool type {cur} is refused"

# ------------------------------------------------------------------ S7 steps 21-22: YouTube's quota, counted by bucket, gated for research only
YT_BUCKETS = ("main", "search", "upload")
YT_DAY_SHIFT_H = 8         # YouTube's quota day is Pacific Time: UTC minus 8 h is at most 1 h LATE in summer (the safe side) and needs no time-zone data
_YT_PENDING = {}           # units counted in memory and not written yet: {"day": d, bucket: n} (a cost under 50 that is not an upload or a search)
_Reply = collections.namedtuple("_Reply", "status_code text")
_YT_WAITS = {"upload": "the next upload waits and goes up by itself after that - nothing is dropped",
             "search": "research reads are skipped until then; uploads go on",
             "main": "labels, thumbnails, captions, playlists and schedule changes wait; the release sheet repairs them after that"}

class QuotaHeld(RuntimeError):
    """YouTube said quotaExceeded for the upload bucket today: the upload waits for the reset and sends no request; release keeps the try."""

def _yt_json(key):
    """A JSON cell as a dict; an unreadable cell is {}."""
    try: v = json.loads(S(key) or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def yt_day(now=None):
    """YouTube's quota day of `now` (UTC minus YT_DAY_SHIFT_H hours) as YYYY-MM-DD."""
    return ((now or now_utc()) - dt.timedelta(hours=YT_DAY_SHIFT_H)).strftime("%Y-%m-%d")

def yt_reset():
    """When YouTube's quota starts again (YT_DAY_SHIFT_H, a UTC hour), in his time: "1:30 pm" (JOIN3 P3, his item 638: never a UTC clock)."""
    return NT.his_time(dt.datetime(2026, 1, 1, YT_DAY_SHIFT_H, tzinfo=dt.timezone.utc), day=False)

def _yt_ledger(now=None):
    """The cell YT_QUOTA_LEDGER for YouTube's day of `now`: a ledger of another day starts again at 0 with no bucket exceeded."""
    led = _yt_json("YT_QUOTA_LEDGER"); today = yt_day(now)
    if led.get("day") != today: led = {"day": today, "main": 0, "search": 0, "upload": 0, "exceeded": {}}
    if not isinstance(led.get("exceeded"), dict): led["exceeded"] = {}
    return led

def _yt_flush(now=None):
    """Write the units counted in memory into the cell (at every spend of 50 or more, every upload and search, and at exit)."""
    if not _YT_PENDING: return None
    led = _yt_ledger(now)
    if _YT_PENDING.get("day") == led["day"]:
        for b in YT_BUCKETS: led[b] = int(led.get(b) or 0) + int(_YT_PENDING.get(b) or 0)
    _YT_PENDING.clear(); set_setting("YT_QUOTA_LEDGER", json.dumps(led, sort_keys=True))
    return led

def _yt_flush_at_exit():
    """atexit: the last units counted in memory reach the cell; at exit the store may be gone - then they are logged as lost, never raised."""
    try: _yt_flush()
    except Exception as e:
        with contextlib.suppress(Exception): log(f"YouTube quota ledger not written at exit ({scrub(e)[:80]})", "WARN")

atexit.register(_yt_flush_at_exit)

def yt_spend(bucket, units=None, what="", now=None):
    """Step 21: count one costly YouTube call BEFORE its request - `units` (None = YT_QUOTA_COSTS[what]) in `bucket`; a search is ALSO charged
    YT_SEARCH_MAIN_UNITS on main until YouTube's own search bucket is confirmed for this project. Returns the units counted in `bucket`."""
    if not S("YT_QUOTA_ON", bool): return 0
    if bucket not in YT_BUCKETS: raise ValueError(f"unknown YouTube quota bucket {bucket!r}")
    n = int(_yt_json("YT_QUOTA_COSTS").get(what, 0) if units is None else units)
    today = yt_day(now)
    if _YT_PENDING.get("day") != today: _YT_PENDING.clear(); _YT_PENDING["day"] = today
    _YT_PENDING[bucket] = _YT_PENDING.get(bucket, 0) + n
    if bucket == "search": _YT_PENDING["main"] = _YT_PENDING.get("main", 0) + S("YT_SEARCH_MAIN_UNITS", int)
    if n >= 50 or bucket in ("upload", "search"): _yt_flush(now)
    return n

def yt_count(bucket, now=None):
    """The day's units in `bucket`: the cell plus what is counted in memory."""
    led = _yt_ledger(now); p = _YT_PENDING if _YT_PENDING.get("day") == led["day"] else {}
    return int(led.get(bucket) or 0) + int(p.get(bucket) or 0)

def yt_left(bucket, now=None):
    """The bucket's limit (YT_QUOTA_BUCKETS) minus the day's count; a limit of 0 = counted, never gated: float("inf")."""
    lim = int(_yt_json("YT_QUOTA_BUCKETS").get(bucket) or 0)
    return float("inf") if lim <= 0 else lim - yt_count(bucket, now)

def yt_exceeded(bucket, now=None):
    """True when YouTube itself said quotaExceeded for `bucket` today (YouTube's day)."""
    return bool(S("YT_QUOTA_ON", bool)) and bucket in _yt_ledger(now)["exceeded"]

def yt_allowed(what, now=None):
    """Step 22: a research search runs only while its bucket has room AND main keeps YT_QUOTA_RESERVE for the day's publish chain; the upload
    and the publish chain are ALWAYS allowed unless YouTube itself said quotaExceeded for their bucket today."""
    if not S("YT_QUOTA_ON", bool): return True
    def left(b): return yt_left(b, now)
    def exceeded(b): return yt_exceeded(b, now)
    if what == "search": return left("search") > 0 and left("main") > S("YT_QUOTA_RESERVE", int) and not exceeded("search")
    return not exceeded("upload" if what == "upload" else "main")

def yt_seen(r, bucket="search", now=None, episode=None):
    """Step 22: the reply of an upload start, a search or a counted main write (a response, its JSON, or the error it raised). A 403 with
    quotaExceeded marks the bucket for YouTube's day and alarms once (yt_quota). True when it marked."""
    if not S("YT_QUOTA_ON", bool) or r is None: return False
    if isinstance(r, dict):
        err = r.get("error") if isinstance(r.get("error"), dict) else {}
        r = _Reply(int(err.get("code") or 0), json.dumps(r))
    elif not hasattr(r, "status_code"):
        r = r.response if getattr(r, "response", None) is not None else _Reply(0, str(r))
    if r.status_code == 403 and "quotaExceeded" in r.text: return _yt_mark(bucket, now, episode)
    return False

def _yt_mark(bucket, now=None, episode=None):
    """YouTube said quotaExceeded for `bucket`: recorded for its day; the first time that day ONE yt_quota card (which bucket, when it starts
    again, what waits)."""
    _yt_flush(now); led = _yt_ledger(now); first = bucket not in led["exceeded"]
    led["exceeded"][bucket] = iso(now or now_utc()); set_setting("YT_QUOTA_LEDGER", json.dumps(led, sort_keys=True))
    log(f"YouTube said quotaExceeded for the {bucket} bucket - it starts again at {yt_reset()}", "WARN", episode)
    if first: alarm_kind("yt_quota", f"YouTube's {bucket} quota is used up for today; it starts again at {yt_reset()}; {_YT_WAITS.get(bucket, 'its calls wait')}", episode)
    return True


# ------------------------------------------------------------------ S8 steps 23-25 (T-DR-8b): the store (V10), the keys (K2, K3), the Graph versions (V8, V9)
def on_cached(key="DRIFT_ON"):
    """A switch read from MEMORY only (core's last-read Settings): the alarm of a dead Google must not wait on the dead Sheet. Nothing in memory =
    the cell's default (DRIFT_ON / DRIFT_PROBES_ON: TRUE) - the alarm goes; a FALSE read earlier in this process keeps the older behaviour."""
    from whatifs import core as C
    c = C._settings_cache if isinstance(C._settings_cache, dict) else {}
    return str(c.get(key, C.DEFAULTS[key][0])).strip().upper() in ("TRUE", "YES", "1", "ON")

def probe_store():
    """Book row V10 (daily, free): the Sheets store itself - ONE store().rows("Settings"), before anything else of the daily run reads it.
    Readable = "ok"; unreadable = "changed" AND the alarm that needs no Google (notify.out_of_band "sheets_dead", once a day): no Setting,
    no card and no mail can carry it."""
    try:
        store().rows("Settings"); return "ok", "the Settings tab was read"
    except Exception as e:
        why = f"the Google Sheet (the whole store) cannot be read ({scrub(e)[:120]}): no Setting, card or mail works until it answers; the pipeline reads it again by itself on its next run"      # JOB 38 (G12c, item 630): never a Claude session
        NT.out_of_band("sheets_dead", why); return "changed", why

TOKEN_KEYS = ("GH_MERGE_TOKEN", "META_TOKEN", "WA_TOKEN")      # step 24, book row K2 (the Meta Page key is K3's: probe_page_key)
WORKER_COPY = {"WA_TOKEN": ", and at Cloudflare too (Worker re-relay, Settings, secret WA_TOKEN: the alarm outside GitHub writes with it)"}      # OUTSIDE 1

def _gh_get(token):
    """GitHub's rate_limit read with the token (free): (status code, the reply's headers, lower-case). Fake mode never looks live."""
    import requests
    from whatifs.core import FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.get("https://api.github.com/rate_limit", headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, timeout=30)
    return r.status_code, {str(k).lower(): v for k, v in r.headers.items()}

def _meta_debug(token):
    """Meta's debug_token on the token itself (free): (status code, its `data`). The token goes only into the request Meta's endpoint asks for."""
    import requests
    from whatifs.core import FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.get(f"https://graph.facebook.com/{S('META_GRAPH_VERSION')}/debug_token", params={"input_token": token, "access_token": token}, timeout=30)
    try: d = (r.json() or {}).get("data")
    except ValueError: d = None
    return r.status_code, d if isinstance(d, dict) else {}

def _token_end(key, gh, meta):
    """("read" | "invalid" | "blind", end date YYYY-MM-DD or "", why) for one key. GitHub: the reply header github-authentication-token-expiration
    (CONFIRM; none = the token has no end date). Meta: is_valid, and the EARLIER of expires_at / data_access_expires_at (CONFIRM; 0 = never)."""
    tok = env(key)
    if key.startswith("GH_"):
        code, h = gh(tok)
        if code != 200: return "blind", "", f"GitHub answered {code}"
        return "read", str((h or {}).get("github-authentication-token-expiration") or "").strip()[:10], ""
    code, d = meta(tok)
    if code != 200 or "is_valid" not in (d or {}): return "blind", "", f"Meta's debug_token answered {code}"
    if not d.get("is_valid"): return "invalid", "", ""
    ends = sorted(int(d.get(f) or 0) for f in ("expires_at", "data_access_expires_at") if int(d.get(f) or 0) > 0)
    return "read", dt.datetime.fromtimestamp(ends[0], dt.timezone.utc).strftime("%Y-%m-%d") if ends else "", ""

def probe_tokens(keys=TOKEN_KEYS, gh=None, meta=None):
    """Step 24 (book row K2, weekly, free): every SET key of `keys` is read where it was made - its end date goes onto its Expiry_Calendar row
    (caretaker.expiry_check cards it at 14 and 3 days); a key read with NO end date tags its row noend (review change 12: caretaker.mark_noend);
    a Meta key no longer valid = "changed" -> the alarm `expiry` at tier "now" at once (run -> alarm, TIERS). No key reaches a log or a note."""
    from whatifs import caretaker as CT
    gh, meta = gh or _gh_get, meta or _meta_debug
    st = store(); rows = {CT.row_key(r.get("item")): r for r in st.rows("Expiry_Calendar")}
    read, bad, blind = [], [], []
    for k in keys:
        if not env(k): continue
        try: how, end, why = _token_end(k, gh, meta)
        except Exception as e: how, end, why = "blind", "", scrub(e)[:80]
        if how == "blind": blind.append(f"{k}: {why}"); continue
        if how == "invalid": bad.append(k); continue
        read.append(k); r = rows.get(k)
        if r is None: continue
        if end and r.get("expires") != end: st.update("Expiry_Calendar", "item", r["item"], {"expires": end})
        elif not end and "noend" not in str(r.get("reminded") or "").split(","): CT.mark_noend(st, r)
    if bad: return "changed", "; ".join(f"{k} is no longer valid at Meta - make it again: {(rows.get(k) or {}).get('renew') or 'Business Settings -> System users'}{WORKER_COPY.get(k, '')}" for k in bad)
    if not read: return "blind", "; ".join(blind) or f"no key of {', '.join(keys)} is set here"
    return "ok", f"read {', '.join(read)}" + (f"; blind: {'; '.join(blind)}" if blind else "")

def probe_page_key(gh=None, meta=None):
    """Book row K3 (weekly, free): probe_tokens on the Meta Page key (META_PAGE_KEY) alone."""
    return probe_tokens(("META_PAGE_KEY",), gh, meta)

# ---------------- the machine under the code (SAFECHANGE 4, 22 Dec 2026): rows R1 and R2, weekly, free
def _free_page(url):
    """One free page as text; fake mode never looks live (the book's canned answer stands in)."""
    import requests
    from whatifs.core import FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.get(url, timeout=30); r.raise_for_status(); return r.text

def machine_ends(get=None):
    """{part: its last supported day, "" = no day is said yet}: the image and the Python every job names, and the Node version GitHub's own actions run on (read in their files)."""
    from tools import newest as NW
    get = get or _free_page; here = NW.current(); day = lambda rows, k, v, e: str(next(r for r in rows if str(r[k]) == v).get(e) or "").replace("False", "")
    node = min(int(re.search(r"using:\s*['\"]?node(\d+)", get(f"https://raw.githubusercontent.com/{a}/v{v}/action.yml")).group(1)) for a, v in here["actions"].items())
    return {here["image"]: day(json.loads(get("https://endoflife.date/api/v1/products/github-actions-runner-images"))["result"]["releases"], "name", here["image"], "eolFrom"),
            f"Python {here['python']}": day(json.loads(get("https://endoflife.date/api/python.json")), "cycle", here["python"], "eol"),
            f"Node {node} under GitHub's actions": day(json.loads(get("https://endoflife.date/api/nodejs.json")), "cycle", str(node), "eol")}

def probe_machine(now=None):
    """Book row R1: the end dates of the machine's parts. One nearer than newest.SOON_DAYS starts the monthly trial now (its first green then makes the offer); nearer than 30 days and still
    not moved = "changed", ONE card."""
    from tools import newest as NW
    from whatifs import builds as BLD
    now = now or now_utc()
    if not S("NEWEST_ON", bool): return "ok", "not looked at (NEWEST_ON is FALSE)"
    ends = machine_ends(); left = sorted(((dt.date.fromisoformat(d) - now.date()).days, k, d) for k, d in ends.items() if d)
    note = "; ".join(f"{k}: " + (f"supported until {d}" if d else "no end said") for k, d in ends.items())
    if not left or left[0][0] >= NW.SOON_DAYS: return "ok", note
    if not str(NW.last_run().get("created_at") or "").startswith(f"{now:%Y-%m}"): BLD.dispatch(NW.TRIAL, {})
    n, k, d = left[0]
    if n < 30 and not any(str(r.get("dedupe_key") or "").startswith("drift|R1|changed|") for r in store().rows("Owner_Actions")):
        return "changed", f"{k} is supported until {d}, and the newest parts have not been taken yet (the free trial was red, or its change waits for your Merge). The jobs run on as they are; order a build for it"
    return "ok", note

def probe_packages(now=None):
    """Book row R2: does the monthly trial of the newest packages still run? Its last answer is the note (red = noted, nothing changes); none for 45 days = blind."""
    from tools import newest as NW
    now = now or now_utc()
    if not S("NEWEST_ON", bool): return "ok", "not looked at (NEWEST_ON is FALSE)"
    r = NW.last_run(); day = str(r.get("created_at") or "")[:10]
    if (now.date() - dt.date.fromisoformat(max(day, NW.made()))).days > 45: return "blind", f"the monthly trial of the newest parts has not run since {day or NW.made()}"
    return "ok", f"packages of {NW.made()}; the last trial" + (f" ({day}): " + {"success": "green", "failure": "red - noted, nothing changes"}.get(str(r.get("conclusion")), "no answer yet") if day else ": none yet")

GRAPH_VERSION_ENDS = {"v21.0": "2027-01-21", "v24.0": "2028-02-18", "v27.0": ""}   # step 25: Meta's Graph changelog "Updated: Oct 29, 2026" (memo source 3); "" = no end announced (TBD)
GRAPH_CELLS = (("META_GRAPH_VERSION", "Facebook / Instagram"), ("WA_GRAPH_VERSION", "WhatsApp"))      # both cells stay (the WhatsApp flip of manage.py was deliberate)

def graph_rows():
    """Step 25: one Expiry_Calendar row per Graph cell - "Meta Graph <version> (Facebook / Instagram)" and "... (WhatsApp)" with the end date of
    the version the cell holds; a version Meta announced no end for is tagged noend (the changelog page and probe_graph watch it)."""
    out = []
    for cell, who in GRAPH_CELLS:
        v = S(cell); end = GRAPH_VERSION_ENDS.get(v, "")
        renew = (f"move the cell {cell} to a newer Graph version (a build reads Meta's changelog)" if end else
                 f"no end date announced by Meta for {v} (changelog of 29 Oct 2026); the changelog page and the served-version probe watch it")
        out.append({"item": f"Meta Graph {v} ({who})", "expires": end, "renew": renew, "reminded": "noend" if v in GRAPH_VERSION_ENDS and not end else ""})
    return out

def _graph_get(version):
    """One GET on a Graph version with NO key (free; Meta answers an error and its headers still name the version that served it - CONFIRM):
    (status code, the reply's headers, lower-case). Fake mode never looks live."""
    import requests
    from whatifs.core import FAKE
    if FAKE: raise RuntimeError("fake mode: no live look")
    r = requests.get(f"https://graph.facebook.com/{version}/me", timeout=30)
    return r.status_code, {str(k).lower(): v for k, v in r.headers.items()}

def probe_graph(cell="META_GRAPH_VERSION", get=None):
    """Step 25 (book row V8 = META_GRAPH_VERSION; V9 = WA_GRAPH_VERSION through probe_graph_wa; weekly, free): Meta's reply header
    facebook-api-version (CONFIRM) names the version it really served - another one than the cell = "changed" (Meta moved an expired version
    on by itself); no header = "blind", never "ok". Neither cell is moved by code."""
    want = S(cell); code, h = (get or _graph_get)(want)
    served = str((h or {}).get("facebook-api-version") or "").strip()
    if served and served != want: return "changed", f"{cell} asks {want}, Meta answered {served}"
    if not served: return "blind", f"Meta's reply ({code}) to {want} named no version"
    return "ok", f"{cell} {want} is served"

def probe_graph_wa(get=None):
    """Book row V9 (weekly, free): probe_graph on the WhatsApp cell."""
    return probe_graph("WA_GRAPH_VERSION", get)

# ---------------- S9 (v12 DRIFT step 26-27): the watchers that exist (sweep W1, T1, T2)
def probe_watch():
    """Step 26 (book row W1, weekly, free): facts_watch.run - the change-log pages' fingerprints. It sends its own cards (a changed page: platform_change;
    a page unread twice in a row: watch_blind), so the probe answers "ok" with the count ("k of N not read" when some failed); "blind" when no page is set or none could be read (CR-DRIFT 2); WAIT while FACTS_WATCH_ON is FALSE (RULINGS_DRIFT12 1) or a release is near (any later day looks)."""
    from whatifs import facts_watch as FW, orchestra as OR
    if not S("FACTS_WATCH_ON", bool): return WAIT      # RULINGS_DRIFT12 1: the watch switched off is no look - nothing is written (RULINGS_U3g 4), never "ok", never blind
    if not OR.heavy_allowed(what="weekly watch"): return WAIT
    changed = FW.run()
    urls = [u.strip() for u in str(S("FACTS_WATCH_URLS") or "").split(",") if u.strip()]
    try: fw = json.loads(S("FACTS_WATCH_STATE") or "{}")
    except ValueError: fw = {}
    unread = [u for u in urls if int((fw.get(u) or {}).get("blind") or 0)]
    if not urls: return "blind", "no page is set to watch (FACTS_WATCH_URLS is empty)"
    if len(unread) == len(urls): return "blind", f"none of the {len(urls)} watched pages could be read"      # CR-DRIFT 2: a look that read nothing is blind, never ok
    return "ok", (f"{len(changed)} watched page(s) changed" if changed else "the watched pages were looked at") + (f"; {len(unread)} of {len(urls)} not read" if unread else "")

def cast_voices():
    """{the character's name: its voice, lower case} for every Cast row (active or not) that names a voice."""
    from whatifs import cast as CAST
    store().rows("Cast")      # CR-DRIFT 3: a Cast read that fails raises HERE (run's except makes T1 blind) - CAST.rows' safe_rows would answer [] = "every voice is listed"
    return {str(r.get("display_name") or r.get("id")).strip(): str(r["voice"]).strip().lower() for r in CAST.rows(active_only=False)}

def kokoro_revision():
    """The revision of the Kokoro weights in use: the cell KOKORO_REVISION when set, else the one the Hugging Face cache holds ("" when none is cached)."""
    rev = str(S("KOKORO_REVISION") or "").strip()
    if rev: return rev
    base = os.environ.get("HF_HUB_CACHE") or os.path.join(os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface"), "hub")
    try:
        with open(os.path.join(base, "models--hexgrad--Kokoro-82M", "refs", "main"), encoding="utf-8") as f: return f.read().strip()[:40]
    except OSError: return ""

def probe_voices(listed=None):
    """Step 27 (book row T1, weekly, free: the voice LIST only - never a test line, and NOT tts_gemini.voice_check(probe=False), which writes the Voice_Check tab
    with synth_ok FALSE rows): a cast voice that is gone from the live list = "changed" (alarm voice_gone, tier now: which character, that Kokoro's recipe
    speaks for it meanwhile). A list that cannot be read, or comes back empty, is "blind" - never "gone". T2: a changed Kokoro weights revision is told once."""
    try:
        if listed is None:
            from whatifs import tts_gemini as TG
            listed = TG.list_voices()
    except Exception as e: return "blind", f"the live voice list could not be read: {scrub(e)[:100]}"
    live = {str(k).lower() for v in (listed or []) for k in (v.get("id"), v.get("display_name")) if k}
    if not live: return "blind", "the live voice list came back empty"
    gone = [c for c, v in cast_voices().items() if v not in live]
    rev = kokoro_revision(); seen = str(S("KOKORO_SEEN") or "")
    if rev and rev != seen:
        if seen and not str(S("KOKORO_REVISION") or "").strip():      # RULINGS_U3g 3: a revision he set himself is never told back to him as a change
            NT.send("api_drift", f"The Kokoro voice weights changed upload ({seen[:12]} -> {rev[:12]}); the free stand-in voices may sound different. To keep the old sound, put the old version back on the line KOKORO_REVISION in your Sheet's Settings tab.",
                    [("Noted", "NOTED")], tier="week", default="noted", expires_h=24 * 7, dedupe_key=f"drift|T2|{rev}")
        set_setting("KOKORO_SEEN", rev)                                # RULINGS_U3g 3: recorded only after the card is written - a failed send is tried again next week
    if gone: return "changed", f"{', '.join(gone[:5])}: gone from the live voice list; Kokoro's recipe speaks for {'it' if len(gone) == 1 else 'them'} meanwhile"
    return "ok", f"every cast voice is on the live list ({len(live)} names)"

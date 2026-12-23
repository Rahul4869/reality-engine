"""Keeps the channel safe and the owner informed without noise (policy rescue and related watch duties). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import csv, datetime as dt, html, io, json, os, re, statistics, zipfile
from whatifs.core import S, log, store, iso, now_utc, parse_iso, TABS, FAKE, scrub, set_setting, env

EXPIRY_SEED = [("Anthropic key balance check", "2026-12-10", "Check the pipeline's Anthropic key still has a prepaid balance"),      # item 630 (TOOLS I3): was a row named after a Claude plan
               ("Google AI Pro (Jio)", "2028-03-13", "Keep the Jio plan active; renew AI Pro or remove GEMINI_CREDIT_USD_MONTH"),
               ("GitHub merge key (GH_MERGE_TOKEN)", "", "GitHub -> Settings -> Developer settings -> Fine-grained tokens -> Regenerate; paste as the secret"),
               ("Relay key (GH_DISPATCH_TOKEN, Cloudflare)", "", "Regenerate the fine-grained token; paste into the Cloudflare Worker secret"),
               ("Meta WhatsApp token (WA_TOKEN)", "", "Business Settings -> System users -> Generate token; paste as the secret"),
               ("Meta Page key (META_PAGE_KEY)", "", "Business Settings -> System users -> Generate token with the Page's rights; paste as the secret"),   # v12 DRIFT S8 step 24
               ("Google sign-in (G_REFRESH)", "", "Google Sign-in link 1 again; for good: the consent screen In production")]      # = preflight.SIGNIN_ITEM

# ------------------------------------------------------------------ Policy Rescue
def cadence_words():
    """The channel's real output, read from the settings (a prompt must describe the channel as it is, not as it once was)."""
    from whatifs import governor as G
    n = G.long_videos_per_week(); sh = max(0, S("SHORTS_PER_WEEK", int)) if S("SHORTS_TRACK_ON", bool) else 0          # v12 V2c-b: the cadence is set in weeks
    return "about " + str(n) + (" long video" if n == 1 else " long videos") + " and " + str(sh) + " Shorts a week"

def policy_rescue(items):
    from whatifs import notify as NT
    note = ""
    try:
        from whatifs.models import ask
        note = str(ask("policy_rescue", "You protect a faceless, AI-assisted science YouTube channel with original scripts, recurring characters, honest AI labels and "
                       + cadence_words() + ". In 4 short plain sentences: what this platform change means for it, what to change, and whether "
                       "to stay paused. No jargon.", json.dumps(items)[:4000], want_json=False, max_tokens=500, fake_key="policy_rescue") or "").strip()[:900]
    except Exception as e: log(f"policy impact note skipped: {scrub(e)[:100]}", "WARN")
    return NT.send("policy", "Platform policy change found (publishing paused 7 days): " + "; ".join(html.escape(str(i.get("change"))[:160], quote=False) for i in items) + (f"<br><b>What it means:</b> {html.escape(note, quote=False)}" if note else ""),      # AF-L7c (M9): the model's words are text, never markup
                   [("Discuss", "DISCUSS policy"), ("Build fix", "BUILDFIX policy"), ("Resume now", "RESUME")], tier="now", urgent=True,
                   default="stays paused until the date in Settings", expires_h=24 * 7, dedupe_key="policy|" + now_utc().strftime("%Y-%m-%d"))

def _policy_answer(row, choice):
    c = str(choice).upper()
    if c == "RESUME":
        from whatifs.manage import paused
        if paused(): set_setting("RESUMED_AT", now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"))      # K2: only a Resume that ends a pause (a late tap on an old card forgives nothing)
        set_setting("PAUSED_UNTIL", ""); set_setting("PAUSED", "FALSE"); return "resumed"
    if c == "PAUSE":                                                      # U3Q-320: the untold finding's card on a running channel - his tap holds it 7 days, as guardian would have
        from whatifs.manage import hold_scheduled
        set_setting("PAUSED_UNTIL", (now_utc() + dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")); return f"paused 7 days ({hold_scheduled('policy watch')} scheduled video(s) held)"
    if c.startswith("BUILDFIX"):
        from whatifs.builds import request_build, said
        return "fix build started" if request_build("POLICY FIX: " + str(row.get("text", ""))[:3000] + " Adapt the pipeline so it complies; keep every K-rule; tests.", "feature") else said(False)
    return "recorded"

# ------------------------------------------------------------------ Expiry calendar
def ensure_expiry_seed():
    st = store(); have = {r.get("item") for r in st.rows("Expiry_Calendar")}
    new = [{"item": n, "expires": d, "renew": r, "reminded": ""} for n, d, r in EXPIRY_SEED if n not in have]
    if S("DRIFT_ON", bool):                                   # v12 DRIFT S8 step 25: each Meta Graph cell's version with its end date
        from whatifs import drift as DR
        new += [r for r in DR.graph_rows() if r["item"] not in have]
    if new: st.append("Expiry_Calendar", new)

# item 630 (TOOLS I3): rows the pipeline no longer uses - never reminded, never asked, never on his panel; kept in his Sheet (nothing is deleted)
RETIRED_KEYS = ("CC_OAUTH_TOKEN",)
RETIRED_ITEMS = ("Claude Max plan (back to Pro)",)      # the old name of "Anthropic key balance check" (a filter, never shown)

def retired(item):
    """A calendar row of a key or a plan the pipeline no longer rests on (RETIRED_KEYS, RETIRED_ITEMS): it is skipped everywhere."""
    return str(item or "") in RETIRED_ITEMS or row_key(item) in RETIRED_KEYS

READ_BY_PROBE = ("GH_MERGE_TOKEN", "META_PAGE_KEY", "META_TOKEN", "WA_TOKEN", "G_REFRESH")   # v12 DRIFT S8 step 24: keys a probe dates (drift.probe_tokens; G_REFRESH by preflight.signin_dated)
_ROW_KEY = re.compile(r"\(([A-Z][A-Z0-9_]+)")

def row_key(item):
    """The key a calendar row is about: "GitHub merge key (GH_MERGE_TOKEN)" -> GH_MERGE_TOKEN; a row of no key -> ""."""
    m = _ROW_KEY.search(str(item or "")); return m.group(1) if m else ""

def mark_noend(st, r, now=None):
    """v12 DRIFT S8 (review change 12): a probe READ the key and found no end date - its row gets the tag noend, no date, and "no end date (read
    <day>); " before its renew text (an earlier such note replaced)."""
    day = (now or now_utc()).strftime("%Y-%m-%d"); tags = [x for x in str(r.get("reminded") or "").split(",") if x]
    renew = re.sub(r"^no end date \(read [0-9-]+\); ", "", str(r.get("renew") or ""))
    st.update("Expiry_Calendar", "item", r["item"], {"expires": "", "reminded": ",".join(tags + ([] if "noend" in tags else ["noend"])), "renew": f"no end date (read {day}); {renew}"})

def _undated(st, r, NT):
    """v12 DRIFT S8 step 24: a calendar row WITHOUT a date that no probe could date sends ONE card ever (tag nodate, kind token_undated) - before
    this it could never alarm. Skipped: a row tagged noend (read: no end) or nodate (asked once); a key a probe reads while it is set (it dates the
    row or tags it noend); DRIFT_ON FALSE (the older behaviour). GH_DISPATCH_TOKEN cannot be read from here (a retired row is never asked: retired). Returns the cards sent."""
    tags = [x for x in str(r.get("reminded") or "").split(",") if x]
    if not S("DRIFT_ON", bool) or {"noend", "nodate"} & set(tags) or not r.get("item"): return []
    k = row_key(r["item"])
    if k in READ_BY_PROBE and os.environ.get(k): return []
    st.update("Expiry_Calendar", "item", r["item"], {"reminded": ",".join(tags + ["nodate"])}); return [f"{r['item']}:nodate"]      # TOOLS PART B W3: told on ONE card (`_undated_card`)

UNDATED_KEY = "expiry|nodate|"      # TOOLS PART B W3: the one card of the keys with no end date

def _undated_card(st, items, NT, now):
    """TOOLS PART B W3 (item 638: nothing piles up): the keys a pass found with no end date, on ONE card that lists them (asked once, as each row's
    tag nodate says); the card leaves by itself once no key it could list waits for a date (`expiry_check`)."""
    if items:
        NT.send("token_undated", "These keys have no end date on record, so no reminder can come before one stops: " + "; ".join(items) + ". Where each was made, "
                "it shows its end date: type it in your Sheet's Expiry_Calendar tab, beside the key, under 'expires' (as 2027-01-31).", tier="week",
                default="it is asked once, never again", expires_h=168, dedupe_key=UNDATED_KEY + now.strftime("%Y-%m-%d"))
        return
    waits = [r for r in st.rows("Expiry_Calendar") if not retired(r.get("item")) and not str(r.get("expires") or "").strip()
             and "nodate" in str(r.get("reminded") or "").split(",") and "noend" not in str(r.get("reminded") or "").split(",")]
    if not waits: NT.close_key(UNDATED_KEY, "every key on it has its end date", prefix=True)

def expiry_check(now=None):
    """14 days before = 'week' card; 3 days before = 'now' card (urgent); each once. Returns the cards sent."""
    from whatifs import notify as NT
    now = now or now_utc(); st = store(); sent = []; und = []
    for r in st.rows("Expiry_Calendar"):
        if retired(r.get("item")): continue                                  # item 630 (TOOLS I3): nothing asks him for a plan token again
        try: d = dt.date.fromisoformat(str(r.get("expires") or ""))
        except ValueError: und += _undated(st, r, NT); continue
        left = (d - now.date()).days; done = str(r.get("reminded") or "")
        if renewed(r): continue                                                # FACE2 F6: his Done on this date's card - no further card for this date
        for days, tier, tag in ((14, "week", "14"), (3, "now", "3")):
            if 0 <= left <= days and tag not in done.split(","):
                NT.send("expiry", f"{r['item']} expires on {d:%d %b %Y} ({left} days). How to renew: {r.get('renew', '')}", [("Done", "RENEWED")], tier=tier, urgent=tier == "now",
                        default="reminder again nearer the date" if tier == "week" else "it may stop working on that day", expires_h=72, dedupe_key=f"expiry|{r['item']}|{tag}")
                st.update("Expiry_Calendar", "item", r["item"], {"reminded": ",".join([x for x in done.split(",") if x] + [tag])}); sent.append(f"{r['item']}:{tag}")
                break
    _undated_card(st, [x.rsplit(":", 1)[0] for x in und], NT, now)      # TOOLS PART B W3: ONE card for every key of this pass with no end date
    return sent + und

def renewed(r):
    """FACE2 F6: True when his Done ("RENEWED") was given for the date this calendar row holds now (tag renewed:<date>); a new date typed in its
    row brings its reminders back."""
    return f"renewed:{str(r.get('expires') or '').strip()}" in str(r.get("reminded") or "").split(",")

def _expiry_answer(row, choice):
    """FACE2 F6: his "Done" on an expiry card is heard: its Expiry_Calendar row is tagged renewed for the date it showed (expiry_check sends no
    further card for it, the urgent 3-day one included; the keys line and the health list move on) and the item's other open expiry cards close."""
    if str(choice).strip().upper() != "RENEWED": return "recorded"
    from whatifs import notify as NT
    item = str(row.get("dedupe_key") or "")[len("expiry|"):].rsplit("|", 1)[0]; st = store()
    r = next((x for x in st.rows("Expiry_Calendar") if x.get("item") == item), None)
    if not r: return "recorded"
    tags = [x for x in str(r.get("reminded") or "").split(",") if x]
    if not renewed(r): st.update("Expiry_Calendar", "item", item, {"reminded": ",".join(tags + [f"renewed:{str(r.get('expires') or '').strip()}"])})
    NT.close_key(f"expiry|{item}|", "you renewed it", prefix=True)
    return f"noted: {item} is renewed"

# ------------------------------------------------------------------ Weekly backup
# Developer Policies III.E.4: other channels' numbers are stored 30 days at most, and a zip is kept BACKUP_KEEP weeks - so what holds them never goes
# into one. These tabs are left out whole; of two more, _ours_only takes their part out. The Sheet itself is not touched here (smallwatch.purge does that).
BACKUP_LEFT_OUT = ("Demand_Signals", "Small_Watch", "Obs_Pairs", "Outlier_Lab", "Trend_Brief", "Technique_Library", "Research_Brief")

def _ours_only(tab, row):
    """The row as a zip may hold it, None when none of it may: a bench premise keeps of its demand only the viewer's comment it answers (the video,
    multiple, median and search score are others' figures); an agenda question about an outlier video (its id and title) is left out."""
    if tab == "Research_Agenda" and str(row.get("source")) == "outlier": return None
    if tab in ("Candidates", "Memos", "Playbook", "Owner_Briefs"):      # smallwatch.PURGE's cut, whatever the row's age: a zip outlives 21 days
        from whatifs import smallwatch as SW
        row = dict(row, **SW.cut(tab, row))
    if tab == "Premise_Bench" and str(row.get("demand_json") or "").strip():
        try: cid = json.loads(row["demand_json"]).get("comment_id")
        except (ValueError, AttributeError): cid = None
        row = dict(row, demand_json=json.dumps({"comment_id": cid}) if cid else "")
    return row

def _plus(n, row, cols):
    """[rows, filled cells] of a tab with one row more (the open rows, row 17): what a backup is counted by."""
    n = n or [0, 0]; return [n[0] + 1, n[1] + sum(1 for k in cols if str(row.get(k, "")) not in ("", "None"))]

def rebuild(path, st):
    """Writes every tab of a backup zip into the EMPTY store `st` and returns what then stands in it: {tab: [rows, filled cells]}. The proof uses a file of its own; a lost Sheet is brought back with it too."""
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            tab = n[:-4]
            if tab in TABS: st.append(tab, list(csv.DictReader(io.StringIO(z.read(n).decode("utf-8"), newline=""))))
    out = {}
    for tab, cols in TABS.items():
        for r in st.rows(tab): out[tab] = _plus(out.get(tab), r, cols)
    return out

def backup_proof(now=None):
    """The open rows, row 17 (23 Dec 2026): a backup nobody ever opened is no backup. Once a month the newest one is read back, rebuilt into an empty store and counted against what was written; a
    difference (or a file that does not come back) = one card, and each later week asks again until one is whole. Never raises; the real Sheet is only read. Returns "whole", "not whole" or ""."""
    from whatifs import core as C, notify as NT, publish as PUB
    if not S("BACKUP_PROOF_ON", bool): return ""
    month = f"{now or now_utc():%Y-%m}"
    if S("BACKUP_PROVEN").startswith(month + "|") and S("BACKUP_PROVEN").endswith("|whole"): return ""
    b = next((r for r in reversed(store().rows("Backups")) if str(r.get("counts") or "").strip()), None)
    if not b: return ""
    work = os.environ.get("WI_WORK", "work"); path = os.path.join(work, "proof_" + b["name"]); again = os.path.join(work, "proof_store.json")
    try:
        os.makedirs(work, exist_ok=True)
        if os.path.exists(again): os.remove(again)
        got = rebuild(os.path.join(work, b["name"]) if FAKE else PUB.drive_download(b["file"], path), C.LocalStore(again)); want = json.loads(b["counts"]); bad = sorted(t for t in {*want, *got} if want.get(t) != got.get(t))
        why = f"{len(bad)} tab(s) came back different, the first is {bad[0]}" if bad else ""
    except Exception as e: log(f"the backup {b['name']} was not read back: {scrub(e)[:140]}", "WARN"); why = "the file did not come back whole from Google Drive"
    finally:
        for p in (path, again):
            if os.path.exists(p): os.remove(p)
    set_setting("BACKUP_PROVEN", f"{month}|{b['name']}|{'not whole' if why else 'whole'}")
    if not why: NT.close_key("backup_bad|", "a newer backup is whole", prefix=True); log(f"the backup {b['name']} was rebuilt and counted: whole"); return "whole"
    NT.send("backup_bad", f"The weekly backup of your Google Sheet is not whole: {why}. Your Sheet itself is fine. Make a copy of it now by hand (File, then Make a copy); the next weekly backup is tested again.",
            [("Done", "OK")], tier="week", default="the next weekly backup is tested", expires_h=24 * 8, dedupe_key=f"backup_bad|{b['name']}")
    return "not whole"

def backup(now=None):
    """Every tab as CSV in one zip but the private chat and what holds other channels' figures (BACKUP_LEFT_OUT, _ours_only), uploaded privately to
    Drive; the newest BACKUP_KEEP kept (older ones deleted). Returns the file name or ''."""
    if not S("SHEET_BACKUP_ON", bool): return ""
    now = now or now_utc(); name = f"reality_engine_backup_{now:%G-W%V}.zip"; st = store()
    if any(r.get("name") == name for r in st.rows("Backups")): return ""
    buf = io.BytesIO(); counts = {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for tab, cols in TABS.items():
            if tab in ("WA_Chat",) or tab in BACKUP_LEFT_OUT: continue      # the private chat is not copied around; others' figures neither
            s = io.StringIO(); w = csv.DictWriter(s, fieldnames=list(cols), extrasaction="ignore"); w.writeheader()
            for r in st.rows(tab):
                r = _ours_only(tab, r)
                if r is not None: w.writerow({k: r.get(k, "") for k in cols}); counts[tab] = _plus(counts.get(tab), r, cols)
            z.writestr(f"{tab}.csv", s.getvalue())
    path = os.path.join(os.environ.get("WI_WORK", "work"), name); os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "wb").write(buf.getvalue())
    fid = "FAKE_" + name
    if not FAKE:
        from whatifs import publish as PUB
        fid, _url = PUB.drive_upload(path, name, public=False)
    st.append("Backups", [{"ts": iso(), "name": name, "file": fid, "counts": json.dumps(counts, separators=(",", ":"))}])
    rows = st.rows("Backups"); keep = S("BACKUP_KEEP", int)
    for old in rows[:-keep] if len(rows) > keep else []:
        if not FAKE and str(old.get("file", "")).strip() and not str(old.get("file")).startswith("FAKE"):
            try:
                from whatifs import publish as PUB; PUB.drive_delete(old["file"])
            except Exception as e: log(f"old backup not deleted: {scrub(e)[:80]}", "WARN")
        st.update("Backups", "name", old["name"], {"file": "deleted"})
    log(f"Sheet backup saved ({name})"); return name

# ------------------------------------------------------------------ Ends that nobody sees (the open rows, row 13, 23 Dec 2026)
SHEET_MOST, SHEET_WARN = 20_000_000, 8_000_000      # Google's own limit for one Sheet: 20 million cells or 100 MB, whichever comes first (support.google.com/drive/answer/37603, read 22 Dec 2026); 8 million cells of our words are near the 100 MB

def sheet_room(now=None):
    """Once a month, free: how many cells the Sheet holds. From SHEET_WARN one card names the fullest tab; it leaves by itself once there is room. A failed read is asked again the next day."""
    from whatifs import notify as NT
    now = now or now_utc(); month = now.strftime("%Y-%m")
    if S("SHEET_ROOM_MONTH") == month: return 0
    try: tabs = store().cell_counts(); n = sum(tabs.values())
    except Exception as e: log(f"the Sheet's size could not be read: {scrub(e)[:100]}", "WARN"); return 0
    set_setting("SHEET_ROOM_MONTH", month)
    if n < SHEET_WARN: NT.close_key("sheet_full|", "the Sheet has room", prefix=True); return n
    big = max(tabs, key=tabs.get)
    NT.send("sheet_full", f"Your Google Sheet holds {n / 1e6:.1f} million cells. Google stops it at {SHEET_MOST // 1_000_000} million cells or 100 MB, and then nothing can be written any more. The fullest tab is {big} ({tabs[big] / 1e6:.1f} million): "
            "make a copy of the Sheet for your records, then delete the oldest rows of that tab.", [("Done", "OK")], tier="week", default="you are reminded next month", expires_h=24 * 28, dedupe_key=f"sheet_full|{month}")
    return n

def yearly_look(now=None):
    """Once a year ONE mail: the three things only he can look at, because no free read shows them to us. Never in a pause: it then waits for the first day after it."""
    from whatifs import notify as NT
    from whatifs.manage import paused
    now = now or now_utc(); y = now.strftime("%Y")
    if S("YEARLY_LOOK_YEAR") == y or paused(): return ""
    text = ("Three things only you can look at, once a year. 1. YouTube Studio, Content, column Restrictions: a copyright claim that blocks nothing is shown only there, and it can take a film's money. "
            "2. The bank card at Google, Anthropic, ElevenLabs and fal: its end date, before it ends. 3. The recovery phone and recovery e-mail of the Google account that owns the channel: whoever loses them loses the channel.")
    r = NT.mail("yearly_look", "Three things only you can look at", f"<p>{html.escape(text)}</p>", dedupe_key=f"yearly_look|{y}", text=text)
    set_setting("YEARLY_LOOK_YEAR", y); return r

def log_card(path):
    """The last rows, order 9 a (23 Dec 2026): what the month's look through our public job logs and stored files found (tools/logscan.py: {month, read, unread, finds: [{run, file, line, name}]}), on
    ONE card a month with what to do: the page's logs away, and a found key made new. Nothing found = nothing sent. The found text itself is never here: the reader never writes it down."""
    from tools import logscan as LS
    from whatifs import notify as NT
    with open(path, encoding="utf-8") as f: d = json.load(f)
    finds = d["finds"]; log(f"the month's logs: {d['read']} read, {d['unread']} not read, {len(finds)} places found", "WARN" if finds or d["unread"] > d["read"] else "INFO")
    if not finds: return ""
    kinds = {f["name"] for f in finds}; keys = sorted(LS.PLAIN[k][0] for k in kinds if LS.PLAIN[k][1] == "key"); rest = sorted(LS.PLAIN[k][0] for k in kinds if LS.PLAIN[k][1] != "key")
    runs = list(dict.fromkeys(f["run"] for f in finds)); pages = " ".join(f"https://github.com/{env('GH_REPO')}/actions/runs/{r}" for r in runs[:5]) + (f" and {len(runs) - 5} more" if len(runs) > 5 else "")
    text = (f"Anyone can open the pages of our robot's work. This month's look found there: {', '.join(keys + rest)}. 1. Open each page below, tap the three dots at the top right, then Delete all logs; "
            f"a stored file at the bottom of the page goes with its bin. " + (f"2. Somebody may have read it, so make a new key at its seller ({', '.join(keys)}), put it in the place of the old one (GitHub, Settings, "
            "Secrets and variables, Actions), and delete the old one at the seller. " if keys else "") + f"Pages: {pages}")
    r = NT.send("log_look", text, [("Done", "OK")], tier="now" if keys else "week", default="nothing stops; what stands there stays open to everyone", expires_h=24 * 28, dedupe_key=f"log_look|{d['month']}")
    return r

STUDIO_FILMS = 10                       # new public films until his eye on the claims is due again

def studio_card(now=None):
    """The last rows, order 5 (23 Dec 2026): what no program can read or do in YouTube Studio, on ONE card at most once a week and only when something new is due, each with its exact clicks
    (YouTube Help 9890437 and 72851, read 23 Dec 2026). Claims: after STUDIO_FILMS new public films. The limits and "Get notified": once. Applying: once for each bar our own reading meets.
    The cell STUDIO_LOOK remembers what was said. Never in a pause, never before the first public film."""
    from whatifs import notify as NT, scoreboard as SB
    from whatifs.manage import paused
    from whatifs.org import risk as RISK
    now = now or now_utc(); st = store(); week = now.strftime("%G-W%V")
    try: was = json.loads(S("STUDIO_LOOK") or "{}")
    except ValueError: was = {}
    n = len(RISK._uploads(st, 10 ** 6)); told = list(was.get("told") or [])
    if paused() or not n or was.get("week") == week: return ""
    met = []
    try: r = SB._rows()[-1]; met = sorted({int(b["subs"]) for b in (SB.first_bar(now), SB.bars(now)) if b and SB.met(r, b)})
    except Exception as e: log(f"the Studio card: the channel's own numbers were not read ({scrub(e)[:80]})", "WARN")
    due = []
    if met and f"apply{met[-1]}" not in told: due.append((f"apply{met[-1]}", f"Apply for money: our reading says the channel has reached the numbers for {met[-1]:,} subscribers. Tap Earn in the left menu, then Apply now. If it does not offer it yet, nothing is lost: YouTube counts a few days behind."))
    if not met and "notified" not in told: due.append(("notified", 'Tap Earn in the left menu, then "Get notified": YouTube then writes to you by itself on the day the channel may earn.'))
    if "limits" not in told: due.append(("limits", "Tap Settings, then Channel, then Feature eligibility. Intermediate features should say Enabled (it is a phone number, two minutes). Advanced features: if a button offers it, tap it; it raises the number of films a day and lets a Short link to a long video."))
    if n - int(was.get("films") or 0) >= STUDIO_FILMS: due.append(("claims", f"Tap Content, then Shorts, and look down the column Restrictions of the last {n - int(was.get('films') or 0)} films. It should say None. If one says Copyright, tap the word and then See details: it names the seconds and what to do."))
    if not due: return ""
    text = "YouTube Studio, on a computer or in your phone's browser: https://studio.youtube.com . Only you can see or do this. " + " ".join(f"{i}. {t}" for i, (_k, t) in enumerate(due, 1))
    r = NT.send("studio_look", text, [("Done", "OK")], tier="week", default="nothing stops; you are asked again only when something new is due", expires_h=24 * 28, dedupe_key=f"studio_look|{week}")
    set_setting("STUDIO_LOOK", json.dumps({"week": week, "films": n if any(k == "claims" for k, _t in due) else int(was.get("films") or 0), "told": told + [k for k, _t in due if k != "claims"]})); return r

# ------------------------------------------------------------------ Advisor (weekly money + growth card)
def advisor(now=None):
    from whatifs import governor as G, notify as NT
    now = now or now_utc()
    try: spent = G.own_spend_inr()                                                     # v12 V4: his own money (= the list-price spend with STRATEGY_ON FALSE)
    except Exception: spent = 0.0
    from whatifs.org import finance as FIN
    cover = FIN.cover() if FIN.on() else G.credit_cover_inr()                                # v12 V4: the Claude credit lane's cover with the CEO on, the older view without
    eps = [e for e in store().rows("Episodes") if str(e.get("slot_et", "")).startswith(now.strftime("%Y-%m")) and e.get("yt_id")]
    per_video = spent / len(eps) if eps else 0.0
    tips = []
    sp = [r for r in store().rows("Specials") if r.get("views_7d") not in (None, "")]
    if len(sp) >= 2:
        last2 = [float(r["views_7d"]) for r in sp[-2:]]; med = statistics.median([float(r["views_7d"]) for r in sp]) if len(sp) >= 3 else None
        if med and all(v < 0.5 * med for v in last2): tips.append("The last two specials did less than half their usual views: try a different format or occasion next.")
    sl = store().rows("Slop_Scores")[-3:]
    if sl and statistics.mean(float(r.get("slop") or 0) for r in sl) > S("SLOP_WARN", float): tips.append("The AI-slop risk stayed high for 3 videos: switch on one Visual Lab idea this week.")
    rules = 0
    try:
        from whatifs import microscope as MS; rules = len(MS.active_rules())
    except Exception: pass
    if rules: tips.append(f"{rules} retention rule(s) from your own data are guiding the writers now (see the Lab tab).")
    from whatifs import allin as AI                                                          # MONEY SCREEN (his item 1014): the figure is the MONTH's (it said "This week"), and the whole Rs 20,000 after it
    text = (f"This month so far: spend Rs {spent:,.0f} of Rs {G.cap_inr():,.0f} for AI and services ({G.budget_mode()} mode)"
            + (f", about Rs {cover:.0f} covered by free credits" if cover > 0 else "")
            + (f"; about Rs {per_video:.0f} per long video" if per_video else "") + f". {AI.month_tile()} " + " ".join(tips[:2]))
    return NT.send("advisor", text, [("Discuss", "DISCUSS advisor"), ("OK", "OK")], tier="week", default="noted", expires_h=24 * 6, dedupe_key=f"advisor|{now:%G-W%V}")

# ------------------------------------------------------------------ Health (dashboard)
RUN_GAP_MIN = 20      # FACE2 F10: Run_Log has no run id - a job's lines more than this many minutes apart belong to different runs

def last_runs():
    """Each job of the last 400 Run_Log rows, judged on its NEWEST run only (FACE2 F10): its newest lines, each within RUN_GAP_MIN minutes of
    the next; one ERROR of an older run no longer keeps the health tile red after good runs."""
    by = {}
    for r in store().rows("Run_Log")[-400:]:
        if r.get("job"): by.setdefault(r["job"], []).append(r)
    out = []
    for j, rows in by.items():
        run = [rows[-1]]
        for r in reversed(rows[:-1]):
            a, b = parse_iso(r.get("ts")), parse_iso(run[-1].get("ts"))
            if not a or not b or (b - a).total_seconds() > RUN_GAP_MIN * 60: break
            run.append(r)
        out.append({"workflow": j, "ok": not any(str(x.get("level", "")).upper() == "ERROR" for x in run), "at": rows[-1].get("ts")})
    return out[-8:]

def expiring():
    out = []
    for r in store().rows("Expiry_Calendar"):
        if r.get("expires") and not renewed(r) and not retired(r.get("item")): out.append({"name": r.get("item"), "date": r.get("expires")})      # FACE2 F6: a key he marked renewed is not "next to end"; item 630 (TOOLS I3): nor a retired plan row
    return sorted(out, key=lambda x: x["date"])[:6]

def register():
    from whatifs import notify as NT
    NT.register("policy", on_answer=_policy_answer)
    NT.register("expiry", on_answer=_expiry_answer)                          # FACE2 F6: the card's "Done" (RENEWED) had no handler

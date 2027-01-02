"""Keeps the channel safe and the owner informed without noise (policy rescue and related watch duties). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, csv, datetime as dt, hashlib, html, io, json, os, re, zipfile
from whatifs import meta_keys as MK
from whatifs.core import S, env, log, store, iso, now_utc, parse_iso, TABS, FAKE, scrub, set_setting

JIO, JIO_WAS = "Google AI Pro (Jio)", "Keep the Jio plan active; renew AI Pro or remove GEMINI_CREDIT_USD_MONTH"
JIO_SAYS = ("renew the plan, or do nothing and Google's free credit leaves the count by itself (a number in your Sheet's Settings line GEMINI_CREDIT_USD_MONTH: set it to 0). "
            "If your Google Drive space came with this plan, it shrinks with it, and while Drive is full no new Short is made: then keep the plan or delete large files.")

EXPIRY_SEED = [("Anthropic key balance check", "", "Check the pipeline's Anthropic key still has a prepaid balance"),      # item 630 (TOOLS I3): was a row named after a Claude plan
               (JIO, "2028-03-13", JIO_SAYS),
               ("GitHub merge key (GH_MERGE_TOKEN)", "", "GitHub -> Settings -> Developer settings -> Fine-grained tokens -> Regenerate; paste as the secret"),
               ("Relay key (GH_DISPATCH_TOKEN, Cloudflare)", "", "Regenerate the fine-grained token; paste into the Cloudflare Worker secret"),
               *((MK.ITEMS[k], "", MK.instructions(k)) for k in (MK.WA, MK.PAGE)),
               ("Google sign-in (G_REFRESH)", "", "Google Sign-in link 1 again; for good: the consent screen In production")]      # = preflight.SIGNIN_ITEM

# ------------------------------------------------------------------ Policy Rescue
def cadence_words():
    """The channel's real output, read from the settings (a prompt must describe the channel as it is, not as it once was)."""
    from whatifs import governor as G
    if G.long_first(): return f"about {G.max_long_videos()} long films and up to {G.shorts_plan()} Shorts a month, long films first"
    from whatifs import storyshort as STY
    n = G.long_videos_per_week(); sh = max(0, S("SHORTS_PER_WEEK", int)) if S("SHORTS_TRACK_ON", bool) else 0          # v12 V2c-b: the cadence is set in weeks
    longs = "about " + str(n) + (" long video" if n == 1 else " long videos")
    if STY.on(): return longs + f" a week and up to {G.shorts_plan()} Shorts a month"
    return longs + " and " + str(sh) + " Shorts a week"

def policy_rescue(items):
    from whatifs import notify as NT
    note = ""
    try:
        from whatifs.models import ask
        note = str(ask("policy_rescue", "You protect an AI-assisted YouTube channel of painted story films with one narrator, honest AI labels and "
                       + cadence_words() + ". In 4 short plain sentences: what this platform change means for it, what to change, and whether "
                       "to stay paused. No jargon.", json.dumps(items)[:4000], want_json=False, max_tokens=500, fake_key="policy_rescue") or "").strip()[:900]
    except Exception as e: log(f"policy impact note skipped: {scrub(e)[:100]}", "WARN")
    return NT.send("policy", "Platform policy change found (publishing paused 7 days): " + "; ".join(html.escape(str(i.get("change"))[:160], quote=False) for i in items) + (f"<br><b>What it means:</b> {html.escape(note, quote=False)}" if note else ""),      # AF-L7c (M9): the model's words are text, never markup
                   [("Build fix", "BUILDFIX policy"), ("Resume now", "RESUME")], tier="now", urgent=True,
                   default="stays paused until the date in Settings", expires_h=24 * 7, dedupe_key="policy|" + now_utc().strftime("%Y-%m-%d"))

def _policy_answer(row, choice):
    c = str(choice).upper()
    if c == "RESUME":
        from whatifs.manage import paused
        if paused(): set_setting("RESUMED_AT", now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"))      # K2: only a Resume that ends a pause (a late tap on an old card forgives nothing)
        set_setting("PAUSED_UNTIL", ""); set_setting("PAUSED", "FALSE")
        try:                                                              # row 28: the one question about the count after the push's last day comes with his Resume
            from whatifs import push as PU; PU.ask_end()
        except Exception as x: log(f"the card about the push's end was not sent: {scrub(x)[:120]}", "WARN")
        log("resumed by the owner")
        return "resumed"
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
    """A calendar row of a key or a plan the pipeline no longer rests on (RETIRED_KEYS, RETIRED_ITEMS, a Graph version no cell holds): it is skipped everywhere."""
    from whatifs import drift as DR
    return str(item or "") in RETIRED_ITEMS or row_key(item) in RETIRED_KEYS or DR.graph_stale(item)

def plain_words(r):
    """The code's own words of today for a row it wrote itself ("" = the row's words stand: his own, or another row)."""
    from whatifs import drift as DR
    if str(r.get("item") or "") == JIO: return JIO_SAYS if str(r.get("renew") or "") in (JIO_WAS, JIO_SAYS) else ""
    return DR.graph_words(r.get("item"))

READ_BY_PROBE = ("GH_MERGE_TOKEN", "META_PAGE_KEY", "META_TOKEN", "WA_TOKEN", "G_REFRESH", "G_REFRESH_YT")   # v12 DRIFT S8 step 24: keys a probe dates (drift.probe_tokens; G_REFRESH by preflight.signin_dated)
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
    """TOOLS PART B W3 (item 638: nothing piles up): the keys with no end date stand on ONE card, sent once a week until each is dated (29 Dec 2026:
    asked once only, a key he never dated could stop without a word); it leaves by itself once no key it could list waits for a date."""
    waits = [r for r in st.rows("Expiry_Calendar") if not retired(r.get("item")) and not str(r.get("expires") or "").strip()
             and "nodate" in str(r.get("reminded") or "").split(",") and "noend" not in str(r.get("reminded") or "").split(",")]
    items = list(dict.fromkeys(list(items) + [str(r.get("item")) for r in waits]))
    if not items: NT.close_key(UNDATED_KEY, "every key on it has its end date", prefix=True); return
    key = f"{UNDATED_KEY}{now:%G-W%V}"
    if any(str(r.get("dedupe_key") or "") == key for r in st.rows("Owner_Actions")): return      # this week's is out, answered or not
    NT.send("token_undated", "We do not know when these passwords and keys end, so we cannot warn you before they stop: " + "; ".join(items) + ". Where you made each one, "
            "its end date is shown: type it in your Google Sheet, tab Expiry_Calendar, under 'expires', beside the key (like 2027-01-31).", tier="week",
            default="it is asked once a week until dated", expires_h=168, dedupe_key=key)

def expiry_check(now=None, meta_only=False):
    """Send the reminders due today, once per date and threshold."""
    from whatifs import notify as NT, drift as DR
    now = now or now_utc(); st = store(); sent = []; und = []
    for r in st.rows("Expiry_Calendar"):
        if retired(r.get("item")): continue                                  # item 630 (TOOLS I3): nothing asks him for a plan token again
        if (key := row_key(r.get("item"))) in MK.ITEMS:
            if MK.ask_again(key, r, now): continue                              # a key marked dead is tried once a day with itself
            sent += MK.remind(key, r, now)
            continue
        if meta_only: continue
        try: d = dt.date.fromisoformat(str(r.get("expires") or ""))
        except ValueError: und += _undated(st, r, NT); continue
        left = (d - now.date()).days; done = str(r.get("reminded") or "")
        if renewed(r): continue                                                # FACE2 F6: his Done on this date's card - no further card for this date
        if left < 0:
            mark = f"expired:{d.isoformat()}"
            if mark not in done.split(","):
                NT.send("expiry", f"{r['item']} expired on {d:%d %b %Y} ({-left} day(s) ago). How to renew: {plain_words(r) or r.get('renew', '')}", [("Done", "RENEWED")], tier="now", urgent=True,
                        default=GRAPH_SILENCE if DR.graph_words(r["item"]) else "it stays broken until renewed", expires_h=72, dedupe_key=f"expiry|{r['item']}|{mark}")
                st.update("Expiry_Calendar", "item", r["item"], {"reminded": ",".join([x for x in done.split(",") if x] + [mark])}); sent.append(f"{r['item']}:expired")
            continue
        for days, tier, tag in ((14, "week", "14"), (3, "now", "3")):
            mark = f"{tag}:{d.isoformat()}"
            if 0 <= left <= days and mark not in done.split(","):
                NT.send("expiry", f"{r['item']} expires on {d:%d %b %Y} ({left} days). How to renew: {plain_words(r) or r.get('renew', '')}", [("Done", "RENEWED")], tier=tier, urgent=tier == "now",
                        default="reminder again nearer the date" if tier == "week" else GRAPH_SILENCE if DR.graph_words(r["item"]) else "it may stop working on that day", expires_h=72, dedupe_key=f"expiry|{r['item']}|{mark}")
                st.update("Expiry_Calendar", "item", r["item"], {"reminded": ",".join([x for x in done.split(",") if x] + [mark])}); sent.append(f"{r['item']}:{tag}")
                break
    if meta_only: return sent
    _undated_card(st, [x.rsplit(":", 1)[0] for x in und], NT, now)      # TOOLS PART B W3: ONE card for every key of this pass with no end date
    return sent + und

GRAPH_SILENCE = "Meta answers with its next version by itself"
RELAY = "Relay key (GH_DISPATCH_TOKEN, Cloudflare)"
CLOCK_SILENT_H = 1.0      # it looks every ten minutes
CALLS = {"refused": "Your pipeline stands still: GitHub does not take its starts, so no film is made or posted now. Often GitHub has a fault that passes by itself; the outside clock tries again every 10 minutes. "
                    "Only if this message comes again tomorrow: look on github.com under Settings, Billing whether a payment is open; else the pipeline's GitHub key has ended: ",
         "silent": "Your pipeline stands still: for 3 hours none of its runs has ended well, so no film is made or posted now. The outside clock starts it again by itself. "
                   "Only if this message comes again tomorrow: open the pipeline on github.com, page Actions; the newest red line says why."}

def clock_letter(kv, ver=0):
    """1 Jan 2027: while the pipeline is paused on purpose no film stands still, and the clock as it was before its mend (`ver` under 2, read from its own row wd_status) takes an old answer of GitHub for a stop and called him 13 times in
    four days: its letter then holds no words for that case. The refused starts stay in it; at Resume the whole letter is written again.
    What the outside clock calls him with when nothing here runs any more (worker.js, callHim): finished words for both cases and the roads, WhatsApp and e-mail. It is encrypted with the relay key both sides hold, and written
    only when a word or a key changed. What lies there can be read by whoever gets into the clock's account, so it holds only keys that send a message: WhatsApp's, and G_REFRESH_MAIL, which sends mail and does nothing
    else. Without that key there is no mail road: G_REFRESH opens his channel and his Sheet and is never put in (help desk 4, 24 Dec 2026)."""
    from whatifs import dash as DS, publish as PUB, wa as WA
    from whatifs.core import TK, google_form, S
    if not env("WA_RELAY_KEY"): return
    how = next((r.get("renew") for r in store().rows("Expiry_Calendar") if r.get("item") == RELAY), "") or next(r for n, _d, r in EXPIRY_SEED if n == RELAY)
    say = {"refused": CALLS["refused"] + how.rstrip(".") + ".", "silent": CALLS["silent"]}; quiet = ver < 2 and __import__("whatifs.manage", fromlist=["paused"]).paused(); to = S("OPERATOR_EMAIL"); roads = {}
    if WA.configured(): roads["wa"] = {"url": f"https://graph.facebook.com/{S('WA_GRAPH_VERSION')}/{env('WA_PHONE_ID')}/messages", "auth": env("WA_TOKEN")}
    if to and env("G_REFRESH_MAIL"): roads["mail"] = {"at": f"https://oauth2.googleapis.com/{TK}", "form": google_form(env("G_REFRESH_MAIL")), "url": "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"}
    if quiet: say.pop("silent")
    sha = hashlib.sha256(json.dumps([say, roads, to, env("OWNER_WA"), env("WA_RELAY_KEY")], sort_keys=True).encode()).hexdigest()[:16]
    if not roads or S("CLOCK_LETTER_SHA") == sha: return
    letter = dict(roads, **{k: {"wa": {"messaging_product": "whatsapp", "to": env("OWNER_WA"), **WA.open_body(WA.OPEN_LABELS["alarm"], t, "OPEN|alarms")},
                                "raw": base64.urlsafe_b64encode(PUB.email_mime(to, "URGENT: your pipeline stands still", f"<p>{t}</p>").as_bytes()).decode()} for k, t in say.items()})
    if kv.put("wd_letter", json.dumps(DS.encrypt(letter))) < 300: set_setting("CLOCK_LETTER_SHA", sha)

MAIL_KEY = "G_REFRESH_MAIL"; MAIL_CARD = f"expiry|Mail key ({MAIL_KEY})|ended"; MAIL_EVERY_D = 7      # JOB 77 part 2: Google ends a key that was not used for six months
MAIL_SAYS = ("The key that only sends mail (G_REFRESH_MAIL) has ended: when the pipeline stands still, the outside clock cannot mail you. Make it again, once: on GitHub open the tab Actions, choose "
             "\"Google Sign-in (one time)\", tap Run workflow with the word channel in the box (that run mails you both links whole by e-mail - GitHub hides the client's name in its log), follow its second link from that mail, sign in and allow everything, then save the key that comes by e-mail under Settings, "
             "Secrets and variables, Actions, as G_REFRESH_MAIL.")

def _post(url, data=None, timeout=30):
    """Google's token address; offline there is none (None)."""
    if FAKE: return None
    import requests
    return requests.post(url, data=data, timeout=timeout)

def mail_key_alive(now=None):
    """JOB 77 part 2: once a week, ONE harmless refresh of G_REFRESH_MAIL at Google's token address (core.google_form, the address clock_letter already gives the outside clock): no mail, nothing else, so the key the outside
    clock mails him with is never unused for six months. The day and its outcome stand in the cell MAIL_KEY_KEPT; a refusal (400 invalid_grant) is ONE card, a network fault or a 5xx is tried again at a later run, without
    a card. The key, the answer and any part of them go into no log, card, error text or cell. No key = nothing. Returns "ok", "refused", "failed" or None (nothing was asked)."""
    from whatifs import notify as NT
    from whatifs.core import TK, google_form
    if not env(MAIL_KEY): return None
    now = now or now_utc(); day = f"{now:%Y-%m-%d}"; was, _, at = str(S("MAIL_KEY_KEPT") or "").partition(" ")
    try: since = (now.date() - dt.date.fromisoformat(at)).days
    except ValueError: since = None
    if since is not None and since < MAIL_EVERY_D and was in ("ok", "refused"): return None      # a failed try is tried again at the next run
    try: r = _post(f"https://oauth2.googleapis.com/{TK}", data=google_form(env(MAIL_KEY)), timeout=30)
    except Exception as e: r = None; code = type(e).__name__
    else:
        if r is None: return None
        code = int(getattr(r, "status_code", 0) or 0)
    try: err = str(((r.json() or {}).get("error") if r is not None else "") or "").lower()
    except (ValueError, AttributeError, TypeError): err = ""
    out = "ok" if code == 200 else "refused" if code == 400 and err == "invalid_grant" else "failed"
    if f"{out} {day}" != str(S("MAIL_KEY_KEPT") or ""): set_setting("MAIL_KEY_KEPT", f"{out} {day}")
    if out == "ok": NT.close_key(MAIL_CARD, "the mail key answers again")
    elif out == "refused": NT.send("expiry", MAIL_SAYS, [("Done", "RENEWED")], tier="now", urgent=True, default="the outside clock cannot mail you until it is made again", expires_h=72, dedupe_key=MAIL_CARD)
    log(f"the mail key's weekly refresh: {out}" + (f" ({code})" if out == "failed" else ""), "INFO" if out == "ok" else "WARN"); return out

def clock_check():
    """Row 35 (24 Dec 2026): the outside clock (mission_control/worker.js) starts the jobs GitHub starts late and carries his taps, both with one
    GitHub key whose end cannot be read. When GitHub refuses that key as ended (401) the clock writes it in its own store and tells nobody: read
    here at every tick, told on one card, which leaves by itself once the key works again. EACH CLOCK WATCHES THE OTHER (24 Dec 2026): the outside clock
    that has not looked for CLOCK_SILENT_H is told here; that no run of ours ends well is told by the outside clock, with the letter left for it here."""
    from whatifs import dash as DS, notify as NT
    try: mail_key_alive()
    except Exception as e: log(f"the mail key's weekly refresh was not done ({type(e).__name__})", "WARN")      # never the clock's own check
    kv = DS._kv(); was = json.loads((kv.get("wd_status") if kv else "") or "{}"); seen = str(was.get("seen") or ""); key = f"expiry|{RELAY}|ended"
    try: ver = int(was.get("v") or 0)
    except (TypeError, ValueError): ver = 0
    if kv: clock_letter(kv, ver)
    at = parse_iso(re.sub(r"\.\d+Z$", "Z", str(was.get("at") or ""))); quiet = (now_utc() - at).total_seconds() / 3600 if at else 0.0
    if at and quiet <= CLOCK_SILENT_H: NT.close_key("pipeline_stop|clock_silent", "the outside clock looks again")
    elif at:
        NT.send("pipeline_stop", f"The outside clock, which starts the pipeline on time, has stood still for {quiet:.0f} hour{'s' if round(quiet) != 1 else ''}. GitHub's own clock goes on, but often hours late, so Shorts may go out late. "
                "It lives in your free Cloudflare account: open Cloudflare, Workers, re-relay, Settings, Triggers: the Cron Trigger that runs every 10 minutes must stand there; if it is gone, add it again.",
                default="GitHub's own clock goes on", dedupe_key="pipeline_stop|clock_silent")
    if seen in ("runs", "none"): NT.close_key(key, "the key works again")
    if seen != "http 401": return
    how = next((r.get("renew") for r in store().rows("Expiry_Calendar") if r.get("item") == RELAY), "") or next(r for n, _d, r in EXPIRY_SEED if n == RELAY)
    NT.send("expiry", f"The key that lets your taps start a job has ended: your taps on the dashboard and on WhatsApp wait, and Shorts may go out late. How to renew: {how}", [("Done", "RENEWED")], tier="now", urgent=True,
            default="your taps wait until it is renewed", expires_h=72, dedupe_key=key)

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
    its views and the search score are others' figures); an agenda question about an outlier video (its id and title) is left out."""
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
    told = S("BACKUP_PROVEN").endswith("|not whole")      # no second card until one was whole
    set_setting("BACKUP_PROVEN", f"{month}|{b['name']}|{'not whole' if why else 'whole'}")
    if not why: NT.close_key("backup_bad|", "a newer backup is whole", prefix=True); log(f"the backup {b['name']} was rebuilt and counted: whole"); return "whole"
    if not told: NT.send("backup_bad", f"The weekly backup of your Google Sheet is not whole: {why}. Your Sheet itself is fine. Make a copy of it now by hand (File, then Make a copy); the next weekly backup is tested again.",
            [("Done", "OK")], tier="week", default="the next weekly backup is tested", expires_h=24 * 8, dedupe_key="backup_bad|proof")
    return "not whole"

BACKUP_CARD = "pipeline_stop|backup"

def _backup_told(err):
    """A backup that fails is one card until one is saved again, also after "Seen"; a success closes it. Never raises."""
    try:
        from whatifs import notify as NT
        if err is None:
            if any(x.get("dedupe_key") == BACKUP_CARD for x in NT.open_rows()): NT.close_key(BACKUP_CARD, "a backup was saved again")
            return
        try: since = max((str(r.get("ts") or "") for r in store().rows("Backups")), default="")
        except Exception: since = ""
        if any(x.get("dedupe_key") == BACKUP_CARD and str(x.get("created") or "") > since for x in store().rows("Owner_Actions")): return
        NT.send("pipeline_stop", f"The backup of your Sheet could not be saved ({scrub(err)[:120]}). Look at your Drive's free room and your Sheet; it is tried again by itself.", default="films go on without a new backup", dedupe_key=BACKUP_CARD)
    except Exception as x: log(f"the failing backup was not told: {scrub(x)[:120]}", "WARN")


def backup(now=None):
    """Every tab as CSV in one zip but the private chat and what holds other channels' figures (BACKUP_LEFT_OUT, _ours_only), uploaded privately to
    Drive; the newest BACKUP_KEEP kept (older ones deleted). Returns the file name or ''."""
    if not S("SHEET_BACKUP_ON", bool): return ""
    try: return _backup(now or now_utc())
    except Exception as e:
        _backup_told(e); raise

def _backup(now):
    name = f"reality_engine_backup_{now:%G-W%V}.zip"; st = store()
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
    st.append("Backups", [{"ts": iso(now), "name": name, "file": fid, "counts": json.dumps(counts, separators=(",", ":"))}])
    rows = st.rows("Backups"); keep = S("BACKUP_KEEP", int)
    for old in rows[:-keep] if len(rows) > keep else []:
        if not FAKE and str(old.get("file", "")).strip() and not str(old.get("file")).startswith("FAKE"):
            try:
                from whatifs import publish as PUB; PUB.drive_delete(old["file"])
            except Exception as e: log(f"old backup not deleted: {scrub(e)[:80]}", "WARN")
        st.update("Backups", "name", old["name"], {"file": "deleted"})
    _backup_told(None); log(f"Sheet backup saved ({name})"); return name

# ---------- P25 (2 Jan 2027): a copy of the newest weekly backup OUTSIDE his Google account, in his own Cloudflare store, where the dashboard's page lies already. It is locked before it leaves, with the
# key the WhatsApp relay has (WA_RELAY_KEY, one of GitHub's secrets); the Worker answers no address with a key of this beginning (worker.js reads app_html, snapshot, thumb: and pub: alone).
OUTSIDE, OUTSIDE_KEEP, OUTSIDE_MOST, OUTSIDE_LATE_D = "sheetcopy:", 8, 24_000_000, 15      # the keys' beginning; so many copies stand; what one value may weigh there (25 MB); so many days without a copy are told

def _outside_lock(head, data):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    iv = os.urandom(12); return iv + AESGCM(base64.b64decode(env("WA_RELAY_KEY"))).encrypt(iv, json.dumps(head).encode() + b"\n" + data, OUTSIDE.encode())

def _outside_open(box):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    head, data = AESGCM(base64.b64decode(env("WA_RELAY_KEY"))).decrypt(box[:12], box[12:], OUTSIDE.encode()).split(b"\n", 1); return json.loads(head), data

def copy_outside(now=None):
    """Once for every weekly backup, asked every day: the newest one goes locked into his Cloudflare store and is read back; older copies leave only after the new one stands. Free. Never raises, never holds anything. -> its name, or ''."""
    if not S("SHEET_COPY_OUT", bool): return ""
    from whatifs import dash as D, notify as NT, publish as PUB
    now = now or now_utc(); said = str(S("SHEET_COPY_SAID") or ""); path = ""
    try:
        b = next((r for r in reversed(store().rows("Backups")) if str(r.get("counts") or "").strip() and str(r.get("file") or "").strip() not in ("", "deleted")), None); kv = D._kv()
        if not b or said.split("|")[0] == b["name"]: return ""
        if kv is None or not env("WA_RELAY_KEY"): raise RuntimeError("the store or its key is not set up here")
        work = os.environ.get("WI_WORK", "work"); os.makedirs(work, exist_ok=True); path = os.path.join(work, "outside_" + b["name"]); PUB.drive_download(b["file"], path)
        with open(path, "rb") as f: box = _outside_lock({"name": b["name"], "counts": b["counts"], "ts": b.get("ts") or ""}, f.read())
        if len(box) > OUTSIDE_MOST: raise RuntimeError(f"the backup weighs {len(box) / 1e6:.0f} MB, more than one place there holds")
        if (code := kv.put(OUTSIDE + b["name"], box, "application/octet-stream")) >= 300: raise RuntimeError(f"Cloudflare answered {code}")
        if kv.raw(OUTSIDE + b["name"]) != box: raise RuntimeError("the copy did not come back whole")
        for k in sorted(k for k in kv.keys(OUTSIDE) if k != OUTSIDE + b["name"])[:-(OUTSIDE_KEEP - 1)]: kv.delete(k)
        set_setting("SHEET_COPY_SAID", f"{b['name']}|{iso(now)}"); NT.close_key("outside_copy|", "a copy lies outside again", prefix=True); log(f"the Sheet's backup {b['name']} lies outside Google too, locked and read back"); return b["name"]
    except Exception as e:
        why = scrub(e)[:140] if type(e) is RuntimeError else type(e).__name__      # the log is public: an address of his (the Sheet's, his store's) or his mail may stand in what a library says
        log(f"the copy of the Sheet's backup outside Google was not made, tried again tomorrow: {why}", "WARN"); last = parse_iso(said.split("|")[-1]) if "|" in said else None
        try:
            if last and (now - last).days >= OUTSIDE_LATE_D: NT.send("backup_bad", f"The second copy of your Google Sheet, the one outside Google, is {(now - last).days} days old: {why[:100]}. The weekly backup in your Drive goes on, and this one is tried again every day. Nothing for you to do.", tier="week", dedupe_key="outside_copy|late")
        except Exception as x: log(f"the late copy was not told: {scrub(x)[:100]}", "WARN")
        return ""
    finally:
        if path and os.path.exists(path): os.remove(path)

def _outside_backup(work):
    """As _good_backup answers: the newest copy outside Google that opens and rebuilds whole. Asked only when nothing of the Drive does (his Google account is gone, or its files)."""
    from whatifs import core as C, dash as D
    path, again = os.path.join(work, "restore_outside.zip"), os.path.join(work, "restore_store.json")
    try:
        kv = D._kv(); names = sorted(kv.keys(OUTSIDE), reverse=True) if kv and env("WA_RELAY_KEY") else []
        for k in names:
            try:
                head, data = _outside_open(kv.raw(k))
                with open(path, "wb") as f: f.write(data)
                if os.path.exists(again): os.remove(again)
                tmp = C.LocalStore(again)
                if rebuild(path, tmp) != json.loads(head["counts"]): raise ValueError("it did not rebuild whole")
                with zipfile.ZipFile(path) as z: present = [n[:-4] for n in z.namelist() if n.endswith(".csv") and n[:-4] in TABS]
                log(f"restore: the copy outside Google is taken ({head['name']})", "WARN"); return {"name": head["name"], "file": "", "counts": head["counts"], "ts": head["ts"]}, tmp, present
            except Exception as e: log(f"restore: the copy outside Google {k} could not be read ({scrub(e)[:100]}); trying an older one", "WARN")
    except Exception as e: log(f"restore: the store outside Google was not read ({scrub(e)[:100]})", "WARN")
    finally:
        for p in (path, again):
            if os.path.exists(p): os.remove(p)
    return None, None, []

RESTORE_WORD = "RESTORE"      # the explicit word that writes a restore: without it restore only shows its plan (27 Dec 2026)
RESTORE_NEVER = ("Settings", "Revenue_Log", "Cost_Log", "Specials", "Stories", "Posts",      # never restored over rows, not even with --over-living: the named tabs, and every tab that says what was sent or spent
                 "Episodes", "Orders_Out", "WA_Outbox", "Owner_Actions", "Release_Sheet", "Upload_Hashes", "Org_Audit", "Sessions", "Cache_Stats")      # films published, orders and messages sent, uploads sent, paid runs and spends - a live record is evidence, never overwritten by an old backup

def _found_backups():
    """The Backups tab is empty or lost: the weekly files themselves, found by their name in Drive, newest first, as rows without counts."""
    from whatifs import core as C
    try: C.settings(); blind = False
    except Exception: C._settings_cache = {k: v[0] for k, v in C.DEFAULTS.items()}; blind = True      # 1 Jan 2027: a new Sheet has no Settings page to ask for the folder: all of the pipeline's own Drive is looked through
    try:
        from whatifs import storymask as MASK
        return [{"name": str(i), "file": str(i), "counts": ""} for i in MASK._in_store("reality_engine_backup_", starts=True)]
    except Exception as e: log(f"restore: the backup files were not looked for in Drive ({scrub(e)[:100]})", "WARN"); return []
    finally:
        if blind: C._settings_cache = None

def _good_backup(st, work, PUB):
    """(backups row, rebuilt store, [tabs in the zip]) of the newest weekly backup that rebuilds whole against the
    counts on its Backups row, trying older ones when a newer one does not; (None, None, []) when none is whole.
    The rebuilt store is kept in memory; the downloaded file is removed."""
    from whatifs import core as C
    try: listed = [b for b in reversed(st.rows("Backups")) if str(b.get("counts") or "").strip() and str(b.get("file") or "").strip() not in ("", "deleted")]
    except Exception as e: log(f"restore: the Backups tab cannot be read ({scrub(e)[:100]})", "WARN"); listed = []
    for b in listed or _found_backups():      # a found file has no counts: it is good when it opens and rebuilds
        counts = str(b.get("counts") or "")
        path = os.path.join(work, "restore_" + str(b.get("name") or "backup.zip")); again = os.path.join(work, "restore_store.json"); got_path = path
        try:
            if os.path.exists(again): os.remove(again)
            got_path = os.path.join(work, b["name"]) if FAKE and counts else PUB.drive_download(b["file"], path)
            tmp = C.LocalStore(again); got = rebuild(got_path, tmp)
            if counts and got != json.loads(counts):
                log(f"restore: backup {b.get('name')} did not rebuild whole; trying an older one", "WARN"); continue
            with zipfile.ZipFile(got_path) as z: present = [n[:-4] for n in z.namelist() if n.endswith(".csv") and n[:-4] in TABS]
            return b, tmp, present
        except Exception as e:
            log(f"restore: backup {b.get('name')} could not be read ({scrub(e)[:100]}); trying an older one", "WARN")
        finally:
            for p in (again,) + (() if FAKE else (path,)):
                if os.path.exists(p): os.remove(p)
    return _outside_backup(work)

def _restore_norm(tab, rows):
    return [{c: "" if r.get(c) is None else str(r.get(c)) for c in TABS[tab]} for r in rows]

def _rows_or_none(st, tab):
    """Rows of `tab` (read fresh), or None when the tab itself is gone from the spreadsheet."""
    try: return _fresh_rows(st, tab)
    except RuntimeError as e:
        if "Unable to parse range" in str(e): return None
        raise

def restore(tab="", word="", now=None, st=None, over_living=(), skip=(), tell=True):
    """Bring ONE lost or damaged tab, or every tab in the backup, back from the newest good weekly backup (27 Dec 2026).
    Without the word RESTORE it is a dry run: it only shows what it would do and changes nothing. With the word: a tab with
    ANY row is alive and is refused ("refused: this tab is alive (N rows)"), unless over_living names the tab twice
    (--over-living <tab> <tab>); then, as before, its present rows are first kept in Drive under a new name
    (damaged_<tab>_...zip, checksum read back - nothing is ever deleted) and then replaced and read back. A tab with no
    row, or a tab that is missing from the Sheet, is restored (missing tabs are recreated first) and reported once. The tabs
    of RESTORE_NEVER (Settings, the money and publication records and every tab that says what was sent or spent) are never
    restored over their rows, not even with --over-living. The Backups tab itself is never restored (it holds the addresses
    of the backups). `skip` = tabs left to the caller, `tell` False = the caller tells him (guard_settings, a whole Sheet that is gone). Returns {ok, mode, backup, kept, tabs, lines} in plain words."""
    from whatifs import publish as PUB
    now = now or now_utc(); st = st or store(); work = os.environ.get("WI_WORK", "work"); os.makedirs(work, exist_ok=True)
    want = str(tab or "").strip(); lines = []
    b, tmp, present = _good_backup(st, work, PUB)
    if not b:
        lines.append("No good backup was found: no weekly backup rebuilt whole against its counts. Nothing was changed.")
        return {"ok": False, "mode": "refused", "backup": "", "kept": "", "tabs": {}, "lines": lines}
    lines.append(f"Newest good backup: {b['name']}, read back whole.")
    if want and want != "all":
        if want not in TABS:
            lines.append(f"There is no tab named {want}. Nothing was changed.")
            return {"ok": False, "mode": "refused", "backup": b["name"], "kept": "", "tabs": {}, "lines": lines}
        targets = [want]
    else:
        targets = [t for t in present if t != "Backups" and t not in skip]
        lines.append("Backups: left alone (it holds the addresses of the backups themselves).")
        absent = [t for t in TABS if t not in present and t != "Backups"]
        if absent: lines.append(f"{len(absent)} tab(s) are not in this backup (among them the private chat) and are left alone.")
    if word and word != RESTORE_WORD:
        lines.append(f"Refused: to write, the command needs the word {RESTORE_WORD} after --write. Nothing was changed.")
        return {"ok": False, "mode": "refused", "backup": b["name"], "kept": "", "tabs": {}, "lines": lines}
    writing = word == RESTORE_WORD; tabs = {}; missing = set(); cur_map = {}
    for t in targets:
        raw_rows = _rows_or_none(st, t)
        if raw_rows is None: missing.add(t); raw_rows = []
        cur_map[t] = raw_rows; cur = len(raw_rows)
        if t == "Backups":
            tabs[t] = {"now": cur, "backup": len(tmp.rows(t)), "action": "refused: the Backups tab is never restored"}
        elif t not in present:
            tabs[t] = {"now": cur, "backup": 0, "action": "refused: not in the backup"}
        else:
            bak = len(tmp.rows(t))
            over = list(over_living).count(t) >= 2
            if cur and t in RESTORE_NEVER: tabs[t] = {"now": cur, "backup": bak, "action": f"refused: this tab is never restored over its rows ({cur} rows)"}
            elif cur and not over: tabs[t] = {"now": cur, "backup": bak, "action": f"refused: this tab is alive ({cur} rows)"}
            else: tabs[t] = {"now": cur, "backup": bak, "action": "would restore" if not writing else "restore"}
        x = tabs[t]; miss_note = " (tab is missing)" if t in missing else ""
        lines.append(f"{t}: now {x['now']} row(s){miss_note}, backup {x['backup']} row(s) - {x['action']}.")
    allowed = [t for t in targets if tabs[t]["action"] in ("would restore", "restore")]
    if not writing:
        lines.append("Dry run: nothing was written. To write, run it again with --write " + RESTORE_WORD + ".")
        return {"ok": len(allowed) == len(targets) and bool(targets), "mode": "dry run", "backup": b["name"], "kept": "", "tabs": tabs, "lines": lines}
    if not allowed:
        lines.append("Nothing was written: every tab asked for was refused above.")
        return {"ok": False, "mode": "refused", "backup": b["name"], "kept": "", "tabs": tabs, "lines": lines}
    kept_name = ""
    damaged = {t: cur_map[t] for t in allowed if cur_map[t]}
    if damaged:
        kept_name = f"damaged_{want if want and want != 'all' else 'Sheet'}_{now:%Y%m%d_%H%M%S}.zip"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for t, rows_d in damaged.items():
                s = io.StringIO(); w = csv.DictWriter(s, fieldnames=list(TABS[t]), extrasaction="ignore"); w.writeheader()
                for r in rows_d: w.writerow({k: r.get(k, "") for k in TABS[t]})
                z.writestr(f"{t}.csv", s.getvalue())
        raw = buf.getvalue(); sha = hashlib.sha256(raw).hexdigest(); path = os.path.join(work, kept_name); back = os.path.join(work, "verify_" + kept_name)
        try:
            open(path, "wb").write(raw); fid, _url = PUB.drive_upload(path, kept_name, public=False); PUB.drive_download(fid, back)
            if hashlib.sha256(open(back, "rb").read()).hexdigest() != sha:
                lines.append(f"Refused: the kept copy of the damaged tab ({kept_name}) did not come back whole from Drive, so nothing was written.")
                return {"ok": False, "mode": "refused", "backup": b["name"], "kept": "", "tabs": tabs, "lines": lines}
        finally:
            for p in (path, back):
                if os.path.exists(p): os.remove(p)
        lines.append(f"The damaged tab(s) as they stand now are kept in Drive as {kept_name} first; nothing is deleted.")
    if any(t in missing for t in allowed):
        if hasattr(st, "fit_tabs"): st.fit_tabs()
        else: st.ensure_tabs()
    ok = True; restored = []
    for t in allowed:
        bak_rows = tmp.rows(t); st.replace(t, bak_rows)
        if _restore_norm(t, st.rows(t)) == _restore_norm(t, bak_rows):
            tabs[t]["action"] = "restored and read back equal"; restored.append(t)
            lines.append(f"{t}: restored from the backup and read back equal.")
        else:
            ok = False; tabs[t]["action"] = "written but read back DIFFERENT"; lines.append(f"{t}: written, but what was read back is DIFFERENT - see the kept copy {kept_name or '(none)'} in Drive.")
            log(f"restore: {t} read back different after writing", "WARN")
    if restored and tell:
        try:
            from whatifs import notify as NT
            what = ", ".join(sorted(restored)); day_w = _day_word(b.get("ts") or "")
            line = f"Your Sheet lost the page {what}. It is back from {day_w}'s copy ({b['name']}); what was written after that is missing."
            NT.mail("backup_bad", line, f"<p>{line}</p>", buttons=(), dedupe_key=f"tab_restored|{b['name']}|{what}")
        except Exception as e:
            log(f"restore notice was not sent: {scrub(e)[:120]}", "WARN")
    lines.append("Written and read back." if ok else "Written, but at least one tab did not read back equal (see above).")
    return {"ok": ok and len(allowed) == len(targets), "mode": "written", "backup": b["name"], "kept": kept_name, "tabs": tabs, "lines": lines}

MONEY_TABS = ("Cost_Log",)
LOST_CONFIRM_MIN = 30
RESTORE_LOCK_H = 2

def _day_word(ts):
    t = parse_iso(str(ts or ""))
    return t.strftime("%A") if t else "the newest backup"

def _merge_kept_rows(tab, bak_rows, cur_rows):
    """Backup rows first, then any present rows written since recreation that are not already in the backup."""
    cols = list(TABS[tab])
    key = lambda r: tuple("" if r.get(c) is None else str(r.get(c)) for c in cols)
    seen_r = {key(r) for r in bak_rows}
    out = [dict(r) for r in bak_rows]
    added = 0
    for r in cur_rows:
        k = key(r)
        if k not in seen_r:
            seen_r.add(k); out.append(dict(r)); added += 1
    return out, added

def seller_bills_inr(now=None):
    """Best readable fal spend in INR for THIS month (subtracting earlier months on record), or None when fal cannot be read."""
    try:
        from whatifs import scout as SC, governor as G
        if not G.fund_told("FAL_FUNDED_USD"): return None
        theirs = SC.fal_balance()
        if theirs is None: return None
        now = now or now_utc(); mk = now.strftime("%Y-%m")
        usd_inr = S("USD_INR", float) or 117.0
        lifetime_usd = max(0.0, S("FAL_FUNDED_USD", float) - float(theirs))
        prior_usd = 0.0
        for r in store().rows("Cost_Log"):
            if r.get("basis") == "summary" or str(r.get("provider") or "").lower() != "fal": continue
            ts = str(r.get("ts") or "")
            if ts and ts[:7] < mk:
                try: prior_usd += float(r.get("usd") or 0)
                except (TypeError, ValueError): continue
        return max(0.0, (lifetime_usd - prior_usd) * usd_inr)
    except Exception:
        return None

def _cost_floor(bak_rows, bak_ts, now):
    """Store the spend gap (month|gap) after restoring Cost_Log: estimated true spending = max(copy + usual*days, fal this month), gap = est - copy."""
    mk = now.strftime("%Y-%m"); copy_spend = 0.0; days_seen = set()
    for r in bak_rows:
        if r.get("basis") == "summary" or not str(r.get("ts") or "").startswith(mk): continue
        try: copy_spend += float(r.get("inr") or 0)
        except (TypeError, ValueError): continue
        days_seen.add(str(r.get("ts") or "")[:10])
    from whatifs import governor as G
    days_in_bak = max(1, len(days_seen)) if days_seen else 1
    usual = (copy_spend / days_in_bak) if copy_spend > 0 else (G.cap_inr() / 30.0)
    days_since = max(0.0, (now - bak_ts).total_seconds() / 86400.0) if bak_ts else 1.0
    usual_est = copy_spend + usual * days_since
    bills = seller_bills_inr(now)
    if bills is not None:
        est = max(usual_est, float(bills))
        how = f"higher of usual pace (Rs {usual_est:.0f}) and fal's bill this month (Rs {float(bills):.0f})"
    else:
        est = usual_est
        how = f"copy (Rs {copy_spend:.0f}) plus usual spend for {days_since:.1f} day(s) since backup (Rs {usual:.0f}/day)"
    gap = max(0.0, est - copy_spend)
    set_setting("SPEND_FLOOR", f"{mk}|{gap:.2f}")
    return est, gap, how

def _lost_tabs_batch(st, cands):
    """Find missing or completely blank candidate tabs in 2 requests on a quiet day (sheet titles + batchGet row 1)."""
    lost = {}
    if hasattr(st, "_req") and hasattr(st, "API") and hasattr(st, "headers"):
        meta = st._req("GET", st.API + st.id + "?fields=sheets.properties.title")
        have = {s["properties"]["title"] for s in (meta or {}).get("sheets", [])}
        present = [t for t in cands if t in have]
        heads = st.headers(present) if present else {}
        for t in cands:
            if t not in have: lost[t] = "missing"
            elif not heads.get(t):
                # Only hits when row 1 is actually blank (0 calls on a quiet day): confirm data rows are gone too.
                if hasattr(st, "_sheet_state"): st._sheet_state()["tabs"].pop(t, None)
                raw = st._all(t, fresh=True)
                if not raw or not any(raw): lost[t] = "empty"
        return lost
    d = getattr(st, "d", None)
    if isinstance(d, dict):
        for t in cands:
            if t not in d or d[t] is None: lost[t] = "missing"
    return lost

def _manual_running(now):
    t = parse_iso(S("RESTORE_RUNNING") or "")
    return bool(t and (now - t).total_seconds() < RESTORE_LOCK_H * 3600)

def _create_tab(st, tab):
    """Recreate ONLY `tab` with its header row (never touching unrelated missing tabs such as RESTORE_NEVER)."""
    if hasattr(st, "_req") and hasattr(st, "API"):
        from whatifs.core import grid_columns
        st._req("POST", st.API + st.id + ":batchUpdate", json={"requests": [{"addSheet": {"properties": {"title": tab, "gridProperties": {"columnCount": grid_columns(len(TABS[tab]))}}}}]})
        st._req("PUT", st.API + st.id + f"/values/{tab}!A1?valueInputOption=RAW", json={"values": [list(TABS[tab])]})
    elif hasattr(st, "fit_tabs"): st.fit_tabs()
    else: st.ensure_tabs()

def _parse_seen_entry(val):
    s = str(val or "")
    if s.startswith("recreated|"): return True, parse_iso(s[len("recreated|"):])
    return False, parse_iso(s)

def _lost_in_batch(st, cands):
    """What the tick's one batch read already shows, at no request: a tab the Sheet no longer holds, or one that came with no row at all (read once more, fresh, before it counts)."""
    mem = st._sheet_state(); lost = {t: "missing" for t in mem.get("missing") or () if t in cands}
    for t in cands:
        kept = mem["tabs"].get(t)
        if kept is not None and not any(kept[1]):
            mem["tabs"].pop(t, None)
            if not any(st._all(t, fresh=True) or []): lost[t] = "empty"
    return lost

def auto_restore(now=None, st=None, quick=False):
    """Daily tick check: a tab wholly missing or completely blank (header + all rows gone), seen twice in a row >= 30 min apart,
    or noted by ensure_tabs/fit_tabs when it had to recreate it, is brought back from the newest good weekly backup (once a day
    at most; never fewer rows, never RESTORE_NEVER except MONEY_TABS, never during a manual restore). Present rows written since are kept.
    quick (every tick): a quiet tick asks Google nothing for this - only its own batch read is looked at; every page is asked for once one is under watch, and by the daily learning run."""
    now = now or now_utc(); st = st or store()
    if _manual_running(now): return {"restored": [], "skipped": "manual restore running"}
    try: seen = json.loads(S("TAB_LOST_SEEN") or "{}")
    except (TypeError, ValueError): seen = {}
    if not isinstance(seen, dict): seen = {}
    today = now.strftime("%Y-%m-%d")
    if seen.get("last_day") == today: return {"restored": [], "skipped": "already restored today"}
    cands = [t for t in TABS if t not in ("WA_Chat", "Backups") and t not in BACKUP_LEFT_OUT and (t not in RESTORE_NEVER or t in MONEY_TABS)]
    watched = any(t != "last_day" for t in seen)
    lost_now = _lost_in_batch(st, cands) if quick and not watched and hasattr(st, "_sheet_state") and hasattr(st, "_req") else _lost_tabs_batch(st, cands)
    seen_before = dict(seen); due = []; recreated_due = set()
    for t in list(seen.keys()):
        if t == "last_day" or t not in cands: continue
        is_rec, _first = _parse_seen_entry(seen.get(t))
        if t not in lost_now and not is_rec: seen.pop(t, None)
    for t, _why in sorted(lost_now.items()):
        is_rec, first = _parse_seen_entry(seen.get(t))
        if first is None: seen[t] = iso(now)
        elif (now - first).total_seconds() >= LOST_CONFIRM_MIN * 60:
            due.append(t)
            if is_rec: recreated_due.add(t)
    for t in sorted(k for k in seen if k in cands and k not in due):
        is_rec, first = _parse_seen_entry(seen.get(t))
        if is_rec and first and (now - first).total_seconds() >= LOST_CONFIRM_MIN * 60:
            due.append(t); recreated_due.add(t)
    due = sorted(set(due))
    if not due:
        if seen != seen_before: set_setting("TAB_LOST_SEEN", json.dumps(seen, separators=(",", ":")))
        return {"restored": [], "waiting": sorted(set(lost_now) | recreated_due)}
    from whatifs import publish as PUB, notify as NT
    work = os.environ.get("WI_WORK", "work"); os.makedirs(work, exist_ok=True)
    b, tmp, present = _good_backup(st, work, PUB)
    if not b:
        if seen != seen_before: set_setting("TAB_LOST_SEEN", json.dumps(seen, separators=(",", ":")))
        return {"restored": [], "skipped": "no good backup"}
    t = ""; dropped_new = False
    for x in due:
        bak_x = tmp.rows(x) if x in present else []
        if x in recreated_due and (x not in present or not bak_x):
            seen.pop(x, None); dropped_new = True; continue
        if x in present and bak_x:
            t = x; break
    if not t:
        if dropped_new or seen != seen_before: set_setting("TAB_LOST_SEEN", json.dumps(seen, separators=(",", ":")))
        return {"restored": [], "skipped": "not in backup"}
    bak_rows = tmp.rows(t)
    cur_rows = [] if lost_now.get(t) == "missing" else (_fresh_rows(st, t) or [])
    target_rows, n_kept = _merge_kept_rows(t, bak_rows, cur_rows)
    if lost_now.get(t) == "missing": _create_tab(st, t)
    st.replace(t, target_rows)
    if _restore_norm(t, _fresh_rows(st, t)) != _restore_norm(t, target_rows):
        log(f"auto_restore: {t} read back different after writing", "WARN")
        return {"restored": [], "skipped": "readback mismatch"}
    extra = ""
    if t in MONEY_TABS:
        from whatifs import core as C; C.refresh_spend()
        est, gap, how = _cost_floor(bak_rows, parse_iso(b.get("ts") or ""), now)
        extra = f" This month's spending counts an extra Rs {gap:.0f} so the monthly stop stays honest (estimated Rs {est:.0f}: {how})."
    kept_note = f" {n_kept} row(s) written since then were kept." if n_kept else ""
    seen.pop(t, None); seen["last_day"] = today
    set_setting("TAB_LOST_SEEN", json.dumps(seen, separators=(",", ":")))
    try:
        day_w = _day_word(b.get("ts") or "")
        line = f"Your Sheet lost the page {t}. It is back from {day_w}'s copy ({b['name']}); what was written after that is missing.{kept_note}{extra}"
        NT.mail("backup_bad", line, f"<p>{line}</p>", buttons=(), dedupe_key=f"tab_restored|{b['name']}|{t}")
    except Exception as e:
        log(f"auto_restore notice was not sent: {scrub(e)[:120]}", "WARN")
    return {"restored": [t], "backup": b["name"]}

_MONEY_CELLS = ("BUDGET_CEILING_INR", "BUDGET_FLOOR_INR", "RUNWAY_CAP_INR", "REVENUE_SHARE", "GROWTH_REVENUE_SHARE", "MONTH_CAP_OVERRIDES")      # what governor.cap_inr reads

def _kept_after(st, since, rows):
    """What the copy does not know: (the restored Settings rows, whether they are paused because of a row written after the copy).
    The newest later row that says paused or resumed decides PAUSED; a money cell a later decision LOWERED keeps the lower figure, never a higher one."""
    from whatifs import core as C
    cells = {r.get("key"): str(r.get("value") or "") for r in rows}; new = {}
    after = lambda tab: sorted((r for r in (_rows_or_none(st, tab) or []) if str(r.get("ts") or "") > since), key=lambda r: str(r.get("ts")))
    dec = after("Decisions"); said = []
    for r in after("Run_Log"):
        m = str(r.get("message") or "")
        if m.startswith(("paused - nothing to do", "paused by the owner")): said.append((str(r["ts"]), True))
        elif m.startswith("resumed by the owner"): said.append((str(r["ts"]), False))
    said += [(str(r["ts"]), str(r.get("new")).upper() == "TRUE") for r in dec if r.get("key") == "PAUSED"]
    stopped = bool(said) and sorted(said, key=lambda x: x[0])[-1][1]
    if stopped and cells.get("PAUSED", "").upper() != "TRUE": new["PAUSED"] = "TRUE"
    last = {r.get("key"): str(r.get("new") or "").strip() for r in dec if r.get("key") in _MONEY_CELLS}
    def figure(x):
        try: return float(x)
        except (TypeError, ValueError): return None
    for k, v in last.items():
        old = cells.get(k) or str(C.DEFAULTS[k][0])
        if k == "MONTH_CAP_OVERRIDES":
            months = lambda t: {a.strip(): b.strip() for a, _, b in (e.partition("=") for e in C.month_entries(t))}
            had = months(old); low = {m: x for m, x in months(v).items() if figure(x) is not None and (figure(had.get(m)) is None or figure(x) < figure(had[m]))}
            if low: new[k] = ", ".join(f"{m}={x}" for m, x in {**had, **low}.items())
        elif figure(v) is not None and figure(old) is not None and figure(v) < figure(old): new[k] = v
    if not new: return rows, False
    out = [dict(r, value=new.pop(r.get("key"))) if r.get("key") in new else r for r in rows]
    return out + [{"key": k, "value": v, "note": ""} for k, v in new.items()], stopped

def _records_gone(st, tmp, present):
    """1 Jan 2027: is more gone than Settings? Pages of the record (RESTORE_NEVER) that hold rows in the copy and none in this Sheet: a new, empty Sheet has them all. Asked only once Settings is lost."""
    return [t for t in RESTORE_NEVER if t != "Settings" and t in present and tmp.rows(t) and not _rows_or_none(st, t)]

def _copy_day(b, tmp):
    """When the copy was made: its row says so; a file found in Drive has no row, then the newest line of its own run log does."""
    return str(b.get("ts") or "") or max((str(r.get("ts") or "") for r in tmp.rows("Run_Log")), default="")

def guard_settings(st=None, now=None, wait_s=60):
    """Stop every job if Settings is missing or has no rows. Look twice (wait_s seconds apart); restore from the newest good
    backup if still lost and tell the owner once in plain mail. If no good backup can restore it, stop with RuntimeError."""
    import time as _t
    from whatifs import core as C, notify as NT, publish as PUB
    now = now or now_utc(); st = st or store()
    cur = _rows_or_none(st, "Settings")
    if cur: return {"ok": True, "state": "ok", "restored": False}
    state = "missing" if cur is None else "empty"
    if wait_s > 0: _t.sleep(wait_s)
    cur2 = _rows_or_none(st, "Settings")
    if cur2:
        C._settings_cache = None
        return {"ok": True, "state": "healed", "restored": False}
    state = "missing" if cur2 is None else "empty"
    work = os.environ.get("WI_WORK", "work"); os.makedirs(work, exist_ok=True)
    b, tmp, present = _good_backup(st, work, PUB)
    bak_rows = tmp.rows("Settings") if (b and "Settings" in present) else []
    whole = _records_gone(st, tmp, present) if bak_rows else []
    if whole:      # 1 Jan 2027: the whole Sheet is gone (he put a new, empty one in its place): every page comes back, Settings LAST - a job cut off on the way finds Settings still lost and goes on from there
        b = dict(b, ts=_copy_day(b, tmp)); got = restore("all", RESTORE_WORD, now=now, st=st, skip=("Settings",), tell=False)
        for ln in got["lines"]:
            if "DIFFERENT" in ln: log(ln, "WARN")
        if left := _records_gone(st, tmp, present): raise RuntimeError(f"Your Sheet is empty and not every page of its record came back ({', '.join(left[:5])}). Work is stopped so nothing is made twice; the next job tries again.")
        state = "missing" if _rows_or_none(st, "Settings") is None else "empty"
    if not b or not bak_rows:
        line = "Your Sheet lost the page Settings and no good backup could bring it back. Work is stopped so nothing is made, bought, or posted."
        try: NT.out_of_band("settings_lost", line)
        except Exception as e: log(f"settings_lost alert failed: {scrub(e)[:120]}", "WARN")
        raise RuntimeError(line)
    if state == "missing": _create_tab(st, "Settings")
    st.replace("Settings", bak_rows)
    if _restore_norm("Settings", _fresh_rows(st, "Settings")) != _restore_norm("Settings", bak_rows):
        line = "Your Sheet lost the page Settings and restoring it did not read back equal. Work is stopped so nothing is made, bought, or posted."
        try: NT.out_of_band("settings_lost", line)
        except Exception: pass
        raise RuntimeError(line)
    kept, stopped = _kept_after(st, str(b.get("ts") or ""), bak_rows)
    if kept is not bak_rows:
        st.replace("Settings", kept)
        if _restore_norm("Settings", _fresh_rows(st, "Settings")) != _restore_norm("Settings", kept):
            line = "Your Sheet lost the page Settings and restoring it did not read back equal. Work is stopped so nothing is made, bought, or posted."
            try: NT.out_of_band("settings_lost", line)
            except Exception: pass
            raise RuntimeError(line)
    C._settings_cache = None
    day_w = _day_word(b.get("ts") or "")
    if whole:
        try: _cost_floor(tmp.rows("Cost_Log"), parse_iso(b["ts"]), now)      # what was spent since the copy counts against the month's stop
        except Exception as e: log(f"the month's spending since the copy was not estimated: {scrub(e)[:120]}", "WARN")
        t = parse_iso(b["ts"]); line = (f"Your Google Sheet was empty. All its pages are back from the copy of {f'{t:%A %d %B}' if t else 'last week'}. What was written after that day is missing: a film made since then can be made a second time, so look at the next one before it is public. "
                                        + ("It stays paused as you left it." if stopped or C.S("PAUSED", bool) else "Work goes on now."))
        try: NT.mail("backup_bad", "Your Google Sheet is back", f"<p>{html.escape(line)}</p>", buttons=(), dedupe_key=f"sheet_back|{now:%Y-%m-%d}", text=line)
        except Exception as e: log(f"the notice of the Sheet that is back was not sent: {scrub(e)[:120]}", "WARN")
        return {"ok": True, "state": state, "restored": True, "backup": b["name"], "whole": True}
    line = f"Your Sheet lost the page Settings. Work paused before making, buying, or posting anything. It is back from {day_w}'s copy ({b['name']}); any setting changed after that is missing. " + ("It stays paused as you left it." if stopped else "Work goes on now.")
    try: NT.mail("backup_bad", line, f"<p>{line}</p>", buttons=(), dedupe_key=f"tab_restored|{b['name']}|Settings")
    except Exception as e: log(f"settings restore notice was not sent: {scrub(e)[:120]}", "WARN")
    return {"ok": True, "state": state, "restored": True, "backup": b["name"]}

# The tabs archive_tabs cuts, with how many leading old rows at least before it acts. The three added 27 Dec 2026 are
# cut only where every reader looks back a bounded way (see _lead_count): Cache_Stats (this month), Scoreboard (the
# newest reading and one at least 28 days older), Org_Audit (this month), Jury_Log and Brain_Log (no production
# reader), and Backups (only rows already marked deleted).
ARCHIVE_MIN = {"Run_Log": 500, "Cost_Log": 200, "Orders_Out": 200, "Cache_Stats": 200, "Scoreboard": 100, "Org_Audit": 200, "Jury_Log": 100, "Brain_Log": 20, "Backups": 10}
_TIME_COL = {"Cache_Stats": "updated"}      # the other archived tabs carry their moment in ts; Scoreboard's is its date

def _row_time(tab, r):
    """The moment a row was written, by the tab's own time column; Scoreboard's date is a day, not a moment. None when unreadable."""
    if tab == "Scoreboard":
        try: return dt.datetime.combine(dt.date.fromisoformat(str(r.get("date") or "")), dt.time(), tzinfo=dt.timezone.utc)
        except ValueError: return None
    return parse_iso(r.get(_TIME_COL.get(tab, "ts")))

def _fresh_rows(st, tab):
    if hasattr(st, "_sheet_state"): st._sheet_state()["tabs"].pop(tab, None)
    return st.rows(tab)

def _lead_count(tab, rows, cut, cur_month):
    from whatifs import core
    n = 0
    score_newest = None
    if tab == "Scoreboard":      # the pace reads the newest row and the newest at least 28 days older (scoreboard.sub_pace): never cut within 60 days of the newest
        for r in reversed(rows):
            score_newest = _row_time(tab, r)
            if score_newest: break
    for r in rows:
        if not any(str(v or "").strip() for v in r.values()):
            n += 1; continue
        t = _row_time(tab, r)
        if not t: break
        if tab == "Run_Log":
            if t >= cut: break
        elif tab == "Orders_Out":
            if t >= cut or str(r.get("state") or "").strip() in ("out", "held"): break
        elif tab == "Backups":
            if t >= cut or str(r.get("file") or "").strip() != "deleted": break
        elif tab == "Scoreboard":
            if t >= cut or (score_newest and t > score_newest - dt.timedelta(days=60)): break
        elif tab == "Cost_Log":
            mk = core.cost_month(r.get("ts", ""))
            basis = str(r.get("basis") or "").strip()
            if not mk or mk >= cur_month: break
            if basis != "archive" and t >= cut: break
            inr_v = core.rupees(core.plain_money(r.get("inr"))) if "inr" in r else None
            if inr_v is None or (basis == "summary" and inr_v != 0): break
            u_raw = str(r.get("usd") if r.get("usd") is not None else "").strip()
            if u_raw and core.rupees(core.plain_money(u_raw)) is None: break
        elif t >= cut: break      # the tabs added 27 Dec 2026: age alone (their readers look back at most a month, or not at all)
        n += 1
    if tab == "Cost_Log" and n:
        tail_cids = {str(r.get("cid") or "").strip() for r in rows[n:] if str(r.get("cid") or "").strip()}
        if tail_cids:
            for i in range(n):
                if str(rows[i].get("cid") or "").strip() in tail_cids:
                    n = i; break
    return n

def _cost_summaries(lead):
    from decimal import Decimal
    from whatifs import core
    seen, at, groups, prov_first = set(), core.booked_rate(), {}, {}
    for r in lead:
        if not any(str(v or "").strip() for v in r.values()): continue
        ts = str(r.get("ts") or ""); p = str(r.get("provider") or "")
        if p and ts: prov_first[p] = min(prov_first[p], ts) if p in prov_first else ts
        cid = str(r.get("cid") or "").strip()
        if cid:
            if cid in seen: continue
            seen.add(cid)
        if str(r.get("basis") or "").strip() == "summary": continue
        mk = core.cost_month(ts); item = str(r.get("item") or "")
        inr_d = Decimal(str(core.rupees(core.plain_money(r.get("inr")))))
        usd_d = Decimal(str(core.row_usd(r, at)))
        k = (mk, p, item)
        if k in groups:
            g_ts, g_inr, g_usd = groups[k]
            groups[k] = (min(g_ts, ts) if ts else g_ts, g_inr + inr_d, g_usd + usd_d)
        else:
            groups[k] = (ts, inr_d, usd_d)
    for p, fts in prov_first.items():
        pkeys = [k for k in groups if k[1] == p and k[0] == fts[:7]]
        if pkeys and min(groups[k][0] for k in pkeys) > fts:
            k0 = min(pkeys, key=lambda k: groups[k][0])
            groups[k0] = (fts, groups[k0][1], groups[k0][2])
    out = []
    for (mk, p, item), (min_ts, inr_d, usd_d) in sorted(groups.items(), key=lambda x: (x[0][0], x[1][0], x[0][1], x[0][2])):
        usd_s = f"{usd_d:.8f}".rstrip("0").rstrip(".") or "0"
        cid = "arch_" + hashlib.sha256(f"{mk}|{p}|{item}|{min_ts}|{inr_d:.2f}|{usd_s}".encode()).hexdigest()[:12]
        out.append({"ts": min_ts, "episode_id": f"archive:{mk}", "item": item, "provider": p,
                    "units": 0, "inr": f"{inr_d:.2f}", "basis": "archive", "cid": cid, "usd": usd_s})
    return out

def archive_tabs(now=None, keep_days=95):
    """Archive leading old rows of the ARCHIVE_MIN tabs to private Drive, verify count+SHA-256, re-read fresh, and cut_top atomically."""
    from whatifs import core, publish as PUB
    now = now or now_utc(); cut = now - dt.timedelta(days=keep_days); cur_month = now.strftime("%Y-%m")
    st = store(); work = os.environ.get("WI_WORK", "work"); os.makedirs(work, exist_ok=True); done = {}
    for tab, min_cut in ARCHIVE_MIN.items():
        path = back = ""
        try:
            all_rows = _fresh_rows(st, tab)
            n = _lead_count(tab, all_rows, cut, cur_month)
            lead = all_rows[:n]
            summary = _cost_summaries(lead) if tab == "Cost_Log" and n else []
            if n - len(summary) < min_cut: continue
            cols = list(TABS[tab]); buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                s = io.StringIO(); w = csv.DictWriter(s, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                for r in lead: w.writerow({k: r.get(k, "") for k in cols})
                z.writestr(f"{tab}.csv", s.getvalue())
            raw = buf.getvalue(); sha = hashlib.sha256(raw).hexdigest()
            name = f"archive_{tab}_{now:%Y%m%d}_{sha[:8]}.zip"
            path = os.path.join(work, name); back = os.path.join(work, "verify_" + name)
            open(path, "wb").write(raw)
            fid, _url = PUB.drive_upload(path, name, public=False)
            PUB.drive_download(fid, back)
            got_raw = open(back, "rb").read()
            if hashlib.sha256(got_raw).hexdigest() != sha:
                log(f"archive {tab}: read-back checksum mismatch; nothing cut", "WARN"); continue
            with zipfile.ZipFile(io.BytesIO(got_raw)) as z:
                got_n = sum(1 for _ in csv.DictReader(io.StringIO(z.read(f"{tab}.csv").decode("utf-8"), newline="")))
            if got_n != n:
                log(f"archive {tab}: read-back row count {got_n} != {n}; nothing cut", "WARN"); continue
            fresh = _fresh_rows(st, tab)
            if len(fresh) < n or fresh[:n] != lead:
                log(f"archive {tab}: leading {n} row(s) changed before cut; nothing cut", "WARN"); continue
            st.cut_top(tab, n, summary)
            if tab == "Cost_Log": core.refresh_spend()
            done[tab] = n - len(summary)
            log(f"archived {tab}: {n} row(s) -> {len(summary)} summary ({name}, file={fid}, sha256={sha[:12]})")
        except Exception as e:
            log(f"archive {tab} skipped: {scrub(e)[:120]}", "WARN")
        finally:
            for p in (path, back):
                if p and os.path.exists(p): os.remove(p)
    return done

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
    """Once a year ONE mail: the three things only he can look at, because no free read shows them to us. Never in a pause: it then waits for the first day after it. Nor in a year's last quarter: January's comes soon enough.
    1 Jan 2027: the look for a claim, a strike and the earnings is asked every month now (unwatched.studio_week); the copy of the backup in a second place took its line here (docs/OWNER_IF_SOMETHING_IS_GONE.md)."""
    from whatifs import notify as NT
    from whatifs.manage import paused
    now = now or now_utc(); y = now.strftime("%Y")
    if S("YEARLY_LOOK_YEAR") == y or now.month > 9 or paused(): return ""
    text = ("Three things only you can look at, once a year. 1. The bank card at Google, Anthropic and fal: its end date, before it ends. "
            "2. The recovery phone and recovery e-mail of the Google account that owns the channel: whoever loses them loses the channel. "
            "3. A copy outside Google: in the Google Drive app look for reality_engine_backup, download the newest file and put it into your Microsoft cloud folder. If the Google account is ever locked, it is all that is left of your Sheet.")
    r = NT.mail("yearly_look", "Three things only you can look at", f"<p>{html.escape(text)}</p>", dedupe_key=f"yearly_look|{y}", text=text)
    set_setting("YEARLY_LOOK_YEAR", y); return r

# ------------------------------------------------------------------ Advisor (weekly money + growth card)
def advisor(now=None):
    from whatifs import governor as G, notify as NT
    now = now or now_utc()
    try: spent = G.own_spend_inr()                                                     # v12 V4: his own money (= the list-price spend with STRATEGY_ON FALSE)
    except Exception: spent = 0.0
    from whatifs.org import finance as FIN
    cover = FIN.cover() if FIN.on() else G.credit_cover_inr()                                # v12 V4: the Claude credit lane's cover with the CEO on, the older view without
    from whatifs import shown as SHOWN
    films = [t for _r, t in SHOWN.long_films(now) if t.strftime("%Y-%m") == now.strftime("%Y-%m")]      # the long films that went public this month
    per_film = spent / len(films) if films else 0.0
    tips = []
    rules = 0
    try:
        from whatifs import microscope as MS; rules = len(MS.active_rules())
    except Exception: pass
    if rules: tips.append(f"{rules} rule{'s' if rules != 1 else ''} learned from your own viewers {'are' if rules != 1 else 'is'} guiding the writers now.")
    from whatifs import allin as AI                                                          # MONEY SCREEN (his item 1014): the figure is the MONTH's (it said "This week"), and the whole Rs 20,000 after it
    text = (f"This month so far: spend Rs {spent:,.0f} of Rs {G.cap_inr():,.0f} for AI and services ({G.budget_mode()} mode)"
            + (f", about Rs {cover:.0f} covered by free credits" if cover > 0 else "")
            + (f"; about Rs {per_film:.0f} per long film" if per_film else "") + f". {AI.month_tile()} " + " ".join(tips[:2]))
    return NT.send("advisor", text, [("OK", "OK")], tier="week", default="noted", expires_h=24 * 6, dedupe_key=f"advisor|{now:%G-W%V}")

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
        key = row_key(r.get("item"))
        if key in MK.ITEMS:
            if r.get("expires"):
                out.append({"name": MK.NAMES[key], "date": r["expires"], "renew": MK.instructions(key)})
            continue
        if r.get("expires") and not renewed(r) and not retired(r.get("item")): out.append({"name": r.get("item"), "date": r.get("expires"), **({"renew": w, "plain": True} if (w := plain_words(r)) else {})})      # FACE2 F6: a key he marked renewed is not "next to end"; item 630 (TOOLS I3): nor a retired plan row
    return sorted(out, key=lambda x: x["date"])[:6]

def register():
    from whatifs import notify as NT
    NT.register("policy", on_answer=_policy_answer)
    NT.register("expiry", on_answer=_expiry_answer)                          # FACE2 F6: the card's "Done" (RENEWED) had no handler

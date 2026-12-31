"""Free health checks before any paid step; a red critical check stops the run before money is spent. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, shutil
from whatifs.core import S, env, log, now_utc, set_setting, FAKE, SMALL, WORK, scrub

DRIVE_LEAST_GB = 1.0      # the open rows, row 8 (23 Dec 2026): a Short's film, its kept clips and its copy need about half of this
DRIVE_KEY = "drive_full"
DRIVE_SOON_KEY = "drive_full|soon"
DRIVE_WARN_DAYS = 30

def drive_left_gb():
    """GB free in his Google Drive, None when it cannot be read or has no limit (then nothing stops)."""
    if FAKE: return None
    try:
        from whatifs.core import gdrive_headers; import requests
        q = requests.get("https://www.googleapis.com/drive/v3/about?fields=storageQuota", headers=gdrive_headers(), timeout=20).json().get("storageQuota", {})
        return (int(q["limit"]) - int(q.get("usage", 0))) / 1e9 if q.get("limit") else None
    except Exception as e: log(f"Drive's free space was not read ({scrub(e)[:80]})", "WARN"); return None

def _drive_warn(left, now=None):
    """Record today's Drive free GB and warn once (without deleting anything) when measured use over the last 30 days would fill Drive in 30 days or less."""
    from whatifs import notify as NT
    today = (now or now_utc()).date(); raw = S("DRIVE_SPACE_LOG")
    try: hist = json.loads(raw) if raw else []
    except Exception: hist = []
    kept = {}
    for row in hist if isinstance(hist, list) else []:
        try:
            d0 = dt.date.fromisoformat(str(row[0])); v0 = float(row[1])
            if 0 <= (today - d0).days <= DRIVE_WARN_DAYS: kept[str(row[0])] = round(v0, 3)
        except Exception: continue
    kept[today.isoformat()] = round(float(left), 3)
    new = [[k, kept[k]] for k in sorted(kept)]; new_s = json.dumps(new, separators=(",", ":"))
    if new_s != raw: set_setting("DRIVE_SPACE_LOG", new_s)
    span = (today - dt.date.fromisoformat(new[0][0])).days; used = float(new[0][1]) - left
    if span < 7 or used <= 0:      # one big film on one day is no pace
        NT.close_key(DRIVE_SOON_KEY, "your Google Drive is not filling up"); return None
    rate = used / span; days_left = left / rate
    if days_left > DRIVE_WARN_DAYS:
        NT.close_key(DRIVE_SOON_KEY, "your Google Drive has more than 30 days of room"); return None
    d = max(0, round(days_left)); full = today + dt.timedelta(days=d)
    NT.send("drive_full", f"Your Google Drive has {left:.1f} GB free and used about {rate * 7:.1f} GB a week over the last {span} day{'s' if span != 1 else ''}: "
            f"at that pace it will be full on {full.day} {full:%B %Y} ({d} day{'s' if d != 1 else ''}). Nothing is deleted. Make room or expand storage: "
            "https://drive.google.com/drive/quota", [("Seen", "SEEN")], tier="week", default="nothing is deleted; you are warned again once this card closes",
            expires_h=24 * DRIVE_WARN_DAYS, dedupe_key=DRIVE_SOON_KEY)
    return full

def drive_room(now=None):
    """Row 8: may a Short be paid for? No under DRIVE_LEAST_GB free: its film would be made and lost. ONE card says it; it leaves by itself at the first run that finds room."""
    from whatifs import notify as NT
    left = drive_left_gb()
    if left is None: return True
    if left >= DRIVE_LEAST_GB: NT.close_key(DRIVE_KEY, "your Google Drive has room again"); _drive_warn(left, now); return True
    NT.close_key(DRIVE_SOON_KEY, "your Google Drive is full")
    NT.send("drive_full", f"Your Google Drive has {max(0.0, left):.1f} GB free, and every new film is kept there. No new Short or long film is started until {DRIVE_LEAST_GB:.0f} GB is free: delete large files you do not need and empty the bin: "
            "https://drive.google.com/drive/quota", [("Seen", "SEEN")], tier="now", default="no new Short is started; it goes on by itself once there is room", expires_h=72, dedupe_key=DRIVE_KEY)
    return False

def run(need_voice=True):
    """Returns [(name, ok, detail, critical)]."""
    r = []
    def add(name, ok, detail="", critical=True): r.append((name, bool(ok), str(detail)[:160], critical))
    add("ffmpeg", shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg/ffprobe on the machine")
    try: free = shutil.disk_usage(WORK).free / 1e9
    except Exception: free = 99
    need = 1.0 if SMALL else 8.0            # v8.3: segments + joined video + master are about 3 GB at CRF 20; 8 GB leaves room for repairs and checkpoints
    add("disk", free >= need, f"{free:.1f} GB free (need {need:.0f})")
    from whatifs import maker as MAKER                      # v12 V1c: a voice of his is never used without his consent record (offline too: before the line below)
    add("maker voice", not MAKER.voice_issues(), "; ".join(MAKER.voice_issues()))
    try:                                               # U1 (AFB finding 2): the cell is read OUTSIDE the WhatsApp check - an error reading it is named "two screens", never "whatsapp"
        from whatifs.core import S; two = S("TWO_SCREENS_ON", bool)
    except Exception as e: two = None; add("two screens", False, f"TWO_SCREENS_ON is not readable: {scrub(e)[:100]}", critical=False)
    if two is False: add("two screens", False, "TWO_SCREENS_ON is FALSE: with it off a video you do not answer stays private for good (item 223) - set it TRUE", critical=False)   # AFB F3 (the B-OWNER audit): a warning, never a block
    if two:
        try:                                           # v12 B-OWNER (PART 8): WhatsApp's one template; a warning, never a block (the stand-in answers in fake mode)
            from whatifs import wa as WA
            if WA.configured() or FAKE:
                ts = WA.template_status(); add("whatsapp", ts == "APPROVED", f"the Open template is {ts or 'not readable'} at Meta", critical=False)
            else: add("whatsapp", False, "WhatsApp is not set up: the dashboard and e-mail carry everything", critical=False)
        except Exception as e: add("whatsapp", False, scrub(e)[:120], critical=False)
    try:                                               # v12 DRAWN-b L1b: the look bar's kit (his pictures, cell LOOK_REFS; filed online by the Floor kit task lookkit, finish-7dec 8b); a warning, never a block
        import json; from whatifs.core import S; from whatifs.org import look as LOOK
        ks = json.loads(str(S("LOOK_REFS") or "").strip() or "[]"); n = sum(1 for e in ks if e.get("file") and e.get("sha")) if isinstance(ks, list) else 0
        lwhy = f"{n} reference sheet(s) filed" if n else ("offline: two stand-in sheets" if LOOK.FAKE else "no look kit: the look bar is void on every real film until his pictures are filed online: GitHub, Actions, Floor kit, Run workflow, task lookkit, up to 4 picture links in the link box")
        add("look kit", n > 0 or LOOK.FAKE, lwhy, critical=False)
    except Exception as e: add("look kit", False, f"the look kit cannot be read ({scrub(e)[:100]})", critical=False)
    try:                                               # v12 DRIFT S10 step 29: a red outside check whose book row is looked at here is a WARNING row, never a block
        from whatifs import core as C, drift as DR
        if C.S("DRIFT_ON", bool):
            red = DR.preflight_red(); add("outside checks", not red, "; ".join(red) or "no outside check is red", critical=False)
    except Exception as e: add("outside checks", False, scrub(e)[:120], critical=False)
    try:                                               # the painted switches go on TOGETHER (28 Dec 2026): painted films at full-price pictures are over the film's stop
        from whatifs.core import S
        if S("PAINTED_ON", bool) and not S("PICTURE_HALF_PRICE_ON", bool): add("painted price", False, "PAINTED_ON is TRUE, PICTURE_HALF_PRICE_ON is FALSE: at full price a painted film is over its stop and waits - set both TRUE", critical=False)
    except Exception as e: add("painted price", False, scrub(e)[:120], critical=False)
    if FAKE: return r
    for k in ("ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "SHEET_ID", "G_REFRESH", "G_CLIENT_ID", "G_CLIENT_KEY"):
        add(f"key {k}", bool(env(k)), "present" if env(k) else "MISSING (GitHub Actions secret)")
    _google_signin(add)                                # v12 DRIFT S8 step 23: a dead sign-in alarms without Google (notify.out_of_band)
    try:
        from whatifs.models import model; add("models", bool(model("sonnet")) and bool(model("gem_flash") or model("gem_pro")), "Claude and Gemini models known")
    except Exception as e: add("models", False, scrub(e)[:120])
    if need_voice:
        try: import kokoro, soundfile; add("voice engine", True, "Kokoro importable")
        except Exception as e: add("voice engine", False, scrub(e)[:120])
        try:                                           # v8.10: the Gemini TTS model (a warning only: Kokoro is the automatic fallback)
            from whatifs.core import S
            if str(S("TTS_ENGINE") or "").strip().lower() == "gemini":
                from whatifs.tts_gemini import tts_model; m = tts_model(); add("gemini tts", bool(m), m or "no TTS model found - Kokoro will voice the episodes", critical=False)
        except Exception as e: add("gemini tts", False, scrub(e)[:120], critical=False)
        try:                                           # tools V1: which voice speaks (ElevenLabs on fal, or Google's) and the month's ElevenLabs money as Cost_Log counts it; a warning, never a block
            from whatifs import eleven as EL; eok, ewhy = EL.doctor(); add("voice pick", eok, ewhy, critical=False)
        except Exception as e: add("voice pick", False, scrub(e)[:120], critical=False)
    try:                                               # v8.9.2: Drive has its own Google key (G_REFRESH_DRIVE); a warning, never a block
        from whatifs.core import google_access, _gtok; google_access("drive"); dok = "drive.file" in _gtok["drive"]["scope"]
    except Exception: dok = False
    add("drive sign-in", dok, "Drive allowed" if dok else "no Drive permission: run Google Sign-in link 2 and save G_REFRESH_DRIVE", critical=False)
    try:                                               # v8.3: Drive space (the archive and the held-video bundles live there); a warning, never a block
        left = drive_left_gb()
        if left is not None:
            add("drive space", left >= 3.0, f"{left:.1f} GB free in Drive (need 3)", critical=False)
            if left >= DRIVE_LEAST_GB: _drive_warn(left)
    except Exception: pass
    try:                                               # v12 V2d: the hero clip model is on fal's listing, active, and still takes what its row says; a warning, never a block (the Steward's next model stands ready)
        from whatifs import clips as CL; cok, cwhy = CL.preflight(); add("clip model", cok, cwhy, critical=False)
    except Exception as e: add("clip model", False, scrub(e)[:120], critical=False)
    try:                                               # v12 DRAWN-b (3.5): where the restyle trial stands - a warning, never a block
        from whatifs import clips as CLR; rok, rwhy = CLR.restyle_preflight(); add("restyle", rok, rwhy, critical=False)
    except Exception as e: add("restyle", False, scrub(e)[:120], critical=False)
    add("fonts", os.path.exists("fonts/Anton-Regular.ttf") or os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), "headline font (falls back to a plain font)", critical=False)
    return r

SIGNIN_ITEM = "Google sign-in (G_REFRESH)"          # v12 DRIFT S8: its Expiry_Calendar row (caretaker.EXPIRY_SEED holds it too)

def _google_signin(add):
    """v12 DRIFT S8 step 23: the Google sign-in check. A dead sign-in (core.GoogleSignInDead: Google answered invalid_grant) is critical AND sends
    the alarm that needs no Google (notify.out_of_band, once a day) - episode._preflight_mail needs the same dead sign-in, so it is no longer the
    only path. Any other failure (Google busy, a 500) is critical as before and is NOT called dead. A good sign-in dates its calendar row."""
    from whatifs import core as C
    try: C.google_access()
    except C.GoogleSignInDead as e:
        add("google sign-in", False, scrub(e)[:120]); signin_dead(e)
        return
    except Exception as e: add("google sign-in", False, scrub(e)[:120]); return
    add("google sign-in", True, "token refreshed")
    if env("G_REFRESH_YT"):                              # 23 Dec 2026: the channel's own key
        try: C.google_access("yt"); add("youtube sign-in", True, "token refreshed")
        except Exception as e:
            add("youtube sign-in", False, scrub(e)[:120])
            if isinstance(e, C.GoogleSignInDead): signin_dead(e)
    if not C.S("DRIFT_ON", bool): return                  # DRIFT_ON FALSE: the older check - nothing dated, nothing said
    for kind in ("main", "yt") if env("G_REFRESH_YT") and C._gtok["yt"].get("v") else ("main",):
        try: signin_dated(C._gtok[kind].get("rt_exp"), *((YT_ITEM, YT_RENEW, "the YouTube channel's own sign-in") if kind == "yt" else ()))
        except Exception as e: log(f"the Google sign-in's end date was not written ({scrub(e)[:120]})", "WARN")

CHANGED = "Did you change your Google password? Then do the sign-in again"      # C1: the likeliest cause, first

def signin_dead(e):
    """The alarm of a dead Google sign-in, sent without Google (notify.out_of_band, once a day). G2 (22 Dec 2026): called by the pre-flight AND by every job
    that dies of it (cli.main) - with the sign-in gone a job dies at its first Sheet read, long before any pre-flight, and he was never told."""
    from whatifs import notify as NT, drift as DR
    if e.kind == "drive" and env("G_REFRESH_DRIVE"):      # Drive's own key: the Sheet and the mail still work, so an ordinary card carries it
        NT.send("pipeline_stop", f"The sign-in of Google Drive ended: no film is kept or made until it is made again. {CHANGED}, once: in GitHub's Actions page run \"Google Sign-in (one time)\" with the box empty; that run mails both links "
                "whole by e-mail (subject \"[Reality Engine] Your two sign-in links\") and you follow link 2 from that mail; the new key goes into the secret G_REFRESH_DRIVE", dedupe_key="pipeline_stop|drive_signin"); return
    if e.kind == "yt":                                    # the channel's own key: everything of Google's but YouTube still works, so an ordinary card carries it
        NT.send("pipeline_stop", f"The sign-in of the YouTube channel ended: no film goes up until it is made again. {CHANGED}, once: in GitHub's Actions page run \"Google Sign-in (one time)\" with the word channel "
                "in the box; that run mails you its link whole by e-mail (subject \"[Reality Engine] Your two sign-in links\" - GitHub hides the client's name in its log, so no link there works), and you follow that link; the new key goes into the secret G_REFRESH_YT", dedupe_key="pipeline_stop|yt_signin"); return
    if DR.on_cached("DRIFT_ON"):                         # its switch, read from memory only: the Sheet may be what is dead (none in memory = TRUE)
        NT.by_github(NT.SIGNIN)                          # C1: a changed password ends the mail with the sign-in, and WhatsApp can be dead too; its own 24 hours are kept at GitHub, so it is asked by every tick
        NT.out_of_band("google_signin_dead", f"the Google sign-in is dead ({scrub(e)[:120]}): no Sheet, no mail, no new Short and no upload works until it is made again. {CHANGED}, once: in GitHub's "
                       "Actions page run \"Google Sign-in (one time)\" with the box empty; that run mails both links whole by e-mail (subject \"[Reality Engine] Your two sign-in links\" - GitHub hides the client's name in its log, so no link there works) and you follow link 1 from that mail; the new key goes into the secret G_REFRESH. If the main key itself has ended, no mail can come: that same run then prints the links in two parts in its log, to put together without blanks")

YT_ITEM, YT_RENEW = "YouTube sign-in (G_REFRESH_YT)", 'run "Google Sign-in (one time)" with the word channel in the box again; for good: the consent screen In production'      # 24 Dec 2026: the channel's own key ends like the main one

def signin_dated(rt_exp, item=SIGNIN_ITEM, renew="Google Sign-in link 1 again; for good: the consent screen In production", whose="the sign-in"):
    """v12 DRIFT S8 step 23 (b): a time-limited sign-in (Google sends refresh_token_expires_in only for a project in Testing) writes / updates its
    Expiry_Calendar row with that date (caretaker.expiry_check cards it at 14 and 3 days) and says ONCE the one step only he can do. No date = a
    sign-in without an end: its row, if any, is tagged noend (caretaker.mark_noend) and never asked for a date. Returns the date written or ""."""
    if not rt_exp:                                       # T-DR-8b (review change 12): read with no end date = the tag noend, no card asks a date
        from whatifs.core import store as _store
        from whatifs import caretaker as CT
        st = _store(); row = next((r for r in st.rows("Expiry_Calendar") if r.get("item") == item), None)
        if row and "noend" not in str(row.get("reminded") or "").split(","): CT.mark_noend(st, row)
        return ""
    import datetime as dt
    from whatifs.core import store
    from whatifs import notify as NT
    day = dt.datetime.fromtimestamp(float(rt_exp), dt.timezone.utc).strftime("%Y-%m-%d")
    st = store(); have = {r.get("item"): r for r in st.rows("Expiry_Calendar")}
    if item not in have:
        st.append("Expiry_Calendar", [{"item": item, "expires": day, "renew": renew, "reminded": ""}]); told = ""
    else:
        told = str(have[item].get("reminded") or "")
        if have[item].get("expires") != day: st.update("Expiry_Calendar", "item", item, {"expires": day})
        if "noend" in told.split(","): told = ",".join(x for x in told.split(",") if x != "noend"); st.update("Expiry_Calendar", "item", item, {"reminded": told})
    if "testing" not in told.split(","):
        NT.send("google_testing", f"the Google project is in Testing: {whose} dies every 7 days until its consent screen is set to In production",
                tier="week", default="nothing changes: the sign-in keeps ending every 7 days, and each end is an alarm", dedupe_key="google_testing|once")
        st.update("Expiry_Calendar", "item", item, {"reminded": ",".join([x for x in told.split(",") if x] + ["testing"])})
    return day

def check(need_voice=True):
    """(ok, text). ok is False only when a CRITICAL check failed."""
    res = run(need_voice); bad = [x for x in res if not x[1]]
    crit = [x for x in bad if x[3]]
    for n, ok, d, c in bad: log(f"pre-flight {'FAILED' if c else 'warning'}: {n}: {d}", "WARN" if not c else "ERROR")
    return not crit, "; ".join(f"{n}: {d}" for n, ok, d, c in crit)

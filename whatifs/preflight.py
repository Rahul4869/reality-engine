"""Free health checks before any paid step; a red critical check stops the run before money is spent. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os, re, shutil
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
    live = S("KEYS_LIVE_ON", bool)      # JOB K88: the keys are tried, not only seen; the Sheet's and Google's own keys stay as before (the sign-in rows below)
    for k in ("SHEET_ID", "G_REFRESH", "G_CLIENT_ID", "G_CLIENT_KEY") if live else ("ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "SHEET_ID", "G_REFRESH", "G_CLIENT_ID", "G_CLIENT_KEY"):
        add(f"key {k}", bool(env(k)), "present" if env(k) else "MISSING (GitHub Actions secret)")
    if live:
        try: key_rows(add)
        except Exception as e: add("live keys", False, f"the keys were not tried ({type(e).__name__}): weather", critical=False)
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
                from whatifs.tts_gemini import tts_model; m = tts_model(); add("gemini tts", bool(m), m or "no Google voice model was found", critical=False)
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


# ------------------------------------------------------------------ JOB K88: every key tried live and free before a film begins, side by side; the switches a film stands on, read in the same look
KEY_WAIT_S, KEYS_KEEP_H = 10.0, 6.0      # each read at most 10 s; a result is kept 6 hours, so that a tick does not ask again
KEYS = {      # service: (its name for him, where the key is renewed, the secret it is kept in - named, never its value)
    "claude": ("Claude (Anthropic)", "https://console.anthropic.com/settings/keys", "ANTHROPIC_KEY"),
    "gemini": ("Gemini (Google AI Studio)", "https://aistudio.google.com/app/apikey", "GEMINI_KEY"),
    "fal": ("fal", "https://fal.ai/dashboard/keys", "FAL_KEY"),
    "youtube": ("YouTube (the channel's sign-in)", 'GitHub, Actions, "Google Sign-in (one time)" with the word channel in the box', "G_REFRESH_YT"),
    "meta": ("Meta (Instagram and Facebook)", "https://business.facebook.com/settings/system-users", "META_PAGE_KEY")}
POSTING = ("youtube", "meta")      # a refused key of these stops no film: the film goes on, he is told
SWITCHES = {"MOVERS": "the mover", "PAINT_SHEET_KIND": "the painter", "VOICE_ENGINE_PICK": "the voice"}      # the switches a film must stand on (their values: switch_fault)


def _get(url, headers=None, params=None):
    import requests
    return requests.get(url, headers=headers or {}, params=params or {}, timeout=KEY_WAIT_S)


def _said(code, body, refused=(401, 403)):
    """(state, detail) of one answer: ok | refused | weather. No answer, a 5xx or a 429 is weather; a refusal is the seller's own word on this key."""
    if code == 200: return "ok", "answers"
    if code == 429 or code >= 500: return "weather", f"{code}"
    if code in refused: return "refused", f"{code}"
    return "weather", f"{code}"


def _claude(get):
    """The models list (the same read as manage.py's Setup, headers from models.AH)."""
    from whatifs.models import AH
    r = get("https://api.anthropic.com/v1/models", headers=AH()); return _said(r.status_code, r.text)


def _gemini(get):
    """The models list (the same read models.py makes when it looks for Google's models: GEM + models, header x-goog-api-key)."""
    from whatifs.models import GEM
    r = get(GEM + "models", headers={"x-goog-api-key": env("GEMINI_KEY")}, params={"pageSize": 1})
    if r.status_code == 400 and re.search(r"API_KEY_INVALID|API key not valid", r.text or ""): return "refused", "400 API_KEY_INVALID"
    return _said(r.status_code, r.text)


def _fal(get):
    """fal's account billing (the address scout.fal_balance reads): 401 = a key fal does not know; 403 = fal knows it but it may not read the bill: the key works."""
    from whatifs.scout import FAL
    r = get(f"{FAL}/account/billing", headers={"Authorization": f"Key {env('FAL_KEY')}"}, params={"expand": "credits"})
    if r.status_code == 403: return "ok", "403: the key is known, it may not read the bill"
    return _said(r.status_code, r.text, refused=(401,))


def _youtube(get):
    """One channels.list of our own channel: publish.yt_account, the tree's own reader ("" = it answers; "?" = it could not be asked)."""
    from whatifs import publish as PUB
    why = PUB.yt_account(unknown="?")
    return ("ok", "answers") if why == "" else ("weather", "no answer") if why == "?" else ("refused", why[:60])


def _meta(get):
    """Graph's me with the Page key (the read of manage._meta_ids): Meta's code 190 = the key has ended or is not valid."""
    from whatifs import publish as PUB
    r = get(PUB.gv() + "me", headers={"Authorization": "Bearer " + env("META_PAGE_KEY")}, params={"fields": "id"})
    if r.status_code == 400 and '"code":190' in re.sub(r"\s", "", r.text or ""): return "refused", "400 code 190"
    return _said(r.status_code, r.text)


READERS = {"claude": _claude, "gemini": _gemini, "fal": _fal, "youtube": _youtube, "meta": _meta}


def wanted():
    """{service: True where the FILM needs it, False where only the posting does}. Claude unless a stand-in may write (cell STORY_STANDIN), fal, Gemini where it judges (cell OWNERS_CUT_JUDGE);
    YouTube and Meta (while META_ON) for the posting. Drive and the Sheet are read as before (the Google sign-in rows of run)."""
    out = {"claude": not str(S("STORY_STANDIN") or "").strip(), "fal": True}
    if str(S("OWNERS_CUT_JUDGE") or "").strip().lower() == "gemini": out["gemini"] = True
    out["youtube"] = False
    if S("META_ON", bool): out["meta"] = False
    return out


def _state():
    try: d = json.loads(S("KEYS_LIVE_STATE") or "{}"); return d if isinstance(d, dict) else {}
    except (TypeError, ValueError): return {}


def switch_fault(cell):
    """"" where the switch names a value the tree knows, else why (its name and its value said)."""
    v = str(S(cell) or "").strip()
    if not v: return f"{cell} ({SWITCHES[cell]}) is empty"
    from whatifs import movers as MV, samplekinds as SK      # the sellers' own table says what can be bought (never a list typed here: the page of six would have stopped every new film)
    if cell == "MOVERS": bad = [x for x in (y.strip() for y in v.lower().split(",")) if x and x not in (MV.MODAL, MV.OWN) and not ((SK.KINDS.get(x) or {}).get("ext") == "mp4" and SK.KINDS[x].get("start"))]
    elif cell == "PAINT_SHEET_KIND": bad = [] if v.startswith("pic_") and (SK.KINDS.get(v) or {}).get("max_refs") else [v]      # a sheet is painted from pictures handed to it
    else: bad = [] if v.lower() in ("eleven", "google") else [v]      # the two roads of eleven.on
    return f"{cell} ({SWITCHES[cell]}) holds {', '.join(bad)!r}, a value the pipeline does not know" if bad else ""


def live_keys(now=None, get=None):
    """JOB K88 (cell KEYS_LIVE_ON): each key tried live with one free read, side by side, at most KEY_WAIT_S each; a result kept KEYS_KEEP_H hours. {service: {"state": ok|refused|weather|missing, "why", "at", "film"}}.
    A refusal is told ONCE (one urgent message naming the service and where its key is renewed, never the key) until it works again; weather is one line in the log."""
    from concurrent.futures import ThreadPoolExecutor
    from whatifs import notify as NT
    now = now or now_utc(); get = get or _get; need = wanted(); was = _state(); out, ask = {}, []
    for svc, film in need.items():
        old = was.get(svc) or {}; t = old.get("at")
        try: fresh = t and 0 <= (now - dt.datetime.fromisoformat(t)).total_seconds() < KEYS_KEEP_H * 3600
        except (TypeError, ValueError): fresh = False
        if fresh: out[svc] = dict(old, film=film)
        elif not env(KEYS[svc][2]) and svc != "youtube": out[svc] = {"state": "missing", "why": f"{KEYS[svc][2]} is not set", "at": now.isoformat(), "film": film}
        else: ask.append(svc)
    def one(svc):
        try: return READERS[svc](get)
        except Exception as e: return "weather", type(e).__name__
    with ThreadPoolExecutor(max_workers=max(1, len(ask))) as pool:
        for svc, (state, why) in zip(ask, pool.map(one, ask)): out[svc] = {"state": state, "why": str(why)[:80], "at": now.isoformat(), "film": need[svc]}
    for svc in ask:
        name, page, _secret = KEYS[svc]; r = out[svc]; key = f"key_refused|{svc}"
        if r["state"] == "ok": NT.close_key(key, f"the key of {name} works again")
        elif r["state"] == "weather": log(f"the key of {name} was not answered ({r['why']}): weather, the film goes on", "WARN")
        elif r["state"] == "refused" and (was.get(svc) or {}).get("state") != "refused":
            NT.send("pipeline_stop", f"{name} refused its key ({r['why']}). " + ("No money is spent and no new film is begun until it works again" if r["film"] else "The films go on; none goes up there until it works again")
                    + f". Renew it at {page} and put the new one in the GitHub secret {KEYS[svc][2]}.", [("Seen", "SEEN")], tier="now", urgent=True,
                    default="it is tried again by itself every 6 hours", dedupe_key=key)
    set_setting("KEYS_LIVE_STATE", json.dumps({k: {x: v[x] for x in ("state", "why", "at")} for k, v in out.items()}, separators=(",", ":")))
    return out


def key_rows(add, now=None, get=None):
    """The rows of the live look in run(): a refused or missing key the film needs is critical; a posting key, weather or an unread one never is. The switches a film stands on, each by name."""
    for svc, r in live_keys(now, get).items():
        name = KEYS[svc][0]
        if r["state"] == "ok": add(f"key {svc}", True, f"{name} answers", critical=False)
        elif r["state"] == "weather": add(f"key {svc}", True, f"{name} did not answer ({r['why']}): weather", critical=False)
        else: add(f"key {svc}", False, f"{name}: {'refused' if r['state'] == 'refused' else 'no key'} ({r['why']})", critical=bool(r["film"]))
    for cell in SWITCHES:
        if why := switch_fault(cell): add(f"switch {cell}", False, why)

"""Publishing: YouTube upload (scheduled, verified), thumbnail, captions, playlist, AI label; Instagram and Facebook Reels; Drive archive; Gmail notices. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, re, json, time, base64, functools, hashlib, html as _html
from email.mime.text import MIMEText            # v8.9.3: imported by name; the module-level email() function below would hide the `email` package
from email.mime.multipart import MIMEMultipart
import requests
from whatifs.core import set_setting, gheaders, gmain_headers, google_access, gdrive_headers, env, log, S, FAKE, retry, scrub, WORK, now_utc, iso, parse_iso, store, whole_text, whole_words

YT = "https://www.googleapis.com/youtube/v3/"
UP = "https://www.googleapis.com/upload/youtube/v3/"
def graph_version():
    v = (S("META_GRAPH_VERSION") or "v24.0").strip()
    return v if v.startswith("v") else "v" + v
def gv(): return f"https://graph.facebook.com/{graph_version()}/"

# ---------------- YouTube ----------------
def by_person(vid):
    """Did a person post this film whole, as public (shorts2.posted_by_hand)? Then nothing of ours is written to it, ever."""
    from whatifs import release as REL, storyshort as STY
    recs = [r for r in store().rows(REL.TAB) if str(r.get("native_id") or "") == str(vid)]
    if recs: return any(r.get("note") == REL.PUT_UP for r in recs)
    return any(str(r.get("yt_id") or "") == str(vid) and r.get("status") == "POSTED" and STY.told(r) for r in store().rows("Specials"))

# QUIET1 (2 January 2027): a posted video is touched by nobody but a person. Every request that WRITES to YouTube asks may_send right where it leaves (tests/test_quiet1_2jan.py reads the code for it).
def is_posted(vid):
    """Can everyone see this video, now or earlier, whoever put it up? By the upload ledger (public_at), else by YouTube's own answer of this moment. Raises when YouTube does not show it: nobody is sure then."""
    if any(r.get("public_at") for r in store().rows(LEDGER) if str(r.get("yt_id") or "") == str(vid)): return True
    fresh(vid); got = yt_read(vid)
    if not got.get("privacy"): raise RuntimeError("YouTube does not show the video")
    due = parse_iso(got.get("publish_at")); return got["privacy"] == "public" or bool(due and due <= now_utc())

def _shut(vid, visibility=False):
    """Why the door is shut for this video, "" = it is open. Raises when it cannot be settled."""
    from whatifs import comicfilm as CF, handback as HB, publicdoor as DOOR
    fid, kind = DOOR.film_of(vid); kind = "short" if kind == "short" else "long"
    return ("a person put it up" if by_person(vid) or fid and (DOOR.hand_in(fid) == str(vid) or kind == "long" and CF._hand(fid).get("by") == "person")
            else "a draft is opened by its owner" if visibility and HB.drafted(fid, kind) else "it is posted" if is_posted(vid) else "")

def not_ours(vid):
    """The true words when OUR door, not YouTube, left a video as it is: a whole sentence with the Studio link. "" = the door is open, the cell is off, or nobody is sure: then the caller's own words stand."""
    from whatifs import handback as HB
    try: why = _shut(vid, True) if HB.hands_off() else ""
    except Exception: return ""
    return why and ({"it is posted": "It is posted, and the program changes nothing on a posted video"}.get(why, "A person put it up or opens it, and the program changes nothing on such a video")
                    + f". Set it to Private yourself in YouTube Studio: https://studio.youtube.com/video/{vid}/edit")

def may_send(vid="", what="a change", visibility=False):
    """THE ONE QUESTION at the lowest door (cell POSTED_HANDS_OFF_ON): a program writes only to a video it put up itself and that nobody has seen yet. So its own upload gets its words, cover, captions, list and hour and is opened, whatever step we are
    in; what a person put up, and what is public, is only read. `visibility`: of a private draft of step 2 that is the owner's alone. No vid = the channel's own page: only while the program uploads both kinds itself.
    No, or nobody is sure = nothing is sent and one line is logged: no error, the film goes on."""
    from whatifs import handback as HB
    if not HB.hands_off(): return True
    try: why = _shut(vid, visibility) if vid else "" if HB.program("short") and HB.program("long") else "a person posts here, the program only reads"
    except Exception as e: why = f"it could not be settled ({scrub(e)[:80]})"
    if why: log(f"YouTube: {what} of {vid or 'the channel'} is not sent: {why}")
    return not why

def _mark_open(vid, at=""):
    """A program puts a video it uploaded itself on view, now or at the hour `at`, while its kind stands in step 3: written on its ledger row (`opened`). "" on every other way. Never raises: without the mark no comment is sent, and that is the safe side."""
    from whatifs import handback as HB
    try:
        r = next((x for x in store().rows(LEDGER) if str(x.get("yt_id") or "") == str(vid)), None)
        if r is not None: store().update(LEDGER, "yt_id", vid, {"opened": (f"program at {iso(parse_iso(at))}" if at else "program") if r.get("kind") in ("short", "long") and HB.talks(r["kind"]) else ""})
    except Exception as e: log(f"{vid}: who opened it was not written down ({scrub(e)[:80]}): it gets no comment of ours", "WARN")

OPEN_MIN = 10      # a video that became public so many minutes from the hour the program gave it was opened by that hour; any other minute is a person's

def _not_by_us(vid):
    """Did a program put this video up AND open it? "" = yes, by the ledger's mark and by YouTube's own answer: nobody's hand is on it and it is public since the hour the program gave it. Else why not. Raises when it cannot be read."""
    from whatifs import comicfilm as CF, handback as HB, publicdoor as DOOR
    r = next((x for x in store().rows(LEDGER) if str(x.get("yt_id") or "") == str(vid) and vid), {}); kind, mark = r.get("kind"), str(r.get("opened") or ""); fid = DOOR.film_of(vid)[0]
    if kind not in ("short", "long") or not fid: return "no film of ours holds it"
    if not mark.startswith("program"): return "nothing says that the program opened it"
    if by_person(vid) or HB.drafted(fid, kind) or DOOR.hand_in(fid) == str(vid) or kind == "long" and CF._hand(fid).get("by") == "person": return "a person put it up or opened it"
    got = yt_read(vid)
    if got.get("privacy") != "public": return "it is not public"
    if " at " in mark:
        at, was = parse_iso(mark.split(" at ")[1]), parse_iso(got.get("published"))
        if not at or not was or abs((was - at).total_seconds()) > OPEN_MIN * 60: return "it did not open at the hour the program gave it"
    return ""

def may_comment(vid, what=""):
    """QUIET1, THE ONE EXCEPTION at the door: the channel's first comment and its answers to viewers, under a video a program put up AND opened (the ledger's mark), and only while its kind stands in step 3 now. Everything else on it stays closed
    (may_send). No mark, a person's hand on it, or not sure = nothing is sent."""
    from whatifs import handback as HB
    if not HB.hands_off(): return True
    try:
        kind = next((x.get("kind") for x in store().rows(LEDGER) if str(x.get("yt_id") or "") == str(vid) and vid), "")
        why = "the program does not upload this kind now" if kind not in ("short", "long") or not HB.talks(kind) else _not_by_us(vid)
    except Exception as e: why = f"it could not be settled ({scrub(e)[:80]})"
    if why and what: log(f"YouTube: {what} under {vid or 'a video'} is not sent: {why}")
    return not why

OWNER_TAPS = ("Take it down", "KILL", "Take it down, wrong fact")      # contract.unpost, manage._kill_sent, factafter._answer: nothing else asks (tests/test_quiet2_2jan.py reads the code)
def take_down(vid, tap):
    """THE OWNER'S OWN TAP sets a video to Private, never to anything else (help desk 5, 2 Jan 2027). Not public yet = the usual road. Posted = only what the program itself put up AND opened (_not_by_us), in whatever step we are, tried once a tap; what a
    person put up or opened, and what nobody is sure of, stays as it is. No timer, judge, pause or silence comes here. Returns (private now?, the true words when our own door left it alone, may the same tap be tried again at a later run?)."""
    from whatifs import handback as HB
    if tap not in OWNER_TAPS: raise ValueError("only the owner's own tap takes a video down")
    try: why = _shut(vid, True) if HB.hands_off() else ""
    except Exception: why = ""      # not settled: the usual road asks for itself, sends nothing, and the caller's old words stand
    if not why: return yt_set_privacy(vid, "private"), "", True
    try:
        if hidden(vid): return _his_act(vid), "", False      # it is private already: nothing is sent
        other = _not_by_us(vid) if why == "it is posted" else why
    except Exception as e: other = f"it could not be settled ({scrub(e)[:80]})"
    if other: log(f"YouTube: {tap} of {vid} is not sent: {other}"); return False, not_ours(vid) or NOT_SURE.format(vid), False
    fresh(vid)
    try:
        if FAKE:
            if "privacy" in (_fault("youtube", "refuse") or ()): return False, "", False
            _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), "privacy": "private", "was_public": True})
        else:
            r = requests.get(YT + f"videos?part=status&id={vid}", headers=gheaders(), timeout=30).json()
            if not r.get("items"): return False, "", False
            stt = r["items"][0]["status"]; stt["privacyStatus"] = "private"; stt.pop("publishAt", None); _yt_count("main", "update")
            rr = requests.put(YT + "videos?part=status", headers=gheaders(), json={"id": vid, "status": stt}, timeout=30); _yt_seen(rr)
            if rr.status_code >= 400: log(f"{tap} of {vid}: YouTube said {rr.status_code}: {rr.text[:300]}", "WARN"); return False, "", False
    except Exception as e: log(f"{tap} of {vid} failed: {scrub(e)[:160]}", "WARN"); return False, "", False
    log(f"YouTube: {vid} is private now by the owner's own tap ({tap})"); return _his_act(vid), "", False

NOT_SURE = "It could not be settled who opened it, so the program left it alone. Set it to Private yourself in YouTube Studio: https://studio.youtube.com/video/{}/edit"
def hidden(vid):
    """Does YouTube show it private, with no hour set?"""
    fresh(vid); got = yt_read(vid); return got.get("privacy") == "private" and not got.get("publish_at")

def _his_act(vid):
    """The daily looks know it was the owner's own act (org/risk.py), and do not tell it as YouTube's. Always True."""
    try: from whatifs.org import risk as RISK; RISK.his_own(vid)
    except Exception as e: log(f"{vid}: the owner's own take-down was not written down ({scrub(e)[:80]})", "WARN")
    return True

def _hands_off(no, door=None):
    """Help desk 4, 24 Dec 2026: every function that changes a video asks by_person first; a film posted whole stays as it was posted, and the caller gets `no`, its word for "not done". QUIET1: then the door (may_send)."""
    def wrap(f):
        @functools.wraps(f)
        def ask(vid, *a, **k):
            if by_person(vid): log(f"{vid}: a person posted this film whole: {f.__name__} writes nothing to it"); return no
            if not (door or may_send)(vid, f.__name__): return no
            fresh(vid)      # it writes: this round's shared answer is old from here on
            return f(vid, *a, **k)
        return ask
    return wrap

RAW = re.compile(r"[\[\]{}]|@@|```|</?(?!https?:)[a-z]|\b(?:TODO|TBD|FIXME)\b|(?i:\bplaceholder\b|\blorem ipsum\b|\binsert (?:the|your|a|an) \w+(?: \w+)? here\b)|(?i:^\s*(?:none|null|nan|undefined|n/a)\s*$)"
                 r"|^\s*(?:NARRATOR|VOICE ?OVER|VO|SFX|PROMPT|CAPTION|HOOK|TITLE|SCRIPT)\s*:|(?i:^\s*(?:shot|beat|scene)\s+\d+\s*(?::|-\s))"
                 r"|(?i:^\s*(?:write|return|generate|output|respond with)\b.*\b(?:json|title of|description of|hashtags|at most \d+|\d+ (?:characters|words))\b|^\s*here is the (?:title|description|caption|script|text)\b|\bas an ai (?:language )?model\b)", re.M)

def raw(text):
    """Row L109 (25 Dec 2026): the piece of order text, bracket or placeholder a public text holds, "" = none. Only what no real title, line or comment of ours ever carries is named."""
    m = RAW.search(str(text or "")); return m.group(0).strip() if m else ""

def unraw(text):
    """A text without its lines of order text: such a line is left out and noted, the rest goes out."""
    ls = str(text or "").split("\n"); bad = [l for l in ls if raw(l)]
    if bad: log(f"a public text held order text ('{raw(bad[0])[:20]}'): {len(bad)} line(s) left out", "WARN")
    return "\n".join(l for l in ls if not raw(l)) if bad else str(text or "")

def clean_meta(title, description, tags):
    """v8.3: YouTube rejects '<' and '>' and over-long fields with a 400 AFTER all the money is spent (and a retry with the same plan fails the same way). Clean them first."""
    t = re.sub(r"\s+", " ", re.sub(r"[<>]", "", str(title or ""))).strip(); t = whole_words(t, 100) or "Untitled film"
    d = re.sub(r"[<>]", "", unraw(description)).strip()
    d = whole_text(d, 4900, lambda x: len(x.encode("utf-8")))              # the limit is in BYTES, not characters
    out, seen, total = [], set(), 0
    for g in (g for g in tags or [] if not raw(g)):
        g = re.sub(r"\s+", " ", re.sub(r'[<>",]', "", str(g))).strip()[:30]
        cost = len(g) + (2 if " " in g else 0) + 1
        if not g or g.lower() in seen or total + cost > 450 or len(out) >= 30: continue
        seen.add(g.lower()); out.append(g); total += cost
    return t, d, out

FAKE_SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?offline="      # the stand-in's session address: under UP, as a real one

def _resume_point(loc, size):
    """Ask an open resumable-upload session how much it has. ('done', video_id) | ('at', bytes_received) | ('unknown', None) (PATCH1 B3: the question
    itself was lost on the network, or the answer says neither - the session may hold a whole video, so it is asked again, never replaced) | None: a plain
    "gone" (404, 410), the ONE answer that lets a new session begin (24 Dec 2026: a 503 to this question put a second copy of one film on the channel)."""
    if loc.startswith(FAKE_SESSION):                    # offline: the stand-in keeps what was sent
        vid = loc[len(FAKE_SESSION):]; return ("done", vid) if _fake_get("youtube", vid) else ("at", 0)
    try:
        r = requests.put(loc, headers={"Authorization": gheaders()["Authorization"], "Content-Length": "0", "Content-Range": f"bytes */{size}"}, timeout=60)
    except requests.RequestException: return ("unknown", None)
    if r.status_code in (200, 201):
        try: return ("done", r.json()["id"])
        except Exception: return ("done", None)          # JOB 19 (3): a finished upload whose answer holds no id is DONE, id unknown - never "start a new one"
    if r.status_code == 308:
        rng = r.headers.get("Range"); return ("at", int(rng.split("-")[1]) + 1 if rng else 0)
    return None if r.status_code in (404, 410) else ("unknown", None)

def yt_body(title, description, tags, publish_at=None, made_for_kids=False, ai_label=True, privacy=None, category=None):
    """v12 V2c-b2: the whole request body of a YouTube upload, built WITHOUT a network call - the upload sends exactly this, in real and in offline
    mode, so a test (and the release sheet) can read every field. privacy: default = private when scheduled, else public (never left out: YouTube
    would decide)."""
    title, description, tags = clean_meta(title, description, tags)
    body = {"snippet": {"title": title, "description": description, "tags": tags, "categoryId": category or S("YT_CATEGORY"),
                        "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": privacy or ("private" if publish_at else "public"), "selfDeclaredMadeForKids": made_for_kids,
                       "embeddable": True, "license": "youtube", "containsSyntheticMedia": bool(ai_label)}}
    if S("PAID_DECLARE_ON", bool): body["paidProductPlacementDetails"] = {"hasPaidProductPlacement": S("YT_PAID_PLACEMENT", bool)}      # v12 DRIFT S7 step 20
    elif S("YT_PAID_PLACEMENT", bool): body["paidProductPlacementDetails"] = {"hasPaidProductPlacement": True}      # RUL-FAB-U3P 1: a sponsored video ALWAYS declares - PAID_DECLARE_ON FALSE stops only the routine "no", never a disclosure
    if publish_at: body["status"]["publishAt"] = publish_at
    return body

# v12 V2c-b2: the offline stand-in for the three platforms. An offline upload keeps the request it would have sent, and the read-back functions
# answer from it - so the release sheet's receipts are proven offline with the same code that reads the real platforms. FAKE_FAULTS lets a test make
# a platform misbehave: {"youtube": {"drift": {"ai": False}, "processing": True, "refuse": ("thumbnail",), "ignore": ("label",), "fail": True},
# "instagram": {"drift": {...}, "fail": True, "fail_cover": True}, "facebook": {"drift": {...}, "fail": True}}.
# v12 V4b step 5 (memo 3.5): "refuse" also takes "comment" and "schedule" (step 6c: and "description"); "comments" = {id: [{"id", "author", "text", "published"}]} is what
# `community.fetch_comments` answers for that id; v12 V4b step 6 (memo 3.6): "stats" = {id: {"views", "likes", "comments"}} plants what
# `yt_stats` reads.
FAKE_FAULTS = {}

def _fake_file(platform, nid):
    d = os.path.join(WORK, "_platform"); os.makedirs(d, exist_ok=True)
    return os.path.join(d, re.sub(r"[^A-Za-z0-9_.-]", "_", f"{platform}_{nid}") + ".json")

def _fake_put(platform, nid, **kw):
    """Offline: remember what `platform` was sent for the upload `nid` (merged into what is already known). Never raises."""
    try:
        p = _fake_file(platform, nid); rec = {}
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f: rec = json.load(f)
        rec.update(kw)
        with open(p, "w", encoding="utf-8") as f: json.dump(rec, f, ensure_ascii=False, default=str)
    except Exception as e: log(f"offline platform record not written: {e}", "WARN")

def _fake_get(platform, nid):
    try:
        with open(_fake_file(platform, nid), encoding="utf-8") as f: return json.load(f)
    except Exception: return {}

def _fault(platform, key, default=None): return (FAKE_FAULTS.get(platform) or {}).get(key, default)

YT_TITLE_MAX, YT_DESC_MAX_BYTES = 100, 5000      # JOB 24 part C: YouTube's own limits as the repo records them (growth.py: the 100-character title; hours.py DESC_MAX_BYTES: a description over 5,000 bytes is refused with a 400; clean_meta: '<' and '>' are refused)

def _yt_refusal(snippet):
    """JOB 24 part C: THE OFFLINE STAND-IN REFUSES AS YOUTUBE DOES - the reason YouTube's 400 would give for this snippet's title or description
    ("" = taken). It reads the snippet as sent: the code's own cut (clean_meta) is never asked."""
    t, d = str((snippet or {}).get("title", "x")), str((snippet or {}).get("description", ""))
    if not t.strip(): return "invalidTitle: the title is empty"
    if len(t) > YT_TITLE_MAX: return f"invalidTitle: the title is {len(t)} characters, over {YT_TITLE_MAX}"
    if re.search(r"[<>]", t): return "invalidTitle: the title holds '<' or '>'"
    if len(d.encode("utf-8")) > YT_DESC_MAX_BYTES: return f"invalidDescription: the description is {len(d.encode('utf-8'))} bytes, over {YT_DESC_MAX_BYTES}"
    if re.search(r"[<>]", d): return "invalidDescription: the description holds '<' or '>'"
    return ""

# ------------------------------------------------------------------ v12 V4b step 2 (B4 the doors, item 124; ALGORITHM A1): the upload ledger
LEDGER = "Upload_Hashes"          # one row per upload: its file's hash, its spoken script's hash, and the minute code first SAW it public

class ReUpload(RuntimeError):
    """An upload whose file, or whose spoken script, was already seen public: refused before any request (V4b step 2, ANTI_MYTH_ON)."""

def _file_sha(path):
    """SHA-256 of the file's bytes; "" when the file cannot be read (an empty hash matches nothing)."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
        return h.hexdigest()
    except Exception: return ""

def spoken_sha(text):
    """The `script_sha` of an upload (V4b step 2): SHA-256 of the spoken text, lower case, whitespace collapsed - a re-made copy of a published script is the
    same video; "" when the text holds no word (an empty hash matches nothing). Its callers: `episode._finish` (the long script's units, without his
    maker's line) and `release._youtube` (the words of the Short a viewer hears)."""
    said = " ".join(str(text or "").lower().split())
    return hashlib.sha256(said.encode("utf-8")).hexdigest() if re.search(r"\w", said) else ""

def _published(file_sha, script_sha):
    """Raise ReUpload when a ledger row WHOSE public_at IS SET has the same file hash, or the same non-empty script hash. A copy that never went public
    (a first attempt held private) blocks nothing."""
    for r in store().rows(LEDGER):
        if r.get("public_at") and ((file_sha and r.get("file_sha") == file_sha) or (script_sha and r.get("script_sha") == script_sha)):
            what = "render" if file_sha and r.get("file_sha") == file_sha else "spoken script"
            raise ReUpload(f"refused: this {what} went public as {r.get('yt_id')} at {r.get('public_at')} - a public video is never uploaded again (V4b, ANTI_MYTH_ON)")

def _ledger_add(vid, kind, file_sha, script_sha, now=None):
    """The row of a successful upload. Never raises: a raise here would make a caller retry an upload that went through."""
    try: store().append(LEDGER, [{"ts": iso(now or now_utc()), "yt_id": vid, "kind": kind, "file_sha": file_sha, "script_sha": script_sha, "public_at": ""}])
    except Exception as e:
        log(f"upload ledger: the row of {vid} was not written ({e})", "ERROR")
        try:
            from whatifs import notify as NT; NT.send("ledger_miss", f"The upload of {vid} went through, but its row on the upload ledger was not written: the guard against posting the same file twice does not know it. Nothing to tap.", tier="now", dedupe_key=f"ledger|{vid}")      # RUL-U1c C3: never only a log line
        except Exception as x: log(f"upload ledger: the owner row for {vid} was not sent ({x})", "ERROR")

def _ledger_open(kind, file_sha, script_sha, size, loc, now=None):
    """24 Dec 2026: the address of an upload stands on the ledger BEFORE its first byte leaves, so a job killed in the middle is asked for by the next one
    (`orphan`). Returns the row's mark. A row that cannot be written raises: no byte leaves."""
    mark = f"{UNKNOWN_UP} {size} {loc}"
    store().append(LEDGER, [{"ts": iso(now or now_utc()), "yt_id": mark, "kind": kind, "file_sha": file_sha, "script_sha": script_sha, "public_at": ""}]); return mark

def _ledger_done(mark, vid, kind, file_sha, script_sha, now=None):
    """The upload went through: its own row names the video now; no such row = a new one. Never raises (as `_ledger_add`)."""
    try:
        if mark and store().update(LEDGER, "yt_id", mark, {"yt_id": vid}): return
    except Exception as e: log(f"upload ledger: the row of {vid} was not settled ({scrub(e)[:120]}): it gets one of its own", "WARN")
    _ledger_add(vid, kind, file_sha, script_sha, now)

def _ledger_drop(mark):
    """YouTube refused these bytes, or the session is gone with nothing whole in it: no film came of that upload, its row is settled. Never raises."""
    try:
        if mark: store().update(LEDGER, "yt_id", mark, {"yt_id": ""})
    except Exception as e: log(f"upload ledger: a refused upload's row was not settled ({scrub(e)[:120]}): the next run asks its session", "WARN")

ORPHAN_H = 72          # PATCH1 B4 (M7-cut): how old (hours) an upload no row holds may be and still be adopted instead of uploaded again
UNKNOWN_UP = "upload_unknown"          # PATCH2 P1: the yt_id word of a ledger row whose upload may or may not have reached YouTube: "upload_unknown <bytes> <session>"

def orphan(script_sha, kind="long", now=None):
    """PATCH1 B4 (M7-cut): the yt_id of an upload that went through but whose row was never written - the NEWEST row of tab Upload_Hashes with this
    kind and this spoken script, an empty public_at and a ts at most ORPHAN_H hours old, whose yt_id stands on NO row of tab Episodes (a Short's - PATCH2 M7 -
    nor on a youtube record of tab Release_Sheet or a row of tab Specials). "" when none,
    when script_sha is empty or ANTI_MYTH_ON is off. A read error is NOT caught: the caller then uploads nothing (never a second copy on a guess).
    PATCH2 P1: a row "upload_unknown <bytes> <session>" (an upload that gave up while its session could not be asked) is settled first by asking that
    session (`_ask_unknown`): the whole video - its id is adopted; a part - no video; the question lost again, an answer that does not say, or an
    address that is not YouTube's (D2) - it raises."""
    if not script_sha or not S("ANTI_MYTH_ON", bool): return ""
    from whatifs.core import parse_iso
    st = store(); t = now or now_utc()
    held = {str(e.get("yt_id")) for e in st.rows("Episodes") if e.get("yt_id")}
    if kind == "short": held |= {str(r.get("native_id")) for r in st.rows("Release_Sheet") if r.get("platform") == "youtube" and r.get("native_id")} | {str(r.get("yt_id")) for r in st.rows("Specials") if r.get("yt_id")}      # PATCH2 M7: a Short's id stands on its release record and on its own row
    best, best_t = "", None
    for r in st.rows(LEDGER):
        vid = str(r.get("yt_id") or "")
        if not vid or r.get("kind") != kind or r.get("script_sha") != script_sha or r.get("public_at") or vid in held: continue
        ts = parse_iso(r.get("ts"))
        if ts is None or (t - ts).total_seconds() > ORPHAN_H * 3600: continue
        if vid.startswith(UNKNOWN_UP + " "):                           # PATCH2 P1: an upload that may be on YouTube - its session is asked first, never a second copy on a guess
            vid = _ask_unknown(st, vid)
            if not vid or vid in held: continue
        if best_t is None or ts >= best_t: best, best_t = vid, ts
    return best

def _fake_uploads():
    d = os.path.join(WORK, "_platform"); fs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    ids = [f[len("youtube_"):-len(".json")] for f in fs if f.startswith("youtube_") and f.endswith(".json")]
    return [(v, ((_fake_get("youtube", v).get("sent") or {}).get("snippet") or {}).get("title"), _fake_get("youtube", v).get("at") or "") for v in ids]

def on_channel(title, since=None):
    """The id of the newest of the channel's last 50 uploads with exactly this title that no record holds ("" = none): for a Short whose run died between the
    upload and every record of it (release._look_for). since = when that run began: an older upload is not it (ten minutes are allowed for the clocks).
    Two reads, two quota units; the channel's own sign-in also shows its private videos. A read that fails raises: never "not there" on a guess."""
    return unheld(title, since)[0]

def uploads():
    """The channel's last 50 uploads, newest first: [(id, title, when it was published)]. Raises when they cannot be read. A channel that has no film has no list either: YouTube answers 404 playlistNotFound
    (its tracker, issue 252506302), and the first film of a new channel would wait for ever. That 404 also comes by mistake (issue 581922005): it is believed only when the channel counts no public film, and the private ones, which that count leaves out, are then searched for (search.list forMine)."""
    if FAKE: return _fake_uploads()
    def ask(what, **q):
        r = requests.get(YT + what, headers=gheaders(), params=q, timeout=30)
        if what == "search": _yt_seen(r, "search")
        if r.status_code == 404 and none and "playlistNotFound" in r.text: return []
        if r.status_code >= 300: raise RuntimeError(f"YouTube {what} {r.status_code}: the channel's uploads could not be read")
        return r.json().get("items") or []
    none = False; ch = ask("channels", part="contentDetails,statistics", mine="true")[0]; pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]; none = str((ch.get("statistics") or {}).get("videoCount")) == "0"
    got = ask("playlistItems", part="snippet", playlistId=pl, maxResults=50)
    if none and not got:
        from whatifs import drift as DR
        if DR.yt_exceeded("search"): raise DR.QuotaHeld(f"YouTube's search quota is used up until {DR.yt_reset()}: the channel's uploads could not be read")
        _yt_count("search", "search")
        return [(i["id"]["videoId"], _html.unescape(str(i["snippet"].get("title") or "")), i["snippet"].get("publishedAt")) for i in ask("search", part="snippet", forMine="true", type="video", order="date", maxResults=50)]
    return [(i["snippet"]["resourceId"]["videoId"], i["snippet"].get("title"), i["snippet"].get("publishedAt")) for i in got]

def unheld(title, since=None):
    """`on_channel` with the time it was published: (id, time or None), ("", None) = none."""
    return next(iter(unheld_all(title, since)), ("", None))

def plain(title):
    """A title by its letters and digits alone: a file name holds no ? and no :, and Studio makes its title of the file's name (row L36, 24 Dec 2026)."""
    return "".join(c for c in str(title or "").lower() if c.isalnum())

def unheld_all(title, since=None):
    """Every video of our channel with this title (by its letters and digits: plain) that no record of ours knows, newest first: [(id, time or None)]."""
    want = plain(title); return [(v, at) for v, t, at in unheld_new(since) if plain(t) == want] if want else []

def unheld_new(since=None):
    """Every one of the channel's last 50 uploads that no record of ours knows, newest first: [(id, title, time or None)]; since = none that is older."""
    st = store(); ups = uploads(); out = []
    from whatifs.core import parse_iso
    held = {str(r.get(k)) for tab, k in (("Episodes", "yt_id"), ("Specials", "yt_id"), ("Release_Sheet", "native_id")) for r in st.rows(tab) if r.get(k)}
    for vid, t, at in ups:                                          # newest first, as YouTube lists them
        at = parse_iso(at)
        if vid not in held and not (since and at and (since - at).total_seconds() > 600): out.append((vid, t, at))
    return out

def _ask_unknown(st, mark):
    """PATCH2 P1: ask the session an unknown upload left (`mark` = its ledger row's yt_id, "upload_unknown <bytes> <session>"). It holds the whole
    video: the row takes the video's id, which is returned (adopted, never uploaded again). It holds a part (308): no video was made - the row's
    yt_id is emptied (settled) and "" returned. The question is lost again, or the answer does not say (None): it raises - the caller uploads nothing.
    PATCH2 D2 (REVIEW_P): the row is a Sheet cell - an address that is not under UP (YouTube's own upload address, where yt_upload opens every
    session) is never asked, so the owner's Google token never goes there: ONE alarm (key upbad|<episode>), then it raises."""
    try: _w, size, loc = mark.split(" ", 2); size = int(size)
    except ValueError: size, loc = 0, ""
    if not loc.startswith(UP):                                       # PATCH2 D2: no request, no token, to an address read from the Sheet that is not YouTube's upload address
        from whatifs.core import JOB
        ep = JOB.get("episode") or "this script"
        try:
            from whatifs import notify as NT
            NT.send("pipeline_stop", f"The upload of {ep} is stopped: the upload address kept in your Sheet for it is not YouTube's, so nothing "
                    "was sent there and nothing is uploaded. The Sheet may have been changed: look at that row and in YouTube Studio.",
                    tier="now", urgent=True, episode=JOB.get("episode") or None, dedupe_key=f"upbad|{ep}")
        except Exception as e: log(f"upload: the alarm for a ledger row with no YouTube address was not sent ({e})", "ERROR")
        raise RuntimeError("an upload of this script may be on YouTube and its ledger row names no YouTube upload address - nothing is sent there and nothing is uploaded")
    rp = _resume_point(loc, size)
    if rp == ("unknown", None): raise RuntimeError("an upload of this script may be on YouTube and its session could not be asked - nothing is uploaded until it answers")
    if rp is None: raise RuntimeError("an upload of this script may be on YouTube and its session gave no answer that says - nothing is uploaded until it does")      # REVIEW_P D1: a 5xx/429/401/403, a 404/410 or a 200/201 whose id cannot be read is NOT "no video"
    if rp and rp[0] == "done" and not str(rp[1] or "").strip(): raise RuntimeError("an upload of this script may be on YouTube and its session answered done with no id - nothing is uploaded until it answers")      # REVIEW_P round 2: a finished upload (200/201) with an empty id is never "no video"
    vid = rp[1] if rp and rp[0] == "done" else ""
    st.update(LEDGER, "yt_id", mark, {"yt_id": vid})
    return vid

class UploadIdLost(RuntimeError):
    """JOB 19 (3): YouTube said the upload is complete (200/201) but its answer holds no readable video id: the video is there, its id unknown.
    Never tried again and never uploaded a second time: held, with ONE alarm (`_upload_unknown`)."""

def _upload_unknown(path, loc, kind, fsha, script_sha, led, now=None, status=None, why=None, row=""):
    """PATCH2 P1: an upload gave up while its open session could not be asked - the session may hold the whole video. With the ledger on, ONE row on
    tab Upload_Hashes whose yt_id is "upload_unknown <bytes> <session>" (a long video's next run, and a Short's next release pass, asks that session first: `orphan`), then ONE alarm a
    video (pipeline_stop, key upunknown|<episode>). status = the upload body's status: PATCH2 D3 (REVIEW_P) - a copy that may be there goes public by
    itself at its publishAt, or may be public already; the alarm says which. Never raises: the upload's own error goes on."""
    from whatifs.core import JOB
    ep = JOB.get("episode") or os.path.basename(str(path)); kept = False
    when = str((status or {}).get("publishAt") or "").replace("T", " ")[:16]
    risk = (f" If it is there, it goes public by itself at {_his_time(when)} unless it is looked at in YouTube Studio first." if when else
            " If it is there, it may already be public." if (status or {}).get("privacyStatus") == "public" else "")
    if led:
        try:
            if not row: _ledger_open(kind, fsha, script_sha, os.path.getsize(path), loc, now)      # row = it stands there since before the first byte
            kept = kind == "long" and bool(script_sha)               # a long EPISODE's next run asks `orphan` (episode._finish passes its script_sha); a long upload with no script (Case Files, spinoff.py) has no such look (REVIEW_P)
            kept = kept or (kind == "short" and bool(script_sha))    # PATCH2 M7: a Short's next release pass asks `orphan` too (release._youtube, kind short)
        except Exception as e: log(f"upload ledger: the row of the unknown upload of {ep} was not written ({e})", "ERROR")
    try:
        from whatifs import notify as NT
        NT.send("pipeline_stop", (why or f"The upload of {ep} may or may not have reached YouTube: the connection was lost while asking.") + risk + " " + (
                "Nothing is uploaded again until YouTube has been looked at - the next run checks there first." if kept else
                "Look in YouTube Studio before the next run: nothing here checks it first, so it can be uploaded a second time."),
                tier="now", urgent=True, episode=JOB.get("episode") or None, dedupe_key=f"upunknown|{ep}")
    except Exception as e: log(f"upload: the alarm for the unknown upload of {ep} was not sent ({e})", "ERROR")

def seen_public(yt_id, now=None):
    """Code SAW `yt_id` public: its ledger row gets `public_at`, once. True only when it set the minute; nothing with ANTI_MYTH_ON off or without a row.
    Never raises."""
    try:
        if not yt_id or not S("ANTI_MYTH_ON", bool): return False
        st = store(); rs = [r for r in st.rows(LEDGER) if str(r.get("yt_id")) == str(yt_id)]
        if not rs or any(r.get("public_at") for r in rs): return False
        return bool(st.update(LEDGER, "yt_id", yt_id, {"public_at": iso(now or now_utc())}))
    except Exception as e: log(f"upload ledger: {yt_id} not marked public ({e})", "WARN"); return False

def _yt_count(bucket, what):
    """v12 DRIFT S7 step 21: count a costly YouTube call in the day's quota ledger (drift.yt_spend), one line BEFORE its request."""
    from whatifs import drift as DR; DR.yt_spend(bucket, None, what)

def _yt_units(units, what):
    """As _yt_count, for a call whose price is given."""
    from whatifs import drift as DR; DR.yt_spend("main", units, what)

def _yt_seen(r, bucket="main", now=None):
    """v12 DRIFT S7 step 22: the reply of a counted call - a 403 quotaExceeded marks its bucket and alarms once (drift.yt_seen). Returns the reply."""
    from whatifs import drift as DR; DR.yt_seen(r, bucket, now); return r

def _paid_unset(vid):
    """RUL-U3R 3 (READERS_U3R_sf 1) + RUL-U3B 3: the insert refused the paid-placement field and the set right after failed or did not read back.
    With YT_PAID_PLACEMENT TRUE (a sponsored video) it is told to him once a video (the existing card kind api_drift at tier now: his alarm list is
    fixed, RULINGS_U3a 3 (a)) and, for a long video, written to its episode notes (episode.py:1036; a Short's note is not kept - the card is its one
    carrier); never only a log line. With FALSE (the default) the missing field is YouTube's own default (no paid promotion): nothing is wrong, so
    nothing is sent and nothing is noted. Never raises: the upload went through."""
    if not S("YT_PAID_PLACEMENT", bool): log(f"upload {vid}: the paid-placement field was refused on insert and not confirmed after; YT_PAID_PLACEMENT is FALSE = YouTube's own default, nothing to set", "WARN"); return      # RUL-U3B 3: never a card for an already-OFF field
    log(f"upload {vid}: the paid-placement setting could NOT be set after the insert refused it - set it in YouTube Studio", "ERROR")
    try:
        from whatifs.core import note_degraded; note_degraded(f"paid-placement setting NOT set on {vid}")
        from whatifs import notify as NT
        txt = (f"YouTube refused the paid-promotion setting when video {vid} was uploaded, and setting it right after failed or did not hold. In YouTube Studio open "
               "the video, Details, and set Paid promotion to ON (cell YT_PAID_PLACEMENT is TRUE: the video is sponsored).")
        NT.send("api_drift", txt, tier="now", default="the video stays as it is, without the paid-promotion setting, until it is set in Studio", expires_h=24 * 7, dedupe_key=f"paid|{vid}")
    except Exception as e: log(f"upload {vid}: the paid-placement card was not sent ({e})", "ERROR")

def _label_unset(vid):
    """AF-L6 (RULING_AUDIT part 3, Money M8): the insert refused the AI label and the set right after failed, or YouTube reads it back as an explicit
    False. Told to him once a video (card kind api_drift at tier now, as _paid_unset) and noted for the episode; never only a log line. Never raises:
    the upload went through."""
    log(f"upload {vid}: the AI label could NOT be set after the insert refused it - set it in YouTube Studio", "ERROR")
    try:
        from whatifs.core import note_degraded; note_degraded(f"AI label NOT set on {vid}")
        from whatifs import notify as NT
        txt = (f"YouTube refused the AI label (altered or synthetic content) when video {vid} was uploaded, and setting it right after failed or did not hold. "
               "In YouTube Studio open the video, Details, and set Altered content to YES.")
        NT.send("api_drift", txt, tier="now", default="the video stays as it is, without the AI label, until it is set in Studio", expires_h=24 * 7, dedupe_key=f"label|{vid}")
    except Exception as e: log(f"upload {vid}: the AI-label card was not sent ({e})", "ERROR")

def _label_unconfirmed(vid):
    """AF-L6r (review R1 of M8): the AI label was set after a refused insert with a 2xx, but the read-back left the field out or failed ({}). Not
    evidence that it did not hold (videos.list often omits it - verify_upload), so no card; but UNCONFIRMED, not confirmed: a WARN and a degraded
    note for the episode. hdgate still checks the label before the video goes public. Never raises."""
    log(f"upload {vid}: the AI label was set after the insert refused it, but the read-back did not show the field - not confirmed", "WARN")
    try:
        from whatifs.core import note_degraded; note_degraded(f"AI label set on {vid}, not confirmed by the read")
    except Exception as e: log(f"upload {vid}: the AI-label note was not kept ({e})", "WARN")

def _no_notice(short):
    """23 Dec 2026: "&notifySubscribers=false" for a Short while the newest subscriber number of tab Scoreboard (read every day, not older than a week) is under NOTIFY_FROM_SUBS: a handful of old subscribers who
    swipe it away would be its first test. "" = YouTube's own default (they are told): a long video, a channel over the line, or no number read."""
    if not short: return ""
    try:
        import datetime as dt
        from whatifs import scoreboard as SB
        week = (now_utc() - dt.timedelta(days=7)).date().isoformat(); n = next((x for r in reversed(SB._rows()) if str(r["date"])[:10] >= week for x in [SB._num(r.get("subs"), int)] if x is not None), None)
    except Exception as e: log(f"upload: the number of subscribers was not read ({scrub(e)[:80]}): YouTube's default stands", "WARN"); return ""
    return "&notifySubscribers=false" if n is not None and n < S("NOTIFY_FROM_SUBS", int) else ""

class WrongChannel(RuntimeError):
    """23 Dec 2026: the YouTube key opens another channel than the one Setup marked. Nothing was sent; release.py counts no try."""

_REFUSED = [False]      # YouTube's last answer to channel_print was a 401: it refuses our sign-in, which is no silence

def channel_print(old=False):
    """A fingerprint of the channel our YouTube key opens (old = the one G_REFRESH opens), ONE free read. None = YouTube did not say, "" = the account has
    no channel. Never the id itself: the repo and the logs are public."""
    if FAKE:
        v = _fault("youtube", "channel_old" if old else "channel", "ours")
        return None if v == "mute" else hashlib.sha256(str(v).encode()).hexdigest()[:16]
    try:
        r = requests.get(YT + "channels?part=id&mine=true", headers={"Authorization": "Bearer " + google_access()} if old else gheaders(), timeout=30)
        if not old: _REFUSED[0] = r.status_code == 401
        if r.status_code != 200: return None
        it = r.json().get("items") or []
    except Exception as e:
        log(f"YouTube was not asked which channel our key opens: {scrub(e)[:120]}", "WARN")
        from whatifs import core as C, preflight as PF
        if isinstance(e, C.GoogleSignInDead): PF.signin_dead(e)      # 24 Dec 2026: he is told by whoever meets it first, once a day's card
        return None
    return hashlib.sha256(str(it[0]["id"]).encode()).hexdigest()[:16] if it else ""

def channel_who():
    """The channel our YouTube key opens, by its name and its id, for his card and his Sheet alone (never a log): one free read."""
    try:
        if FAKE: cid, name = _fault("youtube", "channel", "ours"), _fault("youtube", "channel_name", "our channel")
        else: it = requests.get(YT + "channels?part=snippet&mine=true", headers=gheaders(), timeout=30).json()["items"][0]; cid, name = it["id"], it["snippet"]["title"]
        return f"the channel '{str(name)[:80]}' (its id: {cid})"
    except Exception as e: log(f"YouTube was not asked for the channel's name: {type(e).__name__}", "WARN"); return "a channel whose name YouTube did not say"

def mark_channel():
    """Setup, or the first film: keeps the fingerprint of the channel its key opens, once - only of the channel whose id was written into YT_CHANNEL_OURS beforehand (24 Dec 2026: the key of a third channel of his was taken for
    ours). A marked channel is never changed here: the move is meant only when the cell is emptied first. With a channel's own key the old one is asked too, and while it is silent nothing is marked: the new key may open the old
    channel. "" = marked; else what is wrong: mute, none, same, other, unnamed (no id written down), stranger (another id than the one written down)."""
    from whatifs.core import set_setting, status
    got = channel_print(); want = str(S("YT_CHANNEL_MARK") or "").strip(); step = "youtube_channel"
    if got is None: status(step, False, "YouTube did not say which channel our key opens: run Setup again"); return "mute"
    if not got: status(step, False, "the account of our YouTube key has no channel"); return "none"
    if want and got == want and not S("YT_CHANNEL_WAS"): set_setting("YT_CHANNEL_WAS", got)      # marked before that cell was there
    if want: status(step, got == want, "films go to the channel Setup marked" if got == want else "our key opens ANOTHER channel than the marked one: no film is sent. If the move is meant, empty the cell YT_CHANNEL_MARK and run Setup again"); return "" if got == want else "other"
    old = channel_print(old=True) if env("G_REFRESH_YT") else ""
    if old is None: status(step, False, "YouTube did not say which channel the old key opens, so it is not proven that the new one opens another: run Setup again"); return "mute"
    if old == got: status(step, False, "the new key opens the same channel as the old one: make the new key again and pick the new channel at its sign-in"); return "same"
    ours_ = str(S("YT_CHANNEL_OURS") or "").strip(); who = channel_who()
    if not ours_ or hashlib.sha256(ours_.encode()).hexdigest()[:16] != got:
        status(step, False, f"our YouTube key opens {who}. Nothing is marked: " + ("another id stands in the cell YT_CHANNEL_OURS" if ours_ else "no id of our channel stands in the cell YT_CHANNEL_OURS yet")); return "stranger" if ours_ else "unnamed"
    _moved(got); set_setting("YT_CHANNEL_MARK", got); status(step, True, f"films go to {who.split(' (its id')[0]}")
    _key_is_good(); return ""

OF_THE_CHANNEL = ("REACH_JOB_ID", "REACH_LAST_CREATED", "YPP_PROGRESS", "YPP_REVIEW", "OWN_FILMS_FIRST")      # cells that speak of the channel our numbers were read on

def _moved(got):
    """24 Dec 2026: the channel `got` is about to be marked. Is it another than the one this Sheet's numbers speak of (YT_CHANNEL_WAS; none written yet: a key of its own, which mark_channel proved to open another channel
    than the old one)? Then those cells are emptied, every row of tab Lifetime is closed as the old channel's (none is deleted), and our films count from now (JUDGE_FROM). What stood there goes to the log.
    Job 91 (7): a newly marked channel that already has public uploads counts from the hour of the oldest of them, and the rows of its own videos stay open."""
    from whatifs import lifetime as LIFE
    from whatifs.core import set_setting
    was = str(S("YT_CHANNEL_WAS") or "").strip()
    if (was and was != got) or (not was and env("G_REFRESH_YT")):
        now = iso(); st = store(); had = [f"{k} was '{S(k)}'" for k in (*OF_THE_CHANNEL, "JUDGE_FROM")]; n = 0
        set_setting("YT_CHANNEL_MOVED_AT", now)
        if was: set_setting("YT_CHANNEL_REPLACED_AT", now)      # one marked channel for another; not the first marking of our own
        mine, first = _its_films()      # job 91 (7): marking the channel must not wipe its first films
        for r in st.rows(LIFE.TAB):
            if str(r.get("yt_id") or "") in mine: continue      # a video of the newly marked channel is ours: its row stays open
            if not str(r.get("verdict") or "").startswith(OLD_CHANNEL): st.update(LIFE.TAB, "yt_id", r["yt_id"], {"closed": r.get("closed") or now, "verdict": f"{OLD_CHANNEL}{r.get('verdict') or ''}"}); n += 1
        start = first if first and first < now else now      # both are UTC hours of one shape
        log(f"a new YouTube channel is marked: the cells that spoke of the old one are emptied ({'; '.join(had)}), {n} rows of tab Lifetime are closed as the old channel's, our films count from {start}")
        for k in OF_THE_CHANNEL: set_setting(k, "")
        set_setting("JUDGE_FROM", start)
    set_setting("YT_CHANNEL_WAS", got)

def _its_films():
    """Job 91 (7): ({ids of the newly marked channel's last 50 uploads}, the hour YouTube gives its OLDEST PUBLIC one, or ""). The key opens that channel
    now (mark_channel proved it); two reads and one videos.list. A read that fails gives (set(), ""): the marking counts from now, as before, and says so."""
    try:
        ups = uploads(); seen = yt_look([v for v, _t, _w in ups]) if ups else {}
    except Exception as e: log(f"the newly marked channel's own uploads were not read ({scrub(e)[:120]}): our films count from now", "WARN"); return set(), ""
    if seen is None: log("YouTube did not show the newly marked channel's uploads: our films count from now", "WARN"); return set(), ""
    hours = [t for v, _t, w in ups if (seen.get(v) or {}).get("privacy") == "public" and (t := parse_iso((seen.get(v) or {}).get("published") or w))]
    import datetime as dt
    return {str(v) for v, _t, _w in ups if v}, (min(hours).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if hours else "")

OLD_CHANNEL = "Of the old channel. "

def old_channel_film(row):
    from whatifs import storyshort as ST
    moved = parse_iso(S("YT_CHANNEL_REPLACED_AT" if ST.told(row) else "YT_CHANNEL_MOVED_AT"))      # a story is made for our own channel only (story_waits): one that waited for its first mark goes
    made = parse_iso(row.get("made")) or parse_iso(row.get("ts"))
    since = parse_iso(S("JUDGE_FROM"))      # job 95 (5): made after the hour our films count from (the new channel's own first films: job 91 (7)) = one of ours
    return bool(moved and made and made < moved and not (since and made >= since))

def _key_is_good():
    """24 Dec 2026: YouTube named our channel, so every open card about its key is over (the ended sign-in's and the other channel's stood for ever)."""
    from whatifs import notify as NT
    for k in ("channel_", "wrong_channel", "yt_signin"): NT.close_key("pipeline_stop|" + k, "the YouTube key opens our channel", prefix=True)

ITS_ID = "open your Google Sheet (Settings tab), paste this channel id under YT_CHANNEL_OURS, and run Setup"
UNMARKED = {"unnamed": "Uploads are on hold: no channel is named yet. Every finished film waits in Drive, nothing is lost. If this is on purpose, do nothing.",
            "stranger": "The new YouTube key opens {who}. That is not our channel, so no film is sent. Make the YouTube key again and pick our channel at its sign-in. If this one is meant to be ours from now on: " + ITS_ID + ".",
            "same": "The new YouTube key opens the same channel as the old one, so no film is sent. Make the YouTube key again and pick the new channel at its sign-in.",
            "none": "The account of our YouTube key has no channel, so no film is sent. Make the YouTube key again and pick our channel at its sign-in."}

def tell_channel(why):
    """His one card about a key whose channel is not marked: what it opens, and what to do. No channel named yet: the hold may be on purpose, so he is told once, not again while it lasts."""
    from whatifs import notify as NT
    key = f"pipeline_stop|channel_{why}"
    if why == "unnamed" and any(r.get("dedupe_key") == key and not str(r.get("answer") or "").startswith("done:") for r in store().rows("Owner_Actions")): return
    if why in UNMARKED: NT.send("pipeline_stop", UNMARKED[why].replace("{who}", channel_who()) if "{who}" in UNMARKED[why] else UNMARKED[why], dedupe_key=key)

def ours():
    """Does our key open the channel Setup marked? Asked before anything is written on the channel itself (seo.py). One key and no mark yet = as before."""
    want = str(S("YT_CHANNEL_MARK") or "").strip(); return channel_print() == want if want else not env("G_REFRESH_YT")

def channel_check():
    """The job of the day (manage.money_check): a dead key or another channel is told the same day, not at the next film; a key that gives no answer only when a finished film waits for it. Never raises."""
    from whatifs import core as C, drift as DR, notify as NT, preflight as PF, release as REL
    if not env("G_REFRESH_YT") and not str(S("YT_CHANNEL_MARK") or "").strip(): return
    try: _right_channel()
    except WrongChannel: pass                            # he was told
    except DR.QuotaHeld as e:
        if _REFUSED[0]: e = C.GoogleSignInDead("YouTube answers 401"); e.kind = "yt"; PF.signin_dead(e)      # confirmed 401: told within a day whether or not a film waits
        elif REL.shut_out(): NT.send("pipeline_stop", f"A finished film waits because {scrub(e)[:140]}. It is tried again by itself.", dedupe_key="pipeline_stop|channel_mute")
    except Exception as e: log(f"the channel of our YouTube key was not checked today: {scrub(e)[:120]}", "WARN")

def meant_wait():
    """JOB K30 G2: the one old key and no channel marked: nothing is uploaded and that is meant: no clock, no card, no film handed to his phone."""
    return not str(S("YT_CHANNEL_MARK") or "").strip() and not env("G_REFRESH_YT")

def _right_channel():
    """THE GUARD before every upload. No mark of our channel: NOTHING is uploaded, it waits (QuotaHeld: no try is counted; .meant: a wait that is meant raises no alarm). With a channel's own key the channel is marked now
    where it can be proven, else he is told what to do. Another channel = WrongChannel, he is told. YouTube does not say which: it waits too."""
    from whatifs import drift as DR, notify as NT
    want = str(S("YT_CHANNEL_MARK") or "").strip()
    if not want:
        meant = True
        if env("G_REFRESH_YT"):
            why = mark_channel()
            if not why: return
            tell_channel(why); meant = why != "mute"      # a silent YouTube is a fault: its clock runs
            held = DR.QuotaHeld("it is not proven yet that our YouTube key opens the new channel - the upload waits, nothing is sent")
        else:
            if not any(r.get("step") == "youtube_channel" for r in store().rows("Setup_Status")):
                from whatifs.core import status
                status("youtube_channel", False, "no channel is marked yet, so no film is sent: " + ITS_ID); log("no YouTube channel is marked yet: nothing is uploaded until Setup has marked it", "WARN")
            held = DR.QuotaHeld("no YouTube channel is marked yet - the upload waits, nothing is sent")
        held.meant = meant; raise held
    got = channel_print()
    if got == want: _key_is_good(); return
    if got is None: raise DR.QuotaHeld("YouTube did not say which channel our key opens - the upload waits, nothing is sent")
    NT.send("pipeline_stop", f"The YouTube sign-in opens {channel_who()}, not ours, so no film is sent. If that was not meant: make the YouTube key again - that run mails you its links whole by e-mail - and pick our channel at its sign-in. If the channel was changed on purpose: empty the cell YT_CHANNEL_MARK, then " + ITS_ID + ".", dedupe_key="pipeline_stop|wrong_channel")
    raise WrongChannel("our YouTube key opens another channel than the one Setup marked - nothing is sent")

def story_waits():
    """24 Dec 2026: while the stories are on, a story goes to the channel Setup marked and nowhere else. Why it waits, "" = it may go. No mark and no key of the channel's own: that key opens the OLD channel, so nothing
    is sent and ONE card names the step that is missing. A key of its own and no mark: the guard marks it now or tells what it opens. Asked by release._release before any platform is sent."""
    from whatifs import drift as DR, notify as NT
    if not S("STORY_ON", bool) or str(S("YT_CHANNEL_MARK") or "").strip(): return ""
    if env("G_REFRESH_YT"):
        try: _right_channel(); return ""
        except DR.QuotaHeld: return "it is not proven yet that our key opens the new channel"
    NT.send("pipeline_stop", "A finished Short waits: the key of our new YouTube channel is missing, so nothing is posted anywhere, and nothing goes to the old channel. The step that is missing: on GitHub, tab Actions, run 'Google Sign-in (one time)' with "
            "the word channel (that run mails you its links whole by e-mail), pick the new channel, save the key you get by mail as the secret G_REFRESH_YT, then run Setup. The Short goes out by itself after that.", default="the Shorts wait; nothing goes to the old channel", dedupe_key="pipeline_stop|channel_unmarked")
    return "the key of our new channel is missing"

REFUSED_KEY = "pipeline_stop|yt_refused"

def _yt_said_no(r, now=None):
    """M9b: YouTube said no to an upload and no other card tells why. Refused on two days on which an upload was tried, none taken between (cell YT_REFUSED_ON: the first day; an accepted upload empties it) = ONE card in YouTube's own words.
    A record and a card only: it stops no film. Never raises."""
    try:
        if not 400 <= r.status_code < 500 or r.status_code in (408, 429) or "quotaExceeded" in r.text: return      # these pass by themselves; a used-up quota has its own card
        from whatifs import notify as NT
        from whatifs.core import set_setting
        day = (now or now_utc()).astimezone(NT.IST).date().isoformat(); first = str(S("YT_REFUSED_ON") or "")
        if not first: set_setting("YT_REFUSED_ON", day)
        if not first or first >= day: return
        try: err = r.json().get("error") or {}; one = (err.get("errors") or [{}])[0]; words, why = err.get("message") or one.get("message") or "", one.get("reason") or err.get("status") or ""
        except Exception: words, why = r.text, ""
        words = " ".join(re.sub(r"<[^>]*>|[<>]", " ", scrub(words)).split())[:120]
        NT.send("pipeline_stop", f"YouTube refused our uploads on two days and took none between. Open YouTube Studio on your phone, it says what it needs. Its words: \"{words}\" ({str(why)[:30]} {r.status_code}).",
                tier="now", urgent=True, default="each new upload is still tried", dedupe_key=REFUSED_KEY)
    except Exception as e: log(f"the refused upload was not counted: {scrub(e)[:120]}", "WARN")

def _yt_took():
    """YouTube took an upload: the count of refused days ends and its card closes. Never raises."""
    try:
        if not S("YT_REFUSED_ON"): return
        from whatifs import notify as NT
        from whatifs.core import set_setting
        set_setting("YT_REFUSED_ON", ""); NT.close_key(REFUSED_KEY, "YouTube takes our uploads again")
    except Exception as e: log(f"the refused upload's count was not ended: {scrub(e)[:120]}", "WARN")

class ByHand(RuntimeError):
    """A program was about to put a film on YouTube while PROGRAM_UPLOADS_ON says no: nothing was sent."""

def yt_upload(path, title, description, tags, publish_at=None, made_for_kids=False, ai_label=True, short=False, privacy=None, verify=True, hd_gate=True, now=None, script_sha="", ledger=True, category=None, guard=True):
    """privacy: v9.3.1 explicit privacy (e.g. 'private' for the upload check); default = private when scheduled, else public.
    verify: v9.3.1 (L2) read the upload back (lock detector + AI-label read-back).
    hd_gate: v12 B-OWNER (PART 9) - with HD_GATE_ON, an upload that would go public at once (no publish_at, a wanted privacy of public) goes up PRIVATE
    and gets its row on tab HD_Wait; `hdgate` makes it public when YouTube shows it in HD, or at its cap. now = the job's clock (the row's upload time).
    script_sha / ledger: v12 V4b step 2 (ANTI_MYTH_ON) - a file or spoken script already seen public is refused BEFORE any request (ReUpload); every
    upload writes its row on tab Upload_Hashes (ledger=False: none)."""
    from whatifs import handback as HB
    kind_ = "short" if short else "long"; priv_ = "private" if privacy == "private" and not publish_at else "public"
    if not HB.program(kind_, priv_) and not (not guard and priv_ == "private" and HB.upload_mode() == "EARNED"):      # guard=False = the upload check's private clip alone, started by hand, on a channel that is not ours: trust is earned on ours (FALSE still refuses it too)
        um = HB.upload_mode()
        raise ByHand(f"upload refused: PROGRAM_UPLOADS_ON is {'FALSE' if um == 'FALSE' else 'EARNED and trust is not earned yet'}, a person puts every film up - nothing was sent")      # the lowest door of all roads, the upload check's dark clip too: one switch
    led = bool(ledger) and S("ANTI_MYTH_ON", bool); fsha = _file_sha(path) if led else ""
    if led and not fsha: raise RuntimeError(f"upload refused: {os.path.basename(str(path))} could not be read to take its hash (ANTI_MYTH_ON) - nothing was sent")      # RUL-U1c C3: an empty hash matches nothing - never an unguarded upload
    if led: _published(fsha, script_sha)                     # v12 V4b step 2: the ledger is read first - before the body, the offline stand-in and every request
    gate = bool(hd_gate) and not publish_at and (privacy or "public") == "public" and S("HD_GATE_ON", bool)
    from whatifs import drift as DR, lastday as LD
    if guard and (until := LD.strike_until(now)): raise RuntimeError(f"upload refused: YouTube strike upload stop until {LD.day_words(until)}")
    if DR.yt_exceeded("upload", now): raise DR.QuotaHeld(f"YouTube's upload quota is used up until {DR.yt_reset()} - the upload waits, no request is sent")      # v12 DRIFT S7 step 22: never hammered
    if guard: _right_channel()                                             # 23 Dec 2026: only to the channel Setup marked; guard=False: the upload check's dark clip alone, which asked itself that it is NOT ours (launch._ours)
    if said := raw(clean_meta(title, "", ())[0]): raise RuntimeError(f"upload refused: its title holds order text ('{said[:20]}') - nothing was sent")      # row L109
    body = yt_body(title, description, tags, publish_at, made_for_kids, ai_label, "private" if gate else privacy, category)
    quiet = _no_notice(short)
    if FAKE:
        if _fault("youtube", "fail"): raise RuntimeError("YouTube start 503: offline fault")
        why = _yt_refusal(body.get("snippet"))                                                              # JOB 24 part C: refused as YouTube refuses it, before any record
        if why: raise RuntimeError(f"YouTube start 400: {why} (offline stand-in)")
        later = bool(_fault("youtube", "refuse_paid")) and body.pop("paidProductPlacementDetails", None) is not None      # v12 DRIFT S7: the stand-in refuses the insert field
        vid = "FAKE_" + os.path.basename(path); mark = _ledger_open("short" if short else "long", fsha, script_sha, os.path.getsize(path), FAKE_SESSION + vid, now) if led else ""
        _fake_put("youtube", vid, sent=body, url=UP + "videos?uploadType=resumable&part=" + yt_parts(body) + quiet, at=iso(now or now_utc()))
        if led: _ledger_done(mark, vid, "short" if short else "long", fsha, script_sha, now)
        if publish_at or body["status"]["privacyStatus"] == "public": _mark_open(vid, publish_at)
        if later and not (yt_set_paid(vid) and yt_read(vid).get("paid") is S("YT_PAID_PLACEMENT", bool)): _paid_unset(vid)      # RUL-U3B 3: a set is believed only on its read-back (as release.py:246)
        if gate:
            from whatifs import hdgate as HG; HG.enter(vid, "short" if short else "video", now, ai=bool(ai_label))      # as soon as the id is known
        return vid
    dims = _dims(path) if short else None          # JOB 38 (G8): the rendered file's shape, read BEFORE the upload (short_readback judges it after)
    session = {}                                   # v8.3: the upload session survives a retry, so a lost final answer can never create a second video
    later = {}                                     # v12 DRIFT S7: the insert refused the paid-placement field - set right after
    def go():
        if DR.yt_exceeded("upload"): raise DR.QuotaHeld(f"YouTube's upload quota is used up until {DR.yt_reset()} - the upload waits, no request is sent")      # v12 DRIFT S7 step 22: a retry never asks again
        size = os.path.getsize(path); chunk = 64 * 1024 * 1024; sent = 0
        if session.get("loc"):
            rp = _resume_point(session["loc"], size)
            if rp is None and session.get("whole"): rp = ("unknown", None)      # gone after its last byte had left: it may be on YouTube
            session["asked"] = rp[0] if rp else ""      # PATCH2 P1: the session's last answer ("unknown" at the give-up = a ledger row and one alarm)
            if rp and rp[0] == "unknown": raise RuntimeError("the open upload session could not be asked - the same session is asked again, never a second one")      # PATCH1 B3 (M7)
            if rp and rp[0] == "done" and not str(rp[1] or "").strip(): raise UploadIdLost("YouTube says the upload is complete but did not say the video's id")      # JOB 19 (3)
            if rp and rp[0] == "done": return rp[1]
            if rp and rp[0] == "at": sent = rp[1]; session["whole"] = False
            else: _ledger_drop(session.get("row")); session.clear()
        if not session.get("loc"):
            h = gheaders(); h.update({"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
            _yt_count("upload", "upload")      # v12 DRIFT S7 step 21: counted one line before the request (the request text is not touched)
            r = requests.post(UP + "videos?uploadType=resumable&part=" + yt_parts(body) + quiet, headers=h, json=body, timeout=60)
            if r.status_code == 400 and "containsSyntheticMedia" in r.text:
                log("upload: YouTube refused the AI label on insert; uploading without it and setting it right after (L2 read-back)", "WARN")
                body["status"].pop("containsSyntheticMedia", None); later["label"] = bool(ai_label)      # AF-L6 (M8): the label is set right after, as the paid field
                _yt_count("upload", "upload")
                r = requests.post(UP + "videos?uploadType=resumable&part=" + yt_parts(body) + quiet, headers=h, json=body, timeout=60)
            if r.status_code == 400 and "paidProductPlacement" in r.text and "paidProductPlacementDetails" in body:      # v12 DRIFT S7: as for the AI label
                log("upload: YouTube refused the paid-placement field on insert; uploading without it and setting it right after (read-back)", "WARN")
                body.pop("paidProductPlacementDetails", None); later["paid"] = True
                _yt_count("upload", "upload")
                r = requests.post(UP + "videos?uploadType=resumable&part=" + yt_parts(body) + quiet, headers=h, json=body, timeout=60)
            _yt_seen(r, "upload", now)      # v12 DRIFT S7 step 22
            if r.status_code >= 400: _yt_said_no(r, now)
            if "uploadLimitExceeded" in r.text: raise DR.QuotaHeld("YouTube takes no more uploads from this channel for now (a young channel may send fewer a day) - the upload waits")      # 24 Dec 2026
            if r.status_code >= 400: raise RuntimeError(f"YouTube start {r.status_code}: {r.text[:400]}")
            at = r.headers["Location"]; session.update(row=_ledger_open("short" if short else "long", fsha, script_sha, size, at, now) if led else "", loc=at)      # on record before the first byte
        loc = session["loc"]
        with open(path, "rb") as f:
            f.seek(sent)
            while sent < size:
                data = f.read(chunk); end = sent + len(data) - 1; session["whole"] = end + 1 >= size
                for a in range(6):
                    try:
                        rr = requests.put(loc, headers={"Authorization": gheaders()["Authorization"], "Content-Length": str(len(data)),
                                                        "Content-Range": f"bytes {sent}-{end}/{size}"}, data=data, timeout=900)
                        break
                    except requests.RequestException as e:
                        log("upload chunk retry: " + re.sub(r"upload_id=[^&\s')]+", "upload_id=***", str(e)), "WARN"); time.sleep(10 * (a + 1))      # PATCH2 D5 (REVIEW_P): the session's id never reaches the public Actions log
                else: raise RuntimeError("upload chunk failed")
                if rr.status_code in (200, 201):
                    try: return rr.json()["id"]
                    except Exception: raise UploadIdLost("YouTube says the upload is complete but did not say the video's id")      # JOB 19 (3): done, id unknown - never a second upload
                if rr.status_code != 308:
                    if rr.status_code not in (404, 410): _yt_said_no(rr, now)      # 404 / 410: the upload session ran out, no refusal
                    if a == 0 and 400 <= rr.status_code < 500 and rr.status_code not in (401, 403, 408, 429): _ledger_drop(session.get("row")); session.clear()      # a plain no to these very bytes: no film came of them, the next try is a new session
                    raise RuntimeError(f"YouTube chunk {rr.status_code}: {rr.text[:300]}")
                rng = rr.headers.get("Range"); sent = int(rng.split("-")[1]) + 1 if rng else 0; f.seek(sent)
        raise RuntimeError("upload ended without id")
    try: vid = retry(go, tries=3, wait=30, what="youtube upload", stop=(UploadIdLost, DR.QuotaHeld))
    except UploadIdLost:                                                          # JOB 19 (3): the video is on YouTube, its id unknown - held, a ledger row (the next run asks the session first) and ONE alarm
        from whatifs.core import JOB
        _upload_unknown(path, session.get("loc") or "", "short" if short else "long", fsha, script_sha, led, now, body["status"],
                        why=f"The upload of \"{str(title or 'your video').strip()[:80]}\" reached YouTube, but YouTube did not say which video it is, so it is not uploaded again by this run.", row=session.get("row") or "")      # its title, never an id; list R: "by this run" - what the NEXT run does is the sentence after it (a long upload with no script, or the ledger off: nothing checks first)
        raise
    except Exception:
        if session.get("loc") and (session.get("asked") == "unknown" or session.get("whole")): _upload_unknown(path, session["loc"], "short" if short else "long", fsha, script_sha, led, now, body["status"], row=session.get("row") or "")      # PATCH2 P1: the question was lost on the last try - a row and ONE alarm, never a silent give-up
        raise
    _yt_took()
    if led: _ledger_done(session.get("row"), vid, "short" if short else "long", fsha, script_sha, now)      # v12 V4b step 2: as soon as the id is known
    if publish_at or body["status"]["privacyStatus"] == "public": _mark_open(vid, publish_at)
    if later.get("paid") and not (yt_set_paid(vid) and yt_read(vid).get("paid") is S("YT_PAID_PLACEMENT", bool)): _paid_unset(vid)      # RUL-U3B 3: a set is believed only on its read-back (as release.py:246) - one videos.list, only on this rare path
    if later.get("label"):                                                                                    # AF-L6 (M8): set after a refused insert; videos.list often omits the field (verify_upload), so only a failed set or an explicit False is "did not hold"
        ai_ok = yt_set_label(vid, True); ai_back = yt_read(vid).get("ai") if ai_ok else None
        if not (ai_ok and ai_back is not False): _label_unset(vid)
        elif ai_back is None: _label_unconfirmed(vid)                                                         # AF-L6r (review R1): set, but the read left the field out or failed - unconfirmed: a WARN + a degraded note, no card
    if gate:
        from whatifs import hdgate as HG; HG.enter(vid, "short" if short else "video", now, ai=bool(ai_label))          # v12 B-OWNER: as soon as the id is known
    if verify:
        try: verify_upload(vid, body["status"]["privacyStatus"], publish_at, bool(ai_label))
        except Exception as e: log(f"upload read-back skipped: {e}", "WARN")
    if short:
        try: short_readback(vid, dims, title)              # JOB 38 (G8): is it really a Short - one card on a failure, never a delete
        except Exception as e: log(f"the Short's read-back was skipped: {e}", "WARN")
    return vid

def _dims(path):
    """JOB 38 (G8): (width, height) of a rendered file's first video stream (ffprobe); None when it cannot be read."""
    try:
        import subprocess
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
                             capture_output=True, text=True, timeout=60).stdout.strip().split(",")
        return int(out[0]), int(out[1])
    except Exception: return None

def iso_seconds(text):
    """JOB 38 (G8): an ISO 8601 length as YouTube gives it (PT2M58S, PT1H2M3S, P0D) -> seconds; None when it does not parse."""
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?", str(text or "").strip())
    if not m or not str(text or "").strip() or str(text).strip() in ("P", "PT"): return None
    d, h, mi, se = (float(x) if x else 0.0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se

# ---------------- one round (the tick), one videos.list for up to 50 videos ----------------
ROUND = {}                  # empty outside a round: every read then asks for its one video, as before
LOOK_S = 11 * 60            # of the tick job's 15 minutes: after this, looking stops and what is left comes first next round
REST_D, REST_H = 14, 24     # a settled video older than REST_D days is looked at once in REST_H hours
NOT_OURS_H = 24             # an id YouTube refused as not ours is left out of the shared call for so long (cell LOOK_STATE, "bad")
RECENT_S = 120              # the HD gate decides on a shared answer no older than this
SHARED_PARTS = "snippet,status,processingDetails,contentDetails,paidProductPlacementDetails,localizations,statistics"      # yt_read's parts and yt_views' statistics
_clock = time.monotonic

def round_start():
    """The tick begins: its clock, and what the last round left (cell LOOK_STATE)."""
    ROUND.clear()
    try:
        was = json.loads(S("LOOK_STATE") or "{}"); day = dict(was.get("day") or {}); owed = list(was.get("owed") or [])
        day = {v: x for v, x in day.items() if (t := parse_iso(x[0])) and (now_utc() - t).total_seconds() < REST_H * 3600}      # a broken cell is an empty one: the round never stops on it
        bad = {v: x for v, x in dict(was.get("bad") or {}).items() if (t := parse_iso(x)) and (now_utc() - t).total_seconds() < NOT_OURS_H * 3600}
    except Exception: day, owed, bad = {}, [], {}
    ROUND.update(t0=_clock(), got={}, at={}, alone=set(), known=None, day=day, owed=owed, bad=bad, halved=False)

def round_end():
    """The tick ends: what it had no time for and what rests is written down; nothing is shared past this line. Never raises."""
    if not ROUND: return
    try:
        new = {k: v for k, v in (("day", ROUND["day"]), ("owed", ROUND["owed"][-200:]), ("bad", dict(list(ROUND["bad"].items())[-300:]))) if v}
        new = json.dumps(new, separators=(",", ":"))
        if new != (S("LOOK_STATE") or "{}"): set_setting("LOOK_STATE", new)
    except Exception as e: log(f"what this round did not look at was not written down: {scrub(e)[:120]}", "WARN")
    ROUND.clear()

def late():
    return bool(ROUND) and _clock() - ROUND["t0"] >= LOOK_S

def look_later(vid):
    """Asked by a loop that only LOOKS, never by one that publishes. True = the round's time is up: `vid` is written down and comes first next round."""
    vid = str(vid or "")
    if not ROUND or not vid: return False
    if not late():
        if vid in ROUND["owed"]: ROUND["owed"].remove(vid)
        return False
    if vid not in ROUND["owed"]: ROUND["owed"].append(vid)
    return True

def owed_first(rows, vid_of):
    """`rows` with what the last round did not reach in front; the order is otherwise kept."""
    owed = set(ROUND.get("owed") or ())
    return sorted(rows, key=lambda r: str(vid_of(r) or "") not in owed)

def fresh(vid):
    """From here to the round's end `vid` is asked for alone: we write to it, or the next write or publishing rests on the answer."""
    if ROUND: ROUND["alone"].add(str(vid)); ROUND["got"].pop(str(vid), None)

def recent(vid):
    """A shared answer on `vid` read more than RECENT_S seconds ago is not decided on: the video is asked for alone (1 quota unit, counted here)."""
    v = str(vid)
    if ROUND and v in ROUND["got"] and _clock() - ROUND["at"][v] > RECENT_S: _yt_units(1, "videos read"); fresh(v)

def resting(vid, what):
    """True = the settled video was looked at for `what` within REST_H hours and there was nothing to do."""
    x = (ROUND.get("day") or {}).get(str(vid))
    return bool(x) and x[1] == str(what)

def rest(vid, what):
    """Nothing is open on `vid` for `what`: written down when the shared answer shows it public, processed, HD and older than REST_D days."""
    it = (ROUND.get("got") or {}).get(str(vid))
    if not it: return
    at = parse_iso((it.get("snippet") or {}).get("publishedAt"))
    if ((it.get("status") or {}).get("privacyStatus") == "public" and (it.get("processingDetails") or {}).get("processingStatus") == "succeeded"
            and (it.get("contentDetails") or {}).get("definition") == "hd" and at and (now_utc() - at).days >= REST_D):
        ROUND["day"][str(vid)] = [iso(), str(what)]

def _known():
    """Our videos' ids, what is owed first, then the newest rows: the order in which the shared call is filled."""
    if ROUND["known"] is None:
        ids = list(ROUND["owed"])
        for tab, key in (("HD_Wait", "vid"), ("Episodes", "yt_id"), ("Specials", "yt_id"), ("Release_Sheet", "native_id")):
            try: ids += [str(r.get(key) or "").strip() for r in reversed(store().rows(tab)) if tab != "Release_Sheet" or r.get("platform") == "youtube"]
            except Exception: pass
        ROUND["known"] = [i for i in dict.fromkeys(ids) if i]
    return ROUND["known"]

def _not_ours(r):
    """YouTube's 403 "forbidden": the owner's parts were asked of a video that is not ours. A used-up quota is a 403 too, under its own reason."""
    if r.status_code != 403: return False
    try: return "forbidden" in {x.get("reason") for x in r.json()["error"]["errors"]}
    except Exception: return False

def _shared(ids, half=False):
    """One videos.list of `ids` (1 quota unit) into the round's shared answer; what it does not answer is asked for alone. One video that is not ours makes
    YouTube refuse the whole call: it is asked again in two halves, down to that one id (once a round), and the id is left out of the calls for NOT_OURS_H hours."""
    try:
        _yt_units(1, "videos read"); t = _clock()
        r = requests.get(YT + f"videos?part={SHARED_PARTS}&id={','.join(ids)}", headers=gheaders(), timeout=30)
        if r.status_code >= 300:
            _yt_seen(r)
            if _not_ours(r):
                if len(ids) == 1: ROUND["bad"][ids[0]] = iso()
                elif half or not ROUND["halved"]:
                    ROUND["halved"] = True; m = len(ids) // 2
                    _shared(ids[:m], True); _shared(ids[m:], True); return
            raise RuntimeError(f"HTTP {r.status_code}")
        got = {str(i["id"]): i for i in r.json()["items"]}
        ROUND["got"].update({i: got.get(i) for i in ids}); ROUND["at"].update(dict.fromkeys(ids, t))
    except Exception as e:
        log(f"the shared look at {len(ids)} videos failed, each is asked for alone: {scrub(e)[:120]}", "WARN"); ROUND["alone"].update(ids)

def _videos(vid, part):
    """videos.list of one video, as {"items": [...]}. In a round it comes from the answer shared with up to 49 others (1 quota unit a call);
    outside one, after `fresh`, for a video that is not ours, or when the shared call was not answered, the video is asked for alone."""
    v = str(vid)
    if ROUND and v not in ROUND["alone"] and v not in ROUND["bad"]:
        if v not in ROUND["got"]:
            _shared([v] + [i for i in _known() if i != v and i not in ROUND["got"] and i not in ROUND["alone"] and i not in ROUND["day"] and i not in ROUND["bad"]][:49])
        if v in ROUND["got"]: return {"items": [x for x in (ROUND["got"][v],) if x]}
    return requests.get(YT + f"videos?part={part}&id={vid}", headers=gheaders(), timeout=30).json()

def yt_duration_s(vid):
    """JOB 38 (G8): the length YouTube reads for an upload (contentDetails.duration, 1 quota unit), in seconds; None when it cannot be read."""
    if FAKE or not vid: return None
    try:
        it = (_videos(vid, "contentDetails").get("items") or [None])[0]
        return iso_seconds(((it or {}).get("contentDetails") or {}).get("duration"))
    except Exception as e: log(f"the length of {vid} was not read: {e}", "WARN"); return None

def short_readback(vid, dims, name=""):
    """JOB 38 (G8): the YouTube Data API has no Shorts flag, so a Short's upload is checked by what decides it: the length YouTube reads (at most
    formats.PLATFORM_MAX_S) and a vertical file (height > width, read before the upload). A failure sends ONE card to his dashboard and WhatsApp;
    nothing is deleted or changed. An unread length or shape is a WARN line, never a card. Returns the reasons found."""
    from whatifs import formats as FMT
    why = []
    if dims and len(dims) == 2 and dims[0] and dims[1] and not dims[1] > dims[0]: why.append(f"the file is not vertical ({dims[0]} wide, {dims[1]} high)")
    elif not dims: log(f"the Short's read-back: the shape of {vid}'s file was not read", "WARN")
    sec = yt_duration_s(vid)
    if sec is None: log(f"the Short's read-back: YouTube gave no length for {vid}", "WARN")
    elif sec > FMT.PLATFORM_MAX_S: why.append(f"YouTube reads it as {sec:.0f} seconds, over the {FMT.PLATFORM_MAX_S:.0f} seconds a Short may run")
    if why:
        from whatifs import notify as NT
        label = f"'{name}'" if str(name or "").strip() else NT.title_of(vid)
        NT.send("short_shape", f"Short {label} may not show as a Short: {'; '.join(why)}. Nothing was deleted; it stays up as it is. https://youtu.be/{vid}",
                tier="now", dedupe_key=f"short_shape|{vid}")
    return why

def verify_upload(vid, want_privacy, want_publish_at=None, want_label=True):
    """v9.3.1 (L2, UPLOAD_VERIFY_ON): read the upload back (1 quota unit). Detects the private lock (a public upload that came back private)
    and a silently dropped AI label (fixed once by videos.update). Returns the list of findings; never raises."""
    if FAKE or not vid or not S("UPLOAD_VERIFY_ON", bool): return []
    found = []
    stt = yt_status_full(vid) or {}
    got = str(stt.get("privacyStatus") or "")
    if not want_publish_at and want_privacy in ("public", "unlisted") and got == "private": found.append(f"privacy came back private (asked {want_privacy})")
    if want_publish_at and got == "private" and not stt.get("publishAt"): found.append("the publish time was dropped")
    if want_label and stt and stt.get("containsSyntheticMedia") is False:             # v10.1: fix only an explicit False; videos.list often omits the field (verified 8 Nov 2026)
        found.append("AI label fixed after upload" if yt_set_label(vid, True) else "AI label missing and could not be set")
    if stt and (stt.get("selfDeclaredMadeForKids") is True or stt.get("madeForKids") is True):   # v10.1: 'made for kids' switches off comments, notifications and personalised ads
        found.append("YouTube marked the video as made for kids")
        try:
            from whatifs import notify as NT
            NT.send("kids_flag", f"YouTube marked video {vid} as made for kids (comments and notifications off). Check the audience setting in Studio; appeal if wrong.",
                    tier="now", urgent=True, dedupe_key=f"kids|{vid}")
        except Exception: pass
    if any(f.startswith(("privacy came back", "the publish time")) for f in found):
        from whatifs import launch as LA
        LA.lock_detected(vid, found)
    elif found: log(f"upload read-back {vid}: {'; '.join(found)}", "WARN")
    return found

def yt_parts(body):
    """v12 DRIFT S7 step 20: the parts an upload body really carries, in this order - YouTube ignores a field whose part the request does not name."""
    return ",".join(p for p in ("snippet", "status", "paidProductPlacementDetails") if p in body)

@_hands_off(False)
def yt_set_paid(vid, on=None):
    """v12 DRIFT S7 step 20: set paidProductPlacementDetails on an uploaded video - videos.update with ONLY that part (about 50 quota units): the
    insert's fall-back and the release sheet's one repair. on = YT_PAID_PLACEMENT. True when set. Offline the faults refuse / ignore "paid" act as
    they do for the label."""
    on = S("YT_PAID_PLACEMENT", bool) if on is None else bool(on)
    if FAKE:
        ok = "paid" not in (_fault("youtube", "refuse") or ())
        if ok and "paid" not in (_fault("youtube", "ignore") or ()): _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), "paid": on})
        return ok
    try:
        _yt_count("main", "update")
        rr = requests.put(YT + "videos?part=paidProductPlacementDetails", headers=gheaders(), json={"id": vid, "paidProductPlacementDetails": {"hasPaidProductPlacement": on}}, timeout=30)
        _yt_seen(rr)
        if rr.status_code >= 400: log(f"paid-placement update failed {rr.status_code}: {rr.text[:200]}", "WARN"); return False
        return True
    except Exception as e: log(f"paid-placement update failed: {e}", "WARN"); return False

@_hands_off(False)
def yt_set_label(vid, on=True):
    """v9.3.1: set status.containsSyntheticMedia on an uploaded video (videos.update, about 50 quota units). True when set."""
    if FAKE:
        ok = "label" not in (_fault("youtube", "refuse") or ())
        if ok and "label" not in (_fault("youtube", "ignore") or ()): _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), "ai": bool(on)})      # 'ignore' = the call is accepted and nothing changes; v12 B-OWNER (R17 (2)): MERGED - a later change never forgets a repair
        return ok
    try:
        r = requests.get(YT + f"videos?part=status&id={vid}", headers=gheaders(), timeout=30).json()
        if not r.get("items"): return False
        stt = r["items"][0]["status"]; stt["containsSyntheticMedia"] = bool(on)
        _yt_count("main", "update")
        rr = requests.put(YT + "videos?part=status", headers=gheaders(), json={"id": vid, "status": stt}, timeout=30)
        _yt_seen(rr)
        if rr.status_code >= 400: log(f"AI label update failed {rr.status_code}: {rr.text[:200]}", "WARN"); return False
        return True
    except Exception as e: log(f"AI label update failed: {e}", "WARN"); return False

def yt_engaged_views(vid, start_date):
    """v9.3.1 (L5): engaged views of one video since start_date (YouTube Analytics `engagedViews`, added 2025-03; public views count from the first
    frame since 2026-08-24, so they measure exposure, not interest). None when unavailable (the caller falls back to the public count)."""
    if FAKE: return None
    try:
        p = {"ids": "channel==MINE", "startDate": start_date, "endDate": now_utc().strftime("%Y-%m-%d"), "metrics": "engagedViews", "filters": f"video=={vid}"}
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
        rows = r.get("rows") or []
        return int(rows[0][0]) if rows and rows[0] and rows[0][0] is not None else None
    except Exception as e: log(f"engaged views unavailable for {vid}: {e}", "WARN"); return None

def yt_figures(now=None):
    """Does the key read its channel's figures (YouTube Analytics, the last 28 days)? "read: N views", or why not. Never raises."""
    if FAKE: return "read: 0 views"
    import datetime as dt
    now = now or now_utc()
    try:
        r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), timeout=30,
                         params={"ids": "channel==MINE", "startDate": (now - dt.timedelta(days=28)).strftime("%Y-%m-%d"), "endDate": now.strftime("%Y-%m-%d"), "metrics": "views,averageViewPercentage"})
        if r.status_code != 200: return f"refused ({r.status_code})"
        rows = r.json().get("rows") or []; return f"read: {int(float(rows[0][0])) if rows and rows[0] else 0} views"
    except Exception as e: return f"not read ({type(e).__name__})"

def yt_retention(vid, start_date):
    """UPDATE 1 U8/U5 (13 Dec): (engaged share, average percentage viewed) of one video since start_date - YouTube Analytics engagedViews / views and
    averageViewPercentage; (None, None) when not readable yet (Analytics runs 48 to 72 hours late), offline, or on any fault."""
    if FAKE: return None, None
    try:
        p = {"ids": "channel==MINE", "startDate": start_date, "endDate": now_utc().strftime("%Y-%m-%d"), "metrics": "views,engagedViews,averageViewPercentage", "filters": f"video=={vid}"}
        rows = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json().get("rows") or []
        if not rows or not rows[0] or not rows[0][0] or rows[0][1] is None or rows[0][2] is None: return None, None
        return round(float(rows[0][1]) / float(rows[0][0]), 3), round(float(rows[0][2]), 1)
    except Exception as e: log(f"retention unavailable for {vid}: {e}", "WARN"); return None, None

def yt_engaged(vid, start_date):
    """JOB 38 (G2): the engaged views of one video since start_date - YouTube Analytics engagedViews, which leaves out the replays and loops the
    public viewCount counts. None when not readable yet (Analytics runs 48 to 72 hours late), offline, refused, or on any fault - never 0."""
    if FAKE: return None
    try:
        p = {"ids": "channel==MINE", "startDate": start_date, "endDate": now_utc().strftime("%Y-%m-%d"), "metrics": "engagedViews", "filters": f"video=={vid}"}
        rows = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json().get("rows") or []
        if not rows or not rows[0] or rows[0][0] is None: return None
        return int(float(rows[0][0]))
    except Exception as e: log(f"engaged views unavailable for {vid}: {e}", "WARN"); return None

def yt_account(unknown=""):
    """G2 (22 Dec 2026): what YouTube says against our own channel now ("" = it answers; `unknown` = it could not be asked). ONE free read (channels.list, mine).
    A 401, a 403 that is no used-up quota and an account without a channel are refusals; a lost connection, a 500 and the quota are not."""
    if FAKE: return str(_fault("youtube", "account") or "")
    try:
        r = requests.get("https://www.googleapis.com/youtube/v3/channels", headers=gheaders(), params={"part": "id", "mine": "true"}, timeout=30)
        d = r.json() if r.status_code < 500 else {}
    except Exception as e: log(f"YouTube was not asked about our channel: {scrub(e)[:120]}", "WARN"); return unknown
    if r.status_code == 200: return "" if d.get("items") else "the account has no channel"
    err = d.get("error") if isinstance(d.get("error"), dict) else {}; why = str(((err.get("errors") or [{}])[0] or {}).get("reason") or err.get("status") or "")
    if r.status_code not in (401, 403) or re.search(r"quota|limitexceeded", why, re.I): return unknown
    return f"{r.status_code} {why}".strip()[:80]


def yt_read(vid):
    """v12 V2c-b2: what YouTube itself says about an upload, flattened to the rows of the release sheet ({} when it cannot be read). ONE videos.list
    call (1 quota unit). 'ai' is None when YouTube leaves the field out (it often does); 'processed' = processing has succeeded - only then may a
    Short's thumbnail be set (thumbnails.set reference, 3 Nov 2026). v12 B-OWNER (PART 9): 'hd' = contentDetails.definition is "hd" - THE ONE reader of
    the processing and HD state (`hdgate.ready` judges the two). Offline the fault `sd` makes the stand-in never read HD."""
    if not vid: return {}
    if FAKE:
        rec = _fake_get("youtube", vid); body = rec.get("sent") or {}
        if not body: return {}
        sn, stt = body.get("snippet") or {}, body.get("status") or {}
        out = {"title": sn.get("title"), "description": sn.get("description"), "tags": list(sn.get("tags") or []), "category": sn.get("categoryId"),
               "language": sn.get("defaultLanguage"), "audio_language": sn.get("defaultAudioLanguage"), "privacy": stt.get("privacyStatus"),
               "kids": bool(stt.get("selfDeclaredMadeForKids")), "ai": stt.get("containsSyntheticMedia"), "processed": not _fault("youtube", "processing"),
               "hd": not _fault("youtube", "sd"), "paid": (body.get("paidProductPlacementDetails") or {}).get("hasPaidProductPlacement"), "cover": bool(rec.get("thumbnail")), "publish_at": stt.get("publishAt") or ""}
        fixed = rec.get("fixed") or {}
        if "privacy" in fixed: out["publish_at"] = ""      # a privacy set after the upload takes its hour with it, as yt_look says
        out.update(_fault("youtube", "drift") or {}); out.update(fixed)      # a repair made after the upload wins over what the platform dropped
        return out
    try:
        r = _videos(vid, "snippet,status,processingDetails,contentDetails,paidProductPlacementDetails,localizations")
        it = (r.get("items") or [None])[0]
        if not it: return {}
        sn, stt = it.get("snippet") or {}, it.get("status") or {}
        return {"title": sn.get("title"), "description": sn.get("description"), "tags": list(sn.get("tags") or []), "category": sn.get("categoryId"),
                "language": sn.get("defaultLanguage"), "audio_language": sn.get("defaultAudioLanguage"), "privacy": stt.get("privacyStatus"), "publish_at": stt.get("publishAt") or "", "published": sn.get("publishedAt") or "",      # the minute it became public
                "kids": bool(stt.get("selfDeclaredMadeForKids") or stt.get("madeForKids")), "ai": stt.get("containsSyntheticMedia"),
                "processed": (it.get("processingDetails") or {}).get("processingStatus") == "succeeded",
                "hd": (it.get("contentDetails") or {}).get("definition") == "hd",
                "cover": (it.get("contentDetails") or {}).get("hasCustomThumbnail"),      # 23 Dec 2026: a cover of our own is set (YouTube shows it to the channel alone; None = it said nothing)
                "paid": (it.get("paidProductPlacementDetails") or {}).get("hasPaidProductPlacement"),      # v12 DRIFT S7: None when YouTube leaves it out
                "localizations": {l: v.get("title") for l, v in (it.get("localizations") or {}).items() if isinstance(v, dict)}}      # v12 F302: the translated titles YouTube itself shows ({} = none)
    except Exception as e: log(f"read-back of {vid} failed: {e}", "WARN"); return {}

def yt_comments_off(vid):
    """Row L52: True = YouTube says itself that the comments of this public video are off (commentThreads.list, 1 unit), False = they can be read, None = no plain answer. Never asked of a private video: it has none."""
    if FAKE:
        f = _fault("youtube", "comments_off")
        if isinstance(f, dict): return bool(f.get(str(vid)))
        if isinstance(f, (list, tuple, set)): return str(vid) in {str(x) for x in f}
        return f is True
    try:
        r = requests.get(YT + "commentThreads", params={"part": "id", "videoId": vid, "maxResults": 1}, headers=gheaders(), timeout=30)
        if r.status_code < 300: return False
        return True if "commentsDisabled" in [e.get("reason") for e in ((r.json() or {}).get("error") or {}).get("errors") or []] else None
    except Exception as e: log(f"the comments of {vid} were not asked for: {scrub(e)[:120]}", "WARN"); return None

THUMB_MAX, YT_THUMB_LIMIT = 2_000_000, 2 * 1024 * 1024      # JOB 24 part C: YouTube refuses a thumbnail over 2 MB (episode.py: "YouTube's 2 MB thumbnail limit"; qc.check_thumb)

def _thumb_fit(path):
    """JOB 24 part C: the file a thumbnail sends - the file itself when it is at most THUMB_MAX bytes, else a JPEG copy beside it made smaller (lower
    quality first, then at most 1,280 pixels on its long side) until it is. Never raises: a file that cannot be read is sent as it is."""
    try:
        if os.path.getsize(path) <= THUMB_MAX: return path
        from PIL import Image
        out = os.path.splitext(str(path))[0] + "_2mb.jpg"
        with Image.open(path) as im0: im = im0.convert("RGB")
        for step in range(8):
            if step >= 4: im.thumbnail((1280, 1280))
            im.save(out, "JPEG", quality=(88, 80, 72, 64)[step % 4], optimize=True)
            if os.path.getsize(out) <= THUMB_MAX: log(f"thumbnail {os.path.basename(str(path))} was over 2 MB: a smaller copy is sent", "WARN"); return out
        return out
    except Exception as e: log(f"thumbnail size not checked: {e}", "WARN"); return path

@_hands_off(False)
def yt_thumbnail(vid, path):
    """True = YouTube took the cover; False = it refused this one; None = this channel may not set covers yet (24 Dec 2026: a young channel before its phone check)."""
    path = _thumb_fit(path)                                                       # JOB 24 part C: never over YouTube's 2 MB, real or offline
    if FAKE:
        if os.path.isfile(str(path)) and os.path.getsize(path) > YT_THUMB_LIMIT:      # JOB 24 part C: the stand-in refuses as YouTube does (mediaBodyTooBig)
            log(f"thumbnail failed 400: the file is {os.path.getsize(path)} bytes, over 2 MB (offline stand-in)", "WARN"); return False
        if _fault("youtube", "young"): return None
        ok = "thumbnail" not in (_fault("youtube", "refuse") or ())
        if ok: _fake_put("youtube", vid, thumbnail=os.path.basename(str(path)))
        return ok
    h = gheaders(); h["Content-Type"] = "image/jpeg"
    _yt_count("main", "thumbnail")
    r = requests.post(UP + f"thumbnails/set?videoId={vid}", headers=h, data=open(path, "rb").read(), timeout=120)
    _yt_seen(r)
    if r.status_code >= 400: log(f"thumbnail failed {r.status_code}: {r.text[:300]} (is the channel phone-verified?)", "WARN"); return None if r.status_code == 403 and "quota" not in r.text.lower() else False
    return True

@_hands_off(False)
def yt_captions(vid, srt_path):
    if FAKE:
        ok = "captions" not in (_fault("youtube", "refuse") or ())
        if ok: _fake_put("youtube", vid, captions=os.path.basename(str(srt_path)))
        return ok
    meta = {"snippet": {"videoId": vid, "language": "en", "name": "English", "isDraft": False}}
    boundary = "wi" + str(int(time.time()))
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(meta)}\r\n--{boundary}\r\n"
            f"Content-Type: application/octet-stream\r\n\r\n").encode() + open(srt_path, "rb").read() + f"\r\n--{boundary}--".encode()
    h = gheaders(); h["Content-Type"] = f"multipart/related; boundary={boundary}"
    _yt_count("main", "captions")
    r = requests.post(UP + "captions?uploadType=multipart&part=snippet", headers=h, data=body, timeout=120)
    _yt_seen(r)
    if r.status_code >= 400: log(f"captions failed {r.status_code}: {r.text[:300]}", "WARN"); return False
    return True

LISTS = {}      # {the name of a playlist: its id}, as YouTube last told it in this run

def yt_list_id(name):
    """The id of our playlist of this name, "" where there is none or YouTube did not say (one read, 1 unit, kept for the run)."""
    name = whole_words(name, 150)
    if name in LISTS or FAKE: return LISTS.get(name, "")
    try: LISTS[name] = next((p["id"] for p in requests.get(YT + "playlists?part=snippet&mine=true&maxResults=50", headers=gheaders(), timeout=30).json().get("items", []) if p["snippet"]["title"] == name), "")
    except Exception as e: log(f"the id of the list '{name}' was not read: {scrub(e)[:100]}", "WARN")
    return LISTS.get(name, "")

def _place_after(pl, vid):
    """The place right behind the film `vid` in the list `pl`, or 0 (first) where it does not stand in it or could not be read."""
    if not vid: return 0
    try:
        got = requests.get(YT + f"playlistItems?part=snippet&playlistId={pl}&videoId={vid}&maxResults=5", headers=gheaders(), timeout=30).json()
        return int(got["items"][0]["snippet"]["position"]) + 1
    except Exception as e: log(f"the place of {vid} in its list was not read: {scrub(e)[:100]}: the new film goes first", "WARN"); return 0

@_hands_off(False)
def yt_playlist(vid, name, description="", behind=""):
    """The film put into our list of this name, at its head (a list plays from the top, and the newest film leads), a Part 2 right behind its Part 1 (`behind`). A list that YouTube sorts itself takes no place: then without one."""
    name, description = whole_words(name, 150), whole_text(description, 4900, lambda x: len(x.encode("utf-8")))      # RULES 37: cut by code to what YouTube takes, never found out by a refusal
    if FAKE:
        ok = "playlist" not in (_fault("youtube", "refuse") or ())
        if ok: _fake_put("youtube", vid, playlist=str(name), **({"playlist_about": str(description)} if description else {}))
        return ok
    try:
        r = requests.get(YT + "playlists?part=snippet&mine=true&maxResults=50", headers=gheaders(), timeout=30).json()
        pl = next((p["id"] for p in r.get("items", []) if p["snippet"]["title"] == name), None)
        if not pl:
            _yt_count("main", "playlist")
            pl = _yt_seen(requests.post(YT + "playlists?part=snippet,status", headers=gheaders(), json={"snippet": {"title": name, **({"description": description} if description else {})}, "status": {"privacyStatus": "public"}}, timeout=30).json())["id"]
        LISTS[name] = pl; item = {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}
        put = lambda snippet: (_yt_count("main", "playlist"), _yt_seen(requests.post(YT + "playlistItems?part=snippet", headers=gheaders(), json={"snippet": snippet}, timeout=30)))[1]
        rr = put({**item, "position": _place_after(pl, behind)})
        if rr.status_code == 400: rr = put(item)      # manualSortRequired, or a place it does not know
        if not 200 <= rr.status_code < 300: log(f"playlist insert failed {rr.status_code}: {rr.text[:200]}", "WARN"); return False      # v12 V4b step 5: True only on a 2xx of the insert
        return True
    except Exception as e: log(f"playlist failed: {e}", "WARN"); return False

def yt_size(vid):
    """23 Dec 2026: (width, height) of the file YouTube itself holds of our film (fileDetails: its owner alone may ask; 1 quota unit), or None when it did not say - never taken as full size, never as small."""
    if not vid: return None
    if FAKE: return (720, 1280) if _fault("youtube", "small") else (1080, 1920)
    try:
        r = requests.get(YT + f"videos?part=fileDetails&id={vid}", headers=gheaders(), timeout=30)
        if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
        v = ((((r.json() or {}).get("items") or [{}])[0].get("fileDetails") or {}).get("videoStreams") or [{}])[0]
        w, h = int(v.get("widthPixels") or 0), int(v.get("heightPixels") or 0); return (w, h) if w and h else None
    except Exception as e: log(f"the size of {vid} could not be read back ({scrub(e)[:100]})", "WARN"); return None

def yt_file(vid):
    """Row L54 (24 Dec 2026): what YouTube says of the FILE it got for this video of ours (fileDetails: its owner alone may ask) and of its length and privacy, in one call (1 unit): {"name", "size" in bytes, "sec", "privacy"}. {} = no such video, None = no answer."""
    if FAKE:
        f = _fake_get("youtube", vid).get("file") or {}; return {"name": str(f.get("name") or ""), "size": int(f.get("size") or 0), "sec": yt_duration_s(vid) or 0.0, "privacy": (yt_read(vid) or {}).get("privacy")}
    try:
        r = requests.get(YT + "videos", params={"part": "fileDetails,status,contentDetails", "id": vid}, headers=gheaders(), timeout=30)
        if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
        it = ((r.json() or {}).get("items") or [None])[0]
        if not it: return {}
        f = it.get("fileDetails") or {}; return {"name": str(f.get("fileName") or ""), "size": int(f.get("fileSize") or 0), "sec": iso_seconds((it.get("contentDetails") or {}).get("duration")) or 0.0, "privacy": (it.get("status") or {}).get("privacyStatus")}
    except Exception as e: log(f"the file of {vid} could not be read back ({scrub(e)[:100]})", "WARN"); return None

def yt_has(vid, playlist=""):
    """23 Dec 2026 (his items 1195, 1200): {"captions", "playlist"}: does YouTube itself show our own English caption file (never its automatic one) on this film, and the film in the playlist of this
    name. True or False; None = it could not be read - never taken as there, never as missing. captions.list costs 50 quota units, the two playlist reads 1 each."""
    if FAKE:
        rec = _fake_get("youtube", vid); return {"captions": bool(rec.get("captions")), "playlist": bool(playlist) and rec.get("playlist") == str(playlist)}
    def ask(what):
        r = requests.get(YT + what, headers=gheaders(), timeout=30)
        if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
        return [i for i in (r.json() or {}).get("items") or []]
    def one(name, f):
        try: return f()
        except Exception as e: log(f"the {name} of {vid} could not be read back ({scrub(e)[:100]})", "WARN"); return None
    def ours():
        from whatifs import drift as DR; DR.yt_spend("main", 50, "captions read")
        return any(str(s.get("trackKind") or "").lower() != "asr" and str(s.get("language") or "").lower().startswith("en") for s in ((i.get("snippet") or {}) for i in ask(f"captions?part=snippet&videoId={vid}")))
    def listed():
        pl = next((p["id"] for p in ask("playlists?part=snippet&mine=true&maxResults=50") if (p.get("snippet") or {}).get("title") == playlist), None)
        return bool(pl and ask(f"playlistItems?part=id&playlistId={pl}&videoId={vid}"))
    return {"captions": one("caption file", ours), "playlist": one("playlist", listed) if playlist else False}

def finish_fields(got, want):
    """23 Dec 2026 (his item 1200; help desk 4, 11:45Z): what a film that is up already still lacks, by yt_read's names: only what is EMPTY of its description, its tags and its two language fields.
    What stands there stays as it stands: his words, his tags, his title, his cover, the category, the audience and the AI answer."""
    _t, desc, tags = clean_meta("", want.get("description"), want.get("tags")); out = {}
    if desc and not str(got.get("description") or "").strip(): out["description"] = desc
    if tags and not got.get("tags"): out["tags"] = tags
    return {**out, **{k: "en" for k in ("language", "audio_language") if not got.get(k)}}

APP_CATEGORY = "22"      # "People & Blogs": what an upload with the YouTube app stands in when nobody chose
@_hands_off(None)
def yt_finish(vid, want, category=""):
    """23 Dec 2026 (his item 1200): fill in what a film on the channel still lacks (finish_fields) with ONE videos.update (50 quota units) of its snippet; the rest of it, its title included, goes back
    exactly as YouTube returned it. Returns the names set, [] = nothing was empty, None = not read or not taken. JOB K16: `category` = set too where the video stands in none, or in the
    one the YouTube app gives by itself (APP_CATEGORY), which nobody typed."""
    app = lambda got: {"category": category} if category and str(got or "") in ("", APP_CATEGORY) else {}
    if FAKE:
        got = yt_read(vid)
        if not got or "finish" in (_fault("youtube", "refuse") or ()): return None
        todo = {**finish_fields(got, want), **app(got.get("category"))}
        if todo: _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), **todo})
        return sorted(todo)
    try:
        r = requests.get(YT + f"videos?part=snippet&id={vid}", headers=gheaders(), timeout=30).json()
        if not r.get("items"): return None
        sn = r["items"][0]["snippet"]; at = {"description": "description", "tags": "tags", "language": "defaultLanguage", "audio_language": "defaultAudioLanguage", "category": "categoryId"}
        todo = {**finish_fields({k: sn.get(v) for k, v in at.items()}, want), **app(sn.get("categoryId"))}
        if not todo: return []
        body = {"id": vid, "snippet": {**{k: sn[k] for k in ("title", "categoryId", *at.values()) if k in sn}, **{at[k]: v for k, v in todo.items()}}}
        _yt_count("main", "update")
        rr = requests.put(YT + "videos?part=snippet", headers=gheaders(), json=body, timeout=30); _yt_seen(rr)
        if rr.status_code >= 400: log(f"finishing {vid} failed {rr.status_code}: {rr.text[:200]}", "WARN"); return None
        return sorted(todo)
    except Exception as e: log(f"finishing {vid} failed: {scrub(e)[:160]}", "WARN"); return None

@_hands_off(None, door=may_comment)
def yt_comment(vid, text):
    """v12 V4b step 5 (memo 3.5, P23): what YouTube KEPT - the new comment's id (real: its answer's `id` on a 2xx), else None: refused, failed, or an
    empty text (nothing is posted; no caller may record a comment without an id). Offline the stand-in appends {"id", "text"} to the record's
    `comments` (the id: "FAKEC_" + the first 8 hex of the text's SHA-1) and the fault refuse "comment" refuses it."""
    if not str(text or "").strip(): return None
    if raw(text): log(f"a comment held order text ('{raw(text)[:20]}'): not posted", "WARN"); return None      # row L109
    if FAKE:
        if "comment" in (_fault("youtube", "refuse") or ()): return None
        cid = "FAKEC_" + hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:8]
        _fake_put("youtube", vid, comments=list(_fake_get("youtube", vid).get("comments") or []) + [{"id": cid, "text": str(text)}]); return cid
    try:
        ch = requests.get(YT + "channels?part=id&mine=true", headers=gheaders(), timeout=30).json()["items"][0]["id"]
        _yt_count("main", "comment")
        r = _yt_seen(requests.post(YT + "commentThreads?part=snippet", headers=gheaders(), json={"snippet": {"channelId": ch, "videoId": vid,
                          "topLevelComment": {"snippet": {"textOriginal": text}}}}, timeout=30))
        if 200 <= r.status_code < 300: return r.json()["id"]
        log(f"comment refused {r.status_code}: {r.text[:200]}", "WARN"); return None
    except Exception as e: log(f"comment failed: {e}", "WARN"); return None

UNDER = {}      # {comment: the video it stands under}, as this process read them (community.fetch_comments)

def _video_of(cid):
    """The video a comment stands under: as it was read, else by its row on tab Comment_Queue (written before its answer is sent). "" = not known."""
    if cid in UNDER: return UNDER[cid]
    fid = next((str(r.get("episode_id") or "") for r in store().rows("Comment_Queue") if str(r.get("comment_id")) == str(cid)), "") if cid else ""
    return next((str(r.get("yt_id") or "") for tab, k in (("Episodes", "episode_id"), ("Specials", "id")) for r in store().rows(tab) if fid and str(r.get(k)) == fid), "")

def yt_reply(parent_id, text):
    """v9: a reply under a comment (comments.insert). Same OAuth scope as yt_comment. True when posted. The door is asked about the video it stands under (may_comment)."""
    if not text: return True
    from whatifs import handback as HB
    if HB.hands_off() and not may_comment(_video_of(parent_id), "a reply"): return False
    if FAKE: return True
    try:
        _yt_count("main", "comment")
        r = requests.post(YT + "comments?part=snippet", headers=gheaders(), json={"snippet": {"parentId": parent_id, "textOriginal": text}}, timeout=30)
        _yt_seen(r)
        return r.status_code < 300
    except Exception as e: log(f"reply failed: {e}", "WARN"); return False

def yt_set_privacy(vid, privacy):
    if not may_send(vid, "a privacy change", visibility=True): return False
    fresh(vid)
    if FAKE:                                                                        # v12 B-OWNER (PART 9): the stand-in records it, MERGED, and honours refuse / ignore as the label does
        ok = "privacy" not in (_fault("youtube", "refuse") or ())
        if ok and "privacy" not in (_fault("youtube", "ignore") or ()):
            fx = {**(_fake_get("youtube", vid).get("fixed") or {}), "privacy": privacy}; fx.pop("publish_at", None)      # v12 V4b step 5: the time goes with it, as the real call pops publishAt
            if privacy == "public": fx["was_public"] = True                                                              # ... and the first public privacy is kept for good
            _fake_put("youtube", vid, fixed=fx)
        if ok and privacy == "public": _mark_open(vid)
        return ok
    r = requests.get(YT + f"videos?part=status&id={vid}", headers=gheaders(), timeout=30).json()
    if not r.get("items"): return False
    stt = r["items"][0]["status"]; stt["privacyStatus"] = privacy; stt.pop("publishAt", None)
    _yt_count("main", "update")
    rr = requests.put(YT + "videos?part=status", headers=gheaders(), json={"id": vid, "status": stt}, timeout=30)
    _yt_seen(rr)
    if rr.status_code >= 400: log(f"privacy change failed {rr.status_code}: {rr.text[:300]}", "WARN"); return False
    if privacy == "public": _mark_open(vid)
    return True

def _ever_public(rec):
    """v12 V4b step 5: the stand-in's record ever read public - its upload was sent public, or a privacy change made it public (`fixed.was_public`)."""
    return bool((rec.get("fixed") or {}).get("was_public")) or ((rec.get("sent") or {}).get("status") or {}).get("privacyStatus") == "public"

def yt_schedule(vid, publish_at):
    """Put a held (private) video back on the schedule at a new time."""
    if not may_send(vid, "a new time", visibility=True): return False
    fresh(vid)
    if FAKE:                                                                        # v12 B-OWNER: merged (R17 (2))
        rec = _fake_get("youtube", vid)
        if "schedule" in (_fault("youtube", "refuse") or ()) or _ever_public(rec): return False      # v12 V4b step 5: as YouTube does, no time for a video that ever read public; nothing recorded
        _fake_put("youtube", vid, fixed={**(rec.get("fixed") or {}), "privacy": "private", "publish_at": publish_at}); _mark_open(vid, publish_at); return True
    r = requests.get(YT + f"videos?part=status&id={vid}", headers=gheaders(), timeout=30).json()
    if not r.get("items"): raise RuntimeError(f"video {vid} not found")
    stt = r["items"][0]["status"]; stt["privacyStatus"] = "private"; stt["publishAt"] = publish_at
    _yt_count("main", "update")
    rr = requests.put(YT + "videos?part=status", headers=gheaders(), json={"id": vid, "status": stt}, timeout=30)
    _yt_seen(rr)
    if rr.status_code >= 400: raise RuntimeError(f"reschedule failed {rr.status_code}: {rr.text[:300]}")
    _mark_open(vid, publish_at); return True

def yt_status(vid):
    if FAKE: return "public"
    r = _videos(vid, "status")
    return (r.get("items") or [{}])[0].get("status", {}).get("privacyStatus")

def yt_status_full(vid):
    """v9: the whole status block (privacyStatus, madeForKids = YouTube's own value, selfDeclaredMadeForKids = ours). {} when unknown."""
    if FAKE: return {"privacyStatus": "private", "madeForKids": False, "selfDeclaredMadeForKids": False}
    r = requests.get(YT + f"videos?part=status&id={vid}", headers=gheaders(), timeout=30).json()
    return (r.get("items") or [{}])[0].get("status", {}) or {}

def yt_views(vid):
    """v8.5: public view count of one video (1 quota unit). None if it cannot be read."""
    if FAKE: return None
    try:
        r = _videos(vid, "statistics")
        c = (r.get("items") or [{}])[0].get("statistics", {}).get("viewCount")
        if c is None: log(f"no public view count for {vid} (YouTube gave none: private, removed or hidden) - skipped"); return None      # LIVE_AUDIT M5 (D3): skipped, never a crash
        return int(c)
    except Exception as e: log(f"view count failed for {vid}: {e}", "WARN"); return None

TITLE_ANSWER = {"no": False}      # did YouTube itself refuse the words of the title asked for last (a 400)? A quota, a sign-in or a server that fails says nothing about the title

@_hands_off(False)
def yt_set_title(vid, title):
    """v8.5: change ONLY the title of a published video (the packaging rescue). The rest of the snippet is sent back exactly as YouTube returned it."""
    TITLE_ANSWER["no"] = False
    if FAKE:                                                                    # JOB 24 part C: the stand-in sends what the real call sends and refuses as YouTube does
        t, _, _ = clean_meta(title, "", [])
        why = _yt_refusal({"title": t, "description": ""}); TITLE_ANSWER["no"] = bool(why)
        if why: log(f"title change failed 400: {why} (offline stand-in)", "WARN"); return False
        return True
    r = requests.get(YT + f"videos?part=snippet&id={vid}", headers=gheaders(), timeout=30).json()
    if not r.get("items"): return False
    sn = r["items"][0]["snippet"]
    t, _, _ = clean_meta(title, "", [])
    body = {"id": vid, "snippet": {k: sn[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}}
    body["snippet"]["title"] = t
    _yt_count("main", "update")
    rr = requests.put(YT + "videos?part=snippet", headers=gheaders(), json=body, timeout=30)
    _yt_seen(rr)
    if rr.status_code >= 400: TITLE_ANSWER["no"] = rr.status_code == 400; log(f"title change failed {rr.status_code}: {rr.text[:300]}", "WARN"); return False
    return True

def yt_stats(ids):
    """v12 V4b step 5 (memo 3.5): {id: {"views", "likes", "comments"}} - ONE videos.list?part=statistics a 50 ids (1 quota unit each). An id YouTube
    does not answer, or a batch whose read failed, is LEFT OUT (a reading that failed is never a zero); a count YouTube hides is None. Offline the
    plant FAKE_FAULTS["youtube"]["stats"] answers its ids and every other id is seeded by the id (no clock, no randomness)."""
    want = list(dict.fromkeys(str(i) for i in (ids or []) if i))
    if not want: return {}
    if FAKE:
        plant, out = _fault("youtube", "stats") or {}, {}
        for i in want:
            if i in plant: out[i] = dict(plant[i]); continue
            h = hashlib.sha1(i.encode("utf-8")).hexdigest(); v = int(h[:4], 16) % 5000
            out[i] = {"views": v, "likes": int(h[4:8], 16) % (v // 10 + 1), "comments": int(h[8:12], 16) % (v // 50 + 1)}
        return out
    num = lambda x: int(x) if str(x if x is not None else "").isdigit() else None
    out = {}
    for k in range(0, len(want), 50):
        try:
            r = requests.get(YT + "videos?part=statistics&id=" + ",".join(want[k:k + 50]), headers=gheaders(), timeout=30)
            if r.status_code >= 400: log(f"stats read failed {r.status_code}: {r.text[:200]}", "WARN"); continue
            for it in r.json().get("items") or []:
                s = it.get("statistics") or {}
                out[str(it.get("id"))] = {"views": num(s.get("viewCount")), "likes": num(s.get("likeCount")), "comments": num(s.get("commentCount"))}
        except Exception as e: log(f"stats read failed: {e}", "WARN")
    return out

@_hands_off(False)
def yt_set_description(vid, text):
    """v12 V4b step 5 (memo 3.5): change ONLY the description of a video - the `yt_set_title` pattern: the rest of the snippet, its title included, is
    sent back exactly as YouTube returned it. True when YouTube took it. Offline the stand-in records it (merged); the fault refuse "description"
    refuses it and records nothing."""
    if FAKE:
        ok = "description" not in (_fault("youtube", "refuse") or ())
        _, d, _ = clean_meta("", text, []); why = _yt_refusal({"title": "x", "description": d})      # JOB 24 part C: refused as YouTube refuses it
        if why: log(f"description change failed 400: {why} (offline stand-in)", "WARN"); return False
        if ok: _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), "description": d})
        return ok
    r = requests.get(YT + f"videos?part=snippet&id={vid}", headers=gheaders(), timeout=30).json()
    if not r.get("items"): return False
    sn = r["items"][0]["snippet"]
    _, d, _ = clean_meta(sn.get("title", ""), text, [])
    body = {"id": vid, "snippet": {k: sn[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}}
    body["snippet"]["description"] = d
    rr = requests.put(YT + "videos?part=snippet", headers=gheaders(), json=body, timeout=30)
    if rr.status_code >= 400: log(f"description change failed {rr.status_code}: {rr.text[:300]}", "WARN"); return False
    return True

def yt_mark(x):
    """JOB K33 c: one mark of what a person can change on a video in Studio beside its title, privacy and time (`yt_look`): equal marks = nobody touched it."""
    said = [str((x or {}).get("description") or ""), list((x or {}).get("tags") or []), str((x or {}).get("category") or ""), bool((x or {}).get("kids")), (x or {}).get("flags") or []]
    return hashlib.sha256(json.dumps(said).encode("ascii")).hexdigest()[:16]

def yt_look(ids):
    """What YouTube itself shows of our videos in one videos.list call (at most 50, 1 quota unit): {id: {...}}; a video it does not know is left out.
    None = no answer, which is never read as "gone". Offline the stand-in's record answers; FAKE_FAULTS["youtube"]["video"][id] lays fields over it."""
    want = [str(i) for i in ids if i][:50]
    if not want: return {}
    if FAKE:
        if _fault("youtube", "look_fail"): return None
        out = {}
        for v in want:
            got = yt_read(v)
            if not got: continue
            rec = _fake_get("youtube", v); stt = (rec.get("sent") or {}).get("status") or {}; fx = rec.get("fixed") or {}
            out[v] = {"privacy": got["privacy"], "publish_at": fx.get("publish_at") or ("" if "privacy" in fx else stt.get("publishAt") or ""), "published": rec.get("at") or "",
                      "upload": "processed" if got["processed"] else "uploaded", "rejected": "", "blocked": False, "adult": False, "licensed": False, "kids": got["kids"], "ai": got["ai"],
                      "views": (yt_stats([v]).get(v) or {}).get("views"), "title": got["title"], "description": got["description"], "tags": got["tags"], "category": got["category"],
                      **(_fault("youtube", "video", {}).get(v) or {})}
            out[v]["mark"] = yt_mark(out[v])
        return out
    try:
        r = requests.get(YT + "videos", params={"part": "snippet,status,contentDetails,statistics", "id": ",".join(want)}, headers=gheaders(), timeout=30)
        if r.status_code >= 300: _yt_seen(r); log(f"YouTube did not show our videos ({r.status_code})", "WARN"); return None
        items = r.json()["items"]
    except Exception as e: log(f"YouTube did not show our videos: {scrub(e)[:120]}", "WARN"); return None
    out = {}
    for it in items:
        sn, stt, cd = it.get("snippet") or {}, it.get("status") or {}, it.get("contentDetails") or {}; reg = cd.get("regionRestriction") or {}; n = (it.get("statistics") or {}).get("viewCount")
        out[str(it.get("id"))] = {"privacy": stt.get("privacyStatus"), "publish_at": stt.get("publishAt") or "", "published": sn.get("publishedAt") or "", "upload": stt.get("uploadStatus"),
                                  "rejected": stt.get("rejectionReason") or stt.get("failureReason") or "", "blocked": bool(reg.get("blocked")) or "allowed" in reg,
                                  "adult": (cd.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted", "licensed": bool(cd.get("licensedContent")),
                                  "kids": bool(stt.get("madeForKids") or stt.get("selfDeclaredMadeForKids")), "ai": stt.get("containsSyntheticMedia"),
                                  "views": int(n) if str(n if n is not None else "").isdigit() else None, "title": sn.get("title"),
                                  "description": sn.get("description"), "tags": list(sn.get("tags") or []), "category": sn.get("categoryId"), "flags": [stt.get("embeddable"), stt.get("license"), stt.get("publicStatsViewable")]}
        out[str(it.get("id"))]["mark"] = yt_mark(out[str(it.get("id"))])
    return out

@_hands_off("person")
def yt_add_hashtags(vid, tags):
    """Add `tags` at the end of a video's description; everything else of its snippet goes back exactly as YouTube returned it, the words of the
    description untouched. "added" | "there" (they stand there already) | "gone" | "full" | "person" (a person posted it) | "" (not read or refused)."""
    if FAKE:
        got = yt_read(vid)
        if not got: return "gone"
        desc = str(got.get("description") or "")
    else:
        r = requests.get(YT + f"videos?part=snippet&id={vid}", headers=gheaders(), timeout=30)
        if r.status_code >= 300: _yt_seen(r); return ""
        items = r.json().get("items")
        if items is None: return ""
        if not items: return "gone"
        sn = items[0]["snippet"]; desc = str(sn.get("description") or "")
    have = {t.lower() for t in re.findall(r"#\w+", desc)}
    add = [t for t in tags if t.lower() not in have][:max(0, 5 - len(have))]
    if not add: return "there"
    new = desc + ("" if not desc or desc.endswith("\n") else "\n") + " ".join(add)
    if len(new.encode("utf-8")) > YT_DESC_MAX_BYTES: return "full"
    if FAKE:
        if "description" in (_fault("youtube", "refuse") or ()): return ""
        _yt_count("main", "update")
        _fake_put("youtube", vid, fixed={**(_fake_get("youtube", vid).get("fixed") or {}), "description": new}); return "added"
    body = {"id": vid, "snippet": {k: sn[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}}
    body["snippet"]["description"] = new
    _yt_count("main", "update")
    rr = _yt_seen(requests.put(YT + "videos?part=snippet", headers=gheaders(), json=body, timeout=30))
    if rr.status_code >= 300: log(f"hashtags not added {rr.status_code}: {rr.text[:300]}", "WARN"); return ""
    return "added"

def yt_channel():
    r = requests.get(YT + "channels?part=snippet,status,statistics&mine=true", headers=gheaders(), timeout=30).json()
    return (r.get("items") or [{}])[0]

# ---------------- Google Drive (public link for Meta + archive) ----------------
def _fake_drive(): d = os.path.join(WORK, "_drive"); os.makedirs(d, exist_ok=True); return d

class DriveIdLost(RuntimeError):
    """JOB 19 (12, job 15 F10): Drive answered 2xx to the file (it is stored) without its id - never sent again (a second copy in his Drive)."""

def drive_upload(path, name, public=False, parent=None):
    if FAKE:      # rehearsal: a local folder stands in for Drive, so checkpoints and fixes can be tested end to end
        import shutil; shutil.copyfile(path, os.path.join(_fake_drive(), name)); return name, "https://example.invalid/" + name
    h = gdrive_headers(); meta = {"name": name}
    if parent or S("DRIVE_FOLDER_ID"): meta["parents"] = [parent or S("DRIVE_FOLDER_ID")]          # v12: parent = a sub-folder (the Knowledge Palace keeps its files in palace/)
    mime = ("video/mp4" if path.endswith(".mp4") else "image/jpeg" if path.endswith(".jpg") else "image/png" if path.endswith(".png") else "audio/wav" if path.endswith(".wav") else "audio/mpeg" if path.endswith(".mp3")
            else "text/plain" if path.endswith((".srt", ".md")) else "application/zip" if path.endswith(".zip") else "application/json")
    h.update({"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": mime})
    def go():      # PATCH1 B2 (B11): the start and the file, tried again as one step (a lost start never ends the archive)
        r = requests.post("https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable", headers=h, json=meta, timeout=60)
        r.raise_for_status()
        with open(path, "rb") as f:
            rr = requests.put(r.headers["Location"], headers={"Authorization": gdrive_headers()["Authorization"]}, data=f, timeout=1800)
        rr.raise_for_status()
        try: return rr.json()["id"]
        except (ValueError, KeyError, TypeError): raise DriveIdLost(f"Drive stored {name} but did not say its id: it is not sent again")
    fid = retry(go, tries=3, wait=10, what="drive upload", stop=(DriveIdLost,))      # JOB 19 (12, F10)
    if public:
        def share():      # PATCH1 B2 (B11): a link is handed out only when "anyone can read" was accepted
            p = requests.post(f"https://www.googleapis.com/drive/v3/files/{fid}/permissions", headers=gdrive_headers(), json={"role": "reader", "type": "anyone"}, timeout=30)
            if p.status_code >= 300: raise RuntimeError(f"Drive: the public link of {fid} was not opened ({p.status_code})")
            return True
        try: retry(share, tries=3, wait=5, what="drive public link")
        except Exception:
            drive_delete(fid); raise
    return fid, f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t"

class DriveGone(RuntimeError):
    """K2 (S1): Drive answered that the file is not there (404) - no try brings it back; any other failure is Drive's own moment."""

def _drive_moment(e):
    """K2: may this failure pass by itself? A lost connection, a time-out, 429 and 5xx; any other answer of Drive's is final (one request, as before)."""
    code = getattr(getattr(e, "response", None), "status_code", None)
    return isinstance(e, (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError)) or code == 429 or (code or 0) >= 500

def drive_download(fid, path):
    if FAKE:
        if _fault("drive", "download_fail", 0) > 0: FAKE_FAULTS["drive"]["download_fail"] -= 1; raise RuntimeError("fake mode: the download failed (forced)")      # v12 B7 step 8: the rehearsal's ONE forced failure
        import shutil; src = os.path.join(_fake_drive(), str(fid))
        if not os.path.exists(src): raise DriveGone("fake mode: no such drive file")
        shutil.copyfile(src, path); return path
    part = f"{path}.part"                                             # K2 (S1): the name `path` appears only when the whole file is here - half a copy would be taken for a changed master
    for n in (1, 2, 3):
        try:
            with requests.get(f"https://www.googleapis.com/drive/v3/files/{fid}?alt=media", headers=gdrive_headers(), stream=True, timeout=600) as r:
                if r.status_code == 404: raise DriveGone(f"Drive has no file {fid}")
                r.raise_for_status()
                with open(part, "wb") as f:
                    for c in r.iter_content(1 << 20): f.write(c)
            os.replace(part, path); return path
        except Exception as e:
            if n == 3 or not _drive_moment(e): raise
            log(f"drive download failed (try {n}/3): {str(e)[:160]}", "WARN"); time.sleep(5 * n)

def drive_delete(fid):
    """Delete one Drive file by id. True = it is gone (deleted now, or already absent: 404 / no fake file); False = Drive refused or did not answer. Never raises (older callers ignore the result)."""
    if FAKE:
        try: os.remove(os.path.join(_fake_drive(), str(fid)))
        except FileNotFoundError: pass
        except OSError: return False
        return True
    try: r = requests.delete(f"https://www.googleapis.com/drive/v3/files/{fid}", headers=gdrive_headers(), timeout=30)
    except Exception: return False
    return r.status_code < 300 or r.status_code == 404

def drive_size(fid):
    """The size of a Drive file in bytes, None when Drive did not say."""
    if FAKE:
        try: return os.path.getsize(os.path.join(_fake_drive(), str(fid)))
        except OSError: return None
    try: r = requests.get(f"https://www.googleapis.com/drive/v3/files/{fid}", params={"fields": "size"}, headers=gdrive_headers(), timeout=30); r.raise_for_status(); return int(r.json()["size"])
    except Exception as e: log(f"the size of the film's file in Drive was not read ({scrub(e)[:120]})", "WARN"); return None

def drive_rename(fid, name):
    """A Drive file gets another name; its address stays. Never raises: a file under its old name is found by its length."""
    if FAKE: return True
    try: r = requests.patch(f"https://www.googleapis.com/drive/v3/files/{fid}", headers=gdrive_headers(), json={"name": name}, timeout=30); r.raise_for_status(); return True
    except Exception as e: log(f"the film's file in Drive was not named after it ({str(e)[:120]})", "WARN"); return False

def drive_private(fid):
    if FAKE: return
    try:
        p = requests.get(f"https://www.googleapis.com/drive/v3/files/{fid}/permissions", headers=gdrive_headers(), timeout=30).json()
        for x in p.get("permissions", []):
            if x.get("type") == "anyone": requests.delete(f"https://www.googleapis.com/drive/v3/files/{fid}/permissions/{x['id']}", headers=gdrive_headers(), timeout=30)
    except Exception: pass

# ---------------- Instagram + Facebook ----------------
def _meta_key(): return env("META_PAGE_KEY")

def meta_ready():
    """v10.1: Instagram/Facebook are used only when connected (META_ON, the META_PAGE_KEY secret and an IG or FB id from setup). Without them,
    every Meta step is skipped quietly: YouTube is unaffected, no Drive link is opened for Meta, nothing is retried."""
    if FAKE: return S("META_ON", bool)
    return bool(S("META_ON", bool) and _meta_key() and (S("IG_USER_ID") or S("FB_PAGE_ID")))
def MH(): return {"Authorization": "Bearer " + _meta_key()}
def _rupload(url, path):
    """v8.9.1: send the file's bytes straight to Meta's upload host (no public Drive link needed). True on success."""
    from whatifs import meta_keys as MK
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(url, headers={"Authorization": "OAuth " + _meta_key(), "offset": "0", "file_size": str(size)}, data=f, timeout=900)
    try: j = r.json()
    except Exception: j = {}
    MK.check_reply(j)
    if r.status_code >= 400 or j.get("success") is False: raise RuntimeError(f"Meta upload {r.status_code}: {str(j or r.text)[:200]}")
    return True

class Unsure(RuntimeError):
    """ONEPOST (23 Dec 2026): the call that makes a Reel public was sent and the platform has not said whether it is out. It is asked again later, never sent again."""

NOT_OUT_MIN = 60      # ONEPOST: minutes after that call before "ready, not published" is a no (Meta names no time): a Reel that comes an hour late costs less than a second one

def reel_out(platform, box):
    """ONEPOST: is the Reel out whose publishing call was sent? `box` = what went on record right before it: the id of its Instagram container or Facebook video,
    the time, the caption. Returns its id; "" = the platform says no; Unsure = no answer, or one that does not say. Instagram: the container's status_code
    (PUBLISHED = out; ERROR, EXPIRED = no), the Reel's own id from the account's media list - one not listed there (Meta does not say whether a Trial Reel is) is
    kept as "container <id>". Facebook: the video's status (publish_status published = out; an error, or the publishing not started = no)."""
    from whatifs.core import parse_iso
    from whatifs.release import _same
    from whatifs import meta_keys as MK
    at = parse_iso(box.get("at")); late = bool(at) and (now_utc() - at).total_seconds() >= NOT_OUT_MIN * 60; cid = str(box["container"]); no = False
    def ask(what, **q):
        j = requests.get(gv() + what, headers=MH(), params=q, timeout=30).json(); MK.check_reply(j); return j      # a refused key waits for a new one, the container stays on record
    if platform == "instagram" and box.get("waiting"): return _reel_waiting(box, at, ask)
    if FAKE and platform == "facebook" and _fake_get("facebook", cid).get("page_video"): return cid if (_fake_get("facebook", cid).get("sent") or {}).get("video_state") == "PUBLISHED" else ""      # K65: the offline page
    try:
        if platform == "instagram":
            said = ask(cid, fields="status_code").get("status_code"); no = said in ("ERROR", "EXPIRED") or (said == "FINISHED" and late)
            if said == "PUBLISHED":
                since = {"since": int(at.timestamp()) - 3600} if at else {}      # an hour for the clocks: an older Reel with this very caption is another film's
                mid = next((m["id"] for m in ask(f"{S('IG_USER_ID')}/media", fields="id,caption", limit=50, **since)["data"] if box.get("caption") and _same(m.get("caption"), box["caption"])), "")
                if mid or late: return mid or f"container {cid}"
        else:
            st = ask(cid, fields="status").get("status") or {}; pub = st.get("publishing_phase") or {}; said = st.get("video_status")
            if pub.get("publish_status") == "published": return cid
            no = "error" in (said, pub.get("status"), pub.get("publish_status"), (st.get("processing_phase") or {}).get("status"), (st.get("uploading_phase") or {}).get("status")) \
                or said in ("expired", "upload_failed") or (late and pub.get("status") == "not_started" and said in ("uploading", "upload_complete", "ready"))
    except MK.Rejected: raise
    except Exception as e: said = type(e).__name__                # never its words: they can carry the account's id, and the log is public
    if no: return ""
    raise Unsure(f"{platform.capitalize()} has not said yet whether the Reel went out ({said}): it is asked again, not sent again")

WAIT_DAY_H = 24      # JOB 65 (1c): how long a Reel still being worked on is asked again (Instagram's container page: a container not published in 24 hours expires)

def _reel_waiting(box, at, ask):
    """JOB 65 (1c): a container still being worked on when its ten minutes ran out (no publishing call was sent). FINISHED = published now, the same
    container; IN_PROGRESS inside a day = Unsure (asked again at the next tick); ERROR, EXPIRED or a day gone = before a second one may be made, the
    account is asked whether the first is out (reel_there): its id, or "" = surely not. Anything else = Unsure."""
    from whatifs import meta_keys as MK
    cid = str(box["container"]); old = not at or (now_utc() - at).total_seconds() >= WAIT_DAY_H * 3600
    try: said = ask(cid, fields="status_code").get("status_code")
    except MK.Rejected: raise
    except Exception as e: said = type(e).__name__
    if said == "PUBLISHED": return reel_out("instagram", {k: v for k, v in box.items() if k != "waiting"})
    if said == "FINISHED":
        try: got = requests.post(gv() + f"{S('IG_USER_ID')}/media_publish", headers=MH(), data={"creation_id": cid}, timeout=60).json(); mid = got.get("id")
        except Exception: got, mid = {}, ""
        MK.check_reply(got)
        if mid: return mid
        raise Unsure("Instagram: the kept Reel was sent to be published and has not said whether it is out: it is asked again, not sent again")
    if said in ("ERROR", "EXPIRED") or old:      # after a day Instagram's container is over, whatever it answers: the account's list decides
        return reel_there("instagram", [box.get("caption")], at)
    raise Unsure(f"Instagram: the Reel is still being worked on ({said}): asked again at the next tick, not made again")

def reel_there(platform, words, since, trial=None):
    """25 Dec 2026: is a Reel with one of these captions on our account since then, whoever or whatever sent it? Its id, "" = surely not, Unsure = no answer, or one that does not say. The account's own list: GET <account>/media,
    GET <page>/video_reels (Meta's Reels publishing guide). A full page may hide an older one, and Meta does not say whether a Trial Reel is on the list. trial=False: this film's Reel is never one (release._by_person), so a short list without it is a no."""
    from whatifs.release import _same
    key = {"instagram": "caption", "facebook": "description"}[platform]; words = [str(w or "")[:2100 if platform == "instagram" else 2000] for w in words]; why = "its list is longer than one page"
    try:
        if FAKE:
            if _fault(platform, "list"): raise RuntimeError("offline fault")
            d = os.path.join(WORK, "_platform"); ids = [f[len(platform) + 1:-len(".json")] for f in (os.listdir(d) if os.path.isdir(d) else []) if f.startswith(platform + "_") and f.endswith(".json")]
            got = [dict(_fake_get(platform, i).get("sent") or {}, id=i) for i in ids]
        else:
            what = f"{S('IG_USER_ID')}/media" if platform == "instagram" else f"{S('FB_PAGE_ID')}/video_reels"
            j = requests.get(gv() + what, headers=MH(), params={"fields": f"id,{key}", "limit": 50, **({"since": int(since.timestamp()) - 3600} if since else {})}, timeout=30).json()
            from whatifs import meta_keys as MK
            if MK.rejected(j): MK.mark_dead(MK.PAGE, platform=platform)      # job 107 (2): that platform's call; the next tick waits for a new key instead of leaving the Reel out
            got = j["data"]
        mid = next((str(m["id"]) for m in got if any(w and _same(m.get(key), w) for w in words)), "")
        trial = platform == "instagram" and S("IG_TRIAL_REELS_ON", bool) and trial is not False
        if mid or len(got) < 50 and not trial: return mid
        if trial: why = "Trial Reels are on, and one may not be on its list"
    except Exception as e: why = type(e).__name__                # never its words, as in reel_out
    raise Unsure(f"{platform.capitalize()} has not said whether this film's Reel is there already ({why})")

def _ig_finish(ig, cid, base=None, before=None):
    from whatifs import meta_keys as MK
    lost = 0
    for _ in range(60):
        try: s = requests.get(gv() + cid, headers=MH(), params={"fields": "status_code,status"}, timeout=30).json(); lost = 0
        except (requests.ConnectionError, requests.Timeout, ValueError):      # a lost answer or two is no lost container
            lost += 1
            if lost > 3: raise
            time.sleep(10); continue
        MK.check_reply(s)
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED"): raise RuntimeError(f"IG processing ({s.get('status_code')}): {s}")      # A3: a dead container at once - a new one may be made (once), never published
        time.sleep(10)
    else:                                                        # PATCH1 B1 (B12): never published unprocessed
        if not before: raise RuntimeError("IG processing: not FINISHED after 60 polls - nothing was published")
        before(dict(base or {}, container=cid, at=iso(now_utc()), waiting=True))      # JOB 65 (1c): kept with its container id; the next tick asks it again (reel_out), for a day
        raise Unsure("Instagram: the Reel is still being worked on after ten minutes - its container is kept and asked again, never made again")
    box = dict(base or {}, container=cid, at=iso(now_utc()))
    if before: before(box)                                       # ONEPOST: on record BEFORE the call that makes it public (a raise here publishes nothing)
    try: p = requests.post(gv() + f"{ig}/media_publish", headers=MH(), data={"creation_id": cid}, timeout=60).json(); mid = p.get("id")
    except Exception as e: p, mid = type(e).__name__, ""
    MK.check_reply(p)
    mid = mid or reel_out("instagram", box)                      # ONEPOST: no id came back - Instagram is asked, before any other road
    if not mid: raise RuntimeError(f"IG publish: {p}")
    return mid

class Asked(str):
    """A caption that is the question of a poll, with its two answers: it goes every road a caption goes."""
    poll = None
    def __new__(cls, text, poll): s = super().__new__(cls, text); s.poll = tuple(poll); return s

def poll_json(poll):
    """The two answers as Instagram takes them, "" = they do not fit: 1 to 25 letters each, the whole at most 200 (Meta: Instagram Platform, Content Publishing, "Caption Add-ons",
    developers.facebook.com/documentation/instagram-platform/content-publishing/caption-add-ons, read 1 Jan 2027: photos, carousels and reels of an account with Facebook Login; a caption is needed and is the question; nothing can be changed after)."""
    got = [" ".join(str(x or "").split()) for x in poll or ()]
    if len(got) != 2 or not all(1 <= len(x) <= 25 for x in got) or got[0].lower() == got[1].lower(): return ""
    out = json.dumps({"option_a": got[0], "option_b": got[1]}, ensure_ascii=False, separators=(",", ":")); return out if len(out) <= 200 else ""

def ig_poll(mid):
    """What the poll under one Reel of ours says: ({"option_a", "option_b", "option_a_votes_percentage" 0.0 to 1.0, ..., "total_votes", "expiration_timestamp"}, ""), ({}, "") = the post has no poll, (None, why) = not known. One call of its own (Meta: IG Media,
    "Poll Attachment", developers.facebook.com/documentation/instagram-platform/instagram-graph-api/reference/ig-media/poll_attachment, read 1 Jan 2027: null = no poll on it; right instagram_basic)."""
    if FAKE or not mid:
        p = _fault("instagram", "poll"); sent = (_fake_get("instagram", mid).get("sent") or {}).get("poll_attachment") if mid else ""
        return (None, p) if isinstance(p, str) else (p, "") if p is not None else (dict(json.loads(sent), total_votes=0), "") if sent else ({}, "")
    try: r = requests.get(gv() + f"{mid}/poll_attachment", headers=MH(), timeout=30).json()
    except Exception as e: return None, f"Instagram did not answer: {scrub(e)[:120]}"
    if not isinstance(r, dict) or r.get("error") or "poll_attachment" not in r: return None, f"Instagram did not say: {scrub((r.get('error') or {}).get('message') if isinstance(r, dict) else '')[:120]}"
    got = r["poll_attachment"] if isinstance(r["poll_attachment"], dict) else {}
    return (dict(got, expiration_timestamp=_meta_time(got["expiration_timestamp"])) if got.get("expiration_timestamp") else got), ""

def _meta_time(s):
    """Meta's time ("2027-01-20T12:00:00+0000") as every time of ours is written ("...Z"); "" = it could not be read."""
    import datetime as dt
    try: return iso(dt.datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%S%z").astimezone(dt.timezone.utc))
    except ValueError: return ""

def ig_reel_params(caption, cover_url=None, thumb_offset_ms=None, audio_name="", trial="", ai=None, poll=None):
    """v12 V2c-b2: the parameters of an Instagram Reel container, built WITHOUT a network call (the upload sends exactly these). cover_url wins over
    thumb_offset_ms (Instagram's own rule); audio_name names the Reel's audio (it can be named once); trial = a graduation strategy ('SS_PERFORMANCE'
    or 'MANUAL') makes it a Trial Reel - shown to non-followers only, so share_to_feed is not sent with it; ai = Meta's AI self-disclosure
    (None = the Settings cell META_AI_LABEL_ON); poll = the two answers of a poll whose question is the caption (or an Asked caption brings them)."""
    base = {"media_type": "REELS", "caption": whole_text(caption, 2100)}
    if base["caption"] and (two := poll_json(poll or getattr(caption, "poll", None))): base["poll_attachment"] = two
    if trial: base["trial_params"] = json.dumps({"graduation_strategy": str(trial)})
    else: base["share_to_feed"] = "true"
    if (S("META_AI_LABEL_ON", bool) if ai is None else ai): base["is_ai_generated"] = "true"              # v10.1: Meta AI self-disclosure (verified 8 Nov 2026)
    if cover_url: base["cover_url"] = cover_url
    elif thumb_offset_ms is not None: base["thumb_offset"] = str(int(thumb_offset_ms))
    if str(audio_name or "").strip(): base["audio_name"] = whole_words(audio_name, 100)
    return base

IG_GRADUATION = ("MANUAL", "SS_PERFORMANCE")      # JOB 24 part C: the two graduation strategies of a Trial Reel Instagram takes (PLATFORM_FACTS, IG User Media reference)
META_FILE = {"facebook": {"sec": (3, 14400), "reel_sec": (3, 90), "fps": (24, 60), "min": (540, 960), "upright": True},      # JOB 24 part C: the file limits Meta publishes
             "instagram": {"sec": (3, 900), "fps": (23, 60), "max_w": 1920}}                         # (PLATFORM_FACTS; Facebook Reels guide, Instagram media reference)

def _meta_refusal(platform, params=None, video_path=None, reel=True):
    """JOB 24 part C: THE OFFLINE STAND-IN REFUSES AS META DOES - the reason Instagram or Facebook would give for these parameters or this file ("" =
    taken): a graduation strategy Instagram does not take, a file outside the limits Meta publishes (measured on the file; the rehearsal's third-size
    render counts three times, as release.fit counts it). It never asks release.fit: it reads what is sent."""
    tp = (params or {}).get("trial_params")
    if tp:
        try: g = json.loads(tp).get("graduation_strategy")
        except Exception: g = None
        if g not in IG_GRADUATION: return f"(#100) Invalid parameter: trial_params graduation_strategy must be one of {', '.join(IG_GRADUATION)}"
    if video_path and os.path.isfile(str(video_path)):
        from whatifs.core import SMALL
        from whatifs.release import probe
        lim, p = META_FILE[platform], probe(str(video_path)); k = 3 if SMALL else 1
        w, h, sec, fps = int(p.get("w") or 0) * k, int(p.get("h") or 0) * k, float(p.get("sec") or 0), float(p.get("fps") or 0)
        if w <= 0 or h <= 0 or sec <= 0: return ""                                                    # nothing measured, nothing judged: no recorded limit is about an unreadable file
        rs = lim["reel_sec"] if reel and "reel_sec" in lim else lim["sec"]      # K65: a Reel is 3 to 90 s; a page video (fb_video) is longer
        if not rs[0] <= sec <= rs[1]: return f"the video is {sec:g} s, outside {rs[0]} to {rs[1]} s"
        if not lim["fps"][0] <= fps <= lim["fps"][1]: return f"the video is {fps:g} frames a second, outside {lim['fps'][0]} to {lim['fps'][1]}"
        if lim.get("upright") and h <= w: return f"the video is {w} x {h}: a Reel is upright"
        if lim.get("min") and (w < lim["min"][0] or h < lim["min"][1]): return f"the video is {w} x {h}, under {lim['min'][0]} x {lim['min'][1]}"
        if lim.get("max_w") and w > lim["max_w"]: return f"the video is {w} pixels wide, over {lim['max_w']}"
    return ""

def ig_reel(video_url, caption, cover_url=None, video_path=None, url_fn=None, thumb_offset_ms=None, audio_name="", trial="", ref=None, before=None):
    """Instagram Reel. v8.9.1: with video_path the file is sent directly (Instagram's resumable upload), so Meta never has to fetch it from a Drive
    link (Drive can answer crawlers with an HTML page). Only if that fails is a public link used (url_fn makes it on demand; the caller makes it private).
    before(box) puts the container on record right before the call that publishes it (reel_out); Unsure then ends every road.
    ref = what this Reel is (a Short's id): offline, the stand-in platform keeps the request under it so the read-back can answer."""
    from whatifs import meta_keys as MK
    base = ig_reel_params(caption, cover_url, thumb_offset_ms, audio_name, trial)
    if FAKE:
        if ref and (_fault("instagram", "fail") or (_fault("instagram", "fail_cover") and base.get("cover_url"))): raise RuntimeError("IG container: offline fault")
        why = _meta_refusal("instagram", base, video_path)                                                 # JOB 24 part C: refused as Instagram refuses it
        if why: raise RuntimeError(f"IG container: {{'error': {{'message': '{why}', 'code': 100}}}} (offline stand-in)")
        mid = "FAKE_IG" + (f"_{ref}" if ref else "")
        if ref: _fake_put("instagram", mid, sent=base)
        return mid
    ig = S("IG_USER_ID")
    if not ig: raise RuntimeError("IG_USER_ID missing")
    if video_path and os.path.exists(video_path):
        try:
            c = requests.post(gv() + f"{ig}/media", headers=MH(), data=dict(base, upload_type="resumable"), timeout=60).json()
            MK.check_reply(c)
            if "id" not in c: raise RuntimeError(f"IG container: {c}")
            _rupload(c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{graph_version()}/{c['id']}", video_path)
            return _ig_finish(ig, c["id"], base, before)
        except (Unsure, MK.Rejected): raise                                     # ONEPOST: it may be out - no second road
        except Exception as e:
            if not (video_url or url_fn): raise
            log(f"IG direct upload failed ({str(e)[:160]}) - trying the link upload", "WARN")
    video_url = video_url or (url_fn() if url_fn else None)
    if not video_url: raise RuntimeError("IG: no file and no link to upload")
    c = requests.post(gv() + f"{ig}/media", headers=MH(), data=dict(base, video_url=video_url), timeout=60).json()
    MK.check_reply(c)
    if "id" not in c: raise RuntimeError(f"IG container: {c}")
    return _ig_finish(ig, c["id"], base, before)

def ig_read(mid):
    """v12 V2c-b2: what Instagram itself says about a published Reel, flattened to the rows of the release sheet ({} when it cannot be read).
    Instagram shows NO field for a Trial Reel and none for the audio name: those two rows can only be proven as sent."""
    if not mid: return {}
    if FAKE:
        p = _fake_get("instagram", mid).get("sent") or {}
        if not p: return {}
        out = {"product": p.get("media_type"), "caption": p.get("caption"), "ai": p.get("is_ai_generated") == "true", "cover": bool(p.get("cover_url") or "thumb_offset" in p),
               "permalink": "https://example.invalid/reel/" + str(mid)}
        out.update(_fault("instagram", "drift") or {}); return out
    try:
        r = requests.get(gv() + str(mid), headers=MH(), params={"fields": "media_product_type,caption,is_ai_generated,thumbnail_url,permalink"}, timeout=30).json()
        if "id" not in r and "media_product_type" not in r: return {}
        return {"product": r.get("media_product_type"), "caption": r.get("caption"), "ai": r.get("is_ai_generated"), "cover": bool(r.get("thumbnail_url")), "permalink": r.get("permalink") or ""}
    except Exception as e: log(f"read-back of Instagram {mid} failed: {e}", "WARN"); return {}

NOT_YET = "not counted yet"
def ig_followers():
    """How many followers Instagram itself shows for our account (the user field followers_count), or None when it does not say.
    Offline the stand-in platform answers 0 unless a fault plants its number."""
    if FAKE: return _fault("instagram", "followers", 0)
    try:
        r = requests.get(gv() + S("IG_USER_ID"), headers=MH(), params={"fields": "followers_count"}, timeout=30).json()
        return int(r["followers_count"]) if r.get("followers_count") is not None else None
    except Exception: return None

def trial_ok():
    """May a Reel go out as a Trial Reel (C7): IG_TRIAL_REELS_ON and at least IG_TRIAL_MIN_FOLLOWERS followers counted from
    Instagram's own answer - never guessed (no answer = no trial; the follower number Instagram asks is the owner's cell)."""
    if not S("IG_TRIAL_REELS_ON", bool): return False
    n = ig_followers()
    return n is not None and n >= S("IG_TRIAL_MIN_FOLLOWERS", int)

def ig_plays(mid):
    """Row 49 (24 Dec 2026): (how often one Reel of ours was played on Instagram, "") or (None, why). Meta's media insights, metric `views` (up to 48 hours behind; an empty answer = not there yet).
    Its Page key needs the right instagram_manage_insights; without it Meta answers with an error, and that is the why."""
    if FAKE or not mid: n = _fault("instagram", "plays"); return (n, "") if n is not None else (None, NOT_YET)
    got, why, _code = _insights("Instagram", f"{mid}/insights", ("views",)); n = got.get("views")
    return (int(n), "") if n is not None else (None, why or NOT_YET)

IG_SIGNALS = ("views", "reach", "shares", "reposts", "saved", "ig_reels_avg_watch_time", "reels_skip_rate")      # Meta's page "Instagram Media Insights", 17 Dec 2026
IG_IN_DEVELOPMENT = ("reels_skip_rate",)      # the page marks it so (views too, which has answered since 2025 and is what everything here is read by)
def _insights(who, path, names):
    """({metric: number}, why not, Meta's error code or None): one insights call. A metric Meta leaves out of its answer is not there yet, never 0."""
    try: r = requests.get(gv() + path, headers=MH(), params={"metric": ",".join(names)}, timeout=30).json()
    except Exception as e: return {}, f"{who} did not answer: {scrub(e)[:120]}", None
    if r.get("error"): return {}, f"{who} refused it (code {r['error'].get('code')}): {scrub(r['error'].get('message'))[:160]}", r["error"].get("code")
    out = {}
    for x in r.get("data") or []:
        try: out[str(x["name"])] = float(x["values"][0]["value"])
        except (KeyError, IndexError, TypeError, ValueError): continue
    return out, "", None

def ig_signals(mid):
    """1 Jan 2027: ({"views", "reach", "shares", "reposts", "saved", "ig_reels_avg_watch_time" (ms), "reels_skip_rate"}: what Instagram says of one Reel, "") or ({}, why). One call; when Meta refuses the list it is asked once more
    without the metrics still in development, and then for the plays alone, so that one refused word never loses the others. A key without the right is not asked again."""
    if FAKE or not mid:
        n, why = ig_plays(mid); got = {**({"views": n} if n is not None else {}), **(_fault("instagram", "signals") or {})}; return got, "" if got else why
    got, why, code = _insights("Instagram", f"{mid}/insights", IG_SIGNALS)
    for names in ([m for m in IG_SIGNALS if m not in IG_IN_DEVELOPMENT], ["views"]):
        if code in (None, 10, 190, 200): break
        got, why, code = _insights("Instagram", f"{mid}/insights", names)
    return got, why or ("" if got else NOT_YET)

def ig_newest(n=10):
    """The newest n Reels of the account, however they were posted: [{"id", "ts", "caption"}]; None = Instagram did not say."""
    if FAKE: return _fault("instagram", "newest", [])
    try: r = requests.get(gv() + f"{S('IG_USER_ID')}/media", headers=MH(), params={"fields": "id,timestamp,caption,media_product_type", "limit": 2 * n}, timeout=30).json()
    except Exception: return None
    if r.get("error") or not isinstance(r.get("data"), list): return None
    got = [{"id": str(x["id"]), "ts": _meta_time(x.get("timestamp")), "caption": str(x.get("caption") or "")} for x in r["data"] if x.get("id") and x.get("media_product_type") == "REELS"][:n]
    if bad := [x["id"] for x in got if not x["ts"]]: log(f"the time of {len(bad)} Reel(s) on Instagram could not be read: they are not judged", "WARN")
    return got

def fb_plays(vid):
    """1 Jan 2027: (how often one Reel of ours was played on Facebook, replays too, "") or (None, why), as ig_plays. Meta's page "Video Insights", Reels metrics: fb_reels_total_plays; its Page key needs the right read_insights."""
    if FAKE or not vid: n = _fault("facebook", "plays"); return (n, "") if n is not None else (None, NOT_YET)
    got, why, _code = _insights("Facebook", f"{vid}/video_insights", ("fb_reels_total_plays",)); n = got.get("fb_reels_total_plays")
    return (int(n), "") if n is not None else (None, why or NOT_YET)

def fb_reel_finish(description, vid, ai=None):
    """v12 V2c-b2: the parameters of the call that publishes a Facebook Reel, built WITHOUT a network call (ai = Meta's AI self-disclosure; None = the
    Settings cell META_AI_LABEL_ON)."""
    return {**({"is_ai_generated": "true"} if (S("META_AI_LABEL_ON", bool) if ai is None else ai) else {}), "upload_phase": "finish", "video_id": vid,
            "video_state": "PUBLISHED", "description": whole_text(description, 2000)}

def fb_reel_cover(vid, path):
    """Row 42: the Reel's own cover picture, by the Video's thumbnails edge (the finish call has no field for it). True = Facebook took it; a refusal is logged and the Reel keeps its frame."""
    try:
        if FAKE:
            if _fault("facebook", "cover"): raise RuntimeError("refused")
            _fake_put("facebook", vid, cover=os.path.basename(str(path))); return True
        with open(path, "rb") as f:
            r = requests.post(gv() + f"{vid}/thumbnails", headers=MH(), data={"is_preferred": "true"}, files={"source": f}, timeout=60).json()
        if r.get("success"): return True
        log(f"Facebook did not take the cover of {vid}: {scrub(str(r.get('error', r)))[:160]}", "WARN")
    except Exception as e: log(f"Facebook did not take the cover of {vid}: {scrub(e)[:120]}", "WARN")
    return False

def fb_read(vid):
    """v12 V2c-b2: what Facebook itself says about a published Reel ({} when it cannot be read): its description, its length and whether it is out."""
    if not vid: return {}
    if FAKE:
        p = _fake_get("facebook", vid).get("sent") or {}
        if not p: return {}
        out = {"description": p.get("description"), "published": p.get("video_state") == "PUBLISHED"}
        if _fake_get("facebook", vid).get("page_video"): out["permalink"] = "https://example.invalid/page/videos/" + str(vid)
        out.update(_fault("facebook", "drift") or {}); return out
    try:
        r = requests.get(gv() + str(vid), headers=MH(), params={"fields": "status,description,length,permalink_url"}, timeout=30).json()
        if "status" not in r and "description" not in r: return {}
        st = r.get("status") or {}; pub = (st.get("publishing_phase") or {}).get("publish_status")
        return {"description": r.get("description"), "published": pub == "published" or st.get("video_status") in ("ready", "published"), "seconds": r.get("length"),
                "permalink": r.get("permalink_url") or ""}
    except Exception as e: log(f"read-back of Facebook {vid} failed: {e}", "WARN"); return {}

def fb_reel(video_url, description, video_path=None, url_fn=None, ref=None, before=None):
    """Facebook Reel. v8.9.1: the file's bytes go straight to rupload.facebook.com; a public link (url_fn) is only the fallback. before = as in ig_reel.
    ref = what this Reel is (a Short's id): offline, the stand-in platform keeps the request under it so the read-back can answer."""
    from whatifs import meta_keys as MK
    if FAKE:
        if ref and _fault("facebook", "fail"): raise RuntimeError("FB start: offline fault")
        why = _meta_refusal("facebook", None, video_path)                                                  # JOB 24 part C: refused as Facebook refuses it
        if why: raise RuntimeError(f"FB upload: {{'error': {{'message': '{why}'}}}} (offline stand-in)")
        vid = "FAKE_FB" + (f"_{ref}" if ref else "")
        if ref: _fake_put("facebook", vid, sent=fb_reel_finish(description, vid))
        return vid
    page = S("FB_PAGE_ID"); k = _meta_key()
    s = requests.post(gv() + f"{page}/video_reels", headers=MH(), data={"upload_phase": "start"}, timeout=60).json()
    MK.check_reply(s)
    vid = s.get("video_id")
    if not vid: raise RuntimeError(f"FB start: {s}")
    up = s.get("upload_url") or f"https://rupload.facebook.com/video-upload/{graph_version()}/{vid}"
    done = False
    if video_path and os.path.exists(video_path):
        try: done = _rupload(up, video_path)
        except MK.Rejected: raise
        except Exception as e:
            if not (video_url or url_fn): raise
            log(f"FB direct upload failed ({str(e)[:160]}) - trying the link upload", "WARN")
    if not done:
        video_url = video_url or (url_fn() if url_fn else None)
        if not video_url: raise RuntimeError("FB: no file and no link to upload")
        u = requests.post(up, headers={"Authorization": "OAuth " + k, "file_url": video_url}, timeout=300).json()
        MK.check_reply(u)
        if not u.get("success", True): raise RuntimeError(f"FB upload: {u}")
    box = {"container": vid, "at": iso(now_utc())}
    if before: before(box)                                       # ONEPOST: as Instagram's (_ig_finish)
    try: f = requests.post(gv() + f"{page}/video_reels", data=fb_reel_finish(description, vid), headers=MH(), timeout=60).json(); ok = f.get("success")
    except Exception as e: f, ok = type(e).__name__, False
    MK.check_reply(f)
    if not ok and not reel_out("facebook", box): raise RuntimeError(f"FB finish: {f}")
    _fb_wait(vid)
    return vid

FB_CHUNK_TRIES = 3      # K65: how often one piece of a page video is sent again before the upload is given up

def fb_video_finish(title, description, vsession, ai=None):
    """K65: the parameters of the call that finishes and publishes a Facebook page video, built WITHOUT a network call (ai as in fb_reel_finish)."""
    return {**({"is_ai_generated": "true"} if (S("META_AI_LABEL_ON", bool) if ai is None else ai) else {}), "upload_phase": "finish", "upload_session_id": vsession,
            "title": whole_words(title, 100), "description": whole_text(description, 2000)}

def fb_video(path, title, description, cover=None, ref=None, before=None):
    """K65: a whole film (or an upright video over 90 s) as an ordinary Facebook PAGE VIDEO, in pieces: POST /{page}/videos on graph-video.facebook.com with
    upload_phase=start (file_size), transfer (the piece at start_offset, until Facebook says there is none left) and finish (title, description, thumb, AI label).
    Returns the video's id. before(box) puts the video on record right before the finish call (reel_out then asks Facebook whether it is out); a finish that
    does not answer is asked about, never sent twice. ref = what this video is: offline, the stand-in page keeps it under that id.
    SOURCE: Meta's Graph API reference "Page Videos" (developers.facebook.com/docs/graph-api/reference/page/videos/) and its resumable upload
    guide. Both answered 403 to a program on 1 Jan 2027 and could not be read here: the host, the three phases, the field names and the AI label on the finish call
    are written from the Graph API as known and stand in docs/CURRENT/PLATFORM_FACTS.md as CONFIRM facts; a refusal is told in Meta's own words, never guessed around."""
    from whatifs import meta_keys as MK
    if FAKE:
        if _fault("facebook", "make_fail"): raise RuntimeError("FB video start: offline fault")
        why = _meta_refusal("facebook", None, path, reel=False)                                            # refused as Facebook refuses it
        if why: raise RuntimeError(f"FB video: {{'error': {{'message': '{why}'}}}} (offline stand-in)")
        vid = "FAKE_FB" + (f"_{ref}" if ref else "_" + _digest(path))
        if before: before({"container": vid, "at": iso(now_utc())})
        sent = fb_video_finish(title, description, "FAKE_SESSION")
        if "is_ai_generated" in sent and _fault("facebook", "ai_refused"):
            said = "(#100) Invalid parameter: is_ai_generated is not available for this Page"
            log(f"FB video: Meta refused the AI label: {said} - sent once more without it", "WARN"); del sent["is_ai_generated"]
        _fake_put("facebook", vid, sent={"description": sent["description"], "title": sent["title"], "video_state": "PUBLISHED", **({"is_ai_generated": "true"} if "is_ai_generated" in sent else {})},
                  page_video=True, title=sent["title"], cover=os.path.basename(str(cover)) if cover else "")
        if _fault("facebook", "fail"): raise RuntimeError("FB video finish: offline fault (the video may be on the page)")
        return vid
    page = S("FB_PAGE_ID"); url = f"https://graph-video.facebook.com/{graph_version()}/{page}/videos"; size = os.path.getsize(path)
    s = requests.post(url, headers=MH(), data={"upload_phase": "start", "file_size": size}, timeout=60).json()
    MK.check_reply(s)
    sess, vid = s.get("upload_session_id"), s.get("video_id")
    if not sess or not vid: raise RuntimeError(f"FB video start: {scrub(s)[:200]}")
    a, b = int(s.get("start_offset") or 0), int(s.get("end_offset") or 0)
    with open(path, "rb") as f:
        while a < b:
            f.seek(a); piece = f.read(b - a)
            for t in range(FB_CHUNK_TRIES):
                try:
                    r = requests.post(url, headers=MH(), data={"upload_phase": "transfer", "upload_session_id": sess, "start_offset": a},
                                      files={"video_file_chunk": ("chunk", piece, "application/octet-stream")}, timeout=600).json(); MK.check_reply(r)
                    if "start_offset" not in r: raise RuntimeError(f"FB video transfer: {scrub(r)[:200]}")
                    break
                except MK.Rejected: raise
                except Exception as e:
                    if t == FB_CHUNK_TRIES - 1: raise
                    log(f"FB video piece at {a} not taken ({type(e).__name__}): sent again", "WARN"); time.sleep(5)
            a, b = int(r["start_offset"]), int(r.get("end_offset") or 0)
    box = {"container": str(vid), "at": iso(now_utc())}
    if before: before(box)                                       # ONEPOST: as Facebook's Reel (fb_reel)
    fin = fb_video_finish(title, description, sess)
    def finish(fin):
        try:
            if cover and os.path.exists(str(cover)):
                with open(cover, "rb") as cf: f = requests.post(url, headers=MH(), data=fin, files={"thumb": cf}, timeout=120).json()
            else: f = requests.post(url, headers=MH(), data=fin, timeout=120).json()
            return f, f.get("success")
        except Exception as e: return type(e).__name__, False
    f, ok = finish(fin)
    said = str(((f or {}).get("error") or {}).get("message") or "") if isinstance(f, dict) else ""
    if "is_ai_generated" in fin and "is_ai_generated" in said:                       # K65B: Meta refuses the AI label field: once more without it, never again
        log(f"FB video: Meta refused the AI label: {scrub(said)[:200]} - sent once more without it", "WARN")
        f, ok = finish({k: v for k, v in fin.items() if k != "is_ai_generated"})
    MK.check_reply(f)
    if not ok and not reel_out("facebook", box): raise RuntimeError(f"FB video finish: {scrub(f)[:300]}")
    return str(vid)

def fb_page_videos():
    """K65: the videos on our Page as Facebook lists them: [{id, title, permalink, length, created_time}], newest first (GET /{page}/videos). A list that
    cannot be read RAISES: the caller must not send a film because it could not look."""
    if FAKE:
        if _fault("facebook", "list"): raise RuntimeError("offline fault")
        d = os.path.join(WORK, "_platform"); ids = [f[len("facebook_"):-len(".json")] for f in (sorted(os.listdir(d)) if os.path.isdir(d) else []) if f.startswith("facebook_") and f.endswith(".json")]
        return [{"id": i, "title": r.get("title") or "", "permalink": "https://example.invalid/page/videos/" + i, "length": r.get("length"), "created_time": r.get("created_time") or ""} for i in ids for r in [_fake_get("facebook", i)] if r.get("page_video")]
    from whatifs import meta_keys as MK
    j = requests.get(gv() + f"{S('FB_PAGE_ID')}/videos", headers=MH(), params={"fields": "id,title,permalink_url,length,created_time", "limit": 100, "type": "uploaded"}, timeout=30).json()
    MK.check_reply(j)
    if "data" not in j: raise RuntimeError(f"Facebook did not list the page's videos: {scrub(j)[:160]}")
    return [{"id": str(v.get("id")), "title": v.get("title") or "", "permalink": ("https://www.facebook.com" + v["permalink_url"]) if str(v.get("permalink_url") or "").startswith("/") else v.get("permalink_url") or "",
             "length": v.get("length"), "created_time": v.get("created_time") or ""} for v in j["data"]]      # job 124 (2): a title alone never makes a video this film

def fb_video_numbers(vid):
    """K65: (views, seconds watched, "") of one page video of ours by the Video's insights (total_video_views, total_video_view_total_time in ms), or (None, None, why): never 0 for a number that could not be read.
    Offline the fault facebook.numbers = (views, seconds) stands in; none = not counted yet."""
    if FAKE or not vid:
        n = _fault("facebook", "numbers"); return (n[0], n[1], "") if n else (None, None, NOT_YET)
    try: r = requests.get(gv() + f"{vid}/video_insights", headers=MH(), params={"metric": "total_video_views,total_video_view_total_time"}, timeout=30).json()
    except Exception as e: return None, None, f"Facebook did not answer: {scrub(e)[:120]}"
    if r.get("error"): return None, None, f"Facebook refused it (code {r['error'].get('code')}): {scrub(r['error'].get('message'))[:160]}"
    def one(name):
        try: return int(next(x for x in r.get("data") or [] if x.get("name") == name)["values"][0]["value"])
        except (StopIteration, KeyError, IndexError, TypeError, ValueError): return None
    v, t = one("total_video_views"), one("total_video_view_total_time")
    return (v, round(t / 1000) if t is not None else None, "") if v is not None or t is not None else (None, None, NOT_YET)

FB_CAPTIONS_LOCALE = "en_US"
def fb_captions(vid, srt_path):
    """K74: our caption file under one page video of ours: POST /{video_id}/captions, captions_file named film.en_US.srt, default_locale en_US -> (True, "") or (False, why). Never raises.
    A refusal is about the captions alone: it is not read as a refusal of the page's key (no meta_keys call). CONFIRM: Meta's page "Video Captions" contradicts itself about creating."""
    name = f"film.{FB_CAPTIONS_LOCALE}.srt"
    if FAKE:
        said = _fault("facebook", "captions")
        if said: return False, str(said)
        _fake_put("facebook", vid, captions=name, captions_locale=FB_CAPTIONS_LOCALE)
        return True, ""
    try:
        with open(srt_path, "rb") as f:
            r = requests.post(gv() + f"{vid}/captions", headers=MH(), data={"default_locale": FB_CAPTIONS_LOCALE}, files={"captions_file": (name, f, "application/x-subrip")}, timeout=120).json()
        return (True, "") if r.get("success") else (False, scrub((r.get("error") or {}).get("message") or r)[:160])
    except Exception as e: return False, f"{type(e).__name__}: {scrub(e)[:120]}"

def _fb_wait(vid, tries=60):
    """Wait until Facebook has fetched and processed the file, so the Drive link can be made private safely."""
    for _ in range(tries):
        try:
            s = requests.get(gv() + str(vid), headers=MH(), params={"fields": "status"}, timeout=30).json()
        except Exception as e:
            log(f"FB status check failed: {e}", "WARN"); time.sleep(10); continue
        st = s.get("status") or {}
        vs = st.get("video_status"); ph = (st.get("processing_phase") or {}).get("status"); up = (st.get("uploading_phase") or {}).get("status")
        pb = st.get("publishing_phase") or {}
        if "error" in (pb.get("status"), pb.get("publish_status")) or vs in ("expired", "upload_failed"): raise RuntimeError(f"FB processing: {s}")
        if vs in ("ready", "published") or ph == "complete": return True
        if "error" in (vs, ph, up): raise RuntimeError(f"FB processing: {s}")
        time.sleep(10)
    log("FB reel still processing after 10 min - continuing", "WARN"); return False

# ---------------- helps for reach (whatifs/reachhelps.py): a story of a live Reel and a second opening ----------------
class Processing(RuntimeError):
    """The file is in an Instagram container that is still being worked on: nothing was published. The container is asked again, never made twice."""
    def __init__(self, container):
        super().__init__("Instagram is still working on the file: asked again later"); self.container = str(container)

IG_POLLS, IG_POLL_S = 30, 5      # how often and how far apart a new container is asked before the run lets it be (at most 150 s of a 15-minute tick)

def _digest(path):
    with open(path, "rb") as f: return hashlib.sha1(f.read()).hexdigest()[:10]

def ig_container(cid):
    """Instagram's status_code of a container (FINISHED, IN_PROGRESS, PUBLISHED, ERROR, EXPIRED); "" = no answer. Never raises."""
    if FAKE: return str(_fake_get("igcontainer", cid).get("status") or "")
    try: return str(requests.get(gv() + str(cid), headers=MH(), params={"fields": "status_code"}, timeout=30).json().get("status_code") or "")
    except Exception: return ""

def ig_make(params, path):
    """An Instagram container of `params` with the file's bytes in it (the resumable upload ig_reel uses), once Instagram has worked through it.
    Nothing is published here. Processing = not through yet. Everything else raises, in Instagram's own words."""
    from whatifs import meta_keys as MK
    if FAKE:
        if _fault("instagram", "make_fail"): raise RuntimeError("IG container: offline fault")
        if params.get("trial_params") and _fault("instagram", "refuse_trial"):
            raise RuntimeError("IG container: {'error': {'message': 'Trial reels are not available for this account', 'code': 10}} (offline stand-in)")
        cid = "FAKEC_" + _digest(path); slow = _fault("instagram", "processing")
        _fake_put("igcontainer", cid, status="IN_PROGRESS" if slow else "FINISHED", sent=params, file=os.path.basename(str(path)))
        if slow: raise Processing(cid)
        return cid
    ig = S("IG_USER_ID")
    if not ig: raise RuntimeError("IG_USER_ID missing")
    c = requests.post(gv() + f"{ig}/media", headers=MH(), data=dict(params, upload_type="resumable"), timeout=60).json()
    MK.check_reply(c)
    if "id" not in c: raise RuntimeError(f"IG container: {c}")
    cid = c["id"]
    _rupload(c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{graph_version()}/{cid}", path)
    for _ in range(IG_POLLS):
        said = ig_container(cid)
        if said == "FINISHED": return cid
        if said in ("ERROR", "EXPIRED"): raise RuntimeError(f"IG processing ({said})")
        time.sleep(IG_POLL_S)
    raise Processing(cid)

def ig_publish(cid):
    """media_publish of a container that is on record. Returns the post's id; Unsure = Instagram did not say that it is out: asked later, never sent again."""
    if FAKE:
        mid = "FAKE_IGP_" + str(cid).rsplit("_", 1)[-1]
        if _fault("instagram", "publish_refused"): raise Unsure("Instagram has not said the post is out: {'error': {'message': 'offline refusal'}}")
        _fake_put("igpost", mid, sent=_fake_get("igcontainer", cid).get("sent")); _fake_put("igcontainer", cid, status="PUBLISHED")
        if _fault("instagram", "publish_lost"): raise Unsure("Instagram did not answer the publishing (offline fault)")
        return mid
    try: p = requests.post(gv() + f"{S('IG_USER_ID')}/media_publish", headers=MH(), data={"creation_id": cid}, timeout=60).json()
    except Exception as e: raise Unsure(f"Instagram did not answer the publishing ({type(e).__name__})")
    if p.get("id"): return str(p["id"])
    if ig_container(cid) == "PUBLISHED": return f"container {cid}"
    raise Unsure(f"Instagram has not said the post is out: {scrub(p)[:200]}")

def fb_story(path, ai, before):
    """A story on the Facebook Page: POST /{page}/video_stories upload_phase=start, the bytes to its upload_url, then upload_phase=finish. before(box)
    puts the video on record right before the call that publishes it (a raise there publishes nothing). Unsure = sent, and not said to be out."""
    if FAKE:
        if _fault("facebook", "make_fail"): raise RuntimeError("FB story start: offline fault")
        vid = "FAKE_FBS_" + _digest(path)
        before({"container": vid, "at": iso(now_utc())})
        _fake_put("fbstory", vid, sent={"upload_phase": "finish", "video_id": vid, **({"is_ai_generated": "true"} if ai else {})}, published=True, file=os.path.basename(str(path)))
        if _fault("facebook", "publish_lost"): raise Unsure("Facebook did not answer the publishing (offline fault)")
        return vid
    from whatifs import meta_keys as MK
    page = S("FB_PAGE_ID")
    s = requests.post(gv() + f"{page}/video_stories", headers=MH(), data={"upload_phase": "start"}, timeout=60).json()
    MK.check_reply(s)
    vid, up = s.get("video_id"), s.get("upload_url")
    if not vid or not up: raise RuntimeError(f"FB story start: {s}")
    _rupload(up, path)
    before({"container": str(vid), "at": iso(now_utc())})
    try: f = requests.post(gv() + f"{page}/video_stories", headers=MH(), data={"upload_phase": "finish", "video_id": vid, **({"is_ai_generated": "true"} if ai else {})}, timeout=60).json()
    except Exception as e: f = {"lost": type(e).__name__}
    if f.get("success"): return str(f.get("post_id") or vid)
    if fb_story_out(vid): return str(vid)
    raise Unsure(f"Facebook has not said the story is out: {scrub(f)[:200]}")

def fb_story_out(vid):
    """True only when Facebook itself shows the story of this video as published (the Page's stories, else the video's status). Never raises."""
    if FAKE: return bool(_fake_get("fbstory", vid).get("published"))
    try:
        got = requests.get(gv() + f"{S('FB_PAGE_ID')}/stories", headers=MH(), params={"fields": "media_id,status", "limit": 50}, timeout=30).json().get("data") or []
        if any(str(x.get("media_id")) == str(vid) for x in got): return True
        st = requests.get(gv() + str(vid), headers=MH(), params={"fields": "status"}, timeout=30).json().get("status") or {}
        return (st.get("publishing_phase") or {}).get("publish_status") == "published"
    except Exception: return False

# ---------------- email (Gmail API, from your own account) ----------------
def email(subject, html, kind="essential"):
    """kind='essential' always goes out; kind='info' only when EMAIL_LEVEL = all."""
    if kind == "info" and S("EMAIL_LEVEL").strip().lower() not in ("all", "full", "everything"):
        log(f"EMAIL skipped (EMAIL_LEVEL minimal): {subject}"); return False
    to = S("OPERATOR_EMAIL")
    if FAKE or not to:
        log(f"EMAIL (not sent): {subject}"); return False
    m = email_mime(to, subject, html)
    r = requests.post("https://gmail.googleapis.com/gmail/v1/users/me/messages/send", headers=gmain_headers() if env("G_REFRESH_YT") else gheaders(),
                      json={"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}, timeout=60)
    if r.status_code >= 400: log(f"email failed {r.status_code}: {r.text[:200]}", "WARN"); return False
    return True

def email_mime(to, subject, html):
    """Dashboard redesign (BRIEF, E-mails): every mail in ONE template. The inbox subject says what happened and whether he must act (the state word
    after the old "[Reality Engine] " prefix); the body is `email_html`. WHEN and WHETHER a mail goes is unchanged: only its look and words."""
    state = mail_state(subject, html); head = _mail_head(subject, html)
    word = "" if head.upper().startswith(("URGENT", "NEEDS YOU:")) else MAIL_STATES[state][2]
    m = MIMEMultipart("alternative"); m["To"] = to; m["Subject"] = "[Reality Engine] " + word + head
    m.attach(MIMEText(email_html(subject, html), "html")); return m


# ---------------- the one e-mail template (dashboard redesign) ----------------
# state: (bar colour, the word in the mail, the word in the inbox subject). Colours pass 4.5:1 for white text on the bar's button.
MAIL_STATES = {"act": ("#B3261E", "Act now", "Act now: "), "ask": ("#8A5300", "Needs you", "Needs you: "),
               "info": ("#1C5BD0", "No action needed", "No action needed: ")}
_MAIL_ACT = re.compile(r"^URGENT\b|\b(failed|could not|stuck|stopped|budget reached|runs out|nearly used|held for machine time|more machine time)\b", re.I)
_MAIL_ASK = re.compile(r"\b(need(s)? you|needs a look|pick|approve|review|reminder|top.?up|recharge|waiting for your|ready to merge|pin this|fix|send the)\b", re.I)
_ACT_LINK = re.compile(r"/issues/new\?title=ACT", re.I)
_TRACE = re.compile(r"Traceback \(most recent call last\):.*?(?=<|$)|\b[A-Za-z_]+(Error|Exception): ", re.S)
_ISO_UTC = re.compile(r"\b(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d)(?::\d\d)?(?:Z| UTC)")
_NUM = re.compile(r"<b data-n=['\"]([^'\"]{1,40})['\"]>(.*?)</b>", re.S)
_ANSWERS = re.compile(r"<p data-answers=['\"]1['\"]>(.*?)</p>", re.S)
_HREF = re.compile(r"<a\s[^>]*href=['\"](https://[^'\"]+)['\"][^>]*>(.*?)</a>", re.S)
_BTN_SLOT = "<p data-buttons='1'></p>"                 # where a sender placed its buttons (the top-up mail: right under the list)
_HEAD = re.compile(r"<p data-head=['\"]1['\"]>(.*?)</p>", re.S)
_HREF_B = re.compile(r"<a\s[^>]*?data-b=['\"]1['\"][^>]*?href=['\"](https://[^'\"]+)['\"][^>]*>(.*?)</a>", re.S)

def _mail_head(subject, html=""):
    """The headline: the fact its sender wrote in a `<p data-head="1">` (with its date: "fal runs out in about 9 days - recharge by 15 Dec"), else
    the subject without a doubled channel word (the inbox prefix carries it)."""
    m = _HEAD.search(str(html))
    if m and re.sub(r"<[^>]+>", "", m.group(1)).strip(): return re.sub(r"<[^>]+>", "", m.group(1)).strip()
    return re.sub(r"^Reality Engine:?\s+", "", str(subject)).strip() or "A message from your pipeline"

def mail_state(subject, html):
    """act = something stopped or is urgent; ask = he is asked to tap, pick or recharge (an answer link in the mail always asks); info = nothing to do."""
    s = str(subject)
    if s.startswith("Needs you: "): return "ask"      # notify.mail_subject: a brief that names the card that waits for him
    if _MAIL_ACT.search(s): return "act"
    if _ACT_LINK.search(str(html)) or _MAIL_ASK.search(s): return "ask"
    return "info"

def _ist_words(m):
    """A UTC stamp left in a mail's words, in his time as every card writes it (JOIN3 P3, his item 638: "Sun 6 Dec, 3:30 pm", no zone)."""
    said = _his_time(f"{m.group(1)}T{m.group(2)}:00Z")
    return said if said != f"{m.group(1)}T{m.group(2)}:00Z" else m.group(0)

def _mail_clean(html):
    """No log shapes reach him: a Python traceback or an exception's class name is cut, a UTC stamp becomes India time in words, no script or style block."""
    h = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", str(html), flags=re.S | re.I)
    return _ISO_UTC.sub(_ist_words, _TRACE.sub("", h))

def email_html(subject, html):
    """One template for every mail: a coloured state bar, the headline, the words, at most three key numbers (each a `<b data-n="label">value</b>` in
    the body), ONE button (the first answer of a card, or the mail's only link), a footer line. Tables and inline CSS only; no script; no new address."""
    from html import escape
    state = mail_state(subject, html); bar, word, _ = MAIL_STATES[state]; body = _HEAD.sub("", _mail_clean(html), count=1)
    nums = _NUM.findall(body)[:3]
    btn, rest, more_b, inplace = None, body, [], False
    am = _ANSWERS.search(body)
    if am:
        links = _HREF.findall(am.group(1))
        if links:
            btn = links[0]
            more = " &middot; ".join(f"<a href='{u}' style='color:{bar}'>{t}</a>" for u, t in links[1:])
            rest = body[:am.start()] + (f"<p style='margin:8px 0 0;font-size:14px;color:#525D6B'>Other answers: {more}</p>" if more else "") + body[am.end():]
    else:
        marked = _HREF_B.findall(body); links = _HREF.findall(body)
        if marked:                                     # the links its sender marked as buttons, each its own (the desk's P1b order: one per service to recharge)
            btn, more_b = marked[0], marked[1:]; rest = re.sub(r"<p data-buttons=['\"]1['\"]>\s*</p>", _BTN_SLOT, re.sub(r"<p>\s*</p>", "", _HREF_B.sub("", body))); inplace = _BTN_SLOT in rest
        elif len(links) == 1: btn = links[0]; rest = _HREF.sub(lambda m: m.group(2), body, count=1)
    from whatifs.core import channel_name
    name = escape(channel_name())
    cell = "font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#0F1720"
    tiles = "".join(f"<td style='{cell};padding:12px;background:#F1F4F8;border-radius:8px;width:33%' valign='top'><div style='font-size:12px;color:#525D6B'>{escape(l)}</div>"
                    f"<div style='font-size:22px;font-weight:700;margin-top:4px'>{v}</div></td>" for l, v in nums)
    tiles = f"<table role='presentation' width='100%' cellspacing='8' cellpadding='0' style='margin:0 -8px 8px'><tr>{tiles}</tr></table>" if tiles else ""
    def one(b, filled):                                # the first (the most urgent) filled, every other outlined
        bg, fg = (bar, "#FFFFFF") if filled else ("#FFFFFF", bar)
        return (f"<td style='background:{bg};border:2px solid {bar};border-radius:8px'><a href='{b[0]}' style='display:inline-block;padding:12px 20px;"
                f"font:600 16px -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:{fg};text-decoration:none'>{b[1]}</a></td>")
    button = (f"<table role='presentation' cellspacing='0' cellpadding='0' style='margin:20px 0 4px'><tr>{one(btn, True)}</tr></table>"
              + "".join(f"<table role='presentation' cellspacing='0' cellpadding='0' style='margin:8px 0 4px'><tr>{one(b, False)}</tr></table>" for b in more_b)) if btn else ""
    return (f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0' style='background:#EEF1F5'><tr><td align='center' style='padding:16px 8px'>"
            f"<table role='presentation' width='100%' cellspacing='0' cellpadding='0' style='max-width:560px;background:#FFFFFF;border-radius:12px'>"
            f"<tr><td style='background:{bar};height:8px;border-radius:12px 12px 0 0;font-size:0;line-height:0'>&nbsp;</td></tr>"
            f"<tr><td style='{cell};padding:20px 24px 24px'>"
            f"<div style='font-size:13px;color:#525D6B'>{name} &middot; <b style='color:{bar}'>{word}</b></div>"
            f"<h1 style='font-size:22px;line-height:1.3;margin:8px 0 12px'>{escape(_mail_head(subject, html))}</h1>"
            f"{tiles}<div style='font-size:16px;line-height:1.5'>{rest.replace(_BTN_SLOT, button) if inplace else rest}</div>{'' if inplace else button}</td></tr>"
            f"<tr><td style='{cell};padding:12px 24px 20px;border-top:1px solid #D8DEE6;font-size:12px;color:#525D6B'>"
            f"Sent by your pipeline from your own Gmail account.</td></tr></table></td></tr></table>")



def _his_time(t):
    """JOIN3 P3 (his item 638): a clock time in his time, never a UTC clock (notify.his_time; imported here, notify imports this module)."""
    from whatifs.notify import his_time
    return his_time(t)

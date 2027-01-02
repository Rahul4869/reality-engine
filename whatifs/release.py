"""The release sheet (Publishing, D9): every setting of every platform as data - who sets it, what it must be, how it is proven - one master file sent natively to YouTube Shorts, Instagram Reels and Facebook Reels, and a receipt for every row read back from the platform. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, time, uuid
from whatifs import meta_keys as MK, reachhelps as REACH
from whatifs.core import S, log, store, iso, now_utc, channel_name, parse_iso, FAKE, WORK, SMALL, scrub, channel_text, WAIT_D, whole_words, env, set_setting

TAB = "Release_Sheet"
PLATFORMS = ("youtube", "instagram", "facebook")
NAMES = {"youtube": "YouTube Shorts", "instagram": "Instagram Reels", "facebook": "Facebook Reels"}
# A receipt: what happened to ONE row of the sheet on ONE platform.
KEPT, FIXED, SENT, SKIPPED, OFF = "KEPT", "FIXED", "SENT", "SKIPPED", "OFF"      # the platform shows the value / it drifted and code repaired it / sent, and the platform shows nothing back / not applicable / switched off
WAITING = "WAITING"                                                                # it cannot be set yet (a Short's thumbnail before YouTube has processed the video)
DRIFT, REFUSED = "DRIFT", "REFUSED"                                                # the platform shows another value / the platform refused the call
GOOD, BAD = (KEPT, FIXED, SENT, SKIPPED, OFF), (DRIFT, REFUSED)
# A platform's record (tab Release_Sheet, column state):
QUEUED = "QUEUED"                                                                  # handed to Publishing, nothing sent yet (uploads are not open, or the job died before the upload)
OPEN, RETRY = "OPEN", "RETRY"                                                      # up, a row still waits / the upload failed and is tried again
DONE, FLAWED, FAILED = "DONE", "FLAWED", "FAILED"                                  # every row good / up, a row is bad / never went up
FINAL = (DONE, FLAWED, FAILED, SKIPPED, OFF)
SENDING = "SENDING"                                                                # ONE run is sending it now: its time and that run's mark stand in `note` (_stamp); every other run leaves the Short alone (_busy)
SENDING_H, JOB_H = 6, 6                 # hours a SENDING record is left alone (ONEPOST: never less than the longest job, 350 minutes); older = its run died: the upload is looked for on the platform first (_look_for, _ask_reel), only then sent again
CLAIM_WAIT_S, CLAIM_LATE_S = 12, 8      # _claim: seconds between a run's mark and its reading back / the most its own reading and writing may take (always less than the wait)
PRIVATE_LINE = "a private copy of this Short on Drive could not be cleared up: which one is in the Sheet's Run_Log"      # MEND 4: Actions' log is public, a Drive id is not for it
FULL_W = 1080                           # 23 Dec 2026: a film goes to YouTube at its full 1080 x 1920; a smaller copy is shown in SD, and a file that is up cannot be changed
YT_SHORT_MAX_S = 180                    # YouTube files an upright or square upload of at most three minutes as a Short (Help 15424877; no API field says so)
PROMISE_FRAME_MS = 1000                 # the frame Instagram takes as the cover when no cover image could be handed over: the promise picture with its words
POLL_S = 15                             # how often the upload job asks YouTube whether processing has finished
_RAISED = {}                            # v12 F302e (RULING_U3J J1): vid -> the scrubbed words (80 chars) of the last model call that RAISED in this process; the tab has no column for them
PAID_MAX = 2                            # v12 F302: the paid translation calls one Short may cost in its whole life (an answer that may not be sent, or a call YouTube could not take, counts as one)
REFUSED_STOP = 2                        # v12 F302: when YouTube refused the newest two translations, none is paid for until SHORT_LOCALIZE_RETRY_DAYS have passed (BREAKOUT 747: a channel without the advanced features)

# THE SHEET. who: 'code' = set by code at every upload and judged by check release_sheet; 'hand' = only the owner's hand in the platform's own app can
# set it, per video; 'once' = a channel switch he sets once; 'later' = a batch that is not built yet. proof: 'read' = a field of the platform's own
# answer; 'sent' = the platform accepted the call and shows nothing back; 'file' = proven on our own file before it is sent.
SHEET = (
    ("youtube", "file", "code", "file", "the master file, byte for byte - never a file fetched back from another platform"),
    ("youtube", "short", "code", "file", "upright and at most 180 seconds, so YouTube files it as a Short"),
    ("youtube", "size", "code", "read", "1080 x 1920: the size of the file YouTube itself holds, read back once it has processed the video"),
    ("youtube", "title", "code", "read", "the Short's own title"),
    ("youtube", "description", "code", "read", "the hook, how it was made, at most 3 hashtags; no ask, no courtroom word, no link"),
    ("youtube", "tags", "code", "read", "the topic's own tags (never the trial's)"),
    ("youtube", "category", "code", "read", "Science and Technology (YT_CATEGORY); a story: Entertainment (24)"),
    ("youtube", "language", "code", "read", "English, title and audio"),
    ("youtube", "kids", "code", "read", "not made for kids"),
    ("youtube", "ai", "code", "read", "the altered-content field, true to what the video is (AI_LABEL_DEFAULT)"),
    ("youtube", "paid", "code", "read", "paid placement declared: no - set by the upload (PAID_DECLARE_ON, YT_PAID_PLACEMENT), proven by the read-back"),
    ("youtube", "privacy", "code", "read", "public, set by us and read back: at once while HD_GATE_ON is off (the shipped value); with it on, private until YouTube shows it in HD (at most HD_SHORT_CAP_MIN minutes and the wait for the pipeline's next tick), then public"),      # v12 B-OWNER (PART 9, R22 (5), R22 (11): true of both states)
    ("youtube", "thumbnail", "code", "sent", "the Short's own cover, set only after YouTube has processed the video (SHORT_THUMB_ON)"),
    ("youtube", "playlist", "code", "sent", "the playlist of its Short format; a story: of its title's family"),
    ("youtube", "link", "hand", "", "the link from the Short to its long video (YouTube Studio; the one-minute release card, batch V3)"),
    ("youtube", "switches", "once", "", "phone verification (custom thumbnails need it), comments on, remixing on (the pilot sitting, batch V3)"),
    ("youtube", "captions", "code", "sent", "our own caption file: the script's words at the voice's seconds"),
    ("youtube", "translations", "code", "read", "the title and description in the first SHORT_LOCALIZE_MAX languages of LOCALIZE_LANGS (SHORT_LOCALIZE_ON; one paid model call per Short, at most two)"),
    ("instagram", "file", "code", "file", "the master file, byte for byte"),
    ("instagram", "fit", "code", "file", "3 seconds to 15 minutes, 23 to 60 frames a second, at most 1,920 pixels wide"),
    ("instagram", "reel", "code", "read", "a Reel (media_product_type REELS)"),
    ("instagram", "caption", "code", "read", "the hook first, at most 5 hashtags; no ask, no courtroom word, no link"),
    ("instagram", "ai", "code", "read", "Meta's AI label (META_AI_LABEL_ON)"),
    ("instagram", "cover", "code", "read", "the Short's own cover, else its promise frame (SHORT_THUMB_ON)"),
    ("instagram", "audio", "code", "sent", "the audio named after the series (IG_AUDIO_NAME); a story: after its question"),
    ("instagram", "trial", "code", "sent", "a Trial Reel: non-followers first, shared with everybody when it performs (IG_TRIAL_REELS_ON)"),
    ("facebook", "file", "code", "file", "the master file, byte for byte"),
    ("facebook", "fit", "code", "file", "upright, at least 540 x 960, 24 to 60 frames a second; 3 to 90 seconds goes as a Reel, longer as a page video"),
    ("facebook", "description", "code", "read", "the title, the hook, at most 3 hashtags; no ask, no courtroom word, no link"),
    ("facebook", "ai", "code", "sent", "Meta's AI label (META_AI_LABEL_ON)"),
    ("facebook", "published", "code", "read", "published, not a draft"),
    ("facebook", "cover", "code", "sent", "the Short's own cover, else a frame Facebook picks (SHORT_THUMB_ON)"),
)

def on(): return S("RELEASE_SHEET_ON", bool)

def rows_of(platform, who="code"): return [r[1] for r in SHEET if r[0] == platform and r[2] == who]

def not_ours():
    """The rows the machine cannot set: {'hand': n, 'once': n, 'later': n} - never counted as set, by anybody."""
    out = {}
    for r in SHEET:
        if r[2] != "code": out[r[2]] = out.get(r[2], 0) + 1
    return out

# ------------------------------------------------------------------ the file: its hash, its shape, where it fits
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def probe(path):
    """{w, h, sec, fps} of a video file, measured on the file itself."""
    import cv2
    cap = cv2.VideoCapture(path); fps = float(cap.get(cv2.CAP_PROP_FPS) or 0); n = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0); cap.release()
    return {"w": w, "h": h, "sec": round(n / fps, 2) if fps > 0 else 0.0, "fps": round(fps, 2)}

FB_VIDEO_MAX_S = 14400      # K65: the longest page video taken (240 minutes, Meta's Page Videos reference: a CONFIRM fact in PLATFORM_FACTS); a Reel stays 3 to 90 s
def fit(platform, p, small=None):
    """Why this file can NOT go to `platform` as a short video ([] = it fits). Pure: the platforms' own published limits (YouTube Help 15424877;
    Instagram's media reference; Facebook's Reels publishing guide - 12 Nov 2026). small = the rehearsal's third-size render (its pixels count three
    times, so the offline pipeline meets the same limits as a full-size file)."""
    k = 3 if (SMALL if small is None else small) else 1
    w, h, sec, fps = int(p.get("w") or 0) * k, int(p.get("h") or 0) * k, float(p.get("sec") or 0), float(p.get("fps") or 0)
    if w <= 0 or h <= 0 or sec <= 0: return ["the file could not be measured"]
    out = []
    if platform == "youtube":
        if h < w: out.append(f"{w} x {h} is wider than it is tall: YouTube would file it as a long video, not a Short")
        if min(w, h) < FULL_W: out.append(f"{w} x {h} is a small copy: YouTube gets the full {FULL_W} x 1920")
        if sec > YT_SHORT_MAX_S: out.append(f"{sec:.0f} s is over the {YT_SHORT_MAX_S} s of a Short")
    elif platform == "instagram":
        if not 3 <= sec <= 900: out.append(f"{sec:.0f} s is outside Instagram's 3 s to 15 min")
        if not 23 <= fps <= 60: out.append(f"{fps:g} frames a second is outside Instagram's 23 to 60")
        if w > 1920: out.append(f"{w} pixels wide is over Instagram's 1,920")
    elif platform == "facebook":
        if not 3 <= sec <= FB_VIDEO_MAX_S: out.append(f"{sec:.0f} s is outside the 3 s to {FB_VIDEO_MAX_S // 60} min Facebook takes (3 to 90 s as a Reel, longer as a page video)")
        if h <= w: out.append(f"{w} x {h} is not upright")
        if w < 540 or h < 960: out.append(f"{w} x {h} is under Facebook's 540 x 960")
        if not 24 <= fps <= 60: out.append(f"{fps:g} frames a second is outside Facebook's 24 to 60")
    else: out.append(f"unknown platform '{platform}'")
    return out

# ------------------------------------------------------------------ the words next to a Short, per platform (code, from its own record)
HOW = "Made with AI tools from an original script: the pictures, the motion and the voice."
PROMISE = "One law of nature is different today, and it happens to you."
LIMITS = {"youtube": 5, "instagram": 5, "facebook": 3}          # hashtags a platform's text may carry; we write at most three (yt_hashtags)
TOPIC_STOP = set("a an the and or but so to of in on at by for with from into onto over under about after before if what when where who why how would could "
                 "should will can may might must do does did is are was were be been being it its this that these those there then than you your yours "
                 "we our they their he she his her one all every just only very much more most day days first last next time ever never happen happens "
                 "happened suddenly".split())      # UPDATE2 G8: words that name no topic

def topic_words(row, n=2):
    """UPDATE2 G8: up to n words that name the Short's topic, by code from its own record - its "subject" if kept, else its premise, else its title:
    a word capitalised inside the text first, in its order (the Moon, Mars), then the longest; never a word of TOPIC_STOP. Lower case, letters only."""
    src = str(row.get("subject") or "").strip() or str(row.get("premise") or "").strip() or str(row.get("title") or "")
    ws = re.findall(r"[A-Za-z][A-Za-z']*", src); out = []
    mixed = any(w[0].islower() for w in ws)                    # a text in sentence case: a capital inside it names a thing (the Moon)
    rank = sorted(range(len(ws)), key=lambda i: (0, i, 0) if (mixed and i > 0 and ws[i][0].isupper()) else (1, -len(ws[i]), i))      # named things in order, then the longest
    for i in rank:
        w = ws[i].lower().replace("'", "")
        if len(w) >= 3 and w not in TOPIC_STOP and w not in out: out.append(w)
        if len(out) >= n: break
    return out

def hashtags(n):
    seen = []
    for t in re.findall(r"#\w+", str(S("SHORT_HASHTAGS") or "")):
        if t.lower() not in [x.lower() for x in seen]: seen.append(t)
    return seen[:max(0, n)]

def _hook(row):
    """The first spoken sentence of the Short (what its record kept of the script)."""
    from whatifs.org import shortseat as SEAT
    first = next((l.strip() for l in str(row.get("script") or "").splitlines() if l.strip()), "")
    s = SEAT.sentences(first)
    return (s[0] if s else first).strip()

TAG_MAX = 30                     # publish.clean_meta cuts a longer tag: a phrase over it is left out, never cut

def _second(row):
    """UPDATE2 G8: one more sentence of the situation spoken to 'you' - the first sentence after the hook in the Short's script with 'you' or 'your'
    in it (code, from its own record; no model call); '' when there is none."""
    from whatifs.org import shortseat as SEAT
    ss = SEAT.sentences(" ".join(l.strip() for l in str(row.get("script") or "").splitlines() if l.strip()))
    return next((s.strip() for s in ss[1:] if re.search(r"\byou(r|rs|rself)?\b", s, re.I)), "")

def yt_hashtags(row):
    """At most three hashtags, all from the Short's own words (topic_words), none fixed (2 Jan 2027). An empty cell SHORT_HASHTAGS (his choice) = none."""
    return ["#" + w for w in topic_words(row, 3)] if hashtags(1) else []

def texts(row):
    """What stands next to a Short on each platform (_texts), without a line of order text (row L109, 25 Dec 2026)."""
    from whatifs import publish as PUB
    return {p: {k: PUB.unraw(v) if k in ("description", "caption") else v for k, v in x.items()} for p, x in _sent(row, _texts(row)).items()}

def _sent(row, tx):
    """2 Jan 2027: the Reel's caption carries the send line its paper holds (the row's turns send=), over the hashtags; Instagram and Facebook alone, never into a poll's question; no line, nothing added."""
    m = re.search(r"(?:^|;)send=([^;]+)", str(row.get("turns") or ""))
    if not m: return tx
    def add(text):
        ls = str(text).split("\n"); k = len(ls) - (1 if ls[-1].startswith("#") else 0); return "\n".join(ls[:k] + [m[1] + "."] + ls[k:])
    out = dict(tx)
    if not tx["instagram"].get("poll"): out["instagram"] = dict(tx["instagram"], caption=add(tx["instagram"]["caption"]))
    out["facebook"] = dict(tx["facebook"], description=add(tx["facebook"]["description"]))
    return out

def _texts(row):
    """What stands next to a Short on each platform, built by code from the Short's own record (title, script) - never one text for all three:
    {'youtube': {title, description, tags}, 'instagram': {caption}, 'facebook': {description}}. YouTube: the title is the title, the description
    opens on the hook. Instagram: the caption opens on the hook (its first line is what shows before 'more'); no link (a caption cannot carry one).
    Facebook: title, then hook. No ask anywhere: a Short asks for nothing. UPDATE2 G8: YouTube's description opens on the hook and, on a line
    of its own, one more sentence of the situation spoken to 'you' (_second), then its lines, then at most three hashtags (yt_hashtags). Its
    tags are its own topic words."""
    title = " ".join(str(row.get("title") or "").split()); hook = _hook(row) or title
    def tags(p): return " ".join(yt_hashtags(row)[:LIMITS[p]])
    two = _second(row) if _hook(row) else ""
    from whatifs import seo as SEO
    if SEO.is_story(row): return SEO.with_poll(row, SEO.texts(row, title, hook, two))      # X_SEO items 1, 2: a story's own words; a science Short's stay below
    return {"youtube": {"title": whole_words(title, 100), "description": "\n".join(x for x in (hook, two or None, "", PROMISE, HOW, " ".join(yt_hashtags(row))) if x is not None).strip(),
                        "tags": topic_words(row, 3)},
            "instagram": {"caption": "\n".join(x for x in (hook, "", title, HOW, tags("instagram")) if x is not None).strip()},
            "facebook": {"description": "\n".join(x for x in (title, hook, HOW, tags("facebook")) if x is not None).strip()}}

FULL_LINE = re.compile("^Full story: " + re.escape("https://youtu.be/") + r"[\w-]{6,15}$|^Full film on (?:@[\w.\-]{3,30}|this channel): (?!.*(?:://|www\.)).{2,120}$", re.M)      # 1 Jan 2027: by its name on YouTube (seo.named_line), its address only in older texts
FB_FILM_LINE = re.compile(r"^Full film: https://\S+$", re.M)      # K65: the one line of ours that leads a scene's Facebook text to the whole film on our own page (seo.film_line)
IG_LINE = re.compile(r"^Whole story on YouTube, search: .+$", re.M)      # 28 Dec 2026: the one line of ours that names a scene's long film on Instagram (seo.texts, scenecut.ig_search_line)
def text_issues(platform, text):
    """What is recognisably wrong with a text next to a Short ([] = nothing): an ask (the Short's own rule), a courtroom word (a Short is never a
    trial), a link, more hashtags than the platform's row allows. Only what code can RECOGNISE is named."""
    from whatifs import formats as FMT
    from whatifs.org import shortseat as SEAT
    t = FULL_LINE.sub("", str(text or ""), count=1); out = []      # 27 Dec 2026: the one line of ours that leads a scene to its long film (seo.texts) is meant
    if platform == "facebook": t = FB_FILM_LINE.sub("", t, count=1)
    found = IG_LINE.search(t)
    if found and "://" not in found.group(0) and "www." not in found.group(0).lower(): t = t[:found.start()] + t[found.end():]      # 28 Dec 2026: the one search line, as FULL_LINE; a line carrying a link is not it, and a second one stays found
    m = SEAT.ASK_RX.search(t)
    if m: out.append(f"an ask ('{m.group(0)}')")
    c = FMT._TRIAL_RX.search(t)
    if c: out.append(f"a courtroom word ('{c.group(0).strip()}')")
    if re.search(r"https?://|\bwww\.", t, re.I): out.append("a link")
    n = len(re.findall(r"#\w+", t))
    if n > LIMITS.get(platform, 3): out.append(f"{n} hashtags (at most {LIMITS.get(platform, 3)})")
    from whatifs import publish as PUB
    if PUB.raw(t): out.append(f"order text ('{PUB.raw(t)[:20]}')")
    return out

def _same(a, b): return " ".join(str(a or "").split()) == " ".join(str(b or "").split())

# ------------------------------------------------------------------ the receipts (pure): what was wanted against what the platform answered
def drawn(row):
    """Is this row of Specials a film in our stylised 3D look: a story, or the long film of a story set (row L52), or a long film or a compilation of long films whose pictures are drawn (cell ART_STYLE, anything but photoreal: 25 Dec 2026)? The older Shorts look real."""
    from whatifs import storyshort as STY
    kind = str((row or {}).get("kind") or ""); return STY.told(row) or kind in ("set", "setfilm") or kind in ("long", "compilation", "casefiles") and str(S("ART_STYLE")).strip().lower() != "photoreal"

def ai_answer(row):
    """What we answer when YouTube asks whether a film is altered or synthetic. It asks for a yes only where a viewer could take it for REAL (Help 14328491): a drawn film of ours says no; every other film says what the cell says."""
    return not drawn(row) and S("AI_LABEL_DEFAULT", bool)

def drawn_id(film_id):
    r = next((r for r in store().rows("Specials") if str(r.get("id") or "") == str(film_id)), None)
    return drawn(r or ({"kind": "long"} if any(str(e.get("episode_id") or "") == str(film_id) for e in store().rows("Episodes")) else None))      # a long film stands in tab Episodes alone (row L82, 25 Dec 2026)

def want_youtube(tx, ai=None):
    from whatifs import publish as PUB
    b = PUB.yt_body(tx["youtube"]["title"], tx["youtube"]["description"], tx["youtube"]["tags"], ai_label=S("AI_LABEL_DEFAULT", bool) if ai is None else ai, category=tx["youtube"].get("category"))
    sn, stt = b["snippet"], b["status"]
    return b, {"title": sn["title"], "description": sn["description"], "tags": sn["tags"], "category": sn["categoryId"], "language": sn["defaultLanguage"],
               "kids": False, "ai": stt["containsSyntheticMedia"], "privacy": stt["privacyStatus"],
               **({"paid": b["paidProductPlacementDetails"]["hasPaidProductPlacement"]} if "paidProductPlacementDetails" in b else {})}      # v12 DRIFT S7

def compare(platform, want, got):
    """Receipts for the rows a platform's own answer can prove: {row: [state, detail]}. KEPT = the platform shows what was wanted; DRIFT = it shows
    something else; SENT = the platform's answer does not carry the field at all (it was sent; nothing more can be said). A text that carries what a
    Short must never carry (an ask, a courtroom word, a link, too many hashtags) is DRIFT even when the platform kept it word for word."""
    out = {}
    for row, w in want.items():
        g = got.get(row)
        if row in ("title", "description", "caption"):
            bad = text_issues(platform, w)
            if bad: out[row] = [DRIFT, "the text carries " + ", ".join(bad)]
            elif g is None: out[row] = [SENT, "the platform's answer does not show the text"]
            else: out[row] = [KEPT, f"{len(str(g))} characters, as sent"] if _same(g, w) else [DRIFT, f"the platform shows '{str(g)[:60]}', sent '{str(w)[:60]}'"]
        elif row == "tags":
            a, b = sorted(str(x).lower() for x in (g or [])), sorted(str(x).lower() for x in w)
            out[row] = [KEPT, ", ".join(w)] if a == b else ([SENT, "the platform's answer does not show the tags"] if g is None else [DRIFT, f"the platform shows {a}, sent {b}"])
        elif row == "language":
            ok = got.get("language") == w and got.get("audio_language") in (w, None)
            out[row] = [KEPT, str(w)] if ok else [DRIFT, f"title language {got.get('language')}, audio language {got.get('audio_language')}, sent {w}"]
        elif g is None: out[row] = [SENT, "the platform's answer does not show this field"]
        elif row == "ai" and g and not w: out[row] = [KEPT, "we answered no; YouTube shows a label of its own"]
        else: out[row] = [KEPT, str(g)] if g == w else [DRIFT, f"the platform shows {g}, wanted {w}"]
    return out

def state_of(receipts):
    """The state of one platform's record from its receipts: OPEN while a row waits (job 124 (5): it is finished first, a bad row beside it never makes the record final), then FLAWED when a row is bad, else DONE.
    OPEN ends by itself: every waiting row has its last answer RELEASE_SETTLE_H hours after the film was made (late: the cover REFUSED, the size SKIPPED, the translations DRIFT). A refused translation is no flaw: the film is whole in English (24 Dec 2026)."""
    v = [r[0] for k, r in (receipts or {}).items() if not (k == "translations" and r[0] == REFUSED)]
    return OPEN if WAITING in v else FLAWED if any(x in BAD for x in v) else DONE

# ------------------------------------------------------------------ the record (tab Release_Sheet: one row per Short and platform)
def _js(v, d):
    try: return json.loads(v) if isinstance(v, str) and v.strip() else (v if isinstance(v, (dict, list)) else d)
    except ValueError: return d

def records(sid=None):
    return _recs(store().rows(TAB), sid)

SHUT_OUT = 2                    # so many finished films that YouTube does not take hold the next one back

def _unopened(now):
    """{id: since when} of the Shorts that are ready and only wait for YouTube to be proven open: approved by his silence (their card's time ran out: specials._ready_silence) or handed over before it was. None of them has a release record that says so."""
    from whatifs import launch as LA
    if LA.uploads_open(): return {}
    st = store(); said = {}
    for m in st.rows("Owner_Actions"):
        if m.get("kind") in ("special_ready", "special_review"): said[str(m.get("episode_id"))] = m.get("kind") == "special_ready" and m.get("status") == "DEFAULTED"
    return {str(r["id"]): parse_iso(r.get("made")) or parse_iso(r.get("ts")) for r in st.rows("Specials") if r.get("kind") == "short"
            and (r.get("status") == "AWAITING_APPROVAL" and said.get(str(r.get("id"))) or str(r.get("status") or "").startswith("UPLOAD_WAITING (uploads are not"))}

def _now_channel(t):
    """Job 67 part 9 (d): was a film made at `t` made for the channel we post on now (after cell JUDGE_FROM)? An empty cell or an hour nobody can read: no (it stays where it is)."""
    t0 = parse_iso(S("JUDGE_FROM")); return bool(t and t0 and t >= t0)

def _past(t0, y, now):
    """Job 67 part 9 (d): is a film made at `t0` past the window in which it is sent (y = its YouTube record)? One of the present channel that YouTube never had is sent however old it is;
    one of the time before, or one that is out on YouTube (no late Reel weeks after), is past it after LADDER_WINDOW_DAYS."""
    return (now - t0).days > max(1, S("LADDER_WINDOW_DAYS", int)) and not (_now_channel(t0) and not _out(y) and (y or {}).get("state") not in FINAL)

def _shut(now):
    """{id: since when} of the films of shut_out, or None when Release_Sheet could not be read (UNKNOWN)."""
    most = max(1, S("LADDER_WINDOW_DAYS", int)); ok = lambda t: t and 0 <= (now - t).days and ((now - t).days <= most or _now_channel(t))      # Job 67 part 9 (d): a film of the present channel waits however old it is
    try: rs = records()
    except Exception as e: log(f"release: Release_Sheet could not be read ({scrub(e)[:120]}): treated as unknown until the next tick", "WARN"); return None
    made = {r.get("id"): parse_iso(r.get("made")) for r in store().rows("Specials") if r.get("kind") == "short"}
    out = {str(r.get("id")): parse_iso(r.get("ts")) for r in rs if r.get("platform") == "youtube" and r.get("state") == RETRY and not r.get("native_id") and str(r.get("note") or "").startswith("waiting: ") and ok(made.get(r.get("id")) or parse_iso(r.get("ts")))}
    return {**{k: t for k, t in _unopened(now).items() if ok(t)}, **out}

def shut_out(now=None):
    """The finished films that wait for YouTube itself (a dead or a wrong key, its upload limit, a door not proven open), inside the window in which they are still sent: their ids. While SHUT_OUT of them wait nothing new is made (shorts2.cadence, storyrun.run)."""
    out = _shut(now or now_utc()); return [] if out is None else list(out)

def no_way_up(now=None):
    """Why no new film is started, "" = one may be."""
    out = _shut(now or now_utc())
    if out is None: return "the release records could not be read: no new film is made until the next tick reads them"
    n = len(out); return f"{n} finished Shorts wait because YouTube does not take them now: no new one is made until one of them is up" if n >= SHUT_OUT else ""

WAIT_KEY = "pipeline_stop|films_wait|"
ONE_KEY = "film_waits|"
WHY_CARDS = tuple("pipeline_stop|" + k for k in ("yt_signin", "wrong_channel", "channel_same", "channel_none", "channel_mute", "channel_unmarked"))      # an open one of these says already why no film goes up, and what to do

PHONE_WAIT_H = 24      # an upload that only waits (quota, the channel's limit) goes the way of his phone after a day
PHONE_BESIDE_H = 72    # K53: a long story film that YouTube was never asked to take stays on its own road; so long after its pass the card for his phone goes out beside it
def _hand_description(r):
    """The card's words for "Description": the link to a text file in Drive that holds the long film's public description, byte for byte as its upload would send it (a card holds 1,500 letters and reflows its lines); "" = it could not be made now."""
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF
    sid = str(r.get("id")); wd = os.path.join(WORK, sid); os.makedirs(wd, exist_ok=True)
    try:
        if r.get("format") in (CF.FORMAT, "hour") and "rec" not in SF._rows({"id": sid}) and not CF._handfile(sid): return "leave it empty."      # no record at all: no upload could word it either, and its card must still go
        desc = (CF.upload_words(r, wd) if r.get("format") in (CF.FORMAT, "hour") else SF.upload_words(r))[0]
        path = os.path.join(wd, f"description_{sid}.md")
        desc = PUB.clean_meta(r.get("title"), desc, [])[1]
        with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(desc)
        try:
            from whatifs import postpage as PP; PP.keep(sid, desc=desc)      # the page's "Copy the description"
        except Exception as x: log(f"release: the description of {sid} was not kept for the page: {scrub(x)[:120]}", "WARN", sid)
        return f"open this, copy all of it and paste it: https://drive.google.com/file/d/{PUB.drive_upload(path, os.path.basename(path))[0]}/view"
    except Exception as e: log(f"release: the description of the long film {sid} could not be made, its card waits for it: {scrub(e)[:160]}", "WARN", sid); return ""

def phone_chips(r):
    """What he has to choose in YouTube for a long film the pipeline could not upload (by_phone), in the order it asks: the one list behind its card and the page."""
    return ["Look in Studio first", "Not for kids", f"AI: {'yes' if ai_answer(r) else 'no'}", "Public", "Pin the first comment"]

def by_phone(now=None):
    """Row 39: what an upload by code could not put up goes the way of his phone (cell POST_BY_HAND_ON), as a story Short does: a long film (kind setfilm) and a scene Short (shown.scene_mark), passed by the judge. A scene Short
    becomes one whose file a person puts up: shorts2.hand_cards writes its card and posted_by_hand finds it. A long film gets its card here, and is found on the channel by its title. A long story film that
    YouTube has not refused (no yt_no on its send record) keeps its status: its card goes out after PHONE_BESIDE_H and it is still tried until he taps Done or it is up (comicfilm.send). Returns how many."""
    from whatifs import handback as HB, notify as NT, postpage as PP, publicdoor as DOOR, publish as PUB, shorts2 as SH, shown as SHOWN
    from whatifs.manage import paused
    if paused(): return 0
    from whatifs import comicfilm as CF
    if not HB.asked():      # nobody is asked any more: what a person put up before is still found, and no card goes out
        hands = CF.hand_records()
        for r in store().rows("Specials"):
            if r.get("kind") == "setfilm" and r.get("status") == SH.HAND_WAITS and not str(r.get("yt_id") or "").strip() and str(r.get("id") or "") not in hands: _phone_found(r)
        return 0
    now = now or now_utc(); n = 0; yt = None; hands = CF.hand_records(); meant = PUB.meant_wait()      # JOB K30 G2: a meant wait hands nothing over
    old = lambda t, h=PHONE_WAIT_H: bool(t) and (now - t).total_seconds() >= h * 3600
    for r in store().rows("Specials"):
        sid = str(r.get("id") or ""); s = str(r.get("status") or ""); long = r.get("kind") == "setfilm"; fid = str(r.get("file") or "")
        if not (long or r.get("kind") == "short" and SHOWN.scene_mark(r)[0]) or str(r.get("yt_id") or "").strip() or not fid.startswith("drive:") or s.startswith("HELD (his word"): continue
        if long:
            from whatifs import lastday as LD
            if until := LD.strike_until(now):      # JOB K22: he cannot put a film up during a strike either; a waiting one counts its wait from the strike's end
                if s == DOOR.NO_VERDICT and r.get("format") == CF.FORMAT: CF._try(sid, dict(CF._tried(sid), struck=iso(until)), now)
                continue
        if long and (sid in hands or HB.long_word() and s == DOOR.NO_VERDICT and r.get("format") in (CF.FORMAT, "hour")): continue      # JOB K16: the long films' own road (comicfilm.send, by_hand_tick)
        if long and CF.not_for_his_phone(r, now): continue      # held for the channel's mark, or private for good: no card asks him to publish it
        if long and s == SH.HAND_WAITS: _phone_found(r); continue
        if s == SH.HAND_WAITS or meant or long and (CF._tried(sid).get("noslot") or CF.meant_private(sid) or r.get("format") == "alone" or "left the channel" in s): continue      # JOB K30: waiting for a free hour is no refusal (G3); the card says "Public", so never for a film meant private (D: the one without Shorts too) or held on purpose (a joined film)
        own = False
        if long:
            since = CF.passed_since(sid) or parse_iso(next((x.get("ts") for x in reversed(DOOR._rows(sid, DOOR.VERDICT))), None)); struck = parse_iso(CF._tried(sid).get("struck")) if s == DOOR.NO_VERDICT else None      # JOB K22: its wait counts from the strike's end
            own = s == DOOR.NO_VERDICT and r.get("format") == CF.FORMAT and not CF._tried(sid).get("yt_no")      # K53: only late, never refused
            if not (old(max(since, struck) if since and struck else since, PHONE_BESIDE_H if own else PHONE_WAIT_H) if s == DOOR.NO_VERDICT else s.startswith("HELD")): continue      # NO_VERDICT: it only waits for its job
        else:
            if yt is None: yt = {str(x.get("id")): x for x in records() if x.get("platform") == "youtube"}
            rec = yt.get(sid) or {}
            if rec.get("native_id") or not (rec.get("state") == FAILED or rec.get("state") == RETRY and old(parse_iso(r.get("made")))): continue
        if DOOR.verdict(sid)[0] != "pass" or DOOR.his_refusal(sid) or DOOR.month_full("setfilm" if long else "short", sid, now): continue
        if long and _phone_found(r): continue
        if own and CF.phone_answered(sid): store().update("Specials", "id", sid, {"status": SH.HAND_WAITS}); continue      # K53: he tapped Done: it is his
        if own and CF.phone_card(sid): continue      # one card; the film stays on its road
        words = _hand_description(r) if long else ""
        if long and not words: continue      # no card without the real words: asked again at the next tick, the row as it was
        if not own: store().update("Specials", "id", sid, {"status": SH.HAND_WAITS})
        n += 1
        if not long: _save(sid, "youtube", now, state=SKIPPED, note="handed to a person: YouTube did not take it from the pipeline"); continue
        title = str(r.get("title") or sid); PUB.drive_rename(fid[6:], SH.file_name(title)); link = lambda f: f"https://drive.google.com/file/d/{f[6:]}/view"
        head = "A long film is not on YouTube yet." if own else "A long film did not reach YouTube by itself."      # notify.LONG_CARD: a card that begins so is shown whole on every screen
        more = [f"Description: {words}", *([f"Thumbnail: {link(str(r['cover']))}"] if str(r.get("cover") or "").startswith("drive:") else []), "First comment, then pin it:", SH._hand_comment(r)]
        card = PP.card(head, title, "", link(fid), phone_chips(r), more)
        NT.send("post_film", card, [("Done", "OK")], tier="now", episode=sid,
                default="it stays in your Drive; the pipeline goes on trying to send it itself" if own or long and r.get("format") == CF.FORMAT and CF._tried(sid).get("yt_no") else "it stays in your Drive; the pipeline sends it itself once YouTube takes a later film" if long and (t := CF._tried(sid)).get("yt_no") and not t.get("again") else "it stays in your Drive; the pipeline does not send it again", dedupe_key=f"special|{sid}")
    return n

def _phone_found(r):
    """Is the long film a person put up public on the channel under its title? Then its row says so and its card leaves."""
    from whatifs import notify as NT, publish as PUB
    try: vid = PUB.on_channel(str(r.get("title") or "")); vid = vid if vid and PUB.yt_status(vid) == "public" else ""
    except Exception as e: log(f"release: the channel was not asked for the long film {r.get('id')}: {scrub(e)[:100]}", "WARN"); return False
    if not vid: return False
    store().update("Specials", "id", r["id"], {"yt_id": vid, "status": "POSTED"}); NT.close_key(f"special|{r['id']}", "the film is on the channel")
    from whatifs import postpage as PP; PP.found(r["id"], vid)
    return True

def way_up_tell(now=None):
    """Every tick (24 Dec 2026): when no_way_up has held the new films back for a day he gets ONE card (of the kind "Production stopped"); it closes by itself once a film is up. One film alone that waits so long shuts nothing and is told
    with a line of its own (25 Dec 2026: 50 hours without a word). A card he has seen is not sent again for the same stop."""
    from whatifs import notify as NT
    now = now or now_utc()
    try: by_phone(now)
    except Exception as e: log(f"release: what YouTube did not take was not handed to him this tick: {scrub(e)[:160]}", "WARN")
    out = _shut(now)
    if out is None: return
    if not out: NT.close_key("pipeline_stop|channel_mute", "no finished film waits any more")
    for r in NT.open_rows():
        if (k := str(r.get("dedupe_key") or "")).startswith(ONE_KEY) and k[len(ONE_KEY):] not in out: NT.close_key(k, "the film waits no more")
    from whatifs import publish as PUB
    if PUB.meant_wait(): return      # JOB K30 G2: no channel is marked and nothing is uploaded: the wait is meant, no card
    if len(out) < SHUT_OUT:
        NT.close_key(WAIT_KEY, "YouTube takes the films again", prefix=True)
        for sid, t in out.items():
            if (now - t).total_seconds() < 24 * 3600 or any(r.get("dedupe_key") == ONE_KEY + sid for r in store().rows("Owner_Actions")) or any(str(r.get("dedupe_key") or "").startswith(WHY_CARDS) for r in NT.open_rows()): continue
            NT.send("slot_skipped", "A finished Short has waited for more than a day: YouTube does not take it now. It is sent again by itself, new Shorts are still made, and this line leaves by itself once it is up. Nothing for you to do.", episode=sid, dedupe_key=ONE_KEY + sid)
        return
    since = sorted(out.values())[SHUT_OUT - 1]; key = WAIT_KEY + iso(since)
    if (now - since).total_seconds() < 24 * 3600 or any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
    if any(str(r.get("dedupe_key") or "").startswith((WAIT_KEY, *WHY_CARDS)) for r in NT.open_rows()): return
    NT.send("pipeline_stop", f"{len(out)} finished Shorts have waited for more than a day: YouTube does not take them now. No new Short is made until one of them is up. They are sent again by themselves, and this card closes by itself once that worked. Nothing for you to do.",
            default="they are sent again by themselves", dedupe_key=key)

def _recs(rs, sid=None):
    out = []; seen = set()
    for r in rs:
        k = (r.get("id"), r.get("platform")) + ((r.get("kind"),) if r.get("kind") in ("film", "bait") else ())      # K65: a film's page video and its bait clip are two records of one film id on Facebook
        if k in seen or (sid is not None and r.get("id") != sid): continue      # two runs may each have appended a first row: the FIRST is the record, the one `_save` writes
        seen.add(k); r = dict(r); r["receipts"] = _js(r.get("receipts"), {}); out.append(r)
    return out

def _save(sid, platform, now, **kw):
    st = store(); kw = {k: (json.dumps(v, ensure_ascii=False, default=str) if isinstance(v, (dict, list)) else v) for k, v in kw.items()}
    if not st.update_where(TAB, dict({"id": sid, "platform": platform}, **({"kind": kw["kind"]} if kw.get("kind") in ("film", "bait") else {})), kw):
        st.append(TAB, [dict({"ts": iso(now), "id": sid, "platform": platform, "kind": "short", "native_id": "", "state": "", "sha": "", "sent": "{}", "got": "{}",
                              "receipts": "{}", "tries": 0, "checked": "", "note": ""}, **kw)])

# ------------------------------------------------------------------ the claim: ONE run sends a Short, never two at once (his Good in one job while a tick runs in another)
_STAMP_RX = re.compile(r"being sent since (\S+) by run (\S+)$")

def _stamp(mark): return f"being sent since {iso(now_utc())} by run {mark}"

def _stamped(r):
    """(time, mark) of a SENDING record; (None, "") when its note says neither."""
    m = _STAMP_RX.match(str((r or {}).get("note") or "").strip())
    return (parse_iso(m.group(1)), m.group(2)) if m else (None, "")

def _busy(recs, now=None):
    """Is a run sending one of these records right now (SENDING, its time under SENDING_H old)? `now` = the caller's, read when its job began: a record may be
    up to JOB_H younger than it (the longest job) - that is a run at work too."""
    t1 = now or now_utc(); ts = [_stamped(r)[0] for r in recs if r.get("state") == SENDING]
    return any(t and -JOB_H * 3600 < (t1 - t).total_seconds() < SENDING_H * 3600 for t in ts)

def _fresh(sid):
    """{platform: record} of a Short as the Sheet holds it NOW, never this run's kept copy of the tab (the tick keeps one up to a minute): `header` reads
    the whole tab from Google and `rows` serves that very reading. A read that fails raises: nothing is sent on a guess."""
    st = store(); st.header(TAB)
    return {r["platform"]: r for r in _recs(st.rows(TAB), sid)}

def _out(r): return bool(str((r or {}).get("native_id") or "").strip())

def _claim_wait():
    if not FAKE: time.sleep(CLAIM_WAIT_S)

def _ours(sid, platform, mark):
    r = _fresh(sid).get(platform) or {}; return r.get("state") == SENDING and _stamped(r)[1] == mark

def _claim(sid, digest, now):
    """(mark, records): this run alone may send what is not out yet - SENDING is on record, with this run's mark, BEFORE the first upload. mark "" = nothing
    is left to send; None = another run has it, so nothing is sent. Two runs can both read QUEUED before either writes: each writes its mark on the SAME
    record, waits CLAIM_WAIT_S and reads it back; the last mark written stands and only its run goes on. A run whose own reading and writing took longer
    than CLAIM_LATE_S may have written after the other had read back: it gives up. `records` = as they stood before the claim."""
    t0 = time.monotonic(); have = _fresh(sid)
    if _busy(have.values(), now): return None, have
    todo = [p for p in PLATFORMS if not _out(have.get(p)) and (have.get(p) or {}).get("state") not in FINAL]
    if not todo: return "", have
    mark = f"{os.environ.get('GITHUB_RUN_ID') or 'here'}-{uuid.uuid4().hex[:8]}"
    _save(sid, todo[0], now, state=SENDING, sha=digest, note=_stamp(mark)); late = time.monotonic() - t0 > CLAIM_LATE_S
    _claim_wait()
    if late or not _ours(sid, todo[0], mark): return None, have
    for p in todo[1:]: _save(sid, p, now, state=SENDING, sha=digest, note=_stamp(mark))      # the winner alone writes them: no second row of a platform
    return mark, have

def _left_alone(sid, row):
    log(f"Short {sid} is being sent by another run: left alone, nothing is sent twice", "WARN", sid)
    return {"id": sid, "waiting": "it is being sent right now by another run of the pipeline, once", "states": {}, "yt_id": str(row.get("yt_id") or "")}

def _look_for(row, rec, now):
    """The run that was sending this Short died (its SENDING record is older than SENDING_H). BEFORE any rule is asked and anything is sent again its upload is
    looked for: on the upload ledger (publish.orphan), then among the channel's own newest uploads by its title (publish.on_channel - a job cut off before
    the ledger's row; that row is written now, WITHOUT a fingerprint: it may be another film of that name). Found = adopted on its record; the pass then only finishes it. A
    read that fails raises: nothing is sent this pass. True = found, and everyone sees it already."""
    from whatifs import publish as PUB
    from whatifs.org import audience as AUD
    from whatifs import handback as HB, publicdoor as DOOR, shorts2 as SH, storyshort as ST
    sid = row["id"]; said = PUB.spoken_sha(AUD.spoken(row.get("script"))); vid = DOOR.hand_vid(sid)      # row L36; QUIET1: a file a person put up is his
    if not vid: own = PUB.orphan(said, kind="short", now=now); vid = (SH.hand_late(row, now, own) if HB.by_hand(row) else "") or own      # our own upload first: the ledger knows one whose job died in it only by its session, and it was taken for a person's private file, which no program opens
    if not vid:
        vid = PUB.on_channel(want_youtube(texts(row))[0]["snippet"]["title"], _stamped(rec)[0] or parse_iso(row.get("made")))
        if vid and HB.by_hand(row) and ST.told(row):      # row L54: its title on a video of another length, or on one YouTube never read to its end, is not it
            f = PUB.yt_file(vid)
            if f is None: raise RuntimeError(f"YouTube did not say how long {vid} is")
            if not SH._as_long(row, f.get("sec")) or f and SH._other_cut(row, f): vid = ""      # nor is an older cut of it (25 Dec 2026)
        if vid: PUB._ledger_add(vid, "short", "", said, now)      # 24 Dec 2026: a title proves no file - no fingerprint, so the public door stays shut for it and he is told (publicdoor.record_adopted)
    if not vid: return False
    PUB.fresh(vid)
    out = (rec or {}).get("state") != SENDING and (PUB.yt_read(vid) or {}).get("privacy") == "public"      # everyone sees it already (a Sheet put back to an older copy): there is no door left to ask
    if not out and HB.by_hand(row) and ST.told(row) and not DOOR.hand_vid(sid): DOOR.record_hand(sid, vid, own=True)      # the late upload of a job that died: hand_late has just looked, no other one is there
    if out: PUB.seen_public(vid, now)
    else: _adopted(sid, vid, ai_answer(row))
    _save(sid, "youtube", now, native_id=vid, state=OPEN, note="its upload had gone through when its run died: found and kept, not sent again",
          sent={"status": {"privacyStatus": "private" if (S("HD_GATE_ON", bool) or DOOR.hand_vid(sid)) and not out else "public"}})      # as `_youtube` records an upload it adopts: with the gate on it went up private, and a missing HD_Wait row is written again (_rebuild)
    return out

def _mark(sid, platform, now, rec):
    """ONEPOST: what the sender calls right BEFORE the call that makes a Reel public: its container (Instagram) or video (Facebook) and the try are on record, so
    this run, or the one after a dead one, can ask the platform (publish.reel_out)."""
    return lambda box: _save(sid, platform, now, sent=box, tries=int(float((rec or {}).get("tries") or 0)) + 1)

def _ask_reel(platform, sid, rec, now):
    """ONEPOST, as `_look_for` does for YouTube: an earlier pass sent the call that makes this Reel public and kept no answer (a time-out, a 500, a dead run). Out =
    adopted on its record, the pass then only finishes it; a clear no = it may be sent again, inside its tries; no answer raises Unsure: it waits."""
    from whatifs import publish as PUB, publicdoor as DOOR
    box = _js((rec or {}).get("sent"), {})
    if _out(rec) or not box.get("container"): return rec
    nid = PUB.reel_out(platform, box); sent = {k: v for k, v in box.items() if k not in ("container", "at")} if nid else {}
    if nid:
        DOOR.record_sent(sid, str(rec.get("sha") or ""), nid)
        _save(sid, platform, now, native_id=nid, state=OPEN, sent=sent, note="it had gone out on an earlier pass: found and kept, not sent again")
        log(f"release: {sid}: its Reel on {NAMES[platform]} had gone out on an earlier pass - kept, not sent again", "WARN", sid)
    else:
        _save(sid, platform, now, sent=sent)
        if int(float(rec.get("tries") or 0)) >= max(1, S("RELEASE_TRIES_MAX", int)): raise RuntimeError(f"{NAMES[platform]} says it did not go out")
    return dict(rec, native_id=nid, sent=sent)

def unanswered(now=None):
    """ONEPOST: one plain line for the weekly message: the Shorts a platform has not answered about for a day ("" = none). Nothing for him to do."""
    now = now or now_utc(); ls = []
    try: rs = records()
    except Exception: return ""
    for r in rs:
        at = parse_iso(_js(r.get("sent"), {}).get("at"))
        if at and not _out(r) and r.get("state") not in FINAL and 1 <= (now - at).total_seconds() / 86400 < S("LADDER_WINDOW_DAYS", int): ls.append(f"\"{_unanswered_name(r)[:60]}\" ({NAMES[r['platform']]})")
    return f"Sent, but not confirmed for over a day: {', '.join(ls)}. The platform is asked again by itself; nothing is posted twice." if ls else ""

def _unanswered_name(r):
    """K65B: a Short is named by its hook; a film (or anything with no hook) by its title in Specials, last by its id - never by an empty name."""
    sid = r.get("id"); name = "" if r.get("kind") == "film" else _hook(_short_row(sid) or {})
    return name or " ".join(str(next((x.get("title") for x in store().rows("Specials") if x.get("id") == sid and x.get("title")), "") or "").split()) or str(sid or "")

def _short_row(sid):
    return next((r for r in store().rows("Specials") if r.get("id") == sid and r.get("kind") == "short"), None)

class Unread(RuntimeError):
    """K2 (S1): the master could not be READ from Drive just now - it is not wrong and not gone, so the Short waits and is sent at a later tick."""

def _fetch(ref, path):
    """A kept file (the master, the cover) from the owner's Drive back onto this machine."""
    from whatifs import publish as PUB
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path): PUB.drive_download(str(ref).replace("drive:", ""), path)
    return path

def master(row, path=None):
    """The Short's master file on this machine - the file `shorts2.make` wrote, or the copy kept in Drive - and ONLY that file: its SHA-256 must be
    the one on the Short's record. Anything else is refused before a platform sees it."""
    sid = row["id"]; ref = str(row.get("file") or ""); here = bool(path and os.path.exists(path))
    if not here and ref.startswith("deleted:"): raise RuntimeError(f"the master of {sid} left Drive on {ref[len('deleted:'):]}: this Short cannot be sent again")
    from whatifs import publish as PUB
    want = str(row.get("sha") or ""); mine = os.path.join(WORK, sid, f"{sid}.mp4")
    try:
        if not here and want and os.path.exists(mine) and sha(mine) != want: os.remove(mine)      # the file of before a mend: the right one is fetched (24 Dec 2026)
        p = path if here else _fetch(ref, mine)
    except PUB.DriveGone: raise
    except Exception as e: raise Unread(f"Google Drive could not be read: {scrub(e)[:160]}") from e
    have = sha(p)
    if not want or have != want: raise RuntimeError(f"the file at hand is not the master of {sid} (its hash is {have[:12]}, the record says {want[:12] or 'nothing'})")
    return p, have

def master_for(row, place, path=None):
    """JOB K85: the file sent to one place. Instagram and Facebook get the Short's own Meta file where one was made (its row's turns: meta_file, meta_sha), held to its checksum like the master; every other
    place, and every Short without one, gets the master. Drive silent for a moment raises Unread: that place waits, for YouTube's file has last words that are not true there. A Meta file that is gone for good: the master goes."""
    turns_ = str(row.get("turns") or ""); m = re.search(r"(?:^|;)meta_file=([^;]+)", turns_); s = re.search(r"(?:^|;)meta_sha=([^;]+)", turns_)
    if place in ("instagram", "facebook") and m and s:
        try: return master(dict(row, id=f"{row['id']}_meta", file=m[1], sha=s[1]), None)
        except Unread: raise
        except Exception as e: log(f"the Meta file of {row.get('id')} could not be used ({scrub(e)[:100]}): the shared file goes out", "WARN", row.get("id"))
    return master(row, path)

def cover(row, path=None):
    """The Short's cover on this machine, or '' (switched off, or none was kept: the platforms then pick a frame)."""
    if not S("SHORT_THUMB_ON", bool): return ""
    if path and os.path.exists(path): return path
    if not str(row.get("cover") or "").strip(): return ""
    try: return _fetch(row["cover"], os.path.join(WORK, row["id"], "cover.jpg"))
    except Exception as e: log(f"the cover of {row['id']} could not be fetched ({scrub(e)[:80]})", "WARN", row["id"]); return ""

def _paid_receipt(vid, rc, was=""):
    """v12 DRIFT S7 step 20: the paid-placement row is KEPT only on a read-back that shows the declared value; anything else gets ONE yt_set_paid
    and a second read - still not shown = DRIFT (the sheet's drift road: never called verified on a field YouTube did not show back).
    ONE repair a video for its whole life: a stored FIXED or DRIFT is never set again (RULINGS_U2m 6)."""
    from whatifs import publish as PUB
    if "paid" not in rc:
        if S("YT_PAID_PLACEMENT", bool): return rc                                 # RUL-FAB-U3P 1: a sponsored video's missing row is never written OFF (OFF counts as good, GOOD above)
        if not S("PAID_DECLARE_ON", bool): rc["paid"] = [OFF, "PAID_DECLARE_ON is FALSE"]
        return rc
    if rc["paid"][0] == KEPT: return rc
    if was in (FIXED, DRIFT):                                                  # RULINGS_U2m 6: repaired once already - never a second videos.update (50 units)
        rc["paid"] = [DRIFT, "YouTube does not show the paid-placement field as declared; it was repaired once already, nothing more is sent"]; return rc
    want = S("YT_PAID_PLACEMENT", bool); fixed = PUB.yt_set_paid(vid, want) and PUB.yt_read(vid).get("paid") is want
    rc["paid"] = ([FIXED, "YouTube did not show the paid-placement field as declared; set again and read back"] if fixed
                  else [DRIFT, "YouTube does not show the paid-placement field as declared and the repair did not hold"])
    return rc

# ------------------------------------------------------------------ one platform at a time
def _named(ls):
    from whatifs.hours import LANG_NAMES
    return ", ".join(sorted(LANG_NAMES.get(l, l) for l in ls))

def _ok(r): s = str(r.get("ok") or "").strip().upper(); return "TRUE" if s in ("TRUE", "YES", "1", "ON") else s

def _shown(sent, langs, got, late):
    """v12 F302 (receipt 3): the languages sent, as YouTube itself shows them: KEPT (naming the languages of the Short's list that were NOT sent), or DRIFT naming the languages YouTube shows no title in.
    An upload that cannot be read back is WAITING (DRIFT only once the Short is late): a read that failed once must not close the record as flawed."""
    if not got: return [DRIFT, "the upload could not be read back to show the translations"] if late else [WAITING, "the upload could not be read back: the translations are not judged yet"]
    miss = [l for l in sent if not str((got.get("localizations") or {}).get(l) or "").strip()]
    left = [l for l in langs if l not in sent]
    return [KEPT, _named(sent) + (f" (not sent: {_named(left)})" if left else "")] if not miss else [DRIFT, "YouTube shows no title in " + _named(miss)]

_UNWRITTEN = "tab Localizations could not be written: the translation is not judged yet"

def _translations(vid, row, got, late, now):
    """v12 F302: the receipt of row `translations` - ONE paid call a Short, a second only after a failed first, and YouTube's own answer proves it. The rows of tab
    Localizations with this yt_id are the Short's memory (ok TRUE: accepted by YouTube - what it then shows is the receipt's word, not this row's; REFUSED: YouTube refused, never asked or paid again;
    DOWN: YouTube could not be asked - the send returned nothing or raised - the translation was paid for; FALSE: a try that gave nothing; ERROR: the translation call RAISED - a try like FALSE, told as what it is, and at the cap DRIFT, never SKIPPED; a raise of the monthly budget cap is no try and leaves no row). Every paid call leaves a row (R1): a raise counts as one of the PAID_MAX tries."""
    from whatifs import hours as HR, publish as PUB
    got = got or {}; prior = None
    if S("SHORT_LOCALIZE_ON", bool) and HR.waits(): return [OFF, f"English only until one film of the channel has {S('HIT_VIEWS', float) or 20000:,.0f} views (LOCALIZE_AFTER_HIT_ON)"]      # 23 Dec 2026: nothing is asked or paid
    if S("SHORT_LOCALIZE_ON", bool):                    # v12 F314 (first acts; RULING_U3I C1, C2): only a Short with NO row of its yt_id yet can be held out - one that has any row (paid, tried, refused, held out) never is - and none is held out while no language is set
        n = S("SHORT_LOCALIZE_HOLDOUT", int)
        text = [OFF, f"held out: {f'one Short in {n}' if n > 0 else 'a Short in the lane'} stays in English so the gain of translation can be measured (SHORT_LOCALIZE_HOLDOUT)"]
        try: prior = [r for r in store().rows("Localizations") if r.get("yt_id") == vid]
        except Exception as e: log(f"release: {vid}: tab Localizations could not be read ({scrub(e)[:100]}): nothing is paid for this pass", "WARN"); return [WAITING, "tab Localizations could not be read: nothing is paid for until it can"]
        if any(_ok(r) == "HOLDOUT" for r in prior): return text
        if prior == [] and HR.short_langs() and HR.held_out(row["id"]): store().append("Localizations", [{"ts": iso(now), "episode_id": row["id"], "yt_id": vid, "langs": "", "ok": "HOLDOUT"}]); return text
    langs = HR.short_langs(row["id"]) or (HR.short_langs() if prior is not None else [])      # a Short that passed the held_out ask above is not held out: it gets the languages whatever a second ask says (RULING_U3J J2); a Short with a row keeps them too
    if not langs: return [OFF, "SHORT_LOCALIZE_ON is FALSE, or no language is set: the Short stays in English"]
    try: rows = store().rows("Localizations")
    except Exception as e: log(f"release: {vid}: tab Localizations could not be read ({scrub(e)[:100]}): nothing is paid for this pass", "WARN"); return [WAITING, "tab Localizations could not be read: nothing is paid for until it can"]
    mine = [r for r in rows if r.get("yt_id") == vid]
    done = next((r for r in mine if _ok(r) == "TRUE"), None)
    if done: return _shown([x for x in str(done.get("langs") or "").split(",") if x], langs, got, late)
    if any(_ok(r) == "REFUSED" for r in mine): return [REFUSED, "YouTube refused the translated title and description"]
    if len(mine) >= PAID_MAX:
        if any(_ok(r) == "DOWN" for r in mine): return [DRIFT, f"YouTube could not be asked after {PAID_MAX} tries: the translation was paid for; whether it went out is not known"]      # R2: a Short YouTube never answered for is not "off"; J6: the words say what is known
        bad = [r for r in mine if _ok(r) == "ERROR"]
        if bad: return [DRIFT, f"the translation call failed {len(bad)} time{'' if len(bad) == 1 else 's'} ({_RAISED.get(vid) or 'the reason is in the log'}): the Short stays in English"]      # J1: a call that never answered is not "no translation that keeps the numbers"
        return [SKIPPED, f"no translation that keeps the numbers and the hashtags after {PAID_MAX} tries: the Short stays in English"]
    newest = sorted((r for r in rows if _ok(r) in ("TRUE", "REFUSED")), key=lambda r: str(r.get("ts") or ""))[-REFUSED_STOP:]
    if len(newest) == REFUSED_STOP and all(_ok(r) == "REFUSED" for r in newest):
        t = parse_iso(newest[-1].get("ts"))
        if t and (now - t).days < S("SHORT_LOCALIZE_RETRY_DAYS", int): return [OFF, f"YouTube refused the last {REFUSED_STOP} translations: no translation was paid for this Short; it stays in English"]      # R4: no promise of a retry that never comes
    if not str(got.get("title") or "").strip():
        return [DRIFT, f"the upload could not be read back in {S('RELEASE_SETTLE_H')} hours: the translations were never tried"] if late else [WAITING, "the upload could not be read back: nothing to translate yet"]      # R3: an upload never read is DRIFT, as _shown says it
    err = None
    try: loc = HR.translate(str(got["title"]), str(got.get("description") or ""), langs)
    except Exception as e:
        if str(e).startswith("monthly budget cap reached"):      # J1: the cap stopped the call before it was made - nothing was paid, so it is no try and no row
            log(f"release: {vid}: the monthly budget cap is reached ({scrub(e)[:100]}): nothing was paid for this pass", "WARN")
            return [WAITING, "the monthly budget cap is reached: nothing is paid for until it lifts"]
        err = scrub(e)[:80]; _RAISED[vid] = err; loc = {}
        log(f"release: {vid}: the translation call failed ({scrub(e)[:120]}): it counts as one of the {PAID_MAX} tries", "WARN")
    if not loc:
        try: store().append("Localizations", [{"ts": iso(now), "episode_id": row["id"], "yt_id": vid, "langs": "", "ok": "ERROR" if err else "FALSE"}])
        except Exception as e: log(f"release: {vid}: tab Localizations could not be written after the paid call ({scrub(e)[:120]})", "WARN"); return [WAITING, _UNWRITTEN]
        return [WAITING, "the model gave no translation that may be sent: tried once more"]
    sent = [l for l in langs if l in loc]; fell = False
    try: ok = HR.apply(vid, loc)
    except Exception as e: log(f"release: {vid}: sending the translation failed ({scrub(e)[:120]}): it counts as one of the {PAID_MAX} tries", "WARN"); ok = None; fell = True
    word = "TRUE" if ok else "REFUSED" if ok is False else "DOWN"      # DOWN: YouTube could not be asked - the send returned None or RAISED (F302d: a PAID try, not a refusal, no member of the streak, and at the cap DRIFT, never SKIPPED)
    try: store().append("Localizations", [{"ts": iso(now), "episode_id": row["id"], "yt_id": vid, "langs": "" if ok is None else ",".join(sent), "ok": word}])
    except Exception as e: log(f"release: {vid}: tab Localizations could not be written after the paid call ({scrub(e)[:120]})", "WARN"); return [WAITING, _UNWRITTEN]
    if fell: return [WAITING, "the translation could not be sent this pass: tried once more"]
    if ok is None: return [WAITING, "YouTube could not be asked: tried once more"]
    if ok is False: return [REFUSED, "YouTube refused the translated title and description"]
    return _shown(sent, langs, PUB.yt_read(vid), late)

IN_SD = "YouTube still shows it in SD"

def _size_receipt(vid, got, late):
    """The size of the file YouTube holds, asked once it has processed the video, and whether its viewers get it in HD by now: still SD when its settling time is over is said in the row and is no fault (FOLLOW2 row 3:
    SD films were pushed on too). What YouTube never says is closed with those words, never called right."""
    from whatifs import publish as PUB
    size = PUB.yt_size(vid) if got.get("processed") else None
    if size and min(size) < FULL_W: return [DRIFT, f"YouTube holds it at {size[0]} x {size[1]}, not {FULL_W} x 1920"]
    sd = bool(got.get("processed")) and got.get("hd") is False
    if sd and not late: return [WAITING, "YouTube does not show it in HD yet"]
    sd = f"; {IN_SD} {S('RELEASE_SETTLE_H')} hours after it was made" if sd else ""
    if not size: return [SKIPPED, "YouTube never said the size it holds" + sd] if late else [WAITING, "YouTube has not said the size it holds yet"]
    return [KEPT, f"{size[0]} x {size[1]}{sd}"]

_VISIT_WAITED = [0.0]      # RULES 34: the seconds this visit (one job) has waited for YouTube's processing, all its uploads together

def owed(sid):
    """QUIET1: what must stand on a Short before the program opens it and is still on its way: its cover, list, captions, translations. [] = nothing, or no record of it."""
    rc = next((r.get("receipts") or {} for r in records(sid) if r.get("platform") == "youtube"), {})
    return [k for k in ("thumbnail", "playlist", "captions", "translations") if (_js(rc, {}) if isinstance(rc, str) else rc).get(k, [""])[0] == WAITING]

def _extras_youtube(vid, rc, row, cov, got, first, now, was_paid=""):
    """The rows of YouTube that are calls of their own: the AI field repaired once, the thumbnail (only after processing), the playlist."""
    from whatifs import publish as PUB, formats as FMT, seo as SEO
    off = lambda *rows, why: rc.update({k: [OFF, why] for k in rows if rc.get(k, [""])[0] not in (SENT, KEPT, FIXED, SKIPPED, OFF, REFUSED)})
    if got.get("privacy") and not PUB.may_send(vid, "what it still lacks"):      # QUIET1: posted, or a person's: nothing is sent, nothing is paid for, nothing is tried again
        off("thumbnail", "playlist", "captions", "translations", why="it is posted: the program writes nothing to it any more")
        if rc.get("size", [""])[0] not in (KEPT, DRIFT, SKIPPED): rc["size"] = _size_receipt(vid, got, False)
        return rc
    if rc.get("ai", [""])[0] == DRIFT and got.get("ai") is False:                # YouTube dropped the label: set it again, once, and read it back
        fixed = PUB.yt_set_label(vid, True) and PUB.yt_read(vid).get("ai") is True
        rc["ai"] = [FIXED, "YouTube had dropped the AI field; set again and read back"] if fixed else [DRIFT, "YouTube shows no AI field and the repair did not hold"]
    rc = _paid_receipt(vid, rc, was_paid)
    t0 = parse_iso(row.get("made")); late = t0 and (now - t0).total_seconds() > S("RELEASE_SETTLE_H", float) * 3600 and not first      # v12 F302: lifted above the thumbnail and the translations
    if rc.get("thumbnail", [""])[0] not in (SENT, OFF, REFUSED):
        if not S("SHORT_THUMB_ON", bool): rc["thumbnail"] = [OFF, "SHORT_THUMB_ON is FALSE: YouTube picks a frame"]
        elif not cov:                                                              # 23 Dec 2026 (his item 1195): a cover that is not there is a missing part, never "good"
            rc["thumbnail"] = ([WAITING, "its kept cover could not be fetched this pass"] if str(row.get("cover") or "").strip() and not late
                               else [REFUSED, "it has no cover of its own: YouTube picks a frame"])
        else:
            left = 0 if FAKE else max(0.0, S("SHORT_THUMB_WAIT_S", float) - _VISIT_WAITED[0]) if first else 0      # the cell is the visit's budget, not each upload's
            while not got.get("processed") and left >= POLL_S:
                time.sleep(POLL_S); left -= POLL_S; _VISIT_WAITED[0] += POLL_S; PUB.fresh(vid); got = PUB.yt_read(vid) or got
            if got.get("processed"):
                ok = PUB.yt_thumbnail(vid, cov)
                rc["thumbnail"] = [SENT, "set after processing had succeeded"] if ok else [OFF, COVER_NOT_YET] if ok is None else [REFUSED, "YouTube refused the thumbnail (custom thumbnails need a phone-verified channel)"]
            else:
                rc["thumbnail"] = ([REFUSED, f"YouTube had not finished processing after {S('RELEASE_SETTLE_H')} hours: the thumbnail was never set"] if late
                                   else [WAITING, "YouTube is still processing the video: a thumbnail set now might be accepted and never shown"])
    if rc.get("size", [""])[0] not in (KEPT, DRIFT, SKIPPED): rc["size"] = _size_receipt(vid, got, late)
    if rc.get("playlist", [""])[0] != SENT:
        name, about = SEO.playlist(row) if SEO.is_story(row) else (FMT.short_name(str(row.get("format") or "")) or "Shorts", "")
        rc["playlist"] = [SENT, f"'{name}'"] if PUB.yt_playlist(vid, name, about) else [REFUSED, f"the Short could not be added to the playlist '{name}'"]
    if not str(row.get("script") or "").strip(): rc["captions"] = [OFF, "nobody speaks in it"]      # FOLLOW2 row 2: no words, no caption file, no flaw
    if rc.get("captions", [""])[0] not in (SENT, OFF, REFUSED):                    # X_SEO item 5: our exact words, once (400 quota units)
        try:
            os.makedirs(WORK, exist_ok=True); srt = SEO.captions(row, os.path.join(WORK, f"{row['id']}.srt"))
            if not srt: rc["captions"] = [REFUSED, "no timed lines that fit the script: YouTube's own captions stand"]
            else: rc["captions"] = [SENT, "our own caption file"] if PUB.yt_captions(vid, srt) else [REFUSED, "YouTube refused the caption file"]
        except Exception as e: log(f"release: {vid}: the caption file was not sent ({scrub(e)[:120]})", "WARN"); rc["captions"] = [REFUSED, "the caption file could not be sent"]
    if rc.get("translations", [""])[0] not in (KEPT, OFF, SKIPPED, REFUSED):      # v12 F302: the Short's words in its first languages; a Short whose last word was kept, off, skipped or refused is never asked again
        try: rc["translations"] = _translations(vid, row, got, late, now)
        except Exception as e: log(f"release: {vid}: the translation failed this pass ({scrub(e)[:120]})", "WARN"); rc["translations"] = [WAITING, "the translation could not be done this pass: tried again at the next"]
    return rc

def _gate_receipt(state, m, note):
    """v12 B-OWNER (R18 (4 b)): the `privacy` receipt of a gated Short, written from the HD gate alone."""
    from whatifs import hdgate as HG
    if state == HG.WAITING: return [WAITING, f"private until YouTube shows it in HD: {m} min so far"]
    if state in (HG.PUBLIC, HG.CAP): return [KEPT, note]
    return [DRIFT, note or f"the HD gate's row reads {state or 'nothing'}"]

def _gated(vid):
    """v12 B-OWNER CG-1 (J1's FR-9a-3; R18 (5)): True or False as the video's row on tab HD_Wait answers; None when the tab could not be read - the Short's
    privacy is NOT JUDGED this pass (no lock, no DRIFT, nothing sent for it), never taken as "not gated"."""
    from whatifs import hdgate as HG
    try: return bool(HG.row(vid))
    except HG.Unread as e: log(f"release: {vid}: {e} - its privacy is not judged this pass", "WARN"); return None

def _rebuild(vid, now, ai):
    """v12 B-OWNER CI-1 (OI-G1, R1-185): the gate took this Short private but tab HD_Wait has no row for it (its append after the upload failed): the row is
    written now - its cap counts from now: late, never early. True when it stands (his `hdrow|<vid>` alarm is answered); None when it still cannot be written
    (not judged this pass: never compared as public, never the lock, never uploaded again)."""
    from whatifs import hdgate as HG, notify as NT
    log(f"release: {vid}: the HD gate took it private but its row is missing - written now", "WARN")
    if not HG.enter(vid, "short", now, ai=ai): return None
    try:
        for r in NT.open_rows():
            if r.get("dedupe_key") == f"hdrow|{vid}": store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "done: the HD gate wrote its row"})
    except Exception as e: log(f"release: {vid}: its alarm was not closed: {scrub(e)[:120]}", "WARN")
    return True

def _adopted(sid, vid, ai):
    """PATCH2 M7 (the Short's half): the upload ledger holds `vid` for this Short's spoken script and no record holds it (a job cut between the upload and its
    record): it is taken, never uploaded again, and gets the read-back a first upload gets (the AI label, the made-for-kids card). K2: the cut that went up is
    recorded FIRST, from the ledger's own row (without it the HD gate's door refuses the video at every tick, for good); a read that fails raises and the next pass
    adopts it again. The rest never raises."""
    from whatifs import publish as PUB, publicdoor as DOOR
    DOOR.record_adopted(sid, vid)
    log(f"release: {sid}: its upload {vid} went through on an earlier pass and no record held it - adopted, not uploaded again", "WARN", sid)
    try: PUB.verify_upload(vid, "private", None, ai)      # asked as private: the lock's alarm is never raised on a guess - the lines below judge its privacy
    except Exception as e: log(f"release: {vid}: the adopted upload's read-back was skipped: {scrub(e)[:120]}", "WARN", sid)

def _youtube(row, path, digest, cov, tx, rec, now):
    from whatifs import publish as PUB, hdgate as HG
    from whatifs.org import audience as AUD                                         # v12 V4b step 2: the Short's script_sha is the hash of the words a viewer hears
    ai = ai_answer(row); body, want = want_youtube(tx, ai); vid = str((rec or {}).get("native_id") or ""); first = not vid
    if vid: want["description"] = body["snippet"]["description"] = REACH.as_sent((_js((rec or {}).get("sent"), {}).get("snippet") or {}).get("description"), want["description"])
    if first:
        vid = PUB.orphan(PUB.spoken_sha(AUD.spoken(row.get("script"))), kind="short", now=now)      # PATCH2 M7 (the Short's half): an upload of this Short that went through and no record holds - adopted, never uploaded again (a read error raises: nothing is uploaded this pass)
        if vid: _adopted(row["id"], vid, ai)
    from whatifs import handback as HB, publicdoor as DOOR
    draft = HB.drafted(row["id"], "short")      # also after he published it: no pass of ours asks for its visibility again
    if first and not vid:
        from whatifs import shorts2 as SH, storyshort as ST; late = HB.by_hand(row) and ST.told(row)      # row L36: nobody put its file up in time
        DOOR.ask(row["id"], "R1", path, "short", now)      # T11 of job 26: the door, first
        vid = PUB.yt_upload(path, tx["youtube"]["title"], tx["youtube"]["description"], tx["youtube"]["tags"], short=True, ai_label=ai, now=now,
                            script_sha=PUB.spoken_sha(AUD.spoken(row.get("script"))), category=tx["youtube"].get("category"),
                            **({"privacy": "private", "hd_gate": False} if draft else {"privacy": "private"} if late and not S("HD_GATE_ON", bool) else {}))
        DOOR.record_sent(row["id"], digest, vid)                                     # T11 of job 26: the cut that went up, whatever its privacy
        if late and not draft and (one := SH.one_of_two(row, vid, now)) != vid: vid = one; _adopted(row["id"], vid, ai)      # no film twice: a person put it up in these very minutes: his is the film and is only read, ours stays private
    closed = not draft and (S("HD_GATE_ON", bool) or DOOR.hand_vid(row["id"]) == vid)      # a file put up as private is opened by the HD gate, whatever its cell says
    if draft:
        body["status"]["privacyStatus"] = "private"; want.pop("privacy", None)
        if first: _save(row["id"], "youtube", now, native_id=vid, state=OPEN, sha=digest, sent=body); HB.draft_card(row, vid, now=now)
        gated = False
    elif first:
        took = _gated(vid)                                                          # CG-1: one read serves this line and the next (None = HD_Wait unread)
        if took is False and closed: took = _rebuild(vid, now, ai)      # CI-1: this pass's switch took it private (publish.py 86) but its row is missing
        if took or (took is None and closed): body["status"]["privacyStatus"] = "private"      # v12 B-OWNER (R18 (4 b)): what was really sent - the gate took it up private (unread: this pass's switch decided the upload, publish.py 86)
        _save(row["id"], "youtube", now, native_id=vid, state=OPEN, sha=digest, sent=body)      # on record AT ONCE: a job cut off after this line must never upload the Short a second time
        gated = took
    else:
        gated = _gated(vid)                                          # R18 (4 a): gated = it has a row on HD_Wait, never what the switch says at this pass; None = not judged (CG-1)
    if not draft and gated is False and not first and (_js((rec or {}).get("sent"), {}).get("status") or {}).get("privacyStatus") == "private": gated = _rebuild(vid, now, ai)      # CI-1: its record says the gate took it, its row is missing
    if gated: body["status"]["privacyStatus"] = "private"; want.pop("privacy", None)      # the gate's own receipt judges that row, never compare
    elif gated is None: want.pop("privacy", None)                                   # CG-1: HD_Wait unread - `compare` is not asked about the privacy this pass
    PUB.fresh(vid)
    got = PUB.yt_read(vid); rc = dict((rec or {}).get("receipts") or {}); was_paid = (rc.get("paid") or [""])[0]
    rc.update(compare("youtube", want, got) if got else {k: [SENT, "the upload could not be read back"] for k in want})
    if not draft and gated is False and got.get("privacy") == "private" and not REACH.waking(vid):      # asked public, came back private: the lock - the detector alerts and production pauses (a gated Short: hdgate.go_public reads it; unread: not judged)
        from whatifs import launch as LA; LA.lock_detected(vid, ["a Short came back private (asked public)"])
    rc["file"] = [KEPT, f"sha256 {digest[:12]}: the master"]; rc["short"] = [KEPT, "upright, at most 180 s"]
    rc = _extras_youtube(vid, rc, row, cov, got, first, now, was_paid)
    if draft:
        if (got or {}).get("privacy") == "public": HB.draft_public(row["id"], "short", now)
        rc["privacy"] = [KEPT, "public: the owner published it"] if not HB.is_draft(row["id"]) else [KEPT, "private draft: waits for the owner to publish in Studio"]
    elif gated:                                                                       # R17 (1): the gate is the door's LAST act - the thumbnail and the playlist go first
        if HB.hands_off(): _save(row["id"], "youtube", now, receipts=rc)      # QUIET1: the gate reads what is still to be laid on it (owed)
        try: state, m, note = HG.finish(vid, max(0.0, S("HD_SHORT_WAIT_S", float) - _VISIT_WAITED[0]) if first and not FAKE else 0, now)      # 1 Jan 2027: what the cover waited counts: together they took 8 of the tick's 15 minutes, and the practice lives were cut by their clock
        except HG.Unread as e: gated = None; log(f"release: {vid}: {e} - the HD gate could not finish it: its privacy is not judged this pass", "WARN")
        else: rc["privacy"] = _gate_receipt(state, m, note)
    if not draft and gated is None: rc["privacy"] = [WAITING, "not judged this pass: tab HD_Wait could not be read"]      # CG-1 (R1-167 DQ2): the record stays OPEN, a later pass judges it - a lock is found late, never lost
    return vid, body, got, rc

def _linker(opened, sid, master):
    """Public Drive links, made only when a platform asks for one and closed again by the caller."""
    from whatifs import publish as PUB, publicdoor as DOOR
    links = {}
    def link(p):
        if p not in links:
            DOOR.ask(sid, "R2", master, "short")                                     # T11 of job 26: a public link of the Short's files only through the door
            fid, url = PUB.drive_upload(p, os.path.basename(p), public=True); opened.append(fid); links[p] = url
        return links[p]
    return link

def _instagram(row, path, digest, cov, tx, rec, now):
    from whatifs import publish as PUB
    opened = []; link = _linker(opened, row["id"], path); cap = tx["instagram"]["caption"]; curl = None
    trial = "SS_PERFORMANCE" if PUB.trial_ok() and not _by_person(row["id"]) else ""; audio = _audio_name()      # C7: the follower number Instagram asks (a cell), read from its answer
    from whatifs import seo as SEO; audio = SEO.sound(row, audio)
    mid = str((rec or {}).get("native_id") or "")
    poll = tx["instagram"].get("poll")      # 1 Jan 2027: the second little story of a long film asks its deal as a poll
    if mid: sent = _js((rec or {}).get("sent"), {}); curl = sent.get("cover_url"); cap = str(sent["caption"]) if sent.get("poll_attachment") and sent.get("caption") else REACH.as_sent(sent.get("caption"), cap)      # it is up already: a later pass only reads it back, it never posts a second Reel
    else:
        from whatifs import publicdoor as DOOR; DOOR.ask(row["id"], "R2", path, "short", now)      # T11 of job 26: the door, first
        try:
            if cov:
                try: curl = link(cov)
                except Exception as e: log(f"the cover link could not be opened ({scrub(e)[:80]}): Instagram takes the promise frame", "WARN", row["id"])
            off = None if curl or not S("SHORT_THUMB_ON", bool) else PROMISE_FRAME_MS
            if poll: cap = PUB.Asked(cap, poll)
            while True:
                try: mid = PUB.ig_reel(None, cap, curl, video_path=path, url_fn=lambda: link(path), thumb_offset_ms=off, audio_name=audio, trial=trial, ref=row["id"], before=_mark(row["id"], "instagram", now, rec)); break
                except (PUB.Unsure, MK.Rejected): raise                                             # ONEPOST: it may be out - never a second Reel for the cover's or the poll's sake
                except Exception as e:
                    asked = isinstance(cap, PUB.Asked)
                    if asked and (not curl or POLL_REFUSED.search(str(e))):      # the Reel is never lost for its poll: the question stands as its caption
                        log(f"Instagram refused the Reel with its poll ({scrub(e)[:100]}): once more without it", "WARN", row["id"]); cap = str(cap); continue
                    if not curl: raise
                    # Instagram must FETCH a cover image from a link, and a link can fail on Meta's side: the Reel is never lost for its cover - once more, on the promise frame
                    log(f"Instagram refused the Reel with its cover image ({scrub(e)[:100]}): once more with the promise frame as the cover", "WARN", row["id"])
                    curl = None; off = PROMISE_FRAME_MS
            sent = PUB.ig_reel_params(cap, curl, off, audio, trial)
            DOOR.record_sent(row["id"], digest, mid)                                 # T11 of job 26
            _save(row["id"], "instagram", now, native_id=mid, state=OPEN, sha=digest, sent=sent)      # on record at once (see the YouTube sender)
        finally:
            for fid in opened:
                try: PUB.drive_private(fid)                                      # every file opened for the platform is closed again - the recorded master too (RULING_B10D (5))
                except Exception as e: log(f"release {row['id']}: Drive file {fid} could not be made private again - it may still be shared: {type(e).__name__} {scrub(e)[:160]}", "ERROR", row["id"], public=PRIVATE_LINE)
                if f"drive:{fid}" in (str(row.get("file") or ""), str(row.get("cover") or "")) or f"=drive:{fid};" in str(row.get("turns") or ""): continue      # v12 B10 step 6.2: never delete the recorded master (fake ids are file names)
                try: gone = PUB.drive_delete(fid)
                except Exception as e: gone = False
                if gone is False: log(f"release {row['id']}: the Drive copy {fid} was not deleted - it stays on Drive", "WARN", row["id"], public=PRIVATE_LINE)
    got = PUB.ig_read(mid)
    want = {"reel": "REELS", "caption": cap, "ai": bool(S("META_AI_LABEL_ON", bool))}
    rc = compare("instagram", {"caption": cap}, got) if got else {"caption": [SENT, "the Reel could not be read back"]}
    rc["reel"] = [KEPT, "REELS"] if got.get("product") == want["reel"] else ([SENT, "the Reel could not be read back"] if not got else [DRIFT, f"Instagram shows {got.get('product')}, not a Reel"])
    rc["ai"] = ([OFF, "META_AI_LABEL_ON is FALSE"] if not want["ai"] else [SENT, "the Reel could not be read back"] if not got or got.get("ai") is None
                else [KEPT, "the AI label is on"] if got.get("ai") else [DRIFT, "Instagram shows no AI label"])
    rc["cover"] = ([OFF, "SHORT_THUMB_ON is FALSE: Instagram picks a frame"] if not S("SHORT_THUMB_ON", bool) else [SENT, "the Reel could not be read back"] if not got
                   else [KEPT, "the Short's own cover" if curl else "its promise frame (no cover image could be handed over)"] if got.get("cover") else [DRIFT, "Instagram shows no cover"])
    rc["audio"] = [SENT, f"'{audio}' (Instagram shows no field to read it back)"] if "audio_name" in sent else [OFF, "IG_AUDIO_NAME is blank"]
    rc["trial"] = [SENT, "Trial Reel, graduated by performance (Instagram shows no field to read it back)"] if "trial_params" in sent else [OFF, "no Trial Reel: IG_TRIAL_REELS_ON is FALSE, or the followers are under IG_TRIAL_MIN_FOLLOWERS"]
    rc["file"] = [KEPT, f"sha256 {digest[:12]}: the master"]; rc["fit"] = [KEPT, "inside Instagram's limits"]
    had = _js((rec or {}).get("receipts"), {}).get("poll")
    if had: rc["poll"] = had
    elif "poll_attachment" in sent: rc["poll"] = _poll_receipt(row["id"], mid)[0]
    elif poll: rc["poll"] = [SKIPPED, "Instagram refused the poll: the question stands as the caption"]
    from whatifs import scenecut as SC
    if SC.scene_of(row):      # 28 Dec 2026: the scene's own receipt says whether its caption carried the search line, so the verdict can read it later
        rc["ig_search_line"] = [KEPT, "the caption carries the search line"] if IG_LINE.search(cap) else [SKIPPED, "no search line on this caption"]
    return mid, sent, got, rc

POLL_REFUSED = re.compile(r"22071\d\d|\bpolls?\b|poll_attachment", re.I)      # Meta's subcodes 2207101 to 2207107 are those of a caption's add-on ("Caption Add-ons", publish.poll_json)
POLL_H, POLL_DAYS, POLL_LEAST = 72, 10, 100      # a poll runs three days; asked for at most so many days after the post; under so many votes it tells nothing

def _poll_receipt(sid, mid):
    """(the receipt of a Reel's poll, what Instagram says of it). A poll can fail while the post goes out: Instagram then shows none on it, that is written down and the post stays. Right after the post "none" is only "not yet": day 3 decides (polls)."""
    from whatifs import publish as PUB
    got, why = PUB.ig_poll(mid)
    if got is None: return [SENT, f"sent; {why}"[:200]], None
    if not got: log(f"release {sid}: Instagram shows no poll on the Reel: the post stays, its question is its caption", "WARN", sid); return [SENT, "Instagram shows no poll on it: the post stays, its question is its caption"], {}
    return [KEPT, f"{got.get('option_a')} / {got.get('option_b')}"[:200]], got

def _side_wish(sent, got):
    """The side most viewers took, as a wish for new stories in the idea writer's list; "" = too few votes, or as many for each."""
    try: a, b, n = float(got.get("option_a_votes_percentage") or 0), float(got.get("option_b_votes_percentage") or 0), int(got.get("total_votes") or 0)
    except (TypeError, ValueError): return ""
    if n < POLL_LEAST or a == b: return ""
    won, lost = ("option_a", "option_b") if a > b else ("option_b", "option_a"); q = str(sent.get("caption") or "").split("\n")[0].strip()
    return f'another story, in another world, for everybody who would choose "{got.get(won)}" over "{got.get(lost)}" (they were asked: {q})'

def polls(now=None):
    """Every tick (settle): a poll that has run its three days is read once and stands on its Reel's row (receipts, "poll": "N votes: ..."); with POLL_LEAST votes or more the side that won goes into the wishes for new stories. An answer that does not come is
    asked for again the next day, to POLL_DAYS. Never raises. Returns the ids read."""
    now = now or now_utc(); out = []
    try:
        for r in records():
            sent = _js(r.get("sent"), {}); t = parse_iso(r.get("ts")); had = (r["receipts"].get("poll") or ["", ""]) if r.get("platform") == "instagram" and _out(r) and "poll_attachment" in sent else None
            if had is None or not t or had[0] == SKIPPED or " votes: " in str(had[1]) or not POLL_H <= (now - t).total_seconds() / 3600 <= POLL_DAYS * 24: continue
            waits = re.search(r"asked again after (\S+)$", str(had[1]))
            if waits and (u := parse_iso(waits[1])) and now < u: continue
            rc, got = _poll_receipt(r["id"], r["native_id"]); ends = parse_iso((got or {}).get("expiration_timestamp"))
            if got is None or ends and ends > now: rc = [SENT, f"{str(rc[1])[:120]}; asked again after {iso(ends if ends and ends > now else now + dt.timedelta(days=1))}"]
            elif got:
                rc = [KEPT, f"{int(got.get('total_votes') or 0)} votes: " + ", ".join(f"{got.get(k)} {100 * float(got.get(k + '_votes_percentage') or 0):.0f}%" for k in ("option_a", "option_b"))]
                if wish := _side_wish(sent, got):
                    from whatifs import comicidea as CI
                    CI.file_wishes([wish], now)
                out.append(r["id"])
            else: rc = [SKIPPED, rc[1]]
            store().update_where(TAB, {"id": r["id"], "platform": "instagram"}, {"receipts": json.dumps(dict(r["receipts"], poll=rc), ensure_ascii=False)})
    except Exception as e: log(f"release: the polls were not read: {scrub(e)[:140]}", "WARN")
    return out

def _facebook(row, path, digest, cov, tx, rec, now):
    from whatifs import publish as PUB
    opened = []; link = _linker(opened, row["id"], path); desc = tx["facebook"]["description"]; fid = str((rec or {}).get("native_id") or "")
    long_up = float(probe(path).get("sec") or 0) > 90          # K65: an upright file over 90 s is no Reel
    if fid: desc = REACH.as_sent(_js((rec or {}).get("sent"), {}).get("description"), desc)
    if not fid:                                                                     # (it is up already: a later pass only reads it back)
        from whatifs import publicdoor as DOOR; DOOR.ask(row["id"], "R3", path, "short", now)      # T11 of job 26: the door, first
        try:
            if long_up: fid = PUB.fb_video(path, str(row.get("title") or ""), desc, cov if (cov and S("SHORT_THUMB_ON", bool)) else None, ref=row["id"], before=_mark(row["id"], "facebook", now, rec))      # K65: over 90 s = a page video
            else: fid = PUB.fb_reel(None, desc, video_path=path, url_fn=lambda: link(path), ref=row["id"], before=_mark(row["id"], "facebook", now, rec))
            _save(row["id"], "facebook", now, native_id=fid, state=OPEN, sha=digest)                # on record at once (see the YouTube sender)
            DOOR.record_sent(row["id"], digest, fid)                                 # T11 of job 26
        finally:
            for x in opened:
                try: PUB.drive_private(x)                                        # every file opened for the platform is closed again - the recorded master too (RULING_B10D (5))
                except Exception as e: log(f"release {row['id']}: Drive file {x} could not be made private again - it may still be shared: {type(e).__name__} {scrub(e)[:160]}", "ERROR", row["id"], public=PRIVATE_LINE)
                if f"drive:{x}" in (str(row.get("file") or ""), str(row.get("cover") or "")) or f"=drive:{x};" in str(row.get("turns") or ""): continue      # v12 B10 step 6.2: never delete the recorded master (fake ids are file names)
                try: gone = PUB.drive_delete(x)
                except Exception as e: gone = False
                if gone is False: log(f"release {row['id']}: the Drive copy {x} was not deleted - it stays on Drive", "WARN", row["id"], public=PRIVATE_LINE)
    from whatifs import publicdoor as DOOR; DOOR.ask(row["id"], "R3", path, "short", now)          # T11 of job 26: the Reel's finish publishes it - the door again
    sent = PUB.fb_reel_finish(desc, fid); got = PUB.fb_read(fid)
    rc = compare("facebook", {"description": desc}, got) if got else {"description": [SENT, "the Reel could not be read back"]}
    rc["published"] = [SENT, "the Reel could not be read back"] if not got else [KEPT, "published"] if got.get("published") else [WAITING, "Facebook has not published it yet"]
    rc["ai"] = [SENT, "sent (Facebook shows no field to read it back)"] if "is_ai_generated" in sent else [OFF, "META_AI_LABEL_ON is FALSE"]
    had = ((rec or {}).get("receipts") or {}).get("cover") or []                     # row 42: the Short's own cover, sent once
    rc["cover"] = had if had[:1] == [SENT] else [OFF, "no cover of its own to give: Facebook picks a frame"] if not (cov and S("SHORT_THUMB_ON", bool)) else [SENT, "the Short's own cover"] if PUB.fb_reel_cover(fid, cov) else [OFF, "Facebook did not take the cover: it shows a frame"]
    rc["file"] = [KEPT, f"sha256 {digest[:12]}: the master"]; rc["fit"] = [KEPT, "over 90 s, upright: a page video" if long_up else "3 to 90 s, upright"]
    return fid, sent, got, rc

def _audio_name(): return channel_text(str(S("IG_AUDIO_NAME") or "")).strip()      # the one reader of the cell


def post_bait(fid, path, caption, now=None):
    """Post one film's bait clip to Instagram and Facebook through the one public door and with a receipt per platform (kind bait)."""
    from whatifs import publish as PUB, publicdoor as DOOR
    fid = str(fid); now = now or now_utc(); path = str(path); digest = sha(path); cap = str(caption or "")
    prev = {str(r.get("platform") or ""): r for r in records(fid) if r.get("kind") == "bait"}
    out = {}
    ig = str((prev.get("instagram") or {}).get("native_id") or "")
    if not ig:
        DOOR.ask(fid, "R12", path, "bait", now)
        trial = "SS_PERFORMANCE" if PUB.trial_ok() else ""; audio = _audio_name()
        base = PUB.ig_reel_params(cap, None, None, audio, trial)
        def before_ig(box): _save(fid, "instagram", now, kind="bait", state=SENDING, sent=box, sha=digest, note="baitclip")
        ig = str(PUB.ig_reel(None, cap, video_path=path, audio_name=audio, trial=trial, ref=fid, before=before_ig))
        _save(fid, "instagram", now, kind="bait", native_id=ig, state=DONE, sha=digest, sent=base, note="baitclip")
    out["instagram"] = ig
    fb = str((prev.get("facebook") or {}).get("native_id") or "")
    if not fb:
        DOOR.ask(fid, "R12", path, "bait", now)
        def before_fb(box): _save(fid, "facebook", now, kind="bait", state=SENDING, sent=box, sha=digest, note="baitclip")
        fb = str(PUB.fb_reel(None, cap, video_path=path, ref=fid, before=before_fb))
        _save(fid, "facebook", now, kind="bait", native_id=fb, state=DONE, sha=digest, sent=PUB.fb_reel_finish(cap, fb), note="baitclip")
    out["facebook"] = fb
    return out

# ------------------------------------------------------------------ K65: the whole long film on our Facebook page, once, behind the public door
FB_FILM_TRIES, FB_FILM_RETRY_H, FB_FILM_EARLY_SHOWN = 3, 2, 100      # tries in all; hours between two tries; YouTube's first 48 hours that showed it to fewer people than this send the film early
FB_UPLOAD_MIN, FB_CUTS_FREE, TICK_JOB_MIN, TICK_SET_UP_MIN = 8, 3, 15, 2      # 2 Jan 2027: a film's upload begins only with so many minutes left in the tick; so many uploads a killed job cut off use no try; pipeline.yml's timeout-minutes of the tick, and what its installs take before we run
_TICK_T0 = time.monotonic()
def _tick_left_min():
    """Minutes the tick's job still has, None where this is no tick of GitHub's (a test, a laptop): nothing is stopped there."""
    return TICK_JOB_MIN - TICK_SET_UP_MIN - (time.monotonic() - _TICK_T0) / 60 if os.environ.get("GITHUB_JOB") == "tick" else None

def fb_film_lost(now):
    """One plain line for the dashboard: the newest film that did not reach our Facebook page after its last try, with the reason Facebook gave, for two weeks; "" = none."""
    bad = [r for r in records() if r.get("kind") == "film" and r.get("platform") == "facebook" and r.get("state") == FAILED and str(r.get("note") or "").startswith("try ") and (t := parse_iso(r.get("checked"))) and (now - t).days < 14]
    if not bad: return ""
    r = max(bad, key=lambda x: str(x.get("checked"))); title = next((str(x.get("title") or "") for x in store().rows("Specials") if str(x.get("id")) == str(r.get("id"))), "") or r.get("id")
    return f"The film '{title}' is not on our Facebook page: {FB_FILM_TRIES} tries failed, the last one because of: {str(r['note']).split(': ', 1)[-1][:140]}. It is not tried again. YouTube goes on as before."

_TS_LINE = re.compile(r"^\s*\d{1,2}:\d{2}(:\d{2})?\b")
def _plain_title(t): return " ".join(str(t or "").lower().split())

def _fb_film_text(row):
    """The film's words for the page: its question first, then its own description without the chapters, the Shorts block and any link, last line the channel's name from its cell."""
    from whatifs import publish as PUB
    link = re.compile(r"https?://|\bwww\.|youtu\.?be|youtube\.com", re.I)
    title = " ".join(str(row.get("title") or "").split()); ask = " ".join(str(row.get("premise") or row.get("ask") or "").split())
    ask = " ".join(w for w in ask.split() if not link.search(w)) or title      # READ3: no link stands in the question either (Facebook never carries a YouTube one)
    try: body = str((PUB.yt_read(str(row.get("yt_id") or "")) or {}).get("description") or "")
    except Exception: body = ""
    keep = []
    for ln in body.splitlines():
        t = ln.strip()
        if not t or _TS_LINE.match(t) or link.search(t) or t.lower().startswith("the shorts about"): continue
        if _plain_title(t) not in (_plain_title(ask), _plain_title(title)) and not t.startswith("#"): keep.append(t)
    return "\n".join([ask, *([""] + keep if keep else []), "", "More films on YouTube: " + channel_name()]).strip()

def _fb_film_file(row, wd):
    """(path, "") of the film's kept master, or ("", why) - why "gone" when it is no longer kept anywhere (never rendered again)."""
    from whatifs import publish as PUB
    f = str(row.get("file") or "").strip()
    if f.startswith("drive:"):
        dst = os.path.join(wd, "film.mp4")
        if os.path.exists(dst): return dst, ""
        try: return PUB.drive_download(f[6:], dst), ""
        except PUB.DriveGone: return "", "gone"
    return (f, "") if f and os.path.exists(f) else ("", "gone")

FB_THUMB_MAX = 10 * 1024 * 1024      # K65B: Facebook's thumb field takes a picture up to 10 MB (CONFIRM, as the other K65 facts): a larger one is left off, the film goes without it

def _fb_film_cover(row, wd):
    from whatifs import publish as PUB
    c = str(row.get("cover") or "")
    try:
        p = PUB.drive_download(c[6:], os.path.join(wd, "cover.jpg")) if c.startswith("drive:") else c
        return p if p and os.path.exists(p) and os.path.getsize(p) <= FB_THUMB_MAX else None
    except Exception: return None

def _fb_film_early(row):
    """True when YouTube's first 48 hours showed this film to fewer than FB_FILM_EARLY_SHOWN people (tab Monitor48, v48)."""
    y = str(row.get("yt_id") or "")
    for m in store().rows("Monitor48"):
        if str(m.get("yt_id") or "") == y and str(m.get("v48") if m.get("v48") is not None else "").strip():
            try: return float(m["v48"]) < FB_FILM_EARLY_SHOWN
            except (TypeError, ValueError): return False
    return False

FB_SAME_LENGTH = 0.10      # job 124 (2): a page video of the same title is the film only within so much of the film's own length

def _fb_same_film(v, row):
    """Job 124 (2): is a page video of the same title this film? Only with a length within FB_SAME_LENGTH of the film's own and made no earlier than the film: a Reel or Short of ours, or an older film, with its title is not it."""
    made = parse_iso((row or {}).get("made") or (row or {}).get("ts"))
    try: at = dt.datetime.strptime(str(v.get("created_time") or "").replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")      # Facebook writes +0000
    except ValueError: at = None
    if not (made and at and at >= made): return False
    try: sec = float((row or {}).get("sec") or 0)
    except (TypeError, ValueError): sec = 0.0
    if sec <= 0: return True      # an older row that never kept its length: the time alone (never sent twice is the stronger rule)
    try: return abs(float(v.get("length")) - sec) <= FB_SAME_LENGTH * sec
    except (TypeError, ValueError): return False

def _fb_film_found(fid, now, listed, rec, title, row=None):
    """The film's page video from the page's own list as a DONE record; {} when it is not there. An id of ours first; a title only with the film's length and not made before it (job 124 (2))."""
    want = {_plain_title(title)}
    from whatifs.core import whole_words
    want.add(_plain_title(whole_words(title, 100)))
    mine = str((rec or {}).get("native_id") or ""); box = _js((rec or {}).get("sent"), {}); box = box if isinstance(box, dict) else {}
    hit = next((v for v in listed if (str(v.get("id")) == mine and mine) or (str(v.get("id")) == str(box.get("container") or "x"))), None) \
        or next((v for v in listed if _plain_title(v.get("title")) in want and _fb_same_film(v, row)), None)
    if not hit: return {}
    sent = {"permalink": hit.get("permalink") or ""}
    ours = str(hit.get("id")) in (mine, str(box.get("container") or ""))      # K74: by the id of a send of ours; a title alone = a person put it up, and gets no caption file of ours
    theirs = {} if ours else {"receipts": {"captions": [OFF, "a person put this film up: nothing of ours is written to it"]}}
    _save(fid, "facebook", now, kind="film", native_id=str(hit["id"]), state=DONE, sent=sent, note="found on the page: not sent again", **theirs)
    return {"ok": True, "id": fid, "found": str(hit["id"])}

FB_POST_SCOPE = "pages_manage_posts"
FB_NO_RIGHT = "our Page key has no right to post on the Page (pages_manage_posts)"
_FB_RIGHT_CODE = re.compile(r"['\"]code['\"]\s*:\s*(?:10|190|2\d\d)\b")      # Meta: 10 and 200 to 299 = no permission, 190 = the key's sign-in

def fb_right_look():
    """K74: ask Meta whether our Page key carries the right to post (debug_token, free) and keep the answer in cell FB_POST_RIGHT. No app key = not known, the cell is emptied; no readable answer leaves it."""
    from whatifs import drift as DR, meta_keys as MK
    key, app = env(MK.PAGE), env(MK.APP_ACCESS[MK.PAGE])
    if not key or not app: set_setting("FB_POST_RIGHT", ""); return ""
    code, data = DR._meta_debug(key, app)
    if code == 200 and data.get("is_valid") is True and isinstance(data.get("scopes"), list):
        set_setting("FB_POST_RIGHT", "" if FB_POST_SCOPE in data["scopes"] else "NO")
    return str(S("FB_POST_RIGHT") or "")

def _fb_blocked(now):
    """K74: why the Page cannot be posted to now, "" = nothing known against it. Reading only."""
    from whatifs import meta_keys as MK
    if why := connected("facebook"): return why
    if MK.dead(MK.PAGE, now): return "the Facebook and Instagram key has stopped working"
    if str(S("FB_POST_RIGHT") or "").strip() == "NO": return FB_NO_RIGHT
    held = _js(S("FB_FILM_WAIT"), {})                              # Facebook refused a post for the right: not asked again before "until"
    until = parse_iso(held.get("until")) if isinstance(held, dict) else None
    return str(held.get("why") or "") if until and now < until else ""

def _fb_wait_note(now, why, hold_h=0):
    """K74: the one place the reason stands (cell FB_FILM_WAIT, read by the dashboard): written when it changes, logged once, never mailed; why "" = the film waits no more."""
    held = _js(S("FB_FILM_WAIT"), {}); held = held if isinstance(held, dict) else {}
    if not why:
        if held: set_setting("FB_FILM_WAIT", "")
        return
    same = held.get("why") == why
    if same and not hold_h: return
    set_setting("FB_FILM_WAIT", json.dumps({"why": why, "since": held.get("since") if same else iso(now), **({"until": iso(now + dt.timedelta(hours=hold_h))} if hold_h else {})}))
    if not same: log(f"the whole film waits for our Facebook page: {why}", "INFO")

def _fb_film_later(fid, rec, now, why):
    """Job 124 (1): a film that cannot go this pass (the door, its file, its cover): the reason and the hour on its record, no try used, asked again after FB_FILM_RETRY_H hours."""
    _save(fid, "facebook", now, kind="film", state=RETRY, tries=int((rec or {}).get("tries") or 0), checked=iso(now), note=f"waiting since {iso(now)}: {scrub(why)[:200]}")
    log(f"film {fid}: not sent to Facebook this pass ({scrub(why)[:120]}): asked again in {FB_FILM_RETRY_H} h", "INFO", fid)

FB_ASKED = "asked again, never sent again"      # job 115 (3): the note of a film whose finish call went out and got no answer

def _fb_cuts(rec): return int((re.search(r"cut off (\d+)", str((rec or {}).get("note") or "")) or [0, 0])[1])

def _fb_cover_named(row, wd):
    """Job 124 (1): does the film name a cover that is not here? A cover too large for Facebook is here (the film goes without it by design)."""
    c = str((row or {}).get("cover") or "").strip()
    if not c: return False
    p = os.path.join(wd, "cover.jpg") if c.startswith("drive:") else c
    return not os.path.exists(p)

def fb_film(now=None):
    """K65: ONE public long film (kind setfilm, POSTED) without a record on our Facebook page goes to the page as a page video FB_FILM_AFTER_H hours after it went public (at once when its first 48 hours showed it to fewer than 100 people),
    after the page's own video list was asked (same title = recorded as put up by hand, never sent twice), behind the public door (road R13), three tries two hours apart and then one plain line in the log. Nothing in a pause. Never touches YouTube or Instagram."""
    from whatifs import publish as PUB, publicdoor as DOOR, shown as SHOWN, core
    now = now or now_utc()
    if not S("FB_FILM_ON", bool): return {"ok": False, "skipped": "off"}
    if core.pause_state()[0]: return {"ok": False, "skipped": "paused"}
    road = next(k for k, v in DOOR.ROADS.items() if v == "the whole film on the Facebook page"); hours = float(S("FB_FILM_AFTER_H", float))
    for row, public in sorted(SHOWN.long_films(now), key=lambda x: x[1]):
        fid = str(row.get("id") or ""); title = " ".join(str(row.get("title") or "").split())
        rec = next((r for r in records(fid) if r.get("kind") == "film" and r.get("platform") == "facebook"), None)
        spent = int((rec or {}).get("tries") or 0) >= FB_FILM_TRIES and not ((rec or {}).get("state") == SENDING and _fb_cuts(rec) + 1 <= FB_CUTS_FREE)      # job 124 (3): a last try killed while sending is no try: looked for, then sent
        asked = bool(rec) and rec.get("state") == RETRY and str(rec.get("note") or "").startswith(FB_ASKED)
        box = _js((rec or {}).get("sent"), {}); asked = bool(box.get("container")) and (asked or bool(rec) and rec.get("state") == SENDING); spent = spent and not asked      # job 115 (3): also after the last try, and where the job died in the finish call itself (its video is on record right before it: `before`); without a video on record nothing was finished
        if rec and (rec.get("state") == DONE or str(rec.get("note") or "").startswith("file") or spent): continue
        if (now - public).total_seconds() < hours * 3600 and not _fb_film_early(row): continue
        last = parse_iso(rec.get("checked")) if rec else None
        if last and (now - last).total_seconds() < FB_FILM_RETRY_H * 3600: continue
        if why := _fb_blocked(now):                                                  # K74: asked first: no try is used, nothing is fetched or sent
            _fb_wait_note(now, why); return {"ok": False, "id": fid, "skipped": "facebook", "why": why}
        try: listed = PUB.fb_page_videos()
        except Exception as e:
            if _FB_RIGHT_CODE.search(str(e)): _fb_wait_note(now, FB_NO_RIGHT, PASSING_H); return {"ok": False, "id": fid, "skipped": "facebook", "why": FB_NO_RIGHT}
            log(f"the Facebook page's video list could not be read ({scrub(e)[:120]}): no film is sent this pass", "WARN"); return {"ok": False, "skipped": "list"}
        got = _fb_film_found(fid, now, listed, rec, title, row)
        if got: _fb_wait_note(now, ""); return got
        if asked:      # Facebook itself is asked; only its clear no lets the film be sent again
            try: nid = PUB.reel_out("facebook", box); link = (PUB.fb_read(nid) or {}).get("permalink") or "" if nid else ""
            except Exception as e:
                _save(fid, "facebook", now, kind="film", checked=iso(now)); log(f"film {fid}: its page video waits for Facebook's answer ({scrub(e)[:120]})", "INFO", fid); continue
            if nid:
                _save(fid, "facebook", now, kind="film", native_id=str(nid), state=DONE, sent={"permalink": link}, note="fb_film"); _fb_wait_note(now, "")
                return {"ok": True, "id": fid, "video": str(nid)}
            if int(rec.get("tries") or 0) >= FB_FILM_TRIES:
                _save(fid, "facebook", now, kind="film", state=FAILED, checked=iso(now), note=f"try {rec.get('tries')}: Facebook says it did not go out"); continue
        if (left := _tick_left_min()) is not None and left < FB_UPLOAD_MIN:      # begun now it would be cut off by the end of this job: the next tick, half an hour on, takes it
            log(f"film {fid}: its upload to Facebook waits for the next tick ({left:.0f} minutes left in this one)", "INFO", fid); return {"ok": False, "id": fid, "skipped": "time"}
        wd = os.path.join(WORK, f"{fid}_fbfilm"); os.makedirs(wd, exist_ok=True)
        try: path, why = _fb_film_file(row, wd)
        except Exception as e: path, why = "", f"the file could not be fetched ({type(e).__name__}: {scrub(e)[:80]})"
        if why and why != "gone": _fb_film_later(fid, rec, now, why); continue      # job 124 (1): no try used; asked again after FB_FILM_RETRY_H, the next film goes on
        if why == "gone":
            _save(fid, "facebook", now, kind="film", state=FAILED, note="file gone: the film is not kept any more, never rendered again", tries=FB_FILM_TRIES, checked=iso(now))
            log(f"film {fid}: not sent to Facebook, its file is no longer kept", "INFO", fid); return {"ok": False, "id": fid, "why": "file gone"}
        ok, said = DOOR.may_go_public(fid, road, path or None, "fbfilm", now)
        if not ok: _fb_film_later(fid, rec, now, said); continue                      # job 124 (1): the door's no ends nothing but this film's turn
        cover = _fb_film_cover(row, wd)
        waits = int((re.search(r"cover waits (\d+)", str((rec or {}).get("note") or "")) or [0, 0])[1])
        if cover is None and _fb_cover_named(row, wd) and waits < FB_FILM_TRIES:       # job 124 (1): a cover that is named and cannot be had waits like the file; after so many waits the film goes without it
            _fb_film_later(fid, rec, now, f"cover waits {waits + 1}: its cover could not be fetched"); continue
        cuts = _fb_cuts(rec) + (1 if (rec or {}).get("state") == SENDING else 0)      # still "being sent" two hours later = a killed job, no answer of Facebook's
        n = int((rec or {}).get("tries") or 0) + (0 if (rec or {}).get("state") == SENDING and cuts <= FB_CUTS_FREE else 1); digest = sha(path) if path else ""
        mark = "fb_film" + (f", cut off {cuts}" if cuts else "")
        _save(fid, "facebook", now, kind="film", state=SENDING, tries=n, checked=iso(now), sha=digest, note=mark)
        def before(box): _save(fid, "facebook", now, kind="film", state=SENDING, sent=box, sha=digest, note=mark)
        try:
            vid = PUB.fb_video(path, title, _fb_film_text(row), cover, ref=fid, before=before)
            link = (PUB.fb_read(vid) or {}).get("permalink") or ""
            _save(fid, "facebook", now, kind="film", native_id=str(vid), state=DONE, sha=digest, sent={"permalink": link}, note="fb_film")
            _fb_wait_note(now, "")
            return {"ok": True, "id": fid, "video": str(vid)}
        except Exception as e:
            from whatifs import meta_keys as MK
            if isinstance(e, MK.Rejected) or _FB_RIGHT_CODE.search(str(e)):           # K74: the Page may not post: no try is used, asked again after PASSING_H hours
                _save(fid, "facebook", now, kind="film", state=RETRY, tries=n - 1, checked="", note=f"waiting: {scrub(e)[:160]}")
                _fb_wait_note(now, FB_NO_RIGHT, PASSING_H); return {"ok": False, "id": fid, "skipped": "facebook", "why": FB_NO_RIGHT}
            _fb_wait_note(now, "")
            if isinstance(e, PUB.Unsure):      # ONEPOST: it may be out - the next pass asks Facebook, and no second video is made
                _save(fid, "facebook", now, kind="film", state=RETRY, checked=iso(now), note=f"{FB_ASKED}: {scrub(e)[:160]}")
                log(f"film {fid}: Facebook has not said whether its page video went out: {FB_ASKED}", "WARN", fid); return {"ok": False, "id": fid, "why": scrub(e)[:160]}
            _save(fid, "facebook", now, kind="film", state=RETRY if n < FB_FILM_TRIES else FAILED, note=f"try {n}: {scrub(e)[:160]}")
            if n >= FB_FILM_TRIES: log(f"film {fid}: not on the Facebook page after {n} tries: {scrub(e)[:160]}", "WARN", fid)
            return {"ok": False, "id": fid, "why": scrub(e)[:160]}
    _fb_wait_note(now, "")
    return {"ok": False, "skipped": "nothing due"}

FB_CAPTIONS_TRIES, FB_CAPTIONS_RETRY_H, FB_CAPTIONS_DAYS = 2, 24, 7      # K74: one try, one more the next day; a film sent longer ago than so many days gets none

def _fb_film_srt(fid):
    """The .srt that went to YouTube with this long film (made again from the same kept record), "" when there is none."""
    from whatifs import comicfilm as CF, setfilm as SF, setplan as SPL
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None) or {}
    wd = os.path.join(WORK, f"{fid}_fbsrt"); os.makedirs(wd, exist_ok=True); path = ""
    if row.get("format") in (CF.FORMAT, "hour"):
        try: path = CF._srt(fid, wd)
        except FileNotFoundError: return ""
    elif p := next((x for x in SPL.sets() if x.get("over") == fid), None):
        if SF._back(p, wd, "words"): path = os.path.join(wd, "words.srt")
    return path if path and os.path.isfile(path) and os.path.getsize(path) else ""

def fb_film_captions(now=None):
    """K74: a page video of a whole film of ours gets the film's caption file once Facebook has finished taking it. One try, a second one the next day, then one WARN line. Nothing here holds or sends a film, and no card is made.
    The try is on record before the call, so a job that dies in it has used it. Nothing in a pause or while FB_FILM_ON is FALSE. Returns the ids whose captions were taken."""
    from whatifs import publish as PUB, core
    now = now or now_utc(); out = []
    from whatifs import meta_keys as MK
    if not S("FB_FILM_ON", bool) or connected("facebook") or MK.dead(MK.PAGE, now) or core.pause_state()[0]: return out
    for r in records():
        if r.get("kind") != "film" or r.get("platform") != "facebook" or r.get("state") != DONE or not r.get("native_id"): continue
        fid = str(r.get("id")); had = r["receipts"].get("captions") or [WAITING, "", 0, ""]; state, why, tries, at = (list(had) + ["", "", 0, ""])[:4]
        sent, last = parse_iso(r.get("ts")), parse_iso(at)
        if state != WAITING: continue
        def keep(*v): _save(fid, "facebook", now, kind="film", receipts=dict(r["receipts"], captions=list(v)))
        def refused(why, n):
            keep(REFUSED, why, n, iso(now)); log(f"film {fid}: Facebook did not take its caption file after {n} tries: {why}", "WARN", fid)
        if tries >= FB_CAPTIONS_TRIES: refused(why or "no answer was kept", tries); continue      # the job died in the last try
        if last and (now - last).total_seconds() < FB_CAPTIONS_RETRY_H * 3600: continue
        if not tries and (not sent or (now - sent).total_seconds() >= FB_CAPTIONS_DAYS * 86400): continue
        try:
            if not PUB.fb_read(r["native_id"]).get("published"): continue      # still being taken: no try is used
            path = _fb_film_srt(fid)
        except Exception as e: log(f"film {fid}: its caption file was not fetched ({type(e).__name__}: {scrub(e)[:100]}): asked again later", "INFO", fid); continue
        if not path: keep(OFF, "the film has no caption file", tries, at); continue
        keep(WAITING, why, tries + 1, iso(now))
        ok, said = PUB.fb_captions(r["native_id"], path)
        if ok: keep(SENT, "our own caption file", tries + 1, iso(now)); out.append(fid)
        elif tries + 1 >= FB_CAPTIONS_TRIES: refused(said, tries + 1)
        else: keep(WAITING, said, tries + 1, iso(now)); log(f"film {fid}: Facebook did not take its caption file, one more try tomorrow: {said}", "INFO", fid)
    return out

def fb_film_numbers(now=None):
    """K65: the views and the watch time of our page videos, read with the other Meta numbers (breakout.reels) once a day for 30 days and kept on the film's release row (column plays: views, watch_s, or why they are not known). Never into YouTube's learning numbers."""
    from whatifs import publish as PUB
    now = now or now_utc(); out = []
    for r in records():
        if r.get("kind") != "film" or r.get("platform") != "facebook" or r.get("state") != DONE or not r.get("native_id") or not parse_iso(r.get("ts")): continue
        was = _js(r.get("plays"), {}); was = was if isinstance(was, dict) else {}
        if (now - parse_iso(r["ts"])).total_seconds() > 30 * 86400 or str(was.get("at") or "")[:10] == iso(now)[:10]: continue
        v, t, why = PUB.fb_video_numbers(r["native_id"])
        got = {"views": v if v is not None else "not known", "watch_s": t if t is not None else "not known", "at": iso(now)}
        if v is None and t is None and why: got["why"] = why
        _save(r["id"], "facebook", now, kind="film", plays=got); out.append(r["id"])
    return out

# ------------------------------------------------------------------ helps for reach (whatifs/reachhelps.py makes the file and keeps the record): the one door first, here as for every upright video
def story(platform, row, master_path, cut, before):
    """A story of a Short whose Reel is live. before(box) puts the post on record right before the call that publishes it."""
    from whatifs import publish as PUB, publicdoor as DOOR
    DOOR.ask(row["id"], "R2" if platform == "instagram" else "R3", master_path, "short")
    ai = bool(S("META_AI_LABEL_ON", bool))
    if platform == "facebook": return PUB.fb_story(cut, ai, before)
    cid = PUB.ig_make({"media_type": "STORIES", **({"is_ai_generated": "true"} if ai else {})}, cut)
    before({"container": cid})
    return PUB.ig_publish(cid)

def trial(row, master_path, cut, caption, before):
    """The second opening of a Reel, as a Trial Reel that only people who do not follow see (graduation MANUAL: it never reaches the followers by itself)."""
    from whatifs import publish as PUB, publicdoor as DOOR
    DOOR.ask(row["id"], "R2", master_path, "short")
    cid = PUB.ig_make(PUB.ig_reel_params(caption, None, None, "", "MANUAL"), cut)
    before({"container": cid})
    return PUB.ig_publish(cid)

def publish_made(row, cid, before):
    """A story or second opening whose container Instagram had not worked through: the same container, published once (never made twice)."""
    from whatifs import publish as PUB, publicdoor as DOOR
    DOOR.ask(row["id"], "R2", None, "short")
    before({"container": cid})
    return PUB.ig_publish(cid)

_SEND = {"youtube": _youtube, "instagram": _instagram, "facebook": _facebook}

def connected(platform):
    """'' when the platform can be posted to, else why not (Instagram and Facebook are optional: Meta not connected is no fault)."""
    from whatifs import publish as PUB
    if platform == "youtube": return ""
    if not PUB.meta_ready(): return "Instagram and Facebook are not connected (META_ON, the Meta key)"
    if not FAKE and not str(S("IG_USER_ID" if platform == "instagram" else "FB_PAGE_ID") or "").strip(): return f"no {NAMES[platform].split()[0]} account is connected"
    return ""

PASSING_H = 6                                   # Job 67 part 9 (a): how often a film is tried again whose quick tries met only errors that say nothing against it
META_PASSING = (1, 2, 4, 17, 341, 190, 32, 613, 80001, 80002)          # Meta's Graph API: its temporary codes 1, 2, 4, 17 and 341 (as its error-handling page names them), and 190, its dead sign-in
_PASSING_RX = re.compile(r"(?:^|\s)(?:401|408|429|5\d\d)(?::|\s+Server Error|\s*$)")
_WAITS_RX = re.compile(r"^waiting: since (\S+), last try (\S+), again every \d+ h: ")

def _passing(e):
    """Job 67 part 9 (a): does this error say nothing against the film? No connection, a time-out, 401 (a dead sign-in), 408, 429, 5xx, Meta's temporary codes."""
    import requests
    from whatifs import core as C
    if isinstance(e, (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError, ConnectionError, TimeoutError, C.GoogleSignInDead)): return True
    s = str(e); return bool(_PASSING_RX.search(s)) or any(int(c) in META_PASSING for c in re.findall(r"['\"]code['\"]\s*:\s*(\d+)", s)) or bool(re.search(r"['\"]error_subcode['\"]\s*:\s*2207042\b", s))

def _waits(rec):
    """(since, last try) of a record that waits out errors that say nothing against its film; (None, None) else."""
    m = _WAITS_RX.match(str((rec or {}).get("note") or "")); return (parse_iso(m.group(1)), parse_iso(m.group(2))) if m else (None, None)

def _waiting(since, last, e):
    return f"waiting: since {iso(since)}, last try {iso(last)}, again every {PASSING_H} h: {scrub(e)[:180]}"

def _later_out(sid, platform, since):
    """Job 67 part 9 (c): did the platform take a film of ours meanwhile, one handed to Publishing after this one began to wait? Then the fault is this film's."""
    try: return any(r.get("platform") == platform and r.get("id") != sid and _out(r) and (parse_iso(r.get("ts")) or since) > since for r in records())
    except Exception: return False

def _file_out(platform, digest, sid):
    """C2: the native id of this very file already out on this platform under another Short's record, or "" - the same file never goes out twice there."""
    if not digest: return ""
    return next((str(r.get("native_id") or "") for r in records() if r.get("platform") == platform and str(r.get("id") or "") != str(sid) and str(r.get("sha") or "") == str(digest) and _out(r)), "")

META_WAIT = "Waiting for the Facebook and Instagram key to work again"
META_SKIPPED = "Left out after the key was replaced. Only the two newest waiting posts go out."
CAROUSEL_WAIT = "WAITING (Meta key)"


def _meta_pending(rec):
    return (rec or {}).get("state") not in FINAL and "meta_key" in ((rec or {}).get("receipts") or {})


META_GONE_D = 3      # job 124 (6): a Meta key dead for longer than so many days counts as off

def _meta_gone(sid, now):
    """Job 124 (6): are Instagram and Facebook BOTH off for this Short: not connected, or their key dead for more than META_GONE_D days (its end date, or this Short's wait for it, that long ago)?"""
    recs = {r["platform"]: r for r in records(sid)}; end = MK.ends_at(MK.row_for(MK.PAGE)); far = now - dt.timedelta(days=META_GONE_D)
    def off(p):
        if connected(p): return True
        if not MK.dead(MK.PAGE, now, p): return False
        since = parse_iso((recs.get(p) or {}).get("ts")) if _meta_pending(recs.get(p)) else None
        return bool(end and end <= far) or bool(since and since <= far)
    return off("instagram") and off("facebook")

def _wait_for_meta(sid, platform, rec, now):
    receipts = dict((rec or {}).get("receipts") or {}, meta_key=[WAITING, META_WAIT])
    _save(sid, platform, now, state=RETRY, note=META_WAIT, receipts=receipts)
    return RETRY


def _trim_meta_backlog(now):
    """Keep the newest two unsent posts per destination, including Instagram carousels."""
    st = store()
    waiting = [r for r in records() if r.get("platform") != "youtube" and _meta_pending(r) and not _out(r)]
    carousels = [r for r in st.rows("Carousels") if r.get("status") == CAROUSEL_WAIT]
    if not waiting and not carousels:
        return
    made = {r["id"]: r.get("made") or r.get("ts") for r in st.rows("Specials") if r.get("id")}
    for platform in ("instagram", "facebook"):
        if MK.dead(MK.PAGE, now, platform): continue      # job 107 (2): a platform that still waits keeps what waits for it
        reels = [(made.get(r["id"]) or r.get("ts") or "", r["id"], False, r)
                 for r in waiting if r["platform"] == platform]
        slides = [(r.get("ts") or "", r["episode_id"], True, r) for r in carousels] if platform == "instagram" else []
        older = sorted(reels + slides, key=lambda item: item[:3], reverse=True)[2:]
        skipped = 0
        for _, sid, carousel, row in older:
            if not carousel and _busy([row], now):
                continue
            if carousel:
                st.update("Carousels", "episode_id", sid, {"status": "SKIPPED (Meta key)"})
            else:
                _save(sid, platform, now, state=SKIPPED, note=META_SKIPPED,
                      receipts={"meta_key": [SKIPPED, META_SKIPPED]})
            skipped += 1
        if skipped:
            log(f"{NAMES[platform].split()[0]}: {skipped} older waiting posts left out after the key was replaced.")


def _one(platform, row, path, digest, cov, pr, tx, rec, now):
    """Send (or finish) ONE platform's release of a Short and write its record. Never raises: a failure is a record."""
    sid = row["id"]; tries = int(float((rec or {}).get("tries") or 0))
    try:
        why = connected(platform)
        if why and not (rec or {}).get("native_id"): _save(sid, platform, now, state=OFF, note=why); return OFF
        bad = fit(platform, pr)
        if bad and not (rec or {}).get("native_id"):                                 # the file does not fit this platform: it is not sent there, and never cut to fit
            _save(sid, platform, now, state=SKIPPED, note="; ".join(bad)[:300], receipts={"fit" if platform != "youtube" else "short": [SKIPPED, "; ".join(bad)[:200]]}); return SKIPPED
        if platform != "youtube" and MK.dead(MK.PAGE, now, platform):      # job 107 (2): the whole key, or this platform's own calls
            return _wait_for_meta(sid, platform, rec, now)
        if platform != "youtube": rec = _ask_reel(platform, sid, rec, now)            # ONEPOST: sent before and no answer kept - asked first
        if platform != "youtube" and not _out(rec):                                   # C2: the same file (its hash) already out there under another record: never sent twice on one platform
            there = _file_out(platform, digest, sid)
            if there: _save(sid, platform, now, state=SKIPPED, note=f"the same file is already on {NAMES[platform]} as {there}: never sent twice there"); return SKIPPED
        last = _waits(rec)[1]                                                          # Job 67 part 9 (a): the channel was asked first (_look_for, _ask_reel); sent again only every PASSING_H hours
        if last and not _out(rec) and (now - last).total_seconds() < PASSING_H * 3600: _save(sid, platform, now, state=RETRY, note=rec.get("note")); return RETRY
        nid, sent, got, rc = _SEND[platform](row, path, digest, cov, tx, rec, now)
        stt = state_of(rc)
        _save(sid, platform, now, native_id=nid, state=stt, sha=digest, sent=sent, got=got, receipts=rc, tries=tries + (0 if (rec or {}).get("native_id") else 1),
              note="; ".join(f"{k}: {v[1]}" for k, v in rc.items() if v[0] in BAD + (WAITING,))[:300])
        REACH.released(sid, platform, stt, now)
        return stt
    except Exception as e:
        if platform != "youtube" and (isinstance(e, MK.Rejected) or re.search(r"['\"]code['\"]\s*:\s*190\b", str(e))):
            MK.mark_dead(MK.PAGE, platform=platform)      # job 107 (2): only the platform whose call was refused waits
            return _wait_for_meta(sid, platform, rec, now)
        if type(e).__name__ == "Refused":        # T11 of job 26: the door to the public said no - not a try, nothing sent; asked again at the next pass
            _save(sid, platform, now, state=RETRY, tries=tries, note=f"held at the door: {scrub(e)[:200]}"); return RETRY
        if type(e).__name__ == "Unsure":         # ONEPOST: the platform has not said whether it is out - it waits and is asked at the next pass; the question is no try (_mark counted the sending)
            _save(sid, platform, now, state=RETRY, note=f"waiting: {scrub(e)[:200]}", sent=_waits_since(sid, platform, now)); log(f"release of {sid} to {NAMES[platform]} waits: {scrub(e)[:160]}", "WARN", sid); return RETRY
        if type(e).__name__ in ("QuotaHeld", "WrongChannel", "ByHand"):      # v12 DRIFT S7 step 22: YouTube's quota is used up - the try is not counted; settle tries again on a later tick, after the reset
            _save(sid, platform, now, state=RETRY, tries=tries, note=f"waiting: {scrub(e)[:200]}"); log(f"release of {sid} to {NAMES[platform]} waits: {scrub(e)[:160]}", "WARN", sid); return RETRY
        tries += 1; most = max(1, S("RELEASE_TRIES_MAX", int)); since = _waits(rec)[0]
        if tries >= most and _passing(e):        # Job 67 part 9 (a): an error that says nothing against the film is no counted try once the quick tries are used up: it waits, tried again every PASSING_H hours
            if not _later_out(sid, platform, since or now):
                _save(sid, platform, now, state=RETRY, tries=most - 1, note=_waiting(since or now, now, e)); log(f"release of {sid} to {NAMES[platform]} waits ({scrub(e)[:120]}): tried again in {PASSING_H} h", "WARN", sid); return RETRY
            e = RuntimeError(f"{NAMES[platform]} took a later film of ours meanwhile, so it is this film: {scrub(e)[:150]}")      # (c): it ends, and he is told (the memo of a film that never went up)
        stt = FAILED if tries >= most else RETRY
        _save(sid, platform, now, state=stt, tries=tries, note=f"try {tries}: {scrub(e)[:200]}")
        log(f"release of {sid} to {NAMES[platform]} failed (try {tries}): {scrub(e)[:160]}", "WARN", sid); return stt

# ------------------------------------------------------------------ two films of ours never go public close together (FOLLOW2 row 1, 23 Dec 2026)
def outs(sid="", recs=None, long=True):
    """[(id, when)], a long video with no id: when every film of ours but `sid` went public or will. A Short: its minute on tab HD_Wait when it went up private (still waiting for HD =
    its upload; one that stays private never counts), else the ladder's clock, else the upload ledger's row (a job cut off between the two). A long video (not when long is False): its public time or its slot. Only films that are or will be
    public count, so a wait for them always ends. A long film is also a row of tab Specials of kind setfilm that is posted; with long=False none of those either."""
    from whatifs import hdgate as HG, ladder as LAD, publish as PUB
    st = store(); recs = _others(sid) if recs is None else recs
    up = {r.get("yt_id"): r.get("public_at") or r.get("ts") for r in st.rows(PUB.LEDGER)}; up.update({r.get("yt_id"): r["posted"] for r in LAD.rows() if r.get("posted")})
    up.update({r.get("vid"): r.get("public_at") if r.get("state") in (HG.PUBLIC, HG.CAP) else r.get("uploaded") if r.get("state") == HG.WAITING else "" for r in st.rows(HG.TAB)})
    sent = {str(r.get("id")) for r in recs if _out(r)} | {str(sid)}; hand = [(str(r.get("id")), r["posted"]) for r in LAD.rows() if r.get("posted") and str(r.get("id")) not in sent]      # 24 Dec 2026: put up by hand, so no record of ours sent it
    ts = [(str(r.get("id")), up.get(r["native_id"])) for r in recs if _out(r)] + hand + [("", e.get("public_at") or e.get("slot_et")) for e in (st.rows("Episodes") if long else []) if str(e.get("yt_id") or "").strip() and e.get("status") in ("SCHEDULED", "LIVE", "LIVE1")]
    films = _long_films(); had = {i for i, _x in ts} | {str(sid)}
    if long:
        from whatifs import comicfilm as CF
        at = CF.hours()      # 27 Dec 2026: a long film goes up days before its hour; the distance is kept from the hour
        ts += [(i, at.get(i) or up.get(r["yt_id"], r.get("ts"))) for i, r in films.items() if i not in had and str(r.get("yt_id") or "").strip() and r.get("status") == "POSTED"]
        ts += [(i, at.get(i)) for i, r in films.items() if i not in had and r.get("status") == CF.SENDING]      # K79: its upload is under way or its answer lost: it may be up for its hour (a private one has none)
    try:
        bait_done = set()
        for r in records():
            bid = str(r.get("id") or "")
            if str(r.get("kind")) != "bait" or bid == str(sid) or not _out(r) or bid in bait_done: continue
            sent = _js(r.get("sent"), {}); at = parse_iso(sent.get("at") if isinstance(sent, dict) else "") or parse_iso(r.get("ts"))
            if at: ts.append((bid, at)); bait_done.add(bid)
    except Exception: pass
    return [(i, t) for i, x in ts if (long or i not in films) and (t := parse_iso(x))]

def _long_films(): return {str(r.get("id")): r for r in store().rows("Specials") if r.get("kind") == "setfilm"}

def gap_to(hit):
    """The desk, 24 Dec 2026: a hit's follow-up stands beside the film of the day. {hit} = is the Short one that follows a hit? Returns f(id) = the hours it keeps from that film of ours: PUBLIC_GAP_H from a Short of its own
    kind, makeup.OWED_GAP_MIN_H from a Short of the other kind, LONG_SHORT_GAP_H from a long film (an older long video has no id)."""
    from whatifs import makeup as MU, shorts2 as SH
    h = S("PUBLIC_GAP_H", float); hits = {str(r.get("id")) for r in SH._rows() if SH.tells(r)}; films = _long_films(); lg = S("LONG_SHORT_GAP_H", float)
    return lambda i: lg if not i or i in films else h if (i in hits) == bool(hit) else min(h, float(MU.OWED_GAP_MIN_H))

SCENE_GAP_H = 5.0      # so many hours between two scene Shorts of two long films: the same hours as the cells for 25 films a month (PUBLIC_GAP_H, SHORT_DAY_H), so neither fights the other
EVENING_ET = (17, 22)      # the better hours of an American evening: then the Short of the newest film goes first

def _scene_gap(sid, now):
    """1 Jan 2027: two scene Shorts of two DIFFERENT long films keep SCENE_GAP_H hours from each other, not the PUBLIC_GAP_H / SHORT_DAY_H of two films: three Shorts out of each of 25 films are 75 a month, and one in 20 hours lets out 36. It held only
    while more than one waited, and the practice life of 1 Jan showed that then the second never comes: each Short went out 2 to 5 days after its film. SHORTS_DAY_MOST a day and one a day of the same film stand as they are; a hit's follow-up keeps its own hours. f(id, hours) = the hours that hold between this Short and that film of ours."""
    from whatifs import scenecut as SC, shorts2 as SH
    film = {str(r.get("id")): SC.scene_of(r) for r in SH._rows()}; mine = film.get(str(sid))
    if not mine: return lambda i, h: h
    return lambda i, h: min(h, SCENE_GAP_H) if film.get(str(i)) and film[str(i)] != mine else h

def _evening_first(order, made, now):
    """The waiting Shorts [(id, records)] in their order, the one made first in front; in EVENING_ET the scene Shorts change places among themselves: the newest film's first. Every other hour is the older ones', so none waits for ever."""
    from whatifs import manage as MG, scenecut as SC, shorts2 as SH
    if not EVENING_ET[0] <= now.astimezone(MG.ET).hour < EVENING_ET[1]: return order
    film = lambda x: SC.scene_of(made.get(x[0]) or {}); at = [n for n, x in enumerate(order) if film(x) and not SH.tells(made.get(x[0]) or {})]
    out = list(order)
    for n, x in zip(at, sorted((order[n] for n in at), key=film, reverse=True)): out[n] = x
    return out

def _hits(sid):
    from whatifs import shorts2 as SH
    return SH.tells(_short_row(sid) or {})

def _others(sid): return [r for r in records() if r.get("platform") == "youtube" and r.get("id") != sid]

FOLLOW_GAP_H = 20      # JOB K45b: the follow-up of a winning scene Short is never sent closer than this to any other post of ours, whatever PUBLIC_GAP_H says

def _follow_up(sid): return "follow_up=" in str((_short_row(sid) or {}).get("turns") or "")

def _near(sid, now):
    """Did another film of ours go public less than PUBLIC_GAP_H hours ago (gap_to: a hit's follow-up and the film of the day fewer), does one within them, or is one being sent right now? A tab that cannot be read holds nothing."""
    h = S("PUBLIC_GAP_H", float); follow = _follow_up(sid)
    if follow: h = max(h, FOLLOW_GAP_H)
    if h <= 0: return False
    try:
        recs = _others(sid); gap = (lambda _i: h) if follow else gap_to(_hits(sid))      # a follow-up: the same hours from a long film and from any Short
        sc = (lambda _i, g: g) if follow else _scene_gap(sid, now)
        return bool(_busy(recs, now)) or any(abs((now - t).total_seconds()) < sc(i, gap(i)) * 3600 for i, t in outs(sid, recs))
    except Exception as e: log(f"release: {sid}: when our other films went public was not read ({scrub(e)[:120]}): it is {'kept back' if follow else 'not held up'}", "WARN", sid); return follow

def day_h(): return S("SHORT_DAY_H", float)      # shipped 20: a day between two stories, a little less, so that tomorrow's hour of the slot is free again
def _same_day(sid, now):
    """24 Dec 2026, one film a day: a story of which nothing is out yet waits while another Short of ours went public less than DAY_H hours ago or will within them. After a rest the waiting ones go out day by day.
    A hit's follow-up stands beside the film of the day: each kind waits for its own only."""
    from whatifs import shorts2 as SH2, storyshort as ST
    try:
        row = _short_row(sid) or {}
        if not str(row.get("slate") or "").startswith(ST.MARK): return False
        all_ = outs(sid, long=False); h = day_h(); hits = {str(r.get("id")) for r in SH2._rows() if SH2.tells(r)}
        if S("STORY_FILMS_AHEAD", int) > 0 and not SH2.tells(row):      # with a stock the films wait here and not at the maker: evenly over the month; the next film of a hit does not
            h = max(h, SH2.even_out(now, [t for i, t in all_ if i not in hits]))
        from whatifs.notify import IST
        from whatifs import scenecut as SC
        skipped = {str(r.get("id")) for r in records() if r.get("platform") == "youtube" and r.get("state") == SKIPPED}      # K79: also one kept off YouTube that day (monday.off_youtube)
        no_yt = {str(r.get("id")) for r in SH2._rows() if SC.no_youtube(r) or str(r.get("id")) in skipped} - {str(sid)}      # Job 105: a piece with no YouTube turn has no yt_id and is still a post of ours
        ig = {}
        for r in (records() if no_yt else []):
            if str(r.get("id")) in no_yt and r.get("platform") != "youtube" and _out(r) and (t := parse_iso(r.get("ts"))): ig[str(r["id"])] = min(ig.get(str(r["id"]), t), t)
        day = all_ + [(i, t) for i, t in ig.items() if i not in {j for j, _t in all_}]      # one post a piece: the time of its first platform
        if lid := SC.scene_of(row):      # two scenes of one long film never go out on the same day
            same = {str(r.get("id")) for r in SH2._rows() if SC.scene_of(r) == lid}
            if any(i in same and t.astimezone(IST).date() == now.astimezone(IST).date() for i, t in day): return True
        if sum(1 for _i, t in day if t.astimezone(IST).date() == now.astimezone(IST).date()) >= S("SHORTS_DAY_MOST", int): return True      # shipped 3 (2 Jan 2027: three Shorts out of each of up to 25 films)
        sc = _scene_gap(sid, now)
        return any(abs((now - t).total_seconds()) < sc(i, h) * 3600 for i, t in day if (i in hits) == SH2.tells(row))
    except Exception as e: log(f"release: {sid}: when our other Shorts went public was not read ({scrub(e)[:120]}): it is not held up", "WARN", sid); return False

# ------------------------------------------------------------------ D9's run: one Short, three native uploads, a receipt for every row
def _his(sid, why):
    """QUIET1: a person is putting this Short up himself: it waits for him, and shorts2.posted_by_hand sees it once it is public. Instagram and Facebook follow then, as after every film he posts."""
    from whatifs import shorts2 as SH
    store().update("Specials", "id", sid, {"status": SH.HAND_WAITS}); log(f"Short {sid}: {scrub(why)[:160]}", "INFO", sid)
    return {"id": sid, "waiting": "a person puts it up", "states": {}}

def _release(sid, path, cov, now):
    from whatifs import launch as LA, ladder as LAD, publish as PUB
    st = store(); row = _short_row(sid)
    if not row: raise RuntimeError(f"{sid} is not a standalone Short on record")
    if not str(row.get("made") or "").strip(): raise RuntimeError(f"{sid} was never made: there is nothing to release")
    recs = _fresh(sid)
    if _busy(recs.values(), now): return _left_alone(sid, row)
    if PUB.old_channel_film(row): return _keep_old_channel(sid, now)
    if (recs.get("youtube") or {}).get("state") == SENDING and not _out(recs["youtube"]):      # its run died: is it on the channel already?
        try: _look_for(row, recs["youtube"], now)
        except PUB.ByHand as e: return _his(sid, e)
        except Exception as e:
            log(f"Short {sid} waits: an earlier run died while sending it and YouTube could not be asked whether it went up ({scrub(e)[:160]})", "WARN", sid)
            return {"id": sid, "waiting": "YouTube could not be asked whether an earlier try went up; it is asked again by itself", "states": {}, "yt_id": str(row.get("yt_id") or "")}
    if not any(str(r.get("native_id") or "").strip() for r in records(sid)):        # LIST D (D2): nothing of it is out yet - the release rule is asked NOW, by every path
        why = rule(sid)                                                    # (a Short already up somewhere went out under the rule: finishing it sends no new Short)
        if why: _refuse(sid, why, now, word=str(row.get("checks") or "").strip().lower().startswith(WORD)); return {"id": sid, "refused": why, "states": {}}
    from whatifs import handback as HB, publicdoor as DOOR, shorts2 as SH
    if not HB.program("short", "private" if HB.drafted(sid) else None) and not _out(recs.get("youtube")) and not DOOR.hand_vid(sid) and not str(row.get("yt_id") or "").strip():      # 2 Jan 2027: whoever would upload and may not hands over, whatever kind it is and whoever let it out (a tap of his, the queue, a hand-over): its card comes with the film judge's yes (shorts2.hand_cards)
        st.update("Specials", "id", sid, {"status": SH.HAND_WAITS}); log(f"Short {sid}: a person puts it up, no program uploads", "INFO", sid)
        return {"id": sid, "waiting": "a person puts it up: its card comes when the film judge has passed it", "states": {}}
    queue(sid, now)
    if not LA.uploads_open():
        st.update("Specials", "id", sid, {"status": "UPLOAD_WAITING (uploads are not confirmed open)"})
        return {"id": sid, "waiting": "uploads are not confirmed open", "states": {}}
    from whatifs.manage import paused                                               # AF-L1 (ruling a): a pause (PAUSED or PAUSED_UNTIL) stops every Short - his Approve and a job in flight too
    if paused():                                                                    # queued above: the record stays QUEUED and settle sends it at the first tick after the pause
        st.update("Specials", "id", sid, {"status": "UPLOAD_WAITING (the pipeline is paused)"})
        return {"id": sid, "waiting": "the pipeline is paused", "states": {}}
    why = _off_the_row(row, now)
    if why: st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}, "yt_id": str(row.get("yt_id") or "")}
    row = _short_row(sid) or row; have = {r["platform"]: r for r in records(sid)}; states = {}
    from whatifs import storycold as COLD, storyshort as ST
    why = PUB.story_waits() if ST.told(row) and not _out(have.get("youtube")) else ""      # 24 Dec 2026: no story to a channel that is not marked as ours, nor to another platform meanwhile; no try is counted, and `shut_out` counts it
    if PUB.old_channel_film(row): return _keep_old_channel(sid, now)
    if why:
        if (have.get("youtube") or {}).get("state") not in FINAL: _save(sid, "youtube", now, state=RETRY, note=f"waiting: {why}")
        st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}}
    # row 26 (T1): it stays QUEUED, as for the hours between two films
    rests = COLD.resting(now)
    if rests and not any(map(_out, have.values())):
        why = f"posting rests until {rests:%d %b}"; st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}}
    follow = _follow_up(sid)      # JOB K45b: a follow-up is kept back from YouTube even when another platform has it already
    if (not any(map(_out, have.values())) or follow and not _out(have.get("youtube"))) and _near(sid, now):      # it stays QUEUED, no try is counted: settle asks again at every tick
        why = (f"a follow-up keeps {max(FOLLOW_GAP_H, S('PUBLIC_GAP_H', float)):g} h from every other post of ours" if follow else f"another film of ours went public less than {S('PUBLIC_GAP_H', float):g} h ago")
        st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}}
    if not any(map(_out, have.values())) and _same_day(sid, now):
        why = "one film a day: it goes out on the next"; st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}}
    from whatifs import scenecut as SC
    if not any(map(_out, have.values())) and (wait_sc := SC.post_wait(row, now)):
        st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({wait_sc})"}); return {"id": sid, "waiting": wait_sc, "states": {}}
    from whatifs import shown as SHOWN; may, why = (True, "") if any(map(_out, have.values())) else SHOWN.may_follow(now)      # row B8 (24 Dec 2026): the first films of a new channel wait for each other
    if not may: st.update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"}); return {"id": sid, "waiting": why, "states": {}}
    try: path, digest = master(row, path)
    except Unread as e:                                                             # K2 (S1): one bad moment of Drive's costs no platform: what is not out yet waits, no try is counted
        if _busy(_fresh(sid).values(), now): return _left_alone(sid, row)
        for p in PLATFORMS:
            rec = have.get(p) or {}
            if not str(rec.get("native_id") or "").strip() and rec.get("state") not in FINAL: _save(sid, p, now, state=RETRY, note=str(e)[:300])
        if not any(str(r.get("native_id") or "").strip() for r in have.values()): st.update("Specials", "id", sid, {"status": "UPLOAD_WAITING (Google Drive could not be read)"})
        log(f"Short {sid} waits: {e}", "WARN", sid)
        return {"id": sid, "waiting": "Google Drive could not be read; it is tried again by itself", "states": {p: (have.get(p) or {}).get("state") or RETRY for p in PLATFORMS}, "yt_id": str(row.get("yt_id") or "")}
    except Exception as e:                                                          # no master, or not THE master: nothing is sent anywhere, and it is on record
        if _busy(_fresh(sid).values(), now): return _left_alone(sid, row)
        for p in PLATFORMS:
            if not (have.get(p) or {}).get("native_id"): _save(sid, p, now, state=FAILED, note=f"no master to send: {scrub(e)[:200]}")
        st.update("Specials", "id", sid, {"status": "UPLOAD_FAILED (the master file could not be used)"})
        log(f"release of {sid} refused: {scrub(e)[:200]}", "ERROR", sid)
        return {"id": sid, "states": {p: FAILED for p in PLATFORMS}, "yt_id": str(row.get("yt_id") or ""), "receipts": {}}
    from whatifs import publicdoor as DOOR; fresh = not any(map(_out, have.values()))
    y = have.get("youtube") or {}
    if fresh or (not _out(y) and y.get("state") not in FINAL):      # 24 Dec 2026, A SHEET PUT BACK to an older copy of itself does not know what went out since: the channel is asked before the first send (two quota units a film), also when only Instagram has it so far
        try: seen = _look_for(row, y, now)
        except PUB.ByHand as e: return _his(sid, e)
        except Exception as e:
            from whatifs import core as C, preflight as PF
            log(f"Short {sid} waits: YouTube could not be asked whether it is on the channel already ({scrub(e)[:160]})", "WARN", sid); rec = have.get("youtube") or {}
            if isinstance(e, C.GoogleSignInDead): PF.signin_dead(e)                 # told by whoever meets it first
            if rec.get("state") not in FINAL: _save(sid, "youtube", now, state=RETRY, note=f"waiting: {scrub(e)[:200]}")      # no try is counted; `shut_out` counts it: two such films hold the next one back and are told
            st.update("Specials", "id", sid, {"status": "UPLOAD_WAITING (YouTube could not be asked)"})
            return {"id": sid, "waiting": "YouTube could not be asked whether it is on the channel already; it is asked again by itself", "states": {}, "yt_id": str(row.get("yt_id") or "")}
        have = {r["platform"]: r for r in records(sid)}
        if fresh and _out(have.get("youtube")) and (seen or not DOOR.hand_vid(sid)):      # seen: everyone sees it, so an older Sheet forgot it; a private one that a person put up is still to be opened
            for p in PLATFORMS:
                if _out(have.get(p)): continue
                if seen and DOOR.hand_vid(sid) and not connected(p): _save(sid, p, now, sent={ASKED: iso(now)})      # an older Sheet, or a person who was quicker than the queue: _there asks
                else: _save(sid, p, now, state=SKIPPED, note="its YouTube Short was found on the channel, so this one went out with it: it is not sent a second time")
            have = {r["platform"]: r for r in records(sid)}
    if not MK.dead(MK.PAGE, now):
        _trim_meta_backlog(now)
        have = {r["platform"]: r for r in records(sid)}
    wait = _there(row, have, now); have = {r["platform"]: r for r in records(sid)}
    held = _door(sid, row, path, have, now)                                        # T11 of job 26 (R1-R3): the one door to the public, asked before ANY platform is sent
    if held: return {"id": sid, "held": held, "states": {p: (have.get(p) or {}).get("state", "") for p in PLATFORMS}, "yt_id": str(row.get("yt_id") or "")}
    if ST.told(row) and fresh and (not _out(have.get("youtube")) or DOOR.hand_vid(sid)): row = COLD.after_rest_title(row)
    if fresh and not _out(have.get("youtube")): row = SC.free_title(row, now)      # 1 Jan 2027: others may have its title by now
    cov = cover(row, cov); pr = probe(path); tx = REACH.held(texts(row))          # HASHTAGS LATER: a Short goes up without its hashtags while HASHTAGS_AFTER_H > 0
    mark, have = _claim(sid, digest, now)                                           # SENDING on record before the first upload: the other job (his tap, the tick) leaves it alone
    if mark is None: return _left_alone(sid, row)
    from whatifs import lastday as LD, monday as MON
    from whatifs.org import risk as RISK
    from whatifs import scenecut as SC
    no_yt = SC.no_youtube(row) and not _meta_gone(sid, now)      # Job 88: a film's third piece goes to Instagram and Facebook only; YouTube has the best two (job 124 (6): unless both are off, then YouTube takes it)
    if SC.no_youtube(row) and not no_yt and (have.get("youtube") or {}).get("state") == SKIPPED and not _out(have.get("youtube")): have.pop("youtube", None)      # its earlier skip was for Instagram and Facebook's sake
    for p in PLATFORMS:
        rec = have.get(p)
        if p == "youtube" and no_yt and not _out(rec):
            if (rec or {}).get("state") != SKIPPED: _save(sid, p, now, state=SKIPPED, note="a film's piece beyond its best two: Instagram and Facebook only")
            states[p] = SKIPPED; continue
        if mark and not _out(rec) and (rec or {}).get("state") not in FINAL and not _ours(sid, p, mark): return _left_alone(sid, row)      # another run took it over (this one hung for more than SENDING_H)
        if p == "youtube" and not _out(rec) and (rec or {}).get("state") not in FINAL and (until := LD.strike_until(now)):
            _save(sid, p, now, state=RETRY, note=f"waiting: YouTube strike upload stop until {LD.day_words(until)}"); states[p] = RETRY; continue
        if p == "youtube" and not _out(rec) and (rec or {}).get("state") not in FINAL and RISK.probe_full(sid, now):
            _save(sid, p, now, state=RETRY, note="waiting: one test film is being watched for 48 hours"); states[p] = RETRY; continue
        if p in wait and wait[p] == META_WAIT:
            states[p] = _wait_for_meta(sid, p, rec, now)
            continue
        if p in wait: _save(sid, p, now, state=RETRY, note=wait[p]); states[p] = RETRY; continue
        if p == "youtube" and not _out(rec) and (rec or {}).get("state") not in FINAL and (off := MON.off_youtube(row)):      # 1 Jan 2027: a film's second Short while YouTube shows ours to nobody
            _save(sid, p, now, state=SKIPPED, note=off); states[p] = SKIPPED; continue
        if rec and rec.get("state") in FINAL: states[p] = rec["state"]; continue
        try: mp, md = (path, digest) if p == "youtube" else master_for(row, p, path)      # K85: Instagram and Facebook get their own file where one was made
        except Unread as e: _save(sid, p, now, state=RETRY, note=f"waiting: {scrub(e)[:120]}"); states[p] = RETRY; continue
        states[p] = _one(p, row, mp, md, cov, pr, tx, rec, now)
    recs = {r["platform"]: r for r in records(sid)}; yt = str((recs.get("youtube") or {}).get("native_id") or "")
    was = str(row.get("yt_id") or "")
    st.update("Specials", "id", sid, {"yt_id": yt, "ig": str((recs.get("instagram") or {}).get("native_id") or ""), "fb": str((recs.get("facebook") or {}).get("native_id") or ""),
                                      "status": "POSTED" if yt or no_yt and any(_out(recs.get(p)) for p in PLATFORMS) or (recs.get("youtube") or {}).get("note") == MON.NOT_HERE and any(map(_out, recs.values())) and all((recs.get(p) or {}).get("state") in FINAL + (OPEN,) for p in PLATFORMS) else f"UPLOAD_WAITING ({str((recs.get('youtube') or {}).get('note') or 'YouTube')[:80]})"})
    if yt and not was:
        gated_wait = True
        try:
            from whatifs import hdgate as HG
            from whatifs import handback as HB
            hrow = HG.row(yt); gated_wait = HB.is_draft(sid) or bool(hrow and hrow.get("state") not in (HG.PUBLIC, HG.CAP))
        except Exception: gated_wait = True        # unread: not judged public this pass (hdgate.go_public stamps the clock when it opens the film)
        if not gated_wait: LAD.went_public(sid, yt, now)                                                # the ladder's clock starts when the Short really went public, not when its file went up private
        try: RISK.mark_probe_sent(yt, now)
        except Exception as e: log(f"risk probe mark failed: {scrub(e)[:120]}", "WARN")
    return {"id": sid, "states": states, "yt_id": yt, "receipts": {p: (recs.get(p) or {}).get("receipts") or {} for p in PLATFORMS}}

def _keep_old_channel(sid, now):
    why = "the Short was made for the previous YouTube channel"
    _refuse(sid, why, now)
    return {"id": sid, "refused": why, "states": {}}

ON_ROW = "its line here was gone; the film's own row names it"
def _off_the_row(row, now):
    """24 Dec 2026: what is out stands on the film's own row too (yt_id, ig, fb). A line of this tab that was wiped by hand is written again and that platform is never sent a second time. An address no upload of ours made is a person's:
    _typed. Returns why the film waits, "" = go on."""
    from whatifs import publish as PUB, publicdoor as DOOR, shorts2 as SH
    recs = {r["platform"]: r for r in records(row["id"])}
    for p, k in (("youtube", "yt_id"), ("instagram", "ig"), ("facebook", "fb")):
        nid = str(row.get(k) or "").strip()
        if not nid or _out(recs.get(p)): continue
        if p == "youtube":
            m = SH._its_id(nid); nid = m.group(1) if m else nid
            if DOOR.hand_vid(row["id"]) != nid and not any(str(r.get("yt_id")) == nid for r in store().rows(PUB.LEDGER)):
                if why := _typed(row, m, recs.get(p) or {}, now): return why
                continue
        if p == "youtube": PUB.fresh(nid)
        up = p != "youtube" or (PUB.yt_read(nid) or {}).get("privacy") == "public"      # ours and still private: the pass goes on with it and opens it
        _save(row["id"], p, now, native_id=nid, note=ON_ROW, **(dict(state=DONE, checked=iso(now)) if up else dict(state=OPEN, sent={"status": {"privacyStatus": "private"}}))); log(f"Short {row['id']}: {NAMES[p]}: {ON_ROW}: not sent again", "WARN", row["id"])
    return ""

ASK_H, ASKED = 24, "asked_since"      # so long a platform is asked again whether something of ours is there; since when it is asked (column `sent`)
def _asked(rec): return parse_iso(_js((rec or {}).get("sent"), {}).get(ASKED))
def _over(t, now): return (now - t).total_seconds() >= ASK_H * 3600

def _typed(row, m, rec, now):
    """25 Dec 2026: an address a person typed into the row of a film that is in the queue already, judged as the hand road does (shorts2._may_be). Public: a person says it is the film. Hidden and as long as the film: it waits for the person to open it.
    Surely not the film (no such video, or another length): the address goes and the film goes on. Only "YouTube did not answer" waits, and for ASK_H hours a length it has not read yet. Returns why the film waits, "" = go on."""
    from whatifs import publish as PUB, shorts2 as SH, shown as SHOWN
    sid = row["id"]; vid = m.group(1) if m else ""; got = SHOWN._ask([vid]) if vid else {}
    if got is None: return "YouTube did not answer about the video its row names"
    seen = ((got.get(vid) or {}).get("status") or {}).get("privacyStatus")
    if seen in SH.HIDDEN:
        sec = PUB.yt_duration_s(vid)
        if SH._as_long(row, sec): return "a person puts its file up"      # shorts2.HAND_WAITS: no program opens what a person put up
        t = _asked(rec) or now
        if not sec and not _over(t, now): _save(sid, "youtube", now, sent={ASKED: iso(t)}); return "YouTube has not read the length of the video its row names"
    if seen == "public": _save(sid, "youtube", now, native_id=vid, state=DONE, checked=iso(now), note=PUT_UP); _ask_first(sid, now)
    else: log(f"Short {sid}: the address in its row is not this film ({row.get('yt_id')}): it holds nothing up", "WARN", sid)
    store().update("Specials", "id", sid, {"yt_id": ""}); return ""

def _there(row, have, now):
    """25 Dec 2026: a film found public that a person put up: a Sheet put back to an older copy, whose Reels are out, or a person who was quicker than the queue, and there are none? The Sheet cannot tell, so each platform is asked
    (publish.reel_there): there = never a second one; surely not there = it goes out; no answer = it waits, and after ASK_H hours it is left out, for a second Reel is worse than a missing one. Returns the platforms that wait."""
    from whatifs import publish as PUB, storycold as COLD
    sid = row["id"]; wait = {}
    for p, key in (("instagram", "caption"), ("facebook", "description")):
        rec = have.get(p) or {}; t = _asked(rec)
        if not t or _out(rec) or rec.get("state") in FINAL: continue
        if MK.dead(MK.PAGE, now, p):
            wait[p] = META_WAIT
            continue
        try:
            st = dict(COLD._stories()).get(sid) or {}; own = str(st.get("title") or "")      # the first film after a rest goes out under its other title (after_rest_title), and an older Sheet does not know it: both are asked for
            said = [texts(dict(row, title=t))[p][key] for t in (str(row.get("title") or ""), own, own and COLD._other_title(st, own)) if t]
            nid = PUB.reel_there(p, said + [REACH.strip_tags(x) for x in said], parse_iso(row.get("made")), **({"trial": False} if _by_person(sid) else {}))      # it may have gone up with its hashtags or without
        except Exception as e:
            why = scrub(e)[:160]; log(f"Short {sid}: {why}", "WARN", sid)
            if _over(t, now): _save(sid, p, now, state=SKIPPED, sent={}, note=f"not sent: {why}, for {ASK_H} hours")
            else: wait[p] = f"waiting: {why}"
            continue
        _save(sid, p, now, sent={}, **(dict(state=SKIPPED, note=f"its Reel is there already ({nid}): it is not sent a second time") if nid else {}))
    return wait

def _door(sid, row, path, have, now):
    """T11 of job 26: '' when the film judge's pass for THIS cut lets the Short out (publicdoor.may_go_public), else why not - and nothing is sent.
    Nothing of it out yet: a "fail" is the FILE_HELD family (a lost place, made up), "no film verdict" waits on its record for the judge (settle asks
    again), any other no is the release rule's refusal (kept). Something out already: the platforms not yet sent wait, the record says why."""
    from whatifs import publicdoor as DOOR
    if all((have.get(p) or {}).get("native_id") or (have.get(p) or {}).get("state") in FINAL for p in PLATFORMS): return ""
    ok, why = DOOR.may_go_public(sid, "R1", path, "short", now)
    if ok: return ""
    log(f"Short {sid} is not sent: {why} (the door to the public)", "WARN", sid)
    if any(str((r or {}).get("native_id") or "").strip() for r in have.values()): return why
    s = str(row.get("status") or "")
    if DOOR.his_refusal(sid, s): return why
    if DOOR.verdict(sid)[0] == "fail":
        for r in records(sid):
            if not str(r.get("native_id") or "").strip(): _save(sid, r["platform"], now, state=SKIPPED, checked=iso(now), note=f"not sent: {why}"[:300])
        store().update("Specials", "id", sid, {"status": "FILE_HELD (film_verdict)"}); return why
    if why.endswith("no film verdict"): store().update("Specials", "id", sid, {"status": DOOR.NO_VERDICT}); return why
    _refuse(sid, why, now); return why

def queue(sid, now=None):
    """Hand a Short to Publishing: from now on the pass of every tick will see it through, whatever happens to this job. The hand-over is a RECORD
    (a row on tab Release_Sheet), never a word in a status text. Once per Short."""
    if not any(r.get("platform") == "youtube" for r in records(sid)): _save(sid, "youtube", now or now_utc(), state=QUEUED, note="handed to Publishing")

def m_release(out):
    """D9 short_publish: how many platforms have the Short and what the receipts say."""
    out = out if isinstance(out, dict) else {}; rc = [v[0] for p in (out.get("receipts") or {}).values() for v in p.values()]
    return {"platforms": sum(1 for s in (out.get("states") or {}).values() if s in (DONE, FLAWED, OPEN)), "rows_good": sum(1 for x in rc if x in GOOD),
            "rows_bad": sum(1 for x in rc if x in BAD), "rows_waiting": sum(1 for x in rc if x == WAITING)}

def release_lessons(out):
    """What Publishing must learn from a release: every row a platform did not keep, by platform and row."""
    return [(f"release:{p}:{k}", f"{NAMES[p]}, row '{k}': {v[1]}"[:240]) for p, rs in ((out or {}).get("receipts") or {}).items() for k, v in rs.items() if v[0] in BAD]

# ------------------------------------------------------------------ v12 B7c (issue 115): a Short past its tries on a platform is its own memo
MISSING = "NeverWentUp"
TOLD = "past its tries on a platform: only the owner can say whether it is sent once more"
def _gone(r): return r.get("state") == FAILED and not str(r.get("native_id") or "").strip()

def missing(sid):
    """v12 B7c (issue 115): the platforms a Short never reached though it was tried to the limit - read from tab Release_Sheet, the one truth."""
    return [r["platform"] for r in records(sid) if _gone(r)]

def _missing_key(sid): return f"release|missing|{sid}"

def _missing_memo(sid):
    from whatifs.org import memos as MEM
    return next((m for m in MEM.find(type="problem_memo", from_dept="D9") if str(m.get("dedupe_key") or "").split("#")[0] == _missing_key(sid)), None)

def _unsent(sid, m): have = {r["platform"] for r in records(sid) if str(r.get("native_id") or "").strip()}; return [p for p in (((m or {}).get("body") or {}).get("platforms") or []) if p not in have]

def _missing_emit(sid, now):
    def emit(out, brief):
        from whatifs.org import repairs as RP
        recs = records(sid); gone = [r for r in recs if _gone(r)]
        if not RP.on() or not gone or not all(r.get("state") in FINAL for r in recs): return []
        names = ", ".join(NAMES[r["platform"]] for r in gone)
        why = "; ".join(f"{NAMES[r['platform']]}: {str(r.get('note') or '')[:120]}" for r in gone)
        return [{"type": "problem_memo", "from_dept": "D9", "to_depts": ["D9"], "urgency": "P1", "owner_visible": True,
                 "subject": f"\"{_hook(_short_row(sid) or {})[:60]}\" ({sid}) never went up on {names}"[:140],
                 "body": {"what_failed": f"{sid} is not on {names} after {S('RELEASE_TRIES_MAX', int)} tries - {why}"[:400], "where": f"{sid} release", "attempt": 1, "error_class": MISSING,
                          "short": sid, "platforms": [r["platform"] for r in gone]},
                 "links": {"trigger": "short_publish"},
                 "done_when": f"{sid} is on {names} (its own row on tab Release_Sheet has the platform's id). Keep pushing sends it once more; Drop it leaves it off.",
                 "episode_id": "", "dedupe_key": _missing_key(sid),
                 "evidence": [{"source": f"Release_Sheet:{sid}:{gone[0]['platform']}", "date": iso(now)[:10], "type": "own data", "finding": why[:300]}]}]
    return emit

def _missing_settle(sid):
    def settle_(out, brief):
        m = _missing_memo(sid)
        return [(m["id"], "repair_verified", f"Release_Sheet:{sid}:{','.join(m['body'].get('platforms') or [])}")] if m and not _unsent(sid, m) else []
    return settle_

def _tell_missing(sid, now):
    from whatifs.org import memos as MEM
    m = _missing_memo(sid)
    for _ in range(2 if m and missing(sid) else 0): MEM.escalate(m["id"], TOLD, now=now)

COVER_NOT_YET = "YouTube lets this channel set no cover of its own before its phone check: it picks a frame"      # 24 Dec 2026: a young channel's Short is whole without it
PARTS = {"thumbnail": "its own cover", "captions": "our caption file", "size": "its full size"}

def _tell_parts(sid):
    """23 Dec 2026 (his item 1195: no step left out): a Short that is up without its cover, its caption file or its full size is told to him in one line, once; one that YouTube still shows in SD after its settling time
    in another, once. Nothing waits for him."""
    from whatifs import notify as NT
    r = next((x for x in records(sid) if x["platform"] == "youtube"), {}); rc = r.get("receipts") or {}; key = f"short_part|{sid}"
    gone = [k for k in PARTS if r.get("state") == FLAWED and (rc.get(k) or [""])[0] in BAD]; told = {x.get("dedupe_key") for x in store().rows("Owner_Actions")}; name = f"\"{' '.join(str((_short_row(sid) or {}).get('title') or sid).split())[:80]}\""
    if IN_SD in str((rc.get("size") or ["", ""])[1]) and f"{key}|sd" not in told: NT.send("short_part", f"{name} is up{' at its full size' if rc['size'][0] == KEPT else ''}, and YouTube still shows it in SD {S('RELEASE_SETTLE_H')} hours after it was made. It counts as done; you need do nothing.", dedupe_key=f"{key}|sd")
    if (rc.get("thumbnail") or ["", ""])[1] == COVER_NOT_YET and "short_part|cover_not_yet" not in told: NT.send("short_part", "YouTube lets our channel set covers of its own only after its phone check: once, at youtube.com/verify. Until then it picks a frame by itself; every Short goes out all the same.", dedupe_key="short_part|cover_not_yet")
    if not gone or key in told: return
    NT.send("short_part", f"{name} is on YouTube without {' and '.join(PARTS[k] for k in gone)}: {'; '.join(rc[k][1] for k in gone)[:240]}. It stays up; you need do nothing.", dedupe_key=key)

def again(sid, now=None):
    """v12 B7c (issue 115): he kept a Short that never went up - every platform it is missing on gets ONE more try at the next pass, inside the
    sending window. Returns what he is told ('' = nothing is missing here)."""
    from whatifs.org import repairs as RP
    now = now or now_utc(); ps = missing(sid); t0 = parse_iso((_short_row(sid) or {}).get("made"))
    if not RP.on() or not ps: return ""
    if not t0: log(f"ladder: the made date of {sid} could not be read", "WARN"); return f"kept, but nothing more is sent: the made date of {sid} could not be read."      # RUL-MU2fix 27
    if (now - t0).days > max(1, S("LADDER_WINDOW_DAYS", int)): return f"kept, but nothing more is sent: {sid} is older than {S('LADDER_WINDOW_DAYS', int)} days."
    for p in ps: _save(sid, p, now, state=RETRY, tries=max(0, S("RELEASE_TRIES_MAX", int) - 1), note="one more try: he kept it")
    for r in records(sid): _save(sid, r["platform"], now, checked="")
    return f"kept: {sid} is sent once more to {', '.join(NAMES[p] for p in ps)} at the next pass; you are told again if it still does not go up"

def scenes_again(lid, now=None):
    """1 Jan 2027 (longcold, a long film hardly shown to anybody): the finished scene Shorts of film `lid` that are up on YouTube and never went up on Instagram or Facebook get one more try there at the next pass (settle), through every
    door as before. Only a platform that is connected, and only a record that ended without an upload; what does not fit there or is there already stays. No money. Returns [(the Short, the platform)]."""
    from whatifs import shown as SHOWN, reachhelps as RH
    now = now or now_utc(); out = []
    if RH._took_down(next((str(x.get("yt_id") or "") for x in store().rows("Specials") if str(x.get("id")) == str(lid)), "")): log(f"long film {lid}: the owner took it down: none of its scenes is sent anywhere again", "INFO"); return out      # K69 3
    for row in store().rows("Specials"):
        sid = str(row.get("id") or ""); t0 = parse_iso(row.get("made"))
        if row.get("kind") != "short" or SHOWN.scene_mark(row)[0] != str(lid) or not t0 or (now - t0).days > max(1, S("LADDER_WINDOW_DAYS", int)): continue
        have = {r["platform"]: r for r in records(sid)}
        if not _out(have.get("youtube")) or _busy(have.values(), now): continue
        if RH._took_down(row.get("yt_id")): continue      # JOB K30: a Short he took down is posted nowhere again; a record that cannot be read raises, and nothing is sent
        for p in ("instagram", "facebook"):
            if _out(have.get(p)) or (have.get(p) or {}).get("state") not in (None, "", OFF, FAILED) or connected(p): continue
            _save(sid, p, now, ts=iso(now), state=RETRY, tries=max(0, S("RELEASE_TRIES_MAX", int) - 1), note="one more try: its long film was hardly shown"); out.append((sid, p))
        if any(s == sid for s, _p in out):
            for r in records(sid): _save(sid, r["platform"], now, checked="")
    return out

def _missing_past(made, now):
    """v12 B7c (issue 115): past the sending window nothing can be sent any more - a Short's own memo closes itself; one whose named platforms all
    have an id by then is closed as repaired; the sheet keeps FAILED and his card is cleared at the next watchdog pass. `made` = the Specials rows
    `settle` read: a Short that is not in it is never closed by a guess. Returns the memos closed."""
    from whatifs.org import memos as MEM, repairs as RP
    n = 0
    if not RP.on(): return 0
    for m in MEM.find(type="problem_memo", from_dept="D9", error_class=MISSING):
        sid = str((m["body"] or {}).get("short") or ""); ps = _unsent(sid, m); t0 = parse_iso((made.get(sid) or {}).get("made"))
        if not t0 or (now - t0).days <= max(1, S("LADDER_WINDOW_DAYS", int)): continue
        try: MEM.resolve(m["id"], "D9", "episode_closed" if ps else "repair_verified", f"Release_Sheet:{sid}:{','.join(ps or (m['body'] or {}).get('platforms') or [])}:past the window", "past the sending window: nothing more can be sent" if ps else "its own sheet says it is up; the run that sent it never settled", now=now); n += 1
        except Exception as e: log(f"{sid}: its memo past the window was not closed: {scrub(e)[:140]}", "WARN", sid)
    return n

def _gate_emit(sid):
    def emit(g, brief):
        return [{"type": "problem_memo", "from_dept": "D8", "to_depts": ["D9"], "subject": f"{fid}: a Short's release sheet has a row the platform did not keep"[:140],
                 "body": {"what_failed": f"contract check {fid}: {str(ev)[:300]}", "where": f"{sid} release gate", "attempt": 1, "check": fid, "stage": "release"},
                 "done_when": f"a Short passes check {fid} at the release gate", "episode_id": "", "owner_visible": False, "dedupe_key": f"gate|release|{fid}",      # V15 (RULINGS_U3e 5): D9's work, never a second line of his for one Short
                 "evidence": [{"source": f"Feature_Ledger:{sid}:release:{fid}", "date": iso()[:10], "type": "own data", "finding": str(ev)[:300]}]}
                for fid, ev in ((g or {}).get("failed") or [])]
    return emit

def _gate_settle(sid):
    from whatifs.org import memos as MEM
    def settle_(g, brief):
        rows = {r.get("feature"): r.get("status") for r in ((g or {}).get("rows") or [])}
        return [(m["id"], "repair_verified", f"Feature_Ledger:{sid}:release:{m['body'].get('check')}:PASS")
                for m in MEM.find(type="problem_memo", from_dept="D8", stage="release") if rows.get(m["body"].get("check")) == "PASS"]
    return settle_

def gate(sid, now=None):
    """D8's run `release_gate`: check release_sheet judges the receipts of a Short whose every platform is final. Once per pass of tries. The Short is public
    by then, so nothing is held and the owner is not asked: a row the platform did not keep is a problem memo to Publishing."""
    from whatifs import contract as CON
    from whatifs.org import runner as ORG, wraps as WR
    now = now or now_utc()
    g = ORG.work("D8", "release_gate", sid, lambda b: CON.run("release", {"ep": sid, "release": {"id": sid}}, sid), measure=WR.m_gate, lesson=WR.gate_lessons,
                 emit=_gate_emit(sid), settle=_gate_settle(sid))
    for r in records(sid): store().update_where(TAB, {"id": sid, "platform": r["platform"]}, {"checked": iso(now)})
    return g

def short(sid, path=None, cover_path=None, now=None):
    """Release ONE standalone Short: Publishing's run `short_publish`. The same call sends a fresh Short, a Short the owner has just approved and a
    Short that waited for uploads to open - and finishes what a platform made wait. When every platform is final, the release gate judges the sheet."""
    from whatifs.org import runner as ORG
    now = now or now_utc()
    out = ORG.work("D9", "short_publish", sid, lambda b: _release(sid, path, cover_path, now), measure=m_release, lesson=release_lessons, emit=_missing_emit(sid, now), settle=_missing_settle(sid))
    recs = records(sid)
    if recs and all(r.get("state") in FINAL for r in recs) and not all(str(r.get("checked") or "").strip() for r in recs): gate(sid, now)
    _tell_missing(sid, now)                                                         # v12 B7c (issue 115): a Short past its tries goes straight to his list
    try: _tell_parts(sid)
    except Exception as e: log(f"release: {sid}: a missing part was not told: {scrub(e)[:120]}", "WARN", sid)
    return out

def report(sid, now=None):
    """(ok, why) for check `release_sheet`: every row of the sheet that code sets was KEPT by the platform (or repaired once, or sent where the
    platform shows nothing back, or is switched off / not applicable) - on YouTube always, on Instagram and Facebook when they are connected."""
    recs = {r["platform"]: r for r in records(sid)}
    if "youtube" not in recs: return False, f"{sid} has no release record for YouTube"
    bad, parts = [], []
    for p in PLATFORMS:
        r = recs.get(p)
        if not r: bad.append(f"{NAMES[p]}: no record"); continue
        if r.get("note") in (PUT_UP, ON_ROW): parts.append(f"{NAMES[p]}: {r['note']}"); continue
        stt = r.get("state"); rc = r.get("receipts") or {}
        if stt == OFF and p != "youtube": parts.append(f"{NAMES[p]}: not connected"); continue          # Instagram and Facebook are optional; YouTube is the product
        if stt == SKIPPED and p != "youtube": parts.append(f"{NAMES[p]}: not sent ({str(r.get('note'))[:80]})"); continue
        if stt in (FAILED, RETRY, SKIPPED, OFF, QUEUED, SENDING):
            bad.append(f"{NAMES[p]}: " + ("is up, but its release could not be finished" if r.get("native_id") else "is being sent" if stt == SENDING else "never went up") + f" ({str(r.get('note'))[:100]})"); continue
        miss = [k for k in rows_of(p) if k not in rc]
        wrong = [f"{k} {v[0]} ({v[1][:70]})" for k, v in rc.items() if v[0] in BAD + (WAITING,)]
        if miss: bad.append(f"{NAMES[p]}: no receipt for " + ", ".join(miss))
        if wrong: bad.append(f"{NAMES[p]}: " + "; ".join(wrong))
        n = lambda *s: sum(1 for v in rc.values() if v[0] in s)
        parts.append(f"{NAMES[p]}: {n(KEPT)} kept" + (f", {n(FIXED)} repaired" if n(FIXED) else "") + f", {n(SENT)} sent without a read-back" + (f", {n(OFF, SKIPPED)} off" if n(OFF, SKIPPED) else ""))
    if bad: return False, " | ".join(bad)
    no = not_ours()
    return True, "; ".join(parts) + f"; {sum(no.values())} rows are not the machine's to set ({', '.join(f'{v} {k}' for k, v in sorted(no.items()))})"

# ------------------------------------------------------------------ LIST D (D1, D2): THE RELEASE RULE, asked at the moment a Short is sent
WORD = "his word"                       # `checks` of a kept Short he posted with "Post it": "his word (<the judgements he overruled>)" - his word outlives a retry
LOOKS = ("short_look", "short_stranger")      # the checks that LOOK at the finished film (the look bar, the stranger)
NOT_PART = ("not part of format", "a record, never a hold", "the look check is off", "the look bar is switched off", "switched off (CONTRACT_OFF)")      # an N/A of a look row that is no check of the Short (contract.off, RECORD_NOTE, LOOK_OFF)

JUDGED_SAYS = (("short_look", "below your look bar: "), ("short_stranger", "A stranger who "))      # DUET 20 (3): the first words ONLY the judge's own verdict writes (look.verdict, stranger.verdict)

def judged(x):
    """DUET 20 (3): is this Feature_Ledger row of a look check a JUDGEMENT that said FAIL - its evidence opens with the judge's own verdict words
    (JUDGED_SAYS)? A crashed probe, the integrity fail (the stored verdict is not the code's) or no file at the gate is no judgement: his word never overrules it."""
    x = x if isinstance(x, dict) else {}; say = dict(JUDGED_SAYS).get(str(x.get("feature") or ""))
    return bool(say) and x.get("status") == "FAIL" and str(x.get("evidence") or "").startswith(say)

def _names_in(text):
    import re as _re
    m = _re.search(r"\(([^()]*)\)\s*$", str(text or "")); return [n.strip() for n in (m.group(1) if m else "").split(",") if n.strip()]

def looked_not(sid, word=False):
    """LIST D (D2): the look checks (LOOKS) of Short sid whose NEWEST row on Feature_Ledger did not look and pass - N/A because it COULD NOT LOOK (a
    void judge, a stranger whose answer could not be read), WAIVED, or FAIL (a FAIL is no fault here only on `word`, and only when it is a judgement:
    `judged`, DUET 20 (3)). A look that is not part of the Short (NOT_PART) is none of them."""
    last = {}
    for x in store().rows("Feature_Ledger"):
        if x.get("episode_id") == sid and x.get("stage") == "short_file" and x.get("feature") in LOOKS: last[x["feature"]] = x
    return [f for f, x in last.items() if not (x.get("status") == "PASS" or (word and judged(x))
                                               or (x.get("status") == "N/A" and str(x.get("evidence") or "").startswith(NOT_PART)))]

def _by_hand(row):
    """Row B2 (24 Dec 2026): a posted Short with no native upload record of its own: a person put it up (shorts2.posted_by_hand)."""
    return row.get("status") == "POSTED" and bool(str(row.get("yt_id") or "").strip()) and not any(str(r.get("native_id") or "").strip() for r in records(row.get("id")))

PUT_UP = "posted by hand"      # the note of a film's YouTube record that a person made (row B22)

def put_up(sid, vid, at):
    """A film a person posted on YouTube: its record there is finished, Instagram and Facebook are queued and go out like every other film's (settle)."""
    _save(sid, "youtube", at, native_id=vid, state=DONE, checked=iso(at), note=PUT_UP)
    for p in PLATFORMS:
        if p != "youtube": _save(sid, p, at, state=QUEUED)
    _ask_first(sid, at)

def _by_person(sid):
    """Did a person put its YouTube video up? Its Reel is never a Trial Reel: Meta does not say whether those are on its list, and that list alone tells a first Reel from a second one (_there)."""
    return any(r.get("platform") == "youtube" and r.get("note") == PUT_UP for r in records(sid))

def _ask_first(sid, now):
    """2 Jan 2027: a person's video is public, so a Sheet put back to an older copy finds YouTube finished and the Reels queued as on the first day: they went out a second time. Each platform is asked before its first send (_there)."""
    have = {r["platform"]: r for r in records(sid)}
    for p in ("instagram", "facebook"):
        rec = have.get(p) or {}
        if not _out(rec) and rec.get("state") not in FINAL and not _js(rec.get("sent"), {}).get("container") and not connected(p): _save(sid, p, now, sent={ASKED: iso(now_utc())})

def _twin(row):
    """24 Dec 2026: the id of another Short on record that is this very film (the words a viewer hears, or the file of a film without words) and lies on a platform; "" = none. A row copied by hand under another id went to
    Instagram and Facebook a second time: YouTube's ledger alone knew it."""
    from whatifs import publish as PUB, scenecut as SC, shorts2 as SH
    from whatifs.org import audience as AUD
    said = lambda r: PUB.spoken_sha(AUD.spoken(r.get("script"))) or str(r.get("sha") or ""); mine = said(row); cut = SC.mark(row)      # cut: a scene Short's long film and scene; the same scene is the same film, cut anew or not
    return next((str(r["id"]) for r in SH._rows() if r["id"] != row["id"] and SH._made(r) and (mine and said(r) == mine or cut[0] and SC.mark(r) == cut) and SH.on_youtube(r)), "")

def rule(sid, word=False):
    """LIST D (D1, D2; K13): THE RELEASE RULE, read fresh AT THE MOMENT a Short is sent, by every path that sends one (his Good or Approve, his silence,
    ready_sweep, his Post it, settle, the hand-over: all reach `_release`). '' = it may go out now; else why not, in plain words. A Short goes out
    only when it is on record, made, not stopped by his Don't publish, its record carries its pass (`checks` = "pass") - or, on his word (`word`,
    or `checks` = "his word (...)"), when only judgements kept it (shorts2.judged_only, asked now) - and no look of it could not look
    (`looked_not`): a record's word "pass" written by older code is never trusted over its own ledger. (The ladder's window is settle's own door;
    a late tap is the card's clock: notify.answer runs no handler on a card that closed.)"""
    from whatifs import shorts2 as SH, storyshort as ST
    row = _short_row(sid)
    if not row: return "it is not on record"
    if not str(row.get("made") or "").strip(): return "it was never made"
    if str(row.get("status") or "").startswith("HELD (his word"): return "you said Don't publish"
    try: hand = _by_hand(row)
    except Exception as e: log(f"release: Release_Sheet could not be read for {sid} ({scrub(e)[:120]})", "WARN", sid); return "the release records could not be read"
    if hand: return "it was posted by hand already"
    if row.get("status") == SH.HAND_WAITS: return "a person posts it"
    if two := _twin(row): return f"the same film is out already as {two}"
    if str(row.get("slate") or "").startswith(ST.MARK) and ST.is_proof(row["slate"][len(ST.MARK):], ("proof", "alone")): return "its text is one the pipeline films once by hand: a person posts it, never the pipeline"      # 25 Dec 2026 (storyshort.paper_of)
    if row.get("status") == SH.TRIAL_KEPT: return "it is the trial film, which the pipeline never posts"      # READ_69 (24 Dec 2026): also not after his Resume
    ck = str(row.get("checks") or "").strip()
    if word or ck.lower().startswith(WORD):
        names = _names_in(ck) if ck.lower().startswith(WORD) else _names_in(row.get("status"))
        if not names or not SH.judged_only({"id": sid, "status": "(" + ", ".join(names) + ")"}): return "it has a fault the pipeline found: your word overrules a judgement only"
    elif ck.lower() != "pass": return "not every check of it ran and passed"
    bad = looked_not(sid, word=bool(word or ck.lower().startswith(WORD)))
    if bad: return f"not every check of it ran and passed ({', '.join(bad)})"
    return _no_place(row) if SH._kept(row) and not SH._followup(row) else ""

def _no_place(row):
    """T4 (job 26, ruling 1): a KEPT Short goes out only while its month still owes a Short - never past the month's count (makeup.month_count; the Shorts
    made this month and those being made fill it) and never in a later month. '' = it has a place."""
    import calendar
    from whatifs import shorts2 as SH, makeup as MU
    now = now_utc(); t = parse_iso(row.get("ts")); mk = now.strftime("%Y-%m")
    if t and t.strftime("%Y-%m") < mk:
        from whatifs import publicdoor as DOOR
        if str(row.get("status") or "") == DOOR.NO_VERDICT: return ""      # K2 (S2): it waits for the film judge, not for a fault - it is its own month's Short, and the door decides on the verdict
        return f"it was made in {calendar.month_name[t.month]}, a month that has ended: its place there is gone"
    making = sum(1 for r in SH._rows() if not SH._followup(r) and str(r.get("status") or "").startswith(SH.MAKING) and parse_iso(r.get("ts"))
                 and parse_iso(r["ts"]).strftime("%Y-%m") == mk and (now - parse_iso(r["ts"])).total_seconds() < SH.MAKING_STALE_MIN * 60)
    n, cap = SH.made_this_month(now) + making, MU.month_count(mk, now)
    return f"its place this month is taken: {n} of {cap} Shorts are made; posting it would make {n + 1}" if n >= cap else ""

def _refuse(sid, why, now, word=False):
    """LIST D (D2): the release rule said no at the moment of sending - nothing is sent anywhere. Every platform record not out is closed (SKIPPED and
    judged: settle finishes it, no "never went up" memo, no release gate) and a Short not yet kept is KEPT (it costs the month no Short) with the one
    held line he already knows (specials.keep_short: no button, nothing to do). On his word the Short is kept already: his tap's answer says it."""
    from whatifs import specials as SP
    for r in records(sid):
        if not str(r.get("native_id") or "").strip(): _save(sid, r["platform"], now, state=SKIPPED, checked=iso(now), note=f"not sent: {why}"[:300])
    log(f"Short {sid} is not sent: {why} (the release rule, asked at the moment of sending)", "WARN", sid)
    row = _short_row(sid) or {}; s = str(row.get("status") or "")
    if word or s == "POSTED" or s.startswith(("HELD", "FILE_HELD")): return      # POSTED: a person put it up while it was queued here; it stays what it is
    try:
        upd = SP.keep_short(None, sid, why, fid=str(row.get("file") or "").replace("drive:", "")); upd.pop("file", None)
        store().update("Specials", "id", sid, upd)
    except Exception as e: log(f"Short {sid}: kept, but its record or its line was not written ({scrub(e)[:120]})", "WARN", sid)

# ------------------------------------------------------------------ the pass that finishes (every tick)
def approved(sid, kept_ok=False):
    """The owner approved a Short: it goes out through the same run as every other Short (its own words, its master, its cover). K13 (MEND list; the
    face audit's F7) and LIST D (D1, D2): the release rule (`rule`) is asked AT THE MOMENT OF RELEASE, whatever card the tap came from - an Approve
    on a card of the older code, a late tap included. `kept_ok` = his own "Post it" on the card of kept Shorts (K3): his word posts that one Short
    when only judgements kept it - its record then carries "his word (...)", so a retry of its upload asks the same rule."""
    row = _short_row(sid)
    if not row: return f"{sid} not found"
    if _busy(records(sid)): return f"{sid} is approved and waits: {_left_alone(sid, row)['waiting']}"      # a tick is sending it at this moment: his tap changes nothing on its records
    from whatifs import shorts2 as SH
    if row.get("status") in (SH.TRIAL_KEPT, SH.HAND_WAITS) or _by_hand(row): return f"{sid} is not posted: {rule(sid)}"      # its row stays as it is
    now = now_utc(); why = rule(sid, word=kept_ok)
    if why:
        log(f"Short {sid} is not posted on a tap: {why} (the release rule, K13)", "WARN", sid)
        if not kept_ok: _refuse(sid, why, now)
        return f"{sid} is not posted: {why}"
    upd = {"status": "APPROVED"}
    if kept_ok and not str(row.get("checks") or "").strip().lower().startswith(WORD): upd["checks"] = f"{WORD} ({', '.join(_names_in(row.get('status')))})"[:120]
    store().update("Specials", "id", sid, upd)
    out = short(sid) or {}
    if out.get("refused"): return f"{sid} is not posted: {out['refused']}"
    if out.get("held") and not out.get("yt_id"):                       # K2 (S3): the door's own answer, never "the upload did not go through"
        from whatifs import publicdoor as DOOR
        word = DOOR.verdict(sid)[0]
        if word == "fail": return f"{sid} is not posted: {DOOR.NOT_PASSED}"
        return f"{sid} is approved and waits for the film judge; it is posted by itself when the judge passes it" if word == "void" else f"{sid} is not posted: {out['held']}"
    return f"posted {sid}" if out.get("yt_id") else f"{sid} is approved and waits: {out.get('waiting') or 'the upload did not go through yet'}"

ORDER_H = 6                 # Job 67 part 1: so many hours at most an older film of the same kind that a fault of its own holds keeps a newer one back; then the next one may pass
HOLDS = "holds_since"       # key in `sent` of the older film's YouTube record: since when it keeps a newer one back

def _made_at(row):
    t = parse_iso((row or {}).get("made")); return t.timestamp() if t else float("inf")

def _kind(row):
    from whatifs import shorts2 as SH, storyshort as ST
    return (SH.tells(row), ST.told(row))

def _holds(sid, now):
    """Job 67 part 1, after its pass: may this film still keep the newer ones of its kind back? (since when, or None) when it is not on YouTube and its record there is open, and it has kept one back for less than ORDER_H
    hours; None = it holds nobody (out, closed, or held for long)."""
    y = next((r for r in records(sid) if r.get("platform") == "youtube"), {})
    if _out(y) or y.get("state") in FINAL: return None
    t = parse_iso(_js(y.get("sent"), {}).get(HOLDS))
    return (t,) if not t or (now - t).total_seconds() < ORDER_H * 3600 else None

def _free(sid, row, now):
    """Job 67 part 1: would a film of which nothing is out yet pass what every film of its kind meets alike (a pause, a rest, the channel, the hours between two films, the first films of a channel)? Reads only."""
    from whatifs import publish as PUB, shown as SHOWN, storycold as COLD, storyshort as ST
    from whatifs.manage import paused
    if paused() or COLD.resting(now) or (ST.told(row) and PUB.story_waits()) or _near(sid, now) or _same_day(sid, now): return False
    return SHOWN.may_follow(now)[0]

def _its_hour(sid, row, now):
    """Has the hour of this waiting film come, so that what keeps it is a fault of its own? One whose own day after its long film is not here yet keeps nobody back (1 Jan 2027: the newest film's Short, first in the evening's order and a day too early, held two ready ones for six hours)."""
    from whatifs import scenecut as SC
    return not SC.post_wait(row, now) and _free(sid, row, now)

def _behind(sid, row, recs, held, now):
    """Job 67 part 1: does the older film of its kind, held this tick by a fault of its own, keep this one back? Only a film of which nothing is out and that would go now; the older one's clock starts the first time
    it keeps one back, and after ORDER_H hours it keeps nobody back."""
    k = _kind(row); first, since = held[k]
    if any(map(_out, recs.values())) or any(r.get("state") == SENDING for r in recs.values()) or not _free(sid, row, now): return False
    if since is None:
        y = next((r for r in records(first) if r.get("platform") == "youtube"), {})
        since = now; _save(first, "youtube", now, sent={**_js(y.get("sent"), {}), HOLDS: iso(now)}); held[k] = (first, since)
    if (now - since).total_seconds() >= ORDER_H * 3600: held.pop(k); return False      # held for long: it keeps nobody back, and this one may keep the next ones back
    why = "an older film goes first"; log(f"Short {sid} waits: {first} was made before it and is held this tick; it goes first, for {ORDER_H} hours at most", "INFO", sid)
    if str(row.get("status") or "") != f"UPLOAD_WAITING ({why})": store().update("Specials", "id", sid, {"status": f"UPLOAD_WAITING ({why})"})
    return True

def _waits_since(sid, platform, now):
    """Column `sent` of a record that waits on its own film, with the day it began to wait."""
    sent = _js(next((r for r in records(sid) if r.get("platform") == platform), {}).get("sent"), {})
    sent = sent if isinstance(sent, dict) else {}
    return dict(sent, waits_since=sent.get("waits_since") or iso(now))

def _end_waits(row, recs, now):
    """A record that waits on its own film (the platform has not said whether it is out, the door holds it) ends after WAIT_D days: failed, one line. What shuts a whole channel (quota, a wrong or dead key, an outage, Meta's key)
    is no fault of a film and ends none here (Job 67)."""
    from whatifs import publicdoor as DOOR
    sid = row["id"]
    for p, rec in recs.items():
        note = str(rec.get("note") or ""); door = note.startswith("held at the door")
        if rec.get("state") != RETRY or not (door or note.startswith("waiting")) or door and DOOR.month_full("short", sid, now): continue
        sent = _js(rec.get("sent"), {}); since = parse_iso(sent.get("waits_since")) if isinstance(sent, dict) else None
        if not since:
            if door: _save(sid, p, now, sent=_waits_since(sid, p, now))
            continue
        if now - since < dt.timedelta(days=WAIT_D): continue
        rec.update(state=FAILED, note=f"it waited {WAIT_D} days: {note}"[:300])
        _save(sid, p, now, state=FAILED, note=rec["note"], tries=max(1, S("RELEASE_TRIES_MAX", int)))
        from whatifs import notify as NT
        NT.send("special_held", f"'{row.get('title') or sid}' did not go out on {NAMES[p]} in {WAIT_D} days: it is not tried there again. It is kept in your Drive.", (), tier="now", episode=sid, dedupe_key=f"special_held|waited|{sid}|{p}")
        log(f"release of {sid} to {NAMES[p]}: {rec['note']}", "WARN", sid)

def settle(now=None):
    """Every tick: finish what waits. A Short that was HANDED TO PUBLISHING (it has a record - a Short that still waits for the owner's Approve has
    none) and is not out yet goes out as soon as uploads are open; a platform that failed is tried again; a row that waited for YouTube's
    processing is finished - only when YouTube says it is ready, or its time is up. Level-triggered: it reads state, so a dropped tick loses
    nothing. Returns the ids it worked on."""
    if not on(): return []
    from whatifs import launch as LA, publish as PUB, seo as SEO
    now = now or now_utc(); done = []; by = {}
    SEO.weekly(now)                                                                  # X_SEO items 6, 8: once a week; never raises
    try: rs = records()
    except Exception as e: log(f"release settle: Release_Sheet could not be read ({scrub(e)[:120]}); tried again next tick", "WARN"); return []
    if not MK.dead(MK.PAGE, now):
        _trim_meta_backlog(now)
        from whatifs import carousel as CAR
        CAR.resume()
        polls(now)
        rs = records()
    for r in rs: by.setdefault(r.get("id"), {})[r.get("platform")] = r
    if LA.due_check() and (any(r.get("state") in (QUEUED, RETRY) for r in rs) or _unopened(now)): LA.free_check()      # 1 Jan 2027: a Short his silence let out has no record before the uploads are open, and nobody asked whether they are: six of six stood still for ever. 27 Dec 2026: the free check was asked by the jobs of the 3D Shorts and the old long videos alone; a Short cut from a long film would wait for ever
    if not by: return []
    try: made = {r["id"]: r for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("made") or "").strip()}
    except Exception: return []
    try: _missing_past(made, now)                                                   # v12 B7c (issue 115): past the window a Short's own memo closes itself
    except Exception as e: log(f"release settle: memos past the window not closed: {scrub(e)[:140]}", "WARN")
    from whatifs import publicdoor as DOOR, shorts2 as SH
    held = {}                                                                        # Job 67 part 1: {kind: (the oldest film of it that was held this tick, since when it holds the others)}
    for sid, recs in _evening_first(sorted(by.items(), key=lambda x: (not SH.tells(made.get(x[0]) or {}), _made_at(made.get(x[0])))), made, now):      # a hit's next film first: the hours between two films then hold the older one; then the one made first
        row = made.get(sid)
        if not row or all(str(r.get("checked") or "").strip() for r in recs.values()) or row.get("status") == SH.HAND_WAITS: continue      # judged: finished; or a person posts it (row 39)
        t0 = parse_iso(row.get("made"))
        try: _end_waits(row, recs, now)
        except Exception as e: log(f"release settle of {sid}: its waiting records were not ended: {scrub(e)[:160]}", "WARN", sid)
        waits_for_meta = any(_meta_pending(r) for r in recs.values())
        if not t0 or _past(t0, recs.get("youtube"), now) and not (waits_for_meta or DOOR.hand_in(sid)): continue
        if waits_for_meta and all(      # job 107 (2): each waiting platform by its own mark
            r.get("state") in FINAL or _meta_pending(r) and MK.dead(MK.PAGE, now, r.get("platform")) for r in recs.values()
        ):
            continue      # past the ladder's window nothing is sent any more - but what a person put up is opened (its card says so), and a film of the present channel that YouTube never had is still sent
        try:
            if _busy(recs.values(), now): continue                                       # another run is sending it now: left alone for SENDING_H
            if any(r.get("state") in (QUEUED, RETRY, SENDING) for r in recs.values()):      # an old SENDING: its run died - looked for on the channel, then sent (_look_for)
                from whatifs import handback as HB
                if LA.uploads_open() or not HB.program():      # (no upload by program: it goes to the person's card, which asks no open door)
                    k = _kind(row)
                    if k in held and _behind(sid, row, recs, held, now): continue
                    short(sid, now=now); done.append(sid)
                    if k not in held and (t := _holds(sid, now)) and _its_hour(sid, row, now): held[k] = (sid, t[0])
            elif any(r.get("state") == OPEN for r in recs.values()):
                y = recs.get("youtube") or {}; late = (now - t0).total_seconds() > S("RELEASE_SETTLE_H", float) * 3600
                waits_yt = (y.get("receipts") or {}).get("thumbnail", [""])[0] == WAITING
                if late or not waits_yt or PUB.yt_read(y.get("native_id")).get("processed"): short(sid, now=now); done.append(sid)
            elif all(r.get("state") in FINAL for r in recs.values()): gate(sid, now); done.append(sid)
        except Exception as e: log(f"release settle of {sid} failed: {scrub(e)[:160]}", "WARN", sid)
    return done

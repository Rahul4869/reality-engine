"""Five helps for reach (a story of a live Reel, an odd planned minute, one wake for a stuck Short, hashtags later, a second opening); none holds up, repeats, hides or loses a post. See docs/CURRENT/SYSTEM.md."""
# The rules every help here lives by:
# - A file is cut and sent only in a job that has ffmpeg (work, called by cli special); the clock's machine has none and only starts that job (tick).
# - It runs after Publishing, never inside the send. What the senders call (held, as_sent, released, planned, noted, waking) never raises.
# - What it did stands on tab Feature_Ledger, stage "reach" (rows are only added), and as one plain line in column reach of the post's row on Release_Sheet.
# - Before anything that publishes or hides, the step is on record. A record that cannot be read or written means: do nothing.
# - A look that failed (YouTube, the Sheet, Drive) is "not known": nothing is opened, closed, posted or given back on it; the next run looks again.
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, subprocess, time, uuid
from whatifs.core import S, FAKE, WORK, log, store, iso, now_utc, parse_iso, scrub, set_setting
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

TAB, STAGE = "Feature_Ledger", "reach"
STORY_WINDOW_H, STORY_MIN_S, STORY_MAX_S = 48.0, 15.0, 30.0      # a story is made within so many hours of the Reel going live; its length
SECOND_AFTER_H, SECOND_UNTIL_H, TRIAL_REST_D = 24.0, 96.0, 30      # the second opening: when; after Instagram refused Trial Reels, so many days of rest
HEAD_S = 1.2                        # seconds of picture the second opening replaces (1.0 to 1.3)
TRIES, MOST_A_RUN = 3, 4            # tries of one story or second opening that published nothing; so many are made in one run
CLAIM_STALE_MIN = 30                # a run that took one and wrote nothing for so long is taken for dead
ASK_UNTIL_H = 24.0                  # so long a platform is asked about a post whose publishing it did not answer; then it is left alone
MADE_UNTIL_H = 24.0                 # an Instagram container not worked through in so long is over
ASK_GAP_H = 2.0                     # one job with ffmpeg is asked for at most so often
WAKE_FROM_H, WAKE_TO_H = 24.0, 72.0      # a Short is stuck at this age
WAKE_DOWN_MIN = 5.0                 # it stays private at least so long, and "public" is believed only when read twice so far apart
WAKE_UNITS = 160                    # quota units a whole wake may need: private 50, title 50, public 50, the reads
WAKE_CARD_H = 2.0                   # still private after so long: the owner is told, once
WAKE_STALE_H = 24.0                 # so long after its closing, with no "YouTube said no" on record, a Short is opened only by his tap
HASH_TRIES, HASH_AGAIN_H, HASH_LAST_D = 8, 6.0, 30      # hashtags YouTube refused are tried again so often, so far apart, and never later than so many days
_TAG_LINE = re.compile(r"^[ \t]*#\w+(?:[ \t]+#\w+)*[ \t]*$")      # a line that holds hashtags and nothing else

def _paused():
    from whatifs.manage import paused
    return paused()

def _hours(a, b): return (b - a).total_seconds() / 3600.0

def _near(t, now, span):
    """Is t within `span` of now? A record stamped far in the future (a wrong clock) is not near: it never holds anything for ever."""
    return bool(t) and abs(now - t) < span

# ------------------------------------------------------------------ the record
def _read(fresh=False):
    """Every row of the helps: out of the tick's one batch while that stands (no request of its own, and this tab only grows); after a write of this job the store has forgotten the tab and reads it fresh, so a
    claim is judged on what the Sheet holds now. fresh=True, asked wherever it decides who sends: as the Sheet holds it now, however long ago this job last read it. A read that fails raises."""
    st = store()
    if fresh: st.header(TAB)
    return [r for r in st.rows(TAB) if r.get("stage") == STAGE]

def _of(rows, sid, feature): return [r for r in rows if str(r.get("episode_id")) == str(sid) and r.get("feature") == feature]

def _ev(r):
    try: v = json.loads(str((r or {}).get("evidence") or "{}"))
    except ValueError: return {}
    return v if isinstance(v, dict) else {}

def _put(sid, feature, status, now, **ev):
    store().append(TAB, [{"ts": iso(now), "episode_id": str(sid), "stage": STAGE, "feature": feature, "status": status, "evidence": json.dumps(ev, separators=(",", ":")), "promise": ""}])

def say(sid, platform, text, now=None):
    """One plain line where the post's row is (Release_Sheet, column reach), for the owner's weekly count. Never raises."""
    try:
        from whatifs import release as REL
        rec = next((r for r in REL.records(sid) if r.get("platform") == platform), None)
        if not rec or text in str(rec.get("reach") or ""): return
        have = str(rec.get("reach") or "")
        store().update_where(REL.TAB, {"id": sid, "platform": platform}, {"reach": ((have + "; " if have else "") + f"{(now or now_utc()):%d %b}: {text}")[:900]})
    except Exception as e: log(f"reach: the line of {sid} was not written: {scrub(e)[:120]}", "WARN", sid)

def released(sid, platform, state, now=None):
    """Publishing calls this after it wrote a platform's record. A live Reel is noted (its story and second opening come later, from the clock);
    a Short whose planned minute was moved gets that line on its row. Never raises and never reaches the sender."""
    try:
        from whatifs import release as REL
        if state not in (REL.DONE, REL.FLAWED): return
        if platform != "youtube": _put(sid, f"live|{platform}", "live", now or now_utc())
        elif S("ODD_MINUTE_ON", bool):
            if rows := _of(_read(), sid, "odd_minute"): say(sid, platform, str(_ev(rows[-1]).get("line") or ""), now)
    except Exception as e: log(f"reach: {sid}: {platform} was not noted: {scrub(e)[:120]}", "WARN", sid)

def _did(name, rows, now):
    """Once a day the mark that the decided check reads (whatifs/decided.py): this help ran."""
    if any(str(r.get("ts", ""))[:10] == iso(now)[:10] for r in _of(rows, "*", f"did|{name}")): return
    _put("*", f"did|{name}", "ran", now); log(f"{name}_did: this help ran today")

# ------------------------------------------------------------------ 2. an odd minute (cell ODD_MINUTE_ON)
def planned(t, film):
    """A planned public time never sits on :00, :15, :30 or :45: it moves 2 to 8 minutes LATER, always the same for the same film. It never leaves its
    quarter hour, so no day changes anywhere. Off, no film, or anything unreadable: t as it is."""
    try:
        if not t or not str(film or "") or not S("ODD_MINUTE_ON", bool) or t.minute % 15: return t
        return t + dt.timedelta(minutes=2 + int(hashlib.sha1(str(film).encode("utf-8")).hexdigest()[:8], 16) % 7)
    except Exception as e: log(f"reach: the odd minute was left out: {scrub(e)[:100]}", "WARN"); return t

def odd_hour(s, film, now=None):
    """A planned hour as it is written down (text), moved off the quarter mark and noted; what cannot be read, or no film, stays as it is."""
    t = parse_iso(s)
    if not t: return s
    moved = planned(t, film)
    if moved != t: noted(film, moved, now)
    return iso(moved)

def card_h(hours, film):
    """The hours a Short's card waits, so that the hour at which his silence posts it (counted from this moment) sits on no quarter mark."""
    try:
        t = now_utc() + dt.timedelta(hours=hours); return hours + _hours(t, planned(t, film))
    except Exception as e: log(f"reach: the card's hour was left as it was: {scrub(e)[:100]}", "WARN"); return hours

def noted(film, t, now=None):
    """One line that this film's planned time was moved off the quarter mark, once a film and hour. Never raises."""
    try:
        if not S("ODD_MINUTE_ON", bool) or not t or t.minute % 15 == 0: return
        words = f"odd minute: planned for {t.astimezone(dt.timezone.utc):%d %b %H:%M} UTC"
        rows = _of(_read(), film, "odd_minute")
        if rows and _ev(rows[-1]).get("line") == words: return
        _put(film, "odd_minute", "moved", now or now_utc(), line=words)
    except Exception as e: log(f"reach: the odd minute of {film} was not noted: {scrub(e)[:100]}", "WARN")

# ------------------------------------------------------------------ 4. hashtags later (cell HASHTAGS_AFTER_H)
def hashtags_h():
    try: return max(0.0, S("HASHTAGS_AFTER_H", float))
    except Exception: return 0.0

def strip_tags(text):
    """The text without its lines of hashtags; every other line as it was."""
    ls = str(text or "").split("\n"); keep = [l for l in ls if not _TAG_LINE.match(l)]
    return str(text or "") if len(keep) == len(ls) else "\n".join(keep).rstrip()

def held(tx):
    """release.texts as they are sent while HASHTAGS_AFTER_H > 0: no hashtag line on any platform. Words and tags stay. Never raises."""
    try:
        if hashtags_h() <= 0: return tx
        return {p: {k: strip_tags(v) if k in ("description", "caption") else v for k, v in x.items()} for p, x in tx.items()}
    except Exception as e: log(f"reach: the hashtags were not held back: {scrub(e)[:100]}", "WARN"); return tx

def as_sent(was, now_words):
    """The words a later pass compares with: what really went up, when it differs from today's only by the hashtag line (the cell was turned since)."""
    try: return was if isinstance(was, str) and was and strip_tags(was) == strip_tags(now_words) else now_words
    except Exception: return now_words

def _todays_tags(row):
    from whatifs import release as REL
    return [t for line in REL.texts(row)["youtube"]["description"].split("\n") if _TAG_LINE.match(line) for t in re.findall(r"#\w+", line)]

def _room(units, now):
    """The quota rule that exists (drift), and the day's reserve for uploads is left alone: a help never takes what a post needs."""
    from whatifs import drift as DR
    return DR.yt_allowed("update", now) and DR.yt_left("main", now) - units >= S("YT_QUOTA_RESERVE", int)

def add_hashtags(now):
    """A Short that went up without its hashtags gets today's at the end of its description once it has been public HASHTAGS_AFTER_H hours."""
    from whatifs import handback as HB, publish as PUB, release as REL
    if HB.hands_off(): return []      # QUIET1
    wait = hashtags_h(); rows = None; due = []
    for r in REL.records():
        sid, vid = str(r.get("id")), str(r.get("native_id") or "").strip()
        if r.get("platform") != "youtube" or not vid or r.get("state") not in (REL.DONE, REL.FLAWED, REL.FAILED) or r.get("note") in (REL.PUT_UP, REL.ON_ROW): continue      # it has an id: it is up
        sent = REL._js(r.get("sent"), {}); words = ((sent.get("snippet") or {}) if isinstance(sent, dict) else {}).get("description")
        t = parse_iso(r.get("ts"))
        if words is None or re.search(r"#\w", str(words)) or not t or _hours(t, now) < wait: continue      # it went up with them, or nothing says how it went up; queued is never later than public
        if rows is None: rows = _read()
        mine = _of(rows, sid, "hashtags|youtube")
        if any(x.get("status") in ("added", "there", "gave_up") for x in mine): continue
        last = parse_iso(mine[-1].get("ts")) if mine else None
        if last and _hours(last, now) < HASH_AGAIN_H: continue
        row = REL._short_row(sid); tags = _todays_tags(row) if row else []
        if tags: due.append((sid, vid, tags, len(mine)))
    if not due: return []
    seen = PUB.yt_look([v for _s, v, _t, _n in due[:50]])
    if seen is None: return []
    done = []
    for sid, vid, tags, tried in due[:50]:
        x = seen.get(vid)
        if x is None: _put(sid, "hashtags|youtube", "gave_up", now, why="gone"); continue
        up = parse_iso(x.get("published"))
        if x.get("privacy") != "public" or not up or _hours(up, now) < wait or waking(vid): continue
        if _hours(up, now) > wait + 24 * HASH_LAST_D: _put(sid, "hashtags|youtube", "gave_up", now, why="too old"); continue
        if not _room(51, now): log("reach: YouTube's quota has no room for the hashtags: they wait", "INFO"); break
        try: said = PUB.yt_add_hashtags(vid, tags)
        except Exception as e: said = ""; log(f"reach: {sid}: hashtags not added: {scrub(e)[:120]}", "WARN", sid)
        if said in ("added", "there"):
            _put(sid, "hashtags|youtube", said, now, vid=vid); say(sid, "youtube", "hashtags added", now); done.append(sid)
        elif said or tried + 1 >= HASH_TRIES:
            _put(sid, "hashtags|youtube", "gave_up", now, why=said or "refused"); say(sid, "youtube", "hashtags not added", now)
        else: _put(sid, "hashtags|youtube", "tried", now)
    return done

# ------------------------------------------------------------------ 1 and 5: what a story and a second opening share
def _fresh(r, now): return _near(parse_iso(r.get("ts")), now, dt.timedelta(minutes=CLAIM_STALE_MIN))

def _state(mine, now):
    """Where one story or second opening of one film on one platform stands: done | sent (only asked now, never sent again) | busy | waiting (a
    container not yet published) | spent (its tries) | open."""
    real = [r for r in mine if r.get("status") != "claim"]; got = {r.get("status") for r in real}
    if got & {"out", "skip", "gave_up"}: return "done"
    if "sending" in got: return "sent"
    if real and real[-1].get("status") in ("try", "resume") and _fresh(real[-1], now): return "busy"
    if next((r.get("status") for r in reversed(real) if r.get("status") in ("made", "failed")), "") == "made": return "waiting"
    return "spent" if sum(r.get("status") == "try" for r in real) >= TRIES else "open"

def _claim(sid, feature, now):
    """A mark when this run alone may work on it, else "": each writes its claim, waits and reads back; the FIRST claim since the last step stands."""
    from whatifs import release as REL
    mark = f"{os.environ.get('GITHUB_RUN_ID') or 'here'}-{uuid.uuid4().hex[:8]}"
    _put(sid, feature, "claim", now, mark=mark)
    if not FAKE: time.sleep(REL.CLAIM_WAIT_S)
    tail = []
    for r in _of(_read(fresh=True), sid, feature): tail = tail + [r] if r.get("status") == "claim" else []
    first = next((r for r in tail if _fresh(r, now)), None)
    return mark if first and _ev(first).get("mark") == mark else ""

def _before(sid, feature, mark, now):
    """What the sender calls right before the call that publishes: this run still holds it and nothing was ever sent, and "sending" goes on record.
    A raise here publishes nothing."""
    def note(box):
        mine = _of(_read(fresh=True), sid, feature)
        owner = next((_ev(r).get("mark") for r in reversed(mine) if r.get("status") in ("try", "resume")), "")
        if owner != mark or any(r.get("status") in ("sending", "out") for r in mine): raise RuntimeError("another run has it: nothing is published by this one")
        _put(sid, feature, "sending", now, **box)
    return note

def _meta(platform):
    from whatifs import release as REL, meta_keys as MK
    return not REL.connected(platform) and not MK.dead(MK.PAGE)

def _on(kind): return S("OWN_STORY_ON", bool) if kind == "story" else S("SECOND_OPENING_ON", bool)

def _label(kind): return "own story" if kind == "story" else "second opening"

def _refused_lately(rows, now):
    t = max((parse_iso(r.get("ts")) for r in _of(rows, "*", "second|instagram") if r.get("status") == "refused" and parse_iso(r.get("ts"))), default=None)
    return bool(t and now - t < dt.timedelta(days=TRIAL_REST_D))

def _normal(rec):
    """Did this Reel go out to everybody? A Trial Reel gets no second opening."""
    from whatifs import release as REL
    sent = REL._js(rec.get("sent"), {}); rc = rec.get("receipts") or {}
    return "trial_params" not in sent and (rc.get("trial") or [""])[0] != REL.SENT

def _due(now):
    """(the rows, [(sid, platform, kind, record)] that want a new try): Shorts whose Reel is live by our record."""
    from whatifs import release as REL
    rows = _read(); recs = {(str(r.get("id")), r.get("platform")): r for r in REL.records()}
    seen, out = set(), []
    resting = _refused_lately(rows, now)
    for x in rows:
        sid, feature = str(x.get("episode_id")), str(x.get("feature") or "")
        if not feature.startswith("live|") or (sid, feature) in seen: continue
        seen.add((sid, feature)); platform = feature[5:]; t = parse_iso(x.get("ts")); rec = recs.get((sid, platform))
        if not t or not rec or not str(rec.get("native_id") or "").strip() or rec.get("state") not in (REL.DONE, REL.FLAWED): continue
        age = _hours(t, now)
        had = str(rec.get("reach") or "")
        if _on("story") and "own story out" not in had and 0 <= age <= STORY_WINDOW_H and _state(_of(rows, sid, f"story|{platform}"), now) == "open": out.append((sid, platform, "story", rec))
        if _on("second") and "second opening out" not in had and platform == "instagram" and SECOND_AFTER_H <= age <= SECOND_UNTIL_H and not resting and _normal(rec) and _state(_of(rows, sid, f"second|{platform}"), now) == "open":
            out.append((sid, platform, "second", rec))
    return rows, out

# ------------------------------------------------------------------ where the answer begins, and the two cuts
def _lines(row):
    """[(start, end, words)] of the Short's spoken lines, from its line map; [] when it holds none."""
    try: return [(float(m[0]), float(m[1]), " ".join(str(m[5]).split())) for m in json.loads(row.get("line_map") or "[]")]
    except (ValueError, TypeError, IndexError): return []

def answer_at(row, sec):
    """The second at which the film's answer begins, as early as any record of it says (so that nothing of it is shown); None = no record says."""
    from whatifs import storyshort as ST, scenecut as SC
    lines = _lines(row); found = []
    if lines: found.append(lines[-1][0])      # at the latest, its last line
    if SC.scene_of(row):
        if len(lines) > 1: found.append(lines[-2][0])      # a scene ends on its answer, at most one short line after it
    elif ST.told(row):
        try:
            paper = json.loads(next(r.get("json") or "{}" for r in ST.rows() if str(r.get("short_id")) == str(row.get("id"))))
            beats = paper["beats"]; k = int((paper.get("one_question") or {}).get("answered") or 0)
            if not 0 < k <= len(beats): found.append(ST.turn_at(paper) * sec)
            else:
                long_ = lambda b: max(ST.beat_s(b), ST.mute_s(b) + ST.beat_words(b) / ST.WPS)
                found.append(sum(long_(b) for b in beats[:k - 1]) / (sum(long_(b) for b in beats) or 1) * sec)
                said = next((" ".join(str(l["say"]).split())[:30] for b in beats[k - 1:] for l in b["lines"]), "")
                found += [a for a, _b, words in lines if said and words.startswith(said[:len(words)])][:1]
        except (StopIteration, ValueError, KeyError, TypeError, IndexError, AttributeError): pass
    found = [x for x in found if x > 0]
    return min(found) if found else None

def story_end(row, sec):
    """Where the story of this film is cut: 15 to 30 seconds, before the answer, never the whole film; None = that cannot be."""
    a = answer_at(row, sec)
    limit = min(STORY_MAX_S, sec - 1.0, a - 0.3 if a is not None else 0.6 * sec)
    if limit < STORY_MIN_S: return None
    ends = [b + 0.25 for _a, b, _w in _lines(row) if STORY_MIN_S <= b + 0.25 <= limit]      # not in the middle of a sentence
    return max(ends) if ends else limit

def story_cut(path, out, end, platform, fps):
    """A new upright file of the film's first `end` seconds: 1080 x 1920, H.264, AAC 48 kHz, its own for each platform."""
    from whatifs import shorts2 as SH
    rate = fps if 24 <= fps <= 60 else 30
    vf = f"scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={rate:g}"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-t", f"{end:.3f}", "-map", "0:v:0", "-map", "0:a:0?", "-vf", TC.lead(path) + "," + vf, "-af", f"afade=t=out:st={end - 0.2:.3f}:d=0.2",
                    "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-b:a", "160k", *SH.CLEAN,
                    "-metadata", f"comment=story {platform}", "-movflags", "+faststart", out], check=True, timeout=600)
    return out

def strong_moment(path, row, sec):
    """The second at which the strongest later moment begins (HEAD_S long): the most that moves and stands out, after the opening and wholly before the
    answer; a dark stretch is none. None = there is no such moment."""
    import cv2
    a = answer_at(row, sec); first = max(3.0, 2 * HEAD_S); last = (a - 0.3 if a is not None else 0.7 * sec) - HEAD_S
    if last <= first: return None
    cap = cv2.VideoCapture(path); fps = float(cap.get(cv2.CAP_PROP_FPS) or 0)
    if fps <= 0: cap.release(); return None
    step = max(1, round(fps / 6)); seen = []; prev = None; n = 0
    while n / fps <= last + HEAD_S:
        ok = cap.grab()
        if not ok: break
        if n % step == 0:
            ok, frame = cap.retrieve()
            if not ok: break
            g = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (90, 160)).astype("float32")
            seen.append((n / fps, float(g.mean()), float(g.std()), float(abs(g - prev).mean()) if prev is not None else 0.0)); prev = g
        n += 1
    cap.release()
    best, at = -1.0, None
    for i, (t, *_x) in enumerate(seen):
        if not first <= t <= last: continue
        win = [s for s in seen[i:] if s[0] < t + HEAD_S]
        if not win or min(s[1] for s in win) < 30: continue
        score = sum(s[3] for s in win[1:]) / max(1, len(win) - 1) + 0.25 * sum(s[2] for s in win) / len(win)
        if score > best: best, at = score, t
    return at

def second_cut(path, out, at, fps):
    """The film with the picture of its first HEAD_S seconds replaced by the picture from `at`; every later picture stands where it stood, and the
    sound is copied, not one byte of it made again."""
    from whatifs import shorts2 as SH
    n = round(HEAD_S * fps); k = round(at * fps)
    graph = (f"[0:v]split=2[a][b];[a]trim=start_frame={k}:end_frame={k + n},setpts=PTS-STARTPTS[h];"
             f"[b]trim=start_frame={n},setpts=PTS-STARTPTS[t];[h][t]concat=n=2:v=1:a=0[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-filter_complex", graph, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", *SH.CLEAN, "-movflags", "+faststart", out], check=True, timeout=600)
    return out

# ------------------------------------------------------------------ making one (needs ffmpeg), and asking after one
def _said_no(e):
    """Did Instagram say no to Trial Reels for the account (not a time-out, a busy server or a dead key)?"""
    from whatifs import release as REL
    words = str(e)
    if type(e).__name__ == "Rejected" or "'error'" not in words or REL._passing(e) or re.search(r"['\"]code['\"]\s*:\s*190\b", words): return False
    return bool(re.search(r"(?i)\btrial|graduation", words) or re.search(r"['\"]code['\"]\s*:\s*(3|10|200)\b", words))

def _failed(sid, platform, kind, e, now):
    """A try that did not end in a post. What may have left is only asked about; what certainly did not is tried again, TRIES times."""
    feature = f"{kind}|{platform}"; why = scrub(e)[:160]
    log(f"reach: {sid}: the {_label(kind)} on {platform}: {why}", "WARN", sid)
    mine = _of(_read(), sid, feature)
    if kind == "second" and _said_no(e):
        _put("*", feature, "refused", now, why=why); _put(sid, feature, "skip", now, why="refused")
        say(sid, platform, f"second opening: Instagram refused a Trial Reel; not tried again for {TRIAL_REST_D} days", now)
    elif any(r.get("status") == "sending" for r in mine): return      # it may be out: asked later, never sent again
    elif type(e).__name__ == "Refused":      # the door to the public said no
        _put(sid, feature, "skip", now, why=why); say(sid, platform, f"{_label(kind)}: not sent", now)
    else:
        _put(sid, feature, "failed", now, why=why)
        if sum(r.get("status") == "try" for r in mine) >= TRIES: _put(sid, feature, "gave_up", now, why=why); say(sid, platform, f"{_label(kind)}: given up after {TRIES} tries", now)

def _make(sid, platform, kind, rec, now):
    """One story or second opening: claimed, on record as tried, cut from the master, sent. True when it is out."""
    from whatifs import publish as PUB, release as REL, publicdoor as DOOR
    feature = f"{kind}|{platform}"; row = REL._short_row(sid)
    if not row or DOOR.his_refusal(sid) or _took_down(row.get("yt_id")): return False      # JOB K30: a Short he took down is posted nowhere again
    mark = _claim(sid, feature, now)
    if not mark or _state(_of(_read(fresh=True), sid, feature), now) != "open": return False
    _put(sid, feature, "try", now, mark=mark)
    cut = os.path.join(WORK, sid, f"{sid}_{kind}_{platform}.mp4")
    try:
        path, _sha = REL.master_for(row, platform); shape = REL.probe(path)      # K85: the place's own file: a second opening keeps the ending, and YouTube's pointer is not true here
        if kind == "story":
            end = story_end(row, shape["sec"])
            if end is None:
                _put(sid, feature, "skip", now, why="answer too early"); say(sid, platform, "own story: none, its answer comes before second 15", now); return False
            story_cut(path, cut, end, platform, shape["fps"])
            nid = REL.story(platform, row, path, cut, _before(sid, feature, mark, now))
        else:
            at = strong_moment(path, row, shape["sec"])
            if at is None or shape["fps"] <= 0:
                _put(sid, feature, "skip", now, why="no later moment"); say(sid, platform, "second opening: none, no later moment to open on", now); return False
            second_cut(path, cut, at, shape["fps"])
            words = str(REL._js(rec.get("sent"), {}).get("caption") or held(REL.texts(row))["instagram"]["caption"])
            nid = REL.trial(row, path, cut, words, _before(sid, feature, mark, now))
        _put(sid, feature, "out", now, id=str(nid))
        say(sid, platform, "own story out" if kind == "story" else "second opening out (a Trial Reel)", now)
        return True
    except PUB.Processing as e: _put(sid, feature, "made", now, container=e.container); return False
    except Exception as e: _failed(sid, platform, kind, e, now); return False
    finally:
        if os.path.exists(cut):
            try: os.remove(cut)
            except OSError: pass

def _publish_waiting(sid, platform, kind, cid, now):
    """The container Instagram has now worked through: published once."""
    from whatifs import release as REL, publicdoor as DOOR
    feature = f"{kind}|{platform}"; row = REL._short_row(sid)
    if not row or not _on(kind) or not _meta(platform) or DOOR.his_refusal(sid) or _took_down(row.get("yt_id")): return
    mark = _claim(sid, feature, now)
    if not mark or _state(_of(_read(fresh=True), sid, feature), now) != "waiting": return
    _put(sid, feature, "resume", now, mark=mark)
    try:
        nid = REL.publish_made(row, cid, _before(sid, feature, mark, now))
        _put(sid, feature, "out", now, id=str(nid)); say(sid, platform, f"{_label(kind)} out", now)
    except Exception as e: _failed(sid, platform, kind, e, now)

def resolve(now):
    """What is still owed an answer: a container being worked through, and a post whose publishing the platform did not answer."""
    from whatifs import publish as PUB
    rows = _read()
    for sid, feature in dict.fromkeys((str(r.get("episode_id")), str(r.get("feature"))) for r in rows if str(r.get("feature")).startswith(("story|", "second|"))):
        if sid == "*": continue
        kind, platform = feature.split("|", 1); mine = _of(rows, sid, feature); state = _state(mine, now)
        if state not in ("waiting", "sent"): continue
        try:
            last = next(r for r in reversed(mine) if r.get("status") == ("sending" if state == "sent" else "made"))
            cid = str(_ev(last).get("container") or ""); age = _hours(parse_iso(last.get("ts")) or now, now)
            if not _meta(platform): continue
            if platform == "instagram":
                said = PUB.ig_container(cid)
                out = said == "PUBLISHED"
            else: said, out = "", PUB.fb_story_out(cid)
            if out:
                _put(sid, feature, "out", now, id=cid); say(sid, platform, f"{_label(kind)} out", now)
            elif state == "sent":
                if age >= ASK_UNTIL_H: _put(sid, feature, "gave_up", now, why="no answer"); say(sid, platform, f"{_label(kind)}: the platform never said whether it is out; left as it is", now)
            elif said == "FINISHED": _publish_waiting(sid, platform, kind, cid, now)
            elif said in ("ERROR", "EXPIRED") or age >= MADE_UNTIL_H: _put(sid, feature, "failed", now, why=said or "too long in the works")
        except Exception as e: log(f"reach: {sid}: the {_label(kind)} on {platform} was not looked after: {scrub(e)[:120]}", "WARN", sid)

def work(now=None):
    """In a job that has ffmpeg: every story and second opening that is due, MOST_A_RUN at most. Never raises. Returns those that are out."""
    out = []
    try:
        from whatifs import judgejob as JJ
        now = now or now_utc()
        if _paused() or not JJ.can_look() or not (_on("story") or _on("second")): return out
        _rows, due = _due(now)
        for sid, platform, kind, rec in [d for d in due if _meta(d[1])][:MOST_A_RUN]:
            try:
                if _make(sid, platform, kind, rec, now): out.append((sid, platform, kind))
            except Exception as e: log(f"reach: {sid}: the {_label(kind)} on {platform} was not made: {scrub(e)[:140]}", "WARN", sid)
    except Exception as e: log(f"reach: the stories and second openings were not looked at: {scrub(e)[:160]}", "WARN")
    return out

def ask_job(now):
    """The clock's machine has no ffmpeg: when a story or second opening is due, one job of the film judge's kind is started (it has it). Never beside a
    run of that workflow that is waiting or running: a newer pending run would take a waiting Short's place."""
    from whatifs import builds as BLD, judgejob as JJ, manage as MG
    if not (_on("story") or _on("second")): return False
    rows, due = _due(now)
    if not any(_meta(d[1]) for d in due): return False
    last = max((parse_iso(r.get("ts")) for r in _of(rows, "*", "ask|job") if parse_iso(r.get("ts"))), default=None)
    if last and _hours(last, now) < ASK_GAP_H: return False
    for cell in ("SHORTS_LAST_DISPATCH", "CASEFILES_LAST_DISPATCH", "COMPILATION_LAST_DISPATCH", "SET_LAST_DISPATCH"):
        t = parse_iso(S(cell))
        if t and now - t < dt.timedelta(minutes=JJ.JUST_SENT_MIN): return False
    runs = (MG._gh("/actions/workflows/special.yml/runs?per_page=20") or {}).get("workflow_runs") or []
    if any(r.get("status") != "completed" for r in runs): return False
    _put("*", "ask|job", "asked", now)
    return BLD.dispatch("special.yml", {"kind": JJ.KIND})

def marks(now):
    """The two daily marks of the stories and second openings, from the clock (a job's own output stays as it was when nothing is due)."""
    rows = _read()
    if _on("story"): _did("own_story", rows, now)
    if _on("second"): _did("second_opening", rows, now)

# ------------------------------------------------------------------ 3. a stuck Short, woken once (cell SHORT_WAKE_ON)
def _cell():
    try: v = json.loads(str(S("SHORT_WAKE_OPEN") or "") or "{}")
    except ValueError: return {}
    return v if isinstance(v, dict) and v.get("sid") and v.get("vid") else {}

def waking(vid=None):
    """Is a Short private by the wake right now (with vid: that very video)? Others then leave it alone. A cell that cannot be read is no "no": True, and they
    look again later. Never raises."""
    try:
        v = _cell(); return bool(v) and (vid is None or str(v["vid"]) == str(vid))
    except Exception as e: log(f"reach: the wake's cell could not be read, the video is left alone for now: {scrub(e)[:100]}", "WARN"); return True

def _wakes_open(rows):
    """{sid: {"vid", "at", "title2", "title", "mark", "shut", "opened", "trying", "refused"}} of the wakes not yet closed: by the log tab, and by the cell when the
    tab says nothing. title and mark: what YouTube showed at closing; shut: 1 = YouTube closed it, 0 = it never said so, None = the run died; opened: it took "public";
    trying: an opening was begun and its end is not written; refused: the last one is known not to have opened it."""
    out, closed, told = {}, set(), set()      # told: the tab itself says how far an opening of this wake came
    for r in rows:
        if r.get("feature") != "wake|youtube": continue
        sid = str(r.get("episode_id"))
        if r.get("status") == "taking": told.discard(sid)
        elif r.get("status") in ("restoring", "refused", "opened"): told.add(sid)
        if r.get("status") == "taking": e = _ev(r); out[sid] = {"vid": str(e.get("vid") or ""), "at": str(r.get("ts")), "title2": str(e.get("title2") or ""), "title": str(e.get("title") or ""), "mark": str(e.get("mark") or ""), "shut": None, "opened": False, "trying": False, "refused": False}
        elif r.get("status") in ("back", "left"): out.pop(sid, None); closed.add(sid)
        elif sid in out and r.get("status") in ("down", "unknown"): out[sid]["shut"] = 1 if r["status"] == "down" else 0
        elif sid in out and r.get("status") == "opened": out[sid].update(opened=True, trying=False)
        elif sid in out and r.get("status") == "restoring": out[sid].update(trying=True, refused=False)
        elif sid in out and r.get("status") == "refused": out[sid].update(trying=False, refused=True)
    cell = _cell(); sid = str(cell.get("sid") or "")
    if cell and sid not in out:
        if sid in closed: set_setting("SHORT_WAKE_OPEN", "")
        else: out[sid] = {"vid": str(cell["vid"]), "at": str(cell.get("at") or ""), "title2": str(cell.get("title2") or ""), "title": str(cell.get("title") or ""), "mark": str(cell.get("mark") or ""), "shut": cell.get("shut"), "opened": bool(cell.get("opened")), "trying": bool(cell.get("trying")), "refused": bool(cell.get("refused"))}
    elif cell:
        if out[sid]["shut"] is None: out[sid]["shut"] = cell.get("shut")
        out[sid]["opened"] = out[sid]["opened"] or bool(cell.get("opened"))
        if sid not in told:      # an older mark in the cell never undoes what the tab says
            for k in ("trying", "refused"): out[sid][k] = out[sid][k] or bool(cell.get(k))
    return out

def _note_cell(**k):
    """The cell beside the log tab: the same facts, for the day the tab cannot be written or read."""
    try:
        if c := _cell(): set_setting("SHORT_WAKE_OPEN", json.dumps(dict(c, **k), separators=(",", ":")))
    except Exception as e: log(f"reach: the wake's cell was not written: {scrub(e)[:120]}", "WARN")

def _try_put(*a, **k):
    """On the way back to public a record that cannot be written stops nothing."""
    try: _put(*a, **k)
    except Exception as e: log(f"reach: a step of the wake was not written down: {scrub(e)[:120]}", "ERROR")

def _tell(sid, vid, text, default="it is tried again at every run"):
    try:
        from whatifs import notify as NT
        if default != "it is tried again at every run": NT.close_key(f"uploads_private|wake|{sid}", "it stays private now")      # an older "tried again" card says the wrong thing
        NT.send("uploads_private", f"{text} https://studio.youtube.com/video/{vid}/edit", episode=sid, tier="now", default=default, dedupe_key=f"uploads_private|wake|{sid}")
    except Exception as e: log(f"reach: the card of the wake was not sent: {scrub(e)[:120]}", "ERROR", sid)

def _close(sid, vid, status, line, now):
    _try_put(sid, "wake|youtube", status, now, vid=vid, line=line)
    try:
        if str(_cell().get("sid") or "") == sid: set_setting("SHORT_WAKE_OPEN", "")
    except Exception as e: log(f"reach: the wake's cell was not cleared: {scrub(e)[:120]}", "WARN")
    if status == "back":
        try:
            from whatifs import notify as NT
            NT.close_key(f"uploads_private|wake|{sid}", "the Short is public again")
        except Exception as e: log(f"reach: the card of the wake was not closed: {scrub(e)[:120]}", "WARN")
    say(sid, "youtube", line, now)

def _unknown(sid, vid, late, e):
    """A look that failed is not an answer: nothing is opened, closed or given back on it, the next run looks again; after WAKE_CARD_H he is told."""
    log(f"reach: {sid}: a record of the wake could not be looked at, nothing is changed on that: {scrub(e)[:120]}", "WARN", sid)
    if late: _tell(sid, vid, "A Short of ours may still be private after a short pause we gave it: a record about it cannot be read just now. It is tried again at every run; you can also set it to Public yourself:")
    return "unread"

def _took_down(vid):
    """Did he take this video down himself (org/risk.his_own: his "Take it down", his own delete)? A read that fails raises."""
    return bool(vid) and any(r.get("rule") == "WATCH" and str(r.get("new")) == str(vid) and "his_delete" in str(r.get("numbers")) for r in store().rows("Decisions"))

def _closed(vid, x):
    """JOB K30: what closed a Short while the wake held it private, "" = nothing. Only a true answer says either: a record that cannot be read RAISES, and the
    caller changes nothing on it."""
    if (x or {}).get("kids"): return "YouTube marked it as made for kids"
    from whatifs import hdgate as HG, lastday as LD
    if _took_down(vid): return "you took it down"
    marks = (f"copyright_claim|{vid}", f"risk_gone|{vid}", f"risk_lock|{vid}", f"risk_lock|strike|{vid}", f"kids|{vid}", f"film_changed|{vid}|")
    if any(str(r.get("dedupe_key") or "").startswith(marks) for r in store().rows("Owner_Actions")) or any(str(k).startswith((f"claim|{vid}|", f"strike|{vid}")) for k in LD._matters()): return "a claim or a warning about it came in"
    if (row := HG.row(vid)) and row.get("state") in (HG.BLOCKED, HG.LOCKED, HG.KEPT): return "a check of it failed"
    return ""

def _declares(sid):
    """Does this film answer yes to YouTube's question about AI? A record that cannot be read raises: that is no "no"."""
    from whatifs import release as REL
    row = REL._short_row(sid); return bool(row and REL.ai_answer(row))

STAYS = "it stays private"

def _doubt(w, x, t0, now):
    """JOB K33 c: why it is not certain that this Short is private by the wake alone and untouched since, "" = certain."""
    if w.get("opened"): return "it was made public again and is private now"
    if w.get("trying"): return "we began to make it public again and how that ended is not written down"
    if w.get("shut") == 0: return "YouTube never said that we were the ones who closed it"
    if w.get("shut") is None and (not t0 or _hours(t0, now) >= WAKE_CARD_H): return "the run that closed it stopped before it wrote that down"
    if not w.get("mark"): return "what it looked like when it was closed is not written down"
    if x.get("mark") != w["mark"] or str(x.get("title") or "") not in (w.get("title"), w.get("title2") or w.get("title")): return "somebody has changed it since it was closed"
    if not w.get("refused") and (not t0 or _hours(t0, now) >= WAKE_STALE_H): return "it was closed more than a day ago and nothing written says why it is still private"
    return ""

def _back(sid, w, rows, now):
    """One wake that is open: make sure the Short is public again. Nothing here waits for a pause or a switch. A look that fails (YouTube, the Sheet) is not an
    answer: nothing is opened, closed or given back on it, and the next run looks again."""
    from whatifs import publish as PUB, publicdoor as DOOR, drift as DR, hdgate as HG
    vid = w["vid"]; t0 = parse_iso(w["at"])
    if _near(t0, now, dt.timedelta(minutes=WAKE_DOWN_MIN)): return "resting"
    mine = _of(rows, sid, "wake|youtube")
    late = bool(t0 and _hours(t0, now) >= WAKE_CARD_H)
    try:
        stopped = DOOR.his_refusal(sid, strict=True) or DOOR.verdict(sid)[0] == "fail"
        spent = not stopped and DR.yt_exceeded("main", now)
    except Exception as e: return _unknown(sid, vid, late, e)
    if stopped: _close(sid, vid, "left", "woken, then stopped by your word or the film judge: it stays private", now); return "left"
    if spent:
        if late: _tell(sid, vid, "A Short of ours is still private: YouTube's day of calls is used up. It is made public when the day starts again; you can also set it to Public yourself:")
        return "quota"
    seen = PUB.yt_look([vid]); x = (seen or {}).get(vid)
    was_back = next((parse_iso(r.get("ts")) for r in mine if r.get("status") == "public"), None)
    if was_back and x and x.get("privacy") == "private":
        _close(sid, vid, "left", "woken: it was public again and somebody has set it private since: it is left as it is", now)
        _tell(sid, vid, "A Short we woke was public again and is private now. It is left as it is. If it should be public, set it here:", STAYS); return "left"
    if seen is None:      # JOB K33 c: nothing is opened that could not be compared with what was written at closing
        if late: _tell(sid, vid, "A Short of ours may still be private: YouTube does not answer about it. It is asked again at every run; you can also set it to Public yourself:")
        return "unread"
    if seen is not None and x is None: _close(sid, vid, "left", "woken: YouTube does not show this video any more", now); return "left"
    if x and x.get("privacy") == "public":
        first = next((r for r in mine if r.get("status") == "public"), None)
        if not first: _try_put(sid, "wake|youtube", "public", now, vid=vid); return "seen"
        if _near(parse_iso(first.get("ts")), now, dt.timedelta(minutes=WAKE_DOWN_MIN)): return "seen"
        try: label = x.get("ai") is False and _declares(sid)
        except Exception as e: return _unknown(sid, vid, late, e)
        if label: PUB.yt_set_label(vid, True)      # a privacy change never costs the AI declaration
        _close(sid, vid, "back", "woken: it was private for a few minutes and is public again", now); return "back"
    if x and (x.get("privacy") != "private" or x.get("publish_at")):
        _close(sid, vid, "left", f"woken: somebody has set it {'to a time' if x.get('publish_at') else x.get('privacy')}: it is left as it is", now)
        _tell(sid, vid, "A Short was being woken and was then changed by hand, so it is left as it is. If it should be public, set it here:", STAYS); return "left"
    try: why = _closed(vid, x)
    except Exception as e: return _unknown(sid, vid, late, e)
    if why:      # JOB K30: what was closed while it was down stays closed
        _close(sid, vid, "left", f"woken, then {why}: it stays private", now); _tell(sid, vid, f"A Short of ours stays private: while it was down for a few minutes, {why}. If it should be public, set it here:", STAYS); return "left"
    if why := _doubt(w, x, t0, now):
        _close(sid, vid, "left", f"woken: {why}: it stays private", now); _tell(sid, vid, f"A Short of ours stays private, because {why}. If it should be public, set it here:", STAYS); return "left"
    from whatifs import handback as HB
    if HB.hands_off():      # QUIET1: a wake begun before the switch is ended by him, not by the program
        _close(sid, vid, "left", "woken: the program writes nothing now: it stays private", now); _tell(sid, vid, "A Short of ours stays private, because the program changes nothing on YouTube now. Set it to Public here:", STAYS); return "left"
    # private and untouched: public again (by the one module that makes a video public: hdgate.give_back)
    if w.get("title2") and not any(r.get("status") == "titled" for r in mine):
        try:
            if PUB.yt_set_title(vid, w["title2"]): _try_put(sid, "wake|youtube", "titled", now, vid=vid)
        except Exception as e: log(f"reach: the second title of {sid} was not set: {scrub(e)[:120]}", "WARN", sid)
    try: _put(sid, "wake|youtube", "restoring", now, vid=vid)      # on record BEFORE it is opened: else a later private could not be told from our own
    except Exception as e: return _unknown(sid, vid, late, e)
    _note_cell(trying=1, refused=0)
    took = None
    try: took = HG.give_back(sid, vid, now)
    except Exception as e: log(f"reach: {sid} could not be made public again: {scrub(e)[:120]}", "ERROR", sid)
    if took: _note_cell(opened=1, trying=0); _try_put(sid, "wake|youtube", "opened", now, vid=vid)      # JOB K33 c: from now on a private video is somebody's hand
    after = (PUB.yt_look([vid]) or {}).get(vid)
    if not took and (took is False or (after or {}).get("privacy") == "private"):      # YouTube said no, or shows it still closed: known not to be opened
        _note_cell(trying=0, refused=1); _try_put(sid, "wake|youtube", "refused", now, vid=vid)
    if after and after.get("privacy") == "public":
        _try_put(sid, "wake|youtube", "public", now, vid=vid)
        if after.get("ai") is False:
            try:
                if _declares(sid): PUB.yt_set_label(vid, True)
            except Exception as e: log(f"reach: the AI declaration of {sid} could not be set again: {scrub(e)[:120]}", "ERROR", sid)
        return "seen"
    log(f"reach: {sid} is still private after the wake ({'the change was sent' if took else 'YouTube did not take the change'}): tried again at the next run", "ERROR", sid)
    if late: _tell(sid, vid, "A Short of ours is still private after a short pause we gave it. It is tried again at every run; you can also set it to Public yourself:")
    return "private"

def restore(now=None):
    """First of all at every pass of the clock, paused or not, whatever the switch says: a Short the wake set private is public again. Never raises."""
    try:
        now = now or now_utc()
        try: rows = _read()
        except Exception as e:      # what became of a woken Short stands on that tab: not read = not known, nothing is opened or closed on it
            log(f"reach: the log tab could not be read: no woken Short is touched until it can ({scrub(e)[:100]})", "WARN")
            for sid, w in _wakes_open([]).items():
                if (t := parse_iso(w.get("at"))) and _hours(t, now) >= WAKE_CARD_H: _tell(sid, w["vid"], "A Short of ours may still be private after a short pause we gave it. Look here and set it to Public:")
            return
        for sid, w in _wakes_open(rows).items():
            try: _back(sid, w, rows, now)
            except Exception as e:
                log(f"reach: the wake of {sid} was not looked after: {scrub(e)[:160]}", "ERROR", sid)
                if (t := parse_iso(w.get("at"))) and _hours(t, now) >= WAKE_CARD_H: _tell(sid, w["vid"], "A Short of ours may still be private after a short pause we gave it. Look here and set it to Public:")
    except Exception as e: log(f"reach: the wake could not be looked after: {scrub(e)[:160]}", "ERROR")

def _marked(sid, vid):
    """A claim, a strike, a block or a person's hand on this film by any record of ours; True too when a record cannot be read."""
    try:
        from whatifs import publish as PUB, publicdoor as DOOR, hdgate as HG, lastday as LD
        if PUB.by_person(vid) or DOOR.hand_vid(sid) or DOOR.his_refusal(sid, strict=True): return True
        starts = (f"film_changed|{vid}|", f"copyright_claim|{vid}", f"risk_gone|{vid}", f"risk_lock|{vid}", f"risk_lock|strike|{vid}", f"kids|{vid}")
        for r in store().rows("Owner_Actions"):
            key = str(r.get("dedupe_key") or "")
            if key.startswith(starts) or key.startswith("risk_lock|strike") and r.get("status") == "OPEN": return True
        if any(str(k).startswith((f"claim|{vid}|", f"strike|{vid}")) for k in LD._matters()): return True
        row = HG.row(vid)
        return bool(row) and row.get("state") not in (HG.PUBLIC, HG.CAP)
    except Exception as e: log(f"reach: the marks of {sid} could not be read ({scrub(e)[:100]}): it is not woken", "WARN", sid); return True

def second_title(row, shown):
    """The second title the row holds: a story's own other title, else the second of packaging.short_titles; "" = none that may stand there."""
    try:
        from whatifs import release as REL, publish as PUB, packaging as PK, storycold as COLD, storyshort as ST
        cands = []
        if ST.told(row) and (paper := dict(COLD._stories()).get(str(row.get("id")))) and paper.get("beats"): cands.append(COLD._other_title(paper, shown))
        cands += PK.short_titles(row)[1:2]
        for t in cands:
            t = " ".join(str(t or "").split())
            if t and t.lower() != str(shown or "").lower() and len(t) <= 100 and not PUB.raw(t) and not REL.text_issues("youtube", t): return t
    except Exception as e: log(f"reach: the second title of {row.get('id')} was not read: {scrub(e)[:100]}", "WARN")
    return ""

def wake(now):
    """At most one a day: a public Short, 24 to 72 hours old, under SHORT_WAKE_VIEWS views in YouTube's own answer of this run, clean on every record:
    written down, then set private. `restore` brings it back at the next tick."""
    from whatifs import publish as PUB, publicdoor as DOOR, release as REL, launch as LA, lastday as LD, ypp as YPP
    from whatifs import handback as HB
    if not S("SHORT_WAKE_ON", bool) or HB.hands_off() or _paused() or not LA.uploads_open() or LD.strike_until(now) or YPP.in_review(now): return ""      # nothing is hidden while YouTube may be reading the channel
    rows = _read(); _did("short_wake", rows, now)
    mine = [r for r in rows if r.get("feature") == "wake|youtube"]
    if waking() or _wakes_open(rows): return ""
    if any(r.get("status") == "taking" and now - (parse_iso(r.get("ts")) or now) < dt.timedelta(hours=24) for r in mine): return ""
    if not _room(WAKE_UNITS, now): return ""
    had = {str(r.get("episode_id")) for r in mine}; films = []
    for r in REL.records():
        sid, vid = str(r.get("id")), str(r.get("native_id") or "").strip(); t = parse_iso(r.get("ts"))
        if (r.get("platform") != "youtube" or not vid or sid in had or "woken" in str(r.get("reach") or "") or r.get("state") not in (REL.DONE, REL.FLAWED)
                or r.get("note") in (REL.PUT_UP, REL.ON_ROW) or not t or now - t > dt.timedelta(days=14)): continue      # an open record is still read by Publishing, which takes "private" for YouTube's lock
        row = REL._short_row(sid)
        if row and row.get("status") == "POSTED" and str(row.get("yt_id") or "") == vid: films.append((sid, vid, row))
    if not films: return ""
    seen = PUB.yt_look([v for _s, v, _r in films[-50:]])
    if not seen: return ""
    floor = S("SHORT_WAKE_VIEWS", int); good = []
    for sid, vid, row in films[-50:]:
        x = seen.get(vid) or {}; up = parse_iso(x.get("published"))
        if (x.get("privacy") != "public" or x.get("publish_at") or x.get("views") is None or x["views"] >= floor or not up or not WAKE_FROM_H <= _hours(up, now) <= WAKE_TO_H
                or x.get("upload") != "processed" or x.get("rejected") or x.get("blocked") or x.get("adult") or x.get("licensed") or x.get("kids")): continue
        good.append((up, sid, vid, row, x))
    for _up, sid, vid, row, x in sorted(good, key=lambda g: (g[0], g[1])):      # the oldest first: it has the least time left
        if _marked(sid, vid): continue
        ok, why = DOOR.may_go_public(sid, "the wake of a stuck Short", None, "short", now, vid=vid)      # would the door let it back? Else it is not taken down
        if not ok: log(f"reach: {sid} is not woken: {why}", "INFO", sid); continue
        title2 = second_title(row, x.get("title")); was = {"title": str(x.get("title") or ""), "mark": x.get("mark")}
        _put(sid, "wake|youtube", "taking", now, vid=vid, views=x["views"], title2=title2, **was)      # on record BEFORE it is done
        set_setting("SHORT_WAKE_OPEN", json.dumps({"sid": sid, "vid": vid, "at": iso(now), "title2": title2, **was}, separators=(",", ":")))
        took = None
        try: took = PUB.yt_set_privacy(vid, "private")
        except Exception as e: log(f"reach: {sid}: the answer to the wake was lost: {scrub(e)[:120]}", "WARN", sid)
        if not took:      # JOB K33 c: refused, or the answer was lost: did we close it?
            there = str(((PUB.yt_look([vid]) or {}).get(vid) or {}).get("privacy") or "")
            if there == "private": took = True
            elif took is False and there == "public": _close(sid, vid, "back", "woken: YouTube did not take the change, it stayed public", now); return ""
        _note_cell(shut=1 if took else 0)
        _try_put(sid, "wake|youtube", "down" if took else "unknown", now, vid=vid)
        say(sid, "youtube", f"woken: {x['views']} views after a day, private for a few minutes", now)
        return sid
    return ""

# ------------------------------------------------------------------ the clock's pass (after Publishing's own)
def tick(now=None):
    """Hashtags that are due, answers still owed, a job with ffmpeg started when a story or second opening is due, and at most one wake. Each on its
    own; never raises; nothing while paused."""
    try:
        now = now or now_utc()
        if _paused(): return
    except Exception as e: log(f"reach: skipped ({scrub(e)[:100]})", "WARN"); return
    for step in (marks, add_hashtags, resolve, ask_job, wake):
        try: step(now)
        except Exception as e: log(f"reach: {step.__name__} skipped: {scrub(e)[:160]}", "WARN")

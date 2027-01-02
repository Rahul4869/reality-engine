"""The ladder (Growth and Learning, D10): every topic starts as a Short - each Short's real numbers are written onto one record, the promote rule picks the long video's topic by code, a long video without a promoted Short is refused unless the owner's override is recorded, and a winner's follow-up Short is ordered with a clock. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, math, os, re, zipfile
from whatifs.core import S, log, store, iso, now_utc, parse_iso, scrub

TAB = "Ladder"
CANDIDATE = ("POSTED", "READ")          # a Short that can still be promoted (READ = it has a reading)
TAKEN = ("PROMOTED", "USED")            # its topic has a long video, or is the next one
LAPSE_X = 2                             # a follow-up order this many times its clock old is given up (the wave has passed)
MEASURES = ("engaged", "watched", "subs_rate", "shares_rate")      # what the promote rule ranks a measured Short on
THIN_OF_BEST = 0.10                     # a measured Short with under this share of the pool's best engaged views is thin evidence too (a rate from few viewers must not outvote reach)
QUEUE = "Breakout_Queue"

def on():
    """Does the ladder bind long videos? Only while Shorts are made at all: with the Shorts track off no topic could ever climb."""
    return S("LADDER_ON", bool) and S("SHORTS_TRACK_ON", bool)

def _n(v, d=0.0):
    try: return float(v)
    except (TypeError, ValueError): return d

def rows():
    try: return store().rows(TAB)
    except Exception: return []

def row(i):
    return next((r for r in rows() if r.get("id") == i), None) if i else None

def order_row(key):
    """v12 V4: the Ladder row of a follow-up order's key - a Short's own id, or the episode id of the long video made about it (one rule for a breakout)."""
    return row(key) or (next((r for r in rows() if key and r.get("episode_id") == key), None))

def _set(i, **kw): store().update(TAB, "id", i, kw)

def _note(r, add): return (str(r.get("note") or "") + ("; " if r.get("note") else "") + add)[:300]

def posted_at():
    """{Short id: when it really went public} - a Short the owner had to approve first is public later than it was made."""
    return {r.get("id"): r.get("posted") for r in rows() if r.get("posted")}

# ------------------------------------------------------------------ a Short enters, and what it was made of is kept
def keep(ep, wd, sc, pl, tl):
    """Keep what a Short was made of - every paid clip as made, every start picture, the script, the plan and the voice timeline - as ONE archive in
    Drive: the opening of the long video its topic may earn. A story's archive also holds the sheet of every person drawn for it (storypics.sheets), its voices and the
    whole story: without them nobody can draw the same people again, or give the film another sound. Returns the Drive id ('' when it could not be kept: a Short is never lost for that)."""
    try:
        from whatifs import publish as PUB
        z = os.path.join(wd, f"{ep}_footage.zip"); clips = 0
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
            for s in (pl or {}).get("shots") or []:
                if s.get("src") == "loop": continue                      # the loop shot is the first clip played backwards: nothing new to keep
                for name in dict.fromkeys((f"c{s['i']}.mp4", f"f{s['i']}.png", s.get("clip") or f"c{s['i']}.mp4")):      # "clip" = the file a story's film shows there (storyrun.film): the clip with what was laid on it
                    p = os.path.join(wd, name)
                    if os.path.exists(p): f.write(p, name); clips += name.endswith(".mp4")
            for name in sorted(os.listdir(wd)):
                if re.fullmatch(r"sheet_[A-Z0-9_]+\.png", name) or (name in ("voice.wav", "sound_voice.flac", "sound_music.flac", "sound_effects.flac") and (sc or {}).get("story")): f.write(os.path.join(wd, name), name)      # its sound in three files (storysound.tracks); its voices: storyrun.remix gives the film another sound without them being read again
            f.writestr("short.json", json.dumps({"id": ep, "script": {k: (sc or {}).get(k) for k in ("title", "promise", "beats") + (("story",) if (sc or {}).get("story") else ())}, "plan": pl, "timeline": tl}, ensure_ascii=False, default=str))
        if not clips: raise RuntimeError("no clip was found to keep")
        fid, _url = PUB.drive_upload(z, f"{ep}_footage.zip")
        return str(fid)
    except Exception as e:
        log(f"the footage of Short {ep} was not kept ({scrub(e)[:120]}): its long video would have to open with new pictures", "WARN", ep); return ""

def enter(rec, topic=None, footage="", hook_line=""):
    """A Short that was made takes its step on the ladder (once per Short). A follow-up belongs to the topic of the Short it follows - C5: not one
    that told a judged premise of its own (`new_subject`): its numbers speak for that premise. v12 V2b (issue 129):
    `hook_line` = the Short's SPOKEN first line (`opening.hook_of`), kept on the row - `hook` holds the name of its hook archetype."""
    st = store(); sid = str((rec or {}).get("id") or "")
    if not sid or any(r.get("id") == sid for r in st.rows(TAB)): return False
    parent = row(str((topic or {}).get("follow_of") or "")); yt = str(rec.get("yt_id") or "")
    note = (f"follow-up of {parent['id']}" if parent else "") + ("" if footage else ("; " if parent else "") + "footage not kept")
    if (topic or {}).get("origin") == "viewer": note += ("; " if note else "") + f"viewer question {topic.get('comment_id') or ''}"      # v12 PK3: the anchor a later reply needs and the source of shorts2._viewer_week
    st.append(TAB, [{"id": sid, "topic": ((parent or {}).get("topic") if not (topic or {}).get("new_subject") else "") or sid, "premise": str(rec.get("premise") or ""), "title": str(rec.get("title") or "")[:120],
                     "format": rec.get("format", ""), "hook": rec.get("hook", ""), "yt_id": yt, "posted": (rec.get("ts") or iso()) if yt else "", "state": "POSTED" if yt else "MADE",
                     "footage": footage, "by": "D14", "note": note,
                     "hook_line": str(hook_line or "")}])
    return True

def went_public(sid, yt_id, now=None):
    """v12 V2c-b2: Publishing put a Short on YouTube (at once, after the owner's Approve, or when uploads opened): its ladder row gets the id and its
    clock starts NOW - the numbers of its first days are counted from the moment viewers could see it. Once per Short."""
    r = row(sid)
    if not r or r.get("state") != "MADE" or not yt_id: return False
    _set(sid, yt_id=str(yt_id), posted=iso(now or now_utc()), state="POSTED")
    from whatifs import publish as PUB; PUB.seen_public(yt_id, now)            # v12 V4b step 2: code sees this Short public - its render is on the ledger as public
    return True

def _drop_footage(r):
    fid = str(r.get("footage") or "")
    if not fid: return
    try:
        from whatifs import publish as PUB; PUB.drive_delete(fid)
    except Exception as e: log(f"kept footage {fid} not deleted: {scrub(e)[:80]}", "WARN")

def _hd_waiting(yt_id):
    """True when tab HD_Wait holds this video still private (or cannot be read: never judged public): its public hour has not come yet."""
    try:
        from whatifs import hdgate as HG
        r = HG.row(yt_id)
    except Exception: return True
    return bool(r and r.get("state") not in (HG.PUBLIC, HG.CAP))

def _leaves(r, why, short):
    """What is written on the row of a Short that leaves the ladder with the window: its kept footage goes - unless the long film of its set is still to be made from it (storyshort.set_waits); then it goes at the
    first reading after that film. A tab Stories that cannot be read deletes nothing: {} = asked again at the next reading. Only a story is asked."""
    from whatifs import storyshort as STY
    try: stays = STY.told(short) and STY.set_waits(r["id"])
    except Exception as e: log(f"Short {r['id']}: whether a set still needs its footage was not read ({scrub(e)[:80]}): nothing is deleted", "WARN", r["id"]); return {}
    if stays: return {"state": "PASSED", "note": _note(r, why)}
    _drop_footage(r); return {"state": "PASSED", "note": _note(r, why), "footage": ""}

def drop_masters(now=None, st=None, limit=10):
    """v12 B10 (issue 114): the Drive does not fill. A Short's master and cover leave Drive only when ALL hold: the id is the one RECORDED on
    the Short's own row (never a search by name, never a file this pipeline did not make); every record of the Short on the release sheet is
    DONE - sent, read back, matched - and YouTube's is among them; the Short went PUBLIC (`posted` on its ladder row) more than SHORT_MASTER_KEEP_DAYS days ago ("0" = keep
    everything). At most `limit` Shorts a call. Returns the ids of the Shorts whose files were deleted."""
    from whatifs import publish as PUB, release as REL
    keep = S("SHORT_MASTER_KEEP_DAYS", int)
    if keep <= 0: return []
    now = now or now_utc(); st = st or store(); gone, recs = [], {}
    for r in st.rows("Release_Sheet"): recs.setdefault(r.get("id"), {})[r.get("platform")] = r.get("state")
    for r in st.rows("Specials"):
        if len(gone) >= limit: break
        refs = [str(r.get(k) or "") for k in ("file", "cover")] + re.findall(r";meta_file=([^;]+)", str(r.get("turns") or "")); states = recs.get(r.get("id")) or {}
        if r.get("kind") != "short" or not r.get("yt_id") or not any(x.startswith("drive:") for x in refs): continue
        if states.get("youtube") != REL.DONE or any(v != REL.DONE for v in states.values()): continue
        t0 = parse_iso((row(r["id"]) or {}).get("posted"))            # the PUBLIC time - the cell `went_public` writes - never `made`
        if not t0: continue                                           # no public time on its ladder row: it never went public - kept
        if (now - t0).days <= keep: continue
        res = [PUB.drive_delete(x[len("drive:"):]) for x in refs if x.startswith("drive:")]
        if any(v is False for v in res):          # v12 B10 (issue 114): Drive refused or did not answer - the row keeps its recorded ids and is tried again at the next reading; never called gone
            log(f"Short {r['id']}: Drive did not delete its master or cover - its row keeps the ids; tried again at the next reading", "WARN"); continue
        st.update("Specials", "id", r["id"], {"file": f"deleted:{iso(now)[:10]}", "cover": ""}); gone.append(r["id"])      # the row says when its master left
        st.append("Org_Audit", [{"ts": iso(now), "kind": "housekeeping", "run_id": "", "dept": "D12", "trigger": "drop_masters", "episode_id": r["id"], "outcome": "deleted", "note": f"master and cover left Drive: public on every platform, read back; made {r.get('made')}"}])
        log(f"Short {r['id']}: its master and cover left Drive (public on every platform, read back, made {r.get('made')})", episode=r["id"])
    return gone

# ------------------------------------------------------------------ the reading: both clocks written onto the record
def read(now=None):
    """Write what is known about every Short that can still be promoted onto its row. No API call reads a number here (the one Drive call is drop_masters' delete, none at SHORT_MASTER_KEEP_DAYS 0): the SLOW clock's numbers (engaged
    views, share watched, subscribers, shares - 48 to 72 hours late) were read by the learning job (`brain.ingest_shorts`, tab Analytics) and the
    FAST clock's public views at the 24-hour and 48-hour mark by the tick's monitor (tab Monitor48). A reading counts as 'measured' only when it
    covers the Short's first LADDER_READ_DAYS processed days; a Short past LADDER_WINDOW_DAYS is passed over and its kept footage deleted.
    Returns how many rows changed."""
    from whatifs import brain as BR
    now = now or now_utc(); st = store(); n = 0
    sp = {r.get("id"): r for r in st.rows("Specials")}
    an = {r.get("yt_id"): r for r in st.rows("Analytics") if r.get("yt_id")}
    mon = {r.get("yt_id"): r for r in st.rows("Monitor48") if r.get("yt_id")}
    win = max(1, S("LADDER_WINDOW_DAYS", int))
    from whatifs import storyshort as STY
    from whatifs import shorts2 as SH                                   # JOB 26 D11 (T21b): a made Short whose ladder step failed once takes it now
    have = {r.get("id") for r in st.rows(TAB)}
    for s0 in sp.values():
        t = parse_iso(s0.get("made") or s0.get("ts"))
        if s0.get("kind") == "short" and s0.get("id") not in have and SH._made(s0) and t and (now - t).days <= win and enter(s0):
            log(f"Short {s0['id']}: it was made but had no step on the ladder - added now, without its kept footage", "ERROR", s0["id"])
    for r0 in st.rows(TAB):
        r = dict(r0); upd = {}
        if r.get("state") == "MADE":                                     # it waited for the owner's Approve: public once its row on tab Specials has a YouTube id - and the HD gate is no longer holding it private
            y = str((sp.get(r["id"]) or {}).get("yt_id") or "")
            if y and _hd_waiting(y): y = ""                              # still private on the gate: its clock starts when it opens the film, never at the upload
            if y: upd.update(yt_id=y, posted=iso(now), state="POSTED"); r.update(upd)
            else:                                                            # v12 V2c-b2: made and never public (never approved, uploads never opened): it leaves the ladder with the window
                t = parse_iso((sp.get(r["id"]) or {}).get("made") or (sp.get(r["id"]) or {}).get("ts"))
                if t and (now - t).days > win and (sp.get(r["id"]) or {}).get("status") != SH.HAND_WAITS:      # whose file a person may still put up
                    upd.update(_leaves(r, f"made on {t:%d %b} and never public: it left the {win}-day window", sp.get(r["id"])))
        if r.get("state") in CANDIDATE:
            t = parse_iso(r.get("posted"))
            if t and (now - t).days > win:
                upd.update(_leaves(r, f"left the {win}-day window without a long video", sp.get(r["id"])))
            else:
                a = an.get(r.get("yt_id")); m = mon.get(r.get("yt_id")) or {}
                if a and a.get("days") not in (None, "") and BR.reading_complete(a):
                    upd.update(evidence="measured", days=int(_n(a.get("days"))), views=int(_n(a.get("views"))), engaged=int(_n(a.get("engaged_views"))),
                               watched=round(_n(a.get("avg_view_pct")), 1), shares=int(_n(a.get("shares"))), subs=int(_n(a.get("subs"))), first=str(a.get("first_json") or ""))
                for k in ("v24", "v48"):
                    if m.get(k) not in (None, ""): upd[k] = int(_n(m.get(k)))
                ev = upd.get("evidence") or r.get("evidence") or ""
                if not ev and upd.get("v48", r.get("v48")) not in (None, ""): ev = upd["evidence"] = "public"
                if ev or _n(r.get("multiple")) > 0: upd["state"] = "READ"
        if r0.get("state") == "PASSED" and r0.get("footage") and STY.told(sp.get(r["id"])):      # it stayed for the long film of its set: that film is there now
            try: over = bool(STY.set_of(r["id"])) and not STY.set_waits(r["id"])
            except Exception as e: over = False; log(f"Short {r['id']}: its set was not read ({scrub(e)[:80]})", "WARN", r["id"])
            if over: _drop_footage(r); upd["footage"] = ""
        changed = {k: v for k, v in upd.items() if str(r0.get(k, "") if r0.get(k) is not None else "") != str(v)}
        if changed: st.update(TAB, "id", r0["id"], dict(changed, read_at=iso(now))); n += 1
    try: drop_masters(now, st)
    except Exception as e: log(f"Short masters not swept ({type(e).__name__}): {scrub(e)[:120]} - the Drive is not being cleared until this is fixed", "ERROR")      # a Drive fault may not stop the ladder's reading - never a quiet WARN (RULING_B10D)
    return n

# ------------------------------------------------------------------ the promote rule (pure code)
def wilson(k, n, z=1.96):
    """The lower bound of the Wilson score interval for k of n (95%): a share that few viewers produced is trusted less than the same share from many."""
    k, n = max(0.0, _n(k)), _n(n)
    if n <= 0: return 0.0
    p = min(1.0, k / n)
    return max(0.0, (p + z * z / (2 * n) - z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)) / (1 + z * z / n))

def measures(r):
    """What the promote rule ranks one measured Short on: {engaged, watched, subs_rate, shares_rate} (higher is better for each)."""
    e = _n(r.get("engaged"))
    return {"engaged": e, "watched": _n(r.get("watched")), "subs_rate": wilson(r.get("subs"), e), "shares_rate": wilson(r.get("shares"), e)}

def _borda(group):
    """Order a group of measured Shorts by the sum of their ranks over MEASURES (1 = best; equal values share a rank); ties go to the more engaged
    views, then to the newer Short. Returns [(row, rank sum)]."""
    ms = {r["id"]: measures(r) for r in group}; total = {r["id"]: 0 for r in group}
    for k in MEASURES:
        vals = sorted({ms[i][k] for i in ms}, reverse=True)
        for i in ms: total[i] += vals.index(ms[i][k]) + 1
    def newer(r): t = parse_iso(r.get("posted")); return -(t.timestamp() if t else 0.0)
    return sorted(((r, total[r["id"]]) for r in group), key=lambda x: (x[1], -ms[x[0]["id"]]["engaged"], newer(x[0])))

def rank(cands, min_engaged=None):
    """The promote rule: (class, [(row, why)]) - the best non-empty class of evidence, best first. (1) 'winner': a Short the fast clock declared, by
    its multiple of the channel's median. (2) 'measured': the lowest sum of ranks over engaged views, share watched, subscribers per engaged view and
    shares per engaged view (the two rates by their Wilson lower bound). THIN EVIDENCE - a Short under LADDER_MIN_ENGAGED engaged views, or under
    THIN_OF_BEST of the pool's best - comes after every other Short and says so: the Wilson bound shrinks a rate from few viewers, it cannot make
    2 of 20 lose to 30 of 2,000 by itself. (3) 'public': public views at the 48-hour mark. Engaged views divided by views is never ranked on: a
    replay of a looping Short is a view and never an engaged view."""
    lo = S("LADDER_MIN_ENGAGED", int) if min_engaged is None else min_engaged
    win = sorted((r for r in cands if _n(r.get("multiple")) > 0), key=lambda r: -_n(r.get("multiple")))
    if win: return "winner", [(r, f"a winner: {_n(r.get('multiple')):.1f} times the channel's usual views at the same age") for r in win]
    meas = [r for r in cands if r.get("evidence") == "measured"]
    if meas:
        out = []; lo = max(lo, THIN_OF_BEST * max(_n(r.get("engaged")) for r in meas))
        for thin, group in ((False, [r for r in meas if _n(r.get("engaged")) >= lo]), (True, [r for r in meas if _n(r.get("engaged")) < lo])):
            for r, tot in _borda(group):
                out.append((r, f"{int(_n(r.get('engaged')))} engaged views, {_n(r.get('watched')):.0f}% watched, "      # TOOLS PART B W6: its numbers in words, never "rank sum 5 over 4 measures among 2"
                               f"{int(_n(r.get('subs')))} subscribers, {int(_n(r.get('shares')))} shares in {int(_n(r.get('days')))} days"
                               + (f"; THIN EVIDENCE (under {lo:.0f} engaged views)" if thin else "")))
        return "measured", out
    pub = sorted((r for r in cands if r.get("evidence") == "public"), key=lambda r: -_n(r.get("v48")))
    if pub: return "public", [(r, f"public views only (the true numbers are not processed yet): {int(_n(r.get('v48')))} at the 48-hour mark") for r in pub]
    return "", []

def candidates(rs=None):
    """The Shorts that can be promoted now: they have a reading, and their TOPIC has no long video and is not waiting for one."""
    rs = rows() if rs is None else rs
    used = {r.get("topic") for r in rs if r.get("state") in TAKEN}
    return [r for r in rs if r.get("state") == "READ" and r.get("topic") not in used]

def waiting(rs=None):
    """The promoted Short that waits for its long video (the oldest), or None."""
    return next((r for r in (rows() if rs is None else rs) if r.get("state") == "PROMOTED"), None)

OWN_GROUND = ("part2",)      # an override row that is ONE video's own ground (salvo.ground): never handed to another video, to his tap or to claim()

def waiting_override(rs=None):
    return next((r for r in (rows() if rs is None else rs) if r.get("state") == "OVERRIDE" and str(r.get("by") or "") not in OWN_GROUND), None)

# ------------------------------------------------------------------ D10's run: promote
def _promote(now):
    read(now); rs = rows()
    have = waiting(rs)
    if have: return {"row": have, "new": False, "class": "", "pool": 0, "why": "already promoted"}
    cands = candidates(rs); klass, order = rank(cands)
    if not order: return {"row": None, "new": False, "class": "", "pool": len(cands), "why": why_not(now, rs)}
    best, why = order[0]
    _set(best["id"], state="PROMOTED", promoted_at=iso(now), score=f"{klass}: {why}"[:300], by="D10")
    log(f"ladder: Short {best['id']} ('{best.get('title')}') is promoted to the next long video - {klass}: {why}")
    return {"row": row(best["id"]), "new": True, "class": klass, "pool": len(cands), "why": why}

def m_promote(out):
    r = (out or {}).get("row") or {}
    return {"promoted": 1 if (out or {}).get("new") else 0, "pool": int((out or {}).get("pool") or 0), "engaged": int(_n(r.get("engaged"))), "watched": _n(r.get("watched"))}

def _promote_memos(out, brief):
    """emit hook: a promotion is told to the departments that will make the long video (a performance memo: the Short's real numbers)."""
    r = (out or {}).get("row")
    if not r or not (out or {}).get("new"): return []
    met = {k: r.get(k) for k in ("views", "engaged", "watched", "shares", "subs", "days", "v24", "v48", "multiple") if r.get(k) not in (None, "")} or {"class": out.get("class")}
    return [{"type": "performance_memo", "from_dept": "D10", "to_depts": ["D4", "D14", "D9"], "subject": f"Short {r['id']} is promoted: its topic gets the next long video"[:140],
             "body": {"window": "48h", "video": str(r["id"])[:60], "metrics": met, "changes": [f"promoted ({out.get('class')}): {str(out.get('why'))[:240]}", f"the topic: {str(r.get('premise'))[:240]}"]},
             "dedupe_key": f"ladder|promote|{r['id']}",
             "evidence": [{"source": f"Ladder:{r['id']}", "date": iso()[:10], "type": "own data", "finding": f"{out.get('class')}: {str(out.get('why'))[:260]}"}]}]

def promote(now=None):
    """Growth and Learning's run `promote`: read both clocks, and when no promoted Short is waiting, promote the best candidate by the rule. Returns
    the waiting row (new or not) or None. Called when a long video is about to start - never on a schedule a dropped job could miss."""
    from whatifs.org import runner as ORG
    now = now or now_utc()
    out = ORG.work("D10", "promote", "", lambda b: _promote(now), measure=m_promote, emit=_promote_memos)
    r = (out or {}).get("row")
    if r and out.get("new"):
        try:
            from whatifs import notify as NT
            NT.send("ladder", f"Next long video: \"{r.get('title') or r.get('premise')}\" - its Short did best of {out.get('pool')} ({out.get('class')}: {str(out.get('why'))[:200]}). "
                    "Nothing to do: tap Not this one only if you want another topic.", [("Not this one", f"LADDER SKIP {r['id']}")], tier="digest", default="this topic is made",
                    expires_h=72, dedupe_key=f"ladder|promote|{r['id']}")
        except Exception as e: log(f"promotion not announced: {scrub(e)[:100]}", "WARN")
    return r

def why_not(now=None, rs=None):
    """In plain words: why no Short can be promoted right now."""
    now = now or now_utc(); rs = rows() if rs is None else rs
    shorts = [r for r in rs if r.get("state") in ("MADE",) + CANDIDATE + TAKEN + ("PASSED", "SKIPPED")]
    if not shorts: return "no Short has been made yet: every topic starts as a Short"
    fresh = [r for r in rs if r.get("state") in ("MADE", "POSTED")]
    if fresh:
        t = min((parse_iso(r.get("posted")) for r in fresh if parse_iso(r.get("posted"))), default=None)
        when = f"; the oldest went public {t:%d %b}" if t else "; none is public yet (waiting for your Approve)"
        return f"{len(fresh)} Short(s) have no numbers yet (public views come after 48 hours, the true numbers about 5 days after a Short goes public){when}"
    return "every Short with numbers already has its long video, or its topic was passed over"

# ------------------------------------------------------------------ the gate, the override, the room's pitch
def override(by, note, now=None):
    """Record an override: the next long video may be made about a topic that never started as a Short. One open override at a time."""
    now = now or now_utc(); have = waiting_override()
    if have: return have
    oid = f"OVR{now:%Y%m%d%H%M%S}"
    store().append(TAB, [{"id": oid, "topic": oid, "state": "OVERRIDE", "by": str(by)[:40], "promoted_at": iso(now), "note": str(note)[:300]}])
    log(f"ladder: override recorded by {by} ({str(note)[:120]}): the next long video does not need a promoted Short", "WARN")
    return row(oid)

def gate(now=None, salvo=False):
    """(ok, why, row): may a long video start? Yes when the ladder is off; when the owner locked his own topic (recorded as an override); when a
    promoted Short waits (one is promoted on the spot when a candidate exists); or when his override is on record. An override is used only when
    no Short can be promoted. v12 V4b (step 3a): for the tick and production only (salvo=True), last, the launch flagship is its own ground - ONE
    override "launch_flagship", recorded once (a Script Preview or a pre-production draft never records it). Costs nothing; spends nothing.
    v12 V4b (step 4, 3.4; R15 TO CORRECT 11): for salvo=True, FIRST - before his own locked topic - Part 2 of the launch flagship while it is owed is its own
    ground: its own row (salvo.ground), never his override."""
    now = now or now_utc()
    if salvo:
        from whatifs.org import salvo as SAL
        if SAL.owed(): return True, "Part 2 of the launch flagship", SAL.ground(now)
    if not on(): return True, "the ladder is switched off (LADDER_ON / SHORTS_TRACK_ON)", None
    if S("COMIC_ON", bool): return True, "the ladder rests while the long films come first (COMIC_ON)", None      # row 65: no Short has to win before a long film
    if str(S("OWNER_NEXT_PREMISE") or "").strip():
        o = override("owner_brief", "the owner locked his own topic for the next long video (Owner Brief)", now)
        return True, "the owner's own locked topic", o
    try: r = waiting() or promote(now)
    except Exception as e:
        log(f"ladder: the promote run failed ({scrub(e)[:160]})", "ERROR"); r = None
    if r: return True, f"the topic of Short {r['id']} ({str(r.get('score'))[:80]})", r
    o = waiting_override()
    if o: return True, f"override recorded by {o.get('by')} on {str(o.get('promoted_at'))[:10]}", o
    if salvo:
        from whatifs.org import salvo as SAL                # v12 V4b (step 3a, item 122): YPP from the first long video - the launch flagship needs no promoted Short
        if SAL.flagship_due(now):
            o = override("launch_flagship", "item 122: YPP from the first long video - the launch flagship needs no promoted Short", now); return True, "the launch flagship (item 122, recorded once)", o
        if month_first(now):                                # list 2, row 10 (N13, 23 Dec 2026): the month's first long video asks no Short hit - on its own judged topic of the bench; the second to fourth wait for one as before
            o = override("month_first", f"N13: the first long video of {now:%B %Y} asks no Short hit", now); return True, "the first long video of the month asks no Short hit (recorded once)", o
    return False, why_not(now), None

def month_first(now):
    """Would the long video that starts now be the month's first (UTC month)? No with one made or in the making this month, with this ground already taken this month, and with cell LONG_FIRST_FREE off."""
    if not S("LONG_FIRST_FREE", bool): return False
    mk = now.strftime("%Y-%m")
    if any(r.get("by") == "month_first" and str(r.get("promoted_at") or "").startswith(mk) for r in rows()): return False
    return not any(str(e.get("created") or e.get("slot_et") or "").startswith(mk) and str(e.get("status") or "").upper() not in ("KILLED", "FAILED", "SKIPPED") for e in store().rows("Episodes"))

def refuse(slot, why):
    """Tell the owner ONCE per slot that its long video waits for the ladder, with the one button that overrides."""
    from whatifs import notify as NT
    return NT.send("ladder", f"The long video for {str(slot)[:10]} is waiting: {why}. A long video is made only about a topic whose Short real viewers stayed for. "
                   "Tap 'Make it anyway' to make this one from the premise bench instead (recorded as your override).", [("Make it anyway", f"LADDER OVERRIDE {slot}")],
                   tier="now", default="the long video waits for a Short", expires_h=96, dedupe_key=f"ladder|{slot}")

def pitch():
    """The promoted Short's topic as the room's forced first pitch, or None. Nothing is marked here: the topic is used up by `use`, once the plan is saved."""
    r = waiting() if on() else None
    if not r: return None
    return {"premise": str(r.get("premise") or ""), "headline": str(r.get("title") or r.get("premise") or ""), "family": "", "ptype": "", "teased": True, "ladder": r["id"],
            "scores": {"grasp": 9, "pull": 9}, "total": 999}

def claim():
    """What a long video that is NOT about a promoted Short may name as its ground: the open override's id ('' when there is none)."""
    o = waiting_override() if on() else None
    return o["id"] if o else ""

def use(ref, episode, now=None):
    """The long video `episode` has a saved plan: its ladder row (a promoted Short or an override) is used up. Idempotent."""
    r = row(str(ref or "")); now = now or now_utc()
    if not r or not episode: return False
    if r.get("state") == "PROMOTED": _set(r["id"], state="USED", episode_id=episode, note=_note(r, f"long video {episode}")); return True
    if r.get("state") == "OVERRIDE": _set(r["id"], state="OVERRIDE_USED", episode_id=episode); return True
    return r.get("episode_id") == episode

def used_by(episode):
    """Has this long video already taken its ladder row (a retry keeps the topic its first attempt took)?"""
    return bool(episode) and any(r.get("episode_id") == episode for r in rows())

def release(episode, why="dropped for a rewrite"):
    """JOIN6: the long video `episode` was dropped for a rewrite before any picture was paid (contract._drop_for_rewrite: the script gate's one
    rewrite, his [Rewrite] tap, the salvo's clock): the ladder row IT used is given back - a promoted Short to PROMOTED, an override to OVERRIDE,
    its episode id cleared - so the slot's fresh episode writes the same topic and `use` marks it its own. Before this the row stayed USED by a
    dropped video: the ladder gate found no waiting Short and the slot waited for one. A row of another video, a Short passed over or set aside
    is never touched. Returns the ids given back."""
    if not episode: return []
    out = []
    for r in rows():
        if r.get("episode_id") != episode: continue
        if r.get("state") == "USED": _set(r["id"], state="PROMOTED", episode_id="", note=_note(r, f"given back: {episode} {why}")); out.append(r["id"])
        elif r.get("state") == "OVERRIDE_USED": _set(r["id"], state="OVERRIDE", episode_id=""); out.append(r["id"])         # its note is his reason: kept as it was
    if out: log(f"ladder: {', '.join(out)} given back - {episode} was {why}; the slot's fresh episode writes the same topic")
    return out

def runner_ups(n=3):
    """The other Shorts that could be promoted next, best first, as pitches: what a long video can truthfully tease as 'next'."""
    rs = rows(); w = waiting(rs); _k, order = rank(candidates(rs))
    return [{"premise": str(r.get("premise") or ""), "headline": str(r.get("title") or r.get("premise") or ""), "family": "", "ptype": "", "ladder": r["id"]}
            for r, _why in order if not w or r.get("topic") != w.get("topic")][:n]

def topic_report(d, premise, episode):
    """(ok, why) for check `topic_ladder`: is this long video about a topic that climbed the ladder - or made under a recorded override?"""
    ref = str((d or {}).get("ladder") or "")
    if not ref: return False, "this long video's topic never started as a Short and no override is recorded (the draw names no ladder row)"
    r = row(ref)
    if not r: return False, f"the draw names ladder row {ref}, which does not exist"
    if r.get("state") in ("OVERRIDE", "OVERRIDE_USED"):
        if r.get("episode_id") not in (None, "", episode): return False, f"override {ref} was already used by {r.get('episode_id')}"
        return True, f"override by {r.get('by')} on {str(r.get('promoted_at'))[:10]}: {str(r.get('note'))[:160]}"
    if r.get("state") not in TAKEN: return False, f"Short {ref} was never promoted (it is {r.get('state')})"
    if r.get("episode_id") not in (None, "", episode): return False, f"Short {ref} was promoted for {r.get('episode_id')}, not for this video"
    if " ".join(str(r.get("premise") or "").lower().split()) != " ".join(str(premise or "").lower().split()):
        return False, f"the video's premise is not the premise of its promoted Short {ref}"
    return True, f"the topic of Short {ref}, promoted on {str(r.get('promoted_at'))[:10]} ({str(r.get('score'))[:200]})"

def skip(sid, by="owner"):
    """The owner does not want this promoted topic: it is set aside and the rule promotes the next best when a long video is about to start."""
    r = row(sid)
    if not r or r.get("state") != "PROMOTED": return False
    _set(sid, state="SKIPPED", by=by, note=_note(r, f"set aside by {by}")); return True

def _answer(arow, choice):
    p = str(choice).split()
    if len(p) >= 2 and p[0].upper() == "LADDER" and p[1].upper() == "OVERRIDE":
        o = override("owner", f"his tap on the message for slot {p[2] if len(p) > 2 else '?'}")
        return f"recorded ({o['id']}): the next long video is made from the premise bench"
    if len(p) >= 3 and p[0].upper() == "LADDER" and p[1].upper() == "SKIP":
        return "set aside: the next best Short is promoted when the long video starts" if skip(p[2]) else f"{p[2]} is no longer waiting"
    return "recorded"

def register():
    from whatifs import notify as NT
    NT.register("ladder", on_answer=_answer)

# ------------------------------------------------------------------ the winner: one follow-up, ordered with a clock
FOLLOWUP_MOST_H = 24.0      # desk P2, 22 Dec: the first follow-up is due within a day of the hit, whatever longer clock the cell holds

def order_followup(key, yt_id, views, base, mark, now=None, kind="Short", line=None, where="", said=""):
    """The fast clock found a WINNER (`breakout.monitor`): its ladder row says so, ONE follow-up Short is ordered with a clock, the departments get a
    performance memo and the owner one line he can stop with a tap. Nothing waits for his approval. Returns the order row, or None when this
    winner already has one."""
    now = now or now_utc(); st = store(); short = kind == "Short"
    line = (S("SHORTS_WINNER_MIN_VIEWS", float) or 1.0) if line is None else (float(line) or 1.0)       # v12 V4: a long video's line is BREAKOUT_MIN_VIEWS
    mult = round(views / base, 2) if base else round(views / line, 2)
    r = row(key) if short else None                                                                   # v12 V4: the Short's own multiple is never written over by its long video
    if r and _n(r.get("multiple")) < mult:
        _set(key, multiple=mult, note=_note(r, f"winner at the {mark}-hour mark: {int(views)} views against " + (f"the usual {int(base)}" if base else f"the line of {int(line)} (no history yet)")))
    if any(q.get("video_key") == key for q in st.rows(QUEUE)): return None
    hours = max(1.0, min(FOLLOWUP_MOST_H, S("FOLLOWUP_WITHIN_H", float))); due = now + dt.timedelta(hours=hours)
    st.append(QUEUE, [{"ts": iso(now), "video_key": key, "status": "ORDERED", "plan": "1 follow-up Short", "left": 1, "due": iso(due), "done": ""}])
    age = f"{int(mark)} hours" if mark <= 74 else f"{round(mark / 24)} days"      # row 21 (24 Dec 2026): a late hit is told in days
    rel = said or (f"{views / base:.1f} times the usual {int(base)}" if base else f"{int(views)} views (no history yet; the line is {int(line)})")
    try:
        from whatifs.org import runner as ORG, memos as MEM
        if ORG.on():
            MEM.write({"type": "performance_memo", "from_dept": "D10", "to_depts": ["D14", "D4", "D9"], "subject": (f"Short {key} is a winner" if short else f"A long video is taking off: {key}") + ": a follow-up is ordered"[:140],
                       "body": {"window": "breakout", "video": str(key)[:60], "metrics": {"views": int(views), "usual": int(base or 0), "multiple": mult, "mark_h": int(mark)},
                                "changes": [f"one follow-up Short is due by {iso(due)}"]},
                       "dedupe_key": f"ladder|winner|{key}",
                       "evidence": [{"source": f"Monitor48:{yt_id}:v{int(mark)}" if int(mark) in (24, 48) else f"{'Release_Sheet' if where else 'Snapshots' if mark <= 74 else 'Lifetime'}:{yt_id}", "date": iso(now)[:10], "type": "own data", "finding": f"{int(views)} public views at the {int(mark)}-hour mark: {rel}"}]}, now=now)
    except Exception as e: log(f"winner memo not written: {scrub(e)[:120]}", "WARN")
    try:
        from whatifs import notify as NT, publicdoor as DOOR, push as PU, shorts2 as SH
        shut = DOOR.felt_lock()      # 23 Dec 2026: no Short of any kind before he felt a scene - then the card promises none
        pot = "the push's winner part, the breakout fund or the reserve" if short and PU.on(now) else "the breakout fund or the reserve"
        pays = ("a planned Short due that day tells it and costs nothing extra, else an extra one is " if short else "") + "paid from " + pot
        daily = "" if not short else ", then one a day while they pull, as far as the month's money pays the extra ones" if PU.on(now) else ", then the planned Shorts tell new subjects for these viewers too, while they pull"      # the hit join (22 Dec): his planned Shorts are the follow-ups, an extra one only on a day without
        name = str((r or {}).get("title") or "") if short else next((str(e.get("title") or "") for e in st.rows("Episodes") if e.get("episode_id") == key), "")      # TOOLS PART B W6: its title, never its id
        from whatifs import scenecut as SC
        scene = SC.took_off(key, hours, now) if short else ""      # K45: a scene Short of a painted film is followed by its film's next scene
        stands = f"{said}, in {age}" if said else f"it is at {rel} after {age}"      # what was said of a Reel is a sentence of its own
        NT.send("breakout", f"{'Your Short' if short else 'Your long video'}{f' {chr(39)}{name}{chr(39)}' if name else ''} is taking off{where}: {stands}. " + (f"{scene} https://youtu.be/{yt_id}" if scene else "ONE follow-up Short in the same format with a new subject is "
                + ("ordered, but no Short is made before a joined ten-second scene made you feel it (then the cell SCENE_FELT_OK on your Sheet is TRUE). " if shut else f"being made within {int(hours)} hours ({pays}){daily}. Nothing to do; ")
                + f"Stop it {'on any day ends them' if short else 'means no follow-up is made'}. "
                + ("Optional, ten seconds in the YouTube app: pin the channel's question under it. " if short and key in own_done() else "") + f"https://youtu.be/{yt_id}"), [("Stop it", f"BREAKOUT NO {key}")],
                tier="now", urgent=True, default="it waits for that scene" if shut else "the follow-up is made", expires_h=max(hours, 24.0 * HIT_CARD_DAYS if short else 0), dedupe_key=f"breakout|{yt_id}")      # his Stop stays on the screen as long as follow-ups can still be made
    except Exception as e: log(f"winner not announced: {scrub(e)[:100]}", "WARN")
    from whatifs import scenecut as SCN
    if short and not SCN.scene_of(next((s for s in st.rows("Specials") if str(s.get("id")) == str(key)), None) or {}): _older_hits(key, now)      # its words are of daily follow-ups: not of a scene
    log(f"ladder: {kind} {key} is a winner ({rel}); one follow-up ordered, due {iso(due)}")
    return next((q for q in st.rows(QUEUE) if q.get("video_key") == key), None)

HIT_CARD_DAYS = 60      # his Stop stays on the screen while a hit goes on; hits_over takes the card away when it is over
def hits_over(now=None):
    """The tick (breakout.monitor), 24 Dec 2026: the card of a hit whose follow-ups no longer pull (shorts2.hit_over) leaves by itself: nothing is left to stop. No message. Returns how many left."""
    from whatifs import notify as NT, shorts2 as SH
    yt = {str(r.get("id")): str(r.get("yt_id") or "") for r in store().rows("Specials")}; cards = {c.get("dedupe_key") for c in NT.open_rows()}
    over = [y for q in store().rows(QUEUE) if (y := yt.get(str(q.get("video_key")))) and f"breakout|{y}" in cards and SH.hit_over(q)]
    return sum(NT.close_key(f"breakout|{y}", "its follow-ups ended: five or more were made, and two in a row stayed under the line for passed") for y in dict.fromkeys(over))

def _hit_name(r): return str(r.get("title") or r.get("premise") or r.get("id") or "a Short")

def _older_hits(key, now):
    """Group 2b, b (23 Dec 2026): the daily follow-ups go to the newest hit alone (shorts2.open_hit), so the open card of an older one says so in its own place - no second
    message - and still names its first follow-up while that one is owed. Never raises."""
    try:
        from whatifs import notify as NT, publicdoor as DOOR
        if DOOR.felt_lock(): return                                      # then no card promises a follow-up at all
        rows = {str(r.get("id")): r for r in store().rows("Specials")}; owed = {q.get("video_key") for q in open_orders()}; new = _hit_name(rows.get(str(key)) or {"id": key})
        for q in store().rows(QUEUE):
            w = rows.get(str(q.get("video_key") or "")); yt = str((w or {}).get("yt_id") or "")
            card = next((c for c in NT.open_rows() if c.get("dedupe_key") == f"breakout|{yt}"), None) if w and yt and str(q.get("video_key")) != str(key) else None
            if card: store().update("Owner_Actions", "id", card["id"], {"text": f"Your Short '{_hit_name(w)}' took off, and now '{new}' did too. The daily follow-ups go to that one, the newer hit; "
                + ("this one still gets ONE follow-up Short with a new subject. " if q.get("video_key") in owed else "this one keeps the follow-ups it has. ") + f"Nothing to do; Stop it means no more are made of this one. https://youtu.be/{yt}"})
    except Exception as e: log(f"the card of an older hit was not brought up to date: {scrub(e)[:120]}", "WARN")

def _series_over(key, tries):
    """Group 2b, a (23 Dec 2026): two held tries end a hit's whole series (shorts2.given_up): he is told once and its card, which promises more, leaves."""
    from whatifs import notify as NT
    w = next((r for r in store().rows("Specials") if str(r.get("id")) == str(key)), {"id": key})
    NT.send("strategy", f"'{_hit_name(w)}' took off, but {tries} tries at a follow-up were stopped by our own checks. So no further one is paid for this hit; the planned Shorts go on with "
            "subjects of their own. Nothing to do.", tier="week", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"series_over|{key}")
    if w.get("yt_id"): NT.close_key(f"breakout|{w['yt_id']}", "its follow-ups ended: our own checks stopped them")

def open_orders(rs=None):
    """Follow-up orders that are still to be made (ordered by code, or approved by the owner for a long video's breakout)."""
    rs = store().rows(QUEUE) if rs is None else rs
    closed = {q.get("video_key") for q in rs if q.get("status") in ("DONE", "DECLINED", "LAPSED")}
    return [q for q in rs if q.get("status") in ("ORDERED", "OVERDUE", "APPROVED", "FOLLOWUP 1") and q.get("video_key") not in closed]

def held_tries(q):
    """C5: how many tries of this order a check held (`order_tried` counts them in the plan's words)."""
    m = re.search(r"; held (\d+)x", str((q or {}).get("plan") or "")); return int(m.group(1)) if m else 0

def order_tried(key, why, now=None):
    """A try to make the follow-up did not end in a Short: the order keeps when and why (the next try waits, the overdue memo names the reason), and
    how many of its tries a check held (C5: `why` starts with "held")."""
    try:
        from whatifs import shorts2 as SH
        q = next((x for x in store().rows(QUEUE) if x.get("video_key") == key), None); n = held_tries(q) + str(why).startswith("held"); was = SH.given_up(q)
        plan = "1 follow-up Short" + (f"; held {n}x" if n else "") + f"; last try {iso(now or now_utc())}: {str(why)[:160]}"
        store().update(QUEUE, "video_key", key, {"plan": plan})
        if q and not was and SH.given_up({"plan": plan}): _series_over(key, n)
    except Exception as e: log(f"order note not written: {scrub(e)[:80]}", "WARN")

def order_done(key, short_id, now=None, kept=""):
    """The follow-up Short was made: the order is closed with the Short that paid it, and its overdue memo (if one was written) with that proof.
    LIST D (D4): `kept` = the status of a follow-up that was made and KEPT - it paid its pictures, so it closes the order too (on the plan's words)."""
    st = store(); q = next((x for x in st.rows(QUEUE) if x.get("video_key") == key and x.get("status") in ("ORDERED", "OVERDUE", "APPROVED", "FOLLOWUP 1")), None)
    if not q: return False
    left = max(0, int(_n(q.get("left"), 1)) - 1)
    st.update(QUEUE, "video_key", key, {"left": left, "status": q["status"] if left > 0 else "DONE", "done": short_id,
                                        "plan": str(q.get("plan") or "").split("; last try ", 1)[0] + (f"; made and kept, not posted: {str(kept)[:100]}" if kept else "")})      # JOIN4: this try ended in a Short - its start mark (REVIEW1 S2) never makes the next follow-up wait ORDER_WAIT_H
    try:
        from whatifs.org import runner as ORG, memos as MEM
        if ORG.on():
            for m in MEM.find(type="problem_memo", from_dept="D10", error_class="followup_overdue"):
                if m["body"].get("where") == f"{QUEUE}:{key}": MEM.resolve(m["id"], "D10", "repair_verified", f"Specials:{short_id}", "the follow-up Short was made", now=now)
    except Exception as e: log(f"overdue memo not closed: {scrub(e)[:120]}", "WARN")
    return True

def watch(now=None):
    """Every tick: a follow-up order past its clock becomes a problem memo from Growth and Learning to the Shorts Studio (it climbs to the Council
    and the owner by the memo clocks and is closed by the follow-up being made); an order LAPSE_X times its clock old is given up - the memo stays
    open, so the owner hears that a winner got no follow-up. Returns the keys that went overdue or lapsed in this pass."""
    now = now or now_utc(); st = store(); out = []
    for q in st.rows(QUEUE):
        if q.get("status") not in ("ORDERED", "OVERDUE"): continue
        t0, due = parse_iso(q.get("ts")), parse_iso(q.get("due"))
        if not t0 or not due or now <= due: continue
        key = q["video_key"]; hours = (due - t0).total_seconds() / 3600
        if q["status"] == "ORDERED":
            plan = str(q.get("plan") or "")
            reason = plan.split("last try ", 1)[1][22:] if "last try " in plan else "no try was recorded (the Shorts job did not run)"
            try:
                from whatifs.org import runner as ORG, memos as MEM
                if ORG.on():
                    MEM.write({"type": "problem_memo", "from_dept": "D10", "to_depts": ["D14"], "subject": f"the follow-up of winner {key} is overdue"[:140],
                               "body": {"what_failed": f"the follow-up Short of winner {key} was not made within {hours:.0f} hours of the order: {reason}"[:400],
                                        "where": f"{QUEUE}:{key}", "attempt": 1, "error_class": "followup_overdue"},
                               "done_when": f"the follow-up Short of {key} is made, or the owner waives it", "episode_id": "", "dedupe_key": f"followup|{key}",
                               "evidence": [{"source": f"{QUEUE}:{key}", "date": iso(now)[:10], "type": "own data", "finding": f"ordered {q.get('ts')}, due {q.get('due')}, not made by {iso(now)}"}]}, now=now)
            except Exception as e: log(f"overdue memo not written: {scrub(e)[:120]}", "WARN")
            st.update(QUEUE, "video_key", key, {"status": "OVERDUE"}); out.append(key)
            log(f"ladder: the follow-up of winner {key} is overdue ({reason})", "WARN")
        elif now > t0 + LAPSE_X * max(due - t0, dt.timedelta(hours=S("FOLLOWUP_WITHIN_H", float))):      # desk P2: the shorter clock never gives an order up sooner
            st.update(QUEUE, "video_key", key, {"status": "LAPSED"}); out.append(key)
            log(f"ladder: the follow-up of winner {key} lapsed ({LAPSE_X} times its clock): it is no longer made", "WARN")
    return out


# ------------------------------------------------------------------ PR11 G5: one honest either/or under an even Short (FIRST_COMMENT_ON, ships OFF)
ASK_NOT = (r"\b(?:subscrib\w*|giveaway|prize|win\w*|like and|hit like|smash|comment (?:to|below|if)|share (?:this|with|it))\b")      # never in an ask
ASK_HOURS = 48                          # a Short public longer than this gets no ask (switching on never comments on old Shorts)
VOTE_DAYS = 7                           # an ask's comments are read again at most once a day for this many days (commentThreads.list, 1 unit)

def _asks():
    try: v = json.loads(S("FIRST_COMMENT_STATE") or "[]")
    except (TypeError, ValueError): v = []
    return [a for a in v if isinstance(a, dict)] if isinstance(v, list) else []

def _title(r): return " ".join(str(r.get("title") or r.get("premise") or "").split()).rstrip("?.!")[:70]

def ask_text(sid, last=()):
    """('Next: A or B?', row A, row B) from the ladder's two best open candidates other than Short sid's own topic - a title that asks for anything
    (ASK_NOT) or carries a link is passed over; a pair within 0.8 of one of the last 5 asks is passed over. None when no pair is left."""
    import difflib, itertools, re
    from whatifs import community as CM
    me = row(sid) or {}
    _, ranked = rank([r for r in candidates() if r.get("topic") != me.get("topic") and r.get("id") != sid])
    ok = [r for r, _ in ranked if _title(r) and not re.search(ASK_NOT, _title(r), re.I) and not CM.BAD.search(_title(r))]
    for a, b in itertools.combinations(ok[:4], 2):
        t = f"Next: {_title(a)} or {_title(b)}?"
        if all(difflib.SequenceMatcher(None, t, str(p)).ratio() < 0.8 for p in list(last)[-5:]): return t, a, b
    return None

def tally_votes(comments, ask):
    """(votes for A, votes for B) in an ask's comments: a comment names A when it shares more of A's content words than of B's (at least one), and
    the other way round; a comment naming both alike or neither is no vote; one vote an author, the channel's own ask never counts."""
    from whatifs import community as CM
    sa, sb = CM.stems(ask.get("ta")), CM.stems(ask.get("tb")); seen, va, vb = set(), 0, 0
    for c in comments or []:
        who = str(c.get("author") or c.get("id") or ""); s = CM.stems(c.get("text"))
        if c.get("id") == ask.get("cid") or not who or who in seen: continue
        na, nb = len(s & sa), len(s & sb)
        a_ok, b_ok = na > nb, nb > na
        if a_ok or b_ok: seen.add(who); va += bool(a_ok); vb += bool(b_ok)
    return va, vb

def first_comment(now=None):
    """PR11 G5 (FIRST_COMMENT_ON, ships OFF): the asks of the last VOTE_DAYS days are read again (once a day an ask) and their votes written to the
    ladder's `votes` of A and B; then ONE cadence Short public under ASK_HOURS whose number in the month is a multiple of FIRST_COMMENT_EVERY gets
    the channel's ask through publish.yt_comment. Returns the comments YouTube kept (0 or 1)."""
    if not S("FIRST_COMMENT_ON", bool): return 0
    from whatifs import community as CM, publish as PUB
    from whatifs.core import set_setting
    now = now or now_utc(); asks = _asks(); changed = False
    for a in asks:
        t, rd = parse_iso(a.get("at")), parse_iso(a.get("read"))
        if not t or (now - t).days >= VOTE_DAYS or (rd and (now - rd).total_seconds() < 86400) or not a.get("yt"): continue
        a["va"], a["vb"] = tally_votes(CM.fetch_comments(a["yt"]), a); a["read"] = iso(now); changed = True
    if changed:
        tot = {}
        for a in asks:
            for k, v in (("a", "va"), ("b", "vb")): tot[a.get(k)] = tot.get(a.get(k), 0) + int(a.get(v) or 0)
        for i, v in tot.items():
            if i and row(i): _set(i, votes=v)
    mk, done, every, n = now.strftime("%Y-%m"), {a.get("short") for a in asks} | own_done(), max(1, S("FIRST_COMMENT_EVERY", int)), 0      # UPDATE 1 U18: one channel comment a Short - its own question wins
    pub = sorted(((parse_iso(r.get("posted")), r) for r in rows() if r.get("yt_id") and not str(r.get("id") or "").startswith("BRK") and parse_iso(r.get("posted"))), key=lambda x: x[0])
    pub = [(t, r) for t, r in pub if t.strftime("%Y-%m") == mk]
    for k, (t, r) in enumerate(pub, 1):
        if k % every or r["id"] in done or (now - t).total_seconds() > ASK_HOURS * 3600 or not PUB.may_comment(r["yt_id"]): continue      # QUIET1: only under what the program opened itself
        got = ask_text(r["id"], [a.get("text") for a in asks])
        if not got: log(f"ladder: no fair either/or for Short {r['id']} (fewer than two open topics, or each pair too near the last asks): no comment", "INFO"); continue
        cid = PUB.yt_comment(r["yt_id"], got[0])
        if not cid: log(f"ladder: YouTube kept no ask under Short {r['id']}", "WARN"); continue
        asks.append({"short": r["id"], "yt": r["yt_id"], "cid": cid, "a": got[1]["id"], "b": got[2]["id"], "ta": _title(got[1]), "tb": _title(got[2]),
                     "text": got[0], "at": iso(now), "read": "", "va": 0, "vb": 0}); n = 1; changed = True; break
    if changed: set_setting("FIRST_COMMENT_STATE", json.dumps(asks[-60:]))
    return n

# ------------------------------------------------------------------ UPDATE 1 U18: the channel's own first comment under each Short (SHORT_OWN_COMMENT_ON)
OWN_HOURS = 48                   # a Short public longer ago than this gets no first comment (it went out before the switch, or YouTube kept none in time)
OWN_KEEP = 60                    # OWN_COMMENT_STATE keeps the newest this many
OWN_TRIES = 3                    # THE ONE PR R11 (Duet 21E): refused tries of one Short at most (each a 50-unit insert); then no more, one log line
_LOWER = {"you", "your", "the", "a", "an", "all", "every", "everyone", "everything", "we", "our", "there", "it", "no", "nobody", "one", "people", "humans"}

def own_ids():
    """The channel's own first comments, by YouTube's comment id."""
    try: return {str(a["cid"]) for a in json.loads(S("OWN_COMMENT_STATE") or "[]") if isinstance(a, dict) and a.get("cid")}
    except ValueError: return set()

def own_done():
    """The Shorts that already carry the channel's own first comment (OWN_COMMENT_STATE): {short id}."""
    try: return {str(a.get("short")) for a in json.loads(S("OWN_COMMENT_STATE") or "[]") if isinstance(a, dict) and a.get("cid")}      # R11: a refused try is no comment
    except (TypeError, ValueError): return set()

INVITE = "Or tell me your own what-if: the best one becomes a film."

def _thanks(sid):
    """The last words under a story that came from a viewer's comment (from_comment, kept with the story), with the name that viewer chose when it is one clean word: no link, no address, nothing foul. "" = it came from none."""
    from whatifs import community as COM, storyshort as ST
    from whatifs.insights import PII
    r = next((r for r in reversed(ST.rows()) if sid and str(r.get("short_id")) == str(sid)), None)
    try: got = json.loads((r or {}).get("json") or "{}").get("from_comment")
    except (ValueError, AttributeError): got = None
    if not isinstance(got, dict): return ""
    name = str(got.get("by") or "").strip(); word = name.lstrip("@")
    ok = re.fullmatch(r"[^\W_][\w.-]{1,29}", word) and not any(x.search(word) for x in (COM.BAD, COM.LINK, COM.LEAVE, PII))
    return chr(10) * 2 + f"This one came from a comment{' by ' + name if ok else ''}. Thank you!"

def own_text(r, link="", word="Full story: "):
    """One plain question from the Short's own premise, by rule (no model call; no ask for likes, subscribers or shares): 'If <the what-if>, what
    would you do first?'; with `link` (its long video is public) a second paragraph 'Full story: <link>'. "" when the row has no premise or title.
    A story's own question, written with it (storyshort.own_question), stands in the rule's place. Under a story INVITE follows it, but only while stories are made (STORY_3D_ON) and the writer is asked to name the comment
    a story came from: before that nobody could tell that one ever became a film. Where the finished film really holds the lost sock one line asks for it (storyfind.ask)."""
    more = chr(10) * 2 + word + link if link else ""
    if r.get("hook") == "story":
        from whatifs import storyfind as FIND, storyshort as ST
        find = FIND.ask(r.get("id")); more = (chr(10) + find if find else "") + (chr(10) + INVITE if S("STORY_3D_ON", bool) and '"from_comment"' in ST.form() else "") + more + _thanks(r.get("id")); q = ST.question_of(r.get("id"))
        if q: return q + more
        said = " ".join(str(r.get("hook_line") or "").split()).replace('"', "'")
        if said: return f'"{said}" {_film_question(r) or "What would you do here?"}' + more      # a scene Short's premise is its long film's title: two Shorts would get one comment
    p = " ".join(str(r.get("premise") or r.get("title") or "").split()).strip().rstrip("?.!").strip()
    if p.lower().startswith("what if "): p = p[8:].strip()
    if not p: return ""
    w = p.split()[0]
    if w.lower() in _LOWER: p = w.lower() + p[len(w):]
    return f"If {p}, what would you do first?" + more

def _long_link(r, st, now=None):
    """(youtu.be link, the words before it) of the long video this Short leads to, ("", "") = none: a scene Short's own long film once public; else the long video made about it (its ladder row's
    episode_id) once LIVE; else, for a story or a scene Short, the newest public long film."""
    from whatifs import shown as SHOWN
    mine = next((x for x in st.rows("Specials") if str(x.get("id")) == str(r.get("id"))), {}); film = SHOWN.scene_mark(mine)[0]; longs = SHOWN.long_films(now)
    own = next((x for x, _t in longs if str(x.get("id")) == film), None) if film else None
    if own: return f"https://youtu.be/{own['yt_id']}", "Full story: "
    ep = str(r.get("episode_id") or "")
    e = next((x for x in st.rows("Episodes") if x.get("episode_id") == ep), None) if ep else None
    if e and e.get("yt_id") and str(e.get("status") or "").upper() == "LIVE": return f"https://youtu.be/{e['yt_id']}", "Full story: "
    if longs and (film or r.get("hook") == "story"): return f"https://youtu.be/{longs[0][0]['yt_id']}", "A long one: "
    return "", ""

def _named(r, link, word, now=None):
    """(what stands in the comment under a Short, the words before it): the long film by its name, for YouTube makes no link of an address under a Short. A film whose name is not known: no line."""
    if not link: return "", word
    from whatifs import seo as SEO
    vid = link.rsplit("/", 1)[-1]; title = next((str(e.get("title") or e.get("topic") or "") for e in store().rows("Episodes") if str(e.get("yt_id")) == vid), "")
    words = "Full film" if word.startswith("Full") else "A long film"; line = SEO.long_named(vid, words, now) or SEO.named_line(title, words)
    return (line.split(": ", 1)[1], line.split(": ", 1)[0] + ": ") if line else ("", word)

def _coming(r, now=None):
    from whatifs import comicfilm as CF
    try: return CF.coming_ask(r.get("id"), now)
    except Exception as e: log(f"ladder: the coming film's question was not read ({scrub(e)[:100]}): the film asks its own", "WARN"); return {}

TURNS = ("dare", "hidden", "wish")      # what a long film's first comment asks, by turns (cell COMMENT_TURNS_ON)
WISH_ASK = 'Your turn: give me a "What if ..." of your own. One of them may become a film.'      # comicidea.wish_from_comment keeps a comment that starts with "What if"
INVITES = ('Your own "What if ..."? Write it below. It is read, and the best one can become a film.',      # JOB K88: the second line of every long film's first comment, in turn (invite_line)
           'Reply here or write below, starting with "What if": they are read, and the best one can become a film.',      # K47: both are read (names._with_replies); each starts the viewer on "What if", which comicidea.wish_from_comment keeps;
           'Your turn: one "What if ..." of your own. They are read; the best one can become a film.',      # it says what truly happens (names.py reads the wishes, comicidea.py makes films of them):
           'What would you wish for? Begin with "What if". Yours is read, and the best one can become a film.',      # "can become", never "will"; never a request to like, tag or write YES
           'Give us your own "What if ..." in a few words. It is read, and the best one can become a film.',
           'Have a "What if ..." of your own? Write it here. They are read, and the best one can become a film.')

def invites(fid=None):
    """JOB K88: does this long film's first comment carry the invitation line (cell WISH_LINE_ON, the channel's own comments on, and a film with a story of its own: a joined one asks nothing, own_comment)?"""
    if not (S("WISH_LINE_ON", bool) and S("SHORT_OWN_COMMENT_ON", bool)): return False
    if fid:
        from whatifs import longlearn as LL
        try: fmt = next((r.get("format") for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
        except Exception: fmt = None
        if fmt and not LL._mine(fmt): return False
    return True

def invite_line(fid):
    """JOB K88: the invitation under this long film's question, one of INVITES by turns over the long films, settled ONCE on OWN_COMMENT_STATE ({"long": film, "invite": k}), so that its card and its comment
    say the same words; "" = no invitation (invites)."""
    if not invites(fid): return ""
    from whatifs.core import set_setting
    state = _own_state(); fid = str(fid or "")
    if had := next((a for a in state if a.get("long") == fid and isinstance(a.get("invite"), int)), None): return INVITES[had["invite"] % len(INVITES)]
    last = [a["invite"] for a in state if isinstance(a.get("invite"), int)]
    k = (last[-1] + 1) % len(INVITES) if last else 0
    mine = next((a for a in state if a.get("long") == fid), None)
    if mine is not None: mine["invite"] = k
    else: state.append({"long": fid, "invite": k})
    set_setting("OWN_COMMENT_STATE", json.dumps(state[-OWN_KEEP:])); return INVITES[k]

def _own_state():
    try: return [a for a in json.loads(S("OWN_COMMENT_STATE") or "[]") if isinstance(a, dict)]
    except (TypeError, ValueError): return []

def next_turn():
    """The kind whose turn it is: the one after the last long film's, settled ({"long": film}) or, before any was, asked. None = cell COMMENT_TURNS_ON off: a film asks all it has."""
    if not S("COMMENT_TURNS_ON", bool): return None
    got = [a for a in _own_state() if a.get("turn") in TURNS]; last = [a["turn"] for a in got if a.get("long")] or [a["turn"] for a in got]
    return TURNS[(TURNS.index(last[-1]) + 1) % len(TURNS)] if last else TURNS[0]

def turn_of_film(fid):
    """What this long film's one comment asks, settled ONCE (next_turn): when its words under the film are made, so that they know it, else when the comment is. None = turns off."""
    if (turn := next_turn()) is None: return None
    state = _own_state()
    if had := next((a["turn"] for a in state if a.get("long") == str(fid) and a.get("turn") in TURNS), ""): return had
    from whatifs import comicidea as CI
    from whatifs.core import set_setting
    d = next((d for x, d in CI.newest(CI.REC) if x.get("id") == str(fid)), None) or {}
    kind = "hidden" if _came_back(d) else "dare" if _deal(d) else _turn_of({"dare": True, "hidden": str(d.get("hidden") or "").strip(), "wish": not invites(fid)}, turn)[0]      # K88: the invitation stands under every question instead
    set_setting("OWN_COMMENT_STATE", json.dumps((state + [{"long": str(fid), "turn": kind}])[-OWN_KEEP:])); return kind

DESC_MOST = 4900      # bytes: publish.clean_meta cuts the words under a film there, from their end

def with_wish_ask(fid, text):
    """The words under a long film with WISH_ASK once, near their end and never in the first two lines, where its one comment does not ask for it: under every film exactly one place does."""
    text = str(text or "")
    if invites(fid): return re.sub(r"\n{3,}", "\n\n", "\n".join(x for x in text.split("\n") if x.strip() != WISH_ASK)).strip("\n") if WISH_ASK in text else text      # JOB K88: its first comment carries the invitation: never said twice
    if S("SHORT_OWN_COMMENT_ON", bool) and turn_of_film(fid) == "wish" or WISH_ASK in text: return text
    lines = text.rstrip().split("\n"); at = len(lines)
    while at and lines[at - 1].lstrip().startswith("#"): at -= 1      # before the search words
    head, tail = lines[:at], lines[at:]
    while head and not head[-1].strip(): head.pop()
    while True:
        got = "\n".join(head + [""] * max(1, 2 - len(head)) + [WISH_ASK] + (["", *tail] if tail else []))
        if len(got.encode("utf-8")) <= DESC_MOST or not (tail or len(head) > 1): return got
        (tail or head).pop()      # a text too long for YouTube loses its end, never this line

def _turn_of(parts, turn):
    """(kind, its words) of one comment: the kind whose turn it is, else the third one; never the kind the film before asked."""
    before = TURNS[TURNS.index(turn) - 1]
    for k in (turn, *[x for x in TURNS if x not in (turn, before)], before):
        if parts.get(k): return k, parts[k]
    return "", ""

def _came_back(d):
    """Job 116 (cell COMES_BACK): this film's hidden thing is a figure of an earlier film, and a look saw it: its first comment asks where it was seen, whoever's turn it is."""
    from whatifs import filmlaws as FL
    return str((d or {}).get("hidden") or "").strip() == FL.CAME_BACK_ASK

def _deal(d):
    """1 Jan 2027: the deal of a long film's short record, whole and ending on its question; "" = its dare has not two sides with a reason each (every paper written before)."""
    from whatifs import filmlaws as FL
    deal = FL.deal_of((d or {}).get("dare")); return FL.deal_words(deal) if FL.two_sided(deal) else ""

def _film_question(r):
    """1 Jan 2027: what the comment under a little story asks: its long film's own deal, as one question with its two answers; "" = no such film, or its paper has no deal."""
    from whatifs import filmlaws as FL, scenecut as SC
    try:
        mine = r if SC.scene_of(r) else next((x for x in store().rows("Specials") if str(x.get("id")) == str(r.get("id"))), {}); deal = FL.deal_of(_rec_of(SC.scene_of(mine) or "-").get("dare"))
        return FL.deal_question(deal) if deal.get("a") or FL.two_sided(deal) else ""
    except Exception as e: log(f"ladder: the deal of the long film was not read ({scrub(e)[:80]})", "WARN"); return ""

def _rec_of(fid):
    from whatifs import comicidea as CI
    return next((d for x, d in CI.newest(CI.REC) if str(x.get("id")) == str(fid)), None) or {}

def _long_question(r, nxt=None, turn=None, told=None):
    """1 Jan 2027: a film whose paper holds a deal with two sides asks that and nothing else, whoever's turn it is. 31 Dec 2026: with `turn` one thing alone is asked (_turn_of), and `told` (a list) hears which. Without it: A long film's first comment: the best answer line when one waits, then, while the coming film is known (coming_ask), one sentence that asks for its dare or question; else its dare's claim and ask first, then the line that asks for the hidden thing; else the question the film itself ends on and the hidden thing (comicfilm.short_rec keeps all); else its row's own first_comment, else one question made of its title; no model, no call."""
    from whatifs import comicidea as CI, comicfilm as CF, names as NM
    d = next((d for x, d in CI.newest(CI.REC) if x.get("id") == r.get("id")), None) or {}
    lead = NM.name_line(NM.for_film(r.get("id"), d))
    def out(text): return "\n".join(x for x in (lead, text, invite_line(r.get("id")) if text else "") if x)      # JOB K88: the film's own question unchanged, the invitation under it
    if _came_back(d):
        if told is not None: told.append("hidden")
        return out(str(d["hidden"]).strip())
    if deal := _deal(d):
        if told is not None: told.append("dare")
        return out(deal)
    nxt = _coming(r) if nxt is None else nxt
    hidden = str(d.get("hidden") or "").strip()
    def asked():      # the dare's place: the coming film's ask, else this film's dare, else the question it ends on; "" = none
        if nxt:
            ask = nxt["ask"] if nxt["ask"][-1] in ".?!" else nxt["ask"] + "?"
            claim = nxt.get("claim", "").rstrip(".!? ")
            return f"Answer our next film's dare before it comes, \"{claim}\": {ask}" if claim else f"Answer our next film's question before it comes: {ask}"
        dare = d.get("dare") if isinstance(d.get("dare"), dict) else (CF.dare_of(r.get("id")) or {})
        claim, ask = " ".join(str(dare.get("claim") or "").split()), " ".join(str(dare.get("ask") or "").split())
        if claim and ask: return (claim if claim[-1] in ".?!" else claim + ".") + " " + (ask if ask[-1] in ".?!" else ask + "?")
        q = str(d.get("ask") or "").strip()
        return (q if q[-1] in ".?!" else q + "?") if q else ""
    title = " ".join(str(r.get("title") or "").split()).rstrip("?.! ")
    last = str(r.get("first_comment") or "").strip() or (f'"{title}": what would you have done first?' if title else "")
    if turn:
        kind, text = _turn_of({"dare": asked() or last, "hidden": hidden, "wish": "" if invites(r.get("id")) else WISH_ASK}, turn)
        if told is not None: told.append(kind)
        return out(text)
    if nxt: return out(asked())
    text = asked()
    return out("\n".join(x for x in (text, hidden) if x)) if text else out(last)

def _older_tail(r, when, now, film=None, but=""):
    """The tail of a new film's first comment (cell NEXT_FILM_ON): an older public film to watch next, the newest sharing this film's wish else the newest long one before it. but = the video the comment already leads to: never named twice. "" when there is none."""
    if not S("NEXT_FILM_ON", bool): return ""
    from whatifs import seo as SEO
    target = {"id": str(r.get("id") or ""), "yt": str(r.get("yt_id") or ""), "when": when, "kind": "long" if r.get("kind") == "setfilm" else "short",
              "title": str(r.get("title") or ""), "premise": str(r.get("premise") or "")}
    try: inside = set(map(str, json.loads(r.get("line_map") or "{}").get("films") or []))      # a film joined of others never sends its viewer to one he has just seen in it
    except (TypeError, ValueError, AttributeError): inside = set()
    best = SEO.best_next(target, [f for f in SEO.public_films(now) if f["when"] < when and f["id"] not in inside and f["yt"] != but])
    if film is None: film = r.get("kind") == "setfilm"
    if best and not film: return f"\n\nWatch this one next, {SEO.at_channel()}: {best['title']}" if best.get("title") else ""      # under a Short an address is dead: by its name
    return f"\n\nWatch this one next: https://youtu.be/{best['yt']}" if best else ""

def own_comment(now=None):
    """UPDATE 1 U18 (SHORT_OWN_COMMENT_ON): every Short and every long film public under OWN_HOURS with no first comment of the channel yet gets ONE (own_text, a film _long_question; through
    publish.yt_comment, the youtube.force-ssl scope the sign-in holds); kept on OWN_COMMENT_STATE by YouTube's comment id, so a Short is never
    commented twice. Never while paused. YouTube's API cannot pin a comment: pinning stays his optional tap. Returns the comments YouTube kept."""
    if not S("SHORT_OWN_COMMENT_ON", bool): return 0
    from whatifs.manage import paused
    if paused(): return 0
    from whatifs import publish as PUB, drift as DR
    from whatifs.core import set_setting
    if not DR.yt_allowed("comment"): return 0                     # THE ONE PR R11: never after YouTube said quotaExceeded for the main bucket today
    now = now or now_utc(); st = store()
    try: state = [a for a in json.loads(S("OWN_COMMENT_STATE") or "[]") if isinstance(a, dict)]
    except (TypeError, ValueError): state = []
    done, n = {str(a.get("short")) for a in state if a.get("cid") or a.get("sending") or int(a.get("tries") or 0) >= OWN_TRIES}, 0
    from whatifs import shown as SHOWN, names as NM, longlearn as LL
    for r, film in [(r, False) for r in rows()] + [(dict(f, posted=iso(t)), True) for f, t in SHOWN.long_films(now) if LL._mine(f.get("format"))]:      # a film joined of others asks nothing of its own
        t = parse_iso(r.get("posted")); sid = str(r.get("id") or "")
        if not sid or not r.get("yt_id") or not t or sid in done or (now - t).total_seconds() > OWN_HOURS * 3600 or not PUB.may_comment(r["yt_id"]): continue      # QUIET1: only under what the program opened itself; asked before a word is made or a try counted
        deal = film and _deal(_rec_of(sid)); nxt = _coming(r, now) if film and not deal else {}
        link, word = ("", "") if film else _long_link(r, st, now); told = []
        if film: turn = turn_of_film(sid); invite_line(sid); state = _own_state()      # settled where its words were made (with_wish_ask), else here; K88: its invitation too, before the state is read again
        text = _long_question(r, nxt, turn, told) if film else own_text(r, *_named(r, link, word, now))
        if text and not deal: text += _older_tail(r, t, now, film, str(link or "").rsplit("/", 1)[-1])          # (a deal ends on its question, so that the next line is a viewer's) 27 Dec 2026: the comment ends on an older film to watch next
        if not text: continue
        if film and NM.on() and (nxt or NM._state(sid).get("asked")): NM._keep(sid, dict(NM._state(sid), asked=nxt), now)      # the judge reads the answers against what is asked here
        tr = next((a for a in state if str(a.get("short")) == sid and not a.get("cid")), None)
        if tr is None: tr = {"short": sid, "yt": r["yt_id"], "tries": 0}; state.append(tr)
        tr["sending"] = True; set_setting("OWN_COMMENT_STATE", json.dumps(state[-OWN_KEEP:]))      # M6: said before it is asked, so a job killed in the call never posts it twice
        cid = PUB.yt_comment(r["yt_id"], text)
        tr.pop("sending")
        if not cid:                                               # R11: a refused try is counted; after OWN_TRIES no more tries (the upload quota is never eaten)
            tr["tries"] = int(tr.get("tries") or 0) + 1; tr["at"] = iso(now)
            if tr["tries"] >= OWN_TRIES: done.add(sid); log(f"ladder: YouTube kept no first comment under Short {sid} after {OWN_TRIES} tries - no more tries for it", "WARN")
            else: log(f"ladder: YouTube kept no first comment under Short {sid} - tried again at the next pass", "WARN")
            set_setting("OWN_COMMENT_STATE", json.dumps(state[-OWN_KEEP:])); continue
        state = [a for a in state if not (str(a.get("short")) == sid and not a.get("cid"))]
        state.append({"short": sid, "yt": r["yt_id"], "cid": cid, "at": iso(now), "link": link, **({"turn": told[0]} if told else {})}); done.add(sid); n += 1
        set_setting("OWN_COMMENT_STATE", json.dumps(state[-OWN_KEEP:]))      # R11: saved after EACH comment - a later raise or a cut job never posts it twice
    return n

def even_odd(now=None, days=30):
    """PR11 G5: the cadence Shorts public in the last `days`, the asked ones (FIRST_COMMENT_STATE) against the rest - their median views at the
    48-hour mark (tab Monitor48 through `read`) and their comments a 1,000 views (one videos.list of 50 ids; the channel's own ask taken off)."""
    import statistics
    from whatifs import publish as PUB
    now = now or now_utc(); asked = {a.get("short") for a in _asks()}
    rs = [r for r in rows() if r.get("yt_id") and not str(r.get("id") or "").startswith("BRK") and parse_iso(r.get("posted")) and (now - parse_iso(r.get("posted"))).days < days]
    st = PUB.yt_stats([r["yt_id"] for r in rs]) if rs else {}
    out = {}
    for name, grp in (("even", [r for r in rs if r["id"] in asked]), ("odd", [r for r in rs if r["id"] not in asked])):
        v48 = [_n(r.get("v48")) for r in grp if r.get("v48") not in (None, "")]
        cpk = [1000.0 * max(0, (s.get("comments") or 0) - (r["id"] in asked)) / s["views"] for r in grp for s in [st.get(r["yt_id"]) or {}] if s.get("views")]
        out[name] = {"shorts": len(grp), "v48_median": round(statistics.median(v48), 1) if v48 else None,
                     "comments_per_1000_median": round(statistics.median(cpk), 2) if cpk else None}
    return out

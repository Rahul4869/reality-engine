"""The way back to uploading by program, in three steps per kind (Shorts and long films apart), at the latest HAND_DAYS_MOST days after a person began to post by hand, and back to a person when reach drops or YouTube strikes, refuses or removes a film. See docs/CURRENT/SYSTEM.md."""
# Reads YouTube's own report by source as tab Lifetime stores it. No new network call, no model call, no new tab; state lives in POST_BY_HAND_STATE and LONG_BY_HAND_STATE.
# PROGRAM_UPLOADS_ON reads three words: FALSE = a person for ever; TRUE = the program now (as before); EARNED (default) = step 1 person -> step 2 private draft -> step 3 program watched for good.
# Posting by hand never lasts for ever (the owner, 2 Jan 2027): HAND_DAYS_MOST days after step 1 began, step 2 opens without the floors below; never within AGAIN_DAYS of a strike, a refusal or a removal.
# Step 1 counts only YouTube's own spreading (Shorts: SHORTS; long films: SUBSCRIBER, RELATED_VIDEO, YT_SEARCH). Old state values: mode "trial" -> step 2, "program" -> step 3, all else -> step 1.
from __future__ import annotations
import datetime as dt, json, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

CELL, LONG_CELL = "POST_BY_HAND_STATE", "LONG_BY_HAND_STATE"
TEN, FIVE = 10, 5            # adviser, 2 Jan 2027: Shorts with figures before step 2; Shorts in the median
SHORT_STEADY_N = 3           # adviser, 2 Jan 2027: newest Shorts that must each have views from SHORTS
SHORT_MIN_MEDIAN = 300       # adviser, 2 Jan 2027: minimum median views in the first SHORT_DAYS whole days
SHORT_DAYS = 3               # adviser, 2 Jan 2027: whole Pacific days counted for Shorts in steps 1-3
FOUR, LONG_DAYS = 4, 7       # adviser, 2 Jan 2027: long films with figures before step 2; whole Pacific days counted
LONG_STEADY_N = 2            # adviser, 2 Jan 2027: newest long films that must each have spreading views
LONG_MIN_MEDIAN = 100        # adviser, 2 Jan 2027: minimum median views in the first LONG_DAYS whole days
DRAFT_PASS_N = 3             # adviser, 2 Jan 2027: passing private drafts before step 3
DRAFT_FAIL_ROW = 2           # adviser, 2 Jan 2027: consecutive failing private drafts before returning to step 1
WATCH_N = 3                  # adviser, 2 Jan 2027: newest program films watched continuously in step 3
FIRST_DAYS = 2               # kept for monday.py and program_feed (two Pacific days)
AGAIN_DAYS = 30              # adviser, 2 Jan 2027: days before trying again after falling back to step 1
SHARE = 3                    # adviser, 2 Jan 2027: a third (v * SHARE >= base, and base > 0)
SHORT_SOURCES = ("SHORTS",)
LONG_SOURCES = ("SUBSCRIBER", "RELATED_VIDEO", "YT_SEARCH")
LONG_WORDS = ("", "public", "private")
_LONG_SAID = set()

def _load(cell):
    try: v = json.loads(S(cell) or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _save(cell, st): set_setting(cell, json.dumps(st, separators=(",", ":"), sort_keys=True))
def state(): return _load("POST_BY_HAND_STATE")
def _keep(st): _save(CELL, st)
def long_state(): return _load("LONG_BY_HAND_STATE")

def _bad_day():
    """The newest day on which YouTube sent a strike, refused an upload or removed a film (not one the owner says is his own doing), or None."""
    from whatifs import lastday as LD
    day = str(S("YT_REFUSED_ON") or "").strip(); got = []
    try: got.append(dt.datetime.fromisoformat(f"{day}T00:00:00+05:30")) if day else None      # a day of India
    except ValueError: log(f"YT_REFUSED_ON holds no day: {day[:20]}", "WARN")
    got += [parse_iso(x.get("at")) for k, x in LD._matters().items() if str(k).startswith("strike|") and isinstance(x, dict)]
    for r in store().rows("Owner_Actions"):
        k = str(r.get("dedupe_key") or "")
        if k.startswith("risk_lock|strike|") or k.startswith("risk_gone|") and not str(r.get("answer") or "").startswith(("RISK MINE", "I deleted")): got.append(parse_iso(r.get("created")))
    return max((t for t in got if t), default=None)

def _hand_until(st, now):
    """When step 2 opens by time alone, whatever the figures say: HAND_DAYS_MOST days after step 1 began, AGAIN_DAYS after a fall back or after the newest strike, refusal or removal, the latest of them. None = never (0, or not EARNED)."""
    most = S("HAND_DAYS_MOST", float)
    if upload_mode() != "EARNED" or most <= 0: return None
    bad = _bad_day(); return max(t for t in ((parse_iso(st.get("hand_from")) or now) + dt.timedelta(days=most), parse_iso(st.get("next")), bad and bad + dt.timedelta(days=AGAIN_DAYS)) if t)

def until(now=None):
    """{"shorts": day, "films": day}: until when at the latest each kind is put up by hand, only while its step 1 lasts."""
    now = now or now_utc(); out = {}
    for name, st in (("shorts", state()), ("films", long_state())):
        if _mode(st) == "hand" and (t := _hand_until(st, now)): out[name] = iso(max(t, now))
    return out

def _mode(st):
    """Old and new state words: 'trial' or 'draft' -> 'draft' (step 2), 'program' -> 'program' (step 3), all else -> 'hand' (step 1)."""
    m = (st or {}).get("mode")
    return "program" if m == "program" else "draft" if m in ("trial", "draft") else "hand"

def upload_mode():
    """Cell PROGRAM_UPLOADS_ON: 'FALSE', 'TRUE' or 'EARNED' (unknown -> 'FALSE')."""
    v = str(S("PROGRAM_UPLOADS_ON") or "").strip().upper()
    return v if v in ("TRUE", "EARNED") else "FALSE"

def step(kind="short"):
    """1 = a person, 2 = private draft, 3 = the program uploads and publishes."""
    m = _mode(long_state() if kind == "long" else state())
    return 3 if m == "program" else 2 if m == "draft" else 1

def program(kind=None, privacy=None):
    """May a program upload a film? FALSE refuses all; TRUE allows all; EARNED allows nothing in step 1, only private drafts in step 2, all in step 3."""
    um = upload_mode()
    if um == "FALSE": return False
    if um == "TRUE": return True
    st = step(kind or "short")
    return st == 3 or (st == 2 and privacy == "private")

def hands_off():
    """Cell POSTED_HANDS_OFF_ON: a posted video is touched by nobody but a person, in every step; no job that changes public films starts, or pays for, anything (publish.may_send is the door itself)."""
    return S("POSTED_HANDS_OFF_ON", bool)

def talks(kind="short"):
    """Does this kind stand in step 3 now (TRUE counts as it, FALSE never)? Only then may a program comment or answer, and only under what it opened itself (publish.may_comment)."""
    um = upload_mode(); return um == "TRUE" or um == "EARNED" and step(kind) == 3

def hours():
    """After how many hours the pipeline puts a waiting Short up itself; 0 in FALSE and in EARNED steps 1 and 2."""
    um = upload_mode()
    return S("POST_BY_HAND_H", float) if um == "TRUE" or (um == "EARNED" and step("short") == 3) else 0.0

def own_hours(kind="short"):
    """POST_BY_HAND_H (Short) or HAND_OWN_H (long), kept at 0 in FALSE and in EARNED steps 1 and 2."""
    if upload_mode() == "FALSE" or (upload_mode() == "EARNED" and step(kind) < 3): return 0
    if kind == "long":
        from whatifs import comicfilm as CF
        return CF.HAND_OWN_H
    return S("POST_BY_HAND_H", float)

def asked():
    """May a person be asked to put up what an upload by code could not (release.by_phone)?"""
    return S("POST_BY_HAND_ON", bool) or not program()

def _claim(cell, st, fid, note):
    st.update(film=fid, trials=(st.get("trials") or []) + [fid]); _save(cell, st)
    log(note, "INFO", fid); return True

def by_hand(row=None, take=False, now=None):
    """Does this Short go up by a person? `take` claims one film at a time as the private draft in step 2 (never a hit's follow)."""
    um = upload_mode()
    if um == "FALSE": return True
    if um == "TRUE" and not S("POST_BY_HAND_ON", bool): return False
    st = state(); mode = _mode(st)
    if row is None: return mode != "program"
    fid = str(row.get("id") or "")
    if fid and fid in (st.get("trials") or []): return False
    if take and mode == "draft" and not st.get("film") and fid:
        from whatifs import shorts2 as SH
        if not SH.tells(row):
            _claim(CELL, st, fid, f"Short {fid}: uploaded as a private draft for you to publish at its hour")
            return False
    t = parse_iso(row.get("made")) or now or now_utc(); p = parse_iso(st.get("program_from")); b = parse_iso(st.get("back_at"))
    return not (p and t >= p and not (b and b >= p and t >= b))

def drafted(fid, kind="short"):
    """Did this film go up as a step-2 draft? Then its visibility is the owner's for good: no later pass, gate or alarm of ours touches it, whatever the step or the cell says by now."""
    return bool(fid) and str(fid) in ((long_state() if kind == "long" else state()).get("trials") or [])

def is_draft(fid, kind="short"):
    """True while such a film was not yet seen public."""
    return drafted(fid, kind) and str(fid) not in ((long_state() if kind == "long" else state()).get("opened") or [])

def opened_at(vid, now):
    """The hour a person made this video public, as YouTube says it (publishedAt); `now`, the hour of our look, where it does not answer. Never raises."""
    from whatifs import shown as SHOWN
    try: at = parse_iso((((SHOWN._ask([vid]) or {}).get(vid) or {}).get("snippet") or {}).get("publishedAt"))
    except Exception as e: at = None; log(f"{vid}: its public hour was not read ({type(e).__name__}): the hour of this look stands", "WARN")
    return min(at, now) if at else now

def draft_public(fid, kind="short", now=None):
    """Code SAW a draft public: the owner published it. Its card closes and its first days count from the hour he published it. Once."""
    if not is_draft(fid, kind): return False
    from whatifs import ladder as LAD, notify as NT, publish as PUB
    now = now or now_utc(); cell = LONG_CELL if kind == "long" else CELL; st = _load(cell); st["opened"] = (st.get("opened") or []) + [str(fid)]; _save(cell, st)
    NT.close_key(f"draft|{fid}", "it is public"); vid = str((next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None) or {}).get("yt_id") or "")
    if kind != "long" and vid: LAD.went_public(fid, vid, opened_at(vid, now))
    from whatifs import postpage as PP
    if vid: PP.found(fid, vid, now)      # HAND1: the page says "It is up"
    PUB.seen_public(vid, now); log(f"draft {fid}: the owner published it", "INFO", fid); return True

def draft_look(now=None):
    """Once a day: each Short that waits as a private draft is looked up by its own id (one free read each). A long one is seen by comicfilm._opened. Never raises, never writes to YouTube."""
    from whatifs import publish as PUB
    rows = {str(r.get("id")): r for r in store().rows("Specials")}; seen = 0
    for fid in [f for f in state().get("trials") or [] if is_draft(f)]:
        vid = str((rows.get(fid) or {}).get("yt_id") or "")
        if not vid: continue
        try: seen += (PUB.yt_status_full(vid) or {}).get("privacyStatus") == "public" and draft_public(fid, "short", now)
        except Exception as e: log(f"draft {fid}: YouTube was not read ({type(e).__name__}): asked again tomorrow", "WARN", fid)
    return seen

def draft_card(row, vid, at=None, now=None):
    """Send the one card for a private draft: ONE Studio link and ONE sentence with what to press and at which hour."""
    from whatifs import notify as NT
    fid = str(row.get("id") or ""); key = f"draft|{fid}"
    if any(str(r.get("dedupe_key") or "") == key for r in store().rows("Owner_Actions")): return None
    from whatifs import postpage as PP
    at = PP.give_hour(row, now, at)      # HAND1: one hour for the card and the page
    when = f"{NT.his_time(at)} (India time)" if at else "its scheduled hour"
    text = f"Open https://studio.youtube.com/video/{vid}/edit, set Visibility to Public and press Publish at {when}."
    return NT.send("post_film", text, [("Done", "OK")], tier="now", episode=fid, default="it stays private and you get one reminder a day", dedupe_key=key)

def draft_remind(now=None):
    """Remind the owner at most once a day for each open draft card whose film is still private. Never makes it public; no network call."""
    from whatifs import notify as NT
    now = now or now_utc(); sent = 0
    rows = {str(r.get("id")): r for r in store().rows("Specials")}
    for c in store().rows("Owner_Actions"):
        key = str(c.get("dedupe_key") or "")
        if not key.startswith("draft|") or c.get("status") != "OPEN": continue
        fid = key.split("|", 1)[1]; kind = "long" if drafted(fid, "long") else "short"
        if not is_draft(fid, kind) or str((rows.get(fid) or {}).get("status") or "").startswith(("HELD", "FILE_HELD")): NT.close_key(key, "nothing is left to press"); continue
        last = parse_iso(c.get("last_at") or c.get("created"))
        if last and (now - last).total_seconds() < 86400: continue
        cnt = int(float(c.get("count") or 1)) + 1; at = iso(now)
        store().update("Owner_Actions", "id", c["id"], {"count": cnt, "last_at": at})
        NT._deliver_now({**c, "count": cnt, "last_at": at}); sent += 1
    return sent

# ------------------------------------------------------------------ the figures, read from tab Lifetime only
def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def _rows():
    from whatifs import lifetime as LIFE
    rs = [r for r in store().rows(LIFE.TAB) if r.get("kind") == "short" and parse_iso(r.get("published")) and not LIFE.old(r.get("published"))]
    return sorted(rs, key=lambda r: parse_iso(r["published"]))

def _long_rows():
    from whatifs import comicfilm as CF, lifetime as LIFE
    rs = [r for r in store().rows(LIFE.TAB) if r.get("kind") == "long" and parse_iso(r.get("published")) and not LIFE.old(r.get("published"))]
    hands = CF.hand_records()
    return [(r, hands.get(str(r.get("video_key")), {})) for r in sorted(rs, key=lambda r: parse_iso(r["published"]))]

def _ledger():
    from whatifs import publish as PUB
    return {str(x.get("yt_id") or "") for x in store().rows(PUB.LEDGER)}

def _by_person(r, ledger):
    from whatifs import publicdoor as DOOR
    return bool(DOOR.hand_in(r.get("video_key"))) or str(r.get("yt_id") or "") not in ledger

def _own(r):
    from whatifs import publicdoor as DOOR
    k = r.get("video_key"); return bool(DOOR.hand_vid(k)) and not DOOR.hand_in(k)

def _spread(r, kind="short", days=None):
    """Views from YouTube's own spreading only (Shorts: SHORTS; long films: SUBSCRIBER, RELATED_VIDEO, YT_SEARCH)."""
    from whatifs import lifetime as LIFE
    src = LIFE._js(r.get("sources")); want = SHORT_SOURCES if kind == "short" else LONG_SOURCES
    return int(sum(_n(d[1]) for k in want for d in src.get(k) or [] if days is None or 0 <= int(_n(d[0])) < days))

def _feed(r, days=None): return _spread(r, "short", days)

def _read(r, days=FIRST_DAYS):
    """Are its first `days` whole days read by source? Empty sources or fewer covered days = no figure."""
    return bool(r) and bool(str(r.get("sources") or "").strip()) and _n(r.get("covered")) >= days

def _passes(v, base): return base > 0 and SHARE * v >= base

def _tell(word, text, now):
    from whatifs import notify as NT
    log(f"uploads by program: {text}"); NT.send("plan_turn", text, tier="week", dedupe_key=f"plan_turn|handback|{word}|{iso(now)[:10]}")

def _dead(fid):
    from whatifs import publicdoor as DOOR
    r = next((x for x in store().rows("Specials") if str(x.get("id")) == fid), None) or {}
    return DOOR.verdict(fid)[0] == "fail" or str(r.get("status") or "").startswith(("HELD", "FILE_HELD"))

def _bad_signal(st, now):
    """Strike, refused upload, or removed film since program_from -> short plain reason, else ''."""
    from whatifs import lastday as LD
    if LD.strike_until(now): return "YouTube sent a strike"
    from whatifs import notify as NT
    p = parse_iso(st.get("program_from")); day = str(S("YT_REFUSED_ON") or "").strip()      # a day of India, no hour: one on the first day itself may be older than the step, and a second refusal shows itself the next day
    if day and (not p or day > p.astimezone(NT.IST).date().isoformat()): return "YouTube refused an upload"
    for r in store().rows("Owner_Actions"):
        k = str(r.get("dedupe_key") or ""); ans = str(r.get("answer") or "")
        if not k.startswith("risk_gone|") or ans.startswith(("RISK MINE", "I deleted")): continue
        t = parse_iso(r.get("created"))
        if not p or (t and t >= p): return "YouTube removed a film"
    return ""

# ------------------------------------------------------------------ the long drawn films (JOB K16): the same three steps, their own cell
def long_word():
    """Cell LONG_BY_HAND: '' = program uploads; 'public' or 'private' = a person puts it up. Under FALSE or EARNED steps 1-2, always a person."""
    um = upload_mode(); v = str(S("LONG_BY_HAND") or "").strip().lower()
    if um == "FALSE" or (um == "EARNED" and step("long") < 3): return v if v in LONG_WORDS[1:] else LONG_WORDS[1]
    if um == "EARNED": return ""
    if v in LONG_WORDS: return v
    if v not in _LONG_SAID: _LONG_SAID.add(v); log(f"Settings: LONG_BY_HAND is '{v[:20]}', and only public, private or empty are read: long films go up by the program", "WARN")
    return ""

def long_trial(fid):
    """Asked where a finished long film's road is chosen (comicfilm.send): claims one film at a time as the private draft in step 2."""
    if upload_mode() == "FALSE": return False
    st = long_state()
    if fid in (st.get("trials") or []): return True
    if _mode(st) != "draft" or st.get("film"): return False
    return _claim(LONG_CELL, st, fid, f"long film {fid}: uploaded as a private draft for you to publish at its hour")

# ------------------------------------------------------------------ does the feed show the Shorts the program uploads? (1 Jan 2027)
def program_feed(now=None):
    """While the program uploads: newest FIVE Shorts with figures all under STORY_UNSHOWN_UNDER closes story Shorts until one recovers."""
    if by_hand(): return ""
    now = now or now_utc(); ledger = _ledger(); got = [r for r in _rows() if not _by_person(r, ledger) and _read(r)][-FIVE:]
    if len(got) < FIVE: return ""
    word = "open" if any(_feed(r, FIRST_DAYS) >= S("STORY_UNSHOWN_UNDER", float) for r in got) else "closed"; st = state(); was = st.get("feed")
    if was == word: return word
    st.update(feed=word, feed_at=iso(now)); _keep(st)
    if word == "closed": _tell("feed_closed", f"YouTube's Shorts feed gave each of the last {FIVE} Shorts the pipeline uploaded fewer than {S('STORY_UNSHOWN_UNDER', float):,.0f} views in two days. So no Short with a story of its own is made for now and the money stays for the long films. The Shorts cut from the long films go on, for Instagram and Facebook too. As soon as the feed gives one of them more, story Shorts start again by themselves. Nothing for you to do.", now)
    elif was: _tell("feed_open", "YouTube's Shorts feed gives views to the Shorts the pipeline uploads again, so Shorts with a story of their own are made again.", now)
    return word

def feed_shut(): return not by_hand() and state().get("feed") == "closed"

# ------------------------------------------------------------------ how far his part is (HAND1: the page's quiet line)
def left():
    """By this module's own counting, each kind in the step it stands in: {"hand": {"shorts": [with their days of figures, TEN], "films": [.., FOUR]}, "draft": {kind: [drafts that passed, DRAFT_PASS_N]}}. Said only while the program could take over
    (PROGRAM_UPLOADS_ON EARNED, or TRUE where a person is still asked); FALSE or an unknown word = {}. A kind whose count is full and still waits for more views, or that waits its days after a fall, promises nothing and is left out."""
    um = upload_mode(); out = {}
    if um == "FALSE": return out
    for name, kind, need, asked_ in (("shorts", "short", TEN, um == "EARNED" or S("POST_BY_HAND_ON", bool)), ("films", "long", FOUR, um == "EARNED" or bool(long_word()))):
        st = long_state() if kind == "long" else state(); mode = _mode(st)
        if not asked_ or mode == "program": continue
        if mode == "draft": out.setdefault("draft", {})[name] = [min(DRAFT_PASS_N, int(_n(st.get("draft_ok")))), DRAFT_PASS_N]; continue
        nxt = parse_iso(st.get("next"))
        if nxt and now_utc() < nxt: continue
        if kind == "short": ledger = _ledger(); n = sum(1 for r in _rows() if _by_person(r, ledger) and _read(r, SHORT_DAYS))
        else: n = sum(1 for r, h in _long_rows() if h.get("by") == "person" and _read(r, LONG_DAYS))
        if n < need: out.setdefault("hand", {})[name] = [n, need]
    return out

# ------------------------------------------------------------------ the shared three-step rule for Shorts and long films
def _back_to_hand(cell, st, kind, now, word, seen):
    st.update(mode="hand", back_at=iso(now), hand_from=iso(now), next=iso(now + dt.timedelta(days=AGAIN_DAYS)), film="", draft_ok=0, draft_fail_row=0, decided=iso(now))
    _save(cell, st); label = "Shorts" if kind == "short" else "long films"
    _tell(word, f"{seen}. So {label} go back to you to upload, and the pipeline may try again after {AGAIN_DAYS} days; press Upload on each card.", now)

def _step_road(kind, cell, rows, hand, is_prog, now):
    need, med_n, steady_n, min_med, days = (TEN, FIVE, SHORT_STEADY_N, SHORT_MIN_MEDIAN, SHORT_DAYS) if kind == "short" else (FOUR, FOUR, LONG_STEADY_N, LONG_MIN_MEDIAN, LONG_DAYS)
    label = "Shorts" if kind == "short" else "long films"; prefix = "" if kind == "short" else "long_"
    st = _load(cell); mode = _mode(st)
    if mode == "hand":
        if not parse_iso(st.get("hand_from")): st["hand_from"] = iso(now); _save(cell, st)
        nxt = parse_iso(st.get("next")); base = statistics.median(_spread(r, kind, days) for r in hand[-med_n:]) if hand else 0
        earned = not (nxt and now < nxt) and len(hand) >= need and all(_spread(r, kind, days) > 0 for r in hand[-steady_n:]) and base >= min_med and base > 0
        if not earned and not ((end := _hand_until(st, now)) and now >= end): return ""
        st.update(mode="draft", open=iso(now), film="", base=base, draft_ok=0, draft_fail_row=0); _save(cell, st)
        if not earned: _tell(f"{prefix}draft", f"You have put the {label} up by hand for {(now - parse_iso(st['hand_from'])).days} days, and that is the most it may last. So the next ones upload as private drafts, one at a time; open each card link and press Publish at its hour.", now)
        else: _tell(f"{prefix}draft", f"The last {need} {label} you put up reached {base:,.0f} views in their first {days} days in the middle, so the next ones upload as private drafts; open each card link and press Publish at its hour.", now)
        return "draft"
    if mode == "draft":
        base = _n(st.get("base")); fid = str(st.get("film") or "")
        if fid and _dead(fid): st["film"] = fid = ""; _save(cell, st)
        if not fid: return "draft"
        r = next((x for x in rows if str(x.get("video_key")) == fid), None)
        if not r or not (_read(r, days) or base <= 0 and _n(r.get("covered")) >= days): return "wait"
        if base <= 0 and (bad := _bad_day()) and now - bad < dt.timedelta(days=AGAIN_DAYS): return "wait"      # nothing measures it, so time alone would pass it: not so soon after a strike, a refusal or a removal
        v = _spread(r, kind, days)
        if base <= 0 or _passes(v, base):      # base 0: nothing to measure it against, and it cannot be worse than nothing
            ok = int(st.get("draft_ok") or 0) + 1; st.update(draft_ok=ok, draft_fail_row=0, film="")
            if ok < DRAFT_PASS_N: _save(cell, st); return "draft"
            against = f"reached {v:,} views in their first {days} days against {base:,.0f} in the middle" if base > 0 else f"were public for {days} whole days each"
            if base <= 0: st["base"] = statistics.median(_spread(x, kind, days) for x in [x for x in rows if str(x.get("video_key")) in (st.get("trials") or [])][-DRAFT_PASS_N:])      # step 3 is watched against the drafts themselves
            st.update(mode="program", program_from=iso(now), decided=iso(now)); st.pop("back_at", None); st.pop("next", None); _save(cell, st)
            if kind == "long": set_setting("LONG_BY_HAND", "")
            _tell(f"{prefix}yes", f"Three private draft {label} {against}, so the pipeline now uploads and publishes at its hour; you need to press nothing.", now)
            return "yes"
        bad = int(st.get("draft_fail_row") or 0) + 1; st.update(draft_fail_row=bad, film="")
        if bad < DRAFT_FAIL_ROW and base > 0: _save(cell, st); return "draft"
        _back_to_hand(cell, st, kind, now, f"{prefix}no", f"Private draft {label} fell under a third of {base:,.0f} views ({v:,} in {days} days)")
        return "no"
    # step 3: watched for good
    if why := _bad_signal(st, now):
        _back_to_hand(cell, st, kind, now, f"{prefix}back", f"{why} while uploading {label} by program")
        return "back"
    p = parse_iso(st.get("program_from")); trials = set(st.get("trials") or [])
    got = [r for r in rows if (not p or parse_iso(r["published"]) >= p) and str(r.get("video_key")) not in trials and is_prog(r) and _read(r, days)][-WATCH_N:]
    if len(got) < WATCH_N: return ""
    m = statistics.median(_spread(r, kind, days) for r in got); base = _n(st.get("base"))
    if base > 0 and not _passes(m, base):
        _back_to_hand(cell, st, kind, now, f"{prefix}back", f"The newest {WATCH_N} {label} had {m:,.0f} views in their first {days} days in the middle, under a third of {base:,.0f}")
        return "back"
    return "kept"

def daily(now=None):
    """Once a day, never in a pause: Shorts three-step rule, draft reminders, and program_feed."""
    from whatifs.manage import paused
    um = upload_mode()
    if not paused(): draft_look(now)
    if paused() or um == "FALSE": return ""
    now = now or now_utc(); draft_remind(now)
    run_road = um == "EARNED" or S("POST_BY_HAND_ON", bool)
    did = ""
    if run_road:
        rows = _rows(); ledger = _ledger(); hand = [r for r in rows if _by_person(r, ledger) and _read(r, SHORT_DAYS)]
        did = _step_road("short", CELL, rows, hand, lambda r: not _by_person(r, ledger), now)
    program_feed(now); return did

def long_daily(now=None):
    """Once a day, never in a pause: long films three-step rule."""
    from whatifs.manage import paused
    um = upload_mode()
    if paused() or um == "FALSE" or (um == "TRUE" and not long_word()): return ""
    now = now or now_utc(); draft_remind(now); pairs = _long_rows()
    rows = [r for r, _h in pairs]; by_map = {str(r.get("video_key")): h.get("by") for r, h in pairs}
    hand = [r for r in rows if by_map.get(str(r.get("video_key"))) == "person" and _read(r, LONG_DAYS)]
    ledger = _ledger()      # a film sent the ordinary way in step 3 has no hand record: what no person put up and our ledger holds is the program's
    return _step_road("long", LONG_CELL, rows, hand, lambda r: by_map.get(str(r.get("video_key"))) != "person" and str(r.get("yt_id") or "") in ledger, now)

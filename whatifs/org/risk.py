"""The watch book (D1): a danger has an owner, a measure and an act the same day; WATCH is data. See docs/CURRENT/SYSTEM.md."""
# v12 V4 (items 52 and 65 (c)): rows {id, owner, measure, act}; `run` (called by Strategy's review) writes one `watch` row a danger and fixed point,
# acts (a lock, a message or a memo to the owner department) and clears the danger itself at the next fixed point at which it no longer fires.
from __future__ import annotations
import calendar, datetime as dt, hashlib, json, math, re, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting, scrub, FAKE

def on(): return S("STRATEGY_ON", bool)

def _rows(st): return [r for r in st.rows("Decisions") if r.get("rule") == "WATCH"]

def _js(v, d):
    try: x = json.loads(v) if isinstance(v, str) and v.strip() else (v if v else d)
    except (TypeError, ValueError): x = d
    return x if isinstance(x, type(d)) else d

# ------------------------------------------------------------------ platform_flag (D9): what YouTube's own record says of our newest uploads
def _uploads(st, n):
    """[(yt_id, title, when)] of the newest n uploads: Episodes rows at LIVE and Specials rows with a yt_id."""
    out = [(e["yt_id"], str(e.get("title") or e.get("episode_id") or ""), str(e.get("slot_et") or "")) for e in st.rows("Episodes") if e.get("status") == "LIVE" and e.get("yt_id")]
    out += [(r["yt_id"], str(r.get("title") or r.get("id") or ""), str(r.get("made") or r.get("ts") or "")) for r in st.rows("Specials") if r.get("yt_id")]
    return sorted(out, key=lambda x: x[2])[-n:]

def _old(st):
    """24 Dec 2026: the ids of our films that were public before cell JUDGE_FROM: the old channel's. One of them made private or deleted there looks gone to the new channel's key: that is no finding and closes nothing.
    A marked channel and no date yet: nothing of ours is out on it, all are old."""
    from whatifs import lifetime as LIFE
    ups = _uploads(st, FILMS_N); t0 = parse_iso(S("JUDGE_FROM"))
    if not t0: return {u[0] for u in ups} if S("YT_CHANNEL_MARK") else set()
    went = {str(y): p for _k, y, p, _kind in LIFE._public()}; return {v for v, _t, made in ups if (parse_iso(went.get(str(v)) or made) or t0) < t0}

def _video_states(ids):
    """{id: {upload, reason, rating, blocked, privacy}} from ONE free videos.list (part status,contentDetails); None when the request fails (never a flag)."""
    if not ids: return {}
    if FAKE:
        from whatifs import fakes as FK
        return FK.video_states(ids)
    try:
        import requests
        from whatifs import publish
        out, items = {}, []
        for k in range(0, len(ids), 50):                                              # the open rows, row 11: every public film is read, 50 ids a call (YouTube's most)
            r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "status,contentDetails", "id": ",".join(ids[k:k + 50])}, headers=publish.gheaders(), timeout=30)
            if r.status_code >= 300: raise RuntimeError(f"HTTP {r.status_code}")
            items += (r.json() or {}).get("items") or []
        for it in items:
            stt, cd = it.get("status") or {}, it.get("contentDetails") or {}
            out[it["id"]] = {"upload": stt.get("uploadStatus"), "reason": stt.get("rejectionReason") or stt.get("failureReason") or "",
                             "rating": (cd.get("contentRating") or {}).get("ytRating") or "", "blocked": (cd.get("regionRestriction") or {}).get("blocked") or [],
                             "privacy": stt.get("privacyStatus")}                  # FX-D2 (RVD_D 1): public / unlisted / private - the compilation re-uses only a public case
        return out
    except Exception as e:
        log(f"watch book: YouTube's record of our uploads was not read ({scrub(e)[:120]}) - no flag from a failed read", "WARN"); return None

FILMS_N = 1000      # row 11: every public film we have, 20 free calls at the very most (years of Shorts)

def _seen_public(st):
    """Row 11: the ids of our films that people really watched (tab Monitor48 holds a view count of them) and that no tap of his took back."""
    seen = {str(m.get("yt_id")) for m in st.rows("Monitor48") if m.get("yt_id") and any(str(m.get(k) or "").replace(".", "", 1).isdigit() and float(m[k]) > 0 for k in m if str(k)[:1] == "v" and str(k)[1:].isdigit())}
    return seen & ({str(e.get("yt_id")) for e in st.rows("Episodes") if e.get("status") == "LIVE"} | {str(r.get("yt_id")) for r in st.rows("Specials") if str(r.get("status") or "").startswith("POSTED")})

def platform_flag(now=None, st=None):
    """REJECTED (uploadStatus rejected, with its reason), GONE (absent from an answer that holds other ids, or deleted), LIMITED (age-restricted or
    blocked somewhere), PRIVATE (row 11: it had viewers and is private now). One finding a video; the fixed point is the video's id."""
    from whatifs import reachhelps as REACH
    st = st or store(); ups = _uploads(st, FILMS_N if S("OWN_FILMS_LOOK_ON", bool) else S("RISK_UPLOADS_N", int)); states = _video_states([u[0] for u in ups])
    if states is None: return []
    out = []; public = _seen_public(st); first = S("OWN_FILMS_LOOK_ON", bool) and not S("OWN_FILMS_FIRST"); old = _old(st)
    for vid, title, _w in ups:      # the old ones are asked for too: that YouTube knows them proves that it answered
        if vid in old: continue
        s = states.get(vid)
        if s is None:
            if states: out.append({"fires": True, "point": vid, "kind": "gone", "title": title, "why": f"{title} is gone from YouTube", "numbers": {"vid": vid}})
            continue
        if s.get("upload") == "rejected":
            out.append({"fires": True, "point": vid, "kind": "rejected", "title": title, "why": f"YouTube rejected {title} ({s.get('reason') or 'no reason given'})", "numbers": {"vid": vid, "reason": s.get("reason")}})
        elif s.get("upload") == "deleted":
            out.append({"fires": True, "point": vid, "kind": "gone", "title": title, "why": f"{title} is gone from YouTube", "numbers": {"vid": vid}})
        elif s.get("rating") == "ytAgeRestricted" or s.get("blocked"):
            how = "age-restricted" if s.get("rating") == "ytAgeRestricted" else f"blocked in {len(s.get('blocked'))} countries"
            out.append({"fires": True, "point": vid, "kind": "limited", "title": title, "why": f"YouTube {how} {title}. Nothing was closed", "numbers": {"vid": vid}, "say": "YouTube shows it only to signed-in adults now, so almost nobody is offered it"
                        if s.get("rating") == "ytAgeRestricted" else f"YouTube blocks it in {len(s['blocked'])} countr{'y' if len(s['blocked']) == 1 else 'ies'} now"})
        elif s.get("privacy") == "private" and vid in public and not REACH.waking(vid):      # the wake holds it for a few minutes and brings it back itself
            out.append({"fires": True, "point": vid, "kind": "private", "title": title, "why": f"{title} was public and is private now", "numbers": {"vid": vid}, "say": "it was public and is private now"})
    return _first_look(out, ups, states, st, now or now_utc()) if first else out

def _first_look(found, ups, states, st, now):
    """The first look at ALL our films (the reader of 23 Dec 2026): what was gone, private or limited before it is written down as known and told to nobody - one film he deleted long ago
    would else close the uploads twelve hours after his Resume. Only a film YouTube refused among the newest RISK_UPLOADS_N still acts. Dated in OWN_FILMS_FIRST once YouTube answered."""
    from whatifs.org import strategy as STR
    if ups and not states: return []
    new = {u[0] for u in ups[-S("RISK_UPLOADS_N", int):]}; acts = [f for f in found if f["kind"] == "rejected" and f["point"] in new]; known = [f for f in found if f not in acts]
    told = {_point({"id": "platform_flag"}, r.get("new"), _js(r.get("numbers"), {}).get("kind")) for r in _rows(st) if r["key"] == "platform_flag"}
    rows = [dict(_row({"id": "platform_flag"}, f, "judged", f"{f['why']} - so it was at the first look at all our films", now), id=STR._did("WATCH", "platform_flag", f["point"], "first", now), briefed=iso(now))
            for f in known if (f["point"], f["kind"]) not in told]
    if rows: st.append("Decisions", rows)
    set_setting("OWN_FILMS_FIRST", iso(now)); log(f"watch book: the first look at our {len(ups)} films: {len(rows)} were gone, private or limited before it - written down, nothing is closed for them")
    return acts

LOCK_WAIT_D, LOCK_EXTEND_D, PROBE_WAIT_H, REJ_WAIT_D, REJ_REPEAT_D, REJ_REMIND_D = 7, 14, 48, 14, 90, 7

def lock_meta():
    """JSON dict of the current upload lock: reason, at, stage (locked/probe/manual/manual_repeat), wait_days, vid, probe_sent, probe_at, rej_at."""
    try: d = json.loads(S("UPLOAD_LOCK_META") or "{}"); return d if isinstance(d, dict) else {}
    except (TypeError, ValueError): return {}

def _save_lock_meta(meta):
    set_setting("UPLOAD_LOCK_META", json.dumps(meta, separators=(",", ":")))

def _rej_recent(cur, now):
    out = []
    for item in cur.get("rej_at") or []:
        if not isinstance(item, (list, tuple)) or len(item) != 2: continue
        t = parse_iso(item[1])
        if t and (now - t).total_seconds() < REJ_REPEAT_D * 86400: out.append([str(item[0]), item[1]])
    return out

def _say_lock(line, key, now):
    """One plain-word line to the owner by mail and dashboard, no answer needed."""
    from whatifs import notify as NT
    try: NT.mail("film_changed", line, f"<p>{line}</p>", buttons=(), dedupe_key=key)
    except Exception as e: log(f"risk lock notice failed: {scrub(e)[:120]}", "WARN")

def probe_full(sid="", now=None):
    """True while a reopened lock is watching its ONE test film for 48 hours."""
    m = lock_meta()
    return m.get("reason") in ("gone", "rejected") and m.get("stage") == "probe" and bool(m.get("probe_sent")) and str(m.get("probe_sent")) != str(sid or "")

def mark_probe_sent(vid, now=None):
    """Record the ONE test film sent during the probe window."""
    m = lock_meta(); now = now or now_utc()
    if m.get("reason") not in ("gone", "rejected") or m.get("stage") != "probe" or m.get("probe_sent"): return False
    m.update(probe_sent=str(vid), probe_at=iso(now)); _save_lock_meta(m)
    _say_lock(f"One test film went up after the wait. Uploads pause for {PROBE_WAIT_H} hours while the channel is checked.",
              f"risk_auto|probe|{vid}|{iso(now)[:13]}", now)
    return True

STRIKE = "Look at it in Studio first - the next violation inside 90 days is a strike."      # said of every gone and every rejected film

def lock(vid, why, now=None, title=""):
    """Close the uploads and tell the owner in plain words, with one tap that opens them again."""
    from whatifs import notify as NT
    now = now or now_utc(); cur = lock_meta(); w_low = str(why).lower()
    is_gone = w_low.startswith("gone"); is_rej = "rejected" in w_low
    set_setting("UPLOAD_LOCK", "on")
    if is_gone:
        days = LOCK_EXTEND_D if cur.get("reason") == "gone" and cur.get("stage") in ("locked", "probe") else LOCK_WAIT_D
        meta = {"reason": "gone", "at": iso(now), "stage": "locked", "wait_days": days, "vid": str(vid)}
        kept = _rej_recent(cur, now)
        if kept: meta["rej_at"] = kept
        _save_lock_meta(meta)
        head = f"Uploads are closed: {title or vid} vanished from YouTube and you did not say that you deleted it."
        body = f"{head} It stays closed for {days} days, then checks the channel and tries one test film. {STRIKE} One tap opens uploads sooner."
    elif is_rej:
        recent = _rej_recent(cur, now); vid_s = str(vid)
        prior_other = [x for x in recent if x[0] != vid_s]
        updated = prior_other + [[vid_s, iso(now)]]
        if prior_other:
            _save_lock_meta({"reason": "rejected", "at": iso(now), "stage": "manual_repeat", "wait_days": 0, "vid": vid_s, "reminded_at": iso(now), "rej_at": updated})
            body = f"Uploads are closed: a second video ({title or vid_s}) was rejected within {REJ_REPEAT_D} days. They stay closed until you open them on your dashboard. You will get this note once a week. {STRIKE}"
        else:
            _save_lock_meta({"reason": "rejected", "at": iso(now), "stage": "locked", "wait_days": REJ_WAIT_D, "vid": vid_s, "rej_at": updated})
            body = f"Uploads are closed: {why}. They stay closed for {REJ_WAIT_D} days, then check the channel and try one test film. {STRIKE} One tap opens uploads sooner."
    else:
        _save_lock_meta({"reason": str(why)[:40], "at": iso(now), "stage": "manual", "vid": str(vid)})
        body = f"Uploads are closed: {why}. They stay closed until you open them on your dashboard."
    return NT.send("risk_lock", body, [("Open the uploads", f"RISK OPEN {vid}")], tier="now", urgent=True,
                   default="uploads stay closed until the wait ends or you open them", dedupe_key=f"risk_lock|{vid}")

def _clear_for_reopen(now, old_vid=""):
    """(ok, new_bad_kind, new_vid) checking channel reachability, no strike/warning, and no further gone/rejected film."""
    from whatifs import lastday as LD, notify as NT, publish as PUB
    if PUB.yt_account(unknown="?") != "": return False, "", ""
    if LD.strike_until(now): return False, "", ""
    if any(r.get("kind") == "risk_lock" and "strike" in str(r.get("dedupe_key") or "") for r in NT.open_rows()): return False, "", ""
    flags = platform_flag(now)
    gone_new = next((f["point"] for f in flags if f.get("kind") == "gone" and f.get("point") != old_vid), "")
    if gone_new: return False, "gone", gone_new
    rej_new = next((f["point"] for f in flags if f.get("kind") == "rejected" and f.get("point") != old_vid), "")
    if rej_new: return False, "rejected", rej_new
    return True, "", ""

def lock_step(now=None):
    """Advance an automatic gone (7/14 d) or rejected (14 d) lock: wait, open for ONE test film, wait 48 h, then clear.
    A second rejection within 90 days stays closed until the owner taps, with a weekly note. Manual locks are never opened."""
    from whatifs import launch as LA
    now = now or now_utc(); m = lock_meta(); reason = m.get("reason")
    if not m or reason not in ("gone", "rejected"): return ""
    stage = m.get("stage"); kept = _rej_recent(m, now)
    if stage == "manual_repeat":
        if LA.lock_state() != "on": return ""
        rem = parse_iso(m.get("reminded_at"))
        if rem and (now - rem).total_seconds() < REJ_REMIND_D * 86400: return "manual_repeat"
        _save_lock_meta({**m, "reminded_at": iso(now), "rej_at": kept})
        _say_lock(f"Uploads are still closed because a second video was rejected within {REJ_REPEAT_D} days. They stay closed until you open them on your dashboard.",
                  f"risk_auto|repeat|{iso(now)[:10]}", now)
        return "reminded_repeat"
    if stage == "locked":
        if LA.lock_state() != "on": return ""
        at = parse_iso(m.get("at")); days = int(m.get("wait_days") or (REJ_WAIT_D if reason == "rejected" else LOCK_WAIT_D))
        if not at or now < at + dt.timedelta(days=days): return "waiting"
        ok, bad_kind, new_vid = _clear_for_reopen(now, m.get("vid") or "")
        if bad_kind == "rejected" and reason == "rejected":
            updated = [x for x in kept if x[0] != new_vid] + [[new_vid, iso(now)]]
            _save_lock_meta({"reason": "rejected", "at": iso(now), "stage": "manual_repeat", "wait_days": 0, "vid": new_vid, "reminded_at": iso(now), "rej_at": updated})
            set_setting("UPLOAD_LOCK", "on")
            _say_lock(f"A second video was rejected within {REJ_REPEAT_D} days, so uploads stay closed until you open them on your dashboard. You will get this note once a week. {STRIKE}",
                      f"risk_auto|repeat|{new_vid}|{iso(now)[:10]}", now)
            return "manual_repeat"
        if bad_kind == "gone":
            meta = {"reason": "gone", "at": iso(now), "stage": "locked", "wait_days": LOCK_EXTEND_D, "vid": new_vid}
            if kept: meta["rej_at"] = kept
            _save_lock_meta(meta)
            set_setting("UPLOAD_LOCK", "on")
            _say_lock(f"Another video vanished during the wait, so uploads stay closed for {LOCK_EXTEND_D} more days. {STRIKE}",
                      f"risk_auto|extend|{new_vid}|{iso(now)[:10]}", now)
            return "extended_14d"
        if not ok: return "blocked"
        set_setting("UPLOAD_LOCK", "off")
        _save_lock_meta({**m, "stage": "probe", "opened_at": iso(now), "probe_sent": "", "probe_at": ""})
        _say_lock(f"Uploads opened for one test film after {days} days with no new trouble. After it goes up, the pipeline waits {PROBE_WAIT_H} hours and checks again.",
                  f"risk_auto|open|{iso(now)[:10]}", now)
        return "opened_probe"
    if stage == "probe":
        if not m.get("probe_sent"): return "probing"
        ok, bad_kind, new_vid = _clear_for_reopen(now, m.get("vid") or "")
        if bad_kind == "rejected" and reason == "rejected":
            updated = [x for x in kept if x[0] != new_vid] + [[new_vid, iso(now)]]
            set_setting("UPLOAD_LOCK", "on")
            _save_lock_meta({"reason": "rejected", "at": iso(now), "stage": "manual_repeat", "wait_days": 0, "vid": new_vid, "reminded_at": iso(now), "rej_at": updated})
            _say_lock(f"A second video was rejected within {REJ_REPEAT_D} days during the {PROBE_WAIT_H}-hour test, so uploads stay closed until you open them on your dashboard. {STRIKE}",
                      f"risk_auto|repeat|{new_vid}|{iso(now)[:10]}", now)
            return "manual_repeat"
        if bad_kind == "gone":
            set_setting("UPLOAD_LOCK", "on")
            meta = {"reason": "gone", "at": iso(now), "stage": "locked", "wait_days": LOCK_EXTEND_D, "vid": new_vid}
            if kept: meta["rej_at"] = kept
            _save_lock_meta(meta)
            _say_lock(f"Another video vanished during the {PROBE_WAIT_H}-hour test, so uploads closed again for {LOCK_EXTEND_D} days. {STRIKE}",
                      f"risk_auto|relock|{new_vid}|{iso(now)[:10]}", now)
            return "relocked_14d"
        pa = parse_iso(m.get("probe_at"))
        if not pa or now < pa + dt.timedelta(hours=PROBE_WAIT_H): return "probing"
        if not ok: return "blocked"
        _save_lock_meta({"rej_at": kept} if kept else {})
        _say_lock(f"The test film stayed up for {PROBE_WAIT_H} hours with no trouble. Uploads are back to normal.",
                  f"risk_auto|clear|{iso(now)[:10]}", now)
        return "cleared"
    return ""

def strike(when, vid="", now=None):
    """27 Dec 2026: a Community Guidelines strike (Studio shows it; no free call reads it): one card of kind risk_lock with the week without uploads and the 90 days worked out."""
    from whatifs import lastday as LD
    return LD.send_strike(when, vid=vid, now=now)

def _act_platform(f, now, st):
    from whatifs import notify as NT
    if f["kind"] == "rejected": lock(f["point"], f["why"], now, f["title"])
    elif f["kind"] == "gone":
        NT.send("risk_gone", f"A video is gone from YouTube: {f['title']}. If you deleted it, tap I deleted it. If you did not, YouTube removed it: the uploads close in "
                f"{S('RISK_GONE_WAIT_H', int)} hours so that the next video cannot become a strike.",
                [("I deleted it", f"RISK MINE {f['point']}"), ("Close the uploads now", f"RISK CLOSE {f['point']}")], tier="now", urgent=True,
                default="the uploads close", expires_h=S("RISK_GONE_WAIT_H", float), dedupe_key=f"risk_gone|{f['point']}")
    elif S("OWN_FILMS_LOOK_ON", bool):                                                   # row 11 (23 Dec 2026): LIMITED and PRIVATE - one card, the film and one plain sentence
        NT.send("film_changed", f"{f['title']}: {f['say']}. Look at it in Studio: https://studio.youtube.com/video/{f['point']}/edit", [("Seen", "SEEN")], tier="now",
                default="nothing changes: the other films go on", expires_h=24 * 7, dedupe_key=f"film_changed|{f['point']}|{f['kind']}")
    return None

SHUT = r"no channel|closed|suspend|terminat"      # what YouTube calls a channel that is gone: a refused sign-in or a used-up quota is none of these
SHUT_AGAIN_D = 3                                  # the alarm rings on the first day, then every third

def channel_look(now=None):
    """Row 11: is the channel itself closed? One free read. Closed: CHANNEL_SHUT_AT is written (manage.paused and publicdoor.may_start then start nothing that is paid)
    and the alarm that needs no Google rings. It ends only when YouTube shows the channel again; an answer nobody gave changes nothing."""
    import re, time
    from whatifs import notify as NT, publish as PUB
    now = now or now_utc(); was = str(S("CHANNEL_SHUT_AT") or ""); said = PUB.yt_account(unknown="?"); shut = bool(re.search(SHUT, said, re.I))
    if shut and not was:                                                                 # asked twice: one odd answer never stops the channel
        if not FAKE: time.sleep(20)
        said = PUB.yt_account(unknown="?"); shut = bool(re.search(SHUT, said, re.I))
    if not shut:
        if was and said == "": set_setting("CHANNEL_SHUT_AT", ""); log("YouTube shows our channel again: the work goes on"); return "back"
        return ""
    since, _s, told = (was + "||").split("|")[:3]; since = since or iso(now); due = not told or (now - (parse_iso(told) or now)).total_seconds() >= SHUT_AGAIN_D * 86400 - 3600
    if due:
        log(f"YouTube says our channel is closed ({said}): nothing paid is started", "WARN")
        NT.out_of_band("channel_shut", f"YouTube says that our channel is closed ({said}). Nothing is made and nothing is paid until it is back. Open https://studio.youtube.com with the channel's own account: "
                       "it says why and has the button to appeal. The pipeline asks YouTube every day and goes on by itself.")
    set_setting("CHANNEL_SHUT_AT", f"{since}|{said}|{iso(now) if due else told}"); return "shut"

def daily_look(now=None):
    """Row 11: the daily job's look at our own public films and at the channel, paused or not, Rs 0. OWN_FILMS_LOOK_ON FALSE: nothing."""
    if not S("OWN_FILMS_LOOK_ON", bool): return
    if channel_look(now) != "shut":
        run(now, only=("platform_flag",))
        lock_step(now)

# ------------------------------------------------------------------ repetition (D4), upload_mix (D9), pace_slip (D14)
def repetition(now=None, st=None):
    """The newest RISK_SIM_N scripts, each against the ten before it: the median of their highest likeness at or above RISK_SIMILAR_PCT percent of the
    originality limit - the scripts converge BEFORE one is held. Fixed point: each new fingerprint."""
    from whatifs import similarity as SIM
    st = st or store(); fp = st.rows("Script_Fingerprints"); n = S("RISK_SIM_N", int)
    if len(fp) < n + 1: return []
    def sig(r):
        try: return [int(x) for x in str(r.get("sig") or "").split(",") if x]
        except ValueError: return []
    pairs = []
    for i in range(len(fp) - n, len(fp)):
        best, who = 0.0, ""
        for o in fp[max(0, i - 10):i]:
            s = SIM.similarity(sig(fp[i]), sig(o))
            if s > best: best, who = s, o.get("episode_id")
        pairs.append((fp[i].get("episode_id"), who, round(best, 3)))
    med = statistics.median(p[2] for p in pairs); lim = S("RISK_SIMILAR_PCT", float) / 100.0 * S("SCRIPT_SIMILARITY_MAX", float)
    return [{"fires": med >= lim, "point": str(fp[-1].get("episode_id") or len(fp)), "kind": "repetition_trend",
             "why": f"the last {n} scripts are converging: a median likeness of {med:.2f} to the ten before each (the originality check holds at {S('SCRIPT_SIMILARITY_MAX', float):.2f})",
             "numbers": {"pairs": pairs, "median": med, "limit": lim}}]

def upload_mix(now=None, st=None):
    """Short uploads of 28 days above RISK_SHORTS_28D_MAX - an older door is on, or a hand raised the cadence. Fixed point: each ISO week."""
    from whatifs.org import strategy as STR
    st = st or store(); now = now or now_utc(); lo = now - dt.timedelta(days=28); _lg, sh = STR.uploads(now, 28, st)
    kinds = {}
    for r in st.rows("Specials"):
        t = parse_iso(r.get("made") or r.get("ts"))
        if r.get("yt_id") and r.get("kind") not in STR.LONG_SPECIALS and t and lo <= t <= now: kinds[r.get("kind") or "?"] = kinds.get(r.get("kind") or "?", 0) + 1
    wk = f"{now.isocalendar()[0]}-W{now.isocalendar()[1]:02d}"
    return [{"fires": sh > S("RISK_SHORTS_28D_MAX", int), "point": wk, "kind": "upload_mix",
             "why": f"{sh} short uploads in 28 days (more than {S('RISK_SHORTS_28D_MAX', int)}): " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())),
             "numbers": {"short": sh, "kinds": kinds}}]

def pace_slip(now=None, st=None):
    """The Ladder's measured Shorts in publishing order, judged ONLY when their count is a multiple of PACE_N and at least 12 (a fixed point): the
    median of the last six fell by PACE_DROP_PCT against the six before, which held at least PACE_MIN_ENGAGED."""
    from whatifs.org import strategy as STR
    xs = [v for _a, _t, v in STR.short_items(st)]; n = S("PACE_N", int)
    if len(xs) < 2 * n or len(xs) % n: return []
    a, b = statistics.median(xs[-n:]), statistics.median(xs[-2 * n:-n])
    fires = b >= S("PACE_MIN_ENGAGED", float) and a < (1 - S("PACE_DROP_PCT", float) / 100.0) * b
    return [{"fires": fires, "point": str(len(xs)), "kind": "pace_slip", "why": f"the last six Shorts held a median of {a:.0f} viewers who stayed against {b:.0f} for the six before",
             "numbers": {"last": a, "prev": b, "count": len(xs)}}]

# ------------------------------------------------------------------ drift (D8): the pinned measures against the launch baseline (V4c step 8, owner's item 146 (4))
def _wk(t): c = t.isocalendar(); return (c[0], c[1])
def _wk_s(t): c = t.isocalendar(); return f"{c[0]}-W{c[1]:02d}"

def _slop_rows(st):
    """[(episode_id, ts, slop)] of every Slop_Scores row that has a number, oldest first - a video's own measure row."""
    out = []
    for r in st.rows("Slop_Scores"):
        t = parse_iso(r.get("ts"))
        try: v = float(r.get("slop"))
        except (TypeError, ValueError): continue
        if t: out.append((str(r.get("episode_id") or ""), t, v))
    return sorted(out, key=lambda x: x[1])

def _read_slop(ids, st, now):
    want = set(ids); xs = [v for e, _t, v in _slop_rows(st) if e in want]
    return round(statistics.median(xs), 3) if xs else None

def _read_similar(ids, st, now):
    """The median of each video's highest likeness to the ten scripts before it (the number `repetition` computes), for these videos only."""
    from whatifs import similarity as SIM
    fp = st.rows("Script_Fingerprints"); want = set(ids); best_of = []
    def sig(r):
        try: return [int(x) for x in str(r.get("sig") or "").split(",") if x]
        except ValueError: return []
    for i, r in enumerate(fp):
        if str(r.get("episode_id") or "") in want: best_of.append(max([0.0] + [SIM.similarity(sig(r), sig(o)) for o in fp[max(0, i - 10):i]]))
    return round(statistics.median(best_of), 3) if best_of else None

def _read_flags(ids, st, now):
    lo = now - dt.timedelta(days=28)
    return float(sum(1 for r in _rows(st) if r["key"] == "platform_flag" and r["state"] == "watch" and lo <= (parse_iso(r.get("ts")) or lo - dt.timedelta(days=1)) <= now))

def _read_variety(ids, st, now):
    """Variety issues a video: the 'variety: ' notes on the newest Show_Log row of each video (show.py writes one per variety note), on average (the issues cell is cut at 900 characters)."""
    want = set(ids); last = {}
    for r in st.rows("Show_Log"):
        e = str(r.get("episode_id") or "")
        if e in want: last[e] = str(r.get("issues") or "").count("variety: ")
    return round(statistics.mean(last.values()), 3) if last else None

def _read_label(ids, st, now):
    """The share (percent) of the last 28 days' YouTube SHORTS whose release sheet read the AI label back TRUE (release.py: the answer's `ai`; one row per Short and platform). A long video is not counted: publish.verify_upload repairs its label at upload and keeps no row."""
    lo = now - dt.timedelta(days=28); xs = []
    for r in st.rows("Release_Sheet"):
        t = parse_iso(r.get("ts")); got = _js(r.get("got"), {})
        if r.get("platform") == "youtube" and t and lo <= t <= now and isinstance(got, dict) and "ai" in got: xs.append(got["ai"] is True)
    return round(100.0 * sum(xs) / len(xs), 1) if xs else None

def _read_floor(ids, st, now):
    """The share (percent) of these long videos with a judged floor session that PASSED (the other answer is a hold); a video without a judged session is not counted."""
    from whatifs.org import verdicts as VD
    # wraps the floor's own verdict (never a copy of its session logic); verdicts reads store(), which is `st` in every caller
    xs = [s_ for s_ in (VD._judged(e)[0] for e in ids) if s_ in ("pass", "fail")]
    return round(100.0 * xs.count("pass") / len(xs), 1) if xs else None

_EXHIBIT_COUNTS = re.compile(r"(\d+) exhibits, (\d+) with a source year")      # the counts contract.p_exhibits writes on every judged branch

def _read_sourced(ids, st, now):
    """The share (percent) of sourced claims: for each video its NEWEST judged `exhibits` row on Feature_Ledger (contract.p_exhibits: 'N exhibits,
    M with a source year'), M of N; the mean over the videos. A row that is N/A (a format without exhibits, the grammar off) or WAIVED is not counted."""
    from whatifs import contract as CT
    want = set(ids); last = {}
    for r in st.rows("Feature_Ledger"):
        e = str(r.get("episode_id") or "")
        if e in want and r.get("feature") == "exhibits" and r.get("status") in (CT.PASS, CT.FAIL):
            m = _EXHIBIT_COUNTS.search(str(r.get("evidence") or ""))
            if m: last[e] = 100.0 * int(m.group(2)) / int(m.group(1)) if int(m.group(1)) else 0.0
    return round(statistics.mean(last.values()), 1) if last else None

# One entry for each measure of `enforce.CORE`: the seven of item 146 (4).
DRIFT = (
    {"id": "slop", "read": _read_slop, "worse": "up", "band": "DRIFT_BAND_SLOP"},
    {"id": "similar", "read": _read_similar, "worse": "up", "band": "DRIFT_BAND_SIMILAR"},
    {"id": "variety", "read": _read_variety, "worse": "up", "band": "DRIFT_BAND_VARIETY"},
    {"id": "sourced", "read": _read_sourced, "worse": "down", "band": "DRIFT_BAND_SOURCED_PCT"},
    {"id": "label", "read": _read_label, "worse": "down", "band": None},               # the share of labelled uploads: any step down fires
    {"id": "floor", "read": _read_floor, "worse": "down", "band": "DRIFT_BAND_FLOOR_PCT"},
    {"id": "policy_flags", "read": _read_flags, "worse": "up", "band": None},       # no band: any step in the worse direction fires
)

def set_baseline(now=None, st=None):
    """The launch baseline, written ONCE: when DRIFT_BASE_N videos since ORG_SINCE have their measures it is their median (the first N). Only he resets it."""
    if str(S("DRIFT_BASELINE") or "").strip() not in ("", "{}"): return None
    if not on() or not S("DRIFT_WATCH_ON", bool): return None
    st = st or store(); now = now or now_utc(); since = parse_iso(S("ORG_SINCE")); n = S("DRIFT_BASE_N", int)
    ids = [e for e, t, _v in _slop_rows(st) if since is None or t >= since][:n]
    if len(ids) < n: return None
    base = {}
    for m in DRIFT:
        v = m["read"](ids, st, now)
        if v is not None: base[m["id"]] = v
    if "slop" not in base: return None
    base.update(n=len(ids), set=iso(now)); set_setting("DRIFT_BASELINE", json.dumps(base)); return base

def gain_baseline(base, vids, st, now):
    """RULINGS_U3ae R2: a DRIFT measure with no value on the baseline day takes its baseline ONCE, at its first later reading (the watch's own window); a measure already in the cell is never moved."""
    if not isinstance(base, dict): return base
    got = {}
    for m in DRIFT:
        if m["id"] in base: continue
        v = m["read"](vids, st, now)
        if v is not None: got[m["id"]] = v
    if not got: return base
    base = dict(base, **got, gained=dict(base.get("gained") or {}, **{k: iso(now) for k in got})); set_setting("DRIFT_BASELINE", json.dumps(base)); return base

# 1 Jan 2027: the long story films of our own road, which tab Slop_Scores never knew: the last LONG_N against the LONG_N before them, by four numbers that are on record already. A starting limit stands beside each.
LONG_N, LONG_OLD_D = 5, 7
LONG_DRIFT = (("long_watched", "down", 5.0, "the share of our long films that is watched, in percent"), ("long_first", "down", 15.0, "the steps of our long films that are right at the first go, in percent"),
              ("long_worse", "up", 2.0, "the things of a long film made by a worse way than our best"), ("long_views", "half", 0.5, "the views of a long film"))

def long_films(now, st):
    """Our finished long films that have been public for a week, the oldest first: [{"id", "long_watched", "long_first", "long_worse", "long_views"}], None where a number is not on record."""
    from whatifs import comicfilm as CF, firsttry as FT, lifetime as LIFE, longlearn as LL
    mine = LL.films(); papers = {str(d.get("id")): d for _r, d in CF.papers()}; first = {str(d.get("id")): d for _r, d in FT.rows()}; out = []
    for r in st.rows(LIFE.TAB):
        key, t = str(r.get("video_key") or ""), parse_iso(r.get("published"))
        if key not in mine or mine[key].get("format") in ("joined", "hour") or not t or now - t < dt.timedelta(days=LONG_OLD_D) or LIFE.old(t): continue
        days = LIFE._js(r.get("days") or "[]") or []; v = sum(LIFE._n(x[1]) for x in days); f = first.get(key) or {}; total = LIFE._n(f.get("total"))
        out.append((t, {"id": key, "long_views": v if days else None, "long_watched": round(100 * sum(LIFE._n(x[3]) for x in days if len(x) > 3) / v, 1) if v and LIFE.share_ok(v) else None,
                        "long_first": round(100 * LIFE._n(f.get("right")) / total, 1) if total else None, "long_worse": float(len(papers[key].get("worse") or ())) if key in papers else None}))
    return [d for _t, d in sorted(out, key=lambda x: x[0])]

def long_drift(now, st):
    """A finding for each number that got worse: by more than its limit from the five films before to the last five, or in each of the last five films a little (the whole fall over the limit)."""
    wk, out = _wk_s(now), []
    try: films = long_films(now, st)
    except Exception as e: log(f"the slow fall of our long films was not looked for: {scrub(e)[:120]}", "WARN"); return []
    for mid, worse, band, words in LONG_DRIFT:
        xs = [d[mid] for d in films if d[mid] is not None]; last, was = xs[-LONG_N:], xs[-2 * LONG_N:-LONG_N]
        if len(last) < LONG_N: continue
        def fell(a, b): return b < a * band if worse == "half" else (b - a if worse == "up" else a - b) > band
        steps = all((y > x) if worse == "up" else (y < x) for x, y in zip(last, last[1:]))
        if len(was) == LONG_N and fell(statistics.median(was), statistics.median(last)): a, b = statistics.median(was), statistics.median(last)
        elif steps and fell(last[0], last[-1]): a, b = last[0], last[-1]
        else: continue
        out.append({"fires": True, "point": f"{mid}|{wk}", "kind": f"drift_{mid}", "why": f"{words}: {b:g} now, {a:g} before", "numbers": {"measure": mid, "value": b, "baseline": a, "band": band, "words": words}})
    return out

def drift(now=None, st=None):
    """The pinned measures of the last 28 days against the baseline. Fixed point: the ISO week. Too few videos or no baseline is NO finding (unknown is silent)."""
    from whatifs.org import memos as MEM
    if not on() or not S("DRIFT_WATCH_ON", bool): return []
    st = st or store(); now = now or now_utc(); wk = _wk_s(now); ours = long_drift(now, st); set_baseline(now, st)
    base = _js(S("DRIFT_BASELINE"), {}); vids = [e for e, t, _v in _slop_rows(st) if now - dt.timedelta(days=28) <= t <= now]
    if len(vids) < S("DRIFT_MIN_N", int) or not base: return ours
    base = gain_baseline(base, vids, st, now)      # RULINGS_U3ae R2: a measure missing on the baseline day takes its baseline once, at its first reading
    out = list(ours)
    for m in DRIFT:
        b = base.get(m["id"]); v = m["read"](vids, st, now)
        if b is None or v is None: continue
        band = S(m["band"], float) if m["band"] else 0.0
        if (v - b if m["worse"] == "up" else b - v) > band:
            out.append({"fires": True, "point": f"{m['id']}|{wk}", "kind": f"drift_{m['id']}", "why": f"{m['id']} is {v} against a launch baseline of {b} (band {band:g})",
                        "numbers": {"measure": m["id"], "value": v, "baseline": b, "band": band}})
    if not out and any(m.get("dedupe_key") == "risk|drift" for m in MEM.find(st, type="problem_memo", from_dept="D1")):
        out.append({"fires": False, "point": wk, "kind": "drift_clear", "why": "every pinned measure is inside its band", "numbers": {}})
    return out

def _say_drift(f, undone, now):
    from whatifs import notify as NT
    nm = f["numbers"]; head = f"{nm['measure']} has drifted from the launch baseline ({nm['value']} against {nm['baseline']})." if not nm.get("words") else f"Our long films are getting worse: {nm['words']}: {nm['value']:g} in the last films, {nm['baseline']:g} before."
    text = head + (" Nothing is undone yet: the next reading, in a week, decides." if undone is None else f" {undone}")
    return NT.send("drift", text, [], tier="week", default="the next reading, in a week, decides", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"drift|{f['point']}")

def _act_drift(f, now, st):
    """The first firing reading only speaks; the next weekly reading that still fires undoes ONE change, the newest, through the engine's own rollback."""
    from whatifs.org import execute as EX, memos as MEM
    kind = f["kind"]; weeks = {_wk(t) for r in _rows(st) if r["key"] == "drift" and r["state"] == "watch" and _js(r.get("numbers"), {}).get("kind") == kind for t in [parse_iso(r.get("ts"))] if t}
    seen_before, d = 0, now - dt.timedelta(days=7)
    while _wk(d) in weeks: seen_before += 1; d -= dt.timedelta(days=7)
    if seen_before + 1 < S("DRIFT_CONFIRM_N", int): return _say_drift(f, None, now)
    lo = now - dt.timedelta(days=28); rows = EX._rows(st)
    undone_this_week = any(str(r.get("note") or "").startswith("drift:") and r["state"] == "rolled_back" and (parse_iso(r.get("updated")) or lo) > lo and _wk(parse_iso(r["updated"])) == _wk(now) for r in rows)
    if undone_this_week: return _say_drift(f, "One change a week: the next reading decides the next.", now)
    def protected(r):
        pm = ((MEM.get(r["id"], st) or {}).get("links") or {}).get("problem_memo"); return bool(pm) and (MEM.get(pm, st) or {}).get("type") == "problem_memo"      # until step 11's size_of
    inwin = [r for r in rows if r["state"] == "verified" and (parse_iso(r.get("applied_at")) or lo - dt.timedelta(days=1)) >= lo]
    newest_first = sorted([r for r in inwin if r["lever_class"] in ("A", "B", "D") and not protected(r)], key=lambda r: parse_iso(r["applied_at"]), reverse=True)
    code = [r for r in inwin if r["lever_class"] == "E"]; tail = f" A code change ({code[0]['target']}) is never undone by the watch." if code else ""
    done = []
    for row in newest_first[:1]:
        if EX.undo_for(row["id"], f"drift: {f['numbers']['measure']}", st, now) == "rolled_back": done.append(row)
    if done: return _say_drift(f, f"The newest change of the last 4 weeks was undone: {', '.join(r['target'] + ' (' + r['dept'] + ')' for r in done)}.{tail} The next reading is in a week.", now)
    return _say_drift(f, "Nothing in the last 4 weeks could be undone, so the memo to D8 stays open." + tail, now)

# ------------------------------------------------------------------ the department line (D1): five departments, ONE viewer number each (V4c step 9, owner's item 139)
# (name, what the number is, the Analytics column). Every read is from tab `Analytics`; a number is compared only with its OWN kind, never a proxy [R4-32].
DEPT_NUMBERS = {"D5": ("packaging", "click-through", "ctr"), "D4": ("opening", "the 30-second hold", "ret30"), "D13": ("holding", "relative retention", "rel_avg"),
                "D14": ("Shorts to long", "views from the Shorts feed", "from_shorts"), "D2": ("research", "engaged views of the videos that used its findings", "engaged_views")}
_EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)

def _numf(v):
    try: x = float(v)
    except (TypeError, ValueError): return None
    return x if x == x else None

def _long_rows(st):
    """The long videos' Analytics rows only: a Short's own reading (brain.ingest_shorts) carries `days` or a "(short)"/"partial" data_note; a long video's never does."""
    return [r for r in st.rows("Analytics") if not str(r.get("days") or "").strip()
            and "(short)" not in str(r.get("data_note") or "") and not str(r.get("data_note") or "").startswith("partial")]

def _d2_episodes(st):
    """The episodes named in `applied_in` of the Palace items D2 wrote (the item's actor is its source)."""
    from whatifs.org import palace as PAL
    return {str(a).strip() for r in PAL.rows(st) if r.get("actor") == "D2" for a in (r.get("applied_in") or [])}

def _value(d, r):
    v = _numf(r.get(DEPT_NUMBERS[d][2]))
    return _numf(r.get("views")) if d == "D2" and v is None else v      # D2: the engaged views where the row has them, the plain views where it has not

def _series(d, rows, now):
    """One number a video (its newest reading that has it), oldest video first."""
    best = {}
    for r in rows:
        t = parse_iso(r.get("pulled")) or _EPOCH; v = _value(d, r); k = str(r.get("episode_id") or r.get("yt_id") or "")
        if v is None or not k or t > now: continue
        if k not in best or t >= best[k][0]: best[k] = (t, v)
    return [v for _t, v in sorted(best.values(), key=lambda x: x[0])]

def dept_line(now=None, st=None):
    """{"numbers": {dept: {"now", "median", "ratio", "n"} | {"unknown": why}}, "weakest": dept | None}: the newest DEPT_LINE_N videos that have the number against
    the median of all before them; the weakest is the lowest ratio under 1 - DEPT_LINE_BAND_PCT / 100. Too few videos or a proxy number is unknown, never zero."""
    st = st or store(); now = now or now_utc(); out = {}
    for d in DEPT_NUMBERS:
        rows = _long_rows(st)
        if d == "D5": rows = [r for r in rows if str(r.get("ctr_kind") or "") == "real"]      # K1: only a real click-through is a click-through
        if d == "D2":
            ids = _d2_episodes(st); rows = [r for r in rows if str(r.get("episode_id") or "") in ids or str(r.get("yt_id") or "") in ids]
        vals = _series(d, rows, now); n = S("DEPT_LINE_N", int)
        if not vals and d == "D5": out[d] = {"unknown": "no real click-through yet"}; continue
        if not vals and d == "D2": out[d] = {"unknown": "no video is recorded as having used a research finding yet"}; continue
        new, old = vals[-n:], vals[:-n]
        if len(new) < S("DEPT_LINE_N", int) or len(old) < S("DEPT_LINE_HIST_MIN", int): out[d] = {"unknown": "too few videos have this number"}; continue      # K2
        med = statistics.median(old)
        if med <= 0: out[d] = {"unknown": "its median is zero"}; continue
        cur = statistics.median(new); out[d] = {"now": round(cur, 4), "median": round(med, 4), "ratio": round(cur / med, 3), "n": len(vals)}
    low = sorted((v["ratio"], d) for d, v in out.items() if "ratio" in v and v["ratio"] < 1 - S("DEPT_LINE_BAND_PCT", int) / 100)
    return {"numbers": out, "weakest": low[0][1] if low else None}

def _fmt(d, v): return f"{100 * v:.1f}%".replace(".0%", "%") if d in ("D5", "D4", "D13") else f"{v:.0f}"

def _dept_sentence(d, x):
    name, what, _c = DEPT_NUMBERS[d]
    return f"{name[:1].upper() + name[1:]} is now the weakest link: {what} {_fmt(d, x['now'])} against our median {_fmt(d, x['median'])} over the last {S('DEPT_LINE_N', int)} videos."

def dept_words(row):
    """The five numbers of a dept_line watch row, for the brief: said only on the day the weakest link changes."""
    nums = _js(row.get("numbers"), {}).get("line") or {}
    parts = [f"{DEPT_NUMBERS[d][0]} " + (f"{_fmt(d, x['now'])} (median {_fmt(d, x['median'])})" if "ratio" in x else "unknown") for d, x in nums.items() if d in DEPT_NUMBERS]
    return ("The five: " + "; ".join(parts) + ".") if parts else ""

def _newest_video(st, now):
    rows = sorted(((parse_iso(r.get("pulled")) or _EPOCH, str(r.get("episode_id") or r.get("yt_id") or "")) for r in _long_rows(st)), key=lambda x: x[0])
    rows = [x for x in rows if x[1] and x[0] <= now]
    return rows[-1][1] if rows else "none"

def is_dept_line_ref(ref, st):
    """Is this Decisions id a dept_line watch row (the engine's ticket carries it as its decision_ref)?"""
    return bool(str(ref or "").strip()) and any(r["id"] == str(ref) and r["key"] == "dept_line" for r in _rows(st))

def dept_line_ref_for(dept, created, st):
    """RULINGS_U3ae R1: the dept_line watch row whose LIVE memo asks `dept` for its next change, when the ticket was written at or after that memo; '' otherwise."""
    from whatifs.org import memos as MEM
    live = [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if str(m.get("dedupe_key") or "").split("#")[0] == "risk|dept_line"
            and list(m.get("to_depts") or [])[:1] == [dept] and str(m.get("created") or "") <= str(created or "~")]
    if not live: return ""
    where = str((max(live, key=lambda m: str(m.get("created") or "")).get("body") or {}).get("where") or "")
    ref = where.split(":", 1)[1] if where.startswith("Decisions:") else ""
    return ref if is_dept_line_ref(ref, st) else ""

def dept_watch(now=None, st=None):
    """The watch row's measure: a firing finding when the weakest department is not the one the last row named; ONE non-firing finding when none is weakest and a row is live."""
    if not on() or not S("DEPT_LINE_ON", bool): return []
    st = st or store(); now = now or now_utc(); line = dept_line(now, st); weakest = line["weakest"]
    mine = sorted([r for r in _rows(st) if r["key"] == "dept_line"], key=lambda r: str(r.get("ts")))
    last = str(_js(mine[-1].get("numbers"), {}).get("to") or "") if mine and mine[-1]["state"] == "watch" else ""
    fires = bool(weakest) and weakest != last      # K3
    newest = _newest_video(st, now)
    if fires:
        return [{"fires": True, "point": f"{weakest}|{newest}", "kind": "dept_line", "to": weakest, "why": _dept_sentence(weakest, line["numbers"][weakest]),
                 "numbers": {"to": weakest, "line": line["numbers"]}}]
    if not weakest and last:
        return [{"fires": False, "point": f"clear|{newest}", "kind": "dept_line", "why": "no department is below its band", "numbers": {}}]
    return []

def _act_dept_line(f, now, st):
    """ONE line to him, only when the weakest link changes (class INFORM)."""
    from whatifs import notify as NT
    return NT.send("dept_line", f["why"] + " It gets the next change.", [], tier="week", default="it gets the next change", expires_h=NT.INFORM_KEEP_H, dedupe_key=f"dept_line|{f['point']}")

# ------------------------------------------------------------------ the risk register and the pre-mortem (V4c step 12, owner's item 151 (4))
# A risk is kept only when code can WATCH it: an owner department, a likelihood and damage of 1 to 5, a warning code reads daily (a WATCH id, or a strategy
# metric with a numeric threshold) and a mitigation that is a registered lever, a contract check or an experiment. Once a month the organisation asks "it failed - why?".
RISKS = "Risks"
REGISTER_SYSTEM = ("You are the organisation's pre-mortem. You are given FACTS only: the live risk register, the month's counts, the company line and the watch book's rows. "
                   "Answer JSON {\"risks\": [{\"risk\": text, \"dept\": a department id, \"likelihood\": 1-5, \"damage\": 1-5, \"warning\": the id of a watch or a strategy metric, "
                   "\"threshold\": a number, \"kind\": \"lever\" | \"check\" | \"experiment\", \"mitigation\": the lever key, the contract check id or the experiment in words}]}.")
PREMORTEM_QUESTION = ("It is six months from now and the channel has failed. Why? At most one risk a department and three for the business; for each: likelihood, damage, "
                      "the number code could read daily, and a mitigation that is a lever, a check or an experiment.")

def _lever_ok(m):
    from whatifs.org import levers as LV
    return str(m) in LV.LEVERS

def _check_ok(m):
    from whatifs import contract as CT
    return str(m) in {f[0] for f in CT.FEATURES}

METRIC_FIRES_BELOW = ("shorts_engaged_90d", "long_hours_12m", "shorts_engaged_first_days", "long_hours_per_video_28d")      # CR-D12 R4: each fires when its value falls under the row's threshold (all are good when high)
MITIGATIONS = {"lever": _lever_ok, "check": _check_ok, "experiment": lambda m: len(str(m or "").strip()) >= 20}

# THE EXISTING GUARDS MAPPED IN: one row for each WATCH id and for the money guard, each with its owner department and the lever or check that mitigates it.
REGISTER_SEED = (
    {"id": "RSK-platform_flag", "risk": "YouTube rejects, limits or removes an upload", "dept": "D9", "likelihood": 2, "damage": 5, "warning": "platform_flag", "threshold": "", "kind": "check", "mitigation": "release_sheet"},
    {"id": "RSK-repetition", "risk": "the videos repeat one another and the audience tires", "dept": "D4", "likelihood": 3, "damage": 4, "warning": "repetition", "threshold": "", "kind": "lever", "mitigation": "ROOM_V2_DRAFTS"},
    {"id": "RSK-upload_mix", "risk": "the upload mix drifts from the plan", "dept": "D9", "likelihood": 3, "damage": 3, "warning": "upload_mix", "threshold": "", "kind": "lever", "mitigation": "SHORTS_PER_WEEK"},
    {"id": "RSK-pace_slip", "risk": "the Shorts pace slips", "dept": "D14", "likelihood": 3, "damage": 3, "warning": "pace_slip", "threshold": "", "kind": "lever", "mitigation": "SHORTS_PER_WEEK"},
    {"id": "RSK-drift", "risk": "quality drifts from the launch baseline", "dept": "D8", "likelihood": 3, "damage": 4, "warning": "drift", "threshold": "", "kind": "lever", "mitigation": "DRIFT_BAND_SLOP"},
    {"id": "RSK-dept_line", "risk": "one department falls behind the others", "dept": "D1", "likelihood": 3, "damage": 3, "warning": "dept_line", "threshold": "", "kind": "lever", "mitigation": "DEPT_LINE_N"},
    {"id": "RSK-register", "risk": "a registered risk's own number crosses its line unseen", "dept": "D1", "likelihood": 2, "damage": 3, "warning": "register", "threshold": "", "kind": "lever", "mitigation": "ORG_SLA_HOURS"},
    {"id": "RSK-money", "risk": "the organisation's own money for the month runs out", "dept": "D11", "likelihood": 2, "damage": 4, "warning": "money_guard", "threshold": "", "kind": "lever", "mitigation": "MONTH_RESERVE_INR"},   # read daily by the WATCH money_guard (CR-D12 R1)
)

def _risk_rows(st, live=True): return [r for r in st.rows(RISKS) if not live or r.get("state") == "live"]

def _tab_cols():
    from whatifs import core
    return core.TABS[RISKS]

def ensure_register(st=None, now=None):
    """Writes the seed rows that are missing; returns how many were written."""
    st = st or store(); now = now or now_utc(); have = {r.get("id") for r in st.rows(RISKS)}
    new = [{**{c: "" for c in _tab_cols()}, **s, "source": "seed", "state": "live", "created": iso(now)} for s in REGISTER_SEED if s["id"] not in have]
    if new: st.append(RISKS, new)
    return len(new)

def register_issues(row):
    """The reasons a row may not enter the register ([] = it may)."""
    from whatifs.org import DEPARTMENTS
    from whatifs.org import strategy as STR
    out = []
    if str(row.get("dept") or "") not in DEPARTMENTS: out.append("the department is not one of ours")
    for k in ("likelihood", "damage"):
        v = row.get(k)
        if isinstance(v, bool) or not (isinstance(v, int) or (isinstance(v, str) and v.strip().isdigit())) or not 1 <= int(v) <= 5: out.append(f"{k} is not a whole number from 1 to 5")
    w = str(row.get("warning") or "")
    if w not in {x["id"] for x in WATCH}:
        try: _t = float(row.get("threshold"))
        except (TypeError, ValueError): _t = float("nan")
        if isinstance(row.get("threshold"), bool) or not math.isfinite(_t) or w not in STR.METRICS or w not in METRIC_FIRES_BELOW:
            out.append("the warning is neither a watch nor a metric with a numeric threshold")
    kind, mit = str(row.get("kind") or ""), row.get("mitigation")
    if kind not in MITIGATIONS or not MITIGATIONS[kind](mit): out.append("the mitigation names no lever, no check and no experiment")
    return out

def _isoweek(now):
    y, w, _d = now.isocalendar(); return f"{y}-W{w:02d}"

def register_watch(now=None, st=None):
    """The register's daily reading: for each live row whose warning is a strategy metric, the metric against its threshold (below it fires). A row whose warning is a
    watch id needs no second reading. Every finding carries `sub` = the risk's id (one memo a risk)."""
    from whatifs.org import strategy as STR
    if not on(): return []
    st = st or store(); now = now or now_utc(); ensure_register(st, now); out = []
    for r in _risk_rows(st):
        key = str(r.get("warning") or "")
        if key not in STR.METRICS: continue
        try: lim = float(r.get("threshold"))
        except (TypeError, ValueError): continue
        val = STR.STR_METRIC(key, now)
        if val is None: continue
        fires = float(val) < lim
        out.append({"fires": fires, "point": f"{r['id']}|{_isoweek(now)}", "kind": "register", "to": r.get("dept"), "sub": r["id"],
                    "why": (f"{r['risk']}: {STR.METRIC_WORDS.get(key, key)} is {val:,.1f}, under its line {lim:,.1f}" if fires else f"{r['risk']}: {STR.METRIC_WORDS.get(key, key)} is back at {val:,.1f}"),
                    "numbers": {"risk": r["id"], "value": val, "threshold": lim}})
    return out

def monthly_room(est, now=None):
    """True while the reserve, after the reading's own estimate, still holds what the daily roles need for the days left of the month."""
    from whatifs import costguard as CG, governor as G
    now = now or now_utc(); used = CG.uncapped_month(now)
    mine = sum(CG._inr(r) for r in CG._month_rows(now) if str(r.get("role") or "") in ("premortem", "auditor") and str(r.get("role") or "") in CG.UNCAPPED)
    daily = (used - mine) / max(1, now.day); days_left = calendar.monthrange(now.year, now.month)[1] - now.day
    return used + est + max(S("ORG_KEEP_FOR_DAILY_INR", float), daily * days_left) <= G.maint_inr()

def _score(r):
    try: return int(r.get("likelihood") or 0) * int(r.get("damage") or 0)
    except (TypeError, ValueError): return 0

def readings_this_month(now=None):
    """The n of the cost line `premortem`: 2 when a second reading is allowed or done this month (an event), else 1."""
    now = now or now_utc(); mk = iso(now)[:7]
    return 2 if str(S("PREMORTEM_AGAIN_MONTH") or "") == mk or _event_this_month(now, store()) else 1

def _premortem_facts(now, st):
    """FACTS only: the live register, the scorecard's counts, the company line, the month's watch rows (key, point, state - never a `why`, a memo's body or a brief)."""
    from whatifs.org import strategy as STR
    mk = iso(now)[:7]; sc = STR.scorecard(now, st)
    return {"register": [{k: r.get(k) for k in ("id", "risk", "dept", "likelihood", "damage", "warning", "threshold", "kind", "mitigation")} for r in sorted(_risk_rows(st), key=_score, reverse=True)],
            "scorecard": {k: sc.get(k) for k in ("month", "findings", "acted", "explained", "late", "changes_kept", "changes_undone")},
            "company": STR.company_line(now),
            "watch": [{"key": r.get("key"), "point": r.get("new"), "state": r.get("state")} for r in _rows(st) if str(r.get("ts") or "")[:7] == mk]}

def _event_this_month(now, st):
    """One of the three events named by the memo happened this month: a breakout (a row of Breakout_Queue), a month whose risk line reads worse, a policy change the
    feature watch classed (step 16: not built yet - none)."""
    from whatifs.org import strategy as STR
    mk = iso(now)[:7]
    if any(str(r.get("ts") or "")[:7] == mk for r in st.rows("Breakout_Queue")): return True
    try: return STR.risk_line(now, st)[0] == "worse"
    except Exception as e: log(f"pre-mortem: the risk line was not read ({scrub(e)[:100]})", "WARN"); return False

def _said(st, now, mk, text, state):
    """One Decisions row a month for the brief: 'watch' (a finding) while the reading did not run, 'judged' once it did (a clear when it follows a refusal)."""
    from whatifs.org import strategy as STR
    mine = [r for r in _rows(st) if r["key"] == "premortem" and str(r.get("ts") or "")[:7] == mk]
    if state == "watch" and any(r["state"] == "watch" and r.get("new") == mk for r in mine): return
    row = _row({"id": "premortem"}, {"point": mk, "kind": "premortem", "numbers": {}}, state, text, now)
    row["id"] = STR._did("WATCH", "premortem", mk, state, now); st.append("Decisions", [row])
    if state == "judged":
        for r in mine:
            if r["state"] == "watch": st.update("Decisions", "id", r["id"], {"state": "judged", "why": f"{r['why']} - cleared: it ran later"[:500]})

def premortem(now=None, st=None):
    """The monthly pre-mortem: once a calendar month and once more after a breakout, a month read as worse or a classed policy change - never a third. ONE call given
    FACTS only. Returns None (not due, or off), or {ran, added, dropped, line}."""
    from whatifs import models as M
    if not S("PREMORTEM_ON", bool) or not on(): return None
    st = st or store(); now = now or now_utc(); mk = iso(now)[:7]
    again = _event_this_month(now, st) and str(S("PREMORTEM_AGAIN_MONTH") or "") != mk
    if str(S("PREMORTEM_MONTH") or "") == mk and not again: return None
    if M.learn_paused("the month's pre-mortem"): return None
    ensure_register(st, now); est = S("PREMORTEM_EST_INR", float)
    from whatifs import costguard as CG, governor as G
    def kept(why):
        line = f"the pre-mortem did not run: the organisation's own money for this month is kept for the daily brief (Rs {CG.uncapped_month(now):,.0f} of Rs {G.maint_inr():,.0f} used)"
        _said(st, now, mk, line, "watch"); return {"ran": False, "added": 0, "dropped": 0, "line": line}
    if not monthly_room(est, now): return kept("no room")
    facts = _premortem_facts(now, st)      # K3
    try: rep = M.ask("premortem", REGISTER_SYSTEM, PREMORTEM_QUESTION + "\nFACTS:\n" + json.dumps(facts, default=str), want_json=True, max_tokens=2500, temperature=0.3, fake_key="premortem")
    except M.EnvelopeFull: return kept("the door")
    except Exception as e:
        log(f"pre-mortem: the call failed ({scrub(e)[:120]})", "WARN"); line = f"the pre-mortem did not run: the call failed ({type(e).__name__}); it is tried again on a later day of the month"
        _said(st, now, mk, line, "watch"); return {"ran": False, "added": 0, "dropped": 0, "line": line, "failed": True}
    if str(S("PREMORTEM_MONTH") or "") == mk: set_setting("PREMORTEM_AGAIN_MONTH", mk)
    else: set_setting("PREMORTEM_MONTH", mk)
    have = {r.get("id") for r in st.rows(RISKS)}; add, dropped = [], 0
    items = rep.get("risks") if isinstance(rep, dict) else None
    if not isinstance(items, list):
        line = "the pre-mortem's reply could not be read: no risk was added (the month's reading is spent)"; _said(st, now, mk, line, "watch")
        return {"ran": False, "added": 0, "dropped": 0, "line": line, "unread": True}
    for x in items:
        if not isinstance(x, dict): dropped += 1; continue
        rid = "RSK-" + hashlib.sha1(str(x.get("risk") or "").encode("utf-8")).hexdigest()[:8]
        if register_issues(x) or not str(x.get("risk") or "").strip() or rid in have or str(x.get("warning")) == "register" or len(add) >= 3 or x["dept"] in {a["dept"] for a in add}: dropped += 1; continue
        have.add(rid)
        add.append({**{c: "" for c in _tab_cols()}, "id": rid, "risk": str(x["risk"])[:300], "dept": x["dept"], "likelihood": int(x["likelihood"]), "damage": int(x["damage"]), "warning": str(x["warning"]),
                    "threshold": x.get("threshold", ""), "mitigation": str(x["mitigation"])[:300], "kind": x["kind"], "source": "premortem", "state": "live", "created": iso(now)})
    if add: st.append(RISKS, add)
    live = _risk_rows(st)
    for r in sorted([r for r in live if r.get("source") == "premortem"], key=_score)[:max(0, len(live) - S("REGISTER_MAX", int))]:
        st.update(RISKS, "id", r["id"], {"state": "retired"})
        from whatifs.org import memos as MEM
        for m in [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == f"risk|register|{r['id']}"]:
            try: MEM.resolve(m["id"], "D1", "repair_verified", f"Risks:{r['id']}", "the risk was retired from the register", st, now)
            except Exception as e: log(f"register: the memo of {r['id']} was not closed: {scrub(e)[:120]}", "WARN")
    line = f"the pre-mortem ran: {len(add)} risk(s) added to the register" + (f", {dropped} dropped (no owner, number or mitigation code can use, already in the register, or over one a department and three in all)" if dropped else "")
    _said(st, now, mk, line, "judged"); return {"ran": True, "added": len(add), "dropped": dropped, "line": line}

def money_guard(now=None, st=None):
    """The money guard's daily reading (V4c step 12, CR-D12 R1): fires while the maintenance reserve no longer holds what the daily roles need for the days left."""
    if not S("RING_FENCE_ON", bool): return []
    from whatifs import costguard as CG, governor as G
    now = now or now_utc(); used, res = CG.uncapped_month(now), G.maint_inr(); fires = not monthly_room(0, now)
    return [{"fires": fires, "point": _isoweek(now), "kind": "money_guard", "to": "D11", "numbers": {"used": used, "reserve": res},
             "why": f"the organisation's own money: Rs {used:,.0f} of Rs {res:,.0f} used this month" + (", too little is left for the daily brief" if fires else ", enough is left for the daily brief")}]

WATCH = (
    {"id": "platform_flag", "owner": "D9", "measure": platform_flag, "memo": False},
    {"id": "repetition", "owner": "D4", "measure": repetition, "memo": True},
    {"id": "upload_mix", "owner": "D9", "measure": upload_mix, "memo": True},
    {"id": "pace_slip", "owner": "D14", "measure": pace_slip, "memo": True},
    {"id": "drift", "owner": "D8", "measure": drift, "memo": True, "act": _act_drift},
    {"id": "dept_line", "owner": "D1", "measure": dept_watch, "memo": True, "act": _act_dept_line},
    {"id": "register", "owner": "D1", "measure": register_watch, "memo": True},
    {"id": "money_guard", "owner": "D11", "measure": money_guard, "memo": True},      # V4c step 12 (CR-D12 R1): the money guard, read daily      # V4c step 12: the register's metric warnings, read daily
)

# ------------------------------------------------------------------ the pass
def _row(w, f, state, why, now):
    from whatifs.org import strategy as STR
    return {"id": STR._did("WATCH", w["id"], str(f["point"]), state, now), "ts": iso(now), "rule": "WATCH", "key": w["id"], "old": "", "new": str(f["point"])[:80], "why": str(why)[:500],
            "numbers": json.dumps(dict(f.get("numbers") or {}, kind=f.get("kind"), dedupe=f"{w['id']}|{f['point']}"), default=str), "effect_before": "", "effect_after": "",
            "prediction": "", "ticket": "", "state": state, "told": "", "frozen_until": "", "observed": "", "scored": "", "briefed": ""}

def _point(w, p, kind): return (str(p)[:80], kind) if w["id"] == "platform_flag" else (str(p)[:80], None)      # V4's finish C14: a video's point is (id, what YouTube says)

def run(now=None, st=None, only=None):
    """(rows written, memos for Strategy's Out.memos). A danger that fires at a fixed point with no `watch` row yet gets its row and its act; at the next
    fixed point at which it no longer fires, a `judged` row 'cleared' is written and its one live memo is closed by the watch itself."""
    from whatifs.org import memos as MEM
    if not on() and not only: return 0, []                                                # only: row 11's daily look asks its one danger, paused or not
    st = st or store(); now = now or now_utc(); rows = _rows(st); out, n = [], 0
    for w in WATCH:
        if only and w["id"] not in only: continue
        try: found = w["measure"](now, st) or []
        except Exception as e: log(f"watch book: {w['id']} could not be read: {scrub(e)[:140]}", "WARN"); continue
        mine = [r for r in rows if r["key"] == w["id"]]; seen = {_point(w, r.get("new"), _js(r.get("numbers"), {}).get("kind")) for r in mine}
        for f in found:
            if _point(w, f["point"], f.get("kind")) in seen or (str(f["point"])[:80], "his_delete") in seen: continue
            if f["fires"]:
                if w["id"] == "platform_flag":
                    try: _act_platform(f, now, st)
                    except Exception as e: log(f"watch book: the act on {f['point']} failed ({scrub(e)[:120]}) - tried again at the next review", "WARN"); continue
                elif w.get("act"):                                                              # V4c step 8: a row that carries its own act (the drift watch)
                    try: w["act"](f, now, st)
                    except Exception as e: log(f"watch book: the act on {f['point']} failed ({scrub(e)[:120]}) - tried again at the next review", "WARN"); continue
                row = _row(w, f, "watch", f["why"], now); st.append("Decisions", [row]); rows.append(row); n += 1
                if w["memo"]:
                    att = 1 + sum(1 for r in mine if r["state"] == "watch")
                    out.append({"type": "problem_memo", "from_dept": "D1", "to_depts": [f.get("to") or w["owner"]], "owner_visible": False, "subject": f"Risk: {f['why']}"[:140],
                                "body": {"what_failed": f["why"][:400], "where": f"Decisions:{row['id']}", "attempt": att, "error_class": f["kind"]},
                                "evidence": [{"source": f"Decisions:{row['id']}", "date": iso(now)[:10], "type": "own data", "finding": f["why"][:600]}],
                                "dedupe_key": f"risk|{w['id']}" + (f"|{f['sub']}" if f.get("sub") else ""), "done_when": f"the watch's next reading of {w['id']} no longer fires"})
            elif w["memo"]:
                live = [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == f"risk|{w['id']}" + (f"|{f['sub']}" if f.get("sub") else "")]
                if not live: continue
                row = _row(w, f, "judged", f"{w['id']} cleared: {f['why']}", now); st.append("Decisions", [row]); rows.append(row); n += 1
                for m in live:
                    try: MEM.resolve(m["id"], "D1", "repair_verified", f"Decisions:{row['id']}", "the watch's next reading no longer fires", st, now)
                    except Exception as e: log(f"watch book: the memo of {w['id']} was not closed: {scrub(e)[:120]}", "WARN")
    return n, out

def words(now=None):
    """The watch book's words for Strategy's weekly line: the dangers it saw this week ('' = none)."""
    st = store(); now = now or now_utc()
    wk = [r for r in _rows(st) if r["state"] == "watch" and (parse_iso(r.get("ts")) or now) > now - dt.timedelta(days=7)]
    return ("Watch: " + "; ".join(r["why"] for r in wk[-3:]) + ".") if wk else ""

# ------------------------------------------------------------------ his taps
def _vid(choice): parts = str(choice or "").split(); return parts[2] if len(parts) >= 3 else ""

def _title(vid):
    r = next((r for r in _rows(store()) if r["key"] == "platform_flag" and str(r.get("new")) == vid and str(r.get("why")).endswith(" is gone from YouTube")), None)
    return r["why"][:-len(" is gone from YouTube")] if r else vid

def _open(row, choice):
    vid = _vid(choice); set_setting("UPLOAD_LOCK", "off"); _save_lock_meta({}); st = store()
    for r in _rows(st):
        if r["key"] == "platform_flag" and str(r.get("new")) == vid:
            st.update("Decisions", "id", r["id"], {"numbers": json.dumps(dict(_js(r.get("numbers"), {}), opened=iso()))})
    return "the uploads are open"

def his_own(vid, why="his own take-down", st=None, now=None):
    """What he did himself to a film (deleted it, took it down) is written once, so no later look tells it to him as YouTube's act."""
    from whatifs.org import strategy as STR
    st = st or store(); now = now or now_utc(); row = _row({"id": "platform_flag"}, {"point": vid, "kind": "his_delete", "numbers": {"vid": vid}}, "judged", why, now)
    row["id"] = STR._did("WATCH", "platform_flag", vid, "mine", now); row["briefed"] = iso(now); st.append("Decisions", [row])

def _gone(row, choice):
    vid = _vid(choice); c = str(choice or "").upper()
    if c.startswith("RISK MINE"):
        st = store(); now = now_utc()
        for r in _rows(st):                                                               # V4's finish C6: the danger he answered is no live danger
            if r["key"] == "platform_flag" and str(r.get("new")) == vid and r["state"] == "watch":
                st.update("Decisions", "id", r["id"], {"state": "judged", "why": f"{r['why']} - you deleted it yourself; nothing was closed"[:500], "briefed": r.get("briefed") or iso(now)})
        his_own(vid, "his own delete", st, now)
        return "noted: you deleted it - nothing was closed"
    if c.startswith("RISK CLOSE"): lock(vid, "gone", title=_title(vid)); return "the uploads are closed"
    return "recorded"

def _gone_default(row):
    vid = _vid(next((v for _l, v in json.loads(row.get("buttons") or "[]") if str(v).upper().startswith("RISK CLOSE")), ""))
    if vid and vid not in _old(store()): lock(vid, "gone", title=_title(vid))

def register():
    from whatifs import notify as NT
    NT.register("risk_lock", on_answer=_open)
    NT.register("risk_gone", on_answer=_gone, on_default=_gone_default)

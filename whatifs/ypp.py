"""The North-Star tracker: weekly YouTube Analytics progress toward the Partner Program thresholds. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, re, datetime as dt
from whatifs.core import S, log, store, iso, now_utc, FAKE, scrub, set_setting, parse_iso, safe_rows

def _query(start, end, metrics, dims="creatorContentType"):
    if FAKE: return {"rows": []}
    import requests
    from whatifs.publish import gheaders
    r = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", params={"ids": "channel==MINE", "startDate": start, "endDate": end,
                     "metrics": metrics, "dimensions": dims}, headers=gheaders(), timeout=30)
    return r.json() if r.status_code < 300 else None      # v12 B8 (MISS 204): a refused request is no answer, never zeros

_SUBS_READ = {}      # the subscriber reading progress() just made ({day, subs, live}), so scoreboard.read need not ask YouTube a second time

def _when(v):
    """A day on a Sheet row as a datetime (UTC), or None: a full time, a day alone, or text no day can be read from."""
    if isinstance(v, dt.datetime): return v if v.tzinfo else v.replace(tzinfo=dt.timezone.utc)
    s = str(v or "").strip()
    if not s: return None
    t = parse_iso(s)
    if t: return t
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")); return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError: pass
    try: return dt.datetime.combine(dt.date.fromisoformat(s[:10]), dt.time(), dt.timezone.utc)
    except ValueError: return None

def _channel_subs(now):
    """The channel's own subscriber count: today's Scoreboard row where one stands already, else the count
    scoreboard reads from YouTube. None = it could not be read (never a made-up figure)."""
    day = (now or now_utc()).astimezone(dt.timezone.utc).date().isoformat()
    for r in sorted(safe_rows("Scoreboard"), key=lambda r: str(r.get("date") or ""), reverse=True):
        if str(r.get("date") or "")[:10] != day: continue
        try: v = int(float(str(r.get("subs") or "").strip()))
        except (TypeError, ValueError): break
        _SUBS_READ.clear(); _SUBS_READ.update(day=day, subs=v, live=True); return v
    try:
        from whatifs import scoreboard as SB
        v = SB._subs()
    except Exception as e:
        log(f"ypp: the channel's subscriber count could not be read ({scrub(e)[:100]})", "WARN"); v = None
    _SUBS_READ.clear(); _SUBS_READ.update(day=day, subs=v, live=v is not None); return v

def _public_films(now=None):
    """{YouTube id: {id, title, at}} of every public film: Episodes (LIVE/LIVE1 with its address), Specials
    (POSTED with its address) and Stories (a story row by its Short on Specials, the same film there) - once
    each, by the YouTube id. A row with an address but no live/posted word counts; a held, made or private one never does."""
    now = now or now_utc(); out = {}
    posted = {}
    try:
        from whatifs import ladder as LAD
        posted = LAD.posted_at() or {}
    except Exception: pass
    specials = safe_rows("Specials"); by_id = {str(r.get("id")): r for r in specials if str(r.get("id") or "")}
    def special_public(r):
        st = str(r.get("status") or "").strip().upper()
        return st.startswith("POSTED") or st in ("LIVE", "LIVE1", "")
    def put(yt, fid, title, at):
        yt = str(yt or "").strip()
        if yt and yt not in out: out[yt] = {"id": str(fid or ""), "title": str(title or ""), "at": at}
    for e in safe_rows("Episodes"):
        st = str(e.get("status") or "").strip().upper()
        if str(e.get("yt_id") or "").strip() and (st in ("LIVE", "LIVE1", "")):
            put(e.get("yt_id"), e.get("episode_id"), e.get("title"), _when(e.get("public_at")) or _when(e.get("slot_et")) or _when(e.get("uploaded_at")))
    for r in safe_rows("Stories"):
        sp = by_id.get(str(r.get("short_id") or "").strip())
        if sp is None or not special_public(sp): continue
        put(sp.get("yt_id"), sp.get("id"), sp.get("title") or r.get("title"),
            _when(posted.get(str(sp.get("id")))) or _when(sp.get("ts")) or _when(sp.get("made")) or _when(r.get("ts")))
    for r in specials:
        if not special_public(r): continue
        put(r.get("yt_id"), r.get("id"), r.get("title"),
            _when(posted.get(str(r.get("id")))) or _when(r.get("ts")) or _when(r.get("made")))
    return out

def progress(now=None):
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
    y = _query(d(365), d(0), "estimatedMinutesWatched,subscribersGained,subscribersLost")
    if y is None: return None
    hours, gained_lost = 0.0, 0
    for row in y.get("rows", []) or []:
        kind, mins, g, l = row[0], float(row[1]), int(row[2]), int(row[3]); gained_lost += g - l
        if str(kind).lower() != "shorts": hours += mins / 60          # JOB 38 (G1): Google's docs list the value as SHORTS - either case is a Short
    subs = _channel_subs(now)
    if subs is None:
        log("ypp: the channel's subscriber count could not be read, so subscribers gained minus lost over 365 days stands", "WARN"); subs = gained_lost
    q = _query(d(90), d(0), "engagedViews")
    if q is None: return None
    shorts = sum(int(r[1]) for r in (q.get("rows") or []) if str(r[0]).lower() == "shorts")
    uploads = sum(1 for f in _public_films(now).values() if f["at"] is not None and f["at"].date() >= (now - dt.timedelta(days=90)).date())
    return {"subs": subs, "hours": round(hours, 1), "shorts_views_90d": shorts, "uploads_90d": uploads, "at": iso()}

REVIEW_D = 45      # "typically in about 1 month", delays possible (support.google.com/youtube/answer/72851, read 1 Jan 2027), and two weeks for the day he applies
UNANSWERED_D = 14      # a card nobody answered: so long he may have applied without a tap

def in_review(now=None):
    """1 Jan 2027: may YouTube be reading the channel for the Partner Program? Then nothing of ours is renamed, given another cover or hidden for a while. No program can ask YouTube this, so it fills itself: a card
    that says "apply" opens it for UNANSWERED_D days, once he tapped Done for REVIEW_D days from that tap; one that tells of a refusal or a stop, which is appealed, for REVIEW_D days; the first income ends it (claim_watch writes IN). Cell YPP_REVIEW says it better than the cards: a day = he
    applied then, NO = nothing runs, IN = accepted; any other words hold until they are changed. What cannot be read holds."""
    now = now or now_utc(); said = str(S("YPP_REVIEW") or "").strip(); fresh = lambda t, days=REVIEW_D: t is not None and (now - t).total_seconds() < days * 86400
    if said.upper() == "NO": return False
    if said and said.upper() != "IN": return fresh(t) if (t := _when(said)) else True
    try: cards = [r for r in store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]
    except Exception as e: log(f"ypp: whether an application runs could not be read, no film is renamed today ({scrub(e)[:100]})", "WARN"); return True
    if said: cards = [r for r in cards if str(r.get("dedupe_key") or "").startswith("ypp_tier|")]      # accepted: the next bar asks for no new review; a refusal or a stop does (lastday.py)
    his = lambda r: str(r.get("dedupe_key") or "").startswith("ypp_tier|") or r.get("status") == "ANSWERED" and r.get("channel") not in ("self", "lapse")      # a refusal or a stop is known only because he told of it
    return any(fresh(_when(r.get("answered_at")) or _born(r)) if his(r) else fresh(_born(r), UNANSWERED_D) for r in cards)

def _born(r):
    """The day a card was MADE, which its id carries (notify._new_id): a card only he can answer comes again every CARD_ASK_DAYS with a new `created`, and would hold the channel for ever."""
    m = re.match(r"A(\d{14})", str(r.get("id") or ""))
    try: return dt.datetime.strptime(m[1], "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc) if m else _when(r.get("created"))
    except ValueError: return _when(r.get("created"))

def _earns(now):
    """The channel earned something in the last 28 days: it is in the Program. A day typed since then stands: that income is from before it."""
    said = str(S("YPP_REVIEW") or "").strip().upper(); t = _when(said) if said not in ("", "NO", "IN") else None
    if said in ("NO", "IN") or t is not None and (now - t).total_seconds() < 28 * 86400: return
    set_setting("YPP_REVIEW", "IN")

def claim_watch(now=None):
    """Weekly: a public film with at least 1,000 views in its last 28 days and estimatedRevenue of exactly 0
    for it, while the channel as a whole earned in the same days, may carry a claim that blocks nothing and
    takes its income - ONE card a film, with its Studio copyright page. Nothing at all before the channel has
    earned something in those days; a missing revenue figure is never read as 0. Returns the YouTube ids carded."""
    now = now or now_utc(); start = (now - dt.timedelta(days=28)).strftime("%Y-%m-%d"); end = now.strftime("%Y-%m-%d")
    try: q = _query(start, end, "views,estimatedRevenue", dims="video")
    except Exception as e: log(f"the claim watch was not read: YouTube refused ({scrub(e)[:100]})", "WARN"); return []
    if q is None: log("the claim watch was not read: YouTube refused the request", "WARN"); return []
    rows = q.get("rows") or []
    if not rows:
        if not FAKE: log("the claim watch was not read: YouTube gave no numbers for the last 28 days", "WARN")
        return []
    per, total = {}, 0.0
    for row in rows:
        if not row: continue
        yt = str(row[0] or "").strip()
        if not yt: continue
        views = rev = None
        if len(row) >= 2:
            try: views = float(row[1])
            except (TypeError, ValueError): views = None
        if len(row) >= 3:
            try: rev = float(row[2]); total += rev
            except (TypeError, ValueError): rev = None
        per[yt] = (views, rev)
    earned = total > 0
    if not earned:
        try: cq = _query(start, end, "estimatedRevenue", dims="creatorContentType")
        except Exception as e: log(f"the claim watch was not read: the channel's income was refused ({scrub(e)[:100]})", "WARN"); return []
        if cq is None: log("the claim watch was not read: the channel's income was refused", "WARN"); return []
        for row in cq.get("rows") or []:
            if not row: continue
            try: total += float(row[-1])
            except (TypeError, ValueError, IndexError): continue
        earned = total > 0
    if not earned: return []
    _earns(now)
    films = _public_films(now)
    already = {str(r.get("dedupe_key") or "") for r in safe_rows("Owner_Actions")}
    out = []
    for yt in sorted(per):
        views, rev = per[yt]; film = films.get(yt)
        if film is None or views is None or rev is None or views < 1000 or rev != 0.0: continue
        key = f"copyright_claim|{yt}"
        if key in already or f"film_changed|{yt}|claim" in already: continue
        title = " ".join(str(film.get("title") or "").split()) or yt
        from whatifs import lastday as LD, notify as NT
        days = LD.FACTS["claim_dispute_days"][0]; dl = LD.deadline(now, days)
        text = (f"'{title}' may have a copyright claim that blocks nothing but takes all its income: {views:,.0f} views in the last 28 days and $0 estimated revenue, while the channel earned in the same days. "
                f"Open https://studio.youtube.com/video/{yt}/copyright and look at Content, Restrictions: dispute it by {LD.day_words(dl)} ({days} days before the held income is lost) only if you are sure the music and pictures are yours to use. "
                "If you do nothing, the held income goes to the claimant, the film stays up as it is, earns nothing, and nothing else changes.")
        aid = NT.send("copyright_claim", text, [("Seen", "SEEN")], tier="week", default="the held income goes to the claimant",
                      episode=film.get("id") or "", expires_h=days * 24, dedupe_key=key)
        if aid: out.append(yt); already.add(key)
    return out

def views_28(now=None):
    """The channel's views a day over its last 28 PROCESSED days: ONE request of YouTube Analytics' channel report "User activity ... for
    specific time periods" (dimension day, metric views) - one unit of the Analytics API's own quota ("Each API request that you make counts as
    one unit", its Data Model page, read 7 Dec 2026), never the Data API's 10,000 units. Analytics is 48 to 72 hours late, so the window ends at
    the last day YouTube has processed. {"total", "days": [[YYYY-MM-DD, views], ...] oldest first, "to"}; None when YouTube refused or sent no
    day - an unknown is never 0 (v12 B8, MISS 204)."""
    now = now or now_utc(); d = lambda n: (now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
    q = _query(d(31), d(0), "views", dims="day")
    if q is None: return None
    days = {}
    for row in q.get("rows") or []:
        try: day, v = dt.date.fromisoformat(str(row[0])[:10]), int(float(row[1]))
        except (TypeError, ValueError, IndexError): continue
        days[day] = v
    if not days: return None
    to = max(days); keep = sorted((k, v) for k, v in days.items() if k > to - dt.timedelta(days=28))
    return {"total": sum(v for _, v in keep), "days": [[k.isoformat(), v] for k, v in keep], "to": to.isoformat()}

def income_stop(when, stage="warned", now=None):
    """27 Dec 2026: warned that income will be stopped, or stopped already (read in Studio, which no program can read): one card of kind ypp_tier with its last days worked out, naming the appeal film and starting its making."""
    from whatifs import lastday as LD
    return LD.income_stop(when, stage=stage, now=now)

def refused(when, later=False, now=None):
    """27 Dec 2026: the Partner Program application was refused (read in Studio, which no program can read): one card of kind ypp_tier with its last days worked out, naming the appeal film and starting its making."""
    from whatifs import lastday as LD
    return LD.send_ypp_refused(when, later=later, now=now)

def check(now=None):
    if not S("YPP_WATCH_ON", bool): return None
    try: p = progress(now)
    except Exception as e: log(f"YPP progress not read: {scrub(e)[:100]}", "WARN"); return None
    if p is None: log("the scoreboard was not read today: YouTube refused the request", "WARN"); return None      # v12 B8 (MISS 204)
    set_setting("YPP_PROGRESS", json.dumps(p))
    ok = p["subs"] >= 500 and p["uploads_90d"] >= 3 and (p["hours"] >= 3000 or p["shorts_views_90d"] >= 3_000_000)
    from whatifs import scoreboard as SB
    silent = False
    if ok:
        try: bar = SB.bars(now); silent = bool(SB.can_tell() and int(bar["subs"]) <= 500 and SB.met(SB._rows()[-1], bar))      # READERS_B9_sf 1+2: silent ONLY while the Scoreboard's own newest row meets that bar (apply_now tells it); a bar or a row that cannot be read tells him here
        except Exception as e: log(f"ypp: the Scoreboard's bar could not be read, the 500-tier card is sent: {scrub(e)[:100]}", "WARN")
    if ok and not silent:          # ROLES B4 (item 636): the Scoreboard's first tier tells the 500 tier while its newest row meets it (YPP_FIRST_BARS)
        try: fb = SB.first_bar(now); silent = bool(fb is not None and SB.can_tell() and int(fb["subs"]) <= 500 and SB.met(SB._rows()[-1], fb))
        except Exception as e: log(f"ypp: the Scoreboard's first tier could not be read, the 500-tier card is sent: {scrub(e)[:100]}", "WARN")
    if ok and not silent and not SB.small_step_open(now):          # job 95 (1): no card for the small step before SMALL_STEP_FROM
        log(f"ypp: the 500-subscriber tier looks reached, and its card waits for {S('SMALL_STEP_FROM')}"); silent = True
    if ok and not silent:          # v12 B9 (step 8b) + RULINGS_U3d 7: one teller PER BAR - the Scoreboard's apply_now tells only the bar of the day; the 500 tier is ypp.check's unless that bar IS the tier and its row meets it
        from whatifs import notify as NT
        NT.send("ypp_tier", f"You may now qualify for YouTube's 500-subscriber tier ({p['subs']} subs, ~{p['hours']:.0f} long-form hours). Open Studio > Earn: if it says eligible, apply. This unlocks memberships, Super Thanks and Shopping, not yet money from ads. Every step, from the terms to your bank: the page docs/OWNER_MONEY_DAY.md on your GitHub.",
                tier="now", urgent=True, dedupe_key="ypp_tier_500")
    return p

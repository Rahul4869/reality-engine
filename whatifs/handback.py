"""The way back to uploading by program: while the cell POST_BY_HAND_ON is TRUE a person puts each film up; this finds out by itself, from YouTube's views from the Shorts feed, when the pipeline may upload them again; the long films' cell LONG_BY_HAND is read and given back by the same rule. See docs/CURRENT/SYSTEM.md."""
# Job 67 part 5 (25 Dec 2026). Google gives a small channel's Shorts that a program uploads no first tries in the Shorts feed until the channel has earned trust (its issue tracker, 573208191), so a person puts them up.
# This reads YouTube's own report by source (lifetime._sources: SHORTS, by Pacific day, as tab Lifetime keeps it). No call of its own, no money; its state is the one cell POST_BY_HAND_STATE.
# The rule: (a) once TEN films a person put up have views from the Shorts feed, and the middle of the last five of them holds POST_BY_HAND_LEAST (2 Jan 2027: never against a middle of nothing), ONE film goes up by the program: the next one whose turn it is (never a hit's next film, never two at a time), with no card for a person;
# a late upload by the pipeline itself (publicdoor.record_hand, own) that went public after those ten is that one, and none is spent. (b) WAIT_H hours after it went public, its feed views of its first two days against the
# middle one of the last FIVE films a person put up, over their first two days: a third or more = every film goes up by the program from then on; less = by hand, and asked again after AGAIN_DAYS days; one line each.
# (c) fewer than five to compare, no answer from YouTube, or less than 48 hours of figures: it waits and asks again the next day - no answer is never a yes and never a no. (d) once the program uploads for good, the middle
# of its next five films under a third of the five a person put up before it: back to hand, once, one line, and by hand from then on.
# YouTube gives no program how often a film was put in front of people in the feed (lifetime._sources, its note): every figure here is VIEWS from the Shorts feed.
from __future__ import annotations
import datetime as dt, json, statistics
from whatifs.core import S, log, store, iso, now_utc, parse_iso, set_setting

CELL = "POST_BY_HAND_STATE"
TEN, FIVE = 10, 5          # films a person put up with views from the Shorts feed before the one trial; films on each side of a comparison
FIRST_DAYS = 2             # the first two Pacific days of a film (day 0 = the Pacific day it went public, as tab Lifetime counts them)
WAIT_H = 72                # the trial is judged so many hours after it went public
AGAIN_DAYS = 30            # after a no, the question is asked again after so many days
SHARE = 3                  # a third: the trial's views times SHARE against the middle of the five

def state():
    """The cell POST_BY_HAND_STATE as a dict: mode "hand" (default), "trial" or "program"; film = the trial film's id; trials = every film that went up as a trial; open = when the trial was opened; after = the hour after
    which a late upload of the pipeline counts as the trial; next = when a no is asked again; program_from / back_at = from which film's making on the program uploads, and from which on a person again; base = the middle
    of the five a person put up, at the yes; checked = when (d) was decided; feed = "open" or "closed" since feed_at (program_feed)."""
    try: v = json.loads(S("POST_BY_HAND_STATE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _keep(st): set_setting(CELL, json.dumps(st, separators=(",", ":"), sort_keys=True))

def asked():
    """May a person be asked to put up what an upload by code could not (release.by_phone)? The cell alone, whoever uploads now."""
    return S("POST_BY_HAND_ON", bool)

def by_hand(row=None, take=False, now=None):
    """THE one question the readers of POST_BY_HAND_ON ask: does this film (its row of tab Specials) go up by a person? `row` None = the channel as it stands now. Cell POST_BY_HAND_ON FALSE = no film, as before. A trial
    film never; a film made while the program uploads for good never. `take` = the ONE place a finished film's road is chosen (storyrun): while a trial is open and none is taken yet, this film is taken - unless it is a
    hit's next film."""
    if not S("POST_BY_HAND_ON", bool): return False
    st = state(); mode = st.get("mode") or "hand"
    if row is None: return mode != "program"
    fid = str(row.get("id") or "")
    if fid and fid in (st.get("trials") or []): return False
    if take and mode == "trial" and not st.get("film") and fid:
        from whatifs import shorts2 as SH
        if not SH.tells(row):
            st.update(film=fid, trials=(st.get("trials") or []) + [fid]); _keep(st)
            log(f"Short {fid}: the one film the pipeline puts up itself, to see whether YouTube's Shorts feed takes such a film as it takes one a person put up; no card asks anybody for it", "INFO", fid); return False
    t = parse_iso(row.get("made")) or now or now_utc(); p = parse_iso(st.get("program_from")); b = parse_iso(st.get("back_at"))
    return not (p and t >= p and not (b and t >= b))

# ------------------------------------------------------------------ the figures, read from tab Lifetime only
def _n(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0

def _rows():
    """Our own Shorts of the present channel on tab Lifetime, oldest public first."""
    from whatifs import lifetime as LIFE
    rs = [r for r in store().rows(LIFE.TAB) if r.get("kind") == "short" and parse_iso(r.get("published")) and not LIFE.old(r.get("published"))]
    return sorted(rs, key=lambda r: parse_iso(r["published"]))

def _ledger():
    from whatifs import publish as PUB
    return {str(x.get("yt_id") or "") for x in store().rows(PUB.LEDGER)}

def _by_person(r, ledger):
    """Did a person put this film up? Its private file was found on the channel (publicdoor.hand_in), or the video is on no line of the upload ledger: nothing of ours uploaded it (shorts2.posted_by_hand reads it so)."""
    from whatifs import publicdoor as DOOR
    return bool(DOOR.hand_in(r.get("video_key"))) or str(r.get("yt_id") or "") not in ledger

def _own(r):
    """The pipeline's own late upload of a film nobody put up in time (publicdoor.record_hand, own)."""
    from whatifs import publicdoor as DOOR
    k = r.get("video_key"); return bool(DOOR.hand_vid(k)) and not DOOR.hand_in(k)

def _feed(r, days=None):
    """Its views from the Shorts feed (YouTube's source SHORTS), on its first `days` Pacific days or on all."""
    from whatifs import lifetime as LIFE
    return int(sum(_n(d[1]) for d in LIFE._js(r.get("sources")).get("SHORTS") or [] if days is None or 0 <= int(_n(d[0])) < days))

def _read(r):
    """Are its first two days read by source? YouTube answered (its sources stand on the row) and two whole days are processed. No answer or less than 48 hours of figures = no."""
    return bool(r) and bool(str(r.get("sources") or "").strip()) and _n(r.get("covered")) >= FIRST_DAYS

def _floor(cell):
    """The middle a person's films must hold before the program's one trial is opened or judged (2 Jan 2027): against a middle of nothing every film had "a third or more", and a channel nobody was shown gave the uploads back. Never under 1."""
    return max(1.0, S(cell, float))

def _five(hand, before=None):
    """The last FIVE Shorts a person put up (before that hour) whose first two days are read, and their middle from the Shorts feed (-1 = fewer than five)."""
    got = [r for r in hand if _read(r) and (before is None or parse_iso(r["published"]) < before)][-FIVE:]
    return got, statistics.median(_feed(r, FIRST_DAYS) for r in got) if len(got) == FIVE else -1

def _four(hand, before=None):
    """The same for the last FOUR long films (`hand`: those with their first week of figures), by their views of that week."""
    got = [r for r in hand if before is None or parse_iso(r["published"]) < before][-FOUR:]
    return got, statistics.median(_week(r) for r in got) if len(got) == FOUR else -1

# ------------------------------------------------------------------ hands off a film's words, cover and lists, and the channel's page (2 Jan 2027)
HANDS_OFF_H = 72           # so many hours after it went public a film is left as it is
OWN_FEEDS = ("SHORTS", "SUBSCRIBER", "RELATED_VIDEO")      # where YouTube itself shows a film: the Shorts feed, home and subscriptions, beside another film

def shown():
    """Has YouTube shown ONE film of this channel: STORY_UNSHOWN_UNDER views or more from its own feeds in the film's first days (a Short's first two, a long film's first week), whoever put it up? A film whose sources are not there
    counts once it passed (lifetime.STEP_PASSED public views), so a report that never comes locks nothing for good."""
    from whatifs import lifetime as LIFE
    line = S("STORY_UNSHOWN_UNDER", float)
    for r in store().rows(LIFE.TAB):
        if not parse_iso(r.get("published")) or LIFE.old(r.get("published")): continue
        src = LIFE._js(r.get("sources")); src = src if isinstance(src, dict) else {}; days = LONG_DAYS if r.get("kind") == "long" else FIRST_DAYS
        if sum(_n(d[1]) for k in OWN_FEEDS for d in src.get(k) or [] if 0 <= int(_n(d[0])) < days) >= line: return True
        if not src and LIFE.counted(r) >= LIFE.STEP_PASSED: return True
    return False

def hands_off(when=None, now=None, page=False):
    """THE one question of everything that would change a PUBLIC film of ours or the channel's page (title, description, cover, lists, channel words): "" = it may; else why not, and it waits - nothing is lost, it is asked again. Not in
    the film's first HANDS_OFF_H hours (`when` = when it went public; not known = not yet), and not while YouTube has shown none of our films: a small channel whose films a program keeps touching looks machine-run. `page` = the
    channel's page, which has no hour of its own. What belongs to the upload itself (its first words, cover, captions, list) never asks; figures are read all the time."""
    now = now or now_utc(); t = when if isinstance(when, dt.datetime) else parse_iso(when)
    if not page and (not t or now - t < dt.timedelta(hours=HANDS_OFF_H)): return f"it is in its first {HANDS_OFF_H} hours"
    return "" if shown() else "YouTube has shown none of our films yet"

def _tell(word, text, now):
    from whatifs import notify as NT
    log(f"uploads by program: {text}"); NT.send("plan_turn", text, tier="week", dedupe_key=f"plan_turn|handback|{word}|{iso(now)[:10]}")

def _dead(fid):
    """A trial film that will never go public (the film judge said no, or it is held): the next film whose turn it is is taken instead - still one at a time."""
    from whatifs import publicdoor as DOOR
    r = next((x for x in store().rows("Specials") if str(x.get("id")) == fid), None) or {}
    return DOOR.verdict(fid)[0] == "fail" or str(r.get("status") or "").startswith(("HELD", "FILE_HELD"))

# ------------------------------------------------------------------ the long drawn films (JOB K16): the same rule, their own cells
LONG_WORDS = ("", "public", "private")
FOUR, LONG_DAYS = 4, 7          # long films a person put up with their figures before the one trial; their first Pacific days
_LONG_SAID = set()              # a wrong word is told once a job

def long_word():
    """The cell LONG_BY_HAND: "" = a long film goes up by the program, "public" or "private" = a person puts it up so. A wrong word = "", with one WARN line."""
    v = str(S("LONG_BY_HAND") or "").strip().lower()
    if v in LONG_WORDS: return v
    if v not in _LONG_SAID: _LONG_SAID.add(v); log(f"Settings: LONG_BY_HAND is '{v[:20]}', and only public, private or empty are read: long films go up by the program", "WARN")
    return ""

def long_state():
    """The cell LONG_BY_HAND_STATE as a dict: mode "hand" (default) or "trial"; film = the trial film's id; trials = every film that went up as a trial; open = when the trial was opened; next = when it is asked again."""
    try: v = json.loads(S("LONG_BY_HAND_STATE") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _keep_long(st): set_setting("LONG_BY_HAND_STATE", json.dumps(st, separators=(",", ":"), sort_keys=True))

def long_trial(fid):
    """Asked where a finished long film's road is chosen (comicfilm.send): is it the one film the program puts up although the cell says a person does? While a trial is open and none is taken, this one is."""
    st = long_state()
    if fid in (st.get("trials") or []): return True
    if st.get("mode") != "trial" or st.get("film"): return False
    st.update(film=fid, trials=(st.get("trials") or []) + [fid]); _keep_long(st)
    log(f"long film {fid}: the one film the pipeline uploads itself, to see whether YouTube takes such a film as it takes one a person put up; no card asks anybody for it", "INFO", fid); return True

def _week(r): return int(sum(_n(d[1]) for d in _json_list(r.get("days")) if 0 <= int(_n(d[0])) < LONG_DAYS))

def _json_list(v):
    try: x = json.loads(v or "[]")
    except (TypeError, ValueError): return []
    return x if isinstance(x, list) else []

def _long_rows():
    """[(row of tab Lifetime, its hand record)] of our long drawn films of the present channel, oldest public first."""
    from whatifs import comicfilm as CF, lifetime as LIFE
    rs = [r for r in store().rows(LIFE.TAB) if r.get("kind") == "long" and parse_iso(r.get("published")) and not LIFE.old(r.get("published"))]
    hands = CF.hand_records()
    return [(r, hands.get(str(r.get("video_key")), {})) for r in sorted(rs, key=lambda r: parse_iso(r["published"]))]

def long_daily(now=None):
    """Once a day, never in a pause, only while the cell LONG_BY_HAND is filled: the Shorts' rule (a) to (c) for the long films. Four films a person put up with their first seven days of figures: one goes up by the program.
    Its views of those days against the middle of the four: a third or more = the cell is emptied; less = by hand, asked again after AGAIN_DAYS days; one line each. No figure = wait.
    Returns "" nothing, "trial" a trial is open, "wait", "yes" or "no"."""
    from whatifs.manage import paused
    if not long_word() or paused(): return ""
    now = now or now_utc(); st = long_state(); rows = _long_rows(); hand = [r for r, h in rows if h.get("by") == "person" and _n(r.get("covered")) >= LONG_DAYS]
    if st.get("mode") != "trial":
        if (parse_iso(st.get("next")) and now < parse_iso(st["next"])) or _four(hand)[1] < _floor("LONG_BY_HAND_LEAST"): return ""
        st.update(mode="trial", open=iso(now), film=""); _keep_long(st)
        log(f"long films by program: {len(hand)} films a person put up have their first {LONG_DAYS} days of figures; the next one goes up by the pipeline itself, once")
    fid = str(st.get("film") or "")
    if fid and _dead(fid): log(f"long film {fid}: the trial film will not go public; the next one is the trial", "INFO", fid); st["film"] = fid = ""; _keep_long(st)
    if not fid:          # a late upload of the pipeline (nobody put it up in time) that went public since the trial was opened is that one: none is spent
        since = parse_iso(st.get("open")); own = next((r for r, h in rows if h.get("by") == "program" and since and parse_iso(r["published"]) > since and _four(hand, parse_iso(r["published"]))[1] >= _floor("LONG_BY_HAND_LEAST")), None)
        if not own: return "trial"
        fid = str(own["video_key"]); st.update(film=fid, trials=sorted(set(st.get("trials") or []) | {fid})); _keep_long(st)
    r = next((x for x, _h in rows if str(x.get("video_key")) == fid), None)
    if not r or _n(r.get("covered")) < LONG_DAYS: return "trial"
    four, base = _four(hand, parse_iso(r["published"])); v = _week(r)
    if len(four) < FOUR: return "wait"
    if base < _floor("LONG_BY_HAND_LEAST"):      # a trial opened before the floor was there: nothing to hold it against, so no yes, no no, and no month lost
        st.update(mode="hand", film=""); _keep_long(st); log(f"long films by program: the {FOUR} films a person put up before {fid} had {base:,.0f} views in the middle, too few to judge by: a person goes on putting them up", "INFO", fid); return "wait"
    seen = f"The long film the pipeline uploaded itself had {v:,} views in its first {LONG_DAYS} days; the {FOUR} you put up before it had {base:,.0f} in the middle"
    yes = SHARE * v >= base
    st.update(mode="hand", film="", base=base, decided=iso(now), next=iso(now + dt.timedelta(days=AGAIN_DAYS))); _keep_long(st)
    if yes:
        set_setting("LONG_BY_HAND", "")
        _tell("long_yes", f"{seen}, and a third of that was enough, so from now on the pipeline uploads every long film itself.", now); return "yes"
    _tell("long_no", f"{seen}, and it needed a third of that, so you still put the long films up; in {AGAIN_DAYS} days the pipeline tries one again.", now); return "no"

# ------------------------------------------------------------------ does the feed show the Shorts the program uploads? (1 Jan 2027)
def program_feed(now=None):
    """Once a day (daily): the newest FIVE Shorts a program uploaded whose first two days are read. All under STORY_UNSHOWN_UNDER views from the Shorts feed = "closed": no story Short of its own is begun (publicdoor.may_start), its money
    stays for the long films; the scene Shorts go on, for Instagram and Facebook, and are read here. One at the line or above = "open". Fewer than five = no answer (""): what was said before stands. One line at a turn. Not asked while a person puts the films up: that is another road into the feed."""
    if by_hand(): return ""
    now = now or now_utc(); ledger = _ledger(); got = [r for r in _rows() if not _by_person(r, ledger) and _read(r)][-FIVE:]
    if len(got) < FIVE: return ""
    word = "open" if any(_feed(r, FIRST_DAYS) >= S("STORY_UNSHOWN_UNDER", float) for r in got) else "closed"; st = state(); was = st.get("feed")
    if was == word: return word
    st.update(feed=word, feed_at=iso(now)); _keep(st)
    if word == "closed": _tell("feed_closed", f"YouTube's Shorts feed gave each of the last {FIVE} Shorts the pipeline uploaded fewer than {S('STORY_UNSHOWN_UNDER', float):,.0f} views in two days. So no Short with a story of its own is made for now and the money stays for the long films. The Shorts cut from the long films go on, for Instagram and Facebook too. As soon as the feed gives one of them more, story Shorts start again by themselves. Nothing for you to do.", now)
    elif was: _tell("feed_open", "YouTube's Shorts feed gives views to the Shorts the pipeline uploads again, so Shorts with a story of their own are made again.", now)
    return word

def feed_shut():
    """Does the program upload, and did the last reading say that the feed shows its Shorts to nobody?"""
    return not by_hand() and state().get("feed") == "closed"

# ------------------------------------------------------------------ once a day (manage.learn)
def daily(now=None):
    """Once a day, never in a pause. Last, while the program uploads: does the feed show its Shorts (program_feed)? Before it, only while the cell POST_BY_HAND_ON is TRUE: (a) opens the trial, (b) and (c) judge it, (d) the way back. Reads tab Lifetime, the upload ledger and the film records; writes only its
    cell and one line at a turn. Returns what it did: "" nothing, "trial" a trial is open and waits for its film or its days, "wait" (c), "yes", "no", "kept" or "back"."""
    from whatifs.manage import paused
    if paused(): return ""
    now = now or now_utc(); did = _hand_road(now) if S("POST_BY_HAND_ON", bool) else ""; program_feed(now); return did

def _hand_road(now):
    """(a) to (d)."""
    st = state(); mode = st.get("mode") or "hand"; rows = _rows(); ledger = _ledger(); hand = [r for r in rows if _by_person(r, ledger)]
    if mode == "hand":
        if st.get("back_at") or (parse_iso(st.get("next")) and now < parse_iso(st["next"])): return ""
        fed = [r for r in hand if _feed(r) > 0]
        if len(fed) < TEN or _five(hand)[1] < _floor("POST_BY_HAND_LEAST"): return ""
        st.update(mode="trial", open=iso(now), film="", after=fed[TEN - 1]["published"] if not st.get("decided") else iso(now)); _keep(st); mode = "trial"
        log(f"uploads by program: {len(fed)} films a person put up have views from the Shorts feed; the next film whose turn it is goes up by the pipeline itself, once")
    if mode == "trial": return _judge(st, rows, hand, now)
    if mode == "program" and not st.get("checked"): return _check(st, rows, ledger, now)
    return ""

def _judge(st, rows, hand, now):
    """(b) and (c)."""
    fid = str(st.get("film") or "")
    if fid and _dead(fid): log(f"Short {fid}: the trial film will not go public; the next film whose turn it is is the trial", "INFO", fid); st["film"] = fid = ""; _keep(st)
    if not fid:
        after = parse_iso(st.get("after")); own = next((r for r in rows if _own(r) and after and parse_iso(r["published"]) > after and _five(hand, parse_iso(r["published"]))[1] >= _floor("POST_BY_HAND_LEAST")), None)
        if not own: return "trial"
        fid = str(own["video_key"]); st.update(film=fid, trials=sorted(set(st.get("trials") or []) | {fid})); _keep(st)
        log(f"Short {fid}: the pipeline had put it up itself, as nobody did in time, after those ten: it is the trial, no other film is spent", "INFO", fid)
    r = next((x for x in rows if str(x.get("video_key")) == fid), None); t = parse_iso((r or {}).get("published"))
    if not t or now - t < dt.timedelta(hours=WAIT_H): return "trial"
    five, base = _five(hand, t)
    if not _read(r) or len(five) < FIVE:
        log(f"uploads by program: the trial film {fid} is not judged yet ({'its first two days are not read by source' if not _read(r) else f'only {len(five)} films a person put up have their first two days read'}); asked again tomorrow", "INFO", fid)
        return "wait"
    v = _feed(r, FIRST_DAYS)
    if base < _floor("POST_BY_HAND_LEAST"):      # as with the long films: opened before the floor was there
        st.update(mode="hand", film=""); _keep(st); log(f"uploads by program: the {FIVE} films a person put up before {fid} had {base:,.0f} views from the Shorts feed in the middle, too few to judge by: a person goes on putting them up", "INFO", fid); return "wait"
    seen = f"The film the pipeline put up itself had {v:,} views from the Shorts feed in its first two days; the last {FIVE} films a person put up had {base:,.0f} in the middle"
    if SHARE * v >= base:
        st.update(mode="program", program_from=iso(now), base=base, film="", decided=iso(now)); _keep(st)
        _tell("yes", f"{seen}, and a third of that was enough. From now on every film goes up by the pipeline itself; nobody needs to put a film up.", now); return "yes"
    st.update(mode="hand", next=iso(now + dt.timedelta(days=AGAIN_DAYS)), film="", decided=iso(now)); _keep(st)
    _tell("no", f"{seen}, and it needed a third of that. So the films still go up by a person, as before; in {AGAIN_DAYS} days the pipeline tries one film again.", now); return "no"

def _check(st, rows, ledger, now):
    """(d): once, the middle of the program's next five films against the middle of the five a person put up before it."""
    p = parse_iso(st.get("program_from")); trials = set(st.get("trials") or [])
    got = [r for r in rows if p and parse_iso(r["published"]) >= p and str(r.get("video_key")) not in trials and not _by_person(r, ledger) and _read(r)][:FIVE]
    if len(got) < FIVE: return ""
    m = statistics.median(_feed(r, FIRST_DAYS) for r in got); base = _n(st.get("base"))
    if SHARE * m < base:
        st.update(mode="hand", back_at=iso(now), checked=iso(now)); _keep(st)
        _tell("back", f"The first {FIVE} films the pipeline put up itself had {m:,.0f} views from the Shorts feed in their first two days in the middle, under a third of the {base:,.0f} of the films a person put up before. "
              "So the films go up by a person again, from the next one on: each film's card says what to do.", now); return "back"
    st["checked"] = iso(now); _keep(st); log(f"uploads by program: the first {FIVE} films the pipeline put up itself had {m:,.0f} views from the Shorts feed in their first two days in the middle; it goes on so"); return "kept"

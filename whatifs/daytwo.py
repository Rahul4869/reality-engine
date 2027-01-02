"""Day-two rescue for drawn long films: one change at a time, title or cover, a second one three days later, and the wake list for old films. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import statistics

from whatifs import clickrules as CK, longcold as LC
from whatifs.core import S, iso, log, now_utc, parse_iso, safe_rows, scrub, store, whole_words

KIND = "daytwo"
WINDOW_MIN_H, WINDOW_MAX_H = 48.0, 168.0      # YouTube's showings and clicks come about 48 hours late (org/seed/platform.json): the film is read on the first day its first full day is there
FULL_BY_H = 96.0      # ... by then the first day alone must do
FIRST_DAYS = 1      # the film's day 0 and day 1: the same two days for it and for the films it is held against
EVAL_AFTER_H = 48.0
EVAL_DAYS, EVAL_LAST_D, SHOWN_LEAST = 2, 14, 100      # so many whole days after the change; never later than so many days; under so many showings a click rate says nothing
LIFT = 1.5      # a film hardly shown is better when it is shown half as often again a day; it is never called worse: showings fall by themselves
COOLDOWN_H = 24.0
IMP_FLOOR, IMP_MEDIAN_SHARE = 200.0, 0.25
CTR_FLOOR, CTR_MEDIAN_SHARE = 0.025, 0.6
WORSE_KEEP_SHARE = 2.0 / 3.0
PRIOR_N = 5
MAX_LESSON_LINES = 3
SECOND_AFTER_H, SECOND_LAST_D = 72.0, 14      # still hardly shown or not clicked so long after the first change: the other of the two, once; after so many days the film is the wake list's
WAKE_AGE_D, WAKE_VIEWS, WAKE_DAYS = 14, 50, 7      # an old film nobody watches any more: older than so many days, under so many views in its last so many days
WAKE_GAP_D, WAKE_FILM_D, WAKE_LAST_D = 7, 60, 12      # one film in so many days, one film once in so many days; judged after WAKE_DAYS days of figures, at the latest after so many days
WAKE_ALIKE = 0.6      # so much of a wave's wish is said by the film's title and wish
TITLE_SYSTEM = (
    "You write one replacement YouTube title for a cartoon what-if film. "
    "From its first ten seconds, state the impossible thing in other words. "
    "Begin with 'What If You', at most 60 characters, plain ASCII, different from the old title. "
    'Answer ONLY with JSON: {"title": "..."}.'
)


def on():
    try:
        return bool(S("DAY_TWO_ON", bool))
    except Exception:
        return False


def _n(v):
    if isinstance(v, bool) or v is None or v == "":
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _js(v):
    if isinstance(v, dict):
        return v
    try:
        d = json.loads(v or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _rows():
    from whatifs import storyshort as ST
    for r in ST.rows(KIND):
        yield str(r.get("id") or ""), _js(r.get("json"))


def row(fid):
    return next((d for i, d in _rows() if i == str(fid)), {})


def _save(fid, data, now):
    from whatifs import setplan as SPL
    SPL._row(KIND, str(fid), now, json=json.dumps(data, separators=(",", ":")))


def _ascii(t):
    return "".join(c if 32 <= ord(c) < 127 else " " for c in str(t or "").replace(chr(8217), "'").replace(chr(8216), "'"))


def _reach_pair(yt, pub, min_off=0, max_off=2):
    """(impressions, ctr 0..1) over day offsets [min_off, max_off], or (None, None) if missing or invalid."""
    rows = []
    for r in store().rows("Reach"):
        if str(r.get("video_id") or "") != yt:
            continue
        try:
            d = dt.date.fromisoformat(str(r.get("date") or "")[:10])
        except ValueError:
            continue
        off = (d - pub.date()).days
        if not min_off <= off <= max_off:
            continue
        imp, ctr = _n(r.get("impressions")), _n(r.get("ctr"))
        if imp is None or ctr is None or imp < 0 or ctr < 0:
            return None, None
        if ctr > 1:
            ctr = ctr / 100.0
        rows.append((imp, ctr))
    if not rows:
        return None, None
    total = sum(i for i, _c in rows)
    if total <= 0:
        return 0.0, None
    return total, sum(i * c for i, c in rows) / total


def _days_there(yt, after_day):
    """How many days YouTube reports of this film after after_day (YYYY-MM-DD)."""
    return len({str(r.get("date") or "")[:10] for r in store().rows("Reach") if str(r.get("video_id") or "") == yt and str(r.get("date") or "")[:10] > after_day})


def _reach_after(yt, change_day):
    """(impressions, ctr 0..1) for Reach rows strictly after change_day (YYYY-MM-DD)."""
    rows = []
    for r in store().rows("Reach"):
        if str(r.get("video_id") or "") != yt:
            continue
        d = str(r.get("date") or "")[:10]
        if not d or d <= change_day:
            continue
        imp, ctr = _n(r.get("impressions")), _n(r.get("ctr"))
        if imp is None or ctr is None or imp < 0 or ctr < 0:
            return None, None
        if ctr > 1:
            ctr = ctr / 100.0
        rows.append((imp, ctr))
    if not rows:
        return None, None
    total = sum(i for i, _c in rows)
    if total <= 0:
        return 0.0, None
    return total, sum(i * c for i, c in rows) / total


def _tab_days(after_day, most=None):
    """The days YouTube's reach report has at all after after_day, oldest first: a film without a row on them was shown to nobody."""
    days = sorted({str(r.get("date") or "")[:10] for r in store().rows("Reach") if str(r.get("date") or "")[:10] > after_day})
    return days[:most] if most else days


def _after(yt, change_day):
    """(impressions, ctr 0..1, days) since change_day; a film with no row while the report goes on was shown to nobody: (0.0, 0.0, days). (None, None, n) = a figure cannot be read."""
    n = _days_there(yt, change_day)
    if not n: return (0.0, 0.0, n) if (n := len(_tab_days(change_day))) else (None, None, 0)
    imp, ctr = _reach_after(yt, change_day)
    return imp, (0.0 if imp == 0 else ctr), n


def _life_row(fid, yt):
    return next(
        (r for r in safe_rows("Lifetime") if str(r.get("video_key") or "") == fid or str(r.get("yt_id") or "") == yt),
        {},
    )


def _avg_view_pct(fid, yt, pub, life=None):
    for r in store().rows("Analytics"):
        if str(r.get("yt_id") or "") == yt or str(r.get("episode_id") or "") == fid:
            v = _n(r.get("avg_view_pct"))
            if v is not None and v >= 0:
                return v * 100.0 if v <= 1.0 else v
            break
    life = _life_row(fid, yt) if life is None else life
    try:
        days = json.loads(life.get("days") or "[]") if life else []
    except (TypeError, ValueError):
        days = []
    if isinstance(days, list) and days:
        tot = sum(_n(d[1]) or 0.0 for d in days if isinstance(d, list) and len(d) > 3)
        got = sum(_n(d[3]) or 0.0 for d in days if isinstance(d, list) and len(d) > 3)
        if tot > 0:
            return round(100.0 * got / tot, 2)
    try:
        from whatifs import publish as PUB
        v = _n(PUB.yt_retention(yt, pub.strftime("%Y-%m-%d"))[1])
        if v is not None and v >= 0:
            return v
    except Exception:
        pass
    return None


def _shown_to_nobody(fid, yt, pub):
    """YouTube's report has all its first days, for other films, and no row of this one; and it was hardly watched (hundreds of views without a showing are a gap in the report, not a film nobody saw)."""
    from whatifs import lifetime as LIFE
    days = {(pub.date() + dt.timedelta(days=i)).isoformat() for i in range(FIRST_DAYS + 1)}; life = _life_row(fid, yt)
    return days <= set(_tab_days("")) and not any(str(r.get("video_id") or "") == yt and str(r.get("date") or "")[:10] in days for r in store().rows("Reach")) and not (life and LIFE.counted(life) >= IMP_FLOOR)


def _numbers(row_s, pub):
    fid, yt = str(row_s.get("id")), str(row_s.get("yt_id") or "")
    imp, ctr = _reach_pair(yt, pub, 0, FIRST_DAYS)
    if imp is None and _shown_to_nobody(fid, yt, pub): imp = 0.0
    avp = _avg_view_pct(fid, yt, pub)
    ret30 = None
    try:
        r30 = LC._curve(row_s, yt)[0]
        ret30 = _n(r30)
    except Exception:
        pass
    return {
        "impressions": None if imp is None else round(imp, 1),
        "ctr": None if ctr is None else round(ctr, 5),
        "avg_view_pct": None if avp is None else round(avp, 2),
        "ret30": None if ret30 is None else round(ret30, 2),
    }


def _prior_medians(films, cur_pub):
    imps, ctrs = [], []
    priors = sorted(((r, t) for r, t in films if t < cur_pub), key=lambda x: x[1], reverse=True)
    for r, t in priors:
        imp, ctr = _reach_pair(str(r.get("yt_id") or ""), t, 0, FIRST_DAYS)
        if imp is not None and len(imps) < PRIOR_N:
            imps.append(imp)
        if ctr is not None and len(ctrs) < PRIOR_N:
            ctrs.append(ctr)
        if len(imps) >= PRIOR_N and len(ctrs) >= PRIOR_N:
            break
    return (statistics.median(imps) if imps else None), (statistics.median(ctrs) if ctrs else None)


def _door(nums, med_imp, med_ctr):
    imp, ctr, ret30 = nums.get("impressions"), nums.get("ctr"), nums.get("ret30")
    if imp is None:
        return None
    if imp < IMP_FLOOR or (med_imp is not None and med_imp > 0 and imp < IMP_MEDIAN_SHARE * med_imp):
        return "a"
    if ctr is None:
        return None
    if ctr < CTR_FLOOR or (med_ctr is not None and med_ctr > 0 and ctr < CTR_MEDIAN_SHARE * med_ctr):
        return "b"
    ret_mark = LC._marks().get("ret30", 55.0)
    if ret30 is not None and ret30 < ret_mark:
        return "c"
    return "ok"


def _runs(life):
    """Did YouTube push this film on (HIT_VIEWS public views or more, as lifetime.runs)? It is shown to everybody then and its click rate falls while it climbs: nothing is changed on it, nothing put back."""
    from whatifs import lifetime as LIFE
    return bool(life) and LIFE.counted(life) >= (S("HIT_VIEWS", float) or 20000.0)


def _climbing(life):
    if _runs(life): return True
    try:
        days = json.loads(life.get("days") or "[]") if life else []
    except (TypeError, ValueError):
        days = []
    pairs = sorted(
        (int(_n(d[0])), _n(d[1]))
        for d in (days if isinstance(days, list) else [])
        if isinstance(d, list) and len(d) > 1 and _n(d[0]) is not None and _n(d[1]) is not None
    )
    big = S("FOLLOW_DAY_VIEWS", float)
    if big > 0 and pairs and pairs[-1][1] >= big:      # a film YouTube is showing at this rate runs, however few of so many showings are clicked: nothing on it is touched
        from whatifs import lifetime as LIFE
        others = {str(r.get("video_key")): v for r in safe_rows(LIFE.TAB) if r.get("kind") == "long" and str(r.get("video_key")) != str(life.get("video_key")) and (v := _last_day(r)) is not None}
        if len(others) < 5 or pairs[-1][1] >= 2 * statistics.median(others.values()): return True      # on a grown channel the rate is twice our own usual day
    if len(pairs) >= 2 and pairs[-1][0] - pairs[-2][0] == 1:
        prev_v, cur_v = pairs[-2][1], pairs[-1][1]
        if prev_v > 0 and cur_v >= 2.0 * prev_v:
            return True
    marks = _js(life.get("marks")) if life else {}
    m1, m2 = marks.get("1"), marks.get("2")
    if isinstance(m1, list) and isinstance(m2, list) and len(m1) > 1 and len(m2) > 1:
        v1, v2 = _n(m1[1]), _n(m2[1])
        if v1 and v1 > 0 and v2 is not None and (v2 - v1) >= 2.0 * v1:
            return True
    return False


def _last_day(r):
    """The views of the last day tab Lifetime counted of a film; None = it holds none."""
    try: return max((int(_n(d[0])), _n(d[1])) for d in json.loads(r.get("days") or "[]") if isinstance(d, list) and len(d) > 1 and _n(d[0]) is not None and _n(d[1]) is not None)[1]
    except (TypeError, ValueError): return None


def _recent(ts_val, now):
    t = parse_iso(str(ts_val or ""))
    if not t:
        return False
    delta = (now - t).total_seconds()
    return 0.0 <= delta < COOLDOWN_H * 3600.0


def _cooling(fid, vid, cc, now):
    if cc.get("own_test"):
        return True, "YouTube test of two covers is active"
    if _recent(cc.get("own_test_at"), now) or _recent((cc.get("swap") or {}).get("at"), now):
        return True, "clickrules changed within 24 hours"
    for c in cc.get("changes") or []:
        if isinstance(c, dict) and _recent(c.get("at"), now):
            return True, "clickrules changed within 24 hours"
    lc_st = LC.state()
    if _recent(lc_st.get("activated"), now):
        return True, "longcold changed within 24 hours"
    for ts_val in (lc_st.get("activated_keys") or {}).values():
        if _recent(ts_val, now):
            return True, "longcold changed within 24 hours"
    for r in safe_rows("Packaging_Tests"):
        if str(r.get("episode_id") or "") == fid or str(r.get("yt_id") or "") == vid:
            if _recent(r.get("window_start"), now) or _recent(r.get("window_end"), now):
                return True, "test of two covers ran within 24 hours"
    return False, ""


def _first_10s(row_s):
    fid = str(row_s.get("id") or "")
    try:
        from whatifs import comicfilm as CF
        paper = CF.paper_of(fid)
        if isinstance(paper, dict) and paper.get("lines") and paper.get("clock"):
            at = CK.starts(paper["clock"])
            words = [
                str(l.get("say") or "").strip()
                for i, l in enumerate(paper["lines"])
                if i < len(at) and at[i] < 10.0 and str(l.get("say") or "").strip()
            ]
            if words:
                return " ".join(words)[:600]
    except Exception:
        pass
    try:
        lm = json.loads(row_s.get("line_map") or "[]")
    except (TypeError, ValueError):
        lm = []
    if isinstance(lm, list):
        early = [
            str(x.get("text") or "").strip()
            for x in lm
            if isinstance(x, dict) and (_n(x.get("start")) is not None) and _n(x.get("start")) < 10.0 and str(x.get("text") or "").strip()
        ]
        if early:
            return " ".join(early)[:600]
    hook = str(row_s.get("hook") or "").strip()
    if hook:
        return hook[:600]
    return " ".join(str(row_s.get("script") or "").split()[:30])[:600]


def _cover_text(cc):
    """What is written on the second cover, the one day two puts up: the loud one's, else the drawn one's."""
    loud = cc.get("loud_covers") or []
    if len(loud) > 1:
        idea = next((i for i in cc.get("loud_ideas") or [] if i.get("moment") == loud[1].get("moment")), {})
        return " ".join(str(x) for x in (loud[1].get("word"), idea.get("bubble"), idea.get("sign")) if x)
    return str(((cc.get("order") or {}).get("b") or {}).get("words") or "")


def _lawful(t, words=""):
    """The day-two title keeps the title rules (clickrules), as the first one had to."""
    from whatifs import clickrules as CKR
    return not CKR.on() or not CKR.title_faults(t, words, taken=[r.get("title") for r in store().rows("Specials")], recent=())      # the same film's title: the forms take turns from film to film


def _second_title(row_s, cc, old_title, tried=()):
    for cand in (cc.get("title_b"), cc.get("alt_title"), row_s.get("title_b"), *(cc.get("more_titles") or ())):
        t = " ".join(_ascii(cand).split())
        if t and t.lower() != old_title.lower() and whole_words(t, 60).lower() not in tried and _lawful(whole_words(t, 60), _cover_text(cc)):
            return whole_words(t, 60)
    return ""


def _write_title(opening, old_title, fid, words=""):
    if not opening:
        return ""
    try:
        from whatifs import models as M
        prompt = f"Old title: {old_title}\nFirst ten seconds: {opening}"
        ans = M.ask(
            "story_writer",
            TITLE_SYSTEM,
            prompt,
            want_json=True,
            max_tokens=200,
            temperature=0.5,
            episode=fid,
            fake_key="daytwo_title",
        )
        if isinstance(ans, str):
            ans = M.parse_json(ans)
        t = " ".join(_ascii((ans or {}).get("title") if isinstance(ans, dict) else "").split()).strip(" \"'")
        if len(t) > 60:
            t = whole_words(t, 60)
        if t and t.lower() != old_title.lower() and _lawful(t, words):
            return t
    except Exception as e:
        log(f"daytwo {fid}: writer gave no replacement title ({scrub(e)[:120]})", "WARN", fid)
    return ""


def _cover_file(fid, name):
    """One of the film's kept covers on this disk, or None."""
    try: path = os.path.join(CK._covers(fid), os.path.basename(str(name)))
    except Exception as e:
        log(f"daytwo {fid}: covers could not be fetched ({scrub(e)[:120]})", "WARN", fid); return None
    return path if os.path.isfile(path) else None


def _cover_used(cc):
    """Has the second cover been on the film, or did YouTube's own test choose between the two?"""
    swap = cc.get("swap") or {}
    return swap.get("step") in ("B", "card") or swap.get("kept") in ("B", "YouTube's own test") or any(isinstance(c, dict) and c.get("to") == "B" for c in cc.get("changes") or [])


def _cover_now(cc, rec):
    """The kept cover that stands on the film: the last change of either rule, or what a change that did worse was put back to."""
    name = {"A": "cover1.jpg", "B": "cover2.jpg", "C": "cover3.jpg"}
    got = [(str(c.get("at") or ""), name.get(c.get("to"), "cover1.jpg")) for c in cc.get("changes") or [] if isinstance(c, dict)]
    for x in _steps(rec):
        ch = x["change"]
        if ch.get("what") == "title": continue
        got.append((str(ch.get("at") or ""), ch.get("new_cover") or "cover2.jpg"))
        if x.get("reverted"): got.append((str((x.get("result") or {}).get("at") or ch.get("at") or ""), ch.get("old_cover") or "cover1.jpg"))
    return max(enumerate(got), key=lambda g: (g[1][0], g[0]))[1][1] if got else "cover1.jpg"


def _next_cover(cc, rec):
    """The kept cover viewers have not seen yet: the second, then the third where one passed and fell out (loudcover.pick); "" = none, or YouTube's own test chose and nobody knows which stands there."""
    if not _cover_used(cc): return "cover2.jpg"
    if not cc.get("cover3") or cc.get("own_test") or (cc.get("swap") or {}).get("step") == "card" or (cc.get("swap") or {}).get("kept") == "YouTube's own test": return ""
    shown = any(isinstance(c, dict) and c.get("to") == "C" for c in cc.get("changes") or []) or any(x["change"].get("new_cover") == "cover3.jpg" for x in _steps(rec))
    return "" if shown else "cover3.jpg"


def _apply(fid, vid, title="", cover=""):
    """The one thing given is put on the public film. False = it was refused, or the film is not public, and nothing was changed."""
    from whatifs import publish as PUB
    try:
        if PUB.yt_status(vid) != "public": return False
        return bool(PUB.yt_set_title(vid, title)) if title else PUB.yt_thumbnail(vid, cover) is True
    except Exception as e:
        log(f"daytwo {fid}: its {'title' if title else 'cover'} was not changed ({scrub(e)[:120]})", "WARN", fid); return False


TITLE_MISSES = 3      # READ3: so often YouTube may not take a title for a passing fault of its own before the next one is tried in its place (its refusal of the words themselves: at once)


def _not_taken(vid, title):
    """Does YouTube itself say that this public film does not carry the title? What cannot be read says nothing: the title may have been taken before the answer was lost."""
    from whatifs import publish as PUB
    try: got = PUB.yt_read(vid) or {}
    except Exception: return False
    live = " ".join(str(got.get("title") or "").split()).lower(); return bool(live) and got.get("privacy") == "public" and live not in {title.lower(), " ".join(PUB.clean_meta(title, "", [])[0].split()).lower()}


def _in_two_parts(fid, vid):
    """Is the film a part of a story in two parts? Part 2 carries the title of part 1 with "Part 2" behind it, and its description sends the viewer to part 1: another title on either breaks the pair."""
    from whatifs import hourfilm as HF, longlearn as LL
    on = HF.goes_on(); return bool({str(fid), str(vid)} & {*on, *on.values(), *(str(d.get("goes_on")) for _r, d in LL.goes_on_rows())})


def _change(fid, vid, row_s, cc, rec, what, door, nums, days, now):
    """ONE change, the title or the cover: put on YouTube, then written down. (what was done, or None; the film's record)."""
    old_title = " ".join(str(row_s.get("title") or "").split()); ch = {"at": iso(now), "door": door, "what": what, "old_title": old_title, "new_title": old_title, "numbers": nums, "days": days}      # new_title on a cover change too: the code before this update reads it
    if what == "title":
        from whatifs import publish as PUB
        if _in_two_parts(fid, vid): log(f"daytwo {fid}: it is a part of a story in two parts, its title stays", "INFO", fid); return None, rec
        was = rec.get("doing") or {}; again = str(was.get("new_title") or "") if old_title.lower() in {str(was.get(k) or "").lower() for k in ("old_title", "new_title")} else ""      # K69 1: a job killed after YouTube took it: the same title, the first one stays the old one
        if again: old_title = str(was.get("old_title") or old_title); ch["old_title"] = old_title
        tried = {str(x["change"].get(k) or "").lower() for x in _steps(rec) for k in ("old_title", "new_title")} | {old_title.lower()} | {str(t).lower() for t in rec.get("refused") or ()}      # a title that was on the film, or that YouTube refused, is never its next one
        fresh = lambda t: t if t and t.lower() not in tried else ""; new = again or _second_title(row_s, cc, old_title, tried); src = str(was.get("src") or "second") if again else "second"
        if not new: new = fresh(str(rec.get("wrote") or "")); src = "writer"
        if not new and not ((t := parse_iso(rec.get("wrote_at"))) and (now - t).total_seconds() < WAKE_FILM_D * 86400.0):
            new = fresh(_write_title(_first_10s(row_s), old_title, fid, _cover_text(cc)))
            rec = dict(rec, wrote=new, wrote_at=iso(now)); _save(fid, rec, now)      # paid once: a refusal of today finds it tomorrow, and a poor answer is not bought again each day
        if not new: log(f"daytwo {fid}: no replacement title available, nothing changed", "WARN", fid); return None, rec
        rec = dict(rec, doing={"old_title": old_title, "new_title": new, "src": src}); _save(fid, rec, now)      # K69 1: on record before YouTube is asked
        PUB.TITLE_ANSWER["no"] = False
        if not _apply(fid, vid, title=new):
            log(f"daytwo {fid}: its new title was refused, everything stays as it was", "WARN", fid)
            missed = dict(rec.get("missed") or {}); missed[new] = int(missed.get(new) or 0) + (0 if PUB.TITLE_ANSWER["no"] else int(_not_taken(vid, new)))      # READ3: a passing fault of YouTube's burns no good title
            if PUB.TITLE_ANSWER["no"] or missed[new] >= TITLE_MISSES: rec = {k: v for k, v in rec.items() if k not in ("doing", "missed")}; rec["refused"] = [*(rec.get("refused") or ()), new]; _save(fid, rec, now)      # the next read tries the next title, not this one for ever
            elif missed[new]: rec = dict(rec, missed=missed); _save(fid, rec, now)
            return None, rec
        store().update("Specials", "id", fid, {"title": new}); ch.update(new_title=new, title_source=src)
    else:
        new = _next_cover(cc, rec); path = _cover_file(fid, new) if new else None
        if not path: log(f"daytwo {fid}: no unused cover left, nothing changed", "WARN", fid); return None, rec
        if not _apply(fid, vid, cover=path): log(f"daytwo {fid}: its next cover was refused, everything stays as it was", "WARN", fid); return None, rec
        ch.update(old_cover=_cover_now(cc, rec), new_cover=new)
    try:      # the daily rule of the two thumbnails (clickrules.after_posting) leaves this film alone from now on
        seen = {"shown": int(nums.get("impressions") or 0), "clicks": round(nums.get("ctr") or 0.0, 4)}
        CK.note(fid, now, swap={"step": "done", "kept": "day two"}, **({"changes": (cc.get("changes") or []) + [{"at": iso(now), "to": "C" if ch["new_cover"] == "cover3.jpg" else "B", "why": "day two", **seen}]} if what == "cover" else {}))
    except Exception as e: log(f"daytwo {fid}: the thumbnail rule was not told ({scrub(e)[:100]})", "WARN", fid)
    log(f"daytwo {fid}: door {door}, only its {what} was changed", "INFO", fid)
    return ch, {k: v for k, v in rec.items() if k not in ("wrote", "doing")}


def _settle_doing(fid, vid, rec, pub, now):
    """Job 124 (7): a title YouTube was asked for before a job died (rec "doing"). YouTube shows it = the Sheet gets it and the change is on record, settled (never judged, never put back);
    YouTube shows the old one in public = the old one stands; YouTube cannot say = asked again at the next read. Called only once the step itself no longer runs (a younger film: K69 1). (rec, settled)."""
    from whatifs import publish as PUB
    was = rec.get("doing") or {}; new, old = str(was.get("new_title") or "").strip(), str(was.get("old_title") or "").strip()
    rest = {k: v for k, v in rec.items() if k != "doing"}
    if not new: _save(fid, rest, now); return rest, True
    try: got = PUB.yt_read(vid) or {}
    except Exception: return rec, False
    live = " ".join(str(got.get("title") or "").split()).lower()
    if not live: return rec, False
    if live in {new.lower(), " ".join(PUB.clean_meta(new, "", [])[0].split()).lower()}:
        store().update("Specials", "id", fid, {"title": new})
        ch = {"at": iso(now), "door": "a", "what": "title", "old_title": old, "new_title": new, "title_source": str(was.get("src") or ""), "numbers": {}, "days": 0,
              "result": {"at": iso(now), "verdict": "settled", "why": "YouTube had taken it before its job died: it stays, never judged"}}
        rec = dict(rest, vid=vid, pub=iso(pub), **({"second": {"change": ch, "result": ch["result"]}} if rest.get("change") else {"change": ch, "read_at": rest.get("read_at") or iso(now), "result": ch["result"]}))
        log(f"daytwo {fid}: the title YouTube took before its job died is now on the Sheet", "INFO", fid)
    elif _not_taken(vid, new): rec = rest      # the old title stands
    else: return rec, False                    # YouTube cannot say: asked again at the next read
    _save(fid, rec, now); return rec, True


def _put_back(fid, vid, ch):
    """The one thing a change touched goes back to what it was (an older record changed both)."""
    what = ch.get("what") or "both"; path = _cover_file(fid, ch.get("old_cover") or "cover1.jpg") if what != "title" else ""
    if path is None or what != "title" and not _apply(fid, vid, cover=path): return False
    if what != "cover":
        if not _apply(fid, vid, title=ch["old_title"]): return False
        store().update("Specials", "id", fid, {"title": ch["old_title"]})
    return True


def _lesson_line(door, ch, verdict, metric, before_val, after_val, moments=("", "")):
    what, said = ("clicks", lambda v: f"{v * 100:.1f}%") if metric == "ctr" else ("showings a day", lambda v: f"{v:.0f}")      # JOB K21: words a writer can use, no file name
    did = {"better": "did better than", "worse": "did worse than"}.get(verdict, "did about the same as"); figures = f"({what} {said(before_val)} -> {said(after_val)})"
    if ch.get("what") == "cover":      # moments: what each of the two thumbnails shows
        new, old = (f" ({str(m)[:90]})" if m else "" for m in moments[::-1])
        return f"DAY-TWO: only the thumbnail was changed on '{ch['old_title']}': the new one{new} {did} the old one{old} {figures}."
    return (f"DAY-TWO: '{ch['new_title']}' {'as the only change' if ch.get('what') == 'title' else 'with a new thumbnail'} {did} '{ch['old_title']}' {figures}."
            + {"better": " Write titles like the first.", "worse": " Write titles like the second."}.get(verdict, ""))


def _moments(cc, ch=None):
    """What the old and the new cover of a change show."""
    if cc.get("cover3") and (ch or {}).get("new_cover") == "cover3.jpg":
        two = [c if isinstance(c, dict) else {} for c in cc.get("loud_covers") or []]; k = int(str(ch.get("old_cover") or "cover1.jpg")[5:6]) - 1
        return (str(two[k].get("moment") or "") if k < len(two) else "", str(cc["cover3"].get("moment") or ""))
    got = [str(c.get("moment") or "") if isinstance(c, dict) else "" for c in cc.get("loud_covers") or []]
    return tuple(got) if len(got) == 2 else ("", "")


def _evaluate(fid, row_s, rec, step, now):
    """One change held against the days before it: (the step with its result, verdict), or None while its days are not there. The worse one goes back."""
    ch = step.get("change") or {}
    if not ch or step.get("result"):
        return None
    at = parse_iso(ch.get("at"))
    if not at or (now - at).total_seconds() < EVAL_AFTER_H * 3600.0:
        return None
    vid = str(row_s.get("yt_id") or rec.get("vid") or "")
    pub = parse_iso(rec.get("pub")) or parse_iso(row_s.get("ts")) or at
    late = (now - at).total_seconds() >= EVAL_LAST_D * 86400.0
    after_imp, after_ctr, n_after = _after(vid, str(ch["at"])[:10])
    if not late and (n_after < EVAL_DAYS or (ch.get("door") == "b" and (after_imp or 0) < SHOWN_LEAST)):
        return None      # its days are not reported yet, or too few people saw it: read again tomorrow
    if after_imp is None or after_ctr is None:
        log(f"daytwo {fid}: missing post-change numbers at 48h, nothing changed", "WARN", fid)
        return None
    after_avp = _avg_view_pct(fid, vid, pub)
    door = ch.get("door") or "b"
    metric = "impressions" if door == "a" else "ctr"
    before_val = _n((ch.get("numbers") or {}).get(metric))
    after_val = after_imp if metric == "impressions" else after_ctr
    if metric == "impressions" and before_val is not None:      # a day against a day
        before_val, after_val = round(before_val / max(1, int(_n(ch.get("days")) or FIRST_DAYS + 1)), 1), round(after_val / max(1, n_after), 1)
    if before_val is None or after_val is None:
        log(f"daytwo {fid}: missing {metric} comparison numbers at 48h, nothing changed", "WARN", fid)
        return None
    if metric == "impressions":
        verdict = "better" if after_val >= max(1.0, before_val * LIFT) else "same"
    elif after_imp < SHOWN_LEAST:
        verdict = "same"
    elif before_val > 0 and after_val < before_val * WORSE_KEEP_SHARE:
        verdict = "same" if _runs(_life_row(fid, vid)) else "worse"
    elif after_val > before_val:
        verdict = "better"
    else:
        verdict = "same"
    reverted = False
    if verdict == "worse" and not step.get("reverted"):
        reverted = _put_back(fid, vid, ch); what = ch.get("what") or "title and cover"
        log(f"daytwo {fid}: " + (f"the old {what} is back ({metric} {before_val} -> {after_val})" if reverted else f"the old {what} could not be put back"), "INFO" if reverted else "WARN", fid)
        if not reverted and not late: return None      # K69 2: judged again tomorrow, so it is put back then; the worse one never stays for good on one refusal
    after_nums = {
        "impressions": round(after_imp, 1),
        "ctr": round(after_ctr, 5),
        "avg_view_pct": None if after_avp is None else round(after_avp, 2),
    }
    return dict(
        step,
        reverted=bool(step.get("reverted") or reverted),
        result={
            "at": iso(now),
            "verdict": verdict,
            "metric": metric,
            "before": before_val,
            "after": after_val,
            "numbers": after_nums,
            "reverted": reverted,
        },
        lesson=_lesson_line(door, ch, verdict, metric, before_val, after_val, _moments(CK.row(fid), ch)),
    ), verdict


def _steps(rec):
    """Every change of a film's record: the first, the second, the wakes."""
    return [x for x in (rec, rec.get("second"), *(rec.get("wakes") or ())) if isinstance(x, dict) and x.get("change")]


def _second_due(fid, vid, rec, cc, now, med_ctr):
    """(what, door, numbers, days) of the second step, or None: three days after the first change, judged, the film is still hardly shown or not clicked, and the other of the two has not been tried."""
    if rec.get("second"): return None
    ch = rec.get("change") or {}
    if ch:
        if not ch.get("what") or not rec.get("result"): return None      # an older record changed both at once
        first, since = ch["what"], (rec["result"].get("at") if rec.get("reverted") else ch.get("at"))
    else:      # the daily rule of the two thumbnails made the first step (clickrules.after_posting), and is through with it
        swaps = [c for c in cc.get("changes") or [] if isinstance(c, dict) and c.get("at")]
        if not swaps or (cc.get("swap") or {}).get("step") != "done": return None
        first, since = "cover", swaps[-1]["at"]
    t = parse_iso(since)
    if not t or (now - t).total_seconds() < SECOND_AFTER_H * 3600.0: return None
    imp, ctr, n = _after(vid, str(since)[:10])
    if imp is None or ctr is None or n < EVAL_DAYS: return None
    door = _door({"impressions": imp / n * (FIRST_DAYS + 1), "ctr": ctr}, None, med_ctr)      # showings fall by themselves: only the fixed floor counts here
    return None if door not in ("a", "b") else ("title" if first == "cover" else "cover", door, {"impressions": round(imp, 1), "ctr": round(ctr, 5)}, n)


def writer_lines(limit=MAX_LESSON_LINES):
    """Newest day-two title and cover lessons for longlearn.lines(). [] when off or empty."""
    if not on():
        return []
    try:
        items = [
            (str((x.get("result") or {}).get("at") or ""), str(x.get("lesson") or ""))
            for _fid, d in _rows() for x in _steps(d)
            if x.get("lesson")
        ]
        items.sort(key=lambda x: x[0], reverse=True)
        return [txt for _at, txt in items[:max(0, limit)]]
    except Exception as e:
        log(f"daytwo: lessons could not be read ({scrub(e)[:120]})", "WARN")
        return []


def _held(now):
    """YouTube may be reading the channel for the Partner Program: no film is changed and none is put back; it goes on by itself afterwards (ypp.in_review)."""
    from whatifs import ypp as YPP
    if not YPP.in_review(now): return False
    log("daytwo: a Partner Program application may be under review: no title and no cover is changed", "INFO"); return True


def hand_card(now):
    """2 Jan 2027: while no program changes a posted film, a film with two weak days (the same reading read() makes: hardly shown, or shown and not clicked) gets ONE card with a new title and a cover
    file for a person to put on in Studio. Nothing is written to YouTube. Returns the ids told."""
    from whatifs import notify as NT, postpage as PP
    told = []; films = LC._films(now) if S("HAND_LIST_ON", bool) else []
    for row_s, pub in films:
        fid, vid = str(row_s.get("id")), str(row_s.get("yt_id") or ""); age = (now - pub).total_seconds() / 3600.0; key = f"daytwo_hand|{fid}"
        if not fid or not vid or not WINDOW_MIN_H <= age <= WINDOW_MAX_H or any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): continue
        if age < FULL_BY_H and not _days_there(vid, pub.strftime("%Y-%m-%d")): continue
        nums = _numbers(row_s, pub)
        if nums["impressions"] != 0:
            if nums["impressions"] is None or nums["ctr"] is None and nums["impressions"] >= IMP_FLOOR: continue
            if _door(nums, *_prior_medians(films, pub)) not in ("a", "b"): continue
        if _climbing(_life_row(fid, vid)): continue
        cc = CK.row(fid); old = " ".join(str(row_s.get("title") or "").split())
        title = next((str(t) for t in [*(cc.get("more_titles") or []), *(PP.kept(fid).get("titles") or []), cc.get("title_b")] if t and str(t).lower() != old.lower()), "")
        cover = PP.download((PP.kept(fid).get("covers") or {}).get("B"))
        if not title and not cover: continue
        NT.send("ab_ready", f"'{old}' had two weak days. Optional, about one minute: https://studio.youtube.com/video/{vid}/edit" + (f"\nNew title: {title}" if title else "") + (f"\nNew cover file: {cover}" if cover else ""),
                [("Done", "OK")], episode=fid, dedupe_key=key)
        told.append(fid)
    return told


def read(now=None):
    """Judge the changes made, read each young long film once, on the first day its first full day is reported, and give a film that is still not shown or not clicked its second step. Never raises."""
    from whatifs import handback as HB
    if on() and HB.hands_off():
        try: hand_card(now or now_utc())
        except Exception as e: log(f"daytwo: the weak films' card by hand was not looked at ({scrub(e)[:120]})", "WARN")
    if not on() or HB.hands_off():      # QUIET1: no title and no cover is changed, so no step is taken or counted
        return []
    now = now or now_utc()
    done = []
    if _held(now): return []
    try:
        films = LC._films(now)
    except Exception as e:
        log(f"daytwo: long films could not be read ({scrub(e)[:120]})", "WARN")
        return []
    by_id = {str(r.get("id")): (r, t) for r, t in films}
    existing = dict(_rows())
    for fid, rec in list(existing.items()):
        if fid not in by_id: continue
        for key in ("", "second"):
            step = rec.get(key) if key else rec
            if not isinstance(step, dict) or not step.get("change") or step.get("result"): continue
            try:
                if ev := _evaluate(fid, by_id[fid][0], rec, step, now):
                    rec = existing[fid] = dict(rec, second=ev[0]) if key else ev[0]
                    _save(fid, rec, now); done.append((fid, ev[1]))
            except Exception as e:
                log(f"daytwo {fid}: 48h check failed ({scrub(e)[:120]})", "WARN", fid)
    judged = {fid for fid, _v in done}
    for row_s, pub in films:
        fid, vid = str(row_s.get("id")), str(row_s.get("yt_id") or "")
        if not fid or not vid or fid in judged:      # its row may have changed a moment ago: tomorrow
            continue
        rec = existing.get(fid) or {}
        age_h = (now - pub).total_seconds() / 3600.0
        try:
            if rec.get("doing") and age_h > (SECOND_LAST_D * 24.0 if rec.get("change") else WINDOW_MAX_H):      # job 124 (7): a title change a job left unfinished is settled once its step no longer runs, whatever the film's age
                rec, settled = _settle_doing(fid, vid, rec, pub, now)
                if settled: done.append((fid, "settled")); continue
            cc = CK.row(fid)
            if rec.get("change") or _cover_used(cc):
                if age_h > SECOND_LAST_D * 24.0: continue
                due = _second_due(fid, vid, rec, cc, now, _prior_medians(films, pub)[1])
                if not due or _climbing(_life_row(fid, vid)) or _cooling(fid, vid, cc, now)[0]: continue
                what, door, nums, days = due; ch, rec = _change(fid, vid, row_s, cc, rec, what, door, nums, days, now)
                if ch: _save(fid, {"vid": vid, "pub": iso(pub), **rec, "second": {"change": ch}}, now); done.append((fid, f"second {what}"))
                continue
            if rec.get("read_at"):
                continue
            if not WINDOW_MIN_H <= age_h <= WINDOW_MAX_H:
                continue
            if age_h < FULL_BY_H and not _days_there(vid, pub.strftime("%Y-%m-%d")):
                continue
            nums = _numbers(row_s, pub)
            nobody = nums["impressions"] == 0      # job 91 (4): shown to nobody; a missing row means that only by _shown_to_nobody (job 104 (4); 1 Jan 2027: a second, looser rule stood here and a film with 700 views lost its title to a gap in the report)
            if nobody:
                nums = dict(nums, impressions=0.0); door = "a"      # ... counts like "under 200": YouTube showed it to nobody, or reports no day of it after FULL_BY_H hours
            elif nums["impressions"] is None or nums["ctr"] is None and nums["impressions"] >= IMP_FLOOR:
                log(f"daytwo {fid}: missing numbers at {age_h:.1f}h, nothing changed", "WARN", fid)
                continue
            else:
                med_imp, med_ctr = _prior_medians(films, pub)
                door = _door(nums, med_imp, med_ctr)
            if door in ("c", "ok"):
                _save(fid, {"vid": vid, "pub": iso(pub), "read_at": iso(now), "door": door, "numbers": nums}, now)
                done.append((fid, door))
                continue
            if _climbing(_life_row(fid, vid)):
                log(f"daytwo {fid}: film is climbing (2x yesterday), not touched", "INFO", fid)
                continue
            cool, why = _cooling(fid, vid, cc, now)
            if cool:
                log(f"daytwo {fid}: skipped ({why})", "INFO", fid)
                continue
            ch, rec = _change(fid, vid, row_s, cc, rec, "title" if door == "a" else "cover", door, nums, FIRST_DAYS + 1, now)      # hardly shown = the title; shown and not clicked = the cover
            if not ch: continue
            _save(fid, dict(rec, vid=vid, pub=iso(pub), read_at=iso(now), door=door, numbers=nums, change=ch), now)
            done.append((fid, door))
        except Exception as e:
            log(f"daytwo {fid}: day-two check failed ({scrub(e)[:120]})", "WARN", fid)
    return done


# ------------------------------------------------------------------ the wake list (1 Jan 2027): an old film whose wish is wanted again
def wake_on():
    try: return on() and bool(S("WAKE_ON", bool))
    except Exception: return False


def _wanted(row_s, waves):
    """How much of a wave's wish this film's title and wish say, 0 to 1, the best of this week's waves."""
    from whatifs import storyshort as ST
    mine = ST.own(f"{row_s.get('title') or ''} {row_s.get('premise') or ''}")
    return max((len(w & mine) / len(w) for w in (ST.own(wish) for wish, _films in waves) if w), default=0.0)


def _views_week(vid, pub, now):
    """The film's views in the last WAKE_DAYS days YouTube has counted; None = it gives no answer."""
    from whatifs import brain as BR
    days = BR._short_days(vid, pub, now)
    if not days: return None
    last = int((now - pub).total_seconds() // 86400) - BR.LATENCY_DAYS
    return sum(_n(d.get("views")) or 0.0 for d in days if int(d["i"]) > last - WAKE_DAYS)


def _shown_on(vid, days):
    """(showings, clicks 0..1) of a film on these days."""
    got = [(_n(r.get("impressions")) or 0.0, _n(r.get("ctr")) or 0.0) for r in store().rows("Reach") if str(r.get("video_id") or "") == vid and str(r.get("date") or "")[:10] in days]
    imp = sum(i for i, _c in got); return imp, (sum(i * (c / 100.0 if c > 1 else c) for i, c in got) / imp if imp else 0.0)


def _judge_wake(fid, vid, rec, now):
    """The last wake after WAKE_DAYS days: shown to more people a day than before = it stays, else what was changed goes back. (record, verdict) or None."""
    wakes = list(rec.get("wakes") or []); step = wakes[-1]; ch = step["change"]; day = str(ch["at"])[:10]; age = (now - parse_iso(ch["at"])).total_seconds() / 86400.0
    days = _tab_days(day, WAKE_DAYS)
    if age < WAKE_DAYS or len(days) < WAKE_DAYS and age < WAKE_LAST_D or not days: return None
    after = round(_shown_on(vid, days)[0] / len(days), 1); before = round((_n((ch.get("numbers") or {}).get("impressions")) or 0.0) / max(1, int(ch.get("days") or WAKE_DAYS)), 1)
    rose = after > before
    if not rose and not _put_back(fid, vid, ch): log(f"wake {fid}: its old {ch['what']} could not be put back, tried again tomorrow", "WARN", fid); return None
    verdict = "better" if rose else "same" if after == before else "worse"
    wakes[-1] = dict(step, reverted=not rose, result={"at": iso(now), "verdict": verdict, "metric": "impressions", "before": before, "after": after, "reverted": not rose},
                     lesson=_lesson_line("a", ch, verdict, "impressions", before, after, _moments(CK.row(fid), ch)).replace("DAY-TWO:", "AN OLD FILM:", 1) if rose else "")      # a film that slept on teaches nobody
    log(f"wake {fid}: {before} -> {after} showings a day, its new {ch['what']} {'stays' if rose else 'went back'}", "INFO", fid)
    return dict(rec, wakes=wakes), verdict


def wake(now=None):
    """The wake list: a film older than WAKE_AGE_D days, under WAKE_VIEWS views in its last WAKE_DAYS days, whose wish is among this week's waves, gets ONE new thing: its title when it is hardly shown, else its
    unused cover. One film a week, a film once in WAKE_FILM_D days, judged after WAKE_DAYS days and put back when it was not shown more. The film itself never goes up a second time. Never raises."""
    if not wake_on(): return []
    now = now or now_utc(); done = []
    if _held(now): return []
    try:
        from whatifs import besidehit as BH
        films = LC._films(now); recs = dict(_rows()); ago = lambda x, d: (t := parse_iso((x.get("change") or {}).get("at"))) and (now - t).total_seconds() < d * 86400.0
        for row_s, _pub in films:
            fid, rec = str(row_s.get("id")), recs.get(str(row_s.get("id"))) or {}
            if not rec.get("wakes") or rec["wakes"][-1].get("result"): continue
            try:
                if got := _judge_wake(fid, str(row_s.get("yt_id") or ""), rec, now): recs[fid] = got[0]; _save(fid, got[0], now); done.append((fid, got[1]))
            except Exception as e: log(f"wake {fid}: it was not judged ({scrub(e)[:120]})", "WARN", fid)
        if any(ago(x, WAKE_GAP_D if x.get("result") else 2 * WAKE_LAST_D) for rec in recs.values() for x in rec.get("wakes") or ()): return done      # one at a time, and a film that left the channel unjudged does not close the list for ever
        days = _tab_days((now - dt.timedelta(days=WAKE_DAYS + 7)).strftime("%Y-%m-%d"))[-WAKE_DAYS:]; waves = BH.waves(now)
        if not waves or not days: return done
        old = [(w, r, t) for r, t in films if (now - t).total_seconds() > WAKE_AGE_D * 86400.0 and (w := _wanted(r, waves)) >= WAKE_ALIKE]
        for _w, row_s, pub in sorted(old, key=lambda x: (-x[0], x[2])):
            fid, vid = str(row_s.get("id")), str(row_s.get("yt_id") or ""); rec = recs.get(fid) or {}
            try:
                if any(not x.get("result") and ago(x, 2 * SECOND_LAST_D) for x in _steps(rec)) or any(ago(x, WAKE_FILM_D) for x in rec.get("wakes") or ()): continue
                views = _views_week(vid, pub, now)
                if views is None or views >= WAKE_VIEWS: continue
                cc = CK.row(fid)
                if _cooling(fid, vid, cc, now)[0]: continue
                imp, ctr = _shown_on(vid, days); door = "a" if imp / len(days) * (FIRST_DAYS + 1) < IMP_FLOOR or not _next_cover(cc, rec) else "b"
                ch, rec = _change(fid, vid, dict(row_s, title=_title_now(fid, row_s)), cc, rec, "title" if door == "a" else "cover", door, {"impressions": round(imp, 1), "ctr": round(ctr, 5)}, len(days), now)
                if ch: _save(fid, {"vid": vid, "pub": iso(pub), **rec, "wakes": [*(rec.get("wakes") or []), {"change": ch}]}, now); done.append((fid, f"wake {ch['what']}")); break
            except Exception as e: log(f"wake {fid}: it was not touched ({scrub(e)[:120]})", "WARN", fid)
    except Exception as e: log(f"the wake list was not read ({scrub(e)[:120]})", "WARN")
    return done


def _title_now(fid, row_s):
    """The film's title as it stands now: a wake put back a moment ago changed it."""
    return next((r.get("title") for r in store().rows("Specials") if str(r.get("id")) == fid), None) or row_s.get("title")

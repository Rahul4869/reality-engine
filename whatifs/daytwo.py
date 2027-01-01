"""Day-two title and cover rescue for drawn long films. See docs/CURRENT/SYSTEM.md."""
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


def _any_row(yt):
    """Job 91 (4): does YouTube report any day of this film at all (tab Reach)?"""
    return any(str(r.get("video_id") or "") == yt for r in store().rows("Reach"))


def _others_there(yt, pub):
    """Job 104 (4): does the Reach reader hold rows of OTHER films for this film's own first days (day 0 to FIRST_DAYS)? Only then is its missing row a sign that nobody saw it."""
    for r in store().rows("Reach"):
        if str(r.get("video_id") or "") in ("", yt): continue
        try: off = (dt.date.fromisoformat(str(r.get("date") or "")[:10]) - pub.date()).days
        except ValueError: continue
        if 0 <= off <= FIRST_DAYS: return True
    return False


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


def _numbers(row_s, pub):
    fid, yt = str(row_s.get("id")), str(row_s.get("yt_id") or "")
    imp, ctr = _reach_pair(yt, pub, 0, FIRST_DAYS)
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
    if imp is None or ctr is None:
        return None
    if imp < IMP_FLOOR or (med_imp is not None and med_imp > 0 and imp < IMP_MEDIAN_SHARE * med_imp):
        return "a"
    if ctr < CTR_FLOOR or (med_ctr is not None and med_ctr > 0 and ctr < CTR_MEDIAN_SHARE * med_ctr):
        return "b"
    ret_mark = LC._marks().get("ret30", 55.0)
    if ret30 is not None and ret30 < ret_mark:
        return "c"
    return "ok"


def _climbing(life):
    try:
        days = json.loads(life.get("days") or "[]") if life else []
    except (TypeError, ValueError):
        days = []
    pairs = sorted(
        (int(_n(d[0])), _n(d[1]))
        for d in (days if isinstance(days, list) else [])
        if isinstance(d, list) and len(d) > 1 and _n(d[0]) is not None and _n(d[1]) is not None
    )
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
    return not CKR.on() or not CKR.title_faults(t, words, taken=[r.get("title") for r in store().rows("Specials")])


def _second_title(row_s, cc, old_title):
    for cand in (cc.get("title_b"), cc.get("alt_title"), row_s.get("title_b")):
        t = " ".join(_ascii(cand).split())
        if t and t.lower() != old_title.lower() and _lawful(whole_words(t, 60), _cover_text(cc)):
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


def _cover_paths(fid, cc, need_b=True):
    if need_b and (cc.get("swap") or {}).get("step") in ("B", "done"):
        return None, None
    try:
        wd = CK._covers(fid)
    except Exception as e:
        log(f"daytwo {fid}: covers could not be fetched ({scrub(e)[:120]})", "WARN", fid)
        return None, None
    c1, c2 = os.path.join(wd, "cover1.jpg"), os.path.join(wd, "cover2.jpg")
    return (c1 if os.path.isfile(c1) else None), (c2 if os.path.isfile(c2) else None)


def _apply_pair(fid, vid, new_title, cover_path, old_title):
    from whatifs import publish as PUB
    try:
        if PUB.yt_status(vid) != "public":
            return False
        if not PUB.yt_set_title(vid, new_title):
            return False
        if not PUB.yt_thumbnail(vid, cover_path):
            try:
                PUB.yt_set_title(vid, old_title)
            except Exception:
                pass
            return False
        return True
    except Exception as e:
        log(f"daytwo {fid}: title/cover swap failed ({scrub(e)[:120]})", "WARN", fid)
        return False


def _lesson_line(door, ch, verdict, metric, before_val, after_val):
    what, said = ("clicks", lambda v: f"{v * 100:.1f}%") if metric == "ctr" else ("showings a day", lambda v: f"{v:.0f}")      # JOB K21: words a writer can use, no file name
    did = {"better": "did better than", "worse": "did worse than"}.get(verdict, "did about the same as")
    return (f"DAY-TWO: '{ch['new_title']}' with a new thumbnail {did} '{ch['old_title']}' ({what} {said(before_val)} -> {said(after_val)})."
            + {"better": " Write titles like the first.", "worse": " Write titles like the second."}.get(verdict, ""))


def _evaluate(fid, row_s, rec, now):
    ch = rec.get("change") or {}
    if not ch or rec.get("result"):
        return None
    at = parse_iso(ch.get("at"))
    if not at or (now - at).total_seconds() < EVAL_AFTER_H * 3600.0:
        return None
    vid = str(row_s.get("yt_id") or rec.get("vid") or "")
    pub = parse_iso(rec.get("pub")) or parse_iso(row_s.get("ts")) or at
    late = (now - at).total_seconds() >= EVAL_LAST_D * 86400.0; n_after = _days_there(vid, str(ch["at"])[:10])
    after_imp, after_ctr = _reach_after(vid, str(ch["at"])[:10])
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
        before_val, after_val = round(before_val / (FIRST_DAYS + 1), 1), round(after_val / max(1, n_after), 1)
    if before_val is None or after_val is None:
        log(f"daytwo {fid}: missing {metric} comparison numbers at 48h, nothing changed", "WARN", fid)
        return None
    if metric == "impressions":
        verdict = "better" if after_val >= max(1.0, before_val * LIFT) else "same"
    elif after_imp < SHOWN_LEAST:
        verdict = "same"
    elif before_val > 0 and after_val < before_val * WORSE_KEEP_SHARE:
        verdict = "worse"
    elif after_val > before_val:
        verdict = "better"
    else:
        verdict = "same"
    reverted = False
    if verdict == "worse" and not rec.get("reverted"):
        c1, _c2 = _cover_paths(fid, {}, need_b=False)
        if c1 and _apply_pair(fid, vid, ch["old_title"], c1, ch["new_title"]):
            store().update("Specials", "id", fid, {"title": ch["old_title"]})
            reverted = True
            log(f"daytwo {fid}: reverted to old title and cover ({metric} {before_val} -> {after_val})", "INFO", fid)
        else:
            log(f"daytwo {fid}: could not revert to old title and cover", "WARN", fid)
    after_nums = {
        "impressions": round(after_imp, 1),
        "ctr": round(after_ctr, 5),
        "avg_view_pct": None if after_avp is None else round(after_avp, 2),
    }
    lesson = _lesson_line(door, ch, verdict, metric, before_val, after_val)
    rec = dict(
        rec,
        reverted=bool(rec.get("reverted") or reverted),
        result={
            "at": iso(now),
            "verdict": verdict,
            "metric": metric,
            "before": before_val,
            "after": after_val,
            "numbers": after_nums,
            "reverted": reverted,
        },
        lesson=lesson,
    )
    _save(fid, rec, now)
    return fid, verdict


def writer_lines(limit=MAX_LESSON_LINES):
    """Newest day-two title and cover lessons for longlearn.lines(). [] when off or empty."""
    if not on():
        return []
    try:
        items = [
            (str((d.get("result") or {}).get("at") or ""), str(d.get("lesson") or ""))
            for _fid, d in _rows()
            if d.get("lesson")
        ]
        items.sort(key=lambda x: x[0], reverse=True)
        return [txt for _at, txt in items[:max(0, limit)]]
    except Exception as e:
        log(f"daytwo: lessons could not be read ({scrub(e)[:120]})", "WARN")
        return []


def read(now=None):
    """Judge the changes made and read each young long film once, on the first day its first full day is reported. Never raises."""
    if not on():
        return []
    now = now or now_utc()
    done = []
    try:
        films = LC._films(now)
    except Exception as e:
        log(f"daytwo: long films could not be read ({scrub(e)[:120]})", "WARN")
        return []
    by_id = {str(r.get("id")): (r, t) for r, t in films}
    existing = dict(_rows())
    for fid, rec in existing.items():
        if rec.get("change") and not rec.get("result") and fid in by_id:
            try:
                ev = _evaluate(fid, by_id[fid][0], rec, now)
                if ev:
                    done.append(ev)
            except Exception as e:
                log(f"daytwo {fid}: 48h check failed ({scrub(e)[:120]})", "WARN", fid)
    for row_s, pub in films:
        fid, vid = str(row_s.get("id")), str(row_s.get("yt_id") or "")
        if not fid or not vid:
            continue
        rec = existing.get(fid) or {}
        if rec.get("read_at") or rec.get("change"):
            continue
        age_h = (now - pub).total_seconds() / 3600.0
        if not WINDOW_MIN_H <= age_h <= WINDOW_MAX_H:
            continue
        if age_h < FULL_BY_H and not _days_there(vid, pub.strftime("%Y-%m-%d")):
            continue
        try:
            nums = _numbers(row_s, pub)
            nobody = nums["impressions"] == 0 or (nums["impressions"] is None and age_h >= FULL_BY_H and not _any_row(vid) and _others_there(vid, pub))      # job 91 (4): shown to nobody; job 104 (4): only while the reader holds other films' rows of those days
            if nobody:
                nums = dict(nums, impressions=0.0); door = "a"      # ... counts like "under 200": YouTube showed it to nobody, or reports no day of it after FULL_BY_H hours
            elif nums["impressions"] is None or nums["ctr"] is None:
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
            cc = CK.row(fid)
            cool, why = _cooling(fid, vid, cc, now)
            if cool:
                log(f"daytwo {fid}: skipped ({why})", "INFO", fid)
                continue
            old_title = " ".join(str(row_s.get("title") or "").split())
            _c1, c2 = _cover_paths(fid, cc, need_b=True)
            if not c2:
                log(f"daytwo {fid}: no unused second cover left, nothing changed", "WARN", fid)
                continue
            new_title = _second_title(row_s, cc, old_title)
            title_src = "second"
            if not new_title:
                new_title = _write_title(_first_10s(row_s), old_title, fid, _cover_text(cc))
                title_src = "writer"
            if not new_title:
                log(f"daytwo {fid}: no replacement title available, nothing changed", "WARN", fid)
                continue
            if not _apply_pair(fid, vid, new_title, c2, old_title):
                log(f"daytwo {fid}: title and cover could not be swapped together", "WARN", fid)
                continue
            store().update("Specials", "id", fid, {"title": new_title})
            try:      # the daily rule of the two thumbnails (clickrules.after_posting) leaves this film alone from now on
                CK.note(fid, now, swap={"step": "done", "kept": "day two"}, changes=(cc.get("changes") or []) + [{"at": iso(now), "to": "B", "why": "day two"}])
            except Exception as e:
                log(f"daytwo {fid}: the thumbnail rule was not told ({scrub(e)[:100]})", "WARN", fid)
            change = {
                "at": iso(now),
                "door": door,
                "old_title": old_title,
                "old_cover": "cover1.jpg",
                "new_title": new_title,
                "new_cover": "cover2.jpg",
                "title_source": title_src,
                "numbers": nums,
            }
            _save(fid, {"vid": vid, "pub": iso(pub), "read_at": iso(now), "door": door, "numbers": nums, "change": change}, now)
            log(f"daytwo {fid}: door {door} swapped title+cover ({title_src})", "INFO", fid)
            done.append((fid, door))
        except Exception as e:
            log(f"daytwo {fid}: day-two check failed ({scrub(e)[:120]})", "WARN", fid)
    return done

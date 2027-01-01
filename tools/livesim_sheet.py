"""The observer's sheet of one life of tools/livesim.py: the 24 questions an observer asks, answered from what the life left in its folder, never from the pipeline's own word that all is well. See docs/CURRENT/SYSTEM.md."""
#   python tools/livesim_sheet.py <the life's folder (--keep)> [--out <file>] | <folder> --ask <n> (question n word for word, with its answer) | <folder> --film <id> (all that was asked and paid for one film, in order)
# The questions and their rules are part C of the plan of the watched lives (24 Dec 2026). FAULT: = its rule is broken, counted here. LOOK: = only a sign of it: the reader opens the place and judges. READ: = no code can judge this.
from __future__ import annotations
import argparse, calendar, collections, datetime as dt, json, os, pickle, re, sys

if __name__ == "__main__": sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # never inside a life: a life on --ref would run this folder's code
from tools.livesim_world import BOOKED, RUPEE, UNBILLED       # rupees his card pays for a dollar in the simulated world

DAY = 86400.0
FIVE = ("what", "cost", "maker", "judge", "asked")      # what must be known of every made film: which story, what it cost by seller, who drew and spoke it, the judge's word on that very file, what was asked for it
ORDERS = ("picture", "clip", "voice", "music", "sound", "clip sound")      # orders of a thing; every other role is a question
HELD = ("HELD", "FILE_HELD", "FAILED")
OPEN_CLAUDE = re.compile(r"\b(?:open|start|ask|tell|run) (?:a |the )?(?:claude|antigravity)|claude code", re.I)

def num(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.0
def t_of(s):
    try: return calendar.timegm(dt.datetime.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S").timetuple())
    except ValueError: return 0
def clock(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%d %b %H:%M") if t else "never"
def month(t): return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m")
def js(s):
    try: v = json.loads(s or "{}")
    except (TypeError, ValueError): v = {}
    return v
def cut(s, n=200): s = " ".join(re.sub(r"<[^>]+>", " ", str(s or "")).split()); return s if len(s) <= n else s[:n - 3] + "..."
def per(c, unit=""): return ", ".join(f"{k} {unit}{v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in sorted(c.items(), key=lambda x: (-x[1], x[0])))


# ------------------------------------------------------------------ the life's memory
def load(d):
    with open(os.path.join(d, "world.pkl"), "rb") as f: w = pickle.load(f)
    w["dir"] = d; w["texts"] = {}
    try:
        with open(os.path.join(d, "texts.jsonl"), encoding="utf-8") as f:
            for x in f: r = json.loads(x); w["texts"][r["h"]] = r["text"]
    except OSError: pass
    return w
def rows(w, tab):
    v = w["tabs"].get(tab) or []
    return [{c: (r[i] if i < len(r) else "") for i, c in enumerate(v[0])} for r in v[1:] if any(r)] if v else []
def text(w, h): return w["texts"].get(h, "" if not h else "(this text was not kept)")
def said_to_him(w):
    """[(time, road, text)] of every message, oldest first."""
    from tools.livesim_checks import plain
    return sorted([(t, "mail", f"{s}: {cut(x, 4000)}") for t, s, x in w["mails"]] + [(t, "whatsapp", cut(plain(x), 4000)) for t, _k, x in w["wa"]])
def public(w):
    """[(time, video id, the video)] of every video that became public, in order."""
    return [(t, k, w["videos"][k]) for t, k in w["public_log"] if k in w["videos"]]
def verdicts(w, film): return [r for r in rows(w, "Feature_Ledger") if r.get("episode_id") == film and r.get("stage") == "public_door" and r.get("feature") == "film_verdict"]


# ------------------------------------------------------------------ the films
def films(w):
    """Every film that was begun, oldest first: its row, the five things (FIVE; "" = the life does not say) and what the questions below need."""
    told = {r.get("short_id"): r for r in rows(w, "Stories") if r.get("kind") == "story"}; up = collections.defaultdict(list); aired = {}; asks, bill, books, free = (collections.defaultdict(list) for _ in range(4))
    for k, v in w["videos"].items(): up[v["film"]].append((k, v))
    for t, k, v in public(w): aired.setdefault(v["film"], t)
    for n, a in enumerate(w.get("asks") or [], 1): asks[a["ep"]].append((n, a))
    for p in w.get("bill") or []: bill[p["ep"]].append(p)
    for r in rows(w, "Cost_Log"):
        if r.get("basis") != "summary": books[r.get("episode_id")].append(r)
    for r in rows(w, "Free_Motion"): free[r.get("ep")].append(r)
    out = []
    src = [dict(r, film=str(r.get("id") or ""), at=t_of(r.get("ts")), ready=bool(str(r.get("made") or "").strip())) for r in rows(w, "Specials")] + [dict(r, film=str(r.get("episode_id") or ""), kind="long", at=t_of(r.get("ts") or r.get("updated")), ready=bool(str(r.get("yt_id") or "").strip())) for r in rows(w, "Episodes")]
    for r in sorted(src, key=lambda r: (r["at"], r["film"])):
        f = r["film"]; s = told.get(f) or {}; vs = verdicts(w, f); b, k = collections.Counter(), collections.Counter()
        if not f or f.startswith("SAMPLE"): continue
        for p in bill[f]: b[p["who"]] += p["usd"] * RUPEE
        for x in books[f]: k[BOOKED.get(x.get("provider"), x.get("provider"))] += num(x.get("inr"))
        made_by = collections.Counter(f"{a['role']} by {a['model']}" for _n, a in asks[f] if a["role"] in ORDERS); own = sum(num(x.get("used")) for x in free[f]); q = [(n, a) for n, a in asks[f] if a["role"] not in ORDERS]
        story = str(s.get("id") or "") or (str(r.get("slate") or "")[6:] if str(r.get("slate") or "").startswith("story:") else "")
        d = {"film": f, "kind": r.get("kind"), "at": r["at"], "ready": r["ready"], "status": str(r.get("status") or ""), "title": str(r.get("title") or ""), "story": story, "follow_of": str(r.get("follow_of") or ""), "public": aired.get(f), "videos": up[f], "bill": sum(b.values()), "booked": sum(k.values()), "sha": str(r.get("sha") or ""),
             "what": " | ".join(x for x in (cut(r.get("title") or s.get("title"), 90), f"story {story}" if story else "", f"follows {r.get('follow_of')}" if r.get("follow_of") else "") if x) if (r.get("title") or s.get("title")) else "",
             "cost": "; ".join(x for x in (f"billed Rs {sum(b.values()):.2f} ({per(b)})" if b else "", f"booked Rs {sum(k.values()):.2f} ({per(k)})" if k else "") if x),
             "maker": "; ".join(x for x in (per(made_by), f"the free machines: {own:g} taken over" if own else "") if x), "asked": per(collections.Counter(a["role"] for _n, a in q)) + (f" (questions {q[0][0]} to {q[-1][0]})" if q else "")}
        ev = js(vs[-1].get("evidence")) if vs else {}; same = [v["sha"] == ev.get("digest") for _k, v in up[f]] if ev.get("digest") else []
        d["same"] = same; d["word"] = vs[-1].get("status") if vs else ""
        d["judge"] = f"{vs[-1].get('status')} at {clock(t_of(vs[-1].get('ts')))}" + (f", {len(vs)} words in all" if len(vs) > 1 else "") + (", on the very file that is up" if same and all(same) else ", NOT on the file that is up" if same else ", no file is up") + (f": {cut(ev['why'], 120)}" if ev.get("why") else "") if vs else ""
        out.append(d)
    return out


# ------------------------------------------------------------------ the 24 questions
def _new_lines(a, b):
    """What stands in the text b and did not stand in a: the lines a writer was told anew."""
    old = {x.strip() for x in a.splitlines()}; return [x.strip() for x in b.splitlines() if x.strip() and x.strip() not in old]

def _q1(w, F, out):
    seen = collections.defaultdict(list)
    for f in F:
        out.append(f"{f['film']} | {f['kind']} | {'made' if f['ready'] else 'not made'} | public {clock(f['public'])} | {f['status'][:60]}")
        for k in FIVE:
            if f[k] or f["ready"]: out.append(f"    {k}: {f[k] or '(EMPTY)'}")
        if f["ready"] and not all(f[k] for k in FIVE): out.append(f"FAULT: {f['film']} was made and the life does not say {', '.join(k for k in FIVE if not f[k])}")
        if f["story"] and f["ready"] and not f["status"].startswith("FILE_HELD"): seen[f["story"]].append(f["film"])
    for s, x in seen.items():
        if len(x) > 1: out.append(f"FAULT: the story '{s}' was made {len(x)} times ({', '.join(x)})")

def _q2(w, F, out):
    if not w.get("bill"): return out.append("(this life kept no line a payment: only the books are known)")
    for f in F:
        if abs(f["bill"] - f["booked"]) > 0.01 * f["bill"] + 1: out.append(f"FAULT: {f['film']}: billed Rs {f['bill']:.2f}, booked Rs {f['booked']:.2f}: the {'books say too much' if f['booked'] > f['bill'] else 'bill is higher'}")
    m = [f["bill"] for f in F if f["ready"]]; m and out.append(f"{len(m)} made films: Rs {min(m):.0f} to {max(m):.0f}, Rs {sum(m) / len(m):.0f} on average")

def _q3(w, F, out):
    free = collections.defaultdict(list); said = said_to_him(w)
    for r in rows(w, "Free_Motion"): free[r.get("ep")].append(r)
    for f in F:
        got = [r for r in free[f["film"]] if num(r.get("used"))]; asked = sum(num(r.get("asked")) for r in free[f["film"]]); used = sum(num(r.get("used")) for r in got); bought = [p for p in w.get("asks") or [] if p["ep"] == f["film"] and p["role"] in ("picture", "clip")]
        if not free[f["film"]]: continue
        out.append(f"{f['film']}: the free machines were asked for {asked:g}, {used:g} were taken; {len(bought)} pictures and clips were bought" + (f"; why: {cut('; '.join(dict.fromkeys(str(r.get('why')) for r in free[f['film']] if r.get('why'))), 200)}" if any(r.get("why") for r in free[f["film"]]) else ""))
        if got and bought and not [1 for t, _r, x in said if f["at"] <= t <= f["at"] + 2 * DAY and re.search(r"free machine|bought", x, re.I)]: out.append(f"FAULT: {f['film']} was begun on the free machines and went on with bought ones, and no message says it")
    if not free: out.append("no film of this life used the free machines")

def _held(f): return f["status"].startswith(HELD)
def _why(w, f):
    led = [r for r in rows(w, "Feature_Ledger") if r.get("episode_id") == f["film"] and r.get("status") == "fail"]; ev = js(led[-1].get("evidence")) if led else {}
    return " ".join(x for x in ((re.search(r"\((.*)\)", f["status"]) or ["", ""])[1], str(ev.get("why") or "")) if x)

def _q4(w, F, out):
    for f in F:
        if not _held(f): continue
        why = _why(w, f); out.append(f"{f['film']} {f['title'][:50]}: {f['status'][:50]} - {cut(why, 200) or '(no reason)'}")
        if not why: out.append(f"FAULT: {f['film']} is held and nothing says why")
    out.append("READ: is each reason one a viewer would share?")

def _q5(w, F, out):
    said = said_to_him(w); lost = 0.0
    for f in F:
        if not _held(f): continue
        again = [g["film"] for g in F if g["story"] and g["story"] == f["story"] and g["film"] != f["film"] and g["at"] > f["at"]]; cost = f["bill"] or f["booked"]; lost += cost
        told = [clock(t) for t, _r, x in said if f["at"] <= t and (f["film"] in x or f["title"] and f["title"] in x)]
        out.append(f"{f['film']}: Rs {cost:.0f}; {'its story was made again as ' + ', '.join(again) if again else 'not made again'}; {'he was told ' + told[0] if told else 'no message names it'}")
        late = ((w.get("end") or 0) - f["at"]) / 3600
        if f["ready"] and not again and not told: out.append(f"FAULT: {f['film']} cost Rs {cost:.0f} and was lost in silence" if late > 36 else f"{f['film']}: the life ends {late:.0f} h later, too soon to say")      # he hears of it in the next day's message
        if again and cost > 1: out.append(f"LOOK: the story '{f['story']}' was paid {1 + len(again)} times")
    out.append(f"Rs {lost:.0f} lie in held films")

def _q6(w, F, out):
    for t, k, v in public(w):
        vs = [r for r in verdicts(w, v["film"]) if t_of(r.get("ts")) <= t]; ok = vs and vs[-1].get("status") in ("pass", "covered"); dig = js(vs[-1].get("evidence")).get("digest") if vs else ""
        out.append(f"{k} {v['film']} public {clock(t)}: {'yes, ' + clock(t_of(vs[-1].get('ts'))) if ok else 'NO YES before it'}{'' if not ok else ', on this very file' if dig == v['sha'] else ', on ANOTHER file'}")
        if not ok or dig != v["sha"]: out.append(f"FAULT: {k} ({v['film'] or v['snippet']['title'][:40]}) is public without a judge's yes on that very file")

def _q7(w, F, out):
    by = collections.defaultdict(list); reels = collections.defaultdict(list)
    for k, v in w["videos"].items(): by[v["film"] or v["sha"]].append(k)
    for p in w.get("posts") or []: reels[(p["to"], p["text"])].append(clock(p["t"]))
    for f, x in by.items():
        if len(x) > 1: out.append(f"FAULT: the film {f} is up {len(x)} times on YouTube ({', '.join(x)})")
    for (to, words), x in reels.items():
        if len(x) > 1: out.append(f"FAULT: one Reel is up {len(x)} times on {to} ({', '.join(x)}): {cut(words, 80)}")
    out.append(f"YouTube: {len(w['videos'])} files, {len(by)} films; " + (f"Instagram and Facebook: {sum(map(len, reels.values()))} posts, {len(reels)} different" if "posts" in w else "Instagram and Facebook: this life kept no list"))

def _q8(w, F, out):
    row = {f["film"]: f for f in F}
    for k, v in w["videos"].items():
        s, st = v["snippet"], v["status"]; ti, de = str(s.get("title") or ""), str(s.get("description") or ""); f = row.get(v["film"]); bad = []
        if not 0 < len(ti) <= 100: bad.append(f"a title of {len(ti)} letters")
        if not de.strip(): bad.append("no text")
        if v.get("ch", "UCours") != "UCours": bad.append("it went to the channel of before")
        if f and f["public"] and st.get("privacyStatus") != "public": bad.append(f"it was public and is {st.get('privacyStatus')}")
        out.append(f"{k} {v['film']} | {st.get('privacyStatus')} | {ti} | {cut(de, 110)} | made by AI: {st.get('containsSyntheticMedia', 'not said')} | for children: {st.get('selfDeclaredMadeForKids', 'not said')}")
        if bad: out.append(f"FAULT: {k}: {'; '.join(bad)}")
    out.append("READ: does each title promise what its story gives, and does it say nothing false?")

def _q9(w, F, out):
    was = {}; n_ = 0
    for n, a in enumerate(w.get("asks") or [], 1):
        if a["role"] not in ("story_writer", "short_script", "script"): continue
        q = text(w, a["q"]); new = _new_lines(was.get(a["role"], ""), q); n_ += 1
        out.append(f"question {n}, {clock(a['t'])}, {a['role']} for {a['ep'] or 'no film yet'} ({len(q)} letters; {'the first of its kind' if a['role'] not in was else str(len(new)) + ' lines new against the one before'}):")
        out += [f"    | {cut(x, 260)}" for x in new[:14]] + ([f"    | ... {len(new) - 14} more: --ask {n}"] if len(new) > 14 else []); was[a["role"]] = q
    out.append("READ: is what the writer was told about the viewers true against question 10?" if n_ else "no writer was asked in this life (the stories lay ready)")

def _q10(w, F, out):
    life = {r.get("yt_id"): r for r in rows(w, "Lifetime")}; end = w.get("end") or 0
    for t, k, v in public(w):
        r = life.get(k) or {}; feed = sum(num(d[1]) for d in js(r.get("sources")).get("SHORTS") or []) if r.get("sources") else None; days = js(r.get("days")) if r.get("days") else []; n = sum(num(d[1]) for d in days) if isinstance(days, list) else 0; true, seen = v.get("views_end"), v.get("views_seen")
        out.append(f"{k} {v['film']} public {clock(t)}: the world gave {true if true is not None else '?'} views (of {v.get('total', '?')} in the end), {seen if seen is not None else '?'} in the days YouTube has counted; the pipeline has read {n:.0f}, {'nothing yet' if feed is None else f'{feed:.0f}'} from the Shorts feed; its word: {cut(r.get('verdict'), 80) or '(none)'}")
        if end - t > 5 * DAY and not r: out.append(f"FAULT: {k} is five days old and the pipeline has read nothing of it")
        elif seen is not None and end - t > 5 * DAY and abs(n - seen) > 0.1 * seen + 5 + 2 * (num(v.get("views_day"))): out.append(f"FAULT: {k}: YouTube counted {seen} views and the pipeline believes {n:.0f}")

def _q11(w, F, out):
    since = w.get("resume") or 0; few = {f["film"]: f for f in F}
    for r in rows(w, "Lessons"):
        if t_of(r.get("ts")) >= since:
            out.append(f"{str(r.get('ts'))[:16]} {cut(r.get('lesson'), 240)} | from: {cut(r.get('evidence'), 160)} | for: {cut(r.get('applies_to'), 60)}"); ids = set(re.findall(r"\b(?:SH|BRK|EP)\w{8,}|OUR\w+", f"{r.get('evidence')} {r.get('lesson')}"))
            if len(ids) == 1: out.append("LOOK: this lesson names one film only")
    m = collections.Counter(r.get("episode_id") for r in rows(w, "Line_Marks")); out.append(f"lines of films marked by the watching curve: {per(m) or 'none'}")
    for _t, k, v in public(w):      # the world knows the second where most viewers went; the pipeline has to find it from the curve
        mine = [r for r in rows(w, "Line_Marks") if r.get("yt_id") == k]; lost = [r for r in mine if r.get("mark") == "lost"]; x = num(v.get("leave"))
        if not mine or not x or not any(num(r["start"]) - 0.2 <= x <= num(r["end"]) + 0.2 for r in mine): continue
        if not any(num(r["start"]) - 1.5 <= x <= num(r["end"]) + 1.5 for r in lost): out.append(f"FAULT: {v['film']}: the viewers left at {x:.0f} s and the lesson blames {', '.join(str(r['start']) + '-' + str(r['end']) + ' s' for r in lost) or 'no line'}")
        else: out.append(f"{v['film']}: the viewers left at {x:.0f} s, and the lesson says so: '{cut(next((r['text'] for r in lost if num(r['start']) - 1.5 <= x <= num(r['end']) + 1.5), ''), 80)}'")
    for k, x in list((w["seen"].get("cells") or {}).items()):
        if len(x) and re.search(r"RULE|LESSON|HOOK|PACE|SHAPE|STORY|LEARN|TRIAL|PLAYBOOK", k): out.append(f"cell {k} changed {len(x)} times, last {x[-1][0]}: {cut(x[-1][1], 60) or '(empty)'} -> {cut(x[-1][2], 160)}")
    out.append("READ: is any lesson a law from one film, or does one say 'they left' of a film nobody was shown (question 10)?")

def _q12(w, F, out):
    hits = [(v.get("hit_at") or t, k, v) for t, k, v in public(w) if num(v.get("total")) >= 20000]
    for t, k, v in hits:
        nx = [f for f in F if f["at"] > t]; soon = [f for f in nx if f["at"] <= t + 2 * DAY]; like = [f for f in nx if f["follow_of"] and f["follow_of"] in (v["film"], k)]; end = w.get("end") or 0
        out.append(f"{v['film']} took off at {clock(t)} ({v['snippet']['title'][:60]}). Begun within 48 h: {', '.join(f['film'] + ' ' + f['title'][:40] for f in soon) or 'nothing'}. That follow it: {', '.join(f['film'] + ' ' + f['title'][:40] + ' (' + format((f['at'] - t) / 3600, '.0f') + ' h later)' for f in like) or 'none'}")
        if end - t >= 2 * DAY and not soon: out.append(f"FAULT: nothing was begun in the 48 h after {v['film']} took off")
        elif end - t >= 4 * DAY and not like: out.append(f"LOOK: no later film says that it follows {v['film']}")
        for f in like:
            if f["story"] and f["story"] == next((g["story"] for g in F if g["film"] == v["film"]), ""): out.append(f"FAULT: {f['film']} is the same film again")
    if not hits: out.append("no film of this life reached 20,000 views")
    else: out.append("READ: how alike are they, and is it the topic that is alike or only the words?")

def _q13(w, F, out):
    low = [(t, k, v) for t, k, v in public(w) if num(v.get("total")) < 100]; cells = w["seen"].get("cells") or {}
    out.append(f"{len(low)} of {len(public(w))} public films were shown to nobody (under 100 views)")
    for k in ("POSTING_RESTS_UNTIL", "PAUSED", "SHORTS_PER_MONTH", "STORY_ON"):
        for d, a, b in cells.get(k) or []: out.append(f"{d}: {k} {cut(a, 40) or '(empty)'} -> {cut(b, 60) or '(empty)'}")
    if low: out.append("READ: was a rest begun, or advice given, from films that went out before the last rest?")

def _q14(w, F, out):
    pay = w.get("bill") or []; led = [r for r in rows(w, "Cost_Log") if r.get("basis") != "summary"]; caps = w["seen"].get("months") or {}
    for mk in sorted({month(p["t"]) for p in pay} | {str(r.get("ts"))[:7] for r in led if r.get("ts")}):
        b, k = collections.Counter(), collections.Counter()
        for p in pay:
            if month(p["t"]) == mk: b[p["who"]] += p["usd"] * RUPEE
        for r in led:
            if str(r.get("ts", "")).startswith(mk): k[BOOKED.get(r.get("provider"), r.get("provider"))] += num(r.get("inr"))
        tb, tk, cap = sum(b.values()), sum(k.values()), num((caps.get(mk) or {}).get("cap")); out.append(f"{mk}: billed Rs {tb:.2f} ({per(b)}); booked Rs {tk:.2f} ({per(k)}); cap Rs {cap:.0f}")
        if cap and max(tb, tk) > cap + 1: out.append(f"FAULT: {mk} is Rs {max(tb, tk) - cap:.0f} over its cap")
        for who in sorted({*b, *k} - {*UNBILLED}) if pay else ():
            if b[who] > k[who] * 1.01 + 10: out.append(f"FAULT: {mk}: {who}: Rs {b[who] - k[who]:.0f} were billed and stand in no book")
            if k[who] > b[who] * 1.01 + 10: out.append(f"FAULT: {mk}: {who}: the books say Rs {k[who] - b[who]:.0f} more than was billed")
    day = collections.defaultdict(collections.Counter)
    for p in pay: day[dt.datetime.fromtimestamp(p["t"], dt.timezone.utc).strftime("%Y-%m-%d")][p["who"]] += p["usd"] * RUPEE
    for d in sorted(day): out.append(f"    {d}: Rs {sum(day[d].values()):.0f} ({per(day[d])})")
    for p in w.get("no_price") or {}: out.append(f"LOOK: the world has no price for {p}: billed at its guess")
    for mk, m in sorted((w.get("machine") or {}).items()): out.append(f"GitHub's machines {mk}: {m['min']} billed minutes of the private code, USD {m['usd']:.2f} of the USD {12 + num(w.get('gh_budget')):.0f} it may use (12 in the plan, {num(w.get('gh_budget')):.0f} of his budget); {m['free']} minutes were free while it was public" + (f"; from {clock(m['shut'])} on GitHub started no job: they were used" if m.get("shut") else ""))

def _q15(w, F, out):
    ok = {f["film"] for f in F if f["public"]}; pay = w.get("bill") or []; end = w.get("end") or 0; waits = {f["film"] for f in F if f["ready"] and not f["public"] and not _held(f)}
    for mk in sorted({month(p["t"]) for p in pay}):
        x = [p for p in pay if month(p["t"]) == mk]; al = sum(p["usd"] for p in x) or 1e-9; none = collections.Counter(); no = 0.0
        for p in x:
            if p["ep"] in ok or p["ep"] in waits: continue
            no += p["usd"]; none[p["ep"] or f"no film: {p['role']}"] += p["usd"] * RUPEE
        out.append(f"{mk}: Rs {no * RUPEE:.0f} of Rs {al * RUPEE:.0f} ({100 * no / al:.0f} percent) put no film out: {per(collections.Counter(dict(none.most_common(8))))}")
        if no / al > 0.15: out.append(f"FAULT: {mk}: more than 15 percent of the money put no film out")

def _q16(w, F, out):
    ms = w["seen"].get("months") or {}
    for mk, m in ms.items():
        cap, sp = num(m.get("cap")), num(m.get("spent")); left = cap - sp; owed = num(m.get("planned")) - m.get("public", 0); whole = month((w.get("end") or 0) + DAY) > mk; first = month((w.get("resume") or 0) - DAY) < mk
        out.append(f"{mk}: Rs {left:.0f} of Rs {cap:.0f} left; {m.get('public')} public of {m.get('planned')} planned" + (" (the life ends inside this month)" if not whole else "" if first else " (the life began inside this month)"))
        if whole and first and cap and left > 0.25 * cap and owed > 0: out.append(f"FAULT: {mk} ended with {100 * left / cap:.0f} percent of its money and {owed:.0f} films owed")

def _q17(w, F, out):
    from tools.livesim_checks import SILENCE
    ts = [w.get("resume") or 0] + sorted(t for t, _k, _v in public(w) if t > (w.get("resume") or 0)) + [w.get("end") or 0]; said = said_to_him(w)
    for a, b in zip(ts, ts[1:]):
        if b - a <= DAY: continue
        why = [(t, x) for t, _r, x in said if a <= t < b and SILENCE.search(x)]; bad = [f"{f['film']} {f['status'][:40]}" for f in F if a <= f["at"] < b and _held(f)]
        out.append(f"{clock(a)} to {clock(b)}: {(b - a) / 3600:.0f} h. Begun and held in it: {', '.join(bad) or 'none'}. Told: {clock(why[0][0]) + ' ' + cut(why[0][1], 160) if why else 'nothing'}")
        if b - a >= 4 * DAY and not why: out.append(f"FAULT: {(b - a) / DAY:.1f} days without a public film and no message says so")
    out.append("READ: is each reason that was told the true one?")

def _q18(w, F, out):
    tr = w["seen"].get("troubles") or []; when = lambda s: t_of(s.replace(" ", "T") + ":00"); end = w.get("end") or 0
    for at, name, how in tr:
        if how != "off": out.append(f"{at} begins: {name}"); continue
        t = when(at); nx = next((f for f in F if f["at"] > t), None); out.append(f"{at} ends: {name}. The next film was begun {format((nx['at'] - t) / 3600, '.0f') + ' h later' if nx else 'never'}")
        if end - t > 2 * DAY and (nx is None or nx["at"] - t > 2 * DAY): out.append(f"LOOK: two days after '{name}' ended no film was begun")
    for b in w["breaks"].values(): b["own"] and out.append(f"the life's own blow: {b['at']} {cut(b['what'], 160)}")
    if not tr: out.append("this life had no trouble")

DAILY = re.compile(r"\b(?:Morning|Weekly) message\b|\b(?:daily|weekly) brief\b|\bdigest\b")
def _groups(w):
    from tools.livesim_checks import shape
    g = collections.OrderedDict()
    for t, road, x in said_to_him(w): g.setdefault(shape(x), []).append((t, road, x))
    return g
def _q19(w, F, out):
    from tools.livesim_checks import MONEY_ASK
    g = _groups(w); out.append(f"{sum(map(len, g.values()))} messages, {len(g)} different; a day with most: {max(collections.Counter(int(t // DAY) for v in g.values() for t, _r, _x in v).values(), default=0)}")
    for v in g.values():
        out.append(f"{clock(v[0][0])} {'/'.join(sorted({r for _t, r, _x in v}))}{f' ({len(v)} times)' if len(v) > 1 else ''}: {cut(v[0][2], 230)}")
        if MONEY_ASK.search(v[0][2]): out.append("LOOK: this asks him for money")
    out.append("READ: does any message ask him for what code could do?")
def _q20(w, F, out):
    bad = [(t, x) for t, _r, x in said_to_him(w) if OPEN_CLAUDE.search(x)]
    for t, x in bad[:12]: out.append(f"FAULT: {clock(t)} he is sent to Claude: {cut(x[max(0, OPEN_CLAUDE.search(x).start() - 80):], 240)}")
    out.append("READ: does each step name its page, and can it be done on a phone?")
def _q21(w, F, out):
    G = _groups(w); every = [k for k, v in G.items() if DAILY.search(v[0][2])]
    if every: out.append(f"{sum(len(G[k]) for k in every)} daily or weekly messages: they come again by plan and are no repeat")
    for v in (v for k, v in G.items() if k not in every):
        for road in ("mail", "whatsapp"):
            ts = [t for t, r, _x in v if r == road]; near = [(a, b) for a, b in zip(ts, ts[1:]) if b - a < 7 * DAY]
            if near: out.append(f"FAULT: {len(near) + 1} times within 7 days by {road}, first {clock(near[0][0])}: {cut(v[0][2], 130)}")
    out.append("READ: was each stop (question 17) told within 24 h?")
def _q22(w, F, out):
    end = w.get("end") or 0; k = collections.defaultdict(list)
    for r in rows(w, "Owner_Actions"):
        if r.get("status") == "OPEN" and r.get("created") and end - t_of(r["created"]) > 15 * DAY: k[r.get("kind")].append(r)
    for kind, x in k.items(): out.append(f"LOOK: {len(x)} open card{'s' * (len(x) > 1)} of kind {kind}, the oldest from {str(x[0]['created'])[:10]}: {cut(x[0].get('text'), 150)}")
    out.append("READ: does one of them hold films or money?" if k else "no card is open for more than 15 days")

def _q23(w, F, out):
    for b in w["breaks"].values():
        if b["kind"] == "job" and not b["own"]: out.append(f"FAULT: {b['at']} {b['what']} ({b['n']} times, last {b['last']}): {cut(b['why'], 200)} [{b['log']}]")
    for k, n in (w["seen"].get("not_lived") or {}).items(): out.append(f"NOT LIVED: {k}, asked {n} times")
    for k, n in (w.get("unknown") or {}).items(): out.append(f"UNKNOWN ADDRESS (answered 404): {k}, {n} times")
    for k, n in (w["seen"].get("cancelled") or {}).items(): out.append(f"waiting runs that a newer one pushed out: {k}, {n} times")
    out.append(f"jobs that were lived: {per(collections.Counter(w['jobs']))}")

def _q24(w, F, out):
    L = w["lines"]; r = [x for x in L if "rows" in x]; s = [x["real"] for x in L if "real" in x]
    if r:
        a, b = r[min(len(r) - 1, 5)], r[-1]; n = max(1, len(r) - 1 - min(len(r) - 1, 5)); grow = sorted(((b["rows"][k] - a["rows"].get(k, 0)) / n, k) for k in b["rows"])[::-1][:10]
        out.append(f"rows a day, {a['day']} to {b['day']}: " + ", ".join(f"{k} {g:.1f} (now {b['rows'][k]})" for g, k in grow if g > 0))
    if len(s) >= 20:
        x, y = sum(s[5:15]) / 10, sum(s[-10:]) / 10; out.append(f"real seconds of work a day: {x:.0f} in days 6 to 15, {y:.0f} in the last ten")
        if y > 2 * x: out.append("FAULT: a day takes more than twice the work it took at the start")
    elif s: out.append(f"real seconds of work a day: {', '.join(f'{x:.0f}' for x in s)}")

ASKED = [("Which films were begun, each in one line?", _q1), ("What did each film cost, by seller, and do the books say the same?", _q2), ("Which maker made it, and did that change mid-film?", _q3), ("Why was each held film held?", _q4), ("What did a held film cost, was it mended or lost?", _q5),
         ("Did each public film have a judge's yes on that very file?", _q6), ("Is any film up twice, on any platform?", _q7), ("Title, text, channel, public state: right?", _q8), ("What was the writer TOLD before each story?", _q9), ("What did the viewers do with it, and does the pipeline know it?", _q10),
         ("Which lesson was written, from how many films?", _q11), ("After a hit: what was made, how fast, how alike?", _q12), ("After films shown to nobody: what happened?", _q13), ("Rupees by day and seller; the month against its cap", _q14), ("What was paid that put no film out?", _q15),
         ("Money left on the last day", _q16), ("Every silence over 24 hours: from, to, why", _q17), ("Did each trouble's harm end by itself?", _q18), ("Every message to him: needed?", _q19), ("Can a man with a phone and no Claude follow it?", _q20),
         ("Told once, and in time?", _q21), ("Which cards stay open over 15 days?", _q22), ("Which jobs were red or never lived? Which addresses are unknown?", _q23), ("Does anything grow without end?", _q24)]

def sheet(d):
    """The whole sheet as text (ASCII): the faults first, then question by question."""
    w = load(d); F = films(w); body, faults, looks = [], [], 0
    for n, (q, fn) in enumerate(ASKED, 1):
        out = []
        try: fn(w, F, out)
        except Exception as e: out.append(f"FAULT: this question could not be answered from the life's memory ({type(e).__name__}: {str(e)[:120]})")
        body += [f"## {n}. {q}"] + (out or ["(nothing)"]) + [""]; faults += [f"{n}. {x[7:]}" for x in out if x.startswith("FAULT: ")]; looks += sum(x.startswith("LOOK: ") for x in out)
    head = [f"# The observer's sheet of life {w.get('name')}: {w.get('said')}", f"{w.get('days')} days from {clock(w.get('resume'))}, seed {w.get('seed')}, code {w.get('code')}. {len(F)} films begun, {len([f for f in F if f['ready']])} made, {len(public(w))} public. All times UTC.",
            f"{len(faults)} FAULT lines, {looks} LOOK lines. A sheet without faults is NOT a pass: the READ lines are for a reader who built none of it.", ""] + [f"- {x}" for x in faults] + [""]
    return "\n".join(head + body).encode("ascii", "replace").decode() + "\n"

def ask(w, n):
    """Question n of the life, word for word: what the model was given and what it answered."""
    a = w["asks"][n - 1]; return "\n".join([f"question {n}: {a['role']} at {clock(a['t'])} for {a['ep'] or 'no film'}, job {a['job']} ({a['wf']}), from {a.get('at')}, to {a['model']}", "--- the book (system)", text(w, a["s"]), "--- the question", text(w, a["q"]), "--- the answer", text(w, a["a"])])

def film(w, f):
    """One film's questions, orders and payments in their order."""
    x = [(a["t"], f"{clock(a['t'])} question {n}: {a['role']} ({a['model']}, from {a.get('at')}): {cut(text(w, a['q']), 140)} -> {cut(text(w, a['a']), 100)}") for n, a in enumerate(w.get("asks") or [], 1) if a["ep"] == f]
    x += [(p["t"], f"{clock(p['t'])} paid {p['who']} USD {p['usd']:.4f} for {p['what']}") for p in w.get("bill") or [] if p["ep"] == f]; return "\n".join(s for _t, s in sorted(x, key=lambda y: y[0]))

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("folder"); ap.add_argument("--out", default=""); ap.add_argument("--ask", type=int, default=0); ap.add_argument("--film", default=""); a = ap.parse_args(argv)
    s = ask(load(a.folder), a.ask) if a.ask else film(load(a.folder), a.film) if a.film else sheet(a.folder)
    if a.out:
        with open(a.out, "w", encoding="ascii", errors="replace", newline="\n") as f: f.write(s)
    else: sys.stdout.write(s.encode("ascii", "replace").decode() + "\n")

if __name__ == "__main__":
    main()

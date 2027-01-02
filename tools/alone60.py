"""Job 89: sixty days alone - the painted long films of tools/m7_months.py lived by tools/livesim.py from 2 January 2027 on the desk's January cells, nobody after Resume, then one trouble at a time. See docs/CURRENT/SYSTEM.md."""
#   LIVESIM_WHOLE=1 python tools/alone60.py short <old folder> 3 (the older code), then python tools/alone60.py goon <folder> <days> <old folder> 3 : a Merge while films are half made; goon.json says which of them were finished
#   python tools/alone60.py <play> <folder> [days]      plays: alone (60 days), short (14 days, the ordinary checks), or one trouble of TROUBLES by its key (python tools/alone60.py list)
# Nothing new is played here: the clock, the wire, the jobs and the world are livesim's, the painted film's stand-ins are m7_months'. What is this job's own: the first day, the cells,
# the viewers (strangers only, as the world counts them) and the troubles of job 89 that livesim had not got. Written to <folder>: world.pkl, life.log, sheet.md and alone.json (what came out by itself).
import collections, datetime as dt, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from tools import livesim as L
from tools import m7_months as M7

FIRST_DAY, DAYS, SHORT_DAYS = "2027-01-02", 60, 14      # ALONE_BACKUP=3: from day 3 on the watchdog's start every 50 minutes too, as the real pipeline has it (without it a tick comes every 6 to 9 hours and a Short waits for the next one)
# the desk's January cells (tools/gen_docs.py MONTH_START_CELLS: the Resume day's own), February left to them: its cap is the ceiling cell
CELLS = {"COMIC_ON": "TRUE", "SCENE_ON": "TRUE", "STORY_3D_ON": "FALSE", "PAINT_SHEET_KIND": "pic_google_wide2k", "COMIC_FILM_MAX_INR": "1500", "MONTH_CAP_OVERRIDES": "2027-01=14750",
         "FREE_MOTION_PAID_ON": "TRUE", "FREE_MOTION_USD_MONTH": "30", "FREE_MOTION_LIMIT_USD": "42.5", "USD_INR": "118.9", "PICTURE_HALF_PRICE_ON": "FALSE",
         "BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250"}
CELLS.update(dict(x.split("=", 1) for x in os.environ.get("ALONE_CELLS", "").split(";") if "=" in x))      # other cells for one play: ALONE_CELLS="POST_BY_HAND_ON=FALSE;COMIC_WEEK_FIRST=6"


def strangers(life, w, v, t):
    """What strangers give a public film: 150 to 1,500 views, by the film."""
    from tools import livesim_world as W
    return int(150 + 1350 * W.h01("views", v["sha"], life.seed))


def nth_long(n, views):
    """The n-th public long film gets `views`, every other film what strangers give."""
    def total(life, w, v, t):
        if float(v.get("sec") or 0) > 180 and M7.longs(w)[n - 1:n] == [v]: life.seen["struck_film"] = v.get("film") or v["sha"][:8]; return views
        return strangers(life, w, v, t)
    return total


def no_ticks(life, on):
    """GitHub gives no scheduled run for a whole day: every tick of that day is dropped as it comes."""
    life.seen["no_ticks"] = on


def quicker():
    """Two measures that read every frame of a long stand-in film (one grey picture, m7_months.painted) cost the play a third of its time and say the same of every such film:
    the small copy a look is shown is the stand-in itself, and the move measure of a still grey film is counted without decoding it. Nothing paid and no gate is touched."""
    import math, shutil, subprocess, numpy as np
    from whatifs import moves as MV, setjudge as SJ
    def secs(path):
        try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=60).stdout.strip() or 0)
        except (OSError, ValueError, subprocess.SubprocessError): return 0.0
    copy, measure = SJ.copy_of, MV.measure
    def copy_of(parts, out):
        if len(parts) == 1 and secs(parts[0][0]) > 180: shutil.copyfile(parts[0][0], out); return str(out)
        return copy(parts, out)
    def measure_(path, spans=None, frozen=(), fps=MV.FPS):
        d = secs(path)
        if d <= 180: return measure(path, spans, frozen, fps)
        g = MV._gray(np.full((MV.H, MV.W, 3), 128, np.uint8)); v = MV._pair(g, g)
        return MV._tally(((i, v) for i in range(max(1, int(math.floor(d * fps)) - 1))), spans if spans is not None else [(0.0, float("inf"))], frozen, fps)
    SJ.copy_of, MV.measure = copy_of, measure_


def machine_limit(life, on):
    """The machine for moving scenes is at its limit: six views in ten get no clip while it holds."""
    life.seen["machine_limit"] = on


T = lambda key, name, day, days=0, **k: dict(key=key, name=name, day=day, days=days, hour=0, **k)
# job 89 part 3: one trouble a play of 5 days (12 where a film's numbers must be read), on day 1 (3 January: three painted films are bought and made that day); days = how long it holds
TROUBLES = [T("maker500", "a maker (fal: pictures, clips, voice, music) answers 500 for two days", 1, 2, make=False, set={"fal500": 1}),
            T("model404", "a model is gone (404)", 1, 0, do=L._retire("gem_pro", "pro")),
            T("price2x", "a price doubles", 1, 0, set={"google_double": 1}),
            T("empty", "a balance is empty", 1, 3, make=False, set={"fal_zero": 1}),
            T("judge2", "a film fails its check twice", 1, 0, set={"check_no": {"n": 2}}),
            T("nobody", "a film is seen by nobody", 0, 0, views=nth_long(1, 0), play_days=12),
            T("hit", "a film gets 100,000 views", 0, 0, views=nth_long(1, 100000), play_days=12),
            T("upload", "the YouTube sign-in is refused once at an upload", 1, 0, set={"yt_once": 1}),
            T("machine", "the machine for moving scenes is at its limit", 1, 3, make=False, do=machine_limit),
            T("igkey", "the Instagram key has run out", 1, 0, make=False, set={"ig_dead": 1}),
            T("refused", "an upload is refused for a day", 1, 1, make=False, set={"upload_refused": 1}),
            T("overlap", "two jobs overlap", 1, 2, make=False, set={"overlap": 1}),
            T("twice", "the ledger row is written twice", 1, 1, make=False, set={"ledger_twice": 1}),
            T("killed", "a job is killed in the middle (its first voice has just come)", 1, 0, set={"arm": ("voice", "kill", 0)}),
            T("noticks", "GitHub skips the schedule for a day", 1, 1, do=no_ticks),
            T("private", "the repository is private with 2,000 free minutes a month", 0, 0, private=True, play_days=12),
            T("privatefull", "the repository is private and checks have used 1,500 of January's 2,000 free minutes", 0, 0, private=True, used_min=1500, play_days=10)]
BY_KEY = {t["key"]: t for t in TROUBLES}


def life_of(play, days):
    """The special of this play: the story road, painted long films, nobody taps anything after Resume."""
    sp = {"story": True, "short_min": 90, "cells": dict(CELLS), "taps": 0, "views": strangers, "said": "sixty days alone: painted long films on the desk's January cells, he taps Resume and then nothing"}
    tr = BY_KEY.get(play)
    if tr:
        sp["said"] = f"{tr['name']} (job 89), from day {tr['day']}"
        if tr.get("views"): sp["views"] = tr["views"]
        if tr.get("set") or tr.get("do"): sp["troubles"] = [tr]
    return sp


def flowing():
    """m7_months' painted stand-in was written before the moving road (PAINT_FLOW_ON ships TRUE): its films had no flow plan, so each was finished the older way and kept private.
    Here each painted film gets the empty flow plan the tests give one (tests/test_k31_flow.py), and the film machine gives every clip, but on the days of the play's own trouble.
    Its upright Short is drawn by livesim's stage drawer, as m7_months meant (paintcut off); the painted Short's own pictures and clips are therefore not lived here."""
    from tools import livesim_long as LL
    real_install = LL.install
    def install(life, job, clock):
        real_install(life, job, clock)
        from whatifs import comicfilm as CF, paintalive as PA, paintfilm as PF
        prep, scenes = PF.prepare, CF.scenes
        def prepare(p, script, v, wd, *a, **k):
            got = prep(p, script, v, wd, *a, **k)
            if isinstance(got, dict) and not got.get("flow"): got["flow"] = {"people": [], "scenes": []}
            return got
        def scenes_(p, script, v, wd):
            pt = script.get("painted") if isinstance(script.get("painted"), dict) else None
            if pt is not None and "alive" not in pt:
                limit = bool(life.seen.get("machine_limit")); PA.share = lambda plans, known: known["share"]
                PA._enough(p, pt, {"share": 0.4 if limit else 1.0, "why": "practice: the film machine is at its limit" if limit else ""}); pt["alive"] = {"said": 1}
            return scenes(p, script, v, wd)
        PF.prepare, CF.scenes = prepare, scenes_
        from whatifs import comiccheck as CC
        verdict = CC.verdict
        def verdict_(row, path=None, *a, **k):
            fid = str((row or {}).get("id") or (re.findall(r"SC\d{12,}", str(path)) or [""])[0]); no = life.world.f("check_no"); book = os.path.join(life.dir, "check_failed.txt")      # a job is a fork: what it fails is written where the next job reads it
            done = open(book, encoding="ascii").read().split() if os.path.exists(book) else []
            if no is not None and fid and (not done or done[0] == fid) and len(done) < no.get("n", 0):      # one film fails its own check twice (the trouble judge2)
                with open(book, "a", encoding="ascii") as f: f.write(fid + "\n")
                return "fail", {"why": "practice: a picture runs out of step with its words", "faults": ["practice: a picture runs out of step with its words at 64 s"], "mend": [], "not_checked": [], "digest": ""}
            return verdict(row, path, *a, **k)
        CC.verdict = verdict_
        from whatifs import scenecut as SCN
        if not getattr(SCN.S, "alone60", False):      # m7_months draws a long film's upright scene by livesim's stage drawer (paintcut off): scenecut is told the same, else every Short is "of an older look"
            real_S = SCN.S
            def S_(key, *a, **k): return False if key == "PAINTED_ON" else real_S(key, *a, **k)
            S_.alone60 = True; SCN.S = S_
        if not getattr(SCN.due, "alone60", False):
            real_due = SCN.due
            def due_(now=None, but=()):
                got = real_due(now, but); why_short(life, SCN, now, got); return got
            due_.alone60 = True; SCN.due = due_
    LL.install = install


def why_short(life, SCN, now, got):
    """Which rule holds the second and the third Short of a film whose day has come: a line every third hour and film in why.txt, the figures beside each rule. It reads only."""
    import datetime as dt
    from whatifs import comicfilm as CF, flowplan as FP, governor as G, manage as MG, monday as MON, setfilm as SF, shorts2 as SH, shown as SHOWN
    from whatifs.core import now_utc, parse_iso as core_iso
    book = os.path.join(life.dir, "why.txt"); now = now or now_utc()
    if now.hour % 3: return      # the sums read the whole month: eight times a day is enough
    try:
        old = open(book, encoding="ascii").read() if os.path.exists(book) else ""
        for r in SCN.films(now):
            i = str(r["id"]); st = SCN._state(i); good = [x for x in st["made"] if not x.get("failed")]; pub = SHOWN.public_hour(r, now); head = f"{now:%d %b %H} {i}"
            for k, x in enumerate(good, 1):      # every Short made, once: its hours after the film, and whether it stands in line
                if f"MADE {x.get('ep')}" in old: continue
                row = SCN._special(x.get("ep")) or {}; at = core_iso(x.get("at")); old += f"MADE {x.get('ep')}"
                with open(book, "a", encoding="ascii", errors="replace", newline="\n") as f: f.write(f"MADE {x.get('ep')}: Short {k} of {i}, {(at - pub).total_seconds() / 3600 if at and pub else -1:.1f} h after its film, row {row.get('status')}, video {row.get('yt_id') or '-'}\n")
            if head in old or not 1 <= len(good) < SCN.limit() or pub is None or now < pub + dt.timedelta(days=SCN.after_d(len(good) + 1)): continue
            n, firsts, _m, _i, over = SCN._after_firsts(now)
            line = (f"{head} has {len(good)}: due={got or '-'} last job {str(next((r.get('ts') for r in SCN.ST.rows(SF.TURN)), ''))[5:16]} no={bool(st['no'])} rests={bool(SCN._rests(st, now))} room={SCN.room(now, i)} second_ok={MON.second_ok()} carried={SCN.carried(i, now)}"
                    f" | films to come {n}, firsts {firsts}, owed {SCN._first_owed(now)}, over {over:.0f}, short {FP.short_inr():.0f}, own {G.film_short_inr():.0f}, a film {G.long_price():.0f}, kept {G.long_keep_inr(n):.0f}, room {G.film_room_inr(now=now):.0f}, unread {G.costs_unread()}, film had {CF._had(i):.0f} of {SCN._film_stop(i):.0f}"
                    f" | door {SH._budget_ok(G.SHORT_ASKS_INR, now, free=True)}, SCENE_ON {SCN.on()}, paused {MG.paused()}, month's Shorts {SCN._month_made(now)}, films' job wants {CF.due(now) or '-'}, over by the rule's own count {over + (firsts - SCN._first_owed(now)) * G.film_short_inr() + FP.short_inr():.0f}")
            with open(book, "a", encoding="ascii", errors="replace", newline="\n") as f: f.write(line + "\n")
    except Exception as x:
        with open(book, "a", encoding="ascii", errors="replace", newline="\n") as f: f.write(f"{now:%d %b %H:%M} not read: {type(x).__name__}: {str(x)[:200]}\n")


def wire(life):
    """The troubles of job 89 that livesim's world has not got, at its wire: a dead Instagram key, a refused upload, a Cost_Log row written twice; and GitHub's groups that do not hold."""
    from tools import livesim_world as W
    w = life.world; real = w.handle
    def handle(t, job, method, url, headers, body, hint):
        host, path = url.split("/")[2], "/" + "/".join(url.split("?")[0].split("/")[3:])
        if w.f("ig_dead") and host.endswith("facebook.com") and "/2/" in path + "/":
            life.seen["ig_refused"] = life.seen.get("ig_refused", 0) + 1
            return W.js({"error": {"message": "Error validating access token: Session has expired.", "type": "OAuthException", "code": 190, "error_subcode": 463}}, 400)
        if w.f("upload_refused") and method == "POST" and path == "/upload/youtube/v3/videos" and "session=" not in url:
            life.seen["upload_refused"] = life.seen.get("upload_refused", 0) + 1
            return W.gerr(400, "The user has exceeded the number of videos they may upload.", "uploadLimitExceeded", "INVALID_ARGUMENT")
        if w.f("fal500") and host == "queue.fal.run" and method == "POST":
            life.seen["fal500"] = life.seen.get("fal500", 0) + 1; return W.js({"detail": "Internal Server Error"}, 500)
        got = real(t, job, method, url, headers, body, hint)
        if w.f("ledger_twice") and method == "POST" and "/values/" in path and "Cost_Log" in path and path.endswith(":append") and got and got[0] == 200:
            life.seen["ledger_twice"] = life.seen.get("ledger_twice", 0) + 1; real(t, job, method, url, headers, body, hint)      # its answer was lost and the same row went again
        return got
    w.handle = handle
    queue = life.queue
    def queue_(job):
        if w.f("overlap") and job.group: life.seen["overlapped"] = life.seen.get("overlapped", 0) + 1; job.group = ""      # GitHub starts it beside the one that runs
        return queue(job)
    life.queue = queue_


def watch_ticks(life):
    """GitHub's skipped day: a scheduled run of pipeline.yml begins nothing while the trouble holds."""
    real = life.start_run
    def start_run(wf, event, inputs):
        if life.seen.get("no_ticks") and event == "schedule": life.seen["ticks_dropped"] = life.seen.get("ticks_dropped", 0) + 1; return None
        return real(wf, event, inputs)
    life.start_run = start_run


def came_out(life):
    """Part 2, read from the world (never the pipeline's word): what happened by itself in the play."""
    w = life.world; rows = lambda tab: [dict(zip((w.tabs.get(tab) or [[]])[0], r)) for r in (w.tabs.get(tab) or [[]])[1:]]
    longs = [v for v in w.videos.values() if float(v.get("sec") or 0) > 180]; shorts = [v for v in w.videos.values() if 0 < float(v.get("sec") or 0) <= 180]
    month = collections.defaultdict(float)
    for r in rows("Cost_Log"): month[str(r.get("ts"))[:7]] += float(r.get("inr") or 0)
    cids = collections.Counter(r.get("cid") for r in rows("Cost_Log") if r.get("cid"))
    stories = rows("Stories"); runs = w.runs
    out = {"play": life.name, "gate": [[r.get(k) for k in ("vid", "kind", "uploaded", "state", "public_at", "note")] for r in rows("HD_Wait")], "channel": {k: [(v.get("status") or {}).get("privacyStatus"), v.get("at"), v.get("public_at")] for k, v in w.videos.items()}, "films": film_shorts(w), "said": life.special["said"], "days": life.days, "first_day": FIRST_DAY,
           "ideas": collections.Counter(str(r.get("kind")) + ":" + str(r.get("state")) for r in stories),
           "long_made": len(longs), "long_public": sum(1 for v in longs if v.get("public_at")), "long_public_days": sorted(L.day_of(v["public_at"]) for v in longs if v.get("public_at")),
           "shorts_made": len(shorts), "shorts_public": sum(1 for v in shorts if v.get("public_at")), "posts": collections.Counter(p.get("where", "?") for p in getattr(w, "posts", []) if isinstance(p, dict)),
           "money_by_month_inr": {k: round(v) for k, v in sorted(month.items())}, "cost_rows_same_id": sum(1 for n in cids.values() if n > 1),
           "bill_usd": {k: round(v, 2) for k, v in collections.Counter({b["who"]: 0 for b in w.bill}).items()},
           "runs": collections.Counter(f"{r['wf']}:{r.get('concl')}" for r in runs), "machine": w.machine,
           "cards_wa": len(w.wa), "cards_mail": len(w.mails), "cards": [str(x[2])[:200].replace("\n", " ") for x in w.wa][-12:] + [str(x[1])[:160] for x in w.mails][-12:],
           "breaks": [f"{b['at']} | {b['n']}x | {b['kind']} | {b['what'][:160]} | {str(b['why'])[:160]}" for b in life.breaks.values()], "seen": {k: str(v)[:400] for k, v in life.seen.items()}}
    bill = collections.defaultdict(float)
    for b in w.bill: bill[b["who"]] += b["usd"]
    out["bill_usd"] = {k: round(v, 2) for k, v in bill.items()}
    return out


def film_shorts(w):
    """{film: when it went public, and of each of its Shorts when it was cut, when it went public and how many hours after the film}: what each film brought, read from the world."""
    when = {str(v.get("film") or "").split(".")[0]: v for v in w.videos.values()}; sp = {str(r.get("id")): r for r in w.rows("Specials")}; say = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%d %b %H:%M") if t else ""
    def video(i): return w.videos.get(str((sp.get(i) or {}).get("yt_id") or "")) or when.get(i) or {}
    out = {i: {"public": say(video(i).get("public_at")), "status": str(r.get("status"))[:60], "shorts": []} for i, r in sp.items() if r.get("kind") == "setfilm"}
    for r in w.rows("Stories"):
        if r.get("kind") != "scenecut" or str(r.get("id")) not in out: continue
        try: d = json.loads(r.get("json") or "{}")
        except ValueError: continue
        x = out[str(r["id"])]; t0 = video(str(r["id"])).get("public_at"); x.update({k: d[k] for k in ("no", "wait", "rest", "now") if d.get(k)}); x["now"] = (x.get("now") or {}).get("ep", "") if isinstance(x.get("now"), dict) else ""
        x["shorts"] = [{"ep": m.get("ep"), "cut": str(m.get("at"))[:16], "failed": m.get("failed") or "", "status": str((sp.get(str(m.get("ep"))) or {}).get("status"))[:60], "public": say(p := video(str(m.get("ep"))).get("public_at")), "hours": round((p - t0) / 3600, 1) if p and t0 else None} for m in d.get("made") or []]
    return out


def papers(w):
    """{film: (its step, "" in the making / made / why it was given up)} by the long films' newest papers on the Sheet."""
    out = {}
    for r in w.rows("Stories"):
        if r.get("kind") != "comicfilm": continue
        try: d = json.loads(r.get("json") or "{}")
        except ValueError: continue
        if r.get("id"): out[str(r["id"])] = (str(d.get("step") or ""), str(r.get("short_id") or ""))
    return out


def go_on(life, folder):
    """The world another life left, whole: its Sheet, its Drive, its videos and every order on its way."""
    import pickle
    L.go_on(life, folder); w = life.world
    with open(os.path.join(folder, "world.pkl"), "rb") as f: old = pickle.load(f)
    for k in ("videos", "vars", "paid", "looks", "posts", "asks"): setattr(w, k, old[k])
    for k, v in (old.get("more") or {}).items(): setattr(w, k, v)
    w.aired = max([w.aired] + [int(m[1]) for k in w.videos if (m := re.match(r"OUR(\d+)x", str(k)))])      # the channel counts on: a second film under the first one's number was held as "another long film"
    w.born = len(w.drive) + 1000; return papers(w)


def main(argv):
    if not argv or argv[0] == "list":
        print("alone (60 days), short (14 days)"); [print(f"{t['key']}: {t['name']}") for t in TROUBLES]; return 0
    play, keep = argv[0], os.path.abspath(argv[1]); days = int(argv[2]) if len(argv) > 2 else SHORT_DAYS if play in ("short", "goon") else DAYS if play == "alone" else BY_KEY[play].get("play_days", 5)
    if play not in ("alone", "short", "goon") and play not in BY_KEY: raise SystemExit(f"no play {play}: python tools/alone60.py list")
    if os.environ.get("PYTHONHASHSEED") != "0": os.environ["PYTHONHASHSEED"] = "0"; os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + argv)
    L.LIVES["N"] = life_of(play, days)
    L.cells_of = lambda special: dict(special.get("cells", ()))       # what ships and the desk's January cells; nothing else helped along
    L.begin_on(FIRST_DAY if play != "goon" else L.day_of(L.at(f"{FIRST_DAY}T00:00") + int(argv[4]) * 86400))
    wd = os.path.join(keep, "base", "work"); os.makedirs(wd, exist_ok=True)
    t0 = L.REAL["time"](); L.load(L.ROOT, wd); M7.writer(); flowing(); M7.quick(); quicker()
    life = L.Life("N" + play, L.ROOT, days, "after", "", int(os.environ.get("ALONE_BACKUP") or 0), keep, "1"); life.code = "job89"
    tr = BY_KEY.get(play) or {}
    if tr.get("private"):
        life.world.private_from = L.START; life.world.gh_budget = 0.0
        if tr.get("used_min"): m = life.world.month(L.START); m["min"] += tr["used_min"]; m["usd"] = round(tr["used_min"] * 0.006, 4)      # what the pull requests' checks had used of the month (one check run: 681 minutes on 30 Dec 2026)
    before = {}
    if play == "goon": before = go_on(life, os.path.abspath(argv[3]))
    else: L.begin(life)
    M7.listed(life); watch_ticks(life); wire(life)
    life.run(); print(f"{play}: {L.REAL['time']() - t0:.0f} s real; {keep}", flush=True); life.save()
    from tools import livesim_sheet as O
    with open(os.path.join(keep, "sheet.md"), "w", encoding="ascii", errors="replace", newline="\n") as f: f.write(O.sheet(keep))
    out = came_out(life); out["real_s"] = round(L.REAL["time"]() - t0)
    plain = lambda x: {str(k): plain(v) for k, v in x.items()} if isinstance(x, dict) else [plain(v) for v in x] if isinstance(x, (list, tuple, set)) else x
    with open(os.path.join(keep, "alone.json"), "w", encoding="ascii", newline="\n") as f: json.dump(plain(out), f, indent=1, default=str, ensure_ascii=True)
    L.show(life); M7.report(life)
    if play == "goon":
        now = papers(life.world); half = {k: v for k, v in before.items() if not v[1]}
        got = {"at the change": before, "at the end": now, "half made at the change": sorted(half), "of them done": sorted(k for k in half if now.get(k, ("", ""))[1].startswith("made"))}
        with open(os.path.join(keep, "goon.json"), "w", encoding="ascii", newline="\n") as f: json.dump(got, f, indent=1)
        print("GOON", json.dumps(got))
    return 0


if __name__ == "__main__":
    sys.modules["tools.livesim"] = L
    sys.exit(main(sys.argv[1:]))

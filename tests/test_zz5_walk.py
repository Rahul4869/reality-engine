"""ONE PRETEND MONTH, every gate by its real function (a tool of the desk's sums, not of the pipeline): comicfilm.room with the real week's pace, scenecut.due with a young channel's views, the
doors a Short passes before it is made, the real clip order, the film's own stop at its last looks. What is still set by hand is printed on the line ZZHAND."""
import os, shutil, sys, types
from tests.test_k23_second_pass import *
from tests import test_k23_second_pass as K
from whatifs import costguard as CG, eyemend as EYE, falbill as FB, scenecut as SC, shown as SHOWN, realprice as RP
from whatifs.core import S
E = lambda k, d=0.0: float(os.environ.get(k) or d)
REAL_PACE = CF.week_most      # the fixture of January's tests sets it by hand
for _n in [x for x in globals() if x.startswith("test_")]: del globals()[_n]      # the tests that came with the helpers are not this walk's

from whatifs import movers as MV
MONDAY = 'def room(now, lid=""):\n    """limit(), and one alone while five long films a week are made or once the month has SCENE_SHORTS_MONTH scene Shorts (K21, 29 Dec 2026: 20 films gave up to 40 Shorts, planned and paid for were 20). Every film keeps its first. lid = for this film: the machine\'s dollars do not hold its second where carried() says that it is paid otherwise."""\n    n = limit()\n    if n < 2: return n\n    try:\n        from whatifs import comicfilm as CF\n        if CF.week_most(now) >= S("COMIC_WEEK_THEN", int) > S("COMIC_WEEK_FIRST", int): return 1\n        from whatifs import governor as G, paintalive as PA      # a second Short only from the machine left once every film to come has its own first Short\n        if PA.by_machine() and G.long_first() and PA.spare_usd() < (1 + G.long_kept(now)) * PA.SHORT_USD and not (lid and carried(lid, now)): return 1\n        if _month_made(now) >= S("SCENE_SHORTS_MONTH", int): return 1\n    except Exception as x: log(f"scene Shorts: the month could not be counted ({type(x).__name__}), one a film", "WARN"); return 1\n    return n\n\n\ndef phone_inr():\n    """The most one upright Short\'s own scenes cost in rupees where a bought maker makes them: its one bought first scene, and the others with one in five made again at the dearest maker that stands ready. None = nobody does."""\n    from whatifs import movers as MV, paintalive as PA\n    kinds = [k for k in (MV.shape(m, True) for m in MV.able(None)) if k]\n    return PA.great_inr(PA.sold(5.0, True)) + (UP_SCENES * 1.2 - 1) * max(map(PA.great_inr, kinds)) if kinds else None\n\n\ndef carried(lid, now=None):\n    """Can this film\'s SECOND Short be made without a dollar or a rupee of a long film still owed? One answer for everybody who asks (due, room, a follow-up, a film that takes its Shorts along).\n    Its movement: the month\'s machine has it left over, or a bought maker of upright scenes stands ready. Its rupees: every film still owed keeps its whole price, its machine and its own first Short, the month its reserve, and its own film\'s stop holds it; where the month wants more films than its money carries, every rupee is the next film\'s. What cannot be read is a no."""\n    import calendar\n    from whatifs import comicfilm as CF, flowplan as FP, governor as G, paintalive as PA\n    now = now or now_utc()\n    try:\n        if not (PA.by_machine() and G.long_first()): return True\n        days = calendar.monthrange(now.year, now.month)[1]; left = days - now.day + 1; n = G.long_kept(now); ways = []\n        if G.costs_unread() or n < min(G.long_kept(now, pace=False), G._pace_left(now, left)) or G.short_held(now): return False\n        if not _machine_short(now):      # (rupees under its film\'s stop, rupees of the month: this Short\'s and those of the first Shorts still to come)\n            free, all_ = PA.month_usd_left(); cost = lambda usd: max(0.0, min(all_, usd) - free) * S("USD_INR", float) + PA.bought_inr(usd - all_)\n            ways.append((0.0, cost(n * (PA.FILM_USD + PA.SHORT_USD) + PA.SHORT_USD) - cost(n * PA.FILM_USD)))\n        beside = getattr(PA, "phone_beside", None)\n        if beside and beside(lid) and (one := phone_inr()) is not None: ways.append((one, (n + 1) * one))\n        paint = FP.short_inr(); under = _film_stop(lid) - CF._had(lid) - paint\n        over = G.film_room_inr(now=now) - max(0.0, S("MONTH_RESERVE_INR", float)) * left / days - paint - (n + 1) * G.film_short_inr() - G.long_keep_inr(n)\n        return any(own <= under + 1e-9 and month <= over + 1e-9 for own, month in ways)\n    except Exception as x: log(f"whether a second Short of {lid} is carried could not be read ({type(x).__name__}: {scrub(x)[:80]}): the old rule holds", "WARN", lid); return False\n\n\ndef due(now=None, but=()):\n    """The long film a scene job would work on now, "" = none. Respects SCENE_SHORTS (0..2).\n    1st Short when public; 2nd Short when SCENE_SHORTS>=2 and (3 days after the film went public, where carried() pays for it or strangers watch the film, OR 1st passed AGAIN_VIEWS)."""\n    if not on(): return ""\n    from whatifs import manage as MG, shown as SHOWN\n    if MG.paused(): return ""\n    now = now or now_utc()\n    try:\n        from whatifs import longcold as LC\n        lid = LC.scene_for()      # JOB K15 door 0, first change: a scene Short of the film nobody was shown, with its link, before the standing order\n        if lid and lid not in but and lid in {str(r["id"]) for r in films(now)}:\n            st = _state(lid)      # a film with nothing left to cut must not hold up every other; the extra Shorts it earned keep their own guards below\n            if not _rests(st, now) and (st["now"] or not st["no"] and sum(1 for x in st["made"] if not x.get("failed")) < room(now)): return lid\n    except Exception: pass\n    cap = room(now)\n    all_ = {str(r.get("id")) for r in ST.rows(KIND)}; rows = [r for r in films(now) if str(r["id"]) not in but and not _rests(_state(str(r["id"])), now)]\n    got = [str(r["id"]) for r in rows]; by_id = {str(r["id"]): r for r in rows}\n    begun = next((i for i in all_ if i not in but and (st := _state(i))["now"] and not _rests(st, now)), "")\n    if begun: return begun\n    if (lid := follow_due(now)) and lid not in but: return lid      # a scene that took off: its film\'s next scene before the standing order\n    for lid in got:\n        st = _state(lid)\n        if not st["no"] and not any(not x.get("failed") for x in st["made"]) and sum(1 for x in st["made"] if not str(x.get("failed") or "").startswith("upright")) < max(2, cap): return lid      # a scene put aside for the phone picture is no try\n    from whatifs import monday as MON\n    if limit() >= 2 and MON.second_ok():      # YouTube shows our Shorts to nobody and no other place is connected: no second one is made\n        for lid in got:\n            st = _state(lid); good = [x for x in st["made"] if not x.get("failed")]\n            if st["no"] or len(good) != 1: continue\n            pub = SHOWN.public_hour(by_id[lid], now); old = pub is not None and now >= pub + dt.timedelta(days=SECOND_AFTER_D)\n            if old and carried(lid, now) and room(now, lid) >= 2: return lid      # 1 Jan 2027: paid for without touching a film still owed, it waits for nobody\'s views\n            if cap >= 2 and (old and (not _shared_machine() or views(lid) >= AGAIN_VIEWS) or views(good[0]["ep"]) >= AGAIN_VIEWS):\n                return lid\n    from whatifs import follow7 as F7\n    for lid in got:      # 29 Dec 2026: the Shorts beyond the limit that a film that runs has earned, never more than one a day\n        st = _state(lid); good = sum(1 for x in st["made"] if not x.get("failed"))\n        more = F7.extra(lid)\n        if not more: continue\n        cap = room(now, lid)\n        ran = [i for i, x in enumerate(st["made"]) if not x.get("failed")]      # one failed try AFTER the ordinary Shorts is made up for, no more\n        lost = sum(1 for x in st["made"][ran[cap - 1] + 1 if 0 < cap <= len(ran) else 0:] if x.get("failed"))\n        if not st["no"] and cap <= good < cap + more and lost <= 1 and not any(str(x.get("at") or "").startswith(iso(now)[:10]) for x in st["made"]) and F7.public(by_id[lid].get("yt_id")): return lid\n    return ""\n\n\ndef _machine_short(now):\n    """Is the month\'s machine money all needed by the films still to come?"""\n    from whatifs import governor as G, paintalive as PA\n    return bool(PA.by_machine() and G.long_first() and PA.month_usd_left()[1] < G.long_kept(now) * (PA.FILM_USD + PA.SHORT_USD) + PA.SHORT_USD)'



def test_zz(doors, monkeypatch, tmp_path, setting):
    from tests import conftest as CO; from tools import gen_docs as GEN
    mon = int(E("MON", 1)); days = int(E("DAYS", {1: 31, 2: 28}[mon])); views = str(int(E("VIEWS", 40))); hand = []
    for d in [x for x in dir(CO) if x.startswith("OLD_") and isinstance(getattr(CO, x), dict)]:
        for k in getattr(CO, d):
            if k in core.DEFAULTS: setting(k, core.DEFAULTS[k][0])
    for k, v in GEN.MONTH_START_CELLS.items(): setting(k, v)
    for x in filter(None, os.environ.get("ZZ", "").split(";")): k, v = x.split("=", 1); setting(k, v)
    if E("PAGE6"): "PAINT_PAGE_SAID" in core.DEFAULTS and setting("PAINT_PAGE_SAID", "6 yes F0 2027-01-02"); hand.append("page of six proven before the first film")
    monkeypatch.setattr(CF, "week_most", REAL_PACE)
    monkeypatch.setattr(PA, "FIRST_LOT", 10 ** 6) if E("ONE", 1) else None; hand.append("one start of the machine a film (row 18)" if E("ONE", 1) else "two starts a film")
    if E("OWN"): real_s = CM.take_s; monkeypatch.setattr(CM, "take_s", lambda j, *a, **k: (1 - (E("OWN") if int(j["w"]) >= int(j["h"]) else E("OWNUP"))) * real_s(j, *a, **k)); hand.append(f"own movement carries {E('OWN')}")
    if E("OWN"): g3 = PA.great_inr; monkeypatch.setattr(PA, "great_inr", lambda *a, **k: g3(*a, **k) * ((1 - E("OWN")) if a and ("mischief480" in str(a[0]) or "longcat480" in str(a[0])) and "wide" in str(a[0]) else 1))
    if E("OWN"): looks = PA.looks_inr; monkeypatch.setattr(PA, "looks_inr", lambda *a, **k: looks(*a, **k) * (1 - E("OWN") * E("OWNLOOK", .5)))
    if E("MEM"): s4 = CM.take_s; monkeypatch.setattr(CM, "take_s", lambda *a, **k: (1 - E("MEM")) * s4(*a, **k)); hand.append(f"the machine is counted {E('MEM'):.0%} cheaper: it asks for the memory it uses (row 19)")
    if E("MAINRULE"): monkeypatch.setattr(SC, "_shared_machine", lambda: PA.by_machine() and G.long_first()); hand.append("the second Short waits for 1,500 views, as in join92")
    if os.environ.get("MEND"):      # the second Short's mend as its builder has it now (their own functions, word for word)
        ns = SC.__dict__; PA.phone_beside = lambda lid: bool(E("CHEAP2") or MV.able(None)); sys.modules.setdefault("whatifs.monday", types.SimpleNamespace(second_ok=lambda: True)); import whatifs; whatifs.monday = sys.modules["whatifs.monday"]; ns["UP_SCENES"] = 8; monday = MONDAY
        if E("MEND") == 2: a = " or n < min(G.long_kept(now, pace=False), G._pace_left(now, left))"; assert a in monday; monday = monday.replace(a, ""); hand.append("the clause that shuts a second Short while the month wants more films is out")
        for name in ("room", "phone_inr", "carried", "due", "_machine_short"): monkeypatch.setitem(ns, name, ns[name] if name in ns else None)
        if E("MEND") == 3: a = " or n < min(G.long_kept(now, pace=False), G._pace_left(now, left))"; assert a in monday; monday = monday.replace(a, a.replace(" or n <", " or 0 < n <")); hand.append("what is over waits for a film; once no further film can be paid it is second Shorts")
        if E("FILMFIRST"):
            a = 'if cap >= 2 and (old and (not _shared_machine() or views(lid) >= AGAIN_VIEWS) or views(good[0]["ep"]) >= AGAIN_VIEWS):'; assert monday.count(a) == 1; monday = monday.replace(a, a.replace("if cap >= 2 and (", "if cap >= 2 and carried(lid, now) and ("))
            a = "left / days - paint"; assert monday.count(a) == 1; monday = monday.replace(a, "left / days - _small(left / days) - _firsts(lid, now) - paint")
            ns["_small"] = lambda part: E("OTHER", 680) * part
            ns["_firsts"] = lambda lid, now: sum(FP.short_inr() + G.film_short_inr() for r in SC.films(now) if str(r["id"]) != lid and not SC._state(str(r["id"]))["no"] and not any(not x.get("failed") for x in SC._state(str(r["id"]))["made"])); hand.append("the next film, its Short and the month's small jobs come before every second Short")
        exec(compile(monday, "monday", "exec"), ns)
        if E("CHEAP2"): ns["phone_inr"] = lambda: 0.0; hand.append("the second Short: its own upright paintings, moved by our own movement alone, no machine dollar")
        hand.append("YouTube shows our Shorts to somebody (monday.second_ok)")
    if E("LINE2"): monkeypatch.setattr(FCT, "_line", lambda now: min(G.cap_inr(), G.cap_inr() * now.day / FCT._month_days(now) + 2 * G.long_price())); hand.append("the day's line runs two films ahead (joined tree)")
    if E("LINE2") == 3: monkeypatch.setattr(FCT, "held", lambda now: False); hand.append("no day's line at all")
    if E("SHORTIN"):      # a Short's upright scenes go into the film's own start of the machine: no second start is paid
        boot = K.BOOT_USD; take0 = doors.take; setting("PAINT_SHORT_USD", str(E("SHORTIN"))); hasattr(PA, "REAL") and monkeypatch.setitem(PA.REAL, "SHORT_USD", (0.1, 1.2)); assert abs(PA.SHORT_USD - E("SHORTIN")) < 1e-9; hand.append(f"a Short moves in its film's own start of the machine, counted at {E('SHORTIN')} dollars")
        def take_in(what, jobs, ep, film=None):
            K.BOOT_USD = 0.0 if str(ep).startswith("SH") else boot
            try: return take0(what, jobs, ep, film)
            finally: K.BOOT_USD = boot
        monkeypatch.setattr(doors, "take", take_in)
    if E("XMEND"):      # what is left over is no further bought scene while the month still wants a film more than its money carries
        import calendar; ex = PA.extra_great
        def more(n):
            now = doors.now[0]; left = calendar.monthrange(now.year, now.month)[1] - now.day + 1
            return 0 if n < min(G.long_kept(now, pace=False), G._pace_left(now, left)) else ex(n)
        monkeypatch.setattr(PA, "extra_great", more); hand.append("money left over waits for a film, not for more bought scenes")
    # what the rows that are not in this tree take off or add: PLAN = the planner knows it too, BILL = only the bill does
    real_u = FP.usual_inr; monkeypatch.setattr(FP, "usual_inr", lambda *a, **k: real_u(*a, **k) + E("PLAN")); steps = {x["key"]: float(x["usual_inr"]) for x in CG.paid_steps("long")}
    story = G.story_inr(); stock = [int(E("STOCK", 36))]
    monkeypatch.setattr(G, "stories_free", lambda n, now=None: max(0, min(n, stock[0]))); hand.append(f"{stock[0]} stories are written on the free credit")
    tail = sum(steps.get(k, 0) for k in ("looks", "loud_covers", "shelf")) + EYE.usual_inr({}, 510.0); made_n = [0]; sh = FP.short_inr(True) + 3.0
    k = PA.great_most(); lg = min(3, k); great = lg * PA.great_inr(PA.sold(FP.LONG_BEST)) + (k - lg) * PA.great_inr(PA.sold(FP.BEST_S)) if k else 0.0
    from whatifs import storyrun as STR; import math as M_; n0 = M_.ceil(510.0 / FP.BEST_S); pg = FP.pages_inr(n0, 1.0, True); lk = PA.looks_inr(M_.ceil(n0 / PA.LOT), True, True)
    with pytest.MonkeyPatch.context() as m0: m0.setattr(STR, "look_inr", lambda *a, **k: 0.0); pg_look = pg - FP.pages_inr(n0, 1.0, True)
    eye = EYE.usual_inr({}, 510.0); off_b = off_t = 0.0
    if E("FLEX"): off_b += .5 * E("FLEX") * (pg_look + lk); off_t += .5 * E("FLEX") * (steps.get("looks", 0) + eye); hand.append(f"{E('FLEX'):.0%} of the looks at half price, and the plan counts them so")
    if E("FEW"): off_b += E("FEW") * (pg + lk * (1 - .5 * E("FLEX"))); hand.append(f"{E('FEW'):.0%} fewer scenes, the calm ones longer")
    if E("FALBILL"): off_b += E("FALBILL") * (pg - pg_look); hand.append(f"IF fal's own bill is {E('FALBILL'):.0%} under the ceiling")
    if E("LOWEYE"): off_b += E("LOWEYE"); hand.append(f"the looks at the pages think short: {E('LOWEYE'):.0f} rupees a film")
    if E("CUT"): off_b += E("CUT"); hand.append(f"SEARCH: every film {E('CUT'):.0f} rupees cheaper")
    ask_ = 30.0 if E("OWN") else 0.0; old_u = FP.usual_inr; monkeypatch.setattr(FP, "usual_inr", lambda *a, **k: old_u(*a, **k) - off_b - off_t + ask_)
    print("ZZOFF", os.environ.get("LAB"), "pages", round(pg), "of it looks", round(pg_look), "looks at clips", round(lk), "taken off a film", round(off_b + off_t), "the question before our own movement", ask_)
    few_n = {int(x) for x in os.environ.get("FEWFILMS", "").split("-") if x}; part = .35; dir_ = M_.ceil(n0 / FP.PART) * __import__("whatifs.paintfilm", fromlist=["x"]).ask_usual(__import__("whatifs.paintplan", fromlist=["x"]).SHOTS_STEP); real_flow = K.flowing
    monkeypatch.setattr(K, "flowing", lambda tmp, n=K.SCENES, secs=4.4: real_flow(tmp, round(n * (1 - part)) if made_n[0] in few_n else n, secs)); few_n and hand.append(f"films {sorted(few_n)} are told in {part:.0%} fewer scenes, about 5 and a half minutes")
    less = lambda n: part * (pg + lk - .5 * E("FLEX") * (pg_look + lk) + steps.get("voices", 0) + max(0.0, dir_ - (E("DIR5") if n <= 5 and mon == 1 else E("DIRHALF")))) if n in few_n else 0.0
    def base():
        n = made_n[0]; free = stock[0] > 0; stock[0] -= free
        return real_u() - less(n) - off_b + ask_ + E("PLAN") + E("BILL") - great - FP.short_inr(True) - tail - (story if free else 0.0) - (E("DIR5") if n <= 5 and mon == 1 else E("DIRHALF")) - (E("MUSIC5") if n >= 5 or mon == 2 else 0.0)
    real_mb = FM.book
    def machine_books(*a, **k): r = real_mb(*a, **k); core.refresh_spend(); return r
    monkeypatch.setattr(FM, "book", machine_books)
    print("ZZSET", os.environ.get("LAB"), "film in the plan", round(FP.usual_inr()), "story", round(story), "tail", round(tail), "Short", round(sh, 1), "bought", round(great), "scenes", k, "stop", CF.stop({"id": "", "ahead": True, "flags": {}, "seconds": 510.0}), "makers", MV.paid(), "|", "; ".join(hand + ["a film is public 33 hours after it is begun", f"{E('PASS', 1):.0%} of the films pass their checks", "the month's other lines " + str(E("OTHER", 680)), "no upload limit, the repository public"]))
    by = {("story" if x["key"].startswith("writing") else "music" if x["key"] in ("film_music", "film_composer") else x["key"]): 0 for x in CG.paid_steps("long")}
    for x in CG.paid_steps("long"): by["story" if x["key"].startswith("writing") else "music" if x["key"] in ("film_music", "film_composer") else x["key"]] += float(x["usual_inr"])
    import math; from whatifs import paintfilm as PF, paintplan as PP, supervisor as SUP; n_ = math.ceil(510.0 / FP.BEST_S)
    print("ZZPART", os.environ.get("LAB"), {k: round(v) for k, v in by.items() if v}, "directing", round(math.ceil(n_ / FP.PART) * PF.ask_usual(PP.SHOTS_STEP)), "supervisor", round(SUP.usual_inr()), "pages and looks", round(FP.pages_inr(n_, 1.0, True)), "looks at clips", round(PA.looks_inr(math.ceil(n_ / PA.LOT), True, True)), "viewer", round(EYE.usual_inr({}, 510.0)))
    st = {"films": 0, "public": 0, "refused": 0, "out": 0, "lost": 0, "first": 0, "second": 0, "wasted": 0}; why = {}; spent = {}
    def note(x): why[x] = why.get(x, 0) + 1
    def film(now):
        made_n[0] += 1; fid = f"SC{now:%Y%m%d%H}"; tmp = tmp_path / fid; n = G.long_kept(now); u = FM.used_usd(); b0 = len(doors.bought); p, s, moved = one_film(doors, tmp, fid, base()); ok = last_looks(p) and moved >= PA.MOVING_LEAST; no = ok and E("PASS", 1) < 1 and made_n[0] % round(1 / (1 - E("PASS", 1))) == 5; open_ = ok and not no and not (mon == 1 and made_n[0] == 1)      # every tenth: the fifth, the fifteenth; January's first painted film stays private
        book(tail - off_t + (100.0 if no else 0.0), fid, "check, door, covers"); CF._keep(dict(p, step="done", closed=core.iso(now + dt.timedelta(hours=20)), **({"rounds": 1} if no else {})), now); core.store().update(CF.ST.TAB, "id", fid, {"short_id": "none: the door said no" if no else "made" if ok else "none: lost"})
        core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "title": "A film", "ts": core.iso(now + dt.timedelta(hours=33)), "yt_id": "v" + fid, "status": "POSTED" if open_ else "HELD", "views_7d": views}])
        if made_n[0] == 1 and "PAINT_PAGE_SAID" in core.DEFAULTS: setting("PAINT_PAGE_SAID", f"6 yes {fid} {now:%Y-%m-%d}")      # the first film proves the page of six
        st["films"] += ok; st["lost"] += not ok; st["public"] += open_; st["refused"] += bool(no); spent[fid] = (p, s, tmp); print("ZZFILM", made_n[0], "FEW" if made_n[0] in few_n else "full", "scenes", len(s["painted"]["plans"]), f"{now:%d %b}", "counted", n, "moved", round(moved, 2), "bought", len(doors.bought) - b0, "usd", round(FM.used_usd() - u, 2), "cost", round(CF._had(fid)), "month left", round(G.cap_inr() - G.own_spend_inr(now)), "ok", ok, "public", bool(open_))
    def short(lid, now):
        """The doors of scenecut._run in their order, then the Short itself."""
        from whatifs import publicdoor as DOOR
        rec = SC._state(lid); nth = sum(1 for x in rec["made"] if not x.get("failed")) + 1; p, s, tmp = spent[lid]
        ok, say = SH._budget_ok(0.0, now)
        if ok and PA.by_machine() and G.long_first() and PA.spare_usd() < PA.SHORT_USD - 1e-9 and PA.short_usd() < PA.SHORT_USD - 1e-9 and not ((os.environ.get("MEND") or E("ROW17")) and MV.able(None)) and not (E("CHEAP2") and nth == 2): ok, say = False, "the machine is the long films'"
        if not ok: note(f"Short {nth}: {str(say)[:60]}"); return False
        if CF._had(lid) + sh > CF.stop(p): note(f"Short {nth}: its film's stop"); SC._keep(lid, dict(rec, no="its film's stop"), now); return True
        book(sh, lid, "upright paintings"); ep = f"SH{now:%d%H%M%S}{nth}"; up = tmp / f"up{nth}"; shutil.copytree(tmp / "fields", up / "fields", dirs_exist_ok=True); fits = lambda inr: CF._had(lid) + inr <= CF.stop(p) + 1e-9; b0 = len(doors.bought)
        ups = [dict(s["painted"]["plans"][i], w=1080, h=1920, secs=5.0, layers=[{"pic": "fields/a.png", "flow": f"u{nth}{i}", "fields": []}], at=i) for i in range(8)]
        if E("CHEAP2") and nth == 2: moved_ = 1.0
        elif E("ROW17") and MV.able(None) and PA.short_usd() < PA.SHORT_USD - 1e-9:      # the machine's dollars are used up: the next maker of upright scenes, one bought scene first (scenecut.phone_inr)
            kinds = [k for k in (MV.shape(m, True) for m in MV.able(None)) if k]; one = PA.great_inr(PA.sold(5.0, True)) + (8 * 1.2 - 1) * max(map(PA.great_inr, kinds)); moved_ = 1.0 if fits(one) else 0.0
            if moved_: book(one, lid, "upright scenes of the next maker")
        else: moved_ = None
        moved = moved_ if moved_ is not None else PA.phone({"ep": ep}, ups, s, str(up), lambda: None, fits, take=doors.take, ask=lambda *a, **k: {}, film=lid); good = moved >= PA.MOVING_LEAST
        rec["made"] = rec["made"] + [dict({"ep": ep, "scene": nth, "at": core.iso(now)}, **({} if good else {"failed": "still"}))]; SC._keep(lid, rec, now)
        if good: st["first" if nth == 1 else "second"] += 1; t_ = SHOWN.public_hour(SC._special(lid), now); st["out"] += max(now, t_ + dt.timedelta(days=1 if nth == 1 else 3)).month == mon; core.store().append("Specials", [{"id": ep, "kind": "short", "ts": core.iso(now), "yt_id": "v" + ep, "status": "POSTED", "views_7d": views}])
        else: st["wasted"] += len(doors.bought) - b0; note(f"Short {nth}: stood still")
        return True
    last = None; stops = []
    for d in range(int(E("START", 1)), days + 1):
        now = doors.now[0] = T(f"2027-{mon:02d}-{d:02d} 06:00"); OB.forget(); G.keeps_write(); FCT._money(now); RP.CACHE.clear(); book(E("OTHER", 680) / days, "", "the month's other lines")
        if CF.room(now): film(now); last = d
        else:
            no = ("month's count" if CF.begun(now) >= G.comic_month() else "week's pace" if sum(1 for _r, q in CF.papers() if now - core.parse_iso(q["begun"]) < dt.timedelta(days=7)) >= CF.week_most(now) else "facts.held" if FCT.held(now) else "machine" if not PA.affordable() else "money for no more film" if G.films_now(now) <= 0 else "another door"); note("no film: " + no)
            if no not in stops and no != "week's pace":
                stops.append(no); n = 1; u_ = G.unit_shorts(n, now); price = G.long_price() - min(G.stories_free(n, now), 1) * G.story_inr(); machine = PA.month_inr(1, u_); room = G.production_room_inr()
                print("ZZSTOP", os.environ.get("LAB"), f"{now:%d %b}", "film", st["films"] + 1, "is stopped by:", no, "| rupees free", round(room), "the next film", round(price), "its Shorts", round(G.units_inr(1, now)), "its machine", round(machine), "reserve", round(S("MONTH_RESERVE_INR", float)), "| Shorts made", st["first"], st["second"])
        now = doors.now[0] = T(f"2027-{mon:02d}-{d:02d} 18:00"); seen = []
        left_ = days - d + 1; print("ZZDAY", d, "films", made_n[0], "n", G.long_kept(now), "owed", G.long_kept(now, pace=False), "pace left", G._pace_left(now, left_), "held", bool(FCT.held(now)), "free", round(G.production_room_inr()), "price", round(G.long_price()), "shorts1", round(G.units_inr(1, now)), "machine1", round(PA.month_inr(1, G.unit_shorts(1, now))), "usd", tuple(round(x, 1) for x in PA.month_usd_left()), "made", st["first"], st["second"])
        for _ in range(int(E("SHORTS_A_DAY", 1)) + 3):
            lid = SC.due(now, but=tuple(seen))
            if not lid: break
            m0 = st["first"] + st["second"]
            if not short(lid, now): seen.append(lid)
            if st["first"] + st["second"] > m0: break      # one Short a day for the whole channel
    now = doors.now[0]; print("ZZSUM", os.environ.get("LAB"), "month", mon, "films made", st["films"], "public", st["public"], "refused", st["refused"], "Shorts out in the month", st["out"], "lost", st["lost"], "first Shorts", st["first"], "second Shorts", st["second"], "wasted", st["wasted"], "Rs left", round(G.cap_inr() - G.own_spend_inr(now)), "card USD", round(max(0.0, FM.used_usd() - 30.0), 1), "= Rs", round(max(0.0, FM.used_usd() - 30.0) * S("USD_INR", float)), "limit", S("FREE_MOTION_LIMIT_USD"), "machine USD", round(FM.used_usd(), 1), "last film on day", last, "pace", CF.week_most(now), "why", why)
    print("ZZCOST", os.environ.get("LAB"), "a film with its Shorts", [round(CF._had(f)) for f in spent])



# Job 113: the changed functions of whatifs/comicfilm.py as they must read when this tree is joined with try/stopfix1-01051816 (4f51b7fd)

Whole functions, ready to paste. Where a function is the same in both trees but for job 113, the text below is the joined one. What the second tree adds
(nextpaper.order, a film killed halfway first, the stop rule in _its_turn_again and week_most) is kept word for word; job 113 adds only the lines marked job 113.

- _again_due: the second tree's, with the job 113 line AFTER its killed-halfway line (order: owed in begin, killed halfway, then the Part 2, then the other films laid aside).
- _ready: the second tree's (nextpaper.order, then monday.order where it imports), both wrapped in _after_hit. NOTE: this tree has whatifs/monday.py, so the join runs MON.order.
- _hit_next, _part2, _changed_at, _fresh, _after_hit, _ordered, _no_paper, _full, HOT_D, _runs, _first_over_full, _may_write: this tree's (the second tree has no Job 98 and none of these).
- write_ahead: identical in both trees but for the one line `w = _may_write(now)`.
- week_most: the second tree's, unchanged: job 113 writes nothing in it (the patch's _runs_now and _place_kept fall out).
- room and begin are NOT changed by job 113. Both trees changed room: the joined room is given at the end as a help (second tree's killed-job P line, this tree's Job 98 lines).

```python
def _again_due(now):
    """(row, its json) of the idea whose film was laid aside and whose turn has come again, the longest aside first; else None."""
    P = papers(); have = {d.get("id") for _r, d in P}; lost = {d.get("id") for _r, d in P if d.get("alive_killed")}
    if first := sorted([(r, d) for r, d in ideas(now) if d.get("laid") and d.get("kept") in lost], key=lambda x: x[1]["laid"]): return first[0]      # a film a killed job stopped has its way back: before every other
    if _part2(_hit_next() or {}): return None      # job 113: the Part 2 of a film that runs stands ready: the viewers of its part 1 are here now, a film laid aside waits one film
    back = max((t for _r, d in P if (t := parse_iso(d.get("laid_back")))), default=None)      # between two of them another film is made: a new month must not stand them all in a row
    if back and (_line() or _ready() or _ordered() or _unwritten(now)) and not any(str(r.get("short_id") or "").startswith("made") and (parse_iso(d.get("closed")) or back) > back for r, d in P): return None
    return next(iter(sorted([(r, d) for r, d in ideas(now) if d.get("laid") and d.get("kept") in have], key=lambda x: x[1]["laid"])), None)

def _ready():
    """The papers written ahead that wait for their film, the best first (nextpaper.order, 1 Jan 2027); one a running film or the desk put first goes first, before it the Part 2 of our best film (_after_hit, job 113)."""
    from whatifs import nextpaper as NP
    line = NP.order(papers(), [(r, _js(r)) for r in ST.rows(IDEA)])
    try: from whatifs import monday as MON
    except ImportError: return _after_hit(line)      # it comes by a branch of its own: until then this order stands
    return _after_hit(MON.order(line))


def _hit_next():
    """A hit's next part whose paper stands goes before the other films of the line (Job 98): nothing of theirs is lost, they are next. A Part 2 before one the desk put first (job 113)."""
    return next((d for d in sorted(_line() + _ready(), key=lambda d: not _part2(d)) if (d.get("first") or _part2(d)) and not old_paper(d)), None)

def _part2(d):
    """Job 113: does this paper go on with a film of ours, for the viewers it has now?"""
    return bool((d.get("plan") or {}).get("goes_on"))

def _changed_at():
    """Job 113: the second (14 digits) the long films' cold start last changed what a paper is made of (longcold.PAPER_CHANGES); "" = no such change stands."""
    from whatifs import longcold as LC
    return re.sub(r"\D", "", str(LC.state().get("activated") or ""))[:14] if LC.now() in LC.PAPER_CHANGES else ""

def _fresh(d, at=None):
    """Job 113: was this paper written since that change (_changed_at)? Two films with the change are what it is judged by."""
    at = _changed_at() if at is None else at; m = re.match(MARK + r"(\d{14})", str(d.get("id") or ""))
    return bool(len(at) == 14 and m and m.group(1) >= at)

def _after_hit(line):
    """Job 113: the same papers, a Part 2 before all; one written since the last change of kind right behind those put first; the others as they came."""
    at = _changed_at(); line = sorted(line, key=lambda d: not _part2(d)); new = [d for d in line if not _part2(d) and not d.get("first") and _fresh(d, at)]; rest = [d for d in line if d not in new]
    n = max((i + 1 for i, d in enumerate(rest) if _part2(d) or d.get("first")), default=0)
    return rest[:n] + new + rest[n:]


def _ordered():
    """The papers that wait for a half-price order, a Part 2 first (job 113), then the oldest."""
    return sorted(_open("ordered"), key=lambda d: not _part2(d))

def _no_paper(now):
    """"" = a paper may be written ahead now, as far as the cell, our channel, the stock and the ideas go; else why not."""
    if not S("COMIC_PAPERS_ON", bool) or S("CHANNEL_SHUT_AT"): return "off, or our channel is shut"
    if _owed(): return "a paid film waits for money: no new idea is bought"
    if _full(now) and not _may_write(now): return "the stock is full"
    if _refused_row(now): return "the last three papers were refused at the same step: one try a day until one holds"
    return "" if _unwritten() else "no idea waits"

def _full(now): return len(_line()) + len(_ready()) + len(_ordered()) >= stock_most(now)

HOT_D = 10      # job 113: so many days after it went public a hit's follow-up may be written over a full stock; later, or once its Part 2 is made, it waits for a place like any paper



def _runs(d, now):
    """Job 113: does the film this waiting idea follows ("goes_on", "hit") still run: public under HOT_D days by tab Lifetime (else since the idea was ordered), its Part 2 not made? One that names no film: as Job 98 had it. Unread = no."""
    hit = str(d.get("goes_on") or d.get("hit") or "")
    if not hit: return True
    try:
        from whatifs import lifetime as LIFE
        if any(str((x.get("plan") or {}).get("goes_on") or "") == hit and str(r.get("short_id") or "").startswith("made") for r, x in papers()): return False
        t = next((t for r in store().rows(LIFE.TAB) if str(r.get("video_key")) == hit and (t := parse_iso(r.get("published")))), None) or parse_iso(d.get("ordered"))
        return bool(t) and now - t < dt.timedelta(days=HOT_D)
    except Exception as x: log(f"comic films: whether the film {hit} still runs was not read: {scrub(x)[:120]}", "WARN"); return False

def _first_over_full(now=None):
    """Job 98: the ONE waiting idea whose paper may be written over the full stock, else None: one marked "first" (a hit's next part), a Part 2 before the others (job 113), while the film it follows runs (_runs);
    none while a paper of the line, ready or ordered carries that mark (for a Part 2: while a Part 2 waits)."""
    now = now or now_utc(); x = min((x for x in _unwritten(now) if x[1].get("first") and _runs(x[1], now)), key=lambda x: not x[1].get("goes_on"), default=None)
    return None if not x or any(_part2(d) or d.get("first") and not x[1].get("goes_on") for d in _line() + _ready() + _ordered()) else x

def _may_write(now):
    """Job 113: the waiting ideas a new paper may be written of: every one while the stock has room; over a full stock the one _first_over_full names, for the viewers of a hit do not wait for a place;
    else, once, a paper of the change of kind now on trial, while none written since the change waits."""
    w = _unwritten(now)
    if not _full(now): return w
    if x := _first_over_full(now): return [x]
    at = _changed_at(); return w if at and not any(_fresh(d, at) for r, d in papers() if not str(r.get("short_id") or "").strip() and d.get("step") in AHEAD_STEPS) else []

def write_ahead(now=None):
    """Papers are written ahead and kept (step "ready") while fewer than stock_most() finished or ordered papers wait and an idea waits (cell COMIC_PAPERS_ON, also while COMIC_ON is FALSE): on the free Claude credit
    (finance.wide_run, lane "story", as the stories ahead are); with COMIC_ON TRUE also from the month's money, if its door says yes. One new paper a visit; on the month's money its Claude steps are ordered
    at half price (step "ordered"), and every visit takes every such paper on and waits once for all their orders (models.visit_wait_s). Never raises."""
    from whatifs import comicwrite as CW, models as M
    from whatifs.org import finance as FIN
    now = now or now_utc(); none = lambda why: {"written": 0, "why": why}
    from whatifs import papermend as PMD; PMD.visit(now)      # 1 Jan 2027: the desk's picture orders for the papers that wait; free, never raises
    try:
        if not S("COMIC_PAPERS_ON", bool) or S("CHANNEL_SHUT_AT"): return none(_no_paper(now))
        if off := method_off(): log(f"comic films: no paper is written ahead: {off}", "WARN"); return none(off)
        credit = lambda role, prompt, **kw: CW._door("story_reader" if role == "gem_pro" else role, prompt, **kw)      # the credit pays Claude alone
        if (head := next(iter(_ready()), None)) and old_paper(head) and FIN.wide_open(now, "story"): _give_back(head, old_paper(head), now)      # the next in line is of the old method: written anew on the free credit, before its turn
        for d in _ordered():
            if old_paper(d): _give_back(d, old_paper(d), now)
        half = _picked_up()
        if half and old_paper(half): _give_back(half, old_paper(half), now); half = None
        done, seen, why = [], {}, ""
        due = _due_soon(now) and not _ready() and not _line()      # no finished paper and a film due: the paper nearest to it at the full price
        def go(p, **kw):
            seen.setdefault(p["id"], (p, kw.get("urgent", False)))
            try: got = _go_on(p, now, credit, **kw)
            except Exception as x:
                if kw.get("half") or kw.get("idea"): raise
                got = f"{type(x).__name__}: {scrub(x)[:200]}"; log(f"comic film {p['id']}: this visit did not take it on: {got}", "WARN", p["id"])      # it holds no other paper up
            if got == "ready": done.append(p["id"])
            return got
        waiting = _ordered() + [d for d in _ready() if d.get("mending") and not _film_due_next(d, now)]
        if half: why = go(half, half=True, urgent=due)
        for p in waiting:
            first = bool(_ready()) and p["id"] == _ready()[0]["id"]
            why = go(p, urgent=_due_soon(now) and not _line() if first else due and not half and p is waiting[0])
        if not half and not (due and waiting):
            why = _no_paper(now)
            if not why: w = _may_write(now); new = _paper(w, now, ahead=True); why = go(new, idea=_its(w, new), urgent=due)
            else:
                old = _old_law(now)
                if old:
                    status, _ = FIN.wide_run("story", relaw_inr(), lambda: _relaw(old, _wd(old), SF._back(old, _wd(old)), now, FIN.wide_id("story", now, f"{old['id']}-law"), credit), now)
                    if status != "ran" and status != "failed" and _month_mend(old, now):
                        old["own_mend"] = True
                        how = {"urgent": False, "may_spend": True, "wait_min": 0}
                        try: _relaw(old, _wd(old), SF._back(old, _wd(old)), now, how=how); seen[old["id"]] = (old, False)
                        except M.BatchLater: seen[old["id"]] = (old, False)
                        except Waits as x: return none(f"waits:{x}")
        had, tried = M.WAITED["s"], set()      # THE VISIT'S ONE WAIT: whatever is answered in it takes its paper a step on, which orders the next one
        while True:
            live = {d["id"] for d in _ordered() + [d for d in _ready() if d.get("mending")]}
            out = {fid: {r["batch_id"] for r in _orders_out(fid) if r.get("state") == "open"} - tried for fid in seen if fid in live}
            ended = M.batch_wait(set().union(*out.values()), M.visit_wait_s() - (M.WAITED["s"] - had)) if any(out.values()) else set()
            if not ended: break
            tried |= ended
            for fid, bids in out.items():
                if bids & ended: why = go(seen[fid][0], urgent=seen[fid][1])
        if done: return {"written": len(done), "id": done[0]}
        return none(why or "its orders are out")
    except Exception as x: log(f"comic films: no paper was written ahead: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return none(scrub(x)[:200])

# ---- week_most: as the second tree has it (unchanged by job 113)
def week_most(now):
    """So many films may be begun in 7 days: COMIC_WEEK_THEN only when the last three finished films passed every look at once (no mend round, not drawn again) and none that did not finished in the last 7 days.
    A film given up over its movement (_given_up) was never looked at: it neither passed nor failed, and two of them in a row hold the next ones by themselves (_brake_row)."""
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")), _alive(r) and not d.get("rounds") and not d.get("again")) for r, d in papers() if str(r.get("short_id") or "").split(":")[0] in ("made", "none") and not d.get("unmoved")), key=lambda x: x[0])
    fast = len(done) >= 3 and all(ok for _t, ok in done[-3:]) and all(ok for t, ok in done if now - t < dt.timedelta(days=7))
    return S("COMIC_WEEK_THEN", int) if fast else S("COMIC_WEEK_FIRST", int)

# ---- room: NOT changed by job 113; joined text of both trees, for the joiner
def room(now):
    """May one more film be begun: inside the month's count and the week's pace, and not while the money used is ahead of the days (facts.held). One given up frees its place in the week; two given up in a row do not: whatever refuses them may refuse every film, and each is paid."""
    from whatifs import facts as FCT, governor as G
    P = [x for x in papers() if not (x[1].get("alive_killed") and str(x[0].get("short_id") or "").startswith("none"))]      # a film a killed job stopped holds nobody's place: it is no film that was refused
    done = sorted(((parse_iso(d.get("closed")) or parse_iso(r.get("ts")) or now, str(r.get("short_id")).startswith("none")) for r, d in P if str(r.get("short_id") or "").split(":")[0] in ("made", "none")), key=lambda x: x[0])
    row = len(done) > 1 and all(no for _t, no in done[-2:])
    week = sum(1 for r, d in P if (_alive(r) or row and str(r.get("short_id") or "").startswith("none")) and (t := parse_iso(d.get("begun") or r.get("ts"))) and now - t < dt.timedelta(days=7))
    from whatifs import paintalive as PA
    if _brake_row(P, now) and any(d.get("step") not in AHEAD_STEPS and not str(r.get("short_id") or "").startswith(("refused", "gaveway", "anew", "broken")) and (t := parse_iso(d.get("begun") or r.get("ts"))) and now - t < dt.timedelta(days=7) for r, d in P): return False
    if begun(now) >= G.comic_month() > 0:      # Job 98: in a full month ONE film more, a hit's next part, where the money carries it: the number is no ceiling for it, the money is
        if _owed() or _again_due(now) or not _first_next(now) or any(d.get("above") and (t := parse_iso(d.get("begun") or r.get("ts"))) and (t.year, t.month) == (now.year, now.month) for r, d in P): return False
        return week < week_most(now) and not FCT.held(now) and not _full_by_hand() and not _voice_rest(now) and (not S("PAINTED_ON", bool) or PA.affordable()) and G.one_more_film(now) and not _our_stop(now)
    if begun(now) == G.comic_month() - 1 and now.day < LAST_PLACE_DAY and not _first_next(now): return False      # Job 98: until the 25th the month's last place is kept for a hit's next part
    return begun(now) < G.comic_month() and week < week_most(now) and not FCT.held(now) and not _full_by_hand() and not _voice_rest(now) and (not S("PAINTED_ON", bool) or PA.affordable()) and (not G.long_first() or G.films_now(now) > 0) and not _our_stop(now)      # never one the money, fal's purse and the machine cannot carry whole
```

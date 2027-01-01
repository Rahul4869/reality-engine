"""A long film a person made and put on YouTube by hand, entered in the pipeline's own memory: it is followed, linked, learned from and goes on in a second part like every other film of ours. See docs/CURRENT/SYSTEM.md."""
# python -m whatifs.cli handfilm check <record> | enter <record> <YouTube id> | undo <name>
# <record> = a JSON file OUTSIDE this public repository, or the name under which the desk laid it on tab Stories (tools/paper_rows.py handfilm <name> <file>: the pipeline's Drive key opens only what it made itself).
# Nothing of the story is ever printed. Money: no row of Cost_Log is written and no cell is moved; the film takes none of the pipeline's places in its month (governor.by_hand, comicfilm.begun). Nothing is deleted: undo sets its rows aside.
import datetime as dt, json, os, re
from whatifs.core import WORK, iso, log, now_utc, parse_iso, set_setting, store

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAID, DONE, ASIDE = "handfilm", "handfilmdone", "handfilmundone"      # kinds of rows on tab Stories: the record as it was laid, what was entered, what was set aside
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
NAME = re.compile(r"[a-z0-9]{2,24}")
BY_HAND = "by hand"
LENGTH_OFF_S = 3      # YouTube gives whole seconds: a video further off the record's length is another one (a Short of ours is public and among our uploads too)


def _one(v): return " ".join(str(v or "").split())


def load(where):
    """The record: a file outside the repository, or the desk's rows on tab Stories."""
    from whatifs import storyshort as ST
    where = str(where or "")
    if os.path.isfile(where):
        if os.path.realpath(where).startswith(os.path.realpath(HOME) + os.sep): raise SystemExit("refused: this repository is public: the film's record must lie outside it")
        try:
            with open(where, encoding="utf-8") as f: return json.load(f)
        except ValueError: raise SystemExit("refused: the record is no JSON")
    try: d = ST.paper_of(LAID, where) if NAME.fullmatch(where) else None
    except ValueError as x: raise SystemExit(f"refused: {x}")
    if d is None: raise SystemExit("refused: that is neither a file nor the name of a record on tab Stories")
    return d


def faults(d):
    """What the record leaves out or says wrongly, by the names of its fields, never a word of the story. [] = it is whole."""
    from whatifs import comicidea as CI, tellkind as TK, worlds as W
    if not isinstance(d, dict): return ["the record: it is no list of fields"]
    out = []; say = lambda k, why: out.append(f"{k}: {why}"); text = lambda k, least: len(_one(d.get(k))) >= least
    if not NAME.fullmatch(str(d.get("name") or "")): say("name", "2 to 24 small letters or digits")
    if not text("title", 5) or len(_one(d.get("title"))) > 100: say("title", "5 to 100 letters")
    if not parse_iso(d.get("public_at")): say("public_at", "the hour it went public, like 2027-01-01T16:00:00Z")
    if d.get("begun") and not parse_iso(d["begun"]): say("begun", "an hour like public_at")
    if not text("telling", 600): say("telling", "the whole story as it is told, 600 letters or more")
    if not text("wish", 5): say("wish", "missing")
    if not text("rule", 5): say("rule", "missing")
    P = d.get("people"); P = P if isinstance(P, list) else []
    if not P or not all(isinstance(q, dict) and _one(q.get("name")) and q.get("sex") in ("he", "she", "it", "") for q in P): say("people", "each with name, sex (he, she) and want")
    if not TK.name(d.get("tell_kind")): say("tell_kind", "no kind of film the pipeline knows")
    plan = d.get("plan") if isinstance(d.get("plan"), dict) else {}
    for k, known in (("world", W.names()), ("form", W.FORMS), ("engine", CI.ENGINES), ("palette", CI.PALETTES), ("opening", CI.OPENINGS), ("ending", CI.ENDINGS)):
        if plan.get(k) not in known: say(f"plan.{k}", "one of " + ", ".join(known))
    try: sec = float(d.get("seconds") or 0)
    except (TypeError, ValueError): sec = 0.0
    if not 60 <= sec <= 7200: say("seconds", "the film's length")
    L = d.get("lines"); L = L if isinstance(L, list) else []; was = 0.0
    if len(L) < 2: say("lines", "each spoken line with who, say, t0 and t1")
    for i, l in enumerate(L):
        try: a, b = float(l["t0"]), float(l["t1"]); ok = bool(_one(l.get("say"))) and was - 0.05 <= a < b <= sec + 0.5
        except (KeyError, TypeError, ValueError, AttributeError): ok = False
        if not ok: say(f"lines {i + 1}", "say, t0 and t1 in the film's order, inside its length"); break
        was = b
    if not (isinstance(d.get("covers"), list) and d["covers"] and all(isinstance(x, str) for x in d["covers"])): say("covers", "the words of each cover, the one that is up first")
    if not all(isinstance(x, str) and 5 <= len(x) <= 100 for x in d.get("more_titles") or []): say("more_titles", "spare titles of 5 to 100 letters")
    return out


def _clock(lines):
    """The voices' clock as comicfilm keeps it: {"lines": [{"first", "last"}], "words": [{"w", "t0", "t1"}]}; inside a line the words share its seconds by their letters."""
    W, L = [], []
    for l in lines:
        ws = _one(l["say"]).split(); a, b = float(l["t0"]), float(l["t1"]); all_ = sum(len(w) + 1 for w in ws); t = a; L.append({"first": len(W), "last": len(W) + len(ws) - 1})
        for w in ws: step = (b - a) * (len(w) + 1) / all_; W.append({"w": w, "t0": round(t, 3), "t1": round(t + step, 3)}); t += step
    return {"lines": L, "words": W}


def fid_of(d): from whatifs import comicfilm as CF; return f"{CF.MARK}{parse_iso(d['public_at']):%Y%m%d%H%M%S}"


def _done(name):
    from whatifs import storyshort as ST
    r = next((r for r in ST.rows(DONE) if r.get("id") == str(name)), None)
    return json.loads(r["json"]) if r else None


def _parts(d, fid):
    """The film's own files, where the desk put them into the pipeline's Drive (tools/art_in.py): film_<name>.mp4, film_<name>.jpg (the cover that is up) and film_<name>-2.jpg (the second). What is there already is left as it is; what is missing is no fault. -> what was taken in now."""
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF, setplan as SPL
    name, got = d["name"], []; row = next(r for r in store().rows("Specials") if r.get("id") == fid)
    if not row.get("file") and (mp4 := CF._in_drive(f"film_{name}.mp4")):
        store().update("Specials", "id", fid, {"file": f"drive:{mp4}"}); p = next(x for _r, x in CF.papers() if x.get("id") == fid)
        SPL._row(CF.PAPER, fid, json=SPL._js(dict(p, pictures_all=0))); got.append("film")      # hourfilm._ours: it may stand in the whole story of both its parts
    one, two = (CF._in_drive(f"film_{name}{n}.jpg") for n in ("", "-2"))
    if one and two and "covers" not in SF._rows({"id": fid}):
        wd = os.path.join(WORK, f"{fid}_hand"); os.makedirs(wd, exist_ok=True)
        for x, n in ((one, 1), (two, 2)): PUB.drive_download(x, os.path.join(wd, f"cover{n}.jpg"))
        SF._store({"id": fid}, "covers", wd, ["cover1.jpg", "cover2.jpg"]); store().update("Specials", "id", fid, {"cover": f"drive:{one}"}); got.append("covers")
    _passed(fid)
    return got


def _passed(fid):
    """READ3 3: the door's verdict for the file that was taken in, written from what was checked here (the desk's own record whole, the film public on our own channel at the record's length):
    without it no other road (the film on the Facebook page) may ever take it. Once; a file that cannot be read now is asked again at the next run, and nothing stops for it."""
    from whatifs import publicdoor as DOOR, publish as PUB, release as REL
    row = next((r for r in store().rows("Specials") if r.get("id") == fid), {}); f = str(row.get("file") or "")
    if not f.startswith("drive:") or DOOR.verdict(fid)[0] != "void": return      # a pass stands, and a written no is never turned here
    try:
        wd = os.path.join(WORK, f"{fid}_hand"); os.makedirs(wd, exist_ok=True); path = PUB.drive_download(f[6:], os.path.join(wd, "film.mp4"))
        DOOR.record(fid, "pass", {"why": "made and checked by the desk by hand; handfilm checked its record whole and that it is public on our own channel at its length", "by": "handfilm"}, REL.sha(path))
    except Exception as x: log(f"long film {fid}: its file was not read for the door's verdict ({type(x).__name__}): asked again at the next run", "WARN", fid)


def _own_up(d, fid, vid, at):
    """His first comment stands under it: the pipeline writes no second one, and the next film takes the next turn (ladder.next_turn)."""
    if not d.get("first_comment"): return
    from whatifs import ladder as LAD
    set_setting("OWN_COMMENT_STATE", json.dumps((LAD._own_state() + [{"short": fid, "yt": vid, "cid": BY_HAND, "at": at, "link": "", "long": fid, "turn": "dare"}])[-LAD.OWN_KEEP:]))


def _ours_public(vid, seconds):
    from whatifs import publish as PUB
    if vid not in {str(u[0]) for u in PUB.uploads()}: raise SystemExit("refused: that id is not among the last 50 uploads of the channel the pipeline is signed in to")
    if PUB.yt_status(vid) != "public": raise SystemExit("refused: the film is not public on YouTube yet")
    long = PUB.yt_duration_s(vid)
    if long is None: raise SystemExit("refused: YouTube did not say the video's length: start it once more")
    if abs(long - float(seconds)) > LENGTH_OFF_S: raise SystemExit(f"refused: that video is not as long as the film ({long:.0f} s, the record says {float(seconds):.0f} s): it is another video of ours")


def enter(where, vid, now=None):
    """Writes the film's rows, each once. The same film again: nothing is written over; only files that lie in the Drive by now are taken in. A job cut off in the middle: the next one ends it."""
    from whatifs import clickrules as CK, comicfilm as CF, flowplan as FP, ladder as LAD, setfilm as SF, setplan as SPL
    from whatifs.org import learning as LRN
    now = now or now_utc(); d = load(where); vid = str(vid or "")
    if not YT_ID.fullmatch(vid): raise SystemExit("refused: a YouTube id has 11 letters, digits, - or _")
    if bad := faults(d): raise SystemExit("refused, the record is not whole:\n" + "\n".join(bad))
    fid, at, title = fid_of(d), parse_iso(d["public_at"]), _one(d["title"]); rows = store().rows("Specials"); had = _done(d["name"])
    if had and (had["id"], had["yt"]) == (fid, vid) and any(str(r.get("id")) == fid for r in rows):
        if not any(str(a.get("short")) == fid for a in LAD._own_state()): _own_up(d, fid, vid, iso(at))      # a job cut off after the last row: the pipeline would write a second first comment
        return {"ok": True, "id": fid, "stood": True, "parts": _parts(d, fid)}
    if had and (had["id"], had["yt"]) != (fid, vid) or any(str(r.get("yt_id") or "") == vid or str(r.get("id")) == fid for r in rows): raise SystemExit("refused: a film of this name, id or YouTube id stands already: nothing was written")
    if any(_one(r.get("title")).lower() == title.lower() for r in rows if r.get("kind") == SF.KIND): raise SystemExit("refused: a film of this title is on record: nothing was written")
    if at > now: raise SystemExit("refused: it is not public before the hour its record names")
    _ours_public(vid, d["seconds"])
    lines = [{**{k: v for k, v in l.items() if k not in ("t0", "t1")}, "say": _one(l["say"])} for l in d["lines"]]; clock = _clock(d["lines"]); sec = round(float(d["seconds"]), 1); hour = iso(at)
    plan = {"title": title, "wish": _one(d["wish"]), "tell_kind": d["tell_kind"], **{k: v for k, v in d["plan"].items() if v}}
    paper = {k: d[k] for k in ("telling", "people", "rule", "tell_kind", "dare", "mirror", "send_on", "gives_up") if d.get(k)}; covers = [_one(x) for x in d["covers"]]
    seen = [q for q in d["people"] if all(_one(q.get(k)) for k in ("called", "look", "clothes"))]; paper["people"] = [{k: q[k] for k in ("name", "sex", "want") if q.get(k)} for q in d["people"]]
    script = {"title": title, "paper": paper, "lines": lines, "rows": [], "chapters": d.get("chapters") or [], "plan": plan, "drawer": "hand", "painted": {"by": "hand", "sheets": [], "fields": {}, **({"flow": {"people": FP.people_of(seen), "scenes": []}} if seen else {})}}      # its people as they were drawn: a Part 2 draws them so again (flowplan.part1_pages); no plans and no sheets of ours: no Short is drawn from it (scenecut._painted)
    p = {"id": fid, "title": title, "idea": "", "plan": plan, "tell_kind": d["tell_kind"], "opened": lines[0]["say"][:200], "step": "made", "jobs": 0, "rounds": 0, "seconds": sec, "by_person": True, "begun": iso(parse_iso(d.get("begun")) or at), "closed": hour}      # never "hand": a film with it stays private (comicfilm.stays_private)
    rec = {**CF.short_rec(p, plan, script), **{k: plan[k] for k in ("world", "form", "new_world", "promise") if plan.get(k)}, "by_person": True, "thumbnails": len(covers), **({"more_titles": d["more_titles"]} if d.get("more_titles") else {})}
    rec = SPL._js(rec)
    if '"painted"' in rec: raise SystemExit("refused: the record says painted: the pipeline's own first film would go public unseen (comicfilm._first_painted)")
    wd = os.path.join(WORK, f"{fid}_hand"); os.makedirs(wd, exist_ok=True)
    for n, x in (("script.json", script), ("comic.json", {"clock": clock, "seconds": sec, "more_titles": d.get("more_titles") or [], "covers": covers, "by_person": True, "parts": f"film_{d['name']}.*"})):
        with open(os.path.join(wd, n), "w", encoding="utf-8", newline="\n") as f: json.dump(x, f)
    SPL._row(DONE, d["name"], now, title=title, json=SPL._js({"id": fid, "yt": vid, "at": iso(now)}))      # first: a job cut off in the middle can be taken back whole
    SF._store({"id": fid}, "rec", wd, ["script.json", "comic.json"])
    SPL._row(CF.REC, fid, at, json=rec)
    SPL._row(CF.PAPER, fid, at, short_id=f"made: {fid}", title=title, json=SPL._js(p))
    SPL._row(CF.SENDS, f"{fid}|send", at, json=SPL._js({"at": hour}))
    CK.note(fid, at, vid=vid, posted=hour, title=CK.title_features(title), title_faults=CK.title_faults(title), order={k: {"words": w} for k, w in zip("ab", covers)}, more_titles=d.get("more_titles") or [])
    heard = CF.line_units(lines, clock)
    store().append("Specials", [{"ts": hour, "id": fid, "kind": SF.KIND, "format": CF.FORMAT, "title": title, "status": "POSTED", "yt_id": vid, "premise": plan["wish"][:300], "sec": sec, "hook": re.split(r"(?<=[.?!])\s+", lines[0]["say"])[0], "slate": f"hand:{d['name']}",
                                 "script": "\n".join(l["say"] for l in lines)[:40000], "line_map": json.dumps(LRN.line_map(heard, []), separators=(",", ":")), "made": hour}])      # last: from this row on it is one of our films
    _own_up(d, fid, vid, hour); parts = _parts(d, fid)
    log(f"long film {fid}: made and put up by hand, entered: {len(lines)} lines, {sec:.0f} s, its files taken in: {', '.join(parts) or 'none'}", "INFO", fid)
    return {"ok": True, "id": fid, "parts": parts}


def undo(name, now=None):
    """Its rows are set aside (another kind, another id), none is deleted. Not once the pipeline has built on it."""
    from whatifs import clickrules as CK, comicfilm as CF, ladder as LAD, lifetime as LIFE, scenecut as SC, setfilm as SF, storyshort as ST
    now = now or now_utc(); name = str(name or ""); had = _done(name)
    if not had: raise SystemExit("refused: that film does not stand among those entered by hand")
    fid = had["id"]
    if any(fid in (d.get("goes_on"), d.get("hit")) for _r, d in [(r, CF._js(r)) for r in ST.rows(CF.IDEA)]) or (st := SC._state(fid))["now"] or st["made"]: raise SystemExit("refused: the pipeline has built on it already (a film that goes on from it, or a Short of it)")
    stamp = f"undone {now:%Y%m%d%H%M%S}"; n = 0
    if store().update("Specials", "id", fid, {"id": f"{fid} {stamp}", "kind": ASIDE, "status": "UNDONE", "yt_id": "", "slate": f"{stamp} {had['yt']}"}): n += 1      # first: from here on it is none of our films
    for kind, ids in ((SF.MADE, [f"{fid}|{w}" for w in SF._rows({"id": fid})]), (CF.REC, [fid]), (CF.PAPER, [fid]), (CF.SENDS, [f"{fid}|send"]), (CK.ROW, [fid]), (DONE, [name])):
        for i in ids: n += bool(store().update_where(ST.TAB, {"kind": kind, "id": i}, {"kind": ASIDE, "id": f"{kind} {i} {stamp}"}))
    n += bool(store().update_where(LIFE.TAB, {"video_key": fid, "yt_id": had["yt"]}, {"video_key": f"{fid} {stamp}", "yt_id": f"{had['yt']} {stamp}", "kind": ASIDE, "closed": iso(now)}))      # else the views of a wrong video stand under the film for good
    keep = [a for a in LAD._own_state() if not (a.get("short") == fid and a.get("cid") == BY_HAND)]
    if len(keep) != len(LAD._own_state()): set_setting("OWN_COMMENT_STATE", json.dumps(keep))
    log(f"long film {fid}: entered by hand and taken back: {n} rows set aside", "INFO", fid); return {"ok": True, "id": fid, "rows": n}


def _hour(fid): from whatifs import comicfilm as CF; return parse_iso(CF.hours().get(fid))


def main(args):
    """The command. It prints ids and counts, never a word of the story."""
    what, *rest = [*args, ""]; rest = [x for x in rest if x]
    if what == "check" and len(rest) == 1:
        d = load(rest[0]); bad = faults(d)
        if bad: raise SystemExit("the record is not whole:\n" + "\n".join(bad))
        print(f"the record is whole: {len(d['lines'])} lines, {len(d['people'])} people, id {fid_of(d)}"); return
    if what == "enter" and len(rest) == 2:
        got = enter(*rest); print(f"{got['id']}: {'it stood already, nothing was written over' if got.get('stood') else 'entered'}; files taken in: {', '.join(got['parts']) or 'none'}")
        from whatifs import lifetime as LIFE
        if LIFE.old(_hour(got["id"])): print("BUT the cell JUDGE_FROM is later than its hour: until the desk moves it back this film teaches nothing and gets no second part")
        return
    if what == "undo" and len(rest) == 1: got = undo(rest[0]); print(f"{got['id']}: taken back, {got['rows']} rows set aside"); return
    raise SystemExit("handfilm check <record> | enter <record> <YouTube id> | undo <name>")

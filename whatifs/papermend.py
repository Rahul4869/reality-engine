"""THE MEND OF A WRITTEN PAPER (1 Jan 2027): picture orders laid by the desk on tab Stories replace the written ones before a film's voices are ordered; asks no model, costs nothing, stops no film. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import copy, datetime as dt, hashlib, json, os, re, tempfile

from whatifs.core import S, log, now_utc, parse_iso, quiet, scrub, store

KIND = "papermend"      # tab Stories: id = the film's, json = {"lines": {"246": {"seen": "..."}}}, the lines counted from 0 as in the paper; an empty note = not done yet
SEEN_LETTERS = 200      # the director hears so many letters of an order (flowplan._facts): the rest would be lost without a word
WORDS_LEAST = 4
NEGATIVE = re.compile(r"\b(?:no|not|nobody|nothing|never|none|without|neither|nor|cannot|\w+n['\u2019]t)\b", re.I)      # the film model paints whatever is named, also after these (flowplan.ORDER)
BEHIND = re.compile(r"\bfrom behind\b(?!\s+(?:the|a|an|his|her|its|their|\w+['\u2019]s)\b)", re.I)      # a person seen so has no face (flowplan.ORDER); "from behind the wall" is a way he comes
ASKS_D = 2             # so many days a row opens the hourly job by itself (its ts): one that can never be done opens no job for ever; the film's own job still does it
CELL = 48000            # setplan._row's own limit


def on():
    try: return bool(S("PAPERMEND_ON", bool))
    except Exception: return False


def _say(line): return hashlib.sha256(" ".join(str(line.get("say") or "").split()).encode()).hexdigest()[:12]


def _risky(text):
    from whatifs import packaging as PKG, storyshort as ST
    return set(PKG.ad_risk(text)) | {m.group(0).lower() for m in ST.UNSAFE_PICTURE.finditer(ST.HARMLESS.sub("", text))}


def faults(new, lines):
    """[why] an order cannot stand; [] = it can. The length of a written order (comicwrite), what is never painted (paintplan), the director's rules (flowplan), and no word that costs adverts which the paper itself does not use already."""
    from whatifs import comicwrite as CW, paintplan as PP
    if not isinstance(new, str): return ["it is no text"]
    t = " ".join(new.split()); F = []
    if len(t.split()) < WORDS_LEAST: F.append(f"it has under {WORDS_LEAST} words")
    if len(t.split()) > CW.SEEN_MOST: F.append(f"it has {len(t.split())} words, over {CW.SEEN_MOST}")
    if len(t) > SEEN_LETTERS: F.append(f"it has {len(t)} letters, over {SEEN_LETTERS}: the director would not hear its end")
    F += PP._forbidden(t)
    if m := NEGATIVE.search(t): F.append(f"it says '{m.group(0).lower()}': whatever is named is painted, so say only what is seen")
    if BEHIND.search(t): F.append("somebody is shown from behind: faces are seen")
    if fresh := _risky(t) - set().union(*(_risky(str(l.get("seen") or "")) for l in lines)): F.append(f"a word that costs adverts and that this paper does not use: {', '.join(sorted(fresh))}")
    return F


def mended(script, asked):
    """(the script with its new orders, {line: {"was", "say"}} changed, {line: why} refused). Only the field "seen" of a line that is there changes; the script given stays as it is."""
    out = copy.deepcopy(script); lines = out.get("lines") or []; changed, refused = {}, {}
    if not isinstance(asked, dict) or not asked: return out, changed, {"": 'the row has no {"lines": {"0": {"seen": "..."}}}'}
    for k, x in asked.items():
        k = str(k).strip()
        if not re.fullmatch(r"[0-9]{1,4}", k) or int(k) >= len(lines): refused[k[:12]] = "the paper has no such line"; continue
        k = str(int(k)); line = lines[int(k)]
        if not isinstance(x, dict) or set(x) != {"seen"}: refused[k] = "only the picture order (seen) of a line may change"; continue
        if F := faults(x["seen"], script["lines"]): refused[k] = "; ".join(F); continue
        new = " ".join(x["seen"].split())
        if new != line.get("seen"): changed[k] = {"was": str(line.get("seen") or ""), "say": _say(line)}; line["seen"] = new
        else: changed[k] = {"say": _say(line)}      # a job that was killed before it marked the row had done it
    return out, changed, refused


def again(script, d):
    """An order of a row that is done, put into a paper that was made anew from its older writing since (comicfilm._relaw): only where the very same words are said and the very same old order stands again. How many."""
    n = 0; done = (d.get("done") or {}).get("changed") if isinstance(d.get("done"), dict) else None
    for k, x in (done if isinstance(done, dict) else {}).items():
        lines = script.get("lines") or []; new = ((d.get("lines") or {}).get(k) or {}).get("seen")
        if new and x.get("was") and str(k).isdigit() and int(k) < len(lines) and _say(lines[int(k)]) == x.get("say") and lines[int(k)].get("seen") == x["was"]: lines[int(k)]["seen"] = " ".join(new.split()); n += 1
    return n


def _rows(fid=""):
    from whatifs import storyshort as ST
    return [r for r in ST.rows(KIND) if not fid or str(r.get("id") or "").strip() == fid]


def _open(r): return not str(r.get("note") or "").strip()


def _read(r):
    try: d = json.loads(r.get("json") or ""); return d if isinstance(d, dict) else None
    except (TypeError, ValueError): return None


def _mark(r, note, d=None):
    """The row's own answer. The first open row of this film with these very words is meant: a second one keeps its turn."""
    from whatifs import storyshort as ST
    new = {"note": note[:4000]}
    if d is not None:
        text = json.dumps(d, separators=(",", ":"))
        if len(text) > CELL: text = json.dumps(dict(d, done=dict(d["done"], changed={k: {"say": x["say"]} for k, x in d["done"]["changed"].items()})), separators=(",", ":"))
        if len(text) <= CELL: new["json"] = text
    store().update_where(ST.TAB, {"kind": KIND, "id": r.get("id"), "json": r.get("json") or "", "note": r.get("note") or ""}, new)


def _late(r, now, why): _mark(r, f"too late {now:%Y-%m-%d}: {why}. Nothing was changed.")


def _told(now, changed, refused):
    by = lambda ks: ", ".join(sorted(ks, key=lambda k: (len(k), k)))
    out = f"done {now:%Y-%m-%d}: " + (f"{len(changed)} picture order{'s' if len(changed) != 1 else ''} changed (line{'s' if len(changed) != 1 else ''} {by(changed)})" if changed else "nothing was changed")
    return out + "".join(f"; line {k} refused, its old order stays: {refused[k]}" if k else f"; refused: {refused[k]}" for k in sorted(refused, key=lambda k: (len(k), k)))


def _keep(p, script, wd):
    from whatifs import setfilm as SF
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
    SF._store(p, "script", wd, ["script.json"])


def _apply(p, script, wd, now, may=lambda: True):
    """Every row of this film on its script: the script that stands from now on. A script that is not kept in the Drive changes nothing, and the rows wait for the next job."""
    rows = [(r, _read(r)) for r in _rows(p["id"])]; new, marks = script, []
    for r, d in rows:      # what stood already comes first, then the new rows in their order
        if not _open(r) and d and str(r.get("note")).startswith("done"):
            new = copy.deepcopy(new) if new is script else new; again(new, d)
    for r, d in rows:
        if not _open(r): continue
        if d is None: marks.append((r, f"refused {now:%Y-%m-%d}: its json cannot be read. Nothing was changed.", None)); continue
        new, changed, refused = mended(new, d.get("lines")); marks.append((r, _told(now, changed, refused), dict(d, done={"day": f"{now:%Y-%m-%d}", "changed": changed, "refused": refused})))
    n = sum(a != b for a, b in zip(new.get("lines") or [], script.get("lines") or []))
    if n:
        if not may(): return script
        quiet(new)
        try: _keep(p, new, wd)
        except Exception:
            with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
            raise
        log(f"comic film {p['id']}: {n} picture orders of its paper are mended by the desk", "INFO", p["id"])
    for r, note, d in marks:
        try: _mark(r, note, d)
        except Exception as x: log(f"comic film {p['id']}: a mend of its paper was not marked as done ({type(x).__name__})", "WARN", p["id"])      # done again by the next job: the same orders, no harm
    return new if n else script


def _voiced(have): return any(re.fullmatch(r"voice\d*", str(k)) for k in have or ())


def at_film(p, script, wd, have, now=None):
    """The script this film goes on with (comicfilm.make, right before its voices are ordered). Never raises: whatever goes wrong, the film goes on with the orders it has."""
    try:
        if not on(): return script
        now = now or now_utc()
        if _voiced(have):
            for r in _rows(p["id"]):
                if _open(r): _late(r, now, "the voices of this film are ordered already")
            return script
        return _apply(p, script, wd, now) if _rows(p["id"]) else script
    except Exception as x:
        log(f"comic film {p.get('id')}: the mend of its paper was not done, it goes on as it is written ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p.get("id")); return script


def due(now=None):
    """Does an order lie here for a paper that waits (comicfilm.ahead_due: the hourly job is opened for it)? Free, writes nothing, never raises."""
    from whatifs import comicfilm as CF
    try:
        if not on(): return False
        now = now or now_utc(); ready = {str(r.get("id")) for r, d in CF.papers() if d.get("step") == "ready" and not d.get("mending") and not str(r.get("short_id") or "").strip()}
        return any(_open(r) and str(r.get("id") or "").strip() in ready and (t := parse_iso(r.get("ts"))) and now - t < dt.timedelta(days=ASKS_D) for r in _rows())
    except Exception as x: log(f"the mends of the waiting papers were not counted ({type(x).__name__}: {scrub(x)[:120]})", "WARN"); return False


def visit(now=None):
    """The waiting papers, before their films begin (comicfilm.write_ahead): so the desk reads the answer on the row early. A film's own job does it again if need be. Never raises."""
    from whatifs import comicfilm as CF, setfilm as SF
    try:
        if not on(): return
        now = now or now_utc(); papers = {str(r.get("id")): (r, d) for r, d in CF.papers()}
        for fid in dict.fromkeys(str(r.get("id") or "").strip() for r in _rows() if _open(r)):
            try:
                rows = [r for r in _rows(fid) if _open(r)]; row, p = papers.get(fid, (None, None)); had = SF._rows(p) if p and p.get("id") else {}
                if row is None: why = "no paper has this id"
                elif str(row.get("short_id") or "").strip(): why = "this film is made or closed"
                elif _voiced(had): why = "the voices of this film are ordered already"
                else: why = ""
                if why:
                    for r in rows: _late(r, now, why) if row is not None else _mark(r, f"refused {now:%Y-%m-%d}: {why}. Nothing was changed.")
                    continue
                if p.get("step") != "ready" or p.get("mending") or "script" not in had: continue      # it is written or mended now, or its film has begun: its own job does it
                with CF._waiting(fid), tempfile.TemporaryDirectory() as wd:
                    SF._back(p, wd, "script")
                    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
                    _apply(p, script, wd, now, may=lambda: not CF._taken(fid))
            except Exception as x: log(f"comic film {fid}: the mend of its waiting paper was not done this time ({type(x).__name__}: {scrub(x)[:120]})", "WARN", fid)
    except Exception as x: log(f"the mends of the waiting papers were not read ({type(x).__name__}: {scrub(x)[:120]})", "WARN")

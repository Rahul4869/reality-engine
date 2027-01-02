"""WHAT A FILM HAS FROM A WORSE WAY THAN OUR BEST: one plain line a kind on the film's record, named on the weekly card. See docs/CURRENT/SYSTEM.md."""
# Nothing is bought and nothing is decided here: the makers say what they did (note, or a mark on the thing made) and this reads it. The second tries stand with their makers
# (paintalive.step, paintfilm._sheets_again and _safe_again and covers, comicfilm._voiced_again, paintbuy._enlarge); the stops stay where they were.
import datetime as dt
import re

from whatifs.core import S, log, scrub, iso, now_utc, parse_iso, store

CARD_DAYS = 7                 # the weekly card names the films of so many days
NAMED_MOST = 6                # so many scenes are named one by one; more are counted

# kind -> the line of the film's record and of the weekly card; {at} = its scenes, {n} = how many, {what} = the names. The order here is the order of the lines.
SAY = {
    "still": "{at}: only a camera move",
    "beside": "{at}: the moving picture of the scene beside it is shown in place of its own",
    "part": "{at}: only the good part of its moving picture, played slower",
    "soft": "{at}: its moving picture is less sharp than usual",
    "plain": "{at}: a simple stand-in picture, the planned one could not be drawn",
    "code_list": "the list of pictures to paint was made by code, not by the scene director",
    "painter": "{n} painted page{s} by the second painter",
    "unpainted": "{n} painted page{s} could not be painted: other pictures stand in",
    "unlooked": "{n} painted page{s} that nobody looked at",
    "small": "{n} painting{s} not enlarged: less sharp",
    "flat": "{n} picture{s} drawn flat",
    "left_out": "left out for the money: {what}",
    "master": "made without the notes of the {what} master",
    "no_kind": "its story has no kind: it was told for no viewer of its own",
    "backup": "a backup writer answered: {what}",
    "lower": "thought one step less than usual: {what}",
    "shorter": "asked again for a shorter answer: {what}",
    "cheap_voice": "spoken by the cheaper voice",
    "other_voice": "another voice speaks in place of one the seller refused ({what})",
    "music": "{n} stretch{es} of music made by code, not a played piece",
    "code_music": "its music was ordered by code, not from a composer's paper",
    "library_music": "no music of its own was made: the library's pieces serve",
    "sound": "{n} sound{s} missing",
    "unwatched": "nobody of ours looked at the finished film",
    "unjudged": "nobody judged {what}: no answer came",
    "voice_fit": "a voice does not fit: {what}",
    "cover": "the thumbnail is a still of the film with words, not a painted cover",
    "jump": "a jump of light or picture at a cut was found and not mended: {what}",
    "kit_back": "painted, not drawn in 3D as planned: {what}",
    "upload": "its {what} did not upload to YouTube",
    "short": "its Short: {what}",
}
STEP_WORDS = {"telling": "the telling", "telling_mend": "the mend of the telling", "telling_reader": "the listener", "telling_kind": "the kind of story", "openings": "the other openings", "openings_pick": "the listener of the openings", "spine": "the plot", "words": "the paper", "look": "the paper", "paint_sheets": "the picture list", "paint_shots": "the scene plan",
              "master_acting": "the acting", "master_light": "the light", "master_sound": "the sound plan", "alive": "the look at the moving pictures", "story_writer": "the writer", "story_reader": "the reader", "loud_cover": "the thumbnail's idea"}


def note(p, kind, what=""):
    """One thing made by a worse way, kept on the paper (p["worse_notes"]); said once in the log."""
    if not isinstance(p, dict) or kind not in SAY: return
    got = p.setdefault("worse_notes", {}).setdefault(kind, [])
    what = " ".join(str(what or "").split())[:120] or kind
    if what not in got:
        got.append(what); log(f"comic film {p.get('id')}: made by a worse way: {kind} {what}", "INFO", p.get("id"))


def take(p):
    """What the text calls of this film did by a worse way (models.STOOD: a backup model, less effort, a shorter answer) and what the look said of its voices onto its paper."""
    from whatifs import models as M, voicefit as VFT
    for eid in {str(p.get("id") or ""), str(p.get("ep") or "")} - {""}:
        if eid in VFT.HEARD:
            got = VFT.HEARD.pop(eid)
            for what in got or (): note(p, "voice_fit", what)
            if got is None: note(p, "unjudged", "whether each voice fits its person")
        for what in sorted(M.STOOD.get(eid) or ()):
            kind, step = what.split("|", 1); note(p, kind, STEP_WORDS.get(step, step.replace("_", " ")))


def _scenes(ns):
    ns = sorted({int(n) for n in ns})
    if len(ns) == 1: return f"scene {ns[0]}"
    if len(ns) > NAMED_MOST: return f"{len(ns)} scenes (the first is scene {ns[0]})"
    return "scenes " + ", ".join(str(n) for n in ns[:-1]) + f" and {ns[-1]}"


def _views(painted):
    """(still, beside, part, soft): the scene numbers of the views that do not move as planned."""
    from whatifs import paintalive as PA
    known = painted.get("alive")
    if not isinstance(known, dict) and PA.on(): return [], [], [], []      # the clips were not asked yet: nothing is known
    known = known if isinstance(known, dict) else {}
    clips = [c for g in ("pics", "views") for c in (known.get(g) or {}).values() if isinstance(c, dict)]
    part, soft = {c.get("pic") for c in clips if c.get("part")}, {c.get("pic") for c in clips if c.get("soft")}
    still, beside, parts, softs = [], [], [], []
    for i, _j, x in PA.views(painted.get("plans")):
        if float(x.get("secs") or 0) < PA.VIEW_LEAST_S: continue
        if not PA.moving(x): (beside if x.get("cover") else still).append(i + 1); continue
        used = {(q.get("film") or {}).get("pic") for q, _ in PA.grounds(x)} | {(q.get("film") or {}).get("pic") for q in x.get("layers") or [] if isinstance(q, dict)}
        if used & part: parts.append(i + 1)
        if used & soft: softs.append(i + 1)
    return still, beside, parts, softs


def of(p, script, sounds=()):
    """{kind: scene numbers, or names} of everything this film has from a worse way, read from what was made and from the notes on its paper."""
    from whatifs import masters as MA, paintfilm as PF, tellkind as TK
    p = p if isinstance(p, dict) else {}; script = script if isinstance(script, dict) else {}
    out = {k: list(v) for k, v in (p.get("worse_notes") or {}).items() if v}
    add = lambda kind, items: items and out.setdefault(kind, []).extend(x for x in items if x not in out.get(kind, []))
    painted = script.get("painted") if PF.is_painted(script) or isinstance(script.get("painted"), dict) else None
    if isinstance(painted, dict):
        add("plain", [i + 1 for i in painted.get("safe") or () if isinstance(i, int)])
        for kind, ns in zip(("still", "beside", "part", "soft"), _views(painted)): add(kind, ns)
        sheets = [s for s in painted.get("sheets") or () if isinstance(s, dict)]
        add("code_list", [1] if any(s.get("by_code") for s in sheets) else [])
        add("unpainted", [str(s.get("id")) for s in sheets if s.get("ready") is False and "money stop" not in str(s.get("fault"))])
        add("unlooked", [str(s.get("id")) for s in sheets if s.get("ready") and s.get("unlooked")])
        got = painted.get("masters") if isinstance(painted.get("masters"), dict) else {}
        if MA.on(): add("master", [c for c in ("acting", "light") if got.get(c + "_done") and not got.get(c)])
        if TK.on() and isinstance(script.get("paper"), dict) and not TK.of(script.get("paper")): add("no_kind", [1])
    asked = {x for x in p.get("fine_asked") or () if "|sheet|" in str(x) or "|paint" in str(x)}
    add("painter", [str(x) for x in (p.get("painted_by") or {})] + sorted(str(x) for x in asked - set(p.get("fine_bought") or ())))
    add("small", sorted(set(p.get("small_paintings") or ())))
    add("flat", list(p.get("lost") or ()))
    add("left_out", [str(x) for x in p.get("left_out") or ()])
    if (p.get("flags") or {}).get("cheap"): add("cheap_voice", [1])
    add("other_voice", [str(x) for x in p.get("voice_notes") or ()])
    add("music", [f"{t}" for t, n in sounds or () if str(n).startswith("music:") and str(n).split()[-1] == "tune"])
    add("sound", list(p.get("sounds_missing") or ()))
    if (p.get("flags") or {}).get("nosecond") or int(p.get("unread_looks") or 0) >= 2: add("unwatched", [1])
    if p.get("cover_stills"): add("cover", [1])
    add("unjudged", [JUDGED[q] for q, got in judges(p, painted).items() if got is None and q in JUDGED] + _idea_unjudged(p))
    return out


# 1 Jan 2027: no answer of a judge is never a yes. What each judge of this film said, read from what the film carries.
JUDGED = {"film:scenes": "the scene plan", "film:early": "the painted scenes before they moved"}


def judges(p, painted):
    """{badrule's question: (True = it found something, what)}, None in place of the pair = it was to be asked and gave no answer. Only judges this film reached."""
    from whatifs import earlylook as EL, supervisor as SV
    out = {}; painted = painted if isinstance(painted, dict) else {}; flows = isinstance(painted.get("flow"), dict); few = lambda xs: f"{len(xs)} found"
    if flows and SV.on() and isinstance(painted.get("supervisor"), dict):
        a = (painted.get("supervisor") or {}).get("answer"); out["film:scenes"] = (bool(a.get("mends")), few(a.get("mends") or ())) if isinstance(a, dict) else None
    if flows and EL.on() and p.get("early_done") and "early look" not in (p.get("left_out") or ()):
        weak = (p.get("early") or {}).get("weak"); out["film:early"] = (bool(weak), few(weak)) if isinstance(weak, list) else None
    if sheets := [s for s in painted.get("sheets") or () if isinstance(s, dict) and s.get("ready")]:
        again = [s for s in sheets if s.get("fault")] or _again(p); out["film:paintings"] = None if all(s.get("unlooked") for s in sheets) else (bool(again), few(again))
    known = painted.get("alive")
    if isinstance(known, dict) and (clips := [c for g in ("pics", "views") for c in (known.get(g) or {}).values() if isinstance(c, dict)]): out["film:clips"] = (bool(part := [c for c in clips if c.get("part")]), few(part))
    said = (p.get("viewer_said") or {}).get("said") or {}
    if said.get("viral") is not None: out["film:viewer"] = (said["viral"] is False, str(said.get("thing") or "no"))
    return out


def _again(p):
    from whatifs import firsttry as FT
    try: return [r for r, _d in FT._sheet_again(str(p.get("id") or ""))]
    except Exception: return []


def _idea_unjudged(p):
    """The idea's judge said nothing readable about it (comicidea.judge)."""
    if not p.get("idea"): return []
    from whatifs import comicfilm as CF
    return ["its idea"] if any(r.get("id") == p["idea"] and CF._js(r).get("unjudged") for r in CF.ST.rows(CF.IDEA)) else []


def _line(kind, items):
    n = len(items); what = ", ".join(str(x) for x in items)
    at = _scenes(items) if kind in ("still", "beside", "part", "soft", "plain") else ""
    text = SAY[kind].format(at=at, n=n, what=what, s="" if n == 1 else "s", es="" if n == 1 else "es")
    return text.encode("ascii", "replace").decode()[:240]


def lines(p, script, sounds=()):
    """The record's plain lines, one a kind; [] = everything was made as planned."""
    got = of(p, script, sounds)
    return [_line(k, got[k]) for k in SAY if got.get(k)]


def mark(p, script, sounds=()):
    """The lines onto the paper (p["worse"]), [] takes them away. Never raises: a record that cannot be read is said, and the film goes on."""
    try:
        take(p); got = lines(p, script, sounds)
        from whatifs import badrule as BR
        if p.get("id") and isinstance(script, dict): BR.film_judged(p["id"], judges(p, script.get("painted")))
    except Exception as e:
        log(f"comic film {p.get('id')}: what it has from a worse way was not read ({scrub(e)[:120]})", "WARN", p.get("id")); got = ["what was made by a worse way could not be read"]
    if got: p["worse"] = got
    else: p.pop("worse", None)
    return got


def add_to_film(fid, kind, what):
    """A worse way found after the film was closed (its upload, its Short): onto its paper's row, as it stands."""
    try:
        from whatifs import comicfilm as CF, setplan as SPL
        for r, d in CF.papers():
            if str(d.get("id")) != str(fid): continue
            note(d, kind, what); line = _line(kind, d["worse_notes"][kind])
            head = SAY[kind].split("{")[0]
            d["worse"] = [x for x in d.get("worse") or () if not x.startswith(head)] + [line]
            SPL._row(CF.PAPER, r["id"], None, json=SPL._js(d)); return
    except Exception as e: log(f"comic film {fid}: a worse way was not noted on its record ({scrub(e)[:120]})", "WARN", fid)


def drop_from_film(fid, kind):
    """What was owed has come after all (a cover or subtitles uploaded later): its line goes."""
    try:
        from whatifs import comicfilm as CF, setplan as SPL
        for r, d in CF.papers():
            if str(d.get("id")) != str(fid) or kind not in (d.get("worse_notes") or {}): continue
            d["worse_notes"].pop(kind); head = SAY[kind].split("{")[0]
            d["worse"] = [x for x in d.get("worse") or () if not x.startswith(head)]
            SPL._row(CF.PAPER, r["id"], None, json=SPL._js(d)); return
    except Exception as e: log(f"comic film {fid}: a line of its record was not taken away ({scrub(e)[:120]})", "WARN", fid)


NOBODY = "what a stranger says of it"      # comiccheck.verdict's word in "checks" for a film its one viewer gave no answer about


def films(now=None):
    """[(title, its lines)] of the films of the last CARD_DAYS days (made, given up, or in the making) that have something from a worse way, the newest first."""
    from whatifs import comicfilm as CF
    now = now or now_utc(); out = []; unseen = {str(r.get("id")) for r in store().rows("Specials") if NOBODY in str(r.get("checks") or "")}      # the door says so on the film's own row
    for r, d in CF.papers():
        when = parse_iso(d.get("closed")) or parse_iso(d.get("begun")) or parse_iso(r.get("ts"))
        if str(d.get("id")) in unseen: d = dict(d, worse=[*(d.get("worse") or ()), _line("unjudged", ["the finished film as a viewer"])])
        if not d.get("worse") or not when or not dt.timedelta(0) <= now - when + dt.timedelta(minutes=5) <= dt.timedelta(days=CARD_DAYS): continue
        out.append((when, str(d.get("title") or d.get("id")), [str(x) for x in d["worse"]]))
    return [(t, got) for _w, t, got in sorted(out, key=lambda x: x[0], reverse=True)]


def week_line(now=None):
    """The weekly card's one line, "" = every film of the week was made as planned."""
    got = films(now)
    if not got: return ""
    text = " | ".join(f"'{t}': " + "; ".join(x) for t, x in got)
    head = f"Not at our best ({len(got)} film{'' if len(got) == 1 else 's'}): "
    return head + (text if len(text) <= 200 else text[:200].rsplit(" ", 1)[0] + " ... (all in the mail)")


def week_lines(now=None):
    """The weekly mail: every film and every line, nothing cut; and while the 3D kit is on, how many films it drew and how many it gave back."""
    from whatifs import kit3d as KT
    return [*KT.week_line(now), *[f"Not at our best, '{t}': {x}." for t, got in films(now) for x in got]]

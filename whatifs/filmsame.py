"""FILMS THAT MUST NOT LOOK ALIKE (job 119, 7): a film's paper held against our last LAST films beyond its words, before any voice or picture is bought, and the record of each film. See docs/CURRENT/SYSTEM.md."""
# YouTube takes the money from channels whose stories are interchangeable. So a paper is compared, by code (Rs 0), in seven aspects with each of our last LAST films:
# its premise, who wants what from whom, its turn, its ending, its opening form, its world and its main colours. A paper that shares NEAR_AT of them with one earlier film
# goes back to its writer ONCE, before a voice or a picture is bought, with the nearest film named (firsttry: the spine's writer reads it); a second paper that is still too near
# goes on with the nearest film named on its record: no film is thrown away for a measure. comiccheck.alike (the closed words and the words) runs at the same gate.
from __future__ import annotations
import json, os

from whatifs.core import S, iso, log, scrub

LAST = 30                     # so many of our newest films are held against a new paper
NEAR_AT = 4                   # a paper shares so many of the seven aspects with one earlier film: too near
WORDS_SHARE = 0.34            # two texts of one aspect are the same when so many of their telling words are shared (storyshort.own: words cut to a stem)
ASPECTS = ("premise", "wants", "turn", "ending", "opening", "world", "colours")
KEPT = "filmsame"             # tab Stories: one row a made film, its seven aspects (json), read by the next papers


def _text(x):
    if isinstance(x, dict): return " ".join(_text(v) for v in x.values())
    if isinstance(x, (list, tuple)): return " ".join(_text(v) for v in x)
    return " ".join(str(x or "").split())


def features(p, script):
    """The seven aspects of one film: {aspect: {"word": a closed word or "", "text": its words}}; what the paper does not say stays empty."""
    paper = (script or {}).get("paper") if isinstance((script or {}).get("paper"), dict) else {}
    plan = (p or {}).get("plan") if isinstance((p or {}).get("plan"), dict) else {}
    get = lambda k: plan.get(k) or (p or {}).get(k) or paper.get(k)
    people = [q for q in paper.get("people") or () if isinstance(q, dict)]
    gives = paper.get("gives_up") if isinstance(paper.get("gives_up"), dict) else {}
    return {"premise": {"word": "", "text": _text([(p or {}).get("title") or (script or {}).get("title"), get("wish")])},
            "wants": {"word": "", "text": _text([paper.get("want")] + [[q.get("name"), q.get("want"), q.get("from")] for q in people])},
            "turn": {"word": "", "text": _text([paper.get("secret"), paper.get("rule"), paper.get("bill"), gives.get("what")])},
            "ending": {"word": str(get("ending") or ""), "text": _text(paper.get("last"))},
            "opening": {"word": str(get("opening") or ""), "text": _text(paper.get("first"))},
            "world": {"word": str(get("world") or ""), "text": _text(get("new_world"))},
            "colours": {"word": str(get("palette") or ""), "text": ""}}


def _of_record(d):
    """The aspects of an earlier film out of its short record (tab Stories, kind comicrec): its own "same" where it was kept, else what the older record holds."""
    if isinstance(d.get("same"), dict): return d["same"]
    return {"premise": {"word": "", "text": _text(d.get("title"))}, "ending": {"word": str(d.get("ending") or ""), "text": ""},
            "opening": {"word": str(d.get("opening") or ""), "text": ""}, "colours": {"word": str(d.get("palette") or ""), "text": ""}}


def remember(p, script, now=None):
    """The made film's seven aspects on tab Stories (kind KEPT), for the papers after it. Never raises."""
    from whatifs import setplan as SPL
    try: SPL._row(KEPT, str(p["id"]), now, json=SPL._js(features(p, script)))
    except Exception as x: log(f"film {p.get('id')}: its aspects were not kept for the next papers ({scrub(x)[:100]})", "WARN", p.get("id"))


def last_films(fid="", n=LAST):
    """[(film id, title, aspects)] of our newest n films, newest first, never the film itself."""
    from whatifs import comicidea as CI, comicfilm as CF
    kept = {str(r.get("id") or ""): d for r, d in CI.newest(KEPT) if isinstance(d, dict)}; out = []
    for r, d in CI.newest(CF.REC):
        if not isinstance(d, dict) or str(r.get("id") or "") in ("", str(fid)): continue
        out.append((str(r["id"]), str(d.get("title") or ""), kept.get(str(r["id"])) or _of_record(d)))
        if len(out) >= n: break
    return out


def shared(a, b):
    """[aspect] the two films share: the same closed word, or texts that share WORDS_SHARE of their telling words."""
    from whatifs import storyshort as SS
    out = []
    for k in ASPECTS:
        x, y = a.get(k) or {}, b.get(k) or {}
        if x.get("word") and x.get("word") == y.get("word"): out.append(k); continue
        wx, wy = SS.own(x.get("text")), SS.own(y.get("text"))
        if wx and wy and len(wx & wy) / min(len(wx), len(wy)) >= WORDS_SHARE - 1e-9: out.append(k)
    return out


def nearest(me, last):
    """(film id, title, [aspects shared]) of the earlier film nearest to `me`, None when there is none; ties go to the newer film."""
    best = None
    for fid, title, them in last:
        got = shared(me, them)
        if got and (best is None or len(got) > len(best[2])): best = (fid, title, got)
    return best


def _short(p, script):
    """The film as comiccheck.alike reads a short record: its closed words and its lines."""
    plan = p.get("plan") if isinstance(p.get("plan"), dict) else {}
    return {"id": p.get("id"), **{k: plan.get(k) for k in ("engine", "palette", "opening", "ending") if plan.get(k)}, "lines": list((script or {}).get("lines") or [])}


def faults(p, script, last=None):
    """[why] this paper is too near to one of our last films ([] = it stands apart), the nearest named."""
    from whatifs import comiccheck as CC, comicidea as CI, comicfilm as CF
    last = last_films(p.get("id")) if last is None else last
    out = []
    near = nearest(features(p, script), last)
    if near and len(near[2]) >= NEAR_AT: out.append(f"its story is too near to our film '{near[1]}' ({near[0]}): the same {', '.join(near[2])}")
    try: said = CC.alike(_short(p, script), [d for _r, d in CI.newest(CF.REC) if str(_r.get("id") or "") != str(p.get("id"))][:LAST])
    except Exception as x: said = []; log(f"film {p.get('id')}: the sameness of its words was not read ({scrub(x)[:100]})", "WARN", p.get("id"))
    out += [x for x in said if x.startswith("words:")]      # the closed words are the idea's (comicidea.allowed chose them): a new paper cannot change them, so they are noted, never sent back
    for x in said:
        if not x.startswith("words:"): log(f"film {p.get('id')}: {x} (noted: its idea chose it)", "WARN", p.get("id"))
    return out


def gate(p, script, drop):
    """Before a voice or a picture is bought: a paper too near to an earlier film goes back to its writer once (drop() forgets the script, the writer is told which film and why);
    a second one that is still too near goes on, the nearest film named on its record. Returns the faults found ([] = none)."""
    bad = faults(p, script)
    p["same"] = {"at": iso(), "faults": bad[:4]}
    if not bad: return []
    from whatifs import firsttry as FT
    FT.refused("spine", bad[0], p.get("id"))      # the spine's writer reads it at its next order (firsttry.taught)
    if int(p.get("same_back") or 0) >= 1:
        log(f"film {p.get('id')}: its second paper is still near an earlier film ({bad[0]}): it goes on, named on its record", "WARN", p.get("id")); return bad
    p["same_back"] = int(p.get("same_back") or 0) + 1
    log(f"film {p.get('id')}: its paper goes back to its writer before any voice or picture: {bad[0]}", "WARN", p.get("id"))
    drop(); return bad


# ------------------------------------------------------------------ the record of each film
def record(p, script, v, wd):
    """The film's record for an appeal, no personal detail: every version of its paper (the writing book), who judged it and what it said, every voice take,
    the paintings with their orders, the cutting list. A dict."""
    book_dir = os.path.join(wd, "write"); versions, judged = [], []
    for n in sorted(os.listdir(book_dir)) if os.path.isdir(book_dir) else ():
        if not n.endswith(".json") or n.endswith(".order.json"): continue
        try:
            with open(os.path.join(book_dir, n), encoding="utf-8") as f: d = json.load(f)
        except (OSError, ValueError): continue
        key = n[:-5]; res = d.get("result") if isinstance(d, dict) else d
        (judged if any(w in key for w in ("read", "judge", "listener", "stranger", "pick", "choose", "bored", "weak")) else versions).append({"step": key, "said": res})
    takes = []
    for n in sorted(os.listdir(wd)) if os.path.isdir(wd) else ():
        if n.startswith("voice") and n.endswith(".json"):
            try:
                with open(os.path.join(wd, n), encoding="utf-8") as f: d = json.load(f)
            except (OSError, ValueError): continue
            takes.append({"file": n, "units": [{k: u.get(k) for k in ("line", "who", "text", "start", "end", "take") if k in u} for u in (d.get("units") or (d.get("timeline") or {}).get("units") or []) if isinstance(u, dict)]})
    painted = (script or {}).get("painted") if isinstance((script or {}).get("painted"), dict) else {}
    paintings = [{k: s.get(k) for k in ("id", "kind", "of", "look", "fields", "ready") if k in s} for s in painted.get("sheets") or () if isinstance(s, dict)]
    shots = [{k: s.get(k) for k in ("n", "lines", "t0", "t1", "secs", "camera", "layers", "what") if k in s} for s in painted.get("shots") or () if isinstance(s, dict)]
    cutting = {"shots": shots, "lines": (v or {}).get("clock", {}).get("lines") if isinstance((v or {}).get("clock"), dict) else []}
    return {"id": p.get("id"), "title": p.get("title"), "made": iso(), "kept": "for good: no code of ours deletes it", "paper": versions, "judged": judged,
            "script": {"lines": [{k: l.get(k) for k in ("who", "say", "tone") if k in l} for l in (script or {}).get("lines") or () if isinstance(l, dict)]},
            "voice_takes": takes, "paintings": paintings, "cutting": cutting, "same": p.get("same") or {}}


def keep_record(p, script, v, wd, now=None):
    """PROVENANCE_ON: the record written beside the film and kept in the Drive for good (its id on the film's steps, row '<id>|record'). Never holds a film: None when it could not be kept."""
    if not S("PROVENANCE_ON", bool): return None
    from whatifs import publish as PUB, setfilm as SF, setplan as SPL
    try:
        rec = record(p, script, v, wd); path = os.path.join(wd, f"{p['id']}_record.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(rec, f, ensure_ascii=True, default=str)
        fid, _link = PUB.drive_upload(path, os.path.basename(path))
        SPL._row(SF.MADE, f"{p['id']}|record", now, short_id=str(fid), json=SPL._js({"kept": rec["kept"], "paper": len(rec["paper"]), "judged": len(rec["judged"]), "voice_takes": len(rec["voice_takes"]), "paintings": len(rec["paintings"])}))
        return rec
    except Exception as x: log(f"film {p.get('id')}: its record was not kept ({scrub(x)[:160]})", "WARN", p.get("id")); return None

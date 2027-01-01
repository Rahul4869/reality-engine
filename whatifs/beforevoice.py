"""The last small mends of a painted film's paper before its voice is paid: a chapter name that tells the end, a line of fact that is false, the film its last picture names. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027. All three stood in the code as notes only: a chapter named after the ending was logged and published, a fact in a told film was checked by nobody, and a film's end led nowhere. Once a film, before a
# word of it is spoken; nothing here holds it. A film whose first voices are paid is left as it is.
from __future__ import annotations
import re
from whatifs.core import S, log, now_utc, scrub

LAST, NAME_MOST, NEXT_MOST = 0.9, 40, 60      # the end begins at this share of the film; the letters of a chapter named by its place, and of the next film's title over the last picture
FACTS = ("You check single sentences of a told story that are meant as true facts of the real world. The story round them is made up and is not your matter. Use the search. wrong = clearly false, or a number off by more than "
         "about double; what is only simplified or unsure is not wrong. For a wrong one write the sentence again with the right fact, in the same voice, as long as it was, one sentence, and change nothing else.\n"
         'Answer ONLY with this JSON: {"lines": [{"line": <its number>, "wrong": true|false, "say": "<the mended sentence, empty when it is right>", "source": "<where it is written, short>"}]}')


def on(): return S("LAST_MENDS_ON", bool)

def _ends(lines, chapters, title):
    """(the telling words of the answer, the telling words that are first heard in the film's last tenth {stem: how often}); what the title and the names say already tells nothing."""
    from whatifs import comicwrite as CW, storyshort as ST
    known = ST.own(title) | ST.own(" ".join(str(l.get("who") or "") for l in lines)) | ST.own(" ".join(str(n) for l in lines for n in l.get("name") or [])); T, end = CW.times(CW.estimate(lines))
    before = ST.own(" ".join(str(l.get("say") or "") for (a, _b), l in zip(T, lines) if a < LAST * end)); late = {}
    for (a, _b), l in zip(T, lines):
        if a >= LAST * end:
            for w in re.findall(r"[a-z]{3,}", str(l.get("say") or "").lower()):
                for s in ST.own(w) - known - before: late[s] = late.get(s, 0) + 1
    return ST.own(" ".join(str(l.get("say") or "") for l in lines if l.get("answer"))) - known, late

def tells(name, answer, late):
    """Does a chapter's name tell the end: a word of the answer, two words first heard at the end, or one the end says again and again?"""
    from whatifs import storyshort as ST
    own = ST.own(name); return bool(own & answer) or len(own & set(late)) > 1 or any(late.get(w, 0) > 1 for w in own)

def chapters(script, title=""):
    """The chapters whose names tell the end are named by their place, else "Part n". Returns how many were changed."""
    lines, ch = script.get("lines") or [], script.get("chapters") or []
    if not lines or not ch: return 0
    answer, late = _ends(lines, ch, title); used = {str(c.get("name") or "").lower() for c in ch}; n = 0
    for k, c in enumerate(ch, 1):
        if not tells(c.get("name"), answer, late): continue
        i = c.get("line"); place = " ".join(str(lines[i].get("place") or "").split()) if type(i) is int and 0 <= i < len(lines) else ""; place = place[:1].upper() + place[1:]
        c["name"] = place if place and len(place) <= NAME_MOST and place.lower() not in used and not tells(place, answer, late) else f"Part {k}"; used.add(c["name"].lower()); n += 1
    return n

def facts(p, script, ask=None):
    """The lines marked as facts checked once, with a search; a wrong one is said right. {"asked", "wrong", "mended"} or None = no such line, or no answer."""
    from whatifs import models as M
    lines = script.get("lines") or []; mine = [i for i, l in enumerate(lines) if l.get("fact") and str(l.get("say") or "").strip()]
    if not mine or not S("FACT_CHECK_ON", bool): return None
    text = "\n".join(f"line {i}: {lines[i]['say']}" + (f" (source given: {lines[i]['source']})" if lines[i].get("source") else "") for i in mine)
    got = (ask or (lambda s, t: M.ask("research", s, t, search=True, episode=p["id"], fake_key="factcheck", temperature=0.1, max_tokens=1500)))(FACTS, text)
    if not isinstance(got, dict) or not isinstance(got.get("lines"), list): return {"asked": len(mine), "wrong": 0, "mended": 0, "unjudged": True}
    wrong = mended = 0
    for x in got["lines"]:
        i = x.get("line") if isinstance(x, dict) else None
        if i not in mine or x.get("wrong") is not True: continue
        wrong += 1; was = str(lines[i]["say"]); new = " ".join(str(x.get("say") or "").split()); a, b = len(was.split()), len(new.split())
        if not new or not 0.6 * a <= b <= 1.5 * a + 2 or new[-1] in ".!?" and was.rstrip()[-1] not in ".!?": continue      # no sentence of this line's size: it stays, and the note says so
        lines[i]["say"] = new; mended += 1
        if str(x.get("source") or "").strip(): lines[i]["source"] = " ".join(str(x["source"]).split())[:120]
    return {"asked": len(mine), "wrong": wrong, "mended": mended}

def next_film(p, script, now=None):
    """The title the last picture names: the public long film of ours a viewer of this one should watch next (seo.best_next), written into the paper so that every job draws the same. "" = there is none yet."""
    from whatifs import seo as SEO
    pool = [f for f in SEO.public_films(now or now_utc()) if f.get("kind") == "long" and f.get("title") and f.get("id") != p["id"]]
    best = SEO.best_next({"id": p["id"], "yt": "", "title": str(p.get("title") or ""), "premise": "", "kind": "long"}, pool) if pool else None
    name = " ".join(str((best or {}).get("title") or "").split()); return name if name.isascii() and len(name) <= NEXT_MOST else ""

def mend(p, script, ask=None, now=None):
    """Once a film, before its voice. True = the paper changed and is to be kept."""
    if not on() or p.get("last_mends") is not None: return False
    rec = p["last_mends"] = {}; changed = False      # written down first: a fact is never paid for twice
    try:
        rec["chapters"] = chapters(script, str(p.get("title") or "")); changed = rec["chapters"] > 0
    except Exception as e: log(f"comic film {p['id']}: its chapter names were not looked through ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    try:
        if name := next_film(p, script, now): script.setdefault("paper", {})["next_film"] = name; rec["next"] = True; changed = True
    except Exception as e: log(f"comic film {p['id']}: no next film is named at its end ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    try:
        if got := facts(p, script, ask): rec["facts"] = got; changed = changed or got["mended"] > 0
    except Exception as e: rec["facts"] = {"unjudged": True}; log(f"comic film {p['id']}: its facts were not checked ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
    if rec: log(f"comic film {p['id']}: before its voice: {rec.get('chapters', 0)} chapter names changed, {(rec.get('facts') or {}).get('mended', 0)} facts mended" + (", its last picture names the next film" if rec.get("next") else ""), "INFO", p["id"])
    return changed

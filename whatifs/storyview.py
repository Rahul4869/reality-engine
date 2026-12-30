"""The story road: does a viewer who saw nothing but the finished film know what it told? Two viewers who both do not know what happened hold it, and its weakest pictures are made once more. See docs/CURRENT/SYSTEM.md."""
# THE NET FOR A FILM THAT IS WHOLE AND MEANS NOTHING (24 Dec 2026). The viewer is the stranger every finished Short has (stranger.look), asked three things more in that same call; one short question sets his answer beside the story's
# own four lines (its field core). He says whether a film is UNDERSTOOD, never whether it wins: no exam against views has proven him, so one viewer alone holds nothing.
import copy, json, os

from whatifs import core
from whatifs.core import S, log, scrub
from whatifs import direction as DIR, storyshort as ST

POINTS = {"happened": "what happened", "wanted": "what he wanted", "changed": "what is different at the end", "cost": "what it cost him"}
HOLDS = "happened"              # the one point that holds a film when two viewers both miss it; what he wanted, what changed and what it cost him are only written down (24 Dec 2026)
SHOTS = 2                       # so many of its pictures are told anew, once

SAME = """Two people speak about ONE short film. THE MAKER says what it tells. A VIEWER saw it once, on a phone, and says what he saw; he never read a word about it.
For each point: does the viewer's answer hold the heart of what the maker says? "yes" also when it is shorter, vaguer, in other words, or found in another of his answers. "no" only when he says something else there, or nothing.
Answer ONLY with this JSON: {"happened": "yes|no", "wanted": "yes|no", "changed": "yes|no", "cost": "yes|no"}"""

ANEW = f"""A short stylised 3D film is finished, its words are spoken, its length stands. Viewers who saw it once did not understand part of it, because a picture does not SHOW it. Choose the ONE or at most {SHOTS} pictures that would make it understood without a word, and write them anew.
For each: START = what stands in the picture when the shot begins (at most {{}} letters, complete in itself), END = what stands there when it ends. The same people in the same clothes with their colours in the same capitals, the same place, light and camera; what the missed point needs stands large and is understood at one look: a face that wants, a thing that is given up, a place that is empty now. No writing, no numbers, nothing new that the story does not have, never the end given away earlier than now.
Answer ONLY with this JSON, an empty list when no picture could help: {{{{"shots": [{{{{"shot": 7, "start": "...", "end": "..."}}}}]}}}}"""


WHERE = f"""You look for ONE fault in a finished vertical Short; it is attached. A viewer who saw it said no to it, and this is what was said: <<SAID>>
Watch it and say at which second of the film that is seen best. "draw" = one short sentence that tells how this very moment looks when it is right, in plain positive words: what IS there, never what is not.
Return JSON only, exactly this form, at most {SHOTS} places, an empty list when you do not see it: {{"all_over": "yes|no (is it in more than {SHOTS} places, or in the whole film)", "places": [{{"second": 12.5, "what": "<what is wrong there>", "draw": "<how it looks when it is right>", "at_once": "yes|no (is it there from the first moment of that shot; no = it comes while things move)"}}]}}"""


def on(): return S("STORY_VIEW_ON", bool)

def lines(st):
    """The story's own four lines, or {} for a story that was written before it had them."""
    c = st.get("core") or {}
    return {"happened": f"{st['power']}; {c['choice']}", "wanted": c["want"], "changed": c["ending"], "cost": c["cost"]} if all(c.get(k) for k in ST.CORE) else {}

def _said(a):
    a = a if isinstance(a, dict) else {}; hap = a.get("happens") if isinstance(a.get("happens"), list) else []
    return {"happened": "; ".join([str(a.get("about") or "")] + [str(x) for x in hap])[:700], **{k: str(a.get(k) or "")[:300] for k in ("wanted", "changed", "cost")}}

def _beside(st, a, only=POINTS): return "\n".join(f"{POINTS[k].upper()}\n  THE MAKER: {lines(st)[k]}\n  THE VIEWER: {_said(a)[k] or '(nothing)'}" for k in only)

def missed(st, a, ep):
    """The points of the story this viewer did not get, in their order; None = nobody could say."""
    from whatifs.models import ask
    try: r = ask("story_view", SAME, _beside(st, a), max_tokens=300, temperature=0.0, episode=ep); got = {k: str(r[k]).strip().lower() for k in POINTS}
    except Exception as e: log(f"Short {ep}: the viewer's answer was not set beside the story ({scrub(e)[:120]}): it holds nothing", "WARN", ep); return None
    return [k for k in POINTS if got[k] == "no"] if set(got.values()) <= {"yes", "no"} else None

ODD = """Two people speak about ONE picture, the first of a short film. THE MAKER says what the film is about and what this picture shows. A VIEWER saw it alone, without a word, and says what he saw; he never read a word about it.
Does what the viewer says name the same odd thing, or the same power, as the maker? "yes" also when it is shorter, vaguer or in other words, or when he does not call it odd himself: "a man floats" is the same as "he flies". "no" when he names only ordinary things of the picture (who, where, what lies about) and not the one that carries the film, when he names something else, or nothing.
Answer ONLY with this JSON: {"same": "yes|no"}"""

def same_odd(st, a, ep, scene=""):
    """Did a stranger who saw the first picture alone see what is odd in it, in whatever words? True | False; None = nobody could say. Asked only where code finds no match (stranger.first). scene = what the first clip shows, when that was what he saw (stranger.first_clip)."""
    from whatifs.models import ask
    try: got = str(ask("story_view", ODD, f"THE MAKER\n  THE POWER: {st['power']}\n  ITS RULE: {st['rule']}\n  THE PICTURE: {scene or ST.shots(st)[0]['start']}\nTHE VIEWER\n  WHAT GOES ON: {a['on']}\n  WHAT HE CAN DO: {a['can'] or '(nothing)'}\n  WHAT IS ODD: {a['odd'] or '(nothing)'}", max_tokens=300, temperature=0.0, episode=ep, fake_key="story_odd")["same"]).strip().lower()
    except Exception as e: log(f"Short {ep}: what a stranger saw in the first picture was not set beside the story ({scrub(e)[:120]}): nothing is drawn again for it", "WARN", ep); return None
    return {"yes": True, "no": False}.get(got)

def holds():
    """May he hold a film? Only once the feed has said something of one story Short of ours (storycold.feed): until then nobody knows whether his word goes with views, and he only reports."""
    from whatifs import storycold as COLD
    try: return any(what for what, _sid, _n in COLD.films())
    except Exception as e: log(f"the feed's answers were not read ({scrub(e)[:100]}): the cold viewer only reports", "WARN"); return False

def seen(st, path, sg, ep, wd):
    """The stranger's answer `sg` to the finished film, held ("fail", with the field lost) when he and a second viewer both do not know what happened (HOLDS)."""
    from whatifs import stranger as STRG
    if not on() or sg.get("status") != "pass" or not lines(st): return sg
    one = missed(st, sg.get("answer"), ep)
    if one and HOLDS not in one: log(f"Short {ep}: a viewer of the finished film missed {len(one)} of {len(POINTS)} points, and knows what happened: it holds nothing", "INFO", ep)
    if HOLDS not in (one or []): return sg
    two = STRG.look(path, st["title"], st["title"], ep, wd, waits=()); both = [k for k in one if k in ((missed(st, two["answer"], ep) if two.get("answer") else None) or [])]
    log(f"Short {ep}: two viewers saw the finished film; missed by both: {len(both)} of {len(POINTS)} points", "WARN", ep)
    if HOLDS not in both: return sg
    line = f"{sg.get('line') or 'A stranger who saw only the film.'} It missed: {'; '.join(POINTS[k] for k in both)}."
    if not holds(): return dict(sg, line=line + " This is only noted: no story of ours has its first answer from the feed yet.")
    return dict(sg, status="fail", why="two viewers did not understand " + " and ".join(POINTS[k] for k in both), line=line, lost=both)

def piece(st, pl, k, moving=True):
    """What is made anew when shot k is wrong: the clip it shows, when it has one and the fault comes while things move, else its picture. None = the film's first picture, which has its own look, or one the desk drew."""
    own = ST.owner(st, ST.turned(st, k) or k); b = ST.base(st, k)
    if moving and pl["shots"][own - 1].get("type") != "still": return ("clip", own)
    return ("picture", b) if b > 1 and b in ST.pictures(st) and not ST.laid(st, b) else None

def where(st, pl, path, said, ep, wd):
    """Where the finished film shows what a viewer said no to: {("clip" | "picture", shot): what to draw instead}, at most SHOTS of them. {} = it is in the whole of it, nobody finds it, or it is in a picture that is not made anew here. One look at
    its small copy."""
    from whatifs import models as M, stranger as STRG
    out = {}
    try:
        small = path if core.FAKE else STRG.small_copy(path, os.path.join(wd, f"{ep}_where.mp4"))
        a = M.ask_video(WHERE.replace("<<SAID>>", " ".join(str(said).split())[:300]), "The video is attached: say where it is seen.", small, episode=ep, role="gem_pro", fake={"all_over": "no", "places": []}, max_tokens=STRG.ANSWER, think=STRG.THINK)
        if str(a["all_over"]).strip().lower() != "no" or not 0 < len(a["places"]) <= SHOTS: log(f"Short {ep}: what was said no to stands in no one place of it", "WARN", ep); return {}
        for p in a["places"]:
            t = float(p["second"]); k = next((k for k, s in enumerate(pl["shots"], 1) if t < float(s["end"])), 0); x = piece(st, pl, k, str(p.get("at_once")).strip().lower() != "yes") if k and t >= 0 else None
            if not x: return {}
            out[x] = {"draw": ST._t(p.get("draw"), 160) or "Every face, every hand and every thing is whole and clearly drawn.", "faults": []}
    except Exception as e: log(f"Short {ep}: nobody said where its fault is seen ({scrub(e)[:120]})", "WARN", ep); return {}
    return out

def anew(st, sg, ep):
    """The story with one or two of its pictures told so that what was missed is SEEN; its words, its length and its first picture stay. None = nobody has a better one."""
    from whatifs import storydraw as DRAW
    from whatifs.models import ask
    can = [k for k in ST.pictures(st) if k > 1 and not ST.laid(st, k)]; two = copy.deepcopy(st); n = 0
    try:
        ans = ask("story_draw", DIR.head(ANEW.format(DRAW.MOST)), "WHAT WAS MISSED\n" + _beside(st, sg.get("answer"), sg["lost"]) + "\n\nTHE STORY\n" + ST._plain(st) + "\n\nTHE PICTURES THAT CAN BE MADE ANEW\n" + "\n".join(f"SHOT {k}\n  START: {ST.shots(st)[k - 1]['start']}\n  END: {ST.shots(st)[k - 1]['end']}" for k in can), max_tokens=3000, temperature=0.4, episode=ep)
        for a in ans["shots"]:
            if n < SHOTS and int(a["shot"]) in can: n += DRAW.put(two, int(a["shot"]), a.get("start"), a.get("end"))
    except Exception as e: log(f"Short {ep}: nobody told its weak pictures anew ({scrub(e)[:120]})", "WARN", ep); return None
    from whatifs import stagefilm as SF
    return SF.told_anew(st, two, ep) if n else None

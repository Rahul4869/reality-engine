"""The story road: a second version of a new story's weakest lines, and a reader who picks old or new side by side before a picture is paid; one round, it holds nothing. See docs/CURRENT/SYSTEM.md."""
# WHY A CHOICE AND NO MARK (24 Dec 2026, 26 fresh readers): with marks from 0 to 10 the same reader put our better lines above our older ones in 3 of 6 films only; side by side he took them in 6 and 5 of 6 films. The writer's own second
# versions won 30 of 32 against its first. It says that readers prefer a line, never that a film breaks out.
import random

from whatifs.core import S, log, scrub
from whatifs import direction as DIR, storyshort as ST

MOST = 8                       # the most lines that get a second version
LONGER = 2                     # the words a second version may have more than the first

SECOND = """You wrote the film below. Its pictures, its order and its end are settled and stay exactly as they are. Give its WEAKEST lines a second version, the words only; a reader who has never seen the film will then hear your old and your new line side by side and keep the better one, so hand in only what beats the old line clearly.
A line gets better when it names a thing one can see at that very moment, a number, or a turn nobody expects; when it is said as a friend says it aloud and understood at the first hearing; when it makes one smile, or want the next line.
RULES: at most EIGHT lines, never line 1; the same speaker, the same place, the same meaning for the story: what is planted, repeated or paid back must still be there, and a line the film repeats on purpose stays; not one word that the picture contradicts; at most two words longer than the old line; short plain American words, no list, no dash, no word that is hard to say.
Answer ONLY with this JSON, an empty list when nothing gets better: {"lines": [{"n": 3, "say": "..."}]}"""

PICK = """You are a fresh reader of short vertical films (45 seconds, one narrator who says "you"). Below is one film beat by beat: what is SEEN, and what is SAID. At some lines two versions stand side by side, A and B. For each of them pick the one that makes the better film for somebody who scrolls and may leave at any moment: one hears it once, sees its picture at the same time, understands it at once, and wants the next line; a thing one can see, a number, a turn, a smile count; length does not. The letters are drawn by lot for every line.
Answer ONLY with this JSON, one entry for every LINE: {"picks": [{"n": <the number of the LINE>, "pick": "A" or "B", "why": "at most ten words"}]}"""


def on(): return S("STORY_SECOND_WORDS_ON", bool)

def _sheet(st, line):
    """The film beat by beat, what is seen and then its spoken lines, each as `line(its number, it)` writes it."""
    out, n = [], 0
    for k, b in enumerate(st["beats"], 1):
        out.append(f"BEAT {k}. SEEN: " + " / ".join(ST.in_words(x) for x in b["shots"]))
        for l in b["lines"]: n += 1; out.append(line(n, l))
    return "\n".join(out)

def _handed(ans, st):
    """The second versions that may stand: {line's number: words}; None = no answer that can be read."""
    if not isinstance(ans, dict) or not isinstance(ans.get("lines"), list): return None
    ls = ST.spoken(st); out = {}
    for x in ans["lines"]:
        try: n, say = int(x["n"]), ST._t(x["say"], 200)
        except (TypeError, ValueError, KeyError): return None
        if 1 < n <= len(ls) and say and say != ls[n - 1]["say"] and ST._words(say) <= ST._words(ls[n - 1]["say"]) + LONGER: out[n] = say      # never line 1: it was chosen out of five openings
    return dict(list(out.items())[:MOST])

def _picked(ans, new, at):
    """The numbers whose second version the reader took, or None when one line has no pick."""
    if not isinstance(ans, dict) or not isinstance(ans.get("picks"), list): return None
    try: got = {int(x["n"]): str(x["pick"]).strip().upper() for x in ans["picks"]}
    except (TypeError, ValueError, KeyError): return None
    return [n for n in new if got[n] == at[n]] if all(got.get(n) in ("A", "B") for n in new) else None

def better(st, ep):
    """The story with the lines a reader preferred: one writer's call for second versions, one reader's call that sees both without knowing which is which. Switched off or no answer: the story as it is, nothing is held.
    2 Jan 2027: a reader may love a letter and not its line. Where he kept the OLD line he is asked once more with the letters changed, and it stays only when it wins there too: the writer itself called it weak. No second answer = the first stands."""
    from whatifs.models import ask
    if not on(): return st
    try:
        new = _handed(ask("story_writer", DIR.head(SECOND), _sheet(st, lambda n, l: f"  {n}. " + ("" if l["who"] == ST.NARRATOR else l["who"] + ": ") + f'"{l["say"]}"'), max_tokens=6000, temperature=1.0, episode=ep, fake_key="story_second"), st); why = "the second versions could not be read"
        if new:
            at = {n: random.Random(f"{ep}:{n}").choice("AB") for n in new}
            def read(two, at, took=()):
                both = lambda n, l: f'  LINE {n}\n    A: "{new[n] if at[n] == "A" else l["say"]}"\n    B: "{new[n] if at[n] == "B" else l["say"]}"' if n in two else f'  SAID: "{new[n] if n in took else l["say"]}"'
                return _picked(ask("story_words", DIR.head(PICK), "THE FILM:\n" + _sheet(st, both), max_tokens=5000, temperature=0.2, episode=ep), two, at)
            took = read(new, at); why = "not every line was picked"
            if old := {n: new[n] for n in new if took is not None and n not in took}:
                try: again = read(old, {n: "B" if at[n] == "A" else "A" for n in old}, took)
                except Exception as e: again = None; log(f"Short {ep}: its old lines were not read the other way round ({scrub(e)[:100]}): the first reading stands", "INFO", ep)
                took = sorted([*took, *(again or [])])
        else: took = None if new is None else []
    except Exception as e: new, took, why = None, None, scrub(e)[:120]
    if took is None: log(f"Short {ep}: no line got a second version ({why}): the story goes on as it is, nothing is held", "WARN", ep); return st
    kept = 0
    for n in took:
        l = ST.spoken(st)[n - 1]; was = dict(l); had = ST.faults(st); l["say"] = new[n]; now = ST.faults(st)
        if len(now) > len(had) or len(ST.broken(now)) > len(ST.broken(had)): l.clear(); l.update(was)      # a line that breaks a rule of the story is put back
        else: kept += 1
    return dict(st, second_words={"asked": len(new), "kept": kept})

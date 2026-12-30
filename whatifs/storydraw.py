"""The story road: is every new picture one that a picture maker draws right at the first try? A hard one is turned into a simpler one that tells the same, once, before it is paid; it holds nothing. See docs/CURRENT/SYSTEM.md."""
# RIGHT ON THE FIRST TRY, row 3 (24 Dec 2026). What code can see in the words it names itself (hard); one cheap call sees the rest and writes the simpler picture, and code asks again whether it is one.
import re

from whatifs.core import S, log, scrub
from whatifs import direction as DIR, storyshort as ST

_NUM = "five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|(?:a|one|two|three|four) (?:dozen|hundred|thousand)|[5-9]|[1-9][0-9]+"
_UNIT = r"o'?clock|percent|years?|months?|weeks?|days?|hours?|minutes?|seconds?|inch(?:es)?|feet|foot|yards?|miles?|met(?:er|re)s?|pounds?|floors?|storeys?|stories|times|degrees|dollars?|in the (?:morning|evening)|at night"
RULES = (("count", rf"\b(?:{_NUM})(?![-:.\d])\s+(?!(?:{_UNIT})\b)(?:[a-z-]+\s+){{0,3}}?(?:[a-z]{{2,}}s|people|children|men|women|teeth|mice|geese|sheep)\b", "more than four things that must be an exact number"),
         ("writing", r"\b(?:says?|saying|reads?|reading|written|writing|spells?|letters|words?|sign)\b[^.]{0,30}[\"“]|\b(?:small|tiny|fine) (?:print|text|writing|letters|numbers|drawings?)\b|\bwritten (?:on|in|across)\b|\b(?:headlines?|subtitles?|handwriting|scoreboard|price tag|name tag|blueprints?|crossword)\b", "writing, numbers or small drawings that one has to read"),
         ("mirror", r"\bmirrors?\b|\breflect(?:s|ed|ions?)\b", "a mirror or a reflection"),
         ("thin", r"\b(?:hands?|fingers?|thumbs?)\b[^.]{0,80}\b(?:thread|needles?|strings?|chopsticks|shoe ?laces?|laces|scissors|toothpicks?|violin|guitar|flute|harp)\b|\b(?:thread|needles?|strings?|chopsticks|shoe ?laces?|laces|scissors|toothpicks?|violin|guitar|flute|harp)\b[^.]{0,80}\b(?:hands?|fingers?|thumbs?)\b", "fingers that hold something thin"),
         ("crowd", r"\b(?:crowd|audience|spectators|(?:dozens|hundreds|thousands|rows?) of (?:people|men|women|children|faces|guests))\b[^.]{0,80}\b(?:faces?|eyes|smil\w+|grin\w*|mouths?)\b", "many people whose faces can be seen"))
MOST, ALIKE = 400, 0.3          # the most letters of a picture's words; so much of what it named must still be there, or it is another picture

DRAW = """You check the pictures of a short stylised 3D film BEFORE they are drawn. A picture maker draws each START in one try, and a clip maker moves it to its END. These it gets wrong:
- more than four things that must be an exact number (count);
- writing, numbers or small drawings that one has to read (writing);
- a mirror or a reflection (mirror);
- fingers that hold something thin: a thread, a needle, laces, strings (thin);
- a crowd near enough that its faces are seen (crowd);
- one person who does two things at once, or two moments in one START (two).
For each picture that asks for one of these, and only for those, hand in a SIMPLER one that tells THE SAME: the same people in the same clothes with their colours in the same capitals, the same place, light and camera, the same thing understood at one look; everything else word for word, not longer than before. Twenty children, counted: a long row of children that runs out of the picture, the first ones near. A note one has to read: her face while she reads it. A mirror: his face straight to us.
Leave out every picture that asks for none of them, however long, strange or impossible it is: the impossible is what the film is about. Never make one prettier.
Answer ONLY with this JSON, an empty list when nothing is hard: {"shots": [{"shot": 3, "why": "count", "start": "...", "end": "..."}]}"""


def on(): return S("STORY_DRAW_ON", bool)

def _why(text): return next(((kind, m.group(0), what) for kind, rx, what in RULES if (m := re.search(rx, str(text or ""), re.I))), None)

def hard(st):
    """[(the shot, what kind, in words)] of the new pictures whose words ask for something that is seldom right at the first try."""
    out = []
    for k in ST.pictures(st):
        x = ST.shots(st)[k - 1]; found = _why(x["start"])
        if found and not ST.laid(st, k): out.append((k, found[0], f"shot {k}: its picture asks for {found[2]} ('{found[1][:60]}'); say it as a picture that needs none"))
    return out

def put(st, k, start, end):
    """Picture k told by these words, in the story itself; False = they break it, and it stays as it was."""
    start, end = ST._t(start, 2 * MOST), ST._t(end, 2 * MOST); x = ST.shots(st)[k - 1]; was = dict(x); had = ST.faults(st)
    if not _fits(st, k, start, end): return False
    x.update(start=start, end=end); now = ST.faults(st)
    if len(now) > len(had) or len(ST.broken(now)) > len(ST.broken(had)): x.clear(); x.update(was); return False      # words the story leans on went with it: put back
    return True

def _fits(st, k, start, end):
    """May these words take the place of picture k's: simpler, whole, the same people and marks, the same picture?"""
    old = ST.shots(st)[k - 1]["start"]; marks = lambda t: set(re.findall(r"\b[A-Z][A-Z-]{2,}\b", t))
    return bool(start and end and start != old and len(start) <= max(MOST, len(old)) and not _why(start) and marks(old) <= marks(start) and ST._share(old, start) >= ALIKE)

def simpler(st, ep):
    """The story with each picture that is hard to draw told by a simpler one. One call; what does not fit, no answer, or the switch off: the story as it is."""
    from whatifs.models import ask
    if not on(): return st
    found = hard(st); kept = 0
    try:
        say = "\n".join(f"SHOT {k}\n  START: {x['start']}\n  END: {x['end']}" for k in ST.pictures(st) if not ST.laid(st, k) for x in [ST.shots(st)[k - 1]])
        ans = ask("story_draw", DIR.head(DRAW), "THE PICTURES:\n" + say + ("\n\nFOUND ALREADY, these must become simpler:\n" + "\n".join(f"- {t}" for _k, _w, t in found) if found else ""), max_tokens=4000, temperature=0.2, episode=ep)
        for a in ans["shots"]:
            k = int(a["shot"])
            if k in ST.pictures(st) and not ST.laid(st, k): kept += put(st, k, a.get("start"), a.get("end"))
    except Exception as e: log(f"Short {ep}: nobody asked whether its pictures can be drawn ({scrub(e)[:120]}): they stay as they are, nothing is held", "WARN", ep)
    return dict(st, simpler={"hard": len(found), "kept": kept}) if found or kept else st

"""THE KIND OF A STORY (30 Dec 2026): who it is for and how it is told is decided first, by its kind; its reader, scenes, cover and narrator follow it. See docs/CURRENT/SYSTEM.md."""
# The owner, 30 Dec: each type of film has its own best telling and voice, and the telling comes first, "as that will decide the type of scenes". The teller names the kind with the story (no call more); the kind's own
# lines (crafts/KINDS.md) then go to everybody who works on that film. A film without a kind is made as before.
from __future__ import annotations
import os, re
from whatifs.core import S

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "crafts", "KINDS.md")
MARKS = {"WISH": "confident, bright, mischievous", "DANGER": "confident, steady, urgent", "LOVE": "confident, light, gently amused", "MYSTERY": "confident, curious, intrigued", "NATURE": "confident, bright, full of wonder"}      # the narrator of each kind; POWER keeps breath.SWAGGER
ASK = ' and "kind": the kind of this story, one of %s, chosen before you began to tell'

def on(): return S("TELL_KINDS_ON", bool)

def _text():
    try:
        with open(FILE, encoding="utf-8") as f: return f.read().strip()
    except OSError: return ""

def blocks():
    """{kind: its own lines}."""
    parts = re.split(r"^## +([A-Z]+)\s*$", _text(), flags=re.M); return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}

def guide(): return _text() if on() else ""

def asked(): return ASK % ", ".join(blocks()) if on() and blocks() else ""

def name(word):
    """The kind a word names; "" = none of ours."""
    said = re.sub(r"[^A-Z]", "", str(word or "").upper()); return said if said in blocks() else ""

def of(d):
    """The kind of a film: d is its idea, its spine or its paper. "" = none was named, or the cell is off."""
    return name(d.get("tell_kind")) if on() and isinstance(d, dict) else ""

def note(d):
    """What everybody who works on this film is told of its kind; "" without one."""
    k = of(d); return f"THIS FILM'S KIND: {k}. Everything serves its one viewer.\n{blocks()[k]}" if k else ""

def viewer(d):
    """Who reads or judges this film: its own viewer; "" without a kind."""
    k = of(d); m = re.match(r"FOR: (.+?\. LEAVES .+?\.)", blocks().get(k, ""), re.S); return "THE VIEWER YOU ARE. " + m.group(1) if m else ""

def mark(word):
    """The narrator's mark of a kind; "" = the film's usual one."""
    return MARKS.get(name(word), "") if on() and isinstance(word, str) else ""

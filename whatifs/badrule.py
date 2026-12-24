"""Its own bad rule: a rule or check that stopped three stories or films in a row is named to him in plain words and is a note, not a stop, until a repair or he has looked. See docs/CURRENT/SYSTEM.md."""
# JOB 62 part 6 (24 Dec 2026): from 31 December the pipeline runs for years with nobody watching, and one senseless rule would stop every film. Every stop of a story (storyshort.write) or of a
# finished story film (storyrun.gate) is counted here by its rule, and every story or film that goes through ends the run. A rule that stopped the last RUN_N in a row is named on one card
# ("bad_rule") and from then on is a NOTE: its finding is written down and the work goes on. It stops again once he taps "I looked" on that card, or once the code that holds the rule has
# changed (a repair was merged: the file's fingerprint differs). NEVER a note, whatever it stopped: danger to children, hatred, a known person or brand, money, private data, the
# platforms' own rules (PROTECTED, by its code and by its words).
from __future__ import annotations
import hashlib, json, os, re
from whatifs.core import S, iso, log, now_utc, scrub, set_setting

CELL = "BAD_RULE_BOOK"
RUN_N = 3
KIND = "bad_rule"
LOOKED = "LOOKED"
PROTECTED = {"json", "unsafe", "price", "length", "money", "kids", "hate", "person", "brand", "private", "platform"}      # storyshort.BROKEN's json, unsafe, price, length: unreadable, a child's safety, money, the platforms' minute
_WORDS = re.compile(r"\b(child|children|kid|kids|minor|minors|sixteen|teen\w*|hat(?:e|red|eful)|racis\w*|slur\w*|celebrit\w*|famous|real person|known person|brand\w*|logo\w*|trademark\w*|"
                    r"money|price\w*|rupees?|rs\s*\d|usd|budget|cost\w*|private|personal|address\w*|phone|e-?mail|password\w*|platform\w*|youtube|instagram|facebook|policy|polic(?:y|ies)|copyright\w*|"
                    r"too long|seconds? long|is \d+(?:\.\d+)? s long|unsafe|safe)\b", re.I)

def protected(code, words=""):
    """True = this rule is never made a note: its code names one of PROTECTED, or its words speak of a child, hatred, a known person or brand, money, private data or a platform's rule."""
    return str(code or "").split(":")[0] in PROTECTED or bool(_WORDS.search(str(words or "")))

def _book():
    try: b = json.loads(S("BAD_RULE_BOOK") or "{}")
    except (ValueError, KeyError): b = {}
    b = b if isinstance(b, dict) else {}; b.setdefault("run", []); b.setdefault("notes", {}); return b

def _keep(b): set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True, ensure_ascii=True))

def print_of(where):
    """The fingerprint of the file that holds a rule (a module of whatifs by its name): a repair that changes it ends the rule's note."""
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{where}.py")
        with open(p, "rb") as f: return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError: return ""

def is_note(code):
    """True while this rule is a note, not a stop. A note whose code was changed since (a repair) is a stop again, counted afresh."""
    b = _book(); n = b["notes"].get(str(code))
    if not n or protected(code, n.get("words")): return False
    if n.get("where") and print_of(n["where"]) != n.get("print"):
        b["notes"].pop(str(code), None); _keep(b); log(f"the rule '{n.get('words') or code}' was changed by a repair: it stops again", "INFO"); return False
    return True

def stopped(what, rules, where, now=None):
    """A story or film `what` was stopped by `rules` ([(code, plain words)]), held in the module `where`. Returns the codes that became notes now. Never raises."""
    try:
        b = _book(); codes = sorted({str(c) for c, _w in rules}); said = {str(c): " ".join(str(w or "").split())[:200] for c, w in rules}
        b["run"] = (b["run"] + [codes])[-RUN_N:]; new = []
        for c in codes:
            if c in b["notes"] or protected(c, said[c]) or len(b["run"]) < RUN_N or not all(c in r for r in b["run"]): continue
            b["notes"][c] = {"since": iso(now or now_utc()), "words": said[c], "where": where, "print": print_of(where), "what": str(what)[:60]}; new.append(c)
        _keep(b)
        for c in new: _tell(c, said[c])
        return new
    except Exception as e: log(f"a stop was not counted for its rule ({scrub(e)[:120]})", "WARN"); return []

def went(what):
    """A story or a film went through: the run of stops ends."""
    try:
        b = _book()
        if b["run"]: b["run"] = []; _keep(b)
    except Exception as e: log(f"a passed film was not counted for the rules ({scrub(e)[:120]})", "WARN")

def _tell(code, words):
    from whatifs import notify as NT
    log(f"the rule '{words or code}' stopped {RUN_N} stories or films in a row: from now on it is a note, not a stop", "WARN")
    NT.send("bad_rule", f"One rule stopped {RUN_N} stories or films in a row: {words or code}. It may be the rule that is wrong, not the films, so from now on it is only written down and the films go on. "
            "Once you or a repair have looked at it, it stops films again. Tap I looked when you have.", [("I looked", LOOKED)], tier="week",
            default="the rule stays a note until you or a repair look at it", expires_h=7 * 24, dedupe_key=f"{KIND}|{code}")

def looked(code):
    """He (or a repair) looked at the rule: it stops again, counted afresh."""
    b = _book(); b["notes"].pop(str(code), None); b["run"] = []; _keep(b)

def _answer(row, choice):
    if str(choice).strip().upper() != LOOKED: return "recorded"
    code = str(row.get("dedupe_key") or "").split("|", 1)[-1]; looked(code); return "It stops films again from now on."

def register():
    from whatifs import notify as NT
    NT.register(KIND, on_answer=_answer)

def notes():
    """The rules that are notes now, as {code: plain words} (the Sunday reading)."""
    return {c: n.get("words") or c for c, n in _book()["notes"].items() if is_note(c)}

def week_line(now=None):
    n = notes(); return [("Rules that stopped three films in a row and are only written down until you or a repair look: " + "; ".join(n.values()) + ".")] if n else []

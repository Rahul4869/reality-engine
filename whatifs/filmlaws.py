"""THE TEN LAWS OF A FILM'S PAPER (26 Dec 2026): faults(paper, kind) says what a paper breaks, one plain sentence each. See docs/CURRENT/SYSTEM.md."""
# Code only, nothing is bought. The long film's writer (comicwrite.write) asks here; a faulty paper gets one repair try with these sentences, a paper still faulty makes no film.
# A paper: {"lines": [{"say", "who", "place", "hold", ...}], "opening": {"impossible": i, "proof": i, "question": i}, "answer": i, "story_end": i, "climax": i,
#           "moments": [{"line", "word", "at", "build": [{"from", "to", "sound", "cut"}], "out_from", "out_to", "hit_sound", "face_from", "face_to"}], "find": {"what", "told": i}}
# i = a line's number from 0. A moment's times are seconds from the start of its "word"; "word" empty = from the end of the line, a silent line from its start.
# The times of the lines are the paper's own planned ones (comicwrite.estimate and times), or those of paper["clock"].
# A writer of lines marks the lines themselves (MARKS); named() makes the paper's names out of the marks, so a rewritten line keeps its mark.
from __future__ import annotations

import re

KINDS = ("long", "short")
SECOND_BY_S, ALIVE_S, INSERT_MOST_S = 2.0, 8.0, {"long": 2.0, "short": 1.0}      # law 1
STEPS = ("impossible", "proof", "question"); STEP_BY_S, WHAT_IF_BY_S = (1.0, 5.0, 8.0), 2.5      # law 2 (long): each step starts by its second; the first deed (the proof) is done by second 5
FIRST_DEED_S = 5.0                                # the first deed is DONE by this second
TOUCH_BY_S = 45.0                               # law 12 (long): the ONE touch is within the first 45 s
CLICK_BY_S, MORE_BY_S = 10.0, 50.0              # law 16 (long): the title's promise is done by 10 s, the greater thing is promised by 50 s
PRICE_BY_S, PRICE_WORDS = 5.0, 6      # law 2 (short): the "proof" is the price, starting by this second in at most this many words
STEP_S, SHORT_STEP_BY_S = (2.0, 4.0), (3.0, PRICE_BY_S, 11.0)      # law 2: a long film's step lasts so long; a short's starts
END_AFTER_S, ANSWER_LAST_S = 2.5, 10.0             # law 3: short, long
PLACE_MOST_S = 95.0                                # law 4 (long); counted on 23 films, 27 Dec 2026: the one fault for a stay in one place, used by comicwrite and wholelook too
SAD_MOST_S = 15.0                                  # law 5
MOMENTS, DEEP_OUT_S, BREATH_OUT_S = {"long": (5, 7), "short": (1, 3)}, (1.2, 2.5), (0.5, 0.9)      # law 6; counted on 23 films, 27 Dec 2026: one deep hush, the rest breaths (a Short's deep one at most 1.2 s, SHORT_DEEP_MAX_S below)
OUT_S = DEEP_OUT_S                                 # the deep range, kept as the old name
SHORT_DEEP_MAX_S = 1.2                             # counted on 23 films, 27 Dec 2026: in a Short no deep hush is longer than this
FIND_BY = 2 / 3                                    # law 7: told before this share of the time
ASKS = 1                                           # law 8
ASK_BY_S, ASK_WORDS = 6.0, 16                      # point 33 (long): the question to the viewer starts so soon after the answer and has so many words at most
NEW_DANGER, PAID_N = 7, 2                          # point 33 (long): no loss of this size after the last "out"; so many payoffs there at least
POWERS_MOST, POWERS_S, POWERS_WORDS = 2, 12.0, 6      # law 9
LOSS_BY_S, LOSS_GAP_S, LOSS_OUT_GAP_S = 10.0, 60.0, 90.0      # law 10
LOSS_BIG, LOSS_OPEN_S = (9, 10), 12.0      # law 10
LOSS_LAST_S, LOSS_LAST_N, LOSS_OUT_PC, LOSS_TAIL_S = (75.0, 150.0), 4, (0.80, 0.96), 100.0      # law 10; counted on 23 films, 27 Dec 2026: hits end 87, 91, 97 s after the last danger, one decides at 82 of 100
DARE_WORDS, DARE_RECENT = 14, 10      # law 11: claim and ask each at most this many words; no dare of the last ten films
DARE_NEVER = re.compile(r"\b(?:comments?\s+below|let\s+(?:me|us)\s+know|what\s+do\s+you\s+think)\b", re.I)
DARE_NO = frozenset("is are am was were do does did can could will would shall should has have had may might must isn't aren't wasn't weren't don't doesn't didn't can't couldn't won't wouldn't shouldn't hasn't haven't hadn't mayn't mightn't mustn't".split())
BEG = re.compile(r"\b(?:comments?|likes?|shares?|subscrib\w*)\b", re.I)      # point 33: words the question to the viewer never says
MOMENT_KEYS = ("word", "at", "build", "out_from", "out_to", "hit_sound", "face_from", "face_to")      # a row of the paper's "moments", beside "line"
BUILD_KEYS = ("from", "to", "sound", "cut")
MARKS = ("in_picture", "to_hero", "opening", "sad", "climax", "moment", "find", "dare", "power", "story_end", "loss", "decides", "paid_from", "click", "more", "touch", "calm")      # a line's fields beside those it had ("answer" was there)
ASK = re.compile(r"\bsubscrib\w*|(?:^|[.!?]\s*|\bplease\s+)(?:like|share|follow|comment)(?=\s+(?:this|that video|the (?:video|film|channel)|for|if|and|below|with your)\b|\s*[.!]?$)"
                 r"|\b(?:in the comments|comments? (?:below|down)|leave a comment|hit (?:the )?(?:like|bell)|let (?:me|us) know|tell (?:me|us) below)\b", re.I)


# The writers' words for the laws, one line each. The long film's stand in data/story/LONG_LAW.md (every prompt of its writer reads it whole); a test holds their numbers to those above.
# The short's stand here for the writer of a short drawn by our own stage: there is no such writer yet, so nothing sends them.
SHORT_TEXT = "\n".join((
    f'L1. A second person or creature does or says something to the hero by second {SECOND_BY_S:g} ("to_hero": its name). Every line of the first {ALIVE_S:g} s names the living beings in its picture ("in_picture": [names]); one picture at most has none (an insert, as words on a note), at most {INSERT_MOST_S["short"]:g} s.',
    f'L2. Mark three lines "opening": "impossible" (by second {SHORT_STEP_BY_S[0]:g}), then "proof" (by second {PRICE_BY_S:g}): its line carries "price": "at most six words: what it costs or threatens" (a pure wish may say "none: a pure wish"); then "question" (by second {SHORT_STEP_BY_S[2]:g}); the sentence "What if ..." starts by second {WHAT_IF_BY_S:g}.',
    f'L3. The line that answers the film\'s question is marked "answer": true; the story ends at most {END_AFTER_S:g} s after that line ends.',
    f'L4. Of long films only: no stay in one place over {PLACE_MOST_S:g} s in one go.',
    f'L5. Mark sad lines "sad": true and the climax "climax": true; before the climax a run of sad lines lasts at most {SAD_MOST_S:g} s.',
    f'L6. {MOMENTS["short"][0]} to {MOMENTS["short"][1]} big moments, each on its line: "moment": {{"word": "a word of the line, or empty", "at": s, "build": [{{"from": s, "to": s, "sound": "", "cut": ""}}], "out_from": s, "out_to": s, "hit_sound": "", "face_from": "", "face_to": ""}}. Times are seconds from that word (empty word: from the end of the line, a silent line from its start). counted on 23 films, 27 Dec 2026: in a Short one deep hush of at most {SHORT_DEEP_MAX_S:g} s and the rest breaths of {BREATH_OUT_S[0]:g} to {BREATH_OUT_S[1]:g} s, with no spoken word in the played span (give the line a "hold" that long); a longer written hush is shortened by code, never refused; no two moments have the same hit_sound.',
    'L7. Exactly one hidden thing to find, told once: "find": "what it is" on that one line, before two thirds of the time.',
    'L8. Exactly one line asks the viewer for anything (subscribe, comment or share), besides the hidden thing. This is not the field "ask".',
    f'L9. Mark a line where a rule or a power acts "power": its name. When more than {POWERS_MOST} of them act within {POWERS_S:g} s, the lines between have at most {POWERS_WORDS} spoken words each.',
    'L10. Of long films only: what can be lost.',
    'L11. Of long films only: one dare beside the hidden thing, "dare": {"claim": one sentence of at most 14 words that a viewer would argue with, "ask": one question of at most 14 words answerable with one name or one trick}; no name of any figure, film, brand or living person, not a yes-or-no question, never comment below, let me know or what do you think, it must fit THIS film alone and never the last ten films\' dares.',
    'L12. Of long films only: ONE TOUCH of the viewer\'s own day, one line only, within the first 45 s and after the first deed: the writer names its line number in the field "touch"; it is a touch, never the story.',
    'L13. Of long films only: A CALM MOMENT INSIDE A FIGHT stands only with the danger already in the picture behind it: the viewer sees it before the figures do.',
    'L14. Of long films only: WHAT A LINE CALLS "it" MUST BE SEEN: a word, a power or a sound that does something flies, hits or bends something in the picture; never only said.',
    'L15. THE FIRST DEED: the first deed of the power, or the first impossible event without a power, is DONE by second 5; no line before it may explain (what the rule is, what happened before), except who he is: a line may say who he is before the first deed. A film may start in the middle of the danger and tell the how afterwards in at most 12 seconds.',
    f'L16. THE CLICK IS KEPT, THEN MORE: one of the film\'s three greatest sights, the title\'s promise itself, is DONE in the picture by second {CLICK_BY_S:g}: mark its line "click": true. By second {MORE_BY_S:g} one line says what still greater thing is on its way (who or what, never how it ends): mark it "more": true.',
))


def _say(l): return " ".join(str(l.get("say") or "").split())
def _rows(v): return v if isinstance(v, list) else []
def _num(v): return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
def _word(w): return re.sub(r"[^a-z0-9']+", "", str(w).lower())


CAME_BACK_ASK = "Somebody from one of our earlier films is hiding in this one. Where did you see them?"      # Job 116: the first comment of a film whose hidden thing came back
_CLAUSE = re.compile(r",|;|\s(?:of|who|that|from|still|doing|with|in|on|at)\s", re.I)


def came_back(find, lines, who):
    """Job 116 (cell COMES_BACK, L7 stays ONE thing): the paper's one hidden thing becomes the figure of an earlier film of ours: "figure" = who, one sentence for the painter ("word: sentence" names its one
    word, else the last word before its first clause); it keeps the writer's line, and the first comment asks where it was seen. The find as it is where who is empty, the paper told no hidden line, or the word is spoken in the film."""
    x = find if isinstance(find, dict) else {}; who = " ".join(str(who or "").split())
    if not who or not isinstance(x.get("where_line"), int) or isinstance(x.get("where_line"), bool): return find
    head, sep, rest = who.partition(": "); sentence = rest.strip() if sep and _word(head) == head.strip().lower() else who
    word = _word(head) if sep and sentence != who else _word((_CLAUSE.split(sentence, 1)[0].split() or [""])[-1])
    if not word or not sentence or any(word == _word(w) for l in lines or [] for w in _say(l).split()): return find
    return dict(x, what=word, figure=sentence, first_comment=CAME_BACK_ASK)


def _climb_out_line(lines):
    """The line of the last climb's "out": the first "out" of the biggest danger (as _tension finds it) at or after that danger's first mark in the last third; None = no such mark."""
    marks = [(i, l["loss"].get("what"), _num(l["loss"].get("size")), str(l["loss"].get("way") or "").strip().lower())
             for i, l in enumerate(lines or []) if isinstance(l, dict) and isinstance(l.get("loss"), dict) and _num(l["loss"].get("size")) is not None and str(l["loss"].get("what") or "").strip()]
    if not marks: return None
    biggest = max(m[2] for m in marks); third = 2 * len(lines or []) / 3
    late = [m for m in marks if m[2] == biggest and m[0] >= third]
    what = (late or [m for m in marks if m[2] == biggest])[0][1]
    start = next((m[0] for m in marks if m[1] == what and m[0] >= third), next((m[0] for m in marks if m[1] == what), 0))
    out = next((m[0] for m in marks if m[1] == what and m[3] == "out" and m[0] >= start), None)
    return out if out is not None else next((m[0] for m in marks if m[1] == what and m[3] == "out"), None)


def deep_moment(moments, lines=()):
    """The index of the one deep hush: the moment on the last climb's "out" line, else the last moment; None = no moments."""
    ms = [m for m in moments or [] if isinstance(m, dict)]
    c = _climb_out_line(lines)
    if c is not None:
        for k, m in enumerate(ms):
            if m.get("line") == c: return k
    return len(ms) - 1 if ms else None


def out_window(m, is_deep, kind="long"):
    """(out_from, out_to) code actually plays: a longer written hush is shortened to its range (keeping out_to), never refused."""
    a, b = _num((m or {}).get("out_from")), _num((m or {}).get("out_to"))
    if a is None or b is None: return a, b
    hi = (SHORT_DEEP_MAX_S if kind == "short" else DEEP_OUT_S[1]) if is_deep else BREATH_OUT_S[1]
    return (max(a, b - hi), b) if b - a > hi else (a, b)


def anchor(m, own, t0, t1):
    """The second a moment lands on: "at" after the start of its word; no word = after the end of its line; a silent line = after its start. None = the line has no such word.
    own = the clock's words of the line, t0 and t1 the line's start and end."""
    at = _num(m.get("at")) or 0.0
    if len(own) == 1 and own[0].get("w") == "": return t0 + at
    w = m.get("word")
    if w in (None, "", 0): return t1 + at
    hit = next((x for x in own if _word(x.get("w")) == _word(w)), None)
    return None if hit is None else float(hit["t0"]) + at


def asking(lines):
    """The question to the viewer: the first "ask" line after the last "answer" line; None = there is none. (The ONE question inside the story stands before the answer.)"""
    a = max((i for i, l in enumerate(lines) if l.get("answer")), default=None)
    return None if a is None else next((i for i in range(a + 1, len(lines)) if lines[i].get("ask")), None)


def named(lines):
    """The paper of lines that carry their marks."""
    p = {"lines": lines, "opening": {}, "moments": [], "find": []}
    for i, l in enumerate(lines):
        o = str(l.get("opening") or "").strip().lower()
        if o in STEPS: p["opening"].setdefault(o, i)
        if l.get("answer"): p["answer"] = i
        if l.get("story_end"): p["story_end"] = i
        if l.get("climax"): p.setdefault("climax", i)
        if l.get("moment"):
            m = l["moment"] if isinstance(l["moment"], dict) else {}
            p["moments"].append(dict({k: m.get(k) for k in MOMENT_KEYS}, word=m.get("word") or "", line=i))
        if l.get("find"):
            x = l["find"] if isinstance(l["find"], dict) else {"what": l["find"]}
            p["find"].append({"what": x.get("what"), "where_line": i, "first_comment": x.get("first_comment")})
        if "dare" in l and "dare" not in p:
            p["dare"], p["dare_at"] = l["dare"], i
    return p


class _Film:
    def __init__(self, paper, kind):
        from whatifs import comicwrite as CW
        self.p, self.kind, self.lines = paper or {}, kind, _rows((paper or {}).get("lines"))
        clock = self.p.get("clock") or CW.estimate(self.lines)
        self.words, (self.T, _end) = clock.get("words") or [], CW.times(clock)
        self.hold = [CW._hold(l) for l in self.lines]; self.first = [c.get("first", 0) for c in clock.get("lines") or []]
        self.end = max([t1 + h for (_t0, t1), h in zip(self.T, self.hold)] or [0.0])

    def i(self, v): return v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < len(self.lines) else None
    def stop(self, i): return self.T[i][1] + self.hold[i]
    def at(self, i): return f"line {i} (at {self.T[i][0]:.1f} s)"
    def story_end(self): i = self.i(self.p.get("story_end")); return len(self.lines) - 1 if i is None else i


def _second_by_2(f):
    out, inserts = [], []
    who = lambda l: [str(x).strip().lower() for x in _rows(l.get("in_picture")) if str(x).strip()]
    def second(l):
        n = str(l.get("to_hero") or "").strip().lower()
        return bool(n) and n != "hero" and n in who(l)
    if not any(second(l) for i, l in enumerate(f.lines) if f.T[i][0] <= SECOND_BY_S):
        out.append(f'line 0: nobody does or says anything to the hero by second {SECOND_BY_S:g}: let a second person or creature do it there, and give that line "to_hero": its name and "in_picture": the names in it.')
    for i, l in enumerate(f.lines):
        if f.T[i][0] < ALIVE_S and not who(l): inserts.append(i)
    most = INSERT_MOST_S[f.kind]
    for n, i in enumerate(inserts):
        if n: out.append(f'{f.at(i)}: a second picture with no living being in the first {ALIVE_S:g} s: put somebody in it and name them in "in_picture".')
        elif f.stop(i) - f.T[i][0] > most + 1e-6: out.append(f'{f.at(i)}: its picture has no living being for {f.stop(i) - f.T[i][0]:.1f} s: cut it to {most:g} s, or put somebody in it and name them in "in_picture".')
    return out


def _three_steps(f):
    out, got = [], []
    o = f.p.get("opening") if isinstance(f.p.get("opening"), dict) else {}
    for n, by in zip(STEPS, STEP_BY_S if f.kind == "long" else SHORT_STEP_BY_S):
        i = f.i(o.get(n))
        if i is None: out.append(f'line 0: no line is the opening\'s "{n}": mark one "opening": "{n}" that starts by second {by:g}.'); continue
        got.append(i)
        if f.T[i][0] > by + 1e-6:
            price = " (the price)" if f.kind == "short" and n == "proof" else ""
            out.append(f'{f.at(i)}: the opening\'s "{n}" starts after second {by:g}{price}: move it earlier or shorten the lines before it.')
    if f.kind == "short":      # the "proof" is the price: no code knows a pure wish, so its line may say so itself
        i = f.i(o.get("proof"))
        if i is not None:
            v = f.lines[i].get("price")
            words = " ".join(str(v).split()) if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""
            if not (words.lower().startswith("none") and "pure wish" in words.lower()):
                if not words: out.append(f'{f.at(i)}: the opening\'s "proof" is the price but its line carries no "price": give it "price": "at most six words: what it costs or threatens" (or "none: a pure wish").')
                elif len(words.split()) > PRICE_WORDS: out.append(f'{f.at(i)}: its "price" has {len(words.split())} words, over {PRICE_WORDS}: say in at most six words what it costs or threatens.')

    if any(b <= a for a, b in zip(got, got[1:])): out.append(f'line {got[0]}: the opening is out of order: the impossible comes first, then the proof, then the question.')
    elif f.kind == "long" and len(got) == len(STEPS):
        for n, i, j in zip(STEPS, got, got[1:] + [None]):
            d = (f.stop(i) if j is None else f.T[j][0]) - f.T[i][0]
            if not STEP_S[0] - 1e-6 <= d <= STEP_S[1] + 1e-6: out.append(f'{f.at(i)}: the opening\'s step "{n}" lasts {d:.1f} s, not {STEP_S[0]:g} to {STEP_S[1]:g}: make its lines shorter or longer.')
    if f.kind == "long" and not str(f.lines[0].get("power") or "").strip(): out.append('line 0: the first sentence does not show the power at work: let it act there and give that line "power": its name.')
    t = None
    for i, l in enumerate(f.lines):
        w = [_word(x) for x in _say(l).split()]
        k = next((k for k in range(len(w)) if w[k:k + 2] == ["what", "if"]), None)
        if k is None: continue
        j = (f.first[i] if i < len(f.first) else 0) + k
        t = float(f.words[j]["t0"]) if j < len(f.words) else f.T[i][0]
        if t > WHAT_IF_BY_S + 1e-6: out.append(f'{f.at(i)}: "What if" starts at {t:.1f} s: it must start by second {WHAT_IF_BY_S:g}.')
        break
    if t is None: out.append(f'line 0: no line says "What if ...": say it so that it starts by second {WHAT_IF_BY_S:g}.')
    return out


def _explains_before_deed(l):
    """A line before the first deed may not explain: what the rule is, what happened before; it may say who he is."""
    t = _say(l)
    return bool(re.search(r"\b(?:the rule is|what happened before)\b", t, re.I))


def _first_deed(f):
    """The first deed (the proof, or the first impossible event without a power) is DONE by second 5: the check names the line and its second, and stands in the first group of faults."""
    out = []
    if f.kind != "long": return out
    o = f.p.get("opening") if isinstance(f.p.get("opening"), dict) else {}
    di = f.i(o.get("proof"))
    if di is None: return out
    if f.T[di][0] > FIRST_DEED_S + 1e-6:
        out.append(f'{f.at(di)}: the first deed is done by second {FIRST_DEED_S:g}, not by second {f.T[di][0]:g}: move the proof line earlier so the deed is done by second {FIRST_DEED_S:g}')
    for i in range(di):
        if _explains_before_deed(f.lines[i]):
            out.append(f'{f.at(i)}: line {i} is before the first deed, so it may not explain (what the rule is, what happened before; saying who he is allowed): move it after the deed')
    return out


def click_kept_on():
    """Law 16 is on (cell CLICK_KEPT_ON): the title's promise is done by 10 s and the greater thing is promised by 50 s."""
    try:
        from whatifs.core import S
        return bool(S("CLICK_KEPT_ON", bool))
    except Exception: return False


def _click_kept(f):
    """Law 16 (long): the title's promise is done by second 10 (line marked "click"), and by second 50 one line says what still greater thing is on its way (line marked "more"); the "more" comes after the "click"."""
    out = []
    if f.kind != "long" or not click_kept_on(): return out
    clicks = [i for i, l in enumerate(f.lines) if isinstance(l, dict) and l.get("click")]
    mores = [i for i, l in enumerate(f.lines) if isinstance(l, dict) and l.get("more")]
    if not clicks:
        out.append(f'line 0: no line "click": mark the line where the title\'s promise is done in the picture by second {CLICK_BY_S:g} "click": true.')
    for i in clicks:
        if f.stop(i) > CLICK_BY_S + 1e-6:
            out.append(f'{f.at(i)}: the "click" ends after {CLICK_BY_S:g} s (after second {CLICK_BY_S:g}), at {f.stop(i):.1f} s: do it earlier or shorten the line.')
    if not mores:
        out.append(f'line 0: no line "more": mark the line by second {MORE_BY_S:g} that says what still greater thing is on its way "more": true.')
    for i in mores:
        if f.T[i][0] > MORE_BY_S + 1e-6:
            out.append(f'{f.at(i)}: the "more" starts after {MORE_BY_S:g} s (after second {MORE_BY_S:g}), at {f.T[i][0]:.1f} s: move it earlier.')
    if clicks and mores and min(mores) < min(clicks):
        out.append(f'{f.at(min(mores))}: the "more" stands before the "click": say what is coming after the promise is kept.')
    return out


def click_faults(paper):
    """The law-16 fault sentences alone (a note, never a stop)."""
    return _click_kept(_Film(paper or {}, "long"))


def title_again(paper):
    """RULES 10: the narrator never repeats the question of the title. The first line that asks it stands (law 2 wants it); each later one is a sentence here: asked once, then a note, never a hold."""
    f = _Film(paper or {}, "long"); title = {_word(w) for w in str(f.p.get("title") or "").split()} - {""}
    if len(title) < 4: return []
    asked = [i for i, l in enumerate(f.lines) if not str(l.get("who") or "").strip() and (_say(l).endswith("?") or _say(l).lower().startswith(("what if", "so what if")))
             and len(title & {_word(w) for w in _say(l).split()}) >= 0.8 * len(title)]
    return [f"{f.at(i)}: the narrator says the question of the title again: it is asked once, say something new here." for i in asked[1:]]


def _touch(f):
    """Law 12: ONE TOUCH of the viewer's own day, one line only, within the first 45 s and after the first deed; the writer names its line number in the field "touch"."""
    out = []
    if f.kind != "long": return out
    ts = [i for i, l in enumerate(f.lines) if isinstance(l, dict) and "touch" in l]
    if len(ts) > 1:
        out.append(f'{f.at(ts[0])}: more than one touch, not one line only: the touch is one line, its number in the field "touch"')
    o = f.p.get("opening") if isinstance(f.p.get("opening"), dict) else {}
    di = f.i(o.get("proof")) if isinstance(f.p.get("opening"), dict) else None
    for i in ts:
        if f.T[i][0] > TOUCH_BY_S + 1e-6:
            out.append(f'{f.at(i)}: the touch is at {f.T[i][0]:g} s, not within the first {TOUCH_BY_S:g} s')
        if di is not None and i < di:
            out.append(f'{f.at(i)}: the touch is before the first deed: it comes within the first {TOUCH_BY_S:g} s and after the first deed')
    return out


def _calm_in_fight(f):
    """Law 13: a CALM MOMENT INSIDE A FIGHT stands only with the danger already in the picture behind it: the viewer sees it before the figures do."""
    out = []
    calms = [i for i, l in enumerate(f.lines) if isinstance(l, dict) and l.get("calm")]
    if not calms: return out
    for i in calms:
        if not any(isinstance(f.lines[j], dict) and f.lines[j].get("loss") for j in range(i)):
            out.append(f'{f.at(i)}: a calm moment inside a fight stands only with the danger already in the picture behind it')
    return out


def _end(f):
    i = f.i(f.p.get("answer"))
    if i is None: return [f'line {max(0, len(f.lines) - 1)}: no line answers the film\'s question: mark the line that does "answer": true.']
    if f.kind == "long":
        late = [f'{f.at(i)}: the answer comes {f.end - f.T[i][0]:.0f} s before the end: it must lie in the last {ANSWER_LAST_S:g} s.'] if f.T[i][0] < f.end - ANSWER_LAST_S - 1e-6 else []
        return late + ([] if f.p.get("old_end") else _the_end(f, i))      # "old_end": a paper written before point 33 is not judged by it
    after = f.stop(f.story_end()) - f.T[i][1]
    return [f'{f.at(i)}: the story goes on {after:.1f} s after the answer: end it at most {END_AFTER_S:g} s after this line.'] if after > END_AFTER_S + 1e-6 else []


def _sides_shown(lines, q):
    """"A or B?": has each side a telling word that an earlier line already says, or holds in a name, a place or a thing?"""
    from whatifs import storyshort as SS
    own = lambda t: SS.own(t) | set(re.findall(r"\d+", t))
    two = re.search(r"([^.:;,!?]*)\bor\b([^.:;,!?]*)", re.sub(r",\s*or\b", " or", _say(lines[q])), re.I)
    before = own(" ".join(str(v) for l in lines[:q] for k in ("say", "name", "place", "in_picture", "seen", "shown", "plant") for v in (l.get(k) if isinstance(l.get(k), list) else [l.get(k) or ""])))
    return bool(two) and all(own(side) & before for side in two.groups())


def _the_end(f, a):
    """Point 33 of a long film's law: the question to the viewer after the answer (line a), and after the last "out" no new danger, only payoffs. Without loss marks the last two say nothing."""
    out, q = [], asking(f.lines)
    if q is None: out.append(f'{f.at(a)}: no question to the viewer follows the answer: add one line after this one with "ask": true, the hardest choice of the story as two words ("A or B?").')
    else:
        n, beg = len(_say(f.lines[q]).split()), BEG.search(_say(f.lines[q]))
        if n > ASK_WORDS: out.append(f'{f.at(q)}: the question to the viewer has {n} words, over {ASK_WORDS}: cut it to the two sides.')
        if beg: out.append(f'{f.at(q)}: the question to the viewer says "{beg.group(0)}": take that word out, it asks for the choice and nothing else.')
        if not _sides_shown(f.lines, q): out.append(f'{f.at(q)}: the film has not shown both sides of the question: ask "A or B?" with a word on each side that an earlier line already says or shows.')
    marks = [(i, l["loss"], str(l["loss"].get("way") or "").strip().lower()) for i, l in enumerate(f.lines) if isinstance(l.get("loss"), dict)]
    last = max((i for i, _v, way in marks if way == "out"), default=None)
    if last is None: return out
    out += [f'{f.at(i)}: a new danger of size {_num(v["size"]):g} comes after the last danger is decided: take its "loss" out, or make it smaller than {NEW_DANGER}.' for i, v, _way in marks if i > last and (_num(v.get("size")) or 0) >= NEW_DANGER]
    early = [i for i in range(len(f.lines)) if f.T[i][0] < f.end / 2]; planted = {str(f.lines[i].get("plant") or "").strip() for i in early} - {""}
    paid = [v for v in (l.get("paid_from") for l in f.lines[last + 1:]) if (v in early if f.i(v) is not None else str(v).strip() in planted)]
    if len(paid) < PAID_N: out.append(f'{f.at(last)}: {len(paid)} payoffs after the last danger, not {PAID_N}: give {PAID_N} lines after this one "paid_from": the id a line of the first half planted ("plant").')
    return out


def _place(f):
    from whatifs import comicwrite as CW
    if f.kind != "long" or f.p.get("one_place"): return []      # a spine whose idea shuts its people into one place ("one_place": true, with its reason) is free of this
    out, runs = [], []
    for i, l in enumerate(f.lines):
        p = CW._place_key(l.get("place"))      # K2 G: one place whatever its capitals and its article
        if runs and runs[-1][0] == p: runs[-1][2] = i
        else: runs.append([p, i, i])
    for p, a, b in runs:
        d = f.stop(b) - f.T[a][0]
        if d > PLACE_MOST_S + 1e-6: out.append(f'{f.at(a)}: the film stays in "{p}" for {d:.0f} s: move on (by about 50 s) somewhere else within {PLACE_MOST_S:g} s.')
    return out


def _sad_beat(f):
    out, run, climax = [], [], f.i(f.p.get("climax"))
    for i in range(len(f.lines) + 1):
        if i < len(f.lines) and f.lines[i].get("sad") and (f.kind == "long" or climax is None or i < climax): run.append(i); continue
        if run and f.stop(run[-1]) - f.T[run[0]][0] > SAD_MOST_S + 1e-6: out.append(f'{f.at(run[0])}: sad for {f.stop(run[-1]) - f.T[run[0]][0]:.0f} s: lift it within {SAD_MOST_S:g} s.')
        run = []
    return out


def _moments(f):
    out, sounds = [], {}
    ms = [m for m in _rows(f.p.get("moments")) if isinstance(m, dict)]; lo, hi = MOMENTS[f.kind]
    if not lo <= len(ms) <= hi: out.append(f'line {f.i(ms[-1].get("line")) or 0 if ms else 0}: {len(ms)} big moments, not {lo} to {hi}: ' + ('mark more lines with a "moment".' if len(ms) < lo else 'take the "moment" off the weakest.'))
    deep = deep_moment(ms, f.lines)      # counted on 23 films, 27 Dec 2026: one deep hush (the last climb's "out", else the last moment); the rest are breaths; a longer one is shortened by code, never refused
    for k, m in enumerate(ms):
        i = f.i(m.get("line"))
        if i is None: out.append(f'line 0: a big moment names no line of the film: put its "moment" on a line.'); continue
        build = m.get("build") if isinstance(m.get("build"), list) else []
        empty = [k for k in MOMENT_KEYS if k not in ("word", "build") and m.get(k) in (None, "")] + ([] if build else ["build"])
        empty += [f"build {k}" for x in build for k in BUILD_KEYS if not isinstance(x, dict) or x.get(k) in (None, "")]
        if empty: out.append(f'{f.at(i)}: its moment has empty fields: {", ".join(dict.fromkeys(empty))}: fill every one.'); continue
        if any(_num(x["from"]) is None or _num(x["to"]) is None or x["to"] <= x["from"] for x in build): out.append(f'{f.at(i)}: its moment\'s build needs "from" and "to" as seconds, "to" the later.'); continue
        first = f.first[i] if i < len(f.first) else 0; own = f.words[first:first + (1 if _say(f.lines[i]).startswith("SILENCE [") else len(_say(f.lines[i]).split()))]
        t = anchor(m, own, *f.T[i])
        if t is None: out.append(f'{f.at(i)}: its moment counts from the word "{m.get("word")}", which the line does not say: name a word of the line, or leave "word" empty.'); continue
        s = str(m.get("hit_sound")).strip().lower()
        if s in sounds: out.append(f'{f.at(i)}: its hit_sound "{s}" is that of line {sounds[s]}: give it another.')
        else: sounds[s] = i
        a, b = out_window(m, k == deep, f.kind)      # shortened by code where it ran long; its length alone is never a fault
        if a is None or b is None: continue
        hit = next((x for x in f.words if x["w"] and float(x["t0"]) < t + b - 1e-3 and float(x["t1"]) > t + a + 1e-3), None)
        if hit: out.append(f'{f.at(i)}: the word "{hit["w"]}" is spoken inside its moment\'s out_from to out_to: give the line a longer "hold" or move those times.')
    return out


def _hidden_thing(f):
    v = f.p.get("find"); v = v if isinstance(v, list) else [v] if v else []
    if len(v) != 1: return [f'line {f.i(v[1].get("where_line")) or 0 if len(v) > 1 and isinstance(v[1], dict) else 0}: {len(v)} hidden things are told, not one: exactly one line has "find": what it is.']
    x = v[0] if isinstance(v[0], dict) else {}; i = f.i(x.get("where_line"))
    if i is None or not str(x.get("what") or "").strip(): return ['line 0: the hidden thing is not told on a line: give that line "find": what it is.']
    out = [f'{f.at(i)}: the hidden thing lies too late: put it in a picture before second {FIND_BY * f.end:.0f}.'] if f.T[i][0] > FIND_BY * f.end + 1e-6 else []
    if f.kind == "long":
        what = str(x["what"]).strip().lower()
        if what != _word(what): out.append(f'{f.at(i)}: the hidden thing\'s "what" is not one plain word: name the thing in one word.')
        elif any(what in {_word(w) for w in _say(l).split()} for l in f.lines): out.append(f'{f.at(i)}: the hidden thing "{what}" is spoken in the film: no line says it.')
        if not str(x.get("first_comment") or "").strip(): out.append(f'{f.at(i)}: the hidden thing has no "first_comment": write the comment that asks the viewers for it.')
    return out


def _one_ask(f):
    v = f.p.get("find"); told = {x.get("where_line") for x in (v if isinstance(v, list) else [v]) if isinstance(x, dict)}
    if f.kind == "long" and not f.p.get("old_end"): told = set()      # the hidden thing is asked for in the first comment alone
    asks = [i for i, l in enumerate(f.lines) if i not in told and (ASK.search(_say(l)) or ASK.search(str(l.get("shown") or "")))]
    if f.kind == "long" and not f.p.get("old_end"):      # point 33: the film's only ask is its question (_the_end)
        return [f'{f.at(i)}: it asks the viewer to subscribe, comment or share: take those words out, the film asks only its last question.' for i in asks]
    if len(asks) != ASKS:
        i = asks[1] if len(asks) > 1 else max(0, len(f.lines) - 1)
        return [f'line {i}: {len(asks)} lines ask the viewer for something, not one: exactly one asks to subscribe, comment or share.']
    if f.kind == "long":
        e = f.i(f.p.get("story_end"))
        if e is None: return [f'line {asks[0]}: no line is the story\'s end: mark it "story_end": true and ask after it.']
        if asks[0] <= e: return [f'{f.at(asks[0])}: it asks before the story has ended: move the asking line after line {e}.']
    return []


def _numbers(f):
    ev = [(f.T[i][0], i, str(x).strip().lower()) for i, l in enumerate(f.lines) for x in (l.get("power") if isinstance(l.get("power"), list) else [l.get("power")]) if x and str(x).strip()]
    bad = set()
    for t, a, _n in ev:
        near = [(i, n) for u, i, n in ev if t <= u < t + POWERS_S]
        if len({n for _i, n in near}) > POWERS_MOST: bad |= {i for i in range(a + 1, max(i for i, _n in near)) if len(_say(f.lines[i]).split()) > POWERS_WORDS}
    said, again = set(), []
    for i in dict.fromkeys(i for _t, i, _n in ev):
        x = " ".join(_word(w) for w in _say(f.lines[i]).split())
        if x and x in said: again.append(f'{f.at(i)}: the same rule sentence is said twice: say it once.')
        said.add(x)
    return again + [f'{f.at(i)}: more than {POWERS_MOST} powers act around it and it has {len(_say(f.lines[i]).split())} spoken words: cut it to {POWERS_WORDS}.' for i in sorted(bad)]


def _tension(f):
    if f.kind == "short": return []
    out, marks, seen_loss = [], [], False
    ways = ("up", "hold", "out")
    for i, l in enumerate(f.lines):
        if "loss" not in l: continue
        seen_loss = True
        v = l.get("loss")
        if not isinstance(v, dict):
            out.append(f'{f.at(i)}: its loss is not an object: give "loss" an object with "what", "size" and "way".'); continue
        what = v.get("what")
        size = _num(v.get("size"))
        way = str(v.get("way") or "").strip().lower()
        if not isinstance(what, str) or not what.strip():
            out.append(f'{f.at(i)}: its loss has no "what": say in at most six words whose and what can be lost.'); continue
        if size is None or not 1 <= size <= 10:
            out.append(f'{f.at(i)}: its loss has size {v.get("size")!r}, not 1 to 10: give it a size from 1 to 10.'); continue
        if way not in ways:
            out.append(f'{f.at(i)}: its loss has way {v.get("way")!r}, not "up", "hold" or "out": give it one of those.'); continue
        marks.append({"i": i, "t": f.T[i][0], "what": " ".join(what.split()).lower(), "size": size, "way": way})
    if not seen_loss:
        return ['line 0: no line says what can be lost: give a line "loss": {"what": "whose thing", "size": 1..10, "way": "up" | "hold" | "out"}.']
    if not marks: return out
    E = f.end
    first = marks[0]
    if first["t"] > LOSS_BY_S + 1e-6:
        out.append(f'{f.at(first["i"])}: the first loss starts at {first["t"]:.1f} s, after second {LOSS_BY_S:g}: put the first loss on a line that starts by second {LOSS_BY_S:g}.')
    cur, prev_t = None, None
    for m in marks:
        if m["way"] == "out": continue
        if cur is None or m["what"] != cur["what"] or m["size"] >= cur["size"] + 2 - 1e-9:
            if prev_t is not None and m["t"] - prev_t > LOSS_GAP_S + 1e-6:
                out.append(f'{f.at(m["i"])}: {m["t"] - prev_t:.1f} s without a new worry, since {prev_t:.1f} s: add a loss with another "what", or the same "what" at least 2 sizes higher.')
            cur = m; prev_t = m["t"]
    if prev_t is not None:
        later = [m for m in marks if m["way"] == "out" and m["t"] > prev_t]
        h = later[-1] if later else None
        ht = h["t"] if h else E
        if ht - prev_t > LOSS_GAP_S + 1e-6:
            hi = h["i"] if h else len(f.lines) - 1
            out.append(f'{f.at(hi)}: {ht - prev_t:.1f} s without a new worry, since {prev_t:.1f} s: add a loss with another "what", or the same "what" at least 2 sizes higher.')
    biggest = max(m["size"] for m in marks)
    last3 = 2 * E / 3
    late_big = [m for m in marks if m["size"] == biggest and m["t"] >= last3 - 1e-6]
    early_big = [m for m in marks if m["size"] == biggest and m["t"] < last3 - 1e-6 and m["t"] > LOSS_OPEN_S + 1e-6]
    if biggest not in LOSS_BIG:
        b = next(m for m in marks if m["size"] == biggest)
        out.append(f'{f.at(b["i"])}: the biggest loss has size {biggest:g}, not 9 or 10: make the last danger size 9 or 10.')
    elif early_big:
        b = early_big[0]
        out.append(f'{f.at(b["i"])}: a loss of the biggest size {biggest:g} stands at {b["t"]:.1f} s, before the last third and after second {LOSS_OPEN_S:g}: keep that size for the last third.')
    elif not late_big:
        b = next(m for m in marks if m["size"] == biggest)
        out.append(f'{f.at(b["i"])}: the biggest size {biggest:g} is not reached in the last third (at {b["t"]:.1f} s): put its first line in the last third.')
    big_marks = late_big or [m for m in marks if m["size"] == biggest and m["t"] > LOSS_OPEN_S + 1e-6] or [m for m in marks if m["size"] == biggest]
    big_what = big_marks[0]["what"]
    climb_start = next((m for m in marks if m["what"] == big_what and m["t"] >= last3 - 1e-6), None)
    climb_out = None
    if climb_start is not None:
        climb_out = next((m for m in marks if m["what"] == big_what and m["way"] == "out" and m["i"] >= climb_start["i"]), None)
        if climb_out is None:
            out.append(f'{f.at(climb_start["i"])}: the last danger "{big_what}" has no "out": give its last line "way": "out".')
        else:
            d = climb_out["t"] - climb_start["t"]
            if not LOSS_LAST_S[0] - 1e-6 <= d <= LOSS_LAST_S[1] + 1e-6:
                out.append(f'{f.at(climb_out["i"])}: the last climb lasts {d:.1f} s from {climb_start["t"]:.1f} s to {climb_out["t"]:.1f} s, not {LOSS_LAST_S[0]:g} to {LOSS_LAST_S[1]:g} s: make it longer or shorter.')
            in_climb = [m for m in marks if m["what"] == big_what and climb_start["i"] <= m["i"] <= climb_out["i"]]
            if len(in_climb) < LOSS_LAST_N:
                out.append(f'{f.at(climb_start["i"])}: the last climb has {len(in_climb)} loss marks, not {LOSS_LAST_N}: add marks to it.')
            before = [m for m in in_climb if m["i"] < climb_out["i"]]
            for a, b in zip(before, before[1:]):
                if b["size"] < a["size"] - 1e-9:
                    out.append(f'{f.at(b["i"])}: the size of the last danger falls from {a["size"]:g} at {a["t"]:.1f} s to {b["size"]:g} at {b["t"]:.1f} s: never let it fall before the out.')
    climb_t = climb_start["t"] if climb_start is not None else last3
    prev, prev_i = 0.0, 0
    before_out = [m for m in marks if m["way"] == "out" and m["t"] <= climb_t + 1e-6]
    for m in before_out:
        if m["t"] - prev > LOSS_OUT_GAP_S + 1e-6:
            out.append(f'{f.at(m["i"])}: {m["t"] - prev:.1f} s passed without an "out" since {prev:.1f} s before the last climb: let each danger go with an "out" within {LOSS_OUT_GAP_S:g} s.')
        prev, prev_i = m["t"], m["i"]
    if climb_t - prev > LOSS_OUT_GAP_S + 1e-6:
        ci = climb_start["i"] if climb_start is not None else len(f.lines) - 1
        out.append(f'{f.at(ci)}: {climb_t - prev:.1f} s passed without an "out" since {prev:.1f} s before the last climb: let each danger go with an "out" within {LOSS_OUT_GAP_S:g} s.')
    active = []
    for k, m in enumerate(marks):
        if m["way"] == "out": continue
        end_t = marks[k + 1]["t"] if k + 1 < len(marks) else E
        if end_t > m["t"]: active.append((m["t"], end_t, m["size"]))
    def mean(a, b):
        tot = w = 0.0
        for x, y, sz in active:
            ov = max(0.0, min(y, b) - max(x, a))
            tot += sz * ov; w += ov
        return (tot / w if w else 0.0), w
    m1, w1 = mean(0.0, E / 3); m3, w3 = mean(last3, E)
    if m3 <= m1 + 1e-9:
        lm = next((m for m in marks if m["t"] >= last3 - 1e-6), marks[-1])
        out.append(f'{f.at(lm["i"])}: the last third\'s mean loss size is {m3:.1f}, not above the first third\'s {m1:.1f}: make the losses bigger later.')
    if climb_out is not None:
        share = climb_out["t"] / E if E else 0.0
        if not LOSS_OUT_PC[0] - 1e-6 <= share <= LOSS_OUT_PC[1] + 1e-6:
            out.append(f'{f.at(climb_out["i"])}: the last "out" at {climb_out["t"]:.1f} s is {share * 100:.0f}% of the film, not {LOSS_OUT_PC[0] * 100:g} to {LOSS_OUT_PC[1] * 100:g}%: move it into that span (counted on 23 films, 27 Dec 2026).')
        if not any(l.get("decides") and f.T[i][0] < E / 2 - 1e-9 for i, l in enumerate(f.lines)):      # a mark, not a number: it moves with its line when a repair adds or drops one
            out.append(f'{f.at(climb_out["i"])}: no line before half-time is marked "decides": mark the early line that shows what decides the last "out" with "decides": true, or let an early line show it.')
        if E - climb_out["t"] > LOSS_TAIL_S + 1e-6:
            out.append(f'{f.at(climb_out["i"])}: the film goes on {E - climb_out["t"]:.1f} s after the last out at {climb_out["t"]:.1f} s, over {LOSS_TAIL_S:g} s: end it within {LOSS_TAIL_S:g} s of the out.')
    return out


def _dare_norm(v):
    return " ".join(re.sub(r"[^a-z0-9' ]+", " ", str(v or "").lower()).split())


def _recent_dares():
    from whatifs import comicidea as CI
    try: rows = CI.newest(CI.REC)[:DARE_RECENT]
    except Exception: return []
    return [d.get("dare") for _r, d in rows if isinstance(d, dict) and isinstance(d.get("dare"), dict)]


def _cast_names(paper, lines):
    out = set()
    for p in _rows((paper or {}).get("people")):
        if isinstance(p, dict):
            n = str(p.get("name") or "").strip().lower()
            if n and n not in ("hero", "narrator"): out.add(n)
    for l in lines or []:
        if not isinstance(l, dict): continue
        for k in ("who", "to_hero"):
            n = str(l.get(k) or "").strip().lower()
            if n and n not in ("hero", "narrator"): out.add(n)
        for k in ("in_picture", "name"):
            v = l.get(k); vals = v if isinstance(v, list) else [v] if v else []
            for x in vals:
                n = str(x).strip().lower()
                if n and n not in ("hero", "narrator"): out.add(n)
    return out - {"you", "i"}      # 1 Jan 2027: a hero called "You" made every dare that speaks to the viewer one that names the cast


def _dare(f):
    if f.kind != "long" or "dare" not in f.p: return []
    at = f.i(f.p.get("dare_at"))
    if at is None: at = next((i for i, l in enumerate(f.lines) if isinstance(l, dict) and l.get("dare")), 0)
    v = f.p.get("dare")
    s = lambda msg: f"{f.at(at)}: dare: {msg}"
    if not isinstance(v, dict): return [s('"dare" is not an object: give it {"claim": one sentence, "ask": one question}.')]
    raw_claim, raw_ask = v.get("claim"), v.get("ask")
    claim = " ".join(raw_claim.split()) if isinstance(raw_claim, str) else ""
    ask = " ".join(raw_ask.split()) if isinstance(raw_ask, str) else ""
    out = []
    if not claim: out.append(s('the dare has no "claim": write one sentence of at most 14 words that a viewer would argue with.'))
    if not ask: out.append(s('the dare has no "ask": write one question of at most 14 words that one name or one trick can answer.'))
    if not claim and not ask: return out
    if claim:
        n = len(claim.split())
        if n > DARE_WORDS: out.append(s(f"the claim has {n} words, over {DARE_WORDS}: cut it to {DARE_WORDS} words."))
        if re.search(r"[.!?]\s+\S", claim): out.append(s("the claim is not one sentence: make it one sentence."))
    if ask:
        n = len(ask.split())
        if n > DARE_WORDS: out.append(s(f"the ask has {n} words, over {DARE_WORDS}: cut it to {DARE_WORDS} words."))
        if not ask.endswith("?"): out.append(s("the ask is not a question: end it with a question mark."))
        first = (re.findall(r"[a-z']+", ask.lower()) or [""])[0]
        if first in DARE_NO: out.append(s(f'the ask is a yes-or-no question ("{first}..."): ask who or how, a question one name or one trick can answer.'))
    both = claim + " " + ask
    banned = DARE_NEVER.search(both)
    if banned: out.append(s(f'the dare says "{banned.group(0)}": never ask for comments, let me know or what do you think.'))
    for name in sorted(_cast_names(f.p, f.lines)):
        if re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", both.lower()):
            out.append(s(f'the dare names "{name}", of the film\'s own cast: name no figure, film, brand or living person.'))
    if claim and ask:
        c, a = _dare_norm(claim), _dare_norm(ask)
        for old in _recent_dares():
            if c == _dare_norm(old.get("claim")) and a == _dare_norm(old.get("ask")):
                out.append(s("the dare is one of the last ten films' dares: write a claim and ask that fit THIS film alone.")); break
    return out


def dare_faults(paper, kind="long"):
    """[sentence] of the dare alone (law 11), [] when it is absent or keeps the law."""
    if kind != "long": return []
    return _dare(_Film(paper or {}, kind))


# ------------------------------------------------------------------ K40b (31 Dec 2026): the dare never vanishes
# The plain question of each kind, for a film whose writer's dare cannot stand: it asks the viewer about himself and names nobody.
PLAIN_DARES = {
    "POWER": ("You would not stay this calm with such a power.", "What would you do with it first?"),
    "WISH": ("You would wish for this and regret it by morning.", "What would you use it for first?"),
    "DANGER": ("You think you would live through this night.", "What would you save first?"),
    "LOVE": ("You would have said it far too late.", "What would you have said first?"),
    "MYSTERY": ("You think you saw the answer coming.", "What did you notice first?"),
    "NATURE": ("You would not last a week with this gift.", "What would you try first?"),
    "ESCAPE": ("You think your own plan would have worked.", "How would you have got out?"),
    "DETECTIVE": ("You think you solved it before the end.", "What gave it away for you?"),
    "TIME": ("You would change the one thing you should leave.", "Which day would you live again?"),
    "MIND": ("You think this would never work on you.", "What would make you say yes?"),
    "THRONE": ("You think you would have ruled it better.", "What would your first order be?"),
    "RISE": ("You would forget who stood by you at the top.", "What would you buy first?"),
    "UNCANNY": ("You think you would have stayed in that room.", "What would you do when it knocks?"),
    "OTHER": ("You think you would have chosen better.", "What would you have done first?"),
}
# A name is changed for a pronoun only where it is the doer of its sentence: at its start, right after the word that asks ("Why did ..."), or after a word that opens a new doer ("that", "when" ...) - and a verb follows it.
_ASKS = re.compile(r"(?:why|how|when|what|where|which \w+)\s+(did|does|do|should|would|could|will|can|was|were|is|are|had|has|have)\s+", re.I)
_OPENS = re.compile(r"\b(?:that|when|if|because|whether|while|after|before|until|once|than)\s+$", re.I)
_DOES = frozenset("was were is are had has have did does do would should could will can might must never always really only just also".split())
_PAST = frozenset("sold told left lied kept took gave made ran saw knew lost paid chose broke went said let put cut stole threw hid fought won found forgot came got sat stood slept sent built held meant".split())
_ONE = frozenset("was is has does".split())        # not after "they"
_MANY = frozenset("were are have do".split())      # not after "he" or "she"


def plain_dare(kind):
    """The plain question of a film's kind, as a dare: {"claim", "ask"}."""
    claim, ask = PLAIN_DARES.get(str(kind or "").upper(), PLAIN_DARES["OTHER"]); return {"claim": claim, "ask": ask}


def _unnamed(text, pronouns):
    """The text with every name of the film changed for "he", "she" or "they", or None where one of them cannot go and leave a sentence that stands."""
    for name in sorted(pronouns, key=len, reverse=True):
        while m := re.search(rf"(?<![A-Za-z0-9])(?:(the)\s+)?({re.escape(name)})(?![A-Za-z0-9])", text, re.I):
            before, after, p = text[:m.start()], text[m.end():], pronouns[name]
            asks = _ASKS.fullmatch(before.rsplit(". ", 1)[-1])
            if not (not before.strip() or before.rstrip().endswith((".", "!", "?")) or asks or _OPENS.search(before)): return None
            if not m.group(1) and not m.group(2)[0].isupper(): return None      # a bare common word is not the doer
            follows = re.match(r"\s+([A-Za-z]+)(?![A-Za-z'\u2019])", after)
            if not follows: return None
            verb = follows.group(1).lower(); helper = asks.group(1).lower() if asks else ""
            if not (asks or verb in _DOES or verb in _PAST or verb.endswith("ed")): return None
            if (p == "they" and (verb in _ONE or helper in _ONE)) or (p != "they" and (verb in _MANY or helper in _MANY)): return None
            text = before + (p.capitalize() if not before.strip() or before.rstrip().endswith((".", "!", "?")) else p) + after
    return text


# ------------------------------------------------------------------ 1 Jan 2027: words that travel (the person, the reply, the deal). Never a law: a field that is missing or does not keep its form is left out by code, and no paper is asked for or refused because of it.
DEAL_WORDS = 20      # the whole first comment that asks for a side
MIRROR_WORDS, ANSWERS_WORDS, SEND_LINE_WORDS, SIDE_LETTERS = 14, 12, 16, 25      # 25 letters: Instagram's own limit for one answer of a poll
TRAVEL_NEVER = re.compile(r"\btag(?:s|ged|ging)?\b|\bsend (?:this|it to)\b|\bshare (?:this|it)\b|\bsubscrib\w*|https?:|www\.|\.com\b|[#@<>]", re.I)


def people_names(paper):
    """The names of the film's own people: nobody who has not seen it knows them."""
    names = {str(p.get("name") or "").strip().lower() for p in _rows((paper or {}).get("people")) if isinstance(p, dict)}
    return names - {"", "you", "i", "hero", "narrator"}


def _fit(text, words, names=()):
    """The text in one line, "" when it is none, is too long, names one of the film's people, or asks for anything."""
    t = " ".join(text.split()) if isinstance(text, str) else ""
    if not t or len(t.split()) > words or TRAVEL_NEVER.search(t) or DARE_NEVER.search(t): return ""
    return "" if any(re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", t.lower()) for n in names) else t


def deal_of(dare, names=()):
    """The dare with what of its two sides keeps its form: {"claim", "ask"} always, "for" and "against" only as a pair, "a" and "b" (the two answers) only as a pair. {} = no dare."""
    d = dare if isinstance(dare, dict) else {}
    out = {k: " ".join(str(d.get(k) or "").split()) for k in ("claim", "ask")}
    if not all(out.values()): return {}
    f, g = (_fit(d.get(k), DARE_WORDS, names) for k in ("for", "against"))
    if f and g and _dare_norm(f) != _dare_norm(g): out.update({"for": f, "against": g})
    a, b = (_fit(d.get(k), DARE_WORDS, names).strip(" .!,;:\"'") for k in ("a", "b"))
    if a and b and max(len(a), len(b)) <= SIDE_LETTERS and _dare_norm(a) != _dare_norm(b): out.update({"a": a, "b": b})
    return out


def two_sided(dare):
    """Is it a deal: a reason seen in the film for each of its two sides?"""
    return bool(isinstance(dare, dict) and dare.get("claim") and dare.get("ask") and dare.get("for") and dare.get("against"))


def _sentence(t): return t[:1].upper() + t[1:] + ("" if t[-1:] in ".?!" else ".")


def deal_question(d):
    """The ask with its two answers in it: "Which goes first in your house: the kettle or the lies?"."""
    q = d["ask"].rstrip("?. ")
    if not d.get("a") or " or " in q.lower() or all(_dare_norm(d[k]) in _dare_norm(q) for k in ("a", "b")): return q + "?"
    return f"{q}: {d['a']} or {d['b']}?"


def deal_words(d):
    """The deal for a first comment, short enough to answer at a glance: "A or B: claim", the two answers in capitals, DEAL_WORDS at most, no reasons (the reader has his own). Where that is not to be had: its question alone."""
    if d.get("a") and d.get("b"):
        said = f"{d['a'].upper()} or {d['b'].upper()}: {_sentence(d['claim'])}"
        if len(said.split()) <= DEAL_WORDS: return said
        short = f"{d['a'].upper()} or {d['b'].upper()}?"; q = f"{_sentence(d['ask'].rstrip('?. ') + '?')} {short}"
        return q if len(q.split()) <= DEAL_WORDS else short
    return deal_question(d)


def travel(paper):
    """What of a film's paper stands beside its little stories: {"mirror": the person everybody knows, "reply": {"to": a friend's message, "line": the line that answers it}}, each only where it is there and keeps its form."""
    p = paper if isinstance(paper, dict) else {}; names = people_names(p); s = p.get("send_on") if isinstance(p.get("send_on"), dict) else {}
    m, to, line = _fit(p.get("mirror"), MIRROR_WORDS, names), _fit(s.get("answers"), ANSWERS_WORDS, names), _fit(s.get("line"), SEND_LINE_WORDS, names)
    return {**({"mirror": m} if m else {}), **({"reply": {"to": to, "line": line}} if to and line else {})}


def side_of(said):
    """Which side a reader took ("A: ..." or "B, because ..."): "a", "b", or "" when he did not say it plainly."""
    m = re.match(r"\W*([ab])\W*(?:$|[:,.;)-]|because\b)", str(said or ""), re.I); return m.group(1).lower() if m else ""


def side_note(dare, two):
    """[one line for the mend] when both readers took the same side of the deal, else []."""
    took = [side_of(s.get("side")) for s in two or [] if isinstance(s, dict)]
    if len(took) != 2 or not took[0] or took[0] != took[1] or not (isinstance(dare, dict) and dare.get("a") and dare.get("b")): return []
    weak, why = ("b", "against") if took[0] == "a" else ("a", "for")
    return [f'the dare splits nobody: both strangers take "{dare[took[0]]}". Make the side of "{dare[weak]}" stronger: let one scene show a better reason for it, and write that reason in the dare\'s "{why}". The other side stays as strong as it is.']


def dare_kept(dares, paper, kind):
    """The dare a film leaves its writing with, never nothing: the first of the writer's that keeps law 11 (one with two answers before one without); else the first that keeps it once code has taken its names out; else the plain question of the kind."""
    names = people_names(paper)
    def clean(d): return deal_of(d, names) or {k: " ".join(str(d.get(k) or "").split()) for k in ("claim", "ask")}
    def lawful(d): return d["claim"] and d["ask"] and not dare_faults(dict(paper or {}, dare=d), "long")
    given = sorted((clean(d) for d in dares if isinstance(d, dict)), key=lambda d: "a" not in d)
    if got := next((d for d in given if lawful(d)), None): return got
    sexes = {str(p.get("name") or "").strip().lower(): str(p.get("sex") or "").strip().lower() for p in _rows((paper or {}).get("people")) if isinstance(p, dict)}
    pronouns = {n: sexes.get(n) if sexes.get(n) in ("he", "she") else "they" for n in _cast_names(paper, _rows((paper or {}).get("lines")))}
    for d in given:
        mended = {k: _unnamed(v, pronouns) if k in ("claim", "ask") else v for k, v in d.items()}
        if all(mended.values()) and lawful(mended): return mended
    return plain_dare(kind)


LAWS = (_first_deed, _second_by_2, _three_steps, _end, _place, _sad_beat, _moments, _hidden_thing, _one_ask, _numbers, _tension, _dare, _touch, _calm_in_fight, _click_kept)


def faults(paper, kind):
    """[sentence] of every law the paper breaks, each naming the line and what to change. [] = it keeps them all."""
    if kind not in KINDS: raise ValueError(f"a film is long or short, not {kind!r}")
    f = _Film(paper, kind)
    if not f.lines: return ["line 0: the paper has no lines: write them."]
    return [s for law in LAWS for s in law(f)]

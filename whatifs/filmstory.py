"""The story writer of the film agent (D14): the shape of a story, its check by code, its writer on the Short writer's money line, and the door that hands the pipeline its next story. See docs/CURRENT/SYSTEM.md."""
# DUET JOB 59 (23 Dec 2026, FILM_AGENT_BUILD orders 12 and 13; 13 wins). film_topics.json held ONE story, written by hand: without a writer the pipeline could not make its second film by itself.
# A STORY is what film_topics.json holds, and every beat has four keys more: does (the one thing he does), answers (what the world does back), view (home, move or close), state (how far the one
# growing sign has come, 0 to 100). One man, one place, one growing sign, one affliction; 10 to 13 beats, 70 to 90 spoken words, "you"; the first line is the accident itself; he ends alive and safe.
# misses() is pure code and asks no model. write() asks the model the way the ordeal's writer is asked (models.ask, role short_writer: the costguard line "writing", the stop governor.monthly_cap_reached),
# gives the misses back ONCE, then gives up with a reason; a story that passes is looked up at a source as filmrun._facts does. next_story() publishes nothing and starts nothing.
from __future__ import annotations
import json, os, re
from whatifs.core import log, scrub

STORIES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "film_stories.json")
TOPICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "film_topics.json")      # read only: its one story, written by hand, is the writer's example
KEYS = ("id", "premise", "title", "last", "place", "light", "ordeal", "beats", "facts")
ORDEAL = ("affliction", "what", "want", "line", "mark")
BEAT = ("line", "does", "answers", "view", "state")
VIEWS = ("home", "move", "close")
BEATS, WORDS = (10, 13), (70, 90)
HOME_LEAST, CRIES_MOST, YOU_LEAST = 3, 1, 3
LINE_MOST, FIRST_MOST, LONG_WORD = 12, 10, 12        # words in a line, in the first line; letters in a word a tired stranger gets at once
FACTS_LEAST = 3
ROLE, FAKE_KEY, MAX_TOKENS = "short_writer", "film_story", 4000      # the ordeal's own writer and its money line (costguard: "writing", text:short_writer)

GORE = re.compile(r"\b(?:blood\w*|bleed\w*|gor(?:e|y)|guts|wound\w*|corpses?|dead bod(?:y|ies)|mangled|sever(?:ed|s)|entrails|splatter\w*|decapitat\w*|limbs? torn|skull|bones? (?:snap|break|stick)\w*)\b", re.I)
DEATH = re.compile(r"\b(?:die[sd]?|dying|dead|death|drown(?:s|ed)|killed|lifeless|corpse)\b", re.I)
BRAND = re.compile(r"\b(?:coca[- ]?cola|pepsi|nike|adidas|apple|iphone|ipad|samsung|google|tesla|toyota|ford|bmw|mercedes|boeing|airbus|otis|gopro|red bull|nasa|spacex|amazon|youtube|tiktok|instagram|"
                   r"facebook|disney|marvel|lego|rolex|honda|volvo|jeep|kawasaki|yamaha|north face|patagonia)\b", re.I)
OTHER = re.compile(r"\b(?:someone|somebody|anyone|anybody|another (?:man|person|body|figure)|a second (?:man|person)|strangers?|rescuers?|friends?|crew|pilots?|partners?|wife|husband|mother|father|"
                   r"sons?|daughters?|brothers?|sisters?|woman|women|men|child|children|kids?|boys?|girls?|crowd|people|she|her|divers?|doctors?|helpers?|guides?|workers?|farmers?)\b", re.I)
CRY = re.compile(r"\b(?:scream\w*|shout\w*|yell\w*|cr(?:y|ies|ied|ying)|shriek\w*|howl\w*)\b", re.I)
YOU = re.compile(r"\b(?:you|your|yours|yourself)\b", re.I)
WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")
NUM_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
             "forty": 40, "fifty": 50, "sixty": 60, "hundred": 100, "thousand": 1000, "million": 1000000, "twice": 2, "double": 2, "triple": 3, "half": 0.5, "dozen": 12}
NUMBER = re.compile(r"\d+(?:[.,]\d+)*|\b(?:" + "|".join(NUM_WORDS) + r")\b", re.I)
SPOKEN_ONE = ("one",)      # "one step", "one leg": the story's one thing, never a claim


def _s(v): return " ".join(str(v or "").split())
def _beats(st): return [b for b in (st or {}).get("beats") or [] if isinstance(b, dict)]
def lines(st): return [_s(b.get("line")) for b in _beats(st)]
def words(st): return sum(len(l.split()) for l in lines(st))
def _state(v):
    try: x = float(v)
    except (TypeError, ValueError): return None
    return x if 0 <= x <= 100 else None
def _value(tok):
    t = tok.lower()
    if t in NUM_WORDS: return float(NUM_WORDS[t])
    try: return float(t.replace(",", ""))
    except ValueError: return None
def _numbers(text): return [m.group(0) for m in NUMBER.finditer(str(text or "")) if m.group(0).lower() not in SPOKEN_ONE]
def _stands(tok, facts):
    """Does a fact's claim say this number, as a figure or as a word (twice = 2 = two)?"""
    v = _value(tok)
    for f in facts:
        c = str(f.get("claim") or "")
        if any(_value(x) == v for x in _numbers(c)): return True
    return False
def _norm(v): return " ".join(re.findall(r"[a-z0-9]+", str(v or "").lower()))


def misses(st):
    """What a story misses of its shape, each in words its one rewrite can follow ([] = it is a story). Pure: the story alone, no model."""
    if not isinstance(st, dict): return ["the story is not an object"]
    from whatifs import kinds as KIN, packaging as PK
    p = [f'no "{k}"' for k in KEYS if k not in st or st.get(k) in (None, "", [], {})]
    o = st.get("ordeal") if isinstance(st.get("ordeal"), dict) else {}
    p += [f'the ordeal has no "{k}"' for k in ORDEAL if not _s(o.get(k))]
    bs = _beats(st); n = len(bs)
    if not BEATS[0] <= n <= BEATS[1]: p.append(f"the story has {n} beats ({BEATS[0]} to {BEATS[1]})")
    if not bs: return p
    w = words(st)
    if not WORDS[0] <= w <= WORDS[1]: p.append(f"the story has {w} spoken words ({WORDS[0]} to {WORDS[1]})")
    ls = lines(st)
    # every beat: its line, what he does, what the world does back, its view, its state
    for i, b in enumerate(bs, 1):
        bare = [k for k in BEAT if (k == "state" and _state(b.get(k)) is None) or (k != "state" and not _s(b.get(k)))]
        if bare: p.append(f"beat {i} has no {', no '.join(bare)}" + (" (state is a number from 0 to 100)" if "state" in bare else ""))
        if _s(b.get("view")) and _s(b.get("view")) not in VIEWS: p.append(f"beat {i} has the view '{_s(b.get('view'))[:20]}' (one of {', '.join(VIEWS)})")
        if len(ls[i - 1].split()) > LINE_MOST: p.append(f"the line of beat {i} has {len(ls[i - 1].split())} words (at most {LINE_MOST})")
        long_ = [x for x in WORD.findall(ls[i - 1]) if len(x) > LONG_WORD]
        if long_: p.append(f"beat {i} says '{long_[0]}': a plain word a tired stranger gets at once")
    if len(ls[0].split()) > FIRST_MOST: p.append(f"the first line has {len(ls[0].split())} words (at most {FIRST_MOST}): it is the accident itself")
    s0 = _state(bs[0].get("state"))
    if s0 is not None and s0 <= 0: p.append("the sign stands at 0 in the first beat: the first line is the accident itself, already happening")
    # "you"
    yo = sum(1 for l in ls if YOU.search(l))
    if yo < YOU_LEAST: p.append(f"{yo} lines speak to you (at least {YOU_LEAST}: it happens to you)")
    # two neighbours never the same act in the same view
    for i in range(1, n):
        a, b = bs[i - 1], bs[i]
        if _norm(a.get("does")) and _norm(a.get("does")) == _norm(b.get("does")) and _s(a.get("view")) == _s(b.get("view")): p.append(f"beats {i} and {i + 1} show the same act in the same view")
    # the home view, at least three times, the sign grown each time
    home = [(i, _state(b.get("state"))) for i, b in enumerate(bs, 1) if _s(b.get("view")) == "home"]
    run = 1 if home else 0
    for (_i, x), (_j, y) in zip(home, home[1:]):
        if x is None or y is None or y <= x: break
        run += 1
    if len(home) < HOME_LEAST: p.append(f"the home view comes {len(home)} times (at least {HOME_LEAST}, the sign grown each time)")
    elif run < HOME_LEAST: p.append(f"the sign grows over only {run} of the first home views (at least {HOME_LEAST} in a row, each higher than the last)")
    # one cry
    cries = [i for i, b in enumerate(bs, 1) if "!" in ls[i - 1] or CRY.search(f"{b.get('does') or ''} {b.get('answers') or ''} {ls[i - 1]}")]
    if len(cries) > CRIES_MOST: p.append(f"beats {', '.join(map(str, cries))} cry out (one cry a film at most)")
    # what no story holds
    told = " . ".join(ls + [_s(b.get(k)) for b in bs for k in ("does", "answers")] + [_s(st.get("last")), _s(st.get("place")), _s(st.get("title"))])
    for rx, why in ((GORE, "blood or gore"), (BRAND, "a brand"), (OTHER, "a second person: he is alone")):
        m = rx.search(told)
        if m: p.append(f"the story holds {why} ('{m.group(0)}')")
    ad = PK.ad_risk(" ".join(ls + [_s(st.get("title"))]))
    if ad: p.append(f"an advertiser refuses the words {', '.join(ad)}")
    end = " . ".join([ls[-1], _s(bs[-1].get("does")), _s(bs[-1].get("answers")), _s(st.get("last"))])
    m = DEATH.search(end)
    if m: p.append(f"the end says '{m.group(0)}': he ends alive and safe")
    # one affliction
    found = set()
    for b in bs: found |= KIN.found(" . ".join(_s(b.get(k)) for k in ("line", "does", "answers")))
    if len(found) > 1: p.append(f"the story brings {len(found)} afflictions ({', '.join(sorted(found))}): one affliction from the first line to the last")
    # every number or claim stands in the facts, with its source and its link
    fs = [f for f in st.get("facts") or [] if isinstance(f, dict)]
    if len(fs) < FACTS_LEAST: p.append(f"the story has {len(fs)} facts (at least {FACTS_LEAST}, each with its source and its link)")
    for k, f in enumerate(fs, 1):
        if not _s(f.get("claim")) or not _s(f.get("source")) or not str(f.get("link") or "").startswith("https://"): p.append(f"fact {k} has no claim, no source or no https link")
    for i, l in enumerate(ls, 1):
        for t in _numbers(l):
            if not _stands(t, fs): p.append(f"beat {i} says '{t}': no fact says that number")
    return p


def known(facts): return " ".join(f"{f['claim']} ({f['source']})" if isinstance(f, dict) else str(f) for f in facts or [])      # as filmrun gives the facts to shortfacts


def script(st):
    """The story as filmrun.topic hands it on: the script's own keys."""
    return {k: st[k] for k in ("title", "premise", "place", "light", "last", "ordeal", "beats", "facts") if k in st}


def example():
    """The writer's example: the one story written by hand (film_topics.json), read, never changed."""
    with open(TOPICS, encoding="utf-8") as f: return json.load(f)[0]


BRIEF = """\
You write ONE story for a vertical Short of about 30 seconds: one accident happening to one man - the viewer, "you" - in one place, from the first second until he is out of it, alive and safe.
A tired stranger watches with his thumb over the screen. Every beat makes him want to see the next.
THE SHAPE:
- One man, one place, one growing sign, one affliction. Nobody else is in it: never a second person, never a rescuer.
- [BEATS] beats; [WORDS] spoken words in all; each line at most [LINE] words, plain words a tired stranger gets at once, spoken to "you".
- The first line is the accident itself, already happening, at most [FIRST] words.
- Every beat has: "line" (the spoken words), "does" (the ONE thing he does), "answers" (what the world does back), "view" (home, move or close), "state" (how far the one growing sign has come, 0 to 100).
- HE ACTS AND THE WORLD ANSWERS in nearly every beat. Two neighbours never show the same act in the same view.
- THE HOME VIEW: the same wide view of the whole man in his place, with its one landmark, at least [HOME] times, the sign higher each time.
- One cry at most. No blood, no gore, no brand, no second person. He ends alive and safe.
- True facts only. Where the common belief is false, say the truth: that is the turn of the story. Every number you say stands in "facts", with its source and its https link; a claim you cannot source is left out. Never invent a source.
JSON only, the shape of this example (its premise is another; never take its words): [EXAMPLE]
"""


def brief():
    from whatifs.data import AI_TELLS
    o = BRIEF
    for k, v in (("[BEATS]", f"{BEATS[0]} to {BEATS[1]}"), ("[WORDS]", f"{WORDS[0]} to {WORDS[1]}"), ("[LINE]", LINE_MOST), ("[FIRST]", FIRST_MOST), ("[HOME]", HOME_LEAST), ("[EXAMPLE]", json.dumps(example()))): o = o.replace(k, str(v))
    return o + "\nNever use these phrases: " + ", ".join(AI_TELLS) + "."


def _slug(t): return "-".join(re.findall(r"[a-z0-9]+", str(t or "").lower()))[:40] or "story"
def _shaped(r, premise):
    if not isinstance(r, dict): return r
    st = {k: r[k] for k in KEYS if k in r}; st.setdefault("premise", premise); st.setdefault("id", _slug(st.get("title") or premise)); return st


def _money_left():
    """'' = the month may pay a call; else why not. The ordeal writer's own stop (models.ask asks it too), asked BEFORE the call so that a used-up month asks nothing."""
    from whatifs import governor as G
    return "the month's money is used up (governor.monthly_cap_reached): no call was made" if G.monthly_cap_reached(maintenance=False) else ""


def _looked(st, ep, look):
    """Its words looked up at a source as filmrun._facts does: a look that found none is asked once more, of the other maker's search. A no is a no."""
    from whatifs import shortfacts as SF
    look = look or SF.look; t = {"premise": st.get("premise") or "", "facts": known(st.get("facts"))}; sc = script(st)
    r = look(sc, t, ep); return look(sc, t, ep, role=SF.SECOND) if r.get("ok") is None else r


def write(premise, ep, ask=None, look=None):
    """One story for `premise` -> {"story": dict or None, "why": "" or the reason it gave up, "tries": calls made, "misses": what the last answer missed}. The model is asked as the ordeal's
    writer is (role short_writer, its money line and stop; no new stop, none raised, no model name typed); its misses go back ONCE; a story that passes is looked up at a source. Never raises."""
    from whatifs import models as M
    ask = ask or M.ask; out = {"story": None, "why": "", "tries": 0, "misses": []}; premise = _s(premise)
    if not premise: out["why"] = "no premise was handed in"; return out
    system = brief(); base = f"PREMISE: {premise}\n"; st = None
    for k in range(2):
        why = _money_left()
        if why: out["why"] = why; return out
        prompt = base if k == 0 else base + "REWRITE this story once. Keep what works; repair EXACTLY these:\n- " + "\n- ".join(out["misses"]) + "\nThe story:\n" + json.dumps(st)
        try: r = ask(ROLE, system, prompt, episode=ep, fake_key=FAKE_KEY, max_tokens=MAX_TOKENS)
        except Exception as e:
            out["tries"] += 1; out["why"] = f"the writer gave no answer: {type(e).__name__}: {scrub(e)[:160]}"; log(f"film story for '{premise[:60]}': {out['why']}", "WARN", ep); return out
        out["tries"] += 1; st = _shaped(r, premise); out["misses"] = misses(st)
        if not out["misses"]: break
    if out["misses"]:
        out["why"] = f"the story still misses its shape after its one rewrite: {'; '.join(out['misses'])[:300]}"; log(f"film story for '{premise[:60]}': no story ({len(out['misses'])} misses)", "WARN", ep); return out
    try: f = _looked(st, ep, look)
    except Exception as e: f = {"ok": None, "why": scrub(e)[:160]}
    if f.get("ok") is not True:
        out["why"] = ("a source refuses what it says: " if f.get("ok") is False else "its facts could not be looked up at a source: ") + str(f.get("why") or "")[:200]; return out
    out["story"] = st; return out


def stories():
    """The stories written before (film_stories.json), best first: by the views of the best Short its premise has had."""
    with open(STORIES, encoding="utf-8") as f: d = json.load(f)
    return sorted((s for s in d if isinstance(s, dict)), key=lambda s: -float((s.get("proof") or {}).get("views") or 0))


def next_story(done=(), premise=None, ep=None, ask=None, look=None):
    """The door for the pipeline: the best story not yet used (ids in `done`) that its check still passes, else write() with a premise the caller hands in, else None.
    -> {"story": dict or None, "why", "from": "kept" | "written" | ""}. It publishes nothing and starts nothing."""
    used = {_s(x) for x in done or ()}
    for s in stories():
        if _s(s.get("id")) not in used and not misses(s): return {"story": s, "why": "", "from": "kept"}
    if not _s(premise): return {"story": None, "why": "every kept story is used and no premise was handed in", "from": ""}
    r = write(premise, ep or "FILMSTORY", ask=ask, look=look)
    return {"story": r["story"], "why": r["why"], "from": "written" if r["story"] else ""}

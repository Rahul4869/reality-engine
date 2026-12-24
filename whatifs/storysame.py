"""The same thing by another name, for the story checks: a title that is nearly the one of a story told or waiting, and one place that a story calls by two names. Counted by code, Rs 0. See docs/CURRENT/SYSTEM.md."""
# Board row 6b (24 Dec 2026). storyshort.again compares the letters of a title's telling words and only with what was told or written ahead: "What If You Floated Every Time You Lied?" passed beside "What If Every Lie Made You
# Float?", which lies ready in the first list, and a story's second title (storycold shows it after two days) was held against nothing.
from __future__ import annotations
import json, os, re
from whatifs import lifetime as LIFE, storyshort as ST
from whatifs.core import log, scrub, store

FRAME = set("a an and any are as at away be been before being but by can could did do does ever every everything again for from get gets getting got had has have her him his how i if in into is it its just made make makes me my of off on once one only "
            "or our out over own see seeing show so some still suddenly than that the their them then there they this to tonight today day until up wake was way we were what when whenever where while who will with would you your yours".split())      # the frame every title of ours stands in, and words that tell nothing
FORMS = {"felt": "feel", "sent": "send", "told": "tell", "came": "come", "took": "take", "taken": "take", "gave": "give", "given": "give", "lied": "lie", "lying": "lie", "lost": "lose", "found": "find", "heard": "hear", "knew": "know", "known": "know",
         "thought": "think", "bought": "buy", "kept": "keep", "left": "leave", "woke": "wake", "woken": "wake", "saw": "see", "seen": "see", "showed": "show", "shown": "show", "feet": "foot", "died": "die", "dying": "die", "dead": "die", "death": "die", "flew": "fly",
         "flown": "fly", "flying": "fly", "stole": "steal", "stolen": "steal", "spoke": "speak", "spoken": "speak", "fell": "fall", "fallen": "fall", "ate": "eat", "eaten": "eat", "broke": "break", "broken": "break", "grew": "grow", "grown": "grow", "girlfriend": "she",
         "wife": "she", "boyfriend": "he", "husband": "he", "paid": "pay", "men": "man", "women": "woman", "children": "child", "kids": "child", "kid": "child"}
NEAR = 0.75                     # so much of the shorter title's telling words, two at least (two stories of ours share "sent" and "text" of three words each: they stay two) ...
MOST = 0.6                      # ... or so much of both titles' words together

# one kind of place, however a writer calls it; the first name of a line is the kind
KINDS = [k.split("|") for k in ("concert hall|theater|theatre|opera house", "hallway|corridor|passage|passageway|entrance hall|hall", "living room|lounge|sitting room|parlor|parlour", "bathroom|washroom|restroom|toilet", "bedroom|bed room|sleeping room",
         "dining room|dining hall", "meeting room|conference room|boardroom", "kitchen", "staircase|stairs|stairwell|stairway", "elevator|lift", "attic|loft", "basement|cellar", "apartment|flat", "bakery|baker", "cafe|coffee shop|coffeehouse|coffee house", "office|workplace",
         "classroom|school room|schoolroom", "rooftop|roof", "beach|seashore|seaside", "parking lot|car park", "bus stop", "bus", "train station|railway station", "train", "street|road|lane|alley", "square|plaza", "backyard|back yard|courtyard|yard", "garden", "park", "bridge", "forest|woods|wood", "supermarket|grocery store|grocery")]
LOOKS = {"small", "tiny", "little", "big", "large", "huge", "wide", "narrow", "cozy", "cosy", "clean", "plain", "very", "with", "and", "the", "its", "from", "over", "under", "behind", "beside", "before", "near", "along", "one", "two", "lit", "that", "inside", "light", "same", "whole", "long", "old", "new", "wall", "walls"}
ALIKE = 0.5                     # so much of what is told of the two places beside their kind is the same (measured on our finished stories: one place 0.52 and more, two places 0.47 and less)
LIGHT = {"morning", "evening", "night", "noon", "dusk", "dawn", "sun", "sunny", "sunset", "bright", "dark", "warm", "cold", "lamp", "lamplight", "window", "open"}      # light and hour alone make no place the same: his bedroom and hers at night


# ------------------------------------------------------------------ titles
def _root(w):
    w = FORMS.get(w, w); w = w[5:] if w.startswith("super") and len(w) > 8 else w      # superpowers are powers
    r = re.sub(r"(?<=[a-z]{3})(?:ing|ed|es|s)$", "", w); r = r[:-1] if len(r) > 3 and r[-1] == r[-2] and r != w and r[-1] not in "ls" else r
    return FORMS.get(r, r[:-1] if len(r) > 3 and r.endswith("e") else r)

def telling(title):
    """The words of a title that tell what it is about, each cut to its root; without the frame ("What If You Could")."""
    raw = re.findall(r"[a-z0-9]+", re.sub(r"'s\b|'", "", str(title or "").lower().replace("\u2019", "'"))); return {_root(w) for w in raw if w not in FRAME and FORMS.get(w, w) not in FRAME}

def near(a, b):
    """Would a viewer take the one title for the other? Two telling words and NEAR of the shorter title stand in the other, or MOST of all their words are the same."""
    x, y = telling(a), telling(b); n = len(x & y); return bool(n) and (n >= 2 and n >= NEAR * min(len(x), len(y)) or n >= MOST * len(x | y))

def _known():
    """[(the story's id, YouTube's Short or "", its title)]: every story that was told, waits written or lies ready in the first list, by both its titles, and every Short of ours that is public on the channel we post on now (lifetime.old: nobody there saw the earlier one's), whatever made it."""
    out = []
    for r in ST.rows() + ST.rows("ahead"):
        try: other = json.loads(r.get("json") or "{}").get("other_title") or ""
        except (ValueError, AttributeError): other = ""
        out += [(str(r.get("id") or ""), t) for t in (r.get("title"), other) if t]
    for name in json.loads(ST._file("first.json"))["stories"]:
        try: x = json.loads(ST._file(os.path.join("first", name))); out += [(str(x["id"]), t) for t in (x.get("title"), x.get("other_title")) if t]
        except (OSError, ValueError, KeyError): continue      # storyshort.first_list says so
    return out + [(str(r.get("slate") or "")[len(ST.MARK):] if ST.told(r) else "", r["title"]) for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("yt_id") or "").strip() and r.get("title") and not LIFE.old(r.get("made") or r.get("ts"))]

def title(st, past=()):
    """"" or the title - of a story that was told, waits its turn or stands on the channel - which this story's title or its second one nearly repeats. `past` = storyshort's earlier stories: one marked "kin" is no fault, the next film of a hit
    keeps its promise on purpose."""
    skip = {str(st.get("id") or "")} | {str(q.get("id") or "") for q in past or () if q.get("kin")}; mine = [t for t in (st.get("title"), st.get("other_title")) if t]
    return next((str(t) for sid, t in _known() if not (sid and sid in skip) and any(near(m, t) for m in mine)), "")

def same_words(st, past):
    """"" or the title of the hit this story follows, when it bears the very same one: YouTube shows two films of one name, and storyshort.untold takes them for one."""
    plain = lambda t: re.findall(r"[a-z0-9]+", str(t or "").lower()); return next((str(q["title"]) for q in past or () if q.get("kin") and plain(q.get("title")) == plain(st.get("title")) != []), "")


# ------------------------------------------------------------------ places
def _kind(p):
    """(the kind of place, the name used for it, the rest of the words that tell it apart) of one entry of a story's places: its words name the kind, else its id."""
    text = " ".join(re.findall(r"[a-z]+", str(p["words"]).lower())); own = " ".join(re.findall(r"[a-z]+", str(p["id"]).lower().replace("_", " ")))
    for t in (text, own):
        got = [(m.start(), -len(n), k[0], n) for k in KINDS for n in k for m in [re.search(rf"\b{n}\b", t)] if m]
        if got: _at, _l, kind, name = min(got); return kind, name, {w.rstrip("s") for w in text.replace(name, " ").split() if len(w) > 2 and w not in LOOKS}
    return "", "", set()

def same_place(a, b):
    """Are two entries of a story's places one place? The same kind, and the wording says so ("the same kitchen a year later") or ALIKE of what is told beside the kind is the same, a thing or a colour among it and not the light and the hour alone:
    of the shorter wording when the two call the kind by different names (hallway, corridor), of both together when they use one name (two streets of one town stay two; one dining room seen from the table and from the ceiling is one)."""
    (k, n, x), (m, o, y) = _kind(a), _kind(b); both = x & y
    if not k or k != m: return False
    if any(re.search(rf"\bsame (\w+ )?{c}\b", str(p["words"]).lower()) for p, c in ((a, n), (b, o))): return True
    return bool(both - LIGHT) and len(both) >= ALIKE * (min(len(x), len(y)) if n != o else len(x | y)) or n != o and not (x and y)

def rooms(st):
    """{each place a shot plays in: the first name of the same place}: how many places a story really has, whatever it calls them."""
    used = {x["place"] for b in st["beats"] for x in b["shots"]}; out = {}
    ps = [p for p in st["places"] if p["id"] in used]
    for i, p in enumerate(ps): out[p["id"]] = next((out[q["id"]] for q in ps[:i] if same_place(q, p)), p["id"])
    return out

def places(st):
    """[(id, id, name, name)]: one place that a story calls by two names. One name and two ids is no fault: a room seen from its table and from its ceiling has a picture for each."""
    by = {p["id"]: p for p in st["places"]}; pairs = [(one, i, _kind(by[one])[1], _kind(by[i])[1]) for i, one in rooms(st).items() if one != i]
    return [x for x in pairs if x[2] != x[3]]


# ------------------------------------------------------------------ both, as storyshort.faults says what is wrong
def faults(st, past=()):
    """[(code, what is wrong, in the writer's words)], [] = none. "again" holds a story after its one rewrite, "place" and "title" are notes. What cannot be read holds nothing."""
    out = []
    try: out += [("place", f"{a} and {b} are one place by two names ('{n}', '{o}'): give it one name, one id and one wording, or make it a place that looks different") for a, b, n, o in places(st)]
    except Exception as e: log(f"story road: its places were not compared ({type(e).__name__}: {scrub(e)[:100]})", "WARN")
    if (hit := same_words(st, past)): out.append(("title", f"it bears the very title of '{hit}', the film it follows: keep the promise and put the new event into the title"))
    try: t = title(st, past)
    except Exception as e: log(f"story road: its title was not held against the earlier ones ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); t = ""
    return out + ([("again", f"its title says nearly the same as '{t}', a story of ours that was told or waits its turn: give this one a title of its own, and an other_title that is as different")] if t else [])

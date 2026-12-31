"""The words tools/livesim.py's offline models say where whatifs/fakes.py repeats itself: a writer that hears its brief, and what-ifs that do not run dry by the fake's own poverty. See docs/CURRENT/SYSTEM.md."""
import json, re
from tools.livesim_world import h01

THING = """elevator|kitchen tap|front door|bicycle|bathroom mirror|city park|river|harbour|school bus|staircase|pillow|umbrella|garden|swimming pool|street lamp|bridge|train seat|window|fridge|wristwatch|roof|playground|forest path|beach|snowman|
aeroplane wing|lighthouse|carousel|library|football pitch|supermarket aisle|tent|canoe|balcony|cinema screen|greenhouse|tunnel|escalator|farm gate|campfire""".replace("\n", "").split("|")
EVENT = """{} grew one metre every hour|{} weighed as much as a mountain|{} followed you home|{} turned to glass at midnight|{} sank a little each night|{} pulled everything toward it|{} went silent for a week|{} opened onto the deep sea|
{} was suddenly as cold as the Moon|{} hummed louder every day|{} began to breathe|{} floated above your street|{} could not be left again|{} aged a century by morning|{} ran backwards until sunset|{} glowed so bright nobody slept""".replace("\n", "").split("|")
EVENT += """{} swallowed every sound nearby|{} melted like butter at noon|{} doubled its weight every minute|{} drifted out to sea|{} turned gravity sideways|{} froze the air around it|{} answered every question|{} leaked warm starlight|{} shrank to a thimble|
{} grew teeth overnight|{} caught fire but never burned|{} spun faster every morning|{} remembered your childhood|{} rained upward for hours|{} sang your secrets aloud|{} bent every road toward it|{} stood on the planet Mars|{} filled with quicksand|{} woke every sleeping dog|
{} stopped every clock nearby|{} vanished whenever you blinked|{} smelled of thunder|{} split into perfect copies|{} ruled the whole country""".replace("\n", "").split("|")
PLACE = """at your grandmother's farm|beside the airport|under the old castle|near the volcano|behind the hospital|in a desert village|on the thirtieth floor|by the frozen lake|inside a submarine|at the summer fair|next to the zoo|below the dam|across the border|in the jungle camp|
at the space station|outside the bakery|on the night ferry|near the waterfall|in the mountain hut|at the racetrack|beside the cemetery|in the rooftop garden|under the stadium|on the salt flats|near the power plant|in the fishing town""".replace("\n", "").split("|")
FAM = ["F09_space", "F08_rules", "F06_nature", "F01_body"]

def _new_whatifs(seed, n):
    out = []
    for i in range(n):
        t, e, w = (x[int(h01(seed, i, k) * len(x))] for x, k in ((THING, "t"), (EVENT, "e"), (PLACE, "w")))
        out.append({"premise": f"What if the {t} {w}{e.format('')}?", "headline": " ".join(w.capitalize() for w in f"your {e.format(t)}".split())[:88], "family": FAM[i % 4], "ptype": "collective", "pov_picture": f"you, beside the {t}"})
    return out

def _slate(prompt):
    from whatifs import shorts2 as SH2
    m = re.search(r"PREMISE: (.*)", prompt or ""); p = m.group(1).strip() if m else ""
    return next((r for r in getattr(SH2, "launch_slate", list)() if r.get("premise") == p), {}), p
ENDS = """waits where you left it|has the whole night to itself|looks almost friendly by now|does it all over again|was the easy part|belongs to nobody now|will still be there tomorrow|gets the last laugh|never says sorry|keeps your secret|stands there as if nothing happened|is only getting started|
knows the way back|outlives the whole street|opens one eye|smells of burnt toast|counts you as a friend|hums you to sleep|turns up on the news|has your name on it""".replace("\n", "").split("|")
HOW = "Tonight|Now|Still|Somewhere|Tomorrow|Meanwhile|Suddenly|Slowly".split("|"); PREP = "under|behind|beside|above|inside|beyond".split("|")
SPOT = "stairs|moon|oven|bridge|curtain|sofa|chimney|hedge|piano|bakery|ladder|clouds|harbour|fridge|barn|statue|fountain|attic|blanket|traffic|radio|mirror|garage|orchard|windmill|puddle|wardrobe|balcony|church|kettle".split("|")
FIRST = {"plain": ("Your {} just moved by itself.", "Tonight your {} wakes up.", "Your {} has a visitor tonight.", "Something is wrong with your {}.", "Your {} will not let go."),
         "if_flip": ("If your {} moves tonight, stand still.", "If your {} opens, do not look down.", "If your {} hums, leave it alone.", "If your {} grows, your street bends."),
         "when": ("When your {} wakes, the street bends.", "When your {} moves, hold on tight.", "When your {} turns, so do you."), "number": ("One {} now fills your street.", "One {} can hide your whole house.", "One {} just swallowed your street.")}
def _thing(prem): return next((t for t in sorted(THING, key=len, reverse=True) if t in prem.lower()), "")

WHO = """Your neighbour|Your best friend|The dog next door|A tired bus driver|Your little brother|The woman upstairs|A boy on a bike|Your old teacher|The postman|A crowd of strangers|Your own shadow|The night guard|A lost tourist|Your cousin|The baker|
An old fisherman|A sleepy police officer|The girl across the hall|A street singer|Your boss""".replace("\n", "").split("|")
DOES = """leans in close|drops a full cup of tea|stops and stares|laughs out loud|runs for the door|whispers your name|takes one slow step back|holds up a phone|climbs onto a chair|closes both eyes|points at the ceiling|forgets how to speak|
turns the lights off|grabs your sleeve|sits down on the floor|starts to count the windows|pulls the curtains shut|waves with both arms|throws a coat over it|knocks on every door""".replace("\n", "").split("|")
AND = """while the floor hums under your feet|because the air tastes of metal now|and the walls answer with a long creak|as the first cold wind comes in|so you hold the railing a little tighter|and your ears begin to ring|while dust falls softly from above|
but your hands will not stop shaking|and the whole room smells of rain|as your shoes fill slowly with sand|because nothing outside makes a sound|and every clock in sight has stopped|while the glass bends like warm butter|so you breathe through your sleeve|
and the dark gets a little closer|as something heavy rolls past the window|but the light keeps coming back|and your knees go soft like jelly|while the stairs slide gently sideways|because the ground is warmer than your skin""".replace("\n", "").split("|")
ODD = ("And this is odd: your coat now {} on its own.", "Then comes the odd part: the {} is behind you too.", "And here it turns strange: your {} has no weight at all.", "Then it goes quiet, and the {} looks straight at you.")
def _pick(xs, *k): return xs[int(h01(*k) * len(xs))]

def _script(key, prompt, ctx):
    """The offline writer's own script, made to do what a real writer does with its brief: the fixed first sentence stands, the last line hands back to it, the count runs one way, and no two premises get the same middle."""
    from whatifs import fakes as FK
    from whatifs.org import shortseat as SEAT
    s = json.loads(FK.fake_reply(key, prompt)); b = s.get("beats") or []; row, prem = _slate(prompt); first = row.get("first_sentence", "")
    if len(b) < 4: return json.dumps(s)
    own = _thing(prem); t = own or _pick(THING, "stand-in", prem); again = 0 if key == "short_script" else h01(prompt)      # asked to mend: another opening, as a writer who heard why
    if first: b[0]["line"] = first
    else:
        from whatifs.formats import opening_of
        kind = opening_of(b[0]["line"]); b[0]["line"] = _pick(FIRST.get(kind) or FIRST["plain"], "first", prem, again).format(t)
        if again and kind in ("if_flip", "when", "number"): w1, w2 = b[0]["line"].split(" ", 1); b[0]["line"] = f"{w1} {_pick(('that', 'the', 'this', 'an old', 'a cold', 'a huge', 'a tiny', 'a silent'), 'det', prem, again)} {w2.split(' ', 1)[1]}" if kind != "number" else f"One {_pick(('old', 'cold', 'huge', 'silent', 'strange'), 'det', prem, again)} {w2}"
        for x in b: x["picture"] = re.sub(r"\b" + re.escape(FK._short_word(prem)) + r"\b", t, x["picture"])
        w = next((x for x in PLACE if x in prem), ""); ti = prem.replace(f"the {t} {w} ", f"your {t} "); s["title"] = ti.title() if own and len(ti) <= 60 else "What If Your " + t.title() + (" Woke Up?" if own else " Felt It First?"); s["subject"] = "a " + t
    n0, n1 = (re.match(r"([\d.]+)\s*(.*)", str(row.get(k) or "")) for k in ("count_from", "count_to"))
    if n0 and n1:                                               # the slate's count: from its first label to its last, one way
        lo, hi = float(n0.group(1)), float(n1.group(1)); k = len(b) - 2
        for i, x in enumerate(b[1:]): v = lo + (hi - lo) * i / max(1, k); x["label"] = f"{v:.1f}".rstrip("0").rstrip(".") + " " + n1.group(2) if "." in n0.group(1) else f"{round(v)} {n1.group(2)}"
    w = sorted(SEAT.content_words(b[0]["line"]), key=lambda x: (-len(x), x)); word = w[int(h01("w", prem) * min(2, len(w)))] if w else "door"
    if any(x.get("role") == "count" for x in b):
        who = sorted(range(len(WHO)), key=lambda i: h01("who", prem, i)); does = sorted(range(len(DOES)), key=lambda i: h01("does", prem, i)); tail = sorted(range(len(AND)), key=lambda i: h01("and", prem, i)); odd = 0
        for i, x in enumerate(b[1:-1]):
            if x.get("surprise"): x["line"] = ODD[(int(h01("odd", prem) * 4) + odd) % 4].format(word); odd += 1
            else: x["line"] = f"{WHO[who[i]]} {DOES[does[i]]}, {AND[tail[i]]}."
    if w: b[-1]["line"] = f"{_pick(HOW, 'how', prem)} your {word} {_pick(ENDS, 'end', prem)}, {_pick(PREP, 'prep', prem)} the {_pick(SPOT, 'spot', prem)}."
    return json.dumps(s)

def answer(key, prompt, ctx):
    p = str(prompt)
    if key in ("bench", "premise_bank"):
        from whatifs.core import now_utc
        m = re.search(r"\b(\d+)\b", str(ctx.get("system") or "")); rows = _new_whatifs(f"{key}|{now_utc():%Y-%m-%d}", 40 if key == "premise_bank" else 14)
        sig = re.search(r"DEMAND SIGNALS \([^\n]*?\): (\[.*?\])\s*\n", p + "\n", re.S); hits = [x["video_id"] for x in json.loads(sig.group(1))] if sig else []      # the brief asks about 60% of them to answer a hit, by its id
        for i, r in enumerate(rows[:int(0.6 * len(rows))] if hits else []): r["source_video_id"] = hits[i % len(hits)]
        return json.dumps({"premises": rows})
    if key in ("premise_judge_claude", "premise_judge_gemini"):
        from whatifs import fakes as FK
        out = json.loads(FK.fake_reply(key, p)); pit = re.search(r"PITCHES: (\[.*?\])\s*\nReturn JSON", p, re.S)
        try: name = {str(x["id"]): x.get("premise", "") for x in json.loads(pit.group(1))} if pit else {}
        except Exception: name = {}
        for s in out.get("scores") or []:
            v = round(6.4 + 3.0 * h01("judge", name.get(str(s["id"]), s["id"])) - (0.2 if key.endswith("gemini") else 0), 1)
            s.update({k: v for k in s if k not in ("id", "note")})
        return json.dumps(out)
    if key in ("short_script", "short_fix", "short_gate_mend"): return _script(key, p, ctx)
    if key == "story_writer": return _story()
    if key == "story_judge": return _story_judge(p)
    return None


# ------------------------------------------------------------------ the story road: a writer that finds a new story each time, a judge that is not always content, a look that sees a fault now and then
WHOSE = "Brother|Teacher|Neighbour|Boss|Sister|Grandfather|Cousin|Coach|Dentist|Uncle|Classmate|Roommate|Barber".split("|")
VERB, THING = "Read|Smell|Stop|Hear|Paint|Borrow|Freeze|Trade|Count|Rewind|Taste".split("|"), "Dreams|Secrets|Rain|Shoes|Fears|Voices|Lies|Kisses|Silence|Shadows|Birthdays|Clouds|Songs|Promises|Mirrors|Letters|Bridges".split("|")      # 13, 11 and 17: no two of 143 stories in a row share more than one of the three (storysame.near)
def _cut_to(n, *k):
    """A plain sentence of n words, another one for each k."""
    w = f"{_pick(WHO, 'w', *k)} {_pick(DOES, 'd', *k)} {_pick(AND, 'a', *k)} and {_pick(WHO, 'w2', *k).lower()} {_pick(DOES, 'd2', *k)} {_pick(AND, 'a2', *k)}".split(); return " ".join(w[:max(1, n)]).rstrip(",") + "."

def _story():
    """The next new story: one of the pipeline's own first list, inside today's size and price, again as another one - another person, another power, other words, the same shots (the five old ones it retold until 24 Dec 2026 were past the ceiling of a film). One that was refused, or lies on the shelf, is not handed in again (24 Dec 2026: the same story eight times in 13 days)."""
    from whatifs import storyshort as ST
    n = len(ST.store().rows(ST.TAB)) + sum(str(r.get("status")).startswith("HELD") for r in ST.store().rows("Specials")); mine = json.loads(ST._file("first.json"))["stories"]; st = json.loads(ST._file("first/" + mine[n % len(mine)])); st.pop("id", None); st["other_title"] = ""
    who, verb = WHOSE[n % len(WHOSE)], VERB[n % len(VERB)]; can = f"{verb} {THING[n % len(THING)]}"; verb = verb.lower(); st.update(title=f"What If Your {who} Could {can}?", power=f"the {who.lower()} can {can.lower()}, n{n}", well=ST.WELLS[n % len(ST.WELLS)], topic_words=[who.lower(), verb], own_question=f"What would your {who.lower()} do first?")
    first = f"Your {who.lower()} can {can.lower()} now."; said = 0
    for k, b in enumerate(st["beats"]):
        for i, l in enumerate(b["lines"]): l["say"] = first if not said else _cut_to(len(l["say"].split()), n, k, i); said += 1
    pic = st["beats"][0]["shots"][0]["start"]; st["openings"] = [{"say": s.format(who.lower(), can.lower()), "screen": "", "picture": f"{pic} {x}"} for s, x in (("Your {} can {} now.", "Morning light."), ("Since today your {} can {}.", "A cat looks on."), ("Can your {} really {}?", "The door stands open."), ("Never tell your {}: he can {}.", "It rains outside."), ("Look at your {}. He can {}.", "A bus goes past."))]
    return json.dumps(st)

def _story_judge(p):
    """Every third story comes back from its judge with a note: the rewrite is lived too."""
    from whatifs import fakes as FK
    d = json.loads(FK.fake_reply("story_judge", p)); t = (re.search(r"TITLE: (.*)|What If [^\n]*", p) or [""])[0]
    if h01("story_judge", t) < 1 / 3.0: d.update(leave=[{"beat": 3, "why": "we have understood it already"}], one_change="get to the moment sooner")
    return json.dumps(d)

LOOKED = {}
MISSED = {}      # {a story's id: how many of its Shorts' first pictures no stranger understands, either opening}: of this life alone (livesim_film.install)
def _name(ep):
    """The story a film tells, never the film's id: the id holds the minute its job started, and a fault picked by it moved with every change of a second (28 Dec 2026: the same life held a different film in every head)."""
    from whatifs import storyshort as ST
    return next((str(x.get("id")) for x in reversed(ST.rows()) if str(x.get("short_id")) == str(ep) and x.get("id")), "")


def vision(prompt, ep=""):
    """The look at one picture or clip of a story: how often it finds a fault is said below; every other question has fakes.py's own answer."""
    p = str(prompt)
    if "What can this person do that nobody can" in p:          # frame zero: understood by its topic, unless this life says otherwise
        from whatifs import storyshort as ST
        r = next((x for x in reversed(ST.rows()) if str(x.get("short_id")) == str(ep)), {}); n = len([x for x in ST.rows() if x.get("id") == r.get("id")])
        return json.dumps({"can": "" if n <= MISSED.get(str(r.get("id")), 0) else f"it is about {', '.join(json.loads(r.get('json') or '{}').get('topic_words') or ['nobody knows'])}", "odd": ""})
    if "What is this film about?" in p:                         # the stranger's four stills: one in five names something else
        from whatifs import storyshort as ST
        r = next((x for x in reversed(ST.rows()) if str(x.get("short_id")) == str(ep)), {}); return json.dumps({"about": "people in a town" if h01("frames", ep) < 0.2 else f"it is about {', '.join(json.loads(r.get('json') or '{}').get('topic_words') or ['nobody knows'])}"})
    if "Is it really broken" in p:                              # the second look: five of the seven "faults" of the first real film were none (SHOES, 24 Dec 2026)
        n = LOOKED["sure", p[-900:]] = LOOKED.get(("sure", p[-900:]), 0) + 1; no = h01("story_sure", p[-900:], n) < 5 / 7; return json.dumps({"broken": not no, "seen": not no, "wanted": no, "why": "it is his own foot" if no else "a third leg"})
    if "You look for faults in one " not in p: return None
    # HOW OFTEN: the first real film of the story road (SHOES, 24 Dec 2026, run 51550793957) had a fault in 5 of its 8 pictures and in 7 of its 7 clips at the first try, a grave one that stayed in 2 clips. One film, no average; before it this said one in four
    k = (_name(ep), "clip" if "You look for faults in one clip" in p else "picture", (re.search(r'The scene: "(.*)"', p) or ["", ""])[1]); n = LOOKED[k] = LOOKED.get(k, 0) + 1; x = h01("story_look", *k, n)
    return json.dumps({"count": "counted", "faults": [{"kind": "leg", "what": "an extra leg comes out of the bin", "moment": 5}] if x < 0.4 else [{"kind": "sign", "what": "the sign is not there", "moment": 5}] if x < 0.5 and "THE SIGN of this film" in p else [{"kind": "scene", "what": "the cup is missing"}] if x < (0.9 if k[1] == "clip" else 0.6) else [], "appeal": 7, "draw": "the hand rests flat on the table" if x < 0.5 else ""})

"""THE KIND OF A STORY (30 Dec 2026): who it is for and how it is told is decided first, by its kind; its reader, scenes, cover and narrator follow it. See docs/CURRENT/SYSTEM.md."""
# The owner, 30 Dec: each type of film has its own best telling and voice, and the telling comes first, "as that will decide the type of scenes". The teller names the kind with the story (no call more); the kind's own
# lines (crafts/KINDS.md) then go to everybody who works on that film. A film without a kind is made as before.
from __future__ import annotations
import json, os, re
from whatifs.core import S

# ------------------------------------------------------------------ THE ONE LOOK (2 January 2027): how everybody is drawn, in every kind of film, on every page, cover and check. Whoever needs it reads it here (flowplan, loudcover, paintbuy, paintplan, lookfirst, newpainter).
# The words are those of a page that was painted right at the first try: grown-up people with a jaw, a nose and small eyes, a muted painted world. Round heads with dots for eyes, a coloured rim light and colours at full strength were childish.
EYES = "eyes of natural size with visible whites"
DRAWN = "bold confident black outline, thinner lines inside, angular clear jaws, real shoulders, seven heads tall, flat muted colours with one hard-edged shadow shape"
WORLD = "The place behind is painted richer and darker than the people, in the muted colours of its place, with deep shadows and one warm accent light; one strong colour belongs to the hero"
# 2 January 2027, the owner on a large painted face: "ultra realistic". A large face is drawn by the same few lines as a whole body: PERSON is the one text of it, on the people's pages, the scenes, the large faces and the pages of whoever acts.
# The words are those of the picture test of that morning: an inked graphic novel holds men of 18 to 34; a soft painted face is uncanny, and a dot-eyed one is a children's film.
PERSON = ("Inked graphic novel for grown-ups: bold confident black outline, thinner lines inside, angular clear jaws, real shoulders, seven heads tall. " + EYES[0].upper() + EYES[1:] + ", strong brows; brows and mouth carry the feeling and read on a phone. Flat muted colours with one hard-edged shadow shape; folds of clothes drawn in ink. "
          "Never a photographic face: no skin texture, no pores, no single hairs, no soft skin light. Every face, near or far, is drawn in this same hand.")
LOOK = (f"{PERSON} The same eyes for everybody, women too, never big, round or anime; real hands with five fingers. Nobody is round-headed, big-headed, cute or childlike; only the very young have the proportions of their age; whoever is no human keeps its own shape. "
        f"{WORLD}. A real place with depth; every face can be read, at night too.")
LOOK_LOVE = LOOK.replace(EYES[1:], EYES[1:] + " under heavy lids for the two who love")      # no word of has_child stands in it: a sheet carries it, and would count as one with a child (then nobody on it is ordered attractive)

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "crafts", "KINDS.md")
MARKS = {"WISH": "confident, dry, mischievous", "DANGER": "confident, steady, urgent", "LOVE": "confident, light, gently amused", "MYSTERY": "confident, curious, intrigued", "NATURE": "confident, dry, full of wonder", "ESCAPE": "confident, quick, conspiratorial", "DETECTIVE": "confident, sharp, knowing",
         "TIME": "confident, intimate, urgent", "MIND": "confident, smooth, knowing", "THRONE": "confident, grave, sharp", "RISE": "confident, cheeky, friendly", "UNCANNY": "confident, calm, precise"}      # the narrator of each kind; POWER keeps breath.SWAGGER
COLOURS = {"POWER": ("quietly cocky", "unhurried"), "WISH": ("mischievous", "caught out"), "DANGER": ("matter-of-fact", "tense"), "LOVE": ("gently amused", "honest"), "MYSTERY": ("curious", "uneasy"), "NATURE": ("full of wonder", "unsettled"),
           "ESCAPE": ("conspiratorial", "watchful"), "DETECTIVE": ("knowing", "uncertain"), "TIME": ("hopeful", "regretful"), "MIND": ("smooth", "doubtful"), "THRONE": ("sharp", "grave"), "RISE": ("cheeky", "proud"), "UNCANNY": ("calm", "uneasy"), "": ("bright", "serious")}      # the two feelings of each kind: the colour of its light passages, and of its turns (breath.head)
ASK = '"kind": "one of %s, chosen before you begin to tell", '      # inside the telling's one JSON, ahead of the story

def on(): return S("TELL_KINDS_ON", bool)

def _text():
    try:
        with open(FILE, encoding="utf-8") as f: return f.read().strip()
    except OSError: return ""

def blocks():
    """{kind: its own lines}."""
    parts = re.split(r"^## +([A-Z]+)\s*$", _text(), flags=re.M); return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}

HOOKS = os.path.join(os.path.dirname(FILE), "HOOKS.md")

HOLDS = ("secret", "feelings", "contrast", "picture", "peak")      # the five answers of HOOKS.md: one weak = the idea is weak

def deepen(idea):
    """What the judge of the ideas found still weak in this one, word for word, for whoever tells it; "" = nothing."""
    rows = [x for x in idea.get("deepen") or [] if isinstance(x, (list, tuple)) and len(x) == 2] if one() else []
    return "STILL WEAK IN THIS IDEA, MAKE IT STRONG FIRST: " + "; ".join(f"{q} ({why})" for q, why in rows[:3]) + "." if rows else ""

def hook(*ds):
    """WHAT HOLDS HIM (30 Dec 2026, his 1702): the head of HOOKS.md and the block of the film's own kind, never the others'; no kind, or one without a block = OTHER. ds = one film, or the ideas a judge compares. "" on every other road."""
    if not one(): return ""
    try:
        with open(HOOKS, encoding="utf-8") as f: parts = re.split(r"^## +([A-Z]+)\s*$", f.read().strip(), flags=re.M)
    except OSError: return ""
    have = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}; mine = []
    kinds = [of(d) for d in ds or ({},)]; have.update({k: _own_said(k) for k in kinds if k in _OWN})
    for kind in kinds:
        k = kind if kind in have else "OTHER"
        if k not in mine: mine.append(k)
    return parts[0].strip() + "".join(f"\n{k}: {have[k]}" for k in mine if k in have)

HARD = {"THRONE": "Nobody looks like a living politician; no flag, party sign or uniform of today.", "UNCANNY": "No blood, no wound, no torture."}      # these stand in the kind's lines too; whoever paints reads them alone

def guide(d=None):
    """What the teller of a story reads of the kinds: all of them while it has none, else what they share and its own (told_lines). Each kind's sound goes to those who make it (note)."""
    if not on(): return ""
    return _text().split("\n## ")[0].strip() + "\n" + told_lines(d) if of(d) else re.sub(r" SOUND: [^\n]*", "", _text())

TOLD = (("TOLD BY", "TOLD BY"), ("FEELS", "THE VIEWER FEELS, in turn"), ("TRUE TO THE REAL THING", "TRUE TO THE REAL THING"), ("SCENES", "SCENES"))      # what a writer of words needs of his kind; whom it is for stands in WHO LISTENS, light and sound go to those who make them

def _said(d, words): return "\n".join(f"{b}: {said}" for a, b in TOLD if a in words and (said := line(d, a)))

def told_lines(d):
    """31 Dec 2026 (his 1671, 1675, 1702): how a film of this kind is told, for the one who writes every spoken word; "" without a kind."""
    return f"HOW A FILM OF THIS KIND, {of(d)}, IS TOLD. Where it is more exact than what every film is told, it goes first.\n" + _said(d, [a for a, _b in TOLD]) if of(d) else ""

def asked(d=None):
    """The telling's own field: the thirteen, and the idea's own name where it brought one."""
    mine = [k] if (k := of(d)) and k not in blocks() else []
    return ASK % ", ".join([*blocks(), *mine]) if on() and blocks() else ""

# ------------------------------------------------------------------ a kind of its own, where none of the thirteen fits (31 Dec 2026): its one-word name and its short block come with the idea
NEW_KIND = "comickind"      # its row of tab Stories: a later job, and a paper that holds the name alone, find the block there
FIELDS = (("secret", "SECRET"), ("feelings", "TWO FEELINGS"), ("contrast", "CONTRAST"), ("picture", "ONE PICTURE"), ("peak", "PEAK"), ("turn", "THE TURN"), ("hold", "HOLD"))
FIELD_MOST = 80      # the letters of one line of the block: no order grows by more than it must
_OWN, _SOUGHT = {}, set()
OWN_ASK = (' Only where none of them fits, a new one-word name of your own, and with it "kind_block": {'      # the idea step's offer of such a kind
           + ", ".join('"' + k + '"' for k, _label in FIELDS) + "}, one short line each.")

def _word(v): return re.sub(r"[^A-Z]", "", str(v or "").upper())

def own_block(d):
    """{field: line} of the kind an idea brings itself; {} unless its name is none of the thirteen and all seven lines are there."""
    b = d.get("kind_block") if isinstance(d, dict) else None
    n = _word(d.get("tell_kind")) if isinstance(b, dict) else ""
    if not 3 <= len(n) <= 16 or n in blocks() or n in ("OTHER", "NONE", "FREE"): return {}
    got = {k: " ".join(str(b.get(k) or "").split())[:FIELD_MOST].rstrip(" .") for k, _label in FIELDS}
    return got if all(got.values()) else {}

def _own(n):
    """The block of a kind of its own, as learnt here or read from its row (once a job); {} = no such kind."""
    if n and n not in _OWN and n not in _SOUGHT and n not in blocks():
        _SOUGHT.add(n)
        try:
            from whatifs import storyshort as ST
            for r in ST.rows(NEW_KIND):
                if str(r.get("id") or "") == n and (got := own_block({"tell_kind": n, "kind_block": json.loads(r.get("json") or "{}")})): _OWN[n] = got
        except Exception: pass      # no store, or a row nobody can read: the film has no kind, as before
    return _OWN.get(n, {})

def learn(d):
    if got := own_block(d): _OWN[_word(d.get("tell_kind"))] = got

def keep(d, now=None):
    """A filed idea's own kind on its row."""
    if not (got := own_block(d)): return
    learn(d)
    from whatifs import setplan as SPL
    SPL._row(NEW_KIND, _word(d.get("tell_kind")), now, json=json.dumps(got))

def _own_said(k): return " ".join(f"{label}: {_OWN[k][key]}." for key, label in FIELDS)

def name(word):
    """The kind a word names: one of the thirteen, or one an idea brought with its block; "" = none."""
    said = _word(word); return said if said in blocks() or _own(said) else ""

def of(d):
    """The kind of a film: d is its idea, its spine or its paper. "" = none was named, or the cell is off."""
    if not (on() and isinstance(d, dict)): return ""
    learn(d); return name(d.get("tell_kind"))

def takes_power_law(d):
    """The law of a power film (a calm hero, foe after foe, never an everyday use) is a POWER film's, or one's with no kind: it forbids what the other kinds ask for."""
    return of(d) in ("", "POWER")

def forceful(d):
    """K19: does this film's greatest deed take the great piece and the heavy blow? A power or danger film, or one with no kind: a love story's climax is no boss battle."""
    return of(d) in ("", "POWER", "DANGER")

# 31 Dec 2026: what a kind demands before all else stands LAST in the teller's order, where it is obeyed (in the kind's lines it was read and passed by)
FIRST = {"NATURE": "BEFORE ALL ELSE: by second 20 one wild thing with its own will is near enough to touch, or his own body is turning wild. It is stronger than every human there. Wonder first, then fear."}

def first(d): return FIRST.get(of(d), "")

def note(d):
    """What everybody who works on this film is told of its kind; "" without one."""
    k = of(d)
    if not k: return ""
    lines = blocks().get(k) or f"{ANY}\n{_own_said(k)}"      # a kind of its own has no viewer of its own: the channel's
    if own := viewer(d).removeprefix("THE VIEWER YOU ARE. "): lines = lines.replace(own, f"{own} {MOST_OFTEN}", 1)
    from whatifs import storymix as MX
    return f"THIS FILM'S KIND: {k}. Everything serves its one viewer.\n{lines}" + (f"\n{mx}" if (mx := MX.note(d)) else "")

def viewer(d):
    """Who reads or judges this film: its own viewer; "" without a kind."""
    k = of(d); m = re.match(r"FOR: (.+?\. LEAVES .+?\.)", blocks().get(k, ""), re.S); return "THE VIEWER YOU ARE. " + m.group(1) if m else ""

# The owner, 30 Dec 2026: every department works for a viewer who has an age. YouTube's adult ad audience in October 2026: 25 to 34 is its largest group (20.9 %), men of that age the largest single one; 18 to 24 is 14.1 %.
ANY = "FOR: a grown-up of 18 to 34, most of all a man of 25 to 34, home from work, thumb on the screen, sound sometimes off, who has seen a hundred such films and wants to be the one it all depends on. LEAVES when it is small and ordinary, when nothing is at stake, when the hero begs or explains twice, and at once when it looks or sounds made for children."      # the channel's one viewer, until the story has its kind
MOST_OFTEN = "Most often he is a man of 25 to 34, home from work, thumb on the screen, sound sometimes off."      # 1 Jan 2027: behind each kind's own viewer
GROWN_UP = {      # the one line each craft needs so that it works for him
    "idea": "At stake is what grown lives turn on: love, betrayal, money, work, standing, time, death; never a children's adventure.",
    "story": "Told dry, clever and quick: it says less than it knows, never explains the joke, never teaches, no baby talk.",
    "narrator": "The teller is a grown friend, dry and sure of himself, never a children's presenter.",
    "pictures": "For viewers of 18 to 34: grown bodies with shoulders and long limbs, strong memorable faces, one clear light. Never giant heads on stubby bodies, never big baby eyes, never cute.",
    "movement": "Bodies have weight: restraint, then release; never hopping or wobbling.",
    "sound": "Deep, modern, dry; never toy bells, slide whistles or boings.",
    "title": "It speaks to what somebody of that age secretly wants.",
    "judge": "Would somebody of 25 think this is made for children? Name the place: a yes is a fault and goes back."}
HE_IS_IN_IT = {      # 30 Dec 2026 (his 1697, 1698), from 140 rated films: what won is a wish or a fear of the viewer's OWN, understood in half a second. One line at four places: the idea and its judge, the story, the first seconds and the thumbnail, the one viewer of the finished film
    "he_idea": "Has a man of 25 already imagined, wished or feared exactly this about HIMSELF? Its \"wish\" says it in his own words. Another person's story, a family quarrel he only watches, or only clever: throw it away. A brother, a father or a friend HE can lose is his own wish. Heroes are grown-ups; no school. A power is in YOU, never in a thing.",
    "he_judge": "own = the secret wish or fear of a man of 25 about HIMSELF that this idea is, in one sentence of his own words; \"no\" when it is another person's story, a family quarrel he only watches, only clever, or a copy of a film that exists; \"no: \" and why.",
    "he_story": "Hero (\"you\" or \"I\"): grown and young, with ONE want everybody knows. From the first sentence to the last nobody under 18 is in danger or in love; where years pass, they begin at eighteen or later. The first five seconds are the most charged moment, already happening to him. It is played, not reported.",
    "he_picture": "The first seconds: he is IN the picture, calm, wanted or hunted; one impossible thing, one secret only the viewer sees.",
    "he_viewer": "Did you ever see yourself in it? From which second? Where did it become somebody else's story?"}
LINES = {**GROWN_UP, **HE_IS_IN_IT}
STEPS = {      # every step of the painted road that asks a model by name (comicwrite's and comicidea's purses) and the crafts it works for; a step that is not here is a step without its viewer, and a test turns red
    "kit_paper": ("pictures", "movement", "he_picture"), "kit_paper_mend": ("pictures", "movement"),      # the 3D kit's director (2 Jan 2027): without a line here it was sent the story writer's words
    "wish": (), "ideas": ("idea", "he_idea"), "judge": ("judge",), "titles": ("title",), "more_titles": ("title",), "promise": ("idea",), "promise_pick": ("judge",), "telling": ("story", "he_story", "narrator"), "telling_kind": (), "telling_reader": ("judge",), "telling_mend": ("story",), "openings": ("story", "he_story", "narrator"), "openings_pick": ("judge",),
    "spine": ("idea", "he_story"), "guess": (), "strangers": ("judge",), "choose": ("judge",), "mend": ("story",), "words": ("pictures",), "look": ("pictures",), "weak": ("story",), "readers": ("judge",), "bored": ("story",), "thumb_check": ("judge",), "laws": ("story",),
    "retell_a": (), "retell_b": (), "retell_c": (), "retell_judge": (), "retell_judge2": (), "retell_mend": ("story",), "retell_mend2": ("story",), "shots": ("pictures", "movement"), "reshoot": ("pictures", "movement"), "moments": ("pictures", "movement"),
    "master_acting": ("movement",), "master_light": ("pictures",), "master_sound": ("sound",), "paint_sheets": ("pictures",), "paint_shots": ("pictures", "movement", "he_picture"), "hookwords": ("title",), "piecemarks": ("story",), "rooms": ("pictures",), "chapters": ("title",), "hour": ("story", "title"), "topics": (), "ourkinds": (), "worldcard": ("idea",), "own_story": ("story", "he_story", "narrator"), "own_pick": ("judge",), "own_direct": ("movement", "pictures"), "own_look": ("judge",)}
_NAMED = re.compile(r"THE ONE VIEWER\. |THE VIEWER YOU ARE\. |THIS FILM'S KIND: ")      # his sentence stands there already

def one(d=None, power=False, be=False):
    """30 Dec 2026, ONE VIEWER: the shared sentence at the head of every order and every look of a painted, told film: its kind's own viewer, else the channel's (ANY). be = the one asked IS that viewer. "" on every other road."""
    from whatifs import comicwrite as CW
    own = viewer(d) or (viewer({"tell_kind": "POWER"}) if power else ""); said = (f"{own} {MOST_OFTEN}" if own else ANY) if on() and (of(d) or CW.painted_told()) else ""
    said = said.removeprefix("THE VIEWER YOU ARE. "); return ("THE VIEWER YOU ARE. " if be else "THE ONE VIEWER. ") + said if said else ""

def at_head(system, d=None, power=False, be=False, was="", craft=""):
    """An order with that sentence at its head, in place of `was`, the viewer it named before; craft = the line of GROWN_UP this order needs (a judge has his own)."""
    who = one(d, power, be); more = GROWN_UP.get(craft or ("judge" if be else ""), "")
    return system if not who else f"{who}{' ' + more if more else ''}\n{system.replace(was, '', 1).lstrip() if was else system}"

def eyes(system, prompt="", d=None):
    """A look's order: the one who looks IS that viewer and says what would be made for children. Not twice where the question names him already."""
    return system if _NAMED.search(f"{system} {prompt}") else at_head(system, d, be=True)

def grown(craft):
    """The craft's line alone, for an order to a machine that paints or moves (it needs no sentence about a viewer); "" on every other road."""
    return ("" if "18 to 34" in GROWN_UP[craft] else "For viewers of 18 to 34. ") + GROWN_UP[craft] if one() else ""

def for_step(system, step, film=None, prompt=""):
    """THE ONE DOOR of the asks that go by a step's name: the viewer's sentence (his kind's where the film is known) and the lines of the step's crafts, behind the direction, each once."""
    from whatifs import direction as DIR
    kind = of(film) if film else ""; system = DIR.for_kind(system, kind) if kind else system
    s = str(system or ""); crafts = STEPS.get(step, ("story",)); who = one(film, be="judge" in crafts)
    if not who: return system
    add = ([] if _NAMED.search(s) or _NAMED.search(str(prompt or "")) else [who]) + [LINES[c] for c in crafts if LINES[c] not in s]
    if not add: return system
    d = next((x for x in (DIR.text(), DIR._tasked(DIR.text())) if x and s.startswith(x)), ""); head, rest = (d + "\n\n", s[len(d):].lstrip("\n")) if d else ("", s)
    return head + " ".join(add) + "\n\n" + rest

TOYS = ("toy_squeak", "squeak_up", "balloon_squeak", "plop", "fanfare")
def toys(names):
    """Our sound names without the ones that sound made for children."""
    return tuple(n for n in names if n not in TOYS) if one() else tuple(names)

def asker(d):
    """What comiccheck.stranger is told of a film that has a kind: {"who": its viewer}; {} = he is the channel's viewer."""
    return {"who": one(d, be=True) + "\n" + hook(d) + "\n"} if of(d) else {}

def own_plot(d):
    """The film's kind where its plot is not a power's: neither POWER nor WISH, else ""."""
    k = of(d); return "" if k in ("POWER", "WISH") else k

def plot_lines(d, scenes=True):
    """What the plot writer of a film is told of its kind: who tells it, what is felt, what must be true, its scenes and what holds him (scenes False = for its mend, which builds none anew)."""
    k = of(d)
    if not k: return ""
    hold = hook(d).partition(f"\n{k}: ")[2].partition("HOLD: ")[2]      # not headed "THIS FILM'S KIND: ": that mark says the viewer is named already
    return f"FOR THIS KIND, {k}{' (where a law above says otherwise, this holds)' if k == 'WISH' else ''}:\n" + _said(d, [a for a, _b in TOLD if scenes or a in ("FEELS", "TRUE TO THE REAL THING")]) + (f"\nHOLD: {hold}" if hold else "")

def line(d, word):
    """One line of the film's kind (FEELS, SCENES, LIGHT, SOUND ...); "" without a kind."""
    if (k := of(d)) in _OWN: return _OWN[k].get({"FEELS": "feelings", "PICTURE": "picture"}.get(word, ""), "")
    m = re.search(rf"\b{word}:? (.+?)(?=\s+(?:FEELS |TRUE TO THE|PEOPLE:|SCENES:|LIGHT:|SOUND:)|\Z)", blocks().get(of(d), ""), re.S); return m.group(1).strip() if m else ""

def craft(d, word):
    """What one craft's own question gets of the kind, as keywords: {} without one."""
    from whatifs import storymix as MX
    said = line(d, word); return {"kind": f" This is a film of the kind {of(d)}; its {word}: {said}" + (f" And {mx}." if (mx := MX.feeling(d)) else "")} if said else {}

MOOD = {"POWER": "EPIC", "WISH": "PLAYFUL", "DANGER": "EPIC", "LOVE": "TENDER", "MYSTERY": "MYSTERY", "NATURE": "EPIC", "ESCAPE": "MYSTERY", "DETECTIVE": "MYSTERY", "TIME": "MYSTERY", "MIND": "MYSTERY", "THRONE": "EPIC", "RISE": "PLAYFUL", "UNCANNY": "MYSTERY"}      # the music a kind leans to where a part's own faces and deeds leave it nearly open (score.py)

# the clip order's two words for a kind that is no action film (crafts/KINDS.md, HOOKS.md): (what it is a scene of, how its bodies move); every other kind, and none, keeps "big animated action, fast, with weight and force"
MOVES = {"LOVE": ("an animated romance film", "slowly and closely"), "MYSTERY": ("an animated mystery film", "warily, then in one start"), "UNCANNY": ("an animated suspense film", "slowly, too calmly"),
         "TIME": ("an animated time-travel film", "urgently, against the clock"), "DETECTIVE": ("an animated detective film", "with sharp, exact moves"), "MIND": ("an animated mind-game film", "with small, exact moves"),
         "THRONE": ("an animated court drama", "with measured command"), "WISH": ("an animated comedy film", "quickly, with comic timing"), "NATURE": ("an animated wonder film", "in one living flow")}

def choose():
    """The idea step's own word for it: any kind, none forced."""
    return f'"tell_kind": the kind of story, freely chosen: {", ".join({"ESCAPE": "ESCAPE (a plan against walls and guards)", "DETECTIVE": "DETECTIVE (a deed to be solved)"}.get(k, k) for k in blocks())}.{OWN_ASK}\n'

# ------------------------------------------------------------------ love is between grown-ups, seen at first glance: ordered, looked at, and refused without a way round it (30 Dec 2026, his 1687)
GROWN = ("THE TWO WHO LOVE ARE GROWN-UPS AT FIRST GLANCE and both our own type of figure: the man has hair, a beard, thick brows and broad shoulders; the woman has long hair, heavy lids, lashes and dark lips; her head is as big as his. "
         "Neither is small, neither has a round bald head without a beard, neither has big baby eyes.")
# 30 Dec 2026 (his 1699), the same words in the order for the people, for the scenes and for the thumbnail; never where a child is in the picture. No lid, lash or lip in it: those are LOVERS', for a film of love alone (K30 L)
PEOPLE = ("OUR PEOPLE ARE ATTRACTIVE GROWN-UPS, film stars in our clean grown-up drawing: strong, memorable faces, grown shoulders, clothes that fit and suit the world of the story; "
          "glamour through faces, eyes, hands and clothes, fully dressed, no cleavage, never a sexual pose. A king, a guard or an old man stays himself, with a strong, memorable face, never a plain one.")
LOVERS = "Of the two who love, she has full lips, smoky half-closed eyes, long lashes; he a strong jaw or stubble."
PLAIN_FAULT = "a plain face that nobody of 25 would want to be or to be looked at by: a strong, memorable, attractive grown-up face"

def has_child(*said):
    """Is a child among them? said = words, or the people of a sheet. Then nothing about attraction is ordered and nothing about it is asked."""
    from whatifs import flowplan as FP
    return any(bool(x.get("child")) or has_child(*(x.get(k) for k in ("name", "called", "look", "looks"))) if isinstance(x, dict) else has_child(*x) if isinstance(x, (list, tuple)) else bool(FP.CHILD.search(str(x or ""))) for x in said)

def _of_sheet(sheet): return [sheet.get("of"), sheet.get("look"), sheet.get("beings"), sheet.get("people"), list((sheet.get("looks") or {}).items()) if isinstance(sheet.get("looks"), dict) else ""] + [f.get("text") for f in sheet.get("fields") or [] if isinstance(f, dict)]

def people(sheet):
    """The line for whoever is painted on this sheet, the lovers' words with it on a love film's sheet; "" beside a child and on every other road."""
    return (f"{PEOPLE} {LOVERS}" if isinstance(sheet.get("grown"), list) else PEOPLE) if one() and not has_child(*_of_sheet(sheet)) else ""

def wanted(sheet, each=True):
    """What the eye is asked of the people of a film; "" beside a child."""
    return ' Also answer "wanted": ' + ("one true or false for each picture, in order" if each else "true or false") + ": would a man of 25 want to be him, or to be looked at by her (a king, a guard, an old man, a creature or a thing: true when it is strong and memorable)?" if people(sheet) else ""

KIDS_FAULT = "it looks made for children: grown bodies, dry and knowing looks, quiet colours and one clear light"
CHILD_FAULT = "one of the two who love could be taken for a child: both are grown-ups at first glance"
NOT_LOOKED = "nobody has looked yet whether the two who love are grown-ups (the money stop or the eye said no): it is looked at again"

def love(d): return of(d) == "LOVE"

def eye(names=(), each=True):
    """What an eye is asked beside its own question, over the pictures of a love story."""
    who = f"{', '.join(names)}, or anybody shown as one of a couple," if names else "anybody shown as one of a couple"
    return (' This is a love story and lovers are grown-ups. Also answer "child": ' + ("one true or false for each picture, in order" if each else "true or false") +
            f": true when {who} could be taken for a child or a teenager at first glance (small beside the other, a round bald head without a beard, a child's face or build).")

def on_sheets(sheets, paper):
    """Every painter's sheet of a film of a kind carries the kind's light, and of a love story whom the eye must see as grown-ups. A film without a kind: as it was."""
    from whatifs import flowplan as FP
    from whatifs import storymix as MX
    light = line(paper, "LIGHT"); mx = MX.feeling(paper); light = f"{light.rstrip(' .')}. And {mx}." if light and mx else light
    for s in sheets or []:
        if not isinstance(s, dict) or not of(paper): continue
        if light: s["film_light"] = " ".join(x for x in (light, HARD.get(of(paper))) if x)
        if love(paper):
            looks = s.get("looks") if isinstance(s.get("looks"), dict) else {}; by = {str(x.get("name")): x for x in s.get("people") or [] if isinstance(x, dict)}; names = [str(x) for x in s.get("beings") or ([s["of"]] if s.get("kind") in ("figure", "faces", "move") and s.get("of") else [])]
            s["grown"] = [n for n in names if not (by.get(n) or {}).get("child") and not FP.CHILD.search(f"{n} {looks.get(n) or ''}")]
    return sheets

def mark(word):
    """The narrator's mark of a kind; "" = the film's usual one."""
    return MARKS.get(name(word), "") if on() and isinstance(word, str) else ""

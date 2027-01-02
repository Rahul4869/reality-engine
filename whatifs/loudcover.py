"""THE LOUD COVER (27 Dec 2026): a long film's two covers are loud pictures bought once each from the story writer's ideas, measured and looked at together, the two that pass and differ most kept. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, io, itertools, json, os, re, shutil
from whatifs.core import S, log, scrub
from whatifs import direction as DIR, samplekinds as SK, tellkind as TK
from whatifs.setfilm import Waits as SPL_WAITS

WIDE_KIND = "pic_google_wide"      # the sellers' wide kind for a long film (samplekinds.KINDS; clickrules.PAINTED_KINDS["16:9"])
SIZE = (1280, 720)
REF_BRIGHTNESS_MIN, REF_BRIGHTNESS_MAX, REF_MEAN_SATURATION = 55.0, 190.0, 0.35      # the three reference numbers the measure holds a loud cover to
CALM_GRADIENT_MAX, CONTRAST_LEAST = 30.0, 7.0      # mean neighbour difference in the lower right corner at most: calm there, the stamp's corner
RETRY_MOST = 2                # second tries in all for one film
SOFT = ("busy", "dark", "alike")      # 1 Jan 2027: these alone buy no try and put no picture behind another: they are named in the one that is bought for something else
PETTY = SOFT + ("contrast", "corner", "calm", "reacts", "accent", "lit", "mark", "shape", "brightness", "colour")      # K83: nobody laughs, is lost or leaves for one of these: no second picture is bought for them; code mends what it can (mend_by_code), the rest is a note
BY_CODE = ("shape", "brightness", "colour")      # of these only what code mended may go up: a picture still dark, glaring, grey or of another shape after it gets its one more try and is never a note
NOTED = tuple(c for c in PETTY if c not in BY_CODE) + ("childish", "click", "seen", "fingers")      # with only these a picture may go up (a great one of them after its one more try); whoever is drawn realistic or could be a child is never one of these
BUSY_MOST, DARK_MOST = 21.0, 40.0      # light steps from dot to dot at phone size (lightness 0 to 100, across and down); at most so many of a hundred dots darker than DARK_L
LEARN_FROM, LEARN_LOOK, LEARN_SHOWN = 6, 5, 1000      # our last covers told to the writer of the ideas and to the look; a click rate says something only from so many showings
IDEAS_INR = 14.0              # the one ideas call: about 5,000 words in, 2,500 out
FIRST = 3                     # ideas bought and looked at together before another is paid for
# 30 Dec 2026, from 70 hits and 70 flops of twelve channels and proven by a painted one: the hero is calm while something enormous happens, others feel the opposite towards him, a real place lies behind; a grinning giant before plain blue was childish.
TEMPLATE = ("{OURS} {PEOPLE} Take the people and the painting quality from the attached film picture: {LOOKS}. Create one new image, 16:9 landscape: the thumbnail of our own animated film {TITLE}, which every grown-up of 18 to 34 has to click. "
            "THE SITUATION: {SITUATION}. {BUILD} PLACE: {PLACE}, small and out of focus. "
            "AT MOST THREE THINGS are sharp: the hero, the one who reacts, the one impossible thing. Everything else is one soft mass: no rain streaks, no rows of lit windows, no crowd, no flying drops. "
            "PAINTING: key visual of an expensive animated film for grown-ups: real materials, five fingers on every hand, deep space with foreground, middle and far background, {LIGHT}, "
            "a muted background with one warm accent, never black: even its darkest part shows its colour. NOT clip-art, NOT childish, not ugly, no wide-open grin, no speed lines. {TEXT} Nothing important in the lower right corner.")
# 30 Dec 2026: "cinematic" alone made the painter slide into realistic people as soon as the attached ones were not in the new picture
OURS = (f"The attached picture shows how OUR DRAWN PEOPLE look: {TK.DRAWN}, a neck, shoulders, long limbs, a clear jaw, a nose of one short ink line, thick brows; {TK.EYES}, the same for everybody. "
        "Draw everybody in exactly this way. NOBODY realistic, nobody round-headed, never a giant head on a stubby body, never big eyes, never cute. Gods, giants, animals may be rich in detail. "
        "Brow and eye of each are read at thumb size, brows at different heights; the hero's one garment is ONE clear, lit colour, brighter than the background.")      # the one look (tellkind.LOOK); what is still read at 168 pixels; for covers only
OURS_LOVE = OURS.replace(TK.EYES, TK.EYES + " under heavy lids for the two who love")
OURS_KIT = ("The attached picture is one frame of OUR 3D FILM: draw these very people as they are there (same faces, bodies, clothes, colours), as grown-up drawn 3D with ink lines and hatching, "
            "strong light and shade, never flat, never a photograph, never rounded or cute. Brow and eye of each are read at thumb size; the hero's one garment is ONE clear, lit colour, brighter than the background.")      # a 3D film whose own frames gave no cover
TWO = "TWO FEELINGS AGAINST EACH OTHER IN ONE PERSON, both at their highest: the face says one thing, the hand or the body another."      # the strongest means of our best love picture; for every kind
BUILD = "LEFT, big, from the waist up, cut by the edge: {HERO}. RIGHT, enormous, with one calm empty stretch of sky behind the words: {OTHERS}. Opposite feelings, seen in half a second. {TWO}"
STRETCH = "with one calm empty stretch"
# only a power film (and one without a kind) is built by BUILD; every other kind has its own picture and its own rule c, from KINDS.md and HOOKS.md (K30)
BUILDS = {"WISH": "BIG, from the chest up, almost bored, one brow up, one corner of the mouth up: {HERO}. AROUND him, in an everyday place: {OTHERS}, the second in which the rule goes too far. {TWO}",
          "DANGER": "BIG, from the waist up, cut by the edge, hand steady: {HERO}. BEHIND him: {OTHERS}, which WE see and he does not: the last safe second. {TWO}",
          "NATURE": "BIG, from the chest up: {HERO}, his hand on it or changed by it. BEYOND him, immense: {OTHERS}. {TWO}",
          "ESCAPE": "BIG, from the chest up, meek outside: {HERO}. CLOSE BEHIND him: {OTHERS}, looking straight at him and missing what WE see. {TWO}",
          "DETECTIVE": "BIG, from the chest up: {HERO}. BESIDE him, with an innocent face: {OTHERS}. One thing in the light does not fit; only WE see it. {TWO}",
          "MIND": "BIG, from the chest up, saying one quiet word: {HERO}. BEHIND him: {OTHERS}. {TWO}",
          "THRONE": "BIG, from the chest up, one hand on an order: {HERO}. BEHIND him: {OTHERS}; a window shows who will pay, a clock runs. {TWO}",
          "RISE": "BIG, from the waist up, cut by the edge, arriving: {HERO}. BESIDE him: {OTHERS}. {TWO}",
          "MYSTERY": "BIG, from the chest up: {HERO}. BESIDE him: {OTHERS}. One everyday thing with one impossible detail, sharp, that WE see first. {TWO}",
          "TIME": "BIG, from the chest up: {HERO}. FACING him: {OTHERS}. Only one side knows what comes; one thing tells which time this is. {TWO}",
          "UNCANNY": "BIG, from the chest up, calm: {HERO}. BEHIND him, half in the dark: {OTHERS}, which WE see first, in a safe, ordinary place. {TWO}"}
LOVE = ("Two grown-ups, both of the same size where both faces are seen: {HERO}, big, from the chest up; {OTHERS}. IN THE MIDDLE, between them, one impossible, intimate thing that binds them or parts them, seen in half a second. A secret between two grown-ups, and one of them lets US in on it with a look. {TWO} "
        "Night, one warm thing in a cold dark room, everything else quiet. Closeness by hands and looks, both fully dressed and upright, nobody dying; never hearts, never sweet; a blush only as the sign that betrays a grown-up, never cute. {GROWN}")
ALONE = "ONE of the two, nobody else, big, from the chest up: {HERO}, fully dressed and upright, a calm, knowing look straight at us, a secret about somebody who is not there. Night, one warm thing in a cold dark room. {GROWN}"
OWN_BUILD = "BIG, from the chest up: {HERO}. BESIDE him: {OTHERS}. {TWO}"      # a kind of its own
OWN_LIGHT = "one strong light against the dark"
WHOLE = (("from the waist up, cut by the edge", "whole, head to foot, inside the frame"), ("from the chest up", "whole, head to foot"))      # JOB K21: the other framing, while longcold's other_cover stands (covers like ours were not clicked)
# the loud glow stays on every cover; its COLOUR is the kind's own, one or two hues out of its light (the desk's ruling, 31 Dec 2026)
GLOW = {"WISH": ("molten gold", "warm white"), "DANGER": ("fire orange", "ice blue"), "LOVE": ("ice blue", "violet"), "MYSTERY": ("violet", "green"), "DETECTIVE": ("violet", "green"),
        "ESCAPE": ("searchlight white", "steel blue"), "NATURE": ("sun gold", "water turquoise"), "TIME": ("warm gold", "cold blue"), "MIND": ("warm amber", "one cold blue"),
        "THRONE": ("throne gold", "fire orange"), "RISE": ("glass gold", "bright glass blue"), "UNCANNY": ("lamp amber",)}
OWN_GLOW = ("the colour of its one strong light",)      # a kind of its own
HUES = (("gold", "gold amber yellow"), ("red", "red"), ("orange", "orange"), ("blue", "blue cyan turquoise"), ("violet", "violet magenta purple"), ("green", "green"), ("white", "white"))
# each kind of story has its own light (his 1686); no kind, and POWER, = WISH
KINDS = {"WISH": "the gold of the power itself", "DANGER": "fire orange against ice blue", "LOVE": "ice blue and violet over everything, warm gold only on the one thing that matters", "MYSTERY": "one lamp, violet and green",
         "DETECTIVE": "one lamp with long shadows, violet and green", "ESCAPE": "the white beam of a search light", "NATURE": "the sun, and light on water",
         "TIME": "warm gold for then, cold blue for now", "MIND": "soft warm light with one cold reflection", "THRONE": "gold inside, fire outside", "RISE": "grey rain below, gold and glass above", "UNCANNY": "one small lamp and what it does not reach"}
RULE_C = {"WISH": "c. the cheeky use and its bill side by side in an everyday place: he is calm as if it were nothing, somebody else cannot believe it; never one person alone;\n",
          "DANGER": "c. one small man against something that does not know he exists; the last safe second: we see what he does not; never blood;\n",
          "NATURE": "c. small against the immense, the wild thing under his hand or in his skin: awe and terror;\n",
          "MIND": "c. a quiet word against a whole room: everybody obeys, one pair of eyes does not; never one person alone;\n",
          "THRONE": "c. one hand on an order against a million lives: the crowd cheers, he alone knows the price; never one person alone;\n",
          "RISE": "c. who threw him out now opens the door for him: he could crush them, everybody waits; never one person alone;\n",
          "TIME": "c. he meets the same people, or himself, with one thing changed, and only one side knows what comes; never one person alone;\n",
          "LOVE": "c. two grown-ups, as big as each other, close by hands and looks; one impossible, intimate thing in the middle binds them or parts them; a secret between two grown-ups, and one of them lets US in on it; the world may believe the opposite; nobody dying, never sweet, never sexual;\n",
          "MYSTERY": "c. the hero alone sees the one thing about the others that they do not know he sees; never one person alone, no explosion for its own sake;\n",
          "DETECTIVE": "c. the hero alone sees the one thing about the others that does not fit; never one person alone, no explosion for its own sake;\n",
          "ESCAPE": "c. the hero is CALM while the wall, the light and the guard are right behind him, who feels the opposite; never one person alone, no explosion for its own sake;\n",
          "UNCANNY": "c. WE see what is there beside or behind the hero, half in the dark; he does not see it yet, or he sees it and must not show it; never blood;\n"}
WORDS_MOST, LETTERS_MOST, ASKS_MOST = 3, 12, 4      # of a cover's word: a mouth may say it in a speech bubble
# 30 Dec 2026 (his 1696), from thirty of the strongest hits and one picture of ours in six colours: the word that carries the feeling is found at once only in a colour that stands nowhere else. (what it makes one feel, the colour); a starting point, no mould
COLOURS = (("awe or danger", "white-hot into blood red with a red glow"), ("secret love, life, hope", "molten gold with a gold glow, only where gold is otherwise only on the thing that matters"), ("desire, jealousy", "hot magenta"), ("mystery, the uncanny", "ice white with a cyan glow"),
           ("time running out, a trap", "signal red"), ("money, a win", "acid green"), ("triumph", "yellow, only where nothing else is yellow"))
COLOUR_OF = {"WISH": 0, "DANGER": 4, "LOVE": 1, "MYSTERY": 3, "DETECTIVE": 3, "ESCAPE": 4, "NATURE": 0, "TIME": 4, "MIND": 3, "THRONE": 0, "RISE": 5, "UNCANNY": 3}      # when the idea names none
EXAMPLE = ("AN EXAMPLE OF THE THINKING, NOT A MOULD (never its things, its words or its place again): hero: his calm, knowing look straight at us, one hand flat on a bank vault's door, grey coat, black beard, heavy brows. others: a grown deer looks out of the open vault over his shoulder, snow to its knees: the one impossible, silent thing, in the middle. "
           "sign: EMPTY, sign_on: the cold blue panel over the vault: the world believes the opposite. place: night, a marble hall high over a dry city, one warm thing in it, everything else quiet. said: it's awake. word: awake. colour: molten gold, because the deer's eyes are the only other gold. Not: money, alarms.\n")
IDEAS_SYSTEM = "You invent loud YouTube thumbnails for our own cartoon film. The deed is seen before any word is read. Answer with JSON only."
FEELING = ("FIRST, BEFORE ANY IDEA, ask yourself about THIS film: a stranger flicks past; what does he secretly long for, envy, dread or burn to know that this film touches? "
           "Not the polite answer, the true one. It is another one in every film, so there is no fixed scene for it. Each idea makes him feel it in half a second; say it in \"feeling\". "
           "The pull is in faces, in what is about to happen and in what he must know, NEVER in bare skin, a sexual pose or a body on show; love is between grown-ups only.\n")
IDEAS_SYSTEM = IDEAS_SYSTEM.replace("loud YouTube thumbnails for our own cartoon film. The deed", "the YouTube thumbnails of our own animated film. The situation")
POLITICS_ASK = 'Say also "politics" for each: yes or no, does anybody look like a living politician, or is there a flag, a party sign or a uniform of today?\n'
CHILD_ASK = 'These are covers of a love story, and lovers are grown-ups: say also "child" for each: yes or no, could one of the two, or the one who is alone, be taken for a child or a teenager (small beside the other, a round bald head without a beard, big baby eyes)?\n'
LOOK_SYSTEM = "You compare the thumbnails of an animated film on one contact sheet. Answer with JSON only."
_STOP = frozenset("the and over under with from into above behind around while when then than this that have has are was were will would their there here what who whom into onto upon about after before between through".split())


def kind_of(script):
    """The row of KINDS that a film's cover is built by."""
    from whatifs import tellkind as TK
    k = TK.of((script or {}).get("paper")); return k if k in KINDS else "OWN" if k and k not in TK.blocks() else "WISH"      # OWN = a kind of its own (tellkind)


def on():
    try: return bool(S("LOUD_COVER_ON", bool))
    except Exception: return False


def _words(t):
    from whatifs import clickrules as CK
    return CK._words(t)


def _ascii(t, most=600):
    return " ".join("".join(c if 32 <= ord(c) < 127 else " " for c in str(t or "")).split())[:most]


def _title(p, script):
    script = script or {}
    return _ascii((p or {}).get("title") or script.get("title") or (script.get("paper") or {}).get("title") or (script.get("plan") or {}).get("title") or (p.get("plan") or {}).get("title") or "", 200)


def _people(script):
    paper = (script or {}).get("paper") or {}
    people = [x for x in (paper.get("people") or []) if isinstance(x, dict) and str(x.get("name") or "").strip()]
    if people: return people
    out, seen = [], set()
    for l in (script or {}).get("lines") or []:
        who = str(l.get("who") or "").strip()
        if who and who not in seen: seen.add(who); out.append({"name": who})
    return out or [{"name": "hero"}]


def _look_of(person, changed=False):
    """The paper's words for how somebody looks; changed = no longer in the first outfit: what the paper had him wear is left out."""
    if not isinstance(person, dict): return _ascii(person, 200)
    parts = []
    for k in ("looks", "look", "appearance", "words", "wears", "hair", "clothes"):      # a habit and a want are no looks
        v = None if changed and k in ("wears", "clothes") else person.get(k)
        if isinstance(v, (list, tuple)): v = " ".join(str(x) for x in v)
        v = _ascii(v, 240)
        if v and v not in parts: parts.append(v)
    return ", ".join(parts)


def _hero_person(script):
    return _people(script)[0]


def _cast_said(script):
    """{name: its row of comicfilm.paper_people} of the paper's people, by their own fields (K30 4h); the hero first."""
    from whatifs import comicfilm as CF
    return {q["name"]: q for q in CF.paper_people((script or {}).get("paper"))}


def _for_her(text, script):
    """The layout's words say "he": for a heroine they say "she"."""
    hero = next(iter(_cast_said(script).values()), {})
    if hero.get("sex") != "she": return text
    return re.sub(r"\b(he|him|his|himself)\b", lambda m: {"he": "she", "him": "her", "his": "her", "himself": "herself"}[m.group(1)], text.replace("one small man", "one small woman"))


def _looks(script, changed=False):
    hero = _hero_person(script)
    name = _ascii(hero.get("name"), 120); return _look_of(hero, changed) or ("the hero" if name.casefold() in ("", "hero") else name)


def _same(a, b):
    """Two names of one person: equal, or one stands whole inside the other (Bo, Bo Larsen)."""
    a, b = (f" {_ascii(x, 60).casefold()} " for x in (a, b))
    return a.strip() != "" and b.strip() != "" and (a in b or b in a)


def _worn(script, idea, named):
    """{name in a flowing film: the words for what that person wears} of those the thumbnail shows who no longer wear the first outfit (flowplan.worn). The scene shown is the one of the idea's moment (from_line);
    an idea without such a scene claims nothing: the attached people's picture stands. Shown: the hero; unless he is alone, whoever the idea names, and the second of a love picture's two."""
    from whatifs import flowplan as FP
    painted = (script or {}).get("painted"); flow = painted.get("flow") if isinstance(painted, dict) else None; i = idea.get("from_line")
    if not isinstance(flow, dict) or not isinstance(i, int): return {}
    at = FP.worn_at(flow, i + 1); changed = at.get("worn") or {}
    if not changed: return {}
    everybody = [x["name"] for x in flow.get("people") or []]; first = _hero_person(script).get("name")
    hero = next((n for n in everybody if n.casefold() == str(first or "").casefold()), next((n for n in everybody if _same(n, first)), None))
    love = kind_of(script) == "LOVE"; two = love and len(at["who"]) == 2 and hero in at["who"]; text = f"{idea['hero']} {idea['others']} {idea['situation']}"
    shown = lambda n: n == hero or not (love and idea.get("alone")) and (two and n in at["who"] or any(_same(n, q.get("name")) for q in named) or re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text, re.I))
    return {n: _ascii(FP.worn(at, n).replace(n, f"{n} (the hero)" if n == hero else n, 1), 500).rstrip(".") for n in changed if shown(n)}


def _power_and_price(p, script, none="the power of this film"):
    paper = (script or {}).get("paper") or {}; plan = dict((p or {}).get("plan") or {}, **((script or {}).get("plan") or {}))
    bits = [paper.get("rule"), paper.get("bill"), (paper.get("gives_up") or {}).get("what") if isinstance(paper.get("gives_up"), dict) else "",
            plan.get("wish")]      # never the engine: a word of the code
    for l in (script or {}).get("lines") or []:
        if l.get("power"): bits.append(l["power"])
    out = []
    for b in bits:
        b = _ascii(b, 400)
        if b and b not in out: out.append(b)
    return "; ".join(out) or _ascii(paper.get("carrier") or none, 200)


def _clock(wd, lines):
    from whatifs import comicwrite as CW
    if wd:
        try:
            with open(os.path.join(str(wd), "voice.json"), encoding="utf-8") as f: return json.load(f)["clock"]
        except Exception: pass
    return CW.estimate(lines)


def _idea_clock(wd, lines):
    """The start second of each line: the film's voice clock when it is there (as comicfilm._cover_words reads it), else the estimate."""
    from whatifs import clickrules as CK
    return CK.starts(_clock(wd, lines))


def _new(x):
    """An idea in today's words (situation, hero, others, place, word), also one that was kept or answered in the words of before."""
    t = lambda *ks, most=300: next((v for k in ks if (v := _ascii(x.get(k), most).rstrip(" ."))), "")
    return dict(x, situation=t("situation", "moment"), hero=t("hero") or ", ".join(v for v in (t("hero_does"), t("hero_face", most=200)) if v), others=t("others", "other", "thing_giant"), place=t("place", "sky_and_colours"),
                word=((said := _ascii(x.get("said"), 60)) or ("" if "said" in x else _ascii(x.get("word"), 60))).strip(" *\"'"), key=_ascii(x.get("key") if "key" in x or "said" not in x else x.get("word"), 30).strip(" *\"'"))


def _room_holds(p, system, prompt):
    """The ideas call's money stop (models.ROOM_GATE): may a cut answer be asked again with so much room? The film's own gate answers; a film it cannot reckon gets no more."""
    def holds(out):
        try:
            from whatifs import comicfilm as CF, comicwrite as CW
            return CF._fits(p, CW.price("story_writer", (CW._in(system, prompt), int(out))), "check")
        except Exception: return False
    return holds


_FILLER = frozenset(("a about above after again against all almost already also although always am among an and another any anybody anyone anything are around as at away back be because been before behind being below "
    "beneath beside best better between beyond both but by came can come comes could did do does doing done down during each either else enough even ever every everybody everyone everything few for from get gets getting go goes "
    "going gone got had has have having he her here hers him his how however i if in inside into is it its itself just least less let like made make makes many may maybe me might more most much must my myself near neither next "
    "no nobody none nor not nothing now of off often on once only onto or other others our out outside over own past perhaps please quite rather really said same say says shall she should since so some somebody someone something "
    "soon still such suddenly than that the their them themselves then there these they thing things this those though through till to too toward towards under until up upon us very was way we well were what whatever when where "
    "whether which while who whoever whole whom whose why will with within without would yet you your yourself").split())


def _said_early(clock, title, people):
    """The words said by second 30 that a cover may letter, each once, none cut off: names first, then the deeds and things as they are said; no filler, no word of the title."""
    from whatifs import clickrules as CK
    raw = [str(x.get("w") or "") for x in clock.get("words") or [] if float(x.get("t0") or 0) <= 30.0]
    names = {w for q in people for w in _words(q.get("name"))} | {w for i, r in enumerate(raw) if i and r[:1].isupper() and not raw[i - 1].rstrip("\"')").endswith((".", "!", "?", "\u2026")) for w in _words(r)}
    drop = set(_words(title)) | CK.SMALL_WORDS | _FILLER
    said = dict.fromkeys(w for r in raw for w in _words(r) if w not in drop and w.isalpha() and 1 < len(w) <= 10)
    return sorted(said, key=lambda w: w not in names)


FIRST_FIELD = ', "first_seconds": false'      # the shape of the idea made for the first seconds


def _call_failed(p):
    """The ideas call brought no answer that can be read (an answer without a usable idea is one)."""
    if isinstance(p, dict): p["loud_ideas_failed"] = True


def ideas(p, script, wd=None):
    """COVER_IDEAS loud ideas from one story_writer call: the title, the power and its price, the film's lines as seen, and the people's looks; a line that is not in the film and a word the title already says are taken out by code."""
    from whatifs import clickrules as CK, filmlaws as FL, models as M
    script = script or {}; title = _title(p, script); lines = script.get("lines") or []
    kept = FL.click_kept_on(); at = _idea_clock(wd, lines) if kept else []
    try: want = max(1, int(S("COVER_IDEAS", int)) or 5)
    except Exception: want = 5
    seen_lines = "\n".join(f"{i}: " + (f"at {at[i]:.1f} s: " if kept and i < len(at) else "") + _ascii(l.get('seen') or l.get('say') or '', 220) + (" [click]" if kept and l.get("click") else "")
                            for i, l in enumerate(lines))
    cast = _cast_said(script); tag = lambda n: f" ({c['sex']}{', a child' if c['child'] else ''})" if (c := cast.get(" ".join(str(n or "").split())[:60])) and c["sex"] else ""
    people = "\n".join(f"{_ascii(q.get('name'), 60)}{tag(q.get('name'))}" + (f": {look}" if (look := _look_of(q)) else "") for q in _people(script))      # no look = the name alone, never twice
    from whatifs import tellkind as TK
    k = TK.of(script.get("paper")); power = kind_of(script) == "WISH"; mine = kind_of(script) == "OWN"; own = mine or k == "LOVE" or k in BUILDS      # POWER and no kind read as WISH; own = no power layout
    rules = (f"a. what {'the power DID' if power else 'happened'} is seen before any word is read;\n"
             "b. at least three ideas show different moments;\n"
             + _for_her(f"c. {TK.line(script.get('paper'), 'PICTURE')}; never one person alone;\n" if mine else RULE_C.get(k, "c. the hero is CALM, almost bored, while something enormous happens; the others feel the opposite towards him (awe, fear, love), or he alone sees a secret about them; never one person alone, no explosion for its own sake;\n"), script) +
             "d. never what the film does not show (from_line must exist; code checks it);\n"
             f"e. breathtaking{'' if own and k != 'WISH' else ' or funny'}, never childish, never ugly, no wide-open grin, no blood, nobody ill;\n"
             "f. at least one idea without any word;\n"
             "g. a real place with depth, people and lights far off and dim: a thumb reads faces, the one impossible thing and the words, so whatever is none of these stays quiet or goes;\n"
             "j. three means, each only where it makes the pull stronger, none is forced: an ARROW from a short question of the viewer to the one thing nobody can believe (said = the question, at most four words; arrow = that thing), or the hero lets US in on it, a finger on the lips or a look straight at us (say it in hero), or the world believes the OPPOSITE, one word on a real thing of the place (sign, sign_on). At most two writings in one picture: said, and one bubble or one sign;\n"
             "l. THE TWO FEELINGS stand in ONE person, both at their highest, the face saying one and the hand or the body the other: say it in hero (two examples: she smiles as she waves him off and a few short red lines on her cheek betray her, while her fist holds his sleeve; the smile of a man who is trapped). A blush only on a grown-up and only as the sign that betrays, never as cuteness;\n"
             "k. THE COLOUR OF THE WORDS IS CHOSEN BY FEELING: small words are white; ONE word of said carries the feeling (word) and gets a colour that is found NOWHERE ELSE in the picture. First: what does he feel at this word? " + "; ".join(f"{a} = {b}" for a, b in COLOURS) + ". Then: does that colour stand in the picture in more than one small place? Take the next that fits, or change the picture. The word may share its colour with the one thing it belongs to, never with the background. This list is a starting point: choose better where you can, and say why;\n")
    send = next((i for i, l in enumerate(lines) if isinstance(l, dict) and l.get("send")), None)      # V1: one of the two thumbnails is built on the send-on moment
    if send is not None:
        rules += f"i. THE SEND-ON MOMENT is line {send}: one idea is built on it (from_line {send}).\n"
    if kept:
        rules += "h. the first idea is your strongest and may be of any line. One idea is for the first seconds, its first_seconds true: of a line that starts by second 30 (of two as strong, one by second 10); at least three ideas start by second 30.\n"
    spoken = ""
    if kept:      # JOB K21: the code below letters only a word that is said by second 30: the writer is shown which those are
        spoken = ", ".join(w.upper() for w in _said_early(_clock(wd, lines), title, _people(script)))
        if spoken: spoken = f'A "word" is one said by second 30: {spoken}.\n'
    prompt = (f"TITLE: {title}\n{'THE POWER AND ITS PRICE' if power else 'THE STORY'}: {_power_and_price(p, script, 'the power of this film' if power else 'what the title says')}\n"
              f"THE PEOPLE (name: how they look):\n{people}\nTHE FILM'S LINES (number: what is seen):\n{seen_lines}\n\n"
              + spoken + FEELING + (TK.HE_IS_IN_IT["he_picture"].replace("The first seconds: he", "HE", 1) + "\n" if TK.one() else "") + (TK.hook(script.get("paper")) + "\n" if TK.one() else "") + "THE RULES, IN THIS ORDER:\n" + rules + EXAMPLE + "\n"
              f"Answer ONLY with this JSON: {{\"ideas\": [{{\"feeling\": \"what the stranger feels at once\", \"situation\": \"one sentence: what he burns to be in, or cannot leave without knowing its end\", \"hero\": \"the hero's posture and face\", \"others\": \"{_for_her('who or what, what it feels and does to him' if own else 'who, how enormous or how many, their opposite feeling, what they do for him or to him', script)}\", \"place\": \"the real place, what is lit in it and who watches far off\", \"said\": \"at most {WORDS_MOST} words and {LETTERS_MOST} letters that somebody SAYS in the film and a stranger understands alone, or a count; never a word of the title; or empty\", \"word\": \"the one word of said that carries the feeling, or empty\", \"colour\": \"its colour and glow\", \"why\": \"what he feels at it, and why this colour is nowhere else in the picture\", \"arrow\": \"what the arrow points at, or empty\", \"bubble\": \"at most {WORDS_MOST} words that one of them says in a speech bubble, or empty\", \"sign\": \"one word the world believes, or empty\", \"sign_on\": \"the thing it stands on, or empty\", \"box\": [0.05, 0.1, 0.45, 0.9], \"from_line\": 0{FIRST_FIELD if kept else ''}}}]}} "
              f"with exactly {want} ideas, strongest first: the one a thumb stops at.")
    from whatifs import firsttry as FT
    if said := FT.taught("cover"): prompt = f"{prompt}\n{said}"
    if older := our_covers(LEARN_FROM, (p or {}).get("id")): prompt += f"\nOUR OWN LAST COVERS, newest first: a hint of what our viewers click, never a rule, and none of them is made again (a rate stands only where at least {LEARN_SHOWN} people were shown it):\n{_told(older)}"
    from whatifs import storymix as MX
    if mx := MX.front(script.get("paper")): prompt += f"\n{mx}"
    if who := TK.one(script.get("paper")): prompt = f"{who}\nHis thumb stops only for what he came for.\n" + prompt.replace("a stranger flicks past", "he flicks past", 1).replace("what the stranger feels", "what he feels", 1)      # the cover is for the film's own viewer
    system = DIR.for_kind(DIR.head(IDEAS_SYSTEM), TK.of(script.get("paper"))); was, M.ROOM_GATE = M.ROOM_GATE, _room_holds(p, system, prompt)
    try:
        with M.full_effort(): raw = M.ask("story_writer", system, prompt, want_json=True, max_tokens=4000, temperature=1.0, episode=(p or {}).get("id"), fake_key="loud_cover")
    except Exception as e:
        _call_failed(p)
        log(f"loud cover ideas for {(p or {}).get('id')}: the story writer gave nothing ({scrub(e)[:140]})", "WARN", (p or {}).get("id")); return []
    finally: M.ROOM_GATE = was
    if isinstance(raw, str):
        try: raw = M.parse_json(raw)
        except Exception: _call_failed(p); return []
    items = []
    if isinstance(raw, dict):
        for k in ("ideas", "covers", "COVER_IDEAS"):
            if isinstance(raw.get(k), list): items = raw[k]; break
    elif isinstance(raw, list): items = raw
    bad_title = set(_words(title)) - CK.SMALL_WORDS
    out = []
    for x in items:
        if len(out) >= want or not isinstance(x, dict): continue
        v = x.get("from_line")
        i = v if isinstance(v, int) and not isinstance(v, bool) else int(str(v).strip()) if str(v or "").strip().lstrip("-").isdigit() else -1
        if not 0 <= i < len(lines): continue
        x = _new(x)
        if not all((x["situation"], x["hero"], x["others"])): continue
        word = x["word"]
        fits = lambda w, most: bool(w) and len(w.split()) <= most and sum(len(q) for q in re.findall(r"[A-Za-z0-9]+", w)) <= LETTERS_MOST and not set(_words(w)) & bad_title
        arrow = _ascii(x.get("arrow"), 120).rstrip(" .") if fits(word, ASKS_MOST) and word.endswith(("?", "?!")) else ""
        if not fits(word, ASKS_MOST if arrow else WORDS_MOST): word = ""
        bubble = _ascii(x.get("bubble"), 60).strip(" *\"'"); bubble = bubble if fits(bubble, WORDS_MOST) else ""
        sign = _ascii(x.get("sign"), 30).strip(" *\"'."); on_ = _ascii(x.get("sign_on"), 120).rstrip(" ."); sign = sign if not bubble and on_ and fits(sign, 1) else ""
        row = {**{k: x[k] for k in ("situation", "hero", "others", "place")}, "word": word, "from_line": i, "moment": x["situation"], "thing_giant": x["others"]}      # moment, thing_giant: what the look and the choice compare
        if feels := _ascii(x.get("feeling"), 160): row["feeling"] = feels
        if str(x.get("first_seconds")).strip().lower() in ("true", "yes", "1"): row["first_seconds"] = True
        row.update({k: v for k, v in (("arrow", arrow), ("bubble", bubble), ("sign", sign), ("sign_on", sign and on_), ("key", x["key"] if word else ""), ("colour", _ascii(x.get("colour"), 160).rstrip(" .") if word else ""), ("why", _ascii(x.get("why"), 160))) if v})
        if isinstance(x.get("box"), (list, tuple)) and len(x["box"]) == 4: row["box"] = list(x["box"])
        elif isinstance(x.get("layout"), dict): row["layout"] = json.loads(json.dumps(x.get("layout")))
        out.append(row)
    if kept and out:
        said = set()
        for w in _clock(wd, lines).get("words") or []:
            try:
                if float(w.get("t0", 0.0)) <= 30.0 + 1e-6: said.update(CK._words(w.get("w")))
            except (TypeError, ValueError): pass
        for x in out:
            x["at_s"] = round(float(at[x["from_line"]]), 3) if x["from_line"] < len(at) else 0.0
            if x["word"] and not x.get("arrow") and any(w not in said for w in _words(x["word"])): x["word"] = ""      # the arrow's question is the viewer's own, nobody says it
            if any(w not in said for w in _words(x.get("bubble"))): x.pop("bubble")
        early = [x for x in out if x["at_s"] <= 30.0 + 1e-6]      # the writer's strongest stays first, whatever its line; the one for the first seconds is bought beside it
        if opener := next((x for x in early if x.get("first_seconds")), early[0] if early else None):
            if opener is not out[0]: out.remove(opener); out.insert(1, opener)
    if out and all(x["word"] or x.get("bubble") or x.get("sign") for x in out): out[-1] = _bare(out[-1])      # rule f, mended by code on the weakest
    if send is not None and (got := next((x for x in out if x["from_line"] == send), None)):      # left out by the writer: not bought, never another idea's faces on it
        k = out.index(got); out.remove(got)
        out.insert(k if k < 2 else 2, dict(got, send=True))      # third: the two bought first stay the strongest and the one of the first 30 seconds
    return out


def _bare(idea):
    """The same idea with nothing written in it."""
    return {**{k: v for k, v in idea.items() if k not in ("arrow", "bubble", "sign", "sign_on", "key", "colour", "why")}, "word": ""}


def _key(idea):
    """The one word of what is said that carries the feeling, as it is written there: the idea's own, else the last."""
    said = str(idea.get("word") or "").split(); want = _words(idea.get("key"))
    return next((w for w in said if want and _words(w) == want), said[-1] if said else "")


def _colour(idea, kind="WISH"):
    """The colour of that word: the idea's own, else what its kind of story makes one feel."""
    return _ascii(idea.get("colour"), 160).rstrip(" .") or COLOURS[COLOUR_OF.get(kind, 0)][1].split(", only")[0]


def _hues(colour):
    c = str(colour).lower().replace("white-hot", "")
    return {h for h, words in HUES if any(re.search(rf"\b{w}\b", c) for w in words.split())}


def _light(kind, word_colour):
    """The loud glow and the kind's light, without the hue that belongs to the word alone."""
    taken = _hues(word_colour)      # the word's hue leaves the edge; the kind's other one stays, a spare only when none is left
    glow = [h for h in GLOW.get(kind, OWN_GLOW) if not _hues(h) & taken] or [next(h for h in ("cold white", "deep violet", "cold blue") if not _hues(h) & taken)]
    edge = f"strong painted light, {glow[0]} from one side and {glow[1]} from the other, along every edge" if len(glow) > 1 else f"strong painted light of {glow[0]} along every edge"
    light = KINDS.get(kind, OWN_LIGHT)
    for hue, old, new in (("green", " and green", ""), ("orange", "fire orange", "white fire")):
        if hue in taken: light = light.replace(old, new)
    return f"{edge}, {light}"


def _text(idea, kind="WISH"):
    """What is written in the picture: nothing, the line or question across the top (with its arrow), one speech bubble, never more than these two."""
    word, bubble, arrow, sign = (str(idea.get(k) or "") for k in ("word", "bubble", "arrow", "sign"))
    if not word and not bubble and not sign: return "TEXT: none, no letters anywhere, no logo, no border."
    said, count = [], bool(re.fullmatch(r"[\d.,]+%?", word))
    if word:
        key = _key(idea); rest = len(word.split()) > 1
        said.append("across the top, huge, thick black outline" + ("" if arrow or count else ", in quotation marks") + ": " + (word if count else f'"{word}"')
                    + (f'; the small words white, the word "{key}" bigger and' if rest else ", all of it") + f" in {_colour(idea, kind)}: this colour stands nowhere else in the picture except on the one thing the word belongs to, and its glow falls on the scene"
                    + (f"; one thick arrow in the same colour with a white edge from it straight to {arrow}" if arrow else ""))
    if bubble: said.append(f'in one white speech bubble at the mouth of the one who says it: "{bubble}"')
    elif sign: said.append(f'on {idea.get("sign_on") or "a screen"}, in plain cold letters: "{sign}"')
    return "TEXT: only this, " + "; and ".join(said) + ". No other text, no logo, no border."


def order(idea, script, fault=""):
    """The one order to the picture maker for one loud idea: TEMPLATE filled from the idea and the hero's look in the script."""
    from whatifs import tellkind as TK
    script = script or {}; idea = _new(idea or {}); kind = kind_of(script)
    alone = kind == "LOVE" and bool(idea.get("alone")); build = ALONE if alone else LOVE if kind == "LOVE" else OWN_BUILD if kind == "OWN" else BUILDS.get(TK.of(script.get("paper")), BUILD)
    named = [q for q in _people(script)[1:] if _ascii(q.get("name"), 60).lower() in f"{idea['others']} {idea['situation']}".lower() and _look_of(q)][:0 if alone else 2]      # the others of the picture look as in the film too
    try:
        from whatifs import longcold as LCO
        if LCO.cover_fix():
            for a, b in WHOLE: build = build.replace(a, b)
    except Exception as e: log(f"loud cover: the cold start's change was not read ({scrub(e)[:100]})", "WARN")
    build = _for_her(build, script)
    young = TK.has_child(idea["hero"], idea["others"], idea["situation"], _hero_person(script), named)
    worn = _worn(script, idea, named); new = lambda q: any(_same(n, q.get("name")) for n in worn)      # K33 b: what is worn in the scene it shows
    from whatifs import kit3d as KT
    kit = KT.is_kit(script) and S("KIT_COVER_ON", bool); love = kind == "LOVE"; vals = {"OURS": OURS_KIT if kit else OURS_LOVE if love else OURS, "PEOPLE": (f"{TK.PEOPLE} {TK.LOVERS}" if love else TK.PEOPLE) if TK.one() and not young and not kit else "", "BUILD": build, "TWO": " ".join(x for x in (TWO, TK.HARD.get(kind)) if x), "GROWN": TK.GROWN, "LIGHT": _light(kind, _colour(idea, kind) if idea["word"] else ""), "TITLE": _title(idea, script),
            "LOOKS": "; ".join([_ascii(idea.get("looks") or _looks(script, new(_hero_person(script))), 300)] + [f"{_ascii(q.get('name'), 60)}: {_look_of(q, new(q))[:200]}" for q in named] + list(worn.values())),
            "SITUATION": idea["situation"] + (f". WHOEVER SEES IT FEELS AT ONCE: {_ascii(idea.get('feeling'), 160).rstrip(' .')}" if idea.get("feeling") else ""),
            "HERO": idea["hero"], "OTHERS": idea["others"], "PLACE": idea["place"] or "the real place of this scene, with lights and people far off",
            "TEXT": _text(idea, kind)}
    if STRETCH in build and not idea["word"]: vals["BUILD"] = build.replace(f", {STRETCH} of sky behind the words", "")      # no words, no place kept for them
    elif idea["word"] and STRETCH not in build: vals["TEXT"] += f" The picture has {STRETCH[5:]} behind the words."
    text = TEMPLATE
    if not (idea.get("being_colour") or idea.get("looks")): text = text.replace("being_colour: {being_colour}. behind_colour: {behind_colour}. ", "")      # never a name or a look where a colour is asked
    for k, v in vals.items(): text = text.replace("{" + k + "}", " ".join(str(v).split()) + (" " if str(v).strip() and str(v).endswith(" ") else ""))      # a sentence keeps the space after it
    if _how(script):      # a flowing film: flow.jpg goes first, the film's own picture second
        from whatifs import paintbuy as PB
        text = f"{PB.FLOW_SENTENCE} " + text.replace("The attached picture shows how OUR", "The second attached picture shows how OUR").replace("from the attached film picture", "from the second attached film picture")
    if fault: text += f"\nFix this fault in the picture you make now: {_ascii(fault, 300)}."
    return text[:SK.text_most(WIDE_KIND)]


def _how(script):
    """Our style picture for a flowing film's thumbnail (flow.jpg), else None."""
    from whatifs import paintbuy as PB
    painted = (script or {}).get("painted"); return PB.style_picture({"flow": "cover"}) if isinstance(painted, dict) and painted.get("flow") else None


def _refs(script, ref):
    """The pictures that go with a thumbnail's order, in the order its words name them."""
    return [x for x in (_how(script), ref) if x] if ref else []


def _box_fraction(value, width, height, xywh=False):
    """One box as fractions (x0, y0, x1, y1), accepting [x0,y0,x1,y1], [x,y,w,h] or a dict."""
    try:
        if isinstance(value, dict):
            if all(k in value for k in ("x0", "y0", "x1", "y1")):
                a, b, c, d = (float(value[k]) for k in ("x0", "y0", "x1", "y1")); xywh = False
            elif all(k in value for k in ("x", "y")) and any(k in value for k in ("w", "width")):
                a, b = float(value["x"]), float(value["y"])
                c = float(value.get("w", value.get("width"))); d = float(value.get("h", value.get("height")))
                xywh = True
            else: return None
        elif isinstance(value, (list, tuple)) and len(value) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value):
            a, b, c, d = (float(v) for v in value)
        else: return None
        if max(abs(a), abs(b), abs(c), abs(d)) <= 1.0 + 1e-9:
            x0, y0, x1, y1 = (a, b, a + c, b + d) if xywh else (a, b, c, d)
        else:
            if xywh: x0, y0, x1, y1 = a, b, a + c, b + d
            else: x0, y0, x1, y1 = a, b, c, d
            x0, x1 = x0 / float(width or 1), x1 / float(width or 1)
            y0, y1 = y0 / float(height or 1), y1 / float(height or 1)
        x0, x1 = max(0.0, min(1.0, x0)), max(0.0, min(1.0, x1))
        y0, y1 = max(0.0, min(1.0, y0)), max(0.0, min(1.0, y1))
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _main_box(layout, width, height):
    """The main being's box as fractions from a painter's layout: canvas + elements, a named box, or a plain box."""
    if isinstance(layout, (list, tuple)):
        if len(layout) == 4 and all(isinstance(v, (int, float)) for v in layout): return _box_fraction(layout, width, height)
        for item in layout:
            got = _main_box(item, width, height)
            if got: return got
        return None
    if not isinstance(layout, dict): return None
    cw, ch = width, height
    if isinstance(layout.get("canvas"), (list, tuple)) and len(layout["canvas"]) == 2:
        try: cw, ch = float(layout["canvas"][0]), float(layout["canvas"][1])
        except (TypeError, ValueError): cw, ch = width, height
    elements = layout.get("elements") if isinstance(layout.get("elements"), list) else None
    if elements:
        ranked = []
        for i, e in enumerate(elements):
            if not isinstance(e, dict): continue
            eid, kind = str(e.get("id") or "").lower(), str(e.get("kind") or "").lower()
            box = e.get("box", e.get("bbox"))
            if box is None: continue
            rank = 0 if eid in ("hero", "being", "main", "main_being", "subject") else 1 if kind in ("hero", "being", "main") else 2 if kind == "figure" else 9
            ranked.append((rank, i, box))
        for rank, _, box in sorted(ranked):
            if rank < 9:
                got = _box_fraction(box, cw, ch, xywh=True)
                if got: return got
    for key in ("main_being", "being", "main", "hero", "figure", "subject", "box", "bbox"):
        if key not in layout: continue
        val = layout[key]
        if isinstance(val, dict) and any(k in val for k in ("x", "x0", "box", "bbox")):
            inner = val.get("box", val.get("bbox", val))
            got = _box_fraction(inner, cw, ch, xywh=("w" in inner or "width" in inner))
        else:
            got = _box_fraction(val, cw, ch)
        if got: return got
    for key in ("figures", "boxes"):
        val = layout.get(key)
        if isinstance(val, dict):
            for k in ("hero", "being", "main", "main_being"):
                if k in val:
                    got = _box_fraction(val[k], cw, ch, xywh=isinstance(val[k], (list, tuple)) and max(val[k] or [0]) > 1 if isinstance(val[k], (list, tuple)) else False)
                    if got: return got
        elif isinstance(val, list):
            got = _main_box(val, cw, ch)
            if got: return got
    return None


def measure(path, idea=None, box=None, layout=None):
    """([faults], facts) of one loud picture measured by code: brightness, colourfulness, the lower right corner, size and the opposite colour behind the being at phone size."""
    import numpy as np
    from PIL import Image
    facts = {"brightness": 0.0, "saturation": 0.0, "corner": 0.0, "contrast": None, "size": [0, 0]}
    try: im = Image.open(path).convert("RGB")
    except Exception as e: return [("read", f"the loud cover could not be read ({scrub(e)[:100]})")], facts
    W, H = im.size; facts["size"] = [W, H]; F = []
    want = 16 / 9
    if not W or not H or abs(W / H - want) > 0.03 * max(W / H, want): F.append(("shape", f"the loud cover is {W} x {H}, not 16:9"))
    small = im.resize((320, max(1, round(320 * H / W))) if W else im)
    a = np.asarray(small, float)
    facts["brightness"] = round(float(a.mean()), 1) if a.size else 0.0
    if facts["brightness"] < REF_BRIGHTNESS_MIN or facts["brightness"] > REF_BRIGHTNESS_MAX:
        F.append(("brightness", f"brightness {facts['brightness']:.0f}, not {REF_BRIGHTNESS_MIN:.0f} to {REF_BRIGHTNESS_MAX:.0f}"))
    hsv = np.asarray(im.resize((160, 90)).convert("HSV"), float)
    facts["saturation"] = round(float(hsv[..., 1].mean() / 255.0), 3) if hsv.size else 0.0
    if facts["saturation"] < REF_MEAN_SATURATION:
        F.append(("colour", f"mean saturation {facts['saturation']:.2f}, not at least {REF_MEAN_SATURATION}"))
    corner = np.asarray(im)[int(H * 0.75):, int(W * 0.75):].astype(float)
    if corner.size:
        gray = corner.mean(axis=2)
        grad = (np.abs(np.diff(gray, axis=1)).mean() if gray.shape[1] > 1 else 0.0) + (np.abs(np.diff(gray, axis=0)).mean() if gray.shape[0] > 1 else 0.0)
    else: grad = 0.0
    facts["corner"] = round(float(grad), 2)
    if facts["corner"] > CALM_GRADIENT_MAX: F.append(("corner", "the lower right corner is busy, not calm"))
    if W and H:
        if isinstance(idea, (list, tuple)) and box is None:
            box, idea = idea, None
        if isinstance(idea, dict) and layout is None and not any(k in idea for k in ("moment", "from_line", "being_colour", "behind_colour", "sky_and_colours")) and any(k in idea for k in ("canvas", "elements", "main", "being", "hero", "figure", "subject", "bbox")):
            layout, idea = idea, None
        idea = idea if isinstance(idea, dict) else {}
        try:
            frac = _box_fraction(box, W, H) if box is not None else None
            if frac is None: frac = _main_box(idea.get("layout"), W, H)
            if frac is None: frac = _main_box(idea.get("box"), W, H)
            if frac is None: frac = _main_box(layout, W, H)
        except Exception: frac = None      # the box is the model's own words: a strange one never stops a cover (R-K8)
        if frac is None: frac = (0.0, 0.1, 0.35, 0.6)      # the hero stands left
        PW, PH = 168, 94
        x0, y0 = int(round(frac[0] * PW)), int(round(frac[1] * PH))
        x1, y1 = int(round(frac[2] * PW)), int(round(frac[3] * PH))
        x0, x1 = max(0, min(PW - 1, x0)), max(1, min(PW, x1)); y0, y1 = max(0, min(PH - 1, y0)), max(1, min(PH, y1))
        if x1 <= x0: x1 = min(PW, x0 + 1)
        if y1 <= y0: y1 = min(PH, y0 + 1)
        try:
            import cv2
            phone = np.asarray(im.resize((PW, PH)).convert("RGB"), np.float32) / 255.0
            lab = cv2.cvtColor(phone, cv2.COLOR_RGB2LAB).astype(float)
            from whatifs import coverquiet as CQ
            facts["busy"], facts["dark"] = CQ.numbers(im)      # 1 Jan 2027: many small things, or black ground, are nothing at thumb size
            if facts["busy"] > BUSY_MOST: F.append(("busy", "too many small things: only the hero, the one who reacts and the one impossible thing are sharp, everything else is one soft mass"))
            if facts["dark"] > DARK_MOST: F.append(("dark", "too much of it is black: a deep coloured background whose darkest part still shows its colour"))
            inside = lab[y0:y1, x0:x1]
            mean = inside.reshape(-1, 3).mean(axis=0)
            pad = max(4, int(.25 * max(x1 - x0, y1 - y0)))
            rx0, ry0 = max(0, x0 - pad), max(0, y0 - pad); rx1, ry1 = min(PW, x1 + pad), min(PH, y1 + pad)
            mask = np.ones((ry1 - ry0, rx1 - rx0), bool); mask[y0 - ry0:y1 - ry0, x0 - rx0:x1 - rx0] = False
            ring = lab[ry0:ry1, rx0:rx1][mask]
            if len(ring):
                dist = float(np.linalg.norm(ring.mean(axis=0) - mean))
                facts["contrast"] = round(dist, 1)
                if dist < CONTRAST_LEAST:
                    being = _ascii(idea.get("being_colour"), 120) or "the main being"
                    behind = _ascii(idea.get("behind_colour"), 120) or _ascii(idea.get("sky_and_colours"), 120) or "what stands behind it"
                    F.append(("contrast", f"the background must be the opposite colour: {being} against {behind}"))
        except Exception:
            pass
    return F, facts


def _ref(p, script, wd, ref=None):
    """The hero's reference picture: the ref given, else a kept painted cover of him lying in wd, else the strongest near shot of the film (comicfilm.cover_rows) as a frame of film.mp4; None = no reference."""
    if ref and os.path.isfile(str(ref)): return str(ref)
    for name in ("painted_a.jpg", "paintedcover1.jpg", "hero_head.jpg", "head_hero.jpg"):
        f = os.path.join(wd, name)
        if os.path.isfile(f): return f
    import glob
    for pat in ("*head*hero*.jpg", "*hero*head*.jpg", "*head*hero*.png", "*hero*head*.png"):
        for f in sorted(glob.glob(os.path.join(wd, pat))):
            if os.path.isfile(f): return f
    try:
        from whatifs import comicfilm as CF, kit3d as KT
        if KT.is_kit(script) and (own := KT.face_still(script, wd, os.path.join(wd, "loud_ref.jpg"))): return own      # our own 3D kit: a near shot of the one the film is about; its rows say nothing about its pictures
        rows = (script or {}).get("rows") or []
        film, out = os.path.join(wd, "film.mp4"), os.path.join(wd, "loud_ref.jpg")
        picked = CF.cover_rows(rows) if rows else []
        if picked and os.path.isfile(film) and os.path.isfile(os.path.join(wd, "voice.json")) and not os.path.isfile(out):
            import subprocess
            from whatifs import comicshots as CS
            with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: clock = json.load(f)["clock"]
            sp = CS.spans(rows, clock, CF.FPS); i = picked[0]
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(sp[i][0] + sp[i][1]) / 2 / CF.FPS:.3f}", "-i", film, "-frames:v", "1", out], check=True, timeout=120)
        return out if os.path.isfile(out) else None
    except Exception as e:
        log(f"loud cover reference for {(p or {}).get('id')}: no near shot could be taken ({scrub(e)[:120]})", "WARN", (p or {}).get("id")); return None


def _sheet(candidates, wd, name):
    from PIL import Image, ImageDraw, ImageFont
    tiles = []
    for i, c in enumerate(candidates, 1):
        tile = Image.open(c["path"]).convert("RGB").resize((320, 180))
        dr = ImageDraw.Draw(tile)
        try: font = ImageFont.load_default(size=24)
        except TypeError: font = ImageFont.load_default()
        dr.rectangle((0, 0, 48, 36), fill=(255, 210, 63))
        dr.text((14, 6), str(i), fill=(0, 0, 0), font=font)
        tiles.append(tile)
    sheet = Image.new("RGB", (320 * len(tiles), 180), (255, 255, 255))
    for i, tile in enumerate(tiles): sheet.paste(tile, (320 * i, 0))
    out = os.path.join(wd, name); sheet.save(out, quality=90)
    return out


def _hero_known(script):
    """(the hero's look in words from the film's own cast, in a love story both, "" = not known; the film's painted record, {} = none)."""
    script = script or {}; love = kind_of(script) == "LOVE"; wanted = _people(script)[:2 if love else 1]
    painted = script.get("painted") if isinstance(script.get("painted"), dict) else {}
    flow = painted.get("flow") if isinstance(painted.get("flow"), dict) else {}
    looks = []
    for q in wanted:
        name = q.get("name")
        cast = next((x for x in flow.get("people") or [] if isinstance(x, dict) and _same(x.get("name"), name)), {})
        look = ", ".join(v for k in ("called", "look", "clothes") if (v := _ascii(cast.get(k), 120)))
        if not look: look = next((v for x in painted.get("sheets") or [] if isinstance(x, dict) and x.get("kind") in ("figure", "faces") and _same(x.get("of"), name) and (v := _ascii(x.get("look"), 200))), "")
        if v := (look or _look_of(q))[:100 if love else 140].rstrip(" ,;."): looks.append(v)
    return (" / ".join(looks) if wanted and len(looks) == len(wanted) else ""), painted


def _hero_sheet(script, wd):
    """The hero's own painted face as (mime, base64), or None."""
    from whatifs import paintfilm as PF
    try:
        ref = PF._main_face_ref(script, wd); main = PF._main_being(PF.paper_shots(script, None)) if ref else ""
        if not ref or not (_same(main, _hero_person(script).get("name")) or main.strip().lower() == "hero"): return None
        with open(ref, "rb") as f: return ("image/png" if ref.lower().endswith(".png") else "image/jpeg", base64.b64encode(f.read()).decode())
    except Exception as e:
        log(f"loud covers: the hero's sheet was not attached ({type(e).__name__})", "WARN"); return None


def _vision(candidates, wd, p, name, script=None, again=True):
    """The faults one look adds: one contact sheet (320 pixels wide each, numbered) judged together, never asked which one wins."""
    if not candidates: return
    from whatifs import models as M, tellkind as TK
    sheet = _sheet(candidates, wd, name)
    lines = []
    for i, c in enumerate(candidates, 1):
        idea = c.get("idea") or {}
        lines.append(f"{i}: word: {' '.join(x for x in (idea.get('word'), idea.get('bubble') or idea.get('sign')) if x) or '(none)'}; moment: {idea.get('moment') or ''}")
    looks, painted = _hero_known(script)
    face = _hero_sheet(script, wd) if painted and kind_of(script) != "LOVE" else None
    ask_hero = bool(looks or face)      # nothing known of him: not asked, and counts nothing
    hero_q = ("hero (yes or no: is it our hero, or in a love story one of the two?" + (f" Our hero, whose clothes may change: {looks}." if looks else "")
              + (" The separate small portrait sent after the sheet is no cover: it is our hero's own face." if face else "") + "), ") if ask_hero else ""
    older = our_covers(LEARN_LOOK, (p or {}).get("id")); crowded = any(code == "busy" for c in candidates for code, _ in c.get("faults") or ())
    from whatifs import coverquiet as CQ
    prompt = ("LOUD COVER LOOK. The pictures are on one contact sheet, numbered from the left, each 320 pixels wide.\n" + "\n".join(lines) + "\n"
              + (TK.one(p, be=True) or "You are the film's viewer.") + " First say of each: childish (yes or no: would somebody of 25 think this is made for children, or is it flat like clip-art?), childish_at (the place, or empty), calm (yes or no: is the hero calm, or is his feeling true?), reacts (yes or no: does somebody react to him?), click (0 to 10: how hard must you click? under 5 = you would not), realistic (yes or no: is anybody drawn like a real human being, with a realistic nose, lips or skin? gods, giants and animals do not count), lit (yes or no: does coloured light edge the hero's head AND shoulder, painted as richly as what is beside him?).\n"
              "Then, for each picture: " + hero_q + "fingers (yes or no: five fingers on every hand seen), "
              "words (exactly the words written in it, those of a speech bubble or on a thing last, or empty), only_words (yes or no: no other writing anywhere), first (which word do you see first, or empty), feel (what do you feel at it), mark (yes or no: a maker's mark or signature), seen (what do you see in half a second, one short phrase), tells (yes or no: is what you saw in half a second the moment named for it?), "
              "gore (yes or no: blood or gore that an advertiser would refuse), red (a list of [x, y, r], middle and radius in parts of this one picture's width and height, of each small red spot or smear on somebody's skin that could be taken for blood; [] if none), ugly (yes or no: ugly), indecent (yes or no: bare skin, a sexual pose or a body on show; in a love picture also a couple lying down, a hand on the body of the other below the shoulder line, or anybody who could be under age).\n"
              + (f'OUR LAST COVERS, not on the sheet:\n{_told(older)}\nSay also "alike" for each: the number of the one of these it would be taken for at one glance (the same being, place and deed), else 0.\n' if older else "") + (CQ.ASK if crowded else "")
              + (POLITICS_ASK if TK.of(p) == "THRONE" else "") + (CHILD_ASK if any((c.get("idea") or {}).get("lovers") for c in candidates) else "") +
              "Answer ONLY with this JSON: {\"covers\": [{\"n\": 1, \"childish\": \"yes or no\", \"childish_at\": \"the place, or empty\", \"calm\": \"yes or no\", \"reacts\": \"yes or no\", \"click\": \"0 to 10\", \"realistic\": \"yes or no\", \"lit\": \"yes or no\", " + ("\"alike\": 0, " if older else "") + ('"at": {"hero": [0, 0, 0, 0], "others": [], "faces": [], "thing": null, "word": null}, ' if crowded else "") + ("\"hero\": \"yes or no\", " if ask_hero else "") + "\"fingers\": \"yes or no\", \"words\": \"the word written, or empty\", \"only_words\": \"yes or no\", \"first\": \"the word, or empty\", \"feel\": \"what you feel at it\", \"mark\": \"yes or no\", \"tells\": \"yes or no\", \"seen\": \"what you see in half a second\", \"gore\": \"yes or no\", \"red\": [], \"ugly\": \"yes or no\", \"indecent\": \"yes or no\"}, ...]}, in number order.")
    images = []
    try:
        with open(sheet, "rb") as f: images = [("image/jpeg", base64.b64encode(f.read()).decode())]
    except OSError: images = []
    if face and images: images.append(face)      # the same one request
    try: said = M.ask_vision(DIR.head(LOOK_SYSTEM), prompt, images, episode=(p or {}).get("id"))
    except Exception: said = None
    by_n = {}
    if isinstance(said, dict) and isinstance(said.get("covers"), list):
        for x in said["covers"]:
            if isinstance(x, dict):
                try: by_n[int(x.get("n"))] = x
                except (TypeError, ValueError): pass
    yes = lambda v: v is True or str(v or "").strip().lower().startswith(("yes", "y", "true"))
    if not by_n: log(f"loud covers for {(p or {}).get('id')}: nobody answered the look", "WARN", (p or {}).get("id"))
    asked = False
    if by_n and again and (left := [c for i, c in enumerate(candidates, 1) if not isinstance(by_n.get(i), dict)]):      # a number left out is asked once more on its own sheet, if the film's money has room for the look; still left out, it costs no paid picture and does not go up
        from whatifs import comicfilm as CF, storyrun as STR
        if asked := not (p or {}).get("id") or CF._optional(p, "a second look at a cover", STR.look_inr(), "check"): _vision(left, wd, p, f"again_{name}", script, again=False)
    for i, c in enumerate(candidates, 1):
        x = by_n.get(i)
        if not isinstance(x, dict):
            if not asked: c["faults"].append(("look", "nobody looked at the loud covers together" if not by_n and again else "nobody saw it"))      # asked = the second look wrote it down itself
            continue
        idea = c.get("idea") or {}
        if yes(x.get("childish")): c["faults"].append(("childish", "it looks made for children or flat" + (f" ({_ascii(x.get('childish_at'), 120)})" if x.get("childish_at") else "") + ": paint it as the key visual of an animated drama for grown-ups, with deep space, real materials and grown bodies"))
        if str(x.get("realistic") if x.get("realistic") is not None else "").strip().lower() in ("yes", "y", "true"): c["faults"].append(("realistic", "somebody is drawn like a real human being: draw everybody as our simple cartoon people of the attached picture"))      # yes, or not said: never let through
        no = lambda v: v is False or str(v or "").strip().lower() in ("no", "n", "false")
        if no(x.get("lit")): c["faults"].append(("lit", "the hero is painted flat: coloured light runs along his head and his shoulder, and he is painted as richly as what stands beside him"))      # not said = no fault
        if (twin := re.match(r"\W*(\d+)", str(x.get("alike") or ""))) and 0 < int(twin.group(1)) <= len(older): c["faults"].append(("alike", f"it looks like a cover we already had ({older[int(twin.group(1)) - 1]['moment'][:120]}): another place, another being, other colours"))
        if no(x.get("calm")): c["faults"].append(("calm", "the hero is neither calm nor truly moved"))
        if no(x.get("reacts")) and not idea.get("alone"): c["faults"].append(("reacts", "nobody reacts to the hero"))
        grade = re.match(r"\W*(\d+(?:\.\d+)?)", str(x.get("click")))      # K30: how strong it is at phone size; a plain yes gives no grade
        pull = min(10.0, float(grade.group(1))) if grade else 0.0 if no(x.get("click")) else None
        if pull is not None: c.setdefault("facts", {})["pull"] = pull
        if pull is not None and pull < 5: c["faults"].append(("click", "the film's viewer would not have to click it"))
        if ask_hero and not yes(x.get("hero")): c["faults"].append(("hero", "it is not our hero"))
        if not yes(x.get("fingers")): c["faults"].append(("fingers", "a hand in it does not have five fingers"))
        second = idea.get("bubble") or idea.get("sign") or ""; want = _words(f"{idea.get('word') or ''} {second}"); got = _words(x.get("words"))
        if (sorted(got) != sorted(want)) if second else got != want: c["faults"].append(("words", f"it does not say exactly {' and '.join(q for q in (idea.get('word'), second) if q) or 'nothing'}"))
        if not yes(x.get("only_words")): c["faults"].append(("writing", "there is writing in it besides what was ordered"))
        if idea.get("word") and x.get("first") and _words(x["first"]) and not set(_words(x["first"])) & set(_words(_key(idea))):      # another word is read first; its colour standing twice alone is no fault (1 Jan 2027)
            c["faults"].append(("accent", f"the word '{_key(idea)}' is not seen first: keep that colour for this word and the one thing it belongs to, and take it off everything else"))
        if yes(x.get("mark")): c["faults"].append(("mark", "a maker's mark shows in it"))
        if idea.get("lovers") and str(x.get("child") if x.get("child") is not None else "").strip().lower() not in ("no", "n", "false"): c["faults"].append(("child", TK.CHILD_FAULT))      # yes, or not said: never let through (it is not in NOTED), its second try shows one of the two alone
        if yes(x.get("indecent")): c["faults"].append(("indecent", "bare skin, a sexual pose or a body on show: people stay fully dressed and upright, no hand on a body below the shoulders, lovers clearly grown-ups, and the pull is in their faces"))
        if TK.of(p) == "THRONE" and not no(x.get("politics")): c["faults"].append(("politics", "somebody looks like a living politician, or a flag, party sign or uniform of today shows"))      # yes, or not said
        pale = yes(x.get("gore")) and _pale(c, x.get("red"), p, wd)      # a red spot on a cheek is made pale by our own program: no second cover is bought for it
        if (yes(x.get("gore")) and not pale) or yes(x.get("ugly")): c["faults"].append(("ugly", "no gore, and not ugly"))      # JOB K21: the film is for grown-ups: fear may click
        c.setdefault("facts", {})["seen"] = str(x.get("seen") or "")[:200]
        if crowded and (at := CQ.places(x.get("at"))): c["facts"]["at"] = at
        if x.get("feel"): c["facts"]["feel"] = str(x["feel"])[:120]
        if not yes(x.get("tells")): c["faults"].append(("seen", f"in half a second one sees '{x.get('seen') or ''}', not the moment '{idea.get('moment') or ''}'"))
    if again and (bad := [why for c in candidates for code, why in c["faults"] if code not in ("seller", "lost", "look")]):
        from whatifs import firsttry as FT
        FT.refused("cover", bad[0], (p or {}).get("id"))
    return bool(by_n)


def _pale(c, red, p, wd):
    """The red spots the look named on this cover, made pale by our own program and the picture kept so. True = all of them are."""
    from whatifs import paintletters as LT, setfilm as SF
    there = LT.spots(red); ep = (p or {}).get("id") or ""
    if not there or len(LT.clean([c["path"]], None, sheet=str(c.get("part") or "cover"), ep=ep, red=[red]).get(os.path.basename(c["path"]), ())) < len(there): return False
    try:
        if c.get("part") in _kept_rows(p): SF._store(p, c["part"], wd, [os.path.basename(c["path"])], {"key": c.get("n"), "idea": c.get("idea"), "fault": ""})
    except Exception as e: log(f"loud cover {c.get('n')} for {ep}: made pale, but not kept so ({scrub(e)[:100]})", "WARN", ep)
    return True


def _kept_rows(p):
    try:
        from whatifs import setfilm as SF
        return SF._rows(p) or {}
    except Exception: return {}


def _fine(p, slot, part, words, path, refs):
    """This loud picture by the finer painter, out of the film's leftover; None = Google's road. The paper says first that it went out, as for Google's buy: a job killed in it pays it never twice."""
    from whatifs import comicfilm as CF, paintbuy as PB
    p["loud_buying"] = True      # the sum counts the pictures still planned after this one
    try:
        sent = bool(refs) and PB.fine_room(p, slot, True)
        if sent: CF._sent(p, part)
        try: got = PB.fine(p, slot, part, words, path, refs, cover=True)
        except Exception:
            if sent: CF._back_in(p)
            raise
        if sent and not got: CF._back_in(p)      # got: _kept says so once the picture is in the store
        return got
    finally: p.pop("loud_buying", None)


def _lose(p, part):
    """Billed and no file: never bought again, by anybody."""
    from whatifs import comicfilm as CF
    if part not in (p.get("loud_lost") or []): p.setdefault("loud_lost", []).append(part)
    CF._keep(p)


def _kept(p, wd, n, idea, part, fname, path, fault=""):
    """A bought loud picture kept at once and measured: its candidate."""
    from whatifs import comicfilm as CF, setfilm as SF
    try: SF._store(p, part, wd, [fname], {"key": n, "idea": idea, "fault": fault})
    except Exception as e: log(f"loud cover {n} for {p.get('id')}: its picture was made but not kept ({scrub(e)[:120]})", "WARN", p.get("id"))
    try: CF._back_in(p)
    except Exception: pass
    faults, facts = measure(path, idea=idea)
    if mend_by_code(path, faults):
        faults, facts = measure(path, idea=idea)
        try: SF._store(p, part, wd, [fname], {"key": n, "idea": idea, "fault": fault})
        except Exception as e: log(f"loud cover {n} for {p.get('id')}: its mended picture was not kept ({scrub(e)[:120]})", "WARN", p.get("id"))
    return {"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}


def mend_by_code(path, faults):
    """K83: shape, brightness and colour are put right on the file itself, for nothing. True = the file was changed."""
    codes = {code for code, _ in faults} & {"shape", "brightness", "colour"}
    if not codes: return False
    try:
        import numpy as np
        from PIL import Image, ImageEnhance
        im = Image.open(path).convert("RGB")
        if "shape" in codes:
            w, h = im.size
            if w * 9 > h * 16: nw = h * 16 // 9; im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
            else: nh = w * 9 // 16; im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
        if "brightness" in codes:
            mean = float(np.asarray(im.resize((160, 90)), float).mean()) / 255.0
            to = (REF_BRIGHTNESS_MIN + 8 if mean * 255 < REF_BRIGHTNESS_MIN else REF_BRIGHTNESS_MAX - 8) / 255.0
            if 0.0 < mean < 1.0:      # a gamma curve: black stays black and white stays white
                g = float(np.clip(np.log(to) / np.log(mean), 0.4, 2.5)); im = im.point([round(255 * (i / 255.0) ** g) for i in range(256)] * 3)
        if "colour" in codes:
            sat = float(np.asarray(im.resize((160, 90)).convert("HSV"), float)[..., 1].mean()) / 255.0
            if sat > 0.02: im = ImageEnhance.Color(im).enhance(min(2.5, (REF_MEAN_SATURATION + 0.05) / sat))
        im.save(path, "JPEG", quality=92)
        return True
    except Exception as e:
        log(f"a loud cover could not be mended by code ({scrub(e)[:100]})", "WARN"); return False


def _buy_one(p, script, wd, ref, n, idea, part, fname, fault="", skip_pays=False, now=False):
    """One loud picture bought through the sellers' door inside the film's purse and kept at once: (candidate or None, money stopped)."""
    from whatifs import comicfilm as CF, sellers as SL, setfilm as SF
    path = os.path.join(wd, fname)
    slot = f"{p.get('id') or ''}|loud|{part}"
    use_later = not now and SL.pic_later_active(slot, p)      # now: nobody waits for a half-price order
    try: fine = not (use_later and SL.pic_known(slot)) and part not in (p.get("loud_paid") or []) and _fine(p, slot, part, order(idea, script, fault), path, _refs(script, ref))
    except SL.Unsettled as e:
        _lose(p, part); return {"n": n, "idea": idea, "path": path, "part": part, "faults": [("lost", f"paid for, but no file came: not bought again ({scrub(e)[:100]})")], "facts": {}}, False
    if fine:
        p.setdefault("loud_paid", []).append(part); return _kept(p, wd, n, idea, part, fname, path, fault), False
    if not skip_pays and not (use_later and SL.pic_known(slot)):
        p["loud_buying"] = True      # its gate counts the pictures still planned after this one, not this one twice
        try:
            CF._pays(p, f"the loud cover {n}" + (" again" if fault else ""), CF.picture_inr(), "check")
        except Exception as e:
            log(f"loud cover {n} for {p.get('id')}: no picture is bought ({scrub(e)[:140]})", "WARN", p.get("id")); return None, True
        finally:
            p.pop("loud_buying", None)
    if use_later:
        try:
            SL.picture_later(WIDE_KIND, order(idea, script, fault), p["id"], path, name=part, refs=_refs(script, ref),
                             slot=slot, p=p, before_full=lambda: CF._sent(p, part))
        except SL.PictureLater:
            raise
        except Exception as e:
            try: CF._back_in(p)
            except Exception: pass
            return {"n": n, "idea": idea, "path": path, "part": part, "faults": [("seller", f"the picture maker gave no loud cover ({scrub(e)[:140]})")], "facts": {}}, False
        paid = p.setdefault("loud_paid", [])
        if part not in paid: paid.append(part)
    else:
        paid = p.setdefault("loud_paid", [])
        if part not in paid: paid.append(part)
        CF._sent(p, part)      # said first: a job killed in the buy never pays this picture twice
        try:
            SL.buy(WIDE_KIND, order(idea, script, fault), p["id"], path, refs=_refs(script, ref))
        except Exception as e:
            try: CF._back_in(p)
            except Exception: pass
            if isinstance(e, (SL.Unsettled, SL.Refused)): _lose(p, part)      # billed: a later visit does not order it again
            return {"n": n, "idea": idea, "path": path, "part": part, "faults": [("seller", f"the picture maker gave no loud cover ({scrub(e)[:140]})")], "facts": {}}, False
    return _kept(p, wd, n, idea, part, fname, path, fault), False


class Again(SPL_WAITS):
    """The ideas call gave nothing: the film waits and the call is made once more at its next visit."""


def make(p, script, wd, ref=None):
    """The first three ideas bought and looked at; while three differing pictures (two where the money cut the third) have not passed, one more at a time, then second tries, each looked at before the next is bought. Each idea bought once (kept ones from an earlier job are not bought again, one a killed job paid for and did not keep is lost), measured, looked at together once, and failed pictures retried once each while RETRY_MOST lasts. -> candidates [{n, idea, path, faults, facts}]."""
    from whatifs import comicfilm as CF, setfilm as SF, tellkind as TK
    os.makedirs(wd, exist_ok=True)
    script = dict(script or {}, title=(p or {}).get("title") or (script or {}).get("title") or "")
    p.pop("loud_buying", None); p.pop("loud_asking", None)      # marks of a gate a killed job was in
    rows = _kept_rows(p); out = str(p.get("out") or ""); lost = list(p.get("loud_lost") or [])
    if out == "loudideas" and "loudideas" not in rows and not os.path.isfile(os.path.join(wd, "loudideas.json")) and not p.get("loud_ideas"):
        p["loud_ideas_lost"] = True
        try: CF._back_in(p)
        except Exception: pass
        log(f"loud cover ideas for {p.get('id')}: paid by a job that ended and not kept: they are not asked again, the painted cover goes", "WARN", p.get("id"))
    elif out.startswith("loudcover"):
        if out not in rows and out not in lost: lost.append(out); p["loud_lost"] = lost
        try: CF._back_in(p)
        except Exception: pass
        if out in lost and out not in rows:
            log(f"loud cover {out} for {p.get('id')}: paid by a job that was killed and not kept: it is not bought again", "WARN", p.get("id"))
    ideas_list = p.get("loud_ideas") if isinstance(p.get("loud_ideas"), list) else []
    if not ideas_list and os.path.isfile(os.path.join(wd, "loudideas.json")):
        try:
            with open(os.path.join(wd, "loudideas.json"), encoding="utf-8") as f: kept = json.load(f)
            ideas_list = kept.get("ideas") if isinstance(kept, dict) else kept
        except Exception: ideas_list = []
    sec = float(p.get("seconds") or CF.ORDER_S[1])
    if CF._loud_n(p) > CF.LOUD_LEAST and not p.get("door") and not p.get("loud_paid") and not CF._loud_ordered(p) and CF._had(p["id"]) + CF._loud_left_inr(p) + (0.0 if CF._door_asked(p) else CF.door_least_inr(sec)) > CF.stop(p, "check") + 1e-9:      # RULES 24: a door's look already asked (and paid) for these bytes is not held a second time
        p.setdefault("flags", {})["loud"] = CF.LOUD_LEAST      # the third yields before the door's look is left too little; the two never do
        CF._left_out(p, "third loud cover")
    if not ideas_list and not p.get("loud_ideas_lost"):
        try:
            p["loud_asking"] = True
            try: CF._pays(p, "the loud cover ideas", IDEAS_INR, "check")
            finally: p.pop("loud_asking", None)
        except Exception as e:
            log(f"loud cover ideas for {p.get('id')}: no writer call is made ({scrub(e)[:140]})", "WARN", p.get("id")); return []
        CF._sent(p, "loudideas")
        try: ideas_list = ideas(p, script, wd)
        except Exception as e:
            _call_failed(p); log(f"loud cover ideas for {p.get('id')}: the story writer gave nothing ({scrub(e)[:140]})", "WARN", p.get("id")); ideas_list = []
        if ideas_list:
            p["loud_ideas"] = ideas_list
            with open(os.path.join(wd, "loudideas.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"ideas": ideas_list}, f)
            try: SF._store(p, "loudideas", wd, ["loudideas.json"], {"n": len(ideas_list)})
            except Exception as e: log(f"loud cover ideas for {p.get('id')}: kept here but not in Drive ({scrub(e)[:120]})", "WARN", p.get("id"))
        elif p.pop("loud_ideas_failed", None) and not p.get("loud_ideas_again"): p["loud_ideas_again"] = True
        else: p["loud_ideas_lost"] = True
        try: CF._back_in(p)
        except Exception: pass
        p.pop("loud_ideas_failed", None)
        if not ideas_list and not p.get("loud_ideas_lost"): raise Again(f"the thumbnail ideas of {p.get('id')} were not given: asked again at the next visit")
    if not ideas_list: return []
    if k := TK.of(script.get("paper")): p["tell_kind"] = k      # whose film it is (tellkind.one)
    if kind_of(script) == "LOVE": ideas_list = [dict(x, lovers=True) for x in ideas_list]
    from whatifs import kit3d as KT
    if KT.is_kit(script) and S("KIT_COVER_ON", bool) and (made := _kit_made(p, script, wd, ideas_list)): return made      # none drawn: the painter, as the last way back, with a near shot of the same person      # a 3D film: its covers come out of its own picture, no painter is paid
    ref = _ref(p, script, wd, ref)
    from whatifs import paintfilm as PF
    if not ref and PF.on(): log(f"loud covers for {p.get('id')}: no picture of our own people to attach, so none is bought: a stranger's hand would paint them", "WARN", p.get("id")); return []
    candidates, money_stop = [], False
    def one(n, idea, skip_pays=False):      # this idea's picture: the kept one, or bought now; True = money stopped
        part, fname, path = f"loudcover{n}", f"loud{n}.jpg", os.path.join(wd, f"loud{n}.jpg")
        if part in lost:
            candidates.append({"n": n, "idea": idea, "path": path, "part": part,
                               "faults": [("lost", "paid by a job that ended and not kept: not bought again")], "facts": {}}); return False
        if os.path.isfile(path) and (part in rows or part in (p.get("loud_paid") or [])):
            faults, facts = measure(path, idea=idea)
            candidates.append({"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}); return False
        cand, stop = _buy_one(p, script, wd, ref, n, idea, part, fname, **({"skip_pays": True} if skip_pays else {}))
        if cand is not None: candidates.append(cand)
        return stop
    silent = []      # JOB K21: a look nobody answered
    def look(some, name):
        if _vision([c for c in some if os.path.isfile(c["path"]) and not any(code == "seller" for code, _ in c["faults"])], wd, p, name, script) is False: silent.append(name)
        else: p["loud_looked"] = True
    def plan():      # the film's money gate may cut the third picture; never under two. Asked anew: a gate may cut it at any buy
        try: n = int((p.get("flags") or {}).get("loud"))
        except Exception: return FIRST
        return max(2, min(FIRST, n))
    planned = plan()
    batch_SL = None
    if S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as _SL
        ep_ = str(p.get("id") or "")
        any_known = any(_SL.pic_known(f"{ep_}|loud|loudcover{n}{suf}") for n in range(1, len(ideas_list) + 1) for suf in ("", "b"))
        if any_known or _SL.picture_later_on(p):
            batch_SL = _SL
    if batch_SL is not None:
        SL = batch_SL; ep_ = str(p.get("id") or ""); waiting, to_order = [], []
        for n, idea in enumerate(ideas_list[:planned], 1):
            part, fname, path = f"loudcover{n}", f"loud{n}.jpg", os.path.join(wd, f"loud{n}.jpg")
            if part in lost:
                candidates.append({"n": n, "idea": idea, "path": path, "part": part,
                                   "faults": [("lost", "paid by a job that ended and not kept: not bought again")], "facts": {}}); continue
            if os.path.isfile(path) and (part in rows or part in (p.get("loud_paid") or [])):
                faults, facts = measure(path, idea=idea)
                candidates.append({"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}); continue
            if SL.pic_known(f"{ep_}|loud|{part}"):
                try: one(n, idea, skip_pays=True)
                except SL.PictureLater as x: waiting.append(x)
            else:
                to_order.append((n, idea, part, fname, ""))
        if to_order:
            price = CF.picture_inr() * (0.5 if CF.half_picture_on(p) else 1.0)
            try:
                p["loud_buying"] = len(to_order)      # in this gate's need, so not also in what is still to come
                if plan() > CF.LOUD_LEAST and not CF._fits(p, len(to_order) * price, "check"):      # the third falls first, and is then not ordered
                    p.setdefault("flags", {})["loud"] = CF.LOUD_LEAST
                    CF._left_out(p, "third loud cover")
                to_order = [x for x in to_order if x[0] <= plan()]
                p["loud_buying"] = len(to_order)
                if to_order: CF._pays(p, f"{len(to_order)} loud covers", len(to_order) * price, "check")
            except Exception as e:
                log(f"loud covers for {p.get('id')}: no pictures are bought ({scrub(e)[:140]})", "WARN", p.get("id")); money_stop = True; to_order = []
            finally:
                p.pop("loud_buying", None)
            for n, idea, part, fname, fault in to_order:
                try: one(n, idea, skip_pays=True)
                except SL.PictureLater as x: waiting.append(x)
        if candidates:
            look(candidates, "loud_sheet.jpg")
        if waiting:
            raise SL.PictureLater(f"{len(waiting)} loud cover orders out")
    else:
        for n, idea in enumerate(ideas_list[:planned], 1):
            if n > plan(): break      # the third fell at an earlier gate
            money_stop = one(n, idea)
            if money_stop: break
        look(candidates, "loud_sheet.jpg")
    planned = plan()
    for n, idea in enumerate(ideas_list[FIRST:], FIRST + 1):
        if money_stop or silent or planned < FIRST or _three(candidates, noted=True) or CF.second_telling(p): break      # cut to two: no fourth or fifth picture is bought in its place
        before = len(candidates)
        if batch_SL is not None:
            try: money_stop = one(n, idea)
            except batch_SL.PictureLater as x: raise batch_SL.PictureLater(f"1 loud cover order out") from x
        else:
            money_stop = one(n, idea)
        look(candidates[before:], f"loud_sheet{n}.jpg")
    retries, retry_wait, retry_order = 0, [], []
    def seen_again(at, c, rc): look([rc], f"loud_sheet{c['n']}b.jpg"); candidates[at] = _better(c, rc)
    for at, c in enumerate(list(candidates)):
        if retries >= RETRY_MOST or money_stop or (_three if planned >= FIRST else _two)(candidates): break
        if CF.second_telling(p) and c["n"] >= 2: continue      # third to give way: the second thumbnail gets no extra try (both first pictures are bought)
        if _clean(c) or any(code in ("seller", "lost", "look") for code, _ in c["faults"]): continue      # an unseen picture has no fault to mend
        if all(code in PETTY and code not in BY_CODE for code, _ in c["faults"]): continue      # K83: a petty fault is a note
        retries += 1
        if any(code == "child" for code, _ in c["faults"]): c = dict(c, idea=dict(_bare(c["idea"]), alone=True, other="", situation="one of the two is alone and longs for the other", moment="one of the two is alone and longs for the other"))
        part, fname, path = f"loudcover{c['n']}b", f"loud{c['n']}b.jpg", os.path.join(wd, f"loud{c['n']}b.jpg")
        fault = "; ".join(why for _, why in c["faults"])
        if part in lost: continue
        if os.path.isfile(path) and (part in rows or part in (p.get("loud_paid") or [])):
            faults, facts = measure(path, idea=c["idea"])
            rc = {"n": c["n"], "idea": c["idea"], "path": path, "part": part, "faults": faults, "facts": facts}
            seen_again(at, c, rc); continue
        if batch_SL is not None:
            ep_ = str(p.get("id") or "")
            if batch_SL.pic_known(f"{ep_}|loud|{part}"):
                try: rc, money_stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault, skip_pays=True)
                except batch_SL.PictureLater as x: retry_wait.append(x); continue
                if rc is not None: seen_again(at, c, rc)
            else:
                retry_order.append((at, c, part, fname, fault))
            continue
        rc, money_stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault)
        if rc is None: break
        seen_again(at, c, rc)
    if retry_order:
        try:
            CF._pays(p, f"{len(retry_order)} loud covers again", len(retry_order) * CF.picture_inr() * (0.5 if CF.half_picture_on(p) else 1.0), "check")
        except Exception as e:
            log(f"loud cover retries for {p.get('id')}: no pictures are bought ({scrub(e)[:140]})", "WARN", p.get("id")); retry_order = []
        for at, c, part, fname, fault in retry_order:
            try: rc, _stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault, skip_pays=True)
            except batch_SL.PictureLater as x: retry_wait.append(x); continue
            if rc is not None: seen_again(at, c, rc)
    if retry_wait:
        raise batch_SL.PictureLater(f"{len(retry_wait)} loud cover orders out")
    if silent and not p.get("loud_look_waited"):      # JOB K21: pick() lets the film wait for this look, once, before it throws unseen pictures away
        p["loud_look_waited"] = True
        for c in candidates: c["wait"] = True
    return candidates


KIT_STOPS = ("read", "look", "words", "writing", "indecent", "gore", "politics", "child")      # of a cover drawn from the 3D film only these keep it back: what the look says about a painter's hand cannot be repainted
def _kit_made(p, script, wd, ideas_list):
    """Every idea as a cover of the film's own figures (kit3d.cover): its moment, its word. Measured and looked at like a bought one; the rest of the look's words are notes, and its grade still chooses."""
    from whatifs import kit3d as KT
    with open(os.path.join(wd, "voice.json"), encoding="utf-8") as f: v = json.load(f)
    W, lines = v["clock"].get("words") or [], v["clock"].get("lines") or []; spare = KT.strong(script, v, len(ideas_list)); out = []
    for n, idea in enumerate(ideas_list, 1):
        i, at = idea.get("from_line"), idea.get("at_s")
        t = float(at) if isinstance(at, (int, float)) and not isinstance(at, bool) else float(W[int(lines[i]["first"])]["t0"]) + 0.4 if isinstance(i, int) and 0 <= i < len(lines) else spare[(n - 1) % len(spare)]
        path = os.path.join(wd, f"loud{n}.jpg")
        try: KT.cover(script, v, min(t, float(v["seconds"]) - 0.1), str(idea.get("word") or idea.get("bubble") or idea.get("sign") or ""), path)
        except Exception as e: log(f"loud cover {n} for {p.get('id')}: not drawn from the 3D film ({scrub(e)[:140]})", "WARN", p.get("id")); continue
        faults, facts = measure(path, idea=idea); out.append({"n": n, "idea": idea, "path": path, "part": f"loudcover{n}", "faults": faults, "facts": facts})
    _vision(out, wd, p, "loud_sheet.jpg", script)
    for c in out: c["notes"] = list(c["faults"]); c["faults"] = [x for x in c["faults"] if x[0] in KIT_STOPS]
    return out


def _differ(a, b):
    ia, ib = a.get("idea") or {}, b.get("idea") or {}
    return int(ia.get("from_line") != ib.get("from_line") or _ascii(ia.get("moment")).lower() != _ascii(ib.get("moment")).lower()) + int(_ascii(ia.get("thing_giant")).lower() != _ascii(ib.get("thing_giant")).lower())


def _colour_only(c):      # the phone-size colour fault and a busy stamp corner: one more try, then only a note (R-K8)
    return bool(c.get("faults")) and all(code in NOTED for code, _ in c["faults"])


def _clean(c):
    """Nothing is wrong with it, or only what is noted and buys nothing (SOFT)."""
    return all(code in SOFT for code, _ in c.get("faults") or ())


def _better(c, again):
    """Of a picture and its second try the one that stays: the first where it only carries notes and the second may not go up."""
    ok = lambda x: _clean(x) or _colour_only(x)
    return c if ok(c) and not ok(again) else again


def _two(candidates, noted=False):
    """Do two passing pictures that differ lie here already? Then nothing more is bought. noted: a colour fault alone counts as passing."""
    ok = [c for c in candidates if (_clean(c) or (noted and _colour_only(c))) and os.path.isfile(str(c.get("path")))]
    return any(_differ(a, b) > 0 for i, a in enumerate(ok) for b in ok[i + 1:])


def _three(candidates, noted=False):
    """19: do three passing pictures, each differing from the others, lie here already?"""
    ok = [c for c in candidates if (_clean(c) or (noted and _colour_only(c))) and os.path.isfile(str(c.get("path")))]
    return any(_differ(a, b) and _differ(a, c) and _differ(b, c) for a, b, c in itertools.combinations(ok, 3))


def _vivid(c):
    f = c.get("facts") or {}
    try: return float(f.get("saturation") or 0)      # not the light: a dark rich picture is no worse (30 Dec 2026)
    except (TypeError, ValueError): return 0.0


def _strong(c):      # K30: a picture without a fault first, then the look's grade at phone size (none given = 5), brightness only between equals
    g = (c.get("facts") or {}).get("pull"); return (_clean(c), 5.0 if g is None else g, not c.get("faults"), _vivid(c))


def _resize_under(path, out):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if im.size != SIZE:
        w, h = im.size; target = SIZE[0] / SIZE[1]
        if w / h > target:
            nw = int(h * target); x = (w - nw) // 2; im = im.crop((x, 0, x + nw, h))
        else:
            nh = int(w / target); y = (h - nh) // 2; im = im.crop((0, y, w, y + nh))
        im = im.resize(SIZE, Image.LANCZOS)
    for quality in (90, 80, 70, 60):
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=quality)
        if len(buf.getvalue()) < 2 * 1024 * 1024:
            with open(out, "wb") as f: f.write(buf.getvalue())
            return out
    im.save(out, quality=50)
    return out


def _at_second(c):
    v = (c.get("idea") or {}).get("at_s")
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def pick(candidates, wd=None, fid=None, p=None):
    """The passing candidate the look finds strongest at phone size (between equals the more colourful) and the one that differs most from it (another moment, another thing_giant) as cover1.jpg/cover2.jpg, 1280x720 and under 2 MB, their ideas and words noted on the film's comicclick row. One passing: [cover1.jpg]; none that differ: the strongest one; none passing: []."""
    from whatifs import clickrules as CK, filmlaws as FL
    candidates = [c for c in (candidates or []) if isinstance(c, dict)]
    fid = fid or (p or {}).get("id") or next((c.get("fid") for c in candidates if c.get("fid")), None)
    wd = wd or (os.path.dirname(str(candidates[0].get("path") or "")) if candidates else ".")
    passing = [c for c in candidates if _clean(c) and c.get("path") and os.path.isfile(str(c["path"]))]
    if len(passing) < 2:      # a colour fault left after its one more try is a note: such a picture may fill the empty place
        passing += [c for c in candidates if not _clean(c) and _colour_only(c) and os.path.isfile(str(c.get("path") or ""))]
    if not passing:
        if any(c.get("wait") for c in candidates):      # paid and unseen: the next job has them looked at
            from whatifs import models as M
            raise M.BatchLater("the loud covers wait to be looked at: the next job asks again")
        return []
    early = [c for c in passing if _at_second(c) is not None and _at_second(c) <= 10.0 + 1e-6] if FL.click_kept_on() else []
    middle = [c for c in passing if _at_second(c) is not None and _at_second(c) <= 30.0 + 1e-6] if FL.click_kept_on() else []
    first = max(early or middle or passing, key=_strong)      # the one that goes out
    def best_other(pool):
        fit = [c for c in pool if _differ(first, c) > 0]
        return max(fit, key=lambda c: (_clean(c), _differ(first, c), *_strong(c)[1:]), default=None)
    others = [c for c in passing if c is not first]
    second = (best_other([c for c in others if _at_second(c) is not None and _at_second(c) <= 30.0 + 1e-6]) if early or middle else None) or best_other(others)
    chosen = [first] + ([second] if second else [])
    if not (early or middle) and FL.click_kept_on():
        at = _at_second(first)
        if at is not None:
            log(f"loud covers for {fid}: no cover scene starts by second 30; thumbnail one comes at {at:.1f} s", "WARN", fid)
    sent = [c for c in passing if (c.get("idea") or {}).get("send")]
    if sent and not any((c.get("idea") or {}).get("send") for c in chosen):      # V1: one of the two thumbnails is built on the send-on moment
        chosen = chosen[:1] + [max(sent, key=_strong)]
    if noted := sorted({code for c in chosen for code, _ in c.get("faults") or ()}): log(f"loud covers for {fid}: noted, the picture goes: {', '.join(noted)}", "WARN", fid)
    os.makedirs(wd, exist_ok=True)
    out = []
    for k, c in enumerate(chosen, 1):
        f = os.path.join(wd, f"cover{k}.jpg"); _resize_under(c["path"], f); out.append(f); _quieter(c, f, wd)
    spare = max((c for c in passing if all(c is not x and _differ(c, x) for x in chosen)), key=_strong, default=None); f3 = os.path.join(wd, "cover3.jpg")      # 19: a third, unlike both, is on his card and day two may show it
    if spare: _resize_under(spare["path"], f3)
    elif os.path.isfile(f3): os.replace(f3, os.path.join(wd, "cover3_before.jpg"))
    if fid:
        def feat(c):
            idea = c.get("idea") or {}; facts = c.get("facts") or {}
            out = {"n": c.get("n"), "moment": idea.get("moment"), "thing_giant": idea.get("thing_giant"), "word": idea.get("word") or "",
                   "from_line": idea.get("from_line"), "brightness": facts.get("brightness"), "saturation": facts.get("saturation")}
            if "at_s" in idea: out["at_s"] = idea.get("at_s")
            if idea.get("word") and idea.get("colour"): out["colour"] = idea["colour"]
            return out
        try: CK.note(fid, cover3=feat(spare) if spare else {}, loud_covers=[feat(c) for c in chosen], loud_chosen=[c.get("n") for c in chosen],
                     loud_ideas=[c.get("idea") for c in candidates if isinstance(c.get("idea"), dict)])
        except Exception as e: log(f"loud covers for {fid}: their row was not noted ({scrub(e)[:120]})", "WARN", fid)
    return out


def _slug(idea):
    """The word that stands on a cover, for its file's name: two covers are never mixed up."""
    i = idea or {}; return re.sub(r"[^a-z0-9]+", "-", str(i.get("word") or i.get("bubble") or i.get("sign") or "").lower()).strip("-")[:24] or "no-word"


def _quieter(c, f, wd):
    """Beside a chosen cover with too many small things its quieter version, made by our own code (coverquiet): quiet_<n>_<its word>.jpg, for the shelf to choose between the two. An old one is renamed."""
    import glob
    for old in glob.glob(os.path.join(wd, f"quiet_{c.get('n')}_*.jpg")):
        if not old.endswith("_before.jpg"): os.replace(old, old[:-4] + "_before.jpg")
    q = os.path.join(wd, f"quiet_{c.get('n')}_{_slug(c.get('idea'))}.jpg")
    if any(code == "busy" for code, _ in c.get("faults") or ()):
        from whatifs import coverquiet as CQ
        i = c.get("idea") or {}; CQ.cover(f, (c.get("facts") or {}).get("at"), q, word=bool(i.get("word") or i.get("bubble") or i.get("sign")))


def beside(wd):
    """What is stored beside the two covers: the third for day two, and of a cover that was made quieter the version that did not go up."""
    import glob
    return third(wd) + [f for pat in ("quiet_*.jpg", "plain_*.jpg") for f in sorted(glob.glob(os.path.join(str(wd), pat))) if not f.endswith("_before.jpg")]


def third(wd):
    """The third cover kept for day two, as a list to put beside the two that are stored."""
    f = os.path.join(str(wd), "cover3.jpg"); return [f] if os.path.isfile(f) else []


# ------------------------------------------------------------------ what our own viewers clicked (1 Jan 2027)
def our_covers(most, but=None):
    """The covers our last public long films went up with, newest first: [{moment, word, colour, rate}]; the rate (0 to 1) counts only the days that cover stood there, and is None under LEARN_SHOWN showings. [] when nothing is there or it cannot be read."""
    from whatifs import clickrules as CK
    from whatifs.core import store
    try:
        films = sorted(((str(d.get("posted")), str(d.get("vid")), d) for i, d in CK._rows() if i != str(but or "") and d.get("vid") and d.get("posted") and (d.get("loud_covers") or [{}])[0].get("moment")), key=lambda x: x[0], reverse=True)[:most]
        reach = store().rows("Reach") if films else []; out = []
        for _at, vid, d in films:
            c = d["loud_covers"][0]; until = min((str(x.get("at"))[:10] for x in d.get("changes") or [] if isinstance(x, dict) and x.get("at")), default="9999")
            days = [(float(r.get("impressions") or 0), float(r.get("ctr") or 0)) for r in reach if str(r.get("video_id") or "") == vid and str(r.get("date") or "")[:10] < until]; shown = sum(n for n, _r in days)
            out.append({"moment": _ascii(c["moment"], 200), "word": _ascii(c.get("word"), 40), "colour": _ascii(c.get("colour"), 60), "rate": sum(n * r for n, r in days) / shown if shown >= LEARN_SHOWN else None})
        return out
    except Exception as e: log(f"our last covers could not be read ({scrub(e)[:120]}): the new one is made without them", "WARN"); return []


def _told(covers):
    return "\n".join(f"{i}. {c['moment']}; word: {c['word'] or 'none'}" + (f" in {c['colour']}" if c["colour"] else "") + (f"; {c['rate'] * 100:.1f} of 100 clicked" if c["rate"] is not None else "") for i, c in enumerate(covers, 1))


# ------------------------------------------------------------------ the shelf (1 Jan 2027): the better of the two goes up (besidehit.shelf)
SHELF_FAULT = "nobody taps it beside real thumbnails: show one person calm and one person shocked, both faces plain at phone size, at the moment BEFORE it is decided"


def _may_lead(row, said):
    """May the second cover go up first? Not where its scene comes after second 30 while the first's comes before; one that comes after second 10 while the first's does not only by a clear win: he taps it and not the first (the promise is seen early, law 16)."""
    from whatifs import filmlaws as FL
    if not FL.click_kept_on(): return True
    got = row.get("loud_covers") or []; at = [c.get("at_s") if isinstance(c, dict) else None for c in got]
    if len(at) != 2 or not all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in at): return True
    if at[1] <= max(10.0, at[0]) + 1e-6: return True
    return at[1] <= 30.0 + 1e-6 and (at[0] > 10.0 + 1e-6 or said[1]["place"] is not None and said[0]["place"] is None)


def _put(covers, fid, files, feats, chosen, order=None):
    """The two files as cover one and two, and the film's row told what each is made of."""
    from whatifs import clickrules as CK
    held = []
    for f in files:
        with open(f, "rb") as h: held.append(h.read())
    CK.note(fid, **({"loud_covers": feats, "loud_chosen": chosen} if feats else {}), **({"order": order} if order else {}))
    for f, data in zip(covers, held):
        with open(f, "wb") as h: h.write(data)


def _first_is(order, words):
    """READ3: the words of each cover once a new one goes first and the old first becomes the second: what the film's row says of them follows the pictures. None = the row names no words."""
    return {**order, "a": {"words": words}, "b": order["a"]} if isinstance(order, dict) and order.get("a") else None


def _quiet_ones(wd, covers, chosen):
    """[(which of the two covers, its number, its quieter version)]: each cover that has one."""
    import glob
    out = []
    for i, n in enumerate(chosen[:len(covers)]):
        q = next((f for f in sorted(glob.glob(os.path.join(wd, f"quiet_{n}_*.jpg"))) if not f.endswith("_before.jpg")), "")
        if q: out.append((i, n, q))
    return out


def _take_quiet(wd, covers, quiet, got):
    """Of a plain and a quiet version the one that did better on the same board goes up, in doubt the plain one; the other is kept beside it (plain_<n>_<its word>.jpg). Changes got["said"]; {n: which one goes up}."""
    from whatifs import besidehit as BH
    out = {}
    for (i, n, q), seen in zip(quiet, got["more"]):
        out[n] = "plain"
        if BH.shelf_score(seen) > BH.shelf_score(got["said"][i]): shutil.copyfile(covers[i], os.path.join(wd, "plain_" + os.path.basename(q)[len("quiet_"):])); os.replace(q, covers[i]); got["said"][i] = seen; out[n] = "quiet"
    if out: got["best"] = 1 if BH.shelf_score(got["said"][1]) > BH.shelf_score(got["said"][0]) else 0
    return out


def _again_once(p, script, wd, numbers):
    """The cover step told once what the shelf showed: one second try of the first of these ideas that had none, inside RETRY_MOST and the film's own money, bought at once (no film waits for it). Its candidate when it passes its look, else None."""
    if isinstance((script or {}).get("kit3d"), dict) and S("KIT_COVER_ON", bool): return None      # a 3D film buys no painted cover, also not for the shelf
    from whatifs import comicfilm as CF, paintfilm as PF, storyrun as STR, tellkind as TK
    ideas_list = p.get("loud_ideas") or []; paid, lost = list(p.get("loud_paid") or []), list(p.get("loud_lost") or [])
    part = str(p.get("shelf_again") or ""); bought = bool(part)      # a job that died after this buy finds its picture
    if not bought:
        tried = {x for x in paid + lost if str(x).endswith("b")}
        part = next((f"loudcover{n}b" for n in numbers if isinstance(n, int) and 0 < n <= len(ideas_list) and f"loudcover{n}b" not in tried), "")
        if not part or len(tried) >= RETRY_MOST or CF.second_telling(p) or not CF._optional(p, "a new cover after the shelf", CF.picture_inr() + 2 * STR.look_inr(), "check"): return None
    n = int(part[len("loudcover"):-1]); fname = f"loud{n}b.jpg"; path = os.path.join(wd, fname); idea = ideas_list[n - 1]
    if part in lost: return None
    script = dict(script or {}, title=p.get("title") or (script or {}).get("title") or "")
    if kind_of(script) == "LOVE": idea = dict(idea, lovers=True)
    if bought:
        if not os.path.isfile(path): return None
        faults, facts = measure(path, idea=idea); c = {"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}
    else:
        ref = _ref(p, script, wd, PF._main_face_ref(script, wd) if PF.is_painted(script) else None)
        if not ref and PF.on(): return None
        p["shelf_again"] = part; CF._keep(p)
        c, _stop = _buy_one(p, script, wd, ref, n, idea, part, fname, SHELF_FAULT, now=True)
    if c is None or c["faults"] and not _colour_only(c): return None
    if k := TK.of(script.get("paper")): p["tell_kind"] = k
    _vision([c], wd, p, f"loud_sheet{n}b.jpg", script)
    return c if not c["faults"] or _colour_only(c) else None


STILL_MORE = 1      # JOB 119 (4): when the loud covers failed and the shelf taps neither still, so many more stills of the film are shown to it, one look each (STR.look_inr)

def _next_still(p, script, wd, others, first):
    """JOB 119 (4): the next strong still of a painted film (paintfilm.still_cover, the shots after the first two), one shelf look each inside the film's own money; (file, what the shelf saw)
    of the first that is tapped and does better than the cover now first, else None. Only for a film whose loud covers failed (p["cover_stills"])."""
    from whatifs import besidehit as BH, comicfilm as CF, governor as G, paintfilm as PF, storyrun as STR
    for k in range(int(getattr(CF, "COVERS", 2)), int(getattr(CF, "COVERS", 2)) + STILL_MORE):
        need = STR.look_inr()
        if not CF._optional(p, "one more still cover on the shelf", need, "check") or not G.extras_allowed(need, kind="film", ref=p.get("id"))[0]: return None
        try: f = _resize_under(PF.still_cover(p, script, wd, k), os.path.join(wd, f"cover_still{k + 1}.jpg"))
        except Exception as x: log(f"comic film {p.get('id')}: no more still could be drawn for the shelf ({scrub(x)[:120]})", "WARN", p.get("id")); return None
        seen = (BH.shelf_look(p, [f], others) or [None])[0]
        if seen and seen["place"] is not None and BH.shelf_score(seen) > BH.shelf_score(first): return f, seen
    return None


def shelved(p, script, wd, covers):
    """The film's two covers as they go up: looked at on one board among real ones of its own kind (besidehit.shelf), the better one first. Neither tapped = one new try told why, and it goes up only if it does better there. It never holds a film back: whatever fails, the covers stay as they were."""
    from whatifs import besidehit as BH, clickrules as CK, storyrun as STR
    fid = p.get("id")
    try:
        row = CK.row(fid); two = _quiet_ones(wd, covers, list(row.get("loud_chosen") or [])); got = BH.shelf(p, covers, more=[q for _i, _n, q in two])
        if not got: return covers
        quiet = _take_quiet(wd, covers, two, got); said = got["said"]; best = got["best"] if got["best"] == 0 or _may_lead(row, said) else 0
        feats, chosen, order = list(row.get("loud_covers") or []), list(row.get("loud_chosen") or []), row.get("order") or {}
        if best == 1:
            if len(feats) == 1: feats.append({})      # one loud picture and one that is not
            _put(covers, fid, covers[::-1], feats[::-1], chosen[::-1], {**order, "a": order["b"], "b": order["a"]} if order.get("a") and order.get("b") else None)
            feats, chosen, said = feats[::-1], chosen[::-1], said[::-1]
        new = None
        if all(x["place"] is None for x in said) and (c := _again_once(p, script, wd, chosen)):
            f = _resize_under(c["path"], os.path.join(wd, "cover_new.jpg")); again = BH.shelf_look(p, [f, *covers], got["others"]) if BH._may_pay(p, "its new cover beside real ones", STR.look_inr()) else None      # the new one beside the old two on one board
            if again and BH.shelf_score(again[0]) > max(map(BH.shelf_score, again[1:])):
                seen, said = again[0], again[1:]
                i = c["idea"]; new = {"n": c["n"], **{k: i.get(k) for k in ("moment", "thing_giant", "from_line")}, "word": i.get("word") or "", **({"at_s": i["at_s"]} if "at_s" in i else {})}
                if _may_lead({"loud_covers": [(feats or [{}])[0], new]}, [said[0], seen]):
                    if not third(wd) and len(feats) > 1 and feats[1].get("moment"): shutil.copyfile(covers[1], os.path.join(wd, "cover3.jpg")); CK.note(fid, cover3=feats[1])      # the one that gives way is kept for day two
                    _put(covers, fid, [f, covers[0]], [new, (feats or [{}])[0]], [c["n"], *chosen[:1]], _first_is(order, new["word"])); said = [seen, said[0]]
                else: new = None
        if new is None and p.get("cover_stills") and all(x["place"] is None for x in said) and (got_still := _next_still(p, script, wd, got["others"], said[0])):
            f, seen = got_still; _put(covers, fid, [f, covers[0]], [], [], _first_is(order, "")); said = [seen, said[0]]; new = {"still": True}      # JOB 119 (4): the stills went up untapped: the next strong still, tapped, goes first
        CK.note(fid, shelf={"swapped": best == 1, "new": bool(new), "said": said, **({"quiet": {str(n): v for n, v in quiet.items()}} if quiet else {})})
        log(f"comic film {fid}: on the shelf {'its new cover' if new else 'its second cover' if best else 'its first cover'} goes up ({'tapped' if said[0]['place'] is not None else 'not among the three tapped'})", "INFO", fid)
    except Exception as x: log(f"comic film {fid}: its covers were not looked at on the shelf ({scrub(x)[:160]}): the first goes up", "WARN", fid)
    return covers

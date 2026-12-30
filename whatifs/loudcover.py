"""THE LOUD COVER (27 Dec 2026): a long film's two covers are loud pictures bought once each from the story writer's ideas, measured and looked at together, the two that pass and differ most kept. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, io, json, os, re
from whatifs.core import S, log, scrub
from whatifs import direction as DIR, samplekinds as SK

WIDE_KIND = "pic_google_wide"      # the sellers' wide kind for a long film (samplekinds.KINDS; clickrules.PAINTED_KINDS["16:9"])
SIZE = (1280, 720)
REF_BRIGHTNESS_MIN, REF_BRIGHTNESS_MAX, REF_MEAN_SATURATION = 105.0, 190.0, 0.35      # the three reference numbers the measure holds a loud cover to
CALM_GRADIENT_MAX = 12.0      # mean neighbour difference in the lower right corner at most: calm there, the stamp's corner
RETRY_MOST = 2                # second tries in all for one film
AIR_MOST = 2                  # of the ideas' flying things only so many are ordered: with five the wonder was lost at phone size (30 Dec 2026, painted both ways)
NOTED = ("contrast", "corner")      # one more try, then only a note: 131 and 128 of 140 covers of our kind, the big hits among them, fail these two
IDEAS_INR = 14.0              # the one ideas call: about 5,000 words in, 2,500 out
FIRST = 3                     # ideas bought and looked at together before another is paid for
TEMPLATE = ("Create one image, 16:9 landscape: a YouTube thumbnail that EXPLODES off a phone screen, for our own cartoon film {TITLE}. "
            "Loudest picture in the whole feed. Nothing timid. Attached: our film. Take from it ONLY the person: {LOOKS}. "
            "Thick black ink outlines. THE MOMENT: {MOMENT}. {HERO} is gigantic and very close to us, seen from slightly below: head and shoulders fill the left half, head almost half the picture's height, {HERO_DOES}, {FACE}, eyes on us, five fingers on every hand. "
            "{OTHER}Hanging in the air all around: {AIR}, small and far behind; nothing else: the wonder is understood in half a second. {WORD_SENTENCE}"
            "LOOK: maximum colour: {COLOURS}, hot orange light behind, thick white glow line around the hero, radiating speed lines from the point of impact, sparks, dust. A night is BRIGHT too: electric blue, lit like a stage, no grey, no black areas. "
            "being_colour: {being_colour}. behind_colour: {behind_colour}. "
            "Behind it stands the opposite light and colour: warm against cold, dark against bright. "
            "Extreme wide-angle perspective, everything bursts towards us. Glossy, clean, funny, not ugly. Nothing important in the lower right corner. {WRITING} No logo, no frame.")
IDEAS_SYSTEM = "You invent loud YouTube thumbnails for our own cartoon film. The deed is seen before any word is read. Answer with JSON only."
FEELING = ("FIRST, BEFORE ANY IDEA, ask yourself about THIS film: a stranger flicks past; what does he secretly long for, envy, dread or burn to know that this film touches? "
           "Not the polite answer, the true one. It is another one in every film, so there is no fixed scene for it. Each idea makes him feel it in half a second, before he can think; say it in \"feeling\". "
           "The pull is in faces, in what is about to happen and in what he must know, NEVER in bare skin, a sexual pose or a body on show; love is between grown-ups only.\n")
LOOK_SYSTEM = "You compare loud cartoon thumbnails on one contact sheet. Answer with JSON only."
_STOP = frozenset("the and over under with from into above behind around while when then than this that have has are was were will would their there here what who whom into onto upon about after before between through".split())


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


def _look_of(person):
    if not isinstance(person, dict): return _ascii(person, 200)
    parts = []
    for k in ("looks", "look", "appearance", "words", "wears", "hair", "clothes", "habit", "want"):
        v = person.get(k)
        if isinstance(v, (list, tuple)): v = " ".join(str(x) for x in v)
        v = _ascii(v, 240)
        if v and v not in parts: parts.append(v)
    return ", ".join(parts)


def _hero_person(script):
    return _people(script)[0]


def _looks(script):
    hero = _hero_person(script)
    return _look_of(hero) or _ascii(hero.get("name") or "the hero", 120)


def _pronoun(script):
    hero = _hero_person(script); name = str(hero.get("name") or "").lower(); voice = str(hero.get("voice") or "").upper()
    if any(w in voice for w in ("SHE", "WOMAN", "GIRL")) or name in ("nina", "lady", "girl", "mum", "mother", "sister", "wife", "daughter"): return "She"
    if any(w in voice for w in ("HE", "MAN", "BOY")) or name in ("hero", "he", "you", "father", "brother", "son", "husband", "grubb", "boss", "driver", "doctor"): return "He"
    return "He/she"


def _power_and_price(p, script):
    paper = (script or {}).get("paper") or {}; plan = dict((p or {}).get("plan") or {}, **((script or {}).get("plan") or {}))
    bits = [paper.get("rule"), paper.get("bill"), (paper.get("gives_up") or {}).get("what") if isinstance(paper.get("gives_up"), dict) else "",
            plan.get("wish"), plan.get("engine")]
    for l in (script or {}).get("lines") or []:
        if l.get("power"): bits.append(l["power"])
    out = []
    for b in bits:
        b = _ascii(b, 400)
        if b and b not in out: out.append(b)
    return "; ".join(out) or _ascii(paper.get("carrier") or "the power of this film", 200)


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


def ideas(p, script, wd=None):
    """COVER_IDEAS loud ideas from one story_writer call: the title, the power and its price, the film's lines as seen, and the people's looks; a line that is not in the film and a word the title already says are taken out by code."""
    from whatifs import clickrules as CK, filmlaws as FL, models as M
    script = script or {}; title = _title(p, script); lines = script.get("lines") or []
    kept = FL.click_kept_on(); at = _idea_clock(wd, lines) if kept else []
    try: want = max(1, int(S("COVER_IDEAS", int)) or 5)
    except Exception: want = 5
    seen_lines = "\n".join(f"{i}: " + (f"at {at[i]:.1f} s: " if kept and i < len(at) else "") + _ascii(l.get('seen') or l.get('say') or '', 220) + (" [click]" if kept and l.get("click") else "")
                            for i, l in enumerate(lines))
    people = "\n".join(f"{_ascii(q.get('name'), 60)}: {_look_of(q) or _ascii(q.get('name'), 60)}" for q in _people(script))
    rules = ("a. what the power DID is seen before any word is read;\n"
             "b. at least three ideas show different moments;\n"
             "c. full force: the instant of the hit, the burst, the fall, never before or after, never people just standing;\n"
             "d. never what the film does not show (from_line must exist; code checks it);\n"
             "e. funny or breathtaking, never ugly, no blood, nobody ill;\n"
             "f. at least one idea without any word;\n"
             "g. the main being's colour and what stands behind it must be opposites in light and colour (warm against cold, dark against bright).\n")
    send = next((i for i, l in enumerate(lines) if isinstance(l, dict) and l.get("send")), None)      # V1: one of the two thumbnails is built on the send-on moment
    if send is not None:
        rules += f"i. THE SEND-ON MOMENT is line {send}: one idea, the strongest, is built on it (from_line {send}).\n"
    if kept:
        rules += "h. the first idea is the deed of the line marked click, or of a line that starts by second 10; at least three ideas start by second 30.\n"
    prompt = (f"TITLE: {title}\nTHE POWER AND ITS PRICE: {_power_and_price(p, script)}\n"
              f"THE PEOPLE (name: how they look):\n{people}\nTHE FILM'S LINES (number: what is seen):\n{seen_lines}\n\n"
              + FEELING + "THE RULES, IN THIS ORDER:\n" + rules + "\n"
              f"Answer ONLY with this JSON: {{\"ideas\": [{{\"feeling\": \"what the stranger feels at once\", \"moment\": \"the moment in a few words\", \"hero_does\": \"the hero in the deed\", \"hero_face\": \"the hero's face\", \"thing_giant\": \"the one thing, giant\", \"other\": \"a second person, or empty\", \"sky_and_colours\": \"sky and colours\", \"being_colour\": \"the main being's light and colour\", \"behind_colour\": \"what stands behind the main being, the opposite light and colour\", \"box\": [0.05, 0.1, 0.45, 0.9], \"word\": \"0 to 2 words, at most 10 letters, never a word of the title, or empty\", \"in_the_air\": [\"4 to 6 absurd things\"], \"from_line\": 0}}]}} "
              f"with exactly {want} ideas, strongest first: the one a thumb stops at.")
    from whatifs import firsttry as FT
    if said := FT.taught("cover"): prompt = f"{prompt}\n{said}"
    from whatifs import tellkind as TK
    if who := TK.viewer(script.get("paper")): prompt = f"{who}\nYour thumb stops only for what you came for.\n{prompt}"      # the cover is for the film's own viewer
    try: raw = M.ask("story_writer", DIR.head(IDEAS_SYSTEM), prompt, want_json=True, max_tokens=4000, temperature=1.0, episode=(p or {}).get("id"), fake_key="loud_cover")
    except Exception as e:
        log(f"loud cover ideas for {(p or {}).get('id')}: the story writer gave nothing ({scrub(e)[:140]})", "WARN", (p or {}).get("id")); return []
    if isinstance(raw, str):
        try: raw = M.parse_json(raw)
        except Exception: return []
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
        moment, does, face, thing = (_ascii(x.get(k), 240) for k in ("moment", "hero_does", "hero_face", "thing_giant"))
        if not all((moment, does, face, thing)): continue
        air = [_ascii(a, 120) for a in (x.get("in_the_air") or []) if _ascii(a, 120)][:6]
        if len(air) < 4: continue
        word = _ascii(x.get("word"), 60).upper().strip(" .!*")
        letters = sum(len(w) for w in re.findall(r"[A-Za-z0-9]+", word))
        if word and (len(word.split()) > 2 or letters > 10 or set(_words(word)) & bad_title): word = ""
        row = {"moment": moment, "hero_does": does, "hero_face": face, "thing_giant": thing,
               "other": _ascii(x.get("other"), 240), "sky_and_colours": _ascii(x.get("sky_and_colours"), 200) or "hot orange and electric blue",
               "word": word, "in_the_air": air, "from_line": i}
        being, behind = _ascii(x.get("being_colour"), 200), _ascii(x.get("behind_colour"), 200)
        if being: row["being_colour"] = being
        if feels := _ascii(x.get("feeling"), 160): row["feeling"] = feels
        if behind: row["behind_colour"] = behind
        if isinstance(x.get("box"), (list, tuple)) and len(x["box"]) == 4: row["box"] = list(x["box"])
        elif isinstance(x.get("layout"), dict): row["layout"] = json.loads(json.dumps(x.get("layout")))
        out.append(row)
    if out and all(x["word"] for x in out): out[0]["word"] = ""      # rule f, mended by code
    if kept and out:
        said = set()
        for w in _clock(wd, lines).get("words") or []:
            try:
                if float(w.get("t0", 0.0)) <= 30.0 + 1e-6: said.update(CK._words(w.get("w")))
            except (TypeError, ValueError): pass
        for x in out:
            x["at_s"] = round(float(at[x["from_line"]]), 3) if x["from_line"] < len(at) else 0.0
            if x["word"] and any(w not in said for w in _words(x["word"])): x["word"] = ""
        out.sort(key=lambda x: 0 if x["at_s"] <= 10.0 + 1e-6 else (1 if x["at_s"] <= 30.0 + 1e-6 else 2))
    if send is not None and out:
        got = next((x for x in out if x["from_line"] == send), None)
        if got is None:      # the writer left it out: the strongest idea is moved onto it, in the place of the weakest
            who = _ascii((DIR.moment(script.get("paper")) or {}).get("who") or lines[send].get("seen") or lines[send].get("say"), 240)
            got = dict(out[0], moment=who, hero_does=who, from_line=send, word="", **({"at_s": round(float(at[send]), 3)} if kept and send < len(at) else {}))
            out = out[:max(1, want - 1)]
        else:
            out.remove(got)
        out.insert(0, dict(got, send=True))      # bought first
    return out


def order(idea, script, fault=""):
    """The one order to the picture maker for one loud idea: TEMPLATE filled from the idea and the hero's look in the script."""
    script = script or {}; idea = idea or {}
    word = _ascii(idea.get("word"), 60).upper().strip(" .!*")
    other = _ascii(idea.get("other"), 240)
    vals = {"TITLE": _title(idea, script), "LOOKS": _ascii(idea.get("looks") or _looks(script), 300),
            "MOMENT": _ascii(idea.get("moment"), 300) + (f". WHOEVER SEES IT FEELS AT ONCE: {_ascii(idea.get('feeling'), 160).rstrip(' .')}" if idea.get("feeling") else ""), "HERO": _pronoun(script),
            "HERO_DOES": _ascii(idea.get("hero_does"), 300), "FACE": _ascii(idea.get("hero_face"), 200),
            "OTHER": f"{other}, very big, cut by the edge. " if other else "",
            "AIR": ", ".join(_ascii(a, 120) for a in (idea.get("in_the_air") or [])[:AIR_MOST]),
            "COLOURS": _ascii(idea.get("sky_and_colours"), 240) or "hot orange and electric blue",
            "being_colour": _ascii(idea.get("being_colour"), 200) or _ascii(idea.get("looks"), 200) or _ascii(_looks(script), 200) or "the main being in its strongest light and colour",
            "behind_colour": _ascii(idea.get("behind_colour"), 200) or _ascii(idea.get("sky_and_colours"), 200) or "the opposite light and colour",
            "WORD_SENTENCE": f"The word {word} is as large as the face and tilted. " if word else "",
            "WRITING": f"{word} is the only writing." if word else "No writing anywhere."}
    text = TEMPLATE
    for k, v in vals.items(): text = text.replace("{" + k + "}", " ".join(str(v).split()))
    if fault: text += f"\nFix this fault in the picture you make now: {_ascii(fault, 300)}."
    return text[:SK.text_most(WIDE_KIND)]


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
        if frac is None: frac = (1 / 3, 1 / 3, 2 / 3, 2 / 3)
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
            inside = lab[y0:y1, x0:x1]
            mean = inside.reshape(-1, 3).mean(axis=0)
            pad = max(4, int(.25 * max(x1 - x0, y1 - y0)))
            rx0, ry0 = max(0, x0 - pad), max(0, y0 - pad); rx1, ry1 = min(PW, x1 + pad), min(PH, y1 + pad)
            mask = np.ones((ry1 - ry0, rx1 - rx0), bool); mask[y0 - ry0:y1 - ry0, x0 - rx0:x1 - rx0] = False
            ring = lab[ry0:ry1, rx0:rx1][mask]
            if len(ring):
                dist = float(np.linalg.norm(ring.mean(axis=0) - mean))
                facts["contrast"] = round(dist, 1)
                if dist < 25.0:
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
        from whatifs import comicfilm as CF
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


def _vision(candidates, wd, p, name):
    """The faults one look adds: one contact sheet (320 pixels wide each, numbered) judged together, never asked which one wins."""
    if not candidates: return
    from whatifs import models as M
    sheet = _sheet(candidates, wd, name)
    lines = []
    for i, c in enumerate(candidates, 1):
        idea = c.get("idea") or {}
        lines.append(f"{i}: word: {idea.get('word') or '(none)'}; moment: {idea.get('moment') or ''}")
    prompt = ("LOUD COVER LOOK. The pictures are on one contact sheet, numbered from the left, each 320 pixels wide.\n" + "\n".join(lines) + "\n"
              "For each numbered picture answer: hero (yes or no: is it our hero?), fingers (yes or no: five fingers on every hand seen), "
              "words (exactly the word written in it, or empty), only_words (yes or no: no other writing anywhere), "
              "mark (yes or no: a maker's mark or signature), seen (what do you see in half a second, one short phrase), tells (yes or no: is what you saw in half a second the moment named for it?), "
              "scary (yes or no: frightening for a child), ugly (yes or no: ugly), indecent (yes or no: bare skin, a sexual pose or a body on show).\n"
              "Answer ONLY with this JSON: {\"covers\": [{\"n\": 1, \"hero\": \"yes or no\", \"fingers\": \"yes or no\", \"words\": \"the word written, or empty\", \"only_words\": \"yes or no\", \"mark\": \"yes or no\", \"tells\": \"yes or no\", \"seen\": \"what you see in half a second\", \"scary\": \"yes or no\", \"ugly\": \"yes or no\", \"indecent\": \"yes or no\"}, ...]}, in number order.")
    images = []
    try:
        with open(sheet, "rb") as f: images = [("image/jpeg", base64.b64encode(f.read()).decode())]
    except OSError: images = []
    try: said = M.ask_vision(DIR.head(LOOK_SYSTEM), prompt, images, episode=(p or {}).get("id"))
    except Exception: said = None
    by_n = {}
    if isinstance(said, dict) and isinstance(said.get("covers"), list):
        for x in said["covers"]:
            if isinstance(x, dict):
                try: by_n[int(x.get("n"))] = x
                except (TypeError, ValueError): pass
    yes = lambda v: v is True or str(v or "").strip().lower().startswith(("yes", "y", "true"))
    for i, c in enumerate(candidates, 1):
        x = by_n.get(i)
        if not isinstance(x, dict):
            c["faults"].append(("look", "nobody looked at the loud covers together")); continue
        idea = c.get("idea") or {}
        if not yes(x.get("hero")): c["faults"].append(("hero", "it is not our hero"))
        if not yes(x.get("fingers")): c["faults"].append(("fingers", "a hand in it does not have five fingers"))
        want = " ".join(_words(idea.get("word"))); got = " ".join(_words(x.get("words")))
        if got != want: c["faults"].append(("words", f"it does not say exactly {idea.get('word') or 'nothing'}"))
        if not yes(x.get("only_words")): c["faults"].append(("writing", "there is writing in it besides the one word"))
        if yes(x.get("mark")): c["faults"].append(("mark", "a maker's mark shows in it"))
        if yes(x.get("indecent")): c["faults"].append(("indecent", "bare skin, a sexual pose or a body on show: people stay fully dressed and the pull is in their faces"))
        if yes(x.get("scary")) or yes(x.get("ugly")): c["faults"].append(("scary", "frightening for a child or ugly"))
        c.setdefault("facts", {})["seen"] = str(x.get("seen") or "")[:200]
        if not yes(x.get("tells")): c["faults"].append(("seen", f"in half a second one sees '{x.get('seen') or ''}', not the moment '{idea.get('moment') or ''}'"))
    if bad := [why for c in candidates for code, why in c["faults"] if code not in ("seller", "lost", "look")]:
        from whatifs import firsttry as FT
        FT.refused("cover", bad[0], (p or {}).get("id"))


def _kept_rows(p):
    try:
        from whatifs import setfilm as SF
        return SF._rows(p) or {}
    except Exception: return {}


def _fine(p, slot, part, words, path, ref):
    """This loud picture by the finer painter, out of the film's leftover; None = Google's road."""
    from whatifs import paintbuy as PB
    p["loud_buying"] = True      # the sum counts the pictures still planned after this one
    try: return PB.fine(p, slot, part, words, path, [ref] if ref else [], cover=True)
    finally: p.pop("loud_buying", None)


def _kept(p, wd, n, idea, part, fname, path, fault=""):
    """A bought loud picture kept at once and measured: its candidate."""
    from whatifs import comicfilm as CF, setfilm as SF
    try: SF._store(p, part, wd, [fname], {"key": n, "idea": idea, "fault": fault})
    except Exception as e: log(f"loud cover {n} for {p.get('id')}: its picture was made but not kept ({scrub(e)[:120]})", "WARN", p.get("id"))
    try: CF._back_in(p)
    except Exception: pass
    faults, facts = measure(path, idea=idea)
    return {"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}


def _buy_one(p, script, wd, ref, n, idea, part, fname, fault="", skip_pays=False):
    """One loud picture bought through the sellers' door inside the film's purse and kept at once: (candidate or None, money stopped)."""
    from whatifs import comicfilm as CF, sellers as SL, setfilm as SF
    path = os.path.join(wd, fname)
    slot = f"{p.get('id') or ''}|loud|{part}"
    use_later = SL.pic_later_active(slot, p)
    if not (use_later and SL.pic_known(slot)) and part not in (p.get("loud_paid") or []) and _fine(p, slot, part, order(idea, script, fault), path, ref):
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
            SL.picture_later(WIDE_KIND, order(idea, script, fault), p["id"], path, name=part, refs=[ref] if ref else [],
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
            SL.buy(WIDE_KIND, order(idea, script, fault), p["id"], path, refs=[ref] if ref else [])
        except Exception as e:
            try: CF._back_in(p)
            except Exception: pass
            return {"n": n, "idea": idea, "path": path, "part": part, "faults": [("seller", f"the picture maker gave no loud cover ({scrub(e)[:140]})")], "facts": {}}, False
    return _kept(p, wd, n, idea, part, fname, path, fault), False


def make(p, script, wd, ref=None):
    """The first three ideas bought and looked at; while two differing pictures have not passed, one more at a time, then second tries, each looked at before the next is bought. Each idea bought once (kept ones from an earlier job are not bought again, one a killed job paid for and did not keep is lost), measured, looked at together once, and failed pictures retried once each while RETRY_MOST lasts. -> candidates [{n, idea, path, faults, facts}]."""
    from whatifs import comicfilm as CF, setfilm as SF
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
            log(f"loud cover ideas for {p.get('id')}: the story writer gave nothing ({scrub(e)[:140]})", "WARN", p.get("id")); ideas_list = []
        if ideas_list:
            p["loud_ideas"] = ideas_list
            with open(os.path.join(wd, "loudideas.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"ideas": ideas_list}, f)
            try: SF._store(p, "loudideas", wd, ["loudideas.json"], {"n": len(ideas_list)})
            except Exception as e: log(f"loud cover ideas for {p.get('id')}: kept here but not in Drive ({scrub(e)[:120]})", "WARN", p.get("id"))
        else: p["loud_ideas_lost"] = True
        try: CF._back_in(p)
        except Exception: pass
    if not ideas_list: return []
    ref = _ref(p, script, wd, ref)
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
    def look(some, name):
        _vision([c for c in some if os.path.isfile(c["path"]) and not any(code == "seller" for code, _ in c["faults"])], wd, p, name); p["loud_looked"] = True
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
        if money_stop or planned < FIRST or _two(candidates, noted=True): break      # cut to two: no fourth or fifth picture is bought in its place
        before = len(candidates)
        if batch_SL is not None:
            try: money_stop = one(n, idea)
            except batch_SL.PictureLater as x: raise batch_SL.PictureLater(f"1 loud cover order out") from x
        else:
            money_stop = one(n, idea)
        look(candidates[before:], f"loud_sheet{n}.jpg")
    retries, retry_wait, retry_order = 0, [], []
    for at, c in enumerate(list(candidates)):
        if retries >= RETRY_MOST or money_stop or _two(candidates): break
        if not c["faults"] or any(code in ("seller", "lost") for code, _ in c["faults"]): continue
        retries += 1
        part, fname, path = f"loudcover{c['n']}b", f"loud{c['n']}b.jpg", os.path.join(wd, f"loud{c['n']}b.jpg")
        fault = "; ".join(why for _, why in c["faults"])
        if part in lost: continue
        if os.path.isfile(path) and (part in rows or part in (p.get("loud_paid") or [])):
            faults, facts = measure(path, idea=c["idea"])
            rc = {"n": c["n"], "idea": c["idea"], "path": path, "part": part, "faults": faults, "facts": facts}
            candidates[at] = rc; look([rc], f"loud_sheet{c['n']}b.jpg"); continue
        if batch_SL is not None:
            ep_ = str(p.get("id") or "")
            if batch_SL.pic_known(f"{ep_}|loud|{part}"):
                try: rc, money_stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault, skip_pays=True)
                except batch_SL.PictureLater as x: retry_wait.append(x); continue
                if rc is not None: candidates[at] = rc; look([rc], f"loud_sheet{c['n']}b.jpg")
            else:
                retry_order.append((at, c, part, fname, fault))
            continue
        rc, money_stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault)
        if rc is None: break
        candidates[at] = rc; look([rc], f"loud_sheet{c['n']}b.jpg")
    if retry_order:
        try:
            CF._pays(p, f"{len(retry_order)} loud covers again", len(retry_order) * CF.picture_inr() * (0.5 if CF.half_picture_on(p) else 1.0), "check")
        except Exception as e:
            log(f"loud cover retries for {p.get('id')}: no pictures are bought ({scrub(e)[:140]})", "WARN", p.get("id")); retry_order = []
        for at, c, part, fname, fault in retry_order:
            try: rc, _stop = _buy_one(p, script, wd, ref, c["n"], c["idea"], part, fname, fault, skip_pays=True)
            except batch_SL.PictureLater as x: retry_wait.append(x); continue
            if rc is not None: candidates[at] = rc; look([rc], f"loud_sheet{c['n']}b.jpg")
    if retry_wait:
        raise batch_SL.PictureLater(f"{len(retry_wait)} loud cover orders out")
    return candidates


def _differ(a, b):
    ia, ib = a.get("idea") or {}, b.get("idea") or {}
    return int(ia.get("from_line") != ib.get("from_line") or _ascii(ia.get("moment")).lower() != _ascii(ib.get("moment")).lower()) + int(_ascii(ia.get("thing_giant")).lower() != _ascii(ib.get("thing_giant")).lower())


def _colour_only(c):      # the phone-size colour fault and a busy stamp corner: one more try, then only a note (R-K8)
    return bool(c.get("faults")) and all(code in NOTED for code, _ in c["faults"])


def _two(candidates, noted=False):
    """Do two passing pictures that differ lie here already? Then nothing more is bought. noted: a colour fault alone counts as passing."""
    ok = [c for c in candidates if (not c.get("faults") or (noted and _colour_only(c))) and os.path.isfile(str(c.get("path")))]
    return any(_differ(a, b) > 0 for i, a in enumerate(ok) for b in ok[i + 1:])


def _vivid(c):
    f = c.get("facts") or {}
    try: return float(f.get("brightness") or 0) / 255.0 + float(f.get("saturation") or 0)
    except (TypeError, ValueError): return 0.0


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
    """The two passing candidates that differ most (another moment, another thing_giant; between equals the brighter and more colourful first) as cover1.jpg/cover2.jpg, 1280x720 and under 2 MB, their ideas and words noted on the film's comicclick row. One passing: [cover1.jpg]; none that differ: the brightest one; none passing: []."""
    from whatifs import clickrules as CK, filmlaws as FL
    candidates = [c for c in (candidates or []) if isinstance(c, dict)]
    fid = fid or (p or {}).get("id") or next((c.get("fid") for c in candidates if c.get("fid")), None)
    wd = wd or (os.path.dirname(str(candidates[0].get("path") or "")) if candidates else ".")
    passing = [c for c in candidates if not c.get("faults") and c.get("path") and os.path.isfile(str(c["path"]))]
    if len(passing) < 2:      # a colour fault left after its one more try is a note: such a picture may fill the empty place
        passing += [c for c in candidates if _colour_only(c) and os.path.isfile(str(c.get("path") or ""))]
    if not passing: return []
    early = [c for c in passing if _at_second(c) is not None and _at_second(c) <= 10.0 + 1e-6] if FL.click_kept_on() else []
    middle = [c for c in passing if _at_second(c) is not None and _at_second(c) <= 30.0 + 1e-6] if FL.click_kept_on() else []
    if early or middle:
        first = max(early or middle, key=lambda c: (not c.get("faults"), _vivid(c)))      # a picture without a fault first
        def best_other(pool):
            best, best_key = None, None
            for c in pool:
                differ = _differ(first, c); key = (not c.get("faults"), differ, _vivid(first) + _vivid(c))
                if differ > 0 and (best_key is None or key > best_key): best, best_key = c, key
            return best
        others = [c for c in passing if c is not first]
        second = best_other([c for c in others if _at_second(c) is not None and _at_second(c) <= 30.0 + 1e-6]) or best_other(others)
        chosen = [first] + ([second] if second else [])
    else:
        best, best_key = None, None
        for i, a in enumerate(passing):
            for b in passing[i + 1:]:
                differ = _differ(a, b)
                key = (differ > 0, (not a.get("faults")) + (not b.get("faults")), differ, _vivid(a) + _vivid(b))      # a picture without a fault first
                if best_key is None or key > best_key: best, best_key = (a, b), key
        if best and best_key[0]:
            chosen = sorted(best, key=_vivid, reverse=True)
        else:
            chosen = [max(passing, key=lambda c: (not c.get("faults"), _vivid(c)))]
        if FL.click_kept_on():
            at = _at_second(chosen[0])
            if at is not None:
                log(f"loud covers for {fid}: no cover scene starts by second 30; thumbnail one comes at {at:.1f} s", "WARN", fid)
    sent = [c for c in passing if (c.get("idea") or {}).get("send")]
    if sent and not any((c.get("idea") or {}).get("send") for c in chosen):      # V1: one of the two thumbnails is built on the send-on moment
        chosen = chosen[:1] + [max(sent, key=lambda c: (not c.get("faults"), _vivid(c)))]
    if any(c.get("faults") for c in chosen): log(f"loud covers for {fid}: the background is not the opposite colour or the lower right corner is busy: noted, the picture goes", "WARN", fid)
    os.makedirs(wd, exist_ok=True)
    out = []
    for k, c in enumerate(chosen, 1):
        f = os.path.join(wd, f"cover{k}.jpg"); _resize_under(c["path"], f); out.append(f)
    if fid:
        def feat(c):
            idea = c.get("idea") or {}; facts = c.get("facts") or {}
            out = {"n": c.get("n"), "moment": idea.get("moment"), "thing_giant": idea.get("thing_giant"), "word": idea.get("word") or "",
                   "from_line": idea.get("from_line"), "brightness": facts.get("brightness"), "saturation": facts.get("saturation")}
            if "at_s" in idea: out["at_s"] = idea.get("at_s")
            return out
        try: CK.note(fid, loud_covers=[feat(c) for c in chosen], loud_chosen=[c.get("n") for c in chosen],
                     loud_ideas=[c.get("idea") for c in candidates if isinstance(c.get("idea"), dict)])
        except Exception as e: log(f"loud covers for {fid}: their row was not noted ({scrub(e)[:120]})", "WARN", fid)
    return out

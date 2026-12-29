"""THE LOUD COVER (27 Dec 2026): a long film's two covers are loud pictures bought once each from the story writer's ideas, measured and looked at together, the two that pass and differ most kept. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, io, json, os, re
from whatifs.core import S, log, scrub

WIDE_KIND = "pic_google_wide"      # the sellers' wide kind for a long film (samplekinds.KINDS; clickrules.PAINTED_KINDS["16:9"])
SIZE = (1280, 720)
REF_BRIGHTNESS_MIN, REF_BRIGHTNESS_MAX, REF_MEAN_SATURATION = 105.0, 190.0, 0.35      # the three reference numbers the measure holds a loud cover to
CALM_GRADIENT_MAX = 12.0      # mean neighbour difference in the lower right corner at most: calm there, the stamp's corner
RETRY_MOST = 2                # second tries in all for one film
IDEAS_INR = 14.0              # the one ideas call: about 5,000 words in, 2,500 out
FIRST = 3                     # ideas bought and looked at together before another is paid for
TEMPLATE = ("Create one image, 16:9 landscape: a YouTube thumbnail that EXPLODES off a phone screen, for our own cartoon film {TITLE}. "
            "Loudest picture in the whole feed. Nothing timid. The attached picture is from our film. Take from it ONLY the person: {LOOKS}. "
            "Thick black ink outlines. THE MOMENT: {MOMENT}. {HERO} is gigantic and very close to us, seen from slightly below: head and shoulders fill the left half, head almost half the picture's height, {HERO_DOES}, {FACE}, eyes on us. "
            "{OTHER}Hanging in the air all around: {AIR}. {WORD_SENTENCE}"
            "LOOK: maximum colour: {COLOURS}, hot orange light behind, thick white glow line around the hero, radiating speed lines from the point of impact, sparks, dust. "
            "Extreme wide-angle perspective, everything bursts towards us. Glossy, clean, funny, not ugly. Nothing important in the lower right corner. {WRITING} No logo, no frame.")
IDEAS_SYSTEM = "You invent loud YouTube thumbnails for our own cartoon film. The deed is seen before any word is read. Answer with JSON only."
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


def ideas(p, script):
    """COVER_IDEAS loud ideas from one story_writer call: the title, the power and its price, the film's lines as seen, and the people's looks; a line that is not in the film and a word the title already says are taken out by code."""
    from whatifs import clickrules as CK, models as M
    script = script or {}; title = _title(p, script); lines = script.get("lines") or []
    try: want = max(1, int(S("COVER_IDEAS", int)) or 5)
    except Exception: want = 5
    seen_lines = "\n".join(f"{i}: {_ascii(l.get('seen') or l.get('say') or '', 220)}" for i, l in enumerate(lines))
    people = "\n".join(f"{_ascii(q.get('name'), 60)}: {_look_of(q) or _ascii(q.get('name'), 60)}" for q in _people(script))
    prompt = (f"TITLE: {title}\nTHE POWER AND ITS PRICE: {_power_and_price(p, script)}\n"
              f"THE PEOPLE (name: how they look):\n{people}\nTHE FILM'S LINES (number: what is seen):\n{seen_lines}\n\n"
              "THE RULES, IN THIS ORDER:\n"
              "a. what the power DID is seen before any word is read;\n"
              "b. at least three ideas show different moments;\n"
              "c. full force: the instant of the hit, the burst, the fall, never before or after, never people just standing;\n"
              "d. never what the film does not show (from_line must exist; code checks it);\n"
              "e. funny or breathtaking, never ugly, no blood, nobody ill;\n"
              "f. at least one idea without any word.\n\n"
              f"Answer ONLY with this JSON: {{\"ideas\": [{{\"moment\": \"the moment in a few words\", \"hero_does\": \"the hero in the deed\", \"hero_face\": \"the hero's face\", \"thing_giant\": \"the one thing, giant\", \"other\": \"a second person, or empty\", \"sky_and_colours\": \"sky and colours\", \"word\": \"0 to 2 words, at most 10 letters, never a word of the title, or empty\", \"in_the_air\": [\"4 to 6 absurd things\"], \"from_line\": 0}}]}} "
              f"with exactly {want} ideas, strongest first: the one a thumb stops at.")
    try: raw = M.ask("story_writer", IDEAS_SYSTEM, prompt, want_json=True, max_tokens=4000, temperature=1.0, episode=(p or {}).get("id"), fake_key="loud_cover")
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
        out.append({"moment": moment, "hero_does": does, "hero_face": face, "thing_giant": thing,
                    "other": _ascii(x.get("other"), 240), "sky_and_colours": _ascii(x.get("sky_and_colours"), 200) or "hot orange and electric blue",
                    "word": word, "in_the_air": air, "from_line": i})
    if out and all(x["word"] for x in out): out[0]["word"] = ""      # rule f, mended by code
    return out


def order(idea, script, fault=""):
    """The one order to the picture maker for one loud idea: TEMPLATE filled from the idea and the hero's look in the script."""
    script = script or {}; idea = idea or {}
    word = _ascii(idea.get("word"), 60).upper().strip(" .!*")
    other = _ascii(idea.get("other"), 240)
    vals = {"TITLE": _title(idea, script), "LOOKS": _ascii(idea.get("looks") or _looks(script), 300),
            "MOMENT": _ascii(idea.get("moment"), 300), "HERO": _pronoun(script),
            "HERO_DOES": _ascii(idea.get("hero_does"), 300), "FACE": _ascii(idea.get("hero_face"), 200),
            "OTHER": f"{other}, very big, cut by the edge. " if other else "",
            "AIR": ", ".join(_ascii(a, 120) for a in (idea.get("in_the_air") or [])),
            "COLOURS": _ascii(idea.get("sky_and_colours"), 240) or "hot orange and electric blue",
            "WORD_SENTENCE": f"The word {word} is as large as the face and tilted. " if word else "",
            "WRITING": f"{word} is the only writing." if word else "No writing anywhere."}
    text = TEMPLATE
    for k, v in vals.items(): text = text.replace("{" + k + "}", " ".join(str(v).split()))
    if fault: text += f"\nFix this fault in the picture you make now: {_ascii(fault, 300)}."
    return text[:2400]


def measure(path):
    """([faults], facts) of one loud picture measured by code: brightness, colourfulness, the lower right corner and the size."""
    import numpy as np
    from PIL import Image
    facts = {"brightness": 0.0, "saturation": 0.0, "corner": 0.0, "size": [0, 0]}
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
              "scary (yes or no: frightening for a child), ugly (yes or no: ugly).\n"
              "Answer ONLY with this JSON: {\"covers\": [{\"n\": 1, \"hero\": \"yes or no\", \"fingers\": \"yes or no\", \"words\": \"the word written, or empty\", \"only_words\": \"yes or no\", \"mark\": \"yes or no\", \"tells\": \"yes or no\", \"seen\": \"what you see in half a second\", \"scary\": \"yes or no\", \"ugly\": \"yes or no\"}, ...]}, in number order.")
    images = []
    try:
        with open(sheet, "rb") as f: images = [("image/jpeg", base64.b64encode(f.read()).decode())]
    except OSError: images = []
    try: said = M.ask_vision(LOOK_SYSTEM, prompt, images, episode=(p or {}).get("id"))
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
        if yes(x.get("scary")) or yes(x.get("ugly")): c["faults"].append(("scary", "frightening for a child or ugly"))
        c.setdefault("facts", {})["seen"] = str(x.get("seen") or "")[:200]
        if not yes(x.get("tells")): c["faults"].append(("seen", f"in half a second one sees '{x.get('seen') or ''}', not the moment '{idea.get('moment') or ''}'"))


def _kept_rows(p):
    try:
        from whatifs import setfilm as SF
        return SF._rows(p) or {}
    except Exception: return {}


def _buy_one(p, script, wd, ref, n, idea, part, fname, fault="", skip_pays=False):
    """One loud picture bought through the sellers' door inside the film's purse and kept at once: (candidate or None, money stopped)."""
    from whatifs import comicfilm as CF, sellers as SL, setfilm as SF
    path = os.path.join(wd, fname)
    slot = f"{p.get('id') or ''}|loud|{part}"
    use_later = SL.pic_later_active(slot, p)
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
    try: SF._store(p, part, wd, [fname], {"key": n, "idea": idea, "fault": fault})
    except Exception as e: log(f"loud cover {n} for {p.get('id')}: its picture was made but not kept ({scrub(e)[:120]})", "WARN", p.get("id"))
    try: CF._back_in(p)
    except Exception: pass
    faults, facts = measure(path)
    return {"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}, False


def make(p, script, wd, ref=None):
    """The first three ideas bought and looked at; while two differing pictures have not passed, one more at a time, then second tries, each looked at before the next is bought. Each idea bought once (kept ones from an earlier job are not bought again, one a killed job paid for and did not keep is lost), measured, looked at together once, and failed pictures retried once each while RETRY_MOST lasts. -> candidates [{n, idea, path, faults, facts}]."""
    from whatifs import comicfilm as CF, setfilm as SF
    os.makedirs(wd, exist_ok=True)
    script = dict(script or {}, title=(p or {}).get("title") or (script or {}).get("title") or "")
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
    if not ideas_list and not p.get("loud_ideas_lost"):
        asks = CF._loud_left_inr(p, least=True) + CF.door_inr(float(p.get("seconds") or CF.ORDER_S[1]))
        if not p.get("door") and not p.get("loud_paid") and CF._had(p["id"]) + asks > CF.stop(p, "check") + 1e-9:
            p.setdefault("flags", {})["oneloud"] = True      # the door's look before the second loud picture: one always stands
            log(f"loud covers for {p.get('id')}: one picture only, so the door's look has its room", "WARN", p.get("id"))
        try:
            p["loud_asking"] = True
            try: CF._pays(p, "the loud cover ideas", IDEAS_INR, "check")
            finally: p.pop("loud_asking", None)
        except Exception as e:
            log(f"loud cover ideas for {p.get('id')}: no writer call is made ({scrub(e)[:140]})", "WARN", p.get("id")); return []
        CF._sent(p, "loudideas")
        try: ideas_list = ideas(p, script)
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
            faults, facts = measure(path)
            candidates.append({"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}); return False
        cand, stop = _buy_one(p, script, wd, ref, n, idea, part, fname, **({"skip_pays": True} if skip_pays else {}))
        if cand is not None: candidates.append(cand)
        return stop
    def look(some, name):
        _vision([c for c in some if os.path.isfile(c["path"]) and not any(code == "seller" for code, _ in c["faults"])], wd, p, name); p["loud_looked"] = True
    try: planned = int((p.get("flags") or {}).get("loud"))
    except Exception: planned = FIRST
    planned = FIRST if not isinstance(planned, int) or isinstance(planned, bool) else max(2, min(FIRST, planned))      # the film's money gate may cut the third picture; never under two
    if (p.get("flags") or {}).get("oneloud"): planned = 1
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
                faults, facts = measure(path)
                candidates.append({"n": n, "idea": idea, "path": path, "part": part, "faults": faults, "facts": facts}); continue
            if SL.pic_known(f"{ep_}|loud|{part}"):
                try: one(n, idea, skip_pays=True)
                except SL.PictureLater as x: waiting.append(x)
            else:
                to_order.append((n, idea, part, fname, ""))
        if to_order:
            try:
                CF._pays(p, f"{len(to_order)} loud covers", len(to_order) * CF.picture_inr() * (0.5 if CF.half_picture_on(p) else 1.0), "check")
            except Exception as e:
                log(f"loud covers for {p.get('id')}: no pictures are bought ({scrub(e)[:140]})", "WARN", p.get("id")); money_stop = True; to_order = []
            for n, idea, part, fname, fault in to_order:
                try: one(n, idea, skip_pays=True)
                except SL.PictureLater as x: waiting.append(x)
        if candidates:
            look(candidates, "loud_sheet.jpg")
        if waiting:
            raise SL.PictureLater(f"{len(waiting)} loud cover orders out")
    else:
        for n, idea in enumerate(ideas_list[:planned], 1):
            money_stop = one(n, idea)
            if money_stop: break
        look(candidates, "loud_sheet.jpg")
    for n, idea in enumerate(ideas_list[FIRST:], FIRST + 1):
        if money_stop or planned < FIRST or _two(candidates): break      # cut to two: no fourth or fifth picture is bought in its place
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
            faults, facts = measure(path)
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


def _two(candidates):
    """Do two passing pictures that differ lie here already? Then nothing more is bought."""
    ok = [c for c in candidates if not c.get("faults") and os.path.isfile(str(c.get("path")))]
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


def pick(candidates, wd=None, fid=None, p=None):
    """The two passing candidates that differ most (another moment, another thing_giant; between equals the brighter and more colourful first) as cover1.jpg/cover2.jpg, 1280x720 and under 2 MB, their ideas and words noted on the film's comicclick row. One passing: [cover1.jpg]; none that differ: the brightest one; none passing: []."""
    from whatifs import clickrules as CK
    candidates = [c for c in (candidates or []) if isinstance(c, dict)]
    fid = fid or (p or {}).get("id") or next((c.get("fid") for c in candidates if c.get("fid")), None)
    wd = wd or (os.path.dirname(str(candidates[0].get("path") or "")) if candidates else ".")
    passing = [c for c in candidates if not c.get("faults") and c.get("path") and os.path.isfile(str(c["path"]))]
    if not passing: return []
    best, best_key = None, None
    for i, a in enumerate(passing):
        for b in passing[i + 1:]:
            differ = _differ(a, b)
            key = (differ, _vivid(a) + _vivid(b))
            if best_key is None or key > best_key: best, best_key = (a, b), key
    if best and best_key and best_key[0] > 0:
        chosen = sorted(best, key=_vivid, reverse=True)
    else:
        chosen = [max(passing, key=_vivid)]
    os.makedirs(wd, exist_ok=True)
    out = []
    for k, c in enumerate(chosen, 1):
        f = os.path.join(wd, f"cover{k}.jpg"); _resize_under(c["path"], f); out.append(f)
    if fid:
        def feat(c):
            idea = c.get("idea") or {}; facts = c.get("facts") or {}
            return {"n": c.get("n"), "moment": idea.get("moment"), "thing_giant": idea.get("thing_giant"), "word": idea.get("word") or "",
                    "from_line": idea.get("from_line"), "brightness": facts.get("brightness"), "saturation": facts.get("saturation")}
        try: CK.note(fid, loud_covers=[feat(c) for c in chosen], loud_chosen=[c.get("n") for c in chosen],
                     loud_ideas=[c.get("idea") for c in candidates if isinstance(c.get("idea"), dict)])
        except Exception as e: log(f"loud covers for {fid}: their row was not noted ({scrub(e)[:120]})", "WARN", fid)
    return out

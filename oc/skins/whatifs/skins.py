"""PAINTED SKINS FOR OUR STAGE: each place and light of a stage film gets painted front, far and floor skins, bought once, kept in Drive for ever and copied into every film that uses the place. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re

from whatifs.core import S, log, scrub

KINDS = ("front", "far", "floor")          # in the order they are bought
LIGHT_ORDER = ("day", "evening", "night", "morning", "rain", "packed")
WORDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "SKIN_WORDS.json")
PLACES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage", "places.json")
_WORDS = None
NO_ANSWER = "the look gave no answer"


def on():
    """The painted skins switch (cell PLACE_SKINS_ON)."""
    return bool(S("PLACE_SKINS_ON", bool))


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_") or "x"


def name(place, light, kind):
    """The skin's file name for ever: painted_<place>_<light>_<front|far|floor>.png."""
    if kind not in KINDS:
        raise ValueError(f"a skin kind is front, far or floor, never {kind!r}")
    return f"painted_{_slug(place)}_{_slug(light or 'day')}_{kind}.png"


def wanted(rows):
    """The skins a film's rows call for, in buying order: the front of EVERY place and light first (no place stands flat while
    another has three), then the far views, then the floors; in each the places with the most rows first. [{place, light, kind, file, rows}]."""
    place_total, combo = {}, {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        place = str(r.get("place") or "").strip()
        if not place:
            continue
        light = _slug(r.get("light") or "day")
        place_total[place] = place_total.get(place, 0) + 1
        combo[(place, light)] = combo.get((place, light), 0) + 1
    out = []
    order = sorted(combo.items(), key=lambda kv: (-place_total[kv[0][0]], -kv[1], kv[0][0], kv[0][1]))
    for kind in KINDS:
        for (place, light), n in order:
            out.append({"place": place, "light": light, "kind": kind, "file": name(place, light, kind), "rows": n})
    return out


def _load_words():
    global _WORDS
    if _WORDS is None:
        try:
            with open(WORDS_FILE, encoding="utf-8") as f:
                _WORDS = json.load(f)
        except Exception as e:
            log(f"the skin words were not read ({scrub(e)[:100]}): plain words are used", "WARN")
            _WORDS = {}
    return _WORDS


def _text_of(out):
    """A writer answer as words: its text fields, or the first two lines of a plain answer."""
    if isinstance(out, dict):
        for k in ("words", "text", "line", "lines", "description", "place"):
            if out.get(k):
                return _text_of(out[k])
        return ""
    if isinstance(out, (list, tuple)):
        return " ".join(_text_of(x) for x in out).strip()
    lines = [x.strip().strip("\"'`") for x in str(out or "").splitlines() if x.strip()]
    return " ".join(lines[:2])[:400].strip()


def _writer_words(place, light, kind, ep, ask=None, cache=None):
    """A place the words file does not know: its words come from the film's writer in one small call a place."""
    if cache is not None and place in cache:
        return cache[place]
    out = ""
    try:
        if ask is not None:
            out = ask(place, light, kind)
        else:
            from whatifs import models as M
            out = M.ask("story_writer",
                        "You describe one cartoon stage background in two short lines. Describe only its back wall, far view and floor surfaces: never anything people touch or use there, and no people, animals, letters or writing.",
                        f"In two lines, what stands on and against the back wall of a {place} in {light} light, for a painted {kind} skin of a cartoon stage? Plain words only.",
                        want_json=False, max_tokens=300, temperature=0.7, episode=ep or None, fake_key="skin_place_words")
    except Exception as e:
        log(f"the writer gave no words for the place {place} ({scrub(e)[:100]}): plain words are used", "WARN")
    out = _text_of(out) or f"a painted back wall for {place}, simple shapes in quiet colours behind the characters"
    if cache is not None:
        cache[place] = out
    return out


def words(place, light, kind, ask=None, ep="", cache=None):
    """The seller's order for one skin: the style line, its kind line, its light line and what stands in the place."""
    data = _load_words()
    style = data.get("style") or ""
    kind_line = (data.get("kinds") or {}).get(kind) or ""
    lights = data.get("lights") or {}
    light_line = lights.get(light) or lights.get(_slug(light)) or f"{light} light, bright animated cartoon light"
    places = data.get("places") or {}
    entry = places.get(place) or places.get(_slug(place)) or places.get(str(place).lower())
    if entry is None:
        place_text = _writer_words(place, light, kind, ep, ask, cache)
    else:
        place_text = str((entry.get(kind) if isinstance(entry, dict) else entry) or "")
    return ". ".join(x.strip().rstrip(".") for x in (style, kind_line, light_line, f"the place is {place}: {place_text}") if str(x or "").strip()) + "."


def _fetch(fname, dest):
    """The kept skin `fname` from his Drive (the store other kept files use, found by name) onto `dest`."""
    try:
        from whatifs import publish as PUB, storymask as MASK
        ids = MASK._in_store(fname)
    except Exception as e:
        log(f"the kept skin {fname} was not looked for in Drive ({scrub(e)[:100]})", "WARN")
        return False
    if not ids:
        return False
    tmp = dest + ".got"
    try:
        PUB.drive_download(ids[0], tmp)
        os.replace(tmp, dest)
        return os.path.exists(dest)
    except Exception as e:
        log(f"the kept skin {fname} did not come out of Drive ({scrub(e)[:100]})", "WARN")
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


def _keep(fname, path):
    """A bought skin into his Drive for ever, under its own name. It never stops the film."""
    try:
        from whatifs import publish as PUB
        PUB.drive_upload(path, fname)
        return True
    except Exception as e:
        log(f"the skin {fname} was not kept in Drive ({scrub(e)[:100]}): a later film may buy it again", "WARN")
        return False


def _fault_of(r, hint=""):
    """The looker's answer as a fault: "" = the skin is right, else what is wrong with it (its first fault named)."""
    if r is None:
        return NO_ANSWER
    if r is True or r == "":
        return ""
    if r is False:
        return hint or "the look said no"
    if isinstance(r, dict):
        faults = r.get("faults")
        if isinstance(faults, (list, tuple)) and faults:
            return "; ".join(str(x) for x in faults if str(x).strip()) or (hint or "the look said no")
        ok = r.get("ok", r.get("pass"))
        if ok is True or (isinstance(ok, str) and ok.strip().lower() in ("yes", "true", "ok")):
            return ""
        if ok is False or (isinstance(ok, str) and ok.strip().lower() in ("no", "false")):
            for k in ("fault", "why", "note", "reason"):
                if r.get(k):
                    return str(r[k]).strip()
            return hint or "the look said no"
        return NO_ANSWER
    text = str(r).strip()
    if text.lower() in ("ok", "yes", "pass", "fine"):
        return ""
    return text


def _seen_fault(path, ep, kind, place, light, hint="", look=None):
    """One look at a new skin: flat from the front (or its own kind's view), no people, no letters, and for a front
    its bottom edge is the foot of the wall. An injected looker answers with "" or a fault; the default looker is
    the vision model the other picture checks use (models.ask_vision)."""
    if look is not None:
        r = None
        for fn in (lambda: look(path, kind=kind, place=place, light=light, fault=hint),
                   lambda: look(path, hint), lambda: look(path)):
            try:
                r = fn()
                break
            except TypeError:
                continue
        return _fault_of(r, hint)
    import base64
    from whatifs import models as M
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        return f"its file could not be read ({scrub(e)[:80]})"
    mime = "image/jpeg" if raw[:3] == b"\xff\xd8\xff" else "image/png"
    checks = {
        "front": "it is flat from the front with no perspective, it is a front elevation, and its bottom edge is the foot of the wall",
        "far": "it is a flat panorama flat from the front showing a distant vista, and its bottom edge carries no floor or foreground",
        "floor": "it is the ground seen from straight above, flat from above with no wall, no horizon and no sky",
    }[kind]
    prompt = (f"This is a painted skin ({kind}) for the place {place} in {light} light. Answer with JSON only: "
              '{"ok": true or false, "fault": "what is wrong, in a few words"}. '
              f"It is right only if it has no people, no animals, no letters and no writing of any kind, and {checks}.")
    if hint:
        prompt += f" A previous try was refused for this fault; look for that fault first: {hint}."
    r = M.ask_vision("You look at one painted background skin for a cartoon stage. Answer with JSON only.", prompt,
                     [(mime, base64.b64encode(raw).decode())], episode=ep or None)
    return _fault_of(r, hint)


def _looked(dest, ep, w, hint, look):
    """The look at a new skin; one that breaks or says nothing is asked once more, then it counts as no answer (never as a yes)."""
    for _ in range(2):
        try:
            f = _seen_fault(dest, ep, w["kind"], w["place"], w["light"], hint, look)
        except Exception as e:
            log(f"the skin {w['file']} was not looked at ({scrub(e)[:100]})", "WARN", ep); f = NO_ANSWER
        if f != NO_ANSWER:
            return f
    return NO_ANSWER


def _away(dest):
    try:
        os.remove(dest)
    except OSError:
        pass


def _finer(dest, ep):
    """The kept picture up to four times as fine by our own free enlarger: it hangs large behind people. It never stops the film."""
    try:
        from whatifs import storylarge as LG
        if LG.on():
            LG.larger(dest, dest + ".big.png"); os.replace(dest + ".big.png", dest)
    except Exception as e:
        log(f"a painted skin stays as fine as it was bought ({scrub(e)[:100]})", "WARN", ep)


def _price_inr():
    """One skin at today's price: the wide seller the film's other pictures use."""
    try:
        from whatifs import comicfilm as CF
        return float(CF.picture_inr())
    except Exception:
        try:
            from whatifs import sellers as SL
            return float(SL.usd("pic_google_wide")) * S("USD_INR", float)
        except Exception:
            return 0.0


def _seller_kind():
    try:
        from whatifs import comicfilm as CF
        return CF.SELLER
    except Exception:
        return "pic_google_wide"


def _default_pays(p, need_inr):
    """The film's own purse by its own road (comicfilm's money stop), for a direct call with a film paper."""
    if not isinstance(p, dict) or not p.get("id"):
        return False      # no film, no purse: nothing is bought
    try:
        from whatifs import comicfilm as CF
        CF._pays(p, "a painted skin", float(need_inr), "pictures")
        return True
    except Exception as e:      # no room, or the purse could not be read: then nothing is bought
        log(f"no painted skin is bought: {scrub(e)[:120]}", "WARN", str(p.get("id")))
        return False


def _ref_for(place, light, kind, wd):
    """The same place in another light, already owned, copied into the film folder: the reference for this skin."""
    lights = list(LIGHT_ORDER)
    try:
        with open(PLACES_FILE, encoding="utf-8") as f:
            spec = (json.load(f) or {}).get(place) or {}
        for x in spec.get("lights") or []:
            if _slug(x) not in lights:
                lights.append(_slug(x))
    except Exception:
        pass
    for other in lights:
        if other == _slug(light):
            continue
        dest = os.path.join(wd, name(place, other, kind))
        if os.path.exists(dest):
            return dest
        if _fetch(name(place, other, kind), dest):
            return dest
    return ""


def ensure(p, script, wd, buy=None, look=None, ask=None, pays=None):
    """Every skin this film uses, bought and kept before its scenes are drawn. Returns its record:
    {"used": [names in the film folder], "bought": [names bought for this film], "inr": rupees}.
    What is already kept is copied and never bought again; missing skins are bought in wanted() order up to
    SKINS_FILM_MAX, each inside the film purse (pays(need_inr), or the film's own stop for a plain call) and
    looked at once, with one more try on a no. A film never waits or stops for a skin."""
    if not on():
        return {"used": [], "bought": [], "inr": 0.0}
    ep = str(p.get("id") or "") if isinstance(p, dict) else str(p or "")
    os.makedirs(wd, exist_ok=True)
    try:
        cap = max(0, int(S("SKINS_FILM_MAX", int)))
    except Exception:
        cap = 14
    price = _price_inr()
    kind_seller = _seller_kind()
    want = wanted((script or {}).get("rows") or [])
    have, missing = set(), []
    for w in want:
        dest = os.path.join(wd, w["file"])
        if os.path.exists(dest) or _fetch(w["file"], dest):
            have.add(w["file"])
        else:
            missing.append(w)
    bought, spent, started, cache, stop = [], 0.0, 0, {}, False
    for w in missing:
        if stop or started >= cap:
            break
        started += 1
        dest = os.path.join(wd, w["file"])
        ref = _ref_for(w["place"], w["light"], w["kind"], wd)
        text0 = words(w["place"], w["light"], w["kind"], ask=ask, ep=ep, cache=cache)
        if ref:
            lead = "the very same place, now at night" if w["light"] == "night" else f"the very same place, now in {w['light']} light"
            text0 += f" Use the reference picture: {lead}, keep the very same walls and shapes and change only the light."
        fault = ""
        for attempt in range(2):
            if pays is not None:
                try:
                    ok = pays(price)
                except Exception as e:
                    log(f"the skin {w['file']} was not bought: its purse could not be asked ({scrub(e)[:100]})", "WARN", ep)
                    ok = False
                if not ok:
                    stop = True
                    break
            elif not _default_pays(p, price):
                stop = True
                break
            text = f"Fix this first: {fault}. {text0}" if fault else text0
            try:
                if buy is not None:
                    try:
                        buy(kind_seller, text, ep, dest, refs=[ref] if ref else ())
                    except TypeError:
                        buy(kind_seller, text, ep, dest)
                else:
                    from whatifs import sellers as SL
                    SL.buy(kind_seller, text, ep, dest, refs=[ref] if ref else ())
            except Exception as e:
                log(f"the skin {w['file']} was not drawn ({scrub(e)[:120]}): its place stays as it is drawn today", "WARN", ep)
                break
            if not os.path.exists(dest):
                log(f"the skin {w['file']} brought no file: its place stays as it is drawn today", "WARN", ep)
                break
            spent += price
            fault = _looked(dest, ep, w, fault, look)
            if fault == NO_ANSWER:      # nobody could look: a second picture would cost money and be as unseen; it stays plain, unkept
                _away(dest); log(f"the skin {w['file']} could not be looked at: its place stays as it is drawn today", "WARN", ep); break
            if not fault:
                _finer(dest, ep)
                _keep(w["file"], dest)
                bought.append(w["file"])
                have.add(w["file"])
                break
            if attempt == 0:
                continue
            _away(dest)
            log(f"the skin {w['file']} was refused twice ({fault}): its place stays as it is drawn today", "WARN", ep)
            break
    return {"used": [w["file"] for w in want if w["file"] in have], "bought": bought, "inr": round(spent, 2)}

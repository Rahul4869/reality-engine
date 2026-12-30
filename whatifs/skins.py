"""PAINTED SKINS FOR OUR STAGE: each place and light of a stage film gets painted front, far and floor skins, bought once, kept in Drive for ever and copied into every film that uses the place. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os, re, shutil

from whatifs.core import S, WORK, log, scrub

KINDS = ("front", "far", "floor")          # in the order they are bought
LIGHT_ORDER = ("day", "evening", "night", "morning", "rain", "packed")
HEAD_VIEWS = ("front", "three", "side")
HEAD_FEELINGS = ("sly", "joy", "angry", "shocked", "worried", "tender", "strain", "tired", "closed")
PAINTED_NAME = re.compile(r"^painted_[a-z0-9_]+_[a-z0-9_]+_(?:front|far|floor)\.png$")
SHEET_NAME = re.compile(r"^paint_[a-z0-9_]+_[a-z0-9_]+\.png$")                 # a bought painted sheet (paintbuy), kept by film and sheet id
FIELD_NAME = re.compile(r"^paint_[a-z0-9_]+_[a-z0-9_]+_[a-z0-9_]+\.png$")     # one cut field of such a sheet
HEAD_NAME = re.compile(r"^head_(.+)_(?:front|three|side)_(?:sly|joy|angry|shocked|worried|tender|strain|tired|closed)\.png$")
HEADS_NAME = re.compile(r"^heads_(.+)_(?:front|three|side)\.json$")
MOUTH_DEFAULT = (0.36, 0.58, 0.64, 0.75)   # the template box an unmeasured heads list carries for every feeling
MOUTH_MAX_SHARE = 1.0 / 3.0                # a mouth box over a third of its face is a mis-measure, not a mouth
MOUTH_DIFF_MIN = 12.0                      # how far (0 to 255) a painted mouth must stand from the skin round it
WORDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "SKIN_WORDS.json")
PLACES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage", "places.json")
_WORDS = None
NO_ANSWER = "the look gave no answer"


def on():
    """The painted skins switch (cell PLACE_SKINS_ON)."""
    return bool(S("PLACE_SKINS_ON", bool))


def mouth_on():
    """The measured-mouth switch (cell ART_MOUTH_ON): a painted head needs its own measured mouth box."""
    return bool(S("ART_MOUTH_ON", bool))


def head_parts(name):
    """(person, view, feeling) of a head_<person>_<view>_<feeling>.png name, else None."""
    n = str(name or "")
    if not HEAD_NAME.match(n):
        return None
    parts = n[:-4].split("_")                    # head, person..., view, feeling
    if len(parts) < 4 or parts[-2] not in HEAD_VIEWS or parts[-1] not in HEAD_FEELINGS:
        return None
    return "_".join(parts[1:-2]), parts[-2], parts[-1]


def head_list_name(name):
    """The heads list beside a head picture: heads_<person>_<view>.json, else ""."""
    p = head_parts(name)
    return f"heads_{p[0]}_{p[1]}.json" if p else ""


def _box(v):
    """A box as (x0, y0, x1, y1) shares: a list of four, a dict of x0/y0/x1/y1, or two points; else None."""
    vals = None
    if isinstance(v, dict):
        keys = (("x0", "x_min", "left", "min_x"), ("y0", "y_min", "top", "min_y"),
                ("x1", "x_max", "right", "max_x"), ("y1", "y_max", "bottom", "max_y"))
        vals = []
        for ks in keys:
            got = next((v[k] for k in ks if v.get(k) is not None), None)
            try:
                vals.append(float(got))
            except (TypeError, ValueError):
                vals = None; break
    elif isinstance(v, (list, tuple)) and len(v) == 4:
        try:
            vals = [float(x) for x in v]
        except (TypeError, ValueError):
            vals = None
    elif isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(p, (list, tuple)) and len(p) >= 2 for p in v):
        try:
            vals = [float(v[0][0]), float(v[0][1]), float(v[1][0]), float(v[1][1])]
        except (TypeError, ValueError):
            vals = None
    if not vals or any(not (0.0 <= x <= 1.0) for x in vals) or not (vals[0] < vals[2] and vals[1] < vals[3]):
        return None
    return tuple(vals)


def _face_box(entry):
    """The face a mouth must stand in, as shares: the entry's own face, else its eyes widened down to
    its chin, else the whole picture (a head picture is mostly face)."""
    if not isinstance(entry, dict):
        return None
    if face := _box(entry.get("face")):
        return face
    if eyes := _box(entry.get("eyes")):
        try:
            chin = float(entry.get("chin"))
        except (TypeError, ValueError):
            chin = 1.0
        if not 0.0 < chin <= 1.0:
            chin = 1.0
        x0, x1 = max(0.0, eyes[0] - (eyes[2] - eyes[0]) * 0.5), min(1.0, eyes[2] + (eyes[2] - eyes[0]) * 0.5)
        if x1 > x0:
            return (x0, 0.0, x1, chin)
    return None


def _mouth_bare(pic, box):
    """True when no mouth is painted inside the box: the picture inside it is the same skin as the
    ring round it (mean colour alike and no edge in it). Opaque pixels only, so a keyed field's
    transparent ground never counts as the mouth or as its skin."""
    from PIL import ImageStat
    im = pic if pic.mode == "RGBA" else pic.convert("RGBA")
    w, h = im.size
    ix0, iy0 = max(0, round(box[0] * w)), max(0, round(box[1] * h))
    ix1, iy1 = min(w, round(box[2] * w)), min(h, round(box[3] * h))
    if ix1 - ix0 < 2 or iy1 - iy0 < 2:
        return True
    px, py = max(2, round((ix1 - ix0) * 0.15)), max(2, round((iy1 - iy0) * 0.15))
    rx0, ry0, rx1, ry1 = max(0, ix0 - px), max(0, iy0 - py), min(w, ix1 + px), min(h, iy1 + py)
    def mean(x0, y0, x1, y1, hole=False):
        crop = im.crop((x0, y0, x1, y1)); cw = x1 - x0; sums, n = [0.0, 0.0, 0.0], 0
        data = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
        for i, p in enumerate(data):
            if p[3] <= 128:
                continue
            if hole and ix0 <= x0 + i % cw < ix1 and iy0 <= y0 + i // cw < iy1:
                continue
            for q in range(3):
                sums[q] += p[q]
            n += 1
        return [s / n for s in sums] if n else None
    inside, ring = mean(ix0, iy0, ix1, iy1), mean(rx0, ry0, rx1, ry1, hole=True)
    if inside is None or ring is None:
        return True
    diff = sum(abs(a - b) for a, b in zip(inside, ring)) / 3.0
    spread = ImageStat.Stat(im.crop((ix0, iy0, ix1, iy1)).convert("L")).stddev[0]
    return diff < MOUTH_DIFF_MIN and spread < MOUTH_DIFF_MIN


def mouth_fault(entry, pic=None):
    """Why this face has no measured mouth box, else "": the box in its list entry (or a points dict's
    "mouth") is missing or unreadable, the template default, outside its face, over a third of its
    face, or bare skin where it stands. `pic` is its PIL picture (None: no sharp test)."""
    if not mouth_on():
        return ""
    raw = entry.get("mouth") if isinstance(entry, dict) and "mouth" in entry else entry
    box = _box(raw)
    if box is None:
        return "no measured mouth box stands beside it"
    if all(abs(a - b) <= 1e-6 for a, b in zip(box, MOUTH_DEFAULT)):
        return "its mouth box is the default box, not measured for this face"
    face = _face_box(entry) or (0.0, 0.0, 1.0, 1.0)
    if box[0] < face[0] or box[1] < face[1] or box[2] > face[2] or box[3] > face[3]:
        return "its mouth box lies outside the face"
    if (box[2] - box[0]) * (box[3] - box[1]) > (face[2] - face[0]) * (face[3] - face[1]) * MOUTH_MAX_SHARE:
        return "its mouth box is larger than a third of the face"
    if pic is not None and _mouth_bare(pic, box):
        return "its mouth box stands on bare skin: no mouth is painted inside it"
    return ""


def _slug(x):
    return re.sub(r"[^a-z0-9]+", "_", str(x or "").lower()).strip("_") or "x"


def name(place, light, kind):
    """The skin's file name for ever: painted_<place>_<light>_<front|far|floor>.png."""
    if kind not in KINDS:
        raise ValueError(f"a skin kind is front, far or floor, never {kind!r}")
    return f"painted_{_slug(place)}_{_slug(light or 'day')}_{kind}.png"


def _row_seconds(rows, lines):
    """Seconds on screen of each row, counted on its line's words (comicwrite's words a second): a row runs from its word to the next row's word. No lines = one second a row, so the order is by rows as before."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    if not lines: return [1.0] * len(rows)
    try:
        from whatifs import comicwrite as CW
        wps = CW.WPS
    except Exception: wps = 2.8
    words = [len(str((l or {}).get("say") or "").split()) for l in lines]
    starts = []
    for r in rows:
        try: line_i = int(r.get("line"))
        except (TypeError, ValueError): line_i = -1
        if not (0 <= line_i < len(words)): starts.append(None); continue
        try: word_i = max(0, min(int(r.get("word") or 0), words[line_i]))
        except (TypeError, ValueError): word_i = 0
        starts.append(sum(words[:line_i]) + word_i)
    total = sum(words); out = []
    for i, s in enumerate(starts):
        nxt = next((x for x in starts[i + 1:] if x is not None), total)
        out.append(max(0.0, (nxt - s) / wps) if s is not None else 1.0)
    return out


def wanted(rows, lines=None):
    """The skins a film's rows call for, in buying order: the front of EVERY place and light first (no place stands flat while
    another has three), then the far views, then the floors; in each the places seen longest on screen first (seconds counted
    on the lines where lines are given, rows where they are not), so the places seen least are the ones that fall when the
    money cuts. [{place, light, kind, file, rows, seconds}]."""
    rows = [r for r in (rows or []) if isinstance(r, dict)]
    secs = _row_seconds(rows, lines)
    place_total, place_s, combo, combo_s = {}, {}, {}, {}
    for r, s in zip(rows, secs):
        place = str(r.get("place") or "").strip()
        if not place:
            continue
        light = _slug(r.get("light") or "day")
        place_total[place] = place_total.get(place, 0) + 1; place_s[place] = place_s.get(place, 0.0) + s
        combo[(place, light)] = combo.get((place, light), 0) + 1; combo_s[(place, light)] = combo_s.get((place, light), 0.0) + s
    out = []
    order = sorted(combo.items(), key=lambda kv: (-place_s.get(kv[0][0], 0.0), -combo_s.get(kv[0], 0.0), -place_total[kv[0][0]], -kv[1], kv[0][0], kv[0][1]))
    for kind in KINDS:
        for (place, light), n in order:
            out.append({"place": place, "light": light, "kind": kind, "file": name(place, light, kind), "rows": n, "seconds": round(combo_s.get((place, light), 0.0), 2)})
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


def used_names(script):
    """The painted and head picture names this film uses: script["skins"]["used"], in order, without repeats."""
    v = (script or {}).get("skins") if isinstance(script, dict) else None
    used = v.get("used") if isinstance(v, dict) else None
    out = []
    for n in used or []:
        if isinstance(n, str) and n and n not in out: out.append(n)
    return out


def _painted_dir(folder):
    """The painted folder of a stage folder (a painted folder itself is taken as it is)."""
    folder = str(folder or "")
    return folder if os.path.basename(folder.rstrip(os.sep)) == "painted" else os.path.join(folder, "painted")


def _empty_dir(d):
    os.makedirs(d, exist_ok=True)
    for n in os.listdir(d):
        p = os.path.join(d, n)
        if os.path.isdir(p) and not os.path.islink(p): shutil.rmtree(p, ignore_errors=True)
        else:
            try: os.remove(p)
            except OSError: pass


def lay(script, folder):
    """Every picture in script["skins"]["used"], fetched from the kept store into <stage>/painted (three tries each, never bought);
    the folder is emptied first, so no earlier film's picture survives. A copy kept between calls in WORK/painted_kept saves the second
    download on this machine. Returns the names it could not bring."""
    dest_dir = _painted_dir(folder); used = used_names(script)
    try:
        _empty_dir(dest_dir)
    except Exception as e:
        log(f"the painted folder was not emptied ({scrub(e)[:100]})", "WARN"); return list(used)
    kept_dir = os.path.join(WORK, "painted_kept"); missing = []
    for name in used:
        base = os.path.basename(name)
        if base != name or not base:
            missing.append(name); continue
        dest, kept = os.path.join(dest_dir, base), os.path.join(kept_dir, base)
        try:
            if os.path.isfile(kept) and os.path.getsize(kept) > 0:
                shutil.copyfile(kept, dest); continue
            os.makedirs(kept_dir, exist_ok=True)
            if any(_fetch(base, kept) for _ in range(3)): shutil.copyfile(kept, dest)
            else: missing.append(base)
        except Exception as e:
            log(f"the kept picture {base} was not laid ({scrub(e)[:100]})", "WARN"); missing.append(base)
    return missing


def unlay(folder):
    """Take the laid painted folder away again (comicstage.laid_own's finally, however the drawing ended)."""
    shutil.rmtree(_painted_dir(folder), ignore_errors=True)


def in_store(name):
    """Does the kept store still hold `name`? A store that cannot be asked counts as holding it: a picture is never dropped on a momentary fault."""
    try:
        from whatifs import storymask as MASK
        return bool(MASK._in_store(os.path.basename(str(name or ""))))
    except Exception as e:
        log(f"the kept picture {name} was not looked for in Drive ({scrub(e)[:100]})", "WARN"); return True


def _persons_of(rows):
    out = []
    for r in rows or []:
        if not isinstance(r, dict): continue
        for p in r.get("who") or []:
            if isinstance(p, dict) and p.get("person"):
                s = _slug(p["person"])
                if s not in out: out.append(s)
    return out


def _store_head_names():
    """One listing of the kept store by the beginning of a name ("head"): the handed-in head pictures and their lists by name.
    Offline the store search answers names; on Drive it answers ids only, so there the listing itself asks for the names."""
    try:
        from whatifs import core as CORE, storymask as MASK
        if CORE.FAKE: return [str(x) for x in MASK._in_store("head", True) or []]
        import requests
        home = S("DRIVE_FOLDER_ID")
        q = "name contains 'head' and trashed = false" + (f" and '{home}' in parents" if home else "")
        names, page = [], None
        while True:
            params = {"q": q, "fields": "nextPageToken,files(id,name)", "pageSize": 1000, **({"pageToken": page} if page else {})}
            r = requests.get("https://www.googleapis.com/drive/v3/files", headers=CORE.gdrive_headers(), params=params, timeout=30); r.raise_for_status()
            got = r.json(); names += [str(f.get("name") or "") for f in got.get("files") or []]
            page = got.get("nextPageToken")
            if not page: return [n for n in names if n.startswith("head")]
    except Exception as e:
        log(f"the handed-in heads were not listed ({scrub(e)[:100]})", "WARN"); return []


def _heads_for(rows):
    """The handed-in heads of this film's persons: for each view whose heads_<person>_<view>.json the store holds, that list and its
    head_<person>_<view>_<feeling>.png pictures in the store. Never bought: they are handed in (tools/art_in.py)."""
    persons = _persons_of(rows)
    if not persons: return []
    have = set(_store_head_names()); out = []
    for person in persons:
        for view in HEAD_VIEWS:
            js = f"heads_{person}_{view}.json"
            if js not in have: continue
            out.append(js)
            for feeling in HEAD_FEELINGS:
                n = f"head_{person}_{view}_{feeling}.png"
                if n in have: out.append(n)
    return out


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
    What is already kept is copied and never bought again; missing skins are bought in wanted() order (the places seen longest
    first, so the places seen least fall when the money cuts) up to SKINS_FILM_MAX or fewer where the film's money gate cut
    them (flags["skins"]), each inside the film purse (pays(need_inr), or the film's own stop for a plain call) and
    looked at once, with one more try on a no. A film never waits or stops for a skin. The handed-in heads of its persons (whose
    heads_<person>_<view>.json the store holds, one listing) join "used" too and are never bought."""
    if not on():
        return {"used": [], "bought": [], "inr": 0.0}
    ep = str(p.get("id") or "") if isinstance(p, dict) else str(p or "")
    os.makedirs(wd, exist_ok=True)
    try:
        cap = max(0, int(S("SKINS_FILM_MAX", int)))
    except Exception:
        cap = 14
    def cap_now():
        """The most new skins now: the cell, or fewer where the film's money gate cut them (flags["skins"], read again each time, for the gate may cut while skins are bought)."""
        try: f = (p.get("flags") or {}).get("skins") if isinstance(p, dict) else None
        except Exception: f = None
        return min(cap, int(f)) if isinstance(f, int) and not isinstance(f, bool) else cap
    price = _price_inr()
    kind_seller = _seller_kind()
    want = wanted((script or {}).get("rows") or [], (script or {}).get("lines"))
    have, missing = set(), []
    for w in want:
        dest = os.path.join(wd, w["file"])
        if os.path.exists(dest) or _fetch(w["file"], dest):
            have.add(w["file"])
        else:
            missing.append(w)
    bought, spent, started, cache, stop = [], 0.0, 0, {}, False
    batch_SL = None
    if buy is None and S("PICTURE_HALF_PRICE_ON", bool):
        from whatifs import sellers as _SL
        todo_w = missing[:cap_now()]
        any_known = any(_SL.pic_known(f"{ep}|skin|{w['file']}|{a}") for w in todo_w for a in (0, 1))
        if any_known or _SL.picture_later_on(p):
            batch_SL = _SL
    if batch_SL is not None:
        SL = batch_SL
        waiting, to_order = [], []

        def _ask_sum(n):
            need = n * price
            if pays is not None:
                try:
                    return bool(pays(need))
                except Exception as e:
                    log(f"the skins were not bought: their purse could not be asked ({scrub(e)[:100]})", "WARN", ep)
                    return False
            return _default_pays(p, need)

        def _check_skin(w, dest, ref, text0, attempt, fault, queue_retry):
            nonlocal spent
            if not os.path.exists(dest):
                log(f"the skin {w['file']} brought no file: its place stays as it is drawn today", "WARN", ep)
                return
            spent += (SL.booked_inr() if SL.booked_inr() is not None else price)
            new_fault = _looked(dest, ep, w, fault, look)
            if new_fault == NO_ANSWER:
                _away(dest); log(f"the skin {w['file']} could not be looked at: its place stays as it is drawn today", "WARN", ep); return
            if not new_fault:
                _finer(dest, ep); _keep(w["file"], dest); bought.append(w["file"]); have.add(w["file"])
                if isinstance(p, dict): p.setdefault("skins_bought", []).append(w["file"])      # the film's gate counts what is bought against what is still planned
                return
            if attempt == 0:
                _away(dest)
                text1 = f"Fix this first: {new_fault}. {text0}"
                if queue_retry:
                    to_order.append((w, dest, ref, text0, text1, 1, new_fault))
                else:
                    try:
                        SL.picture_later(kind_seller, text1, ep, dest, name=w["file"], refs=[ref] if ref else (),
                                         slot=f"{ep}|skin|{w['file']}|1", p=p)
                    except SL.PictureLater as x:
                        waiting.append(x); return
                    except Exception as e:
                        log(f"the skin {w['file']} was not drawn ({scrub(e)[:120]}): its place stays as it is drawn today", "WARN", ep); return
                    _check_skin(w, dest, ref, text0, 1, new_fault, False)
                return
            _away(dest)
            log(f"the skin {w['file']} was refused twice ({new_fault}): its place stays as it is drawn today", "WARN", ep)

        for w in missing[:cap_now()]:
            dest = os.path.join(wd, w["file"])
            ref = _ref_for(w["place"], w["light"], w["kind"], wd)
            text0 = words(w["place"], w["light"], w["kind"], ask=ask, ep=ep, cache=cache)
            if ref:
                lead = "the very same place, now at night" if w["light"] == "night" else f"the very same place, now in {w['light']} light"
                text0 += f" Use the reference picture: {lead}, keep the very same walls and shapes and change only the light."
            s0, s1 = f"{ep}|skin|{w['file']}|0", f"{ep}|skin|{w['file']}|1"
            if SL.pic_known(s1):
                try:
                    SL.picture_later(kind_seller, text0, ep, dest, name=w["file"], refs=[ref] if ref else (), slot=s1, p=p)
                except SL.PictureLater as x:
                    waiting.append(x); continue
                except Exception as e:
                    log(f"the skin {w['file']} was not drawn ({scrub(e)[:120]}): its place stays as it is drawn today", "WARN", ep); continue
                _check_skin(w, dest, ref, text0, 1, "", False)
            elif SL.pic_known(s0):
                try:
                    SL.picture_later(kind_seller, text0, ep, dest, name=w["file"], refs=[ref] if ref else (), slot=s0, p=p)
                except SL.PictureLater as x:
                    waiting.append(x); continue
                except Exception as e:
                    log(f"the skin {w['file']} was not drawn ({scrub(e)[:120]}): its place stays as it is drawn today", "WARN", ep); continue
                _check_skin(w, dest, ref, text0, 0, "", True)
            else:
                to_order.append((w, dest, ref, text0, text0, 0, ""))

        if to_order and _ask_sum(len(to_order)):
            for w, dest, ref, text0, text, attempt, fault in to_order:
                slot = f"{ep}|skin|{w['file']}|{attempt}"
                try:
                    SL.picture_later(kind_seller, text, ep, dest, name=w["file"], refs=[ref] if ref else (), slot=slot, p=p)
                except SL.PictureLater as x:
                    waiting.append(x); continue
                except Exception as e:
                    log(f"the skin {w['file']} was not drawn ({scrub(e)[:120]}): its place stays as it is drawn today", "WARN", ep); continue
                _check_skin(w, dest, ref, text0, attempt, fault, False)
        if waiting:
            raise SL.PictureLater(f"{len(waiting)} painted skin orders out")
    else:
        for w in missing:
            if stop or started >= cap_now():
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
                    if isinstance(p, dict): p.setdefault("skins_bought", []).append(w["file"])      # the film's gate counts what is bought against what is still planned
                    have.add(w["file"])
                    break
                if attempt == 0:
                    continue
                _away(dest)
                log(f"the skin {w['file']} was refused twice ({fault}): its place stays as it is drawn today", "WARN", ep)
                break
    heads = _heads_for((script or {}).get("rows") or [])
    for n in heads:      # copied into the film folder like a kept skin; lay fetches them again on the drawing machines
        dest = os.path.join(wd, n)
        if not os.path.exists(dest): _fetch(n, dest)
    used = [w["file"] for w in want if w["file"] in have]
    for n in heads:
        if n not in used: used.append(n)
    return {"used": used, "bought": bought, "inr": round(spent, 2)}

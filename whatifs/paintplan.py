"""FROM A FINISHED SCRIPT TO PAINTINGS AND SHOTS: painter sheets, painted shots and one plan a shot, all written by code and the shot writer's model, buying and drawing nothing. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import json, re
from collections import Counter

from whatifs import comicwrite as CW
from whatifs import paintshot as PS
from whatifs.core import S
from whatifs.skyfx import PIECES

PAINT_STYLE = "Drawn like a top cartoon film with cinematic light: bold clean ink lines of changing width, rich painted shading in flat steps, strong rim light, deep shadows, saturated colours. Original, not resembling any known film, comic, game or anime. No text, no watermark, no frame lines."
PAINT_ROLE, SHEETS_INR, SHOTS_INR = "story_reader", 18, 18
SHEETS_STEP, SHOTS_STEP = "paint_sheets", "paint_shots"
KINDS = ("figure", "faces", "place", "things")
CORNERS = ("top left", "top right", "bottom left", "bottom right")
CAMERAS = {
    "still": ("the camera stands still", {"push": [1, 1]}),
    "push": ("a slow push in", {"push": [1.02, 1.08]}),
    "pull": ("a slow pull back", {"push": [1.08, 1.0]}),
    "slide": ("a slow slide sideways, no push", {"push": [1, 1], "slide": [-0.04, 0]}),
    "push_slide": ("a slow push in while sliding sideways", {"push": [1.02, 1.08], "slide": [-0.04, 0]}),
}
SIZES = {"whole": 1.0, "waist": 0.85, "face": 0.7, "small": 0.45, "large": 1.2}
ATS = {"left": [-0.18, 0], "centre": [0, 0], "right": [0.18, 0], "low": [0, 0.09], "high": [0, -0.09]}
PATHS = {"still": None, "fall": [0, 0.08], "rise": [0, -0.08], "across": [0.1, 0], "away": [-0.1, 0]}
ORDER_VERBS = ("climb", "come", "open", "stay", "take", "give", "go", "stop", "hold", "run", "look", "watch", "bring", "shut", "push", "pull", "wait", "follow")
KNOWN = ("batman", "superman", "spider-man", "spiderman", "mickey mouse", "disney", "pixar", "marvel comics", "pokemon", "mario", "zelda", "fortnite", "minecraft",
         "harry potter", "star wars", "star trek", "anime style", "in the style of")
BLOOD = re.compile(r"\b(blood|bloody|bleeding|bleeds|wound|wounds|wounded|gore|gash)\b", re.I)
WRITING = re.compile(r"\b(written|writing|write|writes|letters?|captions?|subtitles?|text|words on|word on|sign saying|sign says|label saying|label says)\b", re.I)
CLOSE = ("face", "close", "close-up", "closeup", "eyes")


def on():
    """Is the painted plan on (the cell PAINTED_ON)? Off, sheets and shots ask nothing and return nothing."""
    return bool(S("PAINTED_ON", bool))


def _max():
    try: return max(0, int(S("PAINT_SHEETS_MAX", int)))
    except Exception: return 14


def menu():
    """Every word a painted shot may use, one line each: cameras, sizes, places, paths, then every piece that exists with the first line of its own docstring - built from paintshot, poses and PIECES, never typed twice."""
    out = [f"camera {w}: {d}" for w, (d, _c) in CAMERAS.items()]
    out += [f"size {w}: size {v:g} of the picture width" for w, v in SIZES.items()]
    out += [f"at {w}: stands {w}" for w in ATS]
    out += [f"path {w}: the thing travels on path {w}" for w in PATHS]
    out += ["layer place: the place without its figure, behind everything", "layer alive: a being that stands and lives (breath, blink, hair)",
            "layer poses: one being changes between painted poses of one figure sheet",
            "layer face: head and shoulders, speaking or still", "layer thing: one thing alone travelling on its path"]
    for n in sorted(PIECES):
        doc = " ".join((PIECES[n].__doc__ or n).split())
        out.append(f"piece: {n} - {doc.split('.')[0] if doc else n}")
    return "\n".join(out)


# ------------------------------------------------------------------ the paper: a finished script, as lines or shots

def _paper_shots(paper):
    if isinstance(paper, dict):
        rows = paper.get("shots") or paper.get("lines") or paper.get("script") or []
    elif isinstance(paper, list): rows = paper
    else: rows = []
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict): continue
        s = dict(r); s.setdefault("n", i + 1); out.append(s)
    out.sort(key=lambda s: s.get("n") if isinstance(s.get("n"), int) else 0)
    return out


def _texts(shot):
    return " ".join(str(v) for k, v in shot.items() if k not in ("n", "secs") and isinstance(v, (str, int, float)))


def _speaker(shot):
    for k in ("who", "words", "speaker", "says"):
        v = shot.get(k)
        if isinstance(v, str) and v.strip(): return v.strip()
        if isinstance(v, list) and v and isinstance(v[0], str) and v[0].strip(): return v[0].strip()
    return ""


def _beings(shot):
    out = set()
    for k in ("who", "words", "speaker", "being", "beings", "cast", "people"):
        v = shot.get(k)
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, str) and x.strip() and (k != "words" or len(x.split()) <= 3):
                out.add(x.strip().lower())
    sp = _speaker(shot)
    if sp: out.add(sp.lower())
    return out


def _word_in(name, text):
    return bool(name) and re.search(rf"\b{re.escape(str(name).lower())}\b", str(text).lower()) is not None


def _appearances(name, shots):
    name = str(name).lower()
    return sum(1 for s in shots if name in _beings(s) or _word_in(name, _texts(s)))


def _close_speakers(shots):
    out = set()
    for s in shots:
        vals = [str(s.get(k) or "").lower() for k in ("size", "view", "camera", "shot")]
        if s.get("close") is True or s.get("close_up") is True or any(v in CLOSE for v in vals):
            sp = _speaker(s)
            if sp: out.add(sp.lower())
    return out


def _forbidden(text):
    t = str(text or ""); out = []
    if BLOOD.search(t): out.append("blood or wounds are not drawn")
    if WRITING.search(t): out.append("writing in the picture is not asked")
    low = t.lower()
    if any(k in low for k in KNOWN): out.append("a known film, comic, game or person is named")
    return out


def _ground(sheet):
    if sheet.get("kind") == "place": return "none"
    blob = " " + str(sheet.get("look") or "").lower() + " " + " ".join(str(f.get("text") or "").lower() for f in sheet.get("fields") or []) + " "
    return "magenta" if re.search(r"\bgreen\b", blob) else "green"


def sheet_faults(raw, paper, most=None):
    """What painter sheets as written break, each one plain mend sentence: shape, unique names, a field no shot of the script can use, a being in more than two shots with no figure sheet, close words with no faces sheet, forbidden field words, and more than PAINT_SHEETS_MAX sheets."""
    most = _max() if most is None else most; shots = _paper_shots(paper); F = []
    if not isinstance(raw, list) or not raw: return ["the sheets are no list, or none at all"]
    if len(raw) > most: F.append(f"{len(raw)} sheets, at most {most} sheets (PAINT_SHEETS_MAX)")
    blob = " ".join(_texts(s) for s in shots).lower(); tokens = set(re.findall(r"[a-z0-9]+", blob))
    ids, names, ofs = set(), set(), {}
    for sh in raw:
        if not isinstance(sh, dict): F.append("a sheet is no table"); continue
        sid, kind, of = str(sh.get("id") or "").strip(), str(sh.get("kind") or ""), str(sh.get("of") or "").strip()
        if not sid: F.append("a sheet has no id")
        elif sid in ids: F.append(f"sheet '{sid}' is there twice")
        ids.add(sid)
        if kind not in KINDS: F.append(f"sheet '{sid}': kind '{kind}' is not figure, faces, place or things")
        if not of: F.append(f"sheet '{sid}': of is empty")
        if not str(sh.get("look") or "").strip(): F.append(f"sheet '{sid}': look is empty")
        fields = sh.get("fields")
        if not isinstance(fields, list) or len(fields) != 4:
            F.append(f"sheet '{sid}': fields are not four"); fields = fields if isinstance(fields, list) else []
        ofs.setdefault(of.lower(), set()).add(kind)
        for f in fields:
            if not isinstance(f, dict): F.append(f"sheet '{sid}': a field is no table"); continue
            nm, tx = str(f.get("name") or "").strip(), str(f.get("text") or "").strip()
            if not nm: F.append(f"sheet '{sid}': a field has no name"); continue
            if nm.lower() in names: F.append(f"field '{nm}' is there twice")
            names.add(nm.lower())
            if not tx: F.append(f"field '{nm}': text is empty")
            for why in _forbidden(tx): F.append(f"field '{nm}': {why}")
            used = nm.lower() in blob or _word_in(of, blob) or any(len(w) >= 3 and w in tokens for w in re.findall(r"[a-z0-9]+", nm.lower()))
            if shots and not used: F.append(f"field '{nm}' is used by no shot of the script: give it to a shot or take it out")
    speakers = {b for s in shots for b in _beings(s)}
    for name in sorted(speakers):
        if _appearances(name, shots) > 2 and "figure" not in ofs.get(name, ()):
            F.append(f"'{name}' is in more than two shots and has no figure sheet")
    for name in sorted(_close_speakers(shots)):
        if "faces" not in ofs.get(name, ()):
            F.append(f"'{name}' speaks in close view and has no faces sheet")
    return F


def _norm_sheets(raw):
    out = []
    for sh in raw:
        s = {"id": " ".join(str(sh.get("id") or "").split()), "kind": str(sh.get("kind") or ""), "of": " ".join(str(sh.get("of") or "").split()),
             "look": " ".join(str(sh.get("look") or "").split()),
             "fields": [{"name": " ".join(str(f.get("name") or "").split()), "text": " ".join(str(f.get("text") or "").split())} for f in sh.get("fields") or []]}
        s["ground"] = _ground(s); out.append(s)
    return out


def _read_sheets(d, paper):
    raw = d.get("sheets") if isinstance(d, dict) else d
    F = sheet_faults(raw, paper)
    if F: raise ValueError("; ".join(F))
    return _norm_sheets(raw)


def sheets_system():
    kinds = ("figure = ONE being, whole body, four poses, same size, same side, flat ground, nothing crossing its field; "
             "faces = ONE being, head and shoulders, four faces: still, speaking (mouth open), and two feelings the script needs; "
             "place = ONE place four times (as it is, changed by the story, from below, from far), nobody in it, no ground; "
             "things = four single things, each alone on flat ground. "
             "The look sentence must describe this being or place so exactly that it is the same in every sheet. "
             "No field text may hold words of blood or wounds, name a known film, comic, game or person, or ask for writing in the picture.")
    shape = ('{"sheets": [{"id": "a short id", "kind": "figure|faces|place|things", "of": "the being or place name", '
             '"ground": "green|magenta|none", "look": "one sentence", "fields": [{"name": "a field name", "text": "what this field shows"}]}]}')
    return CW._prompt(f"STEP: THE PAINTER'S LIST. One picture of 2 by 2 equal fields is a sheet. At most {_max()} sheets.\n{kinds}\nAnswer ONLY with this JSON:\n{shape}", CW.ONLY_JSON)


class _PaintPurse:
    """The film's money stop for a step comicwrite's price table does not hold (stagewrite._Small's way): sized at its rupees, refused before the ask when the film's stop has no room."""
    def __init__(self, purse): self.p = purse; self.ep = getattr(purse, "ep", "")
    def call(self, ask, step, system, prompt, role=None):
        p = self.p; role = role or PAINT_ROLE
        amount = SHEETS_INR if step == SHEETS_STEP else SHOTS_INR
        mt = CW.sized(role, amount, system, prompt); need = CW.most(role, system, prompt, mt)
        spent = getattr(p, "spent", None); had = float(spent(p.ep) or 0) if callable(spent) else 0.0
        keep, stop = float(getattr(p, "keep", 0.0) or 0), float(getattr(p, "stop", float("inf")) or float("inf"))
        if had + need + keep > stop: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {keep:.0f} kept is over Rs {stop:.0f}")
        try: p.usual += CW.price(role, (CW._in(system, prompt), mt)); p.top += need
        except Exception: pass
        return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)


def _purse(purse):
    return purse if purse is not None else CW.Purse("", spent=lambda ep: 0, keep=0, stop=float("inf"))


def sheets(paper, purse=None, ask=None, book=None):
    """The painter sheets of a finished script (paper: shots or lines, each with its words, who speaks and its place), asked once of the shot writer's model under the film's purse and stop, and once more when a sheet breaks a law. Off (PAINTED_ON FALSE): nothing is asked and the list is empty."""
    if not on(): return []
    rows = _paper_shots(paper); purse = _purse(purse); ask = ask or CW._door
    system, prompt = sheets_system(), "THE SCRIPT SHOTS\n" + json.dumps(rows)
    make = lambda: CW.ask_read(_PaintPurse(purse), ask, SHEETS_STEP, system, prompt, lambda d: _read_sheets(d, rows))
    return book.get(SHEETS_STEP, purse, make) if book else make()


# ------------------------------------------------------------------ the shots

def _field_maps(sheets_list):
    by, kind, sheet_of = {}, {}, {}
    for s in sheets_list or []:
        for f in s.get("fields") or []:
            by[f["name"]] = s; kind[f["name"]] = s.get("kind"); sheet_of[f["name"]] = str(s.get("of") or "").lower()
    return by, kind, sheet_of


def _layer_fields(layer):
    out = []
    for k in ("place", "alive", "face", "thing"):
        if isinstance(layer.get(k), str): out.append(layer[k])
    if isinstance(layer.get("poses"), list): out += [x for x in layer["poses"] if isinstance(x, str)]
    return out


def _is_order(shot):
    words = re.findall(r"[a-z]+", " ".join(str(shot.get(k) or "") for k in ("say", "text", "line", "seen")).lower())
    return any(w in ORDER_VERBS for w in words[:3])


def _hero(rows):
    sp = [_speaker(s).lower() for s in rows if _speaker(s)]
    if not sp: return ""
    top = Counter(sp).most_common()
    best = max(n for _w, n in top); return next(w for w, n in top if n == best)


def _order_ns(rows):
    hero = _hero(rows)
    return {s["n"] for s in rows if hero and _speaker(s).lower() == hero and _is_order(s)}


def _main(shot):
    for l in shot.get("layers") or []:
        for k in ("alive", "face", "thing"):
            if isinstance(l.get(k), str): return l[k]
        if isinstance(l.get("poses"), list) and l["poses"]: return l["poses"][0]
    for l in shot.get("layers") or []:
        if isinstance(l.get("place"), str): return l["place"]
        if isinstance(l.get("piece"), str): return l["piece"]
    return None


def _size_of(shot):
    if shot.get("size") is not None: return shot["size"]
    for l in shot.get("layers") or []:
        if "alive" in l and l.get("size") is not None: return l["size"]
        if "poses" in l and l.get("size") is not None: return l["size"]
    return None


def _tremble(shot):
    vals = [shot.get("tremble")] + [l.get("tremble") for l in shot.get("layers") or []]
    nums = [float(v) for v in vals if isinstance(v, (int, float))]
    return max(nums) if nums else 0.0


def _acts(shot):
    for l in shot.get("layers") or []:
        if "poses" in l: return True
        if "piece" in l: return True
        if "thing" in l and l.get("path") not in (None, "still"): return True
    return False


def shot_faults(raw, paper, sheets_list):
    """What painted shots as written break, each line "shot n: ..." for the one mend round: seconds, unknown fields, poses, pieces, cameras, paths and sizes, a shot that neither acts nor reacts, a long shot with no second pose, piece or camera change, neighbours of one main field and size, a hero order with no trembling half second after it, and a figure with no place behind it."""
    rows = _paper_shots(paper); _by, kind, sheet_of = _field_maps(sheets_list); F = []
    if not isinstance(raw, list): return ["the shots are no list"]
    shots = sorted([s for s in raw if isinstance(s, dict)], key=lambda s: s.get("n") if isinstance(s.get("n"), int) else 0)
    orders = _order_ns(rows); last_shown, prev = {}, None
    for s in shots:
        n = s.get("n"); layers = s.get("layers") if isinstance(s.get("layers"), list) else []
        secs = s.get("secs")
        if not isinstance(secs, (int, float)) or not 1.5 <= float(secs) <= 7: F.append(f"shot {n}: secs {secs} outside 1.5 to 7")
        for l in layers:
            if not isinstance(l, dict): F.append(f"shot {n}: a layer is no table"); continue
            for f in _layer_fields(l):
                if f not in kind: F.append(f"shot {n}: field '{f}' is not on any sheet")
            if "poses" in l:
                ps = l.get("poses")
                if not isinstance(ps, list) or not 2 <= len(ps) <= 3 or len({sheet_of.get(x) for x in ps if isinstance(x, str)}) != 1 or any(kind.get(x) != "figure" for x in ps if isinstance(x, str)):
                    F.append(f"shot {n}: poses must be 2 to 3 fields of one figure sheet")
            if "piece" in l and l.get("piece") not in PIECES: F.append(f"shot {n}: piece '{l.get('piece')}' is not in the menu")
            if "thing" in l and l.get("path") not in PATHS: F.append(f"shot {n}: thing path '{l.get('path')}' is not in the menu")
            sz = l.get("size")
            if isinstance(sz, str) and sz not in SIZES: F.append(f"shot {n}: size '{sz}' is not in the menu")
        if isinstance(s.get("size"), str) and s["size"] not in SIZES: F.append(f"shot {n}: size '{s['size']}' is not in the menu")
        if s.get("camera") not in CAMERAS: F.append(f"shot {n}: camera '{s.get('camera')}' is not in the menu")
        acts = _acts(s); reacts = False
        for l in layers:
            if "face" in l and isinstance(l.get("face"), str): reacts = True
            if "alive" in l and isinstance(l.get("alive"), str) and sheet_of.get(l["alive"]) is not None and l["alive"] != last_shown.get(sheet_of[l["alive"]]): reacts = True
        if _tremble(s) >= 0.5: reacts = True
        if not acts and not reacts: F.append(f"shot {n}: nothing acts or reacts (no poses, piece or moving thing, and no new face or alive field for its being)")
        long_change = any("poses" in l or "piece" in l for l in layers) or (s.get("camera") in CAMERAS and s.get("camera") != "still")
        if isinstance(secs, (int, float)) and float(secs) > 4 and not long_change:
            F.append(f"shot {n}: over 4 s with no second pose, piece or camera change")
        if prev is not None and _main(s) is not None and _main(s) == _main(prev) and _size_of(s) is not None and _size_of(s) == _size_of(prev):
            F.append(f"shot {n}: same main field and size as shot {prev.get('n')}; change the size or the field")
        if prev is not None and prev.get("n") in orders and not (_tremble(s) >= 0.5 and not acts):
            F.append(f"shot {n}: after the hero order in shot {prev.get('n')}, nothing but trembling for half a second")
        fig_at = next((i for i, l in enumerate(layers) if any(k in l for k in ("alive", "poses", "face"))), None)
        if fig_at is not None:
            has_place = any("place" in l for l in layers[:fig_at]); cover = any(l.get("cover") is True for l in layers if "piece" in l)
            if not has_place and not cover: F.append(f"shot {n}: place must stand behind every figure (or a piece covers the whole picture)")
        for l in layers:
            for f in (l.get("alive"), l.get("face")):
                if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
            if isinstance(l.get("poses"), list):
                for f in l["poses"]:
                    if isinstance(f, str) and sheet_of.get(f): last_shown[sheet_of[f]] = f
        prev = s
    return F


def _read_shots(d, paper):
    raw = d.get("shots") if isinstance(d, dict) else d; rows = _paper_shots(paper)
    if not isinstance(raw, list): raise ValueError("the shots are no list")
    out = []
    for s in raw:
        if not isinstance(s, dict): raise ValueError("a shot is no table")
        if not isinstance(s.get("n"), int) or isinstance(s.get("n"), bool): raise ValueError("a shot has no number")
        if not isinstance(s.get("secs"), (int, float)): raise ValueError(f"shot {s.get('n')}: secs is no number")
        if not isinstance(s.get("layers"), list) or not s["layers"]: raise ValueError(f"shot {s.get('n')}: layers are empty")
        for l in s["layers"]:
            if not isinstance(l, dict) or not any(k in l for k in ("place", "alive", "poses", "face", "thing", "piece")): raise ValueError(f"shot {s.get('n')}: a layer is none of place, alive, poses, face, thing, piece")
        out.append({"n": s["n"], "secs": float(s["secs"]), "layers": copy_layers(s["layers"]), "camera": s.get("camera"), "words": s.get("words") if isinstance(s.get("words"), str) else "",
                    **({"size": s["size"]} if "size" in s else {}), **({"tremble": s["tremble"]} if "tremble" in s else {}), **({"light": s["light"]} if "light" in s else {})})
    want = [r["n"] for r in rows]
    if sorted(s["n"] for s in out) != want: raise ValueError(f"the shots are not one a script shot ({', '.join(map(str, want))})")
    return sorted(out, key=lambda s: s["n"])


def copy_layers(layers):
    return json.loads(json.dumps(layers))


def shots_system(sheets_list):
    lines = []
    for s in sheets_list or []:
        names = ", ".join(f["name"] for f in s.get("fields") or [])
        lines.append(f"{s.get('kind')} of {s.get('of')} (sheet {s.get('id')}): {names}")
    shape = ('{"shots": [{"n": 1, "secs": 3, "layers": [{"place": "a field"}], "camera": "one word of the menu", "words": "who speaks"}]}\n'
             'A layer is one of {"place": field}, {"alive": field, "size": word, "at": word}, {"poses": [2 to 3 fields of ONE figure sheet], "when": [seconds]}, '
             '{"face": field, "speaks": true or false}, {"thing": field, "path": word}, {"piece": a name of the menu}.')
    return CW._prompt("STEP: THE PAINTED SHOTS. Give one shot for each shot of the script, secs 1.5 to 7. Every shot acts (poses, a piece, a thing on its path) or reacts (a face, or an alive figure in a new field of its being). "
                      "No shot over 4 s without a second pose, a piece or a camera change. No two neighbours with the same main field and the same size. "
                      "After an order spoken by the hero, the next shot holds nothing but trembling for half a second (\"tremble\": 0.5 on its alive layer). A place stands behind every figure unless a piece covers the whole picture (\"cover\": true).\n"
                      + menu() + "\nTHE SHEETS\n" + "\n".join(lines) + "\n" + shape, CW.ONLY_JSON)


def _safe_shot(row, sheets_list, secs_hint=None, follows_order=False):
    place_field = None; being = _speaker(row).lower()
    if not being:
        for k in ("being", "beings"):
            v = row.get(k)
            if isinstance(v, str) and v.strip(): being = v.strip().lower(); break
            if isinstance(v, list) and v: being = str(v[0]).strip().lower(); break
    if not being or not any(s.get("kind") == "figure" and str(s.get("of") or "").lower() == being for s in sheets_list or []):
        text = _texts(row).lower(); cands = [str(s.get("of") or "").lower() for s in sheets_list or [] if s.get("kind") == "figure"]
        hit = next((c for c in sorted(cands, key=len, reverse=True) if c and _word_in(c, text)), None)
        being = hit or being
    for s in sheets_list or []:
        if s.get("kind") == "place" and str(s.get("of") or "").lower() == str(row.get("place") or "").lower() and s.get("fields"): place_field = s["fields"][0]["name"]; break
    if not place_field:
        for s in sheets_list or []:
            if s.get("kind") == "place" and s.get("fields"): place_field = s["fields"][0]["name"]; break
    alive_field = None
    for s in sheets_list or []:
        if s.get("kind") in ("figure", "faces") and str(s.get("of") or "").lower() == being and s.get("fields"):
            alive_field = next((f["name"] for f in s["fields"] if s.get("kind") == "figure"), None) or s["fields"][0]["name"]
            if s.get("kind") == "figure": break
    if not alive_field:
        for s in sheets_list or []:
            if s.get("kind") == "figure" and s.get("fields"): alive_field = s["fields"][0]["name"]; break
    layers = []
    if place_field: layers.append({"place": place_field})
    else: layers.append({"piece": sorted(PIECES)[0], "cover": True})
    if alive_field:
        alive = {"alive": alive_field, "size": "whole", "at": "centre"}
        if follows_order: alive["tremble"] = 0.5
        layers.append(alive)
    secs = secs_hint if isinstance(secs_hint, (int, float)) else row.get("secs") if isinstance(row.get("secs"), (int, float)) else 3
    return {"n": row.get("n"), "secs": round(min(7.0, max(1.5, float(secs))), 3), "layers": layers, "camera": "push", "words": _speaker(row), "light": True}


def shots(paper, sheets_list, purse=None, ask=None, book=None):
    """One painted shot for each shot of a finished script, asked once of the shot writer's model under the film's purse and stop; broken shots go back in one mend round naming each shot, and a shot still wrong becomes the safe one (its place, its being alive, slow push, light) - the film never stops for a shot. Off: nothing is asked and the list is empty."""
    if not on(): return []
    rows = _paper_shots(paper); purse = _purse(purse); ask = ask or CW._door
    system = shots_system(sheets_list); prompt = "THE SCRIPT SHOTS\n" + json.dumps(rows) + "\nTHE SHEETS\n" + json.dumps(sheets_list or [])
    def ask_once(pr):
        return CW.ask_read(_PaintPurse(purse), ask, SHOTS_STEP, system, pr, lambda d: _read_shots(d, rows))
    def make():
        try: first = ask_once(prompt)
        except CW.Held as e:
            if str(e).startswith("money:"): raise
            return [_safe_shot(r, sheets_list) for r in rows]
        faults = shot_faults(first, rows, sheets_list)
        if faults:
            mend = prompt + "\nMEND THESE SHOTS:\n" + "\n".join(faults)
            try: first = ask_once(mend)
            except CW.Held as e:
                if str(e).startswith("money:"): raise
        bad = {int(m.group(1)) for f in shot_faults(first, rows, sheets_list) for m in [re.match(r"shot (\d+):", f)] if m}
        orders = _order_ns(rows); by = {s["n"]: s for s in first}; out = []
        for i, r in enumerate(rows):
            s = by.get(r["n"])
            if s is None or r["n"] in bad:
                out.append(_safe_shot(r, sheets_list, s.get("secs") if s else None, follows_order=(i > 0 and rows[i - 1]["n"] in orders))); continue
            s = dict(s); s["words"] = _speaker(r); s["secs"] = float(s["secs"]); out.append(s)
        return out
    return book.get(SHOTS_STEP, purse, make) if book else make()


# ------------------------------------------------------------------ the painter's order and one plan

def order(sheet):
    """The exact order to the picture maker for one sheet: its four fields named by their corner, the look sentence, the ground, and the style line."""
    ground = {"green": "plain flat green everywhere behind the subject", "magenta": "plain flat magenta everywhere behind the subject",
              "none": "no flat ground colour; every field is a full picture"}.get(sheet.get("ground") or "green", "plain flat green everywhere behind the subject")
    lines = [f"One picture of 2 by 2 equal fields: {sheet.get('kind')} of {sheet.get('of')}.",
             f"Look, the same in every field: {sheet.get('look')}",
             f"Ground: {ground}."]
    for corner, f in zip(CORNERS, sheet.get("fields") or []):
        lines.append(f"{corner}: {f.get('name')} - {f.get('text')}")
    lines.append(PAINT_STYLE)
    return "\n".join(lines)


def _point(v):
    return [float(v[0]), float(v[1])] if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v) else None


def _size_num(v, default=1.0):
    if isinstance(v, (int, float)): return float(v)
    return SIZES.get(v, default) if isinstance(v, str) else default


def _at_xy(v):
    p = _point(v)
    if p: return p
    return list(ATS.get(v, [0, 0])) if isinstance(v, str) else [0, 0]


def _to_xy(v):
    p = _point(v)
    if p: return p
    return {"left": [0.32, 0.92], "right": [0.68, 0.92], "low": [0.5, 0.97], "high": [0.5, 0.87]}.get(v, [0.5, 0.92]) if isinstance(v, str) else [0.5, 0.92]


def _pose_size(v):
    if isinstance(v, (int, float)): return float(v)
    return {"whole": 0.7, "waist": 0.55, "face": 0.4, "small": 0.35, "large": 0.85}.get(v, 0.7) if isinstance(v, str) else 0.7


def _breath_fields(chest):
    return [{"kind": "swell", "at": list(chest), "r": [.16, .14], "k": .022, "when": {"f": .29}},
            {"kind": "pull", "at": list(chest), "r": [.26, .17], "d": [.0008, -.005], "when": {"f": .29}}] if chest else []


def _hair_field(hair):
    if isinstance(hair, dict) and isinstance(hair.get("still"), list):
        return {"kind": "wave", "r": .17, "amp": .0085, "f": .85, "len": .17, "lean": [-.012, -.004], **hair}
    if hair is True:
        return {"kind": "wave", "r": .17, "amp": .0085, "f": .85, "len": .17, "lean": [-.012, -.004], "still": [[.2, .05], [.8, .05], [.8, .3], [.2, .3]]}
    return None


def plan(shot, files, sheets_list=None):
    """One painted shot as paintshot's own plan (film): field names become the picture files given in files ({pic, eyes, mouth, chest, hair, ground}), a point that is missing leaves blink, breath or hair out, and the plan is refused unless paintshot.check accepts it without drawing."""
    files = files or {}; ground_by = {}
    for s in sheets_list or []:
        for f in s.get("fields") or []: ground_by[f["name"]] = s.get("ground")
    def info(field):
        if field not in files: raise ValueError(f"no picture for field '{field}'")
        return files[field] or {}
    def pic(field):
        p = info(field).get("pic")
        if not isinstance(p, str) or not p: raise ValueError(f"field '{field}' has no pic")
        return p
    def ground(field): return info(field).get("ground") or ground_by.get(field) or "green"
    layers = []
    for l in shot.get("layers") or []:
        if "place" in l: layers.append(PS.place(pic(l["place"]), near=l.get("near", 0)))
        elif "piece" in l: layers.append(PS.piece(l["piece"], **{k: v for k, v in l.items() if k not in ("piece", "cover")}))
        elif "poses" in l:
            secs = float(shot.get("secs") or 0); whens = l.get("when") if isinstance(l.get("when"), list) else []
            made = []
            for i, field in enumerate(l.get("poses") or []):
                inf = info(field); chest = _point(inf.get("chest")); fs = []
                if chest: fs += _breath_fields(chest)
                hf = _hair_field(inf.get("hair"))
                if hf: fs.append(hf)
                d = {"pic": pic(field), "t": float(whens[i]) if i < len(whens) and isinstance(whens[i], (int, float)) else round(i * secs / max(1, len(l.get("poses") or [])), 3),
                     "to": _to_xy(l.get("at", "centre")), "size": _pose_size(l.get("size", "whole")), "foot": [.5, .97], "fields": fs,
                     "lids": inf["eyes"] if isinstance(inf.get("eyes"), list) else [],
                     **({"green": 1} if ground(field) == "green" else {}), **({"magenta": 1} if ground(field) == "magenta" else {})}
                made.append(d)
            layers.append(PS.poses(*made, near=l.get("near", .5)))
        elif "alive" in l:
            inf = info(l["alive"]); moves = []
            if _tremble({"layers": [l]}) >= 0.5: moves.append({"kind": "pull", "at": _point(inf.get("chest")) or [.5, .5], "r": .3, "d": [.004, 0], "when": {"shake": 1.0}})
            hf = _hair_field(inf.get("hair"))
            layers.append(PS.living(pic(l["alive"]), near=l.get("near", .6), green=1 if ground(l["alive"]) == "green" else 0, magenta=1 if ground(l["alive"]) == "magenta" else 0,
                                    hair={k: v for k, v in hf.items() if k != "kind"} if hf else None,
                                    breath=_point(inf.get("chest")), eyes=inf.get("eyes") if isinstance(inf.get("eyes"), list) else [],
                                    size=_size_num(l.get("size", "whole")), shift=_at_xy(l.get("at", "centre")), moves=moves))
        elif "face" in l:
            inf = info(l["face"]); moves = []
            mouth = _point(inf.get("mouth"))
            if l.get("speaks") and mouth: moves.append({"kind": "pull", "at": mouth, "r": .12, "d": [0, .012], "when": {"f": 2.0}})
            hf = _hair_field(inf.get("hair"))
            layers.append(PS.living(pic(l["face"]), near=l.get("near", .8), green=1 if ground(l["face"]) == "green" else 0, magenta=1 if ground(l["face"]) == "magenta" else 0,
                                    hair={k: v for k, v in hf.items() if k != "kind"} if hf else None,
                                    breath=_point(inf.get("chest")), eyes=inf.get("eyes") if isinstance(inf.get("eyes"), list) else [],
                                    size=_size_num(l.get("size", "face")), shift=_at_xy(l.get("at", "centre")), moves=moves))
        elif "thing" in l:
            inf = info(l["thing"]); d = PATHS.get(l.get("path"), None); moves = []
            if d: moves.append({"kind": "pull", "at": [.5, .5], "r": .3, "d": list(d), "when": {"t0": 0, "t1": float(shot.get("secs") or 0)}})
            layers.append(PS.living(pic(l["thing"]), near=l.get("near", .65), green=1 if ground(l["thing"]) == "green" else 0, magenta=1 if ground(l["thing"]) == "magenta" else 0,
                                    size=_size_num(l.get("size", "small")), shift=_at_xy(l.get("at", "centre")), moves=moves))
        else: raise ValueError("a layer is none of place, alive, poses, face, thing, piece")
    if shot.get("camera") not in CAMERAS: raise ValueError(f"camera '{shot.get('camera')}' is not in the menu")
    light = shot.get("light")
    light_list = light if isinstance(light, list) else ([{"x0": .2, "x1": .8, "t0": 0, "t1": float(shot.get("secs") or 0), "w": .25, "top": [.5, 0.0], "col": [255, 240, 205], "k": .4}] if light else [])
    P = PS.film(layers, secs=float(shot.get("secs")), camera=json.loads(json.dumps(CAMERAS[shot["camera"]][1])), light=light_list,
                blink=shot.get("blink") if isinstance(shot.get("blink"), list) else ())
    PS.check(P)
    return P

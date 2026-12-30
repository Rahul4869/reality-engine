"""The painted road's answers put right by code: a wrong form never stops a film, a wrong sheet or shot costs that one alone. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import copy, json, re

from whatifs.core import log

ROLES = ("front", "body", "close", "word", "pieces")
KIND_SAID = {"face": "faces", "figures": "figure", "places": "place", "thing": "things", "moves": "move", "forces": "force"}
CAMERA_SAID = {"static": "still", "none": "still", "fixed": "still", "zoom": "push", "zoom_in": "push", "push_in": "push", "push-in": "push",
               "zoom_out": "pull", "pull_out": "pull", "pan": "slide", "tracking": "follow", "track": "follow"}
SIZE_SAID = {"full": "whole", "wide": "whole", "medium": "waist", "close": "face", "close-up": "face", "closeup": "face", "big": "large", "tiny": "small"}
LAYER_SAID = {"background": "place", "bg": "place", "figure": "alive", "character": "alive", "object": "thing", "effect": "piece", "fx": "piece"}
# the plainest right fields of a sheet, one each: what stands where the answer's own field cannot
PLAIN = {
    "figure": [("stands firm", "stands firm and ready, seen straight at us"), ("strikes", "strikes with the whole body, seen from the side"),
               ("leaps", "leaps with both arms high, from low down"), ("falls back", "falls back with arms flung out, from above")],
    "back": [("standing", "standing, seen from behind"), ("arm raised", "arm raised, seen from behind"),
             ("walking away", "walking away, seen from behind"), ("on one knee", "on one knee, seen from behind")],
    "faces": [("calm", "a calm face, straight on"), ("speaking", "speaking with an open mouth, three quarters"),
              ("afraid", "full of fear, from above"), ("fierce", "fierce and angry, from below")],
    "place": [("as it is", "the place as it is"), ("changed", "the same view changed by the story"), ("from below", "the place from below"), ("from far", "the place from far")],
    "things": [("first thing", "one plain thing of this place"), ("second thing", "a second plain thing of this place"),
               ("third thing", "a third plain thing of this place"), ("fourth thing", "a fourth plain thing of this place")],
}
# which sheets stay when the answer holds more than the film may buy: the smaller the number, the surer it stays
RANK = {"hero": 0, "place": 1, "force": 2, "faces": 3, "back": 4, "figure": 5, "things": 6, "move": 7, "moment": 8}


def bools(v):
    """"true" and "false" written as strings are true and false, everywhere in an answer."""
    if isinstance(v, dict): return {k: bools(x) for k, x in v.items()}
    if isinstance(v, list): return [bools(x) for x in v]
    if isinstance(v, str) and v.strip().lower() in ("true", "false"): return v.strip().lower() == "true"
    return v


def num(v):
    """A number written as a string is that number; anything else is given back as it is."""
    if isinstance(v, str):
        try:
            f = float(v.strip())
        except ValueError:
            return v
        if f != f or f in (float("inf"), float("-inf")): return v
        return int(f) if f.is_integer() and "." not in v else f
    return v


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and v not in (float("inf"), float("-inf"))


def _line(v):
    if isinstance(v, (list, tuple)): v = ", ".join(str(x) for x in v if x is not None)
    elif isinstance(v, dict): v = ", ".join(f"{k} {x}" for k, x in v.items())
    return " ".join(str(v if v is not None else "").split())


def _key(v):
    return " ".join(re.sub(r"[_\-]+", " ", str(v or "")).lower().split())


# ------------------------------------------------------------------ sheets

def sheet_list(d):
    """The sheets of an answer, however it wrapped them; [] where it holds none."""
    if isinstance(d, dict):
        if "sheets" not in d and (d.get("kind") or d.get("fields")): return [d]
        got = d.get("sheets")
        if got is None: got = next((v for v in d.values() if isinstance(v, list) and any(isinstance(x, dict) and ("fields" in x or "kind" in x) for x in v)), None)
        if isinstance(got, dict): got = [dict(v, id=v.get("id") or k) for k, v in got.items() if isinstance(v, dict)]
    else:
        got = d
    return [x for x in got if isinstance(x, dict)] if isinstance(got, list) else []


def look_table(v):
    """A power_look put right (colour spelled either way, words cleaned), or None where it lacks what, colour or sheet."""
    from whatifs import paintplan as PP
    if isinstance(v, dict) and "colour" not in v and "color" in v: v = dict(v, colour=v["color"])
    return PP._power_look_shape(v)


def _fields(sh, want):
    raw = sh.get("fields")
    if isinstance(raw, dict): raw = [{"name": k, "text": v} for k, v in raw.items()]
    out = []
    for i, f in enumerate(raw if isinstance(raw, list) else []):
        if isinstance(f, str): f = {"text": f}
        if not isinstance(f, dict): continue
        name, text = _line(f.get("name")), _line(f.get("text") or f.get("description"))
        if not name and not text: continue
        name = name or f"{sh['id']} {i + 1}"
        out.append(dict(f, name=name, text=text or name))
    return out[:want]


def _move_lines(rows):
    """[(line number, beings)] of the lines that may have a move sheet."""
    from whatifs import paintplan as PP
    return [(r.get("n"), sorted(PP._beings(r))) for r in rows if PP._deed(r)]


def moves_order(rows):
    got = [f"line {n} ({', '.join(who)})" for n, who in _move_lines(rows) if who]
    return "MOVE SHEETS ONLY FOR: " + "; ".join(got) if got else "MOVE SHEETS ONLY FOR: none, no line of this script may have a move sheet"


def _shout_being(rows):
    from whatifs import paintplan as PP
    return next((PP._speaker(r) for r in rows if PP._shout_order(r) and PP._speaker(r)), "") or "the order"


def form_sheets(raw, rows):
    """Each sheet as the laws read it: ids, kinds, layouts, fields and counts put right by code; what no film may buy is left out with a note."""
    from whatifs import paintplan as PP
    out, ids, notes = [], set(), []
    for sh in raw:
        sh = dict(sh)
        kind = _key(sh.get("kind"))
        kind = KIND_SAID.get(kind, kind)
        if kind not in PP.KINDS:
            said = _key(sh.get("layout"))
            kind = "figure" if said == "row" else "move" if said == "six" else kind
        sh["kind"] = kind
        sh["of"] = _line(sh.get("of"))
        if kind == "force" and not sh["of"]: sh["of"] = _shout_being(rows)
        sid = _line(sh.get("id")) or _key(f"{kind} {sh['of']}") or "sheet"
        base, i = sid, 2
        while _key(sid) in ids: sid, i = f"{base} {i}", i + 1
        ids.add(_key(sid)); sh["id"] = sid
        sh["look"] = _line(sh.get("look"))
        if kind == "force" and not sh["look"]: sh["look"] = "the unseen force of the shouted order, in its own light"
        for k, ok in (("facing", ("left", "right")), ("pace", tuple(PP.STRIDE_COVER))):
            if k in sh:
                sh[k] = _key(sh[k])
                if sh[k] not in ok: sh.pop(k)
        if kind != "move": sh.pop("stride", None)
        stride = sh.get("stride") is True
        wide = kind == "figure" and _key(sh.get("layout")) == "grid"
        sh["layout"] = "grid" if stride or wide else PP.LAYOUT_BY_KIND.get(kind, "grid")
        want = 4 if stride else PP.FIELDS_BY_KIND.get(kind, 4)
        if kind == "force":
            roles = ("front", "body", "close", "word" if PP._shouted_word(rows) else "pieces")
            sh["fields"] = [{"name": r, "text": PP._force_sentence(r, PP._shouted_word(rows))} for r in roles]
        else:
            sh["fields"] = _fields(sh, want)
        if "expects" in sh:
            v = sh["expects"]
            if isinstance(v, str): v = re.split(r"[;,]", v)
            v = list(dict.fromkeys(_line(x) for x in v if _line(x) and not PP.WRITING.search(_line(x)))) if isinstance(v, list) else []
            if v: sh["expects"] = v[:6]
            else: sh.pop("expects")
        for k in ("power_look", "foe_power_look"):
            if k in sh:
                got = look_table(sh[k])
                if got: sh[k] = got
                else: sh.pop(k); notes.append(f"sheet '{sid}': its {k} lacks what, colour or sheet and is left out")
        out.append(sh)
    lines = _move_lines(rows)
    kept = []
    for sh in out:
        of = sh["of"].lower()
        if sh["kind"] == "move" and sh.get("stride") is not True:
            named = any(PP._word_in(sh["of"], PP._texts(r)) or of in PP._beings(r) for r in rows if PP._deed(r))
            if rows and not named:
                log(f"painter sheet '{sh['id']}' is dropped: no strike, climax or moment line names '{sh['of']}' (lines: {', '.join(str(n) for n, _w in lines) or 'none'})", "INFO")
                continue
        kept.append(sh)
    if notes: log("painter sheets put right: " + "; ".join(notes)[:300], "INFO")
    return kept


def unique_names(sheets):
    """A field name stands once over all sheets: a later one takes its sheet's id in front, and what in the answer points at it follows."""
    taken = set(ROLES) if any(s["kind"] == "force" for s in sheets) else set()
    for s in sorted(sheets, key=lambda s: s["kind"] != "force"):
        renamed = {}
        for f in s["fields"]:
            old = f["name"]; name, i = old, 2
            if s["kind"] != "force":
                if name.lower() in taken: name = f"{s['id']} {old}"
                while name.lower() in taken: name, i = f"{s['id']} {old} {i}", i + 1
            taken.add(name.lower())
            if name != old: f["name"] = name; renamed[old] = name
        if renamed: _rename_refs(s, renamed)
    return sheets


def _rename_refs(sheet, renamed):
    for f in sheet["fields"]:
        for k in ("ref", "field", "same_as"):
            if f.get(k) in renamed: f[k] = renamed[f[k]]
    for k in ("ref", "field", "same_as"):
        if sheet.get(k) in renamed: sheet[k] = renamed[sheet[k]]


def _rank(sh, hero):
    from whatifs import paintplan as PP
    if PP._is_moment(sh): return RANK["moment"]
    if sh["kind"] == "figure":
        return RANK["back"] if PP._is_back(sh) else RANK["hero"] if sh["of"].lower() == hero else RANK["figure"]
    return RANK.get(sh["kind"], 9)


def _over(sheets):
    """The sheets past a count the film may not buy, in the answer's order."""
    from whatifs import paintplan as PP
    caps = (("move", PP._moves_max(), lambda s: s["kind"] == "move"), ("stride", 3, lambda s: s.get("stride") is True),
            ("force", min(1, PP._force_max()), lambda s: s["kind"] == "force"))      # one force: its four fields are found by their names
    over = {}
    for what, most, of in caps:
        for s in [s for s in sheets if of(s)][max(0, most):]: over[id(s)] = what
    return over


def capped(sheets, rows):
    """Within every count: past the move, stride and force caps a sheet goes; past PAINT_SHEETS_MAX the least needed go first, the answer's order kept."""
    from whatifs import paintplan as PP
    over = _over(sheets)
    for s in sheets:
        if id(s) in over: log(f"painter sheet '{s['id']}' is dropped: more {over[id(s)]} sheets than a film may have", "INFO")
    sheets = [s for s in sheets if id(s) not in over]
    most = PP._max()
    if len(sheets) <= most: return sheets
    hero = PP._hero(rows)
    keep = {id(s) for s in sorted(sheets, key=lambda s: _rank(s, hero))[:max(0, most)]}
    log(f"painter sheets put right: {len(sheets) - len(keep)} more than PAINT_SHEETS_MAX ({most}) are left out", "INFO")
    return [s for s in sheets if id(s) in keep]


def plain_look(of, sheets):
    got = next((s["look"] for s in sheets or [] if s["of"].lower() == of.lower() and s["look"] and s["kind"] in ("figure", "faces", "move", "place")), "")
    return got or f"{of}, the same clothes, hair and colours in every picture"


def plain_sheet(kind, of, sheets, back=False, sid=None):
    """The plainest right sheet of one being or place."""
    from whatifs import paintplan as PP
    sid = sid or f"plain {'back ' if back else ''}{kind} {of}"
    names = PLAIN["back" if back else kind]
    sh = {"id": sid, "kind": kind, "of": of, "look": plain_look(of, sheets), "layout": PP.LAYOUT_BY_KIND[kind],
          "fields": [{"name": f"{sid} {n}", "text": t} for n, t in names]}
    if back: sh["back"] = True
    return sh


def plain_list(rows):
    """Sheets for a script whose planner gave none that can be read: a figure each being, a place each place, a force for a shouted order."""
    from whatifs import paintplan as PP
    hero = PP._hero(rows)
    beings = list(dict.fromkeys(([hero] if hero else []) + [PP._speaker(r).lower() for r in rows if PP._speaker(r)]))
    places = list(dict.fromkeys(_line(r.get("place")) for r in rows if _line(r.get("place"))))
    out = [plain_sheet("figure", b, []) for b in beings] + [plain_sheet("place", p, []) for p in places or ["the place of the story"]]
    if any(PP._shout_order(r) for r in rows):
        out += form_sheets([{"id": "plain force", "kind": "force"}], rows)
    return capped(out, rows)


def _plain_field(sh, i):
    from whatifs import paintplan as PP
    key = "back" if sh["kind"] == "figure" and PP._is_back(sh) else sh["kind"]
    if PP._is_moment(sh):      # a moment field is shown alone: it must hold its beings
        who = " and ".join(str(b) for b in sh.get("beings") or []) or "the beings of the story"
        n, t = f"instant {i + 1}", f"{who} in {sh['of']} at the peak of the deed, seen from {('the side', 'below', 'above', 'the front')[i % 4]}"
    elif sh["kind"] == "move":
        n, t = f"moment {i + 1}", f"the movement at its {PP.MOVE_STAGES[i % len(PP.MOVE_STAGES)]}, seen from the side"
    else:
        n, t = PLAIN.get(key, PLAIN["things"])[i % 4]
    return {"name": f"{sh['id']} {n}", "text": t}


def merge(first, second, faults):
    """The second answer was asked for the wrong sheets alone: each of them is taken from it, what was right stays as it was."""
    from whatifs import paintplan as PP
    who = lambda s: (s["kind"], s["of"].lower(), s["kind"] == "figure" and PP._is_back(s))
    named = " ".join(faults)
    bad = {id(s) for s in first if f"sheet '{s['id']}'" in named or any(f"field '{f['name']}'" in named for f in s["fields"])}
    out, used = list(first), set()
    for i, s in enumerate(out):
        if id(s) not in bad: continue
        j = next((j for j, n in enumerate(second) if j not in used and n["id"] == s["id"]), None)
        if j is None: j = next((j for j, n in enumerate(second) if j not in used and who(n) == who(s)), None)
        if j is not None: out[i] = second[j]; used.add(j)
    have = {who(s) for s in first}; ids = {s["id"] for s in out}
    for j, n in enumerate(second):
        if j not in used and who(n) not in have and n["id"] not in ids: out.append(n)
    order = {n["id"]: j for j, n in enumerate(second)}
    return sorted(out, key=lambda s: order[s["id"]]) if all(s["id"] in order for s in out) else out


def settle(sheets, rows, faults):
    """After the second try: what is still wrong on a sheet is replaced by the plainest right thing, a sheet that cannot be is dropped, a
    sheet that is missing is made plain. Every step is a note."""
    from whatifs import paintplan as PP
    sheets = [copy.deepcopy(s) for s in sheets]
    by_id = {s["id"]: s for s in sheets}
    field_of = {f["name"]: (s, i) for s in sheets for i, f in enumerate(s["fields"])}
    drop, add = set(), []
    for fault in faults:
        m = re.match(r"field '(.*?)': (.*)$", fault)
        if m and m.group(1) in field_of:
            s, i = field_of[m.group(1)]
            if "used by no shot" not in m.group(2): s["fields"][i] = dict(s["fields"][i], text=_plain_field(s, i)["text"])
            continue
        m = re.match(r"'(.*)' (is in more than two shots|speaks in close view|is seen from behind)", fault)
        if m:
            add.append(("faces" if "close view" in m.group(2) else "figure", m.group(1), "behind" in m.group(2)))
            continue
        if fault.startswith("a shouted order needs"):
            add.append(("force", _shout_being(rows), False))
            continue
        m = re.match(r"sheet '(.*?)'( power_look)?[: ] ?(.*)$", fault)
        s = by_id.get(m.group(1)) if m else None
        if s is None:
            if "foe" in fault:
                for x in sheets: x.pop("foe_power_look", None)
            continue
        why = m.group(3)
        if "expects" in why:
            if "differs" not in why and "not an ordinary being" not in why: s.pop("expects", None)
        elif m.group(2) or "power_look" in why:
            s.pop("power_look", None)
        elif why.startswith("fields are not"):
            want = 6 if why.endswith("six") else 4
            s["fields"] = (s["fields"] + [_plain_field(s, i) for i in range(len(s["fields"]), want)])[:want]
        elif why.startswith("look is empty"):
            s["look"] = plain_look(s["of"] or s["id"], sheets)
        elif "not seen from behind" in why:
            s["look"] = PP.FRONT_BAD.sub("", s["look"]).strip(" ,.") or plain_look(s["of"], [])
            s["fields"] = [_plain_field(s, i) if PP.FRONT_BAD.search(f["text"]) else f for i, f in enumerate(s["fields"])]
        elif "back figure sheet shows" in why:
            s["back"] = True
            s["fields"] = [_plain_field(s, i) for i in range(4)]
        elif "no catalogue poses" in why or "camera stands" in why:
            pass      # a pose or a camera word that is still missing is a note
        else:
            drop.add(s["id"])
    out = [s for s in sheets if s["id"] not in drop]
    for kind, of, back in add:
        if kind == "force":
            if not any(s["kind"] == "force" for s in out): out += form_sheets([{"id": "plain force", "kind": "force", "of": of}], rows)
        elif not any(s["kind"] == kind and s["of"].lower() == of.lower() and (kind != "figure" or PP._is_back(s) == back) for s in out):
            out.append(plain_sheet(kind, of, out, back=back))
    return out


def with_hero(sheets, rows):
    """The film cannot stand without a figure sheet of its main being: where the list has none, a plain one is made."""
    from whatifs import paintplan as PP
    hero = PP._hero(rows)
    if hero and not any(s["kind"] == "figure" and s["of"].lower() == hero and not PP._is_back(s) for s in sheets):
        log(f"painter sheets put right: the main being {hero} had no figure sheet: a plain one is made", "INFO")
        sheets = [plain_sheet("figure", hero, sheets)] + sheets
    return sheets


# ------------------------------------------------------------------ shots

def shot_list(d):
    got = d.get("shots") if isinstance(d, dict) else d
    if isinstance(d, dict) and got is None and (d.get("layers") or d.get("cuts")): got = [d]
    if isinstance(got, dict): got = [dict(v, n=v.get("n", num(k))) for k, v in got.items() if isinstance(v, dict)]
    return got if isinstance(got, list) else None


class Sheets:
    """What a shot's layers may name."""
    def __init__(self, sheets_list):
        self.list = [s for s in sheets_list or [] if isinstance(s, dict)]
        self.kind, self.sheet, self.said = {}, {}, {}
        for s in self.list:
            for f in s.get("fields") or []:
                self.kind[f["name"]] = s.get("kind"); self.sheet[f["name"]] = s
                self.said.setdefault(_key(f["name"]), []).append(f["name"])
        self.force = [str(s.get("id") or "") for s in self.list if s.get("kind") == "force"]

    def name(self, v, text=""):
        """The sheet's own spelling of a field the answer names; a name two sheets had is taken from the being the line speaks of."""
        if not isinstance(v, str) or v in self.kind: return v
        got = self.said.get(_key(v))
        if got: return got[0]
        ends = [n for k, names in self.said.items() if k.endswith(" " + _key(v)) for n in names]
        if not ends: return v
        low = str(text).lower()
        return next((n for n in ends if str(self.sheet[n].get("of") or "").lower() in low), ends[0])


def _xy(v):
    if isinstance(v, (list, tuple)) and len(v) == 2:
        v = [num(x) for x in v]
        if all(is_num(x) for x in v): return v
    return None


def _layer(l, ix, secs, text):
    """One layer put right by code, or None where it is none."""
    from whatifs import paintplan as PP
    if isinstance(l, str):
        name = ix.name(l, text); kind = ix.kind.get(name)
        if kind is None: return None
        l = {"place": name} if kind == "place" else {"thing": name, "path": "still"} if kind == "things" else {"face": name} if kind == "faces" else {"alive": name}
    if not isinstance(l, dict): return None
    l = {LAYER_SAID.get(str(k), k) if LAYER_SAID.get(str(k), k) not in l else k: v for k, v in l.items()}
    for k in ("place", "alive", "face", "thing", "carries"):
        if isinstance(l.get(k), str): l[k] = ix.name(l[k], text)
    if isinstance(l.get("alive"), str) and ix.kind.get(l["alive"]) == "faces": l["face"] = l.pop("alive")
    if "piece" in l:
        said = _key(l["piece"]).replace(" ", "_")
        if said in PP.PIECES: l["piece"] = said
    if "thing" in l:
        for k in ("from", "to"):
            if k in l:
                got = _xy(l[k])
                if got and all(-1 <= x <= 2 for x in got): l[k] = got
                else: l.pop(k)
        if isinstance(l.get("path"), str) and _key(l["path"]) in PP.PATHS: l["path"] = _key(l["path"])
    _size(l)
    if "poses" in l:
        ps = l["poses"] if isinstance(l["poses"], list) else [l["poses"]]
        ps = [ix.name(x, text) for x in ps if isinstance(x, str)]
        if len(ps) > 4 and all(x in ix.sheet and ix.sheet[x] is ix.sheet[ps[0]] and ix.kind[x] == "figure" for x in ps): ps = ps[:4]
        l["poses"] = ps
        if len(ps) == 1:
            l["face" if ix.kind.get(ps[0]) == "faces" else "alive"] = ps[0]
            l.pop("poses"); l.pop("when", None)
        elif isinstance(l.get("when"), list):
            l["when"] = [num(x) for x in l["when"]]
    if isinstance(l.get("change"), dict):
        ch = dict(l["change"])
        for k in ("from", "to"): ch[k] = ix.name(ch.get(k), text)
        if _key(ch.get("way")) in PP.CHANGE_WAYS: ch["way"] = _key(ch.get("way"))
        cs, at = num(ch.get("secs")), num(ch.get("at"))
        ch["secs"] = min(1.5, max(.2, float(cs))) if is_num(cs) else .6
        ch["at"] = min(float(secs), max(0.0, float(at))) if is_num(at) else round(float(secs) * .4, 3)
        l["change"] = ch
    if "force" in l:
        if l["force"] not in ix.force and len(ix.force) == 1: l["force"] = ix.force[0]
        pts = []
        for p in l.get("path") if isinstance(l.get("path"), list) else []:
            if isinstance(p, (list, tuple)) and len(p) >= 2:
                p = [num(x) for x in p[:3]]
                if all(is_num(x) for x in p):
                    pts.append([min(1.0, max(0.0, float(p[0]))), min(1.0, max(0.0, float(p[1]))), float(p[2]) if len(p) > 2 and p[2] > 0 else .3])
        l["path"] = pts[:4] + pts[-1:] if len(pts) > 5 else pts
        go = [num(x) for x in l["go"]] if isinstance(l.get("go"), list) and len(l["go"]) == 2 else []
        if not (len(go) == 2 and all(is_num(x) for x in go)): go = [0.0, round(float(secs) * .8, 3)]
        a = max(0.0, min(float(go[0]), float(secs) - .2))
        l["go"] = [round(a, 3), round(max(a + .2, min(float(go[1]), float(secs))), 3)]
        if l.get("end") not in ("hit", "stay", "at us"): l["end"] = "hit"
        if "say" in l: l["say"] = l["say"] is True
    if "stride" in l:
        if "pace" in l and str(l["pace"]) not in PP.STRIDE_COVER: l.pop("pace")
        for k in ("from", "to"):
            if k in l and not PP._point(l[k]):
                got = _xy(l[k])
                if got: l[k] = got
                else: l.pop(k)
    keys = ("place", "alive", "poses", "face", "thing", "piece", "stride", "change", "carries", "force")
    return l if any(k in l for k in keys) else None


def _size(d):
    from whatifs import paintplan as PP
    if isinstance(d.get("size"), str):
        said = _key(d["size"]).replace(" ", "-")
        said = SIZE_SAID.get(said, said)
        if said in PP.SIZES: d["size"] = said


def _view(v, ix, secs, text):
    """One view (a shot or a cut) put right: its layers (the place before the figures), camera, size and look_at."""
    from whatifs import paintplan as PP
    raw = v.get("layers")
    if isinstance(raw, dict): raw = [raw]
    if isinstance(raw, list):
        layers = [x for x in (_layer(l, ix, secs, text) for l in raw) if x is not None]
        being = lambda l: any(k in l for k in ("alive", "poses", "face", "stride"))
        first = next((i for i, l in enumerate(layers) if being(l)), None)
        back = [l for l in layers if "place" in l or "change" in l]
        if first is not None and back and not any(("place" in l or "change" in l) for l in layers[:first]):
            layers = back + [l for l in layers if "place" not in l and "change" not in l]
        v["layers"] = layers
    elif "layers" in v:
        v["layers"] = []
    if isinstance(v.get("camera"), str):
        said = _key(v["camera"]).replace(" ", "_")
        said = CAMERA_SAID.get(said, said)
        if said in PP.CAMERAS: v["camera"] = said
    _size(v)
    if "look_at" in v:
        got = _xy(v["look_at"])
        if got: v["look_at"] = [min(1.0, max(0.0, x)) for x in got]
        else: v.pop("look_at")
    if "held" in v:
        got = num(v["held"])
        if is_num(got) and got >= 0: v["held"] = got
        else: v.pop("held")


def form_shot(s, ix, row, secs=None):
    """One shot put right by code (numbers, words of the menu, names, cuts, the order of its layers). secs = the seconds it has when it says none."""
    from whatifs import paintplan as PP
    s = bools(s)
    for k in ("n", "secs", "t0", "t1"):
        if k in s: s[k] = num(s[k])
    if isinstance(s.get("lines"), (int, str)): s["lines"] = [s["lines"]]
    if isinstance(s.get("lines"), list): s["lines"] = [x for x in (num(v) for v in s["lines"]) if isinstance(x, int)]
    text = " ".join([PP._texts(row or {}), str(s.get("words") or "")])
    cuts = [dict(c) for c in s["cuts"] if isinstance(c, dict)][:3] if isinstance(s.get("cuts"), list) else []
    if len(cuts) == 1:
        s.update({k: v for k, v in cuts[0].items() if k != "secs"}); cuts = []
    if "cuts" in s:
        if cuts: s["cuts"] = cuts
        else: s.pop("cuts")
    total = s.get("secs") if is_num(s.get("secs")) else secs
    if cuts:
        for c in cuts: c["secs"] = num(c.get("secs"))
        given = [c["secs"] for c in cuts if is_num(c["secs"]) and c["secs"] > 0]
        if total is None: total = sum(given) or 3.0 * len(cuts)
        for c in cuts:
            if not is_num(c["secs"]): c["secs"] = round(float(total) / len(cuts), 3)
        have = sum(c["secs"] for c in cuts)
        if all(c["secs"] > 0 for c in cuts) and abs(have - float(total)) > .02:
            for c in cuts: c["secs"] = round(c["secs"] * float(total) / have, 3)
        for c in cuts:
            c.setdefault("layers", copy.deepcopy(s.get("layers")))
            c.setdefault("size", s.get("size", "whole")); c.setdefault("camera", s.get("camera") or "still")
    if total is None: total = 3.0
    for v in cuts or [s]:
        _view(v, ix, float(v["secs"]) if is_num(v.get("secs")) else float(total), text)
    if cuts: _view(s, ix, float(total), text)
    s["secs"] = total
    hits = s.get("hits")
    if isinstance(hits, dict): hits = [hits]
    if isinstance(hits, list):
        ours = set(PP.hit_names()); out = []
        for h in hits:
            if isinstance(h, dict):
                t, what = num(h.get("t", h.get("time"))), _key(h.get("what")).replace(" ", "_")
                h = dict(h, **({"t": t} if is_num(t) else {}), **({"what": what} if what in ours else {}))
            out.append(h)
        s["hits"] = out
    if isinstance(s.get("feel"), str) and _key(s["feel"]) in PP.FEELS: s["feel"] = _key(s["feel"])
    return s


def settle_shots(shots, sheets_list, row_of, line_path=False):
    """After the second try: what is still wrong inside a shot goes or is put right alone (a layer nobody painted, a word no menu has, a
    missing time or place), so that the shot itself stays."""
    from whatifs import paintplan as PP
    ix, ours = Sheets(sheets_list), set(PP.hit_names())
    for s in shots:
        cuts = [c for c in s.get("cuts") or [] if isinstance(c, dict)]
        for v in [s] + cuts:
            layers = []
            for l in v.get("layers") or []:
                l = dict(l)
                if "piece" in l and l["piece"] not in PP.PIECES: l.pop("piece")
                if "thing" in l and "carries" not in l and "look" not in l and l.get("path") not in PP.PATHS and not (PP._spot(l.get("from")) and PP._spot(l.get("to"))): l["path"] = "still"
                if isinstance(l.get("size"), str) and l["size"] not in PP.SIZES: l.pop("size")
                if isinstance(l.get("change"), dict) and l["change"].get("way") not in PP.CHANGE_WAYS: l["change"] = dict(l["change"], way="left")
                if isinstance(l.get("poses"), list) and l["poses"] and l["poses"][0] in ix.sheet:
                    one = ix.sheet[l["poses"][0]]
                    l["poses"] = [x for x in l["poses"] if ix.sheet.get(x) is one]
                    when = l.get("when") if isinstance(l.get("when"), list) else []
                    if one.get("kind") == "move" and (len(when) != len(l["poses"]) or any(not is_num(x) for x in when) or any(b <= a for a, b in zip(when, when[1:]))):
                        secs = float(v["secs"]) if is_num(v.get("secs")) else 3.0
                        l["when"] = [round(min(3.0, secs) * i / max(1, len(l["poses"]) - 1), 3) for i in range(len(l["poses"]))]
                    if len(l["poses"]) == 1: l["alive"] = l.pop("poses")[0]; l.pop("when", None)
                if any(f not in ix.kind for f in PP._layer_fields(l)):
                    log(f"painted shot {s.get('n')}: a layer that names a field nobody painted is left out", "INFO")
                    continue
                if any(k in l for k in ("place", "alive", "poses", "face", "thing", "piece", "stride", "change", "carries", "force")): layers.append(l)
            if not layers: continue
            being = next((i for i, l in enumerate(layers) if any(k in l for k in ("alive", "poses", "face", "stride"))), None)
            if being is not None and not any("place" in l or "change" in l for l in layers[:being]) and not any("piece" in l and l.get("cover") is True for l in layers):
                place = str((row_of(s) or {}).get("place") or "").lower()
                field = next((x["fields"][0]["name"] for x in ix.list if x.get("kind") == "place" and not PP._is_moment(x) and x.get("fields") and str(x.get("of") or "").lower() == place), None)
                if field: layers = [{"place": field}] + layers
            v["layers"] = layers
            if isinstance(v.get("size"), str) and v["size"] not in PP.SIZES: v.pop("size")
        if isinstance(s.get("hits"), list): s["hits"] = [h for h in s["hits"] if isinstance(h, dict) and h.get("what") in ours and is_num(h.get("t"))]
        if "feel" in s and s["feel"] not in PP.FEELS: s["feel"] = "awe"
        if line_path and not cuts and is_num(s.get("secs")): s["secs"] = min(7.0, max(1.5, float(s["secs"])))
    return shots


def merge_clock(first, second):
    """The second answer holds the wrong shots alone: each takes the place of the shot of its number and of those it covers by more than half.
    An answer that gives every number again is the whole list and stands as it is."""
    named = {s.get("n") for s in second}
    if {s.get("n") for s in first} <= named: return list(second)
    spans = [(float(s["t0"]), float(s["t1"])) for s in second]
    covered = lambda s: sum(max(0.0, min(float(s["t1"]), b) - max(float(s["t0"]), a)) for a, b in spans) > .5 * max(.0, float(s["t1"]) - float(s["t0"]))
    same = lambda s: s.get("n") in named and (float(s["t1"]) <= float(s["t0"]) or any(min(float(s["t1"]), b) - max(float(s["t0"]), a) > 0 for a, b in spans))
    kept = [s for s in first if not (same(s) or covered(s))]
    return sorted(kept + list(second), key=lambda s: (float(s["t0"]), float(s["t1"])))


# ------------------------------------------------------------------ the laws, in the questions

def sheet_laws(cause, power):
    from whatifs import paintplan as PP
    out = ("\nTHE LAWS CODE CHECKS (a sheet that breaks one is asked for once more, then made plain or dropped): "
           "Give {\"sheets\": [a list of sheets]}; each sheet is a table with id, kind, of, look and fields, each field a table with name and text. "
           "A sheet id and a field name are unique over ALL sheets. kind is figure, faces, place, things, move or force, and the layout follows the kind. "
           "of and look are never empty. facing is left or right, pace is run or walk; true and false are written bare. "
           "figure, faces, place, things, force and stride sheets have four fields; a move sheet six. At most 3 stride sheets. "
           "Every field is used by a line of the script. "
           "A shouted order in the script needs a force sheet, its fields front, body, close, word (or pieces) in that order. "
           "A being in more than two lines has a figure sheet; a being that speaks in a line of size face or close has a faces sheet; a being seen from behind in two lines or more has a back figure sheet. "
           "A figure sheet that is not a back sheet is never seen from behind; one field at most rests; at least three fields of a figure sheet say where the camera stands (from low down, from above, from the side, straight at us). "
           "On a back figure sheet the words standing, arm raised, walking away and on one knee each stand in a field's name or text. "
           "No field text holds blood or wounds, writing in the picture (signs, letters, captions, a title), or the name of a known film, comic, game or person; a being may speak or shout.")
    if cause:
        out += " An expects list has no feature twice and no feature asks for writing."
        if power:
            out += " Each power_look is a table with what, colour and sheet: ONE power_look, one look for the film; the foe's colour contrasts, and two beings' power colours contrast."
    return out


def shot_laws():
    from whatifs import paintplan as PP
    out = ("\nTHE LAWS CODE CHECKS (a shot that breaks one is asked for once more, then made plain): "
           "each shot is a table with a whole number n, secs, a number, layers, a list that is never empty, camera and hits, a list (empty when nothing lands). "
           "Give one shot for each shot of the script. In a shot a layer is one of place, alive, poses, face, thing, piece, stride, change, carries, force; each layer is a table; "
           "field names exactly as THE SHEETS list them; a faces field only as face, a place field only as place or change, a things field as thing; alive takes a figure or move field. "
           "poses are fields of ONE figure sheet, 2 to 4, or 4 to 6 neighbouring fields of ONE move sheet, in order, each with its own time in when; at most eight pictures; a travelling move lasts 2 to 4 s; no pose lands after the view ends. "
           "camera is one word of the menu; size is whole, waist, face, small, large; piece is a name of the menu; a thing's path is still, fall, rise, across, away, come; a thing's from and to are [x, y], each -1 to 2; look_at is [x, y], each 0 to 1. "
           "punch needs a hit; follow needs something travelling; reveal and dive need look_at. A speaking face of more than three words uses only still, push or lean. "
           "Who runs or walks across a view for more than half a second gets a stride layer, never frozen legs; stride names a stride sheet by its id; its pace is run or walk; a stride's from and to are [x, y] places of the feet. "
           "A change: at is a second inside the shot. A force layer's go is a start and a hit, hit after start, the hit inside the shot. No being may tremble: no layer that shows a being shakes, and no turn or pull on a being repeats faster than once a second. "
           "A shot may hold two or three views of one moment in cuts; each cut has secs above 0, layers, camera and size of its own; the cuts' secs add up to the shot's secs; "
           f"no single view over {PP.CUT_FIRST_MIN_S:g} s in the first minute, {PP.CUT_LATER_S:g} s after. "
           "In hits each hit is a table with t, a second inside its own shot, and what, one of the sound names. A held shot takes no cut, pose change or hit in its first two held breaths. "
           f"Over the whole film at least {PP.ACTING_MIN} of 100 shots act and at least {PP.FACE_MIN} of 100 show a face close enough to read.")
    if PP.fits_on():
        out += (" whose is someone the shot shows. A shot of dread, fear, shock, rage or grief takes no field whose text says calm, smiling, laughing, relaxed, cheerful or cute; "
                "playful or tender takes no crash, roar or explosion; never three dangerous shots in a row under a sunny, clear or holiday place.")
    return out

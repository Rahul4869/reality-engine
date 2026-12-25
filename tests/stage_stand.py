"""Stand-ins for storystage and storypiece with the names of the interface (25 Dec 2026): small, and wrong in the ways a test asks for. They draw nothing and ask nobody; the real ones have their own tests (test_stage_25dec, test_piece_25dec)."""
import copy, json, os

import numpy as np

from whatifs import storyshort as ST

class Stage:
    """storystage: reads, lays, stands still, sounds and mends."""
    MOVES = {"comes": "whoosh", "goes": "whoosh", "drops": "thud", "becomes": "", "flies": "whoosh", "bursts": "glass break", "leans": "hug_cloth", "shakes": "cup_rattle"}
    def __init__(self): self.laid, self.breaks, self.mended = [], set(), []
    def words(self): return '"stage": ' + "; ".join(self.MOVES)
    def read(self, raw, at=""):
        notes, out = [], {"pieces": [], "twins": [], "do": []}
        for p in raw.get("pieces") or []: out["pieces"].append(dict({"who": "", "what": "", "on": "air", "x": 0.5, "y": 0.5, "tall": 0.3}, **p))
        out["twins"] = [dict(t) for t in raw.get("twins") or []]
        for d in raw.get("do") or []: (out["do"].append(dict({"at": 0.0}, **d)) if d.get("do") in self.MOVES else notes.append(f"{at}: {d.get('do')} is no move we have: left out"))
        return out, notes
    def lay(self, stage, files, boxes, ground, planned, secs, out, fps=30):
        for p in stage["pieces"]:
            if not p.get("letters"): assert os.path.isfile(files[p["id"]]), p["id"]
        assert os.path.isfile(ground); self.laid.append(copy.deepcopy(stage))
        with open(out, "wb") as f: f.write(b"laid")
        return out
    def stills(self, stage, files, boxes, ground, planned, secs, ts):
        if self.breaks & {p["id"] for p in stage["pieces"]}: raise RuntimeError("it breaks")
        return [np.full((160, 90, 3), 90 + i, np.uint8) for i, _t in enumerate(ts)]
    def sounds(self, stage, planned, given=()): return [{"at": d["at"], "sound": d.get("sound") or self.MOVES[d["do"]]} for d in stage["do"] if (d.get("sound") or self.MOVES[d["do"]]) and not any(abs(g - d["at"]) < 0.15 for g in given)]
    def mend(self, stage, faults):
        s, notes = copy.deepcopy(stage), []; self.mended.append([(f["shot"], f["piece"], f["kind"], f["second"]) for f in faults])
        for f in faults:
            for p in s["pieces"]:
                if p["id"] == f["piece"] and f["kind"] == "floats" and p["y"] != 0.93: p["y"] = 0.93; notes.append(f"{p['id']} stands on the floor")
            if f["kind"] != "floats": notes.append(f"{f['kind']} {f['piece'] or '?'}: not mended by a number: it is the story's")
        return s, notes

class Piece:
    """storypiece: one order a drawing, one a twin, one a place; bad = {piece: how many of its drawings are faulty}, page = the faults the page of stills finds, one list a time."""
    def __init__(self): self.bad, self.page, self.seen, self.asked, self.none = {}, [], [], [], set()
    def _all(self, st): return [(k, x["stage"]) for k, x in enumerate(ST.shots(st), 1) if x.get("stage")]
    def orders(self, st):
        out = {}
        for k, s in self._all(st):
            for p in s["pieces"]:
                if not p.get("letters"): out.setdefault(p["id"], {"id": p["id"], "shots": [], "kind": "figure", "ids": [p["id"]], "words": f"{p['what']} on plain green", "refs": [f"sheet:{w}" for w in p["who"].split("+") if w], "ground": "green"})["shots"].append(k)
        for k, s in self._all(st):
            for t in s["twins"]: out.setdefault(t["id"], {"id": t["id"], "shots": [], "kind": "twin", "ids": [t["id"]], "words": f"the same, only {t['only']}", "refs": [f"piece:{t['of']}"], "ground": "green"})["shots"].append(k)
        for i in list(out)[self.MOST:]: out.pop(i)
        places = {}
        for k, s in self._all(st): places.setdefault(ST.shots(st)[k - 1]["place"], []).append(k)
        return list(out.values()) + [{"id": f"PLACE_{ks[0]}", "shots": ks, "kind": "place", "ids": [f"PLACE_{ks[0]}"], "words": f"An empty place, nobody in it: {p}", "refs": [], "ground": ""} for p, ks in list(places.items())[:self.PLACES]]
    def cut(self, path, order, outdir):
        out = {}
        for i in order["ids"]:
            with open(path, "rb") as f, open(os.path.join(outdir, i + ".png"), "wb") as g: g.write(f.read())
            out[i] = os.path.join(outdir, i + ".png")
        return out
    def check(self, order, files): return [{"shot": 1, "piece": i, "kind": "cut_off", "second": 0.0, "say": f"{i} has no feet"} for i in files if i in self.none or order["words"].count("MIND THIS") < self.bad.get(i, 0)]
    def look(self, files, orders, ask): self.seen.append(sorted(files)); return {i: {"nose": [0.4, 0.2, 0.1, 0.1]} for i in files}, []
    def place(self, stage, files, boxes, ground_picture, found): return copy.deepcopy(stage)
    def look_page(self, stills, stage, ask): self.asked.append(sorted(stills)); return [f for f in (self.page.pop(0) if self.page else []) if f["shot"] in stills]
    AIM, MOST, PLACES = 10, 13, 5
    def paper(self, st):
        os_ = self.orders(st); n = sum(o["kind"] != "place" for o in os_); return {"orders": n, "places": len(os_) - n, "left_out": [], "say": "" if n <= self.AIM else f"this film needs {n} drawings"}
    def names(self, st, k): s = ST.shots(st)[k - 1]["stage"]; return {p["id"]: p["id"] for p in s["pieces"] + s["twins"] if not p.get("letters")}
    def for_shot(self, st, k, files): s = ST.shots(st)[k - 1]["stage"]; return {p["id"]: files[p["id"]] for p in s["pieces"] + s["twins"] if p["id"] in files}
    def again(self, st, order, why, had):
        if order.get("second"): return None
        if isinstance(why, list): return dict(order, second=True, words=f"MIND THIS: {why[0]['say']}. {order['words']}")
        return None if order["kind"] == "twin" else dict(order, second=True, words="A milder one: " + order["words"])
    def refused(self, st, order, why, had):
        """As the real one: its second picture is declined while exactly one is there."""
        who = {p["id"]: p["who"] for _k, s in self._all(st) for p in s["pieces"]} | {t["id"]: p["who"] for _k, s in self._all(st) for t in s["twins"] for p in s["pieces"] if p["id"] == t["of"]}; w = who.get(order["id"])
        mine = [i for i, x in who.items() if x == w]; there = [i for i in mine if i in had and i != order["id"]]; self.told = getattr(self, "told", []) + [order["id"]]
        return {"figure": w, "say": f"this figure is refused, not this picture: {w}", "skip": [i for i in mine if i == order["id"] or i not in had]} if w and "declined" in str(why) and len(there) == 1 else None
    def kept(self, who, outdir):
        p = os.path.join(outdir, "KEPT_" + who + ".png")
        with open(p, "wb") as f: f.write(b"cut from his sheet")
        return {who: p}

A = {"pieces": [{"id": "YOU", "who": "YOU", "what": "he stands with both hands up", "on": "floor", "x": 0.5, "y": 0.9, "tall": 0.7}, {"id": "COIN", "what": "one gold coin", "on": "air", "x": 0.3, "y": 0.4, "tall": 0.1}],
     "twins": [{"id": "YOU2", "of": "YOU", "only": "his mouth is wide open"}], "do": [{"who": "COIN", "do": "drops", "at": 0.5}, {"who": "YOU", "do": "becomes", "to": "YOU2", "at": 0.9}, {"who": "YOU", "do": "somersaults", "at": 1.2}]}
B = {"pieces": [{"id": "YOU", "who": "YOU", "what": "he stands with both hands up", "on": "floor", "x": 0.4, "y": 0.9, "tall": 0.6}, {"id": "BAG", "what": "a brown bag", "on": "floor", "x": 0.7, "y": 0.9, "tall": 0.2}], "twins": [], "do": [{"who": "BAG", "do": "comes", "at": 0.2, "from": "left"}]}
def raw(st): return json.loads(json.dumps(st))
def staged(st, stages):
    """The story with these stages: {shot: stage}, read as the pipeline reads it."""
    x = raw(st); ln = [s for b in x["beats"] for s in b["shots"]]
    for k, s in stages.items(): ln[k - 1]["stage"] = copy.deepcopy(s)
    return ST.read(x)

def by_hand(kind, name, text, part=45000):
    """The rows of a text that is laid by hand into tab Stories (storyshort.paper_of)."""
    cut = [text[i:i + part] for i in range(0, len(text), part)]; return [{"ts": "", "kind": kind, "id": name, "note": f"part {n} of {len(cut)}, {len(text)} characters in all", "json": c} for n, c in enumerate(cut, 1)]

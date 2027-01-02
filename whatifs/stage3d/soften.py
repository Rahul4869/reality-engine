"""A name the 3D kit does not know never stops a piece, and nothing left out of a paper crashes it (used by whatifs/stage3d and whatifs/kit3d.py). See docs/CURRENT/SYSTEM.md."""
# A NAME THE KIT DOES NOT KNOW NEVER STOPS A PIECE, AND NOTHING LEFT OUT CRASHES IT.
# soften(paper, lists) gives (the paper as it will be drawn, the lines that say what was changed). The nearest known name is taken by the fixed table below, a missing place to stand,
# partner or target gets a plain default. One line says each, so that it is built for the next film:
#     KITNAME {"kind": "deed", "asked": "somersault", "used": "scramble", "shot": 3}
#     KITDEFAULT {"what": "at", "who": "bo", "used": "room_mid", "shot": 1}
# The paper given in is not touched. The same paper gives the same answer on every machine.
import copy, difflib, json, re

# kind -> [(words looked for in the unknown name, what is taken)]; the first row that matches and whose name the kit has
TABLE = {
    "place": [("ice|snow|frozen|winter|river|lake|sea|tundra|glacier", "ice_street"), ("street|road|city|town|market|yard|room|house|home|flat|office|hall|shop|kitchen|bedroom", "road")],
    "thing": [("gun|weapon|pistol|musket|sniper", "rifle"), ("ship|canoe|raft|ferry|vessel", "boat"), ("cable|chain|string|cord|leash", "rope"), ("fruit|apple|ball|lemon|peach", "orange"),
              ("hat|cap|crown|mask|hood", "helmet"), ("sack|suitcase|box|chest|case|pack|book|parcel|letter", "bag"), ("phone|telephone|mobile|walkie|device|transmitter|remote", "radio"),
              ("mug|glass|bottle|bowl|goblet|jar|plate", "cup"), ("smoke|steam|fog|mist|fire|flame", "smoke"), ("water|rain|drop|tear", "water_drop"), ("people|soldier|crowd|audience|mob|army", "crowd"),
              ("store|stall|kiosk|shop", "shop"), ("mark|count|score", "tally")],
    "deed": [("sprint|flee|chase|rush|escape", "run"), ("stroll|march|step|go|approach|enter|leave|move|wander|sneak", "walk"), ("jump|leap|climb|hop|somersault", "scramble"),
             ("hug|cuddle|comfort", "embrace"), ("smooch|peck", "kiss"), ("shout|yell|scream|cry_out|whistle|sing", "call"), ("say|speak|tell|explain|argue|whisper|ask|answer", "talk"),
             ("giggle|smile|chuckle", "laugh"), ("gesture|indicate|accuse|aim_at|show", "point"), ("shoot|fire", "fire"), ("pick|take|catch|seize|lift|snatch", "grab"), ("give|offer|hand", "hand_over"),
             ("fall|collapse|faint|die|trip|drop", "fall_standing"), ("sit", "sit_forward"), ("kneel|crouch|bow|squat", "kneel_down"), ("stand|rise|get_up", "stand_up"), ("creep|crawl|drag", "crawl"),
             ("wave|greet|salute|beckon", "wave_stop"), ("look|peek|peer|watch|stare|search", "peer"), ("wait|rest|sleep|lie|think|nod|shrug|breathe|freeze|tremble|shiver|cry|weep", "settle")],
    "face": [("happy|glad|delight|cheer|grin|excit|proud|joy|overjoy|elat|thrill", "joy"), ("sad|sorrow|mourn|despair|lonely", "grief"), ("cry|weep|sob", "tears"), ("angry|rage|furious|mad|annoy|hate", "anger"),
             ("scared|afraid|terror|panic|fright|nervous|worr|anxi", "fear"), ("surpris|amaz|wonder|astonish|stun|awe", "shock"), ("yell|scream|shout", "shout"), ("hurt|ache|agony|suffer", "pain"),
             ("sleep|closed", "asleep"), ("think|confus|puzzl|unsure", "doubt"), ("exhaust|weary|bored", "tired"), ("guilt|sorry|embarrass", "shame"), ("blush|bashful|timid", "shy"),
             ("yearn|miss|wistful", "longing"), ("tender|adore|affection|fond", "love"), ("smirk|cunning|mischie", "sly"), ("calm|neutral|serene|blank", "calm"), ("serious|stern|determin|focus", "hard")],
    "speed": [("quick|sprint|fast|hurr|rush", "fast"), ("slow|creep|gentl|careful", "slow")],
    "leap": [("wake|sleep|morning", "wakes"), ("place|where|else", "elsewhere")],
    "move": [("zoom|closer|in\\b|approach|dolly_in", "push"), ("out|back|away|dolly_out|widen", "pull"), ("follow|chase|lead", "follow"), ("circle|around|rotate|arc|spin", "orbit"),
             ("pan|between|across|sweep", "travel"), ("shake|punch|hit|impact|explo", "blow"), ("fly|swoop|dive|drone|plunge", "dive"), ("tilt|up|crane|lift", "rise"), ("static|hold|fixed|lock", "still"),
             ("snap|fast_in|smash", "crash"), ("reveal|uncover", "reveal"), ("focus|rack", "rack"), ("gun|sight|binocular|scope", "scope"), ("handheld|walk", "track")],
    "size": [("extreme|eye", "eyes"), ("close|face|head|portrait", "face"), ("chest|shoulder|bust", "bust"), ("medium|mid|half|waist", "waist"), ("long|whole|full|body", "full"),
             ("two|group|crowd", "group"), ("wide|establish|landscape|far|vista", "wide"), ("city|world|huge|giant|house", "house")],
    "side": [("behind|rear|back", "back"), ("profile|left", "left"), ("right", "right"), ("three|quarter", "front_left"), ("front|head_on", "front")],
    "high": [("top|overhead|plan|god", "top"), ("above|high|bird|down_on", "high"), ("below|low|ground|worm|up_at", "low"), ("eye|level", "eye")],
    "part": [("face|head|eye|mouth", "head"), ("torso|chest|heart", "chest"), ("hand|finger|arm|wrist", "hands"), ("feet|foot|leg|knee", "leg"), ("whole|body", "body")],
}
DEFAULT = {"place": "road", "thing": "bag", "deed": "settle", "face": "calm", "speed": "normal", "leap": "later", "move": "still", "size": "waist", "side": "front_left", "high": "eye", "part": "head", "light": "glint"}
CAMKIND = (("size", "sizes", "size"), ("side", "sides", "side"), ("high", "high", "high"))
plain = lambda s: re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_")


def _grown(P, L):
    """The names this paper ordered itself are as good as the kit's own."""
    L = copy.deepcopy(L); g = P.get("grown") if isinstance(P.get("grown"), dict) else {}
    for k, v in (g.get("places") or {}).items():
        spots = {}
        for n, s in ((v or {}).get("spots") or {}).items():
            fits = [s[3]] if isinstance(s, list) and len(s) > 3 else (s.get("fits") if isinstance(s, dict) else None)
            at = s[:3] if isinstance(s, list) else (s.get("at") if isinstance(s, dict) else None)
            x, z, yaw = (list(at or []) + [0, 0, 0])[:3]
            spots[n] = {"fits": fits or ["stand"], "at": [x, 0, z], "yaw": yaw, "room": 0.5}
        if not spots: spots = {"middle": {"fits": ["stand"], "at": [0, 0, 0], "yaw": 0, "room": 0.5}}      # what data_world.js gives a place that names none
        L["places"].setdefault(k, {"spots": spots, "views": {n: {"at": a, "yaw": 0} for n, a in ((v or {}).get("views") or {}).items()}})
    for k, v in (g.get("things") or {}).items(): L["things"].setdefault(k, {"do": list((v or {}).get("do") or [])})
    for k, v in (g.get("deeds") or {}).items(): L["deeds"].setdefault(k, {"from": (v or {}).get("from") or ["stand"], "to": (v or {}).get("to") or "same"})
    for k in (g.get("creatures") or {}): L["things"].setdefault(k, {"do": []})
    return L


def soften(paper, lists):
    if not isinstance(paper, dict) or paper.get("scene") or not isinstance(paper.get("shots"), list): return paper, []
    P, L, lines, told = copy.deepcopy(paper), _grown(paper, lists), [], set()

    def say(head, row, key):
        if key not in told: told.add(key); lines.append(f"{head} {json.dumps(row, ensure_ascii=True)}")

    def pick(kind, asked, pool, shot=None, quiet=False):
        """The known name for `asked`: itself; else the table; else the likest spelling; else the kind's default."""
        pool = list(pool)
        if asked in pool: return asked
        if not pool: return None
        p = plain(asked); same = next((n for n in pool if plain(n) == p), None)
        if same: return same
        used = next((name for words, name in TABLE.get(kind, ()) if name in pool and re.search(r"(?:^|_)(?:%s)" % words, p)), None)
        used = used or next(iter(difflib.get_close_matches(p, pool, 1, 0.72)), None) or (DEFAULT.get(kind) if DEFAULT.get(kind) in pool else pool[0])
        if not quiet: say("KITNAME", {"kind": kind, "asked": str(asked)[:60], "used": used, **({"shot": shot} if shot else {})}, (kind, p))
        return used

    def filled(what, who, used, shot):
        say("KITDEFAULT", {"what": what, "who": str(who)[:60], "used": used, "shot": shot}, (what, str(who), shot))

    # ---- the head: the place, the cast, the things
    places = L["places"]
    P["place"] = pick("place", P.get("place") or DEFAULT["place"], places)
    cast = P["cast"] = P.get("cast") if isinstance(P.get("cast"), dict) else {}
    groups = P["groups"] = P.get("groups") if isinstance(P.get("groups"), dict) else {}
    things = P["things"] = P.get("things") if isinstance(P.get("things"), dict) else {}
    for c, v in list(cast.items()):
        v = cast[c] = v if isinstance(v, dict) else {}
        look = v.get("look") if isinstance(v.get("look"), dict) else {}
        v["look"] = look
        if "is" in look and look["is"] not in ("man", "woman", "boy", "girl"):
            was = plain(look["is"]); look["is"] = next((n for w, n in (("woman|lady|mother|queen|empress|goddess|widow|nun|maid|wife|bride|female", "woman"), ("girl|daughter|princess", "girl"), ("boy|child|kid|son|prince|baby", "boy")) if re.search(w, was)), "man")
            say("KITNAME", {"kind": "person", "asked": was[:60], "used": look["is"]}, ("is", was))
        if "is" not in look:
            for k in [k for k in look if k not in L["looks"]]:
                del look[k]; say("KITNAME", {"kind": "look", "asked": str(k)[:60], "used": "left out"}, ("look", k))
    for n, t in list(things.items()):
        t = things[n] = t if isinstance(t, dict) else {"is": n}
        t["is"] = pick("thing", t.get("is") or n, L["things"])
    if not groups: del P["groups"]
    mem = lambda n: groups.get(n, [n]) if isinstance(groups.get(n, [n]), list) else [n]

    # ---- the shots
    stance, taken, now_pl = {}, {}, P["place"]
    spots = lambda pl: places.get(pl, {}).get("spots", {})
    views = lambda pl: places.get(pl, {}).get("views", {})

    def free(pl, want, who, shot):
        """A spot of the place that nobody holds and that allows the wanted stance: near the middle first."""
        sp = spots(pl); held = {s for m, (p, s) in taken.items() if p == pl and m != who}
        ok = [n for n, s in sp.items() if want in (s.get("fits") or []) and n not in held] or [n for n in sp if n not in held] or list(sp)
        ok.sort(key=lambda n: 0 if re.search("mid", n) else 1 if re.search("near|stand", n) else 2)
        return ok[0] if ok else None

    for i, s in enumerate(P["shots"]):
        no = i + 1
        if not isinstance(s, dict): s = P["shots"][i] = {"from": "+3"}
        if "in" in s: s["in"] = pick("place", s["in"], places, no)
        pl = s.get("in") or P["place"]
        W = s["who"] = s.get("who") if isinstance(s.get("who"), dict) else {}
        # a person the cast does not have: a slip of the pen, or a person more
        for k in list(W):
            if k in cast or k in groups: continue
            near = difflib.get_close_matches(k, list(cast) + list(groups), 1, 0.75)
            if near and near[0] not in W:
                W[near[0]] = W.pop(k); say("KITNAME", {"kind": "person", "asked": str(k)[:60], "used": near[0], "shot": no}, ("person", k))
            else:
                cast[k] = {"look": {}}; say("KITNAME", {"kind": "person", "asked": str(k)[:60], "used": "a plain person", "shot": no}, ("person", k))
        for k, v in list(s.get("leap", {}).items() if isinstance(s.get("leap"), dict) else []):
            s["leap"][k] = pick("leap", v, L["leaps"], no)
            for m in mem(k): stance.pop(m, None); taken.pop(m, None)
        known = lambda: set(cast) | set(groups) | set(things) | set(spots(pl)) | set(views(pl))
        for k, w in list(W.items()):
            w = W[k] = w if isinstance(w, dict) else {}
            if "face" in w: w["face"] = pick("face", w["face"], L["faces"], no)
            first = next((d for d in w.get("do") or [] if isinstance(d, list) and d and d[0] in L["deeds"]), None)
            want = (L["deeds"][first[0]].get("from") or ["stand"])[0] if first else "stand"
            if "at" in w:
                a = str(w["at"])
                if not ("." in a and a.split(".")[0] in things) and a not in spots(pl):
                    used = next(iter(difflib.get_close_matches(plain(a), list(spots(pl)), 1, 0.72)), None) or free(pl, w.get("as") if w.get("as") in L["stances"] else want, k, no)
                    say("KITNAME", {"kind": "spot", "asked": a[:60], "used": used, "shot": no}, ("spot", a)); w["at"] = used
            elif any(m not in taken for m in mem(k)) and not any("at" in W[q] for q in W if q != k and set(mem(q)) & set(mem(k))):
                w["at"] = free(pl, want, k, no); filled("at", k, w["at"], no)
            if "as" in w and w["as"] not in L["stances"]:
                w["as"] = pick("stance", w["as"], L["stances"], no)
            if "at" in w:
                st = w.get("as") or (spots(pl).get(str(w["at"]), {}).get("fits") or ["stand"])[0]
                for m in mem(k): stance[m] = st; taken[m] = (pl, str(w["at"]))
        for k, w in W.items():
            for m0 in mem(k)[:1]:
                others = [x for x in cast if x != m0 and (x in W or x in taken)] or [x for x in cast if x != m0]
                do = []
                rows = w.get("do") or []
                if isinstance(rows, str):   # one word is one deed, and a stance is none
                    filled("do written as one word", m0, rows[:40], no); rows = [] if rows in ("stand", "sit", "kneel", "lie") else [rows]
                for d in rows:
                    d = list(d) if isinstance(d, list) else [d]
                    if not d or not isinstance(d[0], str): continue
                    have = stance.get(m0)
                    if d[0] not in L["deeds"]:
                        fits = [n for n, f in L["deeds"].items() if not f.get("by") and (not have or have in (f.get("from") or [have]))]
                        d[0] = pick("deed", d[0], L["deeds"], no)
                        if fits and d[0] not in fits: d[0] = pick("deed", d[0], fits, quiet=True)
                    f = L["deeds"][d[0]]
                    if len(d) > 3: d[3] = pick("speed", d[3], L["speeds"], no)
                    kind, tg = f.get("target"), d[2] if len(d) > 2 else None
                    pool = {"person": list(cast) + list(groups), "thing": list(things), "spot": list(spots(pl))}.get(kind, list(known()))
                    if tg and str(tg) not in known() and str(tg).split(".")[0] not in known():
                        used = next(iter(difflib.get_close_matches(plain(tg), pool, 1, 0.72)), None) or (others[0] if kind == "person" and others else free(pl, "stand", m0, no) if kind == "spot" else pool[0] if pool else None)
                        say("KITNAME", {"kind": "target", "asked": str(tg)[:60], "used": used or "left out", "shot": no}, ("target", str(tg))); tg = used
                    if kind and kind != "any" and not tg:
                        tg = (others[0] if others else None) if kind == "person" else (next(iter(things), None) if kind == "thing" else free(pl, "stand", m0, no))
                        if tg: filled("target of " + d[0], m0, tg, no)
                        else:
                            filled("target of " + d[0], m0, "left out", no); continue
                    if len(d) > 2 or tg:
                        while len(d) < 3: d.append("+0" if len(d) == 1 else None)
                        d[2] = tg
                    if f.get("to") not in (None, "same"): stance[m0] = f["to"]
                    do.append(d)
                if "do" in w: w["do"] = do
            if "look" in w:
                rows = [[w["look"], "+0.15"]] if isinstance(w["look"], str) else [list(x) for x in w["look"] if isinstance(x, list) and x]
                for r in rows:
                    if r[0] not in ("camera", "ahead") and r[0] not in known() and str(r[0]).split(".")[0] not in known():
                        used = next(iter(difflib.get_close_matches(plain(r[0]), list(known()), 1, 0.72)), None) or "ahead"
                        say("KITNAME", {"kind": "target", "asked": str(r[0])[:60], "used": used, "shot": no}, ("target", str(r[0]))); r[0] = used
                    if len(r) < 2: r.append("+0.15")
                w["look"] = rows
        # a thing's own deeds, and the lights
        if isinstance(s.get("things"), dict):
            for n in list(s["things"]):
                if n not in things:
                    del s["things"][n]; say("KITNAME", {"kind": "thing", "asked": str(n)[:60], "used": "left out", "shot": no}, ("thing-of-shot", n)); continue
                can = L["things"].get(things[n]["is"], {}).get("do", []); rows = s["things"][n]
                rows = [list(r) for r in (rows if rows and isinstance(rows[0], list) else [rows]) if r]
                for r in list(rows):
                    if r[0] not in can:
                        used = next(iter(difflib.get_close_matches(plain(r[0]), can, 1, 0.6)), None) or (can[0] if can else None)
                        say("KITNAME", {"kind": "deed of a thing", "asked": str(r[0])[:60], "used": used or "left out", "shot": no}, ("thingdeed", n, str(r[0])))
                        if used: r[0] = used
                        else: rows.remove(r)
                    if len(r) > 2 and r[2] and r[2] not in known(): r[2] = next(iter(difflib.get_close_matches(plain(r[2]), list(spots(pl)), 1, 0.72)), None) or free(pl, "thing", n, no)
                if rows: s["things"][n] = rows
                else: del s["things"][n]
        if "light" in s:
            rows = []
            for l in s.get("light") or []:
                if not isinstance(l, list) or len(l) < 2 or l[1] not in things:
                    say("KITNAME", {"kind": "light", "asked": str(l)[:60], "used": "left out", "shot": no}, ("light", str(l))); continue
                l = list(l); l[0] = pick("light", l[0], L["lights"], no); rows.append(l)
            s["light"] = rows
        for n, t in things.items():
            for key, pool in (("of", cast), ("on", cast)):
                if key in t and t[key] not in pool: t[key] = pick("person", t[key], list(pool), quiet=False) if pool else None
            a = str(t.get("at") or "")      # a thing with no place of its own is fine: it is not in the picture until a deed brings it
            if a and not t.get("of") and not t.get("on") and not ("." in a and a.split(".")[0] in things) and a not in spots(P["place"]):
                used = next(iter(difflib.get_close_matches(plain(a), list(spots(P["place"])), 1, 0.72)), None) or free(P["place"], "thing", n, no)
                say("KITNAME", {"kind": "spot", "asked": a[:60], "used": used}, ("spot", a)); t["at"] = used; taken[n] = (P["place"], used)
        # ---- the camera
        c = s.get("cam")
        if c is not None and not isinstance(c, dict): c = s["cam"] = {"move": c}
        if c:
            if "move" in c: c["move"] = pick("move", c["move"], L["cam"]["moves"], no)
            for key, kind, t in CAMKIND:
                if key in c:
                    v = c[key]
                    c[key] = [pick(t, x, L["cam"][kind], no) for x in v] if isinstance(v, list) else pick(t, v, L["cam"][kind], no)      # a list keeps its length: a list of one is the check's to refuse
            seen = [m for k in W for m in mem(k)]
            if "on" in c:
                on = []
                for x in c["on"] if isinstance(c["on"], list) else [c["on"]]:
                    h, _, part = str(x).partition(".")
                    if h not in known():
                        used = next(iter(difflib.get_close_matches(plain(h), list(known()), 1, 0.72)), None) or (seen[0] if seen else None)
                        say("KITNAME", {"kind": "target", "asked": h[:60], "used": used or "left out", "shot": no}, ("cam", h)); h, part = used, ""
                    if not h: continue
                    if part and h in cast: part = pick("part", part, L["cam"]["parts"], no)
                    if (h in cast or h in groups) and not set(mem(h)) & set(seen): W.setdefault(h, {}); filled("in the picture", h, h, no); seen = [m for k in W for m in mem(k)]
                    on.append(h + ("." + part if part else ""))
                if on: c["on"] = on if isinstance(c["on"], list) else on[0]
                else: del c["on"]
        # nobody in the picture and nothing named: the camera still needs something to look at
        if c and not W and not c.get("on"):
            what = next((n for n, t in things.items() if t.get("at") or t.get("of") or t.get("on")), None) or next(iter(views(pl)), None) or next(iter(spots(pl)), None)
            if what: s["cam"] = {**c, "on": what, **({} if c.get("size") else {"size": "wide"})}; filled("on", "cam", what, no)
    return (P, lines) if lines else (paper, [])      # a paper that needs nothing is the very paper that is drawn


def main(argv):
    import os
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lists.json"), encoding="utf-8"))
    P, lines = soften(json.load(open(argv[0], encoding="utf-8")), L)
    for x in lines: print(x)
    if len(argv) > 1:
        with open(argv[1], "w", encoding="utf-8", newline="\n") as f: json.dump(P, f)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))

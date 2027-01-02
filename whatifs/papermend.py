"""THE MEND OF A WRITTEN PAPER (1 Jan 2027): picture orders, words with their speaker and place, and who calls in it, laid by the desk on tab Stories replace the written ones before a film's voices are ordered; asks no model, costs nothing, stops no film. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import copy, datetime as dt, hashlib, json, os, re, tempfile
from collections import Counter

from whatifs.core import S, iso, log, now_utc, parse_iso, quiet, scrub, store

KIND = "papermend"      # tab Stories: id = the film's, json = {"lines": {"246": {"seen": "..."}}} (also "say", "who", "place", "tone", "felt", and "call": {"who": "Name", "say": "2 to 4 words"} on a line of the narrator, "" takes it off; beside "lines" also "people": {"Name": {"voice": "MAN2", "sex": "he"}}), the lines counted from 0 as in the paper; an empty note = not done yet. Also {"chapters": {"116": "New name"}} (alone: until the film is made) and {"sounds_off": ["name"]}
SEEN_LETTERS = 200      # the director hears so many letters of an order (flowplan._facts): the rest would be lost without a word
WORDS_LEAST = 4
FIELDS = ("seen", "say", "who", "place", "tone", "felt", "call")
LINE_WORDS = 20         # a spoken line is one picture: so many words at most, or as many as the paper's own longest line has
NEGATIVE = re.compile(r"\b(?:no|not|nobody|nothing|never|none|without|neither|nor|cannot|\w+n['\u2019]t)\b", re.I)      # the film model paints whatever is named, also after these (flowplan.ORDER)
BEHIND = re.compile(r"\bfrom behind\b(?!\s+(?:the|a|an|his|her|its|their|\w+['\u2019]s)\b)", re.I)      # a person seen so has no face (flowplan.ORDER); "from behind the wall" is a way he comes
ASKS_D = 2             # so many days a row opens the hourly job by itself (its ts): one that can never be done opens no job for ever; the film's own job still does it
CELL = 48000            # setplan._row's own limit


def on():
    try: return bool(S("PAPERMEND_ON", bool))
    except Exception: return False


def _had(line, f): return line[f] if f == "call" and line.get(f) else str(line.get(f) or "")


def _say(line): return hashlib.sha256(" ".join(str(line.get("say") or "").split()).encode()).hexdigest()[:12]


def _risky(text):
    from whatifs import packaging as PKG, storyshort as ST
    return set(PKG.ad_risk(text)) | {m.group(0).lower() for m in ST.UNSAFE_PICTURE.finditer(ST.HARMLESS.sub("", text))}


def faults(new, lines):
    """[why] an order cannot stand; [] = it can. The length of a written order (comicwrite), what is never painted (paintplan), the director's rules (flowplan), and no word that costs adverts which the paper itself does not use already."""
    from whatifs import comicwrite as CW, paintplan as PP
    if not isinstance(new, str): return ["it is no text"]
    t = " ".join(new.split()); F = []
    if len(t.split()) < WORDS_LEAST: F.append(f"it has under {WORDS_LEAST} words")
    if len(t.split()) > CW.SEEN_MOST: F.append(f"it has {len(t.split())} words, over {CW.SEEN_MOST}")
    if len(t) > SEEN_LETTERS: F.append(f"it has {len(t)} letters, over {SEEN_LETTERS}: the director would not hear its end")
    F += PP._forbidden(t)
    if m := NEGATIVE.search(t): F.append(f"it says '{m.group(0).lower()}': whatever is named is painted, so say only what is seen")
    if BEHIND.search(t): F.append("somebody is shown from behind: faces are seen")
    if fresh := _risky(t) - set().union(*(_risky(str(l.get("seen") or "")) for l in lines)): F.append(f"a word that costs adverts and that this paper does not use: {', '.join(sorted(fresh))}")
    return F


def _quotes(new, old):
    """A passage laid into the telling keeps the quotation marks that stood around the old one."""
    a, z = re.match(r'["\u201c]*', old).group(0), re.search(r'["\u201d]*$', old).group(0)
    if len(re.findall(r'["\u201c\u201d]', old)) > len(a) + len(z): return new      # a quotation inside it: an end mark kept alone would stand open
    return a + new + z


def _retell(telling, lines, says):
    """The telling with the new words in the place of the old ones of these lines ({number: words}); every other letter of it stays."""
    from whatifs import telling as TL
    toks = [m for m in re.finditer(r"\S+", telling) if TL._n(m.group(0))]; at, spans = 0, {}
    for k in TL._spoken(lines):
        n = sum(1 for t in TL._tokens(lines[k]["say"]) if TL._n(t))
        if n: spans[k] = (toks[at].start(), toks[at + n - 1].end())
        at += n
    for k in sorted(says, reverse=True):
        a, z = spans[k]; telling = telling[:a] + _quotes(says[k], telling[a:z]) + telling[z:]
    return telling


def _kinds(lines, paper):
    """What the counts and the laws of the words say of these lines, without their numbers: only what a mend brings new is held against it."""
    from whatifs import comicwrite as CW, filmlaws as FL
    judged = dict(FL.named(lines), **{k: paper[k] for k in ("dare", "people", "one_place", "moments", "find") if paper.get(k)})
    return Counter(re.sub(r"\d+(?:\.\d+)?", "#", re.sub(r"^[^:]{1,40}: ", "", x)) for x in CW.counts(lines, CW.estimate(lines), spine=paper) + FL.faults(judged, "long"))


def _fresh(before, after): return sorted(_kinds(after.get("lines") or [], after.get("paper") or {}) - _kinds(before.get("lines") or [], before.get("paper") or {}))


def worded(script, asked, people_=None):
    """(script, changed, refused) of a row that changes words, a speaker or a place: the whole row or nothing. Whatever the paper carries about these lines is made anew: the telling, the plain row of the shot table,
    whether a sentence runs on, who is in the picture. What cannot be made anew by code refuses the row."""
    from whatifs import calls as CALL, comicfilm as CF, comicwrite as CW, saidseen as SSD, stagewrite as STW, telling as TL
    calls = []; out = copy.deepcopy(script); lines, old = out.get("lines") or [], script.get("lines") or []; paper = out.get("paper") if isinstance(out.get("paper"), dict) else {}
    no = {}; changed = {}; people = [str(q.get("name") or "").strip() for q in paper.get("people") or [] if isinstance(q, dict)]
    speakers = {w.lower(): w for w in [*people, "hero", *(str(l.get("who") or "").strip() for l in old)] if w}
    if any(str(l.get("who") or "").strip().lower() == "hero" for l in old) and people: speakers[people[0].lower()] = "hero"
    places = {CW._place_key(a): a for r in script.get("rooms") or [] for a in [r.get("place"), *(r.get("also") or [])] if a} | {CW._place_key(l.get("place")): l["place"] for l in old if l.get("place")}
    if not script.get("rows_by_code") or not paper.get("telling"): return script, {}, {"": "its words may only change in a told film whose shots are made by code"}
    if TL.faults(paper["telling"], old): return script, {}, {"": "the paper's lines are not its telling word for word"}
    most = max(LINE_WORDS, max(len(str(l.get("say") or "").split()) for l in old)); says = {}
    for k, x in asked.items():
        k = str(k).strip()
        if not re.fullmatch(r"[0-9]{1,4}", k) or int(k) >= len(lines): no[k[:12]] = "the paper has no such line"; continue
        k = str(int(k)); line = lines[int(k)]; was = old[int(k)]; new = {}
        if not isinstance(x, dict) or not x or set(x) - set(FIELDS): no[k] = f"only {', '.join(FIELDS)} of a line may change"; continue
        if any(not isinstance(v, str) for f, v in x.items() if f != "call"): no[k] = "it is no text"; continue
        new = {f: " ".join(v.split()) for f, v in x.items() if f != "call"}; F = faults(new["seen"], old) if "seen" in new else []
        if ("say" in new or "who" in new) and was.get("voices"): F.append("a crowd says it: its words and voices stay")
        if "say" in new:
            if not TL._n(new["say"]) or CW.silent_s(was) is not None or CW.silent_s(new) is not None: F.append("no words, or a silent line")
            if len(new["say"].split()) > most: F.append(f"it says {len(new['say'].split())} words, over {most}")
            if re.search(r'["\u201c\u201d]', new["say"]): F.append("quotation marks do not stand in a line")
            gone = [w for f in ("plant", "pay", "shown") for v in (was.get(f) if isinstance(was.get(f), list) else [was.get(f)]) for w in [TL._n(v or "")] if w and w in TL._n(was["say"]) and w not in TL._n(new["say"])]
            if gone: F.append("a planted thing that this line must say is gone from it")
        if "who" in new:
            w = "" if new["who"].lower() == "narrator" else speakers.get(new["who"].lower()) if new["who"] else ""
            if w is None: F.append("nobody of this film has this name")
            else: new["who"] = w
        if "place" in new:
            if not (at := places.get(CW._place_key(new["place"]))): F.append("this film has no such place")
            else: new["place"] = at
        if new.get("tone") and not _tone(new["tone"]): F.append("the voice knows no such tone")
        if new.get("felt") and new["felt"] not in CW.FELT: F.append("no such feeling")
        if "call" in x:      # who calls there in words (calls.py): judged below, when every line has its new words
            new["call"] = (CALL.read(x["call"]) if isinstance(x["call"], dict) and set(x["call"]) == {"who", "say"} else None) if x["call"] else ""
            if new["call"] is None: F.append(CALL.BROKEN)
        if F: no[k] = "; ".join(F); continue
        diff = {f: v for f, v in new.items() if v != _had(was, f)}; changed[k] = {"was": {f: _had(was, f) for f in diff}, "say": _say(was)} if diff else {"say": _say(was)}
        line.update(diff)
        if "call" in diff: calls.append(int(k)); line.get("call") or line.pop("call")
        if "say" in diff:
            says[int(k)] = diff["say"]; line.pop("goes_on", None)
            if not TL._ends(diff["say"]): line["goes_on"] = True
            if isinstance(line.get("name"), list): line["name"] = list(dict.fromkeys(n for n in [*line["name"], *people] if n and re.search(rf"\b{re.escape(str(n))}\b", diff["say"])))      # who is named in it, read anew
        if "seen" in diff: _pictured(line, people)
        if set(diff) - {"seen"}:
            try: CW.read_line(dict(line))
            except (ValueError, KeyError, TypeError) as e: no[k] = f"the paper's own form refuses it: {str(e)[:80]}"
    for name, x in (people_ if isinstance(people_, dict) else {"": None} if people_ else {}).items():
        q = next((q for q in paper.get("people") or [] if isinstance(q, dict) and str(q.get("name") or "").strip().lower() == str(name).strip().lower() != ""), None); x = x if isinstance(x, dict) and x and not set(x) - {"voice", "sex"} else None
        if q is None or x is None: no["voice of " + str(name)[:20]] = "nobody of this film has this name, or only voice and sex of a person may change"; continue
        sex, v = str(x.get("sex") or "").strip().lower(), str(x.get("voice") or "").strip().upper()
        if "sex" in x and (sex not in ("he", "she") or q is next((y for y in paper["people"] if isinstance(y, dict)), None)): no["sex of " + str(name)[:20]] = "only he or she, and not of the film's first person: the paper says it in more places"; continue
        if "voice" in x and CF.KINDS.get(v) not in (({"he": ("he",), "she": ("she",)}.get(sex or CF.said_sex(q.get("sex"))) or ("he", "she")) if not q.get("child") else ("child",)): no["voice of " + str(name)[:20]] = "no such voice fits"; continue
        for f, n in (("sex", sex), ("voice", v)):      # the sex alone: the cast gives a voice that fits it (comicfilm.cast_voices)
            if f in x and n != str(q.get(f) or ""): changed[f"{f} of {q['name']}"] = {"was": {f: str(q.get(f) or "")}}; q[f] = n
    no.update({str(i): why for i, why in CALL.laid(lines, paper, [i for i in calls if lines[i].get("call")], CF.narrator(None, paper)).items()})
    if no: return script, {}, no
    if says:
        paper["telling"] = _retell(paper["telling"], old, says)
        if TL.faults(paper["telling"], lines): return script, {}, {"": "its new words do not fit into the telling"}
        if new := set(filter(None, TL._bad(paper["telling"]).split("; "))) - set(filter(None, TL._bad(script["paper"]["telling"]).split("; "))): return script, {}, {"": f"its words: {'; '.join(sorted(new))[:200]}"}
        if len(paper["telling"].split()) < TL.least_words(): return script, {}, {"": "the film would be too short"}
        if TL.opened(lines) != TL.opened(old): return script, {}, {"": "the film's first sentence stands on its paper and may not change"}
        have = lambda t, ls: TL._n(t) in TL._n(" ".join(str(l.get("say") or "") for l in ls))
        kept = [(paper.get("send_on") or {}).get("line")] + [m.get("word") for m in paper.get("moments") or [] if isinstance(m, dict) and str(m.get("line")) in changed]
        if any(t and have(t, old) and not have(t, lines) for t in kept): return script, {}, {"": "it takes away the line the film is sent on for, or the word of a great moment"}
    if bad := [x for x in _fresh(script, out) if "unsafe" in x]: return script, {}, {"": f"its words: {'; '.join(bad)[:240]}"}      # of a told story no other count or law holds anything (comicwrite.run): the others are a note on the row
    for r in range(len(out.get("rows") or [])):
        i = out["rows"][r].get("line"); k = str(i)
        if set((changed.get(k) or {}).get("was") or {}) - {"seen", "call"}:
            if out["rows"][r].get("word") or out["rows"][r].get("own"): return script, {}, {"": f"the shot of line {k} is not a plain one"}
            row = STW.stand_in(i, 0, lines, out.get("rooms") or []); row["wants"] = lines[i].get("seen") or lines[i]["say"]
            if lines[i].get("who"): row["camera"]["size"] = "face"
            out["rows"][r] = row
    if paper.get("makes") and SSD.makes(old) == paper["makes"]: paper["makes"] = SSD.makes(lines)
    return out, changed, {}


def _tone(t):
    from whatifs import storyvoice as SV
    t = t.lower(); return t in SV.MARKS or t in SV.TOLD or t in SV.OWN or t in SV.NO_FEELING


def _pictured(line, people):
    """Who is in the picture, read anew from its order where the paper carries it."""
    if isinstance(line.get("in_picture"), list) and (here := [n for n in people if n and re.search(rf"\b{re.escape(n)}\b", line["seen"])]): line["in_picture"] = here


def _words_row(asked, people=None): return bool(people) or isinstance(asked, dict) and any(isinstance(x, dict) and set(x) & (set(FIELDS) - {"seen"}) for x in asked.values())


def _extras(d): return bool(d.get("chapters") or d.get("sounds_off"))


def _names_only(d): return bool(d and d.get("chapters")) and not (d.get("lines") or d.get("people") or d.get("sounds_off"))      # a name needs no voice


def _renamed(script, chapters, sounds):
    """(the script with these chapter names and without these sounds, {what: {"was"}}, {what: why refused})."""
    from whatifs import comicwrite as CW
    out = copy.deepcopy(script); changed, no = {}, {}; paper = out.get("paper") if isinstance(out.get("paper"), dict) else {}; lines = out.get("lines") or []
    if chapters and not isinstance(chapters, dict) or sounds and not (isinstance(sounds, list) and all(isinstance(x, str) and x.strip() for x in sounds)): return script, {}, {"": "chapters is {line: name}, sounds_off a list of names"}
    title = str((script.get("plan") or {}).get("title") or script.get("title") or ""); faults_ = lambda: CW.chapter_faults(lines, out.get("chapters") or [], title)
    for k, v in (chapters or {}).items():
        key = f"chapter {str(k)[:12]}"; name = " ".join(v.split()) if isinstance(v, str) else ""
        c = next((c for c in out.get("chapters") or [] if str(c.get("line")) == str(k).strip()), None)
        if c is None: no[key] = "no chapter begins at this line"; continue
        if not name or re.search("[<>]", name): no[key] = "it is no name"; continue
        before = faults_(); was = c.get("name"); c["name"] = name
        if new := [f for f in faults_() if f not in before]: no[key] = "; ".join(new)
        elif name != was: changed[key] = {"was": {"name": was}}
    moments = [m for m in [*(out.get("moments") or []), *(paper.get("moments") or []), *(l.get("moment") for l in lines)] if isinstance(m, dict)]
    rows_ = [r for r in out.get("rows") or [] if isinstance(r, dict)]
    for x in sounds or []:
        x = x.strip(); was = {}
        for m in moments:
            if cut := [b for b in m.get("build") or [] if isinstance(b, dict) and b.get("sound") == x]: was.setdefault("build", []).extend(cut); m["build"] = [b for b in m["build"] if b not in cut]
            if m.get("hit_sound") == x: was.setdefault("hit_sound", []).append(m.get("line")); m["hit_sound"] = ""
        for r in rows_:
            if r.get("sound") == x: was.setdefault("rows", []).append(r.get("line")); r["sound"] = ""
        if was: changed[f"sound {x}"] = {"was": was}
        else: no[f"sound {x[:30]}"] = "the paper does not hold this sound"
    return (script, {}, no) if no else (out, changed, {})


def mended(script, asked, people=None, chapters=None, sounds=None):
    """(the script with its new orders, {line: {"was", "say"}} changed, {line: why} refused); the script given stays as it is. A row of pictures alone: a bad order is refused, the others stand. A row that also changes
    words, a speaker or a place is taken whole or not at all (worded)."""
    if chapters or sounds:      # the whole row or nothing
        out, changed, no = _renamed(script, chapters, sounds)
        if no or not (asked or people): return out, changed, no
        out, more, no = mended(out, asked, people)
        return (script, {}, no) if no else (out, {**more, **changed}, {})
    if _words_row(asked, people): return worded(script, asked if isinstance(asked, dict) else {}, people)
    out = copy.deepcopy(script); lines = out.get("lines") or []; changed, refused = {}, {}
    if not isinstance(asked, dict) or not asked: return out, changed, {"": 'the row has no {"lines": {"0": {"seen": "..."}}}'}
    for k, x in asked.items():
        k = str(k).strip()
        if not re.fullmatch(r"[0-9]{1,4}", k) or int(k) >= len(lines): refused[k[:12]] = "the paper has no such line"; continue
        k = str(int(k)); line = lines[int(k)]
        if not isinstance(x, dict) or set(x) != {"seen"}: refused[k] = f"only {', '.join(FIELDS)} of a line may change"; continue
        if F := faults(x["seen"], script["lines"]): refused[k] = "; ".join(F); continue
        new = " ".join(x["seen"].split())
        if new != line.get("seen"): changed[k] = {"was": {"seen": str(line.get("seen") or "")}, "say": _say(line)}; line["seen"] = new; _pictured(line, [str(q.get("name") or "").strip() for q in (script.get("paper") or {}).get("people") or [] if isinstance(q, dict)])
        else: changed[k] = {"say": _say(line)}      # a job that was killed before it marked the row had done it
    return out, changed, refused


def again(script, d):
    out, n = _lines_again(script, d); done = (d.get("done") or {}).get("changed") if isinstance(d.get("done"), dict) else None
    for k, x in (done or {}).items():      # a name or a sound that stands again as it was
        kind, _, what = k.partition(" "); was = x.get("was") if isinstance(x, dict) else None
        if kind == "chapter" and was and any(str(c.get("line")) == what and c.get("name") == was.get("name") for c in out.get("chapters") or []): new, got, _no = _renamed(out, {what: d["chapters"][what]}, None)
        elif kind == "sound" and was: new, got, _no = _renamed(out, None, [what])
        else: continue
        out, n = new, n + len(got)
    return out, n


def _lines_again(script, d):
    """A row that is done, put into a paper that was made anew from its older writing since (comicfilm._relaw): (script, how many lines). Only where the very same old line stands again; a row with words whole or not at all."""
    done = (d.get("done") or {}).get("changed") if isinstance(d.get("done"), dict) else None; lines = script.get("lines") or []; asked = d.get("lines") if isinstance(d.get("lines"), dict) else {}
    stands = lambda k, x: isinstance(x.get("was"), dict) and str(k).isdigit() and int(k) < len(lines) and _say(lines[int(k)]) == x.get("say") and all(_had(lines[int(k)], f) == v for f, v in x["was"].items())
    # a row of pictures alone that a later job marked (the first was killed before it could) has no "was": the same words with another picture are the line it meant
    bare = lambda k, x: not _words_row(asked, d.get("people")) and "was" not in x and str(k).isdigit() and int(k) < len(lines) and _say(lines[int(k)]) == x.get("say") and " ".join(str((asked.get(k) or {}).get("seen") or "").split()) != str(lines[int(k)].get("seen") or "")
    todo = {k: asked[k] for k, x in (done if isinstance(done, dict) else {}).items() if isinstance(x, dict) and k in asked and (stands(k, x) or bare(k, x))}
    folk = d.get("people") if isinstance(d.get("people"), dict) else None; lined = {k: x for k, x in (done or {}).items() if str(k).isdigit()}
    if not (todo or folk and done) or _words_row(asked, folk) and len(todo) < sum("was" in x for x in lined.values()): return script, 0
    out, changed, refused = mended(script, todo, folk); return (script, 0) if refused else (out, sum("was" in x for x in changed.values()))


def _rows(fid=""):
    from whatifs import storyshort as ST
    return [r for r in ST.rows(KIND) if not fid or str(r.get("id") or "").strip() == fid]


def _open(r): return not str(r.get("note") or "").strip()


def _read(r):
    try: d = json.loads(r.get("json") or ""); return d if isinstance(d, dict) else None
    except (TypeError, ValueError): return None


def _mark(r, note, d=None):
    """The row's own answer. The first open row of this film with these very words is meant: a second one keeps its turn."""
    from whatifs import storyshort as ST
    new = {"note": note[:4000]}
    if d is not None:
        text = json.dumps(d, separators=(",", ":"))
        if len(text) > CELL: text = json.dumps(dict(d, done=dict(d["done"], changed={k: {"say": x.get("say", "")} for k, x in d["done"]["changed"].items()})), separators=(",", ":"))
        if len(text) <= CELL: new["json"] = text
    store().update_where(ST.TAB, {"kind": KIND, "id": r.get("id"), "json": r.get("json") or "", "note": r.get("note") or ""}, new)


def _late(r, now, why): _mark(r, f"too late {now:%Y-%m-%d}: {why}. Nothing was changed.")


def _told(now, changed, refused, words=False):
    by = lambda ks: ", ".join(sorted(ks, key=lambda k: (len(k), k)))
    if refused and not changed and words: return f"refused {now:%Y-%m-%d}, nothing was changed: " + "; ".join((f"{'line ' * k.isdigit()}{k}: " if k else "") + refused[k] for k in sorted(refused, key=lambda k: (len(k), k)))
    if named := [k for k in changed if k.startswith(("chapter ", "sound "))]:
        rest = {k: x for k, x in changed.items() if k not in named}
        return f"done {now:%Y-%m-%d}: {', '.join(named)} changed" + (f"; {len(rest)} lines changed (lines {by(rest)})" if rest else "")
    out = f"done {now:%Y-%m-%d}: " + (f"{len(changed)} {'line' if words else 'picture order'}{'s' if len(changed) != 1 else ''} changed (line{'s' if len(changed) != 1 else ''} {by(changed)})" if changed else "nothing was changed")
    return out + "".join(f"; line {k} refused, its old order stays: {refused[k]}" if k else f"; refused: {refused[k]}" for k in sorted(refused, key=lambda k: (len(k), k)))


def _keep(p, script, wd):
    from whatifs import setfilm as SF
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
    SF._store(p, "script", wd, ["script.json"])


def _apply(p, script, wd, now, may=lambda: True):
    """Every row of this film on its script: the script that stands from now on. A script that is not kept in the Drive changes nothing, and the rows wait for the next job."""
    rows = [(r, _read(r)) for r in _rows(p["id"])]; new, marks = script, []
    for r, d in rows:      # what stood already comes first, then the new rows in their order
        if not _open(r) and d and str(r.get("note")).startswith("done"): new, _n = again(new, d)
    for r, d in rows:
        if not _open(r): continue
        if d is None: marks.append((r, f"refused {now:%Y-%m-%d}: its json cannot be read. Nothing was changed.", None)); continue
        before = new; new, changed, refused = mended(new, d.get("lines"), d.get("people"), d.get("chapters"), d.get("sounds_off"))
        if changed and _words_row(d.get("lines"), d.get("people")) and len(json.dumps([d, changed])) > CELL - 1000: new, changed, refused = before, {}, {"": "it is too long for its cell to keep the old words: lay it as two rows"}
        said = _fresh(before, new) if changed and _words_row(d.get("lines"), d.get("people")) else []
        marks.append((r, _told(now, changed, refused, _words_row(d.get("lines"), d.get("people")) or _extras(d)) + (f". A note, it holds nothing: {'; '.join(said)[:400]}" if said else ""), dict(d, done={"day": f"{now:%Y-%m-%d}", "changed": changed, "refused": refused})))
    n = sum(a != b for a, b in zip(new.get("lines") or [], script.get("lines") or []))
    if new != script:
        if not may(): return script
        quiet(new)
        try: _keep(p, new, wd)
        except Exception:
            with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(script, f)
            raise
        log(f"comic film {p['id']}: {n} lines of its paper are mended by the desk", "INFO", p["id"])
    for r, note, d in marks:
        try: _mark(r, note, d)
        except Exception as x: log(f"comic film {p['id']}: a mend of its paper was not marked as done ({type(x).__name__})", "WARN", p["id"])      # done again by the next job: the same orders, no harm
    return new


def _voiced(have): return any(re.fullmatch(r"voice\d*", str(k)) for k in have or ())


HOLD_H, HOLD_SAYS = 1, 3      # hours until a film whose mend could not be laid is tried again (the others go on meanwhile); from which try on its card names it
def _hold(p, x, now):
    """This film waits before its voices: its paid orders would be spoken from the old words. Always ends in Waits; a film that waits for days ends as every waiting film does (comicfilm._waited_out)."""
    from whatifs import comicfilm as CF
    n = int(p.get("mend_waits") or 0) + 1; p.update(mend_waits=n, after=iso(now + dt.timedelta(hours=HOLD_H)))
    if n >= HOLD_SAYS: CF._away(p, "mend", f"The long film '{p.get('title') or p.get('id')}' waits before its voice: the mend of its story could not be laid, tried {n} times. Nothing is paid meanwhile, the other films go on, and it is tried again every hour.", now, at_once=True)
    raise CF.Waits(f"the mend of its paper could not be laid ({type(x).__name__}: {scrub(x)[:120]}): its voices wait for it, try {n}")


def at_film(p, script, wd, have, now=None):
    """The script this film goes on with (comicfilm.make, right before its voices are ordered). A refused order holds nothing: it was answered. An order that could not be laid at all (the Drive or the Sheet
    away, our own fault) HOLDS THIS FILM before its voices are paid (2 Jan 2027: the voice was bought on the old words, and the mend came too late for ever); once they are ordered, nothing stops it."""
    from whatifs.core import GoogleSignInDead
    try:
        if not on(): return script
        now = now or now_utc()
        if _voiced(have):
            for r in _rows(p["id"]):
                if _open(r) and not _names_only(_read(r)): _late(r, now, "the voices of this film are ordered already")
            return _apply(p, script, wd, now) if any(_open(r) for r in _rows(p["id"])) else script
        new = _apply(p, script, wd, now) if _rows(p["id"]) else script
        p.pop("mend_waits", None); return new
    except GoogleSignInDead: raise
    except Exception as x:
        if not _voiced(have): _hold(p, x, now or now_utc())
        log(f"comic film {p.get('id')}: the mend of its paper was not done, it goes on as it is written ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p.get("id")); return script


def due(now=None):
    """Does an order lie here for a paper that waits (comicfilm.ahead_due: the hourly job is opened for it)? Free, writes nothing, never raises."""
    from whatifs import comicfilm as CF
    try:
        if not on(): return False
        now = now or now_utc(); ready = {str(r.get("id")) for r, d in CF.papers() if d.get("step") == "ready" and not d.get("mending") and not str(r.get("short_id") or "").strip()}
        return any(_open(r) and str(r.get("id") or "").strip() in ready and (t := parse_iso(r.get("ts"))) and now - t < dt.timedelta(days=ASKS_D) for r in _rows())
    except Exception as x: log(f"the mends of the waiting papers were not counted ({type(x).__name__}: {scrub(x)[:120]})", "WARN"); return False


def visit(now=None):
    """The waiting papers, before their films begin (comicfilm.write_ahead): so the desk reads the answer on the row early. A film's own job does it again if need be. Never raises."""
    from whatifs import comicfilm as CF, setfilm as SF
    try:
        if not on(): return
        now = now or now_utc(); papers = {str(r.get("id")): (r, d) for r, d in CF.papers()}
        for fid in dict.fromkeys(str(r.get("id") or "").strip() for r in _rows() if _open(r)):
            try:
                rows = [r for r in _rows(fid) if _open(r)]; row, p = papers.get(fid, (None, None)); had = SF._rows(p) if p and p.get("id") else {}
                if row is None: why = "no paper has this id"
                elif str(row.get("short_id") or "").strip(): why = "this film is made or closed"
                elif _voiced(had):
                    for r in rows:
                        if not _names_only(_read(r)): _late(r, now, "the voices of this film are ordered already")
                    continue      # a row of names alone waits for the film's own job
                else: why = ""
                if why:
                    for r in rows: _late(r, now, why) if row is not None else _mark(r, f"refused {now:%Y-%m-%d}: {why}. Nothing was changed.")
                    continue
                if p.get("step") != "ready" or p.get("mending") or "script" not in had: continue      # it is written or mended now, or its film has begun: its own job does it
                with CF._waiting(fid), tempfile.TemporaryDirectory() as wd:
                    SF._back(p, wd, "script")
                    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: script = json.load(f)
                    _apply(p, script, wd, now, may=lambda: not CF._taken(fid))
            except Exception as x: log(f"comic film {fid}: the mend of its waiting paper was not done this time ({type(x).__name__}: {scrub(x)[:120]})", "WARN", fid)
    except Exception as x: log(f"the mends of the waiting papers were not read ({type(x).__name__}: {scrub(x)[:120]})", "WARN")

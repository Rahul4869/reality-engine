"""The teller is shown one finished telling of ours, the measure of how well a story can be told, and takes nothing it tells. See docs/CURRENT/SYSTEM.md."""
import hashlib
import json
import re

from whatifs import tellkind as TK
from whatifs.core import log, safe_rows, scrub

HEAD = ("HOW WELL IT CAN BE DONE: a story of ours, told for another kind of film. Learn HOW it is told: how the first sentence already holds the whole film; how the rule is learned from what happens and never explained; "
        "what the teller keeps back until it hurts; how every win becomes the next danger; how one small thing seen early saves them; how somebody else's face tells the size of a deed; how the last line turns the first one round. "
        "Nothing of WHAT it tells comes back in yours: no name, place, thing, joke or rule of it, and neither its first nor its last sentence.")
RUN = 8      # so many words in a row of the example are taken from it
NOT_NAMES = frozenset(("i im ill ive id god lord mom mum dad mother father mama papa grandma grandpa uncle aunt sir madam mr mrs ms miss dr doctor captain king queen prince princess boss mayor judge officer "
                       "monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december christmas english ok tv").split())      # a capital letter that names nobody
NOT_THINGS = frozenset(("what whats who whose when where why how that this these those there here the and but for nor from with into onto over under after before until upon about against out off not never ever only just even also again "
                        "you your yours yourself our ours their theirs his her hers its they them she him all any each every some one two three none other another same own more most much very too than then "
                        "can could will would may might must shall should does did done has have had was were are been being get gets got make makes made take takes took give gives gave go goes went come comes came "
                        "see sees saw seen look looks hear hears heard say says said tell tells told know knows knew think feel feels felt want wants wish become became turn turns turned stop stops stopped start started "
                        "keep keeps kept let lets live lives lived die dies died find finds found lose loses lost open opens opened close closed read reads write call called touch move moved stand stood stay fall fell run ran "
                        "thing things something anything everything nothing someone anyone everyone nobody somebody anybody everybody people person man men woman women boy girl friend friends "
                        "girlfriend boyfriend wife husband mother father mum mom dad brother sister son daughter family boss dog cat "
                        "time times day days night nights year years life world first last next new old little big good bad real true whole secret back away down").split())      # a word of a title that is not its thing
_WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*")


def _words(text): return [(m.start(), m.end(), m.group()) for m in _WORD.finditer(str(text or ""))]
def _bare(word): return re.sub("['\u2019]s$", "", word)
def _n(word): return re.sub("['\u2019]", "", _bare(word).lower())
def _plain(text): return " ".join(str(text or "").split())
def _forms(word): return {word, word + "s", word + "es", word[:-1] if word.endswith("s") else word}


def _num(value):
    try: return float(value)
    except (TypeError, ValueError): return 0.0


def _told_rows():
    """{id: (kind, title, the row's json, telling)} of the idea rows that hold a finished telling, their films made or not."""
    from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW
    most = int(CW.seconds()[1] * CW.WPS)      # a film's longest voice: what is longer is no finished telling, and the reading stays paid for one film's words
    out = {}
    try: rows = CI.newest(CF.IDEA)
    except Exception as e: log(f"comic writing: our tellings could not be read ({scrub(e)[:80]})", "WARN"); return out
    for r, d in rows:
        text = str(d.get("told") or "").strip()
        if text and len(text.split()) <= most: out[str(r.get("id"))] = (CF.row_kind(r, d), str(d.get("title") or r.get("title") or ""), d, text)
    return out


def _shown_last(ep):
    """The ids the last two films were shown, as their papers keep them."""
    from whatifs import comicfilm as CF, comicidea as CI
    return [str(d["example"]) for r, d in CI.newest(CF.PAPER) if d.get("example") and str(r.get("id")) != str(ep)][:2]


def _days(row):
    try: days = json.loads(row.get("days") or "[]")
    except (TypeError, ValueError): return []
    return [d for d in days if isinstance(d, list) and len(d) > 3] if isinstance(days, list) else []


def _kept(ids):
    """{idea id: the share its viewers watched of its film}, only where our own numbers may be read: tab Analytics, else tab Lifetime, from lifetime.share_ok's views on."""
    from whatifs import comicfilm as CF, lifetime as LIFE
    films = {str(r.get("id")): str(d.get("idea")) for r, d in CF.papers() if str(d.get("idea")) in ids}
    if not films: return {}
    yts = {str(r.get("id")): str(r.get("yt_id") or "") for r in safe_rows("Specials")}; ana, life, out = safe_rows("Analytics"), safe_rows("Lifetime"), {}
    for fid, iid in films.items():
        mine = lambda r, key: str(r.get(key) or "") == fid or bool(yts.get(fid)) and str(r.get("yt_id") or "") == yts[fid]
        got = None
        for r in ana:      # the latest reading stands
            if mine(r, "episode_id") and (share := _num(r.get("avg_view_pct"))) > 0: got = (share * 100 if share <= 1 else share, _num(r.get("views")))
        if not got and (days := _days(next((r for r in life if mine(r, "video_key")), {}))) and (views := sum(_num(d[1]) for d in days)):
            got = (100 * sum(_num(d[3]) for d in days) / views, views)
        if got and LIFE.share_ok(got[1]): out[iid] = max(out.get(iid, 0.0), got[0])
    return out


def pick(idea, spine, ep):
    """The id of the telling this film's teller is shown, "" = none. Never one of the film's own kind, never one of the last two shown; the one whose film kept its viewers best, else by the title's hash."""
    from whatifs import comicwrite as CW
    try:
        if not (rows := _told_rows()): return ""
        kind = TK.of(spine) or TK.of(idea) or ("POWER" if TK.on() and (CW.is_power(idea) or str(idea.get("form") or "") == "power") else "")
        last, own = set(_shown_last(ep)), _plain(idea.get("told"))
        fit = [i for i, (k, _title, _d, text) in rows.items() if i not in last and _plain(text) != own and (not kind or k and k != kind)]      # own: a telling that came with this idea and was not fit for its film
        if not fit: return ""
        kept = _kept(set(fit)); title = str(idea.get("title") or "")
        return min(fit, key=lambda i: (-kept.get(i, -1.0), hashlib.sha1(f"{title}|{i}".encode()).hexdigest()))
    except Exception as e:
        log(f"comic writing: no telling of ours could be chosen as the measure ({scrub(e)[:80]}): the story is told without one", "WARN", ep); return ""


def shown(iid):
    """That telling as the teller gets it, whole, under its heading; "" = none."""
    row = _told_rows().get(iid) if iid else None
    return f"{HEAD}\n\n{row[3]}" if row else ""


def measure(iid):
    """That telling bare, as the listener hears it beside the new one; "" = none."""
    row = _told_rows().get(iid) if iid else None
    return row[3] if row else ""


def keep(p, path):
    """The id shown goes onto the film's paper (path = the book's answer), so that the next two films are shown another."""
    with open(path, encoding="utf-8") as f: iid = str(json.load(f).get("result") or "")
    if iid: p["example"] = iid


def _names(example, d):
    """Its proper names: a capital letter inside a sentence on a word that never stands small, and the people its row lists."""
    words = _words(example); small = {_n(w) for _a, _b, w in words if w[0].islower()}
    got = {_bare(w) for a, _b, w in words if w[0].isupper() and (before := example[:a].rstrip()) and before[-1] not in ".!?:\u2026\"'\u201c\u2018("}
    got |= {str(p["name"]) for p in d.get("people") or [] if isinstance(p, dict) and p.get("name")}
    return {x for x in got if len(x) > 1 and _n(x) not in NOT_NAMES and _n(x) not in small}


def taken(text, iid, idea, spine):
    """[(what, as it stands in the new telling)] of what it took from the example: "words" (RUN in a row), its hero's or another's "name", its title's "thing". What the film's own idea or plot names is its right."""
    if not (row := _told_rows().get(iid)): return []
    _kind, title, d, example = row
    new = _words(text); low = [_n(w) for _a, _b, w in new]; old = [_n(w) for _a, _b, w in _words(example)]
    grams = {tuple(old[i:i + RUN]) for i in range(len(old) - RUN + 1)}; out, i = [], 0
    while i + RUN <= len(low):
        if tuple(low[i:i + RUN]) not in grams: i += 1; continue
        j = i
        while j + 1 + RUN <= len(low) and tuple(low[j + 1:j + 1 + RUN]) in grams: j += 1
        out.append(("words", text[new[i][0]:new[j + RUN - 1][1]])); i = j + RUN
    own = {_n(w) for _a, _b, w in _words(json.dumps([[idea.get(k) for k in ("title", "wish", "own", "pitch", "rule", "catch", "force", "price", "stakes")], spine], ensure_ascii=False, default=str))}
    stands = {_bare(w) for _a, _b, w in new}
    out += [("name", x) for x in sorted(_names(example, d)) if x in stands and _n(x) not in own]
    heard = {_n(w) for w in old}
    for thing in sorted({_n(w) for _a, _b, w in _words(title)}):
        if len(thing) < 3 or thing in NOT_THINGS or not _forms(thing) & heard or _forms(thing) & own: continue
        if found := next((_bare(w) for _a, _b, w in new if _n(w) in _forms(thing)), None): out.append(("thing", found))
    return out


def said(found):
    """What is wrong, for whoever tells the place anew."""
    if not found: return []
    lines = {"words": "- these words stand in it: \"{}\"", "name": "- the name {0}: answer \"old\": \"{0}\" and \"new\": one other name alone; it is changed wherever it stands", "thing": "- its thing, {}: take another"}
    return ["Taken from another story of ours, whose words, names and things may not come back:"] + [lines[k].format(x) for k, x in found]


def places(parts, found):
    """{number: True} of the stretches (telling._stretches) that hold words or a thing of the example; a name is changed everywhere and needs none."""
    joined = " ".join(parts); ends, at = [], 0
    for p in parts: ends.append((at, at + len(p))); at += len(p) + 1
    out = {}
    for what, x in found:
        if what == "name": continue
        for m in re.finditer(re.escape(_plain(x)) if what == "words" else rf"\b{re.escape(x)}\b", joined, 0 if what == "words" else re.I):
            out.update({str(k): True for k, (a, b) in enumerate(ends, 1) if a < m.end() and m.start() < b})
    return out


def renamed(text, got, names):
    """The story with a taken name changed wherever it stands; "" = the answer is no new name."""
    old, new = _bare(str(got.get("old") or "").strip(" .,\"'")), str(got.get("new") or "").strip(" .,\"'")
    return re.sub(rf"\b{re.escape(old)}\b", lambda _m: new, text) if old in names and 0 < len(new.split()) <= 3 else ""

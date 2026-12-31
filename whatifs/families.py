"""A maker's model families by what they are: a new name is a candidate by its price, by what its maker says it reads and by its place on the maker's page. See docs/CURRENT/SYSTEM.md."""
# K36 (31 Dec 2026): Google renamed its text models and the tier words "pro" / "flash" no longer named the newest ones, so none was ever found. Nothing here switches a model: it only says which id
# discovery offers, and drift's walk (price, shadow test, probation) decides. Every page read here is the maker's own and free.
from __future__ import annotations
import re
from whatifs.core import S, log, scrub
from whatifs import core, drift as DR

MODELS_PAGE = "https://aistudio.google.com/docs/models.md"
MODEL_PAGE = "https://aistudio.google.com/docs/models/{}.md"
GEM_ROLES = ("gem_pro", "gem_flash")
CLAUDE_ROLES = ("sonnet", "opus")      # a new Claude family is a candidate for the first of these whose present price holds it
READS = ("image", "video")             # both roles of Google judge pictures and films
_FAMILY = re.compile("gem" r"ini-(?:(\d+(?:\.\d+)*)-)?([a-z]+)(?:-(?:\d{3}|\d{2}-\d{4}|\d{2}-\d{2}))?")
_CLAUDE = re.compile("cla" r"ude-(?:\d+(?:-\d+)?-)?([a-z]+)(?:-[\d.-]+)?")


# ------------------------------------------------------------------ what a name says
def family(mid):
    """(family word, version) of a Gemini id whose name says no tier ("...-4-x" -> ("x", (4,)), "...-x" -> ("x", ())), else None."""
    m = _FAMILY.fullmatch(str(mid or "").split("/")[-1])
    if not m or m[2] in ("pro", "flash", "exp", "preview", "latest"): return None
    return m[2], tuple(int(n) for n in m[1].split(".")) if m[1] else ()

def claude_line(mid):
    """The family word of a Claude id, "" when its name has none."""
    m = _CLAUDE.fullmatch(str(mid or ""))
    return m[1] if m and m[1] not in ("latest", "preview") else ""

def line_of(mid):
    """The family a model id belongs to: a Gemini tier word or family word, a Claude family word; "" = none read."""
    from whatifs.models import CLAUDE_FAMILIES
    m = str(mid or "").lower().split("/")[-1]
    if m.startswith("gem" "ini-"): return next((w for w in ("pro", "flash") if w in m.split("-")), "") or (family(m) or ("",))[0]
    if m.startswith("cla" "ude-"): return next((f for f in CLAUDE_FAMILIES if f in m), "") or claude_line(m)
    return ""

def same_line(role, cur, cand):
    """Same maker, same family, and a price (in and out, both known) not above the present one: such a candidate may be tested while the channel is paused."""
    if not (cur and cand and line_of(cand)) or line_of(cur) != line_of(cand): return False
    a, b = DR._counted_price(role, cand), DR._counted_price(role, cur)
    return bool(a and b and a[0] <= b[0] + 1e-9 and a[1] <= b[1] + 1e-9)

def dearer(role, cand, cur):
    """Is the candidate's output price above TEXT_MAX_PRICE_RATIO times the present model's (both known)?"""
    a, b = DR._counted_price(role, cand), DR._counted_price(role, cur)
    return bool(a and b and a[1] > S("TEXT_MAX_PRICE_RATIO", float) * b[1] + 1e-9)


# ------------------------------------------------------------------ what the maker's pages say
def models_page(text):
    """{model code: {"rank", "gen", "reads"}} from Google's models page, pure: rank = the order the page first names the code in (the maker lists the most
    capable first), gen = the number of the section it stands in, reads = the words of its 'Modalities' line (empty = the page gives none)."""
    out, code, gen = {}, None, ()
    for line in str(text or "").splitlines():
        head = re.match(r"#{2,3}\s+(?:All\s+)?Gemini\s+(\d+(?:\.\d+)?)\b", line)
        if head: gen = tuple(int(n) for n in head[1].split(".")); code = None; continue
        named = re.findall("`(gem" r"ini-[a-z0-9.-]+)`", line)
        for c in named: out.setdefault(c, {"rank": len(out), "gen": gen, "reads": set()})
        if "Model code" in line: code = named[0] if named else None
        elif code and "Modalities" in line:
            out[code]["reads"] = set(re.findall(r"[a-z]+", re.sub(r"\([^)]*\)", " ", line.split("Modalities", 1)[1].lower()))); code = None
    return out

def data_types(text):
    """(words read, words written) of a model's own page ("Supported data types", **Inputs**, **Output**), None = the page has no such part."""
    lines = [x.strip() for x in str(text or "").splitlines() if x.strip()]
    i = next((k for k, x in enumerate(lines) if "supported data types" in x.lower()), None)
    if i is None: return None
    now, ins, outs = "", [], []
    for x in lines[i + 1:i + 14]:
        low = re.sub(r"\]\([^)]*\)", " ", x.lower())
        if low.startswith("**input"): now = "in"
        elif low.startswith("**output"): now = "out"
        elif now == "in": ins.append(low)
        elif now == "out": outs.append(low); break
    words = lambda rows: set(re.findall(r"[a-z]+", " ".join(rows)))
    return (words(ins), words(outs)) if ins else None

def _pages():
    """A page reader that asks each address once: drift's own (a test's stand-in); in fake mode with the real one nothing is read (as drift.judge_ends)."""
    got = {}
    def read(url):
        if core.FAKE and DR._fetch_page is DR._FETCH0: return ""
        if url not in got:
            try: got[url] = DR._fetch_page(url) or ""
            except Exception as e: log(f"a maker's model page was not read ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); got[url] = ""
        return got[url]
    return read

def _price(mid, role, fetch_known=True):
    """The price row of a candidate by the find_price road, with no card: the maker's page today (free; kept), else the row we hold, else one search."""
    row = DR.page_price(mid, role)
    if row: DR.keep_price(mid, row)
    return DR.find_price(mid, role, names=DR.id_names(mid), quiet=True)


# ------------------------------------------------------------------ Google
def _representatives(models):
    """{family word: {"mid", "ids" newest numbered first, "ver", "entry"}} of the finished text models whose name says no tier. The numbered id of a family
    stands before its unnumbered one; picture, voice, live, transcribe, embedding, robotics and lite models are no text models (drift.GEM_BAD)."""
    got = {}
    for m in models:
        mid = str(m.get("name", "")).split("/")[-1]; base = m.get("baseModelId") or mid; f = family(mid)
        if not f or "generateContent" not in m.get("supportedGenerationMethods", []) or not DR.preview_ok(mid): continue
        if DR.is_image(mid) or any(b in base or b in mid for b in DR.GEM_BAD): continue
        got.setdefault(f[0], []).append((f[1], mid, m))
    out = {}
    for word, ids in got.items():
        ids.sort(key=lambda x: (x[0], x[1]), reverse=True)
        out[word] = {"mid": ids[0][1], "ids": [x[1] for x in ids], "ver": ids[0][0], "entry": ids[0][2]}
    return out

def reads_film(word, rep, info, read):
    """Does the maker say this family reads pictures and video (and writes text)? True / False / None (says nothing): the list entry's own field where it
    has one, else the 'Modalities' line of the models page, else the model's own page."""
    said = next((rep["entry"][k] for k in ("supportedInputModalities", "inputModalities") if rep["entry"].get(k)), None)
    said = {str(x).lower() for x in said} if said else None
    if said is None:
        rows = sorted(((c != rep["mid"], c, v["reads"]) for c, v in info.items() if v["reads"] and (family(c) or ("",))[0] == word), key=lambda x: x[:2])
        said = rows[0][2] if rows else None
    if said is None:
        for mid in rep["ids"]:
            got = data_types(read(MODEL_PAGE.format(mid)))
            if got: return "text" in got[1] and all(w in got[0] or w + "s" in got[0] for w in READS)
        return None
    return all(w in said or w + "s" in said for w in READS)

def google(found, models, current, dead=()):
    """Item 1 and 2: the families without a tier word join gem_flash / gem_pro. `found` = drift.gemini_roles' answer, changed and returned: a family is a
    candidate for a role when the maker says it reads pictures and video and its output price is not above TEXT_MAX_PRICE_RATIO times the role's present
    model's; among the role's candidates the newest wins, then the one the maker's page ranks higher; an older one never takes the place of a newer live
    one. A family that serves no role is left in found["new"] with its reason in found["why"] (one Model_Changes row, no card)."""
    reps = _representatives(models)
    if not reps: return found
    read = _pages(); info = models_page(read(MODELS_PAGE))
    newest = max((r["ver"] for r in reps.values()), default=())
    ratio = S("TEXT_MAX_PRICE_RATIO", float); why, taken, prices, film = {}, set(), {}, {}

    def key(mid):
        f = family(mid)
        rows = [v for c, v in info.items() if c == mid] or ([v for c, v in info.items() if (family(c) or ("",))[0] == f[0]] if f else [])
        rank = min((v["rank"] for v in rows), default=10 ** 6)
        if not f: return (DR.gem_ver(mid), -rank)
        return (f[1] or next((v["gen"] for v in rows if v["gen"]), newest), -rank)      # an unnumbered id counts as its family's newest

    for role in GEM_ROLES:
        cur = current.get(role)
        if not cur: continue                                   # a first discovery has no present price to compare with
        st = DR._tstate().get(role) or {}; alive = role not in dead and cur not in (st.get("not_found") or ())
        present = DR._usd_m(role, cur)[1]; good, unpriced = [], []
        for word, rep in sorted(reps.items()):
            mid = next((i for i in rep["ids"] if i not in (st.get("not_found") or ())), None)
            if not mid or rep["mid"] in (st.get("rejected") or ()): continue
            if word not in film: film[word] = reads_film(word, rep, info, read)
            if film[word] is False or (film[word] is None and DR.tier_alias(mid) != role):
                why.setdefault(word, {})["reads"] = "its maker does not say that it reads pictures and video"; continue
            if mid not in prices: prices[mid] = _price(mid, role)
            p = prices[mid]
            if not p: why.setdefault(word, {})["price"] = "no price of it could be read"; unpriced.append(mid); continue
            if p["out"] > ratio * present + 1e-9:
                why.setdefault(word, {})[role] = f"dearer than the model of {role} (${p['out']:g} against ${present:g} a million out)"; continue
            good.append(mid); taken.add(word)
        named = [i for i in found["ranked"].get(role) or [] if not family(i)]
        ranked = sorted(named + good, key=lambda i: (key(i), i), reverse=True)
        pick = found["roles"].get(role)
        if pick and family(pick) and pick not in good: pick = next((i for i in named), None)      # a name in GEM_TIER_ALIASES never brings in a dearer one
        if ranked and ranked[0] in good: pick = ranked[0] if not (alive and cur) or key(ranked[0]) > key(cur) else cur
        if alive and family(cur) and pick and pick != cur and key(cur) >= key(pick): pick = cur      # never back to an older one with a tier word
        if pick: found["roles"][role] = pick
        else: found["roles"].pop(role, None)
        found["ranked"][role] = (ranked + [i for w, r in sorted(reps.items()) if any(g in r["ids"] for g in good) for i in r["ids"] if i not in good]
                                 + ([] if alive else sorted(unpriced, key=lambda i: (key(i), i), reverse=True)))      # a dead role asks an unpriced one before none (drift.revive, F1)
        serving = pick if pick and family(pick) else cur if family(cur) else None
        only = found["preview_only"].get(role)
        if only and serving and key(only)[0] <= key(serving)[0]: found["preview_only"].pop(role)      # a finished family serves the role: no question about a preview
    if any(current.get(r) for r in GEM_ROLES):
        taken |= {family(current[r])[0] for r in GEM_ROLES if family(current.get(r))}      # a model in use is not "not used"
        found["new"] = {b: ms for b, ms in found["new"].items() if (family(ms[0]) or ("",))[0] not in taken}
        for word, rep in reps.items():
            if word in taken: continue
            if not any((family(ms[0]) or ("",))[0] == word for ms in found["new"].values()): found["new"][rep["mid"]] = [rep["mid"]]
        found["why"] = {b: "; ".join(why.get((family(ms[0]) or ("",))[0], {}).values()) for b, ms in found["new"].items()}
    return found


# ------------------------------------------------------------------ Anthropic
def reads_pictures(model):
    """Does the maker's list entry say the model reads pictures?"""
    v = (model.get("capabilities") or {}).get("image_input")
    return (v.get("supported") if isinstance(v, dict) else v) is True

def claude(found, data, current, dead=()):
    """Item 4: a new family name of Anthropic (found["new"], from drift.claude_roles) is a candidate for sonnet, else opus: by the list's word that it reads
    pictures and by its price. It takes the role's pick only when it is newer than both the present model and the family's own newest; drift.propose then
    makes it a candidate, never a switch. A model of the old family never takes the place of a newer one of another family that is live."""
    by = {m.get("id"): m for m in data}
    day = lambda mid: str((by.get(mid) or {}).get("created_at") or "")
    ratio = S("TEXT_MAX_PRICE_RATIO", float); why = {}
    for line, ms in sorted(found["new"].items()):
        entry = next((m for m in ms if DR.preview_ok(m.get("id"))), None)
        if entry is None or not any(current.get(r) for r in CLAUDE_ROLES): continue
        mid = entry["id"]
        if not reads_pictures(entry): why[line] = "the maker's list does not say that it reads pictures"; continue
        p = _price(mid, "sonnet")
        if not p: why[line] = "no price of it could be read"; continue
        role = next((r for r in CLAUDE_ROLES if current.get(r) and p["out"] <= ratio * DR._usd_m(r, current[r])[1] + 1e-9), None)
        if not role: why[line] = f"dearer than the models of sonnet and opus (${p['out']:g} a million out)"; continue
        st = DR._tstate().get(role) or {}
        if mid in (st.get("rejected") or ()) or mid in (st.get("not_found") or ()): continue
        found["ranked"][role] = sorted(dict.fromkeys((found["ranked"].get(role) or []) + [mid]), key=day, reverse=True)
        found["caps"][mid] = entry.get("capabilities") or {}
        if day(mid) > max(day(found["roles"].get(role)), "" if role in dead else day(current[role])): found["roles"][role] = mid
        found["new"].pop(line)
    for role in CLAUDE_ROLES:
        cur, pick = current.get(role), found["roles"].get(role)
        if cur and pick and cur != pick and role not in dead and role not in found["retiring"] and (by.get(cur) or {"lifecycle": ""}).get("lifecycle", "active") == "active" \
                and line_of(cur) != line_of(pick) and day(cur) > day(pick): found["roles"][role] = cur
    found["why"] = why
    return found

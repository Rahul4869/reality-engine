"""The picture model of the stories, for years: a newer one draws the same two test scenes as the one in use, and only a pass lets it draw our films. See docs/CURRENT/SYSTEM.md."""
# Board Q2 (24 Dec 2026), on the road of row 17c (sellers.buy: one list, one booking, one card). WHEN: once a month; every seventh day once Google has announced the end of the one in use; at once when that one answers
# 'not found', then one try a day. WHAT PASSES: no grave fault in either scene, at a price read that day on Google's own page, and our look and our people unchanged beside their sheets and beside the same scenes by the model
# in use; the judge of that must first refuse a picture that is not our look. A model that did not pass never draws a film: while the one in use is gone and none has passed, the films that need a bought picture wait.
from __future__ import annotations
import datetime as dt, json, os, re, shutil, tempfile, threading
from whatifs.core import FAKE, S, cost_mark, iso, log, now_utc, parse_iso, scrub, set_setting, store
from whatifs import samplekinds as SK

CELL, KIND, EP = "PICTURE_MODEL", "pic_google", "drift"
MOST_INR = 60.0                 # one try: at most eight pictures (two scenes, two models, two tries), a look at each, two looks side by side
TRIES = 2                       # tries at one scene, as a film's pictures have (storypics.ROUNDS)
SOON_D, LAST_D, WEEK_D, AGAIN_H = 60, 14, 7, 20      # an announced end is acted on so many days before it, a dearer model taken only in its last days; its page and a next try then every so many days; a model that is gone: one try in so many hours
END_PAGE = "https://ai.google.dev/gemini-api/docs/deprecations"
PRICE_PAGES = ("https://ai.google.dev/gemini-api/docs/pricing", "https://aistudio.google.com/docs/pricing")
_LOCK = threading.RLock()

def _figures(*ids):
    from whatifs import storyshort as ST
    return [c for i in ids for c in ST.cast() if c["id"] == i]

def scenes():
    """The two test scenes, the same for every model: two people with their hands at work, and a child with an animal, each told as the pictures of our films are."""
    shot = lambda who, place, start: {"seconds": 3.0, "start": start, "end": "", "act": "", "camera": "near, from the front", "hero": False, "figures": who, "place": place}
    return {"id": "test-scenes", "title": "", "mood": {"main": "PLAYFUL", "second": "TENDER", "turn_beat": 2, "back_beat": 0}, "figures": _figures("YOU", "MAYA", "LILY", "BISCUIT"),
            "places": [{"id": "KITCHEN", "words": "a small bright kitchen in the morning, a wooden table, one window"}, {"id": "STREET", "words": "a narrow old street in the evening after rain, one warm street lamp"}],
            "beats": [{"shots": [shot(["YOU", "MAYA"], "KITCHEN", "The young man lifts a round red kettle with both hands and laughs, his mouth open; the young woman beside him points at it with one finger, her other hand flat on the table.")]},
                      {"shots": [shot(["LILY", "BISCUIT"], "STREET", "The little sister kneels on the wet stones and holds Biscuit in both arms, her cheek at his ear, grinning; the dog looks up at her with his mouth open.")]}]}


# ------------------------------------------------------------------ which one draws, and what it costs
def _cell():
    try: v = json.loads(S("PICTURE_MODEL") or "{}")
    except ValueError: v = {}
    return v if isinstance(v, dict) else {}

def _put(**kw): set_setting(CELL, json.dumps({k: v for k, v in dict(_cell(), **kw).items() if v not in ("", None, {})}, sort_keys=True, separators=(",", ":")))

def maker():
    """The model that draws our bought pictures: the one that passed last, else the code's own."""
    return str(_cell().get("id") or SK.KINDS[KIND]["model"])

def rate(mid=None):
    """What a picture of this model costs beside the price our table was typed at (samplekinds.LISTED_USD): 1.0 for the code's own."""
    usd = (_cell().get("usd") or {}).get(mid or maker())
    return float(usd) / SK.LISTED_USD if usd else 1.0


# ------------------------------------------------------------------ Google's own pages and list
_DAY = re.compile(r"\b([A-Z][a-z]+ \d{1,2}, \d{4}|\d{4}-\d{2}-\d{2})\b")
_ID = lambda mid: re.compile(r"(?<![\w.-])" + re.escape(mid.lower()) + r"(?![\w-]|\.\w)")
_ONE_K = (re.compile(r"\$\s*(\d+(?:\.\d+)?)\s*(?:usd\s*)?(?:per|/|for an?|for one)\s*1k\b"), re.compile(r"\b1k\b[^$\n]{0,40}\$\s*(\d+(?:\.\d+)?)"))      # "$0.0336 per 1K image", "1K (1024x1024): $0.0336"

def _date(t):
    for f in ("%B %d, %Y", "%b %d, %Y", "%Y-%m-%d"):
        try: return dt.datetime.strptime(t, f).date()
        except ValueError: pass

def _end_on(text, mid, today):
    """The day on which this page says Google stops `mid`: the last day in the model's own row, beside the day it came out; None = no end is named."""
    for line in str(text or "").splitlines():
        m, days = _ID(mid).search(line.lower()), list(_DAY.finditer(line))
        if not m or not days or m.start() > days[0].start(): continue      # a row that names it only as what comes next
        end = _date(days[-1].group(1))
        if end and (len(days) > 1 or end > today): return end
    return None

def _section(text, mid):
    """The lines of a price page that belong to `mid`: from its own name to the next model's."""
    from whatifs import drift as DR
    lines = str(text or "").lower().splitlines()
    for rx in [_ID(mid)] + [re.compile(re.escape(n.removeprefix("gemini ")) + r"(?![-.]?\d| lite| pro)") for n in DR.id_names(mid)]:      # by its id; only a page without ids is read by the name
        out = []
        for i, line in enumerate(lines):
            if not rx.search(line): continue
            own = [line]
            for nxt in lines[i + 1:i + 60]:
                if re.search(r"\bgemini-[\w.-]+", nxt) and not _ID(mid).search(nxt): break
                own.append(nxt)
            out.append("\n".join(own))
        if out: return out
    return []

def _price_on(text, mid):
    """USD of one 1K picture of this model as the page lists it: the first in its own section (the standard price stands before the cheaper slow one)."""
    for own in _section(text, mid):
        hits = sorted((m.start(), float(m.group(1))) for rx in _ONE_K for m in rx.finditer(own))
        if hits and 0 < hits[0][1] < 1: return hits[0][1]
    return None

def listed(mid, fetch=None):
    """USD of one 1K picture of this model on Google's own price page today; None = it is not listed there. A page in another form than we know: one search call says the price and the address, and that number must stand in the model's own section."""
    from urllib.parse import urlparse
    from whatifs import drift as DR, governor as G, models as M
    fetch = fetch or DR._fetch_page
    def page(url):
        try: return fetch(url)
        except Exception as e: log(f"a price page was not read ({type(e).__name__}: {url})", "WARN"); return ""
    for url in PRICE_PAGES:
        if usd := _price_on(page(url), mid): return usd
    if not G.extras_allowed(DR._search_inr())[0]: return None
    try:
        r = M.ask("drift_price", "You read one provider's own price page. Answer only from that page, never from memory. JSON only.", f"Find the list price of ONE picture of 1K size (1024 pixels) made by the model id {mid}, standard tier, on Google's own pricing page. "
                  'Answer JSON: {"usd": USD for one such picture, "url": the address of that page}.', want_json=True, max_tokens=400, temperature=0.0, search=True, episode=EP)
        usd, u = float(r["usd"]), urlparse(str(r["url"]))
    except Exception as e: log(f"the price search for {mid} gave nothing ({type(e).__name__})", "WARN"); return None
    if u.scheme != "https" or (u.hostname or "").lower() not in DR.PRICE_HOSTS or not 0 < usd < 1: return None
    return usd if any(abs(v - usd) < 1e-9 for own in _section(page(u.geturl()), mid) for v in DR._nums(own, [mid])) else None

def on_list(present):
    """The finished picture models on Google's live list beside `present`, newest first (the pick of role gem_image: no preview, no lite); None = the list was not read."""
    import requests
    from whatifs import drift as DR
    try: ids = DR.gemini_roles(SK._google_list(requests) or [])["ranked"].get("gem_image") or []
    except Exception as e: log(f"Google's list of picture models was not read ({type(e).__name__})", "WARN"); return None
    return [m for m in ids if m != present] if ids else None


# ------------------------------------------------------------------ the two scenes, drawn and judged
class _Void(RuntimeError):
    """No answer about the model: the money, a look nobody read, a judge who sees nothing. Never a miss."""

def _pages(st, work):
    """{scene: the page with the sheets of who is in it}, as a film's pictures are drawn from it."""
    from whatifs import storypics as SP, storyshort as ST
    sheet = {c["id"]: SP._data(os.path.join("cast", c["file"])) for c in st["figures"]}
    return {k: SP.joined(x["figures"], sheet, os.path.join(work, f"people_{k}.jpg"), whole=SP.animals(st, x["figures"])) for k, x in enumerate(ST.shots(st), 1)}

def _drawn(mid, st, pages, work):
    """{scene: (its picture, what the look said)}: each drawn by `mid`, once more when the look found a grave fault."""
    from whatifs import looks as LK, sellers as SL, storypics as SP
    out = {}
    for k, page in pages.items():
        for n in range(1, TRIES + 1):
            path = os.path.join(work, f"{mid}_{k}_{n}.png"); words = SP._again(SP.picture_words(st, k, short=True), out[k][1] if k in out else None)
            SL.buy(KIND, LK._cut(LK.plain(words), SK.text_most(KIND)), EP, path, refs=[page], seed=f"test-scenes|{k}|{n}", model=mid, stay=True)
            try: said = SP.look(path, st, k, page, EP)
            except SP.Held as e: raise _Void(str(e))
            if k not in out or SP._best([out[k][1], said]) == 1: out[k] = (path, said)
            if not SP.hard(out[k][1]): break
    return out

def _side(files, out):
    from PIL import Image
    ims = [Image.open(f).convert("RGB") for f in files]; ims = [im.resize((round(im.width * 1100 / im.height), 1100), Image.LANCZOS) for im in ims]
    page = Image.new("RGB", (sum(im.width for im in ims), 1100)); x = 0
    for im in ims: page.paste(im, (x, 0)); x += im.width
    page.save(out, "JPEG", quality=92); return out

SAME = """Our animated films are drawn by one picture maker. Another one may take its place, and nobody who watches may see it. {shows}
Look at the LAST picture. same_look: is it drawn in the same look as {beside}: the same warm stylised 3D, rounded shapes, soft matte materials, rich warm colours and soft light, neither flat nor real nor grey? same_people: is every person and animal in it the one of the sheets: the same face, hair, skin or fur, body and clothes?
Small differences of pose, place and framing are no matter. Answer ONLY with this JSON: {{"same_look": true or false, "same_people": true or false, "why": "the largest difference, one short sentence"}}"""

def _same(pages, was, new, work):
    """(is it our look, are they our people, why), after the judge has refused a picture that is not our look: the same scenes in flat grey. Raises _Void when it did not."""
    from PIL import Image, ImageOps
    from whatifs import storypics as SP
    from whatifs.models import ask_vision
    people = list(pages.values()); grey = os.path.join(work, "grey.jpg")
    with Image.open(was or _side(people, os.path.join(work, "people.jpg"))) as im: ImageOps.posterize(im.convert("L"), 2).convert("RGB").save(grey, "JPEG")
    shows = f"Pictures 1 to {len(people)} are the sheets of our people." + (f" Picture {len(people) + 1} shows two scenes as they look in our films." if was else "") + " The last picture shows the scenes by the other maker."
    def ask(last):
        with cost_mark(SP.MARK): r = ask_vision("You are the last eye on an animated film. Answer with JSON only.", SAME.format(shows=shows, beside="the scenes of our films" if was else "the sheets"),
                                                [SP._b64(Image.open(f), 1200) for f in [*people, *([was] if was else []), last]], episode=EP)
        if not isinstance(r, dict) or not all(isinstance(r.get(k), bool) for k in ("same_look", "same_people")): raise _Void("the look side by side gave no answer")
        return r
    if ask(grey)["same_look"]: raise _Void("the judge took flat grey pictures for our look: its word counts for nothing")
    r = ask(new); return r["same_look"], r["same_people"], " ".join(str(r.get("why") or "").split())[:140]

def _kept(work):
    """The scenes by the model in use, as they were kept on the day it was taken or first looked at; "" = there are none."""
    from whatifs import publish as PUB
    fid = _cell().get("page"); path = os.path.join(work, "in_use.jpg")
    if not fid: return ""
    try: PUB.drive_download(fid, path); return path
    except Exception as e: log(f"the test scenes of the picture model in use were not read ({scrub(e)[:100]})", "WARN"); return ""

def _keep(page, mid):
    from whatifs import publish as PUB
    try: return str(PUB.drive_upload(page, f"test_scenes_{mid}.jpg")[0])
    except Exception as e: log(f"the test scenes of {mid} were not kept ({scrub(e)[:100]})", "WARN"); return ""

def _own(present, st, pages, work):
    """The present model's two scenes: the kept ones, else drawn now and kept."""
    if was := _kept(work): return was
    got = _drawn(present, st, pages, work); was = _side([p for p, _s in got.values()], os.path.join(work, "in_use.jpg")); _put(page=_keep(was, present)); return was

def _scenes_ahead(present):
    """No newer model is there: the two scenes by the one in use are made once and kept, for the day it ends without a word."""
    work = tempfile.mkdtemp(prefix="new_picture_")
    try: st = scenes(); _own(present, st, _pages(st, work), work)
    except Exception as e: log(f"the test scenes of {present} were not made ({scrub(e)[:120]})", "WARN")
    finally: shutil.rmtree(work, ignore_errors=True)

def prove(new, present, gone, usd):
    """(pass | fail | void, why, the page of its scenes): the two scenes by `new` against the look, the sheets and the same scenes by `present`."""
    from whatifs import storypics as SP
    work = tempfile.mkdtemp(prefix="new_picture_")
    try:
        _put(usd=dict(_cell().get("usd") or {}, **{new: usd})); st = scenes(); pages = _pages(st, work); was = _kept(work) if gone else _own(present, st, pages, work); got = _drawn(new, st, pages, work)
        if bad := [f"{a}: {b}" for _p, said in got.values() for a, b in SP.hard(said)]: return "fail", f"a fault in its picture after {TRIES} tries ({bad[0][:100]})", ""
        page = _side([p for p, _s in got.values()], os.path.join(work, "new.jpg")); look, people, why = _same(pages, was, page, work)
        if not look or not people: return "fail", ("it is not our look" if not look else "our people look like others") + f" ({why})", ""
        return "pass", "two scenes without a grave fault, our look and our people", _keep(page, new)
    except Exception as e: return "void", scrub(str(e) if isinstance(e, _Void) else f"{type(e).__name__}: {e}")[:160], ""
    finally: shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ one try, and what follows from it
def _tell(text, default, key):
    from whatifs import notify as NT
    if any(r.get("dedupe_key") == key for r in store().rows("Owner_Actions")): return
    NT.send("model_switch", text, default=default, dedupe_key=key)

def _go(now, present, gone):
    """One try of one model beside the present one. "pass" | "fail" | "void" | "" (none is there to try, or the list was not read)."""
    from whatifs import drift as DR, governor as G
    ids = on_list(present); tried = dict(_cell().get("tried") or {}); soon = gone or bool(_ending(now))
    if ids is None: return ""
    ids = ids if soon else [m for m in ids[:1] if DR.img_key(m) > DR.img_key(present)]
    if not ids:
        if gone: _wait(present, "", "")
        elif not _cell().get("page") and G.extras_allowed(MOST_INR / 2)[0]: _scenes_ahead(present)
        _put(month=f"{now:%Y-%m}", tried_at=iso(now)); return ""
    new = min(ids, key=lambda m: int((tried.get(m) or {}).get("n") or 0))      # the newest; on the next try the one after it, when the newest missed
    if not gone:      # while the present one draws, a try is an extra of the month; without it no bought picture is made at all, and each buy still asks the month's own door
        ok, why = G.extras_allowed(MOST_INR)
        if not ok: log(f"the newer picture model {new} is not tried yet: {why}", "INFO"); return ""
    usd = listed(new); most = SK.LISTED_USD * rate(present) * S("TEXT_MAX_PRICE_RATIO", float); last = gone or soon and (_ending(now) - now.date()).days <= LAST_D
    if not usd: st, why, page = "fail", "its price does not stand on Google's own page", ""
    elif not last and usd > most + 1e-9: st, why, page = "fail", f"it costs USD {usd:g} a picture, the one in use USD {SK.LISTED_USD * rate(present):g}", ""
    else: st, why, page = prove(new, present, gone, usd)
    log(f"picture model {new} beside {present}: {st} ({why})", "INFO" if st == "pass" else "WARN"); DR.log_change("picture", present, new, "switch" if st == "pass" else "candidate", f"{st}: {why}")
    if st == "void":
        n = int(_cell().get("voids") or 0) + 1; _put(voids=n % 3, tried_at=iso(now), **({"month": f"{now:%Y-%m}"} if n >= 3 else {})); return st      # no answer is no miss: three days in a row, then next month
    if st == "fail":
        tried[new] = {"n": int((tried.get(new) or {}).get("n") or 0) + 1, "at": iso(now), "why": why[:120]}; _put(tried=tried, month=f"{now:%Y-%m}", tried_at=iso(now), voids=0)
        if gone: _wait(present, new, why)
        return st
    old, end = SK.LISTED_USD * rate(present), _ending(now); _put(id=new, usd={new: usd}, page=page, month=f"{now:%Y-%m}", tried_at=iso(now), gone="", ends="", tried={}, voids=0)
    _tell((f"Google ended {present}, which drew our pictures." if gone else f"Google ends {present}, which draws our pictures, on {end:%d %b %Y}." if end else f"A newer picture model is there: {new}.") + f" {new if gone or end else 'It'} drew our two test scenes without a fault, in our look and with our people, so it draws "
          + ("our pictures now" if gone else "our films from the next one on") + f", at USD {usd:.3g} a picture (before: USD {old:.3g}). Nothing for you to do.", "the new one draws", f"maker|{new}")
    return st

def _wait(present, new, why):
    _tell(f"Google ended {present}, which drew our pictures, and " + (f"{new} did not pass our two test scenes ({why})" if new else "no other model is on its list") + ". No film is made poorer for it: a film that needs a bought picture waits, and each day the next model on Google's list is tried. "
          "Nothing for you to do.", "the films wait for a maker that passes", f"maker|wait|{present}")

def _ending(now):
    end = _date(str(_cell().get("ends") or ""))
    return end if end and (end - now.date()).days <= SOON_D else None

def daily(now=None, fetch=None):
    """The daily job (turns.daily): is a try due today? Returns "picture" when another model took over."""
    from whatifs import drift as DR
    if FAKE or not DR.on(): return ""
    now = now or now_utc(); c, present = _cell(), maker(); since = lambda k: (now - (parse_iso(c.get(k)) or now - dt.timedelta(days=999))).total_seconds() / 3600
    if since("read") >= 24 * WEEK_D:      # Google's own page of ends, once a week, free
        try: end = _end_on((fetch or DR._fetch_page)(END_PAGE), present, now.date()); _put(read=iso(now), ends=end.isoformat() if end else "")
        except Exception as e: log(f"Google's page of ending models was not read ({type(e).__name__}): the day is not known", "WARN"); _put(read=iso(now))
    gone = c.get("gone") == present; due = since("tried_at") >= AGAIN_H if gone else since("tried_at") >= 24 * WEEK_D if _ending(now) else c.get("month") != f"{now:%Y-%m}" and since("tried_at") >= AGAIN_H
    with _LOCK: return "picture" if due and _go(now, present, gone) == "pass" else ""

def successor(mid):
    """`mid` answered 'not found' to a film (sellers.buy; nothing was billed): the model that draws in its place, or "" = none has passed. The first to ask makes the try, the others wait for its answer."""
    with _LOCK:
        now = now_utc(); present = maker()
        if present != mid: return present
        c = _cell(); at = parse_iso(c.get("tried_at"))
        if c.get("gone") != mid: _put(gone=mid)
        elif at and (now - at).total_seconds() < AGAIN_H * 3600: return ""
        return maker() if _go(now, mid, True) == "pass" else ""

def alive(mid):
    """`mid` drew a picture: a 'not found' it once gave was no end."""
    if _cell().get("gone") == mid: _put(gone="")

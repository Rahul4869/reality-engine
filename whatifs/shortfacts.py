"""The science of a Short looked up at a source before its voice is bought: one searched check of its whole last text, what it found kept on the Short's row. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, re
from whatifs.core import S, log, scrub

# LESSONS 2 (22 Dec 2026, NO_HANDS row 3). The question is the long videos' own (room.facts_asked: prompts.FACTCHECK, role research, searched). What differs: it is
# asked of a Short, the facts a launch row brings count as sources, and a look that found no source is NO look - it never counts as right.
WAITS = 2                                # a look that could not be had: the Short waits for the next tick at most so many times, then the next topic
LOOKS = 2                                # the looks one Short is counted with: its last text, and once more after its one rewrite
LOOK_TOK = (2500, 5000)                  # one look: the question, the script and its facts in; the answer WITH the model's thinking out. ESTIMATED, none is measured yet
SECOND = "facts_second"                  # who is asked at the next tick after a look without a source: the OTHER maker's search (models.ROUTES) - a provider that gives its sources back no more never stops every Short
SECOND_TOK, SECOND_SEARCHES = (25000, 5000), 4      # that look: what its searches bring in, its answer out, the searches a call may make (models: max_uses). ESTIMATED
GIVEN = "the launch list's own checked facts"
CELL_MAX, CLAIMS_MAX = 6000, 14
_BOOK = {}                               # {Short id: what its looks found so far} (this job's; the row's `facts` column carries it to the next)

ASK = ("Check the facts now. Search the web for each claim before you answer: an answer given without a search does not count. Answer in two parts: FIRST, in plain sentences without "
       "any bracket, what you found for each claim and at which site; THEN the JSON, not in a code block. This is a Short: \"weak\" is ONLY a claim that "
       "neither the sources you found nor the facts given above support; a simplification that points the right way is no issue. Name the site in each \"correction\". Also return "
       "\"claims\": [{\"claim\":\"\",\"source\":\"the site that supports it, or 'given' for a fact given above\"}] for every claim you found right.")
CHECKED = "CHECKED BEFOREHAND AT A SOURCE - these count as sources: a line that says what stands here, and nothing stronger, is right: "

def on(): return S("SHORT_FACTS_ON", bool)

def look_inr():
    """Rs of one look, from the price cells of the model that is asked first (its thinking counted as output)."""
    return round((LOOK_TOK[0] * S("PRICE_GEM_PRO_IN", float) + LOOK_TOK[1] * S("PRICE_GEM_PRO_OUT", float)) / 1e6 * (S("USD_INR", float) or 117.0), 4)

def second_inr():
    """Rs of one look by the other maker's search (SECOND), from its price cells and the price of a search."""
    return round(((SECOND_TOK[0] * S("PRICE_SONNET_IN", float) + SECOND_TOK[1] * S("PRICE_SONNET_OUT", float)) / 1e6 + SECOND_SEARCHES * S("ANTH_SEARCH_USD", float)) * (S("USD_INR", float) or 117.0), 4)

def road_inr(): return look_inr() if on() else 0.0      # a script rewritten after its voice is looked up again: part of what that road costs

def _text(sc):
    from whatifs import formats as FMT
    return "\n".join(str(l) for l in FMT.short_lines(sc))

def _sha(sc): return hashlib.sha1(_text(sc).encode("utf-8")).hexdigest()[:12]

def start(ep, row=None):
    """A Short's book, opened as its run starts: empty, or as the row of a Short kept from an earlier job left it."""
    try: d = json.loads((row or {}).get("facts") or "{}")
    except (TypeError, ValueError): d = {}
    _BOOK[ep] = dict({"ok": [], "looks": 0, "waits": 0, "fixed": 0, "claims": []}, **(d if isinstance(d, dict) else {})); return _BOOK[ep]

def book(ep):
    """What this Short's looks found: {"ok": [texts that passed], "looks", "waits", "fixed" (its one rewrite is spent), "claims"}."""
    return _BOOK[ep] if ep in _BOOK else start(ep)

def cell(ep):
    """The row's `facts` column."""
    b = dict(book(ep)); b["claims"] = list(b["claims"])[-CLAIMS_MAX:]
    while len(json.dumps(b)) > CELL_MAX and b["claims"]: b["claims"] = b["claims"][1:]
    return json.dumps(b)

def seen(ep, sc): return _sha(sc) in book(ep)["ok"]

def _link(name, text, call):
    """The address behind a claim: a page THE SEARCH returned whose site the checker named, else the page the search itself tied to these words, else ''
    - never an address a model typed."""
    n = str(name or "").lower(); res = call.get("results") or []
    if n.strip() == "given": return GIVEN
    for r in res:
        for site in (str(r.get("title") or ""), re.sub(r"^https?://", "", str(r.get("url") or "")).split("/")[0]):
            site = site.lower().removeprefix("www.").strip()
            if "." in site and " " not in site and site in n + " " + str(text).lower(): return str(r.get("url") or "")[:400]
    words = set(re.findall(r"[a-z0-9]{5,}", str(text).lower()))
    for c in call.get("citations") or []:
        if len(words & set(re.findall(r"[a-z0-9]{5,}", str(c.get("cited_text") or "").lower()))) >= 3: return str(c.get("url") or "")[:400]
    return ""

def look(sc, topic, ep, role="research"):
    """One searched look at the whole script by `role`'s search. -> {"ok": True | False | None, "why", "bad": [the wrong and unfounded claims]}: None = nobody could look (no
    answer, no source found by the search, or a cheap model answered). What it found goes into the book. Never raises."""
    from whatifs import models as M, room as RM, spinoff as SPN
    b = book(ep); t = topic if isinstance(topic, dict) else {}; blind = ""
    try:
        given = str(t.get("facts") or "").strip()
        rep = RM.facts_asked(str(t.get("premise") or sc.get("title") or ""), CHECKED + given if given else "none", f"{sc.get('title') or ''}\n{_text(sc)}", ep, tell=ASK, fake_key="short_facts", role=role)
        call = M.last_call(); blind = SPN._counted()
        if not isinstance(rep, dict) or not isinstance(rep.get("issues"), list): blind = "no list of issues came back"
        elif not call.get("results"): blind = "the search found no source"
    except Exception as e: blind = scrub(e)[:120] or "no answer"
    b["looks"] += 1
    if blind: log(f"Short {ep}: its science could not be looked up at a source ({blind}) - that is no yes", "WARN", ep); return {"ok": None, "why": blind, "bad": []}
    b["who"] = role
    def one(x, is_, fact, name): return {"claim": str(x.get("claim") or "")[:200], "is": is_, "fact": str(fact or "")[:260], "link": _link(name, f"{x.get('claim')} {fact}", call)}
    bad = [one(x, "wrong" if str(x.get("severity") or "").lower() == "wrong" else "unfounded", x.get("correction"), x.get("source") or x.get("correction")) for x in rep["issues"] if isinstance(x, dict) and str(x.get("claim") or "").strip()]
    good = [one(x, "right", "", x.get("source")) for x in (rep.get("claims") if isinstance(rep.get("claims"), list) else []) if isinstance(x, dict) and str(x.get("claim") or "").strip()]
    b["claims"] = [c for c in b["claims"] if c.get("is") != "right"] + good + bad
    wrong = [x for x in bad if x["is"] == "wrong"]
    log(f"Short {ep}: its science was looked up at a source: {len(good)} claim(s) right, {len(bad) - len(wrong)} unfounded, {len(wrong)} wrong", episode=ep)
    return {"ok": not wrong, "why": "; ".join(f"{x['claim']} -> {x['fact']}" for x in wrong)[:380], "bad": bad}

def passed(ep, sc): b = book(ep); b["ok"] = list(dict.fromkeys(b["ok"] + [_sha(sc)]))[-6:]

def again(sc, topic, ep):
    """A script rewritten AFTER its voice (shorts2._road_again), before it is voiced again: looked up like the first one. Raises when a source refuses it or
    nobody could look - the road that asked for it goes on with what it had; nothing is paid for a text that was looked up already."""
    if not on() or seen(ep, sc): return
    r = look(sc, topic, ep, book(ep).get("who") or "research")
    if r["ok"] is not True: raise RuntimeError("its rewrite " + (f"says what a source refuses: {r['why']}" if r["ok"] is False else f"could not be looked up at a source ({r['why']})"))
    passed(ep, sc)

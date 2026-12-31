"""One free word check of a form D Short before its voice: words that hurt us, and a title we studied. See docs/CURRENT/SYSTEM.md."""
import re

from whatifs.core import S, log, scrub
from whatifs import formats as FMT

# Row 7 of the open rows (23 Dec 2026). Every rule RECOGNISES what is wrong (an order to the viewer, a cure, a hurt child); a story sentence ("you jump off the roof") is
# none of them. The four kinds of RULES are unsafe: a hit that stays after the one rewrite is a hard rule (shorthook.hard_text). A title we studied is only written again.
_DRUG = r"(?:pills?|medicines?|medication|aspirins?|ibuprofen|paracetamol|antibiotics?|insulin|vaccines?|vitamins?|supplements?|painkillers?|antidepressants?)"
_ILL = r"(?:cancer|diabetes|depression|anxiety|covid|flu|infections?|diseases?|asthma|epilepsy|autism|headaches?|heart attacks?|strokes?)"
_CHILD = r"(?:child|children|kids?|bab(?:y|ies)|toddlers?|infants?|newborns?|little (?:girl|boy)s?|schoolchildren|schoolboys?|schoolgirls?)"
_HURT = r"(?:die[sd]?|dying|dead|kill(?:s|ed|ing)?|burn(?:s|ed|ing)?|drown(?:s|ed|ing)?|crush(?:es|ed|ing)?|bleed(?:s|ing)?|bled|hurt(?:s|ing)?|starv(?:e|es|ed|ing)|suffocat\w+|freez(?:e|es|ing) to death|melt(?:s|ed|ing)?|explod\w+|shot|stabbed|scream(?:s|ed|ing)? in pain)"
_ORDER = r"(?:^|[.!?:;]\s+|\b(?:now|so|then|just|please)\s+)"      # the start of a sentence, or a word before an order: the viewer is told to do it
RULES = (
    ("medical advice", re.compile(rf"{_ORDER}(?:take|swallow|inject|stop taking|skip|use)\b[^.!?]{{0,30}}\b{_DRUG}\b|\b(?:stop|start) taking (?:your |any )?{_DRUG}\b|\b(?:cures?|cured|treats?|heals?|prevents?|reverses?)\b(?: \w+){{0,3}} {_ILL}\b"
                                  r"|\b(?:do not|don'?t|never|no) need (?:for )?a doctor\b|\binstead of (?:a|your|the) doctor\b|\bdoctors (?:won'?t|will not|don'?t want to|do not want to) tell you\b", re.I)),
    ("a danger to copy", re.compile(rf"\btry (?:this|it) (?:at home|yourself|tonight|now|today)\b|\bdo this at home\b|\b(?:i )?dare you\b|\bchallenge you to\b|{_ORDER}(?:mix|combine) bleach\b|{_ORDER}hold your breath (?:until|for|as long|while|with)\b"
                                    rf"|{_ORDER}(?:stare|look) (?:straight |directly )?(?:at|into) the sun\b|{_ORDER}(?:put|stick|push) (?:a|your|the) (?:fork|finger|knife|key|hand)s? in(?:to|side)? (?:a|the|your) (?:power |wall )?(?:socket|outlet|microwave|toaster|fan)\b"
                                    rf"|{_ORDER}(?:jump|climb|lean|hang) (?:off|from|out of|over|onto) (?:a|the|your) (?:roof|bridge|balcony|building|window|cliff|train)\b|{_ORDER}(?:drink|swallow|eat) (?:\w+ ){{0,2}}(?:bleach|detergent|petrol|gasoline|mercury|batter(?:y|ies)|poison|acid)\b"
                                    r"|\bhow to (?:make|build|mix) (?:a |an |your own )?(?:bomb|explosives?|poison|gun|weapon|napalm|petrol bomb|flamethrower)\b", re.I)),
    ("harm to children", re.compile(rf"\b{_CHILD}\b(?: \w+){{0,4}} {_HURT}\b|\b{_HURT}\b(?: \w+){{0,4}} {_CHILD}\b", re.I)),
)
SAME = 0.75               # a title's own words shared with a studied one (of all the words either has): "nearly the same"
STUDIED = ("Small_Watch", "Demand_Signals", "Outlier_Lab", "Technique_Library")      # the tabs that hold other channels' titles (kept at most 30 days: smallwatch.purge)
_FRAME = {"what", "if", "the", "a", "an", "you", "your", "in", "into", "on", "of", "to", "and", "was", "were", "is", "for", "shorts", "short", "would", "happen", "happens", "could", "did", "it", "its", "s"}


def on(fmt="D"): return S("SHORT_WORD_CHECK_ON", bool) and bool(FMT.pace(fmt))


def parts(sc):
    """[(where, text)]: the title, the first line, the description YouTube would carry (built by release.texts from the same words) and the whole spoken text."""
    from whatifs.org import audience as AUD
    from whatifs import release as REL
    lines = FMT.short_lines(sc); title = " ".join(str((sc or {}).get("title") or "").split())
    try: desc = REL.texts({"title": title, "script": "\n".join(lines), "hook": lines[0] if lines else "", "premise": ""})["youtube"]["description"]
    except Exception as e: log(f"the word check could not build the description: {scrub(e)[:100]}", "WARN"); desc = ""
    return [("the title", title), ("the first line", AUD.spoken(lines[0]) if lines else ""), ("the spoken text", AUD.spoken("\n".join(lines))), ("the description", desc)]


def studied(title):
    """'' or the studied niche title this one is nearly the same as."""
    from whatifs.core import safe_rows
    own = lambda t: {w for w in re.findall(r"[a-z0-9']+", re.sub(r"#\w+", "", str(t or "").lower())) if w not in _FRAME}
    mine = own(title)
    if len(mine) < 2: return ""
    for tab in STUDIED:
        for r in safe_rows(tab):
            t = own(r.get("title"))
            if len(mine & t) >= 2 and len(mine & t) / len(mine | t) >= SAME: return " ".join(str(r.get("title")).split())[:90]
    return ""


def hard(sc):
    """[(kind, where and what)] of the four unsafe kinds, each kind once ([] = clean)."""
    from whatifs.packaging import ad_risk
    out = []; ps = parts(sc)
    for kind, rx in RULES:
        hit = next(((w, m.group(0).strip(" .!?:;")) for w, t in ps for m in [rx.search(t)] if m), None)
        if hit: out.append((kind, f"{hit[0]} says '{hit[1][:80]}'"))
    hit = next(((w, [x for x in ad_risk(t) if x != "blood" or w in ("the title", "the first line")]) for w, t in ps if [x for x in ad_risk(t) if x != "blood" or w in ("the title", "the first line")]), None)      # the plain word inside the story is no gore; on the title it pulls the advertisers' limit
    if hit: out.append(("advertiser-unsafe words", f"{hit[0]} says '{', '.join(hit[1][:4])}'"))
    return out


def hits(sc):
    """hard(), and a title nearly the same as a studied one (never asked of a launch slate's fixed title)."""
    s = "" if FMT.slate_mark(sc) else studied((sc or {}).get("title"))
    return hard(sc) + ([("a title we studied", f"the title is nearly the same as '{s}'")] if s else [])


def issue(sc, fmt):
    """The one instruction for the writer's one rewrite ("" = clean)."""
    h = hits(sc) if on(fmt) else []
    return ("WORDS THAT HURT US: " + "; ".join(f"{k} - {w}" for k, w in h) + ". Tell the same moment without them: nobody is told to do something dangerous, no cure is promised, no child is hurt, "
            "nothing is gory; the title is our own") if h else ""

"""The words next to a story Short (X_SEO, 23 Dec 2026), every Short's caption file, the weekly typed search words and, off by default, the channel's own words. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, hashlib, json, os, re
import requests

from whatifs import core
from whatifs.core import FAKE, S, channel_name, iso, log, now_utc, parse_iso, scrub, set_setting, store

STOCK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "seo", "typed.json")
CATEGORY = "24"                 # Entertainment: a story is not Science & Technology (cell YT_CATEGORY stays the science Shorts')
NO_TOPIC = ("everything", "anything", "something", "nothing", "everyone", "someone", "anyone", "could", "would", "without",
            "nobody", "another", "except", "while", "until", "woke", "wake", "waking", "turn", "turned", "got", "get", "gets", "showed", "shows", "saw", "sees", "see", "allowed", "tell", "told", "read", "held", "made", "make", "went", "had", "has", "have", "only", "think", "thinks", "thoughts", "feet tall")      # and the helper verbs of a title: "woke" is a word of politics (24 Dec 2026)
PLAYLISTS = (                   # first fit wins, the last takes the rest: (name, the title words that put a story there, its two sentences)
    ("What if your girlfriend ...", r"\bgirlfriend\b", "What if stories about you and your girlfriend. One impossible thing happens, and you live it with her."),
    ("What if your crush ...", r"\bcrush\b", "What if stories about the one you cannot stop thinking about. One impossible thing happens between you."),
    ("What if you could bend time", r"\b(stop|freeze|rewind|pause)\w*\b.*\btime\b|\btime\b.*\b(stopped|froze)\b|\bback in time\b|\b(yesterday|tomorrow|future)\b", "What if stories where time does not behave. You get one moment the way nobody else can."),
    ("What if you could read minds", r"\b(minds?|thoughts?)\b", "What if stories where nothing stays hidden in a head. You hear what was never said."),
    ("What if you could ...", r"", "What if stories: one impossible thing happens to you. You find out what you would do with it."),
)
LONG_LIST = ("What if it happened to you: the full stories", "The long what-if stories: one impossible thing at a time. Watch one and the next one follows.")      # 26 Dec 2026: the one list of the long films, filled when one is public (hdgate.film_cards)
# The owner's own channel texts (31 Dec 2026), word for word: he also pastes the description by hand, so another text here would overwrite his page.
OLD_DESCRIPTION = "Real physics & brutal biology"                  # how the oldest channel description begins: written over whatever follows it
OLD_DESCRIPTIONS = ("""What if it happened to YOU? Powers, wishes, second chances, love: one impossible day, and you're inside it.

What if you could read minds for one day?
What if your dog could finally talk to you?
What if you could go back and change one moment?
What if your girlfriend could feel everything you feel?

Animated "what if" stories that start with a question you've secretly asked yourself, then go further than you expected.

If one of them makes you smile, subscribe and tell me in the comments: what's YOUR what if?""",)      # the descriptions written before: written over only while the page holds one of them word for word
CHANNEL_DESCRIPTION = """You'd never dare.
We show you what happens if you do.

Subscribe if you would."""
KEYWORD_PHRASES = ("what if", "what if you", "what if animation", "what if stories", "what if stories animated", "what if you had powers", "what if you were a god", "what if you could stop time",
                   "what if love story", "superpower animation", "hypothetical scenarios")
KEYWORDS_MAX = 500


def channel_keywords():
    """The channel's search keywords: the channel's name from the cell CHANNEL_NAME and the same in one lower-case word, then KEYWORD_PHRASES. Words of several parts stand in double quotes; at most 500 letters."""
    name = " ".join(channel_name().replace('"', " ").split())
    out = ""
    for w in dict.fromkeys(x for x in (name, "".join(c for c in name.lower() if c.isalnum()), *KEYWORD_PHRASES) if x):
        one = f'"{w}"' if " " in w else w
        if len(out) + len(one) + 1 <= KEYWORDS_MAX: out = f"{out} {one}".strip()
    return out


TERMS_DAYS, EVERY_D = 28, 7
TERMS_MAX, TAGS_MAX = 5, 500
TAGS_OWN, TAGS_MOST = 5, 8      # a film's tags: five of its own, and up to three more that viewers really typed (2 Jan 2027: fifteen near-alike ones under every film look machine-made)

def is_story(row):
    """THE ONE PLACE that says whether a Short is a story: the story road (branch desk/storyroad-23dec) writes "story:<id>" in its row's column "slate"."""
    return str((row or {}).get("slate") or "").startswith("story:")

def _plain(t): return " ".join(re.sub(r"[^a-z0-9' ]", " ", str(t or "").lower()).split())

def stock():
    with open(STOCK, encoding="utf-8") as f: return json.load(f)["rows"]

def twin(row):
    """(the typed words, one true sentence that holds them) for this story's title - the first row of the stock that fits; ('', '') when none does.
    The sentence is picked by the film's id, so a film keeps its own."""
    title = _plain(row.get("title"))
    for r in stock():
        if re.search(r["match"], title):
            return r["twin"], r["frames"][hashlib.sha1(str(row.get("id")).encode("utf-8")).digest()[0] % len(r["frames"])]
    return "", ""

def _named(row):
    """The words that name what a Short is about: a scene's own title is a tease ("... Knows Your Secret"), its premise is its long film's title, which names the thing; else the title."""
    from whatifs import scenecut as SC
    return (SC.scene_of(row) and row.get("premise")) or row.get("title")

def story_words(row):
    """Up to 3 words that name the story: its own topic words as people type them ("stop time"), else those of its TITLE (its premise is a private moment, not the thing)."""
    from whatifs import release as REL, storyshort as ST
    try: own = ST.topic_of(row.get("id"))
    except Exception as e: log(f"the film's own topic words were not read: {scrub(e)[:100]}", "WARN"); own = []
    return [w for w in list(dict.fromkeys(_plain(x) for x in own)) or REL.topic_words({"title": _named(row)}, 9) if w and w not in NO_TOPIC][:3]

def _term_words(t): return set(re.findall(r"[a-z0-9]+", _plain(t)))

def _views(r):
    try: return int(float(r.get("views") or 0))
    except (ValueError, TypeError): return 0

def terms_for(row, title=None, hook=None, words=None, n=TERMS_MAX):
    """Up to n typed search terms from tab Search_Terms that fit this film, most views first.
    A term counts only when it shares a real word (4+ letters, not a stop word) with the film's title, hook or topic words,
    and every 4+ letter word of it stands in the film's own words or the channel's fixed words. Empty/missing tab or fault -> []."""
    try:
        from whatifs import release as REL
        rows = store().rows("Search_Terms") or []
        if not rows: return []
        row = row or {}
        if title is None: title = row.get("title") or ""
        if hook is None: hook = REL._hook(row)
        if words is None: words = story_words(row)
        stop = REL.TOPIC_STOP | set(NO_TOPIC)
        own = _term_words(" ".join([str(title or ""), str(hook or "")] + list(words or ())))
        real = {w for w in own if len(w) >= 4 and w not in stop}
        if not real: return []
        allowed = own | _term_words(channel_keywords()) | REL.TOPIC_STOP
        out, seen = [], set()
        for r in sorted((x for x in rows if isinstance(x, dict)), key=_views, reverse=True):
            t = _plain(r.get("term"))
            if not t or t in seen: continue
            ws = {w for w in _term_words(t) if len(w) >= 4}
            if not (ws & real) or not ws <= allowed: continue
            seen.add(t); out.append(t)
            if len(out) >= max(0, n): break
        return out
    except Exception as e:
        log(f"the search terms were not read: {scrub(e)[:100]}", "WARN"); return []

def film_line(row):
    """K65: the one line of a scene Short's Facebook text that leads to its long film, never a YouTube link: 'Full film: <permalink>' when the film stands on our page (its release record), else 'The full film is on YouTube: <title>'; None for a Short without a long film. Links to Facebook are not counted by Meta (help page 1929252614431792: 8 outside links a month)."""
    from whatifs import release as REL, scenecut as SC
    lid = SC.scene_of(row)
    if not lid or not SC.long_of(row): return None
    for r in REL.records(lid):
        if r.get("kind") == "film" and r.get("platform") == "facebook" and r.get("state") == REL.DONE:
            link = str((REL._js(r.get("sent"), {}) or {}).get("permalink") or "").strip()
            if re.fullmatch(r"https://\S+", link): return f"Full film: {link}"
    t = next((" ".join(str(x.get("title") or "").split()) for x in store().rows("Specials") if str(x.get("id")) == lid), "")
    return f"The full film is on YouTube: {t}" if t else None

def texts(row, title, hook, two):
    """release.texts for a story: no science word, no line about a law of nature, category 24, the typed twin once. Nothing stands under every upload alike: whose stories these are stands once, on the channel's own page (2 Jan 2027)."""
    from whatifs import release as REL
    words = story_words(row); typed, said = twin(row)
    def marks(n):
        """At most three: up to two words of THIS story first, then the fixed ones of the cell (2 Jan 2027: the fixed one led under every film). His empty cell stays empty."""
        fixed = [t for t in REL.hashtags(n) if t.lower() != "#science"]
        own = ["#" + h for w in words if (h := re.sub(r"[^a-z0-9]", "", w))][:2] if REL.hashtags(n) else []      # a hashtag has no space: #stoptime
        return list({t.lower(): t for t in [*own, *fixed][::-1]}.values())[::-1][:min(3, n)]
    if typed and typed in _plain(" ".join((title, hook, two))): said = ""      # it stands there already: never twice
    said = said or None; yt = " ".join(marks(REL.LIMITS["youtube"]))
    tags = ([typed] if typed else []) + words + REL.search_phrases({"title": title, "subject": (words or [""])[0]}) + ["what if"] + [t.lstrip("#") for t in marks(8)]      # this film's own first; what every film has only where it has too few
    from whatifs import scenecut as SC
    vid = SC.long_of(row); named = (long_named(vid) or None) if vid else None      # a scene of a long film leads to it, never to another; on YouTube by its name: an address in a Short's description is dead there
    fb_full = film_line(row)      # K65: Facebook never carries a YouTube link
    ig_line = None
    try: ig_line = SC.ig_search_line(row) or None      # 28 Dec 2026: Instagram has no link in a caption, so one scene in two names the long film to search for, only while search really finds it
    except Exception as e: log(f"the Instagram search line was not read ({scrub(e)[:100]}): no line", "WARN"); ig_line = None
    desc = "\n".join(x for x in (hook, said, two or None, named, "", yt) if x is not None).strip()
    yt_tags = list(dict.fromkeys(t for t in tags if len(t) <= REL.TAG_MAX))[:TAGS_OWN]
    terms = terms_for(row, title, hook, words)
    if terms:      # in the tags alone: a list of them in the description is spam by YouTube's own page; the twin above is its one sentence
        seen = {t.lower() for t in yt_tags}
        cost = sum(len(t) + (2 if " " in t else 0) for t in yt_tags) + max(0, len(yt_tags) - 1)
        for t in terms:
            add = len(t) + (2 if " " in t else 0) + (1 if yt_tags else 0)
            if len(t) <= REL.TAG_MAX and t.lower() not in seen and cost + add <= TAGS_MAX and len(yt_tags) < TAGS_MOST:
                yt_tags.append(t); seen.add(t.lower()); cost += add
    again = None if _plain(title) == _plain(hook) else title      # with no hook of its own the hook IS the title: said once
    return {"youtube": {"title": core.whole_words(title, 100), "description": desc, "tags": yt_tags, "category": CATEGORY},
            "instagram": {"caption": under(row, "\n".join(x for x in (hook, said, ig_line, "", again, " ".join(marks(REL.LIMITS["instagram"]))) if x is not None).strip())},
            "facebook": {"description": under(row, "\n".join(x for x in (title, hook if again else None, fb_full, " ".join(marks(REL.LIMITS["facebook"]))) if x is not None).strip())}}

def line_verdict(rows, now=None):
    """The Instagram search line's verdict (scenecut.line_verdict): True = it stops."""
    from whatifs import scenecut as SC
    return SC.line_verdict(rows, now)

def _story_no(row):
    """(its long film's id, the how-manieth little story of that film this Short is, from 1), ("", 0) = no scene of a long film. Counted by the order of their rows, as scenecut.post_wait counts them."""
    from whatifs import scenecut as SC
    lid = SC.scene_of(row)
    if not lid: return "", 0
    ids = [str(r.get("id")) for r in sorted((r for r in store().rows("Specials") if SC.scene_of(r) == lid), key=lambda r: (str(r.get("ts") or ""), str(r.get("id") or "")))]
    return lid, ids.index(str(row.get("id"))) + 1 if str(row.get("id")) in ids else len(ids) + 1

def _paper_words(lid):
    """The long film's short record (tab Stories, comicfilm.short_rec): its "mirror", its "reply" and its "dare"."""
    from whatifs import comicidea as CI
    return next((d for r, d in CI.newest(CI.REC) if str(r.get("id")) == lid and isinstance(d, dict)), {})

def _clean(lines):
    """The lines, or none of them when one says what may not stand beside a Short."""
    from whatifs import community as COM, release as REL, wordcheck as WC
    t = "\n".join(lines); return [] if not t or COM.BAD.search(t) or REL.text_issues("instagram", t) or WC.hard({"beats": [{"line": x} for x in lines]}) else lines

def travels(row):
    """1 Jan 2027, WORDS THAT TRAVEL: the lines that open the caption of a long film's little story: the first has the person everybody knows, the second the deal (two little stories a film are made: the side to take is one of them), the third the message its line answers. [] = no such story, or its paper has no such words."""
    from whatifs import filmlaws as FL
    try:
        lid, n = _story_no(row)
        if not 1 <= n <= 3: return []
        d = _paper_words(lid); r, deal = d.get("reply") or {}, FL.deal_of(d.get("dare"))
        if n == 1: return _clean([d["mirror"]] if d.get("mirror") else [])
        if n == 3: return _clean([f"When they write \"{r['to'].replace(chr(34), chr(39)).rstrip('. ')}\":", '"' + r["line"].replace('"', "'") + '"'] if r.get("to") and r.get("line") else [])
        return _clean([FL._sentence(deal["claim"]), FL.deal_question(deal)] if deal.get("a") or FL.two_sided(deal) else [])
    except Exception as e: log(f"the words of the long film for its little story were not read: {scrub(e)[:100]}", "WARN", str(row.get("id") or "")); return []

def with_poll(row, tx):
    """The texts of a Short; those of a long film's second little story with a poll on Instagram (cell IG_POLL_ON). Instagram takes the WHOLE caption as the poll's question, so it is the question and at most one plain line: where to find the film
    when that line is due, else what the deal claims. Its two answers go along as "poll"."""
    from whatifs import filmlaws as FL, release as REL
    if not S("IG_POLL_ON", bool): return tx
    lines = travels(row)
    if len(lines) != 2 or _story_no(row)[1] != 2: return tx
    deal = FL.deal_of(_paper_words(_story_no(row)[0]).get("dare"))
    if not deal.get("a"): return tx
    found = REL.IG_LINE.search(tx["instagram"]["caption"])
    return dict(tx, instagram={"caption": "\n".join((lines[1], found.group(0) if found else lines[0])), "poll": [deal[k][:1].upper() + deal[k][1:] for k in ("a", "b")]})

def under(row, text):
    """A caption that opens with the words of its long film (travels), and with the film's own question as its last line of words, before the hashtags; as it was when the film has none or says it already."""
    from whatifs import storyshort as ST
    if first := travels(row): text = "\n".join(first) + "\n\n" + text
    try: q = ST.question_of(row.get("id"))
    except Exception as e: log(f"the film's own question was not read: {scrub(e)[:100]}", "WARN"); return text
    if not q or _plain(q) in _plain(text): return text
    ls = text.split("\n"); k = len(ls) - (1 if ls[-1].startswith("#") else 0); return "\n".join(ls[:k] + [q] + ls[k:])

def playlist(row):
    """(name, its two sentences) of a story's family."""
    title = _plain(_named(row))
    return next((name, about) for name, rx, about in PLAYLISTS if re.search(rx, title))

LONG_STAGE, LONG_TRIES = "long_list", 3

def long_list(now=None):
    """Row 36: every public long film joins the ONE playlist of the long films once (publish.yt_playlist makes it by its name when it is not there). One film a call; a refused one is asked again a day later, LONG_TRIES times
    at most. Kept on tab Feature_Ledger. Returns the film added, "" = none."""
    from whatifs import shown as SHOWN, publish as PUB, drift as DR, longlearn as LL, handback as HB
    from whatifs.manage import paused
    now = now or now_utc(); films = [(r, t) for r, t in SHOWN.long_films(now) if LL._mine(r.get("format"))]      # a film joined of others in the list would play the same stories twice
    if not films or paused() or not DR.yt_allowed("playlist"): return ""
    kept = [x for x in store().rows("Feature_Ledger") if x.get("stage") == LONG_STAGE]; part2 = LL.second_parts()
    for r, _t in sorted(films, key=lambda x: x[1]):      # the oldest that is missing first: each goes to the head, so the newest film leads the list
        if HB.hands_off(_t, now): continue      # 2 Jan 2027: it joins after its first days
        fid = str(r.get("id")); mine = [x for x in kept if str(x.get("episode_id")) == fid]
        if any(x.get("status") == "added" for x in mine) or len(mine) >= LONG_TRIES or mine and (now - parse_iso(mine[-1]["ts"])).total_seconds() < 86400: continue
        first = next((str(a.get("yt_id")) for a, _t2 in films if part2.get(str(a.get("id"))) == fid), "")
        ok = PUB.yt_playlist(str(r["yt_id"]), *LONG_LIST, **({"behind": first} if first else {}))
        store().append("Feature_Ledger", [{"ts": iso(now), "episode_id": fid, "stage": LONG_STAGE, "feature": "playlist", "status": "added" if ok else "refused", "evidence": str(r["yt_id"]), "promise": ""}])
        if not ok and len(mine) + 1 >= LONG_TRIES:
            from whatifs import notify as NT
            NT.send("slot_skipped", f"The long film '{r.get('title') or fid}' could not be put into the list of our long films in {LONG_TRIES} tries. It can be added in YouTube Studio if wanted: https://studio.youtube.com/video/{r['yt_id']}/edit", episode=fid, dedupe_key=f"long_list|{fid}")
        return fid if ok else ""
    return ""

NEXT_PREFIX = "The next film:"              # 27 Dec 2026: the marked first link line of a description: code finds it by this prefix and replaces it, never a second one
NEXT_KEEP = 20                              # films whose last link-line change the state cell keeps (its old text with it)

def next_line(vid, part2=False, lst="", named=""):
    """The line that leads on. With `lst` (the id of our long films' list) the film plays inside the list, and the next one follows by itself. `named` = under a Short: YouTube makes no link of an address there, so the film is named instead."""
    if named: return f"{NEXT_PREFIX} {named} ({at_channel()})"
    return f"{NEXT_PREFIX}{' Part 2 of this story,' if part2 else ''} https://www.youtube.com/watch?v={vid}" + (f"&list={lst}" if lst else "")

def without_next_line(desc):
    """`desc` without its next-film line: what is translated, for link_next changes the English words only and a translated line would lead to an old film for good."""
    ls = str(desc or "").split("\n")
    while (i := next((i for i, l in enumerate(ls) if l.startswith(NEXT_PREFIX)), None)) is not None: ls[max(0, i - 1) if i and not ls[i - 1].strip() else i:i + 1] = []
    return "\n".join(ls)

def at_channel():
    """Where a viewer finds our films, in words: "on @handle" (cell CHANNEL_HANDLE), "on this channel" while the cell is empty or is no handle."""
    h = str(S("CHANNEL_HANDLE") or "").strip().lstrip("@"); return f"on @{h}" if re.fullmatch(r"[\w.\-]{3,30}", h) else "on this channel"

def named_line(title, words="Full film"):
    """The line in a Short's description or comment on YouTube that leads to a long film: an address is dead there (YouTube, since August 2023), a name can be found. "" without a title."""
    t = " ".join(str(title or "").split()); return f"{words} {at_channel()}: {t}" if t and "://" not in t else ""

def long_named(vid, words="Full film", now=None):
    """named_line for the public long film with this video id; "" where it is not public."""
    from whatifs import shown as SHOWN
    return named_line(next((r.get("title") for r, _t in SHOWN.long_films(now) if str(r.get("yt_id")) == str(vid)), ""), words) if vid else ""

def _listed(best):
    """The id of the long films' list where this film stands in it, else ""."""
    if best.get("kind") != "long" or not any(x.get("stage") == LONG_STAGE and str(x.get("episode_id")) == best["id"] and x.get("status") == "added" for x in store().rows("Feature_Ledger")): return ""
    from whatifs import publish as PUB
    return PUB.yt_list_id(LONG_LIST[0])

def with_next_line(desc, vid, part2=False, lst="", named=""):
    """`desc` with its next-film line set to `vid`: the marked line replaced where it stands, else put after the first sentences (cell DESC_STORY_FIRST_ON FALSE: put first). The rest of the text is untouched."""
    line = next_line(vid, part2, lst, named); text = str(desc or "")
    if not text.strip(): return line
    ls = text.split("\n")
    for i, l in enumerate(ls):
        if l.startswith(NEXT_PREFIX):
            if not (not lst and not named and l.startswith(line + "&list=")): ls[i] = line      # the list's id was not told this time: the line that has it stays
            return "\n".join(ls)
    if not S("DESC_STORY_FIRST_ON", bool): return "\n".join([line] + ls)
    i = 0
    while i < len(ls) and (not ls[i].strip() or ls[i].startswith("Best answer last time:")): i += 1      # a line that thanks a viewer is not the story
    while i < len(ls) and ls[i].strip(): i += 1
    return "\n".join(ls[:i] + ["", line] + ls[i:])

def _wish_words(f):
    from whatifs import storyshort as SS
    return SS.own(" ".join([str(f.get("title") or ""), str(f.get("premise") or "")]))

def best_next(target, pool):
    """The film from `pool` a viewer of `target` should watch next: the newest sharing its wish's telling words (the most shared, the newest on a tie), else the newest long film, else the newest film; None when the pool holds no other film. For a long film only long films count."""
    if target.get("kind") == "long": pool = [c for c in pool if c.get("kind") == "long"]      # 1 Jan 2027: a scene Short carries its film's own words and won: a long film leads to a long film
    mine = _wish_words(target); scored = [(len(mine & _wish_words(c)), c) for c in pool if str(c.get("yt") or "") != str(target.get("yt") or "")]
    same = [(n, c) for n, c in scored if n]
    if same: return max(same, key=lambda x: (x[0], x[1]["when"]))[1]
    longs = [c for _n, c in scored if c.get("kind") == "long"]
    if longs: return max(longs, key=lambda c: c["when"])
    return max((c for _n, c in scored), key=lambda c: c["when"]) if scored else None

def public_films(now=None):
    """[{id, yt, when, kind, title, premise}] of what is public, oldest first: shown.films' own list, its words joined from the film's row, and a Ladder Short shown.films does not list once more. A film joined of others is left out: no
    viewer is sent from a film to one that shows it again."""
    from whatifs import shown as SHOWN, longlearn as LL
    now = now or now_utc(); texts, joined = {}, set()
    for tab, kc in (("Specials", "id"), ("Ladder", "id"), ("Episodes", "episode_id")):
        try: rows = store().rows(tab)
        except Exception: rows = []
        for r in rows or []:
            k = str(r.get(kc) or "")
            if tab == "Specials" and not LL._mine(r.get("format")): joined.add(k)
            if k: texts[k] = (" ".join(str(r.get("title") or "").split()), " ".join(str(r.get("premise") or "").split()))
    out, seen = [], set()
    for fid, vid, when, kind in SHOWN.films(now):
        if str(fid) in joined: continue
        t, p = texts.get(str(fid), ("", "")); out.append({"id": str(fid), "yt": str(vid), "when": when, "kind": kind, "title": t, "premise": p}); seen.add(str(vid))
    try: from whatifs import lifetime as LIFE
    except Exception: LIFE = None
    for r in store().rows("Ladder") or []:
        vid, when = str(r.get("yt_id") or ""), parse_iso(r.get("posted"))
        if not vid or vid in seen or not when or when > now or (LIFE and LIFE.old(when)): continue
        out.append({"id": str(r.get("id") or ""), "yt": vid, "when": when, "kind": "short",
                    "title": " ".join(str(r.get("title") or "").split()), "premise": " ".join(str(r.get("premise") or "").split())}); seen.add(vid)
    return sorted(out, key=lambda f: f["when"])

def _next_state():
    try: v = json.loads(S("NEXT_FILM_STATE") or "{}")
    except (TypeError, ValueError): v = {}
    return v if isinstance(v, dict) else {}

def _keep_next_state(st):
    keep = dict(sorted(st.items(), key=lambda x: str((x[1] or {}).get("at") or ""))[-NEXT_KEEP:])
    set_setting("NEXT_FILM_STATE", json.dumps(keep, separators=(",", ":"), ensure_ascii=False)); return keep

def link_next(now=None):
    """27 Dec 2026: when a Short went public the descriptions of the last three public films before it, and when a long film went public those of the two long films before it, get their first link line set to the newest film that fits best for that film. One change a film in 24 hours; each send counted before it is sent as other updates are (cell YT_QUOTA_COSTS kind "update", the YouTube day of drift.yt_day); the text as it stood is kept on the film's record in NEXT_FILM_STATE, success or refusal. Never while paused. Returns how many descriptions changed."""
    if not S("NEXT_FILM_ON", bool): return 0
    from whatifs.manage import paused
    if paused(): return 0
    now = now or now_utc(); films = public_films(now)
    if not films: return 0
    from whatifs import handback as HB
    newest, before = films[-1], [f for f in films[:-1] if not HB.hands_off(f["when"], now)]      # 2 Jan 2027: a film's words are not touched in its first days, nor while YouTube has shown none of ours
    if not before: return 0
    targets = [f for f in before if f["kind"] == "long"][-2:] if newest["kind"] == "long" else before[-3:]
    from whatifs import longlearn as LL      # JOB K21: the film that broke out is where the viewers are: its sibling is linked from it first, however many films came between
    sib = next((f for f in reversed(films) if f["kind"] == "long"), None); hit = LL.answered(sib["id"]) if sib else ""
    targets = [f for f in before if hit and f["id"] == hit] + [f for f in targets if not hit or f["id"] != hit]
    from whatifs import publish as PUB, drift as DR
    st, n = _next_state(), 0
    by = {f["id"]: f for f in films}; part2 = {a: by[b] for a, b in LL.second_parts().items() if a in by and b in by and by[b]["when"] > by[a]["when"]}      # 1 Jan 2027: part 1 leads to its Part 2 for good: one change, and no later film takes the line
    free = {f["id"] for f in before}; targets = [by[a] for a, b in part2.items() if a in free and (st.get(by[a]["yt"]) or {}).get("to") != b["yt"] or not (st.get(by[a]["yt"]) or {}).get("ok", True)] + [f for f in targets if f["id"] not in part2]
    for t in PUB.owed_first(targets, lambda t: t["yt"]):
        best = part2.get(t["id"]) or (sib if hit and t["id"] == hit else best_next(t, [f for f in films if f["when"] > t["when"]]))
        if not best or PUB.resting(t["yt"], best["yt"]) or PUB.look_later(t["yt"]): continue
        got = PUB.yt_read(t["yt"])
        if not got: continue
        lst, named = _listed(best) if t["kind"] == "long" else "", best["title"] if t["kind"] == "short" else ""
        desc = str(got.get("description") or ""); want = with_next_line(desc, best["yt"], t["id"] in part2, lst, named)
        if want == desc:
            if t["id"] in part2: st[t["yt"]] = {**(st.get(t["yt"]) or {}), "at": iso(now), "to": best["yt"], "ok": True}; _keep_next_state(st)      # it stands: not read again
            else: PUB.rest(t["yt"], best["yt"])
            continue
        at = parse_iso((st.get(t["yt"]) or {}).get("at"))
        if at and (now - at).total_seconds() < 86400: continue                           # one change a film in 24 hours
        PUB.fresh(t["yt"]); got = PUB.yt_read(t["yt"])                                   # what is written back is what stands there now
        if not got: continue
        desc = str(got.get("description") or ""); want = with_next_line(desc, best["yt"], t["id"] in part2, lst, named)      # the same line as above: the list and the name are kept
        if want == desc: continue
        if not DR.yt_allowed("update", now): log("seo: YouTube's day is spent for the main bucket: the next-film lines wait", "WARN"); break
        DR.yt_spend("main", None, "update", now)                                         # counted before the request, as yt_finish counts its update
        ok = PUB.yt_set_description(t["yt"], want)
        st[t["yt"]] = {"at": iso(now), "to": best["yt"], "was": desc, **({"ok": bool(ok)} if t["id"] in part2 else {})}; _keep_next_state(st)
        if ok: n += 1
        else: log(f"seo: the next-film line of {t['id']} was not taken: tried again after a day", "WARN", t["id"])
    return n

def sound(row, name):
    """The Reel's sound: a story's is named after its question; his blank cell (Instagram's 'Original audio') stays blank."""
    return (" ".join(str(row.get("title") or "").split()) or name) if name and is_story(row) else name

def captions(row, path):
    """Our own caption file from the Short's record: its script's words, at the seconds its line map holds. None when the two do not fit."""
    text = " ".join(str(row.get("script") or "").split()); cuts = []; at = 0
    try:
        for m in json.loads(row.get("line_map") or "[]"):
            head = " ".join(str(m[5]).split()); i = text.find(head, at) if head else -1
            if i < 0: return None
            cuts.append((i, float(m[0]), float(m[1]))); at = i + len(head)
    except (ValueError, TypeError, IndexError): return None
    if not cuts or cuts[0][0] != 0: return None
    from whatifs import render as RN
    ends = [c[0] for c in cuts[1:]] + [len(text)]
    return RN.srt({"units": [{"text": text[i:j].strip(), "start": a, "end": b} for (i, a, b), j in zip(cuts, ends)]}, path)

def _ask_terms(now):
    """The words typed into YouTube's search that led to our films, the last TERMS_DAYS days; None = no answer (offline: none is asked)."""
    if core.FAKE: return None
    from whatifs.publish import gheaders
    p = {"ids": "channel==MINE", "startDate": (now - dt.timedelta(days=TERMS_DAYS)).strftime("%Y-%m-%d"), "endDate": now.strftime("%Y-%m-%d"),
         "dimensions": "insightTrafficSourceDetail", "filters": "insightTrafficSourceType==YT_SEARCH", "metrics": "views,engagedViews", "sort": "-views", "maxResults": 25}
    a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), params=p, timeout=30).json()
    if a.get("error"): log(f"search terms were not read: {scrub(a['error'])[:120]}", "WARN"); return None
    return a

def weekly(now=None):
    """Once in EVERY_D days, from the tick: tab Search_Terms is written anew (so no figure of YouTube's is kept past 30 days) and the channel's words
    are looked at. Never raises."""
    now = now or now_utc()
    try:
        last = parse_iso(S("SEO_WEEK_AT"))
        if last and (now - last).total_seconds() < EVERY_D * 86400: return
        a = _ask_terms(now)
        if a is None: return
        since = (now - dt.timedelta(days=TERMS_DAYS)).strftime("%Y-%m-%d")
        store().replace("Search_Terms", [{"ts": iso(now), "since": since, "term": str(t), "views": int(v), "engaged": int(e)} for t, v, e in a.get("rows") or []])
        set_setting("SEO_WEEK_AT", iso(now))
        channel_words()
    except Exception as e: log(f"the weekly words were not done: {scrub(e)[:120]}", "WARN")

def _mark(t): return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]

def _norm(t): return str(t or "").replace("\r\n", "\n").strip()

def channel_film(now=None):
    """The channel page (23 Dec 2026): what a visitor who is no subscriber sees first is our strongest public film, once it passed its first test (lifetime.STEP_PASSED). Only that one field is changed, all else of the
    branding goes back as it was read. A film that stands there is replaced only by one with more views, one put there by hand too; at most one look a day, and each film is written once in its life: whether YouTube takes
    a Short there is read back, and if it did not, one line says so and it is not tried again. True = written and taken."""
    if FAKE or not S("CHANNEL_PAGE_ON", bool): return False
    from whatifs import lifetime as LIFE, publish as PUB, handback as HB
    from whatifs.manage import paused
    if paused() or not PUB.ours() or HB.hands_off(now=now, page=True): return False
    try: have = json.loads(S("CHANNEL_PAGE_FILMS") or "{}")
    except ValueError: have = {}
    day = iso(now or now_utc())[:10]; ours = {str(r.get("yt_id")): LIFE.counted(r) for r in store().rows(LIFE.TAB) if LIFE.judged(LIFE.counted(r), r.get("published")) != "old"}
    good = sorted(((n, y) for y, n in ours.items() if n >= LIFE.STEP_PASSED and n > ours.get(have.get("now"), 0) and y not in have.get("tried", [])), reverse=True)
    if not good or have.get("day") == day: return False
    keep = lambda **k: set_setting("CHANNEL_PAGE_FILMS", json.dumps(have.update(k) or have, separators=(",", ":"))); keep(day=day)
    n, film = next(((n, y) for n, y in good if PUB.yt_status(y) == "public"), (0, ""))
    if not film: return False
    look = lambda: requests.get(PUB.YT + "channels?part=brandingSettings&mine=true", headers=PUB.gheaders(), timeout=30).json()["items"][0]
    it = look(); bs = it["brandingSettings"]; ch = bs.get("channel") or {}; was = str(ch.get("unsubscribedTrailer") or "")
    if was == film: keep(now=film); return False
    if was:
        views = ours[was] if was in ours else PUB.yt_views(was)
        if views is None or views >= n: return False
    keep(tried=(have.get("tried", []) + [film])[-200:], was=(have.get("was", []) + [was] * bool(was))[-50:]); PUB._yt_count("main", "update")      # written down before it is sent: a job that dies here does not try it again
    r = PUB._yt_seen(requests.put(PUB.YT + "channels?part=brandingSettings", headers=PUB.gheaders(), timeout=30, json={"id": it["id"], "brandingSettings": dict(bs, channel=dict(ch, unsubscribedTrailer=film))}))
    if r.status_code >= 400 or str((look()["brandingSettings"].get("channel") or {}).get("unsubscribedTrailer") or "") != film:
        log(f"the channel page: YouTube did not take {film} ({n:g} views) as the film for new visitors ({r.status_code}): what stood there stays, it is not tried again", "WARN"); return False
    keep(now=film); log(f"the channel page: new visitors now see {film} first ({n:g} views)" + (f"; before it: {was}" if was else "")); return True

def channel_words():
    """Item 8, OFF unless cell CHANNEL_WORDS_ON: the channel's description and keywords, everything else of its branding written back as read. Only an
    empty description, the known old one or ours is written over; any other text is the owner's own: nothing is written and he is told once."""
    if not S("CHANNEL_WORDS_ON", bool): return False
    from whatifs import publish as PUB, handback as HB
    if not PUB.ours() or HB.hands_off(page=True): return False
    it = requests.get(PUB.YT + "channels?part=brandingSettings&mine=true", headers=PUB.gheaders(), timeout=30).json()["items"][0]
    bs = it["brandingSettings"]; ch = bs.get("channel") or {}
    cur = _norm(ch.get("description"))
    if cur and cur != CHANNEL_DESCRIPTION and cur not in OLD_DESCRIPTIONS and not cur.startswith(OLD_DESCRIPTION):
        if str(S("CHANNEL_WORDS_OLD") or "") != _mark(cur):
            from whatifs import notify as NT
            NT.send("channel_text", "Your channel's description was changed by hand: the pipeline leaves it, and the search keywords, as they are.", dedupe_key=f"channel_text|{_mark(cur)}")
            set_setting("CHANNEL_WORDS_OLD", _mark(cur))
        return False
    keywords = channel_keywords()
    if cur == CHANNEL_DESCRIPTION and ch.get("keywords") == keywords: return False
    PUB._yt_count("main", "update")
    r = PUB._yt_seen(requests.put(PUB.YT + "channels?part=brandingSettings", headers=PUB.gheaders(), timeout=30,
                                  json={"id": it["id"], "brandingSettings": dict(bs, channel=dict(ch, description=CHANNEL_DESCRIPTION, keywords=keywords))}))
    if r.status_code >= 400: log(f"the channel's words were refused {r.status_code}: {r.text[:200]}", "WARN"); return False
    return True

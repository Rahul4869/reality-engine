"""THE TELLING (T1, 29 Dec 2026): the story is told first as prose, by one call, judged by one reader who knows nothing; the paper only divides its words. See docs/CURRENT/SYSTEM.md."""
# The owner heard the finished film: "sentences stitched", no story teller, and pictures made to match weak words. No count and no law book touches the telling: only a film too long for its length, a forbidden
# word of the platform (and, by its order, a real person) asks it anew. One reader names one place at most; the writer tells that place anew once. Then the words are final.
from __future__ import annotations
import contextlib
import difflib, hashlib, json, os, re
from whatifs import badrule as BR, comicwrite as CW, firsttry as FT, storymix as MX, tellkind as TK, wordcheck as WC
from whatifs.core import S, log, scrub

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story")
LAW = os.path.join(HERE, "crafts", "TELLING.md")
DIRECTION = os.path.join(HERE, "DIRECTION.md")      # V1's direction: at the head of the telling when the file is there
LEAST_SHARE = 1.05      # ... and of the shortest it needs so much more: a passage told in one breath is spoken faster
OPENED_KEPT = 90      # the letters of a film's first sentence its paper's row keeps
BEFORE_N, OPENED_MOST, BEFORE_MOST = 10, 60, 708      # so many stories the teller hears of; a first or last sentence cut to so many letters (storymix.said); all in so many letters
ANOTHER_TELLER = " Another teller too: when the last two were told by somebody who had hurt the hero or come for him, this one is not. No number of theirs comes back."
MOST_SHARE = 0.9      # of the film's longest voice (comicwrite.seconds) the words may fill at comicwrite.WPS: its holds and pauses need the rest

TELL = """STEP: THE STORY TOLD. Tell the whole story, exactly as the narrator will say it aloud, with the figures' few spoken lines inside it in quotes. So that the film can be made: it runs %d to %d words, is told without blood or gore and with nothing a viewer could copy to get hurt, holds no real person or brand, asks nobody to follow, like or comment, and only places that can be drawn. A joke of one kind comes at most twice.
It is one telling, not a list of sentences. Where the teller would stop for the listener, write "...".
Told as "I": one word inside a deed shows who the I is (man, woman), never "I'm the man who" or "I'm a man who".
Answer ONLY with this JSON: {"telling": "the whole story as one text", "teller": "who tells it, in at most six words"}"""
READER = """You know nothing of this story. Somebody tells it to you; read it once, as heard. Where did you want to stop? What do you have to know now? Could you tell it on to a friend? Would you have stayed to the end if nobody had asked you to?
Answer ONLY with this JSON: {"stop": "the words of the ONE place where you wanted to stop, copied exactly; empty when you did not", "why": "why there, else empty", "know": "what you have to know now", "clear": true or false, true when you could tell a friend who wanted what, what was possible and what was not, and why it ended so, "stay": true or false, true when you would have stayed to its end of your own will}"""
MEND = """STEP: ONE PLACE TOLD ANEW. A story told aloud, and one thing about one place in it. Tell that one place anew, better than a listener would guess, in the same voice; change nothing else. First ask what already runs that could get in his way: a clash beats a better sentence, and an earlier event called back may beat finer words. Keep the rule, and no machine's turns.
Answer ONLY with this JSON: {"old": "the passage to replace, copied exactly from the story", "new": "that passage told anew"}"""
MEND_STRETCHES = """
THIS TIME every stretch named is told anew too, each about as long as it was: at its end he has got something new (a deed, a laugh, a shock, an answer) and, unless it is the last, a new worry or want is open, and what stands before and after it still fits. "old" and "new" stay empty when only stretches are named.
So the JSON is: {"old": "...", "new": "...", "stretches": [{"n": the number of the stretch, "new": "that whole stretch told anew"}]}"""
MACHINE_SAID = """THESE SOUND LIKE A MACHINE WHEN SPOKEN (advice only). Say none of them in the place you tell anew. A sentence named below you may also give back said as a person would say it, in the same JSON as
"plain": [{"old": "the sentence, copied exactly", "new": "it said plainly"}]:"""
STUMBLED = "TWO READERS OF THE PLOT ALSO STUMBLED (solve what touches a place you tell anew, by a deed or half a sentence, never by an explanation):"
MACHINE_MOST = 6      # so many of them are named to the one mend
OPENINGS = """STEP: FOUR OTHER WAYS IN. The story is told and mended. Below are its title, its first passage (about the first twelve seconds) and the passage that follows. Write four other first passages, each about as long as the first, each leading into that same following passage, which stays word for word. Each takes another way in: another first sentence, another thing met first, another one who speaks. The first sentence keeps the title's promise and stays true to the film's first picture. Same teller, same voice, nothing the story does not hold.
Answer ONLY with this JSON: {"openings": ["...", "...", "...", "..."]}"""
LISTEN = """STEP: WHERE HE STAYS. You know nothing of this film but its title, the ways it could begin and the passage that follows each of them. You are scrolling. At which one do you stay to hear what comes next, and why? One that promises another story than the passage that follows is none.
Answer ONLY with this JSON: {"stay": the number of that beginning, "order": [every number once, the one where you stay first, the one you would leave soonest last], "why": "one sentence"}"""
OPENING_S = 12      # K41b: the first passage is the words up to about this second
CARDS = os.path.join(HERE, "crafts", "TECHNIQUES.md")      # K41b: the teller's technique cards
CARDS_DEALT = 2      # so many cards a film is offered
DIVIDE = """STEP: THE PAPER, act %d of 3. The story is already told: THE WORDS OF THIS ACT are the film's words and they are final. Divide them into lines in their order: every word once, none changed, none added,
none left out; no law and no list above asks for other words, only for pictures. A line is one shot: a sentence may run over two or three shots, and a line that ends inside its sentence says "goes_on": true.
The cut falls on the word that names the new thing. A figure's quoted words stand as lines of their own, with "who". On each line "seen" shows the words it speaks and the deed at its height; the pictures serve the words.
The narrator was there and lives it again: the line where his feeling turns says so in "tone": urgent, afraid, stunned, awed, dread, troubled, defiant, amused, delighted, triumphant, sure.
The greatest deed of this act lands alone: the line that leads up to it has "hold": 0.7, the line it lands on "strike": true; two or three in an act, where the telling itself takes breath, never more.
Every line has its place, and one stretch of 20 to 45 seconds stays in at most two places, opens strong and ends on a turn.
A line that states a true fact of the real world (a number, a date, a law of nature), never what the story itself invents, has "fact": true and "source": where it is written.
Answer ONLY with this JSON: {"lines": [lines in THE FORM OF A LINE, each also with "goes_on" where it is so], "chapters": [{"name": "a joke that never tells the end", "line": index of its first line in THIS act}, three or four]}
"""

def on(): return S("TELLING_ON", bool)

def _file(path):
    try:
        with open(path, encoding="utf-8") as f: return f.read().strip()
    except OSError: return ""

def law(): return _file(LAW)

def card_text(): return _file(CARDS)

def cards_for(idea):
    """The cards laid on the table for this film: CARDS_DEALT of those its kind may use, picked by its title, so another film meets other cards and a second run the same."""
    parts = re.split(r"(?m)^## +(.+)$", card_text()); kind = TK.of(idea) or ("POWER" if CW.is_power(idea) else ""); seed = str(idea.get("title") or "")
    fit = [(name.strip(), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2) for name, _, no in [parts[i].partition("|")] if not (kind and kind in no.split())]
    fit.sort(key=lambda c: hashlib.sha1(f"{seed}|{c[0]}".encode()).hexdigest())
    return [f"CARD {name}: {body}" for name, body in fit[:CARDS_DEALT]]

def _cards(idea):
    dealt = cards_for(idea) if CW.painted_told() else []
    return card_text().split("\n", 1)[0] + "\n" + "\n".join(dealt) if dealt else ""

def mark():
    """The present law of telling as a short mark kept on a paper: a paper without it was written by the old method or by an older law."""
    return hashlib.sha1(law().encode()).hexdigest()[:8]

def _n(t): return re.sub(r"[^a-z0-9]", "", str(t).lower())
def _tokens(text): return [t for t in re.sub("[\"\u201c\u201d]", "", str(text)).split()]
def _ends(t): return str(t).rstrip("')\u2019").endswith((".", "!", "?", "\u2026"))
_TITLED = re.compile(r"(?<![A-Za-z])(?:Mr|Mrs|Ms|Mx|Dr|Prof|St|Mt|Sgt|Capt|Lt|Col|Gen)\.\s*$")      # the dot of a title before a name ends nothing
def _sentences(text):
    out = []
    for s in re.findall(r"[^.!?\u2026]*[.!?\u2026]+[\"')\u201d\u2019]*\s*|[^.!?\u2026]+$", str(text)):
        if out and _TITLED.search(out[-1]): out[-1] += s
        else: out.append(s)
    return [s.strip() for s in out if s.strip()]

def _read_tell(d, kind=None, box=None):
    if kind is not None and TK.name(d.get("kind")): kind["kind"] = TK.name(d["kind"])
    text = CW._text(d["telling"], "the telling")
    if box is not None: box.update(MX.read(d))      # its mix and its planned reels; a fault in them is no fault of the story
    return text
STRETCH_S = 30      # his 1703: at the end of every stretch of about half a minute the listener has got something and wants the next thing more
ASK_STRETCHES = ('The numbers in brackets count stretches of about half a minute; nobody says them aloud. For each: what did you get in it (a deed, a laugh, a shock, an answer), what do you want next, and did it give you anything new, more than every such film gives?\n')
def _unmarked(t): return " ".join(re.sub(r"\[\d+\]", " ", str(t or "")).split())
def _stretches(text):
    """The told story in stretches of about half a minute, whole sentences each; joined they are the story again."""
    out, now = [], []
    for s in re.split(r"(?<=[.!?\"'])\s+", " ".join(text.split())):
        now.append(s)
        if len(" ".join(now).split()) >= STRETCH_S * CW.WPS: out.append(" ".join(now)); now = []
    if now and out and len(" ".join(now).split()) < STRETCH_S * CW.WPS / 2: out[-1] += " " + " ".join(now)
    elif now: out.append(" ".join(now))
    return out
def _marked(text): return "\n".join(f"[{k}] {s}" for k, s in enumerate(_stretches(text), 1))
NO_WANT = "nothing wanted next, after: "
WEAK_PULL = "the wish to hear the next was only "
FIRST_LEAST = 7      # of ten: in the first half minute what he names counts up to this pull: there the click and the stay are decided, and a wrong promise can hold him and still lose him (1 Jan 2027: the real listener named a strange opening and gave it 6)
PULL_LEAST = 4      # of ten: a stretch that pulls no harder is where a viewer of a long film goes, in its tenth minute as in its first
def _pull(x):
    try: return max(0, min(10, int(float(x["pull"]))))
    except (KeyError, TypeError, ValueError): return None
def _read_stretches(rows):
    """{n: why} of the stretches that gave nothing new or, but for the last one, left the listener wanting nothing or hardly anything; of two neighbours, one minute, that both hold him only half (5), the weaker."""
    out, last = {}, max([int(x["n"]) for x in rows if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit()] or [0])
    for x in rows:
        if not isinstance(x, dict) or not str(x.get("n") or "").strip().isdigit(): continue
        got = " ".join(str(x.get("got") or "").split())
        if str(x.get("new")).strip().lower() in ("false", "no") or not got: out[str(int(x["n"]))] = got[:120] or "nothing"
        elif int(x["n"]) != last and (pull := _pull(x)) is not None and pull <= PULL_LEAST: out[str(int(x["n"]))] = WEAK_PULL + f"{pull} of 10, after: " + got[:120]
        elif "want" in x and int(x["n"]) != last and re.sub(r"\W", "", str(x["want"] or "")).lower() in ("", "none", "nothing", "null"): out[str(int(x["n"]))] = NO_WANT + got[:120]
    pulls = {int(x["n"]): p for x in rows if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit() and (p := _pull(x)) is not None and int(x["n"]) != last}
    for k, v in sorted(pulls.items()):
        if v == pulls.get(k + 1) == PULL_LEAST + 1 and not {str(k), str(k + 1)} & set(out): out[str(k + 1)] = WEAK_PULL + f"{v} of 10 for a whole minute, after this"
    return out
def _read_anew(d):
    """The one mend's answer when stretches are told anew too: a place, and each stretch by its number."""
    new = {str(x["n"]).strip(): " ".join(str(x.get("new") or "").split()) for x in d.get("stretches") or [] if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit()}
    return dict({"old": " ".join(str(d.get("old") or "").split()), "new": " ".join(str(d.get("new") or "").split())}, stretches={k: v for k, v in new.items() if v}, **_read_plain(d)) if new else _read_mend(d)
def _room_most(text): return length("long")[1] if band_of(len(text.split())) == "long" else too_long_words()      # a story of the long band may stay as long as it is

def _room(text):
    """JOB 100: how much longer (or by how much shorter) the story may be after its mend; both numbers are counted, never typed in."""
    n, m = len(text.split()), _room_most(text); head = f"HOW MUCH ROOM IS LEFT. The story has {n} words, the film holds at most {m}. All you tell anew "
    return head + (f"may together be at most {m - n} words longer than it was." if n < m else f"must together be at least {n - m} words shorter than it was." if n > m else "must together be no longer than it was.")

def _anew(text, got, empty):
    """The story with its named stretches told anew; the old one where a stretch did not come back. Where the whole would no longer fit the film, the new stretches are taken one by one from the first as long as the length holds (JOB 100)."""
    parts = _stretches(text); new = {int(k): s for k, s in (got.get("stretches") or {}).items() if str(k) in empty and 1 <= int(k) <= len(parts)}; n = len(text.split())
    told = lambda some: " ".join(new[k] if k in some else s for k, s in enumerate(parts, 1))
    fits = lambda t: not (n >= least_words() > len(t.split()) or len(t.split()) > max(n, _room_most(text)))
    if fits(told(new)): return told(new)
    took = set()
    for k in sorted(new):
        if fits(told(took | {k})): took.add(k)
    log(f"comic writing: {len(new) - len(took)} of {len(new)} stretches told anew do not fit the film's length and stay as they were", "WARN")
    return told(took) if took else text

# 1 Jan 2027, THE LISTENER HEARS THE STORY UNDER ITS TITLE, as the viewer does: three more answers of the one call that is paid already. "me" is the question of the study of our viewer: the one place where it stopped being YOU
KIDS_ASK = '"kids": "the ONE place that somebody of 25 would think is made for children, or where somebody under 18 is in danger or in love, copied exactly; empty when there is none", '
COSTS = '"costs": "what it took from you: what you stopped wanting, fearing or believing from there on, at most 12 words"}'
ME_ASK = '"me": null when it was you to the end, else {"place": "the ONE place where it stopped being YOU and became somebody else\'s story, copied exactly", ' + COSTS + ', '
TITLE_ASKS = ', "promise": the number of the stretch by whose end the title had come true and you knew what he may lose, null when that never came, "turn": the number of the stretch with the greatest turn, the thing you did not see coming, null when there was none}'
# 1 Jan 2027, mend 1 of WHO CHECKS WHOM: he judged the heart of every film without a measure. Now our best told story lies beside it, and where a place was told anew he hears both ways of it in the whole story, without being told which is the new one
MEASURE = "THE MEASURE (another story of ours, told as well as we can; you judge nothing of it, it only shows how strong each minute can be)"
FINE_ASK = '"Nothing to change" is a full answer: then "stop" is empty and "me", "weak", "opens" and "told_early" are null. Name a place only when it took something from you, and say what; a sentence you would merely have put another way is no fault.\n'      # asked for a weakest place every listener found one, also in our best story
WEAK_ASK = '"weak": null when THE STORY holds you as THE MEASURE does, else {"place": "the ONE place where it held you far less, one or two sentences copied exactly", "why": "what the measure does there and this does not, at most 20 words", ' + COSTS + ', '
OPENS_ASK = '"opens": null, or when its first sentences promise another story than the one that follows {"place": "those sentences copied exactly", ' + COSTS + ', '
EARLY_ASK = '"told_early": null, or when you knew before the last third how it ends {"place": "the ONE place after which you knew, copied exactly", ' + COSTS + ', '
PULL_ASK = '"pull": 0 to 10, how badly you must hear the next one (10 = as at the best place of THE MEASURE, 5 = you would look at your messages), '
WAYS_ASK = 'In some places the story goes two ways, {PLACE 1. A: ... B: ...}. Take at each the way that holds you more and hear all the rest with it; every other answer is about the story with the ways you took.\n'
WAYS_FIELD = ', "ways": [{"place": 1, "take": "A" or "B", or "same" when you feel no difference}, one for each place]}'
ME_SAID = "Here it stopped being the listener's own story: {} Tell it so that he does it, wants it or loses it himself."
def _stretch_no(v): v = str(v if v is not None else "").strip().strip("[]"); return int(v) if v.isdigit() and int(v) else None
def _read_reader(d): return dict({k: _unmarked(d.get(k)) for k in ("stop", "why", "know")}, **{k: _stretch_no(d[k]) for k in ("promise", "turn") if k in d}, **{k: str(d[k]).strip().lower() not in ("false", "no") for k in ("clear", "stay") if k in d}, **({"kids": _unmarked(d["kids"])} if "kids" in d else {}), **({"stretches": _read_stretches(d["stretches"])} if isinstance(d.get("stretches"), list) else {}), **_read_beside(d))
def _read_beside(d):
    """What he says beside the measure and of the two ways; only what he was asked and answered."""
    yes = lambda v: v is True or str(v).strip().lower() in ("true", "yes"); out = {}; costs = {}
    def cost(v): c = _unmarked(v.get("costs"))[:160]; return c if len(c.split()) > 2 else ""      # one word is no cost
    for k in ("me", "opens", "told_early"):      # a place counts when he says what it took from him; an answer from before that was asked is a bare line and counts as it did
        if k in d: v = d[k]; out[k] = (_unmarked(v.get("place")) if cost(v) else "") if isinstance(v, dict) else _unmarked(v); costs.update({k: cost(v)} if isinstance(v, dict) and out[k] else {})
    if isinstance(w := d.get("weak"), dict): out["weak"] = {"place": _unmarked(w.get("place")), "why": _unmarked(w.get("why"))[:200], "felt": bool(cost(w)) if "costs" in w else yes(w.get("felt"))}; costs.update({"weak": cost(w)} if cost(w) else {})
    if costs: out["costs"] = costs
    if isinstance(d.get("stretches"), list) and (pulls := {str(int(x["n"])): p for x in d["stretches"] if isinstance(x, dict) and str(x.get("n") or "").strip().isdigit() and (p := _pull(x)) is not None}): out["pulls"] = pulls
    if isinstance(d.get("ways"), list): out["ways"] = {str(x["place"]).strip(): str(x.get("take") or "").strip().upper() for x in d["ways"] if isinstance(x, dict) and str(x.get("place") or "").strip().isdigit()}
    return out
def _noes(read): return [k for k in ("clear", "stay") if isinstance(read, dict) and read.get(k) is False]
def _late(read): return isinstance(read, dict) and "promise" in read and read["promise"] != 1
def _flat(read, n): return isinstance(read, dict) and "turn" in read and n >= 3 and (read["turn"] is None or read["turn"] * 3 <= n)
def score(read):
    """THE LISTENER'S SCORE of a told story, 0 to 10, higher is better, for the paper's row "listener": which waiting story is filmed next. None = nobody listened, or his answer could not be read: never a 0."""
    if not isinstance(read, dict) or not {"clear", "stay"} & set(read): return None
    return 10 - 3 * len(_noes(read)) - min(3, len(read.get("stretches") or {})) - _late(read)
def listened(book):
    """The score of the telling that was kept, or None."""
    return book.get("listener", None, None) if book.has("listener") else None

def _at(place, parts):
    """The number of the stretch in which a copied place begins, 0 = it stands nowhere."""
    i, at = " ".join(parts).find(place or "\n"), 0
    for k, p in enumerate(parts, 1):
        at += len(p) + 1
        if 0 <= i < at: return k
    return 0

def _backed(read, parts):
    """What counts of an answer with pulls: a remark on one place counts only where he said what it took from him AND that half minute holds him half or less, the first one 7 or less (settled 1 Jan 2027; before it every stand-in listener found a place, also in our best story).
    What he would leave for and what is made for children count always. An answer without pulls counts as before."""
    pulls = read.get("pulls") if isinstance(read, dict) else None
    if not pulls: return read
    weak = (read.get("weak") or {}); said = {"stop": read.get("stop") if read.get("why") else "", "me": read.get("me"), "weak": weak.get("place") if weak.get("felt") else "", "told_early": read.get("told_early"), "opens": read.get("opens")}; at = {k: _at(v, parts) for k, v in said.items() if v}
    counts = lambda k: pulls.get(str(k), 10) <= PULL_LEAST + 1
    remark = lambda k: counts(k) or k == 1 and pulls.get("1", 10) <= FIRST_LEAST
    out = dict(read, **{k: "" for k in ("stop", "me", "told_early", "opens") if read.get(k) and not remark(at.get(k)) and not (k == "stop" and "stay" in _noes(read))})
    if said["weak"] and not remark(at.get("weak")): out["weak"] = dict(weak, felt=False)
    if read.get("stretches"): out["stretches"] = {k: v for k, v in read["stretches"].items() if counts(int(k))}
    if _late(read) and not counts(1): out["promise"] = 1
    return out

def _named(read, text):
    """What one listener's answer gives to a mend: (its lines, {the stretches told anew}, the stretches of the last third of which ONE may be told anew for the turn). A place he copied is THE one place; where he names more than one, the others are told anew by their stretches."""
    parts = _stretches(text); n = len(parts); lines, named = [], {}; read = _backed(read, parts); empty = {k: v for k, v in (read.get("stretches") or {}).items() if int(k) <= n}
    places = [(k, said, read[k]) for k, said in (("me", ME_SAID if _ends(read.get("me") or "") else ME_SAID.replace("{}", "{}.")), ("stop", "A listener who knows nothing wanted to stop at: {}"), ("kids", "A listener of 25 finds this made for children, or somebody under 18 is in danger or in love there: {}"), ("opens", "These first sentences promise another story than the one that follows; begin the one that is told: {}"), ("told_early", "Here the end is given away, and a listener knew it from then on. Keep back what gives it away: {}")) if read.get(k)]
    if (weak := read.get("weak") or {}).get("felt") and weak.get("place"): places.append(("weak", "Beside the best story we have told, this is the weakest place (" + weak["why"].rstrip(".").replace("{", "(").replace("}", ")") + "). Make it as strong: {}", weak["place"]))
    lines += [f"A listener who knows nothing {NOES[k]}." for k in _noes(read)]
    for i, (key, said, place) in enumerate(places):
        said = said.format(place) + (f" What it took from him: {cost.rstrip('.')}." if (cost := (read.get("costs") or {}).get(key)) else "")
        k = str(_at(place, parts) or "") if i else ""
        if k and k not in empty: named.setdefault(k, []).append(said)
        else: lines.append(said)
    if _late(read) and n > 1: named.setdefault("1", []).append("At its end the title had not come true yet, or nobody knew what he may lose (the listener had both only " + (f"in stretch {read['promise']}" if read["promise"] else "nowhere") + "). Tell it so that both are there by its end.")
    lines += [f"STRETCH {k} left the listener wanting nothing next (he got: {v[len(NO_WANT):]}): {parts[int(k) - 1]}" if v.startswith(NO_WANT) else f"STRETCH {k}: {v}. The stretch: {parts[int(k) - 1]}" if v.startswith(WEAK_PULL) else f"STRETCH {k} gave the listener nothing new (he got: {v}): {parts[int(k) - 1]}" for k, v in empty.items() if k not in named]
    lines += [f"STRETCH {k}. {' '.join(whys)}{' It gave him nothing new or left him wanting nothing.' if k in empty else ''} The stretch: {parts[int(k) - 1]}" for k, whys in named.items()]
    named = {**{k: "" for k in empty}, **{k: "" for k in named}}; free = []
    if _flat(read, n):
        free = [str(k) for k in range(n - n // 3 + 1, n + 1) if str(k) not in named]
        if free: lines.append(f"NO GREAT TURN: the listener {'saw everything coming' if read['turn'] is None else 'was surprised the most as early as stretch ' + str(read['turn'])}. In ONE of these last stretches let something happen that nobody saw coming and that was true all along; tell that one stretch anew, only that one, and give its number:\n" + "\n".join(f"STRETCH {k}: {parts[int(k) - 1]}" for k in free))
    return lines, named, free

def _one_passage(read, parts):
    """Of an answer about a story that came ready only the ONE passage that weighs most: one he would leave at or that is not for grown-ups, else the half minute that held him least, else one he named, else the first or the last ones."""
    of = _backed(read, parts); said = {k: of.get(k) for k in ("stop", "kids", "told_early", "opens", "me") if of.get(k)}; weak = (of.get("weak") or {}) if (of.get("weak") or {}).get("felt") else {}
    bare = {k: v for k, v in of.items() if k not in ("stop", "kids", "told_early", "opens", "me", "weak", "stretches", "promise", "turn")}; keep = {"stop": "", **bare}
    if "opens" in said and "stop" in said and _at(said["stop"], parts) == _at(said["opens"], parts): return dict(keep, opens=said["opens"])      # a strange beginning sent him away at once: the beginning is mended, not the sentence he tripped over
    for k in ("stop", "kids"):
        if k in said and (at := str(_at(said[k], parts))) in (of.get("stretches") or {}): return dict(keep, stretches={at: of["stretches"][at]})      # the whole half minute is empty: it is told anew, not its one sentence
        if k in said: return dict(keep, **{k: said[k]})
    if empty := of.get("stretches"): k = min(empty, key=lambda k: ((of.get("pulls") or {}).get(k, 10), int(k))); return dict(keep, stretches={k: empty[k]})
    for k in ("opens", "told_early", "me"):
        if k in said: return dict(keep, **{k: said[k]})
    if weak: return dict(keep, weak=weak)
    if _late(of): return dict(keep, promise=of["promise"])
    return dict(keep, **({"turn": of["turn"]} if "turn" in of else {}))

def _one_free(got, named, free):
    """The answer with the named stretches and at most one of the free ones."""
    new = (got or {}).get("stretches") or {}; k = next((k for k in new if k in free and k not in named), None)
    return set(named) | ({k} if k else set())

def _segments(old, new):
    """[(as it was, as it is now)] sentence by sentence; what did not change stands on both sides, and two changes with one short sentence between them are one place."""
    import difflib
    cut = lambda t: re.split(r"(?<=[.!?\"'])\s+", " ".join(t.split())); a, b = cut(old), cut(new); out = []
    for what, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        was, now = " ".join(a[i:j]), " ".join(b[k:m])
        if what != "equal" and len(out) > 1 and out[-1][0] == out[-1][1] and len(out[-1][0].split()) <= 12 and out[-2][0] != out[-2][1]: x = out.pop(); y = out.pop(); was, now = (" ".join(t for t in (y[n], x[n], z) if t) for n, z in enumerate((was, now)))
        out.append((was, now))
    return out

def _way_letters(old, new): return "AB" if int(hashlib.sha1(f"{old}|{new}".encode()).hexdigest(), 16) % 2 else "BA"      # (the old one's letter, the new one's): mixed, and the same again for a job that comes back

def _two_ways(old, new):
    """(the story whole with both ways of each changed place, how many places), marked in the stretches of the new one; ("", 0) where nothing changed."""
    segs = _segments(old, new); starts, at = [], 0
    for p in _stretches(new): starts.append(at); at += len(p.split())
    out, n, at, k = [], 0, 0, 0
    def mark(upto):
        nonlocal k; was = k
        while k < len(starts) and starts[k] <= upto: k += 1
        return f"\n[{k}]" if k > was else ""
    for was, now in segs:
        if was != now:
            n += 1; a, b = _way_letters(was, now); ways = {a: was, b: now}; out.append(mark(at) + f" {{PLACE {n}. A: {ways['A'] or '(nothing is said here)'} B: {ways['B'] or '(nothing is said here)'}}}"); at += len(now.split()); continue
        words = now.split(); i = 0
        while i < len(words):
            head = mark(at); stop = min(len(words), i + (starts[k] - at if k < len(starts) else len(words))); out.append(head + " " + " ".join(words[i:stop])); at += stop - i; i = stop
    return (" ".join(" ".join(out).split(" ")).strip(), n) if n else ("", 0)

def _taken_ways(old, new, ways, tie_old=False):
    """(the story with the way he took at each place, how many he kept as they were, how many he did not answer). No difference = the one told anew, for it answers something a listener said; tie_old: a story that came ready keeps its own words then."""
    out, n, kept, mute = [], 0, 0, 0
    for was, now in _segments(old, new):
        if was == now: out.append(now); continue
        n += 1; a, b = _way_letters(was, now); said = (ways or {}).get(str(n), ""); old_ = said == a or said not in (a, b) and tie_old; kept += old_; mute += said not in ("A", "B", "SAME"); out.append(was if old_ else now)
    return " ".join(" ".join(out).split()), kept, mute

def _same_place(read, was, now):
    """His stretch numbers, given on `was`, as the numbers of the same places in `now`."""
    if was == now or not isinstance(read, dict): return read
    a, b = _stretches(was), _stretches(now); ends, at = [], 0; total = len(was.split()); there = len(now.split())
    for p in b: at += len(p.split()); ends.append(at / max(1, there))
    def to(k):
        k = int(k)
        if not 1 <= k <= len(a): return k
        mid = (sum(len(p.split()) for p in a[:k - 1]) + len(a[k - 1].split()) / 2) / max(1, total); return next((n for n, e in enumerate(ends, 1) if mid <= e), len(b))
    return dict(read, **{k: to(read[k]) for k in ("promise", "turn") if read.get(k)}, **({"stretches": {str(to(k)): v for k, v in read["stretches"].items()}} if read.get("stretches") else {}))

NOES = {"clear": "could not tell it on: who wants what, what is possible, why it ends so", "stay": "would not have stayed to its end"}
def _read_plain(d):
    """{"plain": [(sentence, said plainly)]} of a mend that gave any, else {}: a row of another shape is left out."""
    rows = d.get("plain") if isinstance(d.get("plain"), list) else []
    got = [(" ".join(str(x.get("old") or "").split()), " ".join(str(x.get("new") or "").split())) for x in rows if isinstance(x, dict)]
    return {"plain": got} if got else {}
def _read_mend(d): return dict({"old": CW._text(d["old"], "the passage"), "new": " ".join(str(d["new"] or "").split())}, **_read_plain(d))

# K90: what Google's model hears beside the teller's order when it writes in Claude's place (unwatched.standin); Claude never reads it. models.ask adds it, where the writer is chosen.
STAND_IN = ("FOR THIS WRITER: (1) Say the rule of the power in one short sentence the first time it is used; nothing later breaks it. (2) Name a thing in full once; after that one short word for it. "
            "No number, weight or height twice. (3) Every person with a name wants something of his own, small and human, and says it. (4) At least once a minute something makes the listener grin: "
            "what somebody does or says while the danger runs, never a comment on it. (5) At least three places that look nothing like each other. (6) The last line is a deed or something somebody says. "
            "Never a lesson, never a choice put to the listener, never a question.")
STAND_IN_STEPS, STAND_IN_MARK = ("telling", "telling_mend"), "told_standin"      # the telling and its rewrites; the mark lies in the Book: the stand-in began this story

@contextlib.contextmanager
def _for_standin(purse, step):
    """While the teller writes: the stand-in's lines are laid ready, and a story the stand-in began stays its own, also in a later job."""
    if step not in STAND_IN_STEPS: yield; return
    from whatifs import models as M, unwatched as UNW
    ep = str(getattr(purse, "ep", "") or ""); book = (getattr(purse, "at", None) or (None,))[0]; mark = book.file(STAND_IN_MARK, ".pin.json") if book else ""
    if mark and os.path.exists(mark) and UNW.standin(begun=True): M._ONE_WRITER[ep] = "g"
    was, M.STANDIN_LINES[0] = M.STANDIN_LINES[0], STAND_IN
    try: yield
    finally:
        M.STANDIN_LINES[0] = was
        if mark and M._ONE_WRITER.get(ep) == "g" and not os.path.exists(mark): CW._dump(mark, True)

def _ask(purse, ask, step, system, prompt, read):
    """One step, read; "" when it cannot be read twice (the film goes on). Money still stops."""
    try:
        with _for_standin(purse, step): return CW.ask_read(purse, ask, step, system, prompt, read)
    except CW.Held as e:
        if str(e).startswith("money:"): raise
        log(f"comic writing: {step} could not be read: the film goes on without it ({scrub(e)[:120]})", "WARN", purse.ep); return ""

def _happens(spine):
    """RULES 43: what happens, deed by deed, as one text: the plot that two readers followed is what is told, never a new one made on the way. Only a painted film's plot (made by crafts/PLOT.md) is given; how it is told stays the teller's."""
    if not CW.painted_told(): return ""
    deeds = " ".join(" ".join(str(s.get("what") or "").split()) for s in spine.get("scenes") or [] if isinstance(s, dict))
    send = " ".join(str((spine.get("send_on") or {}).get("line") or "").split()) if isinstance(spine.get("send_on"), dict) else ""
    return ("WHAT HAPPENS, deed by deed. These deeds, their order and their end stand; how they are told is all yours: these are notes, not sentences to say. Leap, hold back, stay where it is greatest, leave out what the telling does not need.\n" + deeds
            + (f"\nThe line one sends to a friend: {send}" if send else "")
            + ("\n\nWHERE TWO READERS OF THESE NOTES STUMBLED. Solve each by the way you tell it, by a deed or half a sentence at the right moment, never by an explanation; where a deed itself makes no sense by the rule, change that deed.\n" + "\n".join(str(x) for x in spine["open"]) if spine.get("open") else "")) if deeds else ""

def _brief(idea, spine):
    pitch = idea.get("pitch") if isinstance(idea.get("pitch"), dict) else {}
    people = "\n".join(f"- {p.get('name')}{' (' + p['sex'] + ')' if p.get('sex') in ('he', 'she') else ''}: wants {p.get('want') or '?'}" for p in spine.get("people") or [] if isinstance(p, dict))
    stake = [str(x) for x in ((spine.get("gives_up") or {}).get("what"), spine.get("bill"), pitch.get("stakes")) if x]
    power = CW._power_film(spine) or CW._power_film(idea); who = TK.one(spine if TK.of(spine) else idea, power) or (CW.TEST_VIEWER if power else CW.PICK_VIEWER)
    return "\n\n".join(x for x in (f"THE IDEA\n{idea.get('title') or ''}\n{idea.get('wish') or ''}" + (f"\nWhat he says to himself: {idea['own']}" if idea.get("own") and TK.one() else ""), TK.deepen(idea), f"ITS RULE\n{spine.get('rule')}" if spine.get("rule") else "",
                                   f"ITS PEOPLE\n{people}" if people else "", "WHAT IS AT STAKE\n" + "; ".join(stake) if stake else "", _happens(spine), str(idea.get("length_note") or ""), f"WHO LISTENS\n{who}") if x)

def opened(lines):
    """A film's first sentence, kept on its paper's row: the next films may not open like it."""
    said = _sentences(" ".join(str(l.get("say") or "") for l in lines[:6] if isinstance(l, dict) and CW.silent_s(l) is None))
    return _cut(said[0], OPENED_KEPT) if said else ""

def _cut(text, n):
    """At most n letters, never half a word."""
    s = " ".join(str(text).split()); return s if len(s) <= n else s[:n + 1].rsplit(" ", 1)[0][:n]

def short(title): return re.sub(r"^What If (?:You )?", "", " ".join(str(title or "").split()))

def _part1(fid, book, purse):
    """The whole of part 1 for the one who tells Part 2 (1 Jan 2027), read once a paper and kept; "" = no Part 2, or it cannot be read now: the pitch holds its people and its end."""
    if not fid: return ""
    def find():
        try:
            from whatifs import longlearn
            return _cut(longlearn.part1_told(fid), PART1_MOST)
        except Exception as e: log(f"comic writing: part 1 could not be read ({scrub(e)[:80]}): its people and its end stand in the pitch", "WARN", getattr(purse, "ep", None)); return ""
    text = book.get("part1", purse, find)
    return f"PART 1 AS IT WAS TOLD. The new story is true to it and tells none of it again, but for the one sentence that says what happened before.\n{text}" if text else ""

def _before(ep, but=""):
    """Our last films, the newest first: what the next story must be unlike; "" = none is on record."""
    try:
        from whatifs import comicfilm as CF, comicidea as CI
        stock = [(r, d) for r, d in reversed(CF.papers()) if d.get("opened") and not str(r.get("short_id") or "").strip()]      # told and not yet filmed (COMIC_PAPERS_ON writes many ahead)
        got = list({i: dict(d, id=i) for r, d in stock + CI.newest(CI.REC) if d.get("title") and (i := str(r.get("id"))) not in (str(ep), but or str(ep))}.values())[:BEFORE_N]
    except Exception as e: log(f"comic writing: our last films could not be read ({scrub(e)[:80]})", "WARN", ep); return ""
    out = "OUR LAST FILMS, the newest first. Tell one unlike every one of them: another place and greatest moment." + ANOTHER_TELLER
    for d in got:
        line = f"\n- {short(d['title'])}"
        if len(out + line) > BEFORE_MOST: break
        out += line
    return out if got else ""

def _our_ends(ep):
    """K40: the one line of our best and our worst films (longlearn.ends_line), "" while it cannot be had."""
    try:
        from whatifs import breakout, longlearn
        return "\n\n".join(x for x in (longlearn.ends_line("story", ep), breakout.reels_line()) if x)
    except Exception as e: log(f"comic writing: our best and worst were not read ({scrub(e)[:80]})", "WARN", ep); return ""

def _reels_said():
    from whatifs import breakout
    return breakout.reels_line()

def too_long_words(): return int(CW.seconds()[1] * CW.WPS * MOST_SHARE)

def shortest_words(): return int(CW.seconds()[0] * CW.WPS * LEAST_SHARE)      # Q1: a shorter telling held the film only after its voices were paid

def least_words():
    """The fewest words whose voice still makes a film (comicfilm.length_of), by the same measure."""
    from whatifs import comicfilm as CF
    return int(min(CW.seconds()[0], CF.length_of({})[0]) * CW.WPS * LEAST_SHARE)

def ceiling():
    """The words of the film's full length: only past this is a long telling told again. Between the aim (MOST_SHARE) and this, comicfilm.LENGTH_OFF still holds a slow voice."""
    return int(CW.seconds()[1] * CW.WPS)

# 2 Jan 2027: a story is as long as IT needs. Three bands of words; the kind says which comes first, and the length of the film before never comes again
BANDS = {"short": (1100, 1350), "middle": (1450, 1650), "long": (1750, 2000)}
BAND_OF_KIND = {**dict.fromkeys(("UNCANNY", "DANGER", "NATURE", "WISH"), ("short", "middle", "long")), **dict.fromkeys(("POWER", "LOVE", "MYSTERY", "TIME"), ("middle", "long", "short")), "MIND": ("middle", "short", "long"),
                **dict.fromkeys(("DETECTIVE", "ESCAPE", "THRONE", "RISE"), ("long", "middle", "short"))}

def length(name):
    """(fewest, most, the aim) of a band's words, cut to what the film's length carries (least_words, ceiling). A band that is cut is aimed at the edge that still has room, so that no story is told twice for a few words."""
    lo, hi = BANDS[name]; a, b = max(lo, -(-least_words() // 10) * 10), min(hi, ceiling() // 10 * 10)
    return a, b, hi if a > lo else lo if b < hi else (a + b) // 2

def band_of(words): return min(BANDS, key=lambda k: max(BANDS[k][0] - words, words - BANDS[k][1]))

def filmed(ep):
    """[(id, row)] of the films told before this one, the newest first; what was refused or given up is none."""
    from whatifs import comicfilm as CF
    return [(str(r.get("id")), d) for r, d in reversed(CF.papers()) if str(r.get("id")) != str(ep) and not str(r.get("short_id") or "").startswith(("refused", "gaveway", "anew", "broken"))]

def band(idea, ep=""):
    """The band of the next story: its kind's first one that the film before did not have. A story told again for its length takes the middle."""
    if (idea or {}).get("length_note"): return "middle"
    try: n = next((n for _i, d in filmed(ep) if (n := int(d.get("told_words") or float(d.get("seconds") or 0) * CW.WPS))), 0)
    except Exception as e: log(f"comic writing: the last film's length was not read ({scrub(e)[:80]})", "WARN", ep or None); n = 0
    return next(b for b in BAND_OF_KIND.get(TK.of(idea), ("middle", "long", "short")) if not n or b != band_of(n))

def row_of(paper):
    """What the next stories' teller reads of this one, for the film's row (storymix.said): its last sentence, its words, who told it."""
    text = str((paper or {}).get("telling") or "") if isinstance(paper, dict) else ""
    return {**({"ended": _cut(_sentences(text)[-1], OPENED_KEPT), "told_words": len(text.split())} if _sentences(text) else {}), **({"teller": paper["teller"]} if text and paper.get("teller") else {})}

def _bad(telling):
    """What may ask the telling anew: a forbidden word of the platform, or more words than the film's length holds. "" = nothing."""
    out = [f"{kind}, {where}" for kind, where in WC.hard({"title": "", "beats": [{"line": x} for x in _sentences(telling)]})]
    if len(telling.split()) > ceiling(): out.append(f"too long: tell it in {shortest_words()} to {too_long_words()} words")
    return "; ".join(out)

def _mended(telling, got):
    if not got or got["old"] not in telling: return telling
    new = " ".join(telling.replace(got["old"], got["new"], 1).split())
    return new or telling

def _past(ep):
    """The last ten told stories but this one, the newest first: from their idea's row, else from the film's small record. Read only where a mend is asked anyway; [] = none, or they cannot be read."""
    from whatifs import comicfilm as CF, comicidea as CI
    ideas = {str(r.get("id")): d.get("told") for r, d in CI.newest(CI.IDEA) if d.get("told")}; out = []
    for r, d in [(r, d) for r, d in reversed(CF.papers()) if str(r.get("id")) != str(ep)][:BEFORE_N]:
        told = ideas.get(str(d.get("idea") or ""))
        if not told and d.get("opened"):
            try: told = ((CF.paper_of(str(r.get("id"))) or {}).get("paper") or {}).get("telling")
            except Exception as e: log(f"comic writing: an older story could not be read ({scrub(e)[:60]})", "WARN", ep)
        if told: out.append(" ".join(str(told).split()))
    return out

SAME_RUN = 6      # so many words in a row that stand in one of our last stories too
def _again(text, past):
    """[(what is heard, its sentence)] where this story says six words in a row that one of our last ones said, or ends in the words one of them ended in. Advice only."""
    runs = lambda t: {tuple(w[i:i + SAME_RUN]) for w in [[_n(x) for x in _tokens(t) if _n(x)]] for i in range(len(w) - SAME_RUN + 1)}; had = set().union(*map(runs, past)) if past else set()
    out = [("the same words stand in one of our last films", s) for s in _sentences(text) if runs(s) & had]; last = lambda t: [_n(x) for x in _tokens(_sentences(t)[-1]) if _n(x)] if _sentences(t) else []
    if (mine := last(text)) and any(mine[-3:] == x[-3:] or mine[:4] == x[:4] for x in map(last, past) if x) and all(s != _sentences(text)[-1] for _w, s in out): out.append(("it ends as one of our last films ended", _sentences(text)[-1]))
    return out[:MACHINE_MOST]

def _endings(past): return "\n\nHOW OUR LAST FILMS ENDED (advice only: this one ends unlike them):\n" + "\n".join("- " + _cut(_sentences(t)[-1], OPENED_KEPT) for t in past if _sentences(t)) if past else ""

def _machine(text):
    """K40: the machine-like turns of a told story that are not in our older list: [(what is heard, its sentence)]; [] when the cell is off or the list cannot be read. Advice only."""
    try:
        if not S("SPOKEN_SLOP_ON", bool): return []
        from whatifs import storyshort as SS
        return [(what, " ".join(sentence.split())) for what, sentence in SS.told_slop(text)[:MACHINE_MOST]]
    except Exception as e: log(f"comic writing: the machine words of the telling were not looked for ({scrub(e)[:80]})", "WARN"); return []

def _plainer(text, got, heard_):
    """The story with the sentences the mend said plainly: only a sentence that was named to it, said in not many more words and with no forbidden word; anything else is left as it was."""
    named = {sentence for _what, sentence in heard_}
    for old, new in (got or {}).get("plain") or ():
        if old in named and old in " ".join(text.split()) and new and len(new.split()) <= len(old.split()) + 5 and not WC.hard({"title": "", "beats": [{"line": x} for x in _sentences(new)]}): text = " ".join(text.split()).replace(old, new, 1)
    return text

def ready(idea):
    """RULES 83: a telling that came WITH its idea (a good writer told it before the film began), when it may stand as it is: it holds the film and no forbidden word is in it. "" = the pipeline tells the story itself."""
    text = str((idea or {}).get("told") or "").strip()
    if not text or not on() or idea.get("length_note"): return ""      # a telling that ran far off the length is not taken again
    n = len(text.split()); why = f"{n} words" if not least_words() <= n <= ceiling() else _bad(text)
    if why: log(f"comic writing: the telling that came with the idea is not used ({why}): the story is told here", "WARN")
    return "" if why else text

def _hero(h): return f"{h.get('age')} {h.get('sex')}, {h.get('day')}, {h.get('home')}" if isinstance(h, dict) else str(h)

DRIVES = {"grows": "something that keeps growing", "visitor": "a visitor", "practice": "what is learned by trying", "rule": "a rule that keeps biting", "hunt": "a hunt", "trade": "a bargain"}
PART1_MOST = 12_000      # letters of part 1 the teller of Part 2 reads: a whole film
STALE_FILMS, SAID_MOST = 3, 150      # a viewer's verdict is heard until so many films were made after it, in at most so many letters

def _unlike(idea):
    """The words the idea step chose so that this film is not made like our last ones (comicidea.NOT_AGAIN): the teller is the one who can keep them."""
    opens, drives, ends = (str(idea.get(k) or "") for k in ("opening", "engine", "ending"))
    said = [f"open on a {opens}" if opens else "", f"let {DRIVES[drives]} drive it" if drives in DRIVES else "", f"end on a {ends}" if ends else ""]
    return "THIS ONE: " + ", ".join(x for x in said if x) + "." if any(said) else ""

def _viewer_said():
    """The one thing a viewer missed in our last long film that had it (direction.note_next, tab Lessons); "" = none, or it is old."""
    try:
        from whatifs import comicfilm as CF, comicidea as CI
        from whatifs.core import safe_rows
        r = next((r for r in reversed(safe_rows("Lessons")) if str(r.get("lesson") or "").startswith("VIEWER:") and str(r.get("evidence") or "").startswith(CF.MARK)), None)
        if not r or sum(str(x.get("ts") or "") > str(r.get("ts") or "") and x.get("id") != r.get("evidence") for x, _d in CI.newest(CI.REC)) >= STALE_FILMS: return ""
        thing = _cut(str(r["lesson"]).split("decides it:", 1)[-1], SAID_MOST)
        return f"A VIEWER SAID THIS HELD ONE OF OUR LAST FILMS BACK: {thing}" if thing else ""
    except Exception as e: log(f"comic writing: the viewer's last word could not be read ({scrub(e)[:80]})", "WARN"); return ""

def _measure(idea, purse, book):
    """The telling of ours that lies beside a story which came ready."""
    from whatifs import tellexample as EX
    return book.get("measure", purse, lambda: EX.pick(idea, {}, purse.ep))

def first(idea, lost, purse, ask, book):
    """RULES 84, TOLD FIRST (30 Dec 2026: the same story, plotted, guessed at, read and mended before it was told, lost its viewer at second 30; told whole from the bare idea by one writer with room to think, it kept him).
    The telling of a painted film from its idea alone; "" = not such a film, begun before this rule, or no telling could be read: the plot is written first, as before."""
    if book.has("told_final"): return book.get("told_final", purse, str)      # the words the plot was read off: a later job takes them as they stand, whatever the idea's row or the purse says by then
    if given := ready(idea):      # a good writer told it: it keeps its first sentence, and takes the listener's road once (mend 1, 1 Jan 2027)
        road = book.get("given_road", purse, lambda: CW.painted_told() and not (book.has("telling") or book.has("spine"))); book.get("telling", purse, lambda: given)      # kept, so that a job killed before his answer asks him at the next one
        text = listen(idea, {}, given, purse, ask, book, _measure(idea, purse, book), given=True) if road and not idea.get("as_is") else given
        return book.get("told_final", purse, lambda: text if not _bad(text) else given)
    if not CW.painted_told() or not book.get("told_first", purse, lambda: not (book.has("spine") or book.has("act1"))): return ""
    on_ = str(idea.get("goes_on") or ""); heroes = [] if on_ else CW._hero_history(getattr(purse, "ep", "")); pitch = " ".join(str(idea.get("pitch") or "").split()) if isinstance(idea.get("pitch"), str) else ""
    more = "\n\n".join(x for x in ("WHAT IT IS ABOUT (its power, its catch and what is lost stay; all else is yours to make better)\n" + pitch if pitch else "", _part1(on_, book, purse),
                                   f"What our last films lost, the newest first: {', '.join(lost)}. Never the kind of the first one." if lost else "",
                                   f"The heroes of our last films: {'; '.join(_hero(h) for h in heroes)}. This one is a grown-up again, often a man of 25 to 34, also twice running; his work, his home and his weak spot are new." if heroes else "",
                                   CW._hit_teaches(idea) or "", CW.learned(idea.get("trial_lessons")) or "",
                                   _viewer_said(), _before(getattr(purse, "ep", ""), on_), _unlike(idea)) if x)
    text = tell(idea, {}, purse, ask, book, more)
    return book.get("told_final", purse, lambda: text) if text else ""

KIND = """STEP: ITS KIND. The story below is told already. Name the one kind it belongs to, by whom it is for.
Answer ONLY with this JSON: {"kind": "one of %s"}"""

def _read_kind(d):
    if not (k := TK.name(d["kind"])): raise ValueError("the kind is none of the names")
    return k

def kind_of(idea, book, purse, ask=None, told=""):
    """The kind of the story just told: what its teller named, else what came with the idea, else POWER for a film that shows off a power, else, for a story told before its film began (told), one cheap question asked once; "" = none."""
    if not TK.on(): return ""
    def find():
        if known := TK.of(idea) or ("POWER" if CW.is_power(idea) else ""): return known
        if not told or idea.get("kind_asked"): return ""      # kind_asked: the idea's row holds an answer that named none (comicfilm.told_of)
        return _ask(purse, ask, "telling_kind", KIND % ", ".join(TK.blocks()), f"{idea.get('title') or ''}\n\n{told}", _read_kind)
    return TK.name(book.get("told_kind", purse, find))

def _counted(book, purse, key, read):
    """JOB K17 D: each listener's answer counted once a paper, a no with the film it refused."""
    if read: book.get(key, purse, lambda: BR.judged_all([(f"listener:{k}", read.get(k) is False, purse.ep) for k in NOES if k in read]) or True)

def _orders(idea, spine, words="middle"):
    """The teller's order: (the film whose kind is read, the field the kind is read into, the kind's lines, a power film's law, the system prompt)."""
    head = CW.DIR.for_kind(_file(DIRECTION), TK.of(spine) or TK.of(idea))
    film = spine if TK.of(spine) else idea; kind, guide = {}, TK.told_lines(film) if spine else TK.guide(film)      # a film whose kind is known reads its own lines; else the call that tells the story names it, out of all of them
    power = CW.power_law().strip() if not spine and CW.power_on() and (CW.is_power(idea) or str(idea.get("form") or "") == "power") and TK.takes_power_law(idea) else ""
    lo, hi, aim = length(words); order = CW.as_painted(TELL % (lo, hi)) + f"\nAim at about {aim} words."
    if guide and not TK.of(film): order = order.replace('{"telling"', "{" + TK.asked(idea) + '"telling"')
    order = MX.asked(order)
    system = "\n\n".join(x for x in (head, law(), guide, TK.hook(film), "" if spine else CW.plot_law(bool(TK.own_plot(film))).strip(), power, order, TK.first(film)) if x)
    return film, kind, guide, power, system

def anew(idea, told, line, purse, ask, box=None):
    """K80: the story told once more in the teller's own order, with what it must do otherwise; "" = none that may stand (unread, a forbidden word, a wrong length)."""
    system = _orders(idea, {}, band_of(len(told.split())))[4]
    text = _ask(purse, ask, "telling", system, "\n\n".join(x for x in (_brief(idea, {}), _cards(idea), MX.said(getattr(purse, "ep", ""), idea), f"{line}\n\nTHE STORY YOU TOLD\n{told}") if x), lambda d: _read_tell(d, None, box))
    return text if text and not _bad(text) and len(text.split()) >= least_words() else ""

def tell(idea, spine, purse, ask, book, more="", second=None):
    """The story as prose, final. "" = no telling could be read: the paper is written as before. Each call is kept in the Book."""
    from whatifs import comicfilm as CF
    words = book.get("told_band", purse, lambda: band(idea, getattr(purse, "ep", ""))); lo, hi, _aim = length(words)
    film, kind, guide, power, system = _orders(idea, spine, words)
    brief = "\n\n".join(x for x in (_brief(idea, spine), _cards(idea), more, _before(getattr(purse, "ep", "")) if spine and not _happens(spine) else "", _our_ends(getattr(purse, "ep", "")), MX.said(getattr(purse, "ep", ""), idea)) if x)      # where a plot's deeds stand, no other place is asked for
    from whatifs import tellexample as EX
    eid = "" if book.has("telling") and not book.has("example") else book.get("example", purse, lambda: EX.pick(idea, spine, purse.ep))      # K41c: a story told before this gets none afterwards
    asked = "\n\n".join(x for x in (brief, EX.shown(eid)) if x)      # one telling of ours, after everything else; the telling call alone reads it
    get = lambda key: MX.keep(book, purse, key, lambda box: _ask(purse, ask, "telling", system, asked, lambda d: _read_tell(d, kind, box)))
    text = get("telling")
    if not text and spine and not book.has("told_act1"):      # the story told from its idea could not be read: once more with the plot in hand, else the film is written line by line
        try: text = get("telling_again")
        except CW.Held as e: log(f"comic writing: no second go at the telling ({scrub(e)[:80]})", "WARN", purse.ep)      # an extra: it stops no film
    if not text: return ""
    if guide: idea = dict(idea, tell_kind=book.get("told_kind", purse, lambda: kind.get("kind") or TK.of(film) or ("POWER" if power else "")))
    if TK.of(idea): purse.film = {"tell_kind": TK.of(idea)}
    if (n := len(text.split())) < least_words() and (book.has("telling_long") or not book.has("told_act1")):      # K83: short of the aim but long enough for a film is a note      # words already divided stay; the telling they were divided FROM is taken again too, else act 2 came out of another story (30 Dec 2026)
        why = f"too short: {n} words, and the film needs {lo} or more"; FT.refused("telling", why, purse.ep)
        try: again = MX.keep(book, purse, "telling_long", lambda box: _ask(purse, ask, "telling", system, f"{brief}\n\nYOUR TELLING WAS TOO SHORT. Tell the whole story again in {lo} to {hi} words, with more of its deeds.\n\nTHE TELLING\n{text}", lambda d: _read_tell(d, None, box)))
        except CW.Held as e: again, no_more = "", e; log(f"comic writing: no longer telling ({scrub(e)[:80]})", "WARN", purse.ep)
        else: no_more = None
        if len(again.split()) > n: text = again
        if (n := len(text.split())) < least_words() and not book.has("told_act1"):      # 30 Dec 2026: its voice would be paid and the film held for its length
            FT.refused("telling", f"still too short: {n} words", purse.ep, "fallback"); raise no_more or CW.Held(f"the telling has {n} words after it was told again, and the shortest film needs {least_words()}: held before any voice is bought")
    for key in ("telling_long", "telling_long2"):      # job 120: a book begun on the version before, which told longer under shortest_words: the longer telling it paid for, and divided its words from, is taken again
        if book.has(key) and len(str(was := book.get(key, purse, None) or "").split()) > len(text.split()): text = was
    if least_words() <= (n := len(text.split())) < lo: log(f"comic writing: the telling is short of the aim ({n} words): a note, the film goes on", "WARN", purse.ep)
    if (n := len(text.split())) > ceiling() and (book.has("telling_short") or not book.has("told_act1")):      # RULES 47: one place told anew cannot make a whole story shorter: it is told again, with whole deeds left out
        FT.refused("telling", f"too long: {n} words, and the film's length holds {hi}", purse.ep)
        try: again = MX.keep(book, purse, "telling_short", lambda box: _ask(purse, ask, "telling", system, f"{brief}\n\nYOUR TELLING BELOW IS GOOD AND TOO LONG. Tell the whole story again in {lo} to {hi} words. Keep its voice, its best moments and its last lines; leave out one or two whole deeds, and what only leads to them, instead of squeezing every sentence.\n\nTHE TELLING\n{text}", lambda d: _read_tell(d, None, box)))
        except CW.Held as e: again = ""; log(f"comic writing: no shorter telling ({scrub(e)[:80]}): the long one goes on", "WARN", purse.ep)      # this call is an extra: it stops no film
        if least_words() <= len(again.split()) < n: text = again
    bad, took = _bad(text), EX.taken(text, eid, idea, spine) if eid else []
    if bad or took:      # one new telling of the place, for a forbidden word, the length, or what was taken from the example; a copy alone never holds a film
        FT.refused("telling", bad or "it took from the story shown as the measure", purse.ep)
        names = [x for k, x in took if k == "name"]; parts = _stretches(text); where = EX.places(parts, took); wide = len(where) > 1 or bool(where and names); before = text
        wrong = "\n".join([bad] * bool(bad) + EX.said(took) + [f"STRETCH {k}: {parts[int(k) - 1]}" for k in where] * wide)
        try: got = book.get("telling_safe", purse, lambda: _ask(purse, ask, "telling_mend", MEND + MEND_STRETCHES if wide else MEND, f"WHAT IS WRONG\n{wrong}\n\nTHE STORY\n{text}", _read_anew if wide else _read_mend))
        except CW.Held as e:
            if bad: raise
            got = ""; log(f"comic writing: what was taken from the example is not told anew ({scrub(e)[:80]}): the story stands", "WARN", purse.ep)
        if got and wide: text = _anew(text, got, where)
        if got and got.get("old"): text = EX.renamed(text, got, names) or _mended(text, got)
        still = WC.hard({"title": "", "beats": [{"line": x} for x in _sentences(text)]})
        if still and not bad: text, still = before, []
        if still: FT.refused("telling", still[0][1], purse.ep, "fallback")
        if still: raise CW.Held(f"the telling still holds {still[0][0]} after one new telling of the place")
        if len(text.split()) > hi: log(f"comic writing: the telling is still long ({len(text.split())} words): a note, the film goes on", "WARN", purse.ep)
    from whatifs import comicfilm as CF
    if len(text.split()) > CW.seconds()[1] * CW.WPS * (1 + CF.LENGTH_OFF) and not book.has("told_act1"): raise CW.Held(f"the telling has {len(text.split())} words after it was told again, more than the film's longest voice can say: held before any voice is bought")
    return listen(idea, spine, text, purse, ask, book, eid, second=second)

def unjudged(book):
    """What of the told story no listener answered: written on the paper, never read as good."""
    return book.get("unjudged", None, None) if book.has("unjudged") else None

def listen(idea, spine, text, purse, ask, book, eid="", given=False, second=None):
    """THE LISTENER'S ROAD (mend 1, 1 Jan 2027): the opening is chosen; he hears the whole story under its title with our best told story as the measure; what he names is told anew once; a second one hears it whole with both ways of each changed place and the better stays; what he names is mended once more and heard once more the same way. Nobody mends after that.
    given: the story came ready. It keeps its own opening (a good writer chose it, the owner saw it), wins where he feels no difference, and no answer ever holds it."""
    who = TK.one(idea, be=True); title = " ".join(str(idea.get("title") or "").split()); stumbled = second      # below, second is what the second listener said
    from whatifs import tellexample as EX
    early = given or book.get("openings_early", purse, lambda: not book.has("telling_read"))      # a story whose listener has already heard it keeps the order it was begun in (its key is its own: as "openings_first" it was read as the first hearing of the openings, and none was ever heard)
    if early and not given: text = openings(idea, spine, text, purse, ask, book, eid)
    best = EX.measure(eid) if who and early else ""
    def prompt(two=False):
        if not who: return READER
        out = READER.replace("nothing of this story.", "nothing of this story but its title.", 1).replace('"know": "what', KIDS_ASK + ME_ASK + (WEAK_ASK + OPENS_ASK + EARLY_ASK if best else "") + '"know": "what', 1)
        out = out.replace("Answer ONLY", ASK_STRETCHES + (FINE_ASK if best else "") + (WAYS_ASK if two else "") + "Answer ONLY", 1).replace('of your own will}', 'of your own will, "stretches": [{"n": 1, "got": "at most six words", "want": "at most six words", ' + (PULL_ASK if best else "") + '"new": true or false}, one for each number]' + TITLE_ASKS, 1)
        return CW._prompt(who, out[:-1] + WAYS_FIELD if two else out)
    def heard(marked, two=False): return "\n\n".join(x for x in (f"{MEASURE}\n{best}" if best else "", (f"ITS TITLE\n{title}\n\nTHE STORY\n" if title else "") + marked) if x)
    def hear(key, was=""):
        """One listener: (his answer, the story with the ways he took)."""
        ways, n = _two_ways(was, text) if who and was and was != text else ("", 0)
        read = book.get(key, purse, lambda: _ask(purse, ask, "telling_reader", prompt(bool(n)), heard(ways or (_marked(text) if who else str(text)), bool(n)), _read_reader))
        if not read or not n or "ways" not in read: return read, text, False
        took, kept_old, mute = _taken_ways(was, text, read["ways"], given)
        log(f"comic writing: of {n} place(s) told anew a listener who was not told which is which kept {n - kept_old}" + (f"; {mute} not answered" if mute else ""), "INFO", purse.ep)
        return _same_place(read, text, took), took, True
    try: read, text, _w = hear("telling_read")
    except CW.Held as e:
        if not given: raise
        read = ""; log(f"comic writing: nobody listens to the story that came ready ({scrub(e)[:80]}): it stands", "WARN", purse.ep)
    no = _noes(read); _counted(book, purse, "judged_listener", read)
    if who and read and "stretches" not in read: log("comic writing: the listener said nothing of the stretches of the story: his other answers decide", "WARN", purse.ep)
    one = _one_passage(read, _stretches(text)) if given and read else read; spots = [x for x in (*(one.get(k) for k in ("stop", "kids", "told_early", "opens", "me")), (one.get("weak") or {}).get("place")) if x] if given and read else []
    lines, named, free = _named(one, text) if read else ([], {}, []); before, kept = "", read
    if given and not (spots or named or free): lines = []      # he named no place: not a letter is changed
    def anew(key, by, said, named, free):
        """One mend of the places the listener `by` named; the story as it was where nothing of the answer can stand."""
        wide = bool(named or free); past = _past(getattr(purse, "ep", "")) if S("SPOKEN_SLOP_ON", bool) and not book.has(key) else []; heard_ = [] if given else (_again(text, past) + _machine(text))[:MACHINE_MOST]      # K40: named to a mend that runs anyway; never a call of their own, never a refusal
        if stumbled and not (book.has("telling_anew") or book.has("telling_anew2")) and (noted := stumbled()): said = [*said, STUMBLED, *(f"- {x}" for x in noted)]      # K84: into the first mend bought, no call of its own for the teller
        said = "\n".join(said) + f"\nBecause: {by['why']}\nWhat he has to know now: {by['know']}\n\n{_room(text)}" + ("\n\n" + "\n".join([MACHINE_SAID, *(f"- '{what}' in: {sentence}" for what, sentence in heard_)]) if heard_ else "") + _endings(past)
        book.get(key + "_heard", purse, lambda: [list(x) for x in heard_]); heard_ = [tuple(x) for x in book.get(key + "_heard", purse, None)]
        got = book.get(key, purse, lambda: _ask(purse, ask, "telling_mend", MEND + MEND_STRETCHES if wide else MEND, f"{said}\n\nTHE STORY\n{text}", _read_anew if wide else _read_mend))
        if given and got:      # one passage of a story that came ready: nothing beside the place he named
            at = {_at(x, _stretches(text)) for x in spots} - {0}
            if wide or not at or min(abs(_at(got.get("old"), _stretches(text)) - k) for k in at) > 1: got = dict(got, old="", new="")
        new = _plainer(_mended(_anew(text, got, _one_free(got, named, free)) if wide and got else text, got if got and got.get("old") else None), got, heard_)
        if WC.hard({"title": "", "beats": [{"line": x} for x in _sentences(new)]}): log("comic writing: the place told anew holds a forbidden word: the telling stays as it was", "WARN", purse.ep); return text
        return new
    if S("SPOKEN_SLOP_ON", bool):
        from whatifs import decided as DEC
        DEC.mark("SPOKEN_SLOP_ON", getattr(purse, "ep", ""))
    if n_heard := len(_machine(text)): log(f"comic writing: {n_heard} turn(s) of the told story sound like a machine", "INFO", purse.ep)
    if lines:
        of = _backed(read, _stretches(text))
        FT.refused("telling", f"a listener wanted to stop there: {of['why']}" if of["stop"] else "a listener " + NOES[no[0]] if no else "a listener of 25 found it made for children" if of.get("kids") else "it stopped being the listener's own story" if of.get("me") else f"{len(of['stretches'])} stretch(es) of half a minute did not hold a listener" if of.get("stretches") else "the title had not come true in the first half minute" if _late(of) else "a place was weaker than our best story" if (of.get("weak") or {}).get("felt") else "the opening or the end gave a listener the wrong thing" if of.get("opens") or of.get("told_early") else "no great turn surprised the listener", purse.ep)
        before = text
        try: text = anew("telling_anew", read, lines, named, free)
        except CW.Held as e:
            if not given: raise
            log(f"comic writing: what the listener named in the story that came ready is not told anew ({scrub(e)[:80]}): it stands", "WARN", purse.ep)
        if before == text: before = ""
    if (who and before or no or named or free or (_backed(read, _stretches(text)) or {}).get("me")) and (not given or before) and (book.has("telling_read2") or not book.has("told_act1")):      # RULES 49, THE GATE OF THE STORY: a second listener, who knows nothing of the first
        try: second, text2, chose = hear("telling_read2", before)
        except CW.Held as e: second, text2, chose = "", text, False; log(f"comic writing: no second listener ({scrub(e)[:80]}): the film goes on", "WARN", purse.ep)
        _counted(book, purse, "judged_listener2", second)
        if not given and "clear" in no and "clear" in _noes(second) and not book.has("told_act1") and not BR.advice("listener:clear"):      # nobody can follow it, also after its mend: the one no that lays a story aside; an opinion (he would not stay, a stretch gave him nothing new, it was not his story) never does
            FT.refused("telling", "two listeners: " + NOES["clear"], purse.ep, "fallback"); raise CW.Held(f"the story does not hold its listener: two in a row {NOES['clear']} ({second['why'][:120]})")
        short = lambda d: ("clear" in _noes(d), "stay" in _noes(d), len(d.get("stretches") or {}) + _late(d))
        if not second and before: book.get("unjudged", purse, lambda: "the mended story: no second listener answered"); text = before if given else text
        elif second and before and not chose and (given or short(second) > short(read)):      # he did not say which way he took: the better of the two tellings is kept by the listeners' own answers, else the new one; of a story that came ready its own
            text = before; log("comic writing: the listener held on to the first telling better than to the one told anew: the first is kept", "WARN", purse.ep)
        elif second:
            text, kept = text2, second; lines, named, free = _named(second, text); last = text
            if lines and not given and (book.has("telling_anew2") or not book.has("told_act1")):      # 1 Jan 2027: what the second one names is mended too, once
                try: text = anew("telling_anew2", second, lines, named, free)
                except CW.Held as e: log(f"comic writing: what the second listener named is not told anew ({scrub(e)[:80]}): the story stands", "WARN", purse.ep)      # an extra: it stops no film
            if text != last and who and (book.has("telling_read3") or not book.has("told_act1")):      # ... and heard once more, both ways, so that somebody has heard the whole story that is filmed. He mends nothing any more
                try: third, text, chose = hear("telling_read3", last)
                except CW.Held as e: third, chose = "", False; log(f"comic writing: nobody hears the last mend ({scrub(e)[:80]})", "WARN", purse.ep)
                if third and (chose or short(third) <= short(second)): kept = third
                else: text = last; log("comic writing: the last mend was not heard to be better: the story before it is kept", "WARN", purse.ep)
    if (n := score(kept)) is not None: book.get("listener", purse, lambda: n)
    elif who: book.get("unjudged", purse, lambda: "the told story: no listener answered")
    if not early: text = openings(idea, spine, text, purse, ask, book, eid)
    CW._quiet(text)
    return text

# ------------------------------------------------------------------ K41b: several openings, the best one stays
def _cut_passage(text):
    """(the sentences up to about second OPENING_S, everything after them as it stands)."""
    words, end = 0, 0
    for m in re.finditer(r"[^.!?\u2026]*[.!?\u2026]+[\"')\u201d\u2019]*\s*|[^.!?\u2026]+$", str(text)):
        end = m.end(); words += len(m.group().split())
        if words >= OPENING_S * CW.WPS: break
    return str(text)[:end].strip(), str(text)[end:].strip()

def _fits(opening, first, rest):
    """An opening may stand: about as long as the first, no forbidden word, and the film keeps its length."""
    n, was, after = len(opening.split()), len(first.split()), len(rest.split())
    if not opening or not _ends(opening.rstrip('"')) or not was // 2 <= n <= was * 4 // 3 + 4: return False
    if not min(was + after, least_words()) <= n + after <= max(was + after, too_long_words()): return False
    return not WC.hard({"title": "", "beats": [{"line": x} for x in _sentences(opening)]})

def _most(purse, step, system, prompt):
    """The most one of the two calls can cost: its order as it goes out, its longest answer and its thinking room."""
    sent = system if step in CW.DIR.BLIND else CW.DIR.head(system)
    sent = TK.for_step(sent, step, purse.film, prompt)
    return CW.price(CW.ROLE[step][0], (CW._in(sent, prompt), CW.ANSWER_MOST[step] + CW.ROOMS[step]))

def _once(purse, ask, step, system, prompt):
    """One paid ask, never a second one: {} when it cannot be had or read. A batch still out and a service that is away pass up, as everywhere."""
    from whatifs import models as M
    try:
        got = purse.call(ask, step, system, prompt)
        return CW._json(got) if got is not None else {}
    except (M.BatchLater, CW.Away): raise
    except Exception as e:
        log(f"comic writing: {step} could not be read: the opening stays as it was ({scrub(e)[:100]})", "WARN", purse.ep); return {}

def _stays(said, five):
    """(the beginning he stays at, the place he gives each) of one answer; (None, {}) = it cannot be read, {} = it names no whole order."""
    n = said.get("stay") if isinstance(said, dict) else None
    if not str(n).strip().isdigit() or not 1 <= int(n) <= len(five): return None, {}
    order = [int(x) for x in said["order"] if str(x).strip().isdigit()] if isinstance(said.get("order"), list) else []
    return five[int(n) - 1], {five[x - 1]: k for k, x in enumerate(order)} if sorted(order) == list(range(1, len(five) + 1)) and order[0] == int(n) else {}

def _both(one, two, mine, told):
    """Of two hearings of the same beginnings in opposite orders: the one he stays at both times; else the best of both places added up, a draw going to the first of `mine`. On any doubt `told`, the telling's own: no second answer, no whole order,
    or all of them equal (he loves a place in the list, not a beginning)."""
    (a, pa), (b, pb) = one, two
    if a == b: return a or told
    if not (a and b and pa and pb): return told
    sums = {o: pa[o] + pb[o] for o in mine}; return min(mine, key=sums.get) if len(set(sums.values())) > 1 else told

def _first_rules(opening, rest):
    """What of the rules of the first seconds (clickrules.first_faults) the words of this opening break: until now a note after the film was finished."""
    from whatifs import clickrules as CK
    lines = [{"say": x} for x in _sentences(f"{opening} {rest}")[:40]]
    try: return [f.split(": ", 1)[-1] for f in CK.first_faults(lines, CW.estimate(lines))]
    except Exception as e: log(f"comic writing: the rules of the first seconds could not be read ({scrub(e)[:80]})", "WARN"); return []

def openings(idea, spine, text, purse, ask, book, eid=""):
    """Four other first passages that lead into the same second one; a listener who has read only the five and the title says where he stays, and hears them once more the other way round, for a place in a list is no reason.
    The one that wins both times stands, else the one better placed in both together (_both); on any doubt the telling is as it was."""
    if not S("OPENINGS_ON", bool) or not CW.painted_told() or book.has("told_act1") and not (book.has("openings_pick") or book.has("openings_second")): return text
    first, rest = _cut_passage(text)
    if not rest: return text
    title = " ".join(str(idea.get("title") or "").split()); picture = " ".join(str(spine.get("first") or "").split())
    system = "\n\n".join(x for x in (law(), TK.note(idea), OPENINGS) if x); broken = _first_rules(first, rest); lawful = book.get("openings_law", purse, lambda: not book.has("openings"))      # a list already written keeps its order
    prompt = "\n\n".join(x for x in (f"TITLE\n{title}", f"THE FILM'S FIRST PICTURE\n{picture}" if picture else "", f"THE FIRST PASSAGE\n{first}", f"THE PASSAGE THAT FOLLOWS (stays word for word)\n{_cut_passage(rest)[0]}", "THE FIRST PASSAGE BREAKS THIS, yours never do:\n" + "\n".join(f"- {f}" for f in broken) if broken and lawful else "", _reels_said()) if x)

    from whatifs import tellexample as EX
    best = EX.measure(eid); beside = "\n\n".join(x for x in (f"THE MEASURE: how our best told story begins (never one of the choices)\n{_cut_passage(best)[0]}" if best else "", f"WHAT FOLLOWS EACH OF THEM\n{_cut_passage(rest)[0]}") if x)

    def write():
        from whatifs import governor as G
        likely = f"TITLE\n{title}\n\n{beside}\n\n" + "\n".join(f"{n}. {first}" for n in range(1, 6))
        most = _most(purse, "openings", system, prompt) + _most(purse, "openings_pick", LISTEN, likely)
        ok, why = G.extras_allowed(most, "film", str(purse.ep))
        if most > CW.OPENINGS_MOST_INR or not ok:
            log(f"comic writing: no other openings: the two calls could cost Rs {most:.1f} (at most Rs {CW.OPENINGS_MOST_INR:.0f}){'' if ok else ', ' + why}", "INFO", purse.ep); return []
        got = _once(purse, ask, "openings", system, prompt)
        rows = got.get("openings") if isinstance(got, dict) else None
        return [o for o in (" ".join(str(x or "").split()) for x in (rows if isinstance(rows, list) else [])[:4]) if _fits(o, first, rest)]

    begun = book.get("openings_from", purse, lambda: 0.0 if book.has("openings") else float(purse.spent(purse.ep) or 0))      # what the film had cost before them
    others = book.get("openings", purse, write)
    if not others: return text
    if not book.has("openings_pick"):      # 2 Jan 2027: heard in both orders. The telling's own beginning stands in the middle of both, so that who loves a middle changes nothing
        rest_ = sorted((o for o in dict.fromkeys(others) if o != first), key=lambda o: hashlib.sha1(f"{title}|{o}".encode()).hexdigest()); five = rest_[:len(rest_) // 2] + [first] + rest_[len(rest_) // 2:]
        said = {}
        def hear(key, row, again=False):
            asked = f"TITLE\n{title}\n\n{beside}\n\nTHE BEGINNINGS\n" + "\n".join(f"{n}. {o}" for n, o in enumerate(row, 1))
            def once():
                if again:      # the three calls together stay under the one sum of the two: what is left of it after what they really cost
                    from whatifs import governor as G
                    need = _most(purse, "openings_pick", LISTEN, asked); ok, why = G.extras_allowed(need, "film", str(purse.ep))
                    if float(purse.spent(purse.ep) or 0) - begun + need > CW.OPENINGS_MOST_INR or not ok: log(f"comic writing: the openings are not heard the other way round: no room for it{'' if ok else ', ' + why}", "INFO", purse.ep); return {}
                return _once(purse, ask, "openings_pick", LISTEN, asked)
            said[key] = book.get(key, purse, once); return _stays(said[key], row)
        one = hear("openings_first", five)
        if one[0] is None: return text
        best = _both(one, hear("openings_second", five[::-1], True), sorted(dict.fromkeys([first] + others), key=lambda o: lawful and bool(_first_rules(o, rest))), first)      # a draw goes to one that keeps the rules of the first seconds
        if best == first: return text
        log(f"comic writing: another opening keeps the listener, heard in both orders ({' '.join(str(said['openings_first'].get('why') or '').split())[:120]})", "INFO", purse.ep)
        return f"{best} {rest}"
    five = sorted(dict.fromkeys([first] + others), key=lambda o: (lawful and bool(_first_rules(o, rest)), hashlib.sha1(f"{title}|{o}".encode()).hexdigest()))      # those that keep the rules of the first seconds stand first; else in no order: the old one has no place of its own
    asked = f"TITLE\n{title}\n\n{beside}\n\nTHE BEGINNINGS\n" + "\n".join(f"{n}. {o}" for n, o in enumerate(five, 1))
    said = book.get("openings_pick", purse, lambda: _once(purse, ask, "openings_pick", LISTEN, asked))
    n = said.get("stay") if isinstance(said, dict) else None
    if not str(n).strip().isdigit() or not 1 <= int(n) <= len(five): return text
    best = five[int(n) - 1]
    if best == first: return text
    log(f"comic writing: another opening keeps the listener ({' '.join(str(said.get('why') or '').split())[:120]})", "INFO", purse.ep)
    return f"{best} {rest}"

def _spoken(lines): return [k for k, l in enumerate(lines) if CW.silent_s(l) is None]

def faults(telling, lines):
    """[what the paper did to the words] ([] = every word of the telling stands in it once and none is changed)."""
    a = [t for t in _tokens(telling) if _n(t)]; b = [t for k in _spoken(lines) for t in _tokens(lines[k]["say"]) if _n(t)]
    lost, added = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [_n(t) for t in a], [_n(t) for t in b], autojunk=False).get_opcodes():
        if tag in ("delete", "replace"): lost.append(" ".join(a[i1:i2]))
        if tag in ("insert", "replace"): added.append(" ".join(b[j1:j2]))
    return [f"words of the telling lost: '{x}'" for x in lost] + [f"words that are not of the telling: '{x}'" for x in added]

def _fit(telling, lines):
    """(the lines with the telling's own words divided among them as the paper divided them, the old number of each)."""
    spoken = _spoken(lines); P = [(_n(t), k) for k in spoken for t in _tokens(lines[k]["say"]) if _n(t)]
    toks = _tokens(telling); T = [_n(t) for t in toks]; own = [None] * len(T)
    if not P: raise ValueError("the paper holds no word")
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, T, [p[0] for p in P], autojunk=False).get_opcodes():
        if tag == "equal" or tag == "replace":
            for n in range(i2 - i1): own[i1 + n] = P[min(j2 - 1, j1 + n * (j2 - j1) // (i2 - i1))][1]
    last = next((o for o in own if o is not None), spoken[0])
    for i, o in enumerate(own):
        if o is not None and T[i]: last = max(last, o)
        own[i] = last
    said = {}
    for t, k in zip(toks, own): said.setdefault(k, []).append(t)
    out, was = [], []
    for k, l in enumerate(lines):
        if k in spoken:
            if k not in said: continue
            l = {x: v for x, v in l.items() if x != "goes_on"}; l["say"] = " ".join(said[k])
            if not _ends(l["say"]): l["goes_on"] = True
        out.append(l); was.append(k)
    return out, was

def fit(telling, lines): return _fit(telling, lines)[0]

def _put_right(d):
    """RULES 44: a fault of form in a line of the paper (a joke kind nobody knows, a picture told too long, no place, no words) never asks a whole act anew: it is put right here; a word lost with a line comes back by _fit."""
    if not isinstance(d, dict) or not isinstance(d.get("lines"), list): return d
    out, place, at = [], "", {}
    for i, l in enumerate(d["lines"]):
        if not isinstance(l, dict) or not str(l.get("say") or "").strip(): at[i] = max(0, len(out) - 1); continue
        l = dict(l); at[i] = len(out)
        if CW._int(l.get("joke")) not in (0, *CW.JOKE_KINDS): l["joke"] = 0
        seen = str(l.get("seen") or "").split()
        if len(seen) > CW.SEEN_MOST: l["seen"] = " ".join(seen[:CW.SEEN_MOST])
        place = l["place"] = " ".join(str(l.get("place") or "").split()) or place or "here"
        out.append(l)
    ch = [dict(c, line=at.get(CW._int(c.get("line")), 0)) for c in d.get("chapters") or [] if isinstance(c, dict) and str(c.get("name") or "").strip()] if isinstance(d.get("chapters"), list) else []
    return dict(d, lines=out, chapters=ch)

def _read_divided(d):
    got = CW.read_act(_put_right(d))
    if not any(_n(got["lines"][k]["say"]) for k in _spoken(got["lines"])): raise ValueError("no line holds a word of the story")
    return got

def acts(telling):
    """The telling in three runs of whole sentences of about the same length."""
    said = _sentences(telling); total = sum(len(s.split()) for s in said); out, n = [[], [], []], 0
    for s in said: out[min(2, int((n + len(s.split()) / 2) * 3 / max(1, total)))].append(s); n += len(s.split())
    return [" ".join(a) for a in out]

def paper(telling, spine, purse, ask, book):
    """(lines, chapters): the paper with its shots, which only divides the telling's words. A word the writer lost or changed is put back by code (a note, no second call)."""
    from whatifs import linecut as LC
    if got := LC.paper(telling, spine, purse, ask, book): return got
    lines, chapters, prev = [], [], []
    for a, words in enumerate(acts(telling)):
        if not words: continue
        step = DIVIDE % (a + 1) + CW.LINE_FORM + "\n" + CW.sounds_order()
        try:
            from whatifs import masters as MA
            if MA.on(): step = CW._prompt(MA.book("VOICE"), step)
        except Exception: pass
        if kind := TK.note(spine) or TK.one(spine): step = CW._prompt(kind, step)
        before = CW._prompt("THE ACT BEFORE\n" + json.dumps([{k: l[k] for k in ("say", "who", "seen", "place") if k in l} for l in prev]), "PLANTED, NOT YET PAID: " + (", ".join(CW.open_plants(lines)) or "none")) if prev else ""
        prompt = CW._prompt("THE SPINE\n" + json.dumps({k: v for k, v in spine.items() if k not in ("telling", "reels")}), before, "THE WORDS OF THIS ACT\n" + words, "Divide exactly these words.")
        got = book.get(f"told_act{a + 1}", purse, lambda: CW.ask_read(purse, ask, "words", CW._system(step, power=CW._power_film(spine)), prompt, _read_divided))
        for f in faults(words, got["lines"])[:3]: log(f"comic writing: act {a + 1}: {f[:80]}: code puts the telling's words back", "WARN", purse.ep)
        mine, was = _fit(words, got["lines"])
        chapters += [dict(c, line=len(lines) + next((i for i, k in enumerate(was) if k >= c["line"]), len(was) - 1)) for c in got["chapters"]]; lines += mine; prev = mine
    return lines, chapters

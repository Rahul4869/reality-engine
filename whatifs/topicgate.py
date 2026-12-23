"""The topic gate: one judge of a topic and of the first words spoken, before any voice is paid, and the run that proves it. See docs/CURRENT/SYSTEM.md."""
# JOB 30 E9 (STAGE 1 D-TG; the desk's papers DUET/STAGE1/DTG_PAPERS.md; job 26's T13 interface). This module holds
#  - THE CARD     (card): the title; the first 20 words spoken, lower case, no punctuation, numbers as words; the family. ONE form for every topic.
#  - STEP 0       (step0), code and free: a gate only where every real hit line passes (the first sentence is at most 20 words), our own rules (the
#    stay-away list, English only) and the title study's counted rules as a SCORE (title_score: the no-model baseline). The design's "no ? in a title"
#    is NOT a gate here: it is not among the papers' step-0 gates, and the title arms (SHORT_TITLE_ARMS) still write question titles - said for the desk.
#  - STEP 1       (judge): a model in a fresh context, twice, reads OUR card alone - with a line he rejected beside it in every call - and answers the
#    tests below one by one. The card passes at the pass mark in BOTH runs and above the rejected line. STEP 2: the claim of the first sentence is
#    checked against a source by a second model; a miss fails.
#  - THE RUN      (calibrate): 15 same-channel title pairs, read by public id at run time and never stored - only scores. Below any mark the gate
#    is VOID: nothing is banked, and the door does not ask it until it has passed once (D5). The first-sentence half needs others' first words,
#    which are never sent or stored: NOT YET PROVEN, and the row says so.
#  - ADVISORY UNTIL PROVEN (JOB 34 Z7, the desk on 19 Dec 2026): until a proving run has passed the gate HOLDS NOTHING AND PASSES NOTHING - not at
#    the pick, not before a voice. What step 0 would say is written once as its word (a row with status "advice"); no row says pass or fail.
#  - THE VOICED LINE IS THE JUDGED LINE (fingerprint, voice_guard): a rewrite of one of the first 20 words goes back through the judge; at the voice
#    step a line that was not judged buys nothing.
# Nothing of anyone else's is sent by the daily judge. The words of the stay-away list, the tests' wording and the pass mark are this module's own
# (the papers give the categories and the rules, not these): each is said in the job's report for the desk. The run's money bound is NOT this
# module's (JOB 34 Z7): the proving run asks the money door for the proving runs' one bound (filmjudge.run_bound) and holds to what it is given.
from __future__ import annotations
import hashlib, json, os, re, sys, time
from whatifs.core import S, log, iso, store, FAKE, scrub, cost_mark

STAGE, CALIBRATED, VERDICT, CALIB_ID = "topic_gate", "calibrated", "verdict", "TOPIC-GATE"
WORDS = 20                 # the card's first words; and step 0's gate: the first sentence is at most this many words (the 22 real lines: 5 to about 20)
RUNS = 2                   # a model in a fresh context, TWICE: a pass needs both
TRIES = 2                  # a call in which the model passes the rejected line (or cannot be read) is void and is repeated once
PASS_MARK = 6              # yeses of the len(TESTS) a card needs in each run
PICK_MOST = 3              # the most bench premises one pick has judged for money before it gives up (the next pick goes on)
JUDGE_ROLE = "board_g"     # the Board's own strong chain of one family - a role, never a model name; the key calibrate.yml already holds
CLAIM_ROLE = "board_c"     # step 2's second model: the other family
ANSWER_TOK = 1200
EST_INR = 2.0              # the papers' own estimate for both runs of one candidate ("about Rs 1-2"; INFERRED from token prices, no call was made)
CLOCK_STOP_S = 8 * 60      # the proving run starts no call this long after it began: the film judge's run follows it in the same job
COST_MARK = "advisor:topic_gate"       # the proving run's cost rows carry a GROWTH_ITEMS prefix, as the film judge's do
ADVICE = "advice"          # JOB 34 Z7: the gate's only word while it is not proven - it is no pass, no fail and no void, and no caller holds or passes on it
NO_MONEY, NO_TITLES = "the money door said no", "the titles could not be read"      # a run that ends so has looked at nothing: status void, never a fail
UNPROVEN = "step 0 found nothing against it; the gate is not proven yet, so the model was not asked and nothing is passed"
LEAVE_OUT = ("compilation", "casefiles")

# RJ's tests 1 to 5 and the opening rules of the design's 4.1, one by one; RJ's sixth ("it ranks above R1-R3") is the rejected line in every call.
TESTS = (
    ("picture", "ONE scenario the eye can picture in a third of a second: one subject, one place, no second comparison."),
    ("stakes", "It holds stakes for the viewer: a fear, a wish or a memory the viewer already has."),
    ("answer_first", "The surprising answer or the stake is already in the first words (with no first words on the card: in the title)."),
    ("right", "As far as you can tell, what it states is physically and factually right (the imagined scenario itself is not a claim)."),
    ("own_words", "It reads as its own premise in its own words: not the wording of a well-known Short, not a mash of two."),
    ("spoken", "Read aloud once, a person would say it to a friend; it does not sound written by a machine."),
    ("aimed", "It is aimed at the viewer - what happens to YOU or to your world - not a fact told about something far away."),
    ("fresh", "It is not a worn form: not a plain fact statement, a quiz question or a dare that viewers have scrolled past many times."),
)
# R1-R3: the lines he rejected (ours). Each must FAIL every version of the judge; one of them is beside the card in every call.
REJECTED = ("Every night the Moon comes ten times closer. Night one.",
            "There's a T. rex in aisle five. Don't run.",
            "This black hole weighs as much as Everest. It's in your sink.")
# The 15 usable same-channel pairs (hit id, flop id): public YouTube ids only, as the papers list them. Their titles are read at run time and never kept.
PAIRS = (("dyicAM9Yhgg", "DnqLAdWjuHk"), ("yFdXrZv39fs", "BbStoeSCZoM"), ("Z2fbxKC-H5o", "75TcCfdIseo"), ("j6OX1lXh3kw", "5mpRyuR2YFM"), ("H0vF0z8c6LM", "30Sd9ZW-9wM"),
         ("yqHUi3iHDEA", "vdbvm_DSba0"), ("F52q3YmVZMg", "d4TVSwPyadY"), ("_CZc2rhQwZw", "dniiX9rfHPE"), ("iFm7onlpA8U", "l6kdvBIOF1c"), ("GNI6NRZRIes", "0l8zO2g9Fyc"),
         ("YM9hir6xUbQ", "i3E3At0F7-0"), ("Heq_ToqeiQ0", "D0llEV_Uc3I"), ("UPNdGw4Gy6c", "dn4OzuR99gU"), ("9_WNQtFkz3U", "oPq5RkDFmYA"), ("6O3Rk9aqxAo", "3W_9GI5R0rg"))
BAR = {"pairs": 12, "agree": 0.9}      # the hit above its flop in at least 12 of the 15 (a tie against) AND in more pairs than the code score; two runs agree on 9 cards in 10

_BODY = r"(skin|flesh|bones?|skull|eyes?|eyeballs?|lungs?|organs?|blood|guts|limbs?|fingers?|teeth|brain|heart|spine)"
_HURT = (r"(melt(s|ed|ing)?|boil(s|ed|ing)?|burst(s|ing)?|explod(e|es|ed|ing)|shatter(s|ed|ing)?|snap(s|ped|ping)?|rip(s|ped|ping)?|tear(s|ing)?|torn|crush(es|ed|ing)?"
         r"|dissolv(e|es|ed|ing)|rot(s|ted|ting)?|peel(s|ed|ing)?|bleed(s|ing)?|break(s|ing)?|broken?|pop(s|ped|ping)?)")
STAY_AWAY = (          # OUR OWN choices (the design's 4.1), never taken from the tops: the categories are the desk's, the words are this list's
    ("body damage", rf"\b{_BODY}(?: \w+){{0,2}} {_HURT}\b|\b{_HURT}(?: \w+){{0,2}} (your|his|her|their) {_BODY}\b|\b(decapitat\w*|dismember\w*|amputat\w*|disembowel\w*)\b"),
    ("named cities", r"\b(new york|los angeles|chicago|london|paris|tokyo|mumbai|delhi|beijing|shanghai|moscow|dubai|sydney|berlin|rome|las vegas|san francisco|hong kong|singapore|istanbul|cairo|mexico city|toronto|bangalore|kolkata|chennai)\b"),
    ("real tragedies", r"\b(titanic|9/11|september 11|chernobyl|hiroshima|nagasaki|holocaust|pompeii|fukushima|hindenburg|covid|world war)\b"),
    ("dares", r"\b(i dare you|dare you to|try this at home|challenge you to|bet you can'?t)\b"),
    ("others' characters", r"\b(spider-?man|batman|superman|iron man|hulk|thanos|godzilla|pikachu|pokemon|mario|sonic|goku|naruto|shrek|mickey mouse|darth vader|spongebob|peppa pig)\b"),
    ("Roblox", r"\broblox\b"),
)
# The title study's counted rules (delta inside channels): a SCORE, never a gate - ten real hit titles are plain fact statements.
_WHAT_IF = r"\bwhat if\b"
_SIZE = (r"\b(the size of|as (big|small|tall|heavy|wide|long|large|deep|hot|cold|fast|bright|loud) as|(bigger|smaller|taller|heavier|wider|longer|larger|deeper|hotter|colder|faster|brighter|louder) than"
         r"|times (bigger|smaller|taller|heavier|larger|hotter|faster|brighter)|weighs? as much as|size comparison|compared to|vs)\b")
_QUIZ = r"^(can you|could you|do you know|did you know|guess|which|who|how many|name the|quiz)\b|\?\s*(#\w+\s*)*$"
_FACT_VERB = r"\b(is|are|was|were|has|have|had|can|cannot|can't|does|do|will|isn't|aren't)\b"
RULES = {"fact": -0.31, "what_if": 0.23, "size": 0.24, "quiz": -0.13, "hashtag": -0.13}
LINE_RULES = {"you": 0.2, "ends_early": 0.1, "spoken_what_if": -0.2}      # the 22 real first sentences: "you" in 14, ended by 3.6 s in 12, no spoken "What if" in the top 10 - scores
EARLY_WORDS = 10           # a sentence that ends by 3.6 s at the tops' 2.7 to 3.15 words a second

SYSTEM = "You judge the topic and the first words of vertical Shorts for a stranger scrolling on a phone. Reply with the JSON only."
QUESTION = ("Below are cards. Each card is one Short: its title, the first words spoken in it (lower case, no punctuation; empty when not known) and its family. "
            "Judge each card on its own, as a stranger who has never seen the channel. For each card answer every test with yes or no only, and give one reason in at most 20 words.\n"
            "THE TESTS\n" + "\n".join(f"{k}: {q}" for k, q in TESTS) + "\n"
            'Answer ONLY with this JSON: {"cards": [{"id": "A", ' + ", ".join(f'"{k}": "yes|no"' for k, _ in TESTS) + ', "why": "..."}, {"id": "B", ...}]}\n'
            "THE CARDS\n")
CLAIM_SYSTEM = "You check one claim against a source you find. Reply with the JSON only."
CLAIM_Q = ("A what-if Short opens with the words below. The imagined scenario itself is NOT the claim. Check every fact, number and physical consequence the words state "
           'against a source you find. Answer ONLY with this JSON: {"right": "yes|no", "source": "where it is stated; or: no fact stated", "why": "one reason, at most 20 words"}\n'
           "TITLE: ")


class Mismatch(RuntimeError):
    """The line about to be voiced is not the line the gate judged and passed for this Short: no voice is bought."""


# ---- THE CARD ---------------------------------------------------------------------------------------------------------------------------------------
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()

def _say(n):
    if n < 20: return [_ONES[n]]
    if n < 100: return [_TENS[n // 10 - 2]] + ([_ONES[n % 10]] if n % 10 else [])
    if n < 1000: return [_ONES[n // 100], "hundred"] + (_say(n % 100) if n % 100 else [])
    for size, name in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size: return _say(n // size) + [name] + (_say(n % size) if n % size else [])

def spoken(text):
    """The words as they are spoken: lower case, no punctuation, numbers written as words."""
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", str(text or "").lower().replace("\u2019", "'")); out = []
    for tok in re.findall(r"\d+(?:\.\d+)?|[a-z]+(?:'[a-z]+)*", t):
        if tok[0].isdigit():
            whole, _, frac = tok.partition(".")
            out += _say(int(whole)) + (["point"] + [_ONES[int(d)] for d in frac] if frac else [])
        else: out.append(tok.replace("'", ""))
    return out

def first_sentence(line):
    """The line up to the first full stop, "!" or "?" that ends a sentence (the dot of an initial, as in "T. rex", does not)."""
    s = str(line or "").strip()
    for m in re.finditer(r"[.!?]+(?=\s|$)", s):
        before = (s[:m.start()].split() or [""])[-1]
        if m.group()[0] == "." and len(before) == 1 and before.isalpha(): continue
        return s[:m.end()]
    return s

def first20(line): return " ".join(spoken(line)[:WORDS])

def fingerprint(line):
    """12 hex digits of the first 20 words as the card holds them: what is voiced is compared with what was judged by this alone."""
    return hashlib.sha1(first20(line).encode()).hexdigest()[:12]

def card(title, first_line, family):
    """THE ONE CARD FORM: no address, no channel, no view count, no mark of whose it is."""
    return {"title": " ".join(str(title or "").split()), "first20": first20(first_line), "family": str(family or "").strip()}

def pid(premise):
    """A premise's id on the ledger: "P:" + 10 hex digits of the premise as written, lower case, single spaces."""
    return "P:" + hashlib.sha1(" ".join(str(premise or "").lower().split()).encode()).hexdigest()[:10]


# ---- STEP 0: CODE, FREE -----------------------------------------------------------------------------------------------------------------------------
def title_score(title):
    """The no-model baseline: the title study's four counted rules and the hashtag, as their measured differences inside channels."""
    t = " ".join(str(title or "").lower().split()); what_if = bool(re.search(_WHAT_IF, t)); size = bool(re.search(_SIZE, t))
    quiz = not what_if and bool(re.search(_QUIZ, t)); fact = not (what_if or size or quiz) and bool(re.search(_FACT_VERB, t))
    return round(sum(RULES[k] for k, on in (("what_if", what_if), ("size", size), ("quiz", quiz), ("fact", fact), ("hashtag", "#" in t)) if on), 2)

def line_score(first_line):
    """What the 22 real first sentences measure, as a score and never a gate: "you" or "your" inside the first 10 words; the sentence over by 3.6 s;
    a spoken "What if" first scored down."""
    w = spoken(first_sentence(first_line))
    if not w: return 0.0
    return round(sum(LINE_RULES[k] for k, on in (("you", any(x in ("you", "your", "youre", "youll", "youve") for x in w[:EARLY_WORDS])),
                                                  ("ends_early", len(w) <= EARLY_WORDS), ("spoken_what_if", w[:2] == ["what", "if"])) if on), 2)

def step0(title, first_line="", premise=""):
    """(why, score): why "" = every gate passed. Never pays."""
    title, first_line, premise = str(title or ""), str(first_line or ""), str(premise or "")
    score = round(title_score(title) + line_score(first_line), 2)
    n = len(spoken(first_sentence(first_line)))
    if n > WORDS: return f"the first sentence has {n} words, more than the {WORDS} every real hit line stays inside", score
    if any(ch.isalpha() and ord(ch) > 0x24f for ch in title + first_line): return "the card is not in English", score
    text = " ".join((title + " . " + first_line + " . " + premise).lower().replace("\u2019", "'").split())
    for name, rx in STAY_AWAY:
        if re.search(rx, text): return f"our stay-away list: {name}", score
    return "", score


# ---- THE LEDGER -------------------------------------------------------------------------------------------------------------------------------------
def _ev(r):
    try: return json.loads(r.get("evidence") or "{}")
    except Exception: return {}

def _rows(feature, episode_id=None):
    return [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and r.get("feature") == feature and (episode_id is None or r.get("episode_id") == episode_id)]

def _put(p, status, ev):
    row = {"ts": iso(), "episode_id": p, "stage": STAGE, "feature": VERDICT, "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row

def _model():
    from whatifs import models as M
    try: return str(M.model(JUDGE_ROLE) or "")
    except Exception: return ""

def version():
    """12 hex digits of everything that makes the judge THIS judge: the tests, the question, the pass mark, the rejected lines, the pairs, the bar, the
    code rules, the role and the model behind it. A change of any is unproven."""
    body = json.dumps([TESTS, SYSTEM, QUESTION, PASS_MARK, RUNS, TRIES, REJECTED, PAIRS, BAR, RULES, WORDS, JUDGE_ROLE, _model(), ANSWER_TOK], sort_keys=True).encode()
    return hashlib.sha256(body).hexdigest()[:12]

def proven():
    """True once a proving run has passed, whatever came after (in_force() says whether it holds now)."""
    return any(str(r.get("status") or "").strip().lower() == "pass" for r in _rows(CALIBRATED))

def asked_model():
    """The model that really answers for JUDGE_ROLE: the first of its chain (models.CHAINS), the film judge's own. Desk, 22 Dec (A2): the version cannot name it - JUDGE_ROLE has no
    row of its own on tab Models, so _model() is "" - and it stays so (naming it now would move the version its last proof was made under): each row names it instead."""
    from whatifs import models as M
    try: return str(M.model(JUDGE_ROLE) or M.model(M.CHAINS[JUDGE_ROLE][0][1]) or "")
    except Exception: return ""

def rows_of(mid):
    """The proving runs' rows for this model, in the order written: those that name it - a candidate's too, once it is the model in use (reproof) - and those from before a row
    named its model."""
    from whatifs import reproof as RP
    return [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE and str(_ev(r).get("model") or "") in ("", mid)
            and (r.get("feature") == CALIBRATED or (r.get("feature") == CALIBRATED + RP.CAND and _ev(r).get("model")))]

def judged(r):
    """Did this run judge the gate? The money door's no and an hour without titles are none (status void; before 22 Dec 2026 both were written as a fail)."""
    return str(r.get("status") or "").strip().lower() in ("pass", "fail") and str(_ev(r).get("why") or "") not in (NO_MONEY, NO_TITLES)

def ready():
    """(ok, why): ok when the newest proving run of the model in use passed, for the judge's current version."""
    mid = asked_model(); rs = [r for r in rows_of(mid) if judged(r)] or [r for r in _rows(CALIBRATED) if judged(r)]
    if not rs: return False, "the topic gate is not calibrated yet"
    if str(rs[-1].get("status") or "").strip().lower() != "pass": return False, "the topic gate's newest calibration did not pass"
    if str(_ev(rs[-1]).get("version") or "") != version(): return False, "the topic gate changed since its last calibration"
    if str(_ev(rs[-1]).get("model") or mid) != mid: return False, "the topic gate was proven on another model than the one in use"
    return True, "the topic gate is calibrated"

def in_force():
    """THE question every caller asks (desk, 22 Dec 2026, A2): does the gate hold and pass topics now? Only while it is ready(). Never proven, or proven once and not ready now (its model
    moved, its pairs are gone, a run did not pass): its word is ADVICE alone, and nothing it says or cannot say stops anything; reproof.tick starts its proof again."""
    return ready()[0]


# ---- STEP 1 AND STEP 2: THE MODEL -------------------------------------------------------------------------------------------------------------------
def _is_rejected(c): return c.get("first20") in {first20(r) for r in REJECTED}

def _fake_answer(c):
    """Offline only: a steady answer that depends on the card alone - no service is asked."""
    k = 1 if _is_rejected(c) else 4 if str(c.get("title") or "").lower().startswith("stand-in flop") else 7
    return {key: i < k for i, (key, _) in enumerate(TESTS)}

def _clean(raw, ids):
    """{card id: {test: True|False}} when every card answers every test yes or no (the first word decides: "Yes - a hand ..." reads yes); else None."""
    try:
        got = {str(c.get("id")): c for c in ((raw if isinstance(raw, list) else raw.get("cards")) or []) if isinstance(c, dict)}; out = {}
        for i in ids:
            out[i] = {}
            for k, _ in TESTS:
                w = re.match(r"[a-z]+", str(got[i].get(k)).strip().lower())
                if not w or w.group() not in ("yes", "no", "true", "false"): return None
                out[i][k] = w.group() in ("yes", "true")
        return out
    except Exception: return None

def _spent_inr():
    from whatifs import models as M
    try: return round(float(M.last_call().get("usd") or 0.0) * S("USD_INR", float), 2)
    except Exception: return 0.0

def _ask(cards, run, episode=None):
    """ONE call in a fresh context: {card id: {test: True|False}}, or None when it failed or cannot be read. `cards` hold id, title, first20, family - no more."""
    if FAKE: return {c["id"]: _fake_answer(c) for c in cards}
    from whatifs import models as M
    body = "\n".join(f'{c["id"]}: title "{c["title"]}"; first words "{c["first20"]}"; family "{c["family"]}"' for c in cards)
    try: raw = M.ask(JUDGE_ROLE, SYSTEM, QUESTION + body, want_json=True, max_tokens=ANSWER_TOK, temperature=0.2, episode=episode)
    except Exception as e:
        log(f"topic gate: a call failed: {scrub(str(e))[:200]}", "WARN", public="topic gate: a call failed (the reason is in the run log)"); return None
    return _clean(raw, [c["id"] for c in cards])

def _claim(c, episode=None):
    """STEP 2: (right, why) - the claim of the first words against a source, by a second model of the other family that searches for it; None = no answer."""
    if FAKE: return True, "offline stand-in"
    from whatifs import models as M
    try: a = M.ask(CLAIM_ROLE, CLAIM_SYSTEM, CLAIM_Q + f'{c["title"]}\nFIRST WORDS: {c["first20"]}', want_json=True, max_tokens=ANSWER_TOK, temperature=0.2, search=True, episode=episode)
    except Exception as e:
        log(f"topic gate: the claim check failed: {scrub(str(e))[:200]}", "WARN", public="topic gate: the claim check failed (the reason is in the run log)"); return None
    w = re.match(r"[a-z]+", str((a or {}).get("right")).strip().lower()) if isinstance(a, dict) else None
    if not w or w.group() not in ("yes", "no"): return None
    if w.group() == "yes" and not str(a.get("source") or "").strip(): return False, "no source was named"
    return w.group() == "yes", str(a.get("why") or a.get("source") or "")[:120]

def _score(c, run, episode=None):
    """One run on one card: (its yeses, the rejected line's yeses), or None = void. The rejected line beside it changes with the card and the run; the two
    are sent in an order the card decides, so the model cannot tell which is which. A call in which the rejected line itself reaches the pass mark is
    void and is repeated (TRIES in all)."""
    h = int(hashlib.sha1(json.dumps(c, sort_keys=True).encode()).hexdigest(), 16)
    anchors = [r for r in REJECTED if first20(r) != c["first20"]]; a = card("", anchors[(h + run) % len(anchors)], "")
    pair = [c, a] if (h >> 8) % 2 == 0 else [a, c]; cards = [dict(x, id=i) for x, i in zip(pair, "AB")]; mine = "A" if pair[0] is c else "B"
    for _ in range(TRIES):
        got = _ask(cards, run, episode)
        if not got: continue
        sc, sa = sum(got[mine].values()), sum(got["B" if mine == "A" else "A"].values())
        if sa >= PASS_MARK: continue
        return sc, sa
    return None

def _run_ok(r): return r is not None and r[0] >= PASS_MARK and r[0] > r[1]

def _after(kind): return "its word only, a long video is not held by it" if kind == "long" else "logged, replaced, never made"

def judge(topic, first_line="", kind="short", title="", family="", episode=None):
    """("pass"|"fail"|"void", why) for a topic (first_line "" = the topic alone) or for the first line about to be voiced. Step 0 always, free. The model
    half only while the gate is in force (D5; in_force); a card judged before, for this version, is never paid twice. Every verdict is a row: Feature_Ledger, stage
    "topic_gate", id "P:" + the premise's sha1 - with the whole judged card of OURS and its fingerprint.
    JOB 34 Z7: UNTIL THE GATE IS PROVEN the answer is (ADVICE, its word) - it holds nothing and passes nothing; what step 0 would hold is written
    once for a card (and once more for another Short) as a row with status "advice", and nothing is written when step 0 has nothing to say."""
    topic, first_line = str(topic or ""), str(first_line or ""); p = pid(topic); fp = fingerprint(first_line) if first_line.strip() else ""
    why0, code = step0(title, first_line, topic); v = version()
    base = dict({"fp": fp, "kind": kind, "code": code, "version": v}, **({"episode": str(episode)} if episode else {}))
    mine = _rows(VERDICT, p)
    last = next((r for r in reversed(mine) if _ev(r).get("fp") == fp and _ev(r).get("version") == v and r.get("status") in ("pass", "fail")), None)
    def again(r):          # the same card as before: its verdict stands, and it is the newest row once more (for the bank and for the voice step)
        if r is not mine[-1] or (episode and str(_ev(r).get("episode") or "") != str(episode)): _put(p, r["status"], dict(_ev(r), **base, again=True))
        return r["status"], str(_ev(r).get("why") or "")
    if not in_force():          # JOB 34 Z7 (the desk, 19 Dec 2026): ADVISORY UNTIL PROVEN - it only writes its word; desk 22 Dec: and again while a proof that stood does not
        if not why0: return ADVICE, UNPROVEN
        said = next((r for r in reversed(mine) if r.get("status") == ADVICE and _ev(r).get("fp") == fp and _ev(r).get("version") == v), None)
        if said is None or (episode and str(_ev(said).get("episode") or "") != str(episode)):
            _put(p, ADVICE, dict(base, why=why0, step=0))
            log(f"topic gate (not proven: its word only, nothing is held): {p} would fail step 0 ({why0})", "INFO", episode)
        return ADVICE, f"step 0 would hold it ({why0}); the gate is not proven yet, so nothing is held"
    if why0:
        if last is not None and last.get("status") == "fail" and _ev(last).get("step") == 0: return again(last)
        _put(p, "fail", dict(base, why=why0, step=0))
        log(f"topic gate: {p} fails step 0 ({why0}) - {_after(kind)}", "WARN", episode); return "fail", why0
    if last is not None and _ev(last).get("step") != 0: return again(last)
    c = card(title, first_line if first_line.strip() else topic, family); runs = []
    for run in range(RUNS):
        r = _score(c, run, episode)
        if r is None:
            why = f"the model passed a line he rejected, or gave no answer that can be read ({TRIES} tries)"
            _put(p, "void", dict(base, why=why, scores=runs)); log(f"topic gate: {p} is void: {why}", "WARN", episode); return "void", why
        runs.append(list(r))
    status, why = "pass", f"{runs[0][0]} and {runs[1][0]} of {len(TESTS)} (the mark is {PASS_MARK}; the rejected line beside it {runs[0][1]} and {runs[1][1]})"
    if not all(_run_ok(r) for r in runs): status, why = "fail", "under the pass mark or not above the rejected line in both runs: " + why
    elif first_line.strip():
        cl = _claim(c, episode)
        if cl is None:
            why = "the claim of the first sentence could not be checked"; _put(p, "void", dict(base, why=why, scores=runs)); return "void", why
        if not cl[0]: status, why = "fail", f"the claim of the first sentence has no source behind it: {cl[1]}"
    _put(p, status, dict(base, card=c, scores=runs, why=why))
    log(f"topic gate: {p} {'passes' if status == 'pass' else 'fails - ' + _after(kind)}: {why}", "INFO" if status == "pass" else "WARN", episode)
    return status, why


# ---- THE BANK AND THE PICK --------------------------------------------------------------------------------------------------------------------------
def _newest(premise):
    """The newest verdict of a premise under the judge's current version: "pass", "fail" or None (never judged, or void)."""
    v = version()
    for r in reversed(_rows(VERDICT, pid(premise))):
        if _ev(r).get("version") == v: return r["status"] if r.get("status") in ("pass", "fail") else None
    return None

def bank(kind="short"):
    """The bench premises the gate passed and no Short has used: READY rows whose NEWEST topic_gate row is "pass". Reads only; empty while it is not in force."""
    from whatifs import premise as PRM
    if not in_force(): return []
    return [b for b in PRM.bench_rows(mark_stale=False) if str(b.get("premise") or "").strip() and _newest(b["premise"]) == "pass"]

def sieve(rows, kind="short"):
    """The bench rows a pick may take, in their order, one at a time. Until the gate is proven: EVERY row, in the bench's own order (JOB 34 Z7: it
    holds nothing; what step 0 would say of a row the pick reaches is written as its word). Once proven: only a premise the gate
    passed - one never judged is judged now, the topic alone; a fail is logged and the next is taken; after PICK_MOST paid judgements the pick ends."""
    paid = 0; live = in_force()
    for b in rows:
        prem = str(b.get("premise") or "")
        st = _newest(prem) if live else None
        if st is None:
            if live and paid >= PICK_MOST: return
            n0 = len(_rows(VERDICT, pid(prem)))
            st = judge(prem, "", kind, title=str(b.get("headline") or ""), family=str(b.get("family") or ""))[0]
            if live and any(_ev(r).get("scores") is not None and not _ev(r).get("again") for r in _rows(VERDICT, pid(prem))[n0:]): paid += 1
        if st == "pass" or (not live and st == ADVICE): yield b

LONG_NOTE = ("A SECOND JUDGE'S WORD: some pitches carry topic_judge - passed, or not passed, by a strict judge of topics who read the title and the premise alone. Between pitches you find equally "
             "strong take one that passed. It forbids nothing.")

def order_long(pitches, fixed=None, episode=None):
    """Row 22 of the open rows (23 Dec 2026): THE LONG VIDEO'S TOPIC BEFORE MONEY. (pitches, note): the pitches of a free choice with the judge's word on each (topic_judge), those it passed
    first, then those it has not judged, then those it did not pass, each group in the order it came in. IT HOLDS NOTHING: the judge is proven on Shorts only, so none is dropped and none
    is kept waiting. A topic that is decided already (`fixed`: a Short real viewers chose, his own, a promised one, Part 2) stays the first and is judged for the ledger alone - rows of
    kind "long" are what a proof on long videos would be made of. At most PICK_MOST topics a call are paid for; while the gate is not in force only step 0 speaks, free. The cell
    LONG_TOPIC_JUDGE_ON at FALSE, or a fault = the pitches as they came. Never raises."""
    if not S("LONG_TOPIC_JUDGE_ON", bool): return pitches, ""
    try:
        live, paid, word = in_force(), 0, {}
        for i, p in enumerate([fixed] if fixed else pitches):
            prem, title = str(p.get("premise") or ""), str(p.get("headline") or ""); old = _rows(VERDICT, pid(prem))
            known = any(_ev(r).get("fp") == "" and _ev(r).get("version") == version() and r.get("status") in ("pass", "fail") for r in old)
            if live and paid >= PICK_MOST and not known: continue
            st = judge(prem, "", "long", title=title, family=str(p.get("family") or ""), episode=episode)[0]
            if any(_ev(r).get("scores") is not None and not _ev(r).get("again") for r in _rows(VERDICT, pid(prem))[len(old):]): paid += 1
            if st == "pass": word[i] = "passed"
            elif st == "fail" or st == ADVICE and step0(title, "", prem)[0]: word[i] = "not passed"
        if fixed or not word: return pitches, ""
        rank = {"passed": 0, None: 1, "not passed": 2}
        return [dict(pitches[i], topic_judge=word[i]) if i in word else pitches[i] for i in sorted(range(len(pitches)), key=lambda i: rank[word.get(i)])], LONG_NOTE
    except Exception as e:
        log(f"topic gate: the long video's topics were not ordered ({scrub(str(e))[:120]}) - they stay as they came", "WARN", episode); return pitches, ""

def voice_guard(first_line, episode):
    """AT THE VOICE STEP: once the gate is proven, the first 20 words about to be voiced must be the ones judged and passed for THIS Short (its newest
    row) - else Mismatch, and nothing is bought. Before it is proven nothing was judged by the model: no guard."""
    if not in_force(): return None
    rs = [r for r in _rows(VERDICT) if str(_ev(r).get("episode") or "") == str(episode)]
    if not rs or rs[-1].get("status") != "pass" or _ev(rs[-1]).get("fp") != fingerprint(first_line):
        raise Mismatch(f"the line to be voiced for {episode} is not the line the topic gate judged and passed: no voice is bought")
    return None


# ---- THE PROVING RUN --------------------------------------------------------------------------------------------------------------------------------
def titles(ids):
    """{id: title} of public videos, read by id at run time through YouTube's Data API (one request). They live in this call's memory only: never
    written to a tab, a log line or a row."""
    if FAKE:          # offline stand-ins, no service: the code score alone ranks 8 of the 15 pairs right
        flat = [i for p in PAIRS for i in p]
        return {i: (f"What If Stand-in Hit {flat.index(i)}" if flat.index(i) % 4 == 0 else f"Stand-in Hit {flat.index(i)}") if flat.index(i) % 2 == 0 else f"Stand-in Flop {flat.index(i)}"
                for i in ids if i in flat}
    import requests
    from whatifs.core import gheaders
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "snippet", "id": ",".join(ids)}, timeout=30); r.raise_for_status()
    return {str(it.get("id")): str((it.get("snippet") or {}).get("title") or "") for it in r.json().get("items", [])}

def _write(status, marks, pairs, rupees, why=""):
    from whatifs import models as M
    ev = {"version": version(), "model": asked_model(), "marks": marks, "pairs": pairs, "rupees": round(float(rupees), 2), "run": os.environ.get("GITHUB_RUN_ID", ""),
          "proven": "titles", "not_proven": "first sentences: others' first words are never sent or stored", "pass_mark": PASS_MARK}
    if why: ev["why"] = str(why)[:200]
    row = {"ts": iso(), "episode_id": CALIB_ID, "stage": STAGE, "feature": CALIBRATED + M.proving(), "status": status, "evidence": json.dumps(ev, sort_keys=True), "promise": ""}
    store().append("Feature_Ledger", [row]); return row

def _tell(row, was_proven):
    """His one line, true at that moment: what the check found and what it changes now."""
    from whatifs import models as M
    if M.proving(): return row          # a candidate's proof: the gate in use did not change (reproof)
    ev = _ev(row); m = ev.get("marks") or {}
    if row["status"] == "pass":
        text = (f"The topic gate was checked and passed: it put the hit above its flop in {m.get('pairs')} title pairs (the code rules alone: {m.get('code_pairs')}). "
                "From now on every topic and every first line is judged before its voice is paid.")
    elif row["status"] == "void": text = f"The topic gate was not checked: {ev.get('why')}. Nothing changes."
    else: text = f"The topic gate was checked and did not pass: {ev.get('why')}. It is not in force{' any more' if was_proven else ''}: until it passes it holds no topic and passes none, it only notes what it would say."
    try:
        from whatifs import notify; notify.send("advisor", text + f" Cost Rs {ev.get('rupees', 0):.0f}.", episode=CALIB_ID, dedupe_key=f"advisor|{CALIB_ID}|{ev.get('run') or row['ts']}")
    except Exception as e: log(f"topic gate: the owner's line was not sent: {scrub(str(e))[:120]}", "WARN", public="topic gate: the owner's line was not sent (the reason is in the run log)")
    return row

def calibrate(now=None, fetch=None):
    """THE RUN, once for each version of the judge. Asks the money door once - for the proving runs' one bound (JOB 34 Z7: filmjudge.run_bound, the
    ruled most or what the month's growth room has left; this module has no bound of its own); reads the 30 titles by id; judges each title card and
    each rejected line twice (two whole passes), the money so far and one more call held to that bound and the clock to CLOCK_STOP_S before every
    call; scores the marks typed above (BAR) and writes ONE row. Titles never leave this function: the row holds ids and numbers."""
    from whatifs import governor as G, filmjudge as FJ
    was = proven(); t0 = time.time(); stop = lambda why, rupees=0.0, marks=None, pairs=None, status="fail": _tell(_write(status, marks or {}, pairs or {}, rupees, why), was)
    most = FJ.run_bound()
    ok, why = G.extras_allowed(most, kind="extra") if most > 0 else (False, "the growth room has nothing left for a proving run")
    if not ok:
        log(f"topic gate: the money door said no: {why}", "WARN", public="topic gate: the money door said no (the reason is in the run log)")
        return stop(NO_MONEY, status="void")          # desk 22 Dec (A2): nothing was looked at - no fail, and a proof that stands goes on standing
    ids = [i for p in PAIRS for i in p]
    try: T = {k: v for k, v in dict((fetch or titles)(ids)).items() if str(v or "").strip()}
    except Exception as e:
        log(f"topic gate: the titles could not be read: {scrub(str(e))[:200]}", "WARN", public="topic gate: the titles could not be read (the reason is in the run log)")
        return stop(NO_TITLES, status="void")
    have = [(h, f) for h, f in PAIRS if h in T and f in T]
    if len(have) < BAR["pairs"]: return stop(f"only {len(have)} of {len(PAIRS)} pairs have both titles to read")
    cards = [(i, card(T[i], "", "")) for h, f in have for i in (h, f)] + [(f"R{k + 1}", card("", r, "")) for k, r in enumerate(REJECTED)]
    got = {i: [] for i, _ in cards}; spent = 0.0; worst = EST_INR / RUNS; halt = ""
    try:
        with cost_mark(COST_MARK):
            for run in range(RUNS):
                for i, c in cards:
                    if spent + worst > most: halt = f"the run reached the money door's bound of Rs {most:.0f}"; break
                    if time.time() - t0 > CLOCK_STOP_S: halt = "the run's clock ran out"; break
                    r = _score(c, run, None); cost_ = _spent_inr(); spent += cost_; worst = max(worst, cost_); got[i].append(r)
                if halt: break
    except Exception as e:
        log(f"topic gate: the run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="topic gate: the run broke (the reason is in the run log)")
        return stop(f"the run broke: {type(e).__name__}", spent)
    tot = lambda i: sum(r[0] for r in got[i]) if len(got.get(i, ())) == RUNS and all(r is not None for r in got[i]) else None
    pairs = {f"{h}>{f}": [tot(h) if h in got and tot(h) is not None else -1, tot(f) if f in got and tot(f) is not None else -1,
                          title_score(T[h]) if h in T else 0.0, title_score(T[f]) if f in T else 0.0] for h, f in PAIRS}
    above = sum(1 for h, f in have if tot(h) is not None and tot(f) is not None and tot(h) > tot(f))
    code = sum(1 for h, f in have if title_score(T[h]) > title_score(T[f]))
    rej = sum(1 for k in range(len(REJECTED)) if len(got[f"R{k + 1}"]) == RUNS and all(r is not None and not _run_ok(r) for r in got[f"R{k + 1}"]))
    agree = sum(1 for i, _ in cards if len(got[i]) == RUNS and all(r is not None for r in got[i]) and _run_ok(got[i][0]) == _run_ok(got[i][1]))
    marks = {"pairs": f"{above} of {len(PAIRS)}", "code_pairs": f"{code} of {len(PAIRS)}", "rejected_fail": f"{rej} of {len(REJECTED)}", "agree": f"{agree} of {len(cards)}"}
    why = (halt or ("" if rej == len(REJECTED) else f"a line he rejected did not fail ({marks['rejected_fail']} fail)")
           or ("" if above >= BAR["pairs"] else f"the hit scored above its flop in {marks['pairs']} pairs, under {BAR['pairs']}")
           or ("" if above > code else f"it ranks no more pairs right than the code score alone ({above} against {code})")
           or ("" if agree >= BAR["agree"] * len(cards) else f"its two runs agree on {marks['agree']} cards, under 9 in 10"))
    log(f"topic gate: the proving run {'passed' if not why else 'did not pass'}: {json.dumps(marks, sort_keys=True)}", "INFO" if not why else "WARN")
    return _tell(_write("fail" if why else "pass", marks, pairs, spent, why), was)


if __name__ == "__main__":      # python -m whatifs.topicgate calibrate
    import signal
    from whatifs.cli import _on_stop
    from whatifs.core import flush_costs, flush_log
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop)      # a cancel or the step's time limit: the spend and the log are written first
    try:
        from whatifs import reproof
        if len(sys.argv) >= 2 and sys.argv[1] == "calibrate" and not reproof.begin("topic_gate"): print("topic gate: not run")
        elif len(sys.argv) >= 2 and sys.argv[1] == "calibrate":
            row = calibrate()
            log(f"topic gate: the row's evidence: {row['evidence']}", public="topic gate: the row is in the ledger (its evidence is in the run log)")
            print("topic gate:", row["status"])
        else: print("usage: python -m whatifs.topicgate calibrate")
    except Exception as e:
        log(f"topic gate: the run broke: {type(e).__name__}: {scrub(str(e))[:200]}", "ERROR", public="topic gate: the run broke (the reason is in the run log)")
    finally:
        try: flush_costs(); flush_log()
        except Exception: pass
    sys.exit(0)          # a row tells how it ended; this step never fails the job, so the film judge's own step still runs

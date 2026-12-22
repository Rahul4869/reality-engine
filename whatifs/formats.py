"""Formats: the show's formats as data - which one an episode is, what it tells the writers, and which devices it requires, allows or leaves out (the three-tier contract). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, math, os, re, threading
from whatifs.core import S, store, channel_text

# TIER 3 of the contract: the show's DEVICES. A format says for each one "must" (hard, holds the video), "advisory" (judged and reported, never holds) or
# "never" (not part of the format, not judged). Every other check is tier 1 (policy, accuracy, safety, money, technical quality, the organisation's
# own machinery) or tier 2 (the viewer's seat) and can NEVER be loosened by a format - a test proves no such id can enter a format's table.
DEVICES = ("joke_density", "send_and_awe", "emotion_beat", "audience_asks", "end_tease", "verdict_style", "time_ladder", "exhibits", "grimm_prototype", "verdict_line")
RULES = ("must", "advisory", "never")
_TRIAL = ("verdict_style", "time_ladder", "exhibits", "grimm_prototype", "verdict_line")          # the trial's own grammar: meaningless outside a trial
FORMATS = {
    "F1": {"name": "The day it changed", "status": "on", "show": False, "voices": ("DIRECTOR", "SKEPTIC"), "share": "FORMAT_SHARE_F1",
           "inside": "INSIDE_MIN_PCT_F1", "lecture": "LECTURE_MAX_F1", "ending": "question", "asks": ("subscribe",), "chips": False, "camera": "path", "cast": False,
           "devices": dict({k: "never" for k in _TRIAL}, joke_density="advisory", send_and_awe="advisory", emotion_beat="advisory", audience_asks="advisory", end_tease="advisory")},
    "F2": {"name": "The trial", "status": "on", "show": True, "voices": ("DIRECTOR", "SKEPTIC", "JUDGE", "WITNESS"), "share": "FORMAT_SHARE_F2", "devices": {},
           "inside": "INSIDE_MIN_PCT_F2", "lecture": "LECTURE_MAX_F2", "ending": "tease", "asks": ("like", "subscribe", "share"), "chips": True, "camera": "cut", "cast": True},
    "F3": {"name": "The walk", "status": "on", "show": False, "voices": ("DIRECTOR",), "share": "FORMAT_SHARE_F3", "devices": {k: "never" for k in DEVICES},
           "inside": "INSIDE_MIN_PCT_F3", "lecture": "LECTURE_MAX_F3", "ending": "arrival", "asks": (), "chips": False, "camera": "walk", "cast": False},
}
ALL_ASKS = ("like", "subscribe", "share")
ONE_ASK = ("ONE ASK ONLY: write exactly one short moment in which the foil asks the viewer to subscribe - inside the conversation, in the show's own voice, never "
           "begging, between 40% and 75% of the script, right after a payoff has landed, at most 24 words, clearly using the word subscribe, with a [SKEPTIC] label. "
           "No like ask, no share ask, no ask for comments, and no ask of any kind near the end.")
NO_ASK = "NO ASK: never ask the viewer to like, subscribe, share, comment or follow - anywhere."
TEASE = re.compile(r"\bnext (time|video|episode|simulation|case|week|one)\b|\bsee you (next|soon)\b|\bstay tuned\b", re.I)      # a pointer to another video
F1_SHOWRUNNER = ("FORMAT OF THIS EPISODE - F1 \"THE DAY IT CHANGED\" (not a trial: no court, no charge, no exhibits, no jury, no judge; return no show_plan). Choose and "
                 "phrase the premise as ONE day in which one law of nature is different, and it happens to the VIEWER, at home first. The thumbnail scene is the "
                 "impossible picture of that morning.")
F1_BIBLE = ("FORMAT OF THIS EPISODE - F1 \"THE DAY IT CHANGED\" (not a trial). The beats, in this order, each one bigger than the one before: (1) THE IMPOSSIBLE PICTURE - "
            "what you see or feel in the first seconds, in your own home; (2) YOUR MORNING - the first consequences in your body and your rooms; (3) YOUR STREET - "
            "what it does to the people and things around you; (4) THE WORLD - the planet-size consequence, with the one real piece of science that explains it; "
            "(5) THE LAST CONSEQUENCE - one beautiful or terrible thing nobody saw coming; (6) THE QUESTION - the viewer's own verdict: would you keep it? "
            "No courtroom, no charge, no exhibits, no jury in any beat. The `visual_world` of every beat NAMES its place in three or four words ('your "
            "bathroom', 'your street').")
F1_WRITER = ("FORMAT OF THIS EPISODE - F1 \"THE DAY IT CHANGED\". This episode is NOT a trial: no court, no charge, no judge, no jury, no witness, no exhibits, no "
             "prototype, no verdict by anyone but the viewer - never those words. ONE law of nature is different today and it happens to YOU.\n"
             "STRUCTURE: the impossible picture FIRST (your own home, the first seconds) -> your morning -> your street -> the world, with the one real piece of "
             "science that explains it -> the last consequence nobody saw coming -> the question: would you keep it? Each step is bigger than the one before "
             "('but' / 'therefore', never 'and then'). ONE idea; whatever the idea does not need is cut.\n"
             "TWO VOICES ONLY: [DIRECTOR] is the guide - calm, exact, warm, speaking to 'you' in the present tense; [SKEPTIC] is the foil - doubts, teases, asks what "
             "the viewer would ask. Neither is named in the script and nobody else speaks. If the brief gives you a cast, use only the temperaments of its two "
             "leads; if it asks for a callback to an earlier video, make it one plain line without courtroom words.\n"
             "HUMOUR: at most three dry asides; never a joke to fill a gap.\n"
             "END ON THE QUESTION: 'would you keep it?', in your own words, is the LAST line of the video. Nothing follows it.")
F3_SHOWRUNNER = ("FORMAT OF THIS EPISODE - F3 \"THE WALK\" (not a trial: no court, no charge, no exhibits, no jury, no judge; return no show_plan). Choose and "
                 "phrase the premise as ONE walk the VIEWER takes through a world in which one law of nature is different - from his own front door outward. "
                 "The thumbnail scene is what he sees when he opens that door.")
F3_BIBLE = ("FORMAT OF THIS EPISODE - F3 \"THE WALK\" (not a trial). ONE unbroken walk, told as stations along ONE route, each reached on foot from the one "
            "before - never a jump, never a flashback: (1) THE DOOR - you open your own front door and the impossible thing is already there; (2) THE STREET - "
            "what it has done to the first hundred steps; (3) THE OTHERS - the first people or animals you pass, living with it; (4) THE EDGE - where your town "
            "ends and you see how far it goes, with the one real piece of science that explains it, said while you are looking at it; (5) THE TURN - the one "
            "beautiful or terrible thing you can only see from here; (6) THE ARRIVAL - where the walk ends, and what you now see differently. The "
            "`visual_world` of every beat NAMES its station in three or four words ('your front step', 'the main road'). No courtroom, no charge, no "
            "exhibits, no jury in any beat.")
F3_WRITER = ("FORMAT OF THIS EPISODE - F3 \"THE WALK\". This episode is NOT a trial: no court, no charge, no judge, no jury, no witness, no exhibits, no "
             "prototype - never those words. ONE law of nature is different today and YOU walk through it.\n"
             "ONE VOICE ONLY: [DIRECTOR], a guide close to your ear - calm, exact, warm - speaking to 'you' in the present tense while you walk. Nobody else "
             "speaks: no second voice, no interview, no quoted speech.\n"
             "ONE ROUTE: you leave your front door and never go back; every beat is the next station of the same walk, reached on foot. Say what you pass, "
             "what is under your feet, what you hear. An explanation is said only while you are looking at the thing it explains. ONE idea; whatever the "
             "idea does not need is cut.\n"
             "HUMOUR: at most two dry asides.\n"
             "Where any rule, definition or example above names the Curious One, a guest, a second role, banter or a reaction line, it does not apply to "
             "this episode: the guide speaks alone.\n"
             "END ON THE ARRIVAL: the last line says, in one sentence to 'you', what you now see differently. No question is needed, no ask, and nothing "
             "follows it.")
F1_DRAFTS = ("Rank these narrations for a first-person science what-if show (\"it happens to you\"), best first. Judge ONLY what a viewer would feel: (1) would a "
             "stranger keep watching after the first 10 seconds; (2) is the viewer INSIDE the scene - his home, his body, his day; (3) clear stakes and a curiosity "
             "gap that pays off; (4) escalation with 'but/therefore', no 'and then', each step bigger than the last; (5) accurate science in everyday words; "
             "(6) an ending that lands - a last consequence and a question worth answering. Ignore length differences. The narrations are anonymous; never "
             "guess who wrote them.")
F1_JOKES = ("Rank these alternative lines for ONE moment of a first-person science what-if show, best first. A great line is surprising, clear on one listen, dry "
            "rather than loud, true to the speaking voice, and lands its last word. Lines are anonymous.")
# what must not be HEARD in a format that is not a trial (names, the court and its furniture). Ordinary uses stay free: "verdict", "trial and error".
_TRIAL_RX = re.compile(r"\b(dr\.? grimm|grimm|inspector vale|nana rosa|the archivist|exhibit [a-h]\b|your honou?r|objection[!,.]|the jury|jurors?|the court(?:room)?\b|the charge\b|"
                       r"defendant|prosecut\w*|gavel|prototype no\b)", re.I)
_OTHER_VOICE = re.compile(r"\[(JUDGE|WITNESS)\]|(?m:^\s*(?:JUDGE|WITNESS|NANA ROSA|THE ARCHIVIST)\s*:)")
_ANY_VOICE = re.compile(r"\[(DIRECTOR|SKEPTIC|JUDGE|WITNESS)\]|(?m:^\s*(DIRECTOR|SKEPTIC|JUDGE|WITNESS)\s*:)")      # v12 V2b: every speaker label of the show
_CUR = {"key": ""}          # the format of the episode being made in this process (one job makes one episode at a time)

def on():
    """Are formats switched on (FORMATS_ON)? Off = every episode is made as before formats existed: the global switches decide (today's trial)."""
    return S("FORMATS_ON", bool)

def name(key): return FORMATS[key]["name"] if key in FORMATS else ""

def use(key):
    """Make `key` the format of the episode in the making ('' = none: the global switches decide)."""
    _CUR["key"] = key if key in FORMATS else ""

def current(): return _CUR["key"]

class using:
    """with formats.using("F1"): ... - the format for the work inside, the previous one restored afterwards."""
    def __init__(self, key): self.key = key
    def __enter__(self): self.prev = current(); use(self.key); return self
    def __exit__(self, *a): use(self.prev); return False

def show_allowed():
    """May the trial layer (whatifs/show.py) run for the episode in the making? Yes when no format is set, else what its format says."""
    k = current(); return True if not k else bool(FORMATS[k]["show"])

def inside_min(fmt=None):
    """v12 V2b: the floor (percent) of counted sentences inside the scene for a format (default: the format in the making); 0 without a format."""
    k = current() if fmt is None else str(fmt or "")
    return S(FORMATS[k]["inside"], float) if k in FORMATS else 0.0

def lecture_max(fmt=None):
    """v12 V2b: the longest run of counted sentences from outside a format allows (default: the format in the making); 0 without a format."""
    k = current() if fmt is None else str(fmt or "")
    return S(FORMATS[k]["lecture"], int) if k in FORMATS else 0

def ending(fmt=None):
    """v12 V2b: how a format ends - 'question' (F1), 'tease' (the trial), 'arrival' (F3); 'tease' when no format (default: the format in the making)."""
    k = current() if fmt is None else str(fmt or "")
    return FORMATS[k]["ending"] if k in FORMATS else "tease"

_STORY_ENDS = (re.compile(r";\s*end on [^.;]*"), re.compile(r"\s*Final answer loops to the first\.?"))

def story_def(text):
    """MEND2 M2 ruling 3 (Fable desk, 11 Dec): a story strategy's definition as the writer gets it - without a last line of its own when a format is in
    force, because the format's ending (ending(): the question, the tease, the arrival) is the ONE ending rule; no format = byte for byte as before."""
    t = str(text or "")
    if current() not in FORMATS: return t
    for rx in _STORY_ENDS: t = rx.sub("", t)
    return t.strip()

def asks_only(bible):
    """MEND2 M2 ruling 3 (no second ask): the bible as the WRITER reads it - its "cta" lines only for the kinds of ask the format carries (asks():
    F1 subscribe, F3 none, the trial all three); the bible itself stays whole (cta.ensure starts from its lines). Anything else is returned as it is."""
    if not isinstance(bible, dict) or not isinstance(bible.get("cta"), dict): return bible
    keep = set(asks()); return dict(bible, cta={k: v for k, v in bible["cta"].items() if k in keep})

def asks(fmt=None):
    """v12 V2b: the kinds of audience ask a format carries (its row's data); all three when no format or ENDINGS_ON is FALSE."""
    k = current() if fmt is None else str(fmt or "")
    if k not in FORMATS or not S("ENDINGS_ON", bool): return ALL_ASKS
    return tuple(FORMATS[k]["asks"])

def camera(fmt=None):
    """v12 V2b: how a format's pictures follow each other - 'path' (F1: one place per act), 'walk' (F3: one route, one direction), 'cut' (the trial);
    'cut' when no format (default: the format in the making)."""
    k = current() if fmt is None else str(fmt or "")
    return FORMATS[k]["camera"] if k in FORMATS else "cut"

def chips(fmt=None):
    """v12 V2b: may a format show a name chip at all (its row's data: the trial True - its cast can be drawn; F1 and F3 False - nobody is on screen, so
    nobody is named); True when no format (default: the format in the making)."""
    k = current() if fmt is None else str(fmt or "")
    return bool(FORMATS[k]["chips"]) if k in FORMATS else True

def cast(fmt=None):
    """v12 V1c: may a format show the trial's cast at all (its row's data: the trial True; F1 and F3 False - nobody is on screen, the camera is the
    viewer: no cutaway to a character, and its animated scenes are the viewer's own place); True when no format (default: the format in the making)."""
    k = current() if fmt is None else str(fmt or "")
    return bool(FORMATS[k]["cast"]) if k in FORMATS else True

def asks_brief():
    """v12 V2b: the writer's paragraph about asks (the placeholder @@ASKS@@ of prompts.WRITER) for the format in the making - all three kinds: the
    original words byte for byte; ('subscribe',): one ask; (): none."""
    from whatifs import prompts as P
    a = asks()
    return ONE_ASK if a == ("subscribe",) else NO_ASK if not a else P.ASKS_ALL

def asks_keep(words="the three audience asks"):
    """v12 V2b: what a rewrite order says it must keep about the asks - `words` (the original) for all three kinds; the one subscribe ask; none."""
    a = asks()
    return "the one subscribe ask" if a == ("subscribe",) else "no audience ask (there is none: add none)" if not a else words

def tail(text):
    """v12 V2b: the index, among the spoken lines of the script (cta._spoken_index), of the first line of the TAIL - the ending in which no ask and no
    pointer to another video may stand. Measured on the script's WORDS (never seconds, so the room and the gate measure the same thing): W the spoken
    words, T = min(ENDING_FREE_S * WPM_ESTIMATE / 60, 12% of W); the tail is every spoken line that BEGINS at or after word W - T (len = no tail line)."""
    from whatifs import cta as CTA
    from whatifs.org import audience as AUD
    lines = str(text or "").split("\n"); sp = CTA._spoken_index(lines)
    counts = [len(AUD.spoken(lines[i]).split()) for i in sp]; w = sum(counts)
    t = min(S("ENDING_FREE_S", float) * S("WPM_ESTIMATE", float) / 60.0, 0.12 * w)
    start = 0
    for pos, c in enumerate(counts):
        if start >= w - t: return pos
        start += c
    return len(sp)

def ending_report(text, fmt, removed=None):
    """v12 V2b: {ending, last, asks, removed_kinds, problems} - judged on the SCRIPT. `last` = the last spoken sentence, whatever its length; 'question'
    (F1): it ends with '?'; 'arrival' (F3): it does not, and 'you' is in the last spoken line's last two sentences; both: the last sentence is no ask and
    no spoken line of the tail is an ask or a pointer to another video (TEASE). 'tease' (the trial): nothing judged here. `removed` = what code removed
    ({kind: count}, the draw's asks_removed)."""
    from whatifs import cta as CTA
    from whatifs.org import audience as AUD, inside as INS, layman as LAY
    fmt = str(fmt or ""); end = ending(fmt); out = {"ending": end, "last": "", "asks": {}, "removed_kinds": dict(removed or {}), "problems": []}
    lines = str(text or "").split("\n"); sp = CTA._spoken_index(lines)
    said = lambda i: " ".join(AUD._TAGS.sub(" ", CTA._peel(lines[i])[3]).split())      # a line as the voice says it ('Next simulation:' is SPOKEN; audience.spoken keeps it too since U1 J 173)
    for i in sp:
        k = CTA.is_ask(said(i))
        if k: out["asks"][k] = out["asks"].get(k, 0) + 1
    if end == "tease": return out
    ss = [s.strip() for s in LAY._SENT.split(said(sp[-1])) if s.strip()] if sp else []
    last = ss[-1] if ss else ""; out["last"] = last; judged = last.rstrip(" \"')]")
    p = out["problems"]
    if end == "question" and not judged.endswith("?"): p.append(f"the last line is not the question to the viewer: '{last[:90]}'")
    if end == "arrival" and (judged.endswith("?") or not INS.YOU.search(" ".join(ss[-2:]))): p.append(f"the last line is not the arrival: '{last[:90]}'")
    t = tail(text)
    bad = [said(i) for pos, i in enumerate(sp) if pos >= t and (CTA.is_ask(said(i)) or TEASE.search(said(i)))]
    if CTA.is_ask(last) and not bad: bad = [last]
    if bad: p.append(f"an ask or a pointer to another video in the last seconds: '{' '.join(bad[0].split())[:90]}'")
    return out

def ending_issues(text):
    """For the writers' ONE fix (enforce.fix_all, tag ENDING FIX): the ending's problems as one instruction; [] when off, without a format, in a format
    that ends on a tease, or when the ending is the format's."""
    k = current()
    if not S("ENDINGS_ON", bool) or k not in FORMATS or ending(k) == "tease": return []
    r = ending_report(text, k)
    if not r["problems"]: return []
    from whatifs.org import salvo as SAL                    # v12 V4b (step 3b, R15 review 10d): the writers' fix keeps the flagship's cliff - its words in place of the stock ones
    how = SAL.CLIFF_FIX if SAL.role() == "flagship" else "This format ends on " + ("the question to the viewer - would you keep it? - in your own words"
            if r["ending"] == "question" else "the arrival: one sentence to 'you' saying what you now see differently")
    return ["THE ENDING: " + "; ".join(r["problems"]) + ". " + how + "; it is the last line and nothing follows it; no ask and no 'next time' near the end"]

def rule(check, fmt=None):
    """'must' | 'advisory' | 'never' for a contract check in a format (default: the format in the making). Anything that is not a DEVICE is always 'must'."""
    k = current() if fmt is None else str(fmt or "")
    if k not in FORMATS or check not in DEVICES: return "must"
    return FORMATS[k]["devices"].get(check, "must")

# ------------------------------------------------------------------ which format an episode gets
def shares():
    """{format: share} of the formats that can be picked now: switched on, share above 0, and - for a format that needs the trial layer - SHOW_MODE = auto."""
    from whatifs import show as SHOW
    out = {}
    for k, f in FORMATS.items():
        if f["status"] != "on" or (f["show"] and not SHOW.leads_on()): continue
        v = max(0, S(f["share"], int))
        if v: out[k] = v
    return out

def _of_row(r):
    dj = r.get("draw_json")
    try: dj = json.loads(dj) if isinstance(dj, str) and dj.strip() else dj
    except ValueError: dj = None
    f = dj.get("format") if isinstance(dj, dict) else None
    return f if f in FORMATS else ""

def pick(episode, draw=None, st=None):
    """The format of a new episode. '' when formats are off. A Deep Trial is a trial. FORMAT_FORCE (or the env var WI_FORMAT) wins next. An episode that already had a format keeps
    it. Otherwise the format furthest below its share among the last ten episodes (so 70 / 30 is 7 and 3 of ten, not a coin); the very first episode of
    a Sheet is drawn by its id."""
    if not on(): return ""
    if (draw or {}).get("salvo"): return "F1"                      # v12 V4b (step 3a): the launch pair is made in F1 - before the Deep Trial and any forced format
    if (draw or {}).get("deep_trial"): return "F2"
    force = str(os.environ.get("WI_FORMAT") or S("FORMAT_FORCE") or "").strip().upper()          # the env var wins (a rehearsal or a sweep of one format)
    if force in FORMATS and FORMATS[force]["status"] == "on": return force
    sh = shares(); total = sum(sh.values())
    if not total: return "F1"
    rows = (st or store()).rows("Episodes"); hist = []
    for r in reversed(rows):
        f = _of_row(r)
        if not f: continue
        if str(r.get("episode_id")) == str(episode): return f
        if str(r.get("status") or "").upper() != "FAILED" and len(hist) < 10: hist.append(f)
    if not hist:
        x = int(hashlib.sha1(str(episode).encode("utf-8")).hexdigest(), 16) % total; acc = 0
        for k, v in sh.items():
            acc += v
            if x < acc: return k
    n = len(hist) + 1; order = list(sh)
    return max(order, key=lambda k: (round(sh[k] / total - hist.count(k) / n, 6), -order.index(k)))

# ------------------------------------------------------------------ what a format tells the writers and the juries
def block(role):
    """The format's own text for one room role ('showrunner' | 'bible' | 'writer'); '' for the trial (whatifs/show.py speaks for it) and when no format is set."""
    texts = {"F1": {"showrunner": F1_SHOWRUNNER, "bible": F1_BIBLE, "writer": F1_WRITER}, "F3": {"showrunner": F3_SHOWRUNNER, "bible": F3_BIBLE, "writer": F3_WRITER}}      # v12 V2b: F3's own
    t = texts.get(current(), {}).get(role, "")
    if role == "writer":                                            # v12 V4b (step 3b): the launch flagship's writer is told to end on its cliff (salvo.note)
        from whatifs.org import salvo as SAL
        n = SAL.note()
        if n: t = (t + "\n\n" + n) if t else n
    return t

def rubric(kind):
    """What the blind jury is asked to rank by ('drafts' | 'jokes') in the format in the making; '' = the room's own rubric (the trial)."""
    return {"drafts": F1_DRAFTS, "jokes": F1_JOKES}.get(kind, "") if current() in ("F1", "F3") else ""

# ------------------------------------------------------------------ is the script what its format says?
def kept_report(text, fmt, d=None):
    """{format, trial_words, other_voices, problems}: a script of a format that is not a trial must not sound like one (no name of the court's cast, no
    courtroom furniture, only the format's own voices); a trial needs its Show Plan."""
    from whatifs.org import audience as AUD
    fmt = str(fmt or ""); p = []; words, voices = [], []
    if fmt not in FORMATS: return {"format": "", "trial_words": [], "other_voices": [], "problems": []}
    if FORMATS[fmt]["show"]:
        if not (d or {}).get("show_plan"): p.append("the trial has no Show Plan")
    else:
        words = list(dict.fromkeys(m.group(0).lower().strip("!,. ") for m in _TRIAL_RX.finditer(AUD.spoken(text))))
        voices = sorted({(m.group(1) or m.group(0)).strip(" :[]\n").upper() for m in _OTHER_VOICE.finditer(str(text or ""))}
                        | {(m.group(1) or m.group(2)).upper() for m in _ANY_VOICE.finditer(str(text or "")) if (m.group(1) or m.group(2)).upper() not in FORMATS[fmt]["voices"]})      # v12 V2b: any label outside the row's voices (F3: a [SKEPTIC] line)
        if words: p.append(f"courtroom words in a script that is not a trial: {', '.join(words[:6])}")
        if voices: p.append(f"a voice that is not part of this format speaks: {', '.join(voices[:4])}")
    return {"format": fmt, "trial_words": words, "other_voices": voices, "problems": p}

def format_issues(text):
    """For the writers' one mandatory fix: the format problem of the episode in the making as an instruction a rewrite can follow ([] = none)."""
    k = current()
    if k not in FORMATS or FORMATS[k]["show"]: return []
    r = kept_report(text, k)
    if not r["problems"]: return []
    return [f"NOT A TRIAL: this episode's format is \"{name(k)}\" - " + "; ".join(r["problems"]) + ". Remove every courtroom element and name; only "
            + " and ".join(f"[{v}]" for v in FORMATS[k]["voices"]) + " speak; say the same things as something that happens to the viewer"]

# ------------------------------------------------------------------ SHORT FORMATS (v12 V2c): the short video is a product of its own, and its format is data too
# beats = the roles of the script's beats, in order; ending = what the last line must be; max_s = the cell that holds its longest length;
# camera: "cut" = every beat opens on its own picture, "one_shot" = every clip starts on the last frame of the clip before (one continuous move).
SHORT_HOOKS = ("you_pov", "verdict_first", "impossible_number", "countdown")      # the learning core's hook archetypes a Short may open on (never the trial's own)
# COMPANY C3 (audit S6): a format names the hook kinds its writer can follow ("hooks"; none named = all of SHORT_HOOKS, as S1-S3). A and B keep
# the numbers in the labels and the verdict last, so a number, a countdown or the verdict in the first sentence is no hook of theirs: they open on you.
SHORTS = {
    "S1": {"name": "The second it changed", "status": "on", "share": "SHORT_SHARE_S1", "max_s": "SHORT_MAX_S_S1", "camera": "cut",
           "beats": ("picture", "consequence", "consequence", "question"), "ending": "question"},
    "S2": {"name": "What would you do?", "status": "on", "share": "SHORT_SHARE_S2", "max_s": "SHORT_MAX_S_S2", "camera": "cut",
           "beats": ("power", "personal", "turn", "choice"), "ending": "choice"},
    "S3": {"name": "The whole thing in 30 seconds", "status": "on", "share": "SHORT_SHARE_S3", "max_s": "SHORT_MAX_S_S3", "camera": "one_shot",
           "beats": ("idea", "why", "scale", "return"), "ending": "return"},
    # JOB 3 (DECISION.md, anchor WINNERS.md row 1): a camera of "scenes" = one made picture a scene, the first beat, then the middle beat once a scene
    # (as many as "scenes" allows), then the last beat; big words, a music bed and the checks of the made file (whatifs/shortab.py)
    "A": {"name": "If this happened to you", "status": "on", "share": "SHORT_SHARE_A", "max_s": "SHORT_MAX_S_A", "min_s": "SHORT_MIN_S_A", "camera": "scenes",
          "beats": ("shock", "clock", "verdict"), "ending": "unfinished", "scenes": (7, 10), "caption_words": 2, "top_s": 3.0, "label": "clock", "hooks": ("you_pov",),
          "fits": ("F01_body", "F03_scale", "F04_senses", "F05_tech", "F06_nature", "F09_space", "F10_food", "F11_future", "F12_everyone")},      # COMPANY C1: a thing that comes to you
    # JOB 3 (DECISION.md, anchor WINNERS.md row 13, row 11's wrong way / right way): a numbered series told to you, a bar that fills; J3 (the join): its captions two or three words a group, as A's
    "B": {"name": "Your first day", "status": "on", "share": "SHORT_SHARE_B", "max_s": "SHORT_MAX_S_B", "min_s": "SHORT_MIN_S_B", "camera": "scenes",
          "beats": ("arrive", "hour", "next"), "turn": ("wrong", "right"), "ending": "next_day", "scenes": (12, 16), "caption_words": 2, "top_s": 2.0, "label": "hour",
          "bar": True, "hooks": ("you_pov",), "fits": ("F02_time", "F07_places", "F08_rules")},      # COMPANY C1: a place or a rule to live in, day after day
    # PART B LIST C (the desk, 12 Dec; the outside count: the 19 what-if Shorts that broke out 12 Oct - 11 Dec ran 2:05 to 2:58): THE WHOLE STORY - the
    # whole what-if inside one Short of about 2:00 to 2:45, on A's machinery (a scene a sentence under the time passed, the verdict in two words) with
    # B's turn (wrong / right), told in 5 or 6 stages; its last line is FINISHED (ending "whole"); "tail" = the verdict's own scenes at the end
    "C": {"name": "The whole story", "status": "on", "share": "SHORT_SHARE_C", "max_s": "SHORT_MAX_S_C", "min_s": "SHORT_MIN_S_C", "camera": "scenes",
          "beats": ("shock", "stage", "verdict"), "turn": ("wrong", "right"), "ending": "whole", "scenes": (30, 42), "tail": (3, 4), "stages": (5, 6),
          "caption_words": 2, "top_s": 3.0, "label": "clock", "hooks": ("you_pov",),
          "fits": ("F01_body", "F03_scale", "F04_senses", "F05_tech", "F06_nature", "F09_space", "F10_food", "F11_future", "F12_everyone", "F02_time", "F07_places", "F08_rules")},
    # STAGE 1 D1 (DUET/STAGE1/PLAN.md): form D, the counted what-if of the named top Shorts - 45 to 75 s in 12 to 20 scenes (a shot every 1.3 to 1.9 s once
    # the plan cuts them), its first sentence the condition and its answer, a counted spine with two marked surprises, captions of one to three words
    "D": {"name": "The counted what-if", "status": "on", "share": "SHORT_SHARE_D", "max_s": "SHORT_MAX_S_D", "min_s": "SHORT_MIN_S_D", "camera": "scenes",
          "beats": ("condition", "count", "ending"), "ending": "counted", "figure": True, "label": "count", "surprises": 2, "scenes": (12, 20), "caption_words": 3, "caption_margin": 0.30, "top_s": 2.8,
          "hooks": ("if_flip", "if_command", "when", "number"), "vary": True,      # DESK B3+: its own kinds of opening (four since the writing ruling of 22 Dec), and no Short like the ones just before it (TURNS below). D9: its captions stand at 30% from the bottom (their middle at 60 to 75% of the height)
          "pace": {"explain": 0.25},      # D6: a form with a pace of its own. Its numbers are the film judge's own table, read when asked (pace() below: filmjudge.GATES - no copy is kept here); the row holds only the share of shots that explain, which that table does not
          "fits": ("F01_body", "F03_scale", "F04_senses", "F05_tech", "F06_nature", "F09_space", "F10_food", "F11_future", "F12_everyone", "F02_time", "F07_places", "F08_rules")},
    # FORM E (22 Dec 2026; the design SECOND_FORM.md): the second kind of Short, for the day viewers do not take form D - nobody on screen, one thing everybody knows with the event
    # already happening, ONE counter that runs from the first frame to the last, each scene one whole bought clip. No "pace": two of its five models are one take, so form D's shot
    # gates are none of its rules. "event" = the numbers its order and its checks both read (event() below): one place, so a check never asks what the order did not say
    "E": {"name": "The counted event", "status": "on", "share": "SHORT_SHARE_E", "max_s": "SHORT_MAX_S_E", "min_s": "SHORT_MIN_S_E", "camera": "scenes",
          "beats": ("event", "arrival", "ending"), "ending": "counted", "figure": False, "label": "counter", "surprises": 2, "scenes": (7, 9), "caption_words": 3, "caption_margin": 0.30, "top_s": 2.8,
          "hooks": ("if_event",), "fits": ("F09_space", "F06_nature", "F03_scale"),
          "event": {"hook_by_s": 6.5, "hook_aim_s": 3.6, "hook_most": 17,      # the first sentence ends by 6.5 s, aims at 3.6 (WINNING_RULES section 3): 17 words at the slowest pace
                    "scene_words": 17,      # one clip covers at most 5 s played 30% slower = 6.5 s: a longer sentence is caught before its voice is bought
                    "words_s": (2.6, 3.0), "labels": 3, "label_words": 5, "first_by": 3, "late": 0.70, "open_pics": 2}},      # the first scene is shown in two pictures; surprise 1 by the third scene, surprise 2 in the last three tenths: advice, never a hold
}
def event(fmt):
    """FORM E: the numbers of a form that is one counted event with nobody on screen (its row's "event"), {} for every other form."""
    return dict((SHORTS.get(str(fmt or "")) or {}).get("event") or {})

def pace(fmt):
    """The pace a plan of this form is held to before any picture is paid (shortab.pace_report), {} for a form without a pace of its own. JOB 30 E2: the
    numbers are the film judge's code gates, read from filmjudge.GATES each time they are asked - the judge measures the finished file by the same
    table, so a plan in pace cannot be out of the judge's pace by a number typed twice - with the row's own share of explaining shots."""
    own = (SHORTS.get(str(fmt)) or {}).get("pace")
    if not own: return {}
    from whatifs import filmjudge as FJ
    g = FJ.GATES
    return dict(own, median_s=tuple(g["median_shot_s"]), longest_s=g["longest_shot_s"][1], first_s=g["first_change_s"][1], last_s=g["last_shot_s"][1],
                third_per_10s=g["third_rate_per_10s"][0])


# UPDATE 1 U6 (13 Dec 2026): formats A and B each get ONE more kind of opening beside you_pov, each taken from what the count measured in hits' first
# second (NOTES/STEP1_WHAT_WINS/GAPS_CLOSED_12DEC.md, 60 Shorts read frame by frame): A - the moving view of a place through the viewer's eyes, 8 of 30 hits
# against 0 of 30 other Shorts; B - 'you/your' (or POV) in the words on screen in the first second, 10 of 30 against 4 of 30, in caption groups of 1-3
# words, 11 of 30 against 8 of 30. Not in brain.HOOK_ARCHETYPES (the long video's cold opens read that list): the Shorts' own kinds, with SHORT_OPENINGS_2_ON.
# DESK B3+ (22 Dec 2026): form D's own, the shapes of the 19 English first sentences of top Shorts in NOTES/STEP1_WHAT_WINS/BAR_FIRST_SECOND_18DEC.md
# (If 8, spoken What if 4, When 2, a number 2, This 2, another 1; the spoken What if is in none of the top 10, so it is no kind of ours; the desk's writing ruling took
# "This" out: its two hits had half a million views each, and with four kinds left the two with If take half the turns).
_KIND_FIRST = ". This kind decides the first words; 'you' or 'your' may come later in the sentence"
SHORT_OPENINGS = {
    "eyes_move": ("the first sentence is your own move into your own place: 'you' or 'your' among its first three words and a verb of moving (you open, you "
                  "step, you turn), and the impossible thing is what your eyes meet at its end; the first picture is that move, seen through your eyes, already walking"),
    "pov_words": ("the first sentence begins with 'You' or 'Your' as its very first word and is at most six words, said as two short groups of one to three words "
                  "('Your first breath. No air.'), so that the first words on screen in the first second are yours"),
    "if_flip": "begin with If: the thing happens to you, and the answer is not what you expect" + _KIND_FIRST,
    "if_command": "begin with If: the thing happens, then the one thing you must do or never do" + _KIND_FIRST,
    "when": "begin with When: the moment it happens, and what you feel or miss" + _KIND_FIRST,
    "number": "begin with a time or a measure of this story, not one an earlier Short opened with (At minus 89, For one second), then what it does to you" + _KIND_FIRST,
    "if_event": "begin with If: the event happens, then the one true thing about it that nobody would guess",      # FORM E: its one way to open
}
SHORT_OPENING_OF = {"A": "eyes_move", "B": "pov_words"}
PLATFORM_MAX_S = 178.0       # PART B C (YouTube Help "Understand three-minute YouTube Shorts", read 12 Dec 2026): a vertical video of up to 3 minutes is a Short - ours never over 178 s
SHORT_VOICE = "DIRECTOR"                                   # one guide speaks to "you"; nobody is on screen
SHORT_HOUSE = ("You write ONE standalone vertical Short (YouTube Shorts, Instagram Reels) for the channel <<CHANNEL>>: one law of nature is different and it happens to "
               "the VIEWER. He is swiping a feed and does not know what comes next: the first sentence and the first picture are everything.\n"
               "RULES. ONE voice, the guide, speaking to 'you' in the present tense. The FIRST sentence is the hook: at most {hook} words, the stake to you, no lead-in (never 'Imagine', 'So', 'Have you ever'), short enough to be said inside "
               "{by:g} seconds (about {hw} words at the guide's pace), and it says the impossible thing the first picture shows; it puts 'you' or 'your' on the screen in the first second (among its first four words). THE TITLE speaks to the viewer too: 'you' or 'your' in it wherever the idea allows (a title that begins 'What if' keeps those words). ONE idea; at most {nums} spoken number in the whole Short; every scene's spoken line carries ONE concrete thing the caption can show - a named thing the viewer can picture (your kettle, the bus stop, the Moon) or, inside that limit, a number - never a vague 'a lot', 'huge', 'so much' or 'something'; everyday words only - no expert "
               "word a viewer who never studied science would not know. No greeting, no channel name, and never an ask (no like, follow, subscribe, comment, 'full video', "
               "'link'). HUMAN VOICE: one sharp, warm person talking to a friend - never an announcer, a textbook or an AI. Never use these phrases: {tells}. The LAST line hands back to the first picture: a word of the first sentence returns in it, so that the video loops into its own beginning. "
               "A complete story in {lo:g} to {hi:g} seconds of speech (about {wlo} to {whi} words) - never a trailer and never a cut-down of a longer video.\n"
               "PICTURES. Every beat names what the viewer SEES: first person, eye level, his own hands or body where natural, one place, real light; the impossible "
               "thing is already happening in the first frame, and the first picture MOVES as his eyes would (stepping in, looking up, turning toward it). No faces of people, no text or logo in a picture, no courtroom.")
SHORT_HOUSE_E = (      # FORM E: a house of its own - SHORT_HOUSE's rules that the five model films break ('you' in the first four words and in the title, one spoken number, the first word returning) are not in it
    "You write ONE standalone vertical Short (YouTube Shorts, Instagram Reels) for the channel <<CHANNEL>>: ONE thing everybody knows by name, and ONE event that happens to it, watched from its first "
    "moment to its last. Nobody is on screen. The viewer is swiping a feed: the first picture, the question on top of it and the running counter are everything.\n"
    "RULES. ONE voice, the guide, in the present tense. THE FIRST SENTENCE is the whole of scene 1's line: ONE statement, never a question, that says the event and the one true thing about it that nobody "
    "would guess. It aims to be over by {aim:g} seconds (about {ha} words) and is never longer than {by:g} seconds (at most {hook} words), with no lead-in (never 'Imagine', 'So', 'Have you ever'), no greeting. "
    "NUMBERS: write them in digits, and speak a number only in the scene where it stands on the screen - in the title, in that scene's \"count\" or in its \"label\"; at most {nums} other number in the whole "
    "Short. Everyday words only - no expert word a viewer who never studied science would not know: say what a thing does or looks like. No greeting, no channel name, and never an ask (no like, follow, "
    "subscribe, comment, 'full video', 'link'). HUMAN VOICE: one sharp, warm person talking to a friend - never an announcer, a textbook or an AI. Never use these phrases: {tells}. "
    "A complete story in {lo:g} to {hi:g} seconds of speech (about {wlo} to {whi} words in all) - never a trailer and never a cut-down of a longer video.")
SHORT_SCENES_E = (
    "PICTURES. One picture a SCENE, and nobody in any of them: no person, no face, no hand, no body, no crowd (a street, a house or a car may stand in it, empty). THE FIRST PICTURE is the named thing with the "
    "event ALREADY under way, so big that it fills at least 40 percent of the frame, in its own light (day, or a lit night sky) - never the calm before it, never only its result. ONE PLACE: give \"place\": where "
    "all of it is seen from and in what light, in at most 16 words; EVERY picture is that same place in that same light, a little later in the same event (only what the event itself changes may look "
    "different), and says in its first words what is new in it. The second scene's picture is THE EXPLAINING PICTURE: how far, how fast or how much, drawn into that same place as a shape (a bright ring crossing "
    "the land, a measure line beside the thing). No text, no number and no logo in a picture: the words on the screen are the code's. Never the same picture twice.\n"
    "MOVE. Each picture becomes ONE moving clip of about 5 seconds while the camera stands still. Give every scene a \"move\": what moves in ITS picture, one clause of at most 12 words, ONE continuous "
    "physical motion that is seen within half a second (smoke climbs, water closes in, light spreads) and that goes on from the scene before - never a camera move, never a second action.")
SHORT_JSON_E = (
    "JSON only: {{\"title\": \"<= {title} characters, the plain what-if question\", \"subject\": \"the thing the title names, at most four words\", \"place\": \"where all of it is seen from, and its light\", "
    "\"beats\": [{{\"role\": \"<the beat's name from the format>\", \"line\": \"what the guide says: one sentence\", \"picture\": \"what the scene shows, nobody in it\", \"move\": \"what in that picture moves: "
    "one motion\", \"count\": \"what the counter reads as this scene begins\", \"count_to\": \"what it reads as this scene ends - on the last scene, and on the scene before the counter changes what it counts\", "
    "\"label\": \"a headline of at most {lw} words (not on the first scene; at least {ln} scenes have one)\", \"surprise\": \"1 on the first surprise's scene, 2 on the second's; on no other scene\"}}]}}")
SHORT_BRIEF = {
    "S1": ("FORMAT S1 \"THE SECOND IT CHANGED\". Four beats, in this order, each bigger than the one before: (1) picture - the impossible picture in the viewer's own "
           "room, the second the law changes; (2) consequence - what it does to him in the next minute; (3) consequence - a bigger one, outside his door; (4) question - "
           "ONE open question to the viewer that hands back to the first picture. The last line ends with a question mark."),
    "S2": ("FORMAT S2 \"WHAT WOULD YOU DO?\". Four beats, in this order: (1) power - the viewer gains or loses ONE power, shown as a picture; (2) personal - it touches "
           "someone or something he loves; (3) turn - the price nobody mentions; (4) choice - his own choice between two things, asked as a question with 'or' in it "
           "('would you ... or ...?')."),
    "S3": ("FORMAT S3 \"THE WHOLE THING IN 30 SECONDS\". ONE big idea told as ONE continuous camera move through one place, without a cut. Four beats, in this order: "
           "(1) idea - the whole idea in the hook; (2) why - the one reason it is true, as a picture; (3) scale - how big it gets; (4) return - the camera arrives back "
           "where it started and the last line says what the viewer now sees differently. No question is needed."),
    "A": ("FORMAT A \"IF THIS HAPPENED TO YOU\", WITH A CLOCK. The title asks the premise as ONE plain question, in the viewer's own place (your room, your bath, "
          "your street), with 'you' or 'your' in it: name that thing in \"subject\" (at most four words) and let the title ask about it. 7 to 10 SCENES, one beat each, each ONE sentence of "
          "about 8 to 11 words (3 to 4 seconds; the hook shorter), in this order: (1) shock - the thing already there in the viewer's own place at second 0, its sentence spoken to the viewer: it speaks to 'you' (your table, your bath); the promise on top of the "
          "screen is \"IF THIS ...\" in at most six words, with 'you' or 'your' in it (IF THIS HIT YOUR STREET); (2) clock - one scene for each moment after it, each bigger than the last, each with \"label\": the TIME "
          "PASSED since second 0 as a number and a unit (0.3 seconds, 5 minutes, 6 days), climbing from scene to scene; (3) verdict - the largest consequence, with its "
          "label, and \"verdict\": the answer to the title's question in exactly two words, stamped on the last scene; its line is left unfinished, ending in '...', "
          "so that the end runs into the start. Every scene's picture shows the subject in the viewer's world at that moment: every scene follows from the "
          "title's question, in order. THE BEATS IN TIME (UPDATE2 E1): inside the first 12 seconds (by the third scene) one scene shows what it does at YOUR scale - your body, your room or your street; before the verdict, ONE twist the viewer did not expect - "
          "what everyone would guess turns out wrong, in one scene; the verdict's scene is the biggest picture of the Short, its peak. "
          "The numbers live in the labels (the hook may say one)."),
    "B": ("FORMAT B \"YOUR FIRST DAY ...\", A NUMBERED SERIES TOLD TO YOU. The premise becomes a place the viewer lives in for a day (your first day on Mars, "
          "4,000 m under the sea, with no gravity): give the series its stem in \"series\" (at most 40 characters, beginning with 'Your'); the title is the stem "
          "and the day of the series as the prompt names it (SERIES DAY), e.g. 'Your First Days on Mars (Day 1)'. Name the place or thing of the premise in "
          "\"subject\" (at most four words): every scene's picture shows it. 12 to 16 SCENES, one beat each, each ONE sentence of about 8 to 11 words (about four "
          "seconds; the hook shorter), in this order: (1) arrive - the viewer arrives, a person-height view of the place, its sentence spoken to the viewer: it speaks to 'you' (you step out, your window); (2) hour - one scene for each moment of the day, each "
          "with \"label\": the clock of the day (07:00, 09:30), climbing; exactly once, two scenes in a row have the roles \"wrong\" - the way most people would do it - and "
          "\"right\" - the right way (each with its own label); (3) next - the evening, its line says what tomorrow brings. Give \"bar\": ONE word for what fills "
          "through the day (OXYGEN, HEAT, LOAD); the screen shows it filling. THE BEATS IN TIME (UPDATE2 E1): inside the first 12 seconds (by the third scene) one scene shows what the place does at YOUR scale - your body, your room or your street; "
          "the wrong / right pair is the twist the viewer did not expect; the last scene of the hours, before the evening, is the biggest picture of the "
          "Short, its peak. The numbers live in the labels (the hook may say one)."),
    "C": ("FORMAT C \"THE WHOLE STORY\": the whole what-if, from its first second to its end, told to the viewer INSIDE THIS ONE SHORT. The title asks the "
          "premise as ONE plain question beginning 'What if', at most 13 words, in everyday words, spoken to the viewer - 'you' or 'your' in it wherever the "
          "idea allows (What if your shadow walked away?) - no date, holiday, news story, real person or brand in it. Name "
          "the thing the title asks about in \"subject\" (at most four words): every scene's picture shows it. 30 to 42 SCENES, one beat each, each ONE sentence of "
          "8 to 12 words (about four seconds; the hook shorter), in this order: (1) shock - ONE scene: the thing already happening in the viewer's own place at "
          "second 0, its sentence spoken to the viewer (your garden, your bath); the promise on top of the screen is \"IF THIS ...\" in at most six words, "
          "with 'you' or 'your' in it; and "
          "the first seconds show the premise as a picture. (2) stage - 5 or 6 STAGES, each later than the last. Every scene of a stage carries the SAME "
          "\"label\": the TIME PASSED since second 0 as a number and a unit (10 seconds, 3 hours, 4 days, 40 years), climbing from stage to stage. Each stage "
          "is 4 to 7 scenes: what you see first; the ONE plain cause; what it does to you and to the people around you; and its last scene makes the next stage "
          "NEEDED - an open question or a danger, never filler and never 'but wait'. Each stage is bigger than the one before. In exactly ONE middle stage (never "
          "the first, never the last) two scenes in a row have the roles \"wrong\" - what most people would do - and \"right\" - what saves you; both carry "
          "that stage's label. (3) verdict - the last 3 or 4 scenes, under a label at least as late as the last stage's: the largest consequence; \"verdict\": "
          "the answer to the title's question in exactly two words, stamped on the last scene. The very LAST sentence is FINISHED and spoken to 'you': it ends "
          "with a full stop, never with '...'. Nothing is held back for another video: never 'full video', 'part 2', 'next time', 'tomorrow' at the end, "
          "'follow' or 'stay tuned'. THE BEATS IN TIME (UPDATE2 E1): inside the first 12 seconds (by the third scene) one scene shows what it does at YOUR scale - your body, your room or your street; the wrong / right pair is the twist "
          "the viewer did not expect, before the peak; the verdict's scenes are the biggest picture of the Short, its peak. The numbers live in the labels "
          "(the hook may say one)."),
    "D": ("FORMAT D \"THE COUNTED WHAT-IF\": ONE what-if that happens to the viewer, told along a COUNT, inside this one Short. The title asks the premise as "
          "ONE plain question, 'What if ...?', in everyday words, spoken to the viewer - 'you' or 'your' in it - that names the thing and never gives its answer "
          "away. Name the thing the title asks about in \"subject\" (at most four words): every scene's picture shows it. 12 to 20 SCENES, one beat each, each ONE sentence of 8 to 12 "
          "words (about four seconds; the hook shorter), in this order: (1) condition - ONE scene: the what-if already happening to the viewer at second 0, its "
          "sentence spoken to 'you'; that FIRST sentence says the condition AND its answer - the one true thing about it that nobody would guess - and never how "
          "it ends (only the last scene tells that): the title asks, the first SPOKEN sentence is a statement, never a question; its picture shows the impossible thing itself, "
          "big in the frame, already happening at second 0 - never the calm before it and never only the man's reaction; the promise on top of the screen names the thing and what it does, in at most six words; (2) count - one scene "
          "for each step of what follows, each bigger than the one before; every one carries \"label\": where the count stands - a number with its word or unit "
          "(60 seconds, Day 3, Step 2, or the bare number of a countdown) - moving ONE way from scene to scene, up or down, never back; TWO of the scenes after "
          "the first are the SURPRISES - what the viewer would not have guessed: mark the first with \"surprise\": 1 and the later one with \"surprise\": 2, and "
          "put the field on no other scene; the second one in the last quarter of the scenes; (3) ending - ONE scene, the last, "
          "with its label: where the count ends, and the only one that tells how it ends for the viewer. The numbers live in the labels (the hook "
          "may say one)."),
    "E": ("FORMAT E \"THE COUNTED EVENT\": ONE event that happens to ONE thing everybody knows by name (a volcano, the Sun, a coast), told while ONE counter runs. THE TITLE is ONE plain question, 'What if ...?', "
          "at most 60 characters, in everyday words, that names the thing and never gives its answer away (no part or day number in it): it stands on top of the screen from the first frame to the last. Name that "
          "thing in \"subject\" (at most four words), in the title's own word for it. 7 to 9 SCENES, one beat each, each ONE sentence of 13 to 16 words (about five seconds), never more than 17 words, in this "
          "order: (1) event - ONE scene: the first sentence, \"If <the event>, <the one true thing nobody would guess>.\"; (2) arrival - one scene for each thing that arrives, each bigger than the one before; "
          "the first of them is the explaining picture's; (3) ending - ONE scene, the last, and the only one that says how it ends, for 'you' who watched it. "
          "THE COUNTER: ONE real quantity of this event - the time until something arrives, a distance, a height - that the code draws on the screen, running from the first frame to the last. Give EVERY scene "
          "\"count\": what it reads as that scene begins, in at most four words and one number with its unit (SOUND ARRIVES IN 23:28, SEA LEVEL +3 M), the SAME words and unit in every scene, moving ONE way, up or "
          "down, never back and never the same number twice. The last scene also gives \"count_to\": what it reads on the last frame. ONCE, when the counter has run out, it may change what it counts: the scene before "
          "the change gives \"count_to\" too (SOUND ARRIVES IN 0:00), and the next scene's \"count\" begins the new one. "
          "THE HEADLINES: at least 3 scenes after the first carry \"label\": what just arrived, or how fast, in at most 5 words (767 MPH, THE GROUND SHAKES FIRST). "
          "THE SURPRISES: TWO of the scenes after the first are what the viewer would not have guessed: mark the first with \"surprise\": 1 (the second or third scene) and the bigger one with \"surprise\": 2 "
          "(in the last third of the scenes), and put the field on no other scene."),
}
SHORT_SCENES_D = ("PICTURES. One picture a SCENE: what the screen shows while the scene's sentence is said, in the viewer's own world (a phone screen in daylight "
                  "shows it plainly), never the same picture twice. The viewer is SHOWN: 'you' on the screen is ONE man, the same man in every scene he is in. Write "
                  "him as 'the man' and say what he does and where he stands; never describe his face, his hair or his clothes (the pictures take them from his "
                  "own sheet), and never put a second person beside him. A scene whose picture has NO person in it - the thing itself, close and bright, a cutaway "
                  "or its inside - carries \"figure\": false; at least one scene in four is such a picture. No text or logo in a picture, no courtroom.\n"
                  "MOVE. Each picture becomes a moving clip while the camera holds still. Give every scene a \"move\": who or what in ITS picture does what, one "
                  "clause of at most 12 words, ONE physical motion that is seen within half a second (the updraft jerks the man upward; water creeps over his "
                  "eye) - never a camera move, never a second action.")      # STAGE 1 D1: the PICTURES paragraph of a form that shows its figure (D)
SHORT_SCENES = ("PICTURES. One picture a SCENE: what the screen shows while the scene's sentence is said - the subject itself, close and bright (B's arrival: the place itself, at person height), in the viewer's "
                "own world (a phone screen in daylight shows it plainly), never the same picture twice. The FIRST scene's picture is seen through the viewer's "
                "own eyes - first person, eye level, his hands or feet where natural - with the thing already moving: the hero clip opens the Short on it. No faces of people, no text or logo in a picture, no "
                "courtroom.")      # JOB 3: the PICTURES paragraph of SHORT_HOUSE for a format whose camera is scenes
SHORT_JSON_SCENES = ("JSON only: {{\"title\": \"<= 60 characters, the plain question\", \"subject\": \"the thing the title asks about, at most four words\", "
                     "\"promise\": \"IF THIS ..., at most {pw} words, on top of the screen for the first seconds\", \"beats\": [{{\"role\": \"<the beat's name from the "
                     "format>\", \"line\": \"what the guide says: one sentence\", \"picture\": \"what the scene shows\", \"label\": \"the scene's label (none on the "
                     "first scene)\"}}], \"verdict\": \"two words\"}}")
SHORT_JSON = ("JSON only: {{\"title\": \"<= 60 characters\", \"promise\": \"the promise in at most {pw} words, shown as text on the first frame\", \"beats\": [{{\"role\": "
              "\"<the beat's name from the format>\", \"line\": \"what the guide says\", \"picture\": \"what the viewer sees\"}}]}}")
SHORT_SIGHTS = ("SIGHTS. The camera is the viewer's own eyes and it TRAVELS and LOOKS: it walks in, looks up, looks at the thing the words name, looks down "
                "at his own hands or body ONLY when the sentence is about them, turns, stumbles out. Give EVERY sentence of a beat its own sight - what his eyes see "
                "while that sentence is said, in the field \"sights\" (one entry per sentence, in order). The FIRST sight is the most arresting sight of the "
                "topic, the thing itself, in light a phone screen shows in daylight. Never the same thing twice in a row. No faces of people, no text or logo in a "
                "picture, no courtroom.")      # PR14: the PICTURES paragraph of SHORT_HOUSE for a format whose camera is cut, with SHORT_SIGHTS_ON
SHORT_JSON_SIGHTS = ("JSON only: {{\"title\": \"<= 60 characters\", \"promise\": \"the promise in at most {pw} words, shown as text on the first frame\", \"beats\": [{{\"role\": "
                     "\"<the beat's name from the format>\", \"line\": \"what the guide says\", \"picture\": \"the beat's first sight\", \"sights\": [\"what the viewer's eyes "
                     "see during the line's first sentence\", \"... its second sentence\"]}}]}}")
SHORT_SIGHTS_VIEWS = ("SIGHTS. Give EVERY sentence of a beat its own sight - the picture on screen while that sentence is said - in the field \"sights\" "
                      "(one entry per sentence, in order), and give every sight a VIEW in the field \"views\" (one per sight, in order), chosen for what makes a "
                      "stranger stop and watch: \"close\" = an outside camera close on the thing the sentence is about, the thing fills the frame (the usual "
                      "view); \"unseen\" = inside the thing or a cutaway of it, what eyes cannot see; \"eyes\" = through the viewer's own eyes, ONLY "
                      "where that is the stronger picture. The FIRST sight shows the thing the promise names, close and bright - never \"eyes\", never an empty "
                      "room or a dark place. At least one of the first three sights is \"unseen\". Never the same thing twice in a row. No faces of people, no "
                      "text or logo in a picture, no courtroom.")      # PR14 step 3 (owner's item 606): the SIGHTS paragraph with SHORT_VIEWS_ON - first person is not a rule
SHORT_PAYOFF = ("PROMISE AND PAYOFF. The promise now stands at the top of the screen for seconds, until the payoff is said: write it for the screen - "
                "a plain question or claim of at most {pw} words with the viewer in it (you, your), about a thing the viewer knows from their own life "
                "(their body, food, home, a street, the weather, an animal they have met); no place name, no word a twelve-year-old would not know. "
                "Then give the Short a \"payoff\": at most {n} words shown big at the top of the screen once it is said - the answer in the viewer's "
                "terms, with the number when the film has one, never the promise again - and \"payoff_at\": the number of the sentence that says it (counting every "
                "sentence of every beat, 1 = the first; never the first).")      # PR14 step 3: with SHORT_PAYOFF_ON
SHORT_RUBRIC = ("Rank these scripts for a vertical Short of a first-person science what-if channel, best first, as a viewer swiping a feed. Judge ONLY what a viewer would "
                "feel: (1) would you stop on the first sentence; (2) does it happen to YOU; (3) one clear idea a stranger gets on one listen; (4) does every line bring "
                "something new; (5) does the last line make you want to hear the first line again; (6) is it true to the science; (7) does it sound like a person talking, not like an AI or an advert. Scripts are anonymous; never guess "
                "who wrote them.")
_SCUR = {"key": ""}          # the Short format of the Short being made in this process
_W3 = re.compile(r"[a-z']+")

def short_use(key):
    """Make `key` the format of the Short in the making ('' = none)."""
    _SCUR["key"] = key if key in SHORTS else ""

def short_current(): return _SCUR["key"]

class short_using:
    """with formats.short_using("S1"): ... - the Short format for the work inside, the previous one restored afterwards."""
    def __init__(self, key): self.key = key
    def __enter__(self): self.prev = short_current(); short_use(self.key); return self
    def __exit__(self, *a): short_use(self.prev); return False

def short_name(key): return SHORTS[key]["name"] if key in SHORTS else ""

def short_hooks(key):
    """COMPANY C3: the hook archetypes a Short of format `key` can open on (the format's own "hooks", else every one of SHORT_HOOKS). UPDATE 1 U6: with
    SHORT_OPENINGS_2_ON, A and B also open on their measured kind (SHORT_OPENING_OF), so the learning core has two to rotate."""
    base = tuple((SHORTS.get(key) or {}).get("hooks") or SHORT_HOOKS)
    more = SHORT_OPENING_OF.get(key)
    return base + (more,) if more and more not in base and S("SHORT_OPENINGS_2_ON", bool) else base

def short_len(key):
    """(shortest, longest) seconds a Short of this format may be (SHORT_MIN_S and the format's own cell: levers of D14)."""
    if SHORTS.get(key, {}).get("camera") == "scenes": _, lo, hi = scenes_cells(key); hi = min(hi, PLATFORM_MAX_S); return min(lo, hi), max(lo, hi)        # JOB 3: a format of scenes has its own shortest; PART B C: never past the platform's three minutes
    lo = S("SHORT_MIN_S", float); hi = S(SHORTS[key]["max_s"], float) if key in SHORTS else lo
    return lo, max(lo, hi)

def word_band(key, wps=None, near=(0.9, 0.85)):
    """(fewest, most) words a Short of this format is written in. JOB 30 E5: a form with a pace of its own (D) AIMS AT THE FILM JUDGE'S WORDS A
    SECOND (filmjudge.GATES["words_per_s"], read when asked - no copy kept): the counts that stay inside the format's seconds at EVERY pace the
    judge passes - its shortest length spoken at the judge's fastest, to its longest spoken at the judge's slowest (lengths that leave no such
    count: both at the middle of the judge's band). Any other format, as before: its seconds at `wps` (SHORT_WPS when None), drawn in by `near`."""
    lo, hi = short_len(key)
    if event(key): slow, fast = event(key)["words_s"]; return int(math.ceil(lo * fast - 1e-9)), int(hi * slow + 1e-9)      # FORM E: its own words a second, the same rule: inside its seconds at every pace
    if pace(key):
        from whatifs import filmjudge as FJ
        slow, fast = (float(x) for x in FJ.GATES["words_per_s"]); a, b = int(math.ceil(lo * fast - 1e-9)), int(hi * slow + 1e-9)
        return (a, b) if a <= b else (int(lo * (slow + fast) / 2), int(hi * (slow + fast) / 2))
    if wps is None:
        from whatifs.org.shortseat import _wps
        wps = _wps()
    return int(lo * wps * near[0]), int(hi * wps * near[1])

def scenes_cells(key):
    """JOB 3: (share, shortest s, longest s) of a format whose camera is "scenes", each read from its own cell by name (levers of D14)."""
    if key == "B": return S("SHORT_SHARE_B", int), S("SHORT_MIN_S_B", float), S("SHORT_MAX_S_B", float)
    if key == "C": return S("SHORT_SHARE_C", int), S("SHORT_MIN_S_C", float), S("SHORT_MAX_S_C", float)      # PART B C: the whole story
    if key == "D": return S("SHORT_SHARE_D", int), S("SHORT_MIN_S_D", float), S("SHORT_MAX_S_D", float)      # STAGE 1 D1: the counted what-if
    if key == "E": return S("SHORT_SHARE_E", int), S("SHORT_MIN_S_E", float), S("SHORT_MAX_S_E", float)      # FORM E: the counted event
    return S("SHORT_SHARE_A", int), S("SHORT_MIN_S_A", float), S("SHORT_MAX_S_A", float)

WRITE_SCENES = 16            # PART B C: the most scenes the writing allowance of one Short (REPLAN_SHORT_INR) and its 1,500 answer tokens were set for (format B)

def short_scale(key):
    """PART B C (the desk's ruling 1): how many times one Short's WRITING a format costs - 1 up to WRITE_SCENES scenes (S1-S3, A, B: as before), else its
    most scenes over WRITE_SCENES (C: 42 / 16): every script, the jury and the fix are that much longer."""
    hi = ((SHORTS.get(str(key or "")) or {}).get("scenes") or (0, 0))[1]
    return max(1.0, hi / float(WRITE_SCENES))

def short_tokens(key):
    """PART B C: the answer tokens one writing of a Short of `key` may use - 1,500 as before, more for a format of more scenes (C: about 4,000)."""
    return int(round(1500 * short_scale(key)))

def short_shares():
    """{format: share} of the Short formats that can be picked now (switched on, share above 0)."""
    return {k: v for k, v in ((k, max(0, scenes_cells(k)[0] if f.get("camera") == "scenes" else S(f["share"], int))) for k, f in SHORTS.items() if f["status"] == "on") if v}

# MEND2 M2 ruling 6: format B ("Your first day": you arrive, hour by hour, the next day) is made only of a premise that names a place you arrive at or
# a span of a day or more; "mercury" is not in the list (a pool of the metal is no place to spend a day; the planet is said with "planet")
B_PREMISE = re.compile(r"\b(day|days|week|weeks|weekend|month|months|year|years|night|nights|morning|planet|planets|moon|moons|mars|venus|jupiter|saturn|titan|"
                       r"europa|pluto|neptune|uranus|orbit|space\s+station|spaceship|ocean|oceans|sea|seabed|seafloor|island|desert|jungle|antarctica|arctic|"
                       r"city|cities|town|village)\b", re.I)

def short_pick(episode, history=(), premise=""):
    """The format of a new Short. SHORT_FORMAT_FORCE (or the env var WI_SHORT_FORMAT) wins. Otherwise the format furthest below its share among the last
    ten Shorts (`history`: their formats, newest first), so 40 / 40 / 20 is 4, 4 and 2 of ten and never a coin; the first Short of a Sheet is drawn by its id.
    MEND2 M2 ruling 6: a premise (given) that names no place and no day (B_PREMISE) skips B - unless B is the only format with a share."""
    force = str(os.environ.get("WI_SHORT_FORMAT") or S("SHORT_FORMAT_FORCE") or "").strip().upper()
    if force in SHORTS and SHORTS[force]["status"] == "on": return force
    sh = short_shares()
    if premise and "B" in sh and not B_PREMISE.search(str(premise)):
        alt = {k: v for k, v in sh.items() if k != "B"}
        if sum(alt.values()): sh = alt
    if not premise and sh.get("C") and sum(v for k, v in sh.items() if k != "C"):      # PART B C, rule h10 (the desk, 12 Dec): the mix yields before any tool -
        w = whole_carried(write=True)                                                 # a whole story only while the month's money carries one more with every tool on
        if w["made"] >= w["carried"]: sh = {k: v for k, v in sh.items() if k != "C"}
    total = sum(sh.values())
    if not total: return "S1"
    hist = [h for h in history if h in SHORTS][:10]
    if not hist:
        x = int(hashlib.sha1(str(episode).encode("utf-8")).hexdigest(), 16) % total; acc = 0
        for k, v in sh.items():
            acc += v
            if x < acc: return k
    n = len(hist) + 1; order = list(sh)
    return max(order, key=lambda k: (round(sh[k] / total - hist.count(k) / n, 6), -order.index(k)))

_CARRY = threading.local()

def plan_shares():
    """PART B C, rule h10; THIRD PR T2 (the desk's ruling, 12 Dec 2026): the shares the month's MONEY PLAN counts (governor.short_inr, plan_parts) -
    short_shares() as they are, except format C, which is counted at the whole stories the month carries (whole_carried: the room of the plan at the
    REAL limit with nothing yielding), its other slots at the other formats' shares. C at 0 (as it ships): short_shares(), as before."""
    sh = short_shares()
    if not sh.get("C"): return sh
    rest = {k: v for k, v in sh.items() if k != "C"}
    if not sum(rest.values()): return sh
    if getattr(_CARRY, "busy", False): return rest
    w = _carry(); n = max(1, w["n"]); tot = float(sum(sh.values())); c = min(n, w["carried"]) / n; r = float(sum(rest.values()))
    return dict({k: tot * (1 - c) * v / r for k, v in rest.items()}, C=tot * c)

CARRY_MEMO_S = 5.0           # THIRD PR T2: a reading of the room for whole stories is used again for at most this many seconds (as governor.YIELD_MEMO_S)

def _carry(now=None):
    """THIRD PR T2 (the desk's ruling, 12 Dec 2026): A WHOLE STORY NEVER MAKES A TOOL YIELD AND NEVER LOWERS A COUNT. The month's plan of builder M
    (governor.plan_parts) priced at the month's REAL limit with NOTHING yielding - the long videos with the safety margin, the month's Shorts (the push's
    count while it runs) every one at the other formats' price, the reserve kept, the sound line as the library stands, the hero clip paid for every
    hero second (clips.hero_usd_s) - leaves `room_inr`; a whole story costs `extra_inr` more than an A Short (costguard's own lines but a Short's share of
    the month's sound line, which stays one figure a month: its writing, voice, pictures and stranger; the writing estimate follows the measured bill, WS9). `wanted` = the whole stories the mix asks of the month's Shorts, at
    least one while C's share is above 0; `carried` = the most of them the room pays (0 when not even one fits: no floor is forced, the slot is made as
    A or B). `all_in_inr` = the ONE figure a month for AI, services and GitHub's machines (the cap cells + GITHUB_MONTH_MOST_INR), at which the plan
    carries all `wanted` (rounded up to Rs 10; worked out, never typed). Read again whenever a Short is planned; used again for CARRY_MEMO_S."""
    import math, time
    from whatifs import governor as G, costguard as CG, clips as CL, core as _core
    sh = short_shares(); rest = {k: v for k, v in sh.items() if k != "C"}
    out = {"n": 0, "wanted": 0, "carried": 0, "c_inr": 0.0, "other_inr": 0.0, "extra_inr": 0.0, "room_inr": 0.0, "all_in_inr": 0}
    if not sh.get("C") or not sum(rest.values()): return out
    now = now or _core.now_utc(); sto = _core.settings()
    key = (now.strftime("%Y-%m-%d"), G.env_key(), len(_core.safe_rows("Sound_Library")), S("BUDGET_FLOOR_INR"), S("BUDGET_CEILING_INR"))
    hit = G._YMEMO.get("carry")
    if hit and hit[0] is sto and hit[1] == key and time.monotonic() - hit[2] < CARRY_MEMO_S: return dict(hit[3])
    was = getattr(_CARRY, "busy", False); _CARRY.busy = True
    try:
        hero = CL.hero_usd_s()
        with G.assume((), None): var = G.sound_plan(now)["line_usd"] if G._tools_live() else 0.0
        with G.assume((), var):                                                      # every tool on, the sound line as the library stands
            def own(f): return CG.total([l for l in CG.lines("short", fmt=f) if l["key"] != "sound"])      # the month's sound line is ONE figure a month (the
            p = G.plan_parts(); c_inr = own("C")                                                             # library's need) spread over the Shorts made: a C made
            base = "A" if "A" in rest else min(rest, key=own)                                                # instead of an A saves none of it; the desk: C's extra
            o_inr = own(base)                                                                                # over an A Short
        lim = G.limit_inr()
    finally: _CARRY.busy = was
    n = int(p["n_short"]); tot = float(sum(sh.values()))
    wanted = max(1, int(round(n * sh["C"] / tot))) if n else 0
    room = p["left"] - hero * p["secs"] * p["u"]; extra = max(0.0, c_inr - o_inr)
    carried = wanted if extra <= 1e-9 else max(0, min(wanted, int(math.floor(room / extra + 1e-9))))
    need = lim + wanted * extra - room
    out.update(n=n, wanted=wanted, carried=carried, c_inr=round(c_inr, 1), other_inr=round(o_inr, 1), extra_inr=round(extra, 1), room_inr=round(room, 1),
               all_in_inr=int(math.ceil(need / 10.0 - 1e-9) * 10) + int(round(max(0.0, S("GITHUB_MONTH_MOST_INR", float)))))
    G._YMEMO["carry"] = (sto, key, time.monotonic(), dict(out))
    return out

def whole_carried(now=None, write=False):
    """PART B C, rule h10; THIRD PR T2: how many whole stories (format C) this month's money carries with every tool on and the hero paid (_carry), and
    `made` - the whole stories made this month. The draw (short_pick) gives a C only while fewer than `carried` were made; else the slot goes to A or B:
    the month's Shorts are always made, no tool yields and no hero second is lost for a whole story. write=True keeps the reading in cell WHOLE_CARRIED
    ('N of M|all-in figure (0 when all are carried)|month|when') for the dashboard's line (dash._whole_line)."""
    from whatifs.core import now_utc, set_setting, iso, parse_iso
    now = now or now_utc(); mk = now.strftime("%Y-%m")
    out = dict(_carry(now), made=0)
    if not out["wanted"]: return out
    from whatifs import shorts2 as SH
    out["made"] = sum(1 for r in SH._rows() if str(r.get("format") or "") == "C" and not SH._followup(r) and SH._made(r) and not SH._kept(r)
                      and parse_iso(r.get("ts")) and parse_iso(r["ts"]).strftime("%Y-%m") == mk)
    if write:
        val = f"{out['carried']} of {out['wanted']}|{out['all_in_inr'] if out['carried'] < out['wanted'] else 0}|{mk}"
        if str(S("WHOLE_CARRIED") or "").split("|")[:3] != val.split("|"):
            set_setting("WHOLE_CARRIED", val + "|" + iso())
            from whatifs.core import log; log("Shorts: " + whole_note(), "INFO")      # the reading changed: one line (the dashboard reads the cell)
    return out

def whole_note():
    """PART B C, rule h10; THIRD PR T2: the log's line of the reading in cell WHOLE_CARRIED: the money carries N of M whole stories this month, and,
    while N is under M, the one all-in figure a month that carries all M ('' when no whole story is wanted)."""
    p = str(S("WHOLE_CARRIED") or "").split("|")
    if len(p) < 3 or " of " not in p[0]: return ""
    n, m = p[0].split(" of "); x = int(p[1] or 0)
    if int(m) <= 0: return ""
    return f"this month's money carries {n} of {m} whole stories" + (f"; Rs {x:,} a month for AI, services and GitHub's machines would carry all {m}" if int(n) < int(m) and x > 0 else "")

# UPDATE 1 U7 (13 Dec 2026): the title of formats A and C in two arms, half and half until our own numbers decide (shorts2.title_form): today's ONE plain
# question, and a plain statement with 'you' or 'your' in its first three words and no question mark (the count of 12 Dec, small channels: 'you/your' in the
# first words 72 of 278 = 26% hits against 72 of 466 = 15% in the same channels; no question mark 117 of 556 = 21% against 89 of 612 = 15%). B's series title stays.
TITLE_FORMS = ("question", "statement")
TITLE_STATEMENT = {
    "A": ("The title asks the premise as ONE plain question, in the viewer's own place (your room, your bath, your street), with 'you' or 'your' in it: name that thing in \"subject\" (at most four words) and let the title ask about it.",
          "The title says the premise as ONE plain statement, in the viewer's own place (your room, your bath, your street): 'you' or 'your' among its first three words, NO question mark and one or two key words in CAPITALS (Your bath is BOILING): name that thing in \"subject\" (at most four words) and let the title name it."),
    "C": ("The title asks the "
          "premise as ONE plain question beginning 'What if', at most 13 words, in everyday words, spoken to the viewer - 'you' or 'your' in it wherever the "
          "idea allows (What if your shadow walked away?) - no date, holiday, news story, real person or brand in it.",
          "The title says the premise as ONE plain statement, at most 13 words, in everyday words, spoken to the viewer: 'you' or 'your' among its first three "
          "words, NO question mark and one or two key words in CAPITALS (Your shadow WALKS AWAY for a day) - no date, holiday, news story, real person or brand in it."),
}

# JOB 38 (G3): YouTube's inauthentic-content policy names templated storylines - the same situation with the same outcome. Each form D brief carries
# ONE outcome, the least used in the channel's last 8 Shorts (ties: in this order); a winner's follow-up never takes its winner's outcome.
OUTCOMES = ("does not survive", "survives", "a twist", "partly survives")
OUTCOME_WORDS = {"does not survive": "you do not survive it", "survives": "you survive it", "a twist": "it ends on a twist you did not see coming",
                 "partly survives": "you partly survive it: you make it through, but it costs you something"}

def outcome_words(outcome): return OUTCOME_WORDS.get(str(outcome or ""), "")

def pick_outcome(recent, avoid=""):
    """JOB 38 (G3): the outcome least used among `recent` (the outcomes of the channel's last 8 Shorts, newest first; blanks count for none), never
    `avoid`; ties go to the one unused longest (DESK B3+: the first in the list alone gave two Shorts running one ending), then to the first in OUTCOMES."""
    seen = [str(o or "") for o in recent]
    return min((seen.count(o), -_unused(o, seen), i, o) for i, o in enumerate(OUTCOMES) if o != avoid)[3]

def _unused(x, seen):
    """How many Shorts ago `x` was last seen (`seen`: newest first); never seen = longer ago than all of them."""
    return seen.index(x) if x in seen else len(seen)

# DESK B3+ (22 Dec 2026): NO SHORT LIKE THE ONES JUST BEFORE IT. YouTube's policy names the same situation told the same way over and over; form D had one
# opening, one stake (the viewer's life) and one count, so five in a row felt like one. A form whose row says "vary" takes another opening, stake and
# count each time. The code only NAMES a repeat, for the writer's existing fix rounds (short_kept_issues); nothing below may ever hold a Short, or be read
# by short_kept_report (the gate). That turning the OPENING wins views is NOT proven; the stake and the ending rest on the policy's own words.
TURNS = {"opening": 2,       # a kind of opening rests for this many Shorts: of four kinds two stay free to be drawn (a judgment)
         "stake": 2,         # the same for a stake, for the same reason
         "count": 1,         # a unit of the count rests for one Short: a story truly has two or three units, not five (a judgment)
         "back": 10,         # opening + stake + count together, and the last line, against this many Shorts: the window short_kept_report compares scripts in
         "words": 3,         # so many words at either end of the last line: opener()'s three words
         "topics": 5,        # the bench's first so many premises may change places for another scene: wide enough to find one, still the judges' best (a judgment)
         "families": 2}      # ... whose premise family is none of the last so many Shorts'
STAKES = {"life": "whether you live", "body": "what it does to your body", "home": "your home and the people near you",
          "day": "how your ordinary day breaks", "sight": "a sight nobody gets to see"}
_UNIT = (("years", r"\b(?:year|centur|month)"), ("days", r"\b(?:day|week|hour|night)"), ("minutes", r"\b(?:minute|second)"), ("steps", r"\b(?:step|kilomet|met(?:re|er)|km\b|mile|floor|degree)"))
_COMMAND = (r",\s*(?:then\s+|just\s+)?(?:don't|do not|never|always|do|get|go|run|walk|stay|stop|keep|hold|grab|take|leave|move|drop|lie|sit|stand|turn|climb|jump|swim|step|cover|close|open|"
            r"shut|lock|look|listen|watch|count|charge|call|breathe|drink|eat|pack|pull|push|put|save|bring|find|follow|hide|check|touch|wait|warn|tell|try|use|wear)\b")
_NUM = (r"(?:\d|(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|half|a hundred|hundred|a thousand|"
        r"thousand|a million|noon|midnight|dawn|dusk|sunrise|sunset)\b)")
_OPENS = (("what_if", r"what if\b"), ("if_command", r"if\b.*" + _COMMAND), ("if_flip", r"if\b"), ("when", r"when\b"),
          ("number", r"(?:(?:in|for|at|on|by|after|every|within)\s+)?(?:(?:about|just|only|minus|day|hour|minute|night|week|year)\s+)?" + _NUM), ("this_here", r"(?:this|these|that)\b"))
_DEATH = re.compile(r"\byou\b[^.,;!?]*\b(?:die|dead|killed|survive)\b|\bkills? you\b", re.I)      # the viewer's own end - a house that does not survive is the home's stake

def opening_of(line):
    """The kind of opening a Short really has, read from its first sentence by code (never the writer's word for it): one of form D's kinds, "this_here"
    (its fifth until 22 Dec), "what_if" (spoken), "plain" for any other, "" for none."""
    from whatifs.org import shortseat as SEAT
    t = re.sub(r"^\W+", "", SEAT.hook({"beats": [{"line": line}]}).lower().replace("\u2019", "'"))
    return next((k for k, rx in _OPENS if re.match(rx, t)), "plain") if t else ""

def count_kind(sc):
    """What a Short counts in, read from the labels of its count: "countdown" (bare numbers), years, days, minutes, steps, else the labels' own first word
    ("tonnes"); "" with no label."""
    labels = [str(b.get("label") or "").strip().lower() for b in ((sc or {}).get("beats") or []) if isinstance(b, dict) and b.get("role") == "count"]
    t = " ".join(labels)
    if any(labels) and not re.search(r"[a-z]", t): return "countdown"
    return next((k for k, rx in _UNIT if re.search(rx, t)), "") or (re.findall(r"[a-z]+", t) or [""])[0]

def _stake(sc):
    b = next(iter((sc or {}).get("beats") or []), None); k = str(b.get("stake") or "").strip().lower() if isinstance(b, dict) else ""
    return k if k in STAKES else ""

def turns_text(sc, fmt):
    """What a Short's row says it was (Specials "turns": the script cell keeps the spoken lines only); "" for a form without "vary"."""
    return f"stake={_stake(sc)};count={count_kind(sc)}" if (SHORTS.get(fmt) or {}).get("vary") else ""

def past_turns(last=None):
    """[{opening, stake, count, last}] of the Shorts before (`last`: rows {id, script}, newest first; None = shorts2.history()): opening and last line from
    the words spoken, stake and count from the row's "turns". What a row does not say is "", and "" never counts as a repeat. Never raises."""
    row = {}
    try:
        from whatifs import shorts2 as SH
        if last is None: last = SH.history()
        row = {str(r.get("id")): str(r.get("turns") or "") for r in SH._rows()}
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"the last Shorts' stakes and counts were not read ({scrub(e)[:100]}) - a repeat of them is not named", "WARN")
    out = []
    for r in [r for r in last or () if isinstance(r, dict)][:TURNS["back"]]:
        said = [x for x in str(r.get("script") or "").splitlines() if x.strip()]; t = dict(p.split("=", 1) for p in row.get(str(r.get("id")), "").split(";") if "=" in p)
        out.append({"opening": opening_of(said[0]) if said else "", "stake": t.get("stake", ""), "count": t.get("count", ""), "last": said[-1] if said else ""})
    return out

def free_openings(fmt, last=(), past=None):
    """The kinds of opening the next Short of a "vary" form may take: none that the last TURNS["opening"] Shorts really opened with, the one unused longest
    first (so the kinds take equal turns, whichever way shorts2.hook_for draws); [] for any other form."""
    if not (SHORTS.get(fmt) or {}).get("vary"): return []
    seen = [p["opening"] for p in (past_turns(last) if past is None else past)]
    return sorted((h for h in short_hooks(fmt) if h not in seen[:TURNS["opening"]]), key=lambda h: -_unused(h, seen))

def variant_kinds(fmt, hook, last=()):
    """The desk's writing ruling, 22 Dec (section 4, point 3): THREE SCRIPTS, THREE OPENINGS - the kinds a Short's scripts are asked for, in turn: the
    drawn one, then the form's others, the one unused longest first. A kind that rests may be among them: the blind jury picks the best opening, not
    the rota. [] for a form without "vary"."""
    if not (SHORTS.get(fmt) or {}).get("vary"): return []
    seen = [p["opening"] for p in past_turns(last)]
    return [hook] + sorted((h for h in short_hooks(fmt) if h != hook), key=lambda h: -_unused(h, seen))

def variant_line(kind, hook):
    """The words that give ONE script the opening `kind` in place of its brief's HOOK ARCHETYPE `hook` (the brief itself stays one for all, so it is
    still cached); '' for the drawn kind, and for one no writer is asked for ("plain")."""
    return "" if kind == hook or kind not in SHORT_OPENINGS else f"YOUR OPENING (this script's own; it takes the place of the brief's HOOK ARCHETYPE): {kind} - {SHORT_OPENINGS[kind]}.\n"

def said_opening(sc, fmt, drawn=""):
    """Section 4, point 2: the kind of opening a Short's row and the learning core are told - the one its first sentence really has (a form with "vary":
    three kinds are asked for, and a later rewrite may change it), else the one `drawn`."""
    return opening_of((short_lines(sc) or [""])[0]) if (SHORTS.get(fmt) or {}).get("vary") else drawn

def _free_stakes(past): return "; ".join(f"{k} ({w})" for k, w in STAKES.items() if k not in [p["stake"] for p in past[:TURNS["stake"]]])

def _ends(line):
    from whatifs.org import audience as AUD
    w = _W3.findall(AUD.spoken(line).lower()); return {"first " + " ".join(w[:TURNS["words"]]), "last " + " ".join(w[-TURNS["words"]:])} if w else set()

D_TITLE_MAX = 60             # the characters of form D's title (SHORT_JSON_SCENES says the same number to the writer)

def d_title_issues(title):
    """Desk order of 22 Dec 2026 (slate, point 1): FORM D'S ONE TITLE RULE, as its brief says it (JOB 56) - one plain question, 'What if ...?', spoken to
    the viewer ('you' or 'your' in it), at most D_TITLE_MAX characters. Read by form D's own check (variety_issues: advice for the writer, never a hold)
    and by the launch slate's (shorts2.slate_issues). [] = the title keeps it."""
    t = " ".join(str(title or "").split()); p = []
    if not re.match(r"what if\b", t, re.I) or not t.endswith("?") or t.count("?") != 1: p.append("the title is not ONE plain question 'What if ...?'")
    if not re.search(r"\byours?\b|\byou\b", t, re.I): p.append("the title does not speak to the viewer ('you' or 'your' in it)")
    if len(t) > D_TITLE_MAX: p.append(f"the title has {len(t)} characters (at most {D_TITLE_MAX})")
    return p

def slate_mark(sc):
    """The launch slate row whose fixed words this script carries: the code's own field "slate" on its FIRST BEAT (shorts2._pin_slate); "" = none."""
    b = next(iter((sc or {}).get("beats") or []), None) if isinstance(sc, dict) else None
    return str(b.get("slate") or "") if isinstance(b, dict) else ""

def variety_issues(sc, fmt, last=()):
    """What makes this Short like the ones just before it, each as ONE instruction a rewrite can follow ([] = nothing, or a form without "vary"). ADVICE for
    the writer's existing fix rounds, never a gate: a repeat that is left goes on (shorts2.write says it in the log) and the next Short keeps away from it.
    The desk, 22 Dec: a slate Short (slate_mark) draws no word on its opening, its count or the three together - the code puts those words back, and a
    round paid for them repairs nothing."""
    if not (SHORTS.get(fmt) or {}).get("vary"): return []
    lines = short_lines(sc) or [""]; past = past_turns(last); op, stake, count = opening_of(lines[0]), _stake(sc), count_kind(sc); out = []
    slate = slate_mark(sc); taken = lambda k, v: bool(v) and not (slate and k in ("opening", "count")) and v in [p[k] for p in past[:TURNS[k]]]
    if taken("opening", op):
        out.append(f"SAME OPENING AGAIN: one of the last {TURNS['opening']} Shorts opened this way too ({op}). Begin the first sentence another way: "
                   + "; ".join(f"{k} - {SHORT_OPENINGS[k].split('. ')[0]}" for k in free_openings(fmt, past=past)))
    if not stake: out.append(f"NO STAKE: the first beat has no \"stake\" of the list. Write on it the id of the one this premise truly has: {_free_stakes(past)}")
    elif taken("stake", stake): out.append(f"SAME STAKE AGAIN: one of the last {TURNS['stake']} Shorts had the stake '{stake}' too. Tell what else is truly at stake here and write its id on the first beat: {_free_stakes(past)}")
    if taken("count", count): out.append(f"SAME COUNT AGAIN: the last Short's labels ran in {_unit_words(count)} too. Run this count in another unit the story truly has (bare numbers counting down, minutes, days, years, steps)")
    if not slate and not out and all((op, stake, count)) and (op, stake, count) in [(p["opening"], p["stake"], p["count"]) for p in past]:
        out.append(f"SAME THREE AGAIN: an earlier Short had this opening ({op}), this stake ({stake}) and this count ({count}) together. Change one of the three")
    if any(_ends(lines[-1]) & _ends(p["last"]) for p in past): out.append("SAME LAST LINE AGAIN: the last line begins or ends with the same three words as an earlier Short's. Close in other words")
    if stake and stake != "life" and _DEATH.search(lines[0] + "\n" + lines[-1]):
        out.append(f"NOT THE STAKE IT NAMES: the stake is '{stake}', but the first or the last line is about the viewer's own death or survival. Say there what becomes of that stake")
    t = str((sc or {}).get("title") or ""); bad = d_title_issues(t)
    if bad: out.append(f"THE TITLE: '{t[:80]}' - " + "; ".join(bad) + ". Write it as one plain what-if question to the viewer")      # the desk, 22 Dec: the slate's rule and form D's are one
    first = _first_sentence(lines[0]).rstrip(" \"')")      # JOB 56: the title asks the what-if; the first SPOKEN sentence answers it (advice for the fix rounds, never a gate)
    if first.endswith("?"):
        out.append(f"THE FIRST SENTENCE IS A QUESTION: '{first[:80]}'. The title asks the question; the first spoken sentence is a statement that says the condition and the one true thing about it that nobody would guess, with a full stop")
    return out

ROTA = ("SAME OPENING AGAIN:", "SAME THREE AGAIN:")      # the words of variety_issues that a first line draws for its KIND of opening alone

def rota_free(issues):
    """The desk's writing ruling, 22 Dec (fault 1b): `issues` without the rota's word on the kind of opening. Read where a line already written is chosen
    or kept (the hook's rewrite, the challenger's line, the jury's pool): the stronger first line wins over the rota, never the other way round."""
    return [i for i in issues if not str(i).startswith(ROTA)]

def hook_lint(sc):
    """Section 4, point 4 of the ruling: the TWO rules its first beat is held to, as advice ([] = both kept): one sentence, and it speaks to the viewer."""
    line = (short_lines(sc) or [""])[0]; out = []
    if not line: return out
    if len(_first_sentence(line).split()) < len(line.split()): out.append(f"SCENE 1 IS MORE THAN ONE SENTENCE: '{line[:80]}'. Say it in one; the rest belongs to scene 2")
    if not re.search(r"\byou(?:rs?|rself)?\b", line, re.I): out.append(f"SCENE 1 SPEAKS TO NOBODY: '{line[:80]}' has no 'you' or 'your'. Say what it is to the viewer")
    return out

LATE = 0.75                  # section 6 of the same ruling: where the last quarter of a Short's scenes begins

def free_advice(sc, fmt):
    """The desk's writing ruling, 22 Dec (section 6): what the next rewrite may do better, for a "vary" form - words that RIDE on a round something else is
    paying for (shorts2.write). Never a measured problem: script_issues does not know it, so it starts no round, costs no line its place and holds nothing."""
    if not (SHORTS.get(fmt) or {}).get("vary"): return []
    out = [] if slate_mark(sc) else hook_lint(sc)                    # a slate's first sentence is judged and fixed: never talked about
    beats = [b for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]; n = len(beats)
    k = next((i for i, b in enumerate(beats, 1) if str(b.get("surprise") or "").strip() == "2"), 0)
    if k and (k - 1) / n < LATE:
        out.append(f"THE SECOND SURPRISE COMES EARLY: it is scene {k} of {n}. Tell the bigger surprise in the last quarter (scene {math.ceil(LATE * n) + 1} or later, before the ending), so that something is still to come")
    return out

def _first_sentence(line):
    """The first spoken sentence of a line (shortseat.hook)."""
    from whatifs.org import shortseat as SEAT
    return SEAT.hook({"beats": [{"line": line}]})

def _unit_words(count): return "bare numbers" if count == "countdown" else count

def _turn_brief(past):
    """The brief's line for a "vary" form: the stakes and the count the last Shorts leave free."""
    c = past[0]["count"] if past else ""
    return (f"\nSTAKE (write its id as \"stake\" on the FIRST beat): pick the one this premise truly has, from: {_free_stakes(past)}. The OUTCOME is the outcome of THIS stake, not always "
            "a death: with any stake but life, the thing at stake is what does or does not survive." + (f" COUNT: not in {_unit_words(c)} (the last Short's); in another unit this story truly has." if c else ""))

def fresh_scene(fmt, bench):
    """The bench's premises with another SCENE first, for a "vary" form: inside the first TURNS["topics"] only, those of a family that the last
    TURNS["families"] made Shorts did not have come first (stable); a premise HE picked never steps back. Another form, or rows that cannot be read: the
    bench as it is."""
    if not (SHORTS.get(fmt) or {}).get("vary"): return bench
    try:
        from whatifs import shorts2 as SH, touches as TO
        n = TURNS["topics"]; mine = TO.picks(); fam = {str(b.get("premise") or "").strip().lower(): str(b.get("family") or "") for b in store().rows("Premise_Bench")}
        late = [fam.get(str(r.get("premise") or "").strip().lower()) for r in reversed(SH._rows()) if SH._made(r)][:TURNS["families"]]
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"the last Shorts' scenes were not read ({scrub(e)[:100]}) - the bench keeps its order", "WARN"); return bench
    return sorted(bench[:n], key=lambda b: bool(b.get("family")) and b["family"] in late and b.get("bench_id") not in mine) + bench[n:]

def title_text(key, form=""):
    """UPDATE 1 U7: the format's brief with its title sentence in `form` (statement = TITLE_STATEMENT's; anything else = the brief as it is)."""
    b = SHORT_BRIEF[key]
    if form == "statement" and key in TITLE_STATEMENT: b = b.replace(*TITLE_STATEMENT[key])
    return b

SLATE_FORMS = ("D",)         # JOB 57: the forms whose brief takes a launch slate row's fixed lines (shorts2._slate_topic waits for one of them)

def slate_text(fixed):
    """JOB 57: the brief's lines for a launch slate topic (`fixed`: shorts2.slate_fixed) - the texts the code keeps word for word; "" for none."""
    f = {k: str(v or "").strip() for k, v in (fixed or {}).items()}
    if not any(f.values()): return ""
    out = ["\nFIXED BY THE CODE (the launch slate: judged before this Short; keep these WORD FOR WORD, the code puts them back where yours differ):"]
    if f.get("title"): out.append(f'- the title: "{f["title"]}"')
    if f.get("first_sentence"): out.append(f'- scene 1\'s sentence, the whole of it: "{f["first_sentence"]}" (a later rewrite may only shorten it, never change what happens)')
    if f.get("first_picture"): out.append(f'- scene 1\'s picture: "{f["first_picture"]}" - its "move" is of something THAT picture shows')
    if f.get("count_from") and f.get("count_to"): out.append(f'- the count runs from "{f["count_from"]}" (the label of the first counted scene) to "{f["count_to"]}" (the label of the last scene)')
    if f.get("clothes"): out.append(f"- his clothes in EVERY scene of this Short: {f['clothes']}, never his usual ones (the code puts them into every picture of him; you write him as 'the man')")
    if f.get("facts"): out.append(f"- FACTS AND LIMITS (checked beforehand; keep inside them, say nothing stronger, and what is called our own sum or one person's account is never told as proven): {f['facts']}")
    return "\n".join(out + ["Write every other scene around them: what follows and the surprises are yours, and only the ending scene tells how it ends, never against scene 1's sentence."])

def short_brief(key, hook="", avoid=(), title="", outcome="", fixed=None):
    """The writer's brief of a Short in format `key`: the house rules with the seat's numbers, the format's beats, the hook archetype the learning core
    picked, the openers of the last Shorts to stay away from, and the JSON shape. JOB 57: `fixed` (a launch slate topic's texts, form D only) replaces
    the hook archetype, the openers to stay away from and the outcome with the slate's fixed lines (their facts carry the end)."""
    from whatifs import brain as BR
    from whatifs.data import AI_TELLS
    from whatifs.org.shortseat import _wps, hook_words
    lo, hi = short_len(key); wps = _wps(); by = S("SHORT_HOOK_BY_S", float)      # UPDATE 1 U12: SHORT_WPS
    wlo, whi = word_band(key, wps)                                    # JOB 30 E5: form D's writer aims at the film judge's words a second
    hw = hook_words()      # T2 (job 26): the ONE hook number (shortseat.hook_words) - the brief, the one fix and the offline writer read it
    house = SHORT_HOUSE.format(hook=hw, by=by, hw=hw, nums=S("SHORT_NUMBERS_MAX", int), lo=lo, hi=hi,
                               wlo=wlo, whi=whi, tells=", ".join(AI_TELLS))      # v12 V4b step 1: the long video's own list of AI phrases
    house = channel_text(house)                                       # RULING_B10D (6): the channel's own name goes in where the house rules are used
    if hook and hook not in short_hooks(key): hook = short_hooks(key)[0]      # THIRD PR T9 (TO-c): a hook this format's writer cannot follow (verdict_first on A, B or C
    #                                                                       = the verdict twice, two endings) never reaches its brief: the format's own hook instead
    arch = f"\nHOOK ARCHETYPE (for the first sentence): {hook} - {BR.HOOK_ARCHETYPES.get(hook) or SHORT_OPENINGS.get(hook, '')}." if hook else ""      # UPDATE 1 U6: a Short's own kind
    away = ("\nSTAY AWAY FROM THESE OPENERS (the last Shorts began with them; begin differently and build differently): " + "; ".join(f"'{a}'" for a in avoid if a) + "."
            if [a for a in avoid if a] else "")
    if outcome_words(outcome): arch += f"\nOUTCOME (the code picked it; keep it): {outcome_words(outcome)}. Only the ending scene tells this; the first sentence never does."      # JOB 38 (G3)
    if SHORTS[key].get("vary"): arch += _turn_brief(past_turns())      # DESK B3+: the stake and the count the last Shorts leave free
    pin = slate_text(fixed) if key in SLATE_FORMS else ""
    if pin:                                                                 # JOB 57: the first sentence is the slate's - no archetype, no openers to avoid, its own ending
        arch = re.sub(r"\n(?:HOOK ARCHETYPE \(for the first sentence\)|OUTCOME \(the code picked it; keep it\)):[^\n]*", "", arch) + pin      # its facts already carry the end
        away = ""
    if event(key):                                                          # FORM E: its own house, pictures and JSON - every number in them is the one its check reads (event)
        ev = event(key); house = channel_text(SHORT_HOUSE_E.format(aim=ev["hook_aim_s"], ha=min(ev["hook_most"], hw), by=ev["hook_by_s"], hook=ev["hook_most"], nums=S("SHORT_NUMBERS_MAX", int), lo=lo, hi=hi,
                                                                   wlo=wlo, whi=whi, tells=", ".join(AI_TELLS)))
        return house + "\n" + SHORT_SCENES_E + "\n" + SHORT_BRIEF[key] + arch + away + "\n" + SHORT_JSON_E.format(title=D_TITLE_MAX, lw=ev["label_words"], ln=ev["labels"])
    if SHORTS[key]["camera"] == "scenes":                                   # JOB 3: one picture a scene, the clock, the verdict (DECISION.md)
        j = SHORT_JSON_SCENES.format(pw=S("SHORT_PROMISE_WORDS_MAX", int))
        if SHORTS[key]["ending"] == "next_day":                             # JOB 5: a series' title, its series and bar; no promise or verdict (shortab.plan shows DAY n and no verdict)
            j = re.sub(r'"promise": "[^"]*", ', "", j.replace("the plain question", "the series' stem and its day")).replace('"verdict": "two words"', '"series": "the stem", "bar": "ONE word"')
        if title == "statement" and key in TITLE_STATEMENT: j = j.replace("the plain question", "the plain statement, no question mark")      # UPDATE 1 U7
        if SHORTS[key].get("figure"):                                       # STAGE 1 D1: a counted what-if - no verdict stamp, and which scenes show no person
            # JOB 56 (22 Dec 2026): its title is the plain what-if question - the JSON line keeps "the plain question" and "the thing the title asks about"
            j = (j.replace(', "verdict": "two words"', "").replace('"label": "the scene\'s label (none on the first scene)"', '"label": "the scene\'s label (none on the first scene)", "figure": "false ONLY where the picture has no person in it", "surprise": "1 on the first surprise\'s scene, 2 on the second\'s; on no other scene", "stake": "the stake\'s id, on the FIRST scene only"')
                 .replace('"picture": "what the scene shows"', '"picture": "what the scene shows", "move": "who or what in that picture does what: one motion"')
                 .replace('"IF THIS ..., at most', '"the thing and what it does, at most'))      # DESK B3+: the top line is no longer one fixed frame
        return house.split("\nPICTURES.")[0] + "\n" + (SHORT_SCENES_D if SHORTS[key].get("figure") else SHORT_SCENES) + "\n" + title_text(key, title) + arch + away + "\n" + j
    if S("SHORT_SIGHTS_ON", bool) and SHORTS[key]["camera"] == "cut":          # PR14: a sight for every sentence replaces the one picture a beat (eye level, hands where natural, one place)
        views, pay = S("SHORT_VIEWS_ON", bool), S("SHORT_PAYOFF_ON", bool); j = SHORT_JSON_SIGHTS.format(pw=S("SHORT_PROMISE_WORDS_MAX", int))      # PR14 step 3: the views, the payoff
        if views: j = j.replace("what the viewer's eyes see during", "what the screen shows during").replace('"... its second sentence"]', '"... its second sentence"], "views": ["close, unseen or eyes: the first sight\'s view", "... the second\'s"]')
        if pay: j = j[:-1] + ', "payoff": "at most ' + str(S("SHORT_PAYOFF_WORDS_MAX", int)) + ' words", "payoff_at": "<the number of the sentence that says it>"}'
        return (house.split("\nPICTURES.")[0] + "\n" + (SHORT_SIGHTS_VIEWS if views else SHORT_SIGHTS) + ("\n" + SHORT_PAYOFF.format(n=S("SHORT_PAYOFF_WORDS_MAX", int), pw=min(8, S("SHORT_PROMISE_WORDS_MAX", int))) if pay else "")
                + "\n" + SHORT_BRIEF[key] + arch + away + "\n" + j)
    return house + "\n" + SHORT_BRIEF[key] + arch + away + "\n" + SHORT_JSON.format(pw=S("SHORT_PROMISE_WORDS_MAX", int))

def short_rubric(key=None): return SHORT_RUBRIC

def short_lines(sc):
    """The spoken lines of a Short script, one per beat."""
    return [str(b.get("line") or "").strip() for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]

def short_text(sc):
    """The Short as the voice job reads it: every line the guide's."""
    return "\n".join(f"[{SHORT_VOICE}] {l}" for l in short_lines(sc) if l)

def opener(text):
    """The first three spoken words, lower case (what a swiping viewer hears before he decides)."""
    from whatifs.org import audience as AUD
    return " ".join(_W3.findall(AUD.spoken(text).lower())[:3])

def likeness(a, b):
    """0..1: the share of three-word phrases two Shorts have in common (of all the phrases either of them has)."""
    from whatifs.org import audience as AUD
    def sh(t):
        w = _W3.findall(AUD.spoken(t).lower()); return {" ".join(w[i:i + 3]) for i in range(max(0, len(w) - 2))}
    x, y = sh(a), sh(b)
    return round(len(x & y) / len(x | y), 3) if x and y else 0.0

_NOT_A_SUBJECT = {"the", "and", "for", "was", "were", "are", "with", "into", "from", "that", "this", "its", "then", "than", "you", "your", "what", "again"}

def _subject_words(title, frame):
    """F9: the words of a follow-up's title that its winner's title frame does not have - the follow-up's own SUBJECT."""
    w = lambda t: set(re.findall(r"[a-z]{3,}", str(t or "").lower())) - _NOT_A_SUBJECT
    return w(title) - w(frame)

def subject_repeat(sc):
    """F9 (19 Dec 2026; the top channels: under one fixed title frame the SUBJECT differs in every Short, 30 of 30 on three channels; YouTube's
    reused-content rule: never the same situation again): a winner's follow-up (the code's field `subjects_used`: the winner's title first, then
    the titles its frame already carried) needs a title with a subject of its own - a word beyond the winner's frame, and not the subject of an
    earlier follow-up. '' = a new subject (or not a follow-up)."""
    used = [str(u) for u in ((sc or {}).get("subjects_used") or []) if str(u).strip()]
    if not used: return ""
    t = str((sc or {}).get("title") or "").strip(); frame = used[0]; mine = _subject_words(t, frame)
    if not mine: return f"a follow-up keeps its winner's title frame with a NEW SUBJECT: the title '{t}' names no subject beyond the winner's own ('{frame}')"
    for u in used[1:]:
        theirs = _subject_words(u, frame)
        if theirs and (mine <= theirs or theirs <= mine): return f"a follow-up keeps its winner's title frame with a NEW SUBJECT: the title '{t}' repeats the subject of '{u}', already used in this frame"
    return ""

def short_kept_report(sc, fmt, hook="", last=()):
    """{format, roles, trial_words, alike, problems}: is the Short what its format says, and is it unlike the Shorts before it? The beats are the
    format's, in order; the ending is the format's (S1 a question, S2 a choice with 'or'); it does not sound like a trial and only the guide speaks;
    it shares less than SHORT_SIMILAR_MAX of its phrases with each of the last ten Shorts and the last ten of its own format (THIRD PR T5, WS5) and
    does not open with the same three words as any of them; and the pair format + hook is not the pair of either of the last two (`last`: rows {id, format, hook, script}, newest first)."""
    from whatifs.org import audience as AUD
    fmt = str(fmt or ""); p = []
    if fmt not in SHORTS: return {"format": "", "roles": [], "trial_words": [], "alike": [], "problems": []}
    beats = [b for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]; want = list(SHORTS[fmt]["beats"])
    roles = [str(b.get("role") or "").strip().lower() for b in beats]; text = short_text(sc); lines = short_lines(sc)
    if SHORTS[fmt]["camera"] == "scenes":                                   # JOB 3: the first beat, the middle beat once a scene, the last beat
        turn = list(SHORTS[fmt].get("turn") or ()); mid = roles[1:-1]; tail = SHORTS[fmt].get("tail"); k = 1
        if tail:                                                            # PART B C: the verdict is a run of tail[0] to tail[1] scenes at the end
            k = next((i for i, r in enumerate(reversed(roles)) if r != want[-1]), len(roles))      # the verdict scenes at the end
            mid = roles[1:len(roles) - k] if k else roles[1:]
        pairs = sum(1 for a, b in zip(mid, mid[1:]) if [a, b] == turn) if turn else 0
        if (not roles or roles[0] != want[0] or roles[-1] != want[-1] or any(r != want[1] and r not in turn for r in mid) or len(roles) < 3
                or (turn and (pairs != 1 or mid.count(turn[0]) != 1 or mid.count(turn[1]) != 1)) or (tail and not tail[0] <= k <= tail[1])):
            p.append(f"the beats are {', '.join(roles) or 'missing'}; format {fmt} is {want[0]}, then {want[1]} once a scene"
                     + (f" with {turn[0]} then {turn[1]} once, side by side" if turn else "") + f", then {want[-1]}"
                     + (f" on the last {tail[0]} to {tail[1]} scenes" if tail else "") + ", in this order")
    elif roles != want: p.append(f"the beats are {', '.join(roles) or 'missing'}; format {fmt} is {', '.join(want)}, in this order")
    end = (lines[-1] if lines else "").rstrip(" \"')")
    if SHORTS[fmt]["ending"] == "question" and not end.endswith("?"): p.append("the last line is not a question to the viewer")
    if SHORTS[fmt]["ending"] == "choice" and not (end.endswith("?") and re.search(r"\bor\b", end, re.I)): p.append("the last line is not the viewer's choice between two things (a question with 'or')")
    words = list(dict.fromkeys(m.group(0).lower().strip("!,. ") for m in _TRIAL_RX.finditer(AUD.spoken(text))))
    raw = "\n".join(str(b.get("line") or "") for b in beats)
    voices = sorted({m.group(1).upper() for m in re.finditer(r"\[(SKEPTIC|JUDGE|WITNESS|NARRATOR)\]", raw)} | {(m.group(1) or m.group(0)).strip(" :[]\n").upper() for m in _OTHER_VOICE.finditer(raw)})
    if words: p.append(f"courtroom words in a Short: {', '.join(words[:6])}")
    if voices: p.append(f"another voice than the guide speaks: {', '.join(voices[:4])}")
    alike = []; lim = S("SHORT_SIMILAR_MAX", float); op = opener(text); every = [r for r in last if isinstance(r, dict)]; rows = every[:10]
    same = [r for r in every if str(r.get("format") or "") == fmt][:10]      # THIRD PR T5 (WS5, policy row 9): the last ten of its OWN format too (shorts2.history keeps them)
    for r in rows + [r for r in same if r not in rows]:
        other = str(r.get("script") or "")
        if not other.strip(): continue
        lk = likeness(text, other)
        if lk >= lim: alike.append(str(r.get("id") or "")); p.append(f"it reads like Short {r.get('id')}: {lk:.0%} of the three-word phrases are the same (limit {lim:.0%})")
        elif op and op == opener(other): alike.append(str(r.get("id") or "")); p.append(f"it opens with the same three words as Short {r.get('id')} ('{op}')")
    taken = [(str(r.get("format") or ""), str(r.get("hook") or "")) for r in rows[:2]]
    if hook and len(short_hooks(fmt)) > 1 and not SHORTS[fmt].get("vary") and (fmt, str(hook)) in taken and [h for h in short_hooks(fmt) if (fmt, h) not in taken]:      # DESK B3+: never for a "vary" form (a Short resumed after two others would be HELD for its opening). COMPANY C3: a format of ONE hook kind cannot rotate it; UPDATE 1 U6: nor one whose kinds were BOTH the last two
        p.append(f"format {fmt} with the hook '{hook}' was one of the last two Shorts: the pick must rotate")
    rep = subject_repeat(sc)                                                # F9: a winner's follow-up never carries a subject already used in its frame
    if rep: p.append(rep)
    return {"format": fmt, "roles": roles, "trial_words": words, "alike": alike, "problems": p}

def short_kept_issues(sc, fmt, last=()):
    """For the writers' one fix: what a rewrite can repair about the format and the likeness ([] = none). The rotation of format and hook is the pick's
    duty, not the writer's, so it is never handed to him; what a "vary" form repeats of the last Shorts is (DESK B3+: variety_issues, here and nowhere else)."""
    r = short_kept_report(sc, fmt, "", last); more = variety_issues(sc, fmt, last)
    if not r["problems"]: return more
    return [f"NOT THE FORMAT, OR TOO MUCH LIKE AN EARLIER SHORT: this Short is format {fmt} \"{short_name(fmt)}\" - " + "; ".join(r["problems"])
            + ". Keep exactly the format's beats and ending, one guide voice, no courtroom, and write it in other words than the earlier Shorts"] + more

"""Model discovery (names never typed in code), Claude and Gemini calls with prompt caching and routing, JSON repair, fallback and fake mode. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import base64, datetime as dt, functools, hashlib, json, os, re, threading, time, concurrent.futures as cf
import requests
from requests import RequestException
from whatifs.core import env, log, cost, S, store, iso, FAKE, status, note_degraded, JOB, lost, now_utc, parse_iso, safe_append, set_setting
from whatifs import core as _CORE
def _take_settled(cid, inr, usd):      # the copy kept outside the Sheet takes a settled row's new figure too
    from whatifs import unwatched as UNW; UNW.take_settled(cid, inr, usd)
_CORE.ON_SETTLED.append(_take_settled)

ANTH = "https://api.anthropic.com/v1/"
CLAUDE_FAMILIES = ("opus", "sonnet", "haiku", "fable")
GEM = "https://generativelanguage.googleapis.com/v1beta/"
class Truncated(Exception):
    """The model stopped because it ran out of output room: the reply is cut and unusable as JSON. The caller retries ONCE with more room instead of re-asking blindly."""
    def __init__(self, said="", text=""): super().__init__(said); self.text = text      # text: what had come before the cut, for a caller that can use a part (supervisor.part_of); never in the message, so never in a log
class NotJson(ValueError):
    """A whole answer that is no JSON, with its text beside it."""
    def __init__(self, text): super().__init__(f"model did not return valid JSON (length {len(text or '')}; content not logged)"); self.text = text
_VERSION_NEXT = [False]          # v12 DRIFT S6 step 17: the API refused ANTH_VERSION in this job - ANTH_VERSION_NEXT is sent for the rest of it
def AH(): return {"x-api-key": env("ANTHROPIC_KEY"), "anthropic-version": (_VERSION_NEXT[0] and S("ANTH_VERSION_NEXT")) or S("ANTH_VERSION") or "2023-06-01", "content-type": "application/json"}      # v12 DRIFT S6: the header is typed in ONE place

def _vernum(s):
    return tuple(float(n) for n in re.findall(r"\d+(?:\.\d+)?", s)[:3]) or (0,)

def discover_models(write=True, dead=()) -> dict:
    """Ask both providers which models exist today. Newest Opus, Sonnet, Gemini Pro and Flash are chosen.
    v7.3: runs weekly (Trend Scout) and after any 'model not found' error. A role that can't be found keeps its previous model.
    v12 DRIFT (S2): with DRIFT_ON the providers' own fields decide (drift.discover, every page read) and a CHANGED model is only a candidate
    (drift.propose: a card and a Model_Changes row) - tab Models keeps the old id; dead = the roles whose model answered 'not found'."""
    global _models
    from whatifs import drift as DR
    chosen, found = {}, None
    if FAKE:
        chosen = {"gem_image": "fake-image", "opus": "fake-opus", "sonnet": "fake-sonnet", "haiku": "fake-haiku", "fable": "fake-fable", "gem_pro": "fake-pro", "gem_flash": "fake-flash", "gem_tts": "fake-tts"}
    elif DR.on():                                                   # v12 DRIFT S2: the lists to their last page, the providers' own fields
        found = DR.discover(dead=dead); chosen = dict(found["chosen"])
        for k in [k for k, v in chosen.items() if DR.not_found(k, v)]: chosen.pop(k)      # JOB 2B N3 (LIVE_AUDIT C9): an id that answered 'not found' is never picked again (a role missing keeps its row)
    else:
        try:
            r = requests.get(ANTH + "models?limit=100", headers=AH(), timeout=30); r.raise_for_status()
            data = sorted(r.json().get("data", []), key=lambda m: m.get("created_at", ""), reverse=True)
            for fam in CLAUDE_FAMILIES:                              # v8.11: + haiku (mechanical chores) and fable (optional script writer)
                for m in data:
                    if fam in m["id"]: chosen[fam] = m["id"]; break
        except Exception as e: log(f"Anthropic model list failed: {e}", "WARN")
        try:
            r = requests.get(GEM + "models?pageSize=200", headers={"x-goog-api-key": env("GEMINI_KEY")}, timeout=30); r.raise_for_status()
            ms = [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
            bad = ("vision", "tts", "image", "embedding", "live", "audio", "lite", "exp", "preview", "thinking", "learnlm", "gemma")
            def pick(word):
                c = [m for m in ms if word in m and not any(b in m for b in bad)] or [m for m in ms if word in m and "lite" not in m]
                c.sort(key=_vernum, reverse=True); return c[0] if c else None
            chosen["gem_pro"] = pick("pro"); chosen["gem_flash"] = pick("flash")
            img = [m for m in ms if "image" in m and "flash" in m and "lite" not in m]                 # v10.2 (K152): reference-image start frames
            img.sort(key=_vernum, reverse=True); chosen["gem_image"] = img[0] if img else None
            from whatifs.tts_gemini import pick_tts                 # v8.10: the TTS model is discovered live like every other model (K11)
            names = [m["name"].split("/")[-1] for m in r.json().get("models", [])]
            chosen["gem_tts"] = pick_tts(names) or pick_tts(names, allow_preview=True)      # DRIFT off: a preview only when no final one is listed (as before)
        except Exception as e: log(f"Gemini model list failed: {e}", "WARN")
    if write:
        try: old = {r["role"]: r for r in store().rows("Models") if r.get("model")}
        except Exception: old = {}
        done = set()                                                # SHORT_FIXES F1: a text model that answered 'not found' and the list gave no PRICED newer id
        if DR.on() and found: dead = tuple(dead) + tuple(k for k in sorted(old) if k not in dead and DR.not_found(k, old[k].get("model")))      # JOB 2B N3: a role left on such an id is walked now
        for k in (dead if DR.on() and found else ()):               # for (the listed-but-not-served case): the newest id of its own tier that ANSWERS one token
            was = (old.get(k) or {}).get("model")
            if was and DR.proofs_on(k) and DR.still_served(k, was):  # K2: a paid proof stands on it and it still answers: one stray 'not found' never moves it
                DR.hold(k, chosen.get(k) or "", "one call answered 'not found', and it answers again now"); chosen[k] = was; done.add(k); continue
            if k in DR.TEXT_ROLES and was: DR.mark_not_found(k, was)      # JOB 2B N3 (LIVE_AUDIT C9): remembered, so no later refresh picks it again
            if k not in DR.TEXT_ROLES or not was or (chosen.get(k) and chosen[k] != was and DR.price_known(chosen[k])): continue      # a priced newer id: step 14's emergency below, as before
            chosen[k] = DR.revive(k, was, found) or was; done.add(k)
        switched = {}                                               # step 14's emergency switches of this call: the model they replaced no longer answers
        for k, v in list(chosen.items()):                           # v12 DRIFT S2: no model is switched silently - a changed one is a candidate
            if not v or k in done: continue
            if old.get(k) and old[k]["model"] != v and not DR.on() and k not in dead and DR.proofs_on(k): chosen[k] = old[k]["model"]; continue      # K2: the silent switch of DRIFT_ON FALSE
            if old.get(k) and old[k]["model"] != v and DR.on():
                if DR.propose(k, old[k]["model"], v, found) == "switched": switched[k] = v      # step 14: the emergency's priced switch stands
                else: chosen[k] = old[k]["model"]
        if old and S("LEVEL_EXAM_ON", bool):
            try:
                from whatifs import levelexam as LE
                chosen = LE.gate_models(old, chosen, dead=dead, skip=done)
            except Exception as e: log(f"level exam gate failed: {type(e).__name__}", "WARN")
        for k, v in switched.items():                               # K36: the gate never writes a model that answers 'not found' back into the tab
            if chosen.get(k) == old[k]["model"]: chosen[k] = v
        rows = [{"role": k, "provider": "anthropic" if k in CLAUDE_FAMILIES else "google", "model": v, "chosen_at": iso()} for k, v in chosen.items() if v]
        rows += [r for k, r in old.items() if not chosen.get(k)]
        if rows: store().replace("Models", rows)
        chosen = dict({k: r["model"] for k, r in old.items()}, **{k: v for k, v in chosen.items() if v})
        _models = None
    return chosen

_models = None
def _refresh_models(role=None):
    global _models
    try: _models = None; discover_models(dead=(role,) if role else ()); log("model list refreshed after a 'not found' error", "WARN")
    except Exception as e: log(f"model refresh failed: {e}", "WARN")
_rediscovered = [False]
def model(role):
    global _models
    if _models is None:
        _models = {r["role"]: r["model"] for r in store().rows("Models") if r.get("model")} or discover_models()
    if role not in _models and role in CLAUDE_FAMILIES and not _rediscovered[0]:      # v8.11: a Models tab from before Haiku / Fable were routed
        _rediscovered[0] = True
        try: _models = dict(_models, **{k: v for k, v in discover_models().items() if v})
        except Exception as e: log(f"model discovery for {role} failed: {e}", "WARN")
    return _models.get(role)

def parse_json(text):
    if isinstance(text, (dict, list)): return text
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip(), flags=re.S).strip()
    cands = [t]
    if "{" in t: cands.append(t[t.find("{"): t.rfind("}") + 1])
    if "[" in t: cands.append(t[t.find("["): t.rfind("]") + 1])
    for c in cands:
        for x in (c, re.sub(r",\s*([}\]])", r"\1", c)):
            try: return json.loads(x)
            except Exception: pass
    raise ValueError(f"model did not return valid JSON (length {len(t)}; content not logged)")

# v8.9.3: Claude Sonnet 5.5 / Opus 5.5 (and Gemini thinking models) think before answering, and the thinking shares the output limit with the answer.
# Every caller's max_tokens is sized for the ANSWER, so this much extra room is added on top. It is only a ceiling: unused room costs nothing.
# v8.11: the room grows with the effort level (the docs: "set a large max_tokens at the higher levels").
THINK_ROOM = 16000
ROOM_GATE = None      # set by a caller with a money stop (comicwrite.Purse): may an answer that was cut be asked again with so many tokens of room? None = nobody guards it
THINK_ROOM_BY_EFFORT = {"low": 6000, "medium": 16000, "high": 24000, "xhigh": 32000, "max": 48000}
TIGHT_NOTE = ("\n\nIMPORTANT (retry after a reply was cut off): keep your private reasoning short and write the final answer directly, in full, "
              "within the length asked. Do not draft it twice.")
_CALL = threading.local()

def task_of_call(): return getattr(_CALL, "task", "")

def forget_call():
    """RUL-GJ2 R2-1: forget this thread's record of the last call - a reader that follows ONE call then reads that call's record, or {}, never an older call's."""
    _CALL.last = {}

def last_call():
    """v12 (B5): what the most recent text call on this thread REALLY was - provider ('claude' / 'gemini'), the chain role that answered ('sonnet',
    'gem_pro', ...), the model id, the measured USD, and the citations and search results the API itself returned (never the model's own prose).
    Code that must prove who judged or where a fact came from reads this; {} before any call."""
    return dict(getattr(_CALL, "last", None) or {})

def _note_call(provider, role, mid, usd=0.0, citations=(), results=()):
    _CALL.last = {"provider": provider, "role": str(role or ""), "model": str(mid or ""), "usd": round(float(usd or 0), 6),
                  "citations": [dict(c) for c in citations], "results": [dict(r) for r in results]}

def _claude_sources(content):
    """(citations, results) from Claude content blocks: web_search_result_location citations (url, title, cited_text) and search results (url, title, page_age)."""
    cites, res = [], []
    for b in content or []:
        if not isinstance(b, dict): continue
        if b.get("type") == "web_search_tool_result" and isinstance(b.get("content"), list):
            res += [{"url": str(x.get("url") or ""), "title": str(x.get("title") or "")[:200], "page_age": str(x.get("page_age") or "")[:40]}
                    for x in b["content"] if isinstance(x, dict) and x.get("url")]
        for c in (b.get("citations") or []) if b.get("type") == "text" else []:
            if isinstance(c, dict) and c.get("url"):
                cites.append({"url": str(c["url"]), "title": str(c.get("title") or "")[:200], "cited_text": str(c.get("cited_text") or "")[:300]})
    return cites, res

def think_cap(task, eff):
    """v9.2: thinking room per role: THINK_CAPS (JSON {role: tokens}) first, else THINK_ROOM_BY_EFFORT capped by THINK_CAP_DEFAULT. Sized so one call
    can never cost more than its share of the writing allowance. A reply cut at its limit is asked again with more room on top (ask: _more_room), inside the call's money stop."""
    if STEP_ROOM[0] and task == STEP_EFFORT[1]: return STEP_ROOM[0]
    if eff and eff == _step_effort(task): return THINK_ROOM_BY_EFFORT.get(eff, THINK_ROOM)      # RULES 84: the one step that is given more thought has that thought's own room; asked again lower, its role's
    try: caps = json.loads(S("THINK_CAPS") or "{}")
    except Exception: caps = {}
    if task in caps:
        try: return int(caps[task])
        except Exception: pass
    return min(THINK_ROOM_BY_EFFORT.get(eff or "medium", THINK_ROOM), S("THINK_CAP_DEFAULT", int) or 10 ** 9)
OUT_CEILING = 64000
EFFORTS = ("low", "medium", "high", "xhigh", "max")
_CUT_LOCK = threading.Lock()      # the cell EFFORT_CUT: what a cut answer taught about a role (_keep_room, _cut)
LOW_H = 24      # so long a role stays one effort lower after an answer was cut with the largest room; then its own is tried again by itself
NEVER_LESS = ("telling", "telling_mend", "paint_sheets", "paint_shots", "master_acting")      # the steps a film is made from, never asked with less effort: the telling, its mend, the scene director, the acting (the thumbnail's idea says it itself: full_effort)
_KEEP = threading.local()
_NO_SAMPLING = set()              # models that rejected temperature once: not sent to them again in this job (saves a refused request per call)
_NO_EFFORT = set()                # v8.11: models that rejected output_config.effort once (an older model): sent without it from then on
_NO_PREWARM = set()               # v8.11: models that rejected a zero-output warm-up: the first job of a fan-out runs serially instead
_PER_MSG_OFF = [False]            # v8.11: per-message effort (beta) rejected once in this job
_SEARCH_NEXT = [False]            # v12 DRIFT S6 step 18: ANTH_SEARCH_TOOL was refused and ANTH_SEARCH_TOOL_NEXT answered in this job - the job keeps it
_NO_CACHE = set()                 # v9: models that rejected a cache_control block once: sent uncached from then on (caching never fails a call)
EFFORT_RUN = {}                   # v9: per-episode effort override for the A/B test {episode: {task: level}}

class Declined(Exception):
    """The model declined (Claude: stop_reason 'refusal'; Google: GEM_REFUSES). Asking the same model again would be paid twice for the same answer: the next model is used instead."""

# ---------------------------------------------------------------- v8.11: routing by capability (K90)
# Each writers'-room role -> (chain, effort class). Creative generation and judgment: Opus. The script itself: SCRIPT_MODEL (opus | fable).
# Edits, format, fact fixes, humanizing, length, packaging, reels: Sonnet. Mechanical chores (JSON repair only): Haiku, accepted only when the result
# is provably identical (json_same_words). Gemini keeps the independent judge, vision and search roles ("critic", "flash", "research").
ROUTES = {
    "scout": ("opus", "creative"), "showrunner": ("opus", "creative"), "bible": ("opus", "creative"), "premise_bank": ("opus", "creative"),
    "bench": ("opus", "creative"), "premise_judge": ("opus", "judge"), "owners_cut": ("opus", "judge"),
    "sequel": ("opus", "creative"),                       # v12 V4b (step 3b): the launch flagship's sequel record (salvo.seal)
    "psyche": ("board_c", "judge"),                       # v12 V4b (step 7, memo 3.7): the psyche tags - a label that can hold a video is never a cheap model's (strong, one family; hard rule 9)
    "psyche_g": ("board_g", "judge"),                     # G2 (22 Dec 2026): the same tags when Claude's ACCOUNT refuses (psyche._ask) - the Board's own strong Google chain, no cheap fall-back
    "challenger_base": ("fable", "creative"),             # v12 V4b step 8b-M1: the same route as "challenger", paid from the base (the lane closed)
    "challenger": ("fable", "creative"),                  # v12 V4b (step 8b, memo 3.0): the challenger's three cards (hook lines, titles, a Short's first line) - CHAINS["fable"] falls to Opus by itself
    "doctor": ("fable", "creative"),                      # v12 V4c step 4: the script doctor (doctor.py) - always a credit-only call (id CRD-doctor-..)
    "gold": ("fable", "creative"),                        # v12 V4c step 3: a gold pair's writer-planted twin (org/exam.py) - always a credit-only call (id CRD-gold-..)
    "depth": ("fable", "creative"),                       # v12 V4b (step 8a, memo 3.0): the depth pass (salvo.depth_split) - CHAINS["fable"] falls to Opus by itself
    "writer": ("script", "creative"), "rewrite": ("script", "creative"),
    "memo": ("sonnet", "edit"), "objections": ("sonnet", "edit"), "director_read": ("sonnet", "edit"), "director": ("sonnet", "edit"), "scene": ("sonnet", "edit"),
    "length": ("sonnet", "edit"), "format": ("sonnet", "edit"), "retention": ("sonnet", "edit"), "humanize": ("sonnet", "edit"),
    "factfix": ("sonnet", "edit"), "packager": ("sonnet", "edit"), "immersion": ("sonnet", "edit"),
    "hooks": ("sonnet", "edit"), "strategy": ("sonnet", "edit"), "brief": ("sonnet", "edit"), "repair": ("sonnet", "edit"),
    "json_repair": ("haiku", "chore"), "technique_intake": ("sonnet", "edit"),
    "localize": ("sonnet", "edit"), "special": ("sonnet", "edit"), "occasions_check": ("haiku", "chore"), "policy_rescue": ("sonnet", "edit"), "pilot": ("haiku", "chore"),                    # v10: special reels' concept                                                   # v10 G4: titles/descriptions in other languages
    "owner_chat": ("sonnet", "edit"), "owner_chat_deep": ("opus", "creative"), "owner_chat_cheap": ("haiku", "chore"),
    "jury": ("critic", "judge"), "jury_flash": ("flash", "judge"), "jury_claude": ("sonnet", "judge"), "punchup": ("sonnet", "edit"),      # v11 (K157) room v2      # v9.4b: WhatsApp / dashboard chat
    "scene_judge": ("board_g", "judge"),      # v12 B8 step 16 (R1 101): the drawn scenes' blind judge - the Board's own Gemini chain (strong, one family, no cheap fall-back; the writer's role "scene" is Claude first)
    "scene_turn": ("board_g", "judge"),      # v12 F305: the same judge's second look at a free-written scene (another slot, a planted picture beside it) - a role of its own, so its cost line is counted apart
    "rnd_research": ("sonnet", "edit"), "board_gemini": ("board_g", "judge"), "board_claude": ("board_c", "judge"),       # v12 B5: R&D research with web search; the Review Board's two families
    "optimizer": ("sonnet", "edit"),          # v12 B8 step 14b: the optimizer's ONE reflective rewrite of a card text (learning.optimize)
    "short_writer": ("script", "creative"),          # v12 V2c: a Short is written (and fixed once) by the model that writes the long script
    "story_writer": ("script", "creative"),          # the story road: a story is found, written and rewritten once by the model that writes the other scripts (whatifs/storyshort.py; priced in storyrun.lines)
    "story_director": ("script", "creative"),          # 24 Dec 2026: the written story is directed once by the writer's own model, which thinks in movement alone (storydirect.directed; priced in storyrun.lines)
    "viewer_answer": ("sonnet", "edit"),          # 23 Dec 2026 (ships OFF): the answers to viewers under a film of its first two days (community.answer_viewers)
    "story_words": ("sonnet", "judge"),          # 24 Dec 2026: a fresh reader picks the better of two versions of a line, side by side (storywords.better); never the writer's own model
    "story_draw": ("sonnet", "judge"),          # 24 Dec 2026: can each new picture be drawn at the first try, and a simpler one where not (storydraw.simpler)
    "story_view": ("sonnet", "judge"),          # 24 Dec 2026: what a viewer of the finished film says, set beside the story's own four lines (storyview.missed)
    "story_reader": ("sonnet", "judge"),          # 24 Dec 2026: the second reader, of another maker than the story's judge (jury): it reads the rewrite that would be filmed (storyshort.write)
    "flow_supervisor": ("flash", "judge"),          # K52: the script supervisor of a flowing film (whatifs/supervisor.py): all its scenes read in one bounded request before any is painted; of another maker than its director
    "story_retell": ("haiku", "chore"),          # 23 Dec 2026: a stranger tells a new story back from its picture column alone (storyshort.retell); the judge of the story compares
    "drift_price": ("sonnet", "edit"),          # v12 DRIFT S3: a candidate's price read from the provider's own page (one search call; the class of rnd_research)
    "drift_probe": ("sonnet", "edit"),          # v12 DRIFT S4 (review 7 (b)): the weekly probe's one call (the chain and class of rnd_research)
    "drift_judge_g": ("board_g", "judge"), "drift_judge_c": ("board_c", "judge"),      # v12 DRIFT S4: the canary's blind judge of the OTHER family (the Board's one-family chains; the class of board_gemini)
    "probe_gemini": ("flash", "judge"), "probe_claude": ("haiku", "chore"),          # v12 V1b: the promise line-up's two cheap readers (the right answer is known to code: no taste call)
    "floor_gemini": ("board_g", "judge"), "floor_claude": ("board_c", "judge"),      # v12 V1c: the judged floor's two first-time viewers - the Board's own chains (strong, one family each)
    "look_claude": ("board_c", "judge"),                                                      # v12 DRAWN-b: the look bar's one strong judge (D13) - the Board's own Claude chain
    "premortem": ("opus", "judge"),      # v12 V4c step 12 (item 151 (4)): the monthly pre-mortem - one call given facts only
    "auditor": ("opus", "judge"),      # v12 V4c step 13 (item 151 (5)): the monthly independent audit - the CEO's `strategy` is on the sonnet chain; a sonnet answer is VOID (org/audit.py)
    "features": ("sonnet", "edit"),      # v12 V4c step 16 (item 154): the week's one classification of what changed on a platform page (facts_watch.classify)
    "council_draft_gemini": ("board_g", "creative"), "council_draft_claude": ("board_c", "creative"),      # v12 B6b: the Council's two drafters - the Board's own chains (strong, one family each, no cheap fall-back)
    "council_gemini": ("board_g", "judge"), "council_claude": ("board_c", "judge"),      # v12 B6b: the Council's jury - the Board's own chains
    "owner_desk": ("board_c", "judge"),      # v12 B-OWNER (PART 5, R17 (9 c)): his input is weighed by the Board's own chain - strong, one family, no cheap fall-back (hard rule 9)
    "repair_read": ("board_g", "judge"),      # K1 (30 Dec 2026): the second mind that reads a repair before it goes in by itself (whatifs/repairread.py) - the repairs are Claude's, so the Board's own Google chain, no cheap fall-back
}
SAVER_MEDIUM = ("scout", "showrunner", "bible", "memo", "objections", "director", "director_read", "immersion")      # the open rows, row 5 (23 Dec 2026): the first line (hooks), the topic judge (premise_judge) and the package (packager) think at their full level
CHAIN_EFFORT = {"opus": "creative", "fable": "creative", "sonnet": "edit", "haiku": "chore"}

def _json_setting(key):
    try:
        v = json.loads(S(key) or "{}"); return v if isinstance(v, dict) else {}
    except Exception: return {}

CHALLENGER_CARDS = {"hook": ("CHALLENGER_SHARE_HOOK", 12), "title": ("CHALLENGER_SHARE_TITLE", 5), "short": ("CHALLENGER_SHARE_SHORT", 5)}      # card -> (its share cell, N: the smallest run with (1 - p)^N <= 0.05 for the challenger's share p of the candidates - HOOK p = 3/13, TITLE and SHORT p = 1/2)

def challenger_taper(now=None):
    """v12 V4b step 8b: 1, then 0.5 inside the last 14 days before CLAUDE_CREDIT_UNTIL, 0 inside the last 7 (and 0 with no end date: no lane)."""
    from whatifs.core import now_utc
    try:
        from whatifs.org import finance as FIN      # v12 V4b step 10: the end of the LAST credit line (with CLAUDE_CREDIT_LINES empty, the cell)
        ls = FIN.lines(now); until = FIN._day(ls[-1]["until"] if ls else S("CLAUDE_CREDIT_UNTIL"))      # v12 V4c step 18: the same day parser as the credit's meter
    except Exception as e: log(f"challenger taper: the credit's end day could not be read ({type(e).__name__}) - every challenger share is 0", "WARN"); return 0.0
    if until is None: return 0.0
    d = (until - (now or now_utc()).date()).days
    return 0.0 if d < 7 else (0.5 if d < 14 else 1.0)

def challenger_dry(card, now=None):
    """v12 V4b step 8b (R15 review 14d): 1; 0.5 when the newest N rows of tab Contests for the card hold no win; 0 when the newest 2N hold none. READ here, never a
    cell written from a rule: a win among the newest N puts it back to 1."""
    from whatifs.org import salvo as SAL
    n = CHALLENGER_CARDS[card][1]; rows = SAL.contests(card)
    if len(rows) >= 2 * n and not any(SAL.won(r) for r in rows[-2 * n:]): return 0.0
    if len(rows) >= n and not any(SAL.won(r) for r in rows[-n:]): return 0.5
    return 1.0

def challenger_share(card, now=None):
    """v12 V4b step 8b: the percent of this card's items that get the challenger: its share cell x taper x dry(card), 0 with CHALLENGER_ON FALSE, the lane
    closed, Claude not allowed or an error reading any of it (logged)."""
    if card not in CHALLENGER_CARDS or not S("CHALLENGER_ON", bool): return 0.0
    try:
        from whatifs.org import finance as FIN
        from whatifs import governor as G
        if not (FIN.lane(now) and G.claude_allowed()): return 0.0
        return max(0, min(100, S(CHALLENGER_CARDS[card][0], int))) * challenger_taper(now) * challenger_dry(card, now)
    except Exception as e:
        from whatifs.core import scrub
        log(f"models: the challenger share of {card} was not read, so it is 0: {scrub(e)[:120]}", "WARN"); return 0.0

WRITER_OF = {"hook": "hooks", "title": "packager", "short": "short_writer"}      # v12 B8b step 2 point 1: card -> the task whose chain writes the card's other candidates (RULINGS_U3j 2: first30 and pacing are not typed)

BASE_CARDS = ("hook", "title", "short")      # v12 V4b step 8b-M1: a CLOSED list - the cheap cards ("a few short words") may have a base challenger; a long passage never

def _lane_open(now=None):
    """The credit's lane is open and Claude may be used (an error reading it = closed)."""
    try:
        from whatifs.org import finance as FIN
        from whatifs import governor as G
        return bool(FIN.lane(now) and G.claude_allowed())
    except Exception: return False

def challenger_role(now=None):
    """The role a challenger call asks: "challenger" while the lane is open, "challenger_base" (the base's money) while it is closed."""
    return "challenger" if _lane_open(now) else "challenger_base"

def challenger(card, key, now=None):
    """v12 V4b step 8b (memo 3.8 B5, THE SWITCH): True when sha1(key) % 100 < the card's share (CHALLENGER_ON, the lane open, taper, dry). With the lane CLOSED
    (8b-M1): the base share of a cheap card, CHALLENGER_BASE_<CARD> (0 = none)."""
    if card not in WRITER_OF: return False      # v12 B8b step 2 point 1: a card with no named writer gets no challenger - no gap could be read from it (the door every new card comes through)
    if route("challenger")[0] == route(WRITER_OF[card])[0]: return False      # B8b step 2 point 2: the same maker twice reads no gap; covers the base branch too (the same route) - the credit or the base pays for nothing
    h = int(hashlib.sha1(str(key).encode("utf-8")).hexdigest(), 16) % 100
    if not _lane_open(now): return bool(S("CHALLENGER_ON", bool) and card in BASE_CARDS and h < S(f"CHALLENGER_BASE_{card.upper()}", int))      # MISS3 8b-M1 (RULINGS_U3f 1a): B8b's WRITER_OF guard becomes this function's first line
    share = challenger_share(card, now)
    return share > 0 and h < share

def route(task):
    """task -> (chain key, effort class). Legacy chain keys ('opus', 'sonnet', 'critic', ...) pass through unchanged."""
    if task in ROUTES:
        chain, cls = ROUTES[task]
        over = str(_json_setting("MODEL_ROUTES").get(task) or "").strip().lower()
        if over in CHAINS or over == "script": chain = over
        if chain == "script": chain = "fable" if str(S("SCRIPT_MODEL") or "").strip().lower() == "fable" else "opus"
        return chain, cls
    return task, CHAIN_EFFORT.get(task, "edit")

LOWER = {"max": "high", "xhigh": "high", "high": "medium", "medium": "low", "low": "low", "": "medium"}      # what a cut answer is asked again at

class full_effort:
    """Calls made inside are never asked with less effort than their role has (the steps of NEVER_LESS are such calls by their name)."""
    def __enter__(self): self.was = getattr(_KEEP, "on", False); _KEEP.on = True; return self
    def __exit__(self, *exc): _KEEP.on = self.was; return False

def keeps_effort(): return getattr(_KEEP, "on", False) or getattr(COST_AS, "name", "") in NEVER_LESS

def _cell(task):
    """What the cell EFFORT_CUT holds of a role: {"wide": tokens its answer and thought need, "low": {effort: when the largest room was cut at it}}; {} = nothing."""
    d = _json_setting("EFFORT_CUT").get(task); return d if isinstance(d, dict) else {}

def _cell_put(task, **new):
    with _CUT_LOCK:
        d = _json_setting("EFFORT_CUT"); mine = d.get(task) if isinstance(d.get(task), dict) else {}
        d[task] = dict(mine, **{k: v(mine.get(k)) for k, v in new.items()})
        set_setting("EFFORT_CUT", json.dumps(d))

def _old_cut(mine):
    """An entry of the form before K37 ({effort: cuts in a row} or {"room": n}): its answers were cut, so the role needs ROOM. It lowers no effort any more."""
    def n(v):
        try: return int((v.get("n") if isinstance(v, dict) else v) or 0)
        except (TypeError, ValueError): return 0
    return any(n(mine.get(k)) > 0 for k in EFFORTS + ("", "room"))

def _lowered(task, eff, now=None):
    """Was an answer of this role at effort `eff` cut with the largest room within the last LOW_H hours?"""
    low = _cell(task).get("low"); at = parse_iso(str(low.get(eff) or "")) if isinstance(low, dict) else None
    return bool(at) and (now or now_utc()) - at < dt.timedelta(hours=LOW_H)

def _cut(task, eff, now=None):
    """The answer was cut with the LARGEST room too: the role is asked one effort lower for LOW_H hours (EFFORT_CUT "low") and the owner is told. Never for a step of NEVER_LESS (the caller asks keeps_effort). Never fails a call."""
    try:
        if LOWER[eff] == eff: return
        _cell_put(task, low=lambda was: dict(was if isinstance(was, dict) else {}, **{eff: iso(now)}))
        log(f"{task}: an answer was cut with the largest room at effort {eff or 'default'}: for {LOW_H} hours it starts at {LOWER[eff]}", "WARN")
        from whatifs import levelexam as LE
        LE.tell_effort_lowered(task, eff, LOWER[eff])
    except Exception as e: log(f"a cut answer of {task} was not counted: {type(e).__name__}", "WARN")

def _keep_room(task, room):
    """A cut answer came whole with more room: the role starts with that room from now on (unused room costs nothing). Never fails a call."""
    try:
        if int(room) > int(_cell(task).get("wide") or 0): _cell_put(task, wide=lambda was: max(int(was or 0), int(room)))
    except Exception as e: log(f"the room of {task} was not kept: {type(e).__name__}", "WARN")

def _wide_start(task, mt, think, role):
    """The max_tokens a call of the role starts with: more where its answers were cut before (EFFORT_CUT), else mt."""
    try:
        mine = _cell(task); wide = int(mine.get("wide") or 0)
        if not wide and not _old_cut(mine): return mt
        from whatifs import levelexam as LE
        mid = model(role)
        nxt = min(wide, LE.model_max_tokens(mid)) - think if wide else LE.next_room(mt, think, mid)
        return int(nxt) if nxt and nxt > mt else mt
    except Exception as e: log(f"the room of {task} was not read: {type(e).__name__}", "WARN"); return mt

def _more_room(mt, think, role, paid, first):
    """A larger max_tokens for a call that was cut with room mt + think, or None: first twice the room, then the largest there is (OUT_CEILING, or the model's own limit). ROOM_GATE is the call's money stop: it is asked
    for the new room and `paid` (the room of the retries before); where it says no, the largest step it holds is taken."""
    from whatifs import levelexam as LE
    cur = mt + think; top = LE.model_max_tokens(model(role))
    if cur >= top: return None
    want = min(top, max(cur + 8000, cur * 2)) if first else top
    while True:
        if ROOM_GATE is None or ROOM_GATE(paid + want): return want - think if want - think > mt else None
        if want - cur <= 4000: return None
        want = cur + (want - cur) // 2

STEP_ROOM = [0]      # K41b: the thinking room of the ONE call that is out now, for a step held to a sum of its own (comicwrite.ROOMS); such a call is never asked again with more; 0 = as ever
STEP_EFFORT = ["", ""]      # RULES 84: [the effort, the role] of the ONE call that is out now, set by the writer around a step that needs more thought than its role (comicwrite.THINKS); "" = the role's own. Only that role is raised: a repair of its answer is not
def _step_effort(task): return STEP_EFFORT[0] if STEP_EFFORT[0] and task == STEP_EFFORT[1] else ""
def effort_for(task, cls, now=None):
    """The effort level a Claude call runs at: EFFORT_OVERRIDES[task] > EFFORT_<CLASS>, one lower for each at which an answer was cut with the largest room within LOW_H hours (_cut; never for a step of NEVER_LESS). '' = do not send (the model's default)."""
    ab = EFFORT_RUN.get(JOB.get("episode") or "", {}).get(task)
    e = str(ab or _step_effort(task) or _json_setting("EFFORT_OVERRIDES").get(task) or (S("PREMISE_BENCH_EFFORT") if task == "bench" else "")
            or ("medium" if S("AI_SAVER_ON", bool) and task in SAVER_MEDIUM else "") or S("EFFORT_" + str(cls).upper()) or "").strip().lower()
    e = e if e in EFFORTS else ""
    while not ab and not keeps_effort() and LOWER[e] != e and _lowered(task, e, now): e = LOWER[e]
    return e

def _family(role):
    return role if role in CLAUDE_FAMILIES else "sonnet"

def _family_prices(fam):
    """USD per million (input, output) and the cache multipliers (read, 5-min write, 1-h write) for a Claude family, all from Settings (K91):
    the cells typed for the model each family ran on when they were written."""
    F = fam.upper()
    return {"in": S(f"PRICE_{F}_IN", float), "out": S(f"PRICE_{F}_OUT", float), "read": S(f"PRICE_{F}_CACHE_READ", float),
            "w5": S(f"PRICE_{F}_CACHE_W5", float), "w1h": S(f"PRICE_{F}_CACHE_W1H", float)}

def prices(fam, mid=None):
    """USD per million (input, output) and the cache multipliers of ONE Claude model (v12 DRIFT S3, sweep G3a): its id's row of MODEL_PRICES, else
    the family cells only for the model they were typed for, else the dearest row known and one card - never "", never a paid reply thrown away.
    mid None = the family's current model; DRIFT_ON FALSE = the family cells for every id, as before."""
    from whatifs import drift as DR
    if not DR.on(): return _family_prices(fam)
    role, mid = fam, mid or model(fam)
    p = DR.price_row(role, mid) or DR.dearest_row(role, mid)
    return p

def claude_usd(fam, u, mid=None):
    """Measured cost of one Claude reply from its usage block, at the price row of the model that answered (mid; None = the family's current model).
    Cache writes are split into 5-min and 1-h parts when the API reports the split;
    otherwise the whole write is charged at the dearer 1-h rate when a 1-h breakpoint was sent (never under-counted)."""
    p = prices(fam, mid); cc = u.get("cache_creation") or {}
    w_all = int(u.get("cache_creation_input_tokens", 0) or 0)
    w1 = int(cc.get("ephemeral_1h_input_tokens", 0) or 0); w5 = int(cc.get("ephemeral_5m_input_tokens", 0) or 0)
    if w_all and not (w1 or w5): w1, w5 = (w_all, 0) if u.get("_sent_1h") else (0, w_all)
    rd = int(u.get("cache_read_input_tokens", 0) or 0); inp = int(u.get("input_tokens", 0) or 0); out = int(u.get("output_tokens", 0) or 0)
    usd = (inp * p["in"] + w5 * p["in"] * p["w5"] + w1 * p["in"] * p["w1h"] + rd * p["in"] * p["read"] + out * p["out"]) / 1e6
    usd += (u.get("server_tool_use") or {}).get("web_search_requests", 0) * S("ANTH_SEARCH_USD", float)
    saved = (rd * p["in"] * (1 - p["read"]) - w5 * p["in"] * (p["w5"] - 1) - w1 * p["in"] * (p["w1h"] - 1)) / 1e6
    return usd, saved, {"in": inp, "read": rd, "w5": w5, "w1h": w1, "out": out}

# ---------------------------------------------------------------- v8.11: the cache manager (K89)
def est_tokens(text):
    return int(len(str(text or "")) / 4)

class CacheManager:
    """Builds the cached system blocks, chooses the episode TTL, warms the cache before a fan-out, records cache use per call and per episode
    (Cache_Stats), and warns when caching silently did not happen. It never changes what is asked: only where the breakpoints sit."""
    def __init__(self):
        self.lock = threading.Lock()
        self.seen = {}           # prefix hash -> {"sig": params signature, "at": start time, "ttl": ttl, "dur": seconds}
        self.stats = {}          # (episode, job) -> counters
        self.warned = set()
        self.run_id = os.environ.get("GITHUB_RUN_ID") or hashlib.md5(f"{time.time()}{os.getpid()}".encode()).hexdigest()[:10]
        self.dirty = set()

    def on(self): return S("PROMPT_CACHE_ON", bool)

    def blocks(self, system, model_id, sig, answer_room=0, fanout=False):
        """(system field for the request, info). info: breakpoints sent, ttl per layer, prefix hash, estimated prefix tokens."""
        from whatifs.prompts import Packed
        pk = Packed.of(system)
        info = {"bps": 0, "ttl": [], "hash": "", "prefix_tokens": 0, "sent_1h": False}
        if not self.on(): return str(system), info
        minimum = max(1, S("CACHE_MIN_TOKENS", int))
        glob, ep, role = pk.glob, pk.episode, pk.role
        out = []; cum = 0
        if glob:
            cum += est_tokens(glob); b = {"type": "text", "text": glob}
            if cum >= minimum: b["cache_control"] = {"type": "ephemeral", "ttl": "1h"}; info["ttl"].append("1h"); info["sent_1h"] = True
            out.append(b)
        if ep:
            cum += est_tokens(ep); b = {"type": "text", "text": ep}
            if cum >= minimum:
                ttl = self.episode_ttl(glob + ep, model_id, sig, answer_room, fanout)
                b["cache_control"] = {"type": "ephemeral", "ttl": ttl}; info["ttl"].append(ttl); info["sent_1h"] |= ttl == "1h"
            out.append(b)
        if role: out.append({"type": "text", "text": role})
        info["bps"] = sum(1 for b in out if "cache_control" in b)
        if not info["bps"]:
            if (glob or ep) and (model_id, "short") not in self.warned:
                self.warned.add((model_id, "short"))
                log(f"prompt cache: a shared prefix of about {cum} tokens is below CACHE_MIN_TOKENS ({minimum}) - sent without a breakpoint", "WARN")
            return str(system), info
        info["prefix_tokens"] = cum
        info["hash"] = hashlib.sha256((model_id + "|" + glob + "|" + ep).encode()).hexdigest()[:16]
        other = None
        with self.lock:
            prev = self.seen.get(info["hash"])
            if prev and prev["sig"] != sig and (info["hash"], "sig") not in self.warned:
                self.warned.add((info["hash"], "sig")); other = prev["sig"]
        if other is not None:      # v12 V2c-b2b2: written AFTER the lock is released - a log line can flush the log, the flush calls this object's own hook (flush -> rows), and that asks for the same lock: the job hung for ever whenever this warning was the 40th buffered line
            log(f"prompt cache: two calls share a prefix but differ in model parameters ({other} vs {sig}); the second cannot read the first's cache", "WARN")
        return out, info

    def episode_ttl(self, prefix, model_id, sig, answer_room, fanout):
        """5 min by default. CACHE_TTL_AUTO: 1 h when the next use is likely to come after 5 min: a sequential call with a long reply (the lifetime counts
        from the START of the request, so a long reply eats the window), or a prefix whose earlier 5-min entry already expired before it was used again."""
        if not S("CACHE_TTL_AUTO", bool): return "5m"
        h = hashlib.sha256((model_id + "|" + prefix).encode()).hexdigest()[:16]
        prev = self.seen.get(h)
        if prev and prev.get("ttl") == "1h": return "1h"                              # keep one TTL per prefix (no second, different write)
        if prev and time.time() - prev["at"] > 270: return "1h"
        if not fanout and int(answer_room or 0) >= 8000: return "1h"
        return "5m"

    def note(self, info, sig, started, duration):
        if not info.get("hash"): return
        with self.lock:
            self.seen[info["hash"]] = {"sig": sig, "at": started, "ttl": "1h" if "1h" in info["ttl"][-1:] else "5m", "dur": duration}

    def record(self, episode, model_id, toks, usd, saved, info):
        """Per call: Run_Log line + counters for the episode's Cache_Stats row. Warns once when breakpoints were sent but nothing was cached."""
        ep = episode or JOB.get("episode") or ""
        key = (ep, JOB.get("name", "job"))
        if info.get("bps"):
            log(f"cache: {model_id} read {toks['read']} / wrote {toks['w5'] + toks['w1h']} (1h {toks['w1h']}) / uncached {toks['in']} / out {toks['out']} tokens", episode=episode,
                public=f"cache: read {toks['read']} wrote {toks['w5'] + toks['w1h']} tokens")
            if not toks["read"] and not (toks["w5"] + toks["w1h"]) and (model_id, "nocache") not in self.warned:
                self.warned.add((model_id, "nocache"))
                log(f"prompt cache: {model_id} cached nothing although {info['bps']} breakpoint(s) were sent (prefix about {info['prefix_tokens']} tokens; "
                    f"the model's minimum may be higher than CACHE_MIN_TOKENS={S('CACHE_MIN_TOKENS')}) - the call still worked, only uncached", "WARN", episode)
        with self.lock:
            st = self.stats.setdefault(key, {"calls": 0, "cached_calls": 0, "read": 0, "w5": 0, "w1h": 0, "in": 0, "out": 0, "saved": 0.0, "usd": 0.0, "warn": set()})
            st["calls"] += 1; st["cached_calls"] += 1 if info.get("bps") else 0
            for k in ("read", "w5", "w1h", "in", "out"): st[k] += toks.get(k, 0)
            st["saved"] += saved; st["usd"] += usd
            self.dirty.add(key)

    def record_other(self, episode, usd):
        """A Gemini text call: counted in the episode's measured AI spend (no prompt cache of ours involved)."""
        key = (episode or JOB.get("episode") or "", JOB.get("name", "job"))
        with self.lock:
            st = self.stats.setdefault(key, {"calls": 0, "cached_calls": 0, "read": 0, "w5": 0, "w1h": 0, "in": 0, "out": 0, "saved": 0.0, "usd": 0.0, "warn": set()})
            st["calls"] += 1; st["usd"] += usd; self.dirty.add(key)

    def rows(self):
        from whatifs.core import S as _S
        u = _S("USD_INR", float); out = []
        with self.lock: keys = list(self.dirty); self.dirty.clear()
        for key in keys:
            st = self.stats[key]; w = st["w5"] + st["w1h"]
            ratio = round(st["read"] / (st["read"] + w), 3) if st["read"] + w else ""
            if ratio != "" and ratio < S("CACHE_WARN_RATIO", float) and st["cached_calls"] >= 4 and "low" not in st["warn"]:
                st["warn"].add("low")
                log(f"prompt cache: hit ratio {ratio} for {key[0] or key[1]} is below CACHE_WARN_RATIO {S('CACHE_WARN_RATIO')} (see Cache_Stats)", "WARN", key[0] or None)
            out.append({"updated": iso(), "episode_id": key[0], "job": key[1], "run_id": self.run_id, "calls": st["calls"], "cached_calls": st["cached_calls"],
                        "cache_read_tok": st["read"], "cache_write_5m_tok": st["w5"], "cache_write_1h_tok": st["w1h"], "uncached_in_tok": st["in"], "out_tok": st["out"],
                        "hit_ratio": ratio, "tokens_saved": st["read"], "usd_saved": round(st["saved"], 4), "ai_measured_inr": round(st["usd"] * u, 2),
                        "ai_estimated_inr": round(ai_estimate_inr(), 2) if key[0] else "", "warnings": ",".join(sorted(st["warn"]))})
        return out

    def flush(self):
        """Upsert one Cache_Stats row per (episode, job, run). Never raises."""
        try:
            rows = self.rows()
            if not rows: return
            st = store()
            for r in rows:
                if not st.update_where("Cache_Stats", {"episode_id": r["episode_id"], "job": r["job"], "run_id": r["run_id"]}, r):
                    st.append("Cache_Stats", [r])
        except Exception as e:
            try: st.ensure_tabs()
            except Exception: pass
            print("cache stats flush skipped:", str(e)[:200])

def ai_estimate_inr():
    """The per-video AI-writing allowance the budget plans with (to compare with the measured spend in Cache_Stats / Cost_Log)."""
    from whatifs.core import S as _S
    from whatifs import costguard as _CG
    tr = _S("TABLE_READ_EXTRA_INR", float) if _CG.table_read_runs() else 0.0          # v12 V2d: only where the table read RUNS (never under ROOM_MODE v2)
    from whatifs.org import floor as _FL
    fl = _S("VIEW_FLOOR_EST_INR", float) if _FL.on() else 0.0                           # v12 V1c: the judged floor's session is AI money of the video too
    return _S("LLM_EST_INR", float) + _S("THINK_EST_INR", float) + _S("ROOM_EXTRA_EST_INR", float) + tr + fl

def write_ai_summary(episode):
    """v8.11 (K91): ONE Cost_Log row per finished video: measured AI-writing spend (every Claude + Gemini text call logged for it, TTS excluded) next to
    the estimate the budget plans with. inr = 0 on purpose (the spend is already in the measured rows; nothing is counted twice). Never raises."""
    from whatifs.core import flush_costs, S as _S
    try:
        flush_costs(); m = 0.0
        for r in store().rows("Cost_Log"):
            if r.get("episode_id") == episode and r.get("provider") in ("anthropic", "google") and r.get("item") != "gemini_tts" and r.get("basis") != "summary":
                try: m += float(r.get("inr") or 0)
                except Exception: pass
        est = ai_estimate_inr()
        store().append("Cost_Log", [{"ts": iso(), "episode_id": episode, "item": "ai_per_video_summary", "provider": "summary", "units": 0, "inr": 0,
                                     "basis": "summary", "measured_inr": round(m, 2), "est_inr": round(est, 2)}])
        log(f"AI writing for {episode}: measured Rs {m:.0f} vs estimated Rs {est:.0f}", episode=episode)
        return m, est
    except Exception as e:
        log(f"AI cost summary skipped: {str(e)[:160]}", "WARN", episode); return None

_CUR = threading.local()
COST_AS = threading.local()


class cost_as:
    """FX-E (MG-E CR 2 / SF 1 / TG 1, CR 3 / SF 6): inside this block every `ask` writes its Cost_Log role as "<name>:<task>" (the task itself when it IS `name`), so
    governor.month_spend_of (a role or item prefix of GROWTH_ITEMS) sees the WHOLE spend of a growth extra whose calls run on production's routes (the optimizer's
    writes and judge calls, the craft cards' replay jury). The route, its chain, its caps (`_CALL.task`), its fakes and its batch rule stay the task's own."""
    def __init__(self, name): self.name = str(name or "")
    def __enter__(self):
        self.task = getattr(_CUR, "task", "")
        self.was = getattr(COST_AS, "name", "")
        COST_AS.name = self.name
        return self
    def __exit__(self, *exc):
        COST_AS.name = self.was
        _CUR.task = self.task
        return False


def _cost_role(task):
    tag = getattr(COST_AS, "name", ""); task = str(task)
    return f"{tag}:{task}" if tag and task != tag else task
FORCED = threading.local()          # v12 DRIFT S4 (step 10): .ids = {role: model id} of a shadow test (drift.forced) - the ONLY way a role answers with another model
CACHE = CacheManager()
try:
    from whatifs import core as _core
    if CACHE.flush not in _core.FLUSH_HOOKS: _core.FLUSH_HOOKS.append(CACHE.flush)
except Exception: pass

def _sig(mid, effort, search):
    return f"{mid}|effort={effort or 'default'}|search={bool(search)}|thinking=default"

def _claude_body(role, system, prompt, max_tokens, temperature, search, effort, fanout=False, prewarm=False, content=None, think=None):
    """The request body and the cache info. Thinking is never set (the 5.5 models think adaptively by default), so the thinking configuration is
    identical across every call that shares a prefix; effort is part of the signature (it is rendered into the prompt). v12 V1c: `content` = the user
    message's blocks (pictures and text) in place of the prompt string; `think` = the thinking room of this call in place of the role's cap."""
    mid = getattr(FORCED, "ids", {}).get(role) or model(role)
    if not mid: raise RuntimeError(f"no {role} model")
    eff = "" if mid in _NO_EFFORT else effort
    if eff and S("DRIFT_ON", bool):
        from whatifs import drift as DR
        if DR.supports(mid, "effort", eff) is False: eff = ""          # v12 DRIFT S6 step 19: the model's own list entry says it does not take this level
    room = min(OUT_CEILING, int(max_tokens) + (think_cap(task_of_call(), eff) if think is None else int(think)))          # v9.2: a per-role thinking cap (Settings), never more on a retry
    sysf, info = (str(system), {"bps": 0, "ttl": [], "hash": "", "prefix_tokens": 0, "sent_1h": False}) if mid in _NO_CACHE else CACHE.blocks(system, mid, _sig(mid, eff, search), int(max_tokens), fanout)
    body = {"model": mid, "max_tokens": 0 if prewarm else room, "system": sysf, "messages": [{"role": "user", "content": content if content is not None else prompt}]}
    if not prewarm and mid not in _NO_SAMPLING and temperature is not None: body["temperature"] = temperature
    headers = AH()
    if eff:
        if S("CACHE_EFFORT_PER_MESSAGE", bool) and not _PER_MSG_OFF[0]:
            body["messages"] = [{"role": "system", "content": [], "output_config": {"effort": eff}}] + body["messages"]
            headers = dict(headers, **{"anthropic-beta": "mid-conversation-output-config-2026-07-01"}); info["per_msg"] = True
        else: body["output_config"] = {"effort": eff}
    if search: body["tools"] = [{"type": (_SEARCH_NEXT[0] and S("ANTH_SEARCH_TOOL_NEXT")) or S("ANTH_SEARCH_TOOL") or "web_search_20250305", "name": "web_search", "max_uses": 4}]
    return body, headers, info, room, mid, eff

def _post(body, headers):
    _learn_door()                                                  # the wire itself: the drift book's looks and a group's warm-up call come here past the doors above
    if FAKE:
        from whatifs.fakes import FAKE_ANTHROPIC
        return FAKE_ANTHROPIC.post(body, headers)
    return requests.post(ANTH + "messages", headers=headers, json=body, timeout=900)

def _unread_row(item, provider, usd, episode, mid, in_tok):
    """PATCH1 A2 (M5): a call that was SENT but never answered (core.lost) leaves a row, basis timeout_unread, units 0 and out_tok 0 - 24 Dec 2026: at
    the most it can cost, its input and all the room its answer had. `usd` may be a callable: its price lookup runs inside this guard. Never raises."""
    try:
        cost(item, provider, 0, float(usd() if callable(usd) else usd), episode, role=getattr(_CUR, "task", ""), model=mid, in_tok=int(in_tok), out_tok=0,
             basis="timeout_unread")
    except Exception as e:
        log(f"timeout cost row NOT written ({type(e).__name__}): the input side of a {mid} call is missing from Cost_Log", "ERROR", episode)

def _strip_effort(body, headers):
    body.pop("output_config", None)
    body["messages"] = [m for m in body["messages"] if m.get("role") != "system"]
    headers.pop("anthropic-beta", None)

def _reply_text(j):
    """The text of one Claude reply (thinking and tool blocks are skipped): _claude's own reader, also the drift search probe's (DRIFT S6 step 18)."""
    return "".join(b.get("text", "") for b in (j.get("content") or []) if isinstance(b, dict) and b.get("type") == "text")

def _claude(role, system, prompt, max_tokens, temperature, search, episode, effort="", fanout=False, task="", content=None, think=None):
    body, headers, info, room, mid, eff = _claude_body(role, system, prompt, max_tokens, temperature, search, effort, fanout, content=content, think=think)
    started = time.time()
    from whatifs import governor as G
    est = (len(str(system)) + len(str(prompt or ""))) // 4 + 1600 * sum(1 for b in content or [] if isinstance(b, dict) and b.get("type") == "image")
    dear = lambda: claude_usd(_family(role), {"input_tokens": est, "output_tokens": body["max_tokens"]}, mid)[0]      # the most this request can cost
    def post():
        try:
            with G.holding_usd(0 if FAKE else dear()): return _post(body, headers)
        except Exception as e:                                             # PATCH1 A2 (M5): the request was sent - it is on record before the error goes on
            if lost(e): _unread_row(f"claude_{role}", "anthropic", dear, episode, mid, est)
            raise
    _t0 = time.time()
    r = post()
    from whatifs import drift as DR
    if r.status_code == 400 and "anthropic-version" in r.text and not _VERSION_NEXT[0]:
        if DR.on() and S("ANTH_VERSION_NEXT"): _VERSION_NEXT[0] = True; headers.update(AH()); DR.version_refused(r.text, episode); r = post()      # v12 DRIFT S6 step 17: ONE retry, the next version for the rest of the job
    if r.status_code == 400 and info.get("per_msg") and re.search(r"output_config|beta|per-turn|Extra inputs", r.text, re.I):
        _PER_MSG_OFF[0] = True; log("per-message effort was rejected - top-level effort is used for the rest of this job", "WARN", episode)
        _strip_effort(body, headers); body["output_config"] = {"effort": eff}; info.pop("per_msg", None); DR.fell_back("per_msg_effort", mid, episode); r = post()
    if r.status_code == 400 and info.get("bps") and re.search(r"cache_control|ttl|cache", r.text, re.I):
        _NO_CACHE.add(mid); body["system"] = str(system); info = {"bps": 0, "ttl": [], "hash": "", "prefix_tokens": 0, "sent_1h": False}       # v9 hardening
        log(f"{mid} rejected cache_control - sent uncached for the rest of this job", "WARN", episode); DR.fell_back("cache", mid, episode); r = post()
    if r.status_code == 400 and eff and re.search(r"effort|output_config", r.text, re.I):
        _NO_EFFORT.add(mid); _strip_effort(body, headers); DR.fell_back("effort", mid, episode); r = post()                  # a model without effort support: its default level
    if r.status_code == 400 and "temperature" in body and re.search(r"temperature|top_p|top_k|sampling", r.text, re.I):
        _NO_SAMPLING.add(mid); body.pop("temperature"); DR.fell_back("sampling", mid, episode); r = post()          # Opus 5.5 / Sonnet 5.5 refuse temperature
    if r.status_code == 400 and body["max_tokens"] != max_tokens and "max_tokens" in r.text:
        body["max_tokens"] = room = int(max_tokens); DR.fell_back("max_tokens", mid, episode); r = post()            # an older model with a smaller output limit: the caller's own size
    tried_next = not DR.on() or not S("ANTH_SEARCH_TOOL_NEXT") or (body.get("tools") or [{}])[0].get("type") == S("ANTH_SEARCH_TOOL_NEXT")
    if r.status_code == 400 and search and "tool" in r.text.lower() and not tried_next:
        body["tools"][0]["type"] = S("ANTH_SEARCH_TOOL_NEXT"); r = post()                  # v12 DRIFT S6 step 18 (1): the next type, ONCE
        if r.status_code == 200: _SEARCH_NEXT[0] = True; DR.fell_back("search_tool", mid, episode)       # accepted: the job keeps it; told once per model
    if r.status_code == 400 and search and "tool" in r.text.lower():
        log("Claude web-search tool version rejected - answering without search (update ANTH_SEARCH_TOOL)", "WARN", episode)
        if DR.on(): note = "web search refused: answers carry no sources"; note_degraded(note); DR.alarm_kind("search_lost", note, episode)      # (2) refused again: told, never silent
        body.pop("tools", None); r = post()
    txt, content = "", []; fam = _family(role); usd_all = 0.0; blocks = []
    for hop in range(4):                                                   # a long web search can pause the turn: it is continued, at most 3 times
        if r.status_code != 200: raise RuntimeError(f"Claude {r.status_code}: {r.text[:300]}")
        j = r.json(); u = dict(j.get("usage", {}) or {}); u["_sent_1h"] = info.get("sent_1h")
        mid = _served(role, mid, j.get("model"))                          # v12 DRIFT S5 step 15: a re-routed reply is costed and noted as the model that served it
        usd, saved, toks = claude_usd(fam, u, mid); usd_all += usd; blocks += [b for b in (j.get("content") or []) if isinstance(b, dict)]   # output_tokens includes the thinking
        cost(f"claude_{role}", "anthropic", u.get("output_tokens", 0), usd, episode, role=getattr(_CUR, "task", ""),
             model=mid, in_tok=toks["in"], cache_read_tok=toks["read"], cache_write_tok=toks["w5"] + toks["w1h"], out_tok=toks["out"], basis="measured",
             ms=int((time.time() - _t0) * 1000))                                   # v11: latency (incl. any retry above) for the cost/latency log
        CACHE.record(episode, mid, toks, usd, saved, info)
        txt += _reply_text(j)      # thinking blocks are skipped
        stop = j.get("stop_reason")
        if stop != "pause_turn" or hop == 3: break
        content += j.get("content", [])
        body["messages"] = [m for m in body["messages"] if m.get("role") == "system"] + [{"role": "user", "content": prompt}, {"role": "assistant", "content": content}]; r = post()      # (content here = the paused turn's own blocks: a search, never a look of the floor)
    CACHE.note(info, _sig(mid, eff, search), started, time.time() - started)
    if stop == "max_tokens": raise Truncated(f"Claude {role} reply was cut at {room} tokens", txt)
    if stop == "refusal": raise Declined(f"Claude {role} declined this request")
    if stop in ("pause_turn", "model_context_window_exceeded"): raise RuntimeError(f"Claude {role} stopped early ({stop})")
    _note_call("claude", role, mid, usd_all, *_claude_sources(blocks))
    return txt

def prewarm(role, system, prompt, max_tokens, search, effort, episode=None):
    """ONE serial zero-output request (max_tokens 0) that writes the shared prefix before a fan-out, with the SAME model, effort, tools and
    breakpoints as the real calls, so every parallel call reads it. True = the cache was written or read. A model that rejects it -> False
    (the caller then runs the first job serially instead)."""
    if not CACHE.on() or not S("CACHE_WARM_ON", bool): return False
    try:
        body, headers, info, _, mid, eff = _claude_body(role, system, prompt, max_tokens, None, search, effort, fanout=True, prewarm=True)
    except Exception as e:
        log(f"cache warm-up skipped: {e}", "WARN", episode); return False
    if not info.get("bps") or mid in _NO_PREWARM: return False
    started = time.time()
    try:
        r = _post(body, headers)
        if r.status_code != 200:
            _NO_PREWARM.add(mid); log(f"cache warm-up refused ({r.status_code}) - the first call runs alone instead", "WARN", episode); return False
        u = dict(r.json().get("usage", {}) or {}); u["_sent_1h"] = info.get("sent_1h")
        usd, saved, toks = claude_usd(_family(role), u, mid)
        cost(f"claude_{role}", "anthropic", 0, usd, episode, model=mid, in_tok=toks["in"], cache_read_tok=toks["read"],
             cache_write_tok=toks["w5"] + toks["w1h"], out_tok=0, basis="measured")
        CACHE.record(episode, mid, toks, usd, saved, info); CACHE.note(info, _sig(mid, eff, search), started, time.time() - started)
        return bool(toks["read"] or toks["w5"] or toks["w1h"])
    except Exception as e:
        log(f"cache warm-up failed: {e}", "WARN", episode); return False

def simulate_claude(role, system, prompt, max_tokens, search, effort, episode=None, fanout=False, prewarm=False):
    """Offline (WI_FAKE) twin of a Claude call: the SAME request body and breakpoints go to the fake cache server (fakes.FAKE_ANTHROPIC), which applies
    the documented caching rules; the usage it returns feeds Cache_Stats exactly like a real call. Nothing is billed. Never raises."""
    if not CACHE.on(): return None
    try:
        body, headers, info, _, mid, eff = _claude_body(role, system, prompt, max_tokens, None, search, effort, fanout, prewarm)
        started = time.time(); r = _post(body, headers)
        if r.status_code != 200: log(f"fake cache server refused the request: {r.text[:200]}", "WARN", episode); return r
        u = dict(r.json().get("usage", {}) or {}); u["_sent_1h"] = info.get("sent_1h")
        usd, saved, toks = claude_usd(_family(role), u, mid)
        CACHE.record(episode, mid, toks, usd, saved, info); CACHE.note(info, _sig(mid, eff, search), started, 0.0)
        return r
    except Exception as e:
        log(f"cache simulation skipped: {e}", "WARN", episode); return None

_PRICED_HIGH = set()             # SHORT_FIXES F1 (b): the Gemini ids whose "no row: the higher price" line was said in this job (one line each)
def _gem_prices(answered, mid):
    """PATCH1 A3 (M6 part a): (USD per million in, USD per million out, is Pro) of one Gemini model - the id's own MODEL_PRICES row first (v12 DRIFT S3),
    else the Settings cells of its class (PRICE_GEM_PRO_* / PRICE_GEM_FLASH_*). A fault of the drift lookup logs WARN and the cells price it: never an exception."""
    pro = answered == "gem_pro" or "pro" in str(mid).lower()      # desk ruling M2 (PR11): a model answering in the role gem_pro is priced as Pro (a GEM_TIER_ALIASES id too)
    try:
        from whatifs import drift as DR
        gr = DR.price_row(answered, mid) if DR.on() else None
        if gr and "in" in gr and "out" in gr: return gr["in"], gr["out"], pro
        if DR.on():                                                 # SHORT_FIXES F1 (b): no row - the HIGHER of the tier's known prices, never less; one line says so
            pin, pout = DR.tier_high(pro, (S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float)) if pro else _flash_cells())
            if mid and mid not in _PRICED_HIGH:
                _PRICED_HIGH.add(mid); log(f"{mid} has no row in MODEL_PRICES: its replies are costed at the higher of the {'Pro' if pro else 'Flash'} prices known (${pin:g} in / ${pout:g} out a million)")
            return pin, pout, pro
    except Exception as e:
        log(f"the price row of {mid} could not be read ({type(e).__name__}) - the {'Pro' if pro else 'Flash'} cells price this call", "WARN")
    if pro: return S("PRICE_GEM_PRO_IN", float), S("PRICE_GEM_PRO_OUT", float), pro
    fi, fo = _flash_cells(); return fi, fo, pro

def _flash_cells(now=None):
    """PR11 G3a: (USD a million in, out) of a Flash text call by the Settings cells: from 1 Jan 2027 PRICE_GEM_FLASH_IN_2027 / _OUT_2027 when both hold a
    number (Google's listed step), else PRICE_GEM_FLASH_IN / _OUT. The date test is the voice's own (tts_gemini.price_out)."""
    import datetime as dt
    from whatifs.core import now_utc
    if (now or now_utc()).date() >= dt.date(2027, 1, 1):
        try: return float(S("PRICE_GEM_FLASH_IN_2027")), float(S("PRICE_GEM_FLASH_OUT_2027"))
        except (TypeError, ValueError): pass
    return S("PRICE_GEM_FLASH_IN", float), S("PRICE_GEM_FLASH_OUT", float)

def _gem_in_most(system, prompt, images=None, video=None, parts=None):
    """The most tokens one Gemini request can put in: its words, 1,120 a picture, 300 a second of film (a clip that is sent whole: a minute of it)."""
    n = (len(str(system)) + len(str(prompt or "") if parts is None else "".join(str(p.get("text") or "") for p in parts))) // 4
    kinds = [m for m, _b in (images or [])] + [str((p.get("inlineData") or p.get("inline_data") or {}).get("mimeType") or "") for p in (parts or []) if "text" not in p]
    return n + sum(18000 if k.startswith("video") else 1120 for k in kinds) + (300 * (int(video[1]) + (int(video[3][1] - video[3][0]) if len(video) > 3 and video[3] else 0)) if video else 0)

FLEX_WAIT_S = 20 * 60            # 20 minutes: past this without an answer, fall back once to a normal request
FLEX_DISCOUNT = 0.5              # Google Gemini Flex pricing: 50% of standard rates (https://ai.google.dev/gemini-api/docs/flex-inference)
FLEX_TAKES = 0.8                 # so many of the looks that may wait are reckoned to be answered at half price; the others are asked once more at the normal price (reckoned, until bills say it)
def look_share():
    """What a look usually costs as a share of its full price: for plans alone, never for a gate (a look may still be asked at the normal price)."""
    return 1.0 - (1.0 - FLEX_DISCOUNT) * flex_takes() if S("FLEX_LOOKS_ON", bool) else 1.0

FLEX_COUNTED = "paint_look"      # the looks at the painted pages book themselves under this name (paintbuy._ask): nearly all a film asks

def flex_takes():
    """So many of a film's looks at its painted pages were answered at half price: by the bills of the last three films, FLEX_TAKES until three have some."""
    try:
        from whatifs import realprice as RP
        films = {}
        for r in sorted(RP._tab_rows(), key=lambda r: str(r.get("ts") or "")):
            if r.get("provider") == "google" and FLEX_COUNTED in str(r.get("role") or "").split(":") and r.get("basis") in ("measured", "measured_flex"): films.setdefault(str(r.get("episode_id") or "").split("|")[0], []).append(r["basis"] == "measured_flex")
        last = [x for f in list(films)[-3:] for x in films[f]]; return sum(last) / len(last) if len(films) >= 3 else FLEX_TAKES
    except Exception as e: log(f"flex: how many looks were answered at half price was not read ({type(e).__name__})", "WARN"); return FLEX_TAKES
FLEX_SLOT_MIN_H = 2.0            # ask flex only when the film's posting slot is more than 2 hours away (or unset)
FLEX_TASKS = frozenset(("critic", "jury", "jury_flash", "obs_watch"))
EXAM_MARKS = ("advisor:film_judge", "advisor:topic_gate")

def _flex_exam(episode):
    from whatifs.core import COST_MARK
    mk = str(getattr(COST_MARK, "name", "") or "")
    if any(mk == x or mk.startswith(x + ":") for x in EXAM_MARKS): return True
    if str(episode or "").startswith("JUDGE-"): return True
    return JOB.get("name") == "calibrate"

def _flex_look(search, images, video, parts):
    if search: return False
    if images or video or parts: return True
    if getattr(_CALL, "flex_off", None) is None: return False      # JOB 68: a text judgement is a look only inside one (ask): a task an earlier call left on this thread is none
    task = str(task_of_call() or getattr(_CUR, "task", "") or "")
    return task in FLEX_TASKS or (task in ROUTES and ROUTES[task][1] == "judge")

def _film(episode): return str(episode or JOB.get("episode") or "").strip()

def _slot_h(episode):
    """JOB 68 part 4 (b): hours until the film's own hour - a long video's slot (tab Episodes), a Short's hour on its open card (special_ready: release keeps
    it), else for a story film the hour storyrun would give it now (storyrun.slot; kept for the job: a later reading is never earlier). None = no hour known
    (far). A reading that fails = 0 (near: the normal price)."""
    ep = _film(episode)
    if not ep: return None
    from whatifs.core import parse_iso
    try:
        with _FLEX_LOCK: t = _REFUSED.get(("flex_slot", ep), "")
        if t == "":
            st = store(); row = next((r for r in st.rows("Episodes") if str(r.get("episode_id") or "").strip() == ep), None)
            t = parse_iso(str((row or {}).get("slot_et") or "")) or next((parse_iso(r.get("expires_at")) for r in st.rows("Owner_Actions")
                                                                           if r.get("kind") == "special_ready" and r.get("status") == "OPEN" and str(r.get("episode_id") or "") == ep), None)
            if not t:
                from whatifs import storyshort as STY
                sp = next((r for r in st.rows("Specials") if str(r.get("id") or "") == ep), None)
                if sp is not None and STY.told(sp):
                    from whatifs import storyrun as RUN; t = RUN.slot(now_utc())
            with _FLEX_LOCK: _REFUSED[("flex_slot", ep)] = t
    except Exception as e:
        log(f"flex: the hour of {ep} could not be read ({type(e).__name__}) - normal request", "WARN", ep); return 0.0
    return None if not t else (t - now_utc()).total_seconds() / 3600

FLEX_FILM_S = 15 * 60            # JOB 68 part 4 (b): the waits of one film together never take more of its job than this (a film made ahead of its turn: as long as its job has time, _ahead)
FLEX_PAINTED_S = 45 * 60         # 2 Jan 2027: ... of a painted film whose hour is unknown or far (FLEX_FAR_H): two dozen pages are looked at, and nobody waits for it
FLEX_FAR_H = 30.0
FLEX_WAIT_MIN_S = 60             # a wait shorter than this asks at the normal price (Google's usual flex wait is 1 to 15 minutes)

def _ahead(episode):
    """Is this film made ahead of its turn (comicfilm.in_line)? Nobody waits for it: 2 Jan 2027, four of 36 looks had come at half price, for the film's minutes were used up."""
    try:
        from whatifs import comicfilm as CF
        return CF.in_line(_film(episode))
    except Exception as e: log(f"flex: whether {episode} is made ahead was not read ({type(e).__name__})", "WARN", episode); return False

def _flex_wait(episode):
    """JOB 68 part 4 (b, c): the seconds this look may wait for a half-price answer, 0 = it asks at the normal price. The smaller of FLEX_WAIT_S, what the
    film's waits have left of FLEX_FILM_S, the job's time left beyond what must still be done (shorts2.time_left_min less shorts2.MAKE_MIN, and the film
    judge's own judgejob.LEFT_MIN), and the time to two hours before the film's hour. Looks that wait side by side count once, by the clock: the film's waits are
    the time in which at least one of them is out (2 Jan 2027; until then each look put its whole wait on the film's account and the third one found nothing left)."""
    ep = _film(episode); room = float(FLEX_WAIT_S)
    try:
        from whatifs import shorts2 as SH, judgejob as JJ
        left = SH.time_left_min()
        if left is not None: room = min(room, (left - max(SH.MAKE_MIN, JJ.LEFT_MIN)) * 60)
    except Exception as e: log(f"flex: the job's clock could not be read ({type(e).__name__}) - normal request", "WARN", ep); return 0.0
    h = _slot_h(ep)
    if h is not None: room = min(room, (h - FLEX_SLOT_MIN_H) * 3600)
    ahead = _ahead(ep)
    with _FLEX_LOCK:
        most = FLEX_PAINTED_S if _REFUSED.get(("flex_roomy", ep)) and (h is None or h > FLEX_FAR_H) else FLEX_FILM_S
        o = _REFUSED.setdefault(("flex_film", ep), {"used": 0.0, "out": 0, "since": 0.0}); now = _flex_now()
        room = room if ahead else min(room, most - o["used"] - (now - o["since"] if o["out"] else 0.0))
        if room < FLEX_WAIT_MIN_S: return 0.0
        if not o["out"]: o["since"] = now
        o["out"] += 1
    return room

def _flex_back(episode):
    """One wait of this film has ended; the clock of its waits stands still when none is out."""
    with _FLEX_LOCK:
        o = _REFUSED.get(("flex_film", _film(episode)))
        if not o or not o["out"]: return
        o["out"] -= 1
        if not o["out"]: o["used"] += max(0.0, _flex_now() - o["since"])

def flex_roomy(episode):
    """A painted film's pages are looked at now: while its hour is far its looks may wait FLEX_PAINTED_S together in this job (paintfilm.prepare says so)."""
    with _FLEX_LOCK: _REFUSED[("flex_roomy", _film(episode))] = True

class normal_looks:
    """JOB 68 part 4 (a): inside this block every look of this thread asks at the normal price - a look with a clock of its own (shorts2.PICTURE_LOOK_S),
    where half price would only mean "too slow" and a paid look nobody reads."""
    def __enter__(self): self.was = getattr(_CALL, "normal", False); _CALL.normal = True; return self
    def __exit__(self, *exc): _CALL.normal = self.was; return False

class half_only:
    """Inside this block a request of this thread leaves at half price or not at all: for a caller whose highest price holds its question only so. refused = it did not leave, or Google said no: nothing was billed."""
    def __enter__(self): self.was = getattr(_CALL, "half", None); self.refused = False; _CALL.half = self; return self
    def __exit__(self, *exc): _CALL.half = self.was; return False

def _use_flex(search, images, video, parts, episode):
    if not S("FLEX_LOOKS_ON", bool) or str(episode or "") == "drift" or _flex_exam(episode) or getattr(_CALL, "normal", False): return False
    if not _flex_look(search, images, video, parts): return False
    from whatifs.core import COST_MARK
    from whatifs import filmjudge as FJ
    mk = str(getattr(COST_MARK, "name", "") or "")
    return not (mk == FJ.LIVE_MARK or mk.startswith(FJ.LIVE_MARK + ":"))      # JOB 68 part 4 (c): the live judge has one try a job - a refused look would put its film off to a later job

def _flex_refused(r):
    if r.status_code == 503: return True
    if r.status_code == 429: return not re.search(r"check your plan|billing details", r.text, re.I)
    return r.status_code == 400 and bool(re.search(r"flex|service_?tier", r.text, re.I))

def _served_tier(r, j):
    u = (j or {}).get("usageMetadata") or {}
    raw = u.get("serviceTier") or u.get("service_tier") or (j or {}).get("serviceTier") or (j or {}).get("service_tier") or ""
    if not raw:
        for k, v in (getattr(r, "headers", None) or {}).items():
            if str(k).lower() == "x-gemini-service-tier": raw = v; break
    t = str(raw or "").strip().lower()
    return t[len("service_tier_"):] if t.startswith("service_tier_") else t

class FlexRefused(RuntimeError):
    """JOB 68 part 2: Google refused the half-price request (its flex queue is full, or the model takes none). Nothing was billed. It is one of the tries the
    look has today: the same look's further tries ask at the normal price (_flex_normal), never one more request inside _gemini."""

class FlexWaited(RuntimeError):
    """JOB 68 part 2: the half-price request was given its wait and did not answer in it; it is still out (part 3 books it). One of the look's tries, as above."""

FLEX_OFF_S, FLEX_OFF_AHEAD_S = 30 * 60, 5 * 60      # JOB 68 part 2: after two refusals in a row the whole job asks at the normal price for this long; while it makes a film ahead of its turn, only so long
_FLEX_LOCK = threading.Lock()    # the half-price memory of this job lives in _REFUSED (one job's, and each test's own): ("flex", "row"), ("flex", "off"), ("flex", <look>)
def _flex_now(): return time.monotonic()

def _flex_key(body, episode):
    """The look a request belongs to: what is asked and shown, and of which film - the same look asked again (another model, the caller's next try) has the same key."""
    return ("flex", hashlib.sha1((json.dumps([body.get("systemInstruction"), body.get("contents")], sort_keys=True) + "|" + str(episode or "")).encode()).hexdigest())

def _flex_open(key):
    """JOB 68 part 2: may this look ask at half price? Not after a refusal or a wait that ran out of the same look (this thread's look or its key), and not while
    the job asks at the normal price after two refusals in a row."""
    if getattr(_CALL, "flex_off", False): return False
    with _FLEX_LOCK: return key not in _REFUSED and _flex_now() >= _REFUSED.get(("flex", "off"), 0.0)

def _one_look(fn):
    """JOB 68 part 2: a look (ask, ask_vision, ask_video, ask_watch): its tries share one memory of a refused or waited half-price try (_CALL.flex_off), which
    ends with the look. A look asked again by its caller is known by its key (_flex_key)."""
    @functools.wraps(fn)
    def look(*a, **k):
        was = getattr(_CALL, "flex_off", None); _CALL.flex_off = False
        try: return fn(*a, **k)
        finally:
            if was is None: _CALL.__dict__.pop("flex_off", None)
            else: _CALL.flex_off = was
    return look

def _flex_normal(key, refused, episode=None):
    """The look `key` asks at the normal price from now on (its further tries); a refusal counts toward two in a row (FLEX_OFF_S for the whole job)."""
    if getattr(_CALL, "flex_off", None) is not None: _CALL.flex_off = True
    off = FLEX_OFF_AHEAD_S if refused and _ahead(episode) else FLEX_OFF_S
    with _FLEX_LOCK:
        _REFUSED[key] = True
        if not refused: return
        _REFUSED[("flex", "row")] = n = _REFUSED.get(("flex", "row"), 0) + 1
        if n >= 2: _REFUSED[("flex", "off")] = _flex_now() + off; _REFUSED[("flex", "row")] = 0
    if n >= 2: log(f"flex: two refusals in a row - every look of this job asks at the normal price for {off // 60} minutes", "WARN", episode)

def _flex_answered():
    with _FLEX_LOCK: _REFUSED[("flex", "row")] = 0

def _flex_join(t, wait): t.join(wait)          # the wait for the half-price answer; a test puts its own clock in

def _flex_post(url, hdrs, body, dear, episode, mid, est, item, answered, key, wait=None):
    """JOB 68 (parts 2 and 3): ONE half-price request, waited on for `wait` seconds (FLEX_WAIT_S). Its own thread holds what it can cost at half price
    (governor.holding_usd) for as long as it is out - also when the look's next try, a normal request that holds its own, is out beside it. Answered: the
    answer. Refused: FlexRefused, nothing billed, no row. Not answered in the wait, or the line broke after sending: ONE row at the most it can cost at half
    price, marked not known (basis timeout_unread, as _unread_row); an answer that still comes while the job lives turns that row into its true price
    (core.cost_restate, by the row's cid: never a second row)."""
    from whatifs import governor as G
    wait = FLEX_WAIT_S if wait is None else wait; half = dear * FLEX_DISCOUNT; st = {}; lock = threading.Lock()
    def send():
        try:
            with G.holding_usd(half):
                try: out = requests.post(url, headers=hdrs, json=dict(body, serviceTier="flex"), timeout=FLEX_WAIT_S)
                except Exception as e: out = e
        except Exception as e: out = e                                     # NoRoom: nothing was sent
        with lock: st["out"] = out; cid = st.get("cid")
        if cid: _flex_late(cid, out, answered, mid, episode)
    t = threading.Thread(target=send, name=f"gemini-flex-{mid}", daemon=True)
    try: t.start(); _flex_join(t, wait)
    finally: _flex_back(episode)
    with lock: done = "out" in st; out = st.get("out")
    if done:
        if isinstance(out, Exception):
            if lost(out): _flex_left(item, half, episode, mid, est); out.flex_booked = True
            _flex_normal(key, False, episode); raise out
        if _flex_refused(out):                                             # JOB 68 part 2: no second request here - the look's next try asks at the normal price
            _flex_normal(key, True, episode); log(f"flex refused for {mid} ({out.status_code}) - the look's next try asks at the normal price", "WARN", episode)
            if getattr(_CALL, "half", None) is not None: _CALL.half.refused = True
            raise FlexRefused(f"Gemini {out.status_code} (flex refused: the half-price queue said no; nothing was billed)")
        if out.status_code == 200: _flex_answered()
        return out
    cid = _flex_left(item, half, episode, mid, est)
    with lock: st["cid"] = cid; late = "out" in st; out = st.get("out")
    if late and cid: _flex_late(cid, out, answered, mid, episode)         # its answer came while its row was written
    _flex_normal(key, False, episode); log(f"flex: no answer from {mid} in {wait:.0f}s - booked at its most until it answers; the look's next try asks at the normal price", "WARN", episode)
    raise FlexWaited(f"Gemini flex gave no answer in {wait:.0f}s")

def _flex_left(item, half, episode, mid, est):
    """The row of a half-price request that is out without an answer: at the most it can cost, not known (as _unread_row). Its cid ("" = not written). Never raises."""
    from whatifs import core as C
    C.COST_LAST.cid = ""; _unread_row(item, "google", half, episode, mid, est)
    return getattr(C.COST_LAST, "cid", "")

def _flex_late(cid, out, answered, mid, episode):
    """The late end of a half-price request whose row stands at its most: an answer = its true price (the tier Google says it served); a refusal = nothing
    billed (Rs 0); a broken line or any other answer = it stays at its most. In the request's own thread; never raises."""
    from whatifs import core as C
    try:
        if isinstance(out, Exception) or (out.status_code != 200 and not _flex_refused(out)): log(f"flex: the late end of a {mid} request was no answer - its row stays at its most", "WARN", episode); return
        if out.status_code != 200: C.cost_restate(cid, 0.0, in_tok=0, basis="flex_refused"); return
        j = out.json(); u = j.get("usageMetadata") or {}; pin, pout, _pro = _gem_prices(answered, mid); tier = _served_tier(out, j)
        o = int(u.get("candidatesTokenCount", 0) or 0) + int(u.get("thoughtsTokenCount", 0) or 0); i = int(u.get("promptTokenCount", 0) or 0)
        if not C.cost_restate(cid, (i * pin + o * pout) * (FLEX_DISCOUNT if tier == "flex" else 1.0) / 1e6, units=o, in_tok=i, out_tok=o, basis="measured_flex" if tier == "flex" else "measured"):
            log(f"flex: the late answer of {mid} could not be put on its row - the row stays at its most", "WARN", episode)
    except Exception as e: log(f"flex: the late answer of {mid} was not priced ({type(e).__name__}) - its row stays at its most", "WARN", episode)

GEM_REFUSES = ("SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "LANGUAGE")      # Google's page of generateContent: the finishReasons that end an answer for what it says (24 Dec 2026)
MEDIA_ROADS = {"low": "MEDIA_RESOLUTION_LOW", "high": "MEDIA_RESOLUTION_HIGH"}      # JOB 51 (21 Dec): the media resolution a video call may ask; any other road sends none (Google's default, which for Gemini 3 video is the same 70 tokens a frame as low)
def _gemini(role, system, prompt, max_tokens, temperature, search, want_json, images=None, episode=None, video=None, parts=None, think=None):
    _learn_door()                                                  # the wire itself, as in _post
    mid = getattr(FORCED, "ids", {}).get(role) or model(role) or model("gem_flash")
    answered = role if getattr(FORCED, "ids", {}).get(role) or model(role) else "gem_flash"                # v12 B5: the role that REALLY answers (a missing Pro model falls to Flash here): last_call() must never call a cheap model strong
    vparts = []
    if video:                                                      # v10 (Outlier Lab): a public YouTube URL, clipped to its first seconds (fileData + videoMetadata)
        vparts = [{"fileData": {"fileUri": video[0]}, "videoMetadata": {"startOffset": "0s", "endOffset": f"{int(video[1])}s"}}]
        if len(video) > 3 and video[3]:      # 28 Dec 2026: a second window of the same film (from, to): a long hit's end
            vparts.append({"fileData": {"fileUri": video[0]}, "videoMetadata": {"startOffset": f"{int(video[3][0])}s", "endOffset": f"{int(video[3][1])}s"}})
    body = {"systemInstruction": {"parts": [{"text": str(system)}]},      # v12 V1c: `parts` = the user turn's parts (inline clips and text) in place of the prompt; `think` = this call's thinking room
            "contents": [{"role": "user", "parts": parts if parts is not None else vparts + [{"text": prompt}] + [{"inlineData": {"mimeType": m, "data": b}} for m, b in (images or [])]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": min(OUT_CEILING, int(max_tokens) + ((STEP_ROOM[0] or THINK_ROOM) if think is None else int(think)))}}      # v8.9.3: thinking shares this limit
    if search: body["tools"] = [{"google_search": {}}]
    elif want_json: body["generationConfig"]["responseMimeType"] = "application/json"
    if video and len(video) > 2 and video[2] in MEDIA_ROADS: body["generationConfig"]["mediaResolution"] = MEDIA_ROADS[video[2]]      # v12 V5 (the Observatory): the blind watch asks for low resolution; JOB 51: the stills proof asks for high
    from whatifs import governor as G
    est = _gem_in_most(system, prompt, images, video, parts); pin, pout, pro = _gem_prices(answered, mid); dear = (est * float(pin) + body["generationConfig"]["maxOutputTokens"] * float(pout)) / 1e6      # the most this request can cost
    url = GEM + f"models/{mid}:generateContent"; hdrs = {"x-goog-api-key": env("GEMINI_KEY")}
    use_flex = _use_flex(search, images, video, parts, episode)
    key = _flex_key(body, episode) if use_flex else None; use_flex = bool(use_flex and _flex_open(key)); wait = _flex_wait(episode) if use_flex else 0.0; use_flex = wait > 0
    _t0 = time.time(); item = "gemini_" + ("pro" if pro else "flash"); half = getattr(_CALL, "half", None)
    if half is not None and not use_flex: half.refused = True; raise FlexRefused("asked at half price or not at all, and half price is not to be had now: nothing was sent")
    try:
        if not use_flex:
            with G.holding_usd(dear): r = requests.post(url, headers=hdrs, json=body, timeout=600)
        else: r = _flex_post(url, hdrs, body, dear, episode, mid, est, item, answered, key, wait)
    except Exception as e:                                                 # PATCH1 A2 (M5): the request was sent - it is on record before the error goes on
        if lost(e) and not getattr(e, "flex_booked", False): _unread_row(item, "google", lambda: dear, episode, mid, est)      # JOB 68 part 3: a half-price one is booked once, at its own most
        raise
    _ms = int((time.time() - _t0) * 1000)                                  # v11: latency per call, for the cost/latency log
    if r.status_code != 200: raise RuntimeError(f"Gemini {r.status_code}: {r.text[:300]}")
    j = r.json(); c = (j.get("candidates") or [{}])[0]; usd = 0.0
    mid = _served(answered, mid, j.get("modelVersion"))                   # v12 DRIFT S5 step 15: Gemini names the model that served in modelVersion
    try:    # v8.1: Gemini calls were not in Cost_Log, so the "hard cap" under-counted. Logged from the usage numbers Google returns.
        u = j.get("usageMetadata") or {}; pin, pout, pro = _gem_prices(answered, mid)      # PATCH1 A3 (M6a): a broken price lookup falls back to the cells, never drops the row
        out_tok = int(u.get("candidatesTokenCount", 0) or 0) + int(u.get("thoughtsTokenCount", 0) or 0); in_tok = int(u.get("promptTokenCount", 0) or 0)
        tier = _served_tier(r, j); mult = FLEX_DISCOUNT if tier == "flex" else 1.0; basis = "measured_flex" if tier == "flex" else "measured"
        usd = (in_tok * pin + out_tok * pout) * mult / 1e6
        cost("gemini_" + ("pro" if pro else "flash"), "google", out_tok, usd, episode, role=getattr(_CUR, "task", ""), model=mid, in_tok=in_tok, out_tok=out_tok, basis=basis, ms=_ms)
        CACHE.record_other(episode, usd)
    except Exception as e:                                                 # PATCH1 A3 (M6a): no silent pass - a row that is not written is said, and the video's notes say it
        log(f"Gemini cost row NOT written ({type(e).__name__}): {usd:.5f} USD of {mid} is missing from Cost_Log", "ERROR", episode); note_degraded("a Gemini cost row was not written")
    chunks = [x.get("web") or {} for x in ((c.get("groundingMetadata") or {}).get("groundingChunks") or []) if isinstance(x, dict)]
    _note_call("gemini", answered, mid, usd, (), [{"url": str(w.get("uri") or ""), "title": str(w.get("title") or "")[:200], "page_age": ""} for w in chunks if w.get("uri")])
    if str(c.get("finishReason", "")).upper() == "MAX_TOKENS": raise Truncated(f"Gemini {role} reply was cut at {body['generationConfig']['maxOutputTokens']} tokens", "".join(x.get("text", "") for x in (c.get("content") or {}).get("parts", []) if isinstance(x, dict) and not x.get("thought")))          # FIX-V5c (CODEREVIEW_V5_2 4): noted first - a cut reply was charged above, and its caller spends that charge
    no = str((j.get("promptFeedback") or {}).get("blockReason") or "") or (str(c.get("finishReason") or "").upper() if str(c.get("finishReason") or "").upper() in GEM_REFUSES else "")
    if no: raise Declined(f"Gemini {role} declined this request ({no})")      # code 200 with no text or half of one: never an answer
    return "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))

MAINTENANCE_JOBS = ("trends", "learn", "brief", "research", "money", "setup", "voices")     # may use the small reserve above the cap (policy guard, learning)
CHAINS = {"opus": [("c", "opus"), ("c", "sonnet"), ("g", "gem_pro"), ("g", "gem_flash")],
          "sonnet": [("c", "sonnet"), ("c", "opus"), ("g", "gem_pro"), ("g", "gem_flash")],
          "fable": [("c", "fable"), ("c", "opus"), ("c", "sonnet"), ("g", "gem_pro"), ("g", "gem_flash")],      # v8.11: a Fable refusal moves to Opus by itself
          "haiku": [("c", "haiku")],                                                                         # v8.11: chores only; a stumble has no fallback (the caller has its own), a retired Haiku has HELPER_NEXT
          "critic": [("g", "gem_pro"), ("g", "gem_flash"), ("c", "sonnet")],
          "flash": [("g", "gem_flash"), ("g", "gem_pro"), ("c", "sonnet")],
          "research": [("g", "gem_pro"), ("g", "gem_flash"), ("c", "sonnet")],
          "board_g": [("g", "gem_pro")], "board_c": [("c", "sonnet"), ("c", "opus")]}      # v12 B5: Review Board judges - strong models of ONE family each, never a cheap fallback

HELPER_NEXT = (("c", "sonnet"), ("g", "gem_flash"))      # his ruling (30 Dec 2026): a small helper that is retired is replaced by the next living one of its role; no check falls away

def _retired(e): return bool(re.search(r"\b404\b|not[_ ]found|no haiku model", str(e), re.I))

def helpers_after_haiku(task="", episode=None):
    """Who is asked, in order, in a retired Haiku's place. The chat past its cap takes Google's quick model first (Sonnet is what the cap turns away from); a credit-only call stays with Claude."""
    nxt = HELPER_NEXT[::-1] if task == "owner_chat_cheap" else HELPER_NEXT
    from whatifs.org import finance as FIN
    return tuple(x for x in nxt if x[0] == "c") if str(episode or "").startswith(FIN.WIDE_PREFIX) else nxt

# ---------------------------------------------------------------- v8.11: Haiku JSON repair, accepted only when provably identical (K90)
def _words_of_text(t):
    t = re.sub(r"\\u[0-9a-fA-F]{4}|\\.", " ", str(t))
    return re.findall(r"[A-Za-z0-9]+", t)

def _words_of_json(x):
    out = []
    def walk(v):
        if isinstance(v, dict):
            for k, w in v.items(): out.extend(re.findall(r"[A-Za-z0-9]+", str(k))); walk(w)
        elif isinstance(v, list):
            for w in v: walk(w)
        elif isinstance(v, str): out.extend(re.findall(r"[A-Za-z0-9]+", v))
        else: out.extend(re.findall(r"[A-Za-z0-9]+", json.dumps(v)))
    walk(x); return out

def json_same_words(original, parsed):
    """True only if the repaired JSON holds exactly the original's words and numbers, in the same order (only punctuation, quotes, brackets and escapes
    may differ). This is the test that makes a Haiku repair give the SAME result as the expensive model's own answer."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(original or "").strip(), flags=re.S)
    a = t.find("{") if "{" in t else t.find("[")
    if a > 0: t = t[a:]
    z = max(t.rfind("}"), t.rfind("]"))
    if z >= 0: t = t[:z + 1]
    return bool(_words_of_text(t)) and _words_of_text(t) == _words_of_json(parsed)

REPAIR_SYSTEM = ("You repair broken JSON. Return the SAME content as valid JSON and nothing else. Never add, remove, reorder or change any word, number, key "
                 "or value; only fix punctuation, quotes, commas, brackets and escapes.")

def haiku_repair(text, episode=None):
    """The cheapest Claude model fixes JSON syntax (about Rs 0.05). None when off, unavailable, or not provably identical."""
    if not S("HAIKU_CHORES_ON", bool) or not str(text or "").strip(): return None
    from whatifs.governor import claude_allowed
    if not FAKE and not claude_allowed(): return None
    keep = dict(getattr(_CALL, "last", None) or {}); _CALL.last = {}     # v12 B5: the repair changes syntax only - last_call() keeps naming the model that ANSWERED and its sources
    try:
        if FAKE:
            from whatifs.fakes import fake_reply
            out = fake_reply("json_repair", str(text))
        else:
            body, mt = str(text)[:60000], min(32000, est_tokens(text) * 2 + 500); walk = (("c", "haiku"),) + helpers_after_haiku("json_repair", episode)
            for prov, r in walk:
                try:
                    out = (_claude(r, REPAIR_SYSTEM, body, mt, 0, False, episode, effort_for("json_repair", "chore"), task="json_repair") if prov == "c"
                           else _gemini(r, REPAIR_SYSTEM, body, mt, 0, False, True, episode=episode))
                    break
                except Exception as e:
                    if not _retired(e) or (prov, r) == walk[-1]: raise
        fixed = parse_json(out)
    except Exception as e:
        log(f"JSON repair by the chore model failed: {str(e)[:120]}", "WARN", episode); return None
    finally:
        if keep: keep["usd"] = round(float(keep.get("usd") or 0) + float((getattr(_CALL, "last", None) or {}).get("usd") or 0), 6)      # the repair's own cost is added
        _CALL.last = keep
    if json_same_words(text, fixed): log("reply was not valid JSON - repaired by the chore model (every word unchanged)", episode=episode); return fixed
    log("chore-model JSON repair changed the content - rejected, the normal retry runs", "WARN", episode); return None

# ---------------------------------------------------------------- the one entry point
PREPROD = {"on": False, "deadline": 0.0}   # v9.4a (WP2): set only by preprod.run() in its own job; module-level so fan-out threads see it too

def _preprod_batch(chain_key, search):
    """v9.4a (WP2): True when this call should go through Message Batches (half price) because pre-production is running and nobody is waiting."""
    if not PREPROD["on"] or search or not S("ROOM_BATCH_ON", bool): return False
    if chain_key not in CHAINS or CHAINS[chain_key][0][0] != "c": return False
    return not (PREPROD["deadline"] and time.time() > PREPROD["deadline"])      # past the job guard: the remaining calls run directly

ASK_TAPS = []          # v12: listeners at the one doorway for text calls; each fn(task, system, prompt) returns the system prompt to send (the department runner)
def _tap(task, system, prompt):
    for fn in list(ASK_TAPS):
        try: system = fn(str(task), system, prompt)
        except Exception as e: log(f"ask tap failed: {type(e).__name__}", "WARN")
    return system

REPLY_TAPS = []        # v12 B6a: listeners at the same doorway for what comes back; each fn(task, reply) returns the reply the caller gets (the runner takes its citations)
def _rtap(task, res):
    for fn in list(REPLY_TAPS):
        try: res = fn(str(task), res)
        except Exception as e: log(f"reply tap failed: {type(e).__name__}", "WARN")
    return res

class EnvelopeFull(RuntimeError):
    """v12 V4b step 9 (memo 3.9): the organisation's own money for this month is used - raised for a role of costguard.UNCAPPED only."""

class LearnPaused(RuntimeError):
    """A job of PAUSE_JOBS asked for a paid call while the channel is PAUSED: refused before it was made (22 Dec 2026)."""

_LEARN_SAID = set()
PAUSE_JOBS = ("learn", "trends", "brief")      # the jobs that start by their own clock and ask paid questions (the others stop at cli.main or make none: test_paused_learn_22dec)

def learn_paused(what=""):
    """Is this a job of PAUSE_JOBS (the daily learning job, the Trend Scout, the monthly brief) while the channel is PAUSED? Then nothing paid is asked: a step that would pay asks this first, leaves its day / week /
    month unstamped and says `what` waits - so it runs by itself after his Resume - and every AI door below refuses the rest. (22 Dec 2026: Rs 5 to 77 a day were paid
    in the pause.) The free readings never ask it; no other job is held by it."""
    if JOB.get("name") not in PAUSE_JOBS: return False
    from whatifs.manage import paused
    if not paused(): return False
    if what and what not in _LEARN_SAID: _LEARN_SAID.add(what); log(f"{what} waits: the channel is paused and nothing is paid; it runs after the Resume")
    return True

def _learn_door():
    if learn_paused(): raise LearnPaused(f"the channel is paused: the job {JOB.get('name')} makes no paid call")

LAST_BATCH = {"task": "", "due": False, "why": ""}      # the newest overhead call's answer of batch_due: a test reads it (in fake mode no stand-in can record a batch)

def _ring_fence(task):
    """THE DOOR (RING_FENCE_ON): a role with no cap of its own is refused when its month has reached BUDGET_MAINT_RESERVE_INR. A role with a cap of its own is
    never refused here (R&D and the Review Board stop at their own caps, the chat at the chat's cap); his chat never meets this door."""
    if not S("RING_FENCE_ON", bool): return
    from whatifs import costguard as CG
    if task not in CG.UNCAPPED: return
    from whatifs import governor as G
    spent = CG.uncapped_month(); cap = G.maint_inr()
    if spent >= cap: raise EnvelopeFull(f"the organisation's own money for this month is used: Rs {spent:,.0f} of Rs {cap:,.0f}")

def batch_due(task, search=False, now=None):
    """v12 V4b step 9 (memo 3.9, P-7: HALF PRICE WHEN THE MONEY IS HIS): (due, why) for an OVERHEAD role. Due only when ring-fence is on, the job is one nobody waits
    for (costguard.BATCH_JOBS), no web search, a Claude chain, and the Claude credit does not already pay it; else `why` is one of a CLOSED list of stated reasons."""
    from whatifs import costguard as CG
    if not S("RING_FENCE_ON", bool): return False, "ring-fence off"
    job = JOB.get("name")
    if job not in CG.BATCH_JOBS: return False, f"somebody waits: job {job}"
    if search: return False, "web search"
    chain_key, _ = route(task)
    if chain_key not in CHAINS or CHAINS[chain_key][0][0] != "c": return False, "not a Claude chain"
    from whatifs.org import finance as FIN
    if FIN.lane(now) and FIN.cover(now) < S("CREDIT_COVER_MONTH_MAX_INR", float): return False, "the Claude credit pays it"
    return True, "nobody waits: half price"

def _note_batch(task, search):
    from whatifs import costguard as CG
    if task not in CG.OVERHEAD: return False
    due, why = batch_due(task, search); LAST_BATCH.update(task=task, due=due, why=why); return due

class LaneClosed(RuntimeError):
    """v12 V4c (step 2): a credit-only call (episode id starts CRD) was refused before it was made - its lane is closed, or it asked for a batch, or no Claude model answered."""

def _wide_door(episode, batch=False):
    """v12 V4c (step 2): the door of the credit's wide lanes - False for any id that does not start CRD; else the call is refused unless the CEO is on, the
    lanes are on, a credit line is open and he has confirmed his true zero; and it is always direct (a batch is refused). True = a credit-only call."""
    from whatifs.org import finance as FIN
    if not str(episode or "").startswith(FIN.WIDE_PREFIX): return False
    why = FIN.wide_why(lane=FIN.lane_of(episode))
    if why: raise LaneClosed("the credit's wide lanes are closed: " + why)
    if batch: raise LaneClosed("a credit-only call is always direct: ask, never ask_batch")
    return True

STOOD = {}      # {episode: {"kind|step"}}: a film's call answered by a worse way than its role's own (a backup model, less effort, a shorter answer); worse.take reads it onto the film's record

def _stood(episode, kind, step):
    if episode: STOOD.setdefault(str(episode).split("|")[0], set()).add(f"{kind}|{step}")

def _stand_notes(episode, task, ecls, prov, r, first, eff, tight, chosen=False):
    """What this answer was, where it was not the role's own best: noted for the film's record."""
    step = getattr(COST_AS, "name", "") or str(task)
    if (prov, r) != first: _stood(episode, "backup", step)
    if tight: _stood(episode, "shorter", step)
    with full_effort(): usual = effort_for(task, ecls)
    if prov == "c" and eff != usual and not chosen: _stood(episode, "lower", step)      # chosen = the caller asked for this effort itself (K40b)

# K40b (31 Dec 2026): a call with a highest price of its own (ask: most_inr) is ONE request, and its room, thought and answer together, is what that price still holds after its input.
MOST_ROOM_LEAST = 1500      # under so many tokens of room nothing is sent: a thought cut off is paid for and gives nothing
FRAME_TOK = 300             # the request around the two texts (roles, the effort's own message)

def room_within(prov, r, system, prompt, most_inr, letters=2):
    """The most output tokens one request to this model may be given so that it can never cost more than most_inr: the input counted at a token every `letters` letters (two unless a caller knows its text), FRAME_TOK more for the request around them, all at the dearest cache write."""
    if prov == "c": p = prices(r); pin, pout = float(p["in"]) * max(1.0, float(p["w5"]), float(p["w1h"])), float(p["out"])
    else: pin, pout = (float(x) for x in _gem_prices(r, model(r))[:2])
    if prov == "g" and getattr(_CALL, "half", None) is not None: pin, pout = pin * FLEX_DISCOUNT, pout * FLEX_DISCOUNT      # half_only: at half price or not at all
    spent = ((len(str(system)) + len(str(prompt))) / letters + FRAME_TOK) * pin
    return max(0, min(OUT_CEILING, int((float(most_inr) / S("USD_INR", float) * 1e6 - spent) / pout))) if pout > 0 else 0

def chain_for(role, episode=None):
    """v12 V4c (step 2): the models `ask` walks for a role - its chain as today, and for a credit-only call (id starts CRD) only its Claude models."""
    from whatifs.org import finance as FIN
    chain = list(CHAINS[route(role)[0]]); wide = str(episode or "").startswith(FIN.WIDE_PREFIX)
    if wide: return [m for m in chain if m[0] == "c"]
    if S("LEVEL_EXAM_ON", bool):
        from whatifs import levelexam as LE
        chain = LE.promoted_chain(role, chain)
    return chain

def starts_on_claude(chain):
    """v12 V4c (step 3, K4): True when the chain (a key of CHAINS, or a list of (provider, model)) starts on a Claude model - the only chains an exam may examine."""
    ch = CHAINS.get(chain) if isinstance(chain, str) else chain
    return bool(ch) and ch[0][0] == "c"

def _served(role, mid, got):
    """v12 DRIFT S5 step 15: the id a 200 reply is costed and noted with - drift.served (the served id when the provider re-routed, else mid);
    DRIFT_ON FALSE = mid, as before. Its own fault logs WARN and keeps mid: a paid reply is never thrown away."""
    try:
        from whatifs import drift as DR
        return DR.served(role, mid, got) if DR.on() else mid
    except Exception as x:
        log(f"drift served check for {role} failed: {type(x).__name__}", "WARN"); return mid

def _drift_report(r, e=None):
    """v12 DRIFT S5 step 14: each answer / failure of a chain role reaches drift's probation count; a fault in that count never fails the call."""
    try:
        from whatifs import drift as DR
        return DR.report_success(r) if e is None else DR.report_failure(r, e)
    except Exception as x: log(f"drift report for {r} failed: {type(x).__name__}", "WARN")

_REFUSED = {}            # JOB 19 (12, job 15 F6): provider ("c" / "g"), or (provider, model) for a quota refusal -> until when (time.monotonic) this job does not ask it again
QUOTA_HOLD_S = 60        # TOOLS JOIN list R (rework of F6): Google's 429 "You exceeded your current quota" reads the same for a limit of the MINUTE and of the DAY in
                         # the words a refusal keeps (models._gemini: the first 300 characters), and each limit is a MODEL's: one minute, that model only

def _refusal(prov, e, r=None):
    """JOB 19 (12, F6): True when the provider refused for want of money (any provider: the whole provider is not asked again by this job for
    REFUSAL_HOLD_MIN minutes) or Google refused a model for its quota (a 429 RESOURCE_EXHAUSTED: that MODEL is not asked again for QUOTA_HOLD_S -
    list R's rework: a burst over the minute's limit never takes Google away for half an hour, and one model's quota never closes the others).
    REFUSAL_HOLD_MIN 0 = asked again by every call, as before. A refused key is not held."""
    if S("REFUSAL_HOLD_MIN", float) <= 0: return False
    from whatifs import steward as STW
    t = str(e)
    if STW.account_fault(t) == "money": _REFUSED[prov] = time.monotonic() + S("REFUSAL_HOLD_MIN", float) * 60; return True
    if prov == "g" and re.search(r"\b429\b", t) and re.search(r"resource_exhausted|quota", t, re.I): _REFUSED[(prov, r)] = time.monotonic() + QUOTA_HOLD_S; return True
    return False

def _held(prov, r=None):
    now = time.monotonic()
    return any(now < _REFUSED.get(k, 0.0) for k in (prov, (prov, r)))

OPUS_ALONE = ("story_writer", "story_director")      # the roles that ask no smaller model and no other maker when Opus does not answer; without Claude's money unwatched.standin writes
_ONE_WRITER = {}         # film id -> "c" / "g": who began its story in this job (or the draft that waited: storyshort.write); the other one never goes on with it
STANDIN_LINES = [""]     # K90: what a writer's step adds to the order for the stand-in alone (telling._for_standin); Claude's order is never touched

@_one_look
def ask(role, system, prompt, want_json=True, max_tokens=6000, temperature=0.8, search=False, episode=None, fake_key=None, fanout=False, _direct=False, most_inr=None, effort=None, letters=2):
    """Never blocks: walks the fallback chain. Claude roles move to Gemini when Claude credit runs out.
    v8.11: role may be a writers'-room task (ROUTES: model + effort chosen by capability) or a chain key as before; system may be a prompts.Packed.
    K40b: most_inr = ONE request with a highest price: the first model of the chain alone, max_tokens its answer and the thought what room_within leaves; no larger room, no repair, no second ask. effort = this call's own effort."""
    wide = _wide_door(episode)                                                 # v12 V4c (step 2): a credit-only call is refused here, before the fake branch, unless its lanes are open
    _learn_door()
    task = role; chain_key, ecls = route(role); _CUR.task = _cost_role(task); _CALL.task = str(task)          # v9.1: Cost_Log 'role'; v9.2: per-role caps
    _ring_fence(task)                                                      # v12 V4b step 9: the door, before anything is routed or faked
    _due = False if _direct or most_inr else _note_batch(task, search)      # v12 V4b step 9 (P-7): decided here so a test can read LAST_BATCH
    if ASK_TAPS: system = _tap(task, system, prompt)
    _CALL.last = {}
    if FAKE:
        from whatifs.fakes import fake_reply, fake_search, fake_cite
        if chain_key in CHAINS and CHAINS[chain_key][0][0] == "c": simulate_claude(CHAINS[chain_key][0][1], system, prompt, max_tokens, search, effort_for(task, ecls), episode, fanout)
        out = fake_reply(fake_key or role, prompt)
        p0, r0 = CHAINS[chain_key][0] if chain_key in CHAINS else ("c", _family(chain_key))
        _note_call("claude" if p0 == "c" else "gemini", r0, f"fake-{r0}", 0.0, *(fake_search(prompt) if search else ((), ())))
        if not want_json: return out
        try: res = parse_json(out)
        except ValueError:
            res = haiku_repair(out, episode)
            if res is None: raise
        return _rtap(task, fake_cite(res, system)) if REPLY_TAPS else res
    if not _direct and not most_inr and not wide and _preprod_batch(chain_key, search):                     # v9.4a (WP2): same request, half price, nobody waiting
        return ask_batch(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature,
                         force=True, max_wait_min=S("ROOM_BATCH_MAX_WAIT_MIN", float))
    if _due:                                                                 # v12 V4b step 9 (P-7): an overhead call nobody waits for, at half price; `_direct` is honoured above, so the batch's fall-back cannot loop
        return ask_batch(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature,
                         force=True, max_wait_min=S("ORG_BATCH_WAIT_MIN", float))
    from whatifs.governor import claude_allowed, opus_allowed, monthly_cap_reached, NoRoom
    if monthly_cap_reached(maintenance=JOB.get("name") in MAINTENANCE_JOBS):
        raise RuntimeError("monthly budget cap reached; no new paid model calls will be started")
    chain = chain_for(role, episode)                                          # v12 V4c (step 2): a credit-only call walks Claude models only
    if task in OPUS_ALONE:                                                    # THE STEADY RECIPE (24 Dec 2026): a story of a smaller model is a worse film; no answer = a ready one is made (storyshort.story)
        from whatifs import unwatched as UNW
        by = "c" if wide else _ONE_WRITER.get(str(episode or "")); two = [] if by == "c" else UNW.standin(begun=by == "g"); chain = two or ([] if by == "g" else [x for x in chain if x[1] == "opus"])
        if not two and (by == "g" or not opus_allowed()): raise RuntimeError(f"no Opus today for {task}: its door is shut")
    if chain_key in ("opus", "fable") and not opus_allowed(): chain = [x for x in chain if x[1] not in ("opus", "fable")] or chain
    if not claude_allowed(): chain = [x for x in chain if x[0] == "g"] + [x for x in chain if x[0] == "c"]     # v8.1: Claude stays the LAST resort (a stale balance estimate must never leave a role with no model)
    if most_inr: chain = chain[:1]
    last = None; refreshed = False; parse_fails = 0; first = chain[0] if chain else None; eff = effort or effort_for(task, ecls)
    theirs = f"\n\n{STANDIN_LINES[0]}" if STANDIN_LINES[0] and task in OPUS_ALONE else ""      # K90: a writer's role is answered by Google only as the stand-in
    for prov, r in chain:
        if _held(prov, r):                                                     # JOB 19 (12, F6): its balance or quota ran out earlier in this job
            last = last or RuntimeError(f"{'claude' if prov == 'c' else 'gemini'} refused earlier in this job: its balance or quota ran out"); continue
        mt = max_tokens; room_tries = 0; err_tries = 0; wider = tight = no_more = False; more = 0      # more = the room of the retries with more of it
        own = {}
        if most_inr:
            room = room_within(prov, r, system, prompt, most_inr, letters)
            if room < max(MOST_ROOM_LEAST, max_tokens + 1): last = RuntimeError(f"Rs {float(most_inr):g} holds only {room} tokens of room for {task}: nothing is sent"); continue
            own = {"think": room - max_tokens}
        if S("TRUNC_RETRY_LOWER_EFFORT", bool) and not most_inr:
            think_r = think_cap(task, eff) if prov == "c" else THINK_ROOM
            nxt = _wide_start(task, mt, think_r, r)
            if nxt > mt and (ROOM_GATE is None or ROOM_GATE(nxt + think_r)): mt, wider = nxt, True
        for attempt in range(1 if most_inr else 6):
            txt = None
            try:
                txt = (_claude(r, system, prompt, mt, temperature, search, episode, eff, fanout, task, **own) if prov == "c"
                       else _gemini(r, str(system) + theirs, prompt, mt, temperature, search, want_json, episode=episode, **own))
                if room_tries: _keep_room(task, mt + (think_cap(task, eff) if prov == "c" else THINK_ROOM))
                if want_json:
                    try: res = parse_json(txt)
                    except ValueError:
                        res = haiku_repair(txt, episode) if r != "haiku" and not most_inr else None       # v8.11: a cheap, verified syntax repair before paying for a re-ask
                        if res is None: raise NotJson(txt)
                else: res = txt
                if (prov, r) != first and chain_key in ("opus", "sonnet", "fable", "critic", "haiku"): note_degraded(f"{task} answered by backup model {r}")
                _stand_notes(episode, task, ecls, prov, r, first, eff, tight, chosen=bool(effort))
                _drift_report(r)
                if task in OPUS_ALONE and episode: _ONE_WRITER[str(episode)] = prov
                if prov == "g" and not wide and CHAINS.get(chain_key, [("",)])[0][0] == "c":      # a step of Claude's that Google did: the film's record says so
                    try:
                        from whatifs import unwatched as UNW; UNW.stood(episode, str(fake_key or role).replace("comic_", "", 1))
                    except Exception as x: log(f"the stand-in's step was not noted ({type(x).__name__})", "WARN", episode)
                from whatifs import steward as STW; STW.account_ok("claude" if prov == "c" else "google")      # list R: its recharge card, if one stands, leaves by itself
                return _rtap(task, res) if (REPLY_TAPS and want_json) else res
            except Declined as e:
                last = e; log(f"{task} via {r}: {e} - trying the next model", "WARN", episode); break
            except Truncated as e:
                if most_inr: last = e; _drift_report(r, e); log(f"{task} via {r}: {e} - its price is bounded, it is not asked again", "WARN", episode); break
                last = e; _drift_report(r, e)
                if STEP_ROOM[0]: raise                 # K41b: a call held to its own sum is asked once
                if not S("TRUNC_RETRY_LOWER_EFFORT", bool):             # v8.x behaviour (only when the owner switches v9.2 off)
                    if room_tries >= 1: break
                    room_tries += 1; log(f"{task} via {r}: {e} - retrying once with more room", "WARN", episode); mt = min(32000, int(mt * 1.7)); continue
                if attempt >= 5 or tight: break                  # the shorter try was cut as well: the next model
                think_r = think_cap(task, eff) if prov == "c" else THINK_ROOM
                nxt = None if no_more else _more_room(mt, think_r, r, more, not room_tries)      # ROOM BEFORE EFFORT: the same effort, more room, inside the call's money stop
                if nxt is not None:
                    room_tries += 1; mt = nxt; more += mt + think_r; wider = False
                    log(f"{task} via {r}: {e} - retrying with more room ({mt + think_r} tokens), the same effort", "WARN", episode); continue
                tight = True
                from whatifs import levelexam as LE
                if prov == "c" and mt + think_r >= LE.model_max_tokens(model(r)) and LOWER[eff] != eff and not keeps_effort():
                    _cut(task, eff); lower = LOWER[eff]
                    log(f"{task} via {r}: {e} - the largest room was cut too: retrying ONCE at lower effort ({eff or 'default'} -> {lower}) with a tighter instruction", "WARN", episode)
                    eff = lower
                else: log(f"{task} via {r}: {e} - no more room for it: retrying ONCE at the same effort ({eff or 'default'}) with a tighter instruction", "WARN", episode)
                prompt = str(prompt) + TIGHT_NOTE; continue
            except ValueError as e:                            # not valid JSON: at most 3 such failures per call across the whole chain (each one is paid)
                last = e; parse_fails += 1; err_tries += 1; _drift_report(r, e); log(f"{task} via {r} failed: {e}", "WARN", episode)
                if parse_fails >= 3: raise RuntimeError(f"all models failed for {task}: {last}")
                if err_tries >= 2 or most_inr: break
                time.sleep(3 + 5 * (err_tries - 1))
            except NoRoom as e:
                if wider: mt, wider = max_tokens, False; continue      # nothing was sent: the usual room may still fit
                if room_tries and not tight and not no_more: mt, no_more, room_tries = max_tokens, True, 0; continue      # nor the larger retry: the month holds no more
                last = e; log(f"{task} via {r}: {e} - a cheaper model may still fit", "WARN", episode); break
            except (FlexRefused, FlexWaited) as e:
                last = e; err_tries += 1; log(f"{task} via {r}: {e} - its next try asks at the normal price", "WARN", episode)
                if err_tries >= 2: break
                continue      # JOB 68: one of its tries; no fault of the provider
            except Exception as e:
                last = e; err_tries += 1; _drift_report(r, e); log(f"{task} via {r} failed: {e}", "WARN", episode)
                from whatifs import steward as STW; STW.tell_account("claude" if prov == "c" else "google", e)      # JOB 19 (1): a provider's balance ran out - one recharge card
                if _refusal(prov, e, r) or lost(e) or err_tries >= 2 or most_inr: break              # JOB 19 (12, F6): not asked again, no wait; an order that may be billed is not sent a second time either
                time.sleep(3 + 5 * (err_tries - 1))
                if not refreshed and re.search(r"\b404\b|not[_ ]found", str(e), re.I):
                    refreshed = True; _refresh_models(r)
        if r == "haiku" and task in ROUTES and last is not None and _retired(last):      # no Haiku lives: the next of its role are walked in this same call (a chain asked by its name, an exam's, is never answered by another)
            chain += sorted((x for x in helpers_after_haiku(task, episode) if x not in chain), key=lambda x: x[0] == "c" and not claude_allowed())
    if chain_key == "haiku" and len(chain) > 1 and not isinstance(last, (Declined, Truncated)):      # a refusal or a cut answer is a living helper
        try:
            from whatifs import drift as DR
            DR.no_helper(task)
        except Exception as x: log(f"the card of the missing helper was not sent ({type(x).__name__})", "WARN", episode)
    if task in OPUS_ALONE and not wide and chain[0][0] == "c" and _held("c") and _ONE_WRITER.get(str(episode or "")) != "c" and UNW.standin():      # Claude itself said that its money is gone
        return ask(role, system, prompt, want_json, max_tokens, temperature, search, episode, fake_key, fanout, _direct)
    if wide: raise LaneClosed("no Claude model answered a credit-only call")        # v12 V4c (step 2): it never moves to another provider
    out = RuntimeError(f"all models failed for {task}: {last}"); out.text, out.cut = str(getattr(last, "text", "") or ""), isinstance(last, Truncated); raise out

# ---------------------------------------------------------------- v9: Message Batches for non-urgent jobs (50 % price; bounded wait, then the normal path)
WAITED = {"s": 0.0}            # the seconds this job has waited for half-price answers

def _wait_left_s():
    """How long this job may still wait for half-price answers: the daily job BATCH_JOB_WAIT_MIN minutes in all (its hour is one for everything), any other job as before."""
    most = S("BATCH_JOB_WAIT_MIN", float)
    return max(0.0, most * 60 - WAITED["s"]) if most > 0 and JOB.get("name") == "learn" else float("inf")

def wait_over(what, need_min=1):
    """True (one log line) when less than need_min minutes of the daily job's wait are left: `what`, which asks for half-price answers, is started by the next daily job - nothing asked, nothing paid."""
    if _wait_left_s() >= need_min * 60: return False
    log(f"{what} starts in the next daily job: this one has waited {WAITED['s'] / 60:.0f} minutes for half-price answers already"); return True

class BatchOpen(RuntimeError):
    """A half-price order that may still be answered and billed. It is never bought a second time: the next run that asks the same reads it by its number."""

class BatchLater(Exception):
    """An order of ask_batch(later=True) is out: it is read at a later visit. NOT a RuntimeError: nothing asks again for it. batch_id = its number ("" = none heard); gone = the seller no longer keeps its answer."""
    def __init__(self, what, batch_id="", gone=False): super().__init__(what); self.batch_id, self.gone = batch_id, gone

def _batch_mark(bid, **cells):
    try: store().update("Text_Batches", "batch_id", bid, cells)
    except Exception as e: log(f"batch {bid}: its row was not written ({str(e)[:120]})", "WARN")

def _batch_cost(fam, mid, u, role, episode, known=0.0):
    """The cost row of one answered batch, less what was booked for it while its answer was out. -> claude_usd's (usd, saved, tokens), the usd at the batch price."""
    usd, saved, toks = claude_usd(fam, u); usd *= S("PRICE_BATCH_DISCOUNT", float)
    cost(f"claude_{fam}", "anthropic", u.get("output_tokens", 0), max(0.0, usd - known), episode, role=_cost_role(role), model=mid, in_tok=toks["in"], cache_read_tok=toks["read"],
         cache_write_tok=toks["w5"] + toks["w1h"], out_tok=toks["out"], basis="measured_batch")          # FX-E2 (RVD_E MED, RVD_ROUTE MED-1): the batch row carries the task (and a cost_as label) like every direct row: the growth allowance and the organisation's line see it
    return usd, saved, toks

def _batches_old(headers):
    """A batch nobody asked for again: after its 24 hours it has ended, and what it cost reaches the books (three a time). Never raises."""
    try:
        old = iso(now_utc() - dt.timedelta(hours=24))
        for r in [r for r in store().rows("Text_Batches") if r.get("state") == "open" and str(r.get("ts")) < old and not str(r.get("key")).startswith("piclater|")][:3]:
            st = requests.get(ANTH + f"messages/batches/{r['batch_id']}", headers=headers, timeout=60).json() or {}
            if st.get("processing_status") != "ended": continue
            if str(r.get("key")).startswith(LATER):                        # an order of its own row (several may share one number): settled by its own name, never booked a second time
                item = _later_item(r["batch_id"], headers, _later_id(r["key"]))
                if item.get("type") != "succeeded": _later_close(r, "dead"); continue
                _later_settle(r, *_later_cost(r, item["message"])[:2]); _later_mark(r, state="done"); continue
            item = json.loads(requests.get(st["results_url"], headers=headers, timeout=120).text.strip().splitlines()[0])["result"]
            if item.get("type") == "succeeded": _batch_cost(r["family"], r["model"], dict(item["message"].get("usage") or {}), r["role"], r["episode_id"], float(r.get("usd") or 0))
            _batch_mark(r["batch_id"], state="done")
    except Exception as e: log(f"an older half-price order was not settled ({str(e)[:120]}): asked again next time", "WARN")

# ---------------------------------------------------------------- an order that is left and read at a later visit (the long films' writer)
LATER = "later|"               # the key of such an order's row on tab Text_Batches begins so: one row an order; its state: sending, open, done, dead (nothing usable: full price), never (it did not arrive)
LATER_KEPT_D = 29              # the seller keeps an answer so many days
PRIVATE_WAIT_MIN = 5.0         # a visit's wait once the code on GitHub is private: waiting costs minutes then

def visit_wait_s():
    """The seconds one visit waits for half-price answers (cell BATCH_VISIT_WAIT_MIN; at most PRIVATE_WAIT_MIN once REPO_PRIVATE_FROM is set)."""
    most = S("BATCH_VISIT_WAIT_MIN", float)
    return max(0.0, min(most, PRIVATE_WAIT_MIN) if str(S("REPO_PRIVATE_FROM") or "").strip() else most) * 60

def _later_id(key): return "r" + hashlib.sha256(str(key).encode()).hexdigest()[:40]      # its custom_id at the seller

def _later_rows(): return [r for r in store().rows("Text_Batches") if str(r.get("key")).startswith(LATER)]

def _later_row(key, bid=""):
    """The row of an order by its number, else by its key; None = no such order ever left."""
    rows = [r for r in _later_rows() if r["key"] == key and r.get("state") != "never"]
    if bid: return next((r for r in rows if r.get("batch_id") == bid), None) or {"ts": iso(), "key": key, "batch_id": bid, "episode_id": "", "role": "", "family": "", "model": "", "state": "open", "usd": ""}
    return rows[-1] if rows else None

def later_known(slot):
    """Did an order of this slot ever leave? The Sheet says so although its file beside the paper is lost."""
    return _later_row(LATER + slot) is not None

LATER_LIVE = ("sending", "open", "done")      # an order that is out or answered: what is paid is read

def later_state(slot):
    """The state of this slot's order, "" when none ever left."""
    return str((_later_row(LATER + slot) or {}).get("state") or "")

def later_dead(slot):
    """An answered order nobody can use (or the seller keeps no more): it is not read again, and what is asked next is asked directly."""
    row = _later_row(LATER + slot)
    if row and row.get("state") in ("open", "done"): _later_mark(row, state="dead")

def _later_mark(row, **cells):
    try: store().update_where("Text_Batches", {"key": row["key"], "batch_id": row["batch_id"], "state": row["state"]}, cells); row.update(cells)
    except Exception as e: log(f"batch {row['batch_id']}: its row was not written ({str(e)[:120]})", "WARN")

def _later_cid(row): return f"bl-{_later_id(row['key'])}-{sum(1 for r in _later_rows() if r['key'] == row['key'] and r.get('state') == 'never')}"      # its own row on tab Cost_Log

def _later_booked(row):
    from whatifs.core import flush_costs
    flush_costs(); cid = _later_cid(row); return next((r for r in store().rows("Cost_Log") if r.get("cid") == cid), None)

def _later_book(row):
    """An order that is out stands on the books, once, at the most it can cost."""
    from whatifs.core import flush_costs
    if _later_booked(row) is None:
        cost(f"claude_{row.get('family') or 'opus'}", "anthropic", 0, float(row.get("usd") or 0), row.get("episode_id"), role=row.get("role"), model=row.get("model"), basis="batch_unread", cid=_later_cid(row)); flush_costs()

def _later_cost(row, message):
    fam = row.get("family") or "opus"; usd, saved, toks = claude_usd(fam, dict(message.get("usage") or {}), row.get("model") or None)
    return usd * S("PRICE_BATCH_DISCOUNT", float), toks, saved * S("PRICE_BATCH_DISCOUNT", float)

def _later_settle(row, usd, toks=None, basis="measured_batch"):
    """The booked row of an order gets what it truly cost. Written over, not added: a second reading books nothing more."""
    from whatifs.core import flush_costs, refresh_spend
    from whatifs.org import finance as FIN
    t = toks or {}
    more = dict(basis=basis, **({"in_tok": t["in"], "cache_read_tok": t["read"], "cache_write_tok": t["w5"] + t["w1h"], "out_tok": t["out"]} if t else {}))
    if _later_booked(row) is None: cost(f"claude_{row.get('family') or 'opus'}", "anthropic", t.get("out", 0), usd, row.get("episode_id"), role=row.get("role"), model=row.get("model"), cid=_later_cid(row), **more)
    else: store().update("Cost_Log", "cid", _later_cid(row), dict(more, inr=round(usd * S("USD_INR", float), 2), usd=round(float(usd), 6), units=t.get("out", 0)))
    flush_costs(); refresh_spend(); FIN.forget()
    try:
        from whatifs import unwatched as UNW; UNW.take_settled(_later_cid(row), round(float(usd) * S("USD_INR", float), 2), round(float(usd), 6))   # the kept copy takes the settled figure in the same step: no false "made smaller" card
    except Exception: pass

def _later_close(row, state, basis="batch_unbilled"):
    """An order that gave no answer and was not billed."""
    _later_settle(row, 0.0, None, basis); _later_mark(row, state=state, **({"batch_id": "-"} if state == "never" else {}))

def _later_opened(rows, bid):
    """The rows of one order get its number in ONE write: all of them or none, so _later_find never takes a part of it for an order that did not arrive."""
    changes = {r["batch_id"]: {"batch_id": bid, "state": "open"} for r in rows}
    try: store().update_many("Text_Batches", "batch_id", changes); [r.update(changes[r["batch_id"]]) for r in rows]
    except Exception as e: log(f"batch {bid}: its rows were not written ({str(e)[:120]})", "WARN")

def later_send(reqs):
    """Orders that wait (each {key, role, episode, fam, mid, headers, body, usd}) go to the seller as ONE. Each stands on tab Text_Batches and on the books, at the most it can cost, BEFORE it leaves,
    so a job killed at any point never sends it twice. -> its number; "" = the seller refused it (nothing billed). BatchLater = nobody heard whether it arrived."""
    from whatifs import governor as G
    rows = [{"ts": iso(), "key": q["key"], "batch_id": "?" + _later_id(q["key"]), "episode_id": q["episode"] or "", "role": q.get("as") or _cost_role(q["role"]), "family": q["fam"], "model": q["mid"], "state": "sending", "usd": round(q["usd"], 5)} for q in reqs]
    top = sum(q["usd"] for q in reqs) * S("USD_INR", float)
    # The durable batch charges cover the request once the reservation is released.
    with G.holding(top, "claude batch", "anthropic", reqs[0]["episode"], says=True, require_record=True):
        store().append("Text_Batches", rows)
        for row in rows:
            _later_book(row)
            if _later_booked(row) is None: raise G.NoRoom("the batch charge could not be booked on the Sheet")
    try:
        r = requests.post(ANTH + "messages/batches", headers=reqs[0]["headers"], json={"requests": [{"custom_id": _later_id(q["key"]), "params": q["body"]} for q in reqs]}, timeout=60)
        if 300 <= r.status_code < 500:                                        # a clear no; a server's own error (5xx) may have taken the order: it is looked for
            log(f"batch create {r.status_code}: {r.text[:200]} - nothing was ordered", "WARN")
            for row in rows: _later_close(row, "dead")
            return ""
        if r.status_code >= 500: raise ValueError(f"batch create {r.status_code}")
        bid = str(r.json()["id"])
    except Exception as e:
        if isinstance(e, RequestException) and not lost(e):
            for row in rows: _later_close(row, "never")
            raise BatchLater("the seller was not reached: nothing left, a later visit orders") from None
        raise BatchLater(f"the order was sent and its answer lost ({type(e).__name__}): a later visit looks for it at the seller") from None
    _later_opened(rows, bid)
    return bid

def _later_item(bid, headers, custom):
    """The result of one order of an ended batch; None = not ended. Raises when it cannot be read."""
    st = requests.get(ANTH + f"messages/batches/{bid}", headers=headers, timeout=60).json() or {}
    if st.get("processing_status") != "ended":
        if not st.get("processing_status"): raise ValueError("no status")
        return None
    lines = [json.loads(x) for x in requests.get(st["results_url"], headers=headers, timeout=120).text.strip().splitlines()]
    return next(x["result"] for x in lines if x.get("custom_id") == custom)

def _later_find(row, headers):
    """The number of an order whose number was never heard: among the seller's latest orders that no row of ours names, the one that answers to its custom_id. "" = it did not arrive; None = it cannot be told yet."""
    custom = _later_id(row["key"]); known = {str(r.get("batch_id")) for r in store().rows("Text_Batches")}; waiting = [r for r in _later_rows() if r.get("state") == "sending"]
    since = iso((parse_iso(row["ts"]) or now_utc()) - dt.timedelta(hours=1))[:19]; unsure = False
    try:
        page = requests.get(ANTH + "messages/batches?limit=1000", headers=headers, timeout=60).json(); data = page["data"]
        for b in data:
            if b["id"] in known or str(b.get("created_at"))[:19] < since: continue
            if b.get("processing_status") != "ended": unsure = True; continue      # its answers cannot be seen yet: ours may be among them
            ids = {json.loads(x).get("custom_id") for x in requests.get(b["results_url"], headers=headers, timeout=120).text.strip().splitlines()}
            if custom in ids: _later_opened([r for r in waiting if _later_id(r["key"]) in ids], b["id"]); return b["id"]
        if page.get("has_more") and data and str(data[-1].get("created_at"))[:19] >= since: unsure = True
    except Exception as e:
        log(f"batch: the seller's list was not read ({str(e)[:120]})", "WARN"); return None
    return None if unsure else ""

def batch_wait(bids, most_s):
    """Sleeps until one of these orders has ended, at most most_s seconds. -> the numbers that have ended."""
    headers = AH(); waited = 0.0; t0 = time.time()
    while waited < most_s and time.time() - t0 < most_s:
        nap = max(0.0, min(60, 10 + waited / 10, most_s - waited)); time.sleep(nap); waited += nap; WAITED["s"] += nap
        got = set()
        for b in bids:
            try:
                if (requests.get(ANTH + f"messages/batches/{b}", headers=headers, timeout=60).json() or {}).get("processing_status") == "ended": got.add(b)
            except Exception as e: log(f"batch {b}: status read failed ({str(e)[:120]})", "WARN")
        if got: return got
    return set()

def _order_tokens(role, fam, max_tokens, eff):
    """The max_tokens of an order for Claude: the role's room where its answers were cut before (_wide_start), inside the money stop."""
    think = think_cap(task_of_call(), eff); nxt = _wide_start(role, int(max_tokens), think, fam)
    return nxt if nxt > max_tokens and (ROOM_GATE is None or ROOM_GATE(nxt + think)) else max_tokens

def _later(role, system, prompt, want_json, max_tokens, episode, temperature, slot, bid, gate, full, urgent, wait_s, group, may_cancel, may_order):
    """ask_batch(later=True). A kept order is READ (never ordered again, whatever the words are today). Without one: ordered, unless urgent or may_order is FALSE (the free credit pays: always direct). full() is the full-price call, taken only when no
    order was made, or the order is settled: lapsed, failed, unusable, or cancelled and read first. gate() is asked before a new order (the money stop); reading asks nothing."""
    key = LATER + (slot or hashlib.sha256(json.dumps([role, str(system), str(prompt), int(max_tokens)]).encode()).hexdigest()[:24])
    row = _later_row(key, bid)
    if row and row.get("state") == "sending":
        found = _later_find(row, AH())
        if found is None: raise BatchLater(f"{role}: whether its order arrived cannot be told yet: it is not sent again", "", (now_utc() - (parse_iso(row.get("ts")) or now_utc())).days > LATER_KEPT_D)
        if found: row.update(batch_id=found, state="open")
        else: _later_close(row, "never"); row = None
    if row is None:
        chain_key, ecls = route(role)
        if urgent or not may_order or FAKE or not S("BATCH_ON", bool) or chain_key not in CHAINS or CHAINS[chain_key][0][0] != "c": return full()
        from whatifs.governor import claude_allowed, monthly_cap_reached, opus_allowed, fits
        if not claude_allowed() or monthly_cap_reached(maintenance=JOB.get("name") in MAINTENANCE_JOBS) or (chain_key in ("opus", "fable") and not opus_allowed()): return full()
        _CALL.task = str(role)      # its thinking room is its own (ask sets it so), not that of whoever was asked before on this thread
        fam = CHAINS[chain_key][0][1]; eff = effort_for(role, ecls)
        body, headers, _info, room, mid, _eff = _claude_body(fam, system, prompt, _order_tokens(role, fam, max_tokens, eff), temperature, False, eff)
        from whatifs import drift as DR
        if mid in _NO_SAMPLING or f"sampling|{mid}" in DR._known(): body.pop("temperature", None)
        usd = claude_usd(fam, {"input_tokens": est_tokens(str(system) + str(prompt)), "output_tokens": room}, mid)[0] * S("PRICE_BATCH_DISCOUNT", float)
        if not fits(usd * S("USD_INR", float)): return full()
        if gate: gate()
        body["system"] = str(system)                                          # no cache mark on an order: writing a cache costs more than plain words, and nobody reads it soon
        req = {"key": key, "role": role, "episode": episode, "fam": fam, "mid": mid, "headers": headers, "body": body, "usd": usd, "as": _cost_role(role)}      # the step's name now: the group is sent later
        if group is not None:
            group.append(req); raise BatchLater(f"{role}: its order goes with the others")
        bid = later_send([req])
        if not bid: return full()
        row = _later_row(key, bid)
    if row.get("state") == "dead": return full()
    headers = AH(); bid = str(row["batch_id"]); episode = row.get("episode_id") or episode; waited = 0.0
    if row.get("state") == "open" and row.get("model"): _later_book(row)
    while True:
        age_h = (now_utc() - (parse_iso(row.get("ts")) or now_utc())).total_seconds() / 3600
        try: item = _later_item(bid, headers, _later_id(key))
        except Exception as e:
            log(f"batch {bid} for {role} was not read ({str(e)[:120]}): it is not ordered again", "WARN", episode)
            raise BatchLater(f"{role}: batch {bid} cannot be read", bid, age_h > LATER_KEPT_D * 24) from None
        if item is not None: break
        if may_cancel and (urgent or age_h > S("BATCH_LATER_MOST_H", float)):      # cancelled and read until it has ENDED: never two paid answers
            shut = _batch_close(bid, headers, episode, _later_id(key))
            if shut == "open": raise BatchLater(f"{role}: batch {bid} did not end after its cancel", bid)
            item = shut or {"type": "canceled"}; break
        if waited >= wait_s: raise BatchLater(f"{role}: batch {bid} is not answered yet", bid)
        nap = max(0.0, min(60, 10 + waited / 10, wait_s - waited)); time.sleep(nap); waited += nap; WAITED["s"] += nap
    if item.get("type") != "succeeded":
        why = _batch_error(item); _later_close(row, "dead"); log(f"batch {bid} for {role}: {item.get('type')}" + (f": {why}" if why else "") + " - nothing billed, asked at the full price", "WARN", episode)
        if why and re.search(r"temperature|top_p|top_k|sampling", why, re.I):
            from whatifs import drift as DR
            _NO_SAMPLING.add(row.get("model")); DR.fell_back("sampling", row.get("model"), episode)
        return full()
    j = item["message"]; usd, toks, saved = _later_cost(row, j); first = row.get("state") != "done"; _later_settle(row, usd, toks)
    try:
        if j.get("stop_reason") in ("max_tokens", "refusal"): raise ValueError(f"batch stop {j.get('stop_reason')}")
        txt = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
        res = (_rtap(role, parse_json(txt)) if REPLY_TAPS else parse_json(txt)) if want_json else txt
    except ValueError as e:                                                  # paid and no use: the full price, as the other batch road does
        _later_mark(row, state="dead"); log(f"batch answer for {role} not usable ({str(e)[:140]}) - normal call instead", "WARN", episode); return full()
    if first:
        CACHE.record(episode, row.get("model"), toks, usd, saved, {"bps": 0, "ttl": [], "hash": "", "prefix_tokens": 0}); _later_mark(row, state="done")
    _note_call("claude", row.get("family") or "opus", row.get("model"), usd)
    if role in OPUS_ALONE and episode: _ONE_WRITER[str(episode)] = "c"
    return res

def ask_batch(role, system, prompt, want_json=True, max_tokens=6000, episode=None, fake_key=None, temperature=0.8, force=False, max_wait_min=None,
              later=False, slot="", bid="", gate=None, full=None, urgent=False, group=None, may_cancel=True, may_order=True):
    """One non-urgent Claude call through the Message Batches API when BATCH_ON (bench refill, monthly brief, strategy, research brief). The batch is
    polled for at most BATCH_MAX_WAIT_MIN minutes; on any error or timeout it is cancelled, and only a clear no (refused, cancelled, errored) sends the SAME
    request through ask() once. 24 Dec 2026: its number stands in Text_Batches before it is waited for, so a run that dies leaves it to the next one; while
    nobody knows whether it was answered, BatchOpen is raised - it is booked at the most it can cost, and never bought again. Cost: PRICE_BATCH_DISCOUNT x the normal rate.
    Prompt caching inside batches is applied as usual; whether the discounts stack was not verified (see the report).
    later=True (_later): an order not answered when this visit's wait is over is NOT cancelled; it stays booked at its most, its row stays open and BatchLater is raised; a later visit reads it."""
    _wide_door(episode, batch=True)                                           # v12 V4c (step 2): a credit-only call is always direct, never a batch
    if later:
        _learn_door(); _ring_fence(role)
        if ASK_TAPS: system = _tap(role, system, prompt)
        full = full or (lambda: ask(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature, _direct=True))
        return _later(role, system, prompt, want_json, max_tokens, episode, temperature, slot, bid, gate, full, urgent, visit_wait_s() if max_wait_min is None else float(max_wait_min) * 60, group, may_cancel, may_order)
    _learn_door()
    _ring_fence(role)                                                      # v12 V4b step 9: the door
    chain_key, ecls = route(role)
    if ASK_TAPS: system = _tap(role, system, prompt)
    if FAKE or not (S("BATCH_ON", bool) or force) or chain_key not in CHAINS or CHAINS[chain_key][0][0] != "c" or _wait_left_s() < 60:      # 23 Dec 2026: the daily job's wait is used up: this small call at the normal price
        return ask(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature, _direct=True)
    from whatifs.governor import claude_allowed, monthly_cap_reached, opus_allowed
    if not claude_allowed() or monthly_cap_reached(maintenance=JOB.get("name") in MAINTENANCE_JOBS) or (chain_key in ("opus", "fable") and not opus_allowed()) or (PREPROD["on"] and PREPROD["deadline"] and PREPROD["deadline"] - BATCH_CLOSE_LOOKS * BATCH_CLOSE_GAP_S <= time.time() + 60):      # REVIEW1 B8: a job whose guard leaves under a minute of waiting never creates a batch only to cancel it
        return ask(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature, _direct=True)
    fam = CHAINS[chain_key][0][1]; bid = None; headers = {}; info = {}; mid = ""; read = False; shut = False; known = 0.0      # AF-L3: `read` = the batch's results were read; `shut` = what _batch_close found (False until it ran: it returns an item, None or "open")
    def _use(item):                                                         # a succeeded result item -> its cost row, then the answer (the same lines for a batch that ended and one closed after a timeout or a failed read)
        j = item["message"]; u = dict(j.get("usage") or {}); u["_sent_1h"] = info.get("sent_1h")
        usd, saved, toks = _batch_cost(fam, mid, u, role, episode, known); _batch_mark(bid, state="done")
        CACHE.record(episode, mid, toks, usd, saved, info)
        txt = "".join(b.get("text", "") for b in j.get("content", []) if b.get("type") == "text")
        if j.get("stop_reason") in ("max_tokens", "refusal"): raise RuntimeError(f"batch stop {j.get('stop_reason')}")
        _note_call("claude", fam, mid, usd)      # CR-2C F3: last_call() names the model that answered a batch too (the audit's K2 reads it)
        return (_rtap(role, parse_json(txt)) if REPLY_TAPS else parse_json(txt)) if want_json else txt
    dear = lambda: claude_usd(fam, {"input_tokens": est_tokens(str(system) + str(prompt)), "output_tokens": room}, mid)[0] * S("PRICE_BATCH_DISCOUNT", float)      # the most this order can cost
    def _open(why):                                                         # nobody knows whether it is answered: on the books at the most it can cost, once
        nonlocal known
        if not known:
            known = dear()
            cost(f"claude_{fam}", "anthropic", 0, known, episode, role=_cost_role(role), model=mid, basis="batch_unread")
            if bid: _batch_mark(bid, usd=round(known, 5))
        return BatchOpen(f"{role}: {why}; it may still be billed, so it is not bought again (Rs {known * S('USD_INR', float):.2f} booked)" + (", the next run reads it" if bid else ""))
    try:
        eff = effort_for(role, ecls); wide = _order_tokens(role, fam, max_tokens, eff)
        body, headers, info, room, mid, eff = _claude_body(fam, system, prompt, wide, temperature, False, eff)
        from whatifs import drift as DR
        if mid in _NO_SAMPLING or f"sampling|{mid}" in DR._known(): body.pop("temperature", None)      # LIVE_AUDIT M4 (F4): a batch has no 400 to fall back on - the drift book's known refusal is applied before it is sent
        plain = body if wide == max_tokens else dict(body, max_tokens=body["max_tokens"] - (wide - max_tokens))      # an order's name does not change because its role learned to take more room
        key = hashlib.sha256(json.dumps(plain, sort_keys=True, default=str).encode()).hexdigest()[:24]
        left = next((x for x in store().rows("Text_Batches") if x.get("key") == key and x.get("state") == "open"), None)
        if left: bid = str(left["batch_id"]); known = float(left.get("usd") or 0); log(f"batch {bid} for {role}: an earlier run ordered it and did not read it - it is read now", "INFO", episode)
        else:
            _batches_old(headers)
            from whatifs import governor as G
            if not FAKE and not G.fits(dear() * S("USD_INR", float)): raise G.NoRoom("monthly budget cap reached for a half-price order; it is not sent")
            try: r = requests.post(ANTH + "messages/batches", headers=headers, json={"requests": [{"custom_id": "r1", "params": body}]}, timeout=60)
            except Exception as e:
                if lost(e): raise _open("the half-price order was sent and its answer lost") from None
                raise
            if r.status_code >= 300: raise RuntimeError(f"batch create {r.status_code}: {r.text[:200]}")
            bid = r.json()["id"]
            safe_append("Text_Batches", [{"ts": iso(), "key": key, "batch_id": bid, "episode_id": episode or "", "role": _cost_role(role), "family": fam, "model": mid, "state": "open", "usd": ""}])
        t0 = time.time(); end_ = t0 + float(max_wait_min or S("BATCH_MAX_WAIT_MIN", float)) * 60
        end_ = min(end_, t0 + _wait_left_s())
        if PREPROD["on"] and PREPROD["deadline"]: end_ = min(end_, PREPROD["deadline"] - BATCH_CLOSE_LOOKS * BATCH_CLOSE_GAP_S)      # LONG L4 (G1, B4): never past the job's own guard - the close (and the direct call, the save) fit before it
        while time.time() < end_:
            nap = max(0.0, min(60, 10 + (time.time() - t0) / 10, end_ - time.time())); time.sleep(nap); WAITED["s"] += nap
            st = requests.get(ANTH + f"messages/batches/{bid}", headers=headers, timeout=60).json()
            if st.get("processing_status") == "ended": break
        else:
            shut = _batch_close(bid, headers, episode)                       # AF-L3 (audit c): cancel, then read until it has ENDED - five seconds and one look never kept "never two paid answers"
            if shut == "open": raise _open(f"batch {bid} did not end after its cancel")
            if not isinstance(shut, dict): raise TimeoutError("batch did not finish in time")
            read = True; return _use(shut)
        res = requests.get(st["results_url"], headers=headers, timeout=120).text.strip().splitlines(); read = True
        item = json.loads(res[0])["result"]
        if item.get("type") != "succeeded":
            _batch_mark(bid, state="done")
            why = _batch_error(item)                                         # LIVE_AUDIT M4 (F4): the errored result's own words, in the log line
            if "temperature" in body and re.search(r"temperature|top_p|top_k|sampling", why, re.I):
                _NO_SAMPLING.add(mid); DR.fell_back("sampling", mid, episode)      # learned as the direct call learns it: the next batch goes without it
            raise RuntimeError(f"batch result {item.get('type')}" + (f": {why}" if why else ""))
        return _use(item)
    except BatchOpen: raise
    except Exception as e:
        log(f"batch path not used for {role} ({str(e)[:140]}) - normal call instead", "WARN", episode)
        if bid and not read and shut is False:                               # AF-L3 (audit c): a status read failed with the batch still open: close it and use its answer if it has one
            shut = _batch_close(bid, headers, episode)
            if isinstance(shut, dict):
                read = True
                try: return _use(shut)
                except Exception as e2: log(f"batch answer for {role} not usable ({str(e2)[:140]}) - normal call instead", "WARN", episode)
            if shut == "open": raise _open(f"batch {bid} could not be read")
        if bid and shut is None: _batch_mark(bid, state="done")              # it ended without an answer: nothing was billed
    return ask(role, system, prompt, want_json=want_json, max_tokens=max_tokens, episode=episode, fake_key=fake_key, temperature=temperature, _direct=True)

def _batch_error(item):
    """LIVE_AUDIT M4: the words of an errored batch result ({"type": "errored", "error": {"type": "error", "error": {"type": ..., "message": ...}}}):
    '<error type>: <message>' of the innermost error that has a message; '' when it has none."""
    e = item.get("error") if isinstance(item, dict) else None; out = ""
    while isinstance(e, dict):
        if e.get("message"): out = f"{e.get('type') or 'error'}: {e['message']}"
        e = e.get("error")
    return out[:300]

BATCH_CLOSE_LOOKS = 18         # AF-L3: _batch_close reads the status at most this many times, BATCH_CLOSE_GAP_S apart (about three minutes)
BATCH_CLOSE_GAP_S = 10

def _batch_close(bid, headers, episode=None, custom=""):
    """AF-L3 (audit c): close an abandoned batch so one request is never paid twice. Cancel it (a failed cancel is told, never raised), then read its status
    until processing_status is "ended" (bounded: BATCH_CLOSE_LOOKS reads). Returns the SUCCEEDED result item (the caller uses it - no direct call), None
    (ended without a usable answer: cancelled, expired or errored - the caller goes direct), or "open" (it never ended, or its answer could not be fetched:
    the caller books the worst case and waits). Never raises."""
    try: requests.post(ANTH + f"messages/batches/{bid}/cancel", headers=headers, timeout=60)
    except Exception as e: log(f"batch {bid}: cancel failed ({str(e)[:120]})", "WARN", episode)
    st = {}
    for n in range(BATCH_CLOSE_LOOKS):
        if n: time.sleep(BATCH_CLOSE_GAP_S)
        try: st = requests.get(ANTH + f"messages/batches/{bid}", headers=headers, timeout=60).json() or {}
        except Exception as e: st = {}; log(f"batch {bid}: status read failed ({str(e)[:120]})", "WARN", episode)
        if st.get("processing_status") == "ended": break
    else: return "open"
    try:
        lines = requests.get(st["results_url"], headers=headers, timeout=120).text.strip().splitlines()
        item = next(x for x in map(json.loads, lines) if x.get("custom_id") == custom)["result"] if custom else json.loads(lines[0])["result"]
        return item if item.get("type") == "succeeded" else None
    except Exception as e:
        log(f"batch {bid}: ended, results not read ({str(e)[:120]})", "WARN", episode); return "open"

def _look_gone(role, e, tried):
    """Job 107 (3): a look whose model answers 'not found' (404) walks the road a text call walks (_refresh_models -> discover_models -> drift.revive): the role's
    next model of its own tier that answers is switched in and asked ONCE more; none answers = drift.gone tells him the same day (one card a day for the role).
    Never a cheaper model in a judge's place, and never a look passed unjudged: the caller still gets None. -> True when a new model stands for the role."""
    if role in tried or not re.search(r"\b404\b|not[_ ]found", str(e), re.I): return False
    tried.add(role); was = model(role); _refresh_models(role)
    return bool(model(role)) and model(role) != was

VISION_ROLES = ("gem_flash", "gem_pro", "gem_flash")      # ask_vision's roads, in order: Flash, then Pro, then Flash again (JOB 52: the stills proof asks Flash alone)

@_one_look
def ask_vision(system, prompt, images, episode=None, roles=VISION_ROLES, think=None, room=None):
    """v8.2: independent frame check by Gemini Flash (then Pro). images = [(mime, base64 string)]. Returns parsed JSON, or None if no model could answer
    (the caller then reports 'vision check unavailable' and carries on: a missing judge never blocks and never fakes a pass). roles = the roads tried in order
    (VISION_ROLES; JOB 52: the stills proof passes its one role, so a failed call is None, never another model). room(role) = may a road after the first be
    asked (the film's own money); False = no answer, nothing bought."""
    if learn_paused(): return None
    if FAKE:
        from whatifs.fakes import fake_reply
        return parse_json(fake_reply("vision", prompt))
    from whatifs.governor import monthly_cap_reached
    if monthly_cap_reached(maintenance=True): return None      # v8.3: the picture check of an episode that is already paid for may use the small reserve above the cap (about Rs 1)
    if getattr(COST_AS, "name", ""): _CUR.task = _cost_role("vision")
    gone = set(); _CALL.down = ""; walked = set()              # the models whose answer was lost: the same look is not bought of them twice (core.lost)
    for k, role in enumerate(roles):
        if role in gone: continue
        if k and room is not None and not room(role):
            log(f"vision check: no room in the film's money for the road via {role}: no answer", "WARN", episode); break
        for _again in (0, 1):
            try: return parse_json(_gemini(role, system, prompt, 4000, 0.1, False, True, images=images, episode=episode, think=think))
            except Exception as e:
                if lost(e): gone.add(role)
                _CALL.down = str(e)[:300]                          # why this thread's look had no answer (vision_down)
                log(f"vision check via {role} failed: {e}", "WARN", episode)
                if not (_again == 0 and role not in gone and _look_gone(role, e, walked)): time.sleep(8); break      # job 107 (3): its model is gone: its successor is asked once
    return None

def vision_down():
    """Why the last ask_vision or ask_video of this thread brought nothing: the last model's error, "" = it was not refused by a provider."""
    return getattr(_CALL, "down", "")

INLINE_MAX = 20 * 1024 * 1024      # K11: Google's page on video understanding - "Always use the Files API when the total request size ... is larger than 20 MB"

@_one_look
def ask_video(system, prompt, youtube_url, seconds=60, episode=None, role="gem_flash", fake=None, max_tokens=2000, think=None, low=False, tail=None):
    """v10 (Outlier Lab): Gemini Flash watches the first `seconds` of a public YouTube video. Parsed JSON, or None (never raises).
    K11 (MEND list, the stranger's eye): `youtube_url` may be a MADE FILE on this machine (a small copy with its sound, made by ffmpeg): it is sent
    INLINE (frames at 1 per second at LOW resolution, and the sound; a .wav / .mp3 / .m4a is a voice alone), never uploaded anywhere; over INLINE_MAX it is not sent (None). `role` =
    the model that watches (gem_pro: the strongest that takes a video with its sound); `fake` = the offline answer (a dict) in fake mode."""
    _CALL.down = ""
    if learn_paused(): return None
    if FAKE:
        if fake is not None: return fake
        from whatifs.fakes import fake_reply
        return parse_json(fake_reply("outlier_video", prompt))
    from whatifs.governor import monthly_cap_reached
    if monthly_cap_reached(maintenance=False): return None
    if getattr(COST_AS, "name", ""): _CUR.task = _cost_role(role)
    walked = set()
    while True:
        try: return _video_once(system, prompt, youtube_url, seconds, episode, role, max_tokens, think, low, tail)
        except Exception as e:
            _CALL.down = str(e)[:300]; log(f"video look failed: {str(e)[:160]}", "WARN", episode)
            if not _look_gone(role, e, walked): return None      # job 107 (3): a judge whose model is gone walks to its successor once, or he is told the same day

def _video_once(system, prompt, youtube_url, seconds, episode, role, max_tokens, think, low, tail):
    if os.path.isfile(str(youtube_url)):
        if os.path.getsize(youtube_url) + len(str(system)) + len(str(prompt)) > INLINE_MAX * 3 // 4:      # base64 grows the file by a third: the request stays under 20 MB
            log(f"video look: {os.path.basename(str(youtube_url))} is too large to send inline - not sent", "WARN", episode); return None
        ext = os.path.splitext(str(youtube_url))[1].lower(); mime = {".wav": "audio/wav", ".mp3": "audio/mp3", ".m4a": "audio/m4a", ".aac": "audio/aac"}.get(ext, "video/mp4")      # REVIEW1 B5: the types Google's audio page lists (read 11 Dec 2026): M4A is audio/m4a, never audio/aac
        parts = [{"inlineData": {"mimeType": mime, "data": _b64(youtube_url)}}, {"text": prompt}]
        return parse_json(_gemini(role, system, prompt, max_tokens, 0.2, False, True, episode=episode, parts=parts, think=think,
                                  video=(None, 0, "low")))      # the parts are sent; the third member asks LOW media resolution (whatifs.stranger prices its frames at it)
    return parse_json(_gemini(role, system, prompt, max_tokens, 0.2, False, True, episode=episode, video=(youtube_url, seconds, "low" if low else None, tail) if tail else (youtube_url, seconds, "low") if low else (youtube_url, seconds), think=think))

def ask_sheet(system, prompt, youtube_url, seconds=60):
    """v12 V5 (the Observatory): Gemini Flash watches the first `seconds` of ONE public video at low resolution and answers the closed sheet.
    Returns (the parsed JSON or None, the rupees it cost). Never raises."""
    if learn_paused(): return None, 0.0
    if FAKE:
        from whatifs.fakes import fake_sheet
        return parse_json(fake_sheet(youtube_url)), 0.0
    from whatifs.governor import monthly_cap_reached
    if monthly_cap_reached(maintenance=False): log("sheet watch skipped: the month's AI cap is reached", "WARN"); return None, 0.0          # FIX-V5b (CR 13): said, never silent
    def spent():
        try: return round(float(last_call().get("usd") or 0) * S("USD_INR", float), 2)
        except Exception: return 0.0
    was = (getattr(_CUR, "task", None), getattr(_CALL, "task", None)); _CALL.last = {}          # FIX-V5b (CR 13): only this call's charge is read
    _CUR.task = "obs_watch"; _CALL.task = "obs_watch"
    try:
        out = parse_json(_gemini("gem_flash", system, prompt, 1500, 0.0, False, True, video=(youtube_url, seconds, "low"), think=2000)); inr = spent()
    except Exception as e:
        log(f"sheet watch failed: {str(e)[:160]}", "WARN"); out, inr = None, spent()          # FIX-V5b (CR 13): a call charged before the fault is spent
    finally:
        for o, v in ((_CUR, was[0]), (_CALL, was[1])): o.__dict__.pop("task", None) if v is None else setattr(o, "task", v)          # FIX-V5b (CR 13): the tags as before the call
    return out, inr

def _b64(path):
    with open(path, "rb") as f: return base64.b64encode(f.read()).decode()

def _pic_type(path): return "image/png" if str(path).lower().endswith(".png") else "image/jpeg"      # v12 B8 step 16: the drawn scenes' judge sends PNG pictures

def _watch_parts(views, prompt, caption=None):
    """What the family that watches and hears is sent: for each view its letter, then its clip inline - a view with no clip (v12 B8 step 16: the drawn scenes'
    judge) its pictures; the prompt last."""
    out = []
    for v in views:
        out.append({"text": caption.format(label=v["label"]) if caption else f"OPENING {v['label']}:"})
        out += ([{"inlineData": {"mimeType": "video/mp4", "data": _b64(v["clip"])}}] if v.get("clip") else
                [{"inlineData": {"mimeType": _pic_type(f), "data": _b64(f)}} for f in v.get("frames") or []])
    return out + [{"text": prompt}]

def _watch_content(views, prompt, caption=None):
    """What the family that sees pictures only is sent: for each view its letter and its film strip (one picture every 2 seconds, sound off); the prompt last."""
    out = []
    for v in views:
        out.append({"type": "text", "text": caption.format(label=v["label"]) if caption else f"OPENING {v['label']} (one picture every 2 seconds, sound off):"})
        out += [{"type": "image", "source": {"type": "base64", "media_type": _pic_type(f), "data": _b64(f)}} for f in v.get("frames") or []]
    return out + [{"type": "text", "text": prompt}]

@_one_look
def ask_watch(role, system, prompt, views, max_tokens=800, think=8000, waits=(90, 240), tight=False, episode=None, caption=None):
    """v12 V1c (the judged floor): ONE look of a first-time viewer - the openings of `views` ([{label, clip, frames}], in the order shown) and the prompt, to
    the chain of `role` (Gemini watches and hears the clips; Claude sees the film strips). Returns the parsed JSON (with "_tight" = True when the answer came
    from an attempt that carried TIGHT_NOTE) or raises RuntimeError. A failed attempt is judged by what was PAID for it, never by an error's words:
    (1) unpaid (no cost was logged) - the same attempt again after each of `waits` (at most two waits a call), then the chain's next model; (2) cut
    (Truncated, paid) - ONE more attempt on the same model with TIGHT_NOTE (Claude one effort lower), and a tight attempt that is cut ends the call;
    (3) paid and useless (declined, not JSON) - the chain's next model, never asked again for this look."""
    _learn_door()
    from whatifs import core as _C
    task = role; chain_key, ecls = route(role); _CUR.task = str(task); _CALL.task = str(task)          # the run's receipt counts it and the cost row carries the task
    if ASK_TAPS: system = _tap(task, system, prompt)
    _CALL.last = {}
    if FAKE:
        from whatifs.fakes import fake_watch, fake_look
        if chain_key in CHAINS and CHAINS[chain_key][0][0] == "c": simulate_claude(CHAINS[chain_key][0][1], system, prompt, max_tokens, False, effort_for(task, ecls), episode)
        out = fake_look(prompt, views) if str(prompt).startswith("FILMS: ") else fake_watch(prompt, views, role)      # v12 F305: the role tells the drawn judge's two looks apart
        p0, r0 = CHAINS[chain_key][0] if chain_key in CHAINS else ("c", _family(chain_key))
        _note_call("claude" if p0 == "c" else "gemini", r0, f"fake-{r0}", 0.0)
        res = parse_json(out)
        if tight and isinstance(res, dict): res["_tight"] = True
        return res
    from whatifs.governor import monthly_cap_reached
    if monthly_cap_reached(maintenance=False): raise RuntimeError("monthly budget cap reached; no new paid model calls will be started")
    left = list(waits); last = None; eff0 = effort_for(task, ecls)
    for prov, r in list(CHAINS[chain_key]):
        t = bool(tight)
        while True:
            pr = str(prompt) + (TIGHT_NOTE if t else ""); eff = (LOWER[eff0] if t else eff0)
            s0 = _C.month_spend()
            try:
                if prov == "c": txt = _claude(r, system, pr, max_tokens, 0.2, False, episode, eff, task=task, content=_watch_content(views, pr, caption), think=think)
                else: txt = _gemini(r, str(system), pr, max_tokens, 0.2, False, True, episode=episode, parts=_watch_parts(views, pr, caption), think=think)
            except Exception as e:
                last = e
                if isinstance(e, (FlexRefused, FlexWaited)):                                                                     # JOB 68: the half-price try was one of the look's tries
                    if left: left.pop(0); log(f"{task} via {r}: {e} - asked again at the normal price", "WARN", episode); continue
                    break
                if _C.month_spend() == s0 and not isinstance(e, Declined):                                                       # (1) unpaid: wait and ask the same attempt again
                    if left:
                        w = left.pop(0); log(f"{task} via {r}: unpaid failure ({type(e).__name__}) - waiting {w}s and asking again", "WARN", episode); time.sleep(w); continue
                    log(f"{task} via {r}: unpaid failure ({type(e).__name__}) - the next model", "WARN", episode); break
                if isinstance(e, Truncated):                                                     # (2) cut, paid: one tighter attempt; a tight attempt that is cut ends the call
                    if t: raise RuntimeError(f"{task}: the look was cut twice at its thinking room") from None
                    log(f"{task} via {r}: cut - asking ONCE more, tighter (effort {eff0 or 'default'} -> {LOWER[eff0]})", "WARN", episode); t = True; continue
                log(f"{task} via {r}: paid and useless ({type(e).__name__}) - the next model", "WARN", episode); break      # (3)
            try: res = parse_json(txt)
            except ValueError as e:
                last = e; log(f"{task} via {r}: the answer is not JSON - the next model", "WARN", episode); break      # (3)
            if t and isinstance(res, dict): res["_tight"] = True
            return res
    raise RuntimeError(f"no model could look for {task}: {type(last).__name__ if last else 'no model in the chain'}") from last

def _shares_prefix(jobs):
    """True when 2+ jobs go to the same Claude chain with the same effort and search setting and the same cached layers (GLOBAL + EPISODE)."""
    from whatifs.prompts import Packed
    if len(jobs) < 2: return False
    keys = set()
    for j in jobs:
        ck, cls = route(j.get("role"))
        if ck not in CHAINS or CHAINS[ck][0][0] != "c": return False
        pk = Packed.of(j.get("system", ""))
        if not (pk.glob or pk.episode): return False
        keys.add((ck, effort_for(j.get("role"), cls), bool(j.get("search")), pk.glob, pk.episode))
    return len(keys) == 1

def ask_many(jobs, workers=4):
    """Independent calls side by side (each role stays its own call; nobody sees another's answer). v8.11: when they share a cached prefix, the cache
    is written ONCE first (a zero-output warm-up; if the model refuses that, the first job runs alone) so every parallel call reads it."""
    jobs = [dict(j, fanout=True) for j in jobs]
    head = []
    if CACHE.on() and _shares_prefix(jobs):
        j0 = jobs[0]; ck, cls = route(j0.get("role")); r = CHAINS[ck][0][1]
        if FAKE:
            simulate_claude(r, j0["system"], j0.get("prompt", ""), j0.get("max_tokens", 6000), j0.get("search"), effort_for(j0.get("role"), cls), j0.get("episode"), True, prewarm=True)
        else:
            from whatifs.governor import claude_allowed
            ok = claude_allowed() and prewarm(r, j0["system"], j0.get("prompt", ""), j0.get("max_tokens", 6000), j0.get("search"), effort_for(j0.get("role"), cls), j0.get("episode"))
            if not ok: head = [ask(**jobs[0])]; jobs = jobs[1:]
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        return head + [f.result() for f in [ex.submit(ask, **j) for j in jobs]]

def selftest():
    m = discover_models()
    status("models_found", bool(m.get("sonnet") and m.get("gem_pro")), json.dumps(m))
    def claude_both():                         # v8.9.3: both Claude roles the pipeline uses; the answer room no longer has to hold the thinking too
        out = []
        for role in ("sonnet", "opus"):
            t = _claude(role, "Reply with the single word OK.", "OK?", 200, 0, False, "selftest")
            if not t.strip(): raise RuntimeError(f"Claude {role} ({model(role)}) answered with no text")
            out.append(f"{role} {model(role)}: {t.strip()[:20]}")
        return "; ".join(out)
    for name, fn in (("anthropic_works", claude_both),
                     ("gemini_works", lambda: _gemini("gem_flash", "Reply {\"ok\":true}", "ping", 200, 0, False, True))):
        try: t = fn(); status(name, bool(t), t[:120])
        except Exception as e: status(name, False, str(e)[:300])


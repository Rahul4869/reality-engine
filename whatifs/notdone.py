"""The mark of every technique the outside learning files (done by us, can do now, needs) and the weekly not-done lines. See docs/CURRENT/SYSTEM.md."""
# UPDATE 1 U11 (the owner's order, 13 Dec 2026): "Nothing observed is stored while a limitation keeps it undone in silence, the pipeline's own
# outside watch included."
#
# Every technique the outside learning files - the weekly scout (Trend_Brief), the technique library (Technique_Library), the daily watch of the small
# channels (Small_Watch) and the playbook (Playbook) - carries ONE mark in its own `mark` field, set by the pipeline itself, by CODE (no model call):
#
#   done by us  - already in the video rules (the table DONE below names the rule);
#   can do now  - a setting or rule the strategy may change: it goes on as a candidate exactly as before (craft intake, the playbook's coin trials);
#   needs       - it cannot be done inside the present money or tools, or without his hand: the field says which, with one rupee figure a month when the
#                 pipeline's own price cells give it.
#
# Each week the weekly message (WhatsApp, its mail) and the dashboard's observations carry at most WEEK_LINES plain lines "Seen on winning channels and
# not done by us yet: <technique> - needs <what, the figure>", newest and most-seen first. A NEEDS line is never dropped unsaid: one not shown waits
# for the next week; once told, "; told <date>" is added to the same field and it leaves by itself; once done (a re-read marks it no longer NEEDS)
# it leaves too. No card, no tap.
#
from __future__ import annotations
import json, re
from whatifs.core import S, log, store, safe_rows, now_utc, parse_iso, scrub

DONE, CAN, NEEDS = "done by us", "can do now", "needs"
WEEK_LINES = 3              # the most lines a week (the owner's order)
TECH_CHARS = 60             # the most characters of the technique's own words in a line
TOLD = "; told "            # added to the field once the line went
STAMP_MAX = 30              # the most rows stamped told in one week (one Sheet write each)
TABS_SEEN = ("Technique_Library", "Trend_Brief", "Playbook")      # the tabs whose rows can be NEEDS (a Small_Watch row is a video: done by us or can do now)

def _living_month(seconds=5):
    """Rs a month for `seconds` more moving seconds in every Short of the month: PRICE_LIVING_USD is one 5 s clip, USD_INR, SHORTS_PER_MONTH."""
    return seconds * S("PRICE_LIVING_USD", float) / 5 * S("USD_INR", float) * S("SHORTS_PER_MONTH", int)

# (pattern, what it needs, rupees a month or None) - the first that matches wins; read before DONE
NEED = (
    (r"\b(on[- ]camera|presenter|talking[- ]head|vlogg?(er|ing)?|face ?cam|creator'?s face|host'?s face|real person|reaction (video|cam))\b",
     "a real face on camera (his hand; the channel is faceless)", None),
    (r"\b(real footage|filmed|on location|drone|live[- ]action|stock footage|b-?roll)\b", "real filmed footage (none of our tools films)", None),
    (r"\b(live ?streams?|livestream\w*|premieres?)\b", "a live stream (his hand)", None),
    (r"\b(collab\w*|duets?|stitch(es|ed)?|shout[- ]?outs?)\b", "another channel's part (his hand)", None),
    (r"\b(trending (audio|sounds?|songs?)|licensed (music|songs?)|popular songs?|viral sounds?)\b",
     "a trending licensed sound (YouTube gives a pipeline no such sound)", None),
    (r"\b(lip[- ]?sync\w*|talking avatars?)\b", "a talking avatar (no such tool in the pipeline)", None),
    (r"\b(every shot mov\w*|full[- ]motion|all[- ]motion|longer (moving )?clips?|more motion|continuous motion)\b", "5 more moving seconds a Short", _living_month),
    (r"\b(giveaways?|merch\w*|paid promotion|promoted posts?)\b", "money or his hand outside the videos", None),
)
# (pattern, the rule of ours that already does it)
DONE_BY = (
    (r"\b(pov|point of view|first[- ]person|second[- ]person)\b", "the first line is the viewer's own ('you') - the Shorts' you_pov opening"),
    (r"\b(captions?|subtitles?|on[- ]screen (text|words)|text overlays?|word[- ]by[- ]word|kinetic text)\b", "captions in short groups on every Short"),
    (r"\b(what if|question titles?|titles? as a question)\b", "the plain what-if question (one of the two title arms)"),
    (r"\b(loop\w*|seamless(ly)?)\b", "the Short ends on its first picture (the loop)"),
    (r"\b(series|part (one|two|[0-9])|day (one|two|[0-9])|cliff[- ]?hangers?|episodic)\b", "format B's series, Day 1 and Day 2"),
    (r"\b(sound effects?|sfx|whoosh\w*|risers?|bass drops?|ambien(t|ce)|music beds?|soundtracks?|music)\b", "sound effects and music under every Short"),
    (r"\b((fast|quick|jump|rapid) cuts?|cuts? every|new (shot|picture) every|pacing)\b", "a new picture every few seconds (the sights rule)"),
    (r"\b(cold open|instant hook|hook in the first (second|frame|seconds?)|first second)\b", "the hook is the first sentence, inside the first second"),
    (r"\b(twists?|reveals?|payoffs?|punchlines?)\b", "every format ends on a payoff"),
    (r"\b(zoom\w*|ken burns|push[- ]in|pans?|panning)\b", "the stills move by code (zoom and pan)"),
)
_NEED = [(re.compile(p, re.I), w, f) for p, w, f in NEED]
_DONE = [(re.compile(p, re.I), w) for p, w in DONE_BY]

def mark(text):
    """(kind, what, rupees a month or None) of ONE technique's words: NEEDS first, then DONE BY US, else CAN DO NOW. By code, no model call."""
    t = " ".join(str(text or "").split())
    for rx, what, fn in _NEED:
        if rx.search(t):
            try: inr = round(fn()) if fn else None
            except Exception: inr = None
            return NEEDS, what, inr
    for rx, what in _DONE:
        if rx.search(t): return DONE, what, None
    return CAN, "", None

def label(kind, what="", inr=None):
    """The field's words: 'done by us: <rule>' / 'can do now' / 'needs: <what>; about Rs N a month'."""
    if kind == NEEDS: return f"needs: {what}" + (f"; about Rs {inr} a month" if inr else "")
    if kind == DONE: return f"done by us: {what}"
    return CAN

def row_mark(parts):
    """The mark of a row that names several aspects of one video (hook, first 3 s, cuts, sound, payoff): the first NEEDS aspect; else CAN DO NOW if
    any aspect is not ours yet; else DONE BY US (the first aspect's rule). '' when no aspect has words."""
    got = [(p, mark(p)) for p in parts if str(p or "").strip() and str(p).strip().lower() != "unknown"]
    if not got: return ""
    for p, m in got:
        if m[0] == NEEDS: return label(*m)
    if any(m[0] == CAN for _p, m in got): return CAN
    return label(*got[0][1])

def title_mark(title):
    """A small channel's hit (Small_Watch): DONE BY US when its title is one of our two title arms (a question, or 'you'/'your' among the first three
    words and no question mark), else CAN DO NOW (its premise goes to the idea bench as before)."""
    t = str(title or "").strip()
    first = re.findall(r"[a-z']+", t.lower())[:3]
    if t.endswith("?"): return label(DONE, "the plain question title (one of the two title arms)")
    if "?" not in t and {"you", "your", "yours"} & set(first): return label(DONE, "the 'you' statement title (one of the two title arms)")
    return CAN

# ------------------------------------------------------------------ the weekly lines
def _tech(tab, r):
    """The technique's own words of a row (what the line names)."""
    if tab == "Technique_Library":
        m = str(r.get("mark") or "")
        for k in ("hook_device", "first_3s_visual", "cut_rhythm", "sound_moment", "payoff_structure"):
            v = str(r.get(k) or "")
            if v and mark(v)[0] == NEEDS and mark(v)[1] in m: return v
        return str(r.get("hook_device") or r.get("title") or "")
    if tab == "Trend_Brief":
        if r.get("kind") == "exploding":
            try: d = json.loads(r.get("detail") or "{}")
            except ValueError: d = {}
            vals = [str(v) for v in (d.values() if isinstance(d, dict) else []) if v]
            return next((v for v in vals if mark(v)[0] == NEEDS), str(r.get("item") or ""))
        return str(r.get("item") or "")
    return str(r.get("rule") or "")

def _ts(tab, r):
    if tab == "Trend_Brief":
        try:
            import datetime as dt
            y, w = str(r.get("week") or "").split("-W"); return dt.datetime.fromisocalendar(int(y), int(w), 1).replace(tzinfo=dt.timezone.utc)
        except Exception: return None
    return parse_iso(str(r.get("ts") or r.get("added") or ""))

def pending(now=None):
    """The NEEDS still unsaid, grouped by what they need: [{what, inr, tech, n, newest, rows: [(tab, row)]}], newest and most-seen first. A row is
    pending while its field says NEEDS, it carries no told stamp, and its own words still read NEEDS (done since -> it leaves)."""
    now = now or now_utc(); groups = {}
    for tab in TABS_SEEN:
        for r in safe_rows(tab):
            m = str(r.get("mark") or "")
            if not m.startswith(NEEDS) or TOLD in m: continue
            tech = _tech(tab, r); k, what, inr = mark(tech)
            if k != NEEDS: continue                                     # done since (or the words changed): it leaves by itself
            g = groups.setdefault(what, {"what": what, "inr": inr, "tech": tech, "n": 0, "newest": None, "rows": []})
            t = _ts(tab, r); g["n"] += 1; g["rows"].append((tab, r))
            if t and (g["newest"] is None or t > g["newest"]): g["newest"], g["tech"] = t, tech
    return sorted(groups.values(), key=lambda g: (-(g["newest"].timestamp() if g["newest"] else 0) // 86400, -g["n"]))

def line(g):
    """One plain line (his phone shows it whole)."""
    tech = " ".join(str(g["tech"] or "").split()).strip(" .")
    tech = tech if len(tech) <= TECH_CHARS else tech[:TECH_CHARS - 3].rstrip() + "..."
    return (f"Seen on winning channels and not done by us yet: {tech} - needs {g['what']}" + (f", about Rs {g['inr']} a month" if g.get("inr") else "") + ".")

def week_lines(now=None):
    """[(line, group)] of the week: at most WEEK_LINES. Never raises."""
    try: return [(line(g), g) for g in pending(now)[:WEEK_LINES]]
    except Exception as e: log(f"the not-done lines were not built: {scrub(e)[:120]}", "WARN"); return []

def _key(tab, r):
    if tab == "Technique_Library": return {"ts": r.get("ts"), "video_id": r.get("video_id")}
    if tab == "Trend_Brief": return {"week": r.get("week"), "item": r.get("item"), "detail": r.get("detail")}      # an old row's item is emptied: its detail keeps it apart
    return {"rule_id": r.get("rule_id")}

def told(shown, now=None):
    """The lines that WENT (in the weekly message's text): '; told <date>' is added to each of their rows' field, so they leave by themselves.
    `shown`: [(line, group)]. Returns the rows stamped. Never raises."""
    now = now or now_utc(); st = store(); n = 0; day = now.strftime("%Y-%m-%d")
    for _l, g in shown:
        for tab, r in g["rows"]:
            if n >= STAMP_MAX: break
            try:
                if st.update_where(tab, _key(tab, r), {"mark": str(r.get("mark") or "") + TOLD + day}): n += 1
            except Exception as e: log(f"a not-done line was not stamped told: {scrub(e)[:120]}", "WARN")
    return n

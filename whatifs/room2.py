"""Writers' room v2 (the default): diverse drafts from one strong writer, a blind cross-family jury, one checklist revision and the joke tournament. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, re
from whatifs.core import S, log, store, iso, scrub

JURY = (("jury", "Gemini Pro"), ("jury_flash", "Gemini Flash"), ("jury_claude", "Claude Sonnet"))
JOKE_JURY = (("jury", "Gemini Pro"), ("jury_claude", "Claude Sonnet"))
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

DRAFT_RUBRIC = ("Rank these narrations for an animated courtroom-comedy science show, best first. Judge ONLY what a viewer would feel: (1) would a "
                "stranger keep watching after the first 10 seconds; (2) clear stakes and a curiosity gap that pays off; (3) escalation with 'but/therefore', "
                "no 'and then'; (4) genuinely funny character moments; (5) accurate science; (6) a verdict that lands. Ignore length differences. The "
                "narrations are anonymous; never guess who wrote them.")
JOKE_RUBRIC = ("Rank these alternative lines for ONE moment of an animated courtroom-comedy science show, funniest first. A great line is surprising, "
               "clear on one listen, true to the speaking character, and lands its punch word last. Lines are anonymous.")

def _rubric(kind):
    """v12 V2a: the jury ranks by the episode's format ('drafts' | 'jokes'); the trial keeps the rubrics above."""
    from whatifs import formats as FMT
    return FMT.rubric(kind) or (DRAFT_RUBRIC if kind == "drafts" else JOKE_RUBRIC)

def _jury_ask(role, rubric, items, context, episode, fake_key="jury", strict=False):
    """One judge, one order -> ranking of letters (best first). strict (FX-D, SILENTFAIL_MG_D 4: the compilation's words floor): an answer that names
    no letter raises - it judged nothing, so it is never padded into the order shown."""
    from whatifs.models import ask
    labels = LETTERS[:len(items)]
    body = "\n\n".join(f"[{l}]\n{t}" for l, t in zip(labels, items))
    sysmsg = rubric + ' Return JSON only: {"ranking": ["<letter>", ...] (every letter once, best first), "weakest_point": {"<letter>": "<one concrete fix>"}}'
    out = ask(role, sysmsg, (f"CONTEXT: {context}\n\n" if context else "") + body, episode=episode, fake_key=fake_key, max_tokens=1200, temperature=0.2)
    rk = [x for x in (out.get("ranking") or []) if x in labels]
    if strict and not rk: raise ValueError("the judge named no letter")
    rk += [l for l in labels if l not in rk]                                   # a judge that skipped a letter ranks it last
    return rk, out.get("weakest_point") or {}

def jury(items, rubric, context, episode, stage, judges=JURY, orders=None):
    """Blind ranking by several judges, each in ORDERINGS orders (original + reversed). Borda count. Returns (winner_index, detail)."""
    n = len(items)
    if n <= 1: return 0, {"scores": [1.0] * n, "judges": []}
    orders = orders or max(1, S("JURY_ORDERINGS", int))
    from whatifs import win as WIN; judges = WIN.judges(judges, episode)      # BATTLE B4: a credit-only script has no Google judge (its own Google stop is 0): the same Claude model is not asked three times
    score = [0.0] * n; notes = {}; rows = []; per = []
    for role, name in judges:
        for o in range(orders):
            idx = list(range(n)) if o % 2 == 0 else list(reversed(range(n)))
            try: rk, wp = _jury_ask(role, rubric, [items[i] for i in idx], context, episode)
            except Exception as e:
                log(f"jury {name} order {o} failed: {scrub(e)[:100]}", "WARN", episode); continue
            pos = {LETTERS[k]: idx[k] for k in range(n)}
            ranked = [pos[l] for l in rk]
            for place, i in enumerate(ranked): score[i] += (n - 1 - place)
            for l, fix in wp.items():
                if l in pos: notes.setdefault(pos[l], []).append(str(fix)[:200])
            per.append({"judge": name, "order": o, "ranking": ranked})
            rows.append({"ts": iso(), "episode_id": episode, "stage": stage, "judge": name, "order": o, "ranking": json.dumps(ranked), "n": n})
    try:
        if rows: store().append("Jury_Log", rows)
    except Exception: pass
    if not per: return 0, {"scores": score, "judges": [], "failed": True}
    win = max(range(n), key=lambda i: (score[i], -i))
    return win, {"scores": score, "judges": per, "notes": notes}

# ---------------------------------------------------------------- drafts -> jury -> one checklist revision
def _archetypes(n, episode):
    from whatifs import brain as BR
    names = list(BR.HOOK_ARCHETYPES)
    first = (BR.choose("hook", "long").get("level") if S("BRAIN_ON", bool) else None) or names[0]
    out = [first] + [x for x in names if x != first]
    return out[:max(1, n)]

def write(spine, wbrief, d, episode):
    """Returns (script_dict, verdict_like). The verdict carries the jury's scores so the room's logs keep working."""
    from whatifs.models import ask_many, ask
    from whatifs import brain as BR, growth as GR
    n = max(1, S("ROOM_V2_DRAFTS", int))
    from whatifs import room as ROOM
    if ROOM.proven_line(spine):                                               # MEND2 M2 ruling 1 (Fable desk, 11 Dec): a proven first line beats an archetype - the
        arch = [f"first_line_{k + 1}" for k in range(n)]                      # FIRST LINE of the brief stays first and no cold-open archetype is sent beside it
        reqs = [dict(role="writer", system=wbrief, episode=episode, fake_key="writer", max_tokens=16000,
                     prompt="Write the full narration. It opens on the FIRST LINE above, word for word, as its cold open; everything after it follows the bible "
                            "and the rules above.") for _ in arch]
    else:
        arch = _archetypes(n, episode)
        reqs = [dict(role="writer", system=wbrief, episode=episode, fake_key="writer", max_tokens=16000,
                     prompt=f"Write the full narration. COLD-OPEN ARCHETYPE (mandatory, it shapes the first 10 seconds): {a} - {BR.HOOK_ARCHETYPES.get(a, '')}. "
                            "Everything after the cold open follows the bible and the rules above.") for a in arch]
    from whatifs.org import salvo as SAL
    deep = SAL.depth_split(d, spine, episode, reqs)                           # v12 V4b step 8a (memo 3.8 B7; DQ 7): a launch pair video's k drafts carry the depth brief
    if isinstance(d.get("depth"), dict) and not d["depth"].get("skipped"): d["depth"]["sent"] = SAL.marked(reqs)    # the call site hashes the text between the markers of each prompt it really sends
    drafts = ask_many(reqs)
    ok = [(a, x) for a, x in zip(arch, drafts) if isinstance(x, dict) and str(x.get("script", "")).strip()]
    carried = [c for c, x in zip(deep, drafts) if isinstance(x, dict) and str(x.get("script", "")).strip()]
    if not ok: raise RuntimeError("room v2: no draft came back")
    texts = [x["script"] for _, x in ok]
    ctx = f"Premise: {spine.get('premise', '')}. Promise to the viewer: {GR.promise_text(spine.get('promise'))}"
    win, info = jury(texts, _rubric("drafts"), ctx, episode, "drafts")
    chosen_arch, script = ok[win]
    SAL.depth_contest(d, episode, carried, win)                                # v12 V4b step 8a: ONE Contests row (card depth); the blind jury picked as today
    d["room_v2"] = {"drafts": [a for a, _ in ok], "winner": chosen_arch, "scores": [round(s, 1) for s in info["scores"]]}
    d["hook_archetype"] = "" if chosen_arch.startswith("first_line_") else chosen_arch      # no archetype was sent: none is recorded (check no_retired: N/A)
    fixes = list(dict.fromkeys(info.get("notes", {}).get(win, [])))[:4]
    if S("RETENTION_GATE_ON", bool):
        fixes += GR.retention_issues(script.get("script", ""), spine.get("promise"), S("WPM_ESTIMATE", float), script.get("loops"))["issues"][:4]
    from whatifs.org import learning as LRN                                    # v12 B8b step 6: a doctor-note type whose rule is running is measured on EVERY script the room writes
    mine = LRN.self_notes(script.get("script", ""), spine, loops=script.get("loops"))
    fixes += [x for v in mine.values() for x in v if x not in fixes][:S("DOCTOR_SELF_MAX", int)]          # the ONE revision that exists, below: no new call
    d["doctor_learned"] = {"types": sorted(mine), "found": {t: len(v) for t, v in mine.items()}, "at": iso()[:10], "on": S("DOCTOR_NOTES_ON", bool)}      # FX-E (MG-E CR 1): the day it was measured and the switch it was measured under
    if fixes:                                                                  # ONE revision against a concrete checklist (research: one pass, specific)
        rev = ask("rewrite", wbrief, "REVISION CHECKLIST (apply every item; keep every label, tag, '## BEAT' line and fact): "
                  + " ".join(f"({k + 1}) {x}" for k, x in enumerate(fixes)) + "\nNARRATION:\n" + script.get("script", "") + "\nRewrite the full narration.",
                  episode=episode, fake_key="writer", max_tokens=16000)
        if str(rev.get("script", "")).strip(): script = rev; d["room_v2"]["revised_with"] = len(fixes)
    log(f"room v2: {len(ok)} drafts {[a for a, _ in ok]} -> jury chose '{chosen_arch}' {d['room_v2']['scores']}", episode=episode)
    verdict = {"verdict": "PASS", "scores": {"jury_borda": max(info["scores"])}, "fixes": {"checklist": fixes}, "room": "v2"}
    return script, verdict

# ---------------------------------------------------------------- the joke tournament (strong judges see EVERY candidate)
def _spoken(line):
    """(prefix, spoken text) of a script line; prefix keeps the speaker label and every bracket tag exactly."""
    m = re.match(r"^((?:\s*\[[^\]]*\]\s*)*(?:[A-Z][A-Z .'-]{1,24}:\s*)?(?:\s*\[[^\]]*\]\s*)*)(.*)$", line)
    return (m.group(1), m.group(2)) if m else ("", line)

def joke_slots(text, k):
    """Scene-ending spoken lines (the 'button' of each beat), spread over the episode, at most k."""
    lines = text.split("\n"); ends = []
    for i, l in enumerate(lines):
        if l.startswith("## BEAT") and i > 0:
            j = i - 1
            while j >= 0 and not _spoken(lines[j])[1].strip(): j -= 1
            if j >= 0 and len(_spoken(lines[j])[1].split()) >= 4: ends.append(j)
    if not ends: return []
    step = max(1, len(ends) // max(1, k))
    return ends[::step][:k]

def jokes(script, wbrief, episode):
    if not S("JOKE_TOURNAMENT_ON", bool): return script, {}
    from whatifs.models import ask
    text = script.get("script", ""); lines = text.split("\n")
    slots = joke_slots(text, S("JOKE_SLOTS", int))
    if not slots: return script, {"slots": 0}
    asks = [{"slot": str(i), "line": _spoken(lines[i])[1], "before": " ".join(_spoken(x)[1] for x in lines[max(0, i - 3):i])[-400:]} for i in slots]
    cand = ask("punchup", wbrief, f"For EACH slot write {S('JOKE_CANDIDATES', int)} alternative lines for the same speaker and moment: funnier, surprising, "
               "clear on one listen, punch word last, same facts. Return JSON only: {\"<slot>\": [\"line\", ...]}\nSLOTS: " + json.dumps(asks, ensure_ascii=False),
               episode=episode, fake_key="punchup", max_tokens=6000)
    changed = 0; detail = []
    for a in asks:
        alts = [str(x).strip() for x in (cand.get(a["slot"]) or []) if str(x).strip()][:S("JOKE_CANDIDATES", int)]
        if not alts: continue
        items = [a["line"]] + alts                                             # the original is always in the running
        win, info = jury(items, _rubric("jokes"), "Moment: " + a["before"], episode, "jokes", judges=JOKE_JURY, orders=1)
        if win != 0 and info["scores"][win] > info["scores"][0]:
            i = int(a["slot"]); pre, _ = _spoken(lines[i]); lines[i] = pre + items[win]; changed += 1
        detail.append({"slot": a["slot"], "won": win, "n": len(items)})
    if changed: log(f"joke tournament: {changed} of {len(asks)} lines improved", episode=episode)
    return dict(script, script="\n".join(lines)), {"slots": len(asks), "changed": changed, "detail": detail}

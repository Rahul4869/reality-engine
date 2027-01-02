"""Generates docs/CURRENT/SYSTEM.md from the live code (run: python tools/gen_docs.py); the test suite fails when the committed file differs. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, contextlib, datetime as dt, os, re, sys, types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path: sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "docs", "CURRENT", "SYSTEM.md")
PAPER_CLOCK = dt.datetime(2027, 1, 11, 6, 0, tzinfo=dt.timezone.utc)      # the one day every figure of the paper is worked out for, whatever day it is made: the last price step the code knows (tests/test_docs_current.py says when a later one is written)

# The settings a build or setup chat must know (group -> keys). Value and note are read from core.DEFAULTS, never typed here.
KEY_SETTINGS = [
    ("Money", ["BUDGET_CEILING_INR", "BUDGET_FLOOR_INR", "MONTH_CAP_OVERRIDES", "BUDGET_GUARD_PCT", "BREAKOUT_FUND_CAP_INR", "BUDGET_MODE", "STANDARD_MAX_LONG_PER_MONTH"]),
    ("Schedule and formats", ["PUBLISH_DAYS", "SHORTS_TRACK_ON", "SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "LADDER_ON", "LADDER_WINDOW_DAYS", "SHORT_MASTER_KEEP_DAYS", "SHORTS_BREAKOUT_X", "FOLLOWUP_WITHIN_H", "CASEFILES_ON", "DEEP_TRIAL_ON", "PREPROD_ON", "PAUSED", "SCENE_FELT_OK"]),
    ("Writers' room and show", ["ROOM_MODE", "ROOM_V2_DRAFTS", "SHOW_MODE", "CONSTITUTION", "BRAIN_ON", "BRAIN_HOLDOUT"]),
    ("Pictures, motion, voice", ["ART_STYLE", "FAL_HERO_MODEL", "FAL_STILL_MODEL", "ANIM_SHOTS", "PARTICLES_ON", "LIVING_CHARACTERS_ON", "LIFE_LAYER_ON", "VOICE_ENGINE_PICK", "TTS_ENGINE", "LIGHT_LEADS_ON", "SCORE_ON", "STAGE_EFFECTS_ON", "STAGE_OUT_FPS", "STAGE_FRAME_S"]),
    ("Quality gates", ["CONTRACT_ON", "CONTRACT_OFF", "BREAKOUT_HARD_BAR", "REHOOK_MAX_GAP_SEC", "JOKE_EVERY_SEC_LONG", "VISUAL_CHANGE_MAX_S", "PROMISE_BY_SEC", "IDEA_MIN_VIEWS"]),
    ("Owner", ["WA_ON", "BUILDS_ON", "DASH_ON"]),
    ("Knowledge Palace", ["PALACE_ON", "PALACE_PLAYBOOK_TOKENS", "PALACE_PLAYBOOK_TOKENS_BY_DEPT", "PALACE_LIMITS_SHARE", "PALACE_CANON_TOKENS", "PALACE_REVIEW_DAYS", "PALACE_KIND_CAPS"]),
    ("Creative departments", ["ORG_PROMPT_INJECT", "CANON_CALLBACK_ON", "CREATIVE_MEMO_MAX_PER_RUN", "CREATIVE_MEMO_SAME_MAX", "PALACE_PROMPT_EST_INR"]),
    ("Organisation", ["ORG_ON", "ORG_SLA_HOURS", "ORG_ESCALATE_HOURS", "ORG_OWNER_REMINDS_MAX", "ORG_DEVIATION_PCT", "ORG_CAPS_INR", "ORG_RUN_STALE_H"]),
]

# The v12 "Organisation" build, batch by batch. Edit ONLY when a batch is accepted (handoff_v12/BUILD_STATE.md is the detailed record).
ORG_STATUS = [
    ("Truth hygiene: one current truth (this file, the registry of retired concepts, check `docs_current`)", "built"),
    ("Knowledge Palace core (`whatifs/org/palace.py`: guarded items, life cycle, versions, bounded playbooks, founding knowledge, check `palace_health`; section 10)", "built"),
    ("Memos and the department contract (`whatifs/org/schemas.py`, `memos.py`, `registry.py`, `runner.py`; the long-video pipeline and the daily learning job run under it; checks `dept_contract`, `takeaways_written`; section 11)", "built"),
    ("Playbooks inside the creative departments' model prompts, cited back with quotes code verifies, the show's canon written by code and paid back in every script, creative memos (`whatifs/org/cite.py`, `canon.py`; checks `palace_injected`, `palace_cited`, `canon_in_brief`)", "built (B6a)"),
    ("Execution Engine (`whatifs/org/levers.py`, `execute.py`: a ticket becomes a typed change that is written down before and after, verified by later evidence or rolled back; checks `decisions_executed`, `lever_verified`; section 12)", "built"),
    ("R&D and the Review Board (`whatifs/org/rnd.py`, `board.py`; check `research_cadence`)", "built (B5)"),
    ("The Council (`whatifs/org/council.py`; check `council_held`; switched off by `COUNCIL_ON`)", "built (B6b)"),
    ("QA repair loop, learning loop with the Librarian's merges and outcome scores, Owner Office", "not built yet"),
]

# Tabs whose name invites a wrong reading.
TAB_NOTES = {"Technique_Library": "the outlier-video library (techniques seen in other channels' outliers); NOT the learning core",
             "Technique_Evidence": "the learning core's evidence table (whatifs/brain.py)",
             "Playbook": "the older research rulebook (whatifs/playbook.py); NOT a Palace playbook",
             "Palace_Items": "the Knowledge Palace index (whatifs/org/palace.py)",
             "Palace_Versions": "one row per Palace change: running version + hash of the whole Palace",
             "Palace_Playbooks": "each distinct department playbook the Palace built (id = hash of its text)",
             "Memos": "one row per memo between departments (whatifs/org/memos.py)",
             "Sessions": "one row per department run with its six chained receipts (whatifs/org/runner.py)",
             "Takeaways": "what every department run learned; new findings are also proposed to the Palace",
             "Org_Audit": "one row per department run, escalation and watchdog pass that did something"}

def clean(note):
    """A settings note without its version / rule-number labels (those are history; the doc states only what is true now)."""
    n = re.sub(r"^\s*v\d+(?:\.\d+)*[a-z]?(?:-\w+)?(?:\s*\([^)]*\))?:\s*", "", str(note or ""))
    n = re.sub(r"\s*\(K\d+\w?\)", "", n)
    return n.replace("|", "/").strip()

def _cell(s):
    return str(s).replace("|", "/").replace("\n", " ").strip()

def _modules():
    rows = []
    for d in ("whatifs", "tools"):
        for dp, dn, fn in os.walk(os.path.join(ROOT, d)):               # sub-packages too (whatifs/org)
            dn[:] = sorted(x for x in dn if x != "__pycache__")
            for f in sorted(fn):
                if not f.endswith(".py"): continue
                src = open(os.path.join(dp, f), encoding="utf-8").read()
                if not src.strip(): continue
                doc = (ast.get_docstring(ast.parse(src)) or "").strip().splitlines()
                rows.append((os.path.relpath(os.path.join(dp, f), ROOT).replace(os.sep, "/"), (doc[0] if doc else "").replace(" See docs/CURRENT/SYSTEM.md.", "")))
    return rows

def _palace(A):
    """Section 10: the Knowledge Palace, read from whatifs/org/palace.py and the seed files (never typed here)."""
    from whatifs.org import palace as PAL, DEPARTMENTS, STAGES
    items, bad = PAL.seed_items()
    items, bad = [i for i in items if i["seed_file"] != "core"], [b for b in bad if not b.startswith("core:")]      # v12 V4c step 6: the folder's items only; the pinned core has its own line, the same text with CORE_PIN_ON TRUE or FALSE
    by_kind, by_file = {}, {}
    for it in items:
        by_kind[it["kind"]] = by_kind.get(it["kind"], 0) + 1; by_file[it["seed_file"]] = by_file.get(it["seed_file"], 0) + 1
    A("## 10. Knowledge Palace (`whatifs/org/palace.py`)")
    A("- One repository every department reads and writes. Index: tab `Palace_Items` (one row per item; enough to build a playbook in one read). Full bodies:")
    A("  founding items resolve from `whatifs/org/seed/`, runtime items live in the Drive folder palace/. Nothing is ever deleted.")
    A(f"- Kinds ({len(PAL.KINDS)}): {', '.join(PAL.KINDS)}. Limits (served first, never dropped silently): {', '.join(PAL.LIMIT_KINDS)} and every item holding the owner's words.")
    A(f"- Statuses: {', '.join(PAL.STATUSES)}. Only {', '.join(PAL.SERVABLE)} can reach a prompt (`palace.servable`, the guard that runs before any ranking).")
    A("- The write gate (`palace.check`): dated evidence is required, trust is computed from the evidence type, every `applied_in` reference must exist in the code,")
    A("  and text that names a retired concept, reads like an instruction to a model or proposes gaming the platform is refused.")
    A("- Evidence types and the trust code gives them: " + ", ".join(f"{k} {v}" for k, v in PAL.EVIDENCE.items()) + ".")
    A("- The owner's words change only by the owner. An item that is retired or superseded sends everything derived from it back for re-validation (`palace._cascade`).")
    A("- Expiry: past `review_by` an item leaves every playbook until re-validated; a limit stays served, marked review due, and is reported.")
    A(f"- Playbook (`palace.playbook(dept, stage, topic)`): guard, then lanes (limits, proven, accepted, testing), then relevance, filled under a hard cap of "
      f"{PAL.core.DEFAULTS['PALACE_PLAYBOOK_TOKENS'][0]} estimated tokens; limits hold a reserved share of {PAL.core.DEFAULTS['PALACE_LIMITS_SHARE'][0]}. "
      "Same Palace state = byte-identical text; `playbook_id` is the hash of the text.")
    A("- Runs in production: `palace.daily` in the learning job, `palace.maintain` in Setup, contract check `palace_health` on every episode.")
    A("- Every wired department run loads its playbook (section 11); the creative runs (D4 write and draft, D5 package, D6 plan) put it INTO their model")
    A("  prompts and cite what they applied (v12 B6a). Not yet wired (later batches): the Librarian's merges, outcome scores.")
    A("")
    A(f"**Founding knowledge** ({len(items)} items in `whatifs/org/seed/`; {len(bad)} invalid): " + ", ".join(f"{k} {v}" for k, v in sorted(by_file.items())) + ".")
    A("By kind: " + ", ".join(f"{k} {v}" for k, v in sorted(by_kind.items())) + ".")
    from whatifs import enforce as ENF
    A(f"**Pinned core** ({len(ENF.CORE)} rows of `whatifs/enforce.py:CORE`, served as Palace items of priority 3 while CORE_PIN_ON is TRUE; v12 V4c step 6, owner's item 146): " + ", ".join(r["id"] for r in ENF.CORE) + ".")
    A("")
    A("**Life cycle** (`palace.MOVES`; a move that is not listed is illegal for everyone)")
    A("")
    A("| from | to | who may make the move |")
    A("|---|---|---|")
    for (frm, to), who in PAL.MOVES.items(): A(f"| {frm} | {to} | {'anyone' if who == PAL.ANY else ', '.join(who)} |")
    A("")
    A("**Review window and size cap by kind** (days before re-validation, 0 = never; most served items)")
    A("")
    A("| kind | review days | cap |")
    A("|---|---|---|")
    for k in PAL.KINDS: A(f"| {k} | {PAL.REVIEW_DAYS[k]} | {PAL.KIND_CAPS[k]} |")
    A("")
    A("**Departments** (`whatifs/org/__init__.py`; stage = the stage a playbook is built for when none is named). Stages: " + ", ".join(STAGES) + ".")
    A("")
    A("| id | department | default stage |")
    A("|---|---|---|")
    for d, (name, stage) in DEPARTMENTS.items(): A(f"| {d} | {name} | {stage} |")
    A("")

def _org(A):
    """Section 11: the organisation - departments, the six-step run, memo types and clocks - read from whatifs/org (never typed here)."""
    from whatifs.org import DEPARTMENTS, registry as REG, schemas as SC, runner as RUN, memos as MEM
    A("## 11. The organisation: departments, the department contract, memos (`whatifs/org/`)")
    A(f"- Every department run goes through `runner.run` and its {len(RUN.STEPS)} steps, always in this order: {' -> '.join(RUN.STEPS)}. Each step leaves a receipt that the")
    A("  runner builds from what code observed (the playbook it loaded, the ids the Sheet returned, the money and model calls it counted); the receipts are")
    A("  chained, stored in tab `Sessions`, and re-computed by the episode gates (`runner.verify`). A department cannot report its own progress.")
    A("- LOAD is strict: it raises before any work or money. After ACT nothing is thrown away: the other steps always run and are recorded, the error of ACT")
    A("  is re-raised, and a broken step is a BREACH. `runner.work` (existing production steps) records the breach and still returns the result - a paid")
    A("  or uploaded result is never lost - and the gates `dept_contract` (before picture money) and `takeaways_written` (before upload) then hold the video.")
    A("- Playbook: `brief` mode hands the department's Palace playbook over with the work order; `prompt` mode puts it into the cached layer of the system")
    A("  prompt at the one doorway for text calls (`models.ask`) and proves it was there. A run whose playbook never reached the work is a breach.")
    A("- Takeaway: every run writes at least one to tab `Takeaways`, built from what the run measured against the department's own earlier runs. A stock")
    A("  or empty one is refused (`schemas.check_takeaway`). Only a new finding (a deviation, a failed check, a failure) is proposed to the Palace, as")
    A("  `proposed`; it reaches no prompt until it is accepted. A takeaway cannot score itself.")
    A("- Memos (tab `Memos`): validated on write (`schemas.check_memo`), read only by their audience (`memos.inbox`), closed only with proof")
    A("  (`memos.resolve`), never rewritten while open, never reopened once closed. The id is the hash of type, sender, audience and dedupe key.")
    A(f"- Statuses: {', '.join(SC.STATUSES)} (closed: {', '.join(SC.TERMINAL)}). Two clocks per memo: acknowledge and resolve. Acknowledging stops only the first.")
    A("- The SLA watchdog (`memos.watchdog`, every tick): a memo whose clock ran out climbs department -> Council -> owner, skipping a level that has no")
    A(f"  wired run; the Council holds only the memo types it can decide. The owner hears about a stuck item once, then at most {MEM.core_default('ORG_OWNER_REMINDS_MAX')} reminders, {MEM.OWNER_MESSAGES_PER_PASS} messages a pass at most.")
    A("- EXECUTE: every open ticket of the running department goes to the Execution Engine (`execute.apply`, section 12). With the engine switched off")
    A("  (`EXEC_ON`) a ticket is escalated at once with the reason - it is never left as text.")
    A("")
    A("**Departments** (`whatifs/org/registry.py`). Wired = real call sites run it under the runner (checked against the code); pending = the build batch that wires it.")
    A("")
    A("| id | department | rhythm | runs under the runner | playbook | thinking cap (Rs / month) | levers (Settings cells) |")
    A("|---|---|---|---|---|---|---|")
    for d, (name, _stage) in DEPARTMENTS.items():
        v = REG.DEPTS[d]; runs = ", ".join(f"{t} ({f})" for f, t in REG.ENTRY.get(d, ())) or f"pending ({REG.PENDING.get(d, '?')})"
        A(f"| {d} | {name} | {v['cadence']} | {runs} | {v['inject']} | {v['cap_inr'] if v['cap_inr'] is not None else '-'} | {', '.join(v['levers']) or '-'} |")
    A("")
    A("Runs an episode needs before each gate: " + "; ".join(f"{g}: " + ", ".join(f"{d} {t}" for d, t in runs) for g, runs in REG.EPISODE_RUNS.items()) + ".")
    A("")
    A("**Memo types** (`whatifs/org/schemas.py` TYPES; clocks in hours at urgency P1)")
    A("")
    A("| type | from | to | kind | acknowledge / resolve | closed by | purpose |")
    A("|---|---|---|---|---|---|---|")
    for t, d in SC.TYPES.items():
        frm = "any" if d["from"] == SC.ANY else ("C or any department" if t == "ticket" else ", ".join(d["from"])); to = "any" if d["to"] == SC.ANY else ", ".join(d["to"])
        a, r = SC.TYPES[t]["by_urgency"]["P1"] if d.get("by_urgency") else (d["ack_h"], d["resolve_h"])
        A(f"| {t} | {frm} | {to} | {d['mode']} | {a} / {r} | {', '.join(d['resolved_by']) or '-'} | {_cell(d['purpose'])} |")
    A("")
    A("**Who owns each contract check** (a failed check becomes a problem memo to that department): "
      + "; ".join(f"{d}: " + ", ".join(sorted(k for k, v in REG.CHECK_OWNER.items() if v == d)) for d in DEPARTMENTS if d in set(REG.CHECK_OWNER.values())) + ".")
    A("")

def _exec(A):
    """Section 12: the Execution Engine - lever classes, states, the lever table - read from whatifs/org (never typed here)."""
    from whatifs.org import execute as EXE, levers as LV, memos as MEM, schemas as SC
    D = MEM.core_default
    A("## 12. The Execution Engine: from a decision to a change that runs (`whatifs/org/levers.py`, `execute.py`)")
    A("- A ticket is ONE change: lever class, target, value. The engine compiles it into a typed operation with a registered way to verify and to undo it,")
    A("  or refuses it with the reason. The ticket's free text (`acceptance_test`, `rollback`) is for people; code never executes it.")
    A(f"- States (tab `Tickets`, one row per ticket): {', '.join(EXE.WAITING)} (nothing changed yet) -> {', '.join(EXE.FLYING)} (a change is under way or waits for its")
    A(f"  proof) -> {', '.join(EXE.DONE)}. Tab `Lever_Changes` is the ledger: one appended row per event - `intent` BEFORE the change, `applied` with the")
    A("  read-back after it, then `verified` with the proof or `rolled_back` with what was restored. A row is never edited.")
    A("- A change is verified only by rows another component wrote AFTER it: a later department run, the check rows of a video made after it, the features")
    A("  of later videos, GitHub's own check runs. The engine's read-back is necessary, never enough.")
    A("- The tick pass (`execute.engine_tick`, next to the SLA watchdog) reads state, not events: it takes up every new ticket of a wired department at once,")
    A("  starts a waiting ticket when its moment is free, settles an apply that a killed job left half done, verifies or rolls back, follows a build to its")
    A("  merge, and takes back a change whose ticket a person closed. It records when it last finished (`EXEC_TICK_AT`); check `lever_verified` fails when")
    A("  tickets wait and that is more than a day old.")
    A(f"- A setting or an experiment changes BETWEEN videos (no video with status {' / '.join(EXE.MAKING)}), and a department has at most one unverified setting or")
    A("  experiment at a time - so the checks of one video can be attributed to one change.")
    A("- Rollback of a setting is compare-and-swap: the old value returns only if the cell still holds what the engine wrote. A value typed by the owner afterwards wins.")
    A(f"- Windows: a change with no evidence after {D('EXEC_VERIFY_DAYS')} days (`EXEC_VERIFY_DAYS`) is rolled back; knowledge that {D('EXEC_VERIFY_RUNS')} complete runs of its department")
    A(f"  were not served is retired again; an arm must be in the features of {D('EXEC_ARM_OUTPUTS')} later long videos. While a ticket waits for its proof its resolve clock")
    A(f"  is the end of that window (`memos.await_proof`, at most {SC.TYPES['ticket']['await_days']} days); the engine itself rolls back when it ends.")
    A("- A ticket closes as `lever_verified` or `rolled_back` only when the ledger holds that row for it (`memos.resolve`); only the engine may close it that way.")
    A("- The owner: a move in the direction that weakens a gate, costs more or changes his plan waits for ONE pre-filled message (Approve / Reject); nothing")
    A("  changes before his tap. A change that could neither be verified nor undone is escalated to him at once.")
    A("")
    A("| class | what it changes | how it is applied | verified by | undone by |")
    A("|---|---|---|---|---|")
    A("| A knowledge | a Palace item (`palace:<key>`) | accepted with the Council's authority; must fit the department's playbook at once | a later complete run of the department was served that version (and cited it, once the department runs in `prompt` mode) | retire it / restore the earlier text |")
    A("| B setting | a registered Settings cell | `levers.check` (owner department, type, range, one step), then written between videos | a video made after the change passes the lever's checks (no checks: the next complete run of the department) | compare-and-swap back to the old value |")
    A(f"| C experiment | a trial in the research rulebook (`playbook:<room role>`) | vetted by `playbook.vet`, needs a free trial slot (of {__import__('whatifs.playbook', fromlist=['x']).MAX_TRIALS}) | the features of later long videos carry the arm, or the trial was judged on its data | the trial is retired |")
    A(f"| D prompt rule | a Palace rule item ({' / '.join(EXE.RULE_KINDS)}) | as A; at most {D('EXEC_RULES_PER_DEPT')} rules made by ticket per department | as A | as A |")
    A(f"| E code | the repository (ticket to D12) | a `build_request`, the build workflow, at most {D('EXEC_BUILD_RETRIES')} re-builds | merged AND every check on the merge commit green | pull request closed; after a merge a revert build the owner merges |")
    A("")
    A(f"- Automatic merge of a code build (`levers.merge_scope`, switch `EXEC_AUTO_MERGE_ON`): decided on the REAL diff - only new files `tests/test_*.py` (plus the")
    A(f"  regenerated SYSTEM.md), nothing deleted, at least one new test, at most {LV.MERGE_MAX_LINES} added lines. Anything else gets the owner's Merge / Reject message with the reason.")
    A("")
    A("**The lever table** (`whatifs/org/levers.py`). Range and step are refused, never clamped. Owner = the direction that needs his tap.")
    A("")
    A("| lever (Settings cell) | department | type | range | largest step | needs the owner | judged by |")
    A("|---|---|---|---|---|---|---|")
    from whatifs.org import registry as REG
    for k in [k for v in REG.DEPTS.values() for k in v["levers"]]:          # the registry's order (department by department), whatever order the table was typed in
        sp = LV.LEVERS[k]
        rng = f"{sp['lo']:g} to {sp['hi']:g}" if "lo" in sp else (", ".join(sp["values"]) if sp["kind"] == "enum" else "-")
        own = sp["owner"] if isinstance(sp["owner"], str) else ("value " + " / ".join(sp["owner"]) if sp["owner"] else "")
        A(f"| {k} | {LV.owner_of(k)} | {sp['kind']} | {rng} | {sp['step']:g} | {_cell(own + ': ' + sp['why']) if own else '-'} | {', '.join(sp['checks']) or 'the next complete run'} |" if "step" in sp
          else f"| {k} | {LV.owner_of(k)} | {sp['kind']} | {rng} | - | {_cell(own + ': ' + sp['why']) if own else '-'} | {', '.join(sp['checks']) or 'the next complete run'} |")
    A("")

def _council(A):
    from whatifs import core
    from whatifs.org import council as COUNCIL, memos as MEM, schemas as SC
    D = MEM.core_default
    A("## 13. The Council (`whatifs/org/council.py`; check `council_held`)")
    A(f"- It holds only the memo types it can decide: {', '.join(SC.COUNCIL_HEARS)}; it also hears, through `council.SOURCES`: {', '.join(n for n, _f in COUNCIL.SOURCES)}.")
    A("- Options are drafted apart by two model families, compiled by the Execution Engine before anyone judges them, judged blind on a fixed checklist")
    A("  with a planted canary, in both orders; code decides; a family never carries its own draft. A decision is only ever a ticket the engine can run.")
    A("- The checklist: " + "; ".join(f"{q} ({d}) {t}" for q, d, t in COUNCIL.QUESTIONS))
    A("- What an idea becomes: " + ", ".join(f"{f} -> lever {c}" for f, c in COUNCIL.FORM_CLASS.items()) + ".")
    A("- Cells: " + ", ".join(f"`{k}` {D(k)}" for k in sorted(core.DEFAULTS) if k.startswith("COUNCIL_")) + ". `COUNCIL_ON` FALSE switches the Council off.")
    A("")

TRIGGERS = ("workflow_dispatch", "repository_dispatch", "push", "pull_request", "issues", "issue_comment", "workflow_run")

def _triggers(t):
    """PR11: a workflow's triggers are read only from its own `on:` block, at that block's first level - a permission key such as `issues: read` under `jobs:` is not a trigger."""
    m = re.search(r"^on:([^\n]*)\n((?:(?:[ \t][^\n]*|#[^\n]*|)\n)*)", t, re.M)
    if not m: return []
    head, body = m.group(1).split("#")[0], m.group(2)
    ind = (re.search(r"^([ \t]+)[^\s#]", body, re.M) or [None, ""])[1]
    return [k for k in TRIGGERS if re.search(rf"\b{k}\b", head) or (ind and re.search(rf"^{ind}{k}:", body, re.M))]

def _jobs():
    rows = []; wd = os.path.join(ROOT, ".github", "workflows")
    for f in sorted(os.listdir(wd)):
        if not f.endswith((".yml", ".yaml")): continue
        t = open(os.path.join(wd, f), encoding="utf-8").read()
        name = (re.search(r"^name:\s*(.+)$", t, re.M) or [None, f])[1].strip().strip("\"'")
        crons = re.findall(r"cron:\s*[\"']([^\"']+)[\"']", t)
        trig = _triggers(t)
        cmds = sorted(set(re.findall(r"whatifs\.cli\s+([a-z_0-9]+)", t)))
        rows.append((f, name, ", ".join(crons) or "-", ", ".join(trig) or "-", ", ".join(cmds) or "-"))
    return rows

def _cards(A):
    """v12 B10 step 12 (g): what each card asks and what silence does - one line a kind of `notify.NAMES`, built only from the register's own tables (`KINDS`, `WAITS`, `DEFAULTS`, `CARD_FALLBACK`). The buttons' labels are data of each card and are not listed (a second table of them could drift)."""
    from whatifs import notify as N
    N._ensure_handlers()
    answered = {k for k, f in N.DEFAULTS.items() if str(getattr(f, "__module__", "")).startswith("whatifs.")}      # a default a test left in the dict (its function lives in tests/) is not a feature's, so the table never moves with the run's order
    A("## 15. What each card asks and what silence does (`whatifs/notify.py`: `NAMES`, `KINDS`, `WAITS`, `DEFAULTS`, `CARD_FALLBACK`)")
    A("| Card | Kind | Class | Group | If you do not answer |")
    A("|---|---|---|---|---|")
    for k, name in N.NAMES.items():
        silence = "it waits on your list" if k in N.WAITS else ("what the card itself says will happen" if k in answered else N.CARD_FALLBACK)
        A(f"| {_cell(name)} | {k} | {N.klass(k)} | {N.group(k)} | {silence} |")

class _PaperClock(dt.datetime):
    @classmethod
    def now(cls, tz=None): return PAPER_CLOCK.astimezone(tz)

@contextlib.contextmanager
def paper_day():
    """The code asked on PAPER_CLOCK's day: core.now_utc is the one clock every module reads."""
    from whatifs import core
    old, core.dt = core.dt, types.SimpleNamespace(**dict(vars(dt), datetime=_PaperClock))
    try: yield
    finally: core.dt = old

def render():
    """The full text of docs/CURRENT/SYSTEM.md. Deterministic: the same code always gives the same text, whatever day it is made (PAPER_CLOCK stands in
    for the machine's clock behind core.now_utc, the one clock every module reads) and wherever (no environment)."""
    with paper_day(): return _render()

def _render():
    from whatifs import core, contract as CON
    from whatifs import truth as TRU
    D = core.DEFAULTS
    val = lambda k: str(D[k][0])
    script = [f for f in CON.FEATURES if f[1] == "script"]; final = [f for f in CON.FEATURES if f[1] == "final"]
    mods, jobs = _modules(), _jobs()
    L = []
    A = L.append
    A("# SYSTEM - what Reality Engine does now")
    A("")
    A("GENERATED from the code by `python tools/gen_docs.py`. Never edit by hand: change the code, run the generator, commit both.")
    A("`tests/test_docs_current.py` fails when this file differs from what the code says, or when any current doc names a retired concept.")
    A("")
    A("## 1. Facts (read from the code)")
    A(f"- Channel: its name is the cell `CHANNEL_NAME` (brand Reality Engine). Concept: `docs/CURRENT/CONCEPT.md`. Owner requirements: `docs/CURRENT/OWNER_REQUIREMENTS_LEDGER.md`.")
    from whatifs import comicfilm as CF
    road = ", ".join(f"`{k}` {val(k)}" for k in ("PAINTED_ON", "PAINT_FLOW_ON", "PAINT_ALIVE_ON", "COMIC_ON", "FREE_MOTION_ON", "SCENE_ON"))
    A(f"- TODAY'S FILM (`whatifs/comicfilm.py`): a long painted, moving what-if film with one narrator, {CF.SECONDS[0] / 60:g} to {CF.SECONDS[1] / 60:g} minutes by its voices; at most {val('COMIC_FILMS_MONTH')} begun a month, "
      f"{val('COMIC_WEEK_FIRST')} in 7 days ({val('COMIC_WEEK_THEN')} while the last three passed every look at once). Its Shorts are upright scenes of public long films (`whatifs/scenecut.py`): at most {val('SCENE_SHORTS')} a film, "
      f"{val('SCENE_SHORTS_MONTH')} a month. Its switches, as shipped (the live Sheet wins): {road}.")
    A(f"- The older roads (the court-room and clip long videos, the 3D story Shorts) rest while `STORY_ON` is {val('STORY_ON')}; what the lines below say of episodes, clips and the Writers' room is theirs.")
    A(f"- Money: The ceiling stands in the Sheet, cell `BUDGET_CEILING_INR` (AI and services in a month). Rs 20,000 a month for everything (his items 814 and 830, 18 Dec 2026), Rs 13,500 of it the pipeline's from January 2027 and the rest his (item 1414); every screen says it part by part "
      f"from `whatifs/allin.py` `month_parts`. Until his tap Set Rs 20,000/month the cap cells for AI and services (`BUDGET_CEILING_INR`) stand lower (a new Sheet is seeded with Rs {int(float(val('BUDGET_CEILING_INR'))):,}); extras pause at {val('BUDGET_GUARD_PCT')}% of the cap; "
      f"breakout fund carries over at most Rs {int(float(val('BREAKOUT_FUND_CAP_INR'))):,}. One month can be overridden in `MONTH_CAP_OVERRIDES`; from 2027-01 an entry you type there may name a month higher than the pipeline's part, up to Rs 15,000 less that month's GitHub most, for that month alone.")
    short = [f for f in CON.FEATURES if f[1] == "short"]; rel = [f for f in CON.FEATURES if f[1] == "release"]
    A(f"- Quality: {len(CON.FEATURES)} HARD contract checks ({len(script)} at the script stage and {len(final)} on the final video of an episode, {len(short)} at the short gate of a "
      f"standalone Short and {len(rel)} at its release gate, after the uploads). A FAIL holds the episode and asks the owner (Rewrite / Approve anyway); a held Short is simply not made; "
      f"a release row a platform did not keep is a problem memo to Publishing (the Short is public by then). No upload below Breakout Score {val('BREAKOUT_HARD_BAR')}.")
    A(f"- Today's films (`STORY_ON` TRUE as shipped): long drawn what-if story films (`whatifs/comicfilm.py`, cell `COMIC_ON`), at most {val('COMIC_FILMS_MONTH')} a month, {val('COMIC_WEEK_FIRST')} a week and {val('COMIC_WEEK_THEN')} after three in a row pass; upright scene Shorts of them "
      f"(`whatifs/scenecut.py`, cell `SCENE_ON`), up to {val('SCENE_SHORTS')} a film and {val('SHORTS_BESIDE_LONG')} a month. The lines below about the writers' room, the animated scenes and the long videos' cadence are the older road, which rests.")
    A(f"- Writers' room: mode `{val('ROOM_MODE')}` ({val('ROOM_V2_DRAFTS')} drafts, blind cross-family jury, one checklist revision, joke tournament). Room v1 is an optional fallback.")
    A(f"- Animated scenes: {val('ANIM_SHOTS')} per long video on `{val('FAL_HERO_MODEL')}`; stills on `{val('FAL_STILL_MODEL')}`; look `{val('ART_STYLE')}`; voice: the pick `{val('VOICE_ENGINE_PICK')}` (eleven = ElevenLabs `{val('ELEVEN_MODEL')}` on fal while fal's key is set "
      f"and the month's ElevenLabs money is under USD {val('ELEVEN_MONTH_USD')}; Google's voice, engine `{val('TTS_ENGINE')}`, is the long videos' whole stand-by; a Short waits for its own voice, `{val('SHORT_VOICE_D')}`).")
    A(f"- Older road's cadence: at most {val('STANDARD_MAX_LONG_PER_MONTH')} long videos a month, on {val('PUBLISH_DAYS')} (US Eastern); "
      f"{val('SHORTS_PER_WEEK')} standalone Shorts a week, {val('SHORTS_PER_MONTH')} a month at most - every topic starts as a Short and the promote rule picks the long video's topic "
      f"(`whatifs/ladder.py`); spin-offs: the Case Files countdown and the monthly Deep Trial.")
    A("")
    A("## 2. How it runs")
    A("- Code: the Python package `whatifs/` runs on GitHub Actions (`python -m whatifs.cli <command>`). State lives in one Google Sheet (tabs and columns are")
    A("  append-only), media in Google Drive. A Cloudflare Worker (`mission_control/worker.js`) relays WhatsApp, serves the phone dashboard and is the watchdog clock.")
    A("- Providers: fal (clips and stills), Gemini (text, images, designed voices), Claude (showrunner, writer, jury member, chores), ffmpeg + OpenCV (render).")
    A("  Model names are never typed in code: they are discovered live (`whatifs/models.py`) or held in Settings cells.")
    A("- One long painted film: tick (`whatifs/manage.py`, which asks `whatifs/setfilm.py`) -> job `special.yml` -> idea (`whatifs/comicidea.py`) -> script (`whatifs/comicwrite.py`) -> voices -> paintings (`whatifs/paintfilm.py`) -> scenes, sound -> check and covers")
    A("  -> the film judge's door (`whatifs/publicdoor.py`) -> upload at its hour. Every step is kept in Drive before the next is paid.")
    A("- One long episode (older road): tick (`whatifs/manage.py`) -> writers' room (`whatifs/room2.py`, early through `whatifs/preprod.py`) -> script-stage contract ->")
    A("  voice -> shot plan -> paid pictures and clips -> render (`whatifs/render.py`) -> final-stage contract -> held for the owner or scheduled ->")
    A("  release step (the channel comment, status LIVE) -> 48-hour breakout monitor (`whatifs/breakout.py`) -> learning (`whatifs/brain.py`). Every paid step is checkpointed.")
    A("- Money: every paid call is logged (`core.cost`), estimated before it runs and stopped by the governor (`whatifs/governor.py`).")
    A("- Organisation: each step of the long-video pipeline that belongs to a department runs under the department contract (`whatifs/org/runner.py`, section 11).")
    A("- Fake mode: `WI_FAKE=1` replaces every provider (`whatifs/fakes.py`); the rehearsal (`tools/rehearsal.py`) runs the whole pipeline at zero cost.")
    A("")
    A("## 3. The v12 Organisation build (status)")
    for what, st in ORG_STATUS: A(f"- {what}: **{st}**")
    A("")
    A("## 4. Truth rules (enforced by `whatifs/truth.py`)")
    A("- Follow only `docs/CURRENT/` and `CLAUDE.md`. `docs/ARCHIVE/` is history: never follow it.")
    A("- Version labels and rule numbers inside code comments are history labels, not instructions.")
    A(f"- Retired concepts ({len(TRU.RETIRED)} rules). Naming one in a current doc, a module docstring or a prompt fails Plan Guard, the tests and check `docs_current`:")
    for r in TRU.RETIRED: A(f"  - `{r['id']}`: {r['truth']}.")
    A(f"- Every Settings cell must be read by code. {len(TRU.UNREAD_SETTINGS)} cells are read by NO code (their notes start with '{TRU.NOT_ACTIVE}'); changing one changes nothing. "
      f"The list may only shrink (limit {TRU.UNREAD_SETTINGS_MAX}); a new unread cell fails Plan Guard, the tests and check `docs_current`:")
    for k, what in TRU.UNREAD_SETTINGS.items(): A(f"  - `{k}`: {what}.")
    A(f"- Every Sheet tab must be used by code and every function of `whatifs/` must be called by production code. {len(TRU.UNUSED_TABS)} tabs and "
      f"{len(TRU.UNWIRED_FUNCTIONS)} functions are not (built but never wired); both lists may only shrink and a new one fails the same three guards:")
    for k, what in list(TRU.UNUSED_TABS.items()) + list(TRU.UNWIRED_FUNCTIONS.items()): A(f"  - `{k}`: {what}.")
    A(f"- A short video reaches a platform only through Publishing's own run (`whatifs/release.py`: one master file, three native uploads, a receipt for every row). "
      + (f"{len(TRU.OLD_DOORS)} older doors still exist, each off by default; the list may only shrink and a new door fails the same three guards:" if TRU.OLD_DOORS else "No older door is left."))
    for k, what in TRU.OLD_DOORS.items(): A(f"  - `{k}`: {what}.")
    A("")
    A("## 5. Contract checks (`whatifs/contract.py` FEATURES)")
    A("| check | stage | what it guarantees |")
    A("|---|---|---|")
    for fid, stg, _probe, what in CON.FEATURES: A(f"| {fid} | {stg} | {_cell(what)} |")
    A("")
    A("## 6. Settings that matter (defaults from `core.DEFAULTS`; the live Sheet wins)")
    for group, keys in KEY_SETTINGS:
        A(f"**{group}**")
        A("")
        A("| setting | default | meaning |")
        A("|---|---|---|")
        for k in keys: A(f"| {k} | {_cell(D[k][0]) or '(blank)'} | {clean(D[k][1])} |")
        A("")
    A("## 7. Jobs (`.github/workflows/`)")
    A("| file | name | schedule (cron, UTC) | other triggers | cli commands |")
    A("|---|---|---|---|---|")
    for r in jobs: A("| " + " | ".join(_cell(x) for x in r) + " |")
    A("")
    A("## 8. Sheet tabs (`core.TABS`; append-only)")
    A("| tab | columns | first columns | note |")
    A("|---|---|---|---|")
    for name, cols in core.TABS.items(): A(f"| {name} | {len(cols)} | {_cell(', '.join(map(str, cols[:6])))}{' ...' if len(cols) > 6 else ''} | {TAB_NOTES.get(name, '')} |")
    A("")
    A("## 9. Modules")
    A("| module | purpose |")
    A("|---|---|")
    for rel, purpose in mods: A(f"| {rel} | {_cell(purpose)} |")
    A("")
    _palace(A)
    _org(A)
    _exec(A)
    _council(A)
    old14, read14, ship14 = core._settings_cache, core.settings, {k: v[0] for k, v in D.items()}; core.settings = lambda refresh=False: ship14   # v12 B10: the table is computed from the SHIPPED cells, whatever the Sheet holds and whoever reads it again meanwhile (24 Dec 2026: the first price of a writer writes its base model down, and that emptied the cells)
    try:
        from whatifs import costguard as CG, governor as G
        A(""); A("## 14. What a video and a month cost (computed by `whatifs/costguard.py` from the shipped price cells; the live Sheet wins)")
        A(f"Every figure here is worked out for one day, {PAPER_CLOCK:%Y-%m-%d}, whatever day this paper is made. Google's narration has a dated price, in USD a million tokens (sound out, text in): "
          f"{val('PRICE_GEM_TTS_OUT')} and {val('PRICE_GEM_TTS_IN')} until 2026-12-31, {val('PRICE_GEM_TTS_OUT_2027')} and {val('PRICE_GEM_TTS_IN_2027')} from 2027-01-01; before that day the narration lines below are half.")
        for kind, fmt in (("long", None), ("ladder", None), ("short", "S1"), ("short", "S2"), ("short", "S3")):
            T14 = CG.lines(kind, fmt=fmt)
            A(f"### {kind}{' ' + fmt if fmt else ''}"); A("| line | count | price (Rs) | Rs |"); A("|---|---|---|---|")
            for l in T14: A(f"| {_cell(l['what'])} | {(str(l['n']) + ' ' + str(l['unit'])).strip()} | {l['unit_inr']} | {l['inr']} |")
            A(f"| one video | | | {CG.total(T14)} |")
        long14 = max(CG.total(CG.lines("long")), CG.total(CG.lines("ladder")))
        n_long, n_short = int(val("VIDEOS_PER_MONTH_EST")), round(int(val("SHORTS_PER_WEEK")) * 52 / 12); one_short = round(G.short_inr(), 2)
        obs14, org14 = CG.total(CG.lines("observatory")), CG.total(CG.lines("org"))   # v12 B10 (ruling 3b NR4): the month is what the money really spends - the Observatory and the organisation's own questions are in it
        month14 = round(n_long * long14 + n_short * G.short_inr() + float(val("WA_MONTHLY_CAP_INR")) + float(val("COMMENT_AGENT_EST_INR")) + obs14 + org14, 2)
        A("### the month at the shipped settings"); A("| line | count | price (Rs) | Rs |"); A("|---|---|---|---|")
        A(f"| long videos | {n_long} | {long14} | {round(n_long * long14, 2)} |")
        A(f"| Shorts (the formats' shares as the month's plan counts them) | {n_short} | {one_short} | {round(n_short * G.short_inr(), 2)} |")
        A(f"| WhatsApp (the most a month can cost; {val('WA_SERVICE_FREE_PER_MONTH')} service messages are free) | | | {val('WA_MONTHLY_CAP_INR')} |")
        A(f"| the comment agent | | | {val('COMMENT_AGENT_EST_INR')} |")
        A(f"| the Observatory (THE OBSERVATORY'S MONTH IS A LINE OF THE ONE TABLE) | | | {obs14} |")
        A(f"| the organisation's own questions (the lines of the organisation's own questions - never part of a video's estimate) | | | {org14} |")
        A(f"| one month | | | {month14} |"); A(f"| the ceiling (`BUDGET_CEILING_INR`) | | | {val('BUDGET_CEILING_INR')} |")
    finally: core._settings_cache, core.settings = old14, read14
    A(""); _cards(A)
    return "\n".join(L)

MATRIX = os.path.join(os.path.dirname(OUT), "ENFORCEMENT_MATRIX.md")
# v12 B10 step 9: the rules that must have a row in the matrix besides every check of the contract (01 section 7; redesign 11.9). One literal each: a name that is not a check of the contract is a red test, never a row.
SECTION_7 = ("palace_injected", "palace_cited", "canon_in_brief", "takeaways_written", "owner_memos_honoured", "research_cadence", "council_held", "decisions_executed",
             "problem_loop_closed", "lever_verified", "palace_health", "docs_current")
REDESIGN_11_9 = ("short_open", "short_plain", "short_shape", "short_kept", "moving_share", "real_motion", "no_frozen_frames", "living_characters", "stock_share", "release_sheet", "makers_line")

def matrix_gaps(path=None):
    """The checks no matrix row names: every id of the contract's FEATURES (sorted), then every name of SECTION_7 and REDESIGN_11_9 not named. A check is named only by `contract:<id>` inside backticks
    on a row (a line that starts with '| ' and holds a backtick - the meta-test's own filter), never by a bare word in a row's prose. A matrix it cannot read RAISES."""
    from whatifs import contract as CON
    with open(path or MATRIX, encoding="utf-8") as f: text = f.read()
    rows = [l for l in text.splitlines() if l.startswith("| ") and "`" in l]
    named = {ref.split(":", 1)[1] for l in rows for ref in re.findall(r"`([^`]+)`", l) if ref.startswith("contract:")}
    gaps = sorted({f for f, *_ in CON.FEATURES} - named)
    return gaps + [n for n in SECTION_7 + REDESIGN_11_9 if n not in named and n not in gaps]

def drift():
    """'' when the committed SYSTEM.md equals the code; otherwise a one-line reason."""
    if not os.path.exists(OUT): return "docs/CURRENT/SYSTEM.md is missing: run python tools/gen_docs.py"
    have = open(OUT, encoding="utf-8").read().replace("\r\n", "\n"); want = render()
    if have == want:
        gaps = matrix_gaps()
        return "" if not gaps else "docs/CURRENT/ENFORCEMENT_MATRIX.md has no row for: " + ", ".join(gaps[:8]) + (f" (and {len(gaps) - 8} more)" if len(gaps) > 8 else "")
    a, b = have.splitlines(), want.splitlines()
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    return f"docs/CURRENT/SYSTEM.md differs from the code at line {i + 1} (run python tools/gen_docs.py): code says '{(b[i] if i < len(b) else '<end>')[:110]}'"

MONTH_OUT = os.path.join(ROOT, "docs", "MONTH_MONEY.md")

MONTH_START_CELLS = {"COMIC_ON": "TRUE", "SCENE_ON": "TRUE", "STORY_3D_ON": "FALSE", "PAINT_SHEET_KIND": "pic_google_wide2k", "COMIC_FILM_MAX_INR": "1500", "MONTH_CAP_OVERRIDES": "2027-01=14750",
                     "FREE_MOTION_PAID_ON": "TRUE", "FREE_MOTION_USD_MONTH": "30", "FREE_MOTION_LIMIT_USD": "42.5", "USD_INR": "118.9", "PICTURE_HALF_PRICE_ON": "FALSE",
                     "BUDGET_ALL_IN_INR": "13500", "GITHUB_MONTH_MOST_INR": "250", "BUDGET_FLOOR_INR": "13250", "BUDGET_CEILING_INR": "13250"}      # January as the desk set it; full price: what half-price orders save is not counted      # the cells of the Resume day, so the page tells the month that will really run

def render_month_money():
    """The January table (docs/MONTH_MONEY.md), made by whatifs/costguard.month_money_text from the shipped cells with the start day's laid over them, on the paper's day, whatever day it is made."""
    with paper_day():
        from whatifs import core
        old, read14 = core._settings_cache, core.settings; ship14 = {k: v[0] for k, v in core.DEFAULTS.items()}; ship14.update(MONTH_START_CELLS); core.settings = lambda refresh=False: ship14
        try:
            from whatifs import costguard as CG, models as M, realprice
            real, names = realprice.usual, M._models; M._models = None      # the list of models lies in the books: one read from other books has no price in these, and every ask would be counted at the dearest
            realprice.usual = lambda s, g: float(g or 0)
            CG._WSYS.clear()      # the law's text is kept by module and not by cell (29 Dec 2026, law 16's cell): the page is made with the paper's cells, never with an earlier caller's
            import tempfile
            kept = core._store; core._store = core.LocalStore(os.path.join(tempfile.mkdtemp(), "page.json")); core._store.ensure_tabs(); core._base["v"] = None      # the month's books are empty on its first day
            try:
                return CG.month_money_text()
            finally: realprice.usual = real; M._models = names; CG._WSYS.clear(); core._store = kept; core._base["v"] = None
        finally: core._settings_cache, core.settings = old, read14

def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f: f.write(render())
    print("wrote docs/CURRENT/SYSTEM.md")
    with open(MONTH_OUT, "w", encoding="utf-8", newline="\n") as f: f.write(render_month_money())
    print("wrote docs/MONTH_MONEY.md")
    return 0

if __name__ == "__main__":
    sys.exit(main())

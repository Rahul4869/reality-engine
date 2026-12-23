# REPORT: the film agent's loop (builder A, 23 Dec 2026)
Files: whatifs/filmagent.py, whatifs/data/film_handbook.md, tests/test_filmagent_{api,loop,wall}.py. Off as shipped. No paid call, no machine, no key.

## The worst first
1. NO REAL CLAUDE HAS SEEN IT. Whether Opus 5.6 makes a good film with this handbook is unproven; so is whether the account has the 30-day data retention the model needs. The first call asks: code `no_retention`, before any machine.
2. THE WALL OF THE SHELL HAS NEVER STOOD. It is bubblewrap; this PC has no Linux. 4 tests of it are skipped here. If it does not stand, the agent works WITHOUT a shell and the log says why (`no_bwrap`, `wall_down`, `open_net`...).
3. THE MONEY HANGS ON HOW MUCH IT THINKS. See the table: at 7,500 tokens written a turn a film nearly fills USD 9. Effort ships `high` (my choice; cell FILM_AGENT_EFFORT).
4. docs/CURRENT/SYSTEM.md lacks the new module's line: 2 tests of test_docs_current.py (system_md) are RED on this branch until K runs `python tools/gen_docs.py` (not my file).

## How the past is kept small (the coordinator's correction)
No earlier turn is ever edited. A PAGE is one conversation that only grows, at most 6 turns; the next page is a new conversation of ONE message the runner writes: script, state table, every order with the agent's line a take, the last 6 turns in words, the man's crop, the last 2 pictures. A page also ends when the cache is cold (a long machine ask), after a saved cut, and at 70%, where the new page's list has no pictures and clips. So inside a page more than 2 pictures can stand (at most 1 to 2 a turn). The stand-in Claude answers 400 to a changed earlier turn, system text or tool list; a test shows it catches the first design.
The look at each joined draft is a call of its own that gets only the shot list and the sheet, not who made it (at most 5 a film).

## Proven (53 tests green here, 4 skipped)
- No call past any of the 4 stops; spent + the largest call so far must fit, and an answer's length is cut to the money left.
- Each stop: the runner joins the last saved cut; none saved = no film, `no_saved_list`. A join that fails falls back to an older saved cut or the kept draft, and says so.
- 70%, refusals (milder words once, then without the shot, the third ends it), `schema_enforcement_failed`, cut answers, idle turns, 400, 401, 402, 404, 529, a dead line, a tool that says no, breaks or never returns.
- The public log and the ledger hold no word of the script, orders or paths; a tool's own prints go to a private file.
- 60 turns end in a joined file. The handbook: about 5,100 tokens; the reference film's form is its part 2.
- SEEN RED: 37 guards broken one at a time in a scratch copy, each made its test fail (2 tests were too weak at first and were sharpened); the handbook's size too.
- test_v12_b0b.py and test_job_imports.py green. test_docs_current.py: 38 of 40; all 40 in a scratch copy with SYSTEM.md regenerated.
Only by stand-ins: tokens, cache, prices (official pages, 23 Dec), the tools' answers.

## A film of 50 calls by the counting stand-in (51 calls, sheets at 1,568 px)
| tokens written a turn | carried a call | USD |
|---|---|---|
| 3,000 | 22,900 (most 37,000) | 4.26 |
| 5,500 | 25,600 | 6.70 |
| 7,500 | 28,500 | 8.69 |
The ruling aimed at 70,000 carried. Written tokens are the bill, not carried ones: pages of 14 turns cost 3% less.

## What K must do
```
r = filmagent.run(job, filmtools.TOOLS)
```
- job: .wd, .script, .topic (.left_usd is set by the loop before every ask). Cells: core.FORCED or the job's environment, as job 1 has no Sheet: FILM_AGENT_ON=TRUE, FILM_AGENT_API_USD, FELT_FILM_USD=4.0 (core ships 3.6, and the cell wins over my 4.0), FILM_AGENT_MODEL, FILM_AGENT_EFFORT, FILM_AGENT_MINUTES, FILM_AGENT_CALLS.
- r: ok, film, saved, usd_api, usd_machine, calls, minutes, tokens_a_call, stop, join, model, ledger. NEVER print r["saved"] or upload <wd>/agent_private: they hold the words. <wd>/agent_ledger.json is safe for job 2. ok = a file was joined, NOT that it is good.
- Job timeout 150 minutes: the last join may come after minute 120.
- Before the run AND in Checks (a skip is red there):
```
sudo apt-get update && sudo apt-get install -y bubblewrap
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0 || true
```
- join returns the .mp4 and its sheet picture; sheet its picture. Only these two are shown to the agent. File names may be absolute or from the work folder.
- If pictures or edit take a reference, say so in the schema: the handbook then asks for the man's grey turnaround sheet first.

## What could go wrong in the first real run
- A machine tool given up after 40 minutes may still run and cost: its own time limit must be shorter. It is counted at USD 0.30 or its dearest ask, and no machine is asked again.
- After a tool that never returned, the log stays shut to every later print of the job (`log_kept_shut`).
- The service's own fallback model is not used: a refusal is handled here, so the hand stays Opus 5.6.
- Machine money: an ask as large as the dearest so far must fit; asked for in three turns in vain, it ends the film (`machine_usd`).

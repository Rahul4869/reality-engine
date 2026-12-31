# START HERE WHEN SOMETHING IS WRONG

For a programmer. The map is `docs/CURRENT/SYSTEM.md`; the owner's page is `docs/CURRENT/OWNER_HELP.md`. The program runs on GitHub
Actions from the branch main; its memory is one Google Sheet. Go in order.

1. See whether it is meant to be still. Sheet tab `Settings`: `PAUSED`, `PAUSED_UNTIL`, `CHANNEL_SHUT_AT` (YouTube shut the channel),
   `UPLOAD_LOCK` (YouTube keeps uploads private). A pause holds every film that is not public yet
   (a long one then reads PAUSED on tab `Specials`). A month whose money or film count is used up makes nothing, and posting can rest.
2. Read what it says itself. Tab `Owner_Actions`, open rows: the silent-stop card begins "Nothing has gone public since" and comes no
   sooner than the days in `SILENCE_DAYS`. Cell `SILENCE_STOP` holds time|code|why. Tab `Run_Log`: the newest rows with level ERROR or WARN.
3. See that the clock runs. GitHub, Actions, workflow **Pipeline**: a run about every 30 minutes. None? Look for a schedule GitHub
   switched off (it does after 60 days with no commit; workflow **Keep Alive** prevents it), GitHub billing, and a GitHub issue saying the
   Google sign-in has ended.
4. Read a red run. Read its first red line. Its error file is the artifact named error- and the run's number (kept 3 days). Workflow
   **Repair Bot** may already have opened a pull request: read that first.
5. Ask the program. Workflow **Floor kit**, **Run workflow**, **task** = **firstrun**: it ends FIRST RUN: GREEN or names the first red
   row of the Sheet. It does not see a stopped clock; step 3 does.
6. Check keys and money. Tab `Expiry_Calendar`; dashboard tab **Money**. A dead Google sign-in: workflow **Google Sign-in (one time)**.
   Keys are GitHub Actions secrets. The dashboard's are in Cloudflare: see `mission_control/MISSION_CONTROL_BUILD_AND_DEPLOY.md`. Nobody can read a saved key back; make a new one.
7. Set up to repair. Clone with --depth 1 (the full history is about 30 GB). A new branch. Python 3.11, node 22, ffmpeg; the pip line of `.github/workflows/checks.yml` (`requirements.txt` alone
   cannot run the tests); its two fonts into fonts/ (same file, step "Tools"); npm ci in whatifs/stage. A lost Sheet page needs no code:
   `python -m whatifs.cli restore` on your own machine with the Google secrets set (see `docs/CURRENT/MANUAL.md`; workflow **Restore code**
   is something else).
8. Test, with no key. Run the tests of what you changed first. All of them in one process take hours: run the twelve parts
   (RE_SHARD=1/12 to 12/12) or let workflow **Checks** run them on the pull request.
   ```
   export WI_FAKE=1
   python tools/gen_docs.py
   python tools/plan_guard.py
   node --test mission_control/test_worker.mjs
   python -m pytest tests/test_docs_current.py -q
   WI_SMALL=1 WI_WORK=../rehearsal python -m whatifs.cli rehearsal
   ```
   Do not commit what this leaves behind: out/, fonts/ and a changed mission_control/_interop_payload.json.
9. Bring it live. Pull request into main; wait until workflow **Checks** is green; merge (the mail's link opens an issue MERGE #number that
   workflow **Merge change** acts on, or use GitHub's merge button). The next run uses the new code. A changed `mission_control/worker.js`
   is deployed by nothing: paste it into the Cloudflare Worker by hand.
10. See that it worked. Workflow **Pipeline** is green, `Run_Log` has new rows, and the card closes by itself when a film goes out.

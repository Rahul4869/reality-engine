DUET JOB 43 - INDEPENDENT REVIEW OF PR #28 (stage 1). Read DUET/QUEUE_RULES.md first. READ ONLY: change no code.
MODEL: Opus. STOP: USD 35. START: only when PR #28 has a comment "ABOUT TO MERGE #28 <sha>" or its branch
desk/stage1-finish-19dec has a commit whose first line is "ABOUT TO MERGE #28" (Duet job 39's end). Else stop at once.
BRANCH for your report only: duet/review-28 from origin/main; FILE: DUET/REVIEW_28.md. Never push to desk/stage1-finish-19dec.
CHECK, each with file:line or the check's name, marked CHECKED / NOT CHECKED:
 1. Every check on the PR head is green (public API: api.github.com/repos/Rahul4869/reality-engine/commits/<sha>/check-runs).
 2. The merge's conflict choices: whatifs/filmjudge.py on the branch equals origin/main's (git diff origin/main -- whatifs/filmjudge.py
    is empty); version()'s constants unchanged; DUET/M4_CALLER_PATCH_19DEC.diff applied as its header says.
 3. Money stops: no cap raised vs main (proving run Rs 600, DESIGN_MOST_INR, the month caps and allin.py cells); the per-Short
    film_judge cost line in costguard.py now counts the design looks; the January fit test still passes.
 4. Privacy: no key, e-mail address, phone number, Google Sheet id (a 44-character id) or Windows user path added by the PR.
 5. Anything that could publish a Short without the judge's pass, or spend without the money door.
End: REVIEW_28.md with a one-line verdict at the top (READY / NOT READY + the blocking items), push, no pull request; ALSO post the verdict line as a comment on the PR you reviewed.

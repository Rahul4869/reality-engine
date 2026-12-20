DUET JOB 44 - INDEPENDENT REVIEW OF THE STAGE 1B PULL REQUEST. Read DUET/QUEUE_RULES.md first. READ ONLY: change no code.
MODEL: Opus. STOP: USD 35. START: only when an OPEN pull request from desk/stage1b-19dec to main exists and its checks have
finished. Else stop at once.
BRANCH for your report only: duet/review-1b from origin/main; FILE: DUET/REVIEW_1B.md. Never push to desk/stage1b-19dec.
CHECK the same five points as DUET/REVIEW_JOB_43_PR28.md (checks green; whatifs/filmjudge.py equal to main's; no money cap raised;
privacy; nothing publishes without the judge's pass or spends without the money door), plus: every item DUET/REPORT_JOB_37.md
claims done has its test, red before and green after (run them with WI_FAKE=1).
End: REVIEW_1B.md with a one-line verdict at the top (READY / NOT READY + the blocking items), push, no pull request; ALSO post the verdict line as a comment on the PR you reviewed.

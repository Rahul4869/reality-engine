# Report, job 97: alarms that really ring

Branch duet/job97-ring-finish. It starts from duet/job95-bar, which starts from duet/job91-alone-mends (night rule of 1 Jan 01:35 IST), so it carries jobs 89, 91 and 95.
No pull request (same rule). Money: none spent, no paid call added, no limit raised.

## What changed
1. A third way that rings. whatifs/notify.py:778: a card of kind recharge, expiry, meta_key_renewal, credit_expiry or pipeline_stop (job 91's PAUSE_TELLS) also calls
   by_github(kind). :1612 GH_SAYS gets one fixed title and text for each: the code's own words, no figure of money, no name, nothing of the card's own text, because the
   repository is public. by_github (:1637) already keeps ONE issue a matter, assigned to the repository's owner, and says nothing within GH_AGAIN_H (24 h) of its
   last word: so at most once a day a kind. For these kinds a closed issue is opened again ("It is back.") instead of a second one.
   third_road (:1678, every tick) CLOSES the issue of such a kind once no card of that kind stands open (OPEN or QUEUED), with a "Settled" title.
   Those kinds no longer also open the "alarm that could not reach you" issue (:1684): one fault, one issue.
   - Closing mails him once (GitHub's state_change); the older matters (sign-in, Sheet, no road) are still only marked settled, as before. The job says closed, so these close.
   - tests/test_b_years_24dec.py: two old tests used pipeline_stop as their sample alarm for the "no road" issue; they now use risk_lock, so they still test what they tested.
2. The Meta key without an end date. whatifs/meta_keys.py:14 STEPS[PAGE] teaches the way that lasts: Business Settings, System users, Assign assets (the Page and its
   Instagram account), Generate token with expiry Never, the same six permissions, then the Page's own key from /me/accounts. The 60-day "Extend Access Token" road is gone.
   A key the probe reads without an end (drift.probe_tokens -> caretaker.mark_noend) already wrote "no end date (read <day>)" on its calendar row and sent no renewal
   card (meta_keys.remind returns nothing without an end). That was true before; a test now holds it.
3. Films put up by hand are finished too: NOT BUILT. It is the command of job 91's item 5, which job 91's CHANGED note took out ("handfilm.py does it"); that command is not
   on this branch, so there is nothing to call wholefilm.finish after. It belongs beside handfilm.py.

## Red and green
- tests/test_job97_ring.py: the money card's issue (opened without its words, once a day, its own kind apart, closed when settled, the SAME issue opened again), the
  stopped pipeline's single issue, an ordinary card rings nothing: red on the code before (2 of 3; the third is a guard), green after. The Page key's words: red before,
  green after. The key without an end: green before and after (it already held).
- tests/test_b_years_24dec.py: 44 green with the change.
- Neighbours and WHOLE SUITE: see the end.

## What it costs a film
Nothing. At most one GitHub call a day a kind, with the job's own key (GH_ACTIONS_TOKEN), only while such a card is sent.

## Settings cells
None new. GitHub needs GH_ACTIONS_TOKEN and GH_REPO in the tick, as it has (pipeline.yml).

## What is NOT proven without a real film
- That GitHub mails the owner at an issue assigned to him by the workflow's robot (GitHub's documented behaviour; no live issue was opened tonight).
- That Meta's Business Settings still show the buttons by these names today (the steps follow Meta's system-user road; the page was not opened tonight).

## Neighbours and whole suite
Whole suite: started on this machine (WI_FAKE=1) and stopped at 5% after 38 minutes, every test that ran green. At this pace it needs about 12 hours,
past the night's last hour, so the rest is NOT proven here.
Three tests fail on this machine and fail the same on main (the drawn letters, this machine's fonts): test_clickrules_26dec (2), test_proof_27dec (1).
Free rehearsal: GREEN on job 92's branch (0d3d8ad, which holds jobs 89 to 92). Plan Guard: GREEN. gen_docs: no change left.

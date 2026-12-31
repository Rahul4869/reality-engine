# reality-engine

**Something wrong?** [START HERE WHEN SOMETHING IS WRONG](docs/CURRENT/START_HERE.md). The owner, without code: [OWNER HELP](docs/CURRENT/OWNER_HELP.md).

## For a buyer: running it (the full manual: `docs/CURRENT/MANUAL.md`)
- `python -m whatifs.cli salvo` arms the launch salvo ONCE: it writes ARMED into the Settings cell `SALVO_FLAGSHIP`; the first long video planned after that is the flagship, and its Part 2 is made a week ahead. Run it again only to arm a new flagship. It belongs to the old weekly long video, which rests while `STORY_ON` is TRUE (as shipped): today no flagship is made.
- The Claude credit lines: a prepaid Claude credit is entered as dated lines in the Settings cell `CLAUDE_CREDIT_LINES` (see `docs/CURRENT/SYSTEM.md`, module `whatifs.org.finance`); while a line is open the credit-only lanes spend it and never the monthly budget; when every line has lapsed those lanes close by themselves.
- The zero cell: `CREDIT_TRUE_ZERO_OK` stays FALSE. Set it TRUE only after you have confirmed that the purchased Claude balance is 0 AND auto-reload is OFF: then the burn-down's sweep (the bench refill, then pre-production, in a credit line's last `CREDIT_SWEEP_H` hours) ignores the floor `CREDIT_FLOOR_INR` and spends the line down. The burn-down as a whole is the switch `CREDIT_BURN_ON`; a deadline and a default on every ask to you is `ASK_RULE_ON` (both TRUE as shipped; FALSE = the earlier behaviour).

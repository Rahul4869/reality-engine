# DAILY ROUTINE - one minute a day

The system works alone. It asks you only what it cannot decide, in one message in the morning and, when something cannot wait, one card. This paper is what you do with them.

Each line is one act: `n. WHO | DO: one act | CHECK: the exact thing to see | IF RED: one act`.

1. YOUR HAND | DO: read the morning message (it goes to WhatsApp if you set that up, else to the address in `OPERATOR_EMAIL`) | CHECK: it holds one line that starts "Needs you:" with a number | IF RED: no message by the afternoon means the clock stopped; on GitHub open Actions, choose the workflow of .github/workflows/floorkit.yml (use the name on its line 1), Run workflow with task `firstrun`, and read its first red line; that workflow does not see a stopped clock, so then follow `docs/CURRENT/START_HERE.md`
2. YOUR HAND | DO: when the number is above zero, open the list "Needs you" on the dashboard or in the message and answer each card with the tap named on the card | CHECK: the number in tomorrow's "Needs you:" line is lower | IF RED: a card that stays open is answered by its own rule when its time ends; the table below says which rule
3. YOUR HAND | DO: when a line of the message starts with "ALARM open:", read it and do what it says first | CHECK: the line is gone from the next morning's message | IF RED: ask the session to open the card's row and name its cause

What each card asks and what silence does is one generated table, one line for every kind of card: section 15 of `docs/CURRENT/SYSTEM.md`, "What each card asks and what silence does". It is generated from the code and never typed, so it is never out of date; this paper points at it and does not copy it. The words on the buttons are on the card you hold.

Once a week the same message also carries the week's numbers. Nothing else is asked of you daily. Everything else - settings, switches, costs, what to do on a red - is in `docs/CURRENT/MANUAL.md`.

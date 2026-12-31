# FIRST RUN - three acts, then one switch

Do this after `docs/CURRENT/SETUP_GUIDE.md` is finished and `PAUSED` is still TRUE. Every command is run as `python -m whatifs.cli <command>`. A step is done when its CHECK shows what it says. Run each act once; a red is read, fixed at its cause, and only then run again.

1. the session | DO: run `cli rehearsal` with `WI_FAKE=1` set | CHECK: the last line -> REHEARSAL: GREEN | IF RED: read the first red line it prints, fix that one cause, run the act again
2. the session | DO: run `cli firstrun` | CHECK: the last line -> FIRST RUN: GREEN | IF RED: the last line names the first red row; do the act that row names, then run `cli firstrun` again
3. the session | DO: run one real tick with `cli tick` | CHECK: the last line starts with ACTION, and tab `Run_Log` holds a new row of this tick whose cell `level` is not ERROR | IF RED: read the message cell of that row; it names the cause
4. YOUR HAND | DO: only when steps 1 to 3 are green, open tab `Settings` and set `PAUSED` to FALSE | CHECK: tab `Settings`, cell `PAUSED` shows FALSE | IF RED: type FALSE in capitals

Your channel's next video is then planned and made by the schedule. From now on read `docs/CURRENT/DAILY_ROUTINE.md`.

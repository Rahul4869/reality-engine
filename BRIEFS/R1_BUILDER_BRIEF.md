# BUILDER BRIEF: R1, the first three Shorts by his own look (owner desk 4, 22 Dec 2026). WRITTEN AND TESTED, NOT MERGED. Rules: 01_BUILDER_RULES.md.
WHY: the stills proof passes at about 6 in 10 (Fable, INFERRED). If it fails, this goes in the same hour and no day is lost; if it passes, this branch is dropped.
WORKTREE: cut from origin/desk/longstop-22dec (pull request 44) if 44 is not merged yet, else from origin/main; branch desk/first3-22dec.
READ: FIRST3_BY_HIS_LOOK.md whole (55 lines). Its file:line are of main ad9bcee1: read each again; judgejob.py is on origin/desk/judge-here-22dec, not on main: write that one line as a separate last commit.
BUILD exactly its table; every test of its TESTS section, red first. Print filmjudge.version(), stillsproof.version() before and after: unchanged.
TWO THINGS TO PROVE beyond the design: (1) with FIRST3_BY_LOOK FALSE the door answers byte for byte as before; (2) the pass "stills_unproven" can never be read as a plain pass by any other caller of publicdoor.verdict() (list every caller, file:line).
Push the branch, open NO pull request.

# K68: who moved each second of a film, laid over where viewers leave (branch kiro/k68, from origin/desk/all-1jan)

WHO IT SERVES: a viewer leaves in the second in which a person slides instead of acting. The pipeline must learn WHICH kind of movement loses him, by itself.
Rules: public repo (no key, name, address, Sheet id, no story text, examples invented), LF and ASCII, nothing in proving/ or shim/, no merge, no workflow started, nothing paid, no money stop loosened. Read the callers and the tests of every file before you change it. Every change has a test, red before and green after. A new switch needs its line in tests/data/standards.json and its row in whatifs/data/decided.json or decided_no_trace.json. Whole suite with WI_FAKE=1 in your own sandbox. LAST HOUR 23:15 UTC.

BUILD whatifs/whomoved.py (new) and a small tool tools/who_moved.py.
(a) From a painted film's own paper (paintalive.py: the kept clips, what was refused, which scene was told by a neighbour's clip; scenecut.py and comicfilm.py: where each scene stands in the finished film) make one list: from second, to second, scene number, who moved it (rented machine, bought clip, our own program, a neighbour's clip, still), how much the clip was slowed. The seconds add up to the film's length within 0.2; a gap is an error, never filled in silently.
(b) lifetime.py:69 already reads YouTube's stay curve (elapsedVideoTimeRatio). When a film has one, give for each kind of mover the middle loss of viewers per second against the film's own middle, and count scenes slower than 0.8 of normal speed and scenes told by a neighbour.
(c) After three films with a curve, longlearn.py gets one plain fact, for example: scenes told by a neighbour lose viewers twice as fast. A fact, never an order, never a ban; under three films nothing is said. No model call.
(d) The list is kept with the film's numbers so that it is still there in a year.
TESTS: tests/test_whomoved_1jan.py with an invented film of 20 scenes: the list adds up; a gap is an error; a neighbour's clip is counted; two films say nothing, three say one line; no curve = no line.
You cannot push: at the end put the WHOLE change as one git patch into a file K68.patch of this session and also print it in your answer, followed by a report of at most 25 lines. Commit locally after each finished part.

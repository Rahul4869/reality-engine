# QUIET1: once a person has posted a video, no program touches it
Base: branch desk/minimum-2jan of https://github.com/Rahul4869/reality-engine (public: clone it, never push). Deliver QUIET1.patch against it. No new library, LF and ASCII, smallest change that does it.

WHY. The channel is new and nobody is shown its videos yet. A video that a person uploads and a program then edits (text, tags, cover, category, hashtags, playlist, next-film line) looks like the work of a bot. While a kind of video is posted by hand, YouTube gets NOTHING from a program except reading.

FOUND (read each place yourself, there may be more: search every call that writes to YouTube): comicfilm.py round 4893 and publish.py round 1170 write description, tags, category and cover within the hour after a person's upload; clickrules.py after_posting (892 to 930) swaps covers; core.py round 2625 and reachhelps.py round 149 write hashtags into a Short after 72 hours; older films get a next-film line; titles, channel page and Short answers hang on Sheet cells of their own that ship TRUE; handback.py round 37 and comicfilm.py round 4858 upload a waiting video by program after 24 or 96 hours; shorts2.py lets a person upload a Short as private and then writes its text and opens it.

BUILD
1. ONE QUESTION, asked at the lowest door, where a request that WRITES leaves for YouTube: may a program write for this kind of video now? It is the switch PROGRAM_UPLOADS_ON together with what handback.py says for Shorts and for long films (another job, AG8, adds the word EARNED and the steps; use one small function in handback.py, `may_write(kind)`, False whenever unsure). No = nothing is sent, one log line, no error, no retry, the film goes on. The private draft of AG8's second step and its own fields, before it is public, are the one exception.
2. After a video became public, whoever posted it: title, cover, description and tags stay untouched for 72 hours, for every writer.
3. What the program would have written goes to the person BEFORE the upload instead: the finished description (at most two plain sentences, then the film it leads to), the cover file and the chosen title stand in the row of the film where job HAND1 reads them (keys "say", "covers", "titles"). A Short is uploaded by a person straight as it shall be, public or scheduled, never private and opened by program.
4. The late uploads by program after 24 or 96 hours are taken out for good, with their cells and words.
5. Reading stays as it is: finding the video on the channel, its numbers, the captions' state.

TESTS, red before and green after: with the switch FALSE and a posted long film and a posted Short, a whole day of the program's work sends no writing request at all (count them at the door); a film posted ten hours ago gets no writing even when the program may write; the texts stand in the row before the card goes out; nothing waits for a late upload; a reading still goes through. Run the near tests of every file you touch; older tests that pin the writing are changed and named.

HAND OVER: QUIET1.patch and ten lines: every writing place you found with file and line, what changed, what you could not do.

# The place for a set that is written by hand

One JSON file a set. The pipeline takes the first file it has not taken yet, reads it and asks it the same questions as a set of its own writer (`whatifs/setplan.py`: `read`, `faults`); a file that does not hold is named in the log and passed over. Nothing is taken while the cell `SET_ON` is FALSE.

```
{"id": "a-short-neutral-name", "title": "", "hero": "ID", "circle": "", "never": "",
 "question": {"ask": "", "answer": "", "words": ["two to four words without which nobody can say the answer"]},
 "figures": [{"id": "", "who": "", "voice": "", "words": ""}], "places": [{"id": "", "words": ""}],
 "shorts": [{"wave": 1 or 2, "turn": 1 to 6, "leaves": "what only the long film tells", "story": {a whole story, in the form of data/story/first.json}}, ... five or six],
 "film": {"title": "", "moment": "", "well": "", "power": "", "rule": "", "sign": "", "why_twice": "", "topic_words": ["", ""],
          "parts": [{"name": "", "eyes": "", "because": "", "what": "", "left_out": "", "mood": "", "beats": [the beats of a story]}, ...]}}
```

The figures that a story and the set share carry the same id, voice and words, letter for letter: else they are other people. The order of `shorts` is their number, the one the long film names. They are made wave by wave, in each wave by `turn` (left out = by their number).

A shot of the long film says besides what a story's shot says:

- `from`: `"3.7"`, beat 7 of Short 3 shows this moment too. The beat, not a second. Such a shot is written out in full: it is drawn again, wide.
- `beside`: `"2.4"` (with `from`), beat 4 of Short 2 stands beside it, half the frame each, as those Shorts show them: no picture is paid. At most 6 seconds, never in the first minute, in the last one, within 8 seconds of a part's beginning, never beat 1 of a Short.
- `same`: an earlier shot of this film whose picture is taken again, counted through the whole film from 1.
- `clip`: true when it is filmed. `back`: true (with `same`) when that shot's clip is played backwards.
- `view`: `["whole", "left"]`, where the camera begins and ends in a picture that is not filmed: whole, left, middle, right.

A story file may leave out the story of a Short (then `title`, `line`, `picture`, `about` stand in its place) or all beats of the long film (then every part has `seconds` and `fresh`, and `film` has `line` and `picture`): the pipeline writes them.

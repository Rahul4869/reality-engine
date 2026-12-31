# CONCEPT - Reality Engine: one impossible power, one warm story, and it happens to you

> Rewritten on 30 Dec 2026: the channel makes long painted, moving what-if films, and its Shorts are scenes of them. This page says what the CODE makes; the figures are in `SYSTEM.md`. The two older roads are described
> below, under their own headings: the 3D story Shorts (no new one is made while `STORY_3D_ON` is FALSE) and the channel of November (it runs only where `STORY_ON` is FALSE).

Brand: **Reality Engine**. The promise is the owner's own: it happens to YOU.

## Today's film (`whatifs/comicfilm.py`)
- **One kind only.** YOU meet one impossible thing; its one rule and its catch are told early. High stakes, never mundane, warm and funny, no gore.
- **8 to 11 minutes, one narrator.** Each figure that speaks has its own voice.
- **Painted and moving** (`whatifs/paintfilm.py`, `whatifs/flowplan.py`, `whatifs/paintalive.py`): every picture is painted for this film and shows the deed at its greatest; the figures act and the camera moves; unbroken scenes of a few seconds.
- **The click is kept at once.** The title's promise is done in the picture by second 10 (cell `CLICK_KEPT_ON`).
- **Shorts** (`whatifs/scenecut.py`): a scene of a public long film, drawn again for the upright picture, with its own hook words and title.
- No sexual pictures, no false promise in a title or thumbnail, and the AI answer to each platform is the honest one (`whatifs/release.py`).

# The 3D story Shorts (an older road: none is begun while `STORY_3D_ON` is FALSE)

## What the code makes today
- **Long films** (`whatifs/comicfilm.py`, cell `COMIC_ON`): drawn what-if story films of 8 to 11 minutes with one narrator, painted (`whatifs/paintplan.py`, cell `PAINTED_ON`, TRUE as shipped).
- **Shorts** (`whatifs/scenecut.py`, cell `SCENE_ON`): upright scenes of a public long film, up to `SCENE_SHORTS` a film, drawn again for the upright picture.
- The sections below about the story Short, its look, its one hero and the long film of a set describe the 3D road: no film of it is made while `STORY_3D_ON` and `SET_ON` are FALSE, as shipped.

## What a viewer gets (`whatifs/storyshort.py`)
- **One film, one power, one day.** "What If You Turned Invisible, Except One Sock?" A person wakes up with one impossible thing, wants something from somebody close to him, gets it wrong, and the end is warm.
- **It must be told on.** Every story passes the excitement test: it shows what a viewer secretly wants or dreads with the people close to him. A story of which one says "so what?" is not told.
- **Funny first, then felt.** Light for two thirds, then one turn to the heart; the last picture is one nobody expected and leaves the viewer feeling good. Nobody is harmed, nothing is taught.
- **42 to 49 seconds**, about 2.5 spoken words a second, a new picture every 2 to 3 seconds, the first frame already impossible, the sound of the place from the first moment.
- **One narrator** speaks to YOU; at most one other person says a line. Few words on the picture: the captions and one small line with the question.

## The look: one hero in all films (`whatifs/data/story/cast/cast.json`, `whatifs/storypics.py`)
- Warm stylised 3D, never realistic, never a known character. He has black curls, round glasses, a moss-green cardigan, a brown shoe on one foot and an ORANGE SOCK on the other.
- MAYA, his girlfriend, in a cobalt-blue coat; BISCUIT, his small dog; Mr. GRUBB, his boss; LILY, his little sister. Their sheets are kept and never drawn again; a new person is drawn once and the best of its tries is taken.
- Every picture and every clip is looked at beside those sheets before it goes in: hands, arms, faces, the same person. A faulty one is made again, and told what to draw instead.

## Where the stories come from
- `whatifs/data/story/first.json`: thirteen films written by hand, set one and set two, told first and in their order.
- Then the shelf: stories the writer wrote ahead on the free Claude credit (`STORY_AHEAD_N`), each judged by a second model before it is kept. Then the owner's open ideas, then a story of the day.
- A film at 20,000 views gets follow-ups for seven days: the same people and promise, a new event. What came back from real viewers is told to the writer in plain words: views, where they left, new subscribers.

## Sound and music (`whatifs/storysound.py`)
- Real recordings from a free library (`whatifs/data/story/sounds/list.json`, each with its maker and its licence), on the second their cause is seen. A sound the library does not have is left out and said so, never invented.
- Music comes in once, at the turn, and stays to the end.

## The long film of a set (`whatifs/setplan.py`, `whatifs/setfilm.py`, behind `SET_ON`)
- Six or seven Shorts hide one question: "In every film you wear one orange sock. Where is the other one?" The long film of eight to nine minutes, wide, answers it, and shows the Shorts' moments from the other side.
- The first four long films are tries. After them a set gets its long film only when one of its first Shorts passed 1,500 views at 48 hours. At most `SET_FILMS_MONTH` a calendar month.

## Before anything is public
- The pipeline is the check, not the owner's tap: a stranger must understand the first picture, the film judge (`whatifs/filmjudge.py`) looks at the finished film, the file is measured. A pass is posted at the next good hour; a fail is held or made again, never posted.
- Money: every buy asks the month's own door first (`whatifs/org/finance.py`, `whatifs/governor.py`), and films are spread evenly over the month.

# The channel before 24 Dec 2026 (runs only where `STORY_ON` is FALSE)

## The product is a feeling
- It happens to YOU: first person, inside the scene, my body. People must relate and feel.
- Awe, dread, scale, wonder, shock - with witty, relatable humour. Never a lecture.
- Weird, mind-piercing titles. Edgy, never monotonous. A reason to come back.
- Works for viewers who do not care about science: everyday words, few numbers, the promise shown first (the viewer's seat, department D13).
- Never AI slop, never a repeated template, never one more channel in a crowded pool: a format is data, and the formats rotate.
- Cheap models never make taste calls: strong judges see every candidate.

## The long video has a format (`whatifs/formats.py`; the shares are settings Strategy can move)
- **F1 "The day it changed"** (60 of 100): no courtroom. One law of nature is different today - the impossible picture, your morning, your street, the world, the last
  consequence - told by two voices, a guide and a foil, and it ENDS on its own question "would you keep it?", with nothing after it: one subscribe ask in the middle,
  never near the end, and no tease of a next video. The show's devices are optional in it.
- **F3 "The walk"** (20 of 100, an experiment arm): one continuous first-person walk from your own front door outward, station by station, with ONE voice - the
  guide close to your ear - and no ask at all; it ends on the arrival: one sentence to you about what you now see differently.
- **F2 "The trial"** (20 of 100, an experiment arm): the show **Reality on Trial** the owner designed on 9 Nov 2026 - a science what-if is put on trial in a
  **Toybox Noir** courtroom (stop-motion puppet look; Settings `ART_STYLE` = `toybox_noir`), with all its devices:

| Character | Role | Must always be true in a trial |
|---|---|---|
| Inspector Vale | calm noir detective | investigates the case; dry, precise |
| Dr. Grimm | theatrical mad scientist | his Prototype demonstration always fails (contract check `grimm_prototype`) |
| Nana Rosa | blunt grandma judge | her verdict opens with "Here's what's true" (contract check `verdict_line`) |
| the Archivist | narrator and evidence keeper | science claims enter as Exhibits with real sources (contract check `exhibits`) |


## Inside every long video (`whatifs/org/inside.py` D13, `whatifs/path.py` D6; measured by code, never a model's opinion)
- The voice speaks to YOU, now: a share of its sentences at least the format's floor say what happens to "you" in the present tense, never more than a few
  sentences in a row from outside, and no part explains before it has shown (check `viewer_inside`); every part opens on a picture.
- The camera stays in ONE place per act, at your own eye level, and travels one way inside it - never backwards, never tilted; no still shows a picture made
  for another act; judged on what the render recorded (checks `camera_path`, `camera_shown`). The trial cuts between its pictures as before.
- The ending is the format's own (check `format_ending`); under the ladder no video promises a next topic, because the next long video is the Short viewers pick.
- A name is shown only for a character who is drawn: F1 and F3 show no name chip at all (nobody is on screen); a trial names only a character with approved art.

## The Short is a product of its own (`whatifs/shorts2.py`, the Shorts Studio D14; never a cut-down, never a trial)
- One guide voice speaking to you; nobody on screen; every second an animated clip; no plate at either end; the last frame is the first frame (it loops).
- It sounds from its first frame: the place's own sound, chosen from the words of its first picture, in a colour of its own - as a phone plays it. After it is made its file is measured
  (every second moves, it sounds at once: checks `short_moving`, `short_sound`); a Short that fails is kept and waits for the owner's tap.
- **S1 "The second it changed"**: the impossible picture, two consequences, a question that hands back to the first picture (20 to 35 seconds).
- **S2 "What would you do?"**: you gain or lose one power, it turns personal, the price, your own choice (20 to 45 seconds).
- **S3 "The whole thing in 30 seconds"**: one big idea as one continuous camera move that returns to where it started (20 to 35 seconds).
- Before any picture is paid the viewer's seat for a Short measures it: a hook that ends inside 3.6 seconds of the real voice, one number at most, no expert word,
  no ask, unlike the last ten Shorts (checks `short_open`, `short_plain`, `short_shape`, `short_kept`). A Short that fails is not made.

## Every topic starts as a Short (`whatifs/ladder.py`, Growth and Learning D10)
- Three Shorts a week, twelve a month - and they are the only short videos the channel posts. Each Short's real numbers are read (YouTube delivers them 48 to 72 hours late); when a long video is about to start,
  code promotes the best Short of the last 30 days whose topic has no long video yet, and the long video is about that topic (check `topic_ladder`).
- No promoted Short and no override on record = no long video. A Short at three times the channel's usual views gets a follow-up Short within 24 hours, in the same format with a new subject; then one a day, five at least, and on while they pull (once five were made, two in a row under 1,500 views at 48 hours end it) and the month's money carries them: the planned Shorts due in those days are its follow-ups and cost nothing extra; while the push runs, a day with no planned Short gets an extra one as far as the month's money pays it. One at 20,000 public views gets it at the next tick, whatever YouTube Analytics says; so does one at 3,000 by its hour 6. It tells a new subject the judges had already scored.
- The long video about a promoted Short OPENS on that Short's footage (`whatifs/opening.py`, Visual Production D6): its clips in its order under the long video's first
  sentences, its hook as the first spoken line, the upright picture shown through one window (the widest its sharpness allows, on a blurred copy of itself where the
  window does not fill the frame). Three animated scenes are bought for the rest of the video. A long video made under an override has no Short: it opens on its own
  animated promise scene (checks `opening_footage`, `opening_shown`).

## What moves, and who is on screen (`whatifs/motion.py`, `whatifs/stock.py`, Visual Production D6)
- A long video has a floor: a fifth of its time is moving pictures made by a model - its Short's footage, its animated scenes and stills brought to life - and the month's money buys
  more, up to two fifths. Code places the moving seconds, a paid clip is shown whole, and the finished film is measured (check `moving_share`). Every other still travels under the camera.
- A character is drawn or absent: it appears only as its approved art; without it nobody is shown and no shape is ever drawn in its place (check `living_characters`, every format).
- Real footage of NASA and Pexels is a short anchor of a long video - a tenth of it at most, never first, never two in a row, changed, credited, no clip whose title names a person (check
  `stock_share`). A Short has none.

## Judged by a first-time viewer, by the owner, and ending on his own words (`whatifs/org/floor.py`, `whatifs/org/verdicts.py` D13; `whatifs/maker.py` D7; `whatifs/story.py` D5)
- The judged floor: the first minute of every finished long video that passed every measured check is shown to two strong first-time viewers of two model families beside
  the video the owner rejected (and its frozen copy, and the videos he approved), each pair asked in both orders; a film they cannot tell from the rejected one is HELD with
  its own card; a session that fails its planted ladder is void and the film goes to his eye with a clock - never a pass by silence of the judges (check `viewer_floor`).
- His verdict is the strongest label: every public Short and every live long video gets ONE tap of his (Good / Not good) on tab `Owner_Verdicts`; the floor is scored against
  it, and a video he approved becomes a reference of the next film's floor.
- The maker's line: at each Short he is asked for ONE sentence of his own; the long video about that Short's topic ends on it, word for word, after a lead-in, over its last
  picture, and the description carries it - never cut, never mended, never an ask; nothing is drawn or paid for it (check `makers_line`).
- One story: the thumbnail a viewer taps is the first picture of the Short the long video opens on, and the runner-up is another look at the same scene (check `one_story`).
- Nobody of the trial's cast where a format shows nobody: F1 and F3 cut to no character, and their animated scenes show the viewer's own place (check `living_characters`).

## A Short reaches three platforms natively - the one door for every short video (`whatifs/release.py`, Publishing D9)
- One master file, three uploads of their own: YouTube Shorts, Instagram Reels (a Trial Reel: non-followers first), Facebook Reels (90 seconds at most). Each gets its own words,
  built by code from the Short's script; none carries an ask, a courtroom word or a link.
- Every setting code can set is a row of the release sheet; after the upload each platform is read back and each row gets a receipt (check `release_sheet`).
  The link from a Short to its long video can only be set by hand in YouTube Studio: it is on the sheet as the owner's row and is never called done by the machine.

## Also made today
- Nothing short is cut from a long video: its topic already has the Short that real viewers chose, and the long video opens on it. The pull from that Short to the long video is
  YouTube's related-video link, which only a hand in YouTube Studio can set (the owner's row of the release sheet). The long video's release is one step: public, the channel comment, live.
- Paused by default until the channel has viewers (a switch each; they would still go out through the older upload): pilot Shorts and the cast's special reels.
- Spin-offs: the Case Files countdown and the monthly Deep Trial. Sound: per-world beds and story-tied events; ASMR only as touches.

## Explored and not current
- CASE FILE: YOU (viewer-as-victim whodunit, personified culprits, nostalgia seasoning) is parked. Its ideas may return ONLY as an R&D proposal that
  wins in the Council and passes tests (for example a nostalgia sensory cold open as an experiment arm).
- Not adopted, do not re-propose unless the owner asks: plain "who would win"; "Science verdict" packaging; "Sentenced"; small-claims court.
- Inspiration noted by the owner: the Instagram pages Soft Respawn and Zuni HR (first-person nostalgia, "ASMR for eyes and ears"). Copy the grammar, never the IP.

# THE PAPER: a scene or a whole film as plain JSON
One file. Every name comes from `lists.json` (places and their spots, deeds, faces, camera words, things, looks). A name that is not there does not exist.

## 1. The head, written once
```
{"place":"road",
 "cast":{"man":{"look":{"coat":"#4f5a70","scarf":"#c4242b","hair":"#211b1a"}}, "anna":{"look":{"jacket":1,"hat":"beanie","bound":"right_leg"}}},
 "groups":{"six":["w1","w2","w3","w5","w6","w7"]},
 "things":{"bag":{"is":"bag","at":"bag_place"}, "gun":{"is":"rifle","of":"me"}},
 "shots":[ ... ]}
```
`look` may be left out: the person then gets a grown-up look of his own, made from his name. `of` = the thing is in his hands.

## 2. A shot (aim: 250 characters or less; 20 to 32 shots a minute, a great moment stands 2.5 to 4.6 s)
```
{"from":"The door opens","who":{"anna":{"at":"far_kerb","do":[["raise_head","+0.1"],["wave_stop","best"]],"look":"man","face":"fear"}},
 "cam":{"move":"push","on":"anna","size":["full","waist"],"side":"front_left"}}
```
| key | what |
|---|---|
| `from` | WHEN it begins: the first words spoken in it, as they stand in the text (one to four words, found AFTER the beginning of the shot before). `"down+0.6"` = 0.6 s after that word begins. `"+0.8"` = 0.8 s after the shot before began. A shot ends where the next begins; only the last needs `"to"`. |
| `who` | who is SEEN. A person or a group. `{}` = there, goes on as he was. Who is not named is not in the picture, but goes on living: his deeds run over a cut. |
| `at` | his spot. Needed the first time he appears and after a leap, else left out: he is where his last deed brought him. If the spot allows several stances, `"as":"stand"` says which; else the first of the spot's list. `at` = where he is at the cut, also when his run began before it. |
| `do` | deeds in order: `[deed, start, target, speed]`. Start = words in this shot, or `"+0.3"` after its beginning, or `"-0.4"` (already going at the cut: cut on the move). Target = a spot, a person or a thing, `""` if none. Speed = `slow` `normal` `fast`, left out = normal. A deed starts only from its `from`: get him up or down first. A deed of two is written once, at the giver: never hand_taken, held_close, embraced, kissed, carried, kiss_near, receive, nor a second let_go. |
| `look` | where eyes and head go: person, thing, spot, `camera`, `ahead`. Or several: `[["anna","+0.2"],["camera","me"]]`. Stays until changed. |
| `face` | one of the faces. Stays until changed. Deeds bring their own face while they last. |
| `says` | only where this person SAYS words of the story in the picture: the line itself, word for word ("says": "open the gate"), or a list of lines; their mouth moves on those words and is shut otherwise. `true` = every word of this shot. Never for words the narrator only tells about them. |
| `scale`, `lift` | only when a person grows, shrinks or rises: `"scale": [from, to, "words"]` (1 = own size, 0.08 to 12), `"lift": [metres from, to, "words"]`. A thing in the head takes both too. The stances `float`, `hang`, `swim`, `fall` are for who is off the ground. |
| `leap` | only if somebody is somewhere else than his last deed left him: `{"man":"wakes"}` (died, whole and clean again), `later`, `elsewhere`. Without it a jump is a mistake. |
| `things` | what a thing does by itself: `{"boat":["slide","slowly","middle"]}` = [thing deed, start, target, words by which it must have ARRIVED]. The fourth is free: without it the thing takes its own natural time (a slide over the whole street: 12 to 27 s). |
| `light` | `[["glint","gun","me"]]` = [light, on what, when]. The flash of a shot comes by itself. |
| `cam` | `move`, `on` (person, group, thing, spot or view; `"man.hands"` = a part: head chest hands leg), `size`, `side`, `high`. A pair `["full","bust"]` = at the start, at the end. Left out: move `still`, side `front_left`, high `eye`. |
| `in` | only when the picture is in another place than the head says. |
| `via` | `"radio"` or `"phone"` when the words of this shot are heard through one: the voice then sounds like it. Put the thing in the speaker's hand. |

Sound, breath in the cold, snow, blood, flash, steps, blinking, depth of focus and shadow are never written: they follow from the deeds.
**Camera.** `size` is what fills the height of the picture: eyes 0.5 m, face 0.8, bust 1.05, waist 1.5, full 2.8, group 3.9, wide 8, house 40. `side` is the side of HIM we see: front, front_left, left, back_left, back (over his back, we see what he sees), ... Moves: still, push (nearer), pull, track (goes along with him), wait (stands where his deed ends), rise, orbit, travel (`"on":["man","anna"]`, from one to the other).

**Great moves** (rare, so that they stay great: at most 3 a minute, 10 s apart). Leave `cam` out and the player chooses.
| the moment | move | write |
|---|---|---|
| a new place, wonder | dive | {"move":"dive","on":"man"} |
| threat | loom | {"move":"loom","on":"him who threatens"} |
| decision | round | {"move":"round","on":"man","size":"bust"} |
| a blow lands | blow | {"move":"blow","on":"him who is hit"} |
| loss, being left | reveal or leave | {"move":"reveal","on":"man"} |
| something is realised | crash | {"move":"crash","on":"man","at":"+0.4"} |
| a chase, going through a door | follow | {"move":"follow","on":"man","carry":true} |
| tender, between two | rack | {"move":"rack","on":["man","her"]} |
| a new face speaks up | whip | {"move":"whip","on":["man","her"],"at":"her name"} |
| near things, depth | past | {"move":"past","on":"man"} |
| silence, everything else | settle | {"move":"settle","on":"man"} |
"carry": the camera is already moving at the cut (cut on the same movement). Every move stages itself for the phone picture.
The camera never stands behind a wall, a thing or a body: it steps aside by itself. A shot whose person would stay hidden from every side is sent back.

**Spots on things.** `"at":"boat.inside"`: he goes where the thing goes.

**Things that come and go.** In the head: `"since":"words"`, `"until":"words"`: before and after them the thing is not in the picture. `"on":"man"` = he wears it. What passes from hand to hand (`take_off`, `grab`, `hand_over`, `set_down`, `give_push`) is followed by the player: who took it has it, `hand_over` gives what he has; the other needs no deed of his own.
**Two who share one place.** `pull_in` and `shield` bring the other man with them; write the deed only for the one who acts, near to each other (1.6 m).
**Camera on a part or a thing:** `"on":"w5.hands"`, `man.leg`, `boat.edge`. **Move `scope`**: the eye at the rifle of the one who has one (`size` = how much is seen), the edge black and round.

**Feelings.** On the face: `smile`, `joy`, `love`, `longing`, `shy`, `grief`, `tears`, `anger`, `shame`, `disgust`, `sly`, `relief`, `hope`, `doubt`, `tired`. Between two people: `take_hand`, `hold_close` (the embrace), `lean_kiss` (stops a breath before the kiss), `let_go`, `embrace` (arms round the other, from standing), `kiss` (the kiss itself); the partner gets the matching deed by itself.

**What the film needs and the lists lack** rides in the head as plain data: `"grown": {"places": {}, "things": {}, "deeds": {}, "persons": {}}`, made by PIECES.md. `"climate": {"cold": false, "floor": "wood", "dress": "indoor"}` overrides what the place says (cold = breath shows).

## 3. What the checker refuses
unknown name | words not in the text | two bodies on one spot | somebody elsewhere without a leap | nobody beginning or doing anything for more than 2 s (a look counts, a travelling camera counts) | a shot over 4.6 s | a deed that has not enough time before the cut and the next shot of him does not go on with it | a deed from a stance it cannot start from (he lies, and runs) | a target further than hands or feet reach | the same picture (subject, size, side) a third time within ten shots.
Also refused: a key that is not named above; a look name that is not one of coat, coat2, jacket, legs, boots, skin, hair, eye, browC, scarf, tails, tailsAt, stub, age, fine, hat, hatC, roll, glove, belt, collar, hairO, face, bound; a camera on somebody who is not in "who"; fire, work_bolt or load by somebody who has no rifle in "things"; a deed or a look that begins after its shot has ended. Write spoken words exactly as they stand, with their hyphens.

## 4. How the director's order lists the names
The order carries `python check.py --names PLACE`: one line for each deed (`scramble: from sit, kneel; 0.7 s; target a spot within 2.5 m; low and fast to a spot close by`), the spots of that place with who fits there, and the plain lists. About 5,000 characters. The writer gets only the names of ITS place, and only deeds that exist; a deed marked `to come` is shown only while the builders work.

## 5. CONTRACT for the builders (mends FAST_3D; where they differ, this holds)
**deeds_X.js**: `export const DEEDS = { walk: (fig, a) => ({ len, pose(t), face?(t), thing?(t), end? }) }` and `export const INFO = { walk: { from:['stand'], to:'stand', takes:1.2, least:0.6, say:'walks to a spot', target:'spot', reach:0, head:0, face:'', sound:[['step',0.3]] } }`.
- `a` = `{ from:[x,z], to:[x,z], yaw, speed, side, with, thing, pose0, ground }`. `yaw` in radians, 0 looks along +z, PI/2 along +x. `speed` multiplies the pace (1.3 = faster). `pose0` = the pose he comes from, in the world. `with` = the other person `{ at:[x,z], yaw, pose(t) }` (t = seconds of THIS deed). `thing` = `{ name, at:[x,y,z], yaw }`.
- `pose(t)` = the object `body()` gives, AFTER `place()`: places in the world, the floor at height 0. The player lifts it to the ground (`ground(x,z)`, kerb) itself. Before 0 it gives pose(0), after len pose(len).
- He needs not begin exactly in `pose0`: the player joins over 0.25 s. Feet must be where they can stay.
- `end` = `{ at:[x,z], yaw, as:'stand' }` if he ends elsewhere than `to`. `thing(t)` = `{ p:[x,y,z], q:[x,y,z,w] }` if the deed moves the thing; after the last moment it stays in the hand if INFO says `holds:1`. `INFO.head:1` = the deed owns the head; else the player turns it where `look` says.
- Stances: stand, run, kneel, sit, propped (half lying), lie, prone (on his belly), aim, sit_kerb, in_boat. A new stance: `export const STANCES = { prone: (fig, name) => body({...}) }`, in his own room (at 0,0, looking along +z).
- Two people: INFO.hand_over has `partner:'receive'`: the player gives the other one the deed `receive` at the same moment, each with `with` = the other.
- A worn thing (helmet, bag, belt) is modelled at its place on the resting figure (`J` in figure.js) and says `wear:'head'|'chest'|'hips'`; in the head of the paper: `{"is":"helmet","on":"man"}`. In the boat's own room: 0,0 = its middle, +z = the way it slides; people in it are given in that room.
- Optional: `fx: [[seconds, 'breath'|'puff', strength]]` beside `pose`.
**places_X.js**: `PLACES = { road: () => ({ group, spots:{ wall1:[x,y,z,yaw] }, fits:{ wall1:['kneel'] }, views:{ house:[x,y,z,yaw] }, ground(x,z), light, solids:[[name,x0,y0,z0,x1,y1,z1]] }) }`; light = `{ key:[x,y,z] }` or spots `{ window:{key:[..]} }`. `THINGS = { boat: (a) => ({ group, set(t, state), spots?, DO?:{ slide:(a) => ({ len, at(t) }) } }) }`; `at(t)` = `{ p, q, state }`.
**sounds.py**: `SOUNDS = { deed: [(seconds, sound, strength)] }`; the player's `cues.json` = `[[second, deed, person, x, z, speed]]`.
**Names already given** (use exactly these; a new one: write it in your STATUS.txt): see `lists.json`.
- **Loaded by name:** `parts.js` is written by `t/mk_parts.py` from the files that lie there: our own first (`deeds_ice, deeds_moves1, deeds_join` (= moves2 under the paper's names), `places_ice, places_road`), then `deeds_cc0.js`, then every other `deeds_*.js, places_*.js, things_*.js`. Who brings a name first keeps it; `prefer.json` = `{"name":"file.js"}` changes that after both were SEEN. A part that does not load is left out and said (`PART LEFT OUT`); a deed that throws or gives a body without numbers leaves the man as he is and is said (`FAULT in the deed`).
- `a` has besides: `floor` (height of his floor; `pose` and `things` are given with that floor at 0), `frame` (the thing that carries him), `as` (his stance), `until` (seconds to his next deed), `thing.is`, `thing.state`. INFO `share:1` with `partner`: both are in the room of the one who acts.

## Recorded movements (`lib_*`): when to use them
Real bodies, recorded, free (CC0). Take one where a person does a PLAIN thing; the great deeds (a fall, a waking, a shot) stay ours. All begin and end standing unless the list says otherwise; an armchair, bench or car seat is the stance `chair`.

| deed | when |
|---|---|
| `lib_walk`, `lib_walk_formal` | he walks to a spot; formal for guards, waiters, officials |
| `lib_jog`, `lib_sprint` | hurries; runs for his life |
| `lib_carry` | walks with a load in both arms |
| `lib_push` | leans on a heavy thing and walks it to a spot |
| `lib_sit_down`, `lib_sit`, `lib_sit_talk`, `lib_stand_up` | chair: down, stays, speaks, up |
| `lib_get_up` | slowly up from lying on his back (2.9 s); for a shock take `sit_up` |
| `lib_stand`, `lib_fold_arms`, `lib_rail_lean` | waits; waits and does not like it; waits at a rail |
| `lib_rail_call`, `lib_phone` | calls down from a rail (only with a sound); on the phone |
| `lib_pick_up`, `lib_consume` | takes from a table; eats or drinks |
| `lib_repair`, `lib_plant`, `lib_harvest`, `lib_water` | work at something low; in the garden or field |
| `lib_drive` | both hands on a wheel, from `chair` |
| `lib_lantern`, `lib_torch` | holds a light up in the dark |
| `lib_crouch_wait` | hides, crouched, and waits |
| `lib_swim` | swims to a spot |
| `lib_jump`, `lib_jump_land`, `lib_climb`, `lib_roll`, `lib_slide` | over a gap; lands; up a ledge of one metre; rolls off; slides under |
| `lib_punch`, `lib_jab` | a fight: the great blow, the quick one |
| `lib_pistol_ready`, `_aim`, `_shoot`, `_reload` | a pistol, in that order |
| `lib_fall_dead` | falls dead standing, nobody shot him |

## The viewer's rules (he stopped watching where these were broken)
1. Nobody sinks or hangs, nobody's foot slides: `node walk.mjs PAPER WORDS walk.json`, then `check.py PAPER WORDS --walk walk.json` (red over 4 cm).
2. Who wakes again must be SEEN lying in the shot before: the player then runs his fall backwards in its last half second by itself.
3. No open mouth without a sound. The player holds it shut except in deeds that are heard.
4. 20 to 32 shots a minute; great moments stand 2.5 to 4.6 s. `python t/join_shots.py PAPER WORDS` joins the too short ones by rule.
5. Who hides keeps his head down; one looks. `duck` only after a shot.
6. Never more than 6 s of only showing where things are: put it into a deed (`toss`).

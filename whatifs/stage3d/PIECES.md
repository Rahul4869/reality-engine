# MAKE FILM PIECES: answer with JSON only
A reader draws, bevels, wears and shades your numbers. Your work: real sizes, many parts, right places.
Metres, degrees. y up, floor y=0. +z = front (viewer), +x = right. Door 2.1 high, table 0.75, seat 0.46, counter 1.05, man 1.8.
"at" is ALWAYS the middle of the UNDERSIDE of a part. Each part stands on the floor or rests on/against another, unless "hang":true.
Rich beats bare: place 40-120 parts, small things on big ones; thing 6-40. "name": small_letters_and_underscores.

## PART {"shape","at":[x,y,z],"size","paint","tint":"#rrggbb","wear":0-1}
box, plank, ball, heap (sand, rubble, coins), rock: size [width,height,depth]
tube: size [thickness,height,top] upright, or "path":[[x,y,z],..]+"thick" (rods, legs, rails, cords)
lathe: "profile":[[radius,height],..] bottom to top, turned round; "wall":0.005 = hollow (pot, cup, pan, crown)
extrude: "outline":[[x,y],..]+"depth": flat shape standing, facing +z; "lay":true lays it flat
sheet: [width,height] hanging cloth, "folds":n; "lay":true: [width,depth] flat (rug, table cloth)
steps: [width,height,depth], "n". arch: [width,height,depth]
window, door: [width,height], "at" near a wall (they fit to it). window "view":"sky|night|city|sea|space|forest" or "place:<name of another place of this film>"
tree: [crown width,height]. leaves: [w,h,d], "leaf":"broad|frond|needle". grass: [w,height,d]. vine: "path"
lamp: [w,h,d], glows and lights ("light": reach m). flame: [w,h] small fire. screen: [w,h] display facing +z
label: [w,h], "text" (max 40), "ink", tint = paper colour. picture: [w,h], "strokes":[{"c":"#rrggbb","p":[[u,v],..],"w":0.03}] (u,v 0..1)
effect: "kind":"fire|smoke|water|wave|splash|burst|sparks|glow|lightning|rain|shaft", size [w,h,d], "tint", "light". water = flat water at height "at" ("rise": m over "lasts": s). burst = explosion. shaft = a beam of light from above that hits the ground at "at" (size [width, height]); give a forest, a hall or a window two or three, and one strong colour to the whole place. sparks, burst, splash, wave, lightning start when a move runs; "when": that move's name.
group: "parts":[..], their "at" counted from the group's
Any part: "turn": degrees round y or [y, tip forward, roll]; "bevel"; "times":{"n":5,"step":[dx,dy,dz]}; "ring":{"n":8,"r":0.3} (round "at", facing out); "mirror":true (twin at -x); "id"; "hang"
paint: brick stone wood plaster metal gold cloth leather earth snow sand grass water glass paper skin plastic rubber carpet tiles leaf bark rock fire glow. tiles: "tint2" = chequer. glass is see-through.

## PLACE
{"form":"place","name":"snake_cellar","kind":"inside",
"mood":{"time":"night","weather":"clear","key":"#ffb866","fill":"#2c2f55"},
"climate":{"cold":false,"floor":"stone"},
"ground":{"paint":"stone","tint":"#6e675f","size":[6,5],"rough":0.4},
"walls":{"paint":"brick","tint":"#7a4e40","height":3},
"parts":[{"shape":"plank","at":[-1,0.72,-1.5],"size":[1.4,0.05,0.7],"paint":"wood"},
 {"shape":"group","at":[-1,0,-1.5],"parts":[{"shape":"box","at":[-0.62,0,0.28],"size":[0.07,0.72,0.07],"paint":"wood","mirror":true},{"shape":"box","at":[-0.62,0,-0.28],"size":[0.07,0.72,0.07],"paint":"wood","mirror":true}]},
 {"shape":"lamp","at":[-0.6,0.77,-1.6],"size":[0.12,0.2,0.12],"tint":"#ffb45a","light":3},
 {"shape":"window","at":[1.4,1.3,-2.4],"size":[0.9,0.7],"view":"night"}],
"spots":{"table":[-1,-0.75,180,"stand kneel"],"door":[1.8,1,-90,"stand"],"bunk":[2.4,-1,0,"lie",0.5]},
"views":{"lamp":[-0.6,0.9,-1.6]}}
outside: add "far":"city|mountains|hills|forest|jungle|sea|desert|ruins"; ground runs to the horizon, "size" = where people walk, middle 0,0.
inside: back, left, right walls stand on the ground's edge by themselves, front open. Never build walls from boxes.
spots: [x,z,yaw,"stances",height]: yaw 0 looks to viewer, 180 away, 90 right. stances: stand kneel sit lie float hang swim fall. Keep 0.5 m round a standing spot clear; "sit" needs a seat 0.46 high there; height only if not on floor or seat.
weather: clear snow rain fog dust. time: dawn day dusk night storm. Mood fits the story moment.
climate: cold true = breath shows, people wrap up. floor: snow stone wood metal earth water (step sound).
The camera looks from +z. Keep the acting spots in a small middle (about 3 x 2.5 m). The near third of a room is never bare floor: at its sides stand one or two things 0.6-1.1 high (a table edge, a post, a chair back, a crate), never between the camera and a spot.
A bar stool: spot "sit" with the seat's height (0.7-0.95) as the 5th number.

## THING (0,0,0 = middle of its underside, front +z)
{"form":"thing","name":"lantern","hold":"handle","grip":[0,0.33,0],
"parts":[{"shape":"lathe","at":[0,0,0],"profile":[[0.07,0],[0.05,0.045]],"paint":"metal"},
 {"shape":"lamp","at":[0,0.045,0],"size":[0.08,0.14,0.08]},
 {"shape":"lathe","at":[0,0.185,0],"profile":[[0.07,0],[0.012,0.06]],"paint":"metal","id":"lid"},
 {"shape":"tube","at":[0,0,0],"path":[[-0.05,0.22,0],[0,0.33,0],[0.05,0.22,0]],"thick":0.008,"paint":"metal"}],
"moves":{"open":{"id":"lid","pivot":[0,0.19,-0.06],"turn":[-100,0,0],"seconds":0.8}}}
wear: "head"|"chest"|"hips" (only clothes and crowns; model it where it sits on a standing person: head y 1.55-1.8, chest 1.05-1.5, hips 0.9-1.05, x 0, z just before the body 0.12-0.18). hold: one_hand|two_hands|handle. grip = where the hand takes it.
moves: name = what the script calls. Each {"seconds", one of:} "turn":[y,tip,roll]+"pivot" | "slide":[x,y,z] | "path":[{"t":0,"at":[x,y,z],"turn":[y,tip,roll]},..] (drive, fly, roll; counted from where it is) | "fly":{"to":[x,y,z],"arc":0.6,"spin":360} (thrown) | "break":{"pieces":12,"speed":2} | "bend":{"at":height,"angle":40} | "show":true (unseen before). "id" = only that part; without it the whole thing.

## ANIMAL (a THING with "body" instead of parts)
{"form":"thing","name":"brown_dog","body":"four_legs","size":[0.95,0.72],"tint":"#9a6a3c","tint2":"#ead9b8","head":"round|normal|long","ears":"up|down|long","tail":"up|down|bushy|none","moves":{"run":{},"sit":{},"bark":{}}}
body: four_legs|bird|fish. size [length, height]. moves by name: walk run sit lie look bark fly land swim.

## PERSON
{"form":"person","name":"frank","look":{"is":"man|woman|boy|girl","age":45,"build":"slim|normal|strong|heavy","hair":"parted grey","beard":"none|stubble|short|full","skin":"light|olive|tan|brown|dark","wear":"suit navy, shirt white, tie red"}}

## DEED (the actor stands at 0,0 looking +z; +x is their LEFT)
{"form":"deed","name":"pour_tea","from":"stand","to":"stand","len":3,"face":"calm","say":"pours tea",
"prop":{"thing":"kettle","hand":"right","rest":[-0.25,0.76,0.5],"take":0.8,"leave":2.4,"to":[-0.25,0.76,0.5]},
"keys":[{"t":0},
 {"t":0.8,"chest":[15,0,0],"head":[30,0],"hand_r":[-0.25,0.9,0.46],"hand_l":[0.16,0.8,0.35]},
 {"t":1.6,"hand_r":[-0.08,1.05,0.45]},
 {"t":2.4,"hand_r":[-0.25,0.9,0.46],"ease":"slow"},
 {"t":3,"chest":[0,0,0],"head":[0,0],"hand_r":"down","hand_l":"down"}],
"sound":[["cloth",0.1],["lift",0.8]]}
Keys give only what changes. hips [x,height,z] (stand 0.95, kneel 0.55). chest [lean forward, turn left, tilt]. head [look down, turn left]. hand_r/hand_l = middle of the hand, or "down"; it reaches 0.6 from the shoulder (x +-0.19, height 1.46): lean to reach low or far. foot_l/foot_r [x,z].
ease: slow|strike|hold; draw back before a strike, settle after. from/to: stand kneel sit float hang swim fall.
prop: lies at "rest", taken at "take", follows "hand":"right|left|both", left at "leave" at "to" (a place, or "head" = worn).
Two people: "partner":{"at":[x,z,yaw],"keys":[..]} (usual [0,0.6,180] = face to face). A hand may be a target: "other.head|chest|shoulder|back|hand_l|hand_r|waist" or "thing.grip", or ["other.shoulder",[dx,dy,dz]].
faces: calm narrow watch strain fear pain shock shout cold hard smile joy longing shy grief tears anger shame. sounds: breath cloth step lift pat creak steel slide knee blow gasp strain body hit crack.
More, only when needed: "tool":[yaw,tip,roll] in a key turns what is held (swing a blade; turn a glass over with roll 180, back with 360). prop "grip":[x,y,z] = where the hand holds it; "to":"flipped" = stands on its head; "on_tip":true = balanced on the fingers. "also":[[2.1,"crack"]] runs a move of the held thing. "seated":true = written for "chair", fits a bar stool too. foot_l [x,height,z] = a foot in the air. A deed whose hips end away from 0,0 leaves the person there.

## ON THE SHELF (order by name, never write these again; "on" in brackets; the held thing must be among the film's things)
blade_to_neck, blade_caught (on the other person; thing long_blade). whisper_in_ear (on the other). step_between, freeze_mid_step.
crack_egg (egg), light_burner (match), take_plate_down, slide_plate (white_plate), turn_hourglass (running_hourglass), cover_with_glass (glass_cover), hold_on_fingertips (egg), eat_bite (bread_piece): on = that thing, on a counter 1.05 high just in front of the person.
seated at a chair or bar stool: seat_turn_left, seat_turn_right, seat_lean_in, seat_point, seat_talk, seat_eat_bite, seat_get_up.

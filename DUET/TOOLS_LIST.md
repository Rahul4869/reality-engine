# TOOLS LIST: every outside thing the pipeline calls or loads, read from the code (22 Dec 2026)
Read on desk/forever-22dec at 0f58106e by a scan of every web address, web call, import, workflow step and model id. CHECKED = I read the line. Paths are whatifs/ unless named.
"Who notices" = a watch or a guard that runs by itself on desk/tools-22dec, points 1 to 5 built (the state of this morning is in this file's first commit). OPEN = what is still missing.
Corrections to the papers: (1) ElevenLabs is NOT an account of his: it is bought through fal, by the character (eleven.py:21, samplekinds.py:19). There is no plan, no characters left, no key of its own; "out of characters" is fal's money. (2) No sound file is downloaded: textures and hits are made by code (sound.py, shortab.py:936). (3) Modal is only on desk/freemotion-22dec.

## A. Without these no Short is made
| Tool | What for (file:line) | Who notices when it changes or dies | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| Google picture, `gemini-nano-banana-3` | every picture with the man and, in December, the others (samplekinds.py:12, :26; anim.py:137) | makers.look before each Short and weekly, row M1; its price: row C1 | the picture model of role gem_image (makers.py:12) | one card "another maker takes over" | - |
| fal picture, `fal-ai/flux/schnell` | pictures without him from January (samplekinds.py:13) | the same, row M1; its price: rows C1 and makers.prices | Google's picture | the same | - |
| fal clip, `heygen/heygen-video/image-to-video` | the moving clip (samplekinds.py:14, cell SHORT_CLIP_KIND) | the same + the Steward's page look (steward.py) | the cheapest clip kind that fits (makers.py:37) | the same | - |
| fal clips, `minimax/h3-max/reference-to-video`, `minimax/h3-max-turbo/image-to-video` | stand-ins (samplekinds.py:15-17) | row M1, weekly | each other | a card with no maker left | - |
| Google clip, `gemini-omni-1.2-flash` | stand-in (samplekinds.py:18) | row M1, weekly | the fal clips | as above | - |
| ElevenLabs v4 on fal, voice George | the only voice of a Short (samplekinds.py:19, eleven.py:21, cell SHORT_VOICE_D) | row E1, daily (toolwatch.probe_george); before every Short (toolwatch.voice_lost) | nothing, by his rule: the Short waits (shorts2.py:67) | one card with the one thing to do | nothing replaces George, by his rule: the Shorts wait until he answers |
| ElevenLabs music `elevenlabs/music/v2.5`, effects `elevenlabs/sound-effects/v3` | the bought bed, rise and hit of a Short with scenes (eleven.py:22-23, shortab.py:942) | row E2, weekly | the bed made by code (shortab.py:936) | nothing (a line in the log) | a newer version of the music is tried by nobody (the code's own bed is there) |
| Clip sound `fal-ai/mmaudio-v2` | a clip's own sound (clipsound.py:38, core.py:1613) | row E2, weekly | the sound made by code | one line a month (eleven.missed) | - |
| fal's platform and queue | everything above but Google's (samplekinds.py:25, media.py:9, scout.py:5) | the weekly scout (row F4) | none | "3 in a row failed" | - |
| fal's money | pictures, clips, voice, sound | row M2, daily; every refusal of a picture, clip or voice (steward.tell_account); the tick starts nothing while it is empty (steward.fal_ready) | none: he pays; it goes on by itself within an hour of it | one card: put money on fal | the look at the balance needs the key's right billing:usage:read; without it the first sign is the first refused order |
| Google's money and its monthly cap | pictures, judge, look | desk/mends-22dec point 4 | none: he raises it | there: one card | not on this branch |
| Claude (Anthropic API) | writing and one judge (models.py:7, :543) | rows G1, G3a, V1, V2, V3, P1 | Google's models take over (models.py) | a recharge card | - |
| Gemini text and video | jury, stranger, film judge, looks (models.py:9, :700) | rows G1b, V4, P2 | a successor by desk/models-22dec | its cards | - |
| Word times: `facebook/wav2vec2-base-960h` from Hugging Face, torch, transformers | when a word stands (tts_gemini.py:209) | row D1, weekly (the download address) | ElevenLabs' own time marks, then sound energy (tts_gemini.py:270) | nothing | - |
| ffmpeg, espeak-ng, DejaVu font (Ubuntu) | drawing the film (.github/actions/ffmpeg/action.yml) | the step says it (exit code) | the second mirror, same file | a failed run | R1: desk/safechange-22dec |
| Fonts Anton and Inter from github.com/google/fonts | the words on the picture (special.yml:114-115, shortab.py:33) | row D1, weekly; check short_type fails the Short | GitHub's own cache fonts-v1; no second address | a Short held for its letters | no second address: a lost one is told while GitHub's copy still works |
| Python packages, torch from download.pytorch.org | special.yml:123-124, requirements.txt | R2; the two download hosts: row D1 | the version limits | a failed run | R2: desk/safechange-22dec |

## B. Without these nothing goes public or he hears nothing
| Tool | What for (file:line) | Who notices | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| YouTube Data API v3 | upload, read-back, comments (publish.py:9-10, :318) | rows V6, P3, Q1 | none | the Short waits, a card | - |
| Instagram and Facebook (Graph v24.0) | the same Short there (publish.py:14, :937, :999) | rows V8, P4, K3 | YouTube goes on alone | cards of the book | - |
| Google Drive v3 and drive.usercontent.google.com | the finished file waits there; Instagram and Facebook fetch it by link (publish.py:787-803, :822) | row V11, weekly | the file sent directly (publish.py:937, :864) | a failed release | - |
| Google sign-in | YouTube, Sheets, Drive, Gmail (core.py:42) | row K1 | none | a card | - |
| Google Sheets v4 | the whole store (core.py:296) | row V10, daily | none | a WhatsApp without Google | - |
| Gmail v1 | his e-mails (publish.py:1042) | row V12, weekly | WhatsApp and the dashboard | nothing: mails just stop | - |
| WhatsApp (Graph) | his cards (wa.py:64, :144, :606) | rows V9, K2; what a message costs: row O3 | e-mail, dashboard | an e-mail | - |
| Cloudflare Worker and KV | dashboard, his taps, the second clock (dash.py:728, :894; mission_control/worker.js:111) | row V14 | e-mail and WhatsApp | "Reading is old" | the alarm outside: desk/outside-22dec |
| Google fonts in the dashboard (fonts.googleapis.com, fonts.gstatic.com) | letters of his page (mission_control/worker.js:208) | row D1 (named there) | the phone's own letters | other letters | cosmetic |
| GitHub: machines, REST API, actions | every run (builds.py:7, machine_time.py:27, manage.py:322; 7 kinds of actions in .github/workflows: checkout v6, setup-python v6, cache v5, upload-artifact v6, download-artifact v7, setup-node v5, anthropics/claude-code-action v1) | row V13, weekly; its minute price: row C1 | none | failed runs | R1: desk/safechange-22dec |

## C. It learns, plans and finds with these; a death costs no film
| Tool | What for (file:line) | Who notices | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| YouTube Analytics v2 | who stayed, who swiped (brain.py:268, publish.py:497, hours.py:51, lifetime.py:54, manage.py:2011) | row V7, weekly | public views (breakout.py:109) | a card | - |
| YouTube Reporting v1 | impressions (reach.py:6) | row V7 | none | nothing | - |
| Google Trends feed | the weekly trend scout (manage.py:875), long videos' research (research.py:88) | row O1, weekly | YouTube's own hits | nothing | - |
| The dollar in rupees | every rupee the money door counts (cell USD_INR = 117, core.py:515; true up to about Rs 95 a dollar) | row O3, weekly: a dearer dollar raises the count that day | - | one line | - |
| What a WhatsApp message costs | the month's WhatsApp money (core.py:1824-1825) | row O3, weekly | the stated ceiling Rs 1 | nothing | only where the key may read Meta's cost numbers |
| fal's list, pages, prices | scout, Steward, makers (scout.py:27, steward.py:255) | rows F1 to F4, C1 | - | cards | the scout reads all four categories; a maker priced by tokens is refused (its page names no price for one piece) |
| artificialanalysis.ai | rank of clip models (scout.py:6) | row O2: the scout says "not read" | arenas on fal's page | nothing | needs a key (AA_API_KEY) that is optional |
| The facts pages (Google, Claude, Meta, Cloudflare, fal) | rule and price changes (core.py:1276, facts_watch.py:21) | row W1 | - | a card | - |

## D. Built, but no Short uses them (long videos are shut, or the switch is off)
Kokoro voice `hexgrad/Kokoro-82M` (voice.py:215; row T2), Google voices (tts_gemini.py:336; rows T1, G5, G6), fal premium picture `fal-ai/flux-pro/v1.1` (core.py:542; row F3), the clip table CLIP_MODELS (core.py:1581; row F1), restyle `decart/lucy-restyle` (core.py:1589; off), NASA and Pexels footage (media.py:435, :454), Stack Exchange (research.py:107; row O2), Instagram carousels (carousel.py:62), the older test workflow bakeoff.yml (by hand).

## E. Packages the code imports
requests, numpy, opencv (cv2), Pillow (PIL), soundfile, cryptography (dash.py:780), torch, transformers, kokoro, huggingface_hub (voice.py:209), skia (tools/l1_trial.py:15, a trial only). All bounded above in the workflows but huggingface_hub, which comes with transformers. Row R2, desk/safechange-22dec.

## F. Only on another branch
Modal (free motion, desk/freemotion-22dec: package modal 1.7.1, two keys, USD 30 of free credit a month). Not in this code, so no row here; the test of point 2 turns red when it is joined without one.

## OPEN after points 1 to 5, in the order of harm
1. George has no stand-in, by his rule: if ElevenLabs or fal drops him, every Short waits for his answer to one card. 2. fal's balance is seen before it is empty only if his fal key has the right billing:usage:read. 3. R1 and R2 (the machine, the packages): built on desk/safechange-22dec. 4. A new picture maker that is priced by tokens (Google's and OpenAI's on fal) is never tested: no page names its price for one picture. 5. Fonts have one address. 6. Modal: its branch must bring a row, or the test of point 2 is red. 7. A dated price step of the future that is not typed yet is counted at most 52 days late (45 days and the next weekly look).

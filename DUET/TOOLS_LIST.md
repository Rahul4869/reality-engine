# TOOLS LIST: every outside thing the pipeline calls or loads, read from the code (22 Dec 2026)
Read on desk/forever-22dec at 0f58106e by a scan of every web address, web call, import, workflow step and model id. CHECKED = I read the line. Paths are whatifs/ unless named.
"Who notices" = a watch or a guard that runs by itself TODAY. OPEN = what is missing today; the last column is brought up to date by points 2 to 5.
Corrections to the papers: (1) ElevenLabs is NOT an account of his: it is bought through fal, by the character (eleven.py:21, samplekinds.py:19). There is no plan, no characters left, no key of its own; "out of characters" is fal's money. (2) No sound file is downloaded: textures and hits are made by code (sound.py, shortab.py:936). (3) Modal is only on desk/freemotion-22dec.

## A. Without these no Short is made
| Tool | What for (file:line) | Who notices when it changes or dies | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| Google picture, `gemini-nano-banana-3` | every picture with the man and, in December, the others (samplekinds.py:12, :26; anim.py:137) | makers.look before each Short and weekly (makers.py:117) | the picture model of role gem_image (makers.py:12) | one card "another maker takes over" | its price: Google has no list; read by nobody after December |
| fal picture, `fal-ai/flux/schnell` | pictures without him from January (samplekinds.py:13) | the same | Google's picture | the same | - |
| fal clip, `heygen/heygen-video/image-to-video` | the moving clip (samplekinds.py:14, cell SHORT_CLIP_KIND) | the same + the Steward's page look (steward.py:285) | the cheapest clip kind that fits (makers.py:37) | the same | nobody looks whether the STAND-INS (rows below) still live |
| fal clips, `minimax/h3-max/reference-to-video`, `minimax/h3-max-turbo/image-to-video` | stand-ins (samplekinds.py:15-17) | nobody until they are needed | each other | a card with no maker left | not watched |
| Google clip, `gemini-omni-1.2-flash` | stand-in (samplekinds.py:18) | nobody until needed | the fal clips | as above | not watched |
| ElevenLabs v4 on fal, voice George | the only voice of a Short (samplekinds.py:19, eleven.py:21, cell SHORT_VOICE_D) | nobody: the version is read only when a line is spoken (eleven.py:107) | nothing, by his rule: the Short waits (shorts2.py:67) | "Nothing for you to do" after 5 tries | no row in the book; George's name on fal's list is asked by nobody; the card names no step of his |
| ElevenLabs music `elevenlabs/music/v2.5`, effects `elevenlabs/sound-effects/v3` | the bought bed, rise and hit of a Short with scenes (eleven.py:22-23, shortab.py:942) | nobody | the bed made by code (shortab.py:936) | nothing (a line in the log) | not watched; a newer version is tried by nobody |
| Clip sound `fal-ai/mmaudio-v2` | a clip's own sound (clipsound.py:38, core.py:1613) | nobody | the sound made by code | one line a month (eleven.missed) | not watched |
| fal's platform and queue | everything above but Google's (samplekinds.py:25, media.py:9, scout.py:5) | the weekly scout (row F4) | none | "3 in a row failed" | - |
| fal's money | pictures, clips, voice, sound | only our own count from the cell FAL_FUNDED_USD (governor.py:1226) | none: he pays | a recharge card, but ONLY when an older caller meets it (media.py:21); a form-D picture or clip refused for money tells nobody (sellers.py:66) | the gap at sellers.py; fal shows the balance to a key with the right "billing:usage:read" (fal.ai/docs, read today): asked by nobody |
| Google's money and its monthly cap | pictures, judge, look | desk/mends-22dec point 4 | none: he raises it | there: one card | not on this branch |
| Claude (Anthropic API) | writing and one judge (models.py:7, :543) | rows G1, G3a, V1, V2, V3, P1 | Google's models take over (models.py) | a recharge card | - |
| Gemini text and video | jury, stranger, film judge, looks (models.py:9, :700) | rows G1b, V4, P2 | a successor by desk/models-22dec | its cards | - |
| Word times: `facebook/wav2vec2-base-960h` from Hugging Face, torch, transformers | when a word stands (tts_gemini.py:209) | nobody | ElevenLabs' own time marks, then sound energy (tts_gemini.py:270) | nothing | the download address is not watched |
| ffmpeg, espeak-ng, DejaVu font (Ubuntu) | drawing the film (.github/actions/ffmpeg/action.yml) | the step says it (exit code) | the second mirror, same file | a failed run | R1: desk/safechange-22dec |
| Fonts Anton and Inter from github.com/google/fonts | the words on the picture (special.yml:114-115, shortab.py:33) | check short_type fails the Short (core.py:1483) | GitHub's own cache fonts-v1; no second address | a Short held for its letters | the two addresses are asked by nobody |
| Python packages, torch from download.pytorch.org | special.yml:123-124, requirements.txt | R2 | the version limits | a failed run | R2: desk/safechange-22dec; the two download hosts are not in the book |

## B. Without these nothing goes public or he hears nothing
| Tool | What for (file:line) | Who notices | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| YouTube Data API v3 | upload, read-back, comments (publish.py:9-10, :318) | rows V6, P3, Q1 | none | the Short waits, a card | - |
| Instagram and Facebook (Graph v24.0) | the same Short there (publish.py:14, :937, :999) | rows V8, P4, K3 | YouTube goes on alone | cards of the book | - |
| Google Drive v3 and drive.usercontent.google.com | the finished file waits there; Instagram and Facebook fetch it by link (publish.py:787-803, :822) | only its free space, inside a pre-flight (preflight.py:63) | the file sent directly (publish.py:937, :864) | a failed release | row V11 is watched by nobody |
| Google sign-in | YouTube, Sheets, Drive, Gmail (core.py:42) | row K1 | none | a card | - |
| Google Sheets v4 | the whole store (core.py:296) | row V10, daily | none | a WhatsApp without Google | - |
| Gmail v1 | his e-mails (publish.py:1042) | nobody | WhatsApp and the dashboard | nothing: mails just stop | row V12 is watched by nobody |
| WhatsApp (Graph) | his cards (wa.py:64, :144, :606) | rows V9, K2 | e-mail, dashboard | an e-mail | what a message costs is a typed ceiling (core.py:1824) |
| Cloudflare Worker and KV | dashboard, his taps, the second clock (dash.py:728, :894; mission_control/worker.js:111) | row V14 | e-mail and WhatsApp | "Reading is old" | the alarm outside: desk/outside-22dec |
| Google fonts in the dashboard (fonts.googleapis.com, fonts.gstatic.com) | letters of his page (mission_control/worker.js:208) | nobody | the phone's own letters | other letters | cosmetic; not in the book |
| GitHub: machines, REST API, actions | every run (builds.py:7, machine_time.py:27, manage.py:322; 7 kinds of actions in .github/workflows: checkout v6, setup-python v6, cache v5, upload-artifact v6, download-artifact v7, setup-node v5, anthropics/claude-code-action v1) | nobody | none | failed runs | row V13 is watched by nobody |

## C. It learns, plans and finds with these; a death costs no film
| Tool | What for (file:line) | Who notices | What replaces it | What he sees | OPEN |
|---|---|---|---|---|---|
| YouTube Analytics v2 | who stayed, who swiped (brain.py:268, publish.py:497, hours.py:51, lifetime.py:54, manage.py:2011) | the change-log page only (core.py:1276) | public views (breakout.py:109) | nothing: the learner sees 0 rows | row V7 is watched by nobody |
| YouTube Reporting v1 | impressions (reach.py:6) | the same | none | nothing | the same row |
| Google Trends feed | the weekly trend scout (manage.py:875), long videos' research (research.py:88) | a warning in the log | YouTube's own hits | nothing | row O1 is watched by nobody |
| The dollar in rupees | every rupee the money door counts (cell USD_INR = 117, core.py:515; true up to about Rs 95 a dollar) | nobody | - | the count drifts below the bill | row O3 is watched by nobody |
| What a WhatsApp message costs | the month's WhatsApp money (core.py:1824-1825) | nobody | the stated ceiling Rs 1 | nothing | row O3 |
| fal's list, pages, prices | scout, Steward, makers (scout.py:27, steward.py:255) | rows F1 to F4 | - | cards | the scout reads one category only (core.py:1339) |
| artificialanalysis.ai | rank of clip models (scout.py:6) | row O2: the scout says "not read" | arenas on fal's page | nothing | needs a key (AA_API_KEY) that is optional |
| The facts pages (Google, Claude, Meta, Cloudflare, fal) | rule and price changes (core.py:1276, facts_watch.py:21) | row W1 | - | a card | - |

## D. Built, but no Short uses them (long videos are shut, or the switch is off)
Kokoro voice `hexgrad/Kokoro-82M` (voice.py:215; row T2), Google voices (tts_gemini.py:336; rows T1, G5, G6), fal premium picture `fal-ai/flux-pro/v1.1` (core.py:542; row F3), the clip table CLIP_MODELS (core.py:1581; row F1), restyle `decart/lucy-restyle` (core.py:1589; off), NASA and Pexels footage (media.py:435, :454), Stack Exchange (research.py:107; row O2), Instagram carousels (carousel.py:62), the older test workflow bakeoff.yml (by hand).

## E. Packages the code imports
requests, numpy, opencv (cv2), Pillow (PIL), soundfile, cryptography (dash.py:780), torch, transformers, kokoro, huggingface_hub (voice.py:209), skia (tools/l1_trial.py:15, a trial only). All bounded above in the workflows but huggingface_hub, which comes with transformers. Row R2, desk/safechange-22dec.

## F. Only on another branch
Modal (free motion, desk/freemotion-22dec: package modal 1.7.1, two keys, USD 30 of free credit a month). Not in this code, so no row here; the test of point 2 turns red when it is joined without one.

## OPEN today, in the order of harm
1. George's voice: no watch, no step for him. 2. fal's empty balance met by a Short's picture or clip tells nobody. 3. The dollar: the money count runs below the bill once a dollar costs more than about Rs 95. 4. Stand-in makers nobody checks. 5. V13, V11, V12, V7, O1. 6. Fonts and download addresses. 7. Better pictures and voices are never found. 8. Prices carry their date only in words.

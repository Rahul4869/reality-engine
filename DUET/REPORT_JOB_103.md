# REPORT JOB 103 - the blow on a phone speaker, deep voices, the same man (branch duet/job103-phone)

Built whole, on duet/job98-small-stops (the last finished job of list A) with duet/job93-buildup cherry-picked in (-x, three commits).
No pull request (the desk opens it). Nothing merged, no paid run, nothing bought, no money cell, the voice itself unchanged but a deep line's middle.

## What changed (file:line)
- whatifs/phonesound.py (new). :42 `phone_loss` (loudest 0.2 s near the hit, whole and with nothing under 350 Hz); :64 `blows` (PART A): a hit that
  loses more than PHONE_BLOW_DB gets a body of 200-1,500 Hz from our own recording of that sound (else our `thud`), once, never within 0.05 s of a
  spoken word; measured again, the better mix stays; numbers per hit. :98 `deep_lines` (PART C): a line not the narrator's, more than 6 dB under his
  nearest line with nothing under 350 Hz, is lifted at 1-3 kHz in 0.5 dB steps up to 5 dB, its whole level put back exactly. :135 `voice_measure`,
  :150 `steps`, :161 `same_man` (PART B): middle pitch, pitch spread, words a minute without pauses, loudness; a step in 2 of 4 against the middle of
  the first three films = ONE card (once per film); under three films only kept. Never a stop.
- whatifs/comicfilm.py:1694 `_same_man`; :1718-1719 before the mix the narrator is measured, then deep lines lifted on voice.wav; :1730 after
  AB.master the blows of a painted or staged film (SO.LAST blows that are deep, great or alone, Job 93's builds lead into them) on mix.wav.
  Rows on the film's paper: phone_blows, deep_lines, voice_measure, voice_steps. Scene Shorts and Reels cut their sound from film.mp4
  (scenecut.py:2099), so they carry the same body and lift; they are not measured again on their own.
- core.py:2504-2507 PHONE_BLOW_ON TRUE, PHONE_BLOW_DB 10, DEEP_VOICE_ON TRUE, VOICE_SAME_ON TRUE; standards.json signs; decided_no_trace.json the
  three switches; conftest: older tests see them off; ENFORCEMENT_MATRIX one row; SYSTEM.md regenerated (one line).

## Red and green
- tests/test_phonevoice_1jan.py, 11 tests: all RED on a git-archive copy of the base (no phonesound), all GREEN here: a 60 Hz thump gets a body
  (loss 14+ dB to under 10), a full hit and a hit under a word are left byte for byte, minute nine like minute one, a voice a third higher and
  faster gives one card, two films none, a line 11 dB under is lifted (level within 1 dB, narrator untouched), 4 dB under untouched, off = no
  phonesound call and voice.wav byte for byte, on = rows on the paper through the real sound().
- Older tests: 120 files that touch the film's sound, the stage and the Shorts, on the base and here (WI_FAKE): the same 324 fail on both
  (no opencv or time-machine here), none new. Plan guard GREEN.

## One made 9-minute film (NOT a real one; our own recordings, deep thuds cut under 120 Hz like the desk's blows), before -> after on a phone
| s | sound | whole dB | phone dB | loss | after | | s | line | gap | lift | after |
| 30 | thud | -25.4 | -40.2 | 14.8 | 9.3 body | | 60 | Giant | 11.0 | 5.0 | 7.6 |
| 95 | car_crash | -15.0 | -17.7 | 2.7 | left | | 200 | God | 9.0 | 4.5 | 6.0 |
| 170 | table_bang | -13.9 | -14.7 | 0.8 | left | | 320 | Boy | 2.1 | 0 | 2.1 |
| 250 | ladder_hit | -21.1 | -21.2 | 0.1 | left | | 500 | Giant | 12.0 | 5.0 | 8.5 |
| 330 / 410 / 520 | thud_soft / thud / thud | -31.1 / -25.4 / -25.4 | | 8.9 / 14.7 / 14.7 | left / 9.3 / 9.3 | | | | | |

## NOT proven without a real film
- The body brings a blow to about 9 dB of loss, not the 6 dB it aims at; the desk's blows (28-31 dB lost) were not measured here.
- That the hit stays the loudest thing on the phone and its rubble under it: not measured. A line 11-12 dB under ends 7.6-8.5 dB under (5 dB at most).
- The narrator measure on real paid voices, and whether one card per film is enough for a voice model that changed for good.

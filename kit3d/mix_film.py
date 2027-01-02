"""python mix_film.py CUES.json VOICE.wav OUT.wav [--report R.json] [--alone SOUND.wav]
CUES.json: {"seconds": 31.3, "cues": [{t, deed | sound, len, place, pan, dist, strength, more}], "stretches": [{a, b, place, wind}]}, as sound_paper.py writes it."""
import json
import sys

import numpy as np
import soundfile as sf

import sounds as S
import sounds_fm as FM

A = sys.argv[1:]


def opt(n):
    return A[A.index(n) + 1] if n in A else None


c = json.load(open(A[0], encoding='utf-8'))
voice, sr = sf.read(A[1], always_2d=True, dtype='float32')
if sr != S.SR:
    sys.exit('the voice must come with %d points a second, this one has %d' % (S.SR, sr))
if voice.shape[1] == 1:
    voice = np.repeat(voice, 2, 1)
top = float(np.abs(voice).max())
if top > 0.5:
    voice = voice * (0.5 / top)  # a voice that is already at the ceiling: everything is laid lower, the encoder lifts the whole again
sec = c.get('seconds') or len(voice) / sr
wind, deeds, log, dumb = S.film(c['cues'], c['stretches'], sec, c.get('seed', 5))
mix, rep = S.lay(voice, wind, deeds)
mix, rep['fm'] = FM.finish(mix, voice, c['cues'])
if np.abs(mix).max() > 0.99:
    mix = mix * (0.99 / np.abs(mix).max())
rep.update(sounds=len(log), unknown=dumb, pressed_down_by_a_word=S.covered(voice, log))
sf.write(A[2], mix, sr, subtype='PCM_16')
if opt('--alone'):
    a = mix.copy()
    a[:len(voice)] -= voice[:len(a)]
    sf.write(opt('--alone'), a, sr, subtype='PCM_16')
if opt('--report'):
    json.dump(rep, open(opt('--report'), 'w', newline='\n'), indent=1)
print(json.dumps(rep))
if rep['closest_under_voice_db'] is not None and rep['closest_under_voice_db'] < S.UNDER - .05:
    sys.exit('RED: a sound comes nearer to the voice than %g decibels' % S.UNDER)

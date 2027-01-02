"""From the 3D player's list of deeds to the sound list: side, distance, length and the place as the ear has it (started by whatifs/kit3d.py own_sounds). See docs/CURRENT/SYSTEM.md."""
# From the player's list to the sound list. python sound_paper.py CUES.json LISTS.json OUT.json
# CUES.json = [[second, deed, person, x, z, speed, seconds it lasts], ...] as PAPER.md says, or what sound_list.mjs writes: {"seconds", "cues": [those rows], "shots": [{"a", "b", "cam": [[x,y,z],[x,y,z]], "size": metres, "in": place}]}.
# With shots every sound gets its side and distance from where the camera stands, and the wind changes with the place; without them all is heard from the middle of the street.
import json
import math
import sys


def convert(raw, lists):
    raw = raw if isinstance(raw, dict) else {'cues': raw}
    rows, shots = sorted(raw['cues'], key=lambda r: r[0]), raw.get('shots') or []
    end = raw.get('seconds') or (shots[-1]['b'] if shots else rows[-1][0] + 3)
    deeds, slow = lists.get('deeds', {}), lists.get('speeds', {})
    shot = lambda t: next((s for s in shots if s['a'] - 1e-6 <= t < s['b'] - 1e-6), None)
    cues = []
    for i, r in enumerate(rows):
        t, deed, who, x, z, speed, real = (list(r) + [None] * 7)[:7]
        after = next((q[0] for q in rows[i + 1:] if q[2] == who), end)
        pace = slow.get(speed, speed if isinstance(speed, (int, float)) else 1) or 1
        takes = (deeds.get(deed) or {}).get('takes') or 0
        c = dict(t=t, deed=deed, len=round(min(after - t, real or takes * pace) if real or takes else min(after - t, 12), 3))
        if pace != 1:
            c['pace'] = pace
        s = shot(t)
        if s and s.get('cam') and x is not None:
            p, l = s['cam']
            ax, az, bx, bz = l[0] - p[0], l[2] - p[2], x - p[0], z - p[2]
            d, n = math.hypot(bx, bz), math.hypot(ax, az) or 1
            c['dist'] = round(max(.6, min(d, 120) if not s.get('size') else min(120, s['size'] * 1.3 if d < 15 else d)), 1)
            c['pan'] = round(max(-.6, min(.6, (ax * bz - az * bx) / n / max(d, 1) * 1.1)), 2)
        if s:
            c['place'] = where(s, lists.get('places'))
            if (s.get('climate') or {}).get('floor'):
                c['floor'] = s['climate']['floor']
        own = (deeds.get(deed) or {}).get('sound')
        if own:
            c['own'] = own
        kind, _, move = str(deed).partition('.')
        cue = ((lists.get('things', {}).get(kind) or {}).get('cue') or {}).get(move) if move else (deeds.get(deed) or {}).get('cue')
        if cue:
            c['sound'] = cue
        cues.append(c)
    st = [dict(a=s['a'], b=s['b'], place=where(s, lists.get('places')), **({'via': s['via']} if s.get('via') else {})) for s in shots] or [dict(a=0, b=end, place='street')]
    st[0]['a'], st[-1]['b'] = 0, end
    return dict(seconds=end, cues=cues, stretches=st)


STREETS = ('', 'ice_street', 'road')      # the two winter streets the kit began with
BEDS = ('room', 'hall', 'forest', 'sea', 'city', 'desert', 'cave', 'ship', 'stadium', 'kitchen', 'rain', 'crowd', 'fire', 'traffic')


def where(s, places=None):
    """the place as the ear has it: the bed the place names; on the winter streets a word from the paper, else from where the camera stands; any other place is its own room, unknown = a quiet room"""
    pl = str(s.get('in') or '')
    bed = (((places or {}).get(pl) or {}).get('sound') or {}).get('bed') or (pl if pl in BEDS else None)
    if bed:
        return bed if bed in BEDS else 'room'
    if (s.get('climate') or {}).get('cold') is False:
        return 'window'                                  # a warm place: a room's quiet air, not the wind of the ice
    w = str(s.get('in') or '') + ' ' + str(s.get('at') or '')
    for k, v in (('scope', 'scope'), ('boat.inside', 'boat'), ('inside_boat', 'boat'), ('in_boat', 'boat'), ('boat.seat', 'boat'), ('boat.lie', 'boat'), ('sill', 'window'), ('window', 'window'), ('room', 'window')):
        if k in w:
            return v
    if pl not in STREETS:
        return next((b for b in BEDS if b in pl), 'room')
    if s.get('cam'):
        (x, y, z), (lx, ly, lz) = s['cam']
        if y > 8 and math.dist((x, y, z), (lx, ly, lz)) < 6:
            return 'window'
        if abs(x) > 45 and y < 2.6:
            return 'behind_kerb'
    return 'street'


if __name__ == '__main__':
    o = convert(json.load(open(sys.argv[1], encoding='utf-8')), json.load(open(sys.argv[2], encoding='utf-8')))
    json.dump(o, open(sys.argv[3], 'w', newline='\n', encoding='ascii'), indent=0)
    print(len(o['cues']), 'deeds', len(o['stretches']), 'stretches', o['seconds'], 'seconds')

"""Reads a scene paper of our own 3D kit before anything is drawn and says in plain words what its writer must mend (started by whatifs/kit3d.py). See docs/CURRENT/SYSTEM.md."""
# CHECK: reads a paper before anything is drawn and says in plain words what the writer must mend.
#   python check.py PAPER.json WORDS.json          refusals (exit 1) and notes        python check.py --names PLACE     the lists for the director's order
# From code: check(paper, words, lists) -> (refusals, notes). The same clock as player.js: words of the voice, "+0.3" after the cut.
import difflib, json, math, os, re, shutil, subprocess, sys, tempfile
MAXSHOT, IDLE, SAME, WISH = 4.6, 2.0, (3, 10), 250          # seconds, seconds, (how often, within how many shots), characters
RUN, SLIDE = 5.7, 5.2                                        # metres a second; metres he slides after he is hit
DEFAULT = {'walk': 1.3, 'walk_open_hands': 0.9, 'crawl': 0.55, 'scramble': 2.6, 'run': RUN, 'push_boat': 1.8}
TOP = {'title', 'old', 'place', 'cast', 'groups', 'things', 'shots', 'grown', 'climate'}; SHOT = {'n', 'from', 'to', 'who', 'cam', 'leap', 'things', 'light', 'in', 'via'}; AIR = ('float', 'hang', 'swim', 'fall'); BUILT = ('is', 'age', 'build', 'hair', 'beard', 'skin', 'wear', 'eyes', 'lips', 'brow', 'glasses', 'tall', 'head', 'face', 'hide', 'wrinkles', 'stoop', 'worn'); WHO = {'at', 'as', 'do', 'look', 'face', 'scale', 'lift', 'says'}; CAM = {'move', 'on', 'size', 'side', 'high', 'tally', 'at', 'rise', 'carry'}; THING = {'is', 'of', 'on', 'at', 'since', 'until', 'n', 'yaw', 'lying', 'scale', 'lift'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', str(s).lower()); ls = lambda v: v if isinstance(v, list) else [v]; num = lambda v, k: v[min(k, len(v) - 1)] if isinstance(v, list) else v
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soften import _grown, soften  # noqa: E402

class NoWord(Exception): pass

def check(P, WORDS, L):
    great_at = []
    E, N = [], []; WT = [(w[0], x) for w in WORDS for x in map(norm, re.split(r'[\s-]+', str(w[1]))) if x]
    near = lambda n, pool: (lambda c: ' Do you mean "%s"?' % c[0] if c else ' There is: %s.' % ', '.join(list(pool)[:14]))(difflib.get_close_matches(str(n), list(pool), 1, 0.6))
    def when(x, base, frm):
        m = re.match(r'^(.*?)\s*([+-]\d*\.?\d+)?$', str(x).strip()); ph = [q for q in map(norm, re.split(r'[\s-]+', m[1])) if q]; d = float(m[2] or 0)
        if not ph: return base + d
        for i in range(len(WT) - len(ph) + 1):
            if WT[i][0] + d > frm and all(WT[i + j][1] == q for j, q in enumerate(ph)): return WT[i][0] + d
        raise NoWord('the words "%s" are not spoken after second %.1f. Take words as they stand in the text.' % (m[1], max(frm, 0)))
    def name(kind, n, pool, where):
        if n in pool: return True
        E.append('%s: there is no %s "%s".%s' % (where, kind, n, near(n, pool))); return False
    keys = lambda o, ok, where: [E.append('%s: "%s" is not a key here. Allowed: %s.' % (where, k, ', '.join(sorted(ok)))) for k in o if k not in ok]
    # ---- the head
    L = _grown(P, L); keys(P, TOP, 'the head'); places = L['places']      # the places and things this paper grew count
    if P.get('place') not in places: E.append('the head: there is no place "%s".%s' % (P.get('place'), near(P.get('place'), places))); return E, N
    groups, things, cast = P.get('groups', {}), P.get('things', {}), P.get('cast', {}); mem = lambda n: groups.get(n, [n]); DE = L['deeds']
    for c, v in cast.items():
        lk = v.get('look', {}); ok = [*L['looks'], *BUILT] if 'is' in lk else L['looks']      # "is" = a person made from words (people.js)
        if 'is' in lk and lk['is'] not in ('man', 'woman', 'boy', 'girl'): E.append('cast %s: "is" is man, woman, boy or girl.' % c)
        for k in lk:
            if k not in ok: E.append('cast %s: "%s" is not a look.%s' % (c, k, near(k, ok)))
    for n, t in things.items():
        keys(t, THING, 'thing ' + n); name('thing', t.get('is'), L['things'], 'thing ' + n)
        at = -1e9      # "until" is looked for after "since", as the player does
        for k in ('since', 'until'):
            if k in t:
                try: at = when(t[k], max(0, at), max(-1, at))
                except NoWord as e: E.append('thing %s: %s' % (n, e))
    # ---- the clock
    S, t = [], 0.0
    if not P.get('shots'): return E + ['the paper has no shots.'], N
    for i, s in enumerate(P['shots']):
        nm = 'shot %d%s ("%s")' % (i + 1, ' %s' % s['n'] if 'n' in s else '', s.get('from', '')); keys(s, SHOT, nm); a = 0.0
        if i:
            try: a = when(s.get('from', ''), t, t + 0.05)
            except NoWord as e: E.append('%s: %s' % (nm, e)); a = t + 3
            if a <= t + 1e-6: E.append('%s: begins before or with the shot before it.' % nm); a = t + 1
            S[-1]['b'] = a
        S.append(dict(s=s, a=a, nm=nm, pl=s.get('in', P['place']), act=[], pos={})); t = a
    z = S[-1]
    try: z['b'] = when(z['s']['to'], t, t + 0.05) if 'to' in z['s'] else WT[-1][0] + 0.8
    except NoWord as e: E.append('%s: %s' % (z['nm'], e)); z['b'] = t + 2
    for s in S:
        d = s['b'] - s['a']
        if d > MAXSHOT + 1e-6: E.append('%s: lasts %.1f s, longer than %.1f s. Cut it in two and show something new.' % (s['nm'], d, MAXSHOT))
        if d < 0.3: N.append('%s: lasts only %.2f s.' % (s['nm'], d))
        c = len(json.dumps(s['s'], separators=(',', ':')));
        if c > WISH * 1.6: N.append('%s: %d characters, aim at %d.' % (s['nm'], c, WISH))
    people = {m for s in S for k in s['s'].get('who', {}) for m in mem(k)}; known = people | set(groups) | set(things)
    spots = lambda pl: places.get(pl, {}).get('spots', {})
    def target(n, pl, t):           # where a name is at second t, in metres; None = somewhere we do not know
        if n in spots(pl): return spots(pl)[n]['at']
        if n in people and n in now: return where(now[n], t)
        if n in things and things[n].get('at') in spots(pl): return spots(pl)[things[n]['at']]['at']
        v = places[pl].get('views', {}).get(n); return v['at'] if isinstance(v, dict) else None
    def where(p, t):                # a person under way is somewhere between
        if p.get('go'):
            g = p['go']; d = math.hypot(g['to'][0] - g['fr'][0], g['to'][2] - g['fr'][2]); k = min(1, max(0, t - g['t']) * g['v'] / d) if d else 1
            if p.get('fix') is not None and t >= p['fix']: k = min(1, (p['fix'] - g['t']) * g['v'] / d) if d else 1
            return [g['fr'][j] + (g['to'][j] - g['fr'][j]) * k for j in range(3)]
        return p['at']
    now, last, pics = {}, {}, []
    for i, s in enumerate(S):
        o, nm, pl, a, b = s['s'], s['nm'], s['pl'], s['a'], s['b']
        if pl not in places: E.append('%s: there is no place "%s".%s' % (nm, pl, near(pl, places))); continue
        W = o.get('who', {}); seen = [m for k in W for m in mem(k)]; s['seen'] = seen; anyone = lambda n: n in known or str(n).split('.')[0] in known or n in spots(pl) or n in places[pl].get('views', {})
        for k, v in o.get('leap', {}).items():
            name('leap', v, L['leaps'], nm)
            for m in mem(k):
                now.pop(m, None); last.pop(m, None)
                if m not in people: E.append('%s: leap of "%s", who is in no shot.' % (nm, k))
        for k, w in W.items():
            keys(w, WHO, '%s, %s' % (nm, k))
            for m in mem(k):
                w1 = '%s, %s' % (nm, m)
                for q in ([w['face']] if isinstance(w.get('face'), str) else [x[0] for x in w.get('face') or []]) if m == mem(k)[0] else []: name('face', q, L['faces'], w1)
                for line in ls(w.get('says', [])) if m == mem(k)[0] else []:
                    if line is True: s['act'].append((a, b))      # somebody who talks is doing something
                    if isinstance(line, str):
                        try: s['act'].append((when(line, a, a - 0.35), when(line, a, a - 0.35) + 0.4 * len(line.split())))
                        except NoWord as e: E.append('%s: "says" is the line he says, word for word from the story: %s' % (w1, e))
                if 'at' in w:
                    thg = w['at'].split('.')[0] if '.' in str(w['at']) else None; sp = spots(pl).get(w['at'])
                    if thg and thg in things: new = dict(at=target(thg, pl, a) or [0, 0, 0], stance=w.get('as', 'in_boat'), pl=pl, frame=thg)
                    elif not sp: name('spot', w['at'], spots(pl), w1); new = None
                    else:
                        st = w.get('as', sp['fits'][0]); new = dict(at=sp['at'], stance=st, pl=pl, spot=w['at'])
                        if st not in sp['fits'] and st not in AIR: E.append('%s: the spot "%s" does not allow "%s", only: %s.' % (w1, w['at'], st, ', '.join(sp['fits'])))
                    if m in now and new:
                        q = where(now[m], a); d = math.dist(q, new['at']) if q and not now[m].get('frame') else 0
                        if d > 0.7 or now[m]['pl'] != pl: E.append('%s: stands at "%s" without a leap, but his last deed left him %s. Let him go there by a deed, or write "leap":{"%s":"later"}.' % (w1, w['at'], 'in another place' if now[m]['pl'] != pl else '%.0f m away' % max(1, d), m))
                        new = None if d <= 0.7 else new
                    if new: now[m] = new; last.pop(m, None)
                elif m in now and now[m]['pl'] != pl: E.append('%s: was last in the place "%s". Write "leap" and "at".' % (w1, now[m]['pl']))
                if m not in now and not any('at' in W[q] for q in W if q != k and m in mem(q)): E.append('%s: you never said where %s is. Write "at" with a spot.' % (w1, m)); now[m] = dict(at=None, stance=None, pl=pl)
                for lk in ([[w['look'], '+0.15']] if isinstance(w.get('look'), str) else w.get('look', [])):
                    if lk[0] not in ('camera', 'ahead') and not anyone(lk[0]): E.append('%s: looks at "%s", but there is nobody and nothing called "%s".%s' % (w1, lk[0], lk[0], near(lk[0], known | set(spots(pl)))))
                    try:
                        t = when(lk[1], a, a - 0.35)
                        if t > b: E.append('%s: the look at "%s" begins after this shot has ended (%.1f s later).' % (w1, lk[0], t - b))
                        s['act'].append((t, t + 0.5))
                    except NoWord as e: E.append('%s: %s' % (w1, e))
        # ---- deeds, in the order of time
        D = []
        for k, w in W.items():
            for d in w.get('do', []):
                for m in mem(k):
                    try: D.append((when(d[1] if len(d) > 1 else '+0', a, a - 0.35) if str(d[1] if len(d) > 1 else '+0').strip()[:1] not in '+-' else a + float(d[1] if len(d) > 1 else 0), m, d))
                    except NoWord as e: E.append('%s, %s, %s: %s' % (nm, m, d[0], e))
        for t, m, d in sorted(D, key=lambda x: x[0]):
            w1 = '%s, %s' % (nm, m)
            if not name('deed', d[0], DE, w1): continue
            f = DE[d[0]]; p = now[m]; tg = d[2] if len(d) > 2 and d[2] else None; sp = L['speeds'].get(d[3], 1) if len(d) > 3 else 1
            if len(d) > 3: name('speed', d[3], L['speeds'], w1)
            if t > b: E.append('%s: "%s" begins after this shot has ended (%.1f s later).' % (w1, d[0], t - b))
            if t < a - 1.5: N.append('%s: "%s" begins %.1f s before the cut.' % (w1, d[0], a - t))
            if f.get('by'): N.append('%s: "%s" is still to come (not built).' % (w1, d[0]))
            need = f['least'] * sp; was = last.get(m)
            if was and t < was['t'] + was['need'] * 0.6 - 0.01 and was['d'] != 'run': E.append('%s: "%s" needs %.1f s, but "%s" begins after %.1f s. Begin it later or leave one out.' % (w1, was['d'], was['need'], d[0], t - was['t']))
            if p.get('go') and not (was and d[0] in ('fall_shot',)): p['at'] = where(p, t); p.pop('go')
            if p['stance'] and p['stance'] not in f['from']:
                if not (p['stance'] == 'stand' and 'run' in f['from'] and was and was['d'] in ('run', 'push_boat')): E.append('%s: he is %s and cannot "%s" from there, only from: %s.' % (w1, {'lie': 'lying', 'stand': 'standing', 'sit': 'sitting', 'kneel': 'kneeling', 'propped': 'half lying', 'aim': 'lying behind the rifle'}.get(p['stance'], 'in the stance ' + p['stance']), d[0], ', '.join(f['from'])))
                elif 0: pass
            if 'run' in f['from'] and 'stand' not in f['from'] and not (was and was['d'] == 'run'): E.append('%s: he stands still and cannot "%s" from there, only while he runs.' % (w1, d[0]))
            kind = f.get('target'); here = where(p, t) if p['at'] or p.get('go') else None; there = None
            if kind and not tg and kind != 'any': E.append('%s: "%s" needs a %s as third word: ["%s","+0.3","..."].' % (w1, d[0], {'spot': 'spot', 'person': 'person', 'thing': 'thing'}[kind], d[0]))
            if tg:
                if not anyone(tg): E.append('%s: "%s" goes to "%s", but there is no spot, person or thing with that name.%s' % (w1, d[0], tg, near(tg, set(spots(pl)) if kind == 'spot' else known))); E[-1] = E[-1].replace('goes to "%s", but there is no spot, person or thing with that name' % tg, 'goes to "%s": there is no %s "%s"' % (tg, kind if kind in ('spot', 'person', 'thing') else 'spot', tg))
                else:
                    if kind == 'thing' and tg not in things: E.append('%s: "%s" needs a thing, "%s" is none.' % (w1, d[0], tg))
                    if kind == 'person' and tg not in people: E.append('%s: "%s" needs a person, "%s" is none.' % (w1, d[0], tg))
                    there = target(tg, pl, t); held = kind == 'thing' and (things.get(tg, {}).get('of') or things.get(tg, {}).get('on'))
                    if held and held != m: N.append('%s: "%s" takes "%s", which belongs to %s.' % (w1, d[0], tg, held))
                    if there and here and f.get('reach') and not held and not p.get('frame'):
                        r = math.hypot(there[0] - here[0], there[2] - here[2])
                        if r > f['reach'] + 0.05: E.append('%s: "%s" to "%s" is %.1f m away, out of reach (%.1f m). Bring him nearer first or take a nearer one.' % (w1, d[0], tg, r, f['reach']))
            if d[0] in ('fire', 'work_bolt', 'load') and not any(x.get('is') == 'rifle' and x.get('of') == m for x in things.values()): E.append('%s: has no rifle. Write in the head "things":{"gun":{"is":"rifle","of":"%s"}}.' % (w1, m))
            # what it leaves behind
            takes = f['takes'] * sp
            if kind == 'spot' and there and here:
                v = DEFAULT.get(d[0], 1.3) / sp; p['go'] = dict(fr=list(here), to=list(there), t=t, v=v); p.pop('fix', None); r = math.hypot(there[0] - here[0], there[2] - here[2]); takes = max(need, r / v)
                if 'at' in W.get(m, {}) and not was and t < a: p['go']['fr'] = [here[j] - (there[j] - here[j]) * min(1, (a - t) * v / max(r, .1)) for j in range(3)]
                p['at'] = list(there)
            if d[0] == 'fall_shot' and p.get('go'): g = p.pop('go'); q = where(dict(go=g), t); r = math.hypot(g['to'][0] - g['fr'][0], g['to'][2] - g['fr'][2]) or 1; p['at'] = [q[j] + (g['to'][j] - g['fr'][j]) / r * SLIDE for j in range(3)]
            if f['to'] != 'same': p['stance'] = f['to']
            if f['to'] == 'in_boat' and tg in things: p['frame'] = tg
            elif f['to'] not in ('same', 'in_boat'): p.pop('frame', None)
            last[m] = dict(d=d[0], t=t, need=need, end=t + takes, shot=i)
            if f.get('partner') and tg in now: last[tg] = dict(d=f['partner'], t=t, need=need, end=t + takes, shot=i)
        for q in seen:
            if q in last and last[q]['end'] > a: s['act'].append((last[q]['t'], last[q]['end']))
        s['act'] += [(t, t + DE[d[0]]['takes']) for t, m, d in D if d[0] in DE]
        for tn, td in o.get('things', {}).items():
            if tn not in things: E.append('%s: there is no thing "%s" in the head of the paper.' % (nm, tn)); continue
            can = L['things'].get(things[tn].get('is'), {}).get('do', [])
            for d in (td if isinstance(td[0], list) else [td]):
                name('deed of the thing %s' % things[tn].get('is'), d[0], can, nm)
                try: t = when(d[1] if len(d) > 1 else '+0', a, a - 0.35); s['act'].append((t, t + 3))
                except NoWord as e: E.append('%s, %s: %s' % (nm, tn, e)); t = a
                try: d[3:] and when(d[3], t, t)
                except NoWord as e: E.append('%s, %s must have arrived: %s' % (nm, tn, e))
                if len(d) > 2 and d[2] and not anyone(d[2]): E.append('%s, %s: there is no spot "%s".%s' % (nm, tn, d[2], near(d[2], spots(pl))))
        for l in o.get('light', []):
            name('light', l[0], L['lights'], nm)
            if l[1] not in things: E.append('%s: the light is on "%s", there is no thing with that name.' % (nm, l[1]))
            try: when(l[2] if len(l) > 2 else '+0', a, a - 0.35)
            except NoWord as e: E.append('%s: %s' % (nm, e))
        # ---- where everybody in the picture is, at the cut and before the end
        hit = set()
        for t in (a + 0.05, (a + b) / 2, b - 0.05):
            q = {m: where(now[m], t) for m in set(seen) if now.get(m) and (now[m]['at'] or now[m].get('go')) and not now[m].get('frame')}; ks = sorted(q)
            for x in range(len(ks)):
                for y in range(x + 1, len(ks)):
                    A, B = ks[x], ks[y]
                    if (A, B) in hit or any(last.get(u, {}).get('d') in ('hold_sleeve', 'help_buckle', 'shield', 'pull_in', 'hand_over', 'receive', 'embrace', 'embraced', 'kiss', 'kissed', 'take_hand', 'hold_close', 'lean_kiss', 'let_go') for u in (A, B)): continue
                    if math.dist(q[A], q[B]) < 0.45: hit.add((A, B)); E.append('%s: %s and %s are on the same spot%s. Give one of them another.' % (nm, A, B, ' "%s"' % now[A]['spot'] if now[A].get('spot') and now[A].get('spot') == now[B].get('spot') else ''))
        # ---- the camera
        c = o.get('cam', {}); keys(c, CAM, nm + ', cam'); name('camera move', c.get('move', 'still'), L['cam']['moves'], nm)
        for k, kind in (('size', 'sizes'), ('side', 'sides'), ('high', 'high')):
            if isinstance(c.get(k), list) and len(c[k]) != 2: E.append('%s: "%s" is one name, or two (from, to): %s has %d.' % (nm, k, json.dumps(c[k]), len(c[k])))
            for v in ls(c.get(k, [])): name(k if k != 'high' else 'height', v, L['cam'][kind], nm)
        on = ls(c.get('on', seen[0] if seen else P['place']))
        if c.get('move') in ('travel', 'whip', 'rack') and len(on) < 2: E.append('%s: "%s" needs two to go between: "on":["man","friend"].' % (nm, c.get('move')))
        if c.get('move') in ('dive', 'crash', 'whip', 'round', 'loom', 'reveal', 'leave'):
            great = [(x, m) for x, m in great_at if x > a - 60]
            if len(great) >= 3 or great_at and (a - great_at[-1][0] < 10 or great_at[-1][1] == c['move']): N.append('%s: a great camera move (%s) too soon or twice in a row (three a minute, ten seconds apart, never the same one again): it is filmed calm.' % (nm, c['move']))
            else: great_at.append((a, c['move']))
        for x in on:
            h, _, part = str(x).partition('.')
            if part and h in people: name('part of a body', part, L['cam']['parts'], nm)
            if not anyone(h) and ('on' in c or seen): E.append('%s: the camera looks at "%s", but there is nobody and nothing called "%s".%s' % (nm, h, h, near(h, known | set(places[pl].get('views', {})))))
            elif (h in people or h in groups) and not set(mem(h)) & set(seen): E.append('%s: the camera looks at %s, who is not in the picture. Write "who":{"%s":{}}.' % (nm, h, h))
            elif h in things and things[h].get('of') and things[h]['of'] not in seen: E.append('%s: the camera looks at %s, but %s, who has it, is not in the picture.' % (nm, h, things[h]['of']))
        pic = (str(on[0]), num(c.get('size', 'waist'), 0), num(c.get('side', 'front_left'), 0), 'top' if num(c.get('high', 'eye'), 0) == 'top' else ''); pics.append(pic)
        if c.get('move') not in ('travel', 'whip') and pics[-SAME[1]:].count(pic) >= SAME[0]: E.append('%s: the same picture (%s, %s, %s) for the %drd time within %d shots. Change the size or the side.' % (nm, *pic[:3], pics[-SAME[1]:].count(pic), SAME[1]))
        # ---- is anybody doing something?
        t, gap = a, (0, a)
        for x, y in sorted(s['act']) + [(b, b)]:
            if x - t > gap[0]: gap = (x - t, t)
            t = max(t, min(y, b))
        if gap[0] > IDLE + 0.05 and c.get('move') != 'travel': E.append('%s: nobody does anything for %.1f s (from second %.1f of the shot). Give somebody a deed or a look there.' % (nm, gap[0], gap[1] - a))
        # ---- a deed that the cut breaks off
        for m, l in last.items():
            if l['shot'] == i and m in seen and b - l['t'] < l['need'] - 0.05:
                nx = S[i + 1]['s'] if i + 1 < len(S) else None; goes = nx and any(m in mem(k) for k in nx.get('who', {})) and not any(m in mem(k) for k in nx.get('leap', {}))
                if not goes: E.append('%s, %s: "%s" needs %.1f s, the shot ends after %.1f s and the next one does not show him. Begin earlier or end the shot later.' % (nm, m, l['d'], l['need'], b - l['t']))
    ab = [x['a'] for x in S]                                      # how hasty the whole is: the film we learn from cuts 26 times a minute
    end = S[-1]['b'] if S else 0
    if len(ab) > 20 and end - ab[0] > 60:
        q = max(ab, key=lambda y: sum(y <= x < y + 60 for x in ab)); m = sum(q <= x < q + 60 for x in ab); all_ = 60 * len(ab) / (end - ab[0])
        if m > 34 or all_ > 34: E.append('from second %.0f on: %d shots in one minute (the whole film %.0f a minute), too hasty to feel anything. Join the shortest with their neighbours: 20 to 32 a minute, never over 34.' % (q, m, all_))
        elif all_ < 20 or all_ > 32: N.append('the film has %.0f shots a minute, aim at 20 to 32.' % all_)
    return E, N

def walked(w):
    """what the walk in numbers saw (node walk.mjs PAPER WORDS OUT.json): bodies in the ground or in the air, cloth in the ground, a camera that does not see the one it looks at, loose pieces"""
    E = []
    for s in w.get('shots', []):
        h = 'shot %s, %s' % (s['n'], s.get('who', '?'))
        if s.get('fault'): E.append('shot %s cannot be walked: %s' % (s['n'], s['fault'])); continue
        if s.get('low', 0) > 4: E.append('%s (%s): the %s is %.0f cm in the ground at second %.1f.' % (h, s.get('deed') or s.get('as'), s.get('part'), s['low'], s.get('at', 0)))
        if s.get('hang', 0) > .3 and s.get('high', 0) > 4: E.append('%s (%s): hangs %.0f cm over the ground for %.1f s.' % (h, s.get('deed') or s.get('as'), s['high'], s['hang']))
        if s.get('hem', 0) > 4: E.append('%s: his coat is %.0f cm in the ground.' % (h, s['hem']))
        if s.get('slip', 0) > 4: E.append('%s (%s): a standing foot slides %.0f cm.' % (h, s.get('deed') or s.get('as'), s['slip']))
    for c in w.get('cam', []):
        if c.get('hidden', 0) > .25: E.append('shot %s: the camera does not see %s, %s is in the way for %.0f%% of the shot. Another side or height.' % (c['n'], c.get('on', 'him'), c.get('by') or 'a thing', 100 * c['hidden']))
    for p in w.get('loose', []): E.append('a loose piece of %s, %s cm large, lies at %s. It belongs to nothing.' % (p['of'], p['cm'], p['at']))
    return E

def seen(paper_file, words_file):
    """The camera walked in numbers before anything is drawn (seen.mjs): the shots whose named person stays hidden. No node, or no stage packages: nothing is said (the camera still steps aside while drawing)."""
    here = os.path.dirname(os.path.abspath(__file__)); node = shutil.which('node')
    if not node or not os.path.isfile(os.path.join(here, '..', 'stage', 'node_modules', 'three', 'build', 'three.module.js')): return [], []
    try: r = subprocess.run([node, os.path.join(here, 'seen.mjs'), os.path.abspath(paper_file), os.path.abspath(words_file)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=200)
    except subprocess.TimeoutExpired: return [], ['the camera walk took too long and was left out']
    bad = [x[5:].strip() for x in r.stdout.splitlines() if x.startswith('MEND ')]
    return bad, [] if r.returncode in (0, 1) and (bad or '0 to mend' in r.stdout) else ['the camera walk did not run: ' + (r.stderr.strip().splitlines() or ['no output'])[-1][:120]]

def names(L, place, todo=False):
    f = lambda n, d: '%s: from %s; %s%s%s; %s%s' % (n, ', '.join(d['from']), '%.1f s' % d['takes'] if d['takes'] else 'as long as the way is', ', at least %.1f' % d['least'] if d['least'] != d['takes'] and d['takes'] else '', '; target a %s%s' % (d['target'], ' within %.1f m' % d['reach'] if d.get('reach') and d['reach'] < 50 else '') if d.get('target') else '', d['say'], ' (TO COME)' if d.get('by') else ''); p = L['places'][place]
    o = ['DEEDS (from which stance, how long, and how near its target must stand; "camera" can be looked at and is never the target of a deed)'] + [f(n, d) for n, d in L['deeds'].items() if todo or not d.get('by')] + ['', 'SPOTS of ' + place + ' (x and z in metres: how far apart two are decides what reaches; who fits there)'] + ['%s: x %.1f, z %.1f; %s' % (n, s['at'][0], s['at'][2], ', '.join(s['fits'])) for n, s in p['spots'].items()] + ['', 'VIEWS: ' + ', '.join(p.get('views', {})), 'FACES: ' + ', '.join(L['faces']), 'THINGS: ' + ', '.join(n + (' (by itself: %s)' % ', '.join(t['do']) if t.get('do') else '') for n, t in L['things'].items() if todo or not t.get('by')), 'SPEEDS: ' + ', '.join(L['speeds'])]
    return '\n'.join(o + ['CAMERA moves: ' + '; '.join('%s = %s' % x for x in L['cam']['moves'].items()), 'sizes: ' + ', '.join(L['cam']['sizes']), 'sides: ' + ', '.join(L['cam']['sides']), 'heights: ' + ', '.join(L['cam']['high']), 'LIGHTS: ' + ', '.join(L['lights'])])

if __name__ == '__main__':
    A = sys.argv[1:]; L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lists.json')))
    if A and A[0] == '--names': print(names(L, A[1], '--all' in A)); sys.exit(0)
    P, told = soften(json.load(open(A[0], encoding='utf-8')), L)      # a name the kit does not know never stops a piece
    for x in told: print(x)
    e, n = check(P, json.load(open(A[1], encoding='utf-8')), L)
    if '--walk' in A: e = e + walked(json.load(open(A[A.index('--walk') + 1], encoding='utf-8')))
    if not e:
        with tempfile.TemporaryDirectory(prefix='kit_') as d:
            f = os.path.join(d, 'paper.json'); json.dump(P, open(f, 'w', encoding='utf-8')); hid, why = seen(f, A[1]); e += hid; n += why
    bad = {}
    for x in e:
        m = re.match(r'shot (\d+)', x)
        if m: bad.setdefault(int(m[1]), []).append(x)
    for k, v in sorted(bad.items()): print('KITSHOT ' + json.dumps({'shot': k, 'why': '; '.join(v)[:300]}))
    for x in e: print('MEND  ' + x)
    for x in n: print('note  ' + x)
    print('%d to mend, %d notes' % (len(e), len(n))); sys.exit(1 if e else 0)

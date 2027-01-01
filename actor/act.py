"""From an order to a scene, nobody touching a joint.
An order = {place, people: {name: {who, x, face}}, deeds: [[second, name, deed, argument]]}; x = 0..1 across the picture. A place card = camera, light, colours, what moves: made once for each painting.
Every deed below works for any of the people, at any spot, facing either way; it asks for no numbers beyond these."""
import numpy as np
from kit import *; from deeds import *; import face as FC
Feel = FC.Feel
WHO = dict(man=man, king=king, girl=girl)
SIDE = lambda s: 1 if s >= 0 else -1
REST = dict(man=dict(che=(3, 4, 2), pel=(0, 0, -2), hip=(-.012, .428, 0), fl=(.075, .055, .05), fr=(-.06, .055, -.03), hl=('c', (.175, .41, .07)), hr=('c', (-.165, .42, .09)), gl=(.55, .2, .3), gr=(.55, .2, .3)),
    girl=dict(che=(4, -3, -2), pel=(0, 0, 2), hip=(.01, .425, 0), fl=(.05, .055, .04), fr=(-.07, .055, -.02), hl=('c', (.20, .44, .10)), hr=('c', (-.20, .44, .08)), gl=(.5, .3, .4), gr=(.5, .3, .4)),
    king=dict(che=(1, 0, 0), hl=('c', (.06, .50, .165)), dl=('c', (-1, .25, .15), (0, 0, -1)), hr=('c', (-.16, .41, .05)), gl=(.35, .2, .3), gr=(.35, .2, .3)))      # nobody stands like a doll
class Actor:
    def __init__(s, name, d, S, W=1672):
        s.n = name; s.kind = d['who']; s.who = WHO[s.kind](); s.S, s.W = S, W; s.px = lambda x: (x * W - W / 2) / S; s.x = s.px(d['x']); s.z = d.get('z', .02); s.f = 1 if d.get('face', 'right') == 'right' else -1; s.K = []; s.F = []; s.runs = []; s.shake = []; s.fast = []; s.down = 0
        q = {**STAND, **REST[s.kind]} if s.kind != 'king' else {**STAND, **REST['king'], 'fl': (.035, .055, .035), 'fr': (-.035, .055, 0)}; s.rest = q; s.K.append((0, {**q, 'root': (s.x, s.z, 38 * s.f), 'look': (30 * s.f, 2, 0)})); s.F.append((0, 'calm', 1)); s.up = 0
    def key(s, t, d, e='io'):
        if s.K[-1][0] > t: s.K = [k for k in s.K if k[0] <= t] or s.K[:1]      # a new deed breaks off the old one
        s.K.append((max(t, s.K[-1][0] + .04), d, e))
    def feel(s, t, f, d=.15): s.F.append((t, f, d))
    def cut(s, t):      # a deed that breaks into a run: what was still to come falls away
        mv = 0
        if s.runs and s.runs[-1][0] < t < s.runs[-1][1] + .2: a, b, x0, v = s.runs[-1]; s.K = [k for k in s.K if k[0] <= t]; s.F = [k for k in s.F if k[0] <= t]; s.runs[-1] = (a, min(b, t), x0, v); s.x = x0 + v * (min(b, t) - a); mv = v; s.K.append((t, {'root': (s.x, s.z, 80 * SIDE(v)), 'hip': (0, .385, 0), 'che': (20, 0, 0), 'look': (50 * SIDE(v), 4, 0)}, 'lin'))
        return mv
    def near(s): return 'l' if s.f < 0 else 'r'      # the hand on our side
    def far(s): return 'r' if s.f < 0 else 'l'
    def to(s, a, A):      # which way something lies: a person, a spot, or up in the sky
        if a == 'sky': return 34 * s.f, -24
        x = A[a].x if a in A else s.px(float(a)); d = x - s.x; h = (A[a].who.D.H if a in A else s.who.D.H) - s.who.D.H; return SIDE(d) * min(54, 24 + 60 * abs(d)), float(np.clip(-h * 34, -10, 12))
# ---------- deeds: (actor, second, argument, all) -> second at which the deed is done
def look_at(p, t, a, A): y, q = p.to(a, A); p.key(t, {}); p.key(t + .26, {'look': (y, q, 3 * SIDE(y))}, 'over'); return t + .3
def turn(p, t, a, A): y, q = p.to(a, A); p.f = SIDE(y); p.key(t, {}); p.key(t + .30, {'root': (p.x, p.z, 38 * p.f), 'look': (y, q, 0)}, 'over'); return t + .3
def run_to(p, t, a, A):
    x1 = A[a].x if a in A else p.px(float(a)); d = x1 - p.x; s = SIDE(d); p.f = s
    for o in A.values():      # nobody runs into another: who lies with the head this way needs more room
        gap = .30 + (.42 if o.down and o.f == -s else 0)
        if o is not p and (o.x - p.x) * s > 0 and (x1 - (o.x - s * gap)) * s > 0 and (a == o.n or abs(x1 - o.x) < gap): x1 = o.x - s * gap
    d = x1 - p.x; v = 1.18 * p.who.D.H * s; T = max(.3, (abs(d) - .13) / abs(v)); p.runs.append((t, t + T, p.x, v)); yaw = 80 * s; p.key(t, {}); xb = p.x + v * T; far, nr = ('fl', 'fr') if s > 0 else ('fr', 'fl')
    p.key(t + T - .02, {'root': (xb, p.z, yaw), 'hip': (0, .37, -.03), 'pel': (0, 0, 0), 'che': (-9, 0, 0), 'look': (50 * s, 4, 0), 'fl': (.045, .055, .17), 'fr': (-.045, .085, -.10), 'tl': (-14, 0), 'tr': (30, 0), 'hl': ('c', (.16, .50, .12)), 'hr': ('c', (-.16, .50, .12)), 'gl': (.5, .3, .3), 'gr': (.5, .3, .3)}, 'lin')
    p.key(t + T + .20, {'root': (x1, p.z, yaw), 'hip': (0, .36, .02), 'che': (12, 0, 0), 'pel': (6, 0, 0), 'fl': (.05, .055, .03), 'fr': (-.05, .055, -.05), 'tl': (0, 8), 'tr': (0, -8)}, 'out'); p.key(t + T + .46, {**p.rest, 'root': (x1, p.z, 38 * s), 'look': (40 * s, 0, 0)}, 'over'); p.fast.append((t, t + T + .3)); p.x = x1; p.feel(t, 'wary' if a in A and A[a].down else 'bold', .1); return t + T + .46
def point(p, t, a, A):
    y, q = p.to(a, A); u = .62 if a == 'sky' else .10; n = p.far(); g = 1 if n == 'l' else -1
    p.key(t, {}); p.key(t + .12, {'che': (8, 0, 0), 'h' + n: ('c', (g * .12, .46, .10)), 'g' + n: (.9, 0, .2)}, 'io')
    p.key(t + .30, {'root': (p.x, p.z, 66 * p.f), 'look': (y, q, 0), 'che': (-7, 6 * g, 0), 'h' + n: ('c', (g * .10, .56 + .28 * u, .36)), 'd' + n: ('c', (g * .10, u, .85), (-g, .1, .2)), 'g' + n: (.10, .10, .1), 'neck': (0, .01, .01)}, 'over'); p.feel(t + .1, 'shout' if a == 'sky' else 'bold', .12); p.fast.append((t, t + .4)); return t + .45
def shout(p, t, a, A):
    p.key(t, {}); p.key(t + .12, {'che': (-4, 0, 0), 'hip': (0, .43, -.01)}); p.key(t + .28, {'che': (18, 6, 0), 'hip': (0, .40, .02), 'hl': ('c', (.24, .37, .02)), 'hr': ('c', (-.24, .37, .02)), 'gl': (1, 0, 0), 'gr': (1, 0, 0), 'fl': (.13, .055, 0), 'fr': (-.13, .055, .04)}, 'over'); p.feel(t + .1, 'shout', .1); return t + .5
def start_back(p, t, a, A):
    y, q = p.to(a, A) if a else (40 * p.f, 0); p.key(t, {}); p.key(t + .05, {'che': (7, 0, 0), 'hip': (0, .40, 0)})
    p.key(t + .20, {'look': (y, q, -7), 'hip': (0, .385, -.07), 'pel': (-3, 0, 3), 'che': (-14, 0, 4), 'neck': (0, .012, -.015), 'hl': ('c', (.21, .53, .16)), 'hr': ('c', (-.21, .53, .16)), 'dl': ('c', (.2, .85, .3), (0, -.1, 1)), 'dr': ('c', (-.2, .85, .3), (0, -.1, 1)), 'gl': (.12, .95, .95), 'gr': (.12, .95, .95), 'el': (.8, -.7, 0), 'er': (-.8, -.7, 0), 'fl': (.10, .055, .05), 'fr': (-.10, .055, -.07)}, 'in'); p.key(t + .50, {'che': (-8, 0, 2), 'look': (y, q + 3, -4)}, 'over'); p.feel(t + .02, 'fright', .1); p.fast.append((t, t + .3)); p.key(t + .95, {'hl': ('c', (.14, .47, .15)), 'hr': ('c', (-.14, .47, .15)), 'gl': (.4, .5, .6), 'gr': (.4, .5, .6), 'che': (2, 0, 0), 'hip': (0, .415, -.02)}); return t + .55
def laugh(p, t, a, A):
    y = 26 * p.f; p.key(t, {}); p.key(t + .14, {'che': (13, 0, 0), 'look': (y, 13, 0), 'hip': (0, .41, 0)})
    p.key(t + .34, {'look': (y, -18, -4), 'che': (-11, 0, 0), 'pel': (-3, 0, 0), 'hip': (0, .405, .01), 'neck': (0, .008, -.01), 'hl': ('s', (.05, -.19, .150)), 'hr': ('s', (-.04, -.12, .150)), 'dl': ('s', (-1, .12, .1), (0, 0, -1)), 'dr': ('s', (1, .12, .1), (0, 0, -1)), 'gl': (.2, .4, .6), 'gr': (.2, .4, .6), 'el': (1, -.2, -.3), 'er': (-1, -.2, -.3), 'fl': (.08, .055, .0), 'fr': (-.08, .055, .02)}, 'over'); p.feel(t + .16, 'laugh', .12); p.shake.append((t + .28, t + 2.4, 'laugh')); p.fast.append((t + .1, t + .4)); return t + .5
def kneel_down(p, t, a, A):
    n = p.near(); p.key(t, {}); p.key(t + .42, {**kneel(n), 'root': (p.x, p.z, 72 * p.f), 'pel': (12, 0, 0), 'che': (16, 0, 0), 'look': (44 * p.f, 6, 0)}, 'in'); p.key(t + .62, {'che': (9, 0, 0), 'look': (44 * p.f, 0, 0)}, 'over'); return t + .62
def fall(p, t, a, A):
    p.down = 1; mv = p.cut(t); p.x += mv * .16      # who falls out of a run is carried on by it
    p.key(t, {}); p.key(t + .10, {'che': (-10, 0, 5), 'look': (28 * p.f, -20, 8), 'hl': ('c', (.30, .52, .06)), 'hr': ('c', (-.30, .50, .06)), 'gl': (.1, .8, .8), 'gr': (.1, .8, .8)}, 'out'); p.key(t + .20, {'root': (p.x, p.z, 50 * p.f), 'hip': (0, .31, 0), 'che': (10, 0, 0), 'hl': ('c', (.17, .24, .31)), 'hr': ('c', (-.17, .22, .31)), 'gl': (.95, .1, .1), 'gr': (.95, .1, .1), 'dl': FOURS['dl'], 'dr': FOURS['dr']}, 'in')
    p.key(t + .32, {**FOURS, 'root': (p.x, p.z, 44 * p.f), 'hip': (0, .225, -.03), 'che': (99, 0, 0), 'look': (30 * p.f, 34, -4)}, 'in'); p.key(t + .60, {'hip': (0, .25, -.045), 'che': (89, 0, 0), 'look': (30 * p.f, 24, -6)}, 'over'); p.feel(t + .02, 'hit', .08); p.feel(t + .30, 'strain', .06); p.shake.append((t + .5, t + 3, 'strain')); p.fast.append((t, t + .6)); return t + .6
def stand_up(p, t, a, A): p.down = 0; p.key(t, {}); p.key(t + .17, {'che': (62, 0, 0), 'pel': (40, 0, 0), 'hip': (0, .27, -.03), 'fl': (.07, .055, .06), 'tl': (0, 8), 'fr': (-.065, .075, -.14), 'tr': (38, 0), 'kl': (.2, .6, 1), 'kr': (-.1, 0, 1), 'hl': ('c', (.12, .26, .24)), 'hr': ('c', (-.15, .24, .24)), 'gl': (.4, .3, .3), 'gr': (.4, .3, .3)}, 'io'); p.key(t + .30, {'che': (26, 0, 0), 'pel': (14, 0, 0), 'hip': (0, .36, .0), 'fr': (-.065, .070, -.08), 'tr': (14, 0)}, 'lin'); p.key(t + .50, {**p.rest, 'root': (p.x, p.z, 38 * p.f), 'look': (36 * p.f, 0, 0), 'neck': (0, 0, 0)}, 'over'); p.feel(t + .1, 'frown', .2); p.feel(t + .7, 'calm', .3); return t + .55
def feels(p, t, a, A): p.feel(t, a, .25); return t + .25
DEEDS = {f.__name__: f for f in (look_at, turn, run_to, point, shout, start_back, laugh, kneel_down, fall, stand_up, feels)}
def build(order, card):
    """-> a scene for play.py"""
    S = card['cam'][0]; A = {n: Actor(n, d, S) for n, d in order['people'].items()}
    for t, n, d, *a in sorted(order['deeds'], key=lambda q: q[0]): DEEDS[d](A[n], t, a[0] if a else None, A)
    cast = []; ones = []
    for n, p in A.items():
        def more(Q, t, w, p=p):
            for t0, t1, x0, v in p.runs:
                if t0 - .02 <= t < t1 + .16: lerpP(run(min(t, t1) - t0, x0, v, p.z, 80 * SIDE(v), p.who.D), Q, sm(t, t1 - .08, t1 + .14))
            q = np.sin(t * 2.1 + p.x * 9); v = Q['che']; Q['che'] = (v[0] + 1.1 * q, v[1], v[2] + .5 * np.sin(t * 1.3 + p.x * 5)); v = Q['neck']; Q['neck'] = (v[0], v[1] + .0022 * q, v[2])      # breath
            for t0, t1, k in p.shake:
                if t0 < t < t1:
                    a = sm(t, t0, t0 + .12) * (1 - .8 * sm(t, t1 - .9, t1))
                    if k == 'laugh': s = np.sin((t - t0) * 2 * np.pi * (4.9 if p.kind != 'girl' else 5.6)); r = np.sin((t - t0) * 2 * np.pi * 1.2); v = Q['look']; Q['look'] = (v[0], v[1] - 5 * s * a - 7 * r * a, v[2] + 3 * a * np.sin(t * 9)); v = Q['che']; Q['che'] = (v[0] + 3 * s * a + 7 * r * a, v[1], v[2]); v = Q['neck']; Q['neck'] = (v[0], v[1] + .014 * s * a, v[2]); v = Q['hip']; Q['hip'] = (v[0], v[1] + .005 * s * a, v[2])
                    else: v = Q['che']; Q['che'] = (v[0] + a * np.sin(t * 61), v[1] + .6 * a * np.sin(t * 53 + 1), v[2]); v = Q['look']; Q['look'] = (v[0], v[1] + a * np.sin(t * 57 + 2), v[2])
        ones += p.fast; pal = card['pal'][p.kind]; cast.append(dict(id=n, who=p.who, pal=pal, track=Track(p.K), feel=Feel(p.F, seed=len(cast) + 1), more=more))
    sc = {k: v for k, v in card.items() if k in ('cam', 'plate', 'light', 'wet', 'mirror', 'regions', 'posts', 'low', 'far', 'push')}; sc['light'] = card.get('plain_light', card['light']); sc.setdefault('push', None); T = order.get('T', 4.7); sc['push'] = lambda t, G: (1.01 + .035 * sm(t, .3, T), 836, 478); return {**sc, 'T': T, 'cast': cast, 'ones': ones}

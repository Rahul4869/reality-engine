"""Reads one grown piece of the 3D kit (a place, thing, deed or person as plain data) before anything is drawn. See docs/CURRENT/SYSTEM.md."""
# Reads one grown piece (a place, thing, deed or person as plain data) before anything is drawn: python check_piece.py PIECE.json
# Exit 0 = sound. Else each line "MEND ..." says in plain words what its writer must change. The shapes are built by check_piece.mjs.
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORMS = ('place', 'thing', 'deed', 'person')


def check(path):
    try:
        with open(path, encoding='utf-8') as f:
            p = json.load(f)
    except (OSError, ValueError) as e:
        return ['the piece is not plain JSON: %s' % str(e)[:160]]
    if not isinstance(p, dict) or p.get('form') not in FORMS:
        return ['"form" is place, thing, deed or person']
    bad = []
    if not re.match(r'^[a-z][a-z0-9_]{1,39}$', str(p.get('name') or '')):
        bad.append('"name" is 2 to 40 small letters, digits and _, starting with a letter')
    need = {'place': ('ground', 'parts', 'spots'), 'deed': ('len', 'keys'), 'person': ('look',), 'thing': ()}[p['form']]
    bad += ['"%s" is missing' % k for k in need if not p.get(k)]
    if p['form'] == 'thing' and not (p.get('parts') or p.get('body')):
        bad.append('"parts" (or "body" for an animal) is missing')
    if bad:
        return bad
    node = shutil.which('node')
    if not node or not os.path.isdir(os.path.join(HERE, '..', 'stage', 'node_modules', 'three')):
        print('note shapes not built: node or three is not on this machine')
        return []
    r = subprocess.run([node, os.path.join(HERE, 'check_piece.mjs'), os.path.abspath(path)], capture_output=True, text=True, timeout=300)
    out = [line[5:] for line in r.stdout.splitlines() if line.startswith('MEND ')]
    if r.returncode and not out:
        out = ['the piece cannot be built: ' + (r.stderr.strip().splitlines() or ['unknown'])[-1][:200]]
    return out


if __name__ == '__main__':
    faults = check(sys.argv[1])
    for x in faults:
        print('MEND ' + x)
    print('%d to mend' % len(faults))
    sys.exit(1 if faults else 0)

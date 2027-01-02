# adds the camera part's proof spots to a lists.json (a proof run only; never part of the patch)
import json, sys
p = sys.argv[1]; J = json.load(open(p, encoding='utf-8')); s = J['places']['road']['spots']
s['proof_out'] = {'at': [5.2, 10.96, 80.35], 'yaw': 180, 'fits': ['stand']}; s['proof_in'] = {'at': [5.3, 10.96, 77.9], 'yaw': 160, 'fits': ['stand']}
s['proof_wait'] = {'at': [6.7, 10.96, 76.5], 'yaw': -45, 'fits': ['stand', 'sit']}
s['proof_a'] = {'at': [-3.6, 0.868, 1.0], 'yaw': 90, 'fits': ['stand']}; s['proof_b'] = {'at': [-0.6, 0.9, 1.0], 'yaw': -90, 'fits': ['stand', 'lie']}; s['proof_hit'] = {'at': [-1.38, 0.897, 1.0], 'yaw': 90, 'fits': ['stand']}
json.dump(J, open(p, 'w', encoding='utf-8', newline='\n'))

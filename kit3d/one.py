import glob, subprocess as s
F = sorted(glob.glob('w/f*.jpg')); n = 30
for i in range(0, len(F), n): s.run(['python', 'kit3d/sheet.py', 'out/s%02d.jpg' % (i // n), '5', '384', *F[i:i + n]])

# SHEET: pictures of a film side by side, small, with their numbers. python sheet.py OUT.jpg COLS WIDTH picture... (or a folder and from-to/step)
import glob
import os
import sys

import cv2
import numpy as np

out, cols, width = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
names = []
for a in sys.argv[4:]:
    if ':' in a and not os.path.exists(a):
        d, r = a.split(':', 1)
        rng, _, st = r.partition('/')
        x, _, y = rng.partition('-')
        names += ['%s/f%05d.jpg' % (d, i) for i in range(int(x), int(y) + 1, int(st or 1))]
    elif os.path.isdir(a):
        names += sorted(glob.glob(a + '/f*.jpg'))
    else:
        names.append(a)
cells = []
for n in names:
    im = cv2.imread(n)
    if im is None:
        continue
    h = round(im.shape[0] * width / im.shape[1])
    im = cv2.resize(im, (width, h), interpolation=cv2.INTER_AREA)
    num = os.path.basename(n)[1:-4]
    txt = '%.2f' % (int(num) / 30) if num.isdigit() else num
    cv2.rectangle(im, (0, 0), (8 + 9 * len(txt), 16), (0, 0, 0), -1)
    cv2.putText(im, txt, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    cells.append(im)
if cells:
    while len(cells) % cols:
        cells.append(np.zeros_like(cells[0]))
    rows = [np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)]
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(out, len(names), 'pictures')

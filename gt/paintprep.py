# panels of a sheet: enlarged by our own free enlarger, cut to 16:9
import sys, json, os, cv2, time
sys.path.insert(0, '.')
from whatifs import storylarge as SL
D = sys.argv[1]
for name, (src, off) in json.load(open(D + '/prep.json')).items():
    t = time.time(); SL.larger(f'{D}/{src}.png', '/tmp/x.png'); i = cv2.imread('/tmp/x.png'); h, w = i.shape[:2]; n = int(w * 9 / 16); y = int((h - n) * off)
    cv2.imwrite(f'{D}/{name}.png', cv2.resize(i[y:y + n], (1920, 1080), interpolation=cv2.INTER_AREA)); print(name, w, h, round(time.time() - t, 1))

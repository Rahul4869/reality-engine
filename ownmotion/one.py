import sys; sys.argv=[sys.argv[0]]+sys.argv[1:]
import render, cv2, numpy as np
ts=[float(v) for v in sys.argv[2:]]; F=[cv2.resize(render.frame(t+1e-4),(640,360),interpolation=cv2.INTER_AREA) for t in ts]
while len(F)%4: F.append(F[0]*0)
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(F[i:i+4]) for i in range(0,len(F),4)]))

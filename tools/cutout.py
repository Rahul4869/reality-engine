"""A cut-out for the story road by hand: takes the plain ground away round a thing that was drawn alone on it. See docs/CURRENT/SYSTEM.md."""
# python tools/cutout.py <picture on a plain ground> <out.png>. The work is whatifs/cutout.py. Prints how much of the picture the thing fills and in how many parts it came out: more than one part, or under a twentieth, is looked at by eye.
import os, sys
import cv2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from whatifs.cutout import cut      # noqa: E402

if __name__ == "__main__":
    pic = cv2.imread(sys.argv[1])
    if pic is None: raise SystemExit("the picture could not be read")
    got, share, parts = cut(pic); cv2.imwrite(sys.argv[2], got); print(f"{sys.argv[2]}: {got.shape[1]} x {got.shape[0]}, {100 * share:.0f} per cent of the picture, {parts} part{'s' if parts > 1 else ''}")

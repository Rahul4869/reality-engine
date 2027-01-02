# the close two-people paper in the real player (take_hand, embrace, near-kiss, let_go): the pictures that decide, one sheet
node took/draw.mjs out=w scene=player paper=close words=w2 w=960 h=540 aa=4 shadow=1024 procs=3 chunk=1 limit=700 from=0 to=330 at=${1:-33,48,80,105,118,132,150,195,225,250,285,325} 2>&1 | grep -v GPU | tail -8
python kit3d/sheet.py out/close.jpg 4 600 w/f*.jpg

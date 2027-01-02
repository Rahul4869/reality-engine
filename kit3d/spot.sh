# which of the two is the pale spot at his upper arm: the same pictures with other clothes
node took/draw.mjs out=w scene=player paper=spot_$1 words=w2 w=960 h=540 aa=4 shadow=1024 procs=2 chunk=1 limit=600 from=0 to=330 at=170,228 2>&1 | grep -v GPU | tail -3
python kit3d/sheet.py out/spot_$1.jpg 2 960 w/f*.jpg

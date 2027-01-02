# kneeling men with their hands on the snow bank
node took/draw.mjs out=w scene=player paper=rest words=w2 w=960 h=540 aa=4 shadow=1024 procs=2 chunk=1 limit=800 from=0 to=330 at=${1:-30,100,160,200,290} 2>&1 | grep -v GPU | tail -8
python kit3d/sheet.py out/rest.jpg 2 960 w/f*.jpg

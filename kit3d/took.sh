node took/draw.mjs out=w scene=player paper=two words=w2 w=640 h=360 aa=4 shadow=1024 procs=3 chunk=10 limit=700 from=0 to=330 2>&1 | grep -v GPU
python kit3d/sheet.py out/took.jpg 6 400 w:0,20,40,60,80,105,125,140,155,170,185,200,222,232,240,250,265,300
ffmpeg -loglevel error -y -framerate 30 -i w/f%05d.jpg -pix_fmt yuv420p -crf 22 out/took.mp4

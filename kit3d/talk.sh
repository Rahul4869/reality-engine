# bash kit3d/talk.sh FROM TO: seconds
node kit3d/draw.mjs out=w scene=scene_talk w=1280 h=720 aa=4 shadow=2048 procs=3 chunk=40 limit=900 from=$(($1*30)) to=$(($2*30)) 2>&1 | grep -v GPU
python kit3d/sheet.py out/talk$1.jpg 6 420 w:$(($1*30))-$(($2*30-1))/10 || true
ls w | head -3; (ffmpeg -y -loglevel error -framerate 30 -start_number $(($1*30)) -i w/f%05d.jpg -c:v libx264 -crf 20 -pix_fmt yuv420p out/talk$1.mp4 || echo no film)

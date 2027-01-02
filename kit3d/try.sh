# bash kit3d/try.sh PICTURES: draws them small and lays two movements on each sheet
node kit3d/draw.mjs out=w3 scene=scene_moves1 w=640 h=360 aa=${AA:-4} shadow=1024 procs=3 limit=170 at=$1
for i in $(seq 0 2 40); do a=$(printf %03d $i); L=""; for j in $i $((i+1)); do for n in $(seq $((j*300)) $((j*300+299))); do f=w3/f$(printf %05d $n).jpg; [ -f $f ] && L="$L $f"; done; done; [ -n "$L" ] && python kit3d/sheet.py out/s$a.jpg 6 400 $L; done; cp -r w3 out/w3 2>/dev/null; true

# bash kit3d/stress.sh N PROCS [FULL]: N people in one picture, FULL of them as bodies (all without it); what the drawing engine says
node kit3d/draw.mjs out=w scene=scene_crowd w=960 h=540 aa=4 shadow=1024 procs=$2 chunk=1 limit=420 from=0 to=4 stress=$1 ${3:+full=$3} 2>&1 | grep -v GPU | cut -c1-600
python kit3d/sheet.py out/stress.jpg 2 960 w/f*.jpg; free -m | head -2

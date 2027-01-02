# bash kit3d/sheets.sh FROM TO [more]: people FROM..TO-1, one row each, laid on sheets of three
A=$1; B=$2; shift 2; node kit3d/draw.mjs out=w scene=scene_people w=440 h=440 aa=4 shadow=1024 procs=3 chunk=12 limit=900 from=$((A*12)) to=$((B*12)) "$@"
for i in $(seq $A 3 $((B-1))); do python kit3d/sheet.py out/p$(printf %02d $i).jpg 12 220 w:$((i*12))-$((i*12+35)); done
for i in $(seq $A $((B-1))); do python kit3d/sheet.py out/c$(printf %02d $i).jpg 3 440 w:$((i*12+6))-$((i*12+11)); python kit3d/sheet.py out/b$(printf %02d $i).jpg 3 440 w:$((i*12))-$((i*12+5)); done

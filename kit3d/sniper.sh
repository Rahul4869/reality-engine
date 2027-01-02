# bash kit3d/sniper.sh [KITFOLDER]: the Sniper's three people, 49 pictures
K=${1:-kit3d}; node $K/draw.mjs out=w scene=scene_sniper w=440 h=440 aa=4 shadow=1024 procs=3 limit=900 from=0 to=49 2>&1 | tail -20
python kit3d/sheet.py out/faces.jpg 9 300 w:0-26; python kit3d/sheet.py out/body.jpg 5 400 w:27-40; python kit3d/sheet.py out/turn.jpg 4 400 w:41-48

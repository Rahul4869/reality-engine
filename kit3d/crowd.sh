node kit3d/draw.mjs out=w scene=scene_crowd w=960 h=540 aa=4 shadow=1024 procs=3 chunk=2 limit=600 from=0 to=18 2>&1 | grep -v GPU
python kit3d/sheet.py out/crowd.jpg 3 640 w:0-17

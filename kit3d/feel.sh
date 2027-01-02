node kit3d/draw.mjs out=w scene=scene_feel w=480 h=480 aa=4 shadow=1024 procs=3 chunk=12 limit=600 from=0 to=68 2>&1 | grep -v GPU
python kit3d/sheet.py out/feel_man.jpg 12 300 w:0-23; python kit3d/sheet.py out/feel_queen.jpg 12 300 w:24-47; python kit3d/sheet.py out/two.jpg 10 400 w:48-67

# the people of the story QUEEN in the real player, with their giant iron guard behind them
node took/draw.mjs out=w scene=player paper=world words=w2 w=960 h=540 aa=4 shadow=1024 procs=2 chunk=1 limit=800 from=0 to=330 at=${1:-40,100,150,190,290} 2>&1 | grep -v GPU | tail -8
python kit3d/sheet.py out/world.jpg 2 960 w/f*.jpg

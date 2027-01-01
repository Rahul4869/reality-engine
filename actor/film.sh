# film.sh "SCENES" K  : draws the scenes named, one process a core, and joins each to a clip
sudo apt-get install -y -q libegl1 libgl1 libfontconfig1 >/dev/null 2>&1 || true
pip install -q skia-python "numpy<2.1" opencv-python-headless pillow 2>&1 | tail -2
N=$(nproc); echo "cores $N"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1; grep -m1 'model name' /proc/cpuinfo; mkdir -p out/final fr
for s in $1; do t0=$(date +%s.%N); for i in $(seq 0 $((N-1))); do python actor/play.py private/scenes.py $s fr/$s k=$2 part=$i/$N $3 & done; wait; t1=$(date +%s.%N)
 ffmpeg -v error -y -framerate 24 -i fr/$s/f%05d.jpg -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p out/final/$s.mp4; echo "$s wall $(echo "$t1-$t0"|bc) s for $(ls fr/$s/*.jpg|wc -l) pictures"; cp fr/$s/t0.json out/final/t_$s.json; done

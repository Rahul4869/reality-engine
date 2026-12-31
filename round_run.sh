set -e
cp private/plate.jpg whatifs/stage/plate.jpg
cd whatifs/stage && npm ci --ignore-scripts --no-audit --no-fund >/dev/null && nproc
for g in vk vk vk swift swift; do rm -rf ../../fr; if node run.mjs scene=round_look gl=$g w=1280 h=720 limit=1200 out=../../fr; then break; fi; done
cd ../.. && mkdir -p out && ffmpeg -v error -y -framerate 25 -i fr/f%05d.jpg -c:v libx264 -crf 17 -pix_fmt yuv420p out/round.mp4
for k in 0 1 2; do ffmpeg -v error -y -framerate 25 -start_number $((k*100)) -i fr/f%05d.jpg -frames:v 1 -vf "select='not(mod(n,6))',scale=640:-1,tile=4x4" out/round_$k.jpg; done
ls -la out

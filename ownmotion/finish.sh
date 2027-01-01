#!/bin/bash
# finish.sh TAG NAME [SOUND] : the pieces of TAG in order of their seconds -> out/NAME.mp4 with sound, sheets at ten pictures a second, all beauty lines; the pieces and logs themselves stay online
T=$1; N=$2; A=$3; cd out; for f in $(ls ${T}_*.mp4 | sed "s/^${T}_//; s/\.mp4$//" | sort -n); do echo "file '${T}_$f.mp4'"; done > l.txt
if [ -n "$A" ]; then ffmpeg -v error -y -f concat -safe 0 -i l.txt -i ../$A -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart $N.mp4; else ffmpeg -v error -y -f concat -safe 0 -i l.txt -c copy -movflags +faststart $N.mp4; fi
ffmpeg -v error -y -i $N.mp4 -vf "fps=10,scale=320:-1,tile=5x8" -q:v 3 ${N}_%d.jpg; grep -h beauty ${T}_*.log | sort -n -k2 > $N.txt; grep -h "seconds\|Error\|error" ${T}_*.log >> $N.txt; ffprobe -v error -show_entries format=duration -of csv=p=0 $N.mp4 >> $N.txt; rm -f ${T}_*.mp4 ${T}_*.log l.txt

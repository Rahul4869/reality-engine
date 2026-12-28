npm i -g opencode-ai >/dev/null 2>&1; mkdir -p out
for m in muse-ember-1.1-free deepseek-v4.1-flash-free glm-5.3-flash-free mimo-v2.6-flash-free longcat-2.5-free nemotron-3.5-super-vl-free hy4-flash-free iceman-free beam-free; do
 ( s=$(date +%s); timeout 100 opencode run -m opencode/$m "Read whatifs/costguard.py lines 1 to 40 with your tools and answer in one sentence what the file is for." > out/$m.txt 2>&1; echo "$m exit $? $(( $(date +%s)-s ))s: $(tail -c 220 out/$m.txt | tr '\n' ' ')" >> out/probe.txt ) &
done; wait; cat out/probe.txt

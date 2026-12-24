mkdir -p m out
python export.py ZhengPeng7/BiRefNet_lite 2ae66b9b0d60c56f52edeb37328a1fa5e425bfcc lite 768x768 1024x1024 2>&1 | grep -E "EXPORT|Error"; mkdir n; mv m/lite_1024x1024.onnx n/; python export.py ZhengPeng7/BiRefNet_lite 2ae66b9b0d60c56f52edeb37328a1fa5e425bfcc lite 1024x1024 2>&1 | grep -E "EXPORT|Error"; sha256sum n/*.onnx m/*.onnx
W="lite_768x768:768x768 lite_1024x1024:1024x1024"
for w in $W; do for t in 1 2 4; do /usr/bin/time -f "TIME ${w%%:*} threads $t peak_kb %M wall %e" python one.py m/${w%%:*}.onnx ${w##*:} in/01_puffed_head.jpg - /tmp/x.png $t 2>&1 | grep -E "^ONE|^TIME|Error"; done; done
for w in $W; do n=${w%%:*}; mkdir -p out/$n; for p in in/*.jpg; do b=$(basename $p .jpg); x=$(python -c "import json;print(json.dumps(json.load(open('in/boxes.json'))['$b']))"); python one.py m/$n.onnx ${w##*:} $p "$x" out/$n/$b.png 4 2>&1 | grep -E "^ONE|Error"; done; done
cp m/lite_1024x1024.onnx out/

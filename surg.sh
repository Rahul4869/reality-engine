mkdir -p m out/bent out/tinyref; curl -sL -o m/tiny1024.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx
pip list 2>/dev/null | grep -i onnx
b() { python -c "import json;print(json.dumps(json.load(open('in/boxes.json'))['$1']))"; }
/usr/bin/time -f "TIME bent byhand peak_kb %M wall %e" python surg.py m/tiny1024.onnx in/01_puffed_head.jpg "$(b 01_puffed_head)" out/bent/x.png 4 2>&1 | grep -vi "device_disc" | tail -12
/usr/bin/time -f "TIME bent converter peak_kb %M wall %e" python surg.py m/tiny1024.onnx in/01_puffed_head.jpg "$(b 01_puffed_head)" out/bent/y.png 4 conv 2>&1 | grep -vi "device_disc" | tail -12
for t in 1 2; do /usr/bin/time -f "TIME bent threads $t peak_kb %M wall %e" python surg.py m/tiny1024.onnx in/01_puffed_head.jpg "$(b 01_puffed_head)" out/bent/z.png $t 2>&1 | grep -E "^ONE|^TIME"; done
for p in in/*.jpg; do n=$(basename $p .jpg); python surg.py m/tiny1024.onnx $p "$(b $n)" out/bent/$n.png 4 2>&1 | grep -E "^ONE|Error"; done

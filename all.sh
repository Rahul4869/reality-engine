set -x; mkdir -p m out; cd "$(dirname "$0")"; U=https://github.com/ZhengPeng7/BiRefNet/releases/download/v1
curl -sL -o m/tiny1024.onnx $U/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx; curl -sL -o m/swinl512.onnx $U/BiRefNet-general-resolution_512x512-fp16-epoch_216.onnx; sha256sum m/*.onnx; ls -l m
python export.py ZhengPeng7/BiRefNet_lite 2ae66b9b0d60c56f52edeb37328a1fa5e425bfcc lite 512x512 640x640 768x768 1024x1024 1024x576 2>&1 | grep -v Warn | tail -30
python export.py ZhengPeng7/BiRefNet_512x512 6f39b29e5db3e96fd91ea3590d6b664e260dea09 big 512x512 2>&1 | grep -v Warn | tail -8
sha256sum m/*.onnx; free -m
W="tiny1024:1024x1024 swinl512:512x512 lite_512x512:512x512 lite_640x640:640x640 lite_768x768:768x768 lite_1024x1024:1024x1024 lite_1024x576:1024x576 big_512x512:512x512"
for w in $W; do for t in 2 4; do /usr/bin/time -f "TIME ${w%%:*} threads $t peak_kb %M wall %e" python one.py m/${w%%:*}.onnx ${w##*:} in/01_puffed_head.jpg - /tmp/x.png $t 2>&1 | grep -vi warn; done; done
for w in $W; do n=${w%%:*}; [ $n = lite_1024x576 ] && continue; mkdir -p out/$n; for p in in/*.jpg; do b=$(basename $p .jpg); x=$(python -c "import json;print(json.dumps(json.load(open('in/boxes.json'))['$b']))"); python one.py m/$n.onnx ${w##*:} $p "$x" out/$n/$b.png 4 2>&1 | grep -vi warn; done; done

mkdir -p m out; curl -sL -o m/w.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx; ls -l m/w.onnx
PYTHONPATH=. WI_FAKE=1 python zz/road.py
PY=$(which python); cp zz/in/01_puffed_head.jpg /tmp/a.jpg
for cap in 3G 4G; do echo "held to $cap and 2 processors"; sudo systemd-run --quiet --scope -p MemoryMax=$cap -p MemorySwapMax=0 /usr/bin/time -v taskset -c 0,1 $PY -m whatifs.storycut /tmp/a.jpg /tmp/m_$cap.png m/w.onnx 2>&1 | grep -E "Maximum|Elapsed|Exit|Error|illed"; ls -l /tmp/m_$cap.png; done

mkdir -p m out; curl -sL -o m/w.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx; nproc; free -m | head -2
PYTHONPATH=. python zz/proof.py; for f in out/cut/*_crop.png; do rm $f; done
/usr/bin/time -v python -m whatifs.storycut zz/in/01_puffed_head.jpg /tmp/m.png m/w.onnx 2>&1 | grep -E "Maximum|Elapsed|Exit"
/usr/bin/time -v taskset -c 0,1 python -m whatifs.storycut zz/in/01_puffed_head.jpg /tmp/m.png m/w.onnx 2>&1 | grep -E "Maximum|Elapsed|Exit"

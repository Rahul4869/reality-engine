mkdir -p m out; curl -sL -o m/w.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx; ls -l m/w.onnx
PYTHONPATH=. WI_FAKE=1 python zz/proof.py

mkdir -p m out; curl -sL -o m/w.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx
PYTHONPATH=. WI_FAKE=1 python zz/fresh.py; rm -f out/cut/*_crop.png out/cut/*_mask.png out/cut/*_[123].png
python - <<'E'
s=open("zz/road.py").read(); s=s.replace('{"whole":True,"clean":True,"right":True,"wrong":""}','{"old_place":False,"missing":False,"wrong":""}'); a=s.index("ON={"); open("zz/road2.py","w").write(s[:a])
E
PYTHONPATH=. WI_FAKE=1 python zz/road2.py

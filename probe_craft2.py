import os, subprocess, sys; os.environ["WI_FAKE"] = "1"; sys.path.insert(0, os.getcwd())
import numpy as np, imageio_ffmpeg
from whatifs import cloud_motion as CM
from tests.test_truecolour_1jan import _bars, _tags, _seen
print(imageio_ffmpeg.get_ffmpeg_version()); v = [_bars()[..., ::-1].copy()] * 6
open("/tmp/m.mp4", "wb").write(CM._mp4(v)); print("now", _tags("/tmp/m.mp4"), _seen("/tmp/m.mp4")); CM.COLOURS = []; open("/tmp/o.mp4", "wb").write(CM._mp4(v)); print("before", _tags("/tmp/o.mp4"), _seen("/tmp/o.mp4"))

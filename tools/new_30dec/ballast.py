import sys, shutil, numpy as np, pytest
shutil.copy(f"tools/new_30dec/{sys.argv[1]}_stage.txt", "tests/test_stage_25dec.py")
if sys.argv[2] == "big": a = np.ones(int(4.2e8)); del a      # 3.2 GB used once and given back, as earlier tests do
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "-W", "default", "tests/test_stage_25dec.py", "-k", "four_pieces"]))

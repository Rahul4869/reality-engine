import os, subprocess, sys
FONTS = "mkdir -p fonts; curl -sfL --retry 4 -o fonts/Anton-Regular.ttf https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf; curl -sfL --retry 4 -o fonts/Inter-Bold.ttf 'https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf'; "
def test_run():
    env = {k: v for k, v in os.environ.items() if not k.startswith("WI_")}
    r = subprocess.run(["bash", "-c", FONTS + "WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal"], capture_output=True, text=True, env=env)
    for l in (r.stdout + r.stderr).splitlines()[-14:]: print("E   ", l[:250])
    print("E    RC", r.returncode); assert False

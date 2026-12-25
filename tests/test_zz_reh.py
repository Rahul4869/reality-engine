import os, subprocess, sys
FONTS = "mkdir -p fonts; curl -sfL --retry 4 -o fonts/Anton-Regular.ttf https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf; curl -sfL --retry 4 -o fonts/Inter-Bold.ttf 'https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz,wght%5D.ttf'; "
def _run(cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env)
    for l in (r.stdout + r.stderr).splitlines()[-14:]: print("E   ", l[:250])
    assert r.returncode == 0, r.returncode
def test_rehearsal(): _run(["bash", "-c", FONTS + "WI_FAKE=1 WI_SMALL=1 WI_WORK=rh python -m whatifs.cli rehearsal"], {k: v for k, v in os.environ.items() if not k.startswith("WI_")})
def test_plan_guard(): _run([sys.executable, "tools/plan_guard.py"])
def test_worker(): _run(["node", "mission_control/test_worker.mjs"])

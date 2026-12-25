import subprocess, sys
def test_plan_guard():
    r = subprocess.run([sys.executable, "tools/plan_guard.py"], capture_output=True, text=True); print("\n".join("E    " + l[:280] for l in (r.stdout + r.stderr).splitlines()[-12:])); assert r.returncode == 0, r.returncode

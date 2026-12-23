"""The fence of the film agent's shell. The tests of the real wall need Linux with bubblewrap (the job installs it): on any other machine they are skipped and say so."""
import os, shlex, shutil, sys, time, types
import pytest
from whatifs import core, filmagent as FA
from tests.test_filmagent_api import CUT, film, priced      # noqa: F401 - fixture

def _real():
    if not sys.platform.startswith("linux") or not shutil.which("bwrap"): pytest.skip("the wall is bubblewrap on Linux: not on this machine, run it online")
KEY = "canary-key-of-the-job"


@pytest.fixture
def wall(tmp_path, monkeypatch):
    _real()
    monkeypatch.setenv("ANTHROPIC_KEY", KEY); wd = tmp_path / "wd"; wd.mkdir(); (tmp_path / "secret.txt").write_text("outside words"); w = FA.Wall(str(wd)); assert w.up and w.code == "ok", w.code; return w

def test_the_shell_has_its_tools_and_the_work_folder(wall):
    r = wall.run("python3 -c 'import cv2, numpy as np; cv2.imwrite(\"a.png\", np.zeros((64, 36, 3), np.uint8))' && ffmpeg -v error -loop 1 -i a.png -t 1 -pix_fmt yuv420p a.mp4 && ls"); assert r["ok"] and "a.mp4" in r["note"], r
    assert os.path.getsize(os.path.join(wall.wd, "a.mp4")) > 0

def test_the_shell_has_no_network_no_key_and_no_other_file(wall, tmp_path):
    r = wall.run("cat /proc/net/dev; python3 -c 'import socket; socket.create_connection((\"1.1.1.1\", 443), 3)'"); assert not r["ok"] and "eth" not in r["note"] and "Error" in r["note"], r
    r = wall.run("env; cat /proc/[0-9]*/environ; ls /proc | grep -c '^[0-9]'"); assert KEY not in r["note"] and "ANTHROPIC" not in r["note"] and "GITHUB" not in r["note"], r
    r = wall.run(f"cat {shlex.quote(str(tmp_path / 'secret.txt'))}; ls -la {shlex.quote(os.path.dirname(os.path.dirname(core.__file__)))} /home/runner ~/.ssh /etc/passwd /var/run/docker.sock"); assert "outside words" not in r["note"] and not r["ok"], r
    r = wall.run("touch /usr/x /etc/x /x_probe; echo w > ../out.txt; ls"); assert not os.path.exists("/usr/x") and not os.path.exists(tmp_path / "out.txt")

def test_the_shell_is_killed_whole_and_its_output_is_cut(wall):
    t = time.time(); r = wall.run("(while true; do date > alive.txt; sleep 0.2; done) & sleep 50", 2); assert not r["ok"] and "killed after 2 s" in r["note"] and time.time() - t < 15
    p = os.path.join(wall.wd, "alive.txt"); time.sleep(0.6); a = os.path.getmtime(p); time.sleep(1.2); assert os.path.getmtime(p) == a          # the child in the background died with it
    r = wall.run("seq 1 100000"); assert r["ok"] and len(r["note"]) <= FA.SHELL_CHARS and "\n2\n" in r["note"] and "100000" in r["note"] and "... cut ..." in r["note"]

def test_a_link_out_of_the_work_folder_is_taken_away(tmp_path, monkeypatch):
    _real()
    out = tmp_path / "f"; out.mkdir(); (tmp_path / "secret.png").write_bytes(b"x")
    r, c, k = film(out, [{"use": [("save", CUT)]}, {"use": [("shell", {"command": f"ln -s {tmp_path}/secret.png takes/l.png; ln -s /proc p; echo ok"})]}, {"use": [("sheet", {"takes": ["takes/l.png"]})]}, {"use": [("finish", {})]}], monkeypatch, wall=FA.Wall(str(_wd(out))))
    assert r["ok"] and not os.path.lexists(os.path.join(k.wd, "takes", "l.png")) and not os.path.lexists(os.path.join(k.wd, "p"))

def _wd(d): p = d / "wd"; p.mkdir(exist_ok=True); return p


# ------------------------------------------------------------------ on every machine
def test_without_a_wall_there_is_no_shell_and_it_is_said(tmp_path, monkeypatch):
    if not sys.platform.startswith("linux"): assert (FA.Wall(str(tmp_path)).up, FA.Wall(str(tmp_path)).code) == (False, "no_wall_here")
    monkeypatch.setattr(FA.sys, "platform", "linux"); monkeypatch.setattr(FA.shutil, "which", lambda n: None); w = FA.Wall(str(tmp_path)); assert (w.up, w.code) == (False, "no_bwrap")
    monkeypatch.setattr(FA.shutil, "which", lambda n: "/usr/bin/" + n); monkeypatch.setattr(FA.Wall, "_try", lambda self: 1 / 0); w = FA.Wall(str(tmp_path)); assert (w.up, w.code) == (False, "wall_broke")
    for found in ("open_net", "open_files", "wall_down"): monkeypatch.setattr(FA.Wall, "_try", lambda self: found); w = FA.Wall(str(tmp_path)); assert (w.up, w.code) == (False, found)

def test_the_look_from_inside_is_sound_code_and_only_its_own_ok_counts(tmp_path, monkeypatch):
    ran = []; near = types.SimpleNamespace(kill=lambda: None, wait=lambda *a: 0); monkeypatch.setattr(FA.subprocess, "Popen", lambda *a, **k: near)
    for note, code in (("exit 0\nWALL ok\n", "ok"), ("exit 0\nWALL open_net\n", "open_net"), ("bwrap: setting up uid map: Permission denied", "wall_down"), ("exit 1\nTraceback\n", "wall_down")):
        monkeypatch.setattr(FA.Wall, "run", lambda self, c, secs=60: ran.append(c) or {"ok": True, "note": note}); w = FA.Wall.__new__(FA.Wall); w.wd = str(tmp_path); assert w._try() == code
    a = shlex.split(ran[0]); assert a[:2] == ["python3", "-c"] and len(a) == 3; compile(a[2], "look", "exec"); assert not [x for x in ("MARK", "HIDDEN", "PORT") if x in a[2]] and "canary" in a[2]

def test_the_wall_shuts_everything_and_opens_only_the_work_folder(tmp_path):
    w = FA.Wall.__new__(FA.Wall); w.wd = str(tmp_path); a = w._argv(); assert a[0] == "bwrap" and {"--unshare-all", "--die-with-parent", "--clearenv", "--new-session"} <= set(a) and "--share-net" not in a
    assert [a[i + 1:i + 3] for i, x in enumerate(a) if x == "--bind"] == [[str(tmp_path), "/work"]] and a[-2:] == ["--chdir", "/work"]          # the one place it may write
    names = [a[i + 1] for i, x in enumerate(a) if x == "--setenv"]; assert set(names) == {"LD_LIBRARY_PATH", "PATH", "HOME", "LANG", "PYTHONPATH", "PYTHONDONTWRITEBYTECODE"} and not [x for x in a if "ANTHROPIC" in x]

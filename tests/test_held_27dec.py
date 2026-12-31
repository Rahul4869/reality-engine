"""WHAT A HAND HOLDS IS SEEN (whatifs/stage/heldcheck.js, paper.js hang): a thing in the right hand, for hold, talk, idle, walk and
give, front and 45 degrees either side at waist size, shows at least 60 % of its own outline (45 % for the thin keys); a cup or plate
stands upright (its opening up, within 12 degrees); no finger goes through it by more than 6 mm; a phone's glass faces its holder, and
the viewer when he gives it. The empty hand is drawn exactly as before (a hash of its geometry, taken before this job)."""
import os, pathlib, re, shutil, subprocess
import pytest

STAGE = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe")
EIGHT = ("cup", "phone", "note", "plate", "keys", "umbrella", "suitcase", "paperBag")
EMPTY = {"idle": "b1099b3c", "talk": "5d0278a8", "walk": "72c4bbba", "give": "d75c6994"}      # palm+finger geometry of the empty hand, before the held mend


def ready():
    if not shutil.which("node"): pytest.skip("node is not installed: held things are NOT checked")
    if not (STAGE / "node_modules" / "three").is_dir(): pytest.skip("three.js is not installed (npm ci in whatifs/stage): held things are NOT checked")
    exe = os.environ.get("CHROME") or next((p for p in BROWSERS if os.path.exists(p)), None)
    if not exe: pytest.skip("no browser: held things are NOT checked")
    return exe


def run_heldcheck(tmp_path, *args):
    ready()
    r = subprocess.run(["node", "run.mjs", "scene=heldcheck", f"out={tmp_path}", "limit=1500", *args], capture_output=True, text=True, timeout=1600, cwd=STAGE)
    return r


def rows(out):
    got = {}
    for line in out.splitlines():
        m = re.match(r"PAGE held (\S+) (\S+) (\S+) vis=(\S+) tot=(\d+) up=(\S+) pen=(\S+)(?: glass=(\S+) glasshead=(\S+))?", line)
        if m: got[m.group(1, 2, 3)] = m
    return got


def test_the_eight_things_are_seen_upright_and_whole_in_the_hand(tmp_path):
    r = run_heldcheck(tmp_path, "w=480", "h=270", "things=" + ",".join(EIGHT))
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]          # heldcheck itself refuses a hidden, tipped or pierced thing
    got = rows(r.stdout)
    assert len(got) == len(EIGHT) * 5 * 3, r.stdout[-2000:]                # every thing, every deed, every side was measured
    for (thing, act, view), m in got.items():
        need = 0.45 if thing == "keys" else 0.60
        assert float(m.group(4)) >= need, (thing, act, view, m.group(4))
        if thing in ("cup", "plate"):
            assert float(m.group(6)) <= 12, (thing, act, view, m.group(6))          # opening up while nobody drinks or pours
    for thing in EIGHT:                                                            # a finger through it by more than 6 mm (measured in hold)
        pen = float(got[(thing, "hold", "front")].group(7))
        assert pen <= 6, (thing, pen)
    phone = got[("phone", "hold", "front")]
    assert float(phone.group(9)) >= 0.55, phone.group(0)                            # its glass to the holder
    phone = got[("phone", "give", "front")]
    assert float(phone.group(8)) >= 0.55, phone.group(0)                            # its glass to the viewer when he gives it


def test_a_phone_shows_its_glass_to_the_viewer_when_he_points(tmp_path):
    r = run_heldcheck(tmp_path, "w=480", "h=270", "things=phone", "actions=point")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    got = rows(r.stdout)
    front = got[("phone", "point", "front")]
    assert float(front.group(4)) >= 0.60 and float(front.group(8)) >= 0.55, front.group(0)


def test_an_empty_hand_is_drawn_exactly_as_before(tmp_path):
    r = run_heldcheck(tmp_path, "w=480", "h=270", "empty=1")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    got = dict(re.findall(r"PAGE empty (\S+) ([0-9a-f]{8})", r.stdout))
    assert got == EMPTY, got


def test_the_sheet_shows_every_thing_in_a_hand_named(tmp_path):
    r = run_heldcheck(tmp_path, "w=960", "h=720", "things=" + ",".join(EIGHT), "sheet=1")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    pic = tmp_path / "held_after.png"
    assert pic.is_file() and pic.stat().st_size > 20000 and pic.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

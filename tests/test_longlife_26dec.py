"""26 Dec 2026: the practice life's stand-in for the stage's drawer passes the check's own eye. On its first six days every long film was refused because this picture stood still and wrote no words: a fault of the practice world, read as sixteen bad films."""
import json, os, subprocess

def test_the_stand_in_picture_moves_all_the_time_and_an_inserts_words_can_be_read(tmp_path):
    from tools import livesim_long as LL
    from whatifs import comiccheck as CK
    shots = [{"from": k * 50, "to": (k + 1) * 50, "who": [{"person": "hero"}], **({"insert": {"what": "note", "text": "subscribe"}} if k == 2 else {})} for k in range(5)]
    paper, d, out = str(tmp_path / "p.json"), str(tmp_path / "f"), str(tmp_path / "o.mp4")
    with open(paper, "w", encoding="utf-8") as f: json.dump({"fps": 25, "frames": 250, "shots": shots}, f)
    assert LL._run_draw(paper, d, 0, 250)["frames"] == 250
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-start_number", "0", "-i", os.path.join(d, "f%05d.jpg"), "-pix_fmt", "yuv420p", "-preset", "ultrafast", out], check=True)
    fr = CK.frames(out); assert max(long for _at, long in fr["runs"]) < CK.STILL_RUN_S
    assert CK.read_words(CK._frame_at(out, 5.0), "subscribe")["found"] and not CK.read_words(CK._frame_at(out, 7.0), "subscribe")["found"]

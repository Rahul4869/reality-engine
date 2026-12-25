"""JOB 61, THE JOINED FILM (24 Dec 2026): each time twelve finished story Shorts stand that are in no joined film yet, one wide film of them is made by itself: the best first, an opening of its own, one spoken link between
two stories, chapters, its own ending, title and thumbnail, wide frames from the KEPT masters, at most Rs 150, never the same join twice. Offline only, nothing is paid (WI_FAKE=1)."""
import json, os, subprocess
import pytest
from whatifs import core, joinfilm as JF, publicdoor as DOOR, release as REL, setfilm as SF, setjudge as SJ, setplan as SPL, storyshort as ST


def on(setting):
    for k, v in (("SET_ON", "TRUE"), ("JOINED_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE")): setting(k, v)

def _master(path, k, secs=4.0):
    """A stand-in Short: an upright film of one colour that moves, with a tone, so its joins can be measured."""
    hue = (k * 29) % 360
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s=540x960:r=30:d={secs}", "-f", "lavfi", "-i", f"sine=frequency={300 + 40 * k}:sample_rate=48000:duration={secs}",
                    "-vf", f"hue=h={hue}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path], check=True, timeout=120)
    return path

def shorts(n, views=None, start=0):
    """n finished story Shorts on record: made, kept in the stand-in Drive, public, passed by the film judge, each with its story."""
    from whatifs import publish as PUB
    out = []
    for i in range(start, start + n):
        sid = f"ST2612{i:04d}"; wd = os.path.join(core.WORK, sid); os.makedirs(wd, exist_ok=True); p = _master(os.path.join(wd, f"{sid}.mp4"), i)
        PUB.drive_upload(p, f"{sid}.mp4"); sha = REL.sha(p)
        core.store().append("Specials", [{"id": sid, "kind": "short", "title": f"What if day {i + 1} went strange", "status": "POSTED", "made": f"2026-12-{1 + i % 28:02d}T10:00:00Z", "sha": sha, "file": f"drive:{sid}.mp4",
                                          "yt_id": f"yt{i:05d}", "views_7d": str((views or {}).get(i, 100 + i))}])
        core.store().append(ST.TAB, [{"kind": "story", "short_id": sid, "json": json.dumps({"title": f"Day {i + 1}", "moment": "you wake up", "power": "time stops", "beats": [{"lines": [{"say": "You wake up."}, {"say": "It stops."}]}]})}])
        DOOR.record(sid, "pass", digest=sha); out.append(sid)
    return out

@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(JF, "LENGTH_S", (30.0, 16 * 60.0))      # stand-ins of 4 s, not 30 to 59: the film is shorter, every other check stands
    monkeypatch.setenv("FAL_KEY", "made-up")      # the narrator's voice, as the story road's tests have it (offline: nothing is called)


def test_twelve_finished_shorts_are_needed_and_the_best_comes_first(setting):
    on(setting); ids = shorts(11, views={4: 9000}); assert not JF.due() and SF.due() != "join"
    ids += shorts(1, start=11); got = [r["id"] for r in JF.finished()]
    assert JF.due() and SF.due() == "join" and len(got) == 12 and got[0] == ids[4]      # the most seen first

def test_a_short_the_judge_did_not_pass_or_that_is_not_public_is_not_joined(setting):
    on(setting); ids = shorts(12); DOOR.record(ids[3], "fail", digest="x"); core.store().update("Specials", "id", ids[5], {"yt_id": ""})
    got = [r["id"] for r in JF.finished()]; assert ids[3] not in got and ids[5] not in got and len(got) == 10 and not JF.due()

def test_its_words_are_checked_before_anything_is_made():
    good = json.loads(__import__("whatifs.fakes", fromlist=["x"])._fake_join("STORY 1 STORY 2 STORY 3")); assert JF.words(good, 3)["links"] == good["links"]
    for bad, why in ((dict(good, links=good["links"][:1]), "links"), (dict(good, opening="Hi."), "opening"), (dict(good, ending=good["ending"] + " Subscribe for more."), "ask"),
                     (dict(good, title="The verdict on twelve days"), "old show"), (dict(good, title=""), "title")):
        with pytest.raises(JF.Held): JF.words(bad, 3)

def test_it_costs_at_most_rs_150_by_its_lines():
    pr = JF.price(30 * 2 / ST.WPS + 11 * 24 / ST.WPS); assert pr["inr"] <= JF.MOST_INR and pr["lines"]["pictures"] == 0 and pr["lines"]["clips"] == 0 and pr["lines"]["check"] == 0
    print("joined film, the most by line (Rs):", pr["lines"], "sum", pr["inr"])

def test_one_is_made_by_itself_wide_with_chapters_links_ending_and_thumbnail_and_passes_its_check(setting, short):
    on(setting); ids = shorts(12, views={7: 5000}); r = SF.run(); assert r["did"] == "join" and r["ok"], r
    row = next(x for x in core.store().rows("Specials") if x.get("format") == JF.FORMAT); m = json.loads(row["line_map"])
    assert row["kind"] == SJ.KIND and m["shorts"][0] == ids[7] and sorted(m["shorts"]) == sorted(ids) and m["key"] == JF.key(ids) and len(m["chapters"]) == 12 and len(m["joins"]) == 2 * 12
    assert row["title"] and row["cover"].startswith("drive:") and row["file"].startswith("drive:") and row["status"] == DOOR.NO_VERDICT and row["script"].count("\n") == 12      # opening, 11 links, ending
    path, _d = REL.master(row); size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", path], capture_output=True, text=True).stdout.strip()
    assert size == "1920x1080" and "0:00 " in row["premise"] and all(f"shorts/yt{int(i[-4:]):05d}" in row["premise"] for i in ids)
    st, ev = SJ.verdict(row["id"]); assert st == "pass", ev
    assert not JF.due() and SF.due() != "join"      # the same twelve are never joined twice

def test_a_join_that_goes_black_fails_its_check(short, tmp_path):
    a, b = _master(str(tmp_path / "a.mp4"), 1, 20), str(tmp_path / "b.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-vf", "scale=1920:1080,setsar=1,drawbox=enable='between(t,9,11)':c=black:t=fill", "-af", "volume=6", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", b], check=True)
    bad, m = JF.measure(b, {"chapters": [[0, "a"]], "joins": [10.0]}); assert any("goes black" in x for x in bad) and any("chapters" in x for x in bad), bad

def test_a_loudness_no_is_mended_once_then_it_stands(setting, short, monkeypatch):
    on(setting); shorts(12); assert SF.run()["ok"]; row = next(x for x in core.store().rows("Specials") if x.get("format") == JF.FORMAT)
    new = DOOR._mended(row["id"], {"why": "it is -30.0 LUFS loud; -17 to -11"}, DOOR.SETFILM); assert new and os.path.exists(new)
    row = next(x for x in core.store().rows("Specials") if x["id"] == row["id"]); assert "mended" in row["checks"] and JF.again(row, "it is -30 LUFS loud") == ""
    assert JF.again(dict(row, checks=""), "the join at 40 s goes black") == ""      # a no that a second loudness cannot mend stands

def test_as_often_as_there_are_twelve_and_no_short_is_in_two(setting, short):
    on(setting); first = shorts(12); assert SF.run()["ok"]; assert not JF.due()
    second = shorts(12, start=12); assert JF.due() and SF.run()["ok"]
    films = JF.joined(); assert len(films) == 2 and not set(films[0][1]) & set(films[1][1]) and set(films[0][1]) == set(first) and set(films[1][1]) == set(second)

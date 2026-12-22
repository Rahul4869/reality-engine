"""FORM E "THE COUNTED EVENT" (22 Dec 2026), task 6: the sample cards are written in the very words the Short would buy its pictures and clips with, pass the sample maker's own check and buy
nothing; the free frame sheet shows question, counter and label where the film will show them."""
import json, os, re, subprocess, sys, wave
import pytest
from whatifs import core, looks as LK, samplekinds as SK, samples as SMP, shorts2 as SH
from tests.test_form2_form import T1
from tests.test_form2_plan import planned, tl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def tool():
    import importlib
    return importlib.import_module("tools.form2_samples")

def _inr(card): return round(sum(SK.KINDS[i["kind"]]["bound"] for i in card["items"]) * SMP.USD_INR_FLOOR, 2)


# ---------------------------------------------------------------- the cards
def test_the_first_pictures_card_asks_what_the_short_would_buy_first():
    F = tool(); c = F.first_card("form2-first-1"); assert SMP.check_card(c) == [] == SMP.check_card(c, {}) and c["step"] == "stills" and [i["key"] for i in c["items"]] == ["T1.first", "T3.first", "T2.first"]      # the design's own order
    light = SH._f1l()["tail"]; assert c["items"][0]["text"] == LK.words(planned()["shots"][0], light) and all(i["kind"] == LK.FIGURE_KIND and "refs" not in i and LK.plain(light)[:40] in i["text"] and "No people" in i["text"] for i in c["items"])
    assert _inr(c) == 21.06 and _inr(F.first_card("form2-first-1", ("T1", "T3"))) == 14.04

def test_the_ten_seconds_are_three_pictures_on_the_first_one_then_three_whole_clips_and_one_voice(setting):
    F = tool(); setting("SHORT_VOICE_D", "voice_google|Somebody"); a = F.ten_pictures("form2-ten-1"); assert SMP.check_card(a) == [] == SMP.check_card(a, {}) and a["step"] == "r1s1"
    assert [(i["key"], i.get("refs")) for i in a["items"]] == [("T1.f0", None), ("T1.f1", ["T1.f0"]), ("T1.f2", ["T1.f0"])]
    shots = planned()["shots"]; assert [i["text"] for i in a["items"]] == [LK.words(shots[0], SH._f1l()["tail"])] + [LK.words(dict(s, ref=True)) for s in shots[1:3]]
    b = F.ten_clips("form2-ten-1", "123456"); known = {k: f"123456/{k}.png" for k in ("T1.f0", "T1.f1", "T1.f2")}; assert SMP.check_card(b, known) == [] and b["prev_runs"] == ["123456"] and b["card_id"] == a["card_id"]
    assert [(i["key"], i["kind"], i.get("start")) for i in b["items"][:3]] == [(f"T1.clip{k}", LK.clip_kind(), f"T1.f{k}") for k in range(3)] and [i["text"] for i in b["items"][:3]] == [LK.clip_words(s) for s in shots[:3]]
    v = b["items"][3]; assert (v["kind"], v["voice"]) == ("voice_google", "Somebody") and v["text"] == " ".join(x["line"] for x in T1["beats"][:2]) and len(b["items"]) == 4      # the cell's voice, never a name typed here
    assert _inr(a) == 21.06 and _inr(b) == round((3 * SK.KINDS[LK.clip_kind()]["bound"] + 0.05) * 117, 2)

def test_the_cards_on_the_branch_are_the_ones_the_tool_prints_and_it_prints_nothing_else(tmp_path):
    F = tool(); d = os.path.join(ROOT, "DUET", "form2_samples"); read = lambda n: json.load(open(os.path.join(d, n), encoding="utf-8"))
    assert read("first_T1_T3.json") == F.first_card("form2-first-1", ("T1", "T3")) and read("ten_pictures.json") == F.ten_pictures("form2-ten-1")
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "form2_samples.py"), "first", "form2-first-1", "T1", "T3"], cwd=ROOT, env=dict(os.environ, WI_FAKE="1", WI_WORK=str(tmp_path)), capture_output=True, text=True, timeout=120)
    assert p.returncode == 0 and json.loads(p.stdout) == read("first_T1_T3.json"), p.stderr[-500:]
    assert not os.path.exists(os.path.join(ROOT, "samples", "card.json"))                      # no card stands where the workflow reads one: nothing can be started from this branch by mistake

def test_the_other_two_topics_open_as_the_design_wrote_them():
    F = tool(); t = F.TOPICS; assert t["T1"] == T1 and [t[k]["title"] for k in ("T2", "T3")] == ["What If the Solar Storm of 1859 Hit Tonight?", "What If All the Ice on Earth Melted?"]
    assert t["T2"]["beats"][0]["count"] == "17:36:00 TO IMPACT" and t["T3"]["beats"][0]["count"] == "SEA LEVEL +0 M" and "arc" in t["T2"]["beats"][0]["picture"] and "Florida: the green peninsula" in F.first_card("form2-first-1", ("T3",))["items"][0]["text"]


# ---------------------------------------------------------------- the free frame sheet and the ten seconds
def test_the_frame_sheet_shows_the_words_at_each_of_the_four_moments(tmp_path):
    from PIL import Image
    import numpy as np
    F = tool(); out = F.frames(str(tmp_path)); assert [os.path.basename(p) for p in out] == ["T1_at_00.0s.png", "T1_at_02.0s.png", "T1_at_05.0s.png", "T1_at_20.0s.png", "T1_four_moments.png"]
    shots = []
    for p in out[:4]:
        im = np.asarray(Image.open(p).convert("RGB")).astype(int); assert im.shape == (1920, 1080, 3); ground = im[900, 5]; ink = np.abs(im - ground).sum(axis=2) > 120
        assert ink[:480].mean() > 0.02, p                                                       # the question and the counter stand in the top quarter, from the first frame on
        shots.append(im)
    assert np.abs(shots[0][:480] - shots[1][:480]).max() > 120                                     # the counter has run on
    ink = [(np.abs(im[340:440] - im[900, 5]).sum(axis=2) > 120).mean() for im in shots]; assert ink[3] > 0.1 and max(ink[:3]) < 0.01, ink      # under the counter a headline label stands at 20 s, and none in the first scene
    w, h = Image.open(out[4]).size; assert w > h

def _stand_ins(d, secs=5.0):
    for k, c in enumerate(("0x5080a0", "0x806040", "0x408060")): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={c}:s=432x768:r=24:d={secs}", "-pix_fmt", "yuv420p", os.path.join(d, f"T1.clip{k}.mp4")], check=True)
    with wave.open(os.path.join(d, "T1.voice.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b"\x10\x05" * int(24000 * 10.4))

@pytest.mark.parametrize("voice", [True, False])
def test_the_ten_seconds_are_joined_from_the_bought_files_with_and_without_the_narrator(tmp_path, voice):
    from whatifs import media as MD
    F = tool(); _stand_ins(str(tmp_path)); out = F.film(str(tmp_path), str(tmp_path / "ten.mp4"), voice=voice)
    say = lambda *a: subprocess.run(["ffprobe", "-v", "error", *a, "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split()
    assert abs(float(say("-show_entries", "format=duration")[0]) - 10.0) < 0.1 and ("audio" in " ".join(say("-show_entries", "stream=codec_type"))) == voice
    os.remove(tmp_path / "T1.clip1.mp4")
    with pytest.raises(FileNotFoundError): F.film(str(tmp_path), str(tmp_path / "no.mp4"))      # a missing clip is said, never a hole in the film


# ---------------------------------------------------------------- the clips the judge will need can be committed
def test_the_bases_of_its_judge_are_not_hidden_from_git_as_film_files():
    """git reads .gitignore from the top and the last line that fits wins: the exception for form E's folder stands after the line that hides every .mp4."""
    from whatifs import filmjudge as FJ
    ls = [l.strip() for l in open(os.path.join(ROOT, ".gitignore"), encoding="utf-8")]; mine = "!" + os.path.relpath(FJ.JUDGES["E"]["bases"], ROOT).replace(os.sep, "/") + "/*.mp4"
    assert mine in ls and ls.index(mine) > ls.index("*.mp4") and not any(l == "*.mp4" for l in ls[ls.index(mine):])

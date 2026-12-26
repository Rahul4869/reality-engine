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

def test_the_practice_writer_answers_every_step_of_a_paper_and_the_check_and_an_order_of_two(tmp_path):
    """On the second six days the half-price orders and the look at the stills got an answer to another question: 19 papers refused, one film never judged, all by the practice world."""
    from tools import livesim_film as LF, livesim_long as LL
    from whatifs import clickrules as CR, comiccheck as CK, comicwrite as CW
    idea = {"title": "What If You Mended Every Basket For Years", "wish": "to be noticed", "engine": "grows", "palette": "warm", "opening": "line", "ending": "warm"}; steps = []; LL.NOW["says"] = LL._answers()(idea)
    def ask(role, prompt, system="", step="", **k): steps.append(step); return json.loads(LL.answer(f"comic_{step}", prompt, system))
    try:
        got = CW.run(idea, "SCPRACTICE", ask=ask, spent=lambda ep: 0.0, keep=0, stop=5000, work=str(tmp_path / "w"), tries=(2, 1)); assert len(got["lines"]) > 100 and {"spine", "choose", "words", "readers"} <= set(steps)
        LF.SAID.update({"first": '{"a": 1}', "second": '{"b": 2}'}); body = json.dumps({"requests": [{"custom_id": x, "params": {"messages": [{"role": "user", "content": c}]}} for x, c in (("1", "second"), ("2", [{"type": "text", "text": "first"}]))]})
        assert LF.hint("POST", "https://api.anthropic.com/v1/messages/batches", body)["texts"] == ['{"b": 2}', '{"a": 1}']
        assert CK.read_look(json.loads(LL.look(CK.STILLS_Q)), "still", CK.STILLS) == [] and json.loads(LL.look(CR.PAINTED_LOOK_Q.replace("{words}", "GET OUT")))["words"] == "GET OUT" and LL.look("What is this?") is None
    finally: LL.NOW.clear(); LF.SAID.clear()

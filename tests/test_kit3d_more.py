"""Mends after part A: a paper's own places count in the checker, and one word is one deed."""



def test_a_deed_written_as_one_word_is_one_deed_not_its_letters():
    import json, os, sys
    stage = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
    sys.path.insert(0, stage)
    import soften
    with open(os.path.join(stage, "lists.json"), encoding="utf-8") as f: L = json.load(f)
    for word in ("stand", "run"):
        paper = {"place": "ice_street", "cast": {"me": {"look": {"is": "man"}}}, "shots": [{"n": 1, "who": {"me": {"at": next(iter(L["places"]["ice_street"]["spots"])), "do": word}}}]}
        out, lines = soften.soften(paper, L)
        do = out["shots"][0]["who"]["me"].get("do", [])
        assert len(do) <= 1, (word, do)
        assert not [l for l in lines if '"asked": "%s"' % word[0] in l], lines



def test_the_checker_knows_a_place_the_paper_grew_itself_and_takes_a_shot_numbered_by_a_number(tmp_path):
    import json, os, subprocess, sys
    stage = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage3d")
    hall = {"form": "place", "name": "great_room", "kind": "inside", "ground": {"size": [8, 8]}, "walls": {"height": 3}, "parts": [], "spots": {"mid": [0, 0, 0, "stand"]}}
    paper = {"place": "great_room", "cast": {"me": {"look": "man"}}, "grown": {"places": {"great_room": hall}},
             "shots": [{"n": 1, "from": "+0", "who": {"me": {"at": "mid"}}, "cam": {"on": "me", "size": "full"}}]}
    a, b = tmp_path / "p.json", tmp_path / "w.json"
    a.write_text(json.dumps(paper), encoding="utf-8"); b.write_text(json.dumps([[0.2, "one"], [3.0, "end"]]), encoding="utf-8")
    r = subprocess.run([sys.executable, os.path.join(stage, "check.py"), str(a), str(b)], capture_output=True, text=True, cwd=stage, timeout=200)
    assert "Traceback" not in r.stderr, r.stderr[-800:]
    assert "there is no place" not in r.stdout, r.stdout

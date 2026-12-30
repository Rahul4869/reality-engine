"""THE LAST REPLY IS SEEN (27 Dec 2026): the last line a person says keeps its picture for its whole length and 0.6 s more, at least 1.5 s, taken from the narrator pictures after it. Made-up rows and clock; no drawing."""
from whatifs import comicstage as CG

def row(line_i, who="hero", size="face", on="hero", action="talk"):
    return {"line": line_i, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": "day",
            "camera": {"view": "front", "on": on, "size": size, "move": "still"},
            "who": [{"person": who, "spot": "left", "to_spot": None, "action": action, "target": None, "faces": "you", "face": "calm", "holds": None}],
            "things": [], "insert": None, "beats": [], "wants": "he answers", "sound": ""}

def clock():
    """Narrator 0-4 s, hero's one-word reply 4.0-4.3 s, narrator 4.3-12 s; one word a second."""
    words, lines = [], []
    spans = [(0.0, 4.0, ""), (4.0, 4.3, "hero"), (4.3, 8.3, ""), (8.3, 12.0, "")]
    for t0, t1, who in spans:
        first = len(words)
        if who:
            words.append({"w": "No", "t0": t0, "t1": t1})
        else:
            n = round(t1 - t0)
            for k in range(n):
                words.append({"w": "word", "t0": round(t0 + k * (t1 - t0) / n, 3), "t1": round(t0 + (k + 1) * (t1 - t0) / n, 3)})
        lines.append({"first": first, "last": len(words) - 1, "who": who})
    return {"words": words, "lines": lines}

def rows(**kw):
    return [row(0, action="idle"), row(1, **kw), row(2, action="idle"), row(3, action="idle")]

def test_the_reply_is_seen_for_its_length_and_more_without_a_longer_film():
    p = CG.paper(rows(), clock(), 0)
    assert p["frames"] == 300
    s = p["shots"][1]
    assert s["from"] == 100
    assert s["to"] - s["from"] >= 38
    assert s["to"] >= round((4.3 + 0.6) * 25)
    assert p["shots"][-1]["to"] == 300 and sum(x["to"] - x["from"] for x in p["shots"]) == 300
    assert p["shots"][2]["from"] == s["to"] and p["shots"][2]["to"] - p["shots"][2]["from"] < round(4.0 * 25)
    assert not p.get("faults")

def test_a_long_reply_needs_only_the_0_point_6():
    ck = clock()
    ck["words"][4]["t1"] = 7.0
    ck["lines"][1]["last"] = 4
    for w in ck["words"][5:]:
        w["t0"] = round(w["t0"] + 2.7, 3); w["t1"] = round(w["t1"] + 2.7, 3)
    ck["lines"][2] = {"first": 5, "last": 8, "who": ""}
    ck["lines"][3] = {"first": 9, "last": len(ck["words"]) - 1, "who": ""}
    p = CG.paper(rows(), ck, 0)
    s = p["shots"][1]
    assert s["to"] - s["from"] >= round(3.6 * 25) and p["shots"][-1]["to"] == p["frames"] == round(14.7 * 25)

def test_a_camera_not_on_the_speakers_face_or_chest_is_a_fault():
    for size, on in (("whole", "hero"), ("room", "hero"), ("waist", "note")):
        p = CG.paper(rows(size=size, on=on), clock(), 0)
        assert any("last reply" in f for f in p.get("faults", [])), (size, on, p.get("faults"))
    for size in ("face", "waist", "eyes"):
        p = CG.paper(rows(size=size), clock(), 0)
        assert not any("last reply" in f for f in p.get("faults", [])), (size, p.get("faults"))

def test_no_person_line_means_no_reply_to_hold():
    ck = clock()
    for ln in ck["lines"]: ln["who"] = ""
    p = CG.paper(rows(), ck, 0)
    assert p["shots"][1]["to"] == round(4.3 * 25) and not p.get("faults")

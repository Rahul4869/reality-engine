"""Job 120 seam 6: what the early look says of a scene is the viewer's own sentence over the story's words; K83's line for a petty one (a note) goes to the public log with its kind alone. Offline."""
from whatifs import earlylook as EL


def test_the_public_line_of_a_petty_scene_holds_no_word_the_viewer_said(capsys, tmp_path):
    weak = [{"n": 2, "why": "too small: Orla by the copper gate", "shows": ""}, {"n": 3, "why": "the light jumps where the ferry sinks", "shows": ""}, {"n": 4, "why": "nobody knows who speaks", "shows": ""}]
    left = EL._petty({"id": "F7"}, str(tmp_path), {"shots": [], "fields": {}}, {}, weak)
    out = capsys.readouterr().out
    assert [x["n"] for x in left] == [4] and out.count("a note") == 2      # the petty ones are notes, as K83 has it
    assert not any(w in out.lower() for w in ("orla", "copper", "gate", "ferry", "sinks"))      # the log is public: their kind, never the viewer's words

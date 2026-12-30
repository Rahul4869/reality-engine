"""RULES 76 to 78 (30 Dec 2026): what a whole film drawn by the program alone still did wrong on the phone. No key, no network, nothing bought."""
import copy
import cv2, numpy as np
from whatifs import paintcut as PC, paintplan as PP


def _wide_pic(p):
    im = np.zeros((900, 1600, 3), np.uint8); im[:, :300] = (0, 200, 255); im[:, 1200:1500] = (90, 90, 230); cv2.imwrite(str(p), im); return str(p)


def test_what_the_view_was_told_to_look_at_is_seen_before_the_face(tmp_path):
    pic = _wide_pic(tmp_path / "m.png"); fields = {"m": {"pic": pic, "moment": True, "face": [.85, .3]}}
    P = {"w": 1080, "h": 1920, "secs": 1.8, "cam": {"push": [1, 1]}, "layers": [{"pic": pic, "near": 0}]}
    old = PC._face_at; PC._face_at = lambda f, n, q: [.85, .3]
    try:
        far = PC._pan(copy.deepcopy(P), {"n": 1, "t0": 5.0, "layers": [{"place": "m"}], "look_at": [.2, .6]}, fields, None)
        near = PC._pan(copy.deepcopy(P), {"n": 1, "t0": 5.0, "layers": [{"place": "m"}], "look_at": [.8, .5]}, fields, None)
    finally: PC._face_at = old
    way = far["layers"][0]["path"]; w = PC._wide(pic) / PC.W
    seen = lambda x: .5 + (.5 - x) / w      # the part of the painting in the middle of the frame
    assert seen(way[0][1]) < .2 and abs(seen(way[-1][1]) - .84) < .03 and way[1][0] > .15
    assert "pan" not in near["layers"][0]      # both fit into the frame: it stands round the face as before


def test_nobody_vanishes_between_two_views_of_one_place():
    s = [{"n": 1, "cuts": [{"secs": 2.0, "layers": [{"place": "quay"}, {"alive": "boy", "from": [.3, .86], "to": [.5, .92], "size": .7, "to_size": .98, "t0": .5, "t1": 1.2}, {"piece": "dust"}]}, {"secs": 1.0, "layers": [{"place": "quay"}, {"piece": "drops"}]}]},
         {"n": 2, "cuts": [{"secs": 1.0, "layers": [{"place": "quay"}, {"alive": "boy", "to": [1.4, .9]}]}, {"secs": 1.0, "layers": [{"place": "quay"}]}]},
         {"n": 3, "cuts": [{"secs": 1.0, "layers": [{"place": "quay"}, {"alive": "boy"}]}, {"secs": 1.0, "layers": [{"place": "sea"}]}]}]
    PP.nobody_vanishes(s)
    assert s[0]["cuts"][1]["layers"] == [{"place": "quay"}, {"alive": "boy", "from": [.5, .92], "to": [.5, .92], "size": .98, "to_size": .98}, {"piece": "drops"}]
    assert s[1]["cuts"][1]["layers"] == [{"place": "quay"}] and s[2]["cuts"][1]["layers"] == [{"place": "sea"}]      # he ran out of the picture; another place
    s = [{"n": 1, "cuts": [{"layers": [{"place": "quay"}, {"poses": ["a", "b"], "when": [0, 1], "at": [[.4, .9], [.5, .9]], "size": [.7, .9]}]}, {"layers": [{"place": "quay"}]}]}]
    PP.nobody_vanishes(s); assert s[0]["cuts"][1]["layers"][1] == {"alive": "b", "at": [.5, .9], "size": .9}


def test_a_painting_alone_is_not_risen_through_at_a_close_ups_size():
    P = {"w": 1080, "h": 1920, "secs": 1.4, "cam": {"word": "rise", "keys": [[0, .5, .6, 1.6, 0, "io"], [1.4, .5, .4, 1.6, 0, "lin"]]}}
    alone = PC._cam(P, {"n": 1, "secs": 1.4, "camera": "rise", "layers": [{"place": "deck"}, {"change": {"from": "deck", "to": "deck2"}}]})
    him = PC._cam(P, {"n": 1, "secs": 1.4, "camera": "rise", "layers": [{"place": "deck"}, {"alive": "boy", "size": "large"}]})
    assert max(k[3] for k in alone["keys"]) <= PC.RISE_ALONE and max(k[3] for k in him["keys"]) > 1.3


def test_an_empty_flash_gives_its_time_to_the_view_beside_it():
    s = [{"n": 1, "secs": 2.1, "layers": [{"place": "hall"}], "camera": "push", "cuts": [{"secs": .3, "layers": [{"place": "hall"}, {"piece": "dust"}], "camera": "push", "size": "large"}, {"secs": 1.8, "layers": [{"place": "he_flies"}], "camera": "pull", "size": "whole"}]},
         {"n": 2, "cuts": [{"secs": .3, "layers": [{"alive": "boy"}]}, {"secs": .3, "layers": [{"place": "hall"}]}, {"secs": 1.0, "layers": [{"face": "boy_shout"}]}]}]
    PP.nobody_vanishes(s)
    assert "cuts" not in s[0] and s[0]["layers"] == [{"place": "he_flies"}] and s[0]["camera"] == "pull" and s[0]["secs"] == 2.1
    assert [q["secs"] for q in s[1]["cuts"]] == [.3, 1.3]

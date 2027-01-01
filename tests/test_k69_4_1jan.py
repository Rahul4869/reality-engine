"""K69 4: a long film the owner took down himself (his "Take it down": private on YouTube, its row still POSTED) gets no Part 2 that tells its story on, with its people and its ending, and links to it. Offline; the films are invented."""
from whatifs.org import risk as RISK
from tests.test_part2_1jan import H, NOW, film, parts, quiet, tick, work      # noqa: F401 (the fixtures of the Part 2 tests)


def test_a_film_he_took_down_gets_no_part_2(monkeypatch):
    film("SF1", 73 * H, 5200)
    RISK.his_own("yt_SF1", now=NOW - 10 * H)
    tick(monkeypatch); tick(monkeypatch)
    assert parts() == [], "a Part 2 was ordered for a film he took down"

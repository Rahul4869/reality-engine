"""LONG L6 (COMPANY_AUDIT_L G3): the long video's font step retries and the fonts are cached like the models; a film drawn with a fallback font says
so on its record (core.note_degraded -> the episode's notes). No network."""
import os, yaml
from whatifs import core, media as M

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_a_film_drawn_without_the_house_font_says_so_once(tmp_path, monkeypatch):
    core.take_degraded(); monkeypatch.chdir(tmp_path)
    M.font(40); assert not [x for x in core._degraded if x.startswith("plain font")]          # no fonts folder: the house fonts were never fetched here
    (tmp_path / "fonts").mkdir()                                                            # the job made the folder; the download failed
    for size in (40, 64, 90): M.font(size); M.font(size, bold=False)
    notes = [x for x in core.take_degraded() if x.startswith("plain font")]
    assert len(notes) == 2 and any("Anton-Regular.ttf missing" in x for x in notes) and any("Inter-Bold.ttf missing" in x for x in notes), notes


def _steps(wf, job):
    return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", wf), encoding="utf-8"))["jobs"][job]["steps"]


def test_the_long_videos_font_step_retries_and_its_fonts_are_cached():
    for wf, job in (("pipeline.yml", "produce"), ("fix.yml", "fix"), ("special.yml", "special"), ("checks.yml", "guard_and_rehearsal")):      # REVIEW1 B11: + the Shorts' job and the rehearsal
        steps = _steps(wf, job); i = next(k for k, s in enumerate(steps) if str(s.get("name", "")).startswith("Tools"))
        cache = [s for s in steps[:i] if str(s.get("uses", "")).startswith("actions/cache@") and (s.get("with") or {}).get("path") == "fonts"]
        assert cache and cache[0]["with"]["key"].startswith("fonts-"), (wf, "no fonts cache before the font step")
        lines = [l for l in steps[i]["run"].splitlines() if "curl" in l]
        assert len(lines) == 2 and all("--retry 4" in l and "--retry-all-errors" in l and ".part" in l and "&& mv" in l and l.lstrip().startswith("[ -s fonts/") for l in lines), (wf, lines)

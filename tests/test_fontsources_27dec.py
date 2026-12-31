"""No font is fetched from one source alone (27 Dec 2026): every workflow line that fetches a font asks a second place when the first fails. No network."""
import glob, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_every_font_fetch_in_every_workflow_has_a_second_source():
    seen = 0
    for path in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
        for line in open(path, encoding="utf-8").read().splitlines():
            if not ("curl" in line or "wget" in line) or not ("Anton-Regular" in line or "Inter-Bold" in line): continue
            seen += 1
            first, sep, second = line.partition(" || curl ")
            assert sep and "github.com/google/fonts" in first and "cdn.jsdelivr.net/gh/google/fonts@main" in second, (os.path.basename(path), line)
            assert line.count("--retry 4 --retry-delay 5 --retry-all-errors") == 2 and line.count(".part") == 3 and "&& mv " in line, (os.path.basename(path), line)
    assert seen >= 20, seen

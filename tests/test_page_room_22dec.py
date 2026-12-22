"""G2 step 2 (22 Dec 2026): the page his phone loads whole at every opening (dash.publish -> worker.js, no-store) carries nothing he never sees. The
sample snapshot is drawn only when the page is opened as a file on a computer, so it is a file of its own beside the page."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "mission_control", "mission_control.html")
SAMPLE = os.path.join(ROOT, "mission_control", "sample.js")


def _read(p): return open(p, encoding="utf-8").read()


def test_the_sample_snapshot_is_not_sent_to_his_phone():
    page, sample = _read(PAGE), _read(SAMPLE)
    assert "DEMO = {" not in page and "DEMO." not in page and "Weighed 400 Kilos" not in page
    assert "const DEMO = {" in sample and all(f"DEMO.{k} = " in sample for k in ("needs", "info", "settled", "money.whatsapp", "money.machine", "money.treasury"))


def test_the_page_asks_for_the_sample_only_when_it_is_opened_as_a_file():
    """Served, the page may load no script of its own address (worker.js: script-src 'unsafe-inline'): the request stands behind the file: question alone."""
    page = _read(PAGE)
    assert page.count('s.src = "sample.js"') == 1 and "<script src" not in page
    assert page.count("sampleSnap()") == 1 and 'if (location.protocol === "file:") { this.demo = true; return structuredClone(await sampleSnap()); }' in page


def test_the_older_pages_size_limit_stands():
    assert len(_read(PAGE).encode("utf-8")) < 150_000

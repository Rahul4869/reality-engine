"""LONG L7 (COMPANY_AUDIT_L G4, G5): the release job installs only what it runs (its run under that line: tests/test_job_imports.py, scenario
"release"); the models' cache key changes when the list of models the code loads changes."""
import glob, os, re, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows")
LOADERS = {"whatifs/voice.py": "hexgrad/Kokoro-82M", "whatifs/tts_gemini.py": "facebook/wav2vec2-base-960h", "whatifs/media.py": "depth-anything/Depth-Anything-V2-Small-hf"}
ELSEWHERE = ["whatifs/cloud_motion.py", "whatifs/cloud_pictures.py"]          # FREE MOTION (22 Dec 2026): loads its model on the free machine, from a disk of its own there; GitHub downloads and caches nothing of it


def _src(p): return open(os.path.join(ROOT, p), encoding="utf-8").read()


def test_the_release_job_installs_only_what_it_runs():
    job = yaml.safe_load(_src(".github/workflows/pipeline.yml"))["jobs"]["release"]; text = str(job["steps"])
    for gone in ("./.github/actions/ffmpeg", "fonts/", "huggingface", "torch", "requirements.txt"): assert gone not in text, gone
    assert any("pip install" in str(s.get("run", "")) for s in job["steps"]) and "python -m whatifs.cli \"$RELEASE_ACTION\"" in text


def test_the_models_cache_is_keyed_on_the_list_of_models_the_code_loads():
    listed = [l.strip() for l in _src(".github/hf-models.txt").splitlines() if l.strip()]
    assert sorted(listed) == sorted(LOADERS.values()), listed
    for f, mid in LOADERS.items(): assert mid in _src(f), (f, mid)
    callers = sorted({p.replace(os.sep, "/").split(ROOT.replace(os.sep, "/") + "/")[-1] for p in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True)
                      if re.search(r"from_pretrained\(|snapshot_download\(|pipeline\(\"[a-z-]+\", model=", open(p, encoding="utf-8").read())})
    assert callers == sorted([*LOADERS, *ELSEWHERE]), f"a new model loader: name its model in .github/hf-models.txt and here ({callers})"
    seen = 0
    for p in sorted(glob.glob(os.path.join(WF, "*.yml"))):
        for name, job in (yaml.safe_load(open(p, encoding="utf-8")).get("jobs") or {}).items():
            for s in job.get("steps") or []:
                w = s.get("with") or {}
                if w.get("path") == "~/.cache/huggingface":
                    seen += 1; assert w.get("key") == "models-${{ hashFiles('.github/hf-models.txt') }}" and w.get("restore-keys") == "models-", (p, name, w)
    assert seen >= 1

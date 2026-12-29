"""RULES 16 and 40: whoever reads or watches for the pipeline is the audience that clicks such films. No tired, bored, sleepy or midnight person is asked."""
import glob
import importlib
import os
import pkgutil
import re

import whatifs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = re.compile(r"\btired\b|midnight\b|\brotten\b|\bsleepy\b|\bin bed\b|\ba bored\b|\bbored (?:ai )?(?:stranger|viewer|reader|person)", re.I)


def _texts(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, (tuple, list)):
        for x in v:
            if isinstance(x, str):
                yield x


def test_none_of_the_words_stands_in_a_prompt_constant_or_a_story_guide():
    found, seen = [], 0
    for m in pkgutil.walk_packages(whatifs.__path__, "whatifs."):
        mod = importlib.import_module(m.name)
        for name, v in vars(mod).items():
            if not name.isupper():
                continue
            for text in _texts(v):
                if " " not in text or "\\b" in text:      # a name or a pattern, not a text anybody reads
                    continue
                seen += 1
                if (hit := WORDS.search(text)):
                    found.append(f"{m.name}.{name}: {text[max(0, hit.start() - 60):hit.end() + 40]!r}")
    for path in glob.glob(os.path.join(ROOT, "whatifs", "data", "story", "*.md")):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        seen += 1
        found += [f"{os.path.basename(path)}: {text[max(0, h.start() - 60):h.end() + 40]!r}" for h in WORDS.finditer(text)]
    assert seen > 200 and not found, "\n".join(found)

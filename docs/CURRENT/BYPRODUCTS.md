# BYPRODUCTS - what the build made besides the videos

This paper is for a buyer who wants to know what the package holds that is useful beyond one channel, and what must be replaced to use it on another subject. It states no price and makes no promise: a figure or a promise here would be a guess.

Each item: what it is, and what you need to use it.

## The departments' prompts

What it is: the instructions each department of the organisation (the writers, the board, the research department, the showrunner, the judges) is given, as code in `whatifs/` and in the folder `whatifs/org/`. They are the result of many reviewed revisions. What you need: a Claude key (`ANTHROPIC_KEY`) and your own subject; the prompts that name the show are read from the cell `CHANNEL_NAME`.

## The checks

What it is: code that refuses a result instead of hoping - the truth registry (`whatifs/truth.py`), the guide checker (`tools/guide_check.py`), the package scan (`tools/package.py`) and the tests in `tests/`. What you need: Python and `python -m pytest`; no key (the tests run in fake mode).

## The release sheet

What it is: the tab `Release_Sheet`, one row for each Short and platform with the state of its release, kept by `whatifs/release.py`. What you need: your own Sheet (SETUP_GUIDE) and the platform accounts you post to.

## The runbook

What it is: the papers in `docs/CURRENT/`, each step with its CHECK, and the generated `docs/CURRENT/SYSTEM.md` that is rewritten from the code so it never drifts. What you need: nothing; they are the instructions.

## A buyer on another subject

The format of the show - its characters, its seed rules, its examples - is data, not code: the seed in `whatifs/org/seed/` and the tab `Characters`. A buyer on another subject replaces the seed and the cast with their own. The writers' prompts are not rewritten for another subject by this package: replacing the seed and the cast moves what they are told, and the rest of the wording is yours to adjust.

## The seller's name that remains

Every place that shows a name to a viewer reads `CHANNEL_NAME`. Some places that are not shown (a comment, a docstring, the checker's own data, a test that pins the show) still hold the seller's channel name. They are counted and may only shrink: 25 hits in 13 files today. The command that lists the places and their counts is:

```
python -c "from whatifs import truth; print(truth.PERSONAL_BASELINE)"
```

Replace each with your own name when you fork; the checks tell you when one is left.

The Palace_Items tab keeps the word <<CHANNEL>> in the rows the package founded; every writer reads them with your channel's name.

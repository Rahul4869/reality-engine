# MANUAL - what you hold and how to run it

For a buyer who is not the seller. Plain, short. The exact current truth of the code is `docs/CURRENT/SYSTEM.md` (generated; never edit it); this manual says how to use it.

## What the package is

A pipeline that plans, writes, voices, films, checks and posts videos for one channel, with a Google Sheet as its memory and GitHub Actions as its clock. It is a tool, not a promise: what the videos earn, or whether a platform accepts them, depends on you, your subject and the platforms. See `LICENSE.txt`.

## The papers, in the order you need them

- `docs/CURRENT/SETUP_GUIDE.md` - once: from the package to a working channel.
- `docs/CURRENT/FIRST_RUN.md` - once: three acts and the switch `PAUSED`.
- `docs/CURRENT/DAILY_ROUTINE.md` - every day: your one minute.
- `docs/CURRENT/BYPRODUCTS.md` - what the build made besides the videos, and what to replace for another subject.
- `docs/CURRENT/CONCEPT.md` - what a video is meant to be; `docs/CURRENT/PLATFORM_FACTS.md` - what the platforms allow; `docs/CURRENT/ENFORCEMENT_MATRIX.md` - which rule is enforced by which check.

## The commands

Run each as `python -m whatifs.cli <command>` in the package folder. Each ends on one line you can trust.

- `cli demo` - makes one long video and one Short with no key, offline, into a folder named demo; last line -> DEMO: GREEN
- `cli rehearsal` - runs the whole path in test mode; set `WI_FAKE=1` first or it stops; last line -> REHEARSAL: GREEN
- `cli firstrun` - reads your Sheet and says what is still missing; last line -> FIRST RUN: GREEN
- `cli setup --ask` - asks the settings you must give, one by one (or reads a file with --answers), then prepares the Sheet; last line -> SETUP ASK: GREEN
- `cli tick` - one turn of the clock; the schedule runs it for you
- `cli voices` - no longer used: it bought the voice samples of the older long videos, and makes none while `STORY_ON` is TRUE
- `cli restore` - brings back a lost or damaged tab of your Sheet from the newest weekly backup. On its own it only shows what it would do and changes nothing. To write, add `--write RESTORE` and, if you want one tab only, its name first: `cli restore Episodes --write RESTORE`, or `cli restore --write RESTORE` for every tab in the backup. A tab that today holds more rows than the backup is refused and left exactly as it is. Before anything is overwritten, the tab as it stands now is kept in your Drive under a new name starting with `damaged_`, so nothing is ever deleted.

Two more checks live in `tools/`: `tools/guide_check.py` reads a guide and names every step without its CHECK or every name that does not exist, and `tools/package.py` builds a clean package and scans it for anything personal or secret.

## Settings

The tab `Settings` is the one place you change behaviour: one cell a switch, each with a note. Code writes some cells itself; the note says so. The three you give at the start are `CHANNEL_NAME`, `OPERATOR_EMAIL` and `BUDGET_CEILING_INR`. `PAUSED` set to TRUE: a pause holds every film that is not public yet (one you uploaded or dated yourself is left alone); a few jobs you start by hand still run. Change one cell at a time and read its note first.

## Money

`BUDGET_CEILING_INR` is the most a month may cost for AI and services; the system stops spending at it. The costs of every paid call are in the generated cost table of `docs/CURRENT/SYSTEM.md`. No paper of this package states a price or a promise of income: you pay the outside services directly, each under its own terms.

## When something is red

- Nothing comes, or you cannot tell what is wrong: `docs/CURRENT/START_HERE.md`. The owner, without code: `docs/CURRENT/OWNER_HELP.md`.
- Read the first red line, never the last.
- Run `cli firstrun`; it names the first red row.
- The Actions page of your repository keeps every run's log.
- A red is fixed at its cause and then run again once; a red that is simply run again until it turns green hides the cause.
- If a whole tab of your Sheet is lost or damaged (rows gone, or words you never wrote), do not type over it by hand. Run `cli restore` first: it reads the newest weekly backup that still comes back whole and shows, tab by tab, what it would put back. Read that, then run it once more with `--write RESTORE` (and the one tab's name, if only one tab is damaged). The damaged tab is kept in Drive under a new name before it is replaced, and what was written is read back. A tab holding more rows than the backup is never touched: that means the backup is older than the damage in a way a restore cannot fix by itself, so look at that tab first.

## Secrets

Keys live only in your repository's secrets and in your own environment, never in a file, a chat or a Sheet cell. The package build scans for key-shaped text, and the one prompt of the setup guide tells your session never to ask you for one.

## Meta key reminders

Set this up once for the weekly checks. Open Meta's [Access Token Tool](https://developers.facebook.com/tools/accesstoken/) and copy the App Token for the app your Facebook Page uses. In your GitHub repository, open Settings > Secrets and variables > Actions > New repository secret. Name it `META_PAGE_APP_ACCESS`, paste it and save. For WhatsApp, do the same with the App Token for its app and name the secret `WA_APP_ACCESS`. If both use the same Meta app, put its App Token in both places.

While a key is marked stopped, the program also asks Meta once a day with that key itself, so a renewed key is seen within a day even before these two are added.

## WhatsApp

Optional. The morning message and cards reach you by e-mail without it. To add it, run the workflow in `.github/workflows/wa_setup.yml` after you have the secrets `WA_TOKEN`, `WA_PHONE_ID`, `WA_WABA_ID` and `OWNER_WA` from your own Meta developer account; its own terms and costs apply.

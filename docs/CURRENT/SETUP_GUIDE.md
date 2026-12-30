# SETUP GUIDE - from the package to a working channel

For a buyer. You need a computer with Python, ffmpeg and git, a GitHub account, a Google account, and the keys of the outside services you choose (each under its own terms - see `LICENSE.txt`).

How this guide works. A Claude Code session does everything code can do and never types a key. You do only what needs your hand: a secret, a sign-in, a click on a page of a service, and the one switch `PAUSED`. Every command below is run as `python -m whatifs.cli <command>` from the package folder.

Every step has one form: `n. WHO | DO: one act | CHECK: the exact thing to see | IF RED: one act`. A step is done when its CHECK shows what it says; never go on from a red.

## The one prompt

Open a Claude Code session in the package folder and paste this, nothing else:

```
Open docs/CURRENT/SETUP_GUIDE.md and follow it step by step. Do every step marked "the session" yourself and show me its CHECK. At every step marked "YOUR HAND" stop, tell me exactly what to do in plain words, and wait. Never ask me to paste a key into this chat. If a CHECK is red, do its IF RED act and run the CHECK again; never go on from a red. After step 8 tell me to open docs/CURRENT/FIRST_RUN.md.
```

## The steps

1. YOUR HAND | DO: unzip the package, create a PRIVATE repository in your own GitHub account and push the folder to it | CHECK: the repository page lists `README.md` and `LICENSE.txt` | IF RED: make the repository private and push again; never make it public
2. the session | DO: install the packages of `requirements.txt` and ffmpeg, then run `cli demo` | CHECK: the last line -> DEMO: GREEN | IF RED: read the line before it, install what it names, run `cli demo` again
3. YOUR HAND | DO: create a Google Sheet for the channel and a Google sign-in client; in the repository settings, under secrets for Actions, add `SHEET_ID`, `G_CLIENT_ID` and `G_CLIENT_KEY` | CHECK: the three names are listed in the repository's secrets (the values are never shown) | IF RED: add the missing name; a name is typed exactly as written here
4. YOUR HAND | DO: add the secret `OWNER_EMAIL` first (step 5), then in the repository's Actions page run the workflow "Google Sign-in (one time)" with the box empty; the run mails you both links whole by e-mail (subject "[Reality Engine] Your two sign-in links" - GitHub hides the client's name in its log, so no link there works; if the main key itself has ended, no mail can come and that run prints the links in two parts in its log, to put together without blanks). Open link 1 from that mail, then run it again with the address that fails to load pasted in, and the same for link 2; store what the mail tells you as the secrets `G_REFRESH` and `G_REFRESH_DRIVE` | CHECK: both names are listed in the secrets | IF RED: run the workflow again from the empty box; a link works once
5. YOUR HAND | DO: add the secrets of the services you use: `ANTHROPIC_KEY`, `GEMINI_KEY`, `FAL_KEY`, `PEXELS_KEY` and `OWNER_EMAIL` (your own address) | CHECK: the five names are listed in the secrets | IF RED: add the missing name
6. YOUR HAND | DO: in your own terminal put `SHEET_ID`, `G_CLIENT_ID`, `G_CLIENT_KEY` and `G_REFRESH` into the environment (the session never sees the values), then run `cli setup --ask` and answer its three questions | CHECK: the last line -> SETUP ASK: GREEN | IF RED: the line names the answer that is missing or the key that is wrong; answer it again - nothing is guessed and nothing was written
7. YOUR HAND | DO: open the Sheet, tab `Settings`, and set `PAUSED` to TRUE so that nothing is posted while you test | CHECK: tab `Settings`, cell `PAUSED` shows TRUE | IF RED: type TRUE in capitals
8. YOUR HAND | DO: run the workflow "Setup" in the Actions page, listen to the voice samples it keeps as an artifact, and write A, B, C or D in the cell `VOICE` (blank means A after three days) | CHECK: the run of "Setup" is green and tab `Settings` holds many rows | IF RED: open the run, read its first red line, and fix the secret it names

WhatsApp is optional: without it the morning message goes to the address in `OPERATOR_EMAIL` (your answer in step 6). Its setup is the workflow in `.github/workflows/wa_setup.yml` and is described in `docs/CURRENT/MANUAL.md`.

Next paper: `docs/CURRENT/FIRST_RUN.md`.

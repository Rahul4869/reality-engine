# LICENCE NOTE - the borrowed finish (job 27)

## The borrowed tool
- Name: HyperFrames (HTML pages rendered to video through a headless browser).
- Repository: https://github.com/heygen-com/hyperframes
- Pinned: npm package `hyperframes` version 0.10.46 (git tag `v0.10.46`, commit
  3eaf9df9fe76660a16ca1715b683817d8ee8c83e, 15 Dec 2026), exact in `package.json`
  and `package-lock.json`.
- Its licence line, quoted from the repository's `LICENSE` file: "Apache License
  Version 2.0, January 2004". The npm package says the same in its `package.json`:
  `"license": "Apache-2.0"`. The npm package itself carries no licence file; the
  repository does. The repository has no NOTICE file.
- A commercial use, a changed copy and a private copy are all allowed by this
  licence. A changed file must say that it was changed: ours do, at their top.

## What of it is copied into this folder, and changed
Three component texts of its registry, each with a note of the changes at its top:
- `layer/captions.html`: component `caption-highlight`
  (`registry/components/caption-highlight/caption-highlight.html`), taken at commit
  da7ffe2fe5928786a8015f7cb02b7ec101234f36 (18 Dec 2026). This is NEWER than the
  pinned release: the release's text has no grouping for a replaced transcript,
  the newer text has (`buildGroups`). The page is plain HTML and does not depend
  on the newer tool.
- `camera_track.mjs`: the helpers `ytCameraMove` and `ytCameraReset` of component
  `yt-camera-move`, and the sting of component `beat-accent`. Both texts are the
  same at the pinned release and at the commit above.

## What comes with it (installed by setup.sh into a folder outside the checkout, NOT committed to this repository)
- GSAP 3.14.2, the animation library every HyperFrames component loads.
  THIS ONE IS NOT OPEN SOURCE. Its `package.json` says:
  `"license": "Standard 'no charge' license: https://gsap.com/standard-license."`
  and its file says: "Copyright 2025, GreenSock. All rights reserved. Subject to
  the terms at https://gsap.com/standard-license." The package holds NO licence
  file, only that address, and the address could not be read from the machine
  this was built on. So what the terms allow is NOT CHECKED here. FOR THE DESK.
- Montserrat, the caption font, as `@fontsource/montserrat` 5.3.1. Its licence
  file says: "This Font Software is licensed under the SIL Open Font License,
  Version 1.1."
- The tool's own browser, `chrome-headless-shell` 158.0.8127.107, fetched by the
  tool into that folder. It is Chromium (a BSD-style licence, with third-party
  parts of their own); it is used, never handed on.
- 83 npm packages on Linux x64 (the lockfile names 129: the same ones plus the
  builds for other machines). Of the 81 that state a licence in a `package.json`
  of their own: 57 MIT, 10 Apache-2.0, 6 ISC, 2 BSD-3-Clause, 1 0BSD, 1 CC0-1.0,
  1 OFL-1.1 (the font), GSAP as above, and two parts of the image library `sharp`
  (`@img/sharp-libvips-linux-x64`: LGPL-3.0-or-later; `@img/sharp-wasm32`:
  Apache-2.0 AND LGPL-3.0-or-later AND MIT). The tool uses sharp for its contact
  sheets; our render does not call it. None says non-commercial.
- Node 22.23.5 (MIT), only on a machine whose own Node is older than 22.19.

## If the samples are ever sold or handed on
Nothing here is marked "SWAP IF SOLD": HyperFrames is Apache-2.0, not AGPL. The
one open point is GSAP's terms, above.

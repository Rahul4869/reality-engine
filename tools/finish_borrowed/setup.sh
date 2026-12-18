#!/usr/bin/env bash
# setup.sh - puts everything the borrowed finish needs into ONE folder outside this checkout, with pinned versions.
#   The folder: $FINISH_BORROWED_HOME, else ~/.cache/finish_borrowed. Never inside the repository: the pipeline's own
#   checks read every file under tools/, and a borrowed package there would hold a video at its script check.
# Run once on a machine (GitHub's ubuntu-latest runner: ffmpeg, python3 and the browser's system libraries are there).
# It reads the network (npm's registry, the browser's download, nodejs.org if Node is too old); run.py never does.
# Last line: "setup done in N s, M MB added ..." or "setup failed: <why>".
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${FINISH_BORROWED_HOME:-$HOME/.cache/finish_borrowed}"
fail() { echo "setup failed: $1"; exit 1; }
DEST="$(realpath -m "$DEST")"
case "$DEST/" in "$(cd "$SRC/../.." && pwd -P)"/*) fail "the folder must be outside the repository: $DEST";; esac
mkdir -p "$DEST"
T0=$(date +%s)
MB0=$(du -sm "$DEST" | cut -f1)
cp "$SRC/package.json" "$SRC/package-lock.json" "$SRC/camera_track.mjs" "$DEST/"
cd "$DEST"

# The tool's own switches: nothing is sent, nothing is looked up, its files stay in this folder.
export HYPERFRAMES_NO_TELEMETRY=1 HYPERFRAMES_NO_UPDATE_CHECK=1 DO_NOT_TRACK=1
export HYPERFRAMES_SKIP_SKILLS=1 HYPERFRAMES_NO_AUTO_INSTALL=1 CI=1
export HYPERFRAMES_CACHE_DIR="$DEST/cache" HYPERFRAMES_CONFIG_DIR="$DEST/config"
# Its own pinned browser, never whatever Chrome the machine has.
unset PUPPETEER_EXECUTABLE_PATH CHROME_PATH CHROME_BIN HYPERFRAMES_BROWSER_PATH

for tool in ffmpeg ffprobe python3 tar sha256sum; do
  command -v "$tool" >/dev/null || fail "$tool is not installed"
done

# Node: the tool needs 22.19 or newer. A machine with an older one gets the pinned build, checked by its sum.
NODE_VERSION=22.23.5
NODE_SUM_X64=cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8
node_ok() { command -v node >/dev/null && node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=19)?0:1)'; }
if [ -x node/bin/node ]; then
  export PATH="$DEST/node/bin:$PATH"
elif ! node_ok; then
  [ "$(uname -m)" = "x86_64" ] || fail "Node 22.19 or newer is needed and this machine is not x86_64"
  curl -fsSL -o node.tar.xz "https://nodejs.org/dist/v${NODE_VERSION}/node-v${NODE_VERSION}-linux-x64.tar.xz" || fail "Node ${NODE_VERSION} could not be fetched"
  echo "${NODE_SUM_X64}  node.tar.xz" | sha256sum -c --quiet - || fail "Node ${NODE_VERSION}: the file's sum is wrong"
  rm -rf node && mkdir -p node
  tar -xJf node.tar.xz -C node --strip-components=1 && rm -f node.tar.xz
  export PATH="$DEST/node/bin:$PATH"
fi
node_ok || fail "Node 22.19 or newer is needed"

# The packages, exactly as package-lock.json names them.
npm ci --no-audit --no-fund --loglevel=error || fail "npm ci did not end well"

# The tool's own pinned browser, into the folder (a render would fetch it itself otherwise).
HF="node node_modules/hyperframes/bin/hyperframes.mjs"
$HF browser ensure >/dev/null 2>&1 || fail "the tool's browser could not be fetched"
BROWSER=$($HF browser path 2>/dev/null | tail -1)
[ -x "$BROWSER" ] || fail "the tool's browser is not where it says"
MISSING=$(ldd "$BROWSER" 2>/dev/null | awk '/not found/ {print $1}' | tr '\n' ' ')
[ -z "$MISSING" ] || fail "the browser needs system libraries this machine lacks: $MISSING"

echo "setup done in $(( $(date +%s) - T0 )) s, $(( $(du -sm "$DEST" | cut -f1) - MB0 )) MB added in $DEST (node $(node -v), hyperframes $($HF --version 2>/dev/null | tail -1), browser $(basename "$(dirname "$(dirname "$BROWSER")")"))"

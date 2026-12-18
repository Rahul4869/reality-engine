// camera_track.mjs - the camera moves of the borrowed finish, as numbers per frame.
//
// Called by run.py:  node camera_track.mjs MARKS.json SECONDS  -> JSON on stdout
//   {"fps":30,"width":1080,"height":1920,"frames":[[scale, x_px, y_px], ...]}
//
// The moves are HyperFrames' own recipes (Apache-2.0, see LICENCE_NOTE.md), run
// under the same GSAP version its components load:
//   punch - component "yt-camera-move" (Camera Punch-In): helpers ytCameraMove
//           and ytCameraReset, copied word for word from
//           registry/components/yt-camera-move/yt-camera-move.html
//   shake - component "beat-accent" (impact sting): its scale pulse and its
//           four-step shake, timings and eases as in
//           registry/components/beat-accent/beat-accent.html
// CHANGED FOR THIS USE: the helpers move a plain object here, not a page
// element, because the film itself is moved by ffmpeg (run.py) - a see-through
// layer cannot move the picture under it. The sting's subject rests at scale 1
// (a full frame cannot rest smaller than the frame), its shake is given in
// pixels (the component writes cqw / cqh: 1/100 of the frame), and its flash is
// left out.
import { readFileSync } from "node:fs";
import { gsap } from "gsap";

const FPS = 30;
const W = 1080;
const H = 1920;

// The only numbers of ours. The zoom (0.11) and both eases are the tool's defaults.
const PUNCH_S = 0.4; // seconds to push in (the helper's default 1.2 is a slow push)
const HOLD_S = 1.0; // seconds held before the frame comes back
const RESET_S = 0.6; // seconds to come back
const STING = 1; // beat-accent "intensity" (its range is 0.5 to 2)

// ---- copied from yt-camera-move.html (window. -> const) ----------------------
const ytCameraMove = function (tl, target, at, opts) {
  opts = opts || {};
  var dur = opts.dur === undefined ? 1.2 : opts.dur;
  gsap.set(target, {
    transformPerspective: 1200,
    transformOrigin: opts.origin || "50% 50%",
  });
  tl.to(
    target,
    {
      scale: 1 + (opts.zoom === undefined ? 0.11 : opts.zoom),
      x: opts.slideX || 0,
      y: opts.slideY || 0,
      rotationX: opts.tilt || 0,
      rotationY: opts.pan || 0,
      rotation: opts.roll || 0,
      duration: dur,
      ease: opts.ease || "power2.inOut",
    },
    at,
  );
};
const ytCameraReset = function (tl, target, at, opts) {
  opts = opts || {};
  tl.to(
    target,
    {
      scale: 1,
      x: 0,
      y: 0,
      rotationX: 0,
      rotationY: 0,
      rotation: 0,
      duration: opts.dur === undefined ? 1.2 : opts.dur,
      ease: opts.ease || "power2.inOut",
    },
    at,
  );
};

// ---- the sting of beat-accent.html, its numbers kept --------------------------
function beatAccent(tl, subject, stage, at, intensity) {
  var SNAP = 0.12;
  var SETTLE = 0.28;
  var peakScale = 1 + 0.18 * intensity;
  var shakeX = ((0.9 * intensity) / 100) * W; // 0.9cqw
  var shakeY = ((0.34 * intensity) / 100) * H; // 0.34cqh
  tl.to(subject, { scale: peakScale, duration: SNAP, ease: "expo.out" }, at);
  tl.to(subject, { scale: 1, duration: SETTLE, ease: "power3.out" }, at + SNAP);
  tl.to(stage, { x: shakeX, y: -shakeY, duration: 0.04, ease: "none" }, at);
  tl.to(stage, { x: -shakeX * 0.7, y: shakeY * 0.75, duration: 0.05, ease: "none" }, at + 0.04);
  tl.to(stage, { x: shakeX * 0.3, y: -shakeY * 0.35, duration: 0.05, ease: "none" }, at + 0.09);
  tl.to(stage, { x: 0, y: 0, duration: 0.12, ease: "power3.out" }, at + 0.14);
}

function main() {
  const marks = JSON.parse(readFileSync(process.argv[2], "utf8"));
  const seconds = Number(process.argv[3]);
  if (!Array.isArray(marks) || !(seconds > 0)) throw new Error("bad arguments");
  const todo = marks
    .filter((m) => m && (m.move === "punch" || m.move === "shake"))
    .map((m) => ({ at: Number(m.at), move: m.move }))
    .filter((m) => m.at >= 0 && m.at < seconds)
    .sort((a, b) => a.at - b.at);

  // transformPerspective and transformOrigin are page-only settings of the helper; they
  // are named here so GSAP keeps them as plain values and prints no warning.
  const cam = { scale: 1, x: 0, y: 0, rotationX: 0, rotationY: 0, rotation: 0 };
  cam.transformPerspective = 0;
  cam.transformOrigin = "";
  const subject = { scale: 1 };
  const stage = { x: 0, y: 0 };
  const tl = gsap.timeline({ paused: true });

  todo.forEach((m, i) => {
    if (m.move === "shake") {
      beatAccent(tl, subject, stage, m.at, STING);
      return;
    }
    // A punch is back at rest before the next punch starts.
    let next = seconds + RESET_S;
    for (let j = i + 1; j < todo.length; j++) {
      if (todo[j].move === "punch") {
        next = todo[j].at;
        break;
      }
    }
    const room = next - m.at;
    const inS = Math.min(PUNCH_S, room / 2);
    const outS = Math.min(RESET_S, room - inS);
    const outAt = Math.max(m.at + inS, Math.min(m.at + inS + HOLD_S, next - outS));
    ytCameraMove(tl, cam, m.at, { dur: inS });
    ytCameraReset(tl, cam, outAt, { dur: outS });
  });

  const frames = [];
  const n = Math.round(seconds * FPS);
  for (let f = 0; f < n; f++) {
    tl.seek(f / FPS, false);
    const s = Math.max(1, cam.scale * subject.scale);
    // The frame must stay covered: an offset never shows an edge.
    const roomX = ((s - 1) * W) / 2;
    const roomY = ((s - 1) * H) / 2;
    const x = Math.max(-roomX, Math.min(roomX, cam.x + stage.x));
    const y = Math.max(-roomY, Math.min(roomY, cam.y + stage.y));
    frames.push([Number(s.toFixed(5)), Number(x.toFixed(3)), Number(y.toFixed(3))]);
  }
  process.stdout.write(JSON.stringify({ fps: FPS, width: W, height: H, frames }) + "\n");
}

main();

// things_b.js
// Passed node --check. Geometry checks used an offline test double because three r188 was unavailable.
import * as THREE from 'three';

const PI = Math.PI, TAU = 2 * PI;
const paint = (color, options = {}) => new THREE.MeshLambertMaterial({ color, ...options });
const metal = (color, roughness = .42) =>
  new THREE.MeshStandardMaterial({ color, roughness, metalness: .56 });

function place(parent, obj, x, y, z) {
  obj.position.set(x, y, z);
  parent.add(obj);
  return obj;
}

function part(parent, name, x = 0, y = 0, z = 0) {
  const p = place(parent, new THREE.Group(), x, y, z);
  p.name = name;
  return p;
}

function mesh(g, m, geo, x = 0, y = 0, z = 0) {
  return place(g, new THREE.Mesh(geo, typeof m === 'number' ? paint(m) : m), x, y, z);
}

const box = (g, m, x, y, z, w, h, d) =>
  mesh(g, m, new THREE.BoxGeometry(w, h, d), x, y, z);

function pin(g, m, x, y, z, r, length, axis = 'z', n = 16) {
  const p = mesh(g, m, new THREE.CylinderGeometry(r, r, length, n), x, y, z);
  if (axis === 'z') p.rotation.x = PI / 2;
  if (axis === 'x') p.rotation.z = -PI / 2;
  return p;
}

// Turn an axial [distance, radius] profile about +z.
function turned(g, m, profile, n = 20) {
  const points = profile.map(([z, r]) => new THREE.Vector2(r, z));
  const obj = mesh(g, m, new THREE.LatheGeometry(points, n));
  obj.rotation.x = PI / 2;
  return obj;
}

function outline(points) {
  return new THREE.Shape(points.map(([u, v]) => new THREE.Vector2(u, v)));
}

// Extrude an outline in the zy plane, or in xy for a front elevation.
function cut(g, m, points, thickness, front = false) {
  const geo = new THREE.ExtrudeGeometry(outline(points), {
    depth: thickness, bevelEnabled: false
  });
  geo.translate(0, 0, -thickness / 2);
  const obj = mesh(g, m, geo);
  if (!front) obj.rotation.y = -PI / 2;
  return obj;
}

// Each section is [height, x radius, z radius, z shift, front drop, x shift].
function loft(g, m, rows, n = 16, base = true, lid = true) {
  const v = [], faces = [];
  rows.forEach(([y, rx, rz, z = 0, drop = 0, x = 0], j) => {
    for (let i = 0; i < n; i++) {
      const a = TAU * i / n, s = Math.sin(a);
      v.push(x + rx * Math.cos(a), y - drop * s, z + rz * s);
      const k = j * n + i, l = j * n + (i + 1) % n;
      if (j) faces.push(k - n, k, l - n, l - n, k, l);
    }
  });
  const top = (rows.length - 1) * n;
  for (let i = 1; i < n - 1; i++) {
    if (base) faces.push(0, i, i + 1);
    if (lid) faces.push(top, top + i + 1, top + i);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  geo.setIndex(faces);
  geo.computeVertexNormals();
  return mesh(g, m, geo);
}

function thing(group, options = {}, pose = () => {}) {
  function set(t = 0, s = []) {
    pose(t, s[0] ?? 0, s[1] ?? 0);
  }
  set();
  return { group, set, ...options };
}

export const THINGS = {
  // state = [lit 0..1]. Grip near the tail of the match.
  match_flame() {
    const g = new THREE.Group();
    box(g, 0xdab77d, 0, 0, .0105, .0021, .0021, .045);
    turned(g, 0x87382b, [
      [.031, 0], [.0315, .00165], [.0345, .00225], [.037, .0017], [.038, 0]
    ], 12);
    const fire = part(g, 'flame', 0, .0015, .0345);
    const gold = paint(0xf88420, {
      emissive: 0xfb6011, transparent: true, opacity: .66, depthWrite: false
    });
    loft(fire, gold, [
      [0, .001, .001], [.004, .004, .0036], [.009, .003, .0026, -.0006],
      [.014, .0013, .0011, .0006], [.019, .00008, .00008, .002]
    ], 10);
    loft(fire, paint(0xffed9a, { emissive: 0xffd269 }), [
      [0, .001, .001], [.0035, .0025, .0022], [.011, .0001, .0001, -.0007]
    ], 10);
    return thing(g, { held: 1 }, (t, lit) => {
      const f = Math.sin(t * 23) + .45 * Math.sin(t * 47);
      fire.visible = lit > 0;
      fire.scale.set(lit, lit * (1 + .105 * f), lit * (1 - .06 * f));
      fire.rotation.set(.12 * f, 0, .14 * Math.sin(17 * t));
    });
  },

  // state = []. Grip at the balance point, iron head forward.
  spear() {
    const g = new THREE.Group(), iron = metal(0x505960), brass = metal(0xae8248);
    pin(g, 0x513b2b, 0, 0, -.096, .016, 3.64, 'z', 12);
    turned(g, iron, [[-2, 0], [-1.94, .018], [-1.83, .018], [-1.83, 0]], 12);
    turned(g, iron, [[1.56, 0], [1.56, .02], [1.69, .018], [1.74, .011], [1.74, 0]], 12);
    for (const z of [-1.846, 1.58, 1.605]) pin(g, brass, 0, 0, z, .0205, .009);
    const blade = metal(0x969fa3, .33);
    blade.flatShading = true;
    loft(g, blade, [
      [1.71, .013, .011], [1.764, .045, .012], [1.82, .043, .011],
      [1.933, .021, .007], [2, .0002, .0002]
    ], 4).rotation.x = PI / 2;
    pin(g, 0x281f1c, 0, 0, 0, .0178, .36, 'z', 12);
    for (let i = -7; i <= 7; i++) {
      pin(g, 0x483229, 0, 0, i * .024, .0185, .019, 'z', 10).rotation.x += .15;
    }
    return thing(g, { held: 1 });
  },

  // state = []. The lower rim of the band rests on y = 0.
  ring() {
    const g = new THREE.Group(), gold = metal(0xe4b461, .23);
    const profile = [
      [0, .00865], [0, .00955], [.00045, .01], [.001, .01],
      [.00115, .00985], [.00335, .00985], [.0035, .01], [.00405, .01],
      [.0045, .00955], [.0045, .00865], [.0041, .00825], [.0004, .00825], [0, .00865]
    ];
    turned(g, gold, profile, 32).rotation.x = 0;
    turned(g, metal(0x774426), [
      [.0019, .0098], [.002, .00994], [.0025, .00994], [.0026, .0098]
    ], 32).rotation.x = 0;
    return thing(g);
  },

  // state = []. The microphone grille points along +z.
  microphone() {
    const g = new THREE.Group(), dark = metal(0x292e33), rim = metal(0xa5a6a1);
    turned(g, dark, [
      [-.086, 0], [-.086, .009], [-.082, .011], [.054, .016],
      [.064, .0175], [.071, .016], [.071, 0]
    ]);
    pin(g, rim, 0, 0, -.079, .0114, .003);
    pin(g, 0x984836, 0, 0, .054, .0167, .0035);
    pin(g, rim, 0, 0, .064, .018, .003);
    box(g, 0x14181b, 0, .014, .013, .009, .004, .026);
    box(g, 0x666c6c, 0, .0165, .018, .006, .002, .011);
    const grille = [[.066, 0], [.066, .014]];
    for (let i = -6; i <= 7; i++) {
      const z = .089 + i * .003;
      const r = Math.sqrt(.025 ** 2 - (z - .089) ** 2);
      grille.push([z, r], [z + .00075, r - .00095]);
    }
    grille.push([.113, .007], [.114, 0]);
    const weave = metal(0x797f80, .64);
    weave.flatShading = true;
    turned(g, weave, grille, 20);
    pin(g, rim, 0, 0, .089, .0255, .0035, 'z', 24);
    return thing(g, { held: 1 });
  },

  // state = []. Pass { held: true } to pinch the peak instead of wearing it.
  flat_cap(a) {
    const g = new THREE.Group(), held = !!a?.held;
    const cap = part(g, 'cap', 0, held ? .001 : 1.715, held ? .142 : 0);
    if (held) cap.rotation.y = PI;
    const wool = paint(0x584d40, { side: THREE.DoubleSide });
    const binding = paint(0x372f28, { side: THREE.DoubleSide });
    loft(cap, binding, [[0, .088, .105], [.024, .092, .11]], 24, false, false);
    loft(cap, wool, [
      [.005, .084, .043, .111, .012], [.009, .085, .045, .111, .012],
      [.012, .082, .042, .111, .012]
    ], 24);
    const rows = [
      [.016, .09, .108, 0, .004], [.027, .101, .126, .012, .014],
      [.043, .102, .126, .014, .022], [.067, .092, .106, .004, .027],
      [.088, .067, .075, -.012, .015], [.097, .033, .037, -.024, .006],
      [.099, .004, .004, -.025, 0]
    ];
    loft(cap, wool, rows, 24, false);
    for (let i = 0; i < 6; i++) {
      const angle = PI / 2 + i * PI / 3, s = Math.sin(angle);
      const seam = rows.map(([y, rx, rz, z, drop]) =>
        new THREE.Vector3(rx * Math.cos(angle), y - drop * s, z + rz * s));
      mesh(cap, binding, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(seam), 14, .00085, 4));
    }
    pin(cap, binding, 0, .1, -.025, .0065, .004, 'y', 12);
    return thing(g, held ? { held: 1 } : { wear: 'head' });
  },

  // state = [handset lifted 0..1, cord stretched 0..1].
  old_phone_cord() {
    const g = new THREE.Group(), black = paint(0x1e2022), rubber = paint(0x111314);
    box(g, rubber, 0, .006, 0, .17, .012, .186);
    cut(g, black, [
      [-.1, .01], [.1, .01], [.1, .032], [.09, .039],
      [-.04, .065], [-.092, .065], [-.1, .054]
    ], .18);
    const panel = part(g, 'keypad', 0, .051, .03);
    panel.rotation.x = Math.atan(.2);
    box(panel, 0x434648, 0, .001, 0, .104, .004, .113);
    box(panel, rubber, 0, .003, 0, .097, .002, .108);
    const ivory = paint(0xd5cdb7);
    const digits = ['bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg',
      'abc', 'abcdefg', 'abcdfg', '*', 'abcdef', '#'];
    const segments = [[0,-5], [3,-2.5], [3,2.5], [0,5], [-3,2.5], [-3,-2.5], [0,0]];
    digits.forEach((digit, i) => {
      const key = part(panel, 'button_' + '123456789*0#'[i],
        (i % 3 - 1) * .031, .008, (Math.floor(i / 3) - 1.5) * .026);
      box(key, ivory, 0, 0, 0, .024, .009, .019);
      const stroke = (x, z, w, d, a = 0) => {
        box(key, black, x / 1000, .0045, z / 1000, w / 1000, .00035, d / 1000).rotation.y = a;
      };
      if (digit === '*') {
        for (let j = 0; j < 3; j++) stroke(0, 0, 10, 1.3, j * PI / 3);
      } else if (digit === '#') {
        for (const k of [-2, 2]) {
          stroke(k, 0, 1.2, 11);
          stroke(0, k, 10, 1.2);
        }
      } else for (const c of digit) {
        const [x, z] = segments[c.charCodeAt(0) - 97];
        stroke(x, z, x ? 1.3 : 6, x ? 5 : 1.3);
      }
    });

    const hand = part(g, 'handset');
    cut(hand, black, [
      [-.106,.008], [-.054,.008], [-.044,.022], [.044,.022],
      [.054,.008], [.106,.008], [.106,.026], [.095,.038],
      [.055,.039], [.036,.043], [-.036,.043], [-.055,.039],
      [-.095,.038], [-.106,.026]
    ], .043, true);
    for (const k of [-1, 1]) {
      const x = k * .079;
      box(g, black, k * .071, .071, -.067, .036, .014, .047);
      for (const z of [-.094, -.04]) box(g, black, k * .071, .078, z, .021, .028, .009);
      pin(hand, rubber, x, .005, 0, .026, .01, 'y');
      pin(hand, black, x, .013, 0, .029, .014, 'y');
    }
    pin(g, rubber, -.092, .025, .012, .005, .009, 'x', 8);
    pin(hand, rubber, -.105, .019, 0, .0045, .01, 'x', 8);

    const cord = mesh(g, rubber, new THREE.BufferGeometry());
    cord.name = 'cord';
    let lastLift, lastPull;
    return thing(g, {}, (t, lift, pull) => {
      if (lift === lastLift && pull === lastPull) return;
      lastLift = lift;
      lastPull = pull;
      hand.position.set(-lift * (.038 + .22 * pull), .078 + .24 * lift,
        -.067 + lift * (.11 + .09 * pull));
      const pts = [], end = hand.position;
      const dx = end.x - .014, dy = end.y - .006, dz = end.z - .012;
      const bend = .011 + .096 * pull + .032 * lift;
      const side = new THREE.Vector3(0, dz, -dy).normalize();
      for (let i = 0; i <= 100; i++) {
        const u = i / 100, angle = 10 * TAU * u;
        const along = new THREE.Vector3(dx - bend * PI * Math.cos(PI * u), dy, dz);
        const across = along.cross(side).normalize();
        const r = .0046 * Math.min(1, i / 6, (100 - i) / 6);
        const v = new THREE.Vector3(-.095 + u * dx - bend * Math.sin(PI * u),
          .025 + u * dy, .012 + u * dz);
        v.addScaledVector(side, r * Math.cos(angle));
        pts.push(v.addScaledVector(across, r * Math.sin(angle)));
      }
      cord.geometry.dispose();
      cord.geometry = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 110, .00165, 5);
    });
  },

  // state = [hammer back 0..1]. Grip origin in the palm.
  pistol() {
    const g = new THREE.Group(), steel = metal(0x40474c), dark = metal(0x23272b);
    const walnut = paint(0x684332);
    cut(g, dark, [
      [-.044,.045], [-.041,.034], [-.028,.028], [-.047,-.054],
      [.002,-.054], [.024,.025], [.032,.032], [.095,.032], [.102,.045]
    ], .028);
    box(g, dark, 0, -.054, -.022, .033, .006, .052);
    cut(g, steel, [
      [-.039,.044], [.1415,.044], [.1415,.065], [.1355,.072],
      [-.033,.072], [-.039,.067]
    ], .031);
    for (const k of [-1, 1]) {
      const stock = cut(g, walnut, [
        [-.024,.025], [-.042,-.049], [-.002,-.049], [.017,.021], [.011,.026]
      ], .005);
      stock.position.x = k * .015;
      for (const y of [-.036, .014]) pin(g, steel, k * .0175, y, y * .26 - .009,
        .003, .002, 'x', 8);
      for (let j = 0; j < 6; j++) {
        box(g, dark, k * .0155, .058, -.031 + j * .004, .001, .02, .0018).rotation.x = .24;
      }
    }
    cut(g, dark, [
      [.015,.005], [.056,.005], [.068,.013], [.07,.034], [.065,.034],
      [.063,.016], [.054,.01], [.015,.01]
    ], .013);
    cut(g, steel, [[.03,.033], [.036,.033], [.032,.022], [.036,.013],
      [.031,.015], [.027,.022]], .007);
    pin(g, steel, 0, .059, .1415, .009, .004);
    pin(g, 0x0c1012, 0, .059, .1435, .006, .001);
    box(g, dark, 0, .074, .129, .004, .006, .009);
    box(g, dark, 0, .074, -.024, .019, .006, .009);
    const hammer = part(g, 'hammer', 0, .053, -.038);
    pin(hammer, dark, 0, 0, 0, .007, .024, 'x');
    cut(hammer, steel, [[.004,-.003], [-.006,-.004], [-.011,.016],
      [-.018,.019], [-.017,.024], [-.006,.023], [.002,.009]], .011);
    return thing(g, { held: 1 }, (t, back) => { hammer.rotation.x = -.85 * back; });
  },

  // state = [opened 0..1, bolt drawn clear 0..1]. Burst moves the entire frame.
  door_glass_bolt() {
    const g = new THREE.Group(), green = paint(0x31514d), trim = paint(0x54736a);
    const brass = metal(0xb28b51), iron = metal(0x404747);
    for (const k of [-1, 1]) box(g, green, .478 * k, 1.025, 0, .044, 2.05, .16);
    box(g, green, 0, 2.075, 0, 1, .05, .16);
    box(g, iron, 0, .008, 0, .914, .016, .144);
    const hinge = part(g, 'hinge', -.456, 0, .024);
    const door = part(hinge, 'door', .456, 0, -.024);
    for (const y of [.23, 1.04, 1.83]) pin(g, brass, -.456, y, .024, .009, .118, 'y');
    box(door, green, -.404, 1.032, 0, .104, 2.028, .048);
    box(door, green, .4025, 1.032, 0, .101, 2.028, .048);
    box(door, green, 0, 1.986, 0, .704, .12, .048);
    box(door, green, 0, .249, 0, .704, .462, .04);
    box(door, green, 0, .516, 0, .704, .072, .048);

    const glass = paint(0x98bfca, { transparent: true, opacity: .31, depthWrite: false });
    box(door, glass, 0, 1.239, 0, .706, 1.38, .009).name = 'glass';
    for (const k of [-1, 1]) {
      for (const x of [-.345, .345]) box(door, trim, x, 1.239, k * .012, .018, 1.376, .018);
      for (const y of [.56, 1.918]) box(door, trim, 0, y, k * .012, .674, .018, .018);
      box(door, trim, 0, .278, k * .021, .626, .28, .01);
      box(door, brass, 0, .08, k * .025, .854, .09, .011);
      for (const y of [.91, 1.11]) pin(door, brass, .397, y, k * .044, .014, .044);
      pin(door, brass, .397, 1.01, k * .066, .012, .224, 'y');
    }

    box(door, iron, .402, 1.255, .028, .105, .052, .009);
    for (const x of [.373, .437]) box(door, brass, x, 1.255, .043, .018, .034, .027);
    box(g, brass, .463, 1.255, .045, .016, .056, .039);
    const bolt = part(door, 'bolt', 0, 1.255, .045);
    pin(bolt, iron, .412, 0, 0, .009, .139, 'x');
    pin(bolt, brass, .42, 0, .012, .007, .031);
    pin(bolt, brass, .42, 0, .027, .011, .009);
    return thing(g, { DO: { burst } }, (t, open, drawn) => {
      hinge.rotation.y = -PI / 2 * open;
      bolt.position.x = -.031 * drawn;
    });
  },

  // state = [turn in lock 0..1]. The key turns through a quarter turn.
  key() {
    const g = new THREE.Group(), brass = metal(0xc39a54, .35);
    const key = part(g, 'key');
    mesh(key, brass, new THREE.TorusGeometry(.0105, .0027, 8, 24)).rotation.y = PI / 2;
    cut(key, brass, [
      [.009,-.006], [.016,-.006], [.016,-.0037], [.054,-.0037], [.0568,0],
      [.054,.0037], [.051,.0037], [.049,.0003], [.046,.0027], [.043,.0008],
      [.04,.0037], [.036,.0037], [.034,.0015], [.031,.0037], [.016,.0037],
      [.016,.006], [.009,.006]
    ], .003);
    for (const k of [-1, 1]) box(key, brass, k * .0015, -.0022, .034, .0008, .001, .038);
    return thing(g, { held: 1 }, (t, turn) => { key.rotation.z = -turn * PI / 2; });
  },

  // state = [open 0..1, wheel turned 0..1].
  vault_door() {
    const g = new THREE.Group(), steel = metal(0x657077), edge = metal(0x99a4a7);
    const dark = metal(0x303b42), brass = metal(0xb48c57);
    for (const k of [-1, 1]) {
      box(g, dark, .548 * k, 1.05, 0, .104, 2.1, .28);
      box(g, steel, .548 * k, 1.05, .14, .084, 2.06, .014);
      for (let j = 0; j < 8; j++) pin(g, edge, .548 * k, .14 + j * .26, .15, .014, .01, 'z', 6);
    }
    for (const y of [.05, 2.05]) box(g, dark, 0, y, 0, .992, .1, .28);
    const pivot = part(g, 'hinge', -.496, 0, .157);
    const door = part(pivot, 'door', .496, 0, -.157);

    // A narrower rear slab clears the jamb as the thick leaf swings.
    box(door, steel, 0, 1.05, .004, .90, 1.88, .178);
    box(door, steel, 0, 1.05, .109, .98, 1.89, .04);
    box(door, dark, 0, 1.05, .13, .88, 1.776, .018);
    box(door, steel, 0, 1.05, .143, .839, 1.734, .016);
    box(door, dark, 0, 1.05, -.09, .88, 1.76, .024);
    for (const y of [.4, 1.7]) {
      box(g, edge, -.545, y, .164, .102, .124, .046);
      pin(g, dark, -.496, y, .157, .051, .28, 'y');
      pin(pivot, edge, 0, y, 0, .056, .142, 'y');
      box(door, edge, -.39, y, .166, .212, .108, .052);
      for (const x of [-.39, -.32]) pin(door, dark, x, y, .194, .015, .014, 'z', 6);
    }

    const bars = part(door, 'locking bars');
    for (const y of [.32, .81, 1.29, 1.78]) {
      box(door, steel, .334, y, -.112, .087, .116, .099);
      pin(bars, edge, .376, y, -.121, .033, .34, 'x');
      pin(door, edge, .367, y, .154, .016, .018, 'z', 6);
    }

    pin(door, dark, 0, 1.05, .158, .17, .038, 'z', 32);
    pin(door, edge, 0, 1.05, .179, .124, .02, 'z', 32);
    pin(door, dark, 0, 1.05, .212, .057, .083);
    const wheel = part(door, 'wheel', 0, 1.05, .251);
    mesh(wheel, dark, new THREE.TorusGeometry(.259, .019, 10, 40));
    for (let i = 0; i < 5; i++) {
      const spoke = part(wheel, 'spoke');
      spoke.rotation.z = i * TAU / 5;
      pin(spoke, edge, 0, .146, 0, .014, .225, 'y', 10);
    }
    pin(wheel, steel, 0, 0, 0, .065, .057, 'z', 24);
    pin(wheel, brass, 0, 0, .03, .033, .019, 'z', 8);
    pin(wheel, brass, 0, .259, 0, .021, .045, 'x');
    return thing(g, {}, (t, open, turn) => {
      pivot.rotation.y = -1.64 * open;
      wheel.rotation.z = -2.7 * turn;
      bars.position.x = -.104 * turn;
    });
  },

  // state = [hour hand revolution 0..1, minute hand revolution 0..1].
  wall_clock() {
    const g = new THREE.Group(), dial = part(g, 'dial', 0, .175, 0);
    const ink = paint(0x282727), rim = metal(0x554338), brass = metal(0xb89259);
    pin(dial, rim, 0, 0, 0, .175, .04, 'z', 48);
    pin(dial, 0xeee3c9, 0, 0, .021, .16, .006, 'z', 48);
    turned(dial, brass, [[.021, .16], [.026, .16], [.027, .155], [.023, .154]], 48);
    for (let i = 0; i < 60; i++) {
      const a = TAU * i / 60, major = i % 5 === 0;
      const r = major ? .134 : .142;
      box(dial, ink, r * Math.sin(a), r * Math.cos(a), .0243,
        major ? .006 : .002, major ? .022 : .007, .001).rotation.z = -a;
    }
    const hour = part(dial, 'hour', 0, 0, .028);
    const minute = part(dial, 'minute', 0, 0, .032);
    cut(hour, ink, [[-.008,-.02], [.008,-.02], [.006,.082], [0,.097], [-.006,.082]], .003, true);
    cut(minute, ink, [[-.004,-.026], [.004,-.026], [.002,.131], [0,.143], [-.002,.131]], .003, true);
    pin(dial, brass, 0, 0, .03, .011, .016);
    pin(dial, 0x963a2b, 0, 0, .038, .005, .003);
    return thing(g, {}, (t, h, m) => {
      hour.rotation.z = -TAU * h;
      minute.rotation.z = -TAU * m;
    });
  },

  // state = []. Pinch the lower left border. The printed face looks along -x.
  photograph_print() {
    const g = new THREE.Group(), paper = part(g, 'print', 0, .038, .069);
    paper.rotation.y = -PI / 2;
    box(paper, 0xf3e8d0, 0, 0, 0, .15, .1, .0007);
    const image = part(paper, 'emulsion', 0, .002, .00035);
    image.scale.setScalar(.001);

    // Millimetres on the paper. All ink lies on the same face.
    let layer = 0;
    function ink(color, points) {
      const m = paint(color, { polygonOffset: true, polygonOffsetUnits: --layer });
      const p = mesh(image, m, new THREE.ShapeGeometry(outline(points)));
      p.renderOrder = -layer;
    }

    ink(0xc5b59b, [[-69,-42], [69,-42], [69,42], [-69,42]]);
    ink(0xf4d9aa, Array.from({ length: 24 }, (_, i) =>
      [-33 + 12 * Math.cos(TAU * i / 24), 18 + 12 * Math.sin(TAU * i / 24)]));
    ink(0x998f80, [[-69,8], [-56,13], [-32,0], [-21,4], [-10,-1],
      [18,9], [26,7], [57,21], [69,19], [69,-10], [-69,-10]]);
    ink(0x667477, [[-69,-5], [69,-5], [69,-42], [-69,-42]]);
    ink(0xd7c3a1, [[-48,-8], [-19,-8], [-33,-10], [-25,-12],
      [-52,-14], [-35,-12], [-45,-11], [-31,-9]]);
    ink(0x3c4140, [[-69,-32], [-51,-36], [-19,-32], [4,-18], [17,-15],
      [22,-3], [39,3], [52,1], [69,9], [69,-42], [-69,-42]]);
    ink(0xefe0bd, [[29,-1], [40,-1], [38,23], [32,23]]);
    ink(0x413c36, [[36,-1], [40,-1], [38,23], [36,23]]);
    ink(0x403e3a, [[30,22], [40,22], [40,24], [39,24], [39,29],
      [41,29], [35,34], [29,29], [31,29], [31,24], [30,24]]);
    ink(0xffdf93, [[32,25], [37,25], [37,28], [32,28]]);
    ink(0x574d43, [[32,-1], [35,-1], [35,5], [32,5]]);
    return thing(g, { held: 1 });
  }
};

// Ballistic flight of the frame's centre, then a short rebound and skid.
function burst() {
  const flight = .72, len = 1.18;
  return {
    len,
    at(t = 0) {
      const u = Math.max(0, Math.min(1, t / flight));
      const v = Math.max(0, Math.min(1, (t - flight) / (len - flight)));
      const angle = PI / 2 * u - .065 * Math.abs(Math.sin(TAU * v)) * (1 - v) ** 2;
      const h = 1.05, d = .08;
      const y = u < 1
        ? h * (1 - Math.cos(angle)) + (d - h) * u + 4.905 * flight ** 2 * u * (1 - u)
        : d * Math.sin(angle);
      const z = 2.28 * u - h * Math.sin(angle) + .46 * (1 - (1 - v) ** 3);
      return {
        p: [0, y, z],
        q: [Math.sin(angle / 2), 0, 0, Math.cos(angle / 2)],
        state: [0, 0]
      };
    }
  };
}

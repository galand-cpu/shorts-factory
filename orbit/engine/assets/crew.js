// Little Orbit - THE crew. Every episode imports this file, so every character is built
// from the same geometry, colours and proportions every time (consistency is the #1 rule).
// Change a character here and it changes in every future episode at once.
import * as THREE from 'three';

export const COLORS = { zoomi: '#ff8a2a', bolt: '#19c3b4', tumble: '#9b5cff', pip: '#4cd964', kiko: '#ffd23f', hoot: '#eaf4ff', dot: '#ff6b5a', glim: '#4fc9e0', flick: '#ffb02e' };

const S = new THREE.SphereGeometry(1, 48, 32);
const CAPS = {}; const cap = (r, l) => (CAPS[r + ',' + l] ||= new THREE.CapsuleGeometry(r, l, 10, 28));
const MATS = {};
const toy = (c, o = {}) => { const k = c + JSON.stringify(o); return MATS[k] ||= new THREE.MeshPhysicalMaterial(Object.assign({ color: c, roughness: .45, clearcoat: .5, clearcoatRoughness: .4 }, o)); };
const fluff = c => toy(c, { roughness: .85, clearcoat: 0, sheen: 1, sheenColor: new THREE.Color(c).lerp(new THREE.Color('#ffffff'), .45), sheenRoughness: .5 });
const glow = (c, i = 1.6) => toy(c, { emissive: c, emissiveIntensity: i, roughness: .3 });
function m(g, mat, p, s, r) { const x = new THREE.Mesh(g, mat); if (p) x.position.set(...p); if (s !== undefined) (typeof s === 'number' ? x.scale.setScalar(s) : x.scale.set(...s)); if (r) x.rotation.set(...r); x.castShadow = true; x.receiveShadow = true; return x; }
const grp = (p, parent) => { const g = new THREE.Group(); if (p) g.position.set(...p); if (parent) parent.add(g); return g; };

// ---------- face parts ----------
function eye(par, x, y, z, r, iris, o = {}) {
  const e = grp([x, y, z], par);
  e.add(m(S, toy('#ffffff', { roughness: .2, clearcoat: 1 }), [0, 0, 0], [r, r * 1.18, r * .62]));
  e.add(m(S, toy(iris, { roughness: .15, clearcoat: 1 }), [0, -r * .06, r * .42], [r * .66, r * .74, r * .3]));
  e.add(m(S, toy('#111018', { roughness: .1, clearcoat: 1 }), [0, -r * .06, r * .52], [r * .36, r * .4, r * .2]));
  const h = m(S, new THREE.MeshBasicMaterial({ color: '#ffffff' }), [r * .22, r * .26, r * .6], r * .17); h.castShadow = false; e.add(h);
  e.rotation.y = x * (o.splay ?? 1.1); e.userData = { r, ry: e.rotation.y };
  return e;
}
function mouthShape(w, h) { const s = new THREE.Shape(); s.moveTo(-w, h * .25); s.quadraticCurveTo(0, -h * .05, w, h * .25); s.quadraticCurveTo(w * .9, -h, 0, -h); s.quadraticCurveTo(-w * .9, -h, -w, h * .25); return s; }
function mouth(par, y, z, w, col = '#5a1626') {
  const g = grp([0, y, z], par);
  const inner = m(new THREE.ShapeGeometry(mouthShape(w, w * .9), 24), new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide }));
  const tongue = m(new THREE.CircleGeometry(w * .45, 24), new THREE.MeshBasicMaterial({ color: '#ff7a8e' }), [0, -w * .62, .002], [1, .6, 1]);
  inner.castShadow = tongue.castShadow = false; g.add(inner, tongue); return g;
}
function cheeks(par, x, y, z, r) { for (const s of [-1, 1]) { const c = m(S, new THREE.MeshBasicMaterial({ color: '#ff8fb3', transparent: true, opacity: .55 }), [s * x, y, z], [r * 1.3, r * .75, r * .3]); c.rotation.y = s * .9; c.castShadow = false; par.add(c); } }
function star(r = .1, d = .05) { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + Math.PI / 2, rr = i % 2 ? r * .45 : r; i ? s.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : s.moveTo(Math.cos(a) * rr, Math.sin(a) * rr); } return new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: d * .4, bevelThickness: d * .4, bevelSegments: 3 }); }

// ---------- a kid / biped rig ----------
function biped(o) {
  const root = new THREE.Group(), body = grp([0, 0, 0], root);
  const hip = o.hip;
  const legs = [-1, 1].map(s => { const L = grp([s * o.legX, hip, 0], body); L.add(m(cap(o.legR, o.legL * .5), toy(o.pants), [0, -o.legL * .25 - o.legR * .3, 0])); const K = grp([0, -o.legL * .5 - o.legR * .3, 0], L); K.add(m(cap(o.legR, o.legL * .5), toy(o.pants), [0, -o.legL * .25, 0])); K.add(m(S, toy(o.shoe, o.shoeMat), [0, -o.legL * .5 - o.legR * .8, o.legR * .45], [o.legR * 1.35, o.legR * .95, o.legR * 1.7])); L.userData.knee = K; return L; });
  const torso = m(cap(o.torsoR, o.torsoL), o.torsoMat || toy(o.shirt), [0, hip + o.torsoL / 2 + o.torsoR * .55, 0], [1, 1, .9]); body.add(torso);
  const sh = hip + o.torsoL + o.torsoR * .7;
  const arms = [-1, 1].map(s => { const A = grp([s * (o.torsoR + o.armR * .55), sh, 0], body); A.add(m(cap(o.armR, o.armL * .5), toy(o.sleeve || o.shirt), [0, -o.armL * .25, 0])); const E = grp([0, -o.armL * .5, 0], A); E.add(m(cap(o.armR, o.armL * .5), toy(o.sleeve || o.shirt), [0, -o.armL * .25, 0])); E.add(m(S, toy(o.hand), [0, -o.armL * .5 - o.armR * .9, 0], o.armR * 1.3)); A.userData.elbow = E; A.rotation.z = s * .22; return A; });
  const headPivot = grp([0, sh + o.headR * .62, 0], body), head = grp([0, o.headR * .72, 0], headPivot);
  head.add(m(S, toy(o.skin, { clearcoat: .15, roughness: .55 }), [0, 0, 0], [o.headR, o.headR * .97, o.headR * .95]));
  const R = o.headR, eyes = [-1, 1].map(s => eye(head, s * R * .36, R * .08, R * .78, R * .27, o.iris));
  const mo = mouth(head, -R * .34, R * .93, R * .2); mo.rotation.x = -.18;
  cheeks(head, R * .58, -R * .2, R * .74, R * .16);
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs, hip, R };
}

// ---------- the characters ----------
function zoomi() {
  const c = biped({ hip: .36, legX: .1, legR: .085, legL: .18, pants: COLORS.zoomi, shoe: '#f4f6fb', torsoR: .2, torsoL: .16, shirt: COLORS.zoomi, armR: .066, armL: .22, hand: '#f4f6fb', headR: .34, skin: '#a8694a', iris: '#5b3415' });
  const h = c.head, R = c.R, hair = toy('#2b1a14', { roughness: .7, clearcoat: .1, sheen: .6, sheenColor: new THREE.Color('#6b4a3a') });
  h.add(m(new THREE.SphereGeometry(R * 1.04, 48, 32, 0, Math.PI * 2, 0, Math.PI * .5), hair, [0, R * .05, -R * .06], [1, .95, 1], [-.35, 0, 0]));
  for (const s of [-1, 1]) h.add(m(S, hair, [s * R * .92, R * .55, -R * .1], R * .44));
  for (const s of [-1, 1]) h.add(m(new THREE.TorusGeometry(R * .2, R * .07, 12, 32), toy(COLORS.zoomi), [s * R * .72, R * .42, -R * .05], 1, [0, s * 1.2, 0]));
  c.body.add(m(new THREE.TorusGeometry(.17, .05, 16, 48), toy('#f4f6fb'), [0, .36 + .16 + .2 * .7 + .02, 0], 1, [Math.PI / 2, 0, 0]));
  c.body.add(m(star(.065, .02), glow('#ffd23f', .5), [0, .63, .175]));
  const pack = m(new THREE.BoxGeometry(.3, .32, .14, 3, 3, 3), toy('#f4f6fb'), [0, .62, -.2]); c.body.add(pack);
  c.body.add(m(new THREE.BoxGeometry(.31, .05, .15), toy(COLORS.zoomi), [0, .66, -.2]));
  for (const s of [-1, 1]) c.legs[s < 0 ? 0 : 1].add(m(new THREE.TorusGeometry(.09, .025, 10, 32), toy('#f4f6fb'), [0, -.1, 0], 1, [Math.PI / 2, 0, 0]));
  c.kind = 'kid'; c.height = 1.45; return c;
}
function kiko() {
  const c = biped({ hip: .36, legX: .1, legR: .09, legL: .18, pants: '#3b6fd8', shoe: '#ff5a3c', torsoR: .2, torsoL: .16, shirt: COLORS.kiko, armR: .066, armL: .22, hand: '#f2c6a0', headR: .34, skin: '#f2c6a0', iris: '#3a6ea8' });
  const h = c.head, R = c.R, hair = toy('#4a2c1a', { roughness: .65, clearcoat: .15, sheen: .6, sheenColor: new THREE.Color('#8a5a3a') });
  h.add(m(new THREE.SphereGeometry(R * 1.05, 48, 32, 0, Math.PI * 2, 0, Math.PI * .5), hair, [0, R * .04, -R * .05], 1, [-.3, 0, 0]));
  for (let i = 0; i < 4; i++) h.add(m(S, hair, [(i - 1.5) * R * .32, R * .78, R * .55], [R * .24, R * .2, R * .22]));
  h.add(m(new THREE.TorusGeometry(R * .9, R * .055, 12, 64), toy('#c98a4a'), [0, R * .42, -R * .02], [1, 1, 1.02], [Math.PI / 2 - .22, 0, 0]));
  for (const s of [-1, 1]) { const g = grp([s * R * .33, R * .6, R * .78], h); g.rotation.x = -.55; g.add(m(new THREE.CylinderGeometry(R * .2, R * .2, R * .14, 32), toy('#ff5a3c', { clearcoat: 1 }), [0, 0, 0], 1, [Math.PI / 2, 0, 0])); g.add(m(new THREE.CylinderGeometry(R * .16, R * .16, R * .02, 32), toy('#7ff6ff', { roughness: .05, clearcoat: 1, emissive: '#2fb8d8', emissiveIntensity: .25 }), [0, 0, R * .07], 1, [Math.PI / 2, 0, 0])); }
  c.body.add(m(new THREE.TorusGeometry(.2, .045, 12, 48), toy('#8a5a32'), [0, .42, 0], [1, 1, 1], [Math.PI / 2, 0, 0]));
  const wr = grp([.17, .4, .1], c.body); wr.rotation.z = -.3; wr.add(m(new THREE.BoxGeometry(.035, .16, .02), toy('#c9d2e0', { metalness: .7, roughness: .3 }))); wr.add(m(new THREE.TorusGeometry(.03, .013, 8, 20, Math.PI * 1.5), toy('#c9d2e0', { metalness: .7, roughness: .3 }), [0, .09, 0]));
  c.body.add(m(new THREE.BoxGeometry(.06, .08, .05), toy('#ff5a3c'), [-.15, .4, .14]));
  for (const s of [-1, 1]) c.body.add(m(new THREE.BoxGeometry(.05, .3, .02), toy('#3b6fd8'), [s * .1, .6, .17], 1, [-.1, 0, 0]));
  c.kind = 'kid'; c.height = 1.45; return c;
}
function tumble(col = COLORS.tumble, size = 1) {
  const root = new THREE.Group(), body = grp([0, 0, 0], root), fur = fluff(col); root.scale.setScalar(size); const _c = 0, cream = fluff('#fff0d6');
  body.add(m(S, fur, [0, .72, 0], [.5, .55, .45]));
  body.add(m(S, cream, [0, .68, .2], [.34, .38, .3]));
  const moon = new THREE.Shape(); moon.absarc(0, 0, .1, Math.PI * .25, Math.PI * 1.75, false); moon.absarc(.05, 0, .085, Math.PI * 1.6, Math.PI * .4, true);
  body.add(m(new THREE.ExtrudeGeometry(moon, { depth: .02, bevelEnabled: true, bevelSize: .008, bevelThickness: .008 }), glow('#ffe07a', .35), [-.02, .8, .49], 1, [0, 0, .6]));
  const legs = [-1, 1].map(s => { const L = grp([s * .22, .32, 0], body); L.add(m(cap(.14, .1), fur, [0, -.1, 0])); L.add(m(new THREE.CylinderGeometry(.16, .18, .16, 32), toy('#cfd8e8', { metalness: .6, roughness: .3 }), [0, -.27, .02])); L.add(m(new THREE.TorusGeometry(.15, .025, 10, 32), glow('#ff8a2a', 1.2), [0, -.35, .02], 1, [Math.PI / 2, 0, 0])); return L; });
  const arms = [-1, 1].map(s => { const A = grp([s * .46, .95, 0], body); A.add(m(cap(.12, .12), fur, [0, -.12, 0])); const E = grp([0, -.18, 0], A); E.add(m(cap(.12, .12), fur, [0, -.06, 0])); E.add(m(S, cream, [0, -.2, .03], [.12, .1, .1])); A.userData.elbow = E; A.rotation.z = s * .35; return A; });
  const headPivot = grp([0, 1.2, 0], body), head = grp([0, .3, 0], headPivot), R = .42;
  head.add(m(S, fur, [0, 0, 0], [R, R * .93, R * .9]));
  for (const s of [-1, 1]) { head.add(m(S, fur, [s * R * .72, R * .78, -R * .05], R * .3)); head.add(m(S, toy('#ffa8c8', { roughness: .7 }), [s * R * .72, R * .78, R * .12], [R * .17, R * .17, R * .08])); }
  head.add(m(S, cream, [0, -R * .28, R * .72], [R * .42, R * .32, R * .3]));
  head.add(m(S, toy('#2a1d3a', { roughness: .2, clearcoat: 1 }), [0, -R * .14, R * 1.0], [R * .14, R * .1, R * .08]));
  const eyes = [-1, 1].map(s => eye(head, s * R * .34, R * .2, R * .74, R * .19, '#3a2410'));
  const mo = mouth(head, -R * .44, R * .98, R * .16); mo.rotation.x = -.35;
  cheeks(head, R * .62, -R * .12, R * .66, R * .13);
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs, R, kind: 'bear', height: 1.95 };
}
function bolt(col = COLORS.bolt, size = 1) {
  const root = new THREE.Group(), body = grp([0, .32, 0], root); root.scale.setScalar(size); const teal = toy(col, { roughness: .28, clearcoat: 1, clearcoatRoughness: .15 }), metal = toy('#cfd8e8', { metalness: .6, roughness: .3 });
  body.add(m(cap(.2, .14), toy('#f2f7fb', { roughness: .3, clearcoat: 1 }), [0, .21, 0]));
  body.add(m(new THREE.TorusGeometry(.2, .03, 12, 48), glow('#7ff6ff', 1.4), [0, 0, 0], 1, [Math.PI / 2, 0, 0]));
  body.add(m(S, glow('#7ff6ff', .6), [0, .22, .16], [.05, .05, .02]));
  const arms = [-1, 1].map(s => { const A = grp([s * .2, .3, 0], body); A.add(m(cap(.035, .1), metal, [0, -.07, 0])); const E = grp([0, -.12, 0], A); E.add(m(S, metal, [0, 0, 0], .045)); E.add(m(cap(.035, .1), metal, [0, -.05, 0])); E.add(m(S, teal, [0, -.15, 0], .06)); A.userData.elbow = E; A.rotation.z = s * .4; return A; });
  const headPivot = grp([0, .38, 0], body), head = grp([0, .36, 0], headPivot), R = .4;
  head.add(m(S, teal, [0, 0, 0], R));
  head.add(m(new THREE.SphereGeometry(R * 1.012, 64, 32, Math.PI / 2 - Math.PI * .3, Math.PI * .6, Math.PI * .3, Math.PI * .42), toy('#0d1b3d', { roughness: .12, clearcoat: 1 })));
  const eyeMat = new THREE.MeshBasicMaterial({ color: '#7ff6ff' }), eyes = [-1, 1].map(s => { const e = grp([s * R * .3, R * .12, R * .93], head); e.add(m(S, eyeMat, [0, 0, 0], [R * .14, R * .18, R * .05])); e.add(m(S, new THREE.MeshBasicMaterial({ color: '#ffffff' }), [R * .04, R * .06, R * .04], R * .04)); e.rotation.y = s * .32; return e; });
  eyes.forEach(e => e.userData = { r: R * .16, ry: e.rotation.y });
  const mo = grp([0, -R * .28, R * .9], head); mo.rotation.x = -.3; const arc = m(new THREE.TorusGeometry(R * .2, R * .04, 12, 32, Math.PI * .8), eyeMat, [0, R * .14, 0], 1, [0, 0, Math.PI * 1.1]); mo.add(arc);
  cheeks(head, R * .55, -R * .1, R * .86, R * .11);
  for (const s of [-1, 1]) head.add(m(new THREE.CylinderGeometry(R * .2, R * .2, R * .18, 40), toy(COLORS.zoomi, { roughness: .3, clearcoat: 1 }), [s * R, 0, 0], 1, [0, 0, Math.PI / 2]));
  head.add(m(new THREE.CylinderGeometry(.015, .015, .2, 12), metal, [0, R + .08, 0]));
  head.add(m(star(.07, .03), glow('#ffd23f', .5), [0, R + .2, -.015]));
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs: [], R, kind: 'robot', hover: .12, height: 1.35 };
}
function pip(col = COLORS.pip, size = 1) {
  const root = new THREE.Group(), body = grp([0, 0, 0], root); root.scale.setScalar(size); const green = toy(col, { roughness: .35, clearcoat: .8 });
  const legs = [-1, 1].map(s => { const L = grp([s * .09, .1, 0], body); L.add(m(S, green, [0, -.05, .03], [.07, .055, .09])); return L; });
  body.add(m(S, green, [0, .32, 0], [.27, .3, .25]));
  body.add(m(S, toy('#c9ffb8', { roughness: .4 }), [0, .27, .14], [.15, .16, .12]));
  const arms = [-1, 1].map(s => { const A = grp([s * .24, .36, 0], body); A.add(m(cap(.04, .1), green, [0, -.07, 0])); A.rotation.z = s * .5; return A; });
  const headPivot = grp([0, .5, 0], body), head = grp([0, .12, 0], headPivot), R = .3;
  head.add(m(S, green, [0, 0, 0], [R, R * .9, R * .92]));
  const ant = [];
  for (const s of [-1, 1]) { const a = grp([s * R * .4, R * .7, 0], head); a.rotation.z = -s * .35; a.add(m(new THREE.CylinderGeometry(.012, .016, .22, 10), green, [0, .11, 0])); const tip = m(S, glow('#eaff70', 2.2), [0, .24, 0], .055); a.add(tip); ant.push(tip); }
  const eyes = [-1, 1].map(s => eye(head, s * R * .38, R * .1, R * .7, R * .3, '#6a2fb8', { splay: 1.3 }));
  const mo = mouth(head, -R * .38, R * .86, R * .17); mo.rotation.x = -.25;
  cheeks(head, R * .62, -R * .2, R * .68, R * .14);
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs, R, ant, kind: 'alien', height: .95 };
}
function hoot(col = '#f4f8ff', size = 1, belly = '#9fd8ff') {
  const root = new THREE.Group(), body = grp([0, .2, 0], root); root.scale.setScalar(size); const white = toy(col, { roughness: .35, clearcoat: .9 }), sky = toy(belly, { roughness: .4, clearcoat: .6 });
  body.add(m(S, white, [0, .4, 0], [.33, .38, .31]));
  body.add(m(S, sky, [0, .36, .16], [.22, .26, .18]));
  const pc = document.createElement('canvas'); pc.width = 128; pc.height = 64; const g = pc.getContext('2d'); g.fillStyle = '#1e4fb8'; g.fillRect(0, 0, 128, 64); g.strokeStyle = '#8fc4ff'; g.lineWidth = 2; for (let x = 0; x <= 128; x += 21) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 64); g.stroke(); } for (let y = 0; y <= 64; y += 21) { g.beginPath(); g.moveTo(0, y); g.lineTo(128, y); g.stroke(); }
  const pt = new THREE.CanvasTexture(pc); pt.colorSpace = THREE.SRGBColorSpace; const panel = new THREE.MeshPhysicalMaterial({ map: pt, roughness: .25, metalness: .3, clearcoat: 1 });
  const arms = [-1, 1].map(s => { const A = grp([s * .34, .42, -.05], body); A.add(m(new THREE.CylinderGeometry(.018, .018, .14, 10), toy('#cfd8e8', { metalness: .6 }), [s * .07, 0, 0], 1, [0, 0, Math.PI / 2])); const w = grp([s * .36, .04, 0], A); w.rotation.set(-.15, s * .35, s * .3); w.add(m(new THREE.BoxGeometry(.48, .3, .025), panel)); w.add(m(new THREE.BoxGeometry(.5, .32, .012), toy('#cfd8e8', { metalness: .7, roughness: .3 }), [0, 0, -.015])); return A; });
  const headPivot = grp([0, .7, 0], body), head = grp([0, .16, 0], headPivot), R = .36;
  head.add(m(S, white, [0, 0, 0], [R * 1.12, R, R * .95]));
  for (const s of [-1, 1]) head.add(m(S, toy('#dff1ff', { roughness: .5 }), [s * R * .38, R * .02, R * .62], [R * .46, R * .5, R * .32]));
  for (const s of [-1, 1]) head.add(m(new THREE.ConeGeometry(R * .2, R * .5, 20), toy('#9fd8ff', { roughness: .4, clearcoat: .6 }), [s * R * .72, R * .9, 0], 1, [0, 0, -s * .45]));
  const eyes = [-1, 1].map(s => { const e = eye(head, s * R * .38, R * .04, R * .8, R * .3, '#f2a516', { splay: .5 }); e.add(m(new THREE.TorusGeometry(R * .36, R * .05, 12, 40), toy('#c9a14a', { metalness: .8, roughness: .25 }), [0, 0, R * .18])); return e; });
  const beak = grp([0, -R * .25, R * 1.05], head); beak.add(m(new THREE.ConeGeometry(R * .12, R * .25, 16), toy('#ffb43a', { clearcoat: 1 }), [0, 0, 0], 1, [Math.PI, 0, 0]));
  const mo = mouth(head, -R * .5, R * .97, R * .12); mo.rotation.x = -.3;
  head.add(m(new THREE.CylinderGeometry(.008, .008, .14, 8), toy('#cfd8e8', { metalness: .6 }), [0, R + .06, 0])); head.add(m(S, glow('#ff6b5a', 1.6), [0, R + .14, 0], .025));
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs: [], R, kind: 'owl', hover: .25, height: 1.3 };
}
function dot(col = COLORS.dot, tailCol = '#e9ff6a', size = 1) {
  const root = new THREE.Group(), body = grp([0, 0, 0], root), red = toy(col, { roughness: .4, clearcoat: .8, emissive: col, emissiveIntensity: .22 }); root.scale.setScalar(size);
  const tail = m(S, glow(tailCol, 2.4), [0, .16, -.17], [.13, .12, .15]); body.add(tail);
  body.add(m(S, toy('#3a2a4a', { roughness: .5 }), [0, .18, -.04], [.11, .1, .13]));
  const wm = new THREE.MeshPhysicalMaterial({ color: '#e8f6ff', transparent: true, opacity: .45, roughness: .1, side: THREE.DoubleSide, depthWrite: false });
  const arms = [-1, 1].map(s => { const W = grp([s * .05, .26, -.05], body); const w = m(S, wm, [s * .13, .03, -.03], [.15, .02, .07], [0, s * .5, 0]); w.castShadow = false; W.add(w); return W; });
  const headPivot = grp([0, .22, .1], body), head = grp([0, .08, 0], headPivot), R = .14;
  head.add(m(S, red, [0, 0, 0], R));
  for (const s of [-1, 1]) { const a = grp([s * R * .35, R * .8, 0], head); a.rotation.set(-.4, 0, -s * .4); a.add(m(new THREE.CylinderGeometry(.005, .006, .12, 8), toy('#3a2a4a'), [0, .06, 0])); a.add(m(S, toy('#3a2a4a'), [0, .12, 0], .014)); }
  const eyes = [-1, 1].map(s => eye(head, s * R * .38, R * .12, R * .72, R * .32, '#2a1a3a', { splay: 1.3 }));
  const mo = mouth(head, -R * .4, R * .9, R * .2); mo.rotation.x = -.25;
  cheeks(head, R * .62, -R * .2, R * .68, R * .15);
  return { root, body, head, headPivot, eyes, mouth: mo, arms, legs: [], R, tail, kind: 'bug', hover: .6, height: .5 };
}

// Dot's firefly friends (guests from Ep1): same build as Dot, own colours, a bit smaller
const glim = () => dot('#4fc9e0', '#a8fff0', .8), flick = () => dot('#ffb02e', '#fff27a', .75);
export const BUILD = { zoomi, kiko, tumble, bolt, pip, hoot, dot, glim, flick };

// Guests for automatic missions: one of the crew's body types in the guest's own colour and size, so they always look
// like they belong in Little Orbit. spec = {name, kind: bug|bear|owl|alien|robot, color, accent, size}
const KIND = { bug: (g) => dot(g.color, g.accent || '#fff27a', g.size || .8), bear: (g) => tumble(g.color, g.size || .62), owl: (g) => hoot(g.color, g.size || .7, g.accent || '#ffe6a8'),
  alien: (g) => pip(g.color, g.size || .75), robot: (g) => bolt(g.color, g.size || .7) };
export function addGuests(guests) { for (const g of guests || []) { if (BUILD[g.name]) continue; BUILD[g.name] = () => KIND[g.kind](g); COLORS[g.name] = g.color; BROW[g.name] = g.kind === 'robot' ? 'glow' : '#3a2a4a'; } }
export const BROW = { zoomi: '#2b1a14', kiko: '#4a2c1a', tumble: '#5a2fa8', pip: '#2a8a3a', hoot: '#7fb8e8', dot: '#3a2a4a', glim: '#1f4a5a', flick: '#5a3a10', bolt: 'glow' };
function addBrows(c, n) {
  c.brows = c.eyes.map((e, i) => {
    const r = e.userData.r, side = i ? 1 : -1, g = grp([e.position.x, e.position.y + r * (n === 'bolt' ? 2.35 : 1.45), e.position.z + r * .25], c.head);
    g.rotation.y = e.userData.ry; const mat = BROW[n] === 'glow' ? new THREE.MeshBasicMaterial({ color: '#7ff6ff' }) : toy(BROW[n], { roughness: .6, clearcoat: .2 });
    const b = m(cap(r * .14, r * .95), mat, [0, 0, 0], [1, 1, .55], [0, 0, Math.PI / 2]); b.castShadow = false; g.add(b); g.userData = { y0: g.position.y, r, side }; return g;
  });
}
export function makeCrew(names = Object.keys(BUILD)) { const o = {}; for (const n of names) { o[n] = BUILD[n](); addBrows(o[n], n); o[n].name = n; o[n].seed = [...n].reduce((a, ch) => a + ch.charCodeAt(0), 0) * .37; } return o; }

// ---------- animation: one pure function of time ----------
const sm = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
export const VIS = { A: [1, .15], B: [1.05, .45], C: [1.1, .8], D: [1.15, 1.2], E: [.85, .8], F: [.6, .55], G: [1, .3], H: [1.05, .65] };
const hsh = x => { const v = Math.sin(x * 127.1) * 43758.5453; return v - Math.floor(v); };
const GEST = { present: [[-1.0, -.7, -.45], [-1.0, .7, -.45]], shrug: [[-.25, -.75, -1.5], [-.25, .75, -1.5]], think: [null, [-.75, -.5, -2.25]], point: [null, [-1.4, .42, 0]], cheer: [[0, -2.6, -.3], [0, 2.6, -.3]], hug: [[-1.3, -.35, -1.1], [-1.3, .35, -1.1]], wow: [[-.4, -1.1, -1.9], [-.4, 1.1, -1.9]] };
function jump(t, s) { const u = (t / .72 + s) % 1; let y = 0, sy = 1;
  if (u < .16) sy = 1 - .13 * Math.sin(u / .16 * Math.PI / 2);                       // anticipation crouch
  else if (u < .74) { const a = (u - .16) / .58; y = Math.sin(a * Math.PI) * .3; sy = 1 + .12 * Math.max(0, 1 - a * 2.2) - .02; } // stretch on take-off
  else if (u < .9) sy = 1 - .15 * Math.sin((u - .74) / .16 * Math.PI);               // squash on landing
  return [y, sy]; }
function blink(t, seed) { const p = 3.1 + (seed % 1.7), u = ((t + seed) % p) / p * p; return u < .13 ? 1 - Math.sin(u / .13 * Math.PI) * .92 : 1; }
// st: { talk 0..1, look (yaw rad), tilt, wave 0..1, cheer 0..1 (jump), walk (speed), point 0..1, glow, x,z,face }
export function pose(c, t, st = {}) {
  const s = c.seed, talk = st.talk || 0, cheer = st.cheer || 0, walk = st.walk || 0, hov = c.hover || 0;
  const [jy, jsy] = cheer ? jump(t, s) : [0, 1]; const hop = jy * cheer;
  const walkB = walk ? Math.abs(Math.sin(t * 8 * walk)) * .05 : 0;
  c.root.position.y = (st.y || 0) + hov + (hov ? Math.sin(t * 2 + s) * .05 : 0) + hop + walkB;
  const sq = 1 + (jsy - 1) * cheer; c.body.scale.set((1 - .02 * Math.sin(t * 2.4 + s)) / Math.sqrt(sq), (1 + .025 * Math.sin(t * 2.4 + s)) * sq, 1 / Math.sqrt(sq));
  c.body.rotation.z = Math.sin(t * 1.3 + s) * .025 + (walk ? Math.sin(t * 8 * walk) * .05 : 0);
  c.body.rotation.x = (st.lean || 0) + talk * .03;
  c.headPivot.rotation.y = (st.look || 0) + Math.sin(t * .9 + s) * .06;
  c.headPivot.rotation.x = -talk * .06 * (1 + Math.sin(t * 9)) + (st.nod || 0);
  c.headPivot.rotation.z = (st.tilt || 0) + Math.sin(t * 1.1 + s * 2) * .04;
  const b = blink(t, s), k = Math.floor(t / 1.35 + s), dart = (hsh(k + s) - .5) * .22 * (talk > 0 ? .5 : 1), dy = (hsh(k * 1.7 + s) - .5) * .12;
  const surpr = st.brow ? st.brow.up || 0 : 0;
  for (const e of c.eyes) { e.scale.y = b * (1 + .1 * surpr); e.scale.x = 1 + .06 * surpr; e.rotation.y = e.userData.ry + dart + (st.look || 0) * .25; e.rotation.x = dy; }
  const br = st.brow || {}; for (const g of c.brows || []) { const u = g.userData; g.position.y = u.y0 + u.r * (.38 * (br.up || 0) + .18 * (br.worry || 0) + (u.side > 0 ? .3 * (br.asym || 0) : 0) + .12 * talk * Math.sin(t * 7)); g.rotation.z = -u.side * .4 * (br.worry || 0) + u.side * .12 * (br.up || 0); if (b < .5) g.position.y -= u.r * .1; }
  const open = Math.min(1, talk);
  const mv = st.mouth;   // [width, open] from Rhubarb, or null at rest
  if (c.kind === 'robot') c.mouth.scale.set(mv ? .9 + (mv[0] - 1) * 1.2 : 1 + (cheer ? .2 : 0), mv ? .6 + mv[1] * 1.5 : 1 + (cheer ? .8 : 0), 1);
  else if (mv) c.mouth.scale.set(1.1 * mv[0], .25 + mv[1] * 1.05, 1);
  else c.mouth.scale.set(1.15 - open * .15, .5 + open * 1.0 + (cheer ? .55 : 0) + .15 * (br.up || 0), 1);
  const [aL, aR] = c.arms, sd = c.kind === 'owl' ? 0 : 1;
  if (c.kind === 'owl') { const fl = talk > 0 ? 7 : 3, amp = talk > 0 ? .25 : .12; aL.rotation.z = Math.sin(t * fl + s) * amp; aR.rotation.z = -Math.sin(t * fl + s) * amp; }
  else if (c.kind === 'bug') { const f = Math.sin(t * 46) * .6; aL.rotation.z = f; aR.rotation.z = -f; }
  else {
    const base = c.kind === 'bear' ? .35 : c.kind === 'robot' ? .4 : c.kind === 'alien' ? .5 : .22;
    const swing = walk ? Math.sin(t * 8 * walk) * .55 : Math.sin(t * 2 + s) * .04 + talk * Math.sin(t * 5 + s) * .18;
    aL.rotation.set(swing, 0, -base - cheer * 2.4 * sm(cheer));
    aR.rotation.set(-swing, 0, base + cheer * 2.4 * sm(cheer));
    const gs = st.gest && GEST[st.gest.name], gw = st.gest ? sm(st.gest.w) : 0;
    const eb = [aL, aR].map(A => A.userData.elbow), ebend = walk ? -.45 : -.22 - talk * .12 * (1 + Math.sin(t * 5 + s)) - cheer * .3;
    for (const E of eb) if (E) E.rotation.set(ebend, 0, 0);
    if (gs && gw > 0 && !cheer) gs.forEach((g, i) => { if (!g) return; const A = i ? aR : aL, E = eb[i]; A.rotation.x += (g[0] - A.rotation.x) * gw; A.rotation.z += (g[1] - A.rotation.z) * gw; if (E) E.rotation.x += (g[2] - E.rotation.x) * gw; });
    if (st.gest && st.gest.name === 'shrug') c.headPivot.rotation.z += .18 * gw; if (st.gest && st.gest.name === 'think') { c.headPivot.rotation.z += .14 * gw; c.headPivot.rotation.x += .08 * gw; }
    if (st.wave) { aR.rotation.z = base + 2.2 * st.wave + Math.sin(t * 11) * .12 * st.wave; aR.rotation.x = 0; if (eb[1]) eb[1].rotation.set(0, 0, st.wave * (.35 + Math.sin(t * 11) * .45)); }
    if (st.hold && eb[1]) { aR.rotation.set(-.9 * st.hold, 0, base); eb[1].rotation.set(-1.0 * st.hold, 0, 0); }
    if (st.point) { aR.rotation.set(-1.4 * st.point, 0, base + .2 * st.point); if (eb[1]) eb[1].rotation.set(0, 0, 0); }
  }
  const crouch = Math.max(0, 1 - jsy) * cheer * 5.5, sit = st.sit || 0;
  for (const [i, L] of c.legs.entries()) { const ph = t * 8 * walk + i * Math.PI, K = L.userData.knee, kick = sit ? Math.sin(t * 6 + i * 2 + s) * .15 * (st.kick || 0) : 0;
    L.rotation.x = ((walk ? Math.sin(ph) * .6 : 0) - crouch * .5) * (1 - sit) - 1.45 * sit;
    if (K) K.rotation.x = ((walk ? .12 + .85 * Math.max(0, Math.sin(ph + 1.9)) : 0) + crouch) * (1 - sit) + (1.45 + kick) * sit; }
  if (crouch && c.hip) c.root.position.y -= c.hip * (1 - Math.cos(crouch * .5)) * .9;
  if (c.ant) for (const a of c.ant) a.material.emissiveIntensity = 2.2 * (st.glow ?? 1);
  if (c.tail) c.tail.material.emissiveIntensity = 2.4 * (.75 + .25 * Math.sin(t * 3)) * (st.glow ?? 1);
  if (st.x !== undefined) c.root.position.x = st.x; if (st.z !== undefined) c.root.position.z = st.z; if (st.face !== undefined) c.root.rotation.y = st.face;
  if (st.scale !== undefined) c.root.scale.setScalar(st.scale);
}

// Little Orbit - episode renderer. Worlds + directing; every frame is a pure function of t.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { makeCrew, pose, VIS, COLORS, addGuests } from './crew.js';
import { TIMING } from './timing.js';

let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const pop1 = k => k <= 0 ? .001 : k >= 1 ? 1 : 1 + Math.sin(k * Math.PI) * .25 * (1 - k) - (1 - k) * (1 - k) * .9;
const cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = x => { x = cl(x); return x * x * (3 - 2 * x); }, mix = (a, b, k) => a + (b - a) * k;
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const S = new THREE.SphereGeometry(1, 48, 32);
const toy = (c, o = {}) => new THREE.MeshPhysicalMaterial(Object.assign({ color: c, roughness: .45, clearcoat: .5, clearcoatRoughness: .4 }, o));
const glowM = (c, i = 2) => new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: i });
function M(g, mat, p, s, r, parent) { const x = new THREE.Mesh(g, mat); if (p) x.position.set(...p); if (s !== undefined) (typeof s === 'number' ? x.scale.setScalar(s) : x.scale.set(...s)); if (r) x.rotation.set(...r); x.castShadow = x.receiveShadow = true; if (parent) parent.add(x); return x; }
const dotTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.35, 'rgba(255,255,255,.8)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();

// ---------- shaders ----------
const NOISE = `float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p*=2.03;a*=.5;}return s;}`;
const VS = `varying vec3 vN;varying vec3 vW;varying vec3 vP;void main(){vP=position;vN=normalize(mat3(modelMatrix)*normal);vec4 w=modelMatrix*vec4(position,1.);vW=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`;
function phaseMat(lit = '#fbf6e6', o = {}) {
  return new THREE.ShaderMaterial({ uniforms: { sun: { value: V(1, 0, 0) }, isDir: { value: o.dir ? 1 : 0 }, lit: { value: new THREE.Color(lit) }, dark: { value: new THREE.Color(o.dark || '#20284e') }, alpha: { value: 1 } }, transparent: !!o.transparent, vertexShader: VS,
    fragmentShader: NOISE + `uniform vec3 sun;uniform float isDir;uniform vec3 lit;uniform vec3 dark;uniform float alpha;varying vec3 vN;varying vec3 vW;varying vec3 vP;
    void main(){vec3 L=normalize(isDir>.5?sun:sun-vW);float d=dot(normalize(vN),L);float k=smoothstep(-.04,.1,d);
    float cr=smoothstep(.55,.62,fbm(normalize(vP)*3.2))*.16+fbm(normalize(vP)*9.)*.12;vec3 c=mix(dark,lit*(1.-cr)*(.72+.3*max(d,0.)),k);gl_FragColor=vec4(c,alpha);}` });
}
function earthMat() {
  return new THREE.ShaderMaterial({ uniforms: { sun: { value: V(-.6, .5, .6).normalize() }, t: { value: 0 } }, vertexShader: VS,
    fragmentShader: NOISE + `uniform vec3 sun;uniform float t;varying vec3 vN;varying vec3 vW;varying vec3 vP;
    void main(){vec3 p=normalize(vP);float n=fbm(p*2.2+vec3(3.1));float land=smoothstep(.53,.56,n);vec3 sea=mix(vec3(.08,.32,.78),vec3(.16,.55,.95),fbm(p*5.));
    vec3 grn=mix(vec3(.24,.72,.33),vec3(.55,.78,.3),fbm(p*6.));vec3 c=mix(sea,grn,land);c=mix(c,vec3(.93,.86,.6),smoothstep(.53,.545,n)*(1.-smoothstep(.545,.56,n))*.8);
    float cloud=smoothstep(.55,.75,fbm(p*3.+vec3(t*.01,0.,0.)));c=mix(c,vec3(1.),cloud*.85);
    float d=dot(normalize(vN),sun);c*=.25+.85*smoothstep(-.2,.6,d);float rim=pow(1.-max(dot(normalize(vN),normalize(cameraPosition-vW)),0.),3.);c+=vec3(.35,.6,1.)*rim*.8;gl_FragColor=vec4(c,1.);}` });
}
const skyMat = (top, mid, hor, glow) => new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { a: { value: new THREE.Color(top) }, b: { value: new THREE.Color(mid) }, c: { value: new THREE.Color(hor) }, g: { value: new THREE.Color(glow) } }, vertexShader: VS,
  fragmentShader: NOISE + `uniform vec3 a;uniform vec3 b;uniform vec3 c;uniform vec3 g;varying vec3 vP;void main(){vec3 p=normalize(vP);float y=p.y;vec3 col=mix(c,b,smoothstep(-.02,.25,y));col=mix(col,a,smoothstep(.25,.85,y));
  col+=g*pow(1.-abs(y),6.)*.55;float n=fbm(p*3.+vec3(1.7));col+=vec3(.5,.35,.9)*smoothstep(.55,.8,n)*.18*smoothstep(-.1,.4,y);gl_FragColor=vec4(col,1.);}` });
function stars(n, r, minY = -1, size = .5, col = '#ffffff') { const g = new THREE.BufferGeometry(), p = [], c = []; const C = new THREE.Color(); for (let i = 0; i < n; i++) { const u = rnd() * 2 - 1, a = rnd() * 6.283, y = mix(minY, 1, rnd()), s = Math.sqrt(1 - y * y); p.push(Math.cos(a) * s * r, y * r, Math.sin(a) * s * r); C.set(col).offsetHSL(rnd() * .2 - .1, 0, rnd() * .2 - .1); const k = .5 + rnd() * .5; c.push(C.r * k, C.g * k, C.b * k); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); return new THREE.Points(g, new THREE.PointsMaterial({ size, map: dotTex, vertexColors: true, transparent: true, depthWrite: false, sizeAttenuation: true })); }
const sprite = (col, s, o = .9) => { const x = new THREE.Sprite(new THREE.SpriteMaterial({ map: dotTex, color: col, transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending })); x.scale.setScalar(s); return x; };

// ---------- props ----------
function rocket() {
  const g = new THREE.Group(), white = toy('#f6f8fc', { roughness: .25, clearcoat: 1 }), orange = toy('#ff8a2a', { roughness: .3, clearcoat: 1 }), teal = toy('#19c3b4', { roughness: .3, clearcoat: 1 });
  const prof = [[0, 0], [.5, .06], [.72, .4], [.8, 1.1], [.76, 1.8], [.62, 2.3]].map(([x, y]) => new THREE.Vector2(x, y));
  M(new THREE.LatheGeometry(prof, 64), white, [0, .35, 0], 1, null, g);
  M(new THREE.LatheGeometry([[.62, 0], [.48, .35], [.26, .66], [0, .82]].map(([x, y]) => new THREE.Vector2(x, y)), 64), orange, [0, 2.65, 0], 1, null, g);
  M(new THREE.TorusGeometry(.8, .06, 12, 64), orange, [0, 1.45, 0], 1, [Math.PI / 2, 0, 0], g);
  M(new THREE.TorusGeometry(.26, .05, 12, 40), toy('#cfd8e8', { metalness: .7, roughness: .25 }), [0, 2.05, .74], 1, [-.1, 0, 0], g);
  M(new THREE.CircleGeometry(.24, 40), toy('#123a7a', { roughness: .05, clearcoat: 1, emissive: '#1d4fa8', emissiveIntensity: .25 }), [0, 2.05, .755], 1, [-.1, 0, 0], g);
  const fin = new THREE.Shape(); fin.moveTo(0, 0); fin.lineTo(.55, -.25); fin.quadraticCurveTo(.6, .3, .1, .9); fin.lineTo(0, .9);
  for (let i = 0; i < 3; i++) { const f = M(new THREE.ExtrudeGeometry(fin, { depth: .07, bevelEnabled: true, bevelSize: .03, bevelThickness: .03, bevelSegments: 3 }), teal, [0, .45, 0], 1, null); const h = new THREE.Group(); h.rotation.y = i * Math.PI * 2 / 3 + Math.PI / 6; f.position.set(.66, .45, -.035); h.add(f); g.add(h); }
  M(new THREE.CylinderGeometry(.34, .44, .3, 40, 1, true), toy('#5a6274', { metalness: .6, roughness: .35, side: THREE.DoubleSide }), [0, .25, 0], 1, null, g);
  const flame = new THREE.Group(); flame.position.y = .1; g.add(flame);
  const fo = new THREE.Mesh(new THREE.ConeGeometry(.42, 1.8, 32, 1, true), new THREE.MeshBasicMaterial({ color: '#ff8a2a', transparent: true, opacity: .8, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })); fo.rotation.x = Math.PI; fo.position.y = -.9; flame.add(fo);
  const fi = new THREE.Mesh(new THREE.ConeGeometry(.24, 1.1, 32), new THREE.MeshBasicMaterial({ color: '#fff3b0', transparent: true, opacity: .95, blending: THREE.AdditiveBlending, depthWrite: false })); fi.rotation.x = Math.PI; fi.position.y = -.55; flame.add(fi);
  const fg = sprite('#ffb347', 3.2, .8); fg.position.y = -.6; flame.add(fg);
  g.userData.flame = flame; return g;
}
function lampProp() {
  const g = new THREE.Group(); M(new THREE.CylinderGeometry(.06, .06, 2.3, 16), toy('#ffd23f'), [0, 1.15, 0], 1, null, g); M(new THREE.CylinderGeometry(.5, .6, .14, 32), toy('#ffd23f'), [0, .07, 0], 1, null, g);
  const bulb = M(S, glowM('#fff1b8', 3.2), [0, 2.6, 0], .55, null, g); bulb.castShadow = false; const halo = sprite('#ffcf6a', 4.5, .75); halo.position.y = 2.6; g.add(halo); g.userData.bulb = bulb; return g;
}

export function init(canvas, W, H) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true }); renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(38, W / H, .05, 600);
  const hemi = new THREE.HemisphereLight('#ffffff', '#445', 1); scene.add(hemi);
  const key = new THREE.DirectionalLight('#ffffff', 2); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: .5, far: 60 }); key.shadow.bias = -.0004; key.shadow.radius = 5; scene.add(key, key.target);
  const fill = new THREE.DirectionalLight('#ffffff', .6); scene.add(fill, fill.target);
  const lampLight = new THREE.PointLight('#ffd08a', 0, 0, 1.6); scene.add(lampLight);

  // ===== OUTDOOR (the Ep1 meadow terrain; every outdoor set recolours and re-dresses it) =====
  const GR = { trees: [], far: [], mush: [], bush: [], mist: [] };
  const meadow = new THREE.Group(); scene.add(meadow);
  const skyM = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), skyMat('#0e1550', '#283a9a', '#6c7fe6', '#ff9ad6')); meadow.add(skyM);
  const st1 = stars(1400, 280, .08, 1.6, '#dfe8ff'); meadow.add(st1);
  let ghMod = null; const gh = (x, z) => ghMod ? ghMod(x, z, gh0(x, z)) : gh0(x, z);
  const gh0 = (x, z) => { const r = Math.hypot(x, z); return sm((r - 7) / 14) * (1.6 * Math.sin(x * .09 + 1) * Math.cos(z * .08) + 1.2) + Math.sin(x * .4) * Math.cos(z * .35) * .08; };
  const gg = new THREE.PlaneGeometry(200, 200, 200, 200); gg.rotateX(-Math.PI / 2); const gp = gg.attributes.position, gcol = []; const cA = new THREE.Color('#3fa860'), cB = new THREE.Color('#2a8a58'), tmp = new THREE.Color();
  for (let i = 0; i < gp.count; i++) { const x = gp.getX(i), z = gp.getZ(i); gp.setY(i, gh(x, z)); tmp.copy(cA).lerp(cB, .5 + .5 * Math.sin(x * .3 + z * .2)); gcol.push(tmp.r, tmp.g, tmp.b); }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(gcol, 3)); gg.computeVertexNormals();
  const ground = new THREE.Mesh(gg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); ground.receiveShadow = true; meadow.add(ground);
  { const n = 3200, im = new THREE.InstancedMesh(new THREE.ConeGeometry(.032, .28, 4, 1).translate(0, .14, 0), new THREE.MeshStandardMaterial({ roughness: .9 }), n), o = new THREE.Object3D(), c = new THREE.Color();
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = 1.2 + Math.pow(rnd(), .8) * 22; o.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); o.position.y = gh(o.position.x, o.position.z) - .02; o.rotation.set((rnd() - .5) * .5, rnd() * 6, (rnd() - .5) * .5); o.scale.setScalar((.6 + rnd() * .9) * (r < 5 ? .55 : 1)); o.updateMatrix(); im.setMatrixAt(i, o.matrix); c.set('#4cc46e').offsetHSL((rnd() - .5) * .06, 0, (rnd() - .5) * .12); im.setColorAt(i, c); }
    im.receiveShadow = true; meadow.add(im); GR.grass = im; }
  { const n = 320, im = new THREE.InstancedMesh(S, new THREE.MeshStandardMaterial({ roughness: .5, emissive: '#ffffff', emissiveIntensity: .12 }), n), o = new THREE.Object3D(), c = new THREE.Color(), pal = ['#ffffff', '#ff9ad6', '#ffe066', '#b9a2ff'];
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = 1.5 + Math.pow(rnd(), .7) * 16; o.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); o.position.y = gh(o.position.x, o.position.z) + .22 + rnd() * .1; o.scale.setScalar(.05 + rnd() * .03); o.updateMatrix(); im.setMatrixAt(i, o.matrix); im.setColorAt(i, c.set(pal[i % 4])); } meadow.add(im); GR.dots = im; }
  const trees = [[-9, -11], [-14, -6], [-10, -17], [12, -12], [16, -5], [7, -17], [-17, 3], [18, 5], [5, -21], [-15, -15]];
  for (const [x, z] of trees) { const tg = new THREE.Group(); tg.position.set(x, gh(x, z), z); const s = .9 + rnd() * .6; tg.scale.setScalar(s); M(new THREE.CylinderGeometry(.22, .32, 2.2, 16), toy('#7a4a2c', { roughness: .8 }), [0, 1.1, 0], 1, null, tg); const leaf = toy(['#2fae62', '#3cc47a', '#27a070'][Math.floor(rnd() * 3)], { roughness: .7, clearcoat: .2 }); M(S, leaf, [0, 2.9, 0], 1.5, null, tg); M(S, leaf, [.9, 2.4, .2], 1.0, null, tg); M(S, leaf, [-.8, 2.5, -.1], 1.05, null, tg); meadow.add(tg); GR.trees.push(tg); }
  for (let i = 0; i < 7; i++) { const a = -1 + i * .55, r = 4.5 + (i % 3); const x = Math.cos(a) * r, z = Math.sin(a) * r * .6 + 2; const mg = new THREE.Group(); mg.position.set(x, gh(x, z), z); mg.scale.setScalar(.6 + (i % 3) * .2); M(new THREE.CylinderGeometry(.07, .09, .3, 12), toy('#fff4e0'), [0, .15, 0], 1, null, mg); M(new THREE.SphereGeometry(.22, 24, 12, 0, 6.283, 0, 1.6), toy('#ff5a5a', { clearcoat: 1 }), [0, .3, 0], 1, null, mg); for (let k = 0; k < 4; k++) M(S, toy('#ffffff'), [Math.cos(k * 1.6) * .12, .44, Math.sin(k * 1.6) * .12], .03, null, mg); meadow.add(mg); GR.mush.push(mg); }
  const skyMoonPos = V(-26, 34, -120), skyMoon = new THREE.Mesh(new THREE.SphereGeometry(8, 64, 32), phaseMat('#fff8e6', { dir: 1, dark: '#1c2559' })); skyMoon.position.copy(skyMoonPos);
  { const v = skyMoonPos.clone().normalize(); skyMoon.material.uniforms.sun.value.copy(v.clone().multiplyScalar(1).add(V(.95, -.1, .25)).normalize()); }
  meadow.add(skyMoon); const mh = sprite('#bcd0ff', 60, .35); mh.position.copy(skyMoonPos); meadow.add(mh);
  const wrap0 = a => Math.atan2(Math.sin(a), Math.cos(a));
  // soft clouds (sky drift + the ones that hide the Moon)
  const cloudMat = new THREE.MeshStandardMaterial({ color: '#d6d0f4', roughness: 1, emissive: '#584a9c', emissiveIntensity: .32 });
  const puff = sc => { const g = new THREE.Group(), n = 7; for (let i = 0; i < n; i++) { const r = .55 + rnd() * .45, x = M(S, cloudMat, [(i / (n - 1) - .5) * 2.6, (rnd() - .2) * .45 * r, (rnd() - .5) * .6], [r * 1.15, r * .78, r * .8]); x.castShadow = x.receiveShadow = false; g.add(x); } g.scale.setScalar(sc); return g; };
  const skyClouds = []; for (let i = 0; i < 14; i++) { const a = -2.6 + i * .37 + rnd() * .2, r = 95 + rnd() * 55, c = puff(5 + rnd() * 5); c.position.set(Math.cos(a) * r, 22 + rnd() * 26, Math.sin(a) * r); c.lookAt(0, c.position.y, 0); c.userData.x0 = c.position.x; meadow.add(c); skyClouds.push(c); }
  const moonClouds = new THREE.Group(); meadow.add(moonClouds); const mcBase = skyMoonPos.clone().multiplyScalar(.8);
  for (const [dx, dy, sc] of [[-5, 1.5, 5.8], [4.5, -1, 6.2], [0, -4, 5.2], [1, 4, 4.8]]) { const c = puff(sc); c.position.set(dx, dy, 0); moonClouds.add(c); }
  moonClouds.position.copy(mcBase); moonClouds.lookAt(0, mcBase.y * .8, 0);
  // far tree ring, bushes, petal flowers, low mist
  for (let i = 0; i < 40; i++) { const a = rnd() * 6.283, r = 27 + rnd() * 18, x = Math.cos(a) * r, z = Math.sin(a) * r; if (Math.abs(wrap0(a - Math.atan2(-120, -26))) < .5) continue; const tg = new THREE.Group(); tg.position.set(x, gh(x, z) - .2, z); tg.scale.setScalar(1.2 + rnd() * 1.2);
    M(new THREE.CylinderGeometry(.22, .3, 2, 10), toy('#5e3b26', { roughness: .9 }), [0, 1, 0], 1, null, tg); const lf = toy(['#1f7a5a', '#25886a', '#2a6f62'][i % 3], { roughness: .8, clearcoat: 0 }); M(S, lf, [0, 2.8, 0], [1.4, 1.7, 1.4], null, tg); M(S, lf, [.6, 2.2, .3], .9, null, tg); meadow.add(tg); GR.far.push(tg); }
  for (let i = 0; i < 16; i++) { const a = rnd() * 6.283, r = 7.5 + rnd() * 7, x = Math.cos(a) * r, z = Math.sin(a) * r; if (z > 4 && Math.abs(x) < 6) continue; const bg = new THREE.Group(); bg.position.set(x, gh(x, z), z); const bm = toy(['#33b06a', '#2c9e64', '#3fbf73'][i % 3], { roughness: .75, clearcoat: .1 });
    for (let k = 0; k < 4; k++) M(S, bm, [(k - 1.5) * .35, .25 + (k % 2) * .12, (rnd() - .5) * .3], .32 + rnd() * .16, null, bg); meadow.add(bg); GR.bush.push(bg); }
  { const n = 70, pet = new THREE.InstancedMesh(S, toy('#ffffff', { roughness: .5, clearcoat: .3 }), n * 5), cen = new THREE.InstancedMesh(S, new THREE.MeshStandardMaterial({ color: '#ffd23f', emissive: '#ffb020', emissiveIntensity: .35 }), n), stem = new THREE.InstancedMesh(new THREE.CylinderGeometry(.012, .016, 1, 6).translate(0, .5, 0), new THREE.MeshStandardMaterial({ color: '#2f9a50' }), n), o = new THREE.Object3D(), c = new THREE.Color(), pal = ['#ff9ad6', '#ffffff', '#b9a2ff', '#ffd1e8', '#9fd8ff'];
    let k = 0; for (let i = 0; i < 400 && k < n; i++) { const a = rnd() * 6.283, r = 4.3 + rnd() * 8, x = Math.cos(a) * r, z = Math.sin(a) * r; if (Math.hypot(x + 1.9, z - .5) < 3.6 || (z > 3 && Math.abs(x) < 3)) continue; const h = .32 + rnd() * .22, y = gh(x, z);
      o.position.set(x, y, z); o.rotation.set(0, 0, 0); o.scale.set(1, h, 1); o.updateMatrix(); stem.setMatrixAt(k, o.matrix);
      o.position.set(x, y + h, z); o.scale.setScalar(.045); o.updateMatrix(); cen.setMatrixAt(k, o.matrix); c.set(pal[k % 5]);
      for (let q = 0; q < 5; q++) { const b = q / 5 * 6.283; o.position.set(x + Math.cos(b) * .065, y + h, z + Math.sin(b) * .065); o.rotation.set(0, -b, .3); o.scale.set(.06, .02, .035); o.updateMatrix(); pet.setMatrixAt(k * 5 + q, o.matrix); pet.setColorAt(k * 5 + q, c); } k++; }
    pet.count = k * 5; cen.count = stem.count = k; meadow.add(pet, cen, stem); GR.petals = [pet, cen, stem]; }
  for (let i = 0; i < 18; i++) { const a = rnd() * 6.283, r = 16 + rnd() * 16, m = sprite('#b8a6ff', 14 + rnd() * 10, .1); m.blending = THREE.NormalBlending; m.position.set(Math.cos(a) * r, gh(Math.cos(a) * r, Math.sin(a) * r) + .8, Math.sin(a) * r); meadow.add(m); GR.mist.push(m); }
  { const pg = new THREE.Group(); meadow.add(pg); GR.patch = pg; const cols = ['#ff9ad6', '#ffd23f', '#b9a2ff', '#ffffff', '#ff8a6a'];
    for (let i = 0; i < 16; i++) { const a = i * 2.4, r = .25 + (i % 4) * .22, x = -3.05 + Math.cos(a) * r, z = -1.55 + Math.sin(a) * r * .8, y = gh(x, z), h = .55 + (i % 3) * .2;
      M(new THREE.CylinderGeometry(.018, .024, h, 6), toy('#2f9a50'), [x, y + h / 2, z], 1, null, pg); M(S, toy(cols[i % 5], { roughness: .5 }), [x, y + h, z], [.17, .07, .17], null, pg); M(S, toy('#ffd23f', { emissive: '#ffb020', emissiveIntensity: .3 }), [x, y + h + .04, z], .055, null, pg);
      M(S, toy('#3fae5e'), [x + .08, y + h * .45, z], [.12, .03, .06], [0, 0, .5], pg); } }
  // the bunny shadow puppet (demo)
  const bunny = new THREE.Group(); meadow.add(bunny); { const bm = new THREE.MeshBasicMaterial({ color: '#070a22', transparent: true, opacity: .7, depthWrite: false, depthTest: false });
    const disc = (x, y, sx, sy, r = 0) => { const d = new THREE.Mesh(new THREE.CircleGeometry(1, 32), bm); d.position.set(x, y, 0); d.scale.set(sx, sy, 1); d.rotation.z = r; bunny.add(d); return d; };
    disc(0, 0, .34, .27); disc(.3, -.08, .1, .08); disc(-.3, -.12, .09, .09); bunny.userData.ears = [disc(-.2, .55, .09, .4, .35), disc(.12, .6, .09, .42, -.2)]; bunny.rotation.x = -Math.PI / 2; }
  const flies = []; for (let i = 0; i < 70; i++) { const s = sprite('#e9ff6a', .25, .9); s.userData = { a: rnd() * 6.28, r: 2 + rnd() * 12, h: .4 + rnd() * 2.2, sp: .2 + rnd() * .4, ph: rnd() * 6 }; meadow.add(s); flies.push(s); }
  const beam = new THREE.Group(); meadow.add(beam); const orb = sprite('#f4ff8a', 1.4, 1); beam.add(orb); const trail = []; for (let i = 0; i < 14; i++) { const s = sprite('#d8ff6a', .9 - i * .05, .6 - i * .04); beam.add(s); trail.push(s); }
  const lamp = lampProp(); lamp.position.set(-9, 0, 0); meadow.add(lamp);
  const ball = new THREE.Mesh(new THREE.SphereGeometry(.45, 64, 32), phaseMat('#fff6dc', { dark: '#2a2c48' })); meadow.add(ball);
  const holo = new THREE.Group(); meadow.add(holo); const holoBall = new THREE.Mesh(new THREE.SphereGeometry(.32, 48, 24), phaseMat('#bff8ff', { dir: 1, dark: '#0f4a6a', transparent: true })); holo.add(holoBall);
  const holoWire = new THREE.Mesh(new THREE.SphereGeometry(.36, 16, 10), new THREE.MeshBasicMaterial({ color: '#7ff6ff', wireframe: true, transparent: true, opacity: .45 })); holo.add(holoWire);
  const holoRing = new THREE.Mesh(new THREE.TorusGeometry(.5, .012, 8, 64), new THREE.MeshBasicMaterial({ color: '#7ff6ff', transparent: true, opacity: .8 })); holoRing.rotation.x = Math.PI / 2; holo.add(holoRing);
  const sparks = []; for (let i = 0; i < 40; i++) { const s = sprite(['#ffd23f', '#7ff6ff', '#ff9ad6', '#ffffff'][i % 4], .3, 1); s.userData = { d: V(rnd() - .5, rnd() * .8 + .2, rnd() - .5).normalize(), sp: 1.5 + rnd() * 2 }; scene.add(s); sparks.push(s); }

  // ===== SPACE (station, flight, fact) =====
  const space = new THREE.Group(); scene.add(space);
  space.add(new THREE.Mesh(new THREE.SphereGeometry(320, 48, 24), skyMat('#0a0f3a', '#141c5a', '#22307a', '#6a4cc8')));
  space.add(stars(2600, 300, -1, 1.8, '#eef3ff'));
  const earth = new THREE.Mesh(new THREE.SphereGeometry(40, 96, 64), earthMat()); space.add(earth);
  const atmo = new THREE.Mesh(new THREE.SphereGeometry(42.5, 64, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: VS, fragmentShader: `varying vec3 vN;varying vec3 vW;void main(){float r=pow(1.-abs(dot(normalize(vN),normalize(cameraPosition-vW))),2.);gl_FragColor=vec4(.35,.65,1.,1.)*r*.9;}` })); space.add(atmo);
  const station = new THREE.Group(); space.add(station);
  M(new THREE.CylinderGeometry(6, 5.6, .5, 96), toy('#eef3fb', { roughness: .35 }), [0, -.25, 0], 1, null, station);
  M(new THREE.TorusGeometry(5.85, .09, 12, 128), glowM('#ff8a2a', 1.6), [0, 0, 0], 1, [Math.PI / 2, 0, 0], station);
  M(new THREE.RingGeometry(2.4, 2.55, 96), glowM('#19c3b4', 1.2), [0, .012, 0], 1, [-Math.PI / 2, 0, 0], station);
  M(new THREE.TorusGeometry(5.7, .05, 8, 128), toy('#cfd8e8', { metalness: .6, roughness: .3 }), [0, 1.0, 0], 1, [Math.PI / 2, 0, 0], station);
  for (let i = 0; i < 28; i++) { const a = i / 28 * 6.283; if (Math.sin(a) < -.6) continue; M(new THREE.CylinderGeometry(.04, .04, 1, 8), toy('#cfd8e8', { metalness: .6, roughness: .3 }), [Math.cos(a) * 5.7, .5, Math.sin(a) * 5.7], 1, null, station); }
  M(new THREE.TorusGeometry(7.5, .35, 24, 160, Math.PI), toy('#f4f8ff', { roughness: .3, clearcoat: 1 }), [0, -.2, -5], 1, null, station);
  for (let i = 0; i <= 12; i++) { const a = i / 12 * Math.PI; M(S, glowM(i % 2 ? '#7ff6ff' : '#ffd23f', 2.2), [Math.cos(a) * 7.5, Math.sin(a) * 7.5 - .2, -4.6], .12, null, station); }
  const sc = document.createElement('canvas'); sc.width = 1024; sc.height = 576; const scx = sc.getContext('2d'); const screenTex = new THREE.CanvasTexture(sc); screenTex.colorSpace = THREE.SRGBColorSpace;
  M(new THREE.BoxGeometry(3.1, 1.85, .2), toy('#2a3350', { roughness: .4 }), [.3, 1.9, -3.7], 1, null, station);
  M(new THREE.PlaneGeometry(2.9, 1.65), new THREE.MeshBasicMaterial({ map: screenTex, toneMapped: false }), [.3, 1.9, -3.59], 1, null, station);
  M(new THREE.CylinderGeometry(.12, .18, 1.0, 16), toy('#2a3350'), [.3, .5, -3.7], 1, null, station);
  const pad = M(new THREE.CylinderGeometry(1.3, 1.4, .2, 48), toy('#ffd23f', { roughness: .4 }), [4.4, .1, -1.4], 1, null, station);
  const rk = rocket(); scene.add(rk);
  // ===== CABIN (inside the Star Hopper) =====
  const cabin = new THREE.Group(); scene.add(cabin);
  M(new THREE.CylinderGeometry(3.4, 3.4, 4.4, 72, 1, true), toy('#c9d2ea', { side: THREE.BackSide, roughness: .6, clearcoat: .1 }), [0, 2.2, 0], 1, null, cabin);
  M(new THREE.CircleGeometry(3.4, 64), toy('#2a3350', { roughness: .6 }), [0, 0, 0], 1, [-Math.PI / 2, 0, 0], cabin);
  M(new THREE.RingGeometry(1.0, 1.08, 64), glowM('#19c3b4', 1.2), [0, .01, .6], 1, [-Math.PI / 2, 0, 0], cabin);
  M(new THREE.SphereGeometry(3.4, 48, 16, 0, 6.283, 0, Math.PI / 2), toy('#bcc6e4', { side: THREE.BackSide, roughness: .6 }), [0, 4.4, 0], 1, null, cabin);
  for (const y of [.9, 3.6]) M(new THREE.TorusGeometry(3.36, .05, 8, 96), glowM(y < 2 ? '#ff8a2a' : '#7ff6ff', 1.4), [0, y, 0], 1, [Math.PI / 2, 0, 0], cabin);
  for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; M(new THREE.BoxGeometry(.12, 4.4, .08), toy('#cfd8e8', { metalness: .5, roughness: .35 }), [Math.sin(a) * 3.33, 2.2, Math.cos(a) * 3.33], 1, [0, a, 0], cabin); }
  const wc = document.createElement('canvas'); wc.width = wc.height = 512; const wcx = wc.getContext('2d'), winTex = new THREE.CanvasTexture(wc); winTex.colorSpace = THREE.SRGBColorSpace;
  const winPts = Array.from({ length: 90 }, () => [rnd() * 2 - 1, rnd() * 2 - 1, rnd()]);
  for (const [x, y, r, big] of [[0, 2.45, .95, 1], [-2.45, 2.35, .55, 0], [2.45, 2.35, .55, 0]]) { const g = new THREE.Group(); g.position.set(x, y, -Math.sqrt(3.3 * 3.3 - x * x)); g.lookAt(0, y, 0); cabin.add(g);
    M(new THREE.TorusGeometry(r, .1, 16, 64), toy('#cfd8e8', { metalness: .7, roughness: .25 }), [0, 0, .02], 1, null, g); M(new THREE.CircleGeometry(r, 48), new THREE.MeshBasicMaterial({ map: winTex, toneMapped: false }), [0, 0, 0], 1, null, g);
    for (let k = 0; k < 8; k++) M(S, toy('#cfd8e8', { metalness: .7 }), [Math.cos(k * .785) * (r + .13), Math.sin(k * .785) * (r + .13), .05], .035, null, g); }
  const seatX = [-2.35, -1.2, 0, 1.25, 2.4], seatOf = ['zoomi', 'kiko', 'tumble', 'pip', 'bolt'];
  seatX.forEach((x, i) => { const w = i === 2 ? 1.25 : .9, col = COLORS[seatOf[i]], g = new THREE.Group(); g.position.set(x, 0, -1.45 + Math.abs(x) * .12); g.rotation.y = -x * .12; cabin.add(g);
    M(new THREE.CapsuleGeometry(.12, w - .24, 6, 16), toy(col, { roughness: .5 }), [0, .42, .1], [1, 1, 3], [0, 0, Math.PI / 2], g); M(new THREE.CapsuleGeometry(.1, w - .2, 6, 16), toy(col, { roughness: .5 }), [0, 1.0, -.3], [5.2, 1, 1.4], [0, 0, Math.PI / 2], g);
    M(new THREE.CylinderGeometry(.08, .1, .36, 12), toy('#cfd8e8', { metalness: .6 }), [0, .18, 0], 1, null, g); });
  const dash = new THREE.Group(); dash.position.set(0, 0, 1.75); cabin.add(dash); M(new THREE.BoxGeometry(4.6, .9, .7), toy('#2a3350', { roughness: .4 }), [0, .45, 0], 1, null, dash); M(new THREE.BoxGeometry(4.6, .1, .9), toy('#3a4670', { roughness: .4 }), [0, .93, -.05], 1, [-.25, 0, 0], dash);
  const buttons = []; for (let i = 0; i < 14; i++) { const b = M(S, glowM(['#ff6b5a', '#ffd23f', '#4cd964', '#7ff6ff'][i % 4], 2), [-1.9 + i * .29, .98, -.2 + (i % 2) * .16], .05, null, dash); b.castShadow = false; buttons.push(b); }
  const cabLight = new THREE.PointLight('#ffe9c8', 0, 0, 1.3); cabLight.position.set(0, 3.8, .8); scene.add(cabLight); const alarm = new THREE.PointLight('#ff5a5a', 0, 0, 2); alarm.position.set(0, 3.2, -2.5); scene.add(alarm);
  const bigMoon = new THREE.Mesh(new THREE.SphereGeometry(9, 96, 48), phaseMat('#fbf6e6', { dir: 1, dark: '#232a55' })); bigMoon.position.set(0, 0, -24); bigMoon.material.uniforms.sun.value.set(1, .1, .15).normalize(); space.add(bigMoon); bigMoon.visible = false;
  const fact = new THREE.Group(); space.add(fact);
  const sun = M(S, glowM('#ffd860', 3.0), [-7, 4, -8], 1.7, null, fact); sun.castShadow = false; const sunH = sprite('#ffb347', 9, .8); sunH.position.copy(sun.position); fact.add(sunH);
  const mini = new THREE.Mesh(new THREE.SphereGeometry(.85, 64, 32), earthMat()); mini.position.set(3.2, 1.2, -4); fact.add(mini);
  const fmoon = new THREE.Mesh(new THREE.SphereGeometry(.3, 48, 24), phaseMat('#fff6dc', { dark: '#2a2c48' })); fact.add(fmoon);
  const orbitLine = new THREE.Mesh(new THREE.TorusGeometry(1.9, .008, 6, 128), new THREE.MeshBasicMaterial({ color: '#9fd8ff', transparent: true, opacity: .4 })); orbitLine.rotation.x = Math.PI / 2 - .25; orbitLine.position.copy(mini.position); fact.add(orbitLine);
  const rays = []; for (let i = 0; i < 26; i++) { const s = sprite('#ffe27a', .22, 1); fact.add(s); rays.push(s); }

  // ===== crew =====
  addGuests(TIMING.guests); const crew = makeCrew(TIMING.cast); for (const c of Object.values(crew)) scene.add(c.root);
  const blobTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), q = g.createRadialGradient(64, 64, 0, 64, 64, 64); q.addColorStop(0, 'rgba(0,0,0,.55)'); q.addColorStop(.6, 'rgba(0,0,0,.25)'); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const blobs = Object.fromEntries(Object.entries(crew).map(([n, c]) => { const b = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); b.rotation.x = -Math.PI / 2; b.renderOrder = 2; scene.add(b); return [n, b]; }));
  const BW = Object.fromEntries(Object.entries(crew).map(([n, c]) => [n, ({ bear: 1.25, bug: .35, owl: .8, robot: .7, alien: .6 }[c.kind] || .75) * c.root.scale.x]));
  const composer = new EffectComposer(renderer); composer.addPass(new RenderPass(scene, camera)); const bokeh = new BokehPass(scene, camera, { focus: 3, aperture: .002, maxblur: .006 }); composer.addPass(bokeh); const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), .42, .5, .82); composer.addPass(bloom); composer.addPass(new OutputPass());

  // ===== SET DRESSING: every outdoor set re-colours the terrain and swaps its props =====
  const SETS = {
    meadow: { night: 1, sky: ['#0e1550', '#283a9a', '#6c7fe6', '#ff9ad6'], g: ['#3fa860', '#2a8a58'], grass: '#4cc46e', trees: 'round', flowers: 1, moon: 1, parts: '#e9ff6a', light: 'night' },
    garden: { sky: ['#3d8fe8', '#7cc4ff', '#d4efff', '#fff1c0'], g: ['#5cc46a', '#3fa860'], grass: '#74d884', trees: 'round', flowers: 1, sun: 1, parts: '#ffffff', light: 'day' },
    beach: { shape: (x, z, h) => h * .12 - sm((-z - 7) / 9) * 1.6, keep: (x, z) => z > -6, sky: ['#2f86e8', '#7cc4ff', '#e4f6ff', '#fff0c8'], g: ['#f3d99b', '#e6c47a'], trees: 'palm', sea: 1, sun: 1, parts: '#ffffff', light: 'day' },
    snow: { sky: ['#6fa2f0', '#acd0ff', '#eef6ff', '#ffffff'], g: ['#f6f9ff', '#dde8f6'], trees: 'pine', snowy: 1, parts: 'snow', light: 'day' },
    desert: { sky: ['#e8743c', '#ffb070', '#ffe0b0', '#ff7a7a'], g: ['#e9a55c', '#d48a45'], trees: 'cactus', rocks: 1, sun: 1, parts: '#ffd7a0', light: 'sunset' },
    forest: { sky: ['#1b2f5a', '#3a5a8a', '#8fb0d8', '#ffb38a'], g: ['#2f8a50', '#22703f'], grass: '#3aa860', trees: 'pine', parts: '#e9ff6a', light: 'dusk' },
    moon: { night: 1, sky: ['#02030c', '#060920', '#0b0f2e', '#26265a'], g: ['#b9bdc9', '#8d92a2'], rocks: 1, craters: 1, earth: 1, light: 'moon' },
    candy: { sky: ['#6a3cc8', '#c070e8', '#ffc0f0', '#fff0a0'], g: ['#ff9ad6', '#ef78bf'], grass: '#ffb8e6', trees: 'crystal', flowers: 1, sun: 1, parts: '#ffffff', light: 'day' },
    ocean: { sky: ['#06325a', '#0b5a8a', '#1a8ab8', '#5fd0e0'], g: ['#e9d29a', '#cdb57c'], trees: 'coral', rocks: 1, parts: 'bubble', light: 'water' },
  };
  const OUT = Object.keys(SETS);
  const used = new Set(TIMING.shots.map(s => s.set));
  const propSets = {}; const lay = (n, r0, r1, k = 1) => Array.from({ length: n }, (_, i) => { const a = i * 2.39996 + k, r = r0 + ((i * .618) % 1) * (r1 - r0); return [Math.cos(a) * r, Math.sin(a) * r]; }).filter(([x, z]) => !(z > 2 && Math.abs(x) < 7));
  const plant = (g, x, z, s = 1) => { g.position.set(x, gh(x, z), z); g.scale.setScalar(s); return g; };
  function palm() { const g = new THREE.Group(), bark = toy('#a0703c', { roughness: .8 }), lf = toy('#3cbf6a', { roughness: .6 }); for (let i = 0; i < 6; i++) M(new THREE.CylinderGeometry(.16 - i * .012, .19 - i * .012, .7, 12), bark, [i * i * .02, .35 + i * .62, 0], 1, [0, 0, -i * .05], g);
    for (let i = 0; i < 7; i++) { const h = new THREE.Group(); h.position.set(.55, 3.9, 0); h.rotation.set(0, i * .9, 0); g.add(h); M(S, lf, [.9, -.25, 0], [1.1, .08, .3], [0, 0, -.35], h); } M(S, toy('#6b4a2a'), [.5, 3.7, .15], .14, null, g); M(S, toy('#6b4a2a'), [.62, 3.7, -.12], .13, null, g); return g; }
  function pine(snowy) { const g = new THREE.Group(), lf = toy(snowy ? '#2f7a5a' : '#226a48', { roughness: .7 }), sn = toy('#ffffff', { roughness: .6 }); M(new THREE.CylinderGeometry(.14, .2, 1, 10), toy('#5e3b26'), [0, .5, 0], 1, null, g);
    for (let i = 0; i < 3; i++) { M(new THREE.ConeGeometry(1.15 - i * .3, 1.4, 14), lf, [0, 1.3 + i * .85, 0], 1, null, g); if (snowy) M(new THREE.ConeGeometry(.6 - i * .15, .5, 14), sn, [0, 1.75 + i * .85, 0], 1, null, g); } return g; }
  function cactus() { const g = new THREE.Group(), c = toy('#3fae5e', { roughness: .6 }); M(new THREE.CapsuleGeometry(.28, 1.6, 8, 16), c, [0, 1.1, 0], 1, null, g); M(new THREE.CapsuleGeometry(.16, .6, 8, 12), c, [.42, 1.2, 0], 1, [0, 0, -.2], g); M(new THREE.CapsuleGeometry(.15, .5, 8, 12), c, [-.4, 1.5, 0], 1, [0, 0, .2], g); M(S, toy('#ff6fa8'), [0, 2.05, 0], .12, null, g); return g; }
  function crystal(i) { const g = new THREE.Group(), col = ['#7ff6ff', '#ff9ad6', '#ffd23f', '#b9a2ff'][i % 4]; for (let k = 0; k < 3; k++) M(new THREE.OctahedronGeometry(.45 + k * .1, 0), toy(col, { emissive: col, emissiveIntensity: .35, roughness: .15, clearcoat: 1 }), [(k - 1) * .45, .5 + k * .3, (k % 2) * .2], [1, 2.2, 1], [0, k, (k - 1) * .25], g); return g; }
  function coral(i) { const g = new THREE.Group(), col = ['#ff6f91', '#ffb36b', '#c08bff', '#5fe0c8'][i % 4], m = toy(col, { roughness: .55 }); for (let k = 0; k < 5; k++) M(new THREE.CapsuleGeometry(.09, .7 + (k % 3) * .3, 6, 10), m, [Math.cos(k * 1.3) * .25, .5, Math.sin(k * 1.3) * .25], 1, [Math.cos(k * 1.3) * .45, 0, Math.sin(k * 1.3) * .45], g); return g; }
  function rock(i) { const g = new THREE.Group(); M(new THREE.DodecahedronGeometry(.6, 0), toy(i % 2 ? '#9a8f86' : '#b3a79c', { roughness: .95, clearcoat: 0 }), [0, .3, 0], [1, .65, .85], [0, i, 0], g); return g; }
  for (const name of OUT) if (used.has(name)) { const d = SETS[name], g = new THREE.Group(); g.visible = false; meadow.add(g); propSets[name] = g; ghMod = d.shape || null; const layK = (...a) => lay(...a).filter(([x, z]) => !d.keep || d.keep(x, z));
    if (d.trees && d.trees !== 'round') layK(name === 'forest' ? 34 : 18, 7, 24, name.length).forEach(([x, z], i) => g.add(plant(d.trees === 'palm' ? palm() : d.trees === 'pine' ? pine(d.snowy) : d.trees === 'cactus' ? cactus() : d.trees === 'crystal' ? crystal(i) : coral(i), x, z, .9 + (i % 4) * .18)));
    if (d.rocks) layK(16, 5, 18, 2.1).forEach(([x, z], i) => g.add(plant(rock(i), x, z, .6 + (i % 3) * .35)));
    if (d.craters) layK(10, 4, 16, 3.3).forEach(([x, z], i) => { const c = M(new THREE.TorusGeometry(.9 + (i % 3) * .4, .14, 8, 32), toy('#7d8293', { roughness: 1 }), [x, gh(x, z) + .03, z], [1, 1, .35], [Math.PI / 2, 0, 0], g); });
    if (d.sea) { const sea = M(new THREE.PlaneGeometry(500, 300), new THREE.MeshStandardMaterial({ color: '#2e9be0', emissive: '#1b6fb0', emissiveIntensity: .3, roughness: .15, metalness: .1 }), [0, -.45, -158], 1, [-Math.PI / 2, 0, 0], g); sea.receiveShadow = false; g.userData.sea = sea; }
    if (d.earth) { const e = new THREE.Mesh(new THREE.SphereGeometry(9, 64, 32), earthMat()); e.position.set(30, 40, -110); g.add(e); }
    if (d.sun) { const s = M(S, glowM('#fff2b0', 3), [-40, 55, -120], 7, null, g); s.castShadow = false; const h = sprite('#ffe08a', 70, .55); h.position.copy(s.position); g.add(h); } ghMod = null; }
  const tmpC = new THREE.Color(), cA2 = new THREE.Color(), cB2 = new THREE.Color(); let dressed = '';
  function dress(name) {
    if (dressed === name) return; dressed = name; const d = SETS[name];
    const u = skyM.material.uniforms; u.a.value.set(d.sky[0]); u.b.value.set(d.sky[1]); u.c.value.set(d.sky[2]); u.g.value.set(d.sky[3]);
    ghMod = d.shape || null; cA2.set(d.g[0]); cB2.set(d.g[1]); const col = ground.geometry.attributes.color;
    for (let i = 0; i < gp.count; i++) { const x = gp.getX(i), z = gp.getZ(i); gp.setY(i, gh(x, z)); tmpC.copy(cA2).lerp(cB2, .5 + .5 * Math.sin(x * .3 + z * .2)); col.setXYZ(i, tmpC.r, tmpC.g, tmpC.b); } col.needsUpdate = true; gp.needsUpdate = true; ground.geometry.computeVertexNormals();
    GR.grass.visible = !!d.grass; if (d.grass) GR.grass.material.color.set(d.grass).multiplyScalar(1 / 1.15);
    GR.dots.visible = GR.patch.visible = !!d.flowers; for (const p of GR.petals) p.visible = !!d.flowers;
    for (const t of [...GR.trees, ...GR.far]) t.visible = d.trees === 'round'; for (const b of GR.bush) b.visible = !!d.grass; for (const m of GR.mush) m.visible = name === 'meadow' || name === 'forest';
    for (const m of GR.mist) m.visible = !d.sun && name !== 'moon';
    st1.visible = !!d.night || name === 'forest'; skyMoon.visible = mh.visible = !!d.moon; for (const c of skyClouds) c.visible = !d.night && name !== 'ocean';
    for (const [n, g] of Object.entries(propSets)) g.visible = n === name;
  }

  // ---------- timing ----------
  const SH = TIMING.shots, LN = TIMING.lines;
  const shotAt = t => SH.find(s => t >= s.start && t < s.end) || SH[SH.length - 1];
  const talk = (name, t) => { for (const l of LN) if (l.who.includes(name) && t >= l.start && t < l.start + l.dur) return l.env[Math.min(l.env.length - 1, Math.floor((t - l.start) * 30))] || 0; return 0; };
  const lineOf = (name, t) => { for (const l of LN) if (l.who.includes(name) && t >= l.start - .05 && t < l.start + l.dur + .05) return l; return null; };
  const shapeAt = (cues, x) => { let k = -1; for (let i = 0; i < cues.length; i++) if (cues[i][0] <= x) k = i; return k; };
  function mouthOf(name, t) { const l = lineOf(name, t); if (!l || !l.cues[name]) return null; const c = l.cues[name], x = t - l.start, k = shapeAt(c, x); if (k < 0) return null;
    const cur = VIS[c[k][1]] || [1, .1], prev = k > 0 ? (VIS[c[k - 1][1]] || [1, .1]) : [1, .1], a = Math.min(1, (x - c[k][0]) / .06); return [prev[0] + (cur[0] - prev[0]) * a, prev[1] + (cur[1] - prev[1]) * a]; }
  const BROWS = { worry: { worry: 1, up: .25 }, up: { up: 1 }, curious: { up: .45, asym: .7 }, think: { worry: .35, asym: .6 }, happy: { up: .3 }, sad: { worry: .8 }, surprised: { up: 1 } };
  const headOf = c => V(c.root.position.x, c.root.position.y + c.height * (c.kind === 'bug' ? .55 : .74) * c.root.scale.x, c.root.position.z);
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const lookAt = (c, p) => cl(wrap(Math.atan2(p.x - c.root.position.x, p.z - c.root.position.z) - c.root.rotation.y), -1.1, 1.1);
  let focusD = 3, closeUp = false; const TALL = H > W; const setCam = (p, l, fov = 38) => { if (TALL) { fov = Math.min(78, fov * 1.75); p = l.clone().add(p.clone().sub(l).multiplyScalar(1.12)); } camera.position.copy(p); camera.lookAt(l); focusD = p.distanceTo(l); closeUp = focusD < 4.2; if (camera.fov !== fov) { camera.fov = fov; camera.updateProjectionMatrix(); } };
  function med(c, side = .45, k = 1.0, u = 0, up = .12) { const h = headOf(c), f = c.root.rotation.y + side, d = Math.max(1.05, c.height * c.root.scale.x * 1.55) * k * (1 - .06 * u); return [V(h.x + Math.sin(f) * d, h.y + up * d, h.z + Math.cos(f) * d), V(h.x, h.y - c.height * c.root.scale.x * .12, h.z)]; }
  const show = names => { for (const [n, c] of Object.entries(crew)) c.root.visible = names.includes(n); };
  const lerpV = (a, b, k) => a.clone().lerp(b, k);
  const hsh = x => { const v = Math.sin(x * 127.1 + 3.7) * 43758.5453; return v - Math.floor(v); };
  const CORE = ['zoomi', 'kiko', 'tumble', 'pip', 'bolt'];
  let P = {};

  function light(kind, dim = 1) {
    const L3 = { night: ['#a9c0ff', '#2e5a46', 1.5, '#dfe8ff', 2.5, '#ffe2c8', 1.1, 1.14], day: ['#dff0ff', '#6a8a5a', 1.6, '#fff4dc', 3.0, '#ffffff', 1.0, 1.0], sunset: ['#ffd0b0', '#7a4a3a', 1.4, '#ffc890', 2.8, '#ffb0c0', 1.0, 1.02],
      dusk: ['#9fb4e8', '#2e4a3a', 1.35, '#ffd8b8', 2.2, '#c8d8ff', .9, 1.08], moon: ['#c8d0ff', '#40405a', 1.2, '#ffffff', 2.8, '#9fb8ff', .7, 1.0], water: ['#8fe8ff', '#1a5a6a', 1.5, '#d8fbff', 2.2, '#7fd8ff', 1.0, 1.05],
      cabin: ['#fff0e0', '#4a4a7a', .75, '#fff4e6', 1.5, '#9fd8ff', .45, .92], space: ['#ffffff', '#5a5a8a', 1.2, '#fff1dc', 2.6, '#9fd8ff', .8, 1.05] }[kind];
    hemi.color.set(L3[0]); hemi.groundColor.set(L3[1]); hemi.intensity = L3[2] * dim; key.color.set(L3[3]); key.intensity = L3[4] * dim; fill.color.set(L3[5]); fill.intensity = L3[6] * dim; renderer.toneMappingExposure = L3[7]; const BL = { day: [.18, .95], sunset: [.24, .93], water: [.22, .93], moon: [.35, .85], dusk: [.32, .88] }[kind] || [.42, .82]; bloom.strength = BL[0]; bloom.threshold = BL[1];
    key.position.set(kind === 'cabin' ? 2 : -6, kind === 'cabin' ? 9 : 12, kind === 'cabin' ? 7 : 6); key.target.position.set(0, 0, 0); fill.position.copy(camera.position).add(V(0, 2, 0)); fill.target.position.set(0, 1, 0);
  }
  function drawScreen(t, line1, line2) {
    scx.fillStyle = '#0b1440'; scx.fillRect(0, 0, 1024, 576); scx.strokeStyle = '#7ff6ff'; scx.lineWidth = 10; scx.strokeRect(14, 14, 996, 548);
    const bl = .6 + .4 * Math.sin(t * 6); scx.fillStyle = `rgba(255,107,90,${bl})`; scx.beginPath(); scx.arc(120, 100, 26, 0, 7); scx.fill();
    scx.fillStyle = '#ffffff'; scx.font = 'bold 64px Orbit, sans-serif'; scx.fillText(line1 || 'MISSION ALERT', 170, 122);
    scx.fillStyle = '#7ff6ff'; scx.font = 'bold 50px Orbit, sans-serif'; scx.textAlign = 'center'; scx.fillText(line2 || '', 512, 360); scx.textAlign = 'left'; screenTex.needsUpdate = true;
  }
  // the quiz picture on Bolt's screen: shapes, counting, colours, letters, numbers, Moon phases
  const qc = document.createElement('canvas'); qc.width = qc.height = 512; const qx = qc.getContext('2d'), quizTex = new THREE.CanvasTexture(qc); quizTex.colorSpace = THREE.SRGBColorSpace;
  const quizCard = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1.6), new THREE.MeshBasicMaterial({ map: quizTex, transparent: true, toneMapped: false })); scene.add(quizCard);
  const COLS = { red: '#ff4d4d', blue: '#3d8bff', yellow: '#ffd23f', green: '#3fcf6a', orange: '#ff8a2a', purple: '#9b5cff', pink: '#ff8fd0', white: '#ffffff', black: '#1b1b1f', brown: '#8b5a2b', gray: '#9aa3ad' };      // dark colours keep the white outline, so they show on the blue screen
  let quizDrawn = '';
  function drawQuiz(pic) {
    if (quizDrawn === pic) return; quizDrawn = pic; const [kind, val] = String(pic || 'shape:star').split(':'); const g = qx;
    g.clearRect(0, 0, 512, 512); g.fillStyle = 'rgba(10,30,80,.85)'; g.beginPath(); g.roundRect(16, 16, 480, 480, 60); g.fill(); g.lineWidth = 12; g.strokeStyle = '#7ff6ff'; g.stroke();
    g.fillStyle = '#ffd23f'; g.strokeStyle = '#ffffff'; g.lineWidth = 10; const C = 256;
    const star = (x, y, r) => { g.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * .45 : r; g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } g.closePath(); };
    if (kind === 'shape') { g.beginPath();
      if (val === 'circle') g.arc(C, C, 150, 0, 7); else if (val === 'square') g.rect(C - 140, C - 140, 280, 280); else if (val === 'triangle') { g.moveTo(C, C - 160); g.lineTo(C + 165, C + 125); g.lineTo(C - 165, C + 125); g.closePath(); }
      else if (val === 'heart') { g.moveTo(C, C + 140); g.bezierCurveTo(C - 230, C - 20, C - 90, C - 190, C, C - 80); g.bezierCurveTo(C + 90, C - 190, C + 230, C - 20, C, C + 140); }
      else if (val === 'rectangle') g.rect(C - 180, C - 100, 360, 200); else if (val === 'diamond') { g.moveTo(C, C - 170); g.lineTo(C + 130, C); g.lineTo(C, C + 170); g.lineTo(C - 130, C); g.closePath(); }
      else if (val === 'oval') g.ellipse(C, C, 180, 115, 0, 0, 7); else star(C, C, 170);
      g.fill(); g.stroke(); }
    else if (kind === 'count') { const n = Math.max(1, Math.min(10, +val || 3)), cols = Math.min(n, n > 4 ? Math.ceil(n / 2) : n), rows = Math.ceil(n / cols); for (let i = 0; i < n; i++) { const r = Math.floor(i / cols), q = i % cols; star(C + (q - (cols - 1) / 2) * 92, C + (r - (rows - 1) / 2) * 110, 42); g.fill(); } }
    else if (kind === 'color') { g.fillStyle = COLS[val] || val; g.beginPath(); g.arc(C, C, 150, 0, 7); g.fill(); g.stroke(); }
    else if (kind === 'moon') { g.fillStyle = '#2a3266'; g.beginPath(); g.arc(C, C, 150, 0, 7); g.fill(); g.fillStyle = '#fff3c4'; g.beginPath(); if (val === 'full') g.arc(C, C, 150, 0, 7); else { g.arc(C, C, 150, -Math.PI / 2, Math.PI / 2); if (val === 'crescent') g.ellipse(C, C, 85, 150, 0, Math.PI / 2, -Math.PI / 2, false); } g.fill(); }
    else { g.font = 'bold 300px Orbit, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineWidth = 16; g.strokeText(String(val).slice(0, 2), C, C + 20); g.fillText(String(val).slice(0, 2), C, C + 20); }
    quizTex.needsUpdate = true;
  }

  // ---------- one frame ----------
  function renderAt(t) {
    P = {};
    const sh = shotAt(t), id = sh.id, kind = sh.kind, lt = t - sh.start, T = sh.end - sh.start, ls = LN.filter(l => l.shot === id);
    const L = i => ls[i] ? ls[i].start - sh.start : T, E = i => ls[i] ? ls[i].start + ls[i].dur - sh.start : T, D = i => ls[i] ? ls[i].dur : 1;
    let sp = null; for (const l of ls) if (t >= l.start - .25) sp = l; const li = sp ? sp.i : -1, xin = i => cl((lt - L(i)) / D(i)), during = i => ls[i] && lt >= L(i) && lt < E(i);
    const outdoor = OUT.includes(sh.set), inCab = sh.set === 'cabin' || kind === 'launch' || kind === 'home';
    meadow.visible = outdoor; cabin.visible = false; space.visible = !outdoor; station.visible = sh.set === 'station' || kind === 'theme' || kind === 'finale'; bigMoon.visible = false; fact.visible = kind === 'fact'; earth.visible = atmo.visible = kind !== 'fact';
    beam.visible = lamp.visible = ball.visible = holo.visible = bunny.visible = false; quizCard.visible = false; lampLight.intensity = cabLight.intensity = alarm.intensity = 0; for (const s of sparks) s.visible = false;
    if (outdoor) dress(sh.set);
    earth.material.uniforms.t.value = t; earth.rotation.y = t * .01; earth.position.set(-70, -62, -150); atmo.position.copy(earth.position);
    const sd = SETS[sh.set] || {};
    for (const [i, s] of flies.entries()) { const u = s.userData; s.visible = outdoor && !!sd.parts;
      if (sd.parts === 'snow') { s.material.color.set('#ffffff'); s.position.set(Math.cos(u.a) * u.r, 4 - ((t * .35 * u.sp + u.ph) % 4.5), Math.sin(u.a) * u.r); s.material.opacity = .85; }
      else if (sd.parts === 'bubble') { s.material.color.set('#cff8ff'); s.position.set(Math.cos(u.a) * u.r, ((t * .4 * u.sp + u.ph) % 5), Math.sin(u.a) * u.r); s.material.opacity = .55; }
      else if (sd.parts) { s.material.color.set(sd.parts); s.position.set(Math.cos(u.a + t * u.sp * .3) * u.r, u.h + Math.sin(t * u.sp + u.ph) * .3, Math.sin(u.a + t * u.sp * .3) * u.r); s.material.opacity = (sd.night || sh.set === 'forest' ? .45 : .25) + .4 * Math.sin(t * 2.5 + u.ph); } }
    for (const c of skyClouds) c.position.x = c.userData.x0 + Math.sin(t * .05 + c.userData.x0) * 3;
    if (propSets.ocean) propSets.ocean.children.forEach((g, i) => { g.rotation.z = Math.sin(t * .8 + i) * .06; });
    const spk = sp ? crew[sp.who[0]] : null;
    const st = {}; const base = n => (st[n] = st[n] || {});
    const gy = (x, z) => outdoor ? gh(x, z) : 0;
    const place = (n, x, z, face, y = 0) => { const s = base(n), c = crew[n]; if (!c) return; Object.assign(s, { x, z, face, y: gy(x, z) + y }); c.root.position.set(x, s.y + (c.hover || 0), z); c.root.rotation.y = face; };
    const listen = (n, def) => { const c = crew[n]; if (!c) return; const s = base(n), tgt = spk === c ? null : spk ? headOf(spk) : def; if (tgt) s.look = lookAt(c, tgt); };
    const laugh = names => { for (const n of names) { const s = base(n); s.brow = { up: .4 }; s.cheer = Math.max(s.cheer || 0, .35); } };
    rk.visible = false; let shake = 0;
    const cast = (sh.cast || []).filter(n => crew[n]);
    const lift = n => ({ bug: .7, owl: .45 }[crew[n].kind] || 0);
    // a line's own acting: what the speaker does while they speak
    const act = (l, x) => { const n = l.who[0], s = base(n), c = crew[n]; if (!c) return; const a = l.act || '';
      if (a === 'jump' || a === 'cheer') s.cheer = 1; else if (a === 'wave') s.wave = 1; else if (a === 'point') s.point = cl((x - .3) / .15);
      else if (a === 'fall') s.fall = cl(sm((x - .55) / .2)) * (1 - sm((x - .95) / .05)); else if (a === 'plop') s.plop = cl(sm((x - .5) / .2));
      else if (a === 'wobble') s.wob = x > .2 && x < .8 ? 1 : 0; else if (a === 'spin') s.face += sm(cl((x - .2) / .6)) * Math.PI * 2;
      else if (a === 'hug' || a === 'think' || a === 'shrug' || a === 'present') s.gest = { name: a, w: cl(x / .15) * cl((1 - x) / .15) }; else if (a === 'sit') s.sit = c.legs.length ? 1 : 0;
      else if (a === 'laugh') laugh(cast.filter(m => m !== n)); else if (a === 'sneak') { s.walk = 1; s.x += (x - .5) * 1.4; }
    };

    if (kind === 'theme') {
      const row = ['hoot', 'kiko', 'zoomi', 'dot', 'pip', 'tumble', 'bolt'].filter(n => crew[n]); show(row); light('space'); rk.visible = true; rk.position.set(4.6, .2, -2.2); rk.rotation.set(0, -.4, 0); rk.userData.flame.visible = false;
      row.forEach((n, i) => { const x = -3.3 + i * 1.1; place(n, x, .9 - Math.abs(x) * .18, -x * .08, n === 'dot' ? .7 : n === 'hoot' ? .45 : 0); base(n).look = 0; });
      const sh0 = L(0), k = sm(lt / (sh0 + .2)); setCam(lerpV(V(9, 7.5, 15), V(0, 1.45, 5.9), k), lerpV(V(0, -1, -6), V(0, 1.05, .6), k), 40);
      if (lt > sh0 - .15) { const u = (lt - sh0) / (T - sh0); setCam(V(Math.sin(u * .5 - .25) * 5.3, 1.35 + u * .3, .6 + Math.cos(u * .5 - .25) * 5.3), V(0, 1.15, .6), 48); for (const n of row) if (n !== 'hoot') base(n).cheer = 1; if (crew.hoot) base('hoot').brow = { up: 1 }; }
      drawScreen(t, 'LITTLE ORBIT', ''); P.themeK = cl((lt - sh0 + .35) / .4); P.titleK = cl((lt - E(0) - .1) / .4);
    }
    else if (kind === 'launch' || kind === 'home' || sh.set === 'cabin') {
      const seats = CORE.filter(n => cast.includes(n)), ign = E(0) - .25, ext = kind === 'launch' && lt > ign && lt < L(1) - .15, extHome = kind === 'home' && (lt < L(0) - .2 || (ls.length > 2 && lt >= L(1) - .3 && lt < L(2) - .25));
      if (ext) { show([]); light('space'); station.visible = true; rk.visible = true; const rise = Math.pow(Math.max(0, lt - ign), 2.1) * 2.2;
        rk.position.set(4.4, .2 + rise, -1.4); rk.rotation.set(0, -.4 + rise * .02, 0); rk.userData.flame.visible = true; rk.userData.flame.scale.set(1 + .1 * Math.sin(t * 40), 1.25 * (1 + .15 * Math.sin(t * 33)), 1 + .1 * Math.sin(t * 37));
        setCam(V(.9, .9, 4.6).add(V(Math.sin(t * 43) * .03, Math.sin(t * 37) * .03, 0)), V(4.4, 2.3 + rise * .9, -1.4), 42);
        for (const [i, s] of sparks.entries()) { const k = ((lt - ign) * .8 + i * .025) % 1; s.visible = true; s.material.color.set(i % 2 ? '#ffffff' : '#ffd7a0'); s.material.opacity = (1 - k) * .55; s.scale.setScalar(.6 + k * 2.4); const a = i * 2.4; s.position.set(4.4 + Math.cos(a) * k * 3, .3 + k * .4, -1.4 + Math.sin(a) * k * 3); } }
      else if (extHome) { show([]); light('space'); station.visible = fact.visible = false; bigMoon.visible = true; earth.visible = atmo.visible = false; rk.visible = true; rk.userData.flame.visible = true; rk.userData.flame.scale.set(1, 1.2 + .2 * Math.sin(t * 30), 1);
        const u = lt < L(0) ? lt / Math.max(.1, L(0)) : (lt - L(1) + .3) / Math.max(.1, L(2) - L(1)); rk.position.set(-7 + u * 14, 1.5 - u * .5, -6); rk.rotation.set(0, 0, -Math.PI / 2 - .1);
        if (lt < L(0)) setCam(V(-3 + u * 2, 2.2, 9), V(0, .5, -22), 40); else setCam(V(4 - u * 3, 1.2, 5), V(-1 + u * 2, 0, -22), 34); }
      else { show(seats); meadow.visible = space.visible = station.visible = false; cabin.visible = true; light('cabin'); cabLight.intensity = 9;
        shake = kind === 'launch' ? (lt < L(1) ? .12 + .2 * xin(0) : 1 - .7 * cl((lt - L(1)) / Math.max(1, T - L(1)))) : .22;
        if (kind === 'launch') alarm.intensity = lt < L(1) ? 6 * (.5 + .5 * Math.sin(t * 9)) : 0;
        seats.forEach(n => { const i = seatOf.indexOf(n), c = crew[n], z = -1.45 + Math.abs(seatX[i]) * .12 + .05; place(n, seatX[i], z, -seatX[i] * .12, n === 'pip' ? .42 : n === 'bolt' ? .33 : n === 'tumble' ? .14 : .2); const s = base(n); s.sit = c.legs.length ? 1 : 0; s.kick = kind === 'launch' ? 1 : .5;
          s.y += Math.abs(Math.sin(t * 10.5 + c.seed * 3)) * .07 * shake; s.lean = Math.sin(t * 7 + c.seed) * .05 * shake; c.root.position.y = s.y + (c.hover || 0); listen(n, V(0, 1.3, 2.4)); });
        if (kind === 'launch' && lt > L(1) && lt < L(1) + 1.6) for (const n of seats) { base(n).gest = { name: 'cheer', w: cl((lt - L(1)) / .3) * cl((L(1) + 1.6 - lt) / .4) }; base(n).brow = { up: 1 }; }
        if (sp && seats.includes(sp.who[0]) && li % 3 !== 2) { const c = crew[sp.who[0]], [p, l] = med(c, li % 2 ? .3 : -.2, c.kind === 'bear' ? 1.1 : 1.25, xin(li), .06); setCam(p, l, 38); }
        else setCam(V(0, 1.75, 3.05), V(0, 1.2, -1.4), 44);
        buttons.forEach((b, i) => { b.material.emissiveIntensity = 1 + 2 * (Math.sin(t * (3 + i % 5) + i) > .2); });
        wcx.fillStyle = '#060a2a'; wcx.fillRect(0, 0, 512, 512); wcx.fillStyle = '#ffffff'; for (const [x0, y0] of winPts) wcx.fillRect(256 + x0 * 250, 256 + y0 * 250, 2 + (kind === 'launch' ? 6 * shake : 0), 2); winTex.needsUpdate = true; }
    }
    else if (kind === 'fly') {
      show([]); light('space'); rk.visible = true; rk.userData.flame.visible = true; rk.userData.flame.scale.set(1, 1.4 + .2 * Math.sin(t * 30), 1);
      const u = lt / T; rk.position.set(Math.sin(u * 3) * .3, Math.sin(u * 5) * .2, 0); rk.rotation.set(-Math.PI / 2 + .15, 0, Math.sin(u * 4) * .25 + u * 1.2);
      earth.position.set(4, -30 + u * 6, -90 + u * 45); atmo.position.copy(earth.position);
      if (sh.to === 'moon') { bigMoon.visible = true; bigMoon.position.set(-6, 2, -60 + u * 30); }
      setCam(V(-3.4 + u * 1.2, 1.4 - u * .4, 5.2 - u * .8), V(0, -.2, -2), 44);
      for (const [i, s] of sparks.entries()) { s.visible = true; s.material.color.set('#cfe0ff'); s.material.opacity = .8; const k = ((lt * 1.4 + i * .137) % 1); s.position.set(((i * 7.3) % 12) - 6, ((i * 3.7) % 8) - 4, 10 - k * 40); s.scale.setScalar(.12); }
    }
    else if (kind === 'fact') {
      const n = crew.hoot ? 'hoot' : cast[0]; show([n]); light('space'); place(n, -.75, 3.3, .2, -.55); base(n).look = 0;
      const a = t * .35; fmoon.position.set(mini.position.x + Math.cos(a) * 1.9, mini.position.y + Math.sin(a) * .45, mini.position.z + Math.sin(a) * 1.9); fmoon.material.uniforms.sun.value.copy(sun.position); mini.material.uniforms.sun.value.copy(V(-1, .1, -.2).normalize());
      const u = lt / T; setCam(V(.6 - u * .5, 1.7, 7.6 - u * .6), V(-.2, 1.2, -2), 40);
      P.factK = cl((lt - .2) / .5); P.facts = (sh.facts || []).map((f, i) => [f, cl((lt - L(Math.min(i + 1, ls.length - 1)) - .4) / .5)]);
    }
    else {
      // TALK / GAME / SONG / FINALE in any set: the cast stands in an arc, the camera follows who speaks
      const row = cast, nr = row.length, isStation = sh.set === 'station' || kind === 'finale';
      show(row); light(outdoor ? sd.light : 'space');
      if (isStation) { rk.visible = true; rk.position.set(4.4, .2, -1.4); rk.rotation.set(0, -.4, 0); rk.userData.flame.visible = false; drawScreen(t, sh.screen || 'MISSION ALERT', sh.screen2 || ''); }
      else if (sh.rocket !== false && outdoor) { const land = sh.landing ? cl(1 - lt / 2.0) : 0; rk.visible = true; rk.position.set(7.2, gh(7.2, -8.5) + Math.pow(land, 1.6) * 9, -8.5); rk.rotation.set(0, -.6, 0); rk.userData.flame.visible = land > 0; rk.userData.flame.scale.set(1, .9 + .2 * Math.sin(t * 30), 1); }
      const r = Math.max(2.2, nr * .62), spread = Math.min(1.25, .32 * nr);
      row.forEach((n, i) => { const a = Math.PI / 2 + (nr > 1 ? mix(spread, -spread, i / (nr - 1)) : 0), x = Math.cos(a) * r, z = Math.sin(a) * r - r + (isStation ? .4 : 0);
        place(n, x, z, Math.atan2(0 - x, 3 - z) * .55, lift(n)); });
      for (const n of row) listen(n, V(0, 1.2, 4));
      // a guest arrives (walks or flies in) on its first line
      for (const n of row) { const first = ls.findIndex(l => l.who.includes(n)); if (first < 0 || !(sh.enter || []).includes(n)) continue; const k = sm(cl((lt - L(first) + 1.2) / 1.2)), c = crew[n]; c.root.visible = lt > L(first) - 1.2; base(n).x += (1 - k) * 6; if (k < 1) base(n).walk = 1; }
      const who = sp ? sp.who[0] : null, cam = sp ? (sp.cam || 'auto') : 'wide', h0 = row.length ? headOf(crew[row[Math.floor(nr / 2)]]) : V(0, 1, 0);
      const wideCam = (u = 0) => { const a = (hsh(sh.start) - .5) * .5 + u * .25; setCam(V(Math.sin(a) * (r + 5.2), 1.7 + .25 * u, Math.cos(a) * (r + 5.2) - r * .6), V(0, h0.y * .85, -r * .7), 42); };
      if (lt < L(0) - .05 || !sp) { const k = sm(cl(lt / Math.max(.5, L(0)))); const a = (hsh(sh.start) - .5) * .8; setCam(lerpV(V(Math.sin(a) * 14, 5, 12), V(Math.sin(a) * (r + 5.2), 1.7, Math.cos(a) * (r + 5.2) - r * .6), k), V(0, h0.y * .8, -r * .7), 42); }
      else if (sp.who.length > 1 || cam === 'wide' || ((li % 5 === 4) && cam === 'auto') || (['fall', 'plop', 'spin', 'jump', 'wobble'].includes(sp.act) && cam === 'auto')) wideCam(xin(li));
      else if (cam === 'two' || (cam === 'auto' && li % 5 === 2)) { const c = crew[who], j = row.indexOf(who), o = crew[row[j + (j < nr - 1 ? 1 : -1)]] || c, m2 = lerpV(headOf(c), headOf(o), .5), d = Math.max(3.2, headOf(c).distanceTo(headOf(o)) * 1.9);
        setCam(V(m2.x + (j % 2 ? .8 : -.8), m2.y + .35, m2.z + d), V(m2.x, m2.y - .1, m2.z), 38); }
      else { const c = crew[who], [p, l] = med(c, li % 2 ? .42 : -.42, c.kind === 'bear' ? 1.2 : c.kind === 'bug' ? 1.6 : 1.1, xin(li), .06); setCam(p, l.clone().add(V(0, c.height * c.root.scale.x * .1, 0)), 37); }
      if (sp && lt < E(li) + .2) act(sp, xin(li)); for (const l of ls) if (l.act === 'fall' && lt > E(l.i) && lt < E(l.i) + .8) base(l.who[0]).fall = 1 - sm((lt - E(l.i)) / .8);
      if (sp && sp.react) laugh(row.filter(n => !sp.who.includes(n)));
      if (kind === 'game') { const bolt = crew.bolt && row.includes('bolt') ? crew.bolt : crew[row[0]]; quizCard.visible = true; const qi = ls.filter(l => l.ask && lt > L(l.i) - .4).pop(), ai = ls.find(l => l.answer && qi && l.i > qi.i);
        drawQuiz(qi ? qi.pic : sh.pic); const hb = headOf(bolt); quizCard.position.set(hb.x, hb.y + 1.1 + Math.sin(t * 2) * .04, hb.z + .2); quizCard.lookAt(camera.position); quizCard.scale.setScalar(qi ? pop1(cl((lt - L(qi.i)) / .5)) : .001);
        const wait = qi && ai && lt > E(qi.i) && lt < L(ai.i); P.quiz = wait ? { left: L(ai.i) - lt, k: cl((lt - E(qi.i)) / .3), q: qi.question || 'What is it?' } : null;
        if (wait) { const [p, l] = [V(hb.x + .3, hb.y + 1.3, hb.z + 4.6), V(hb.x, hb.y + 1.0, hb.z)]; setCam(p, l, 38); }
        const ans = ls.find(l => l.answer && lt > L(l.i) - .1 && lt < E(l.i) + .8); P.answer = ans ? { txt: ans.answer, k: cl((lt - L(ans.i)) / .3) * cl((E(ans.i) + .8 - lt) / .3) } : null; if (ans) for (const n of row) { base(n).cheer = 1; base(n).look = 0; } }
      if (kind === 'song') { const B = 60 / (sh.bpm || 116), beat = (lt - L(0)) / B; const cur = ls.filter(l => l.sing && lt > L(l.i) - .2).pop();
        for (const n of row) { const s = base(n); s.tilt = Math.sin(beat * Math.PI) * .12; if (cur) { s.cheer = crew[n].kind === 'robot' ? 0 : .4; s.gest = { name: 'hug', w: .5 + .5 * Math.sin(beat * Math.PI) }; } }
        if (cur) { const u = cl((lt - L(cur.i)) / Math.max(1, T - L(cur.i))), a = -.35 + u * .7; if (!sp || sp.sing) setCam(V(Math.sin(a) * (r + 5), 1.7 + .3 * Math.sin(u * 6), Math.cos(a) * (r + 5) - r * .6), V(0, h0.y * .85, -r * .7), 44); P.lyric = cur.text; P.lyK = cl((lt - L(cur.i)) / D(cur.i)); P.lyA = cl((lt - L(cur.i) + .3) / .3) * cl((E(cur.i) + .6 - lt) / .3); } }
      if (kind === 'finale') { const last = ls.length - 1; if (lt > L(last)) { const u = cl((lt - L(last)) / (T - L(last))), a = -.2 + u * .4; setCam(V(Math.sin(a) * (r + 5), 1.8 + u * .6, Math.cos(a) * (r + 5) - r * .6), V(0, 1.1, -r * .7), 40); for (const n of row) { base(n).cheer = crew[n].kind === 'robot' ? 0 : 1; base(n).wave = 1; } } }
    }
    // poses
    const cur = sp && t >= sp.start - .2 && t < sp.start + sp.dur + .6 ? sp : null;
    for (const [n, c] of Object.entries(crew)) if (c.root.visible) { const s = base(n); s.talk = talk(n, t); s.mouth = mouthOf(n, t);
      if (cur && cur.emo && BROWS[cur.emo] && !s.brow) { const b = BROWS[cur.emo], mine = cur.who.includes(n), k = mine ? 1 : .45; s.brow = { up: (b.up || 0) * k, worry: (b.worry || 0) * k, asym: mine ? b.asym || 0 : 0 }; }
      if (cur && cur.gest && cur.who.includes(n) && !s.point && !s.gest) s.gest = { name: cur.gest, w: Math.min((t - cur.start + .2) / .35, (cur.start + cur.dur + .5 - t) / .4) };
      if (s.fall) s.cheer = 0; pose(c, t, s);
      if (s.wob) { c.body.rotation.z += Math.sin(t * 13) * .3; if (c.arms.length) { c.arms[0].rotation.z -= 1.2 + Math.sin(t * 17) * .5; c.arms[1].rotation.z += 1.2 + Math.sin(t * 15) * .5; } }
      if (s.fall) { const f = sm(s.fall); c.body.rotation.x -= 1.25 * f; c.root.position.y -= .08 * f; c.headPivot.rotation.x += .35 * f; for (const A of c.arms) A.rotation.z *= 1 + .6 * f; for (const Lg of c.legs) Lg.rotation.x -= 1.1 * f; }
      if (s.plop) { const f = sm(s.plop); c.body.rotation.x += 1.35 * f; c.root.position.y -= .04 * f; for (const Lg of c.legs) Lg.rotation.x -= .9 * f; for (const A of c.arms) A.rotation.z *= 1 + .8 * f; }
    }
    if (shake) camera.position.add(V(Math.sin(t * 43) * .02 * shake, Math.sin(t * 37) * .02 * shake, 0));
    for (const [n, c] of Object.entries(crew)) { const b = blobs[n]; b.visible = c.root.visible && (outdoor || station.visible); if (!b.visible) continue; const g0 = outdoor ? gh(c.root.position.x, c.root.position.z) : 0, h = Math.max(0, c.root.position.y - g0); b.position.set(c.root.position.x, g0 + .015, c.root.position.z); const k = 1 / (1 + h * 1.6); b.scale.setScalar(BW[n] * (1 + h * .5)); b.material.opacity = k; }
    fill.position.copy(camera.position).add(V(0, 2, 0));
    bokeh.uniforms.focus.value = focusD; bokeh.uniforms.aperture.value = closeUp ? .0035 : .0006; bokeh.uniforms.maxblur.value = closeUp ? .007 : .002;
    composer.render();
    return { li, id, kind, lt, T, title: TIMING.title, themeK: P.themeK || 0, titleK: P.titleK || 0, quiz: P.quiz || null, answer: P.answer || null, lyric: P.lyric || '', lyK: P.lyK || 0, lyA: P.lyA || 0, factK: P.factK || 0, facts: P.facts || [], isFact: kind === 'fact' };
  }
  return { renderAt, renderer };
}

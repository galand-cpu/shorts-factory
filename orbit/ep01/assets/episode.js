// Little Orbit - episode renderer. Worlds + directing; every frame is a pure function of t.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { makeCrew, pose, VIS, COLORS } from './crew.js';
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

  // ===== MEADOW =====
  const meadow = new THREE.Group(); scene.add(meadow);
  meadow.add(new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), skyMat('#0e1550', '#283a9a', '#6c7fe6', '#ff9ad6')));
  const st1 = stars(1400, 280, .08, 1.6, '#dfe8ff'); meadow.add(st1);
  const gh = (x, z) => { const r = Math.hypot(x, z); return sm((r - 7) / 14) * (1.6 * Math.sin(x * .09 + 1) * Math.cos(z * .08) + 1.2) + Math.sin(x * .4) * Math.cos(z * .35) * .08; };
  const gg = new THREE.PlaneGeometry(200, 200, 200, 200); gg.rotateX(-Math.PI / 2); const gp = gg.attributes.position, gcol = []; const cA = new THREE.Color('#3fa860'), cB = new THREE.Color('#2a8a58'), tmp = new THREE.Color();
  for (let i = 0; i < gp.count; i++) { const x = gp.getX(i), z = gp.getZ(i); gp.setY(i, gh(x, z)); tmp.copy(cA).lerp(cB, .5 + .5 * Math.sin(x * .3 + z * .2)); gcol.push(tmp.r, tmp.g, tmp.b); }
  gg.setAttribute('color', new THREE.Float32BufferAttribute(gcol, 3)); gg.computeVertexNormals();
  const ground = new THREE.Mesh(gg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); ground.receiveShadow = true; meadow.add(ground);
  { const n = 3200, im = new THREE.InstancedMesh(new THREE.ConeGeometry(.032, .28, 4, 1).translate(0, .14, 0), new THREE.MeshStandardMaterial({ roughness: .9 }), n), o = new THREE.Object3D(), c = new THREE.Color();
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = 1.2 + Math.pow(rnd(), .8) * 22; o.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); o.position.y = gh(o.position.x, o.position.z) - .02; o.rotation.set((rnd() - .5) * .5, rnd() * 6, (rnd() - .5) * .5); o.scale.setScalar((.6 + rnd() * .9) * (r < 5 ? .55 : 1)); o.updateMatrix(); im.setMatrixAt(i, o.matrix); c.set('#4cc46e').offsetHSL((rnd() - .5) * .06, 0, (rnd() - .5) * .12); im.setColorAt(i, c); }
    im.receiveShadow = true; meadow.add(im); }
  { const n = 320, im = new THREE.InstancedMesh(S, new THREE.MeshStandardMaterial({ roughness: .5, emissive: '#ffffff', emissiveIntensity: .12 }), n), o = new THREE.Object3D(), c = new THREE.Color(), pal = ['#ffffff', '#ff9ad6', '#ffe066', '#b9a2ff'];
    for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = 1.5 + Math.pow(rnd(), .7) * 16; o.position.set(Math.cos(a) * r, 0, Math.sin(a) * r); o.position.y = gh(o.position.x, o.position.z) + .22 + rnd() * .1; o.scale.setScalar(.05 + rnd() * .03); o.updateMatrix(); im.setMatrixAt(i, o.matrix); im.setColorAt(i, c.set(pal[i % 4])); } meadow.add(im); }
  const trees = [[-9, -11], [-14, -6], [-10, -17], [12, -12], [16, -5], [7, -17], [-17, 3], [18, 5], [5, -21], [-15, -15]];
  for (const [x, z] of trees) { const tg = new THREE.Group(); tg.position.set(x, gh(x, z), z); const s = .9 + rnd() * .6; tg.scale.setScalar(s); M(new THREE.CylinderGeometry(.22, .32, 2.2, 16), toy('#7a4a2c', { roughness: .8 }), [0, 1.1, 0], 1, null, tg); const leaf = toy(['#2fae62', '#3cc47a', '#27a070'][Math.floor(rnd() * 3)], { roughness: .7, clearcoat: .2 }); M(S, leaf, [0, 2.9, 0], 1.5, null, tg); M(S, leaf, [.9, 2.4, .2], 1.0, null, tg); M(S, leaf, [-.8, 2.5, -.1], 1.05, null, tg); meadow.add(tg); }
  for (let i = 0; i < 7; i++) { const a = -1 + i * .55, r = 4.5 + (i % 3); const x = Math.cos(a) * r, z = Math.sin(a) * r * .6 + 2; const mg = new THREE.Group(); mg.position.set(x, gh(x, z), z); mg.scale.setScalar(.6 + (i % 3) * .2); M(new THREE.CylinderGeometry(.07, .09, .3, 12), toy('#fff4e0'), [0, .15, 0], 1, null, mg); M(new THREE.SphereGeometry(.22, 24, 12, 0, 6.283, 0, 1.6), toy('#ff5a5a', { clearcoat: 1 }), [0, .3, 0], 1, null, mg); for (let k = 0; k < 4; k++) M(S, toy('#ffffff'), [Math.cos(k * 1.6) * .12, .44, Math.sin(k * 1.6) * .12], .03, null, mg); meadow.add(mg); }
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
    M(new THREE.CylinderGeometry(.22, .3, 2, 10), toy('#5e3b26', { roughness: .9 }), [0, 1, 0], 1, null, tg); const lf = toy(['#1f7a5a', '#25886a', '#2a6f62'][i % 3], { roughness: .8, clearcoat: 0 }); M(S, lf, [0, 2.8, 0], [1.4, 1.7, 1.4], null, tg); M(S, lf, [.6, 2.2, .3], .9, null, tg); meadow.add(tg); }
  for (let i = 0; i < 16; i++) { const a = rnd() * 6.283, r = 7.5 + rnd() * 7, x = Math.cos(a) * r, z = Math.sin(a) * r; if (z > 4 && Math.abs(x) < 6) continue; const bg = new THREE.Group(); bg.position.set(x, gh(x, z), z); const bm = toy(['#33b06a', '#2c9e64', '#3fbf73'][i % 3], { roughness: .75, clearcoat: .1 });
    for (let k = 0; k < 4; k++) M(S, bm, [(k - 1.5) * .35, .25 + (k % 2) * .12, (rnd() - .5) * .3], .32 + rnd() * .16, null, bg); meadow.add(bg); }
  { const n = 70, pet = new THREE.InstancedMesh(S, toy('#ffffff', { roughness: .5, clearcoat: .3 }), n * 5), cen = new THREE.InstancedMesh(S, new THREE.MeshStandardMaterial({ color: '#ffd23f', emissive: '#ffb020', emissiveIntensity: .35 }), n), stem = new THREE.InstancedMesh(new THREE.CylinderGeometry(.012, .016, 1, 6).translate(0, .5, 0), new THREE.MeshStandardMaterial({ color: '#2f9a50' }), n), o = new THREE.Object3D(), c = new THREE.Color(), pal = ['#ff9ad6', '#ffffff', '#b9a2ff', '#ffd1e8', '#9fd8ff'];
    let k = 0; for (let i = 0; i < 400 && k < n; i++) { const a = rnd() * 6.283, r = 4.3 + rnd() * 8, x = Math.cos(a) * r, z = Math.sin(a) * r; if (Math.hypot(x + 1.9, z - .5) < 3.6 || (z > 3 && Math.abs(x) < 3)) continue; const h = .32 + rnd() * .22, y = gh(x, z);
      o.position.set(x, y, z); o.rotation.set(0, 0, 0); o.scale.set(1, h, 1); o.updateMatrix(); stem.setMatrixAt(k, o.matrix);
      o.position.set(x, y + h, z); o.scale.setScalar(.045); o.updateMatrix(); cen.setMatrixAt(k, o.matrix); c.set(pal[k % 5]);
      for (let q = 0; q < 5; q++) { const b = q / 5 * 6.283; o.position.set(x + Math.cos(b) * .065, y + h, z + Math.sin(b) * .065); o.rotation.set(0, -b, .3); o.scale.set(.06, .02, .035); o.updateMatrix(); pet.setMatrixAt(k * 5 + q, o.matrix); pet.setColorAt(k * 5 + q, c); } k++; }
    pet.count = k * 5; cen.count = stem.count = k; meadow.add(pet, cen, stem); }
  for (let i = 0; i < 18; i++) { const a = rnd() * 6.283, r = 16 + rnd() * 16, m = sprite('#b8a6ff', 14 + rnd() * 10, .1); m.blending = THREE.NormalBlending; m.position.set(Math.cos(a) * r, gh(Math.cos(a) * r, Math.sin(a) * r) + .8, Math.sin(a) * r); meadow.add(m); }
  { const pg = new THREE.Group(); meadow.add(pg); const cols = ['#ff9ad6', '#ffd23f', '#b9a2ff', '#ffffff', '#ff8a6a'];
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
  const crew = makeCrew(); for (const c of Object.values(crew)) scene.add(c.root);
  const blobTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d'), q = g.createRadialGradient(64, 64, 0, 64, 64, 64); q.addColorStop(0, 'rgba(0,0,0,.55)'); q.addColorStop(.6, 'rgba(0,0,0,.25)'); q.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  const blobs = Object.fromEntries(Object.entries(crew).map(([n, c]) => { const b = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); b.rotation.x = -Math.PI / 2; b.renderOrder = 2; scene.add(b); return [n, b]; }));
  const BW = { zoomi: .75, kiko: .75, tumble: 1.25, bolt: .7, pip: .6, hoot: .8, dot: .35, glim: .28, flick: .26 };
  const composer = new EffectComposer(renderer); composer.addPass(new RenderPass(scene, camera)); const bokeh = new BokehPass(scene, camera, { focus: 3, aperture: .002, maxblur: .006 }); composer.addPass(bokeh); const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), .42, .5, .82); composer.addPass(bloom); composer.addPass(new OutputPass());

  // ---------- timing helpers ----------
  const SH = Object.fromEntries(TIMING.shots.map(s => [s.id, s])), LN = TIMING.lines;
  const shotAt = t => TIMING.shots.find(s => t >= s.start && t < s.end) || TIMING.shots[TIMING.shots.length - 1];
  const lines = id => LN.filter(l => l.shot === id);
  const talk = (name, t) => { for (const l of LN) if (l.who.includes(name) && t >= l.start && t < l.start + l.dur) return l.env[Math.min(l.env.length - 1, Math.floor((t - l.start) * 30))] || 0; return 0; };
  const lineOf = (name, t) => { for (const l of LN) if (l.who.includes(name) && t >= l.start - .05 && t < l.start + l.dur + .05) return l; return null; };
  const shapeAt = (cues, x) => { let k = -1; for (let i = 0; i < cues.length; i++) if (cues[i][0] <= x) k = i; return k; };
  function mouthOf(name, t) { const l = lineOf(name, t); if (!l || !l.cues[name]) return null; const c = l.cues[name], x = t - l.start, k = shapeAt(c, x); if (k < 0) return null;
    const cur = VIS[c[k][1]] || [1, .1], prev = k > 0 ? (VIS[c[k - 1][1]] || [1, .1]) : [1, .1], a = Math.min(1, (x - c[k][0]) / .06); return [prev[0] + (cur[0] - prev[0]) * a, prev[1] + (cur[1] - prev[1]) * a]; }
  const BROWS = { worry: { worry: 1, up: .25 }, up: { up: 1 }, curious: { up: .45, asym: .7 }, think: { worry: .35, asym: .6 }, happy: { up: .3 } };
  const speaking = (id, t) => { const ls = lines(id); let cur = null; for (const l of ls) if (t >= l.start - .25) cur = l; return cur; };
  const headOf = c => V(c.root.position.x, c.root.position.y + c.height * (c.kind === 'bug' ? .55 : .74) * c.root.scale.x, c.root.position.z);
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const lookAt = (c, p) => cl(wrap(Math.atan2(p.x - c.root.position.x, p.z - c.root.position.z) - c.root.rotation.y), -1.1, 1.1);
  let focusD = 3, closeUp = false; const setCam = (p, l, fov = 38) => { camera.position.copy(p); camera.lookAt(l); focusD = p.distanceTo(l); closeUp = focusD < 4.2; if (camera.fov !== fov) { camera.fov = fov; camera.updateProjectionMatrix(); } };
  function med(c, side = .45, k = 1.0, u = 0, up = .12) { const h = headOf(c), f = c.root.rotation.y + side, d = Math.max(1.05, c.height * 1.55) * k * (1 - .06 * u); return [V(h.x + Math.sin(f) * d, h.y + up * d, h.z + Math.cos(f) * d), V(h.x, h.y - c.height * .12, h.z)]; }
  const show = names => { for (const [n, c] of Object.entries(crew)) c.root.visible = names.includes(n); };
  const lerpV = (a, b, k) => a.clone().lerp(b, k);
  let P = {};

  function light(kind, dim = 1) {
    if (kind === 'meadow') { hemi.color.set('#a9c0ff'); hemi.groundColor.set('#2e5a46'); hemi.intensity = 1.5 * dim; key.color.set('#dfe8ff'); key.intensity = 2.5 * dim; key.position.set(-6, 12, 6); fill.color.set('#ffe2c8'); fill.intensity = 1.1 * dim; renderer.toneMappingExposure = 1.14; }
    else if (kind === 'cabin') { hemi.color.set('#fff0e0'); hemi.groundColor.set('#4a4a7a'); hemi.intensity = .75; key.color.set('#fff4e6'); key.intensity = 1.5; key.position.set(2, 9, 7); fill.color.set('#9fd8ff'); fill.intensity = .45; renderer.toneMappingExposure = .92; }
    else { hemi.color.set('#ffffff'); hemi.groundColor.set('#5a5a8a'); hemi.intensity = 1.2 * dim; key.color.set('#fff1dc'); key.intensity = 2.6 * dim; key.position.set(-6, 10, 8); fill.color.set('#9fd8ff'); fill.intensity = .8 * dim; renderer.toneMappingExposure = 1.05; }
    key.target.position.set(0, 0, 0); fill.position.copy(camera.position).add(V(0, 2, 0)); fill.target.position.set(0, 1, 0);
  }

  function drawScreen(t) {
    scx.fillStyle = '#0b1440'; scx.fillRect(0, 0, 1024, 576); scx.strokeStyle = '#7ff6ff'; scx.lineWidth = 10; scx.strokeRect(14, 14, 996, 548);
      const bl = .6 + .4 * Math.sin(t * 6); scx.fillStyle = `rgba(255,107,90,${bl})`; scx.beginPath(); scx.arc(120, 100, 26, 0, 7); scx.fill();
      scx.fillStyle = '#ffffff'; scx.font = 'bold 64px Orbit, sans-serif'; scx.fillText('CALL FROM EARTH', 170, 122);
      scx.fillStyle = '#e9ff6a'; scx.beginPath(); scx.arc(512, 360, 90 + 10 * Math.sin(t * 3), 0, 7); scx.globalAlpha = .35; scx.fill(); scx.globalAlpha = 1; scx.beginPath(); scx.arc(512, 360, 56, 0, 7); scx.fill();
      scx.fillStyle = '#ff6b5a'; scx.beginPath(); scx.arc(470, 320, 46, 0, 7); scx.fill(); scx.fillStyle = '#fff'; scx.beginPath(); scx.arc(456, 312, 14, 0, 7); scx.arc(486, 312, 14, 0, 7); scx.fill(); scx.fillStyle = '#111'; scx.beginPath(); scx.arc(458, 314, 7, 0, 7); scx.arc(488, 314, 7, 0, 7); scx.fill();
      scx.fillStyle = '#7ff6ff'; scx.font = 'bold 44px Orbit, sans-serif'; scx.fillText('DOT the firefly', 640, 380); screenTex.needsUpdate = true;
  }
  function renderAt(t) {
    P = {};
    const sh = shotAt(t), id = sh.id, lt = t - sh.start, T = sh.end - sh.start, ls = lines(id), L = i => ls[i].start - sh.start, E = i => ls[i].start + ls[i].dur - sh.start, D = i => ls[i].dur;
    const isMeadow = ['open', 'meet', 'demo', 'end', 'friends', 'game', 'song'].includes(id); let inCab = id === 'cockpit', ext = false;
    if (inCab && lt > E(0) - .25 && lt < L(1) - .15) { inCab = false; ext = true; }
    meadow.visible = isMeadow; space.visible = !isMeadow && !inCab; cabin.visible = inCab; station.visible = ['theme', 'station', 'finale'].includes(id) || ext; bigMoon.visible = false; fact.visible = id === 'fact'; earth.visible = atmo.visible = id !== 'fact';
    beam.visible = id === 'open'; lamp.visible = ball.visible = id === 'demo'; holo.visible = false; bunny.visible = false; lampLight.intensity = cabLight.intensity = alarm.intensity = 0; for (const s of sparks) s.visible = false;
    earth.material.uniforms.t.value = t; earth.rotation.y = t * .01; if (id !== 'fly') { earth.position.set(-70, -62, -150); atmo.position.copy(earth.position); }
    for (const s of flies) { const u = s.userData; s.position.set(Math.cos(u.a + t * u.sp * .3) * u.r, u.h + Math.sin(t * u.sp + u.ph) * .3, Math.sin(u.a + t * u.sp * .3) * u.r); s.material.opacity = .45 + .45 * Math.sin(t * 2.5 + u.ph); }
    for (const c of skyClouds) c.position.x = c.userData.x0 + Math.sin(t * .05 + c.userData.x0) * 3;
    const sp = speaking(id, t), spk = sp ? crew[sp.who[0]] : null;
    const st = {}; const base = n => (st[n] = st[n] || {});
    const place = (n, x, z, face, y = 0) => { const s = base(n), c = crew[n]; Object.assign(s, { x, z, face, y: (isMeadow ? gh(x, z) : 0) + y }); c.root.position.set(x, s.y + (c.hover || 0), z); c.root.rotation.y = face; };
    const arc = (names, cx, cz, r, a0, a1, y = {}) => names.forEach((n, i) => { const a = mix(a0, a1, names.length > 1 ? i / (names.length - 1) : .5), x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r; place(n, x, z, Math.atan2(cx - x, cz - z) + (y.turn || 0), y[n] || 0); });
    const listen = (n, def) => { const c = crew[n], s = base(n), tgt = spk === c ? null : spk ? headOf(spk) : def; if (tgt) s.look = lookAt(c, tgt); };
    const during = i => ls[i] && lt >= L(i) && lt < E(i), xin = i => (lt - L(i)) / D(i);
    const laugh = names => { for (const n of names) { const s = base(n); s.brow = { up: .4 }; s.cheer = Math.max(s.cheer || 0, .35); } };
    const wind = (from, k, dir) => sparks.forEach((s, i) => { const q = (lt * .9 + i / sparks.length) % 1; s.visible = k > 0; s.material.color.set(i % 3 ? '#ffffff' : '#cfe6ff'); s.material.opacity = k * (1 - q) * .95; s.scale.setScalar(.12 + q * .6); s.position.copy(from).addScaledVector(dir, q * 26).add(V(Math.sin(i * 3.1) * q * .9, Math.cos(i * 1.7) * q * .6, Math.sin(i * 2.3) * q * .9)); });
    const moonDir = skyMoonPos.clone().normalize(), crescent = moonDir.clone().add(V(.95, -.1, .25)).normalize(), fullD = moonDir.clone().negate().add(V(0, -.05, 0)).normalize();
    skyMoon.material.uniforms.sun.value.copy(crescent); moonClouds.visible = false;
    rk.visible = false; let dim = 1, shake = 0;

    if (id === 'theme') {
      show(['hoot', 'kiko', 'zoomi', 'dot', 'pip', 'tumble', 'bolt']); light('space'); rk.visible = true; rk.position.set(4.6, .2, -2.2); rk.rotation.set(0, -.4, 0); rk.userData.flame.visible = false;
      ['hoot', 'kiko', 'zoomi', 'dot', 'pip', 'tumble', 'bolt'].forEach((n, i) => { const x = -3.3 + i * 1.1; place(n, x, .9 - Math.abs(x) * .18, -x * .08, n === 'dot' ? .7 : n === 'hoot' ? .45 : 0); base(n).look = 0; });
      const sh0 = L(0), k = sm(lt / (sh0 + .2)); setCam(lerpV(V(9, 7.5, 15), V(0, 1.45, 5.9), k), lerpV(V(0, -1, -6), V(0, 1.05, .6), k), 40);
      if (lt > sh0 - .15) { const u = (lt - sh0) / (T - sh0); setCam(V(Math.sin(u * .5 - .25) * 5.3, 1.35 + u * .3, .6 + Math.cos(u * .5 - .25) * 5.3), V(0, 1.15, .6), 48); for (const n of ['kiko', 'zoomi', 'dot', 'pip', 'tumble', 'bolt']) base(n).cheer = 1; base('hoot').brow = { up: 1 }; }
      drawScreen(t); P.themeK = cl((lt - sh0 + .35) / .4); P.titleK = cl((lt - E(0) - .1) / .4);
    }
    else if (id === 'open') {
      show(['dot']); place('dot', 0, 0, 0, .55); light('meadow');
      const call = cl((lt - E(4)) / 1.6), d = base('dot');
      if (lt < 3.2) { const k = sm(lt / 3.2); setCam(lerpV(V(0, 2.2, 7), V(.6, 1.15, 3.0), k), lerpV(skyMoonPos.clone().multiplyScalar(.1), V(0, .95, 0), k), 40); }
      else if (lt < L(1) - .1) { const u = (lt - 3.2) / 6; setCam(V(.6 - u * .2, 1.12, 3.0 - u * .3), V(0, .95, 0), 40); }
      else if (during(1) || lt < L(2) + .2) { const [p, l] = med(crew.dot, -.35, 1.1, xin(1)); setCam(p, l, 36); d.look = -.2; d.nod = -.25; d.glow = 1.4; }
      else if (lt < E(2) + .3) { // the Moon, night after night
        const q = cl((lt - L(2)) / D(2)), st3 = q < .3 ? 0 : q < .62 ? sm((q - .3) / .08) * .5 : .5 + sm((q - .62) / .08) * .5; skyMoon.material.uniforms.sun.value.copy(fullD.clone().lerp(crescent, st3).normalize());
        setCam(V(2.0, .6, .8), V(2.0, .6, .8).add(skyMoonPos.clone().sub(V(2.0, .6, .8)).normalize().multiplyScalar(10)), 30 - q * 4); P.night = q < .3 ? 1 : q < .62 ? 2 : 3; P.nightK = cl((lt - L(2)) / .3) * cl((E(2) + .3 - lt) / .3);
      }
      else if (lt < E(4) + .1) { const i = during(4) ? 4 : 3, [p, l] = med(crew.dot, i === 4 ? .45 : -.3, i === 4 ? 1.0 : 1.15, xin(i)); setCam(p, l, 36); if (i === 4) d.cheer = .6; }
      else { setCam(lerpV(V(.8, .9, 2.2), V(1.2, .7, 2.6), sm(call)), lerpV(V(0, 1.2, 0), V(-2, 6, -8), sm(call)), 40); }
      d.glow = Math.max(d.glow || 1, 1 + (lt > L(4) ? 1.5 * cl((lt - L(4)) / .5) : 0));
      beam.visible = call > 0 && call < 1; orb.position.copy(lerpV(V(0, 1.0, -.1), V(-8, 14, -30), sm(call))); trail.forEach((s, i) => s.position.copy(lerpV(V(0, 1.0, -.1), V(-8, 14, -30), sm(call - i * .025))));
    }
    else if (id === 'station') {
      show(['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'hoot']); light('space'); rk.visible = true; rk.position.set(4.4, .2, -1.4); rk.rotation.set(0, -.4, 0); rk.userData.flame.visible = false;
      place('kiko', -2.3, .5, .25); place('zoomi', -.85, .8, .1); place('pip', .35, 1.25, 0); place('tumble', 1.2, .4, -.15); place('bolt', 2.55, .7, -.3); place('hoot', -2.5, -2.1, .5, .55);
      const def = V(.3, 1.9, -3.6); for (const n of ['kiko', 'zoomi', 'pip', 'tumble', 'bolt', 'hoot']) listen(n, def);
      const who = sp ? sp.who[0] : null, li = sp ? sp.i : -1, tb = base('tumble');
      const x5 = lt - L(5), fall = cl(sm((x5 - D(5) * .62) / .35)) * (1 - sm((lt - E(6) - .15) / .6)); tb.fall = fall; tb.wob = x5 > D(5) * .3 && x5 < D(5) * .7 ? 1 : 0;
      if (lt < 3.0) { const k = sm(lt / 3.0); setCam(lerpV(V(14, 9, 26), V(1.5, 2.6, 9.5), k), lerpV(V(0, -4, -10), V(0, 1.2, 0), k), 40); }
      else if (li === 0) { const [p, l] = med(crew.hoot, .35, 1.25, xin(0)); setCam(p, l, 38); }
      else if (li === 5 || li === 6) { const u = cl((lt - L(5)) / (E(6) - L(5))); setCam(V(1.9 - u * .3, 1.35, 4.6 - u * .4), V(1.0, .75, .3), 40); if (li === 6 || fall > .5) laugh(['pip', 'bolt', 'zoomi']); }
      else if (li >= 1) { const [p, l] = med(crew[who], li % 2 ? .5 : -.5, who === 'tumble' ? 1.25 : 1.1, xin(li), li === 3 ? -.02 : .05); setCam(p, l.clone().add(V(0, crew[who].height * .12, 0)), 38); }
      if (li === 3) base('zoomi').point = cl((lt - L(3) - D(3) * .45) / .3);
      for (const i of [4, 7, 8]) if (lt > L(i) - .1 && lt < E(i) + .3) base(ls[i].who[0]).cheer = 1;
      if (lt > L(5) - .1 && x5 < D(5) * .3) tb.cheer = 1;
      if (lt > E(8)) { setCam(V(0, 1.8, 7.5), V(0, 1, 0), 40); for (const n of ['kiko', 'zoomi', 'pip', 'tumble', 'bolt']) base(n).cheer = .8; }
      drawScreen(t);
    }
    else if (id === 'cockpit' && ext) {
      show([]); light('space'); rk.visible = true; const ign = E(0) - .25, rise = Math.pow(Math.max(0, lt - ign), 2.1) * 2.2;
      rk.position.set(4.4, .2 + rise, -1.4); rk.rotation.set(0, -.4 + rise * .02, 0); rk.userData.flame.visible = true; rk.userData.flame.scale.set(1 + .1 * Math.sin(t * 40), 1.25 * (1 + .15 * Math.sin(t * 33)), 1 + .1 * Math.sin(t * 37));
      setCam(V(.9, .9, 4.6).add(V(Math.sin(t * 43) * .03, Math.sin(t * 37) * .03, 0)), V(4.4, 2.3 + rise * .9, -1.4), 42);
      for (const [i, s] of sparks.entries()) { const k = ((lt - ign) * .8 + i * .025) % 1; s.visible = true; s.material.color.set(i % 2 ? '#ffffff' : '#ffd7a0'); s.material.opacity = (1 - k) * .55; s.scale.setScalar(.6 + k * 2.4); const a = i * 2.4; s.position.set(4.4 + Math.cos(a) * k * 3, .3 + k * .4, -1.4 + Math.sin(a) * k * 3); }
    }
    else if (id === 'cockpit') {
      show(seatOf); light('cabin'); cabLight.intensity = 9; const li = sp ? sp.i : -1;
      shake = lt < L(1) ? .12 + .2 * cl(xin(0)) : lt < L(4) ? 1 - .55 * cl((lt - L(1)) / (L(4) - L(1))) : .3 * (1 - cl((lt - E(4)) / .6));
      alarm.intensity = lt < L(1) ? 6 * (.5 + .5 * Math.sin(t * 9)) : 0;
      seatOf.forEach((n, i) => { const c = crew[n], z = -1.45 + Math.abs(seatX[i]) * .12 + .05; place(n, seatX[i], z, -seatX[i] * .12, n === 'pip' ? .42 : n === 'bolt' ? .33 : n === 'tumble' ? .14 : .2); const s = base(n); s.sit = c.legs.length ? 1 : 0; s.kick = 1;
        s.y += Math.abs(Math.sin(t * 10.5 + c.seed * 3)) * .07 * shake; s.lean = Math.sin(t * 7 + c.seed) * .05 * shake; c.root.position.y = s.y + (c.hover || 0); listen(n, V(0, 1.3, 2.4)); });
      if (during(1) || (lt > L(1) && lt < L(2))) for (const n of seatOf) { base(n).gest = { name: 'cheer', w: cl((lt - L(1)) / .3) * cl((L(2) - lt) / .4) }; base(n).brow = { up: 1 }; }
      if (li === 0) base('zoomi').point = cl((lt - L(0) - D(0) * .7) / .25);
      if (li === 3) base('tumble').gest = { name: 'hug', w: cl(xin(3) / .15) };
      if (li === 2) { const [p, l] = med(crew.pip, .1, 1.3, xin(2), .1); setCam(p, l, 38); }
      else if (li === 3) { const [p, l] = med(crew.tumble, -.1, 1.1, xin(3), .05); setCam(p, l.clone().add(V(0, .15, 0)), 38); }
      else if (li === 4) { const [p, l] = med(crew.bolt, -.2, 1.2, xin(4), .05); setCam(p, l, 38); }
      else if (li === 0 && lt < L(0) + D(0) * .45) { const [p, l] = med(crew.zoomi, .15, 1.2, xin(0), .05); setCam(p, l, 38); }
      else { const u = lt / T; setCam(V(.2 - u * .4, 1.75, 3.05), V(0, 1.2, -1.4), 44); }
      camera.position.add(V(Math.sin(t * 41) * .025, Math.sin(t * 53) * .025, 0).multiplyScalar(shake));
      buttons.forEach((b, i) => { b.material.emissiveIntensity = 1 + 2 * (Math.sin(t * (3 + i % 5) + i) > .2); });
      const sp2 = .3 + shake * 2.2; wcx.fillStyle = '#060a2a'; wcx.fillRect(0, 0, 512, 512); wcx.strokeStyle = '#ffffff'; wcx.lineCap = 'round';
      for (const [x0, y0, z0] of winPts) { const z = ((z0 - t * sp2 * .25) % 1 + 1) % 1, r = 256 / (z * 4 + .3), x = 256 + x0 * r, y = 256 + y0 * r, len = Math.min(40, sp2 * 8 / (z + .1)); wcx.globalAlpha = Math.min(1, 1.2 - z); wcx.lineWidth = 2 + (1 - z) * 3; wcx.beginPath(); wcx.moveTo(x, y); wcx.lineTo(256 + (x - 256) * (1 + len / 300), 256 + (y - 256) * (1 + len / 300)); wcx.stroke(); }
      wcx.globalAlpha = .5; const gr = wcx.createRadialGradient(330, 330, 10, 330, 330, 160); gr.addColorStop(0, '#3a8cff'); gr.addColorStop(1, 'rgba(10,20,60,0)'); wcx.fillStyle = gr; wcx.fillRect(0, 0, 512, 512); wcx.globalAlpha = 1; winTex.needsUpdate = true;
    }
    else if (id === 'fly') {
      show([]); light('space'); rk.visible = true; rk.userData.flame.visible = true; rk.userData.flame.scale.set(1, 1.4 + .2 * Math.sin(t * 30), 1);
      const u = lt / T; rk.position.set(Math.sin(u * 3) * .3, Math.sin(u * 5) * .2, 0); rk.rotation.set(-Math.PI / 2 + .15, 0, Math.sin(u * 4) * .25 + u * 1.2);
      earth.position.set(4, -30 + u * 6, -90 + u * 45); atmo.position.copy(earth.position);
      setCam(V(-3.4 + u * 1.2, 1.4 - u * .4, 5.2 - u * .8), V(0, -.2, -2), 44);
      for (const [i, s] of sparks.entries()) { s.visible = true; s.material.color.set('#cfe0ff'); s.material.opacity = .8; const k = ((lt * 1.4 + i * .137) % 1); s.position.set(((i * 7.3) % 12) - 6, ((i * 3.7) % 8) - 4, 10 - k * 40); s.scale.setScalar(.12); }
    }
    else if (id === 'meet' || id === 'end') {
      show(id === 'end' ? ['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'dot', 'glim', 'flick'] : ['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'dot']); light('meadow'); rk.visible = true; rk.userData.flame.visible = false; if (id === 'end') { place('glim', -2.5, -.2, 1.2, .95); place('flick', -2.4, 1.2, 1.6, 1.1); listen('glim', headOf(crew.dot)); listen('flick', headOf(crew.dot)); }
      const land = id === 'meet' ? cl(1 - lt / 2.0) : 0; rk.position.set(5.2, gh(5.2, -4.4) + Math.pow(land, 1.6) * 9, -4.4); rk.rotation.set(0, -.6, 0); rk.userData.flame.visible = land > 0; rk.userData.flame.scale.set(1, .9 + .2 * Math.sin(t * 30), 1);
      place('dot', -1.9, .5, 1.35, .55); arc(['tumble', 'kiko', 'bolt', 'zoomi', 'pip'], -1.9, .5, 2.8, -.95, .95, { turn: .25 });
      for (const n of ['zoomi', 'pip', 'bolt', 'kiko', 'tumble', 'dot']) listen(n, n === 'dot' ? V(.9, 1, .5) : headOf(crew.dot));
      const li = sp ? sp.i : -1, tb = base('tumble'), skyCam = V(-3.7, .65, 1.9), skyLook = skyCam.clone().add(skyMoonPos.clone().sub(skyCam).normalize().multiplyScalar(10));
      if (id === 'meet') {
        const blow = lt - L(4), windK = sm(cl((blow - D(4) * .5) / (E(6) - L(4) - D(4) * .5))); moonClouds.visible = true; moonClouds.position.copy(mcBase).add(V(windK * 70, windK * 6, 0));
        const fall = cl(sm((lt - L(5) - D(5) * .2) / .35)) * (1 - sm((lt - E(5) - .3) / .6)); tb.fall = fall; tb.wob = lt > L(5) && lt < L(5) + D(5) * .25 ? 1 : 0;
        const inh = during(4) ? cl(xin(4) / .45) * (1 - cl((xin(4) - .5) / .08)) : 0, puffOut = during(4) && xin(4) > .5 ? 1 : 0; tb.inhale = inh; tb.blowing = puffOut;
        if (puffOut || (lt > L(5) && lt < E(6))) { const h = headOf(crew.tumble), f = crew.tumble.root.rotation.y + (tb.look || 0), fw = V(Math.sin(f), .1, Math.cos(f)).normalize(); wind(h.clone().addScaledVector(fw, .4).add(V(0, -.14, 0)), puffOut ? 1 : .5, fw.multiplyScalar(.2)); }
        if (lt < 2.5) { const k = sm(lt / 2.5); setCam(lerpV(V(-2, 2.4, 9), V(-.5, 1.6, 6.6), k), lerpV(V(4, 3, -4), V(1, .9, 0), k), 40); }
        else if (li === 0 && xin(0) > .45) setCam(skyCam, skyLook, 36);
        else if (li === 0 || li === 7 || li === 9) { const [p, l] = med(crew.dot, .3, 1.15, xin(li)); setCam(p, l, 36); }
        else if (li === 1 || li === 10) { const [p, l] = med(crew.kiko, 0, 1.15, xin(li)); setCam(p, l, 36); if (li === 10) base('kiko').cheer = cl(xin(10) / .1) * (xin(10) < .35 ? 1 : 0); }
        else if (li === 2 || li === 8) { const [p, l] = med(crew.bolt, -.25, 1.25, xin(li), .2); setCam(p, l, 38); holo.visible = true; const hb = headOf(crew.bolt); holo.position.set(hb.x, hb.y + .75, hb.z); holo.scale.setScalar(cl((lt - L(li) - .3) / .5)); holoBall.material.uniforms.alpha.value = .85; holoBall.material.uniforms.sun.value.set(-1, .2, .3); holo.rotation.y = t * .8; holoRing.scale.setScalar(1 + .1 * Math.sin(t * 4)); base('bolt').look = 0; }
        else if (li === 3) { const [p, l] = med(crew.pip, .3, 1.25, xin(3)); setCam(p, l, 38); }
        else if (li === 4) { const [p, l] = med(crew.tumble, -.95, 1.35, xin(4), .02); setCam(p, l.clone().add(V(0, .2, 0)), 38); tb.look = -.35; }
        else if (li === 5) { setCam(V(-3.4, 1.25, -2.9), V(-.3, .65, -1.2), 40); laugh(['pip', 'bolt', 'kiko', 'zoomi', 'dot']); }
        else if (li === 6) setCam(skyCam, skyLook, 36);
        else setCam(V(-.2, 1.6, 6.4), V(-.4, .9, .3), 40);
        if (li === 7) { base('dot').cheer = xin(7) < .4 ? .7 : 0; }
      } else {
        const last = ls.length - 1, fall = cl(sm((lt - L(1) - D(1) * .45) / .35)) * (1 - sm((lt - E(1) - .25) / .6)); tb.fall = fall; tb.wob = lt > L(1) + D(1) * .25 && lt < L(1) + D(1) * .5 ? 1 : 0;
        if (li === 0 || lt < L(0)) { const [p, l] = med(crew.dot, .5, 1.35, lt / 4, .02); setCam(p, l.clone().add(V(0, .1, 0)), 38); base('dot').cheer = .6; }
        else if (li === 1) { setCam(V(-3.4, 1.25, -2.9), V(-.3, .65, -1.2), 40); if (fall > .3) laugh(['pip', 'bolt', 'kiko', 'zoomi', 'dot']); tb.gest = { name: 'wow', w: cl(xin(1) / .1) * (1 - fall) }; }
        else if (li === 2) { const [p, l] = med(crew.zoomi, .3, 1, xin(2)); setCam(p, l, 36); base('zoomi').cheer = cl((lt - L(2) - .8) / .3); }
        else if (li === 3) { const [p, l] = med(crew.dot, .5, 1.35, xin(3), .02); setCam(p, l.clone().add(V(0, .1, 0)), 38); base('dot').cheer = .5; }
        else { const u = (lt - L(last)) / (T - L(last)); const a = -.25 + u * .5; setCam(V(-.4 + Math.sin(a) * 6.8, 1.7 + u * .8, .5 + Math.cos(a) * 6.8), V(-.4, 1.0 + u * .4, .5), 40); for (const n of ['zoomi', 'pip', 'bolt', 'kiko', 'tumble', 'dot']) { const s = base(n); s.cheer = n === 'zoomi' || n === 'kiko' ? 0 : 1; s.wave = n === 'zoomi' || n === 'kiko' ? 1 : 0; if (id === 'end') for (const f of ['glim', 'flick']) base(f).cheer = 1; s.look = 0; s.face = n === 'dot' ? .5 : -.3; } }
      }
    }
    else if (id === 'demo') {
      show(['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'dot']); light('meadow'); rk.visible = true; rk.position.set(5.2, gh(5.2, -4.4), -4.4); rk.rotation.set(0, -.6, 0); rk.userData.flame.visible = false;
      const pop = sm(lt / .6) * (1 + .15 * Math.sin(cl(lt / .9) * Math.PI)); lamp.scale.setScalar(Math.max(.001, pop));
      const lampPos = V(-9, 2.6, 0); lampLight.position.copy(lampPos);
      const t0 = L(1), t1 = L(6), d0 = L(6), dEnd = E(6), g0 = L(7), g1 = E(7);
      let th = 0; if (lt > t0 && lt < t1) th = sm((lt - t0) / (t1 - t0)) * Math.PI * 2; else if (lt >= t1 && lt < g0) { const q = (lt - d0) / (dEnd - d0); th = q < .18 ? 0 : q < .5 ? sm((q - .18) / .32) * Math.PI / 2 : q < .85 ? Math.PI / 2 + sm((q - .5) / .35) * Math.PI * .36 : Math.PI * .86; } else if (lt >= g0) th = Math.PI * .86 + sm((lt - g0) / (g1 - g0 + .6)) * Math.PI * 1.14;
      const R = 3.1, bx = Math.cos(th) * R, bz = Math.sin(th) * R, moving = (lt > t0 && lt < t1) || (lt > d0 && lt < dEnd) || (lt > g0 && lt < g1 + .6);
      place('tumble', bx, bz, Math.atan2(-Math.sin(th), Math.cos(th)) + (lt > t0 ? 0 : -Math.PI / 2)); base('tumble').lift = 1; base('tumble').walk = moving ? (lt < t1 ? .7 : .45) : 0;
      ball.position.set(bx, gh(bx, bz) + crew.tumble.height + .45 + Math.abs(Math.sin(lt * 5.6)) * (base('tumble').walk ? .04 : 0), bz); ball.scale.setScalar(Math.max(.001, sm((lt - .2) / .6))); ball.material.uniforms.sun.value.copy(lampPos);
      place('dot', -.45, -.35, 0, 1.05); place('zoomi', -.85, .7, .3); place('kiko', .9, .75, -.4); place('bolt', -.75, -.75, .6); place('pip', .7, -.65, -.3);
      dim = 1 - .7 * cl((lt - L(2) - D(2) * .2) / 1.0); light('meadow', dim); lampLight.intensity = 60 * pop; base('pip').glow = .3 + .7 * dim;
      for (const n of ['zoomi', 'kiko', 'bolt', 'pip', 'dot']) listen(n, ball.position);
      const li = sp ? sp.i : -1, bun = lt > L(2) + D(2) * .5 && lt < E(3) - .5;
      if (bun) { bunny.visible = true; const g = gh(2.5, 1.0); bunny.position.set(2.5, g + .12, 1.0); bunny.rotation.z = .5; bunny.scale.setScalar(1.9); bunny.children.forEach(m => m.renderOrder = 6); bunny.userData.ears.forEach((e, i) => e.rotation.z = (i ? -.15 : .25) + Math.sin(t * 7 + i) * .25); base('kiko').gest = { name: 'hug', w: 1 }; base('kiko').look = .5; }
      if (lt < 2.2) { setCam(V(2.5, 3.2, 8.5), V(-1.5, 1.3, 0), 42); for (const [i, s] of sparks.entries()) { const k = cl((lt - .05) / 1.1); s.visible = k < 1; const o = i % 2 ? lampPos : V(R, 2.4, 0); s.position.copy(o).addScaledVector(s.userData.d, k * s.userData.sp); s.material.opacity = 1 - k; } }
      else if (li === 0) { const u = xin(0); setCam(V(2.6 - u * .3, 1.55, 3.9 - u * .3), V(.4, 1.1, .2), 40); base('kiko').point = cl((lt - L(0)) / .4); }
      else if (li === 1) { const [p, l] = med(crew.tumble, .2, 1.1, xin(1)); setCam(p, l, 40); }
      else if (li === 2 && !bun) { const [p, l] = med(crew.pip, .3, 1.2, xin(2)); setCam(p, l, 38); }
      else if (bun) { setCam(V(1.7, 2.7, 3.4), V(2.45, .2, 1.0), 40); laugh(['pip', 'zoomi', 'dot']); }
      else if (li === 3 || li === 4) { const u = (lt - L(3)) / (E(4) - L(3)); setCam(V(1.5 + u, 10.5, 7.5 - u), V(-1.2, 1.0, 0), 42); if (li === 4) base('zoomi').point = cl((lt - L(4)) / .3); }
      else { const eye = V(0, 2.35, 0), dir = ball.position.clone().sub(eye).setY(0).normalize(); setCam(eye.clone().addScaledVector(dir, -.9), ball.position.clone().add(V(0, -.35, 0)), 44); }
      P.lamp = lampPos.clone(); P.ball = ball.position.clone(); P.demoLabels = li === 0 ? cl((lt - L(0) - .4) / .4) : 0; P.th = th; P.dot5 = li === 6 ? (lt - d0) / (dEnd - d0) : -1; P.grow = lt > g0 ? cl((lt - g0) / (g1 - g0)) : -1;
      if (li === 6 || (lt > dEnd && lt < g0)) base('dot').cheer = lt > dEnd - .6 ? 1 : 0;
    }
    else if (id === 'friends' || id === 'game' || id === 'song') {
      const all = ['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'dot', 'glim', 'flick']; show(all); rk.visible = true; rk.position.set(5.2, gh(5.2, -4.4), -4.4); rk.rotation.set(0, -.6, 0); rk.userData.flame.visible = false;
      const li = sp ? sp.i : -1;
      if (id === 'friends') {
        const lit = lt < L(4) ? .68 : lt < L(8) ? .82 : .82 + .18 * cl((lt - L(8)) / 1.5); light('meadow', lit);
        place('dot', -1.9, .5, -2.2, .55); arc(['tumble', 'kiko', 'bolt', 'zoomi', 'pip'], -1.9, .5, 2.8, -.95, .95, { turn: .25 });
        const out = cl((lt - L(8)) / 1.2), hide = .16 + .03 * Math.sin(t * 3);
        if (out <= 0) { place('glim', -2.3, -1.35, 1.3, hide); place('flick', -2.25, -1.85, 1.5, hide + .02); }
        else { const a = t * 1.3; place('glim', mix(-2.3, -2.5 + Math.cos(a) * .7, out), mix(-1.35, -.6 + Math.sin(a) * .7, out), a + 1.6, mix(hide, .95, out)); place('flick', mix(-2.25, -2.5 + Math.cos(a + 3) * .7, out), mix(-1.85, -.6 + Math.sin(a + 3) * .7, out), a + 4.7, mix(hide, 1.15, out)); }
        for (const n of ['glim', 'flick']) base(n).glow = .5 + .5 * out + (lt > L(4) ? .4 : 0);
        for (const n of ['zoomi', 'kiko', 'bolt', 'pip', 'tumble', 'dot']) listen(n, V(-3.1, .3, -1.1));
        listen('glim', headOf(crew.dot)); listen('flick', headOf(crew.dot));
        const tb = base('tumble'), w5 = cl((lt - L(5)) / (D(5) * .8)), ts = V(crew.tumble.root.position.x, 0, crew.tumble.root.position.z);
        if (lt > L(5)) { const tgt = V(-1.85, 0, -2.75), x = mix(ts.x, tgt.x, sm(w5)), z = mix(ts.z, tgt.z, sm(w5)); place('tumble', x, z, Math.atan2(tgt.x - ts.x, tgt.z - ts.z)); tb.walk = w5 < 1 ? .7 : 0; tb.look = 0; }
        tb.plop = cl(sm((lt - L(5) - D(5) * .8) / .3)) * (1 - sm((lt - E(6) - .5) / .6)); if (tb.plop) tb.walk = 0;
        if (lt > L(4)) { base('pip').glow = 3.2 + Math.sin(t * 9) * .8; if (during(4)) base('pip').cheer = .5; }
        if (lt < L(1) - .1) { const k = sm(lt / (L(1) - .1)); setCam(lerpV(V(-.6, 1.4, 3.2), V(-2.0, .7, .9), k), lerpV(V(-2.6, .6, -.6), V(-3.1, .3, -1.2), k), 40); }
        else if (li === 1 || li === 2) { const c = crew[li === 1 ? 'glim' : 'flick'], h = headOf(c); setCam(V(h.x + 1.3, h.y + .15, h.z + .35), h, 34); }
        else if (li === 3) { const [p, l] = med(crew.dot, .35, 1.2, xin(3)); setCam(p, l, 36); }
        else if (li === 4) { const [p, l] = med(crew.pip, .2, 1.25, xin(4)); setCam(p, l, 38); }
        else if (li === 5 || li === 6) { setCam(V(.4, 1.2, -1.2), V(-1.9, .45, -2.6), 40); if (tb.plop > .5) laugh(['pip', 'kiko', 'zoomi', 'dot', 'glim', 'flick']); }
        else if (li === 7 || li === 8) { const c = crew[li === 7 ? 'flick' : 'glim'], h = headOf(c); setCam(V(h.x + 1.1, h.y + .2, h.z + 1.0), h, 36); if (li === 8) base('glim').cheer = .5; }
        else if (li === 9 || lt > E(9)) { if (during(9) && xin(9) < .5) { const [p, l] = med(crew.kiko, 0, 1.15, xin(9)); setCam(p, l, 36); } else { const u = cl((lt - L(9) - D(9) * .5) / 4); setCam(V(-1.2 + u, 2.3 + u * .5, 6.2), V(-1.8, 1.0, -1), 42); for (const n of all) base(n).cheer = n === 'glim' || n === 'flick' ? 0 : .6; } }
        else setCam(V(-.2, 1.6, 6.4), V(-.8, .9, -.2), 40);
        if (lt > L(8)) for (const s of flies) s.scale.setScalar(.25 + .2 * out);
      } else {
        light('meadow'); const row = ['glim', 'zoomi', 'kiko', 'bolt', 'tumble', 'pip', 'dot', 'flick'];
        row.forEach((n, i) => { const x = -3.5 + i, z = -Math.abs(x) * .15; place(n, x, z, 0, n === 'dot' ? .75 : n === 'glim' || n === 'flick' ? .9 : 0); base(n).look = 0; });
        const bx = crew.bolt.root.position.x; holo.visible = true; holo.position.set(bx, gh(bx, 0) + 2.55, 0); holo.rotation.y = t * .3; holoRing.scale.setScalar(1 + .06 * Math.sin(t * 4)); holoBall.material.uniforms.alpha.value = .92;
        const ph = d => holoBall.material.uniforms.sun.value.copy(d);
        if (id === 'game') {
          const q = lt < L(2) ? 0 : lt < L(4) ? 1 : lt < L(7) ? 2 : 3, qs = [0, L(2), L(4), L(7)][q]; holo.scale.setScalar(q ? 3.2 * pop1(cl((lt - qs) / .5)) : 2.2 * cl(lt / .6));
          ph(q === 2 ? V(1, 0, 0) : q === 3 ? V(.9, 0, -.45).normalize() : V(.05, .05, 1).normalize()); holo.rotation.y = 0;
          for (const n of row) listen(n, holo.position);
          const ans = [3, 5, 8].find(i => lt > E(i - (i === 8 ? 1 : 1)) && lt < L(i)); const ansLine = [3, 5, 8].find(i => during(i) || (lt > E(i) && lt < E(i) + .8));
          if (ansLine) for (const n of row) { base(n).cheer = 1; base(n).look = 0; }
          if (li === 0 || li === 1 || li === 10) { const [p, l] = med(crew.bolt, 0, 1.6, xin(li), .1); setCam(p, l.clone().add(V(0, .45, 0)), 40); if (li === 10) for (const n of row) base(n).cheer = 1; }
          else if (li === 6) { const [p, l] = med(crew.zoomi, 0, 1.15, xin(6)); setCam(p, l, 36); }
          else if (li === 9) { const [p, l] = med(crew.pip, 0, 1.2, xin(9)); setCam(p, l, 38); }
          else if ([2, 4, 7].includes(li) || ans) { setCam(V(bx + .4, 2.1, 5.2), V(bx, 2.35, 0), 38); }
          else setCam(V(0, 1.7, 7.6), V(0, 1.3, 0), 44);
          const pz = [3, 5, 8].map(i => [E(i - 1), L(i)]).find(([a, b]) => lt > a && lt < b); P.quiz = pz ? { left: pz[1] - lt, k: cl((lt - pz[0]) / .3) } : null;
          P.answer = ansLine ? { txt: { 3: 'FULL MOON!', 5: 'HALF MOON!', 8: 'CRESCENT MOON!' }[ansLine], k: cl((lt - L(ansLine)) / .3) * cl((E(ansLine) + .8 - lt) / .3) } : null;
        } else {
          const B = 4 * 60 / 116 / 4, beat = (lt - L(0)) / B; holo.scale.setScalar(2.6 * (1 + .04 * Math.sin(beat * Math.PI * 2)));
          const cur = [1, 2, 3, 4].filter(i => lt > L(i) - .2).pop() || 0; ph([V(.05, .05, 1), V(.05, .05, 1), V(1, 0, 0), V(.9, 0, -.45), V(.05, .05, 1)][cur].clone().normalize());
          for (const n of row) { const s = base(n); s.tilt = Math.sin(beat * Math.PI) * .12; if (lt > L(1) - .3) { s.cheer = n === 'bolt' ? 0 : .45; s.gest = { name: 'hug', w: .5 + .5 * Math.sin(beat * Math.PI * 2) }; } }
          if (li === 0) { const [p, l] = med(crew.zoomi, 0, 1.2, xin(0)); setCam(p, l, 36); base('zoomi').gest = { name: 'present', w: 1 }; }
          else { const u = (lt - L(1)) / (T - L(1)), a = -.35 + u * .7; setCam(V(Math.sin(a) * 7.6, 1.7 + .3 * Math.sin(u * 6), Math.cos(a) * 7.6), V(0, 1.35, 0), 44); }
          if (cur) { const l = ls[cur]; P.lyric = l.text; P.lyK = cl((lt - L(cur)) / D(cur)); P.lyA = cl((lt - L(cur) + .3) / .3) * cl((E(cur) + .6 - lt) / .3); }
        }
      }
    }
    else if (id === 'home') {
      const li = sp ? sp.i : -1, ext = lt < L(1) - .2 || (lt >= L(2) - .3 && lt < L(4) - .25);
      if (ext) { show([]); light('space'); meadow.visible = cabin.visible = false; space.visible = true; station.visible = fact.visible = false; bigMoon.visible = true; earth.visible = atmo.visible = false;
        rk.visible = true; rk.userData.flame.visible = true; rk.userData.flame.scale.set(1, 1.2 + .2 * Math.sin(t * 30), 1);
        const u = lt < L(1) ? lt / L(1) : (lt - L(2) + .3) / (L(4) - L(2)); rk.position.set(-7 + u * 14, 1.5 - u * .5, -6); rk.rotation.set(0, 0, -Math.PI / 2 - .1);
        if (lt < L(1)) setCam(V(-3 + u * 2, 2.2, 9), V(0, .5, -22), 40); else setCam(V(4 - u * 3, 1.2, 5), V(-1 + u * 2, 0, -22), 34); }
      else { show(seatOf); meadow.visible = space.visible = false; cabin.visible = true; light('cabin'); cabLight.intensity = 9; shake = .22;
        seatOf.forEach((n, i) => { const c = crew[n], z = -1.45 + Math.abs(seatX[i]) * .12 + .05; place(n, seatX[i], z, -seatX[i] * .12, n === 'pip' ? .42 : n === 'bolt' ? .33 : n === 'tumble' ? .14 : .2); const s = base(n); s.sit = c.legs.length ? 1 : 0; s.kick = .5; s.y += Math.abs(Math.sin(t * 6 + c.seed * 3)) * .03; c.root.position.y = s.y + (c.hover || 0); listen(n, V(0, 2.4, -3.2)); });
        if (li === 1) { base('kiko').look = Math.PI * .9; base('kiko').lean = .1; const [p, l] = med(crew.kiko, .3, 1.2, xin(1), .05); setCam(p, l, 38); }
        else if (li === 4) { const [p, l] = med(crew.tumble, -.1, 1.1, xin(4), .05); setCam(p, l.clone().add(V(0, .15, 0)), 38); base('tumble').gest = { name: 'hug', w: 1 }; }
        else if (li === 5) { const [p, l] = med(crew.pip, .1, 1.3, xin(5), .1); setCam(p, l, 38); laugh(['zoomi', 'kiko', 'bolt']); }
        else if (li === 6) { const [p, l] = med(crew.zoomi, .15, 1.2, xin(6), .05); setCam(p, l, 38); base('zoomi').point = cl((lt - L(6) - D(6) * .5) / .3); }
        else setCam(V(0, 1.75, 3.05), V(0, 1.2, -1.4), 44);
        buttons.forEach((b, i) => { b.material.emissiveIntensity = 1 + 2 * (Math.sin(t * (3 + i % 5) + i) > .2); });
        wcx.fillStyle = '#060a2a'; wcx.fillRect(0, 0, 512, 512); wcx.fillStyle = '#ffffff'; for (const [x0, y0] of winPts) wcx.fillRect(256 + x0 * 250, 256 + y0 * 250, 2, 2);
        wcx.fillStyle = '#2a3266'; wcx.beginPath(); wcx.arc(280, 250, 150, 0, 7); wcx.fill(); wcx.fillStyle = '#fff3d6'; wcx.beginPath(); wcx.arc(280, 250, 150, -Math.PI / 2, Math.PI / 2); wcx.fill(); winTex.needsUpdate = true; }
    }
    else if (id === 'finale') {
      show(['zoomi', 'kiko', 'tumble', 'bolt', 'pip', 'hoot']); light('space'); rk.visible = true; rk.position.set(4.4, .2, -1.4); rk.rotation.set(0, -.4, 0); rk.userData.flame.visible = false; drawScreen(t);
      place('kiko', -2.3, .5, .25); place('zoomi', -.85, .8, .1); place('pip', .35, 1.25, 0); place('tumble', 1.2, .4, -.15); place('bolt', 2.55, .7, -.3); place('hoot', -2.5, -2.1, .5, .55);
      for (const n of ['kiko', 'zoomi', 'pip', 'tumble', 'bolt', 'hoot']) listen(n, V(0, 1.2, 4));
      const li = sp ? sp.i : -1, last = ls.length - 1;
      if (lt < L(0) - .1) { const k = sm(lt / L(0)); setCam(lerpV(V(8, 6, 14), V(0, 1.8, 7.5), k), V(0, 1, 0), 40); }
      else if (li >= 0 && li < last && li !== 0) { const who = ls[li].who[0], [p, l] = med(crew[who], li % 2 ? .4 : -.4, who === 'tumble' ? 1.25 : 1.1, xin(li), .05); setCam(p, l.clone().add(V(0, crew[who].height * .12, 0)), 38); if (li === 3) laugh(['pip', 'kiko', 'zoomi', 'bolt']); }
      else if (li === 0) { const [p, l] = med(crew.hoot, .35, 1.25, xin(0)); setCam(p, l, 38); }
      else { const u = cl((lt - L(last)) / (T - L(last))), a = -.2 + u * .4; setCam(V(Math.sin(a) * 7.5, 1.8 + u * .6, Math.cos(a) * 7.5), V(0, 1.1, 0), 40); for (const n of ['zoomi', 'kiko', 'tumble', 'pip']) base(n).cheer = 1; base('bolt').wave = 1; base('hoot').brow = { up: 1 }; }
    }
    else if (id === 'fact') {
      show(['hoot']); light('space'); place('hoot', -.75, 3.3, .2, -.55); base('hoot').look = 0;
      const a = t * .35; fmoon.position.set(mini.position.x + Math.cos(a) * 1.9, mini.position.y + Math.sin(a) * .45, mini.position.z + Math.sin(a) * 1.9); fmoon.material.uniforms.sun.value.copy(sun.position); mini.material.uniforms.sun.value.copy(V(-1, .1, -.2).normalize());
      const u = lt / T; setCam(V(.6 - u * .5, 1.7, 7.6 - u * .6), V(-.2, 1.2, -2), 40);
      const rr = cl((lt - L(1) - .5) / .6);
      rays.forEach((s, i) => { const k = ((lt * .5 + i / rays.length) % 1); const a1 = sun.position, b1 = fmoon.position, c1 = mini.position; const seg = k < .6 ? lerpV(a1, b1, k / .6) : lerpV(b1, c1, (k - .6) / .4); s.position.copy(seg); s.material.opacity = rr * (1 - Math.abs(k - .6) * .3); s.visible = rr > 0; });
      P.factK = cl((lt - .2) / .5); P.factA = ls[1] ? cl((lt - L(1) - .4) / .5) : 0; P.factB = ls[1] ? cl((lt - (L(1) + ls[1].dur * .6)) / .5) : 0;
    }
    // poses
    const cur = sp && t >= sp.start - .2 && t < sp.start + sp.dur + .6 ? sp : null;
    for (const [n, c] of Object.entries(crew)) if (c.root.visible) { const s = base(n); s.talk = talk(n, t); s.mouth = mouthOf(n, t);
      if (cur && cur.emo && !s.brow) { const b = BROWS[cur.emo], mine = cur.who.includes(n), k = mine ? 1 : .45; s.brow = { up: (b.up || 0) * k, worry: (b.worry || 0) * k, asym: mine ? b.asym || 0 : 0 }; }
      if (cur && cur.gest && cur.who.includes(n) && !s.point && !s.gest) s.gest = { name: cur.gest, w: Math.min((t - cur.start + .2) / .35, (cur.start + cur.dur + .5 - t) / .4) };
      if (s.fall) s.cheer = 0; pose(c, t, s);
      if (s.lift && c.arms.length) { c.arms[0].rotation.set(0, 0, -2.75); c.arms[1].rotation.set(0, 0, 2.75); }
      if (s.wob) { c.body.rotation.z += Math.sin(t * 13) * .3; c.arms[0].rotation.z -= 1.2 + Math.sin(t * 17) * .5; c.arms[1].rotation.z += 1.2 + Math.sin(t * 15) * .5; }
      if (s.fall) { const f = sm(s.fall); c.body.rotation.x -= 1.25 * f; c.root.position.y -= .08 * f; c.headPivot.rotation.x += .35 * f; for (const A of c.arms) A.rotation.z *= 1 + .6 * f; for (const Lg of c.legs) Lg.rotation.x -= 1.1 * f; }
      if (s.plop) { const f = sm(s.plop); c.body.rotation.x += 1.35 * f; c.root.position.y -= .04 * f; for (const Lg of c.legs) Lg.rotation.x -= .9 * f; for (const A of c.arms) A.rotation.z *= 1 + .8 * f; }
      if (s.inhale) { const f = sm(s.inhale); c.body.scale.multiplyScalar(1 + .1 * f); c.headPivot.rotation.x -= .3 * f; c.body.rotation.x -= .12 * f; }
      if (s.blowing) { c.body.rotation.x += .18; c.headPivot.rotation.x += .1; c.mouth.scale.set(.55, .9, 1); }
    }
    for (const [n, c] of Object.entries(crew)) { const b = blobs[n]; b.visible = c.root.visible && (isMeadow || id === 'station' || id === 'theme'); if (!b.visible) continue; const gy = isMeadow ? gh(c.root.position.x, c.root.position.z) : 0, h = Math.max(0, c.root.position.y - gy); b.position.set(c.root.position.x, gy + .015, c.root.position.z); const k = 1 / (1 + h * 1.6); b.scale.setScalar(BW[n] * (1 + h * .5)); b.material.opacity = k; }
    fill.position.copy(camera.position).add(V(0, 2, 0));
    bokeh.uniforms.focus.value = focusD; bokeh.uniforms.aperture.value = closeUp ? .0035 : .0006; bokeh.uniforms.maxblur.value = closeUp ? .007 : .002;
    composer.render();
    const proj = v => { const p = v.clone().project(camera); return [(p.x * .5 + .5) * W, (-p.y * .5 + .5) * H, p.z < 1]; };
    return { li: (sp ? sp.i : -1), id, lt, T, title: TIMING.title, lamp: P.lamp && proj(P.lamp), ball: P.ball && proj(P.ball), demoLabels: P.demoLabels || 0, dot5: P.dot5 ?? -1, grow: P.grow ?? -1, factK: P.factK || 0, factA: P.factA || 0, factB: P.factB || 0, isFact: id === 'fact', quiz: P.quiz || null, answer: P.answer || null, lyric: P.lyric || '', lyK: P.lyK || 0, lyA: P.lyA || 0, themeK: P.themeK || 0, titleK: P.titleK || 0, night: P.night || 0, nightK: P.nightK || 0 };
  }
  return { renderAt, renderer };
}

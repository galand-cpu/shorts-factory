// Explainer engine shared by The Mind Lab (lab.js, whiteboard) and Tomorrow Explained (tmrw.js, cinematic).
// The skin file is loaded first and defines SK; kit.js is loaded after this file. Every frame is a pure function of t.
// Shapes are polylines, so every line can be drawn on (whiteboard) or traced with light (cinematic).
const EW=(STORY.size||[1080,1920])[0],EH=(STORY.size||[1080,1920])[1],PORT=EH>EW,TAU=Math.PI*2,LN=STORY.lines;
const BOX=PORT?{x:70,y:250,w:940,h:1010}:{x:150,y:120,w:1620,h:830};
const BX=BOX.x+BOX.w/2,BY=BOX.y+BOX.h/2,BS=Math.min(BOX.w,BOX.h);
const hsh=s=>{let h=7;for(const ch of String(s))h=(h*31+ch.charCodeAt(0))>>>0;return h};
const SEED=hsh(STORY.slug||'x');
const pick=(arr,n)=>arr[(SEED+n*7)%arr.length];

// ---------- polylines
function plen(p){let L=0;for(let i=1;i<p.length;i++)L+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);return L}
function ptrace(p,k){if(k<=0||!p||p.length<2)return false;const T=plen(p)*Math.min(1,k);let a=0;c.beginPath();c.moveTo(p[0][0],p[0][1]);
  for(let i=1;i<p.length;i++){const d=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);if(a+d>=T){const f=d?(T-a)/d:0;c.lineTo(lerp(p[i-1][0],p[i][0],f),lerp(p[i-1][1],p[i][1],f));return true}a+=d;c.lineTo(p[i][0],p[i][1])}return true}
function pfill(p){c.beginPath();p.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.closePath()}
const S={
  circ:(x,y,r,a0=-Math.PI/2,a1=a0+TAU,n=44)=>Array.from({length:n+1},(_,i)=>{const a=lerp(a0,a1,i/n);return[x+r*Math.cos(a),y+r*Math.sin(a)]}),
  ell:(x,y,rx,ry,a0=-Math.PI/2,a1=a0+TAU,n=44)=>Array.from({length:n+1},(_,i)=>{const a=lerp(a0,a1,i/n);return[x+rx*Math.cos(a),y+ry*Math.sin(a)]}),
  bez:(a,b,d,e,n=22)=>Array.from({length:n+1},(_,i)=>{const t=i/n,u=1-t;return[u*u*u*a[0]+3*u*u*t*b[0]+3*u*t*t*d[0]+t*t*t*e[0],u*u*u*a[1]+3*u*u*t*b[1]+3*u*t*t*d[1]+t*t*t*e[1]]}),
  rect:(x,y,w,h,r=0)=>{if(!r)return[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];const q=(cx,cy,a)=>S.circ(cx,cy,r,a,a+Math.PI/2,6);
    return[[x+r,y],[x+w-r,y],...q(x+w-r,y+r,-Math.PI/2),[x+w,y+h-r],...q(x+w-r,y+h-r,0),[x+r,y+h],...q(x+r,y+h-r,Math.PI/2),[x,y+r],...q(x+r,y+r,Math.PI),[x+r,y]]},
  poly:(...p)=>p,
  star:(x,y,r,n=5,ir=.45)=>{const o=[];for(let i=0;i<=n*2;i++){const a=-Math.PI/2+Math.PI*i/n,rr=i%2?r*ir:r;o.push([x+rr*Math.cos(a),y+rr*Math.sin(a)])}return o},
};
// ---------- icons: 100 x 100 boxes; each part [points, fill colour key or '', width factor]
const ICON={
  brain:()=>[[S.bez([18,60],[6,40],[20,12],[46,14]).concat(S.bez([46,14],[66,8],[92,22],[90,44]),S.bez([90,44],[92,56],[80,62],[68,62]),S.bez([68,62],[56,72],[34,74],[18,60])),'k'],[S.ell(74,67,13,9,0,TAU,24),'k'],[S.poly([60,68],[62,88]),''],
    [S.bez([28,30],[38,20],[52,32],[46,42]),''],[S.bez([56,20],[70,24],[64,38],[76,42]),''],[S.bez([24,50],[34,42],[44,58],[54,50]),''],[S.bez([48,42],[58,36],[66,54],[80,50]),'']],
  heart:()=>[[S.bez([50,86],[14,60],[8,30],[30,22]).concat(S.bez([30,22],[42,18],[50,30],[50,34]),S.bez([50,34],[50,30],[58,18],[70,22]),S.bez([70,22],[92,30],[86,60],[50,86])),'r']],
  phone:()=>[[S.rect(28,8,44,84,8),'d'],[S.rect(33,18,34,56,2),'s'],[S.circ(50,82,3,0,TAU,12),'']],
  clock:()=>[[S.circ(50,52,38),'w'],[S.poly([50,52],[50,28]),''],[S.poly([50,52],[66,60]),''],[S.poly([38,10],[62,10]),'']],
  coin:()=>[[S.circ(50,50,38),'y'],[S.bez([62,36],[54,28],[38,30],[40,42]).concat(S.bez([40,42],[42,52],[62,48],[60,60]),S.bez([60,60],[58,72],[42,72],[36,64])),''],[S.poly([50,22],[50,78]),'']],
  chat:()=>[[S.rect(10,16,80,54,14).concat([[34,70],[24,88],[48,70]]),'w'],[S.circ(32,43,4,0,TAU,10),''],[S.circ(50,43,4,0,TAU,10),''],[S.circ(68,43,4,0,TAU,10),'']],
  bulb:()=>[[S.bez([36,66],[22,52],[20,16],[50,14]).concat(S.bez([50,14],[80,16],[78,52],[64,66])),'y'],[S.poly([36,66],[64,66],[62,80],[38,80],[36,66]),'g'],[S.poly([42,88],[58,88]),'']],
  magnet:()=>[[S.poly([20,20],[20,56]).concat(S.circ(50,56,30,Math.PI,0,24),[[80,20]],[[66,20]],[[66,56]]).concat(S.circ(50,56,16,0,Math.PI,18).reverse().reverse()),''],[S.rect(20,14,14,16,0),'r'],[S.rect(66,14,14,16,0),'b']],
  shield:()=>[[S.poly([50,8],[84,20],[80,56]).concat(S.bez([80,56],[76,76],[60,86],[50,92]),S.bez([50,92],[40,86],[24,76],[20,56]),[[16,20],[50,8]]),'b'],[S.poly([36,50],[46,60],[66,38]),'']],
  scale:()=>[[S.poly([50,14],[50,86]),''],[S.poly([30,86],[70,86]),''],[S.poly([16,26],[84,26]),''],[S.poly([16,26],[6,54],[26,54],[16,26]),'y'],[S.poly([84,26],[74,54],[94,54],[84,26]),'y']],
  chart:()=>[[S.poly([12,88],[88,88]),''],[S.rect(18,56,16,32,2),'b'],[S.rect(42,38,16,50,2),'t'],[S.rect(66,18,16,70,2),'r']],
  eye:()=>[[S.bez([8,50],[30,20],[70,20],[92,50]).concat(S.bez([92,50],[70,80],[30,80],[8,50])),'w'],[S.circ(50,50,15),'b'],[S.circ(50,50,6,0,TAU,12),'d']],
  lock:()=>[[S.rect(22,44,56,46,6),'y'],[S.poly([34,44],[34,30]).concat(S.circ(50,30,16,Math.PI,TAU,16),[[66,44]]),''],[S.circ(50,64,5,0,TAU,12),'']],
  house:()=>[[S.poly([12,48],[50,14],[88,48]),''],[S.rect(22,44,56,46,0),'w'],[S.rect(42,62,16,28,0),'r']],
  person:()=>[[S.circ(50,30,16),'s'],[S.bez([20,92],[20,56],[80,56],[80,92]),'b']],
  people:()=>[[S.circ(32,34,13),'s'],[S.bez([10,86],[10,56],[54,56],[54,86]),'t'],[S.circ(68,34,13),'s'],[S.bez([46,86],[46,56],[90,56],[90,86]),'r']],
  star:()=>[[S.star(50,52,40),'y']],
  check:()=>[[S.circ(50,50,40),'t'],[S.poly([30,52],[44,66],[72,36]),'']],
  cross:()=>[[S.circ(50,50,40),'r'],[S.poly([34,34],[66,66]),''],[S.poly([66,34],[34,66]),'']],
  bolt:()=>[[S.poly([58,6],[22,56],[48,56],[40,94],[78,40],[52,40],[58,6]),'y']],
  moon:()=>[[S.circ(50,50,38,-2.3,2.3,30).concat(S.circ(64,44,30,1.9,-1.9,30)),'y']],
  sun:()=>[[S.circ(50,50,20),'y'],...Array.from({length:8},(_,i)=>{const a=i*TAU/8;return[S.poly([50+30*Math.cos(a),50+30*Math.sin(a)],[50+42*Math.cos(a),50+42*Math.sin(a)]),'']})],
  cup:()=>[[S.poly([20,30],[70,30],[64,84],[26,84],[20,30]),'w'],[S.circ(72,52,12,-1.6,1.6,14),''],[S.bez([36,22],[30,14],[42,10],[38,2]),''],[S.bez([52,22],[46,14],[58,10],[54,2]),'']],
  book:()=>[[S.poly([50,24],[50,86]),''],[S.poly([50,24]).concat(S.bez([50,24],[38,16],[20,16],[10,20]),[[10,80]],S.bez([10,80],[24,76],[40,78],[50,86])),'b'],[S.poly([50,24]).concat(S.bez([50,24],[62,16],[80,16],[90,20]),[[90,80]],S.bez([90,80],[76,76],[60,78],[50,86])),'w']],
  target:()=>[[S.circ(50,50,40),'w'],[S.circ(50,50,26),'r'],[S.circ(50,50,10),'w'],[S.poly([50,50],[88,12]),'']],
  hourglass:()=>[[S.poly([24,10],[76,10]),''],[S.poly([24,90],[76,90]),''],[S.poly([30,10],[50,50],[30,90]),''],[S.poly([70,10],[50,50],[70,90]),''],[S.poly([38,80],[62,80],[50,64],[38,80]),'y']],
  mask:()=>[[S.bez([14,20],[14,70],[44,84],[48,60]).concat(S.bez([48,60],[50,40],[40,22],[14,20])),'y'],[S.bez([86,30],[86,80],[56,94],[52,70]).concat(S.bez([52,70],[50,50],[60,32],[86,30])),'b']],
  fire:()=>[[S.bez([50,92],[16,90],[18,50],[36,30]).concat(S.bez([36,30],[38,44],[46,46],[48,40]),S.bez([48,40],[44,24],[54,12],[60,6]),S.bez([60,6],[62,30],[90,46],[78,74]),S.bez([78,74],[72,88],[62,92],[50,92])),'r']],
  cloud:()=>[[S.bez([22,70],[4,70],[6,44],[24,46]).concat(S.bez([24,46],[22,24],[50,18],[56,34]),S.bez([56,34],[66,20],[90,30],[82,48]),S.bez([82,48],[98,52],[94,72],[76,70]),[[22,70]]),'w']],
  dumbbell:()=>[[S.poly([26,50],[74,50]),''],[S.rect(12,30,14,40,3),'d'],[S.rect(74,30,14,40,3),'d']],
  calendar:()=>[[S.rect(12,18,76,70,6),'w'],[S.poly([12,36],[88,36]),''],[S.poly([30,10],[30,26]),''],[S.poly([70,10],[70,26]),''],[S.rect(28,48,14,12,1),'r']],
  mail:()=>[[S.rect(10,24,80,54,4),'w'],[S.poly([10,26],[50,56],[90,26]),'']],
  question:()=>[[S.bez([30,34],[30,6],[72,6],[70,32]).concat(S.bez([70,32],[68,46],[50,46],[50,62])),''],[S.circ(50,80,4,0,TAU,10),'d']],
  arrow:()=>[[S.poly([12,50],[84,50]),''],[S.poly([64,30],[86,50],[64,70]),'']],
  gift:()=>[[S.rect(16,40,68,48,2),'r'],[S.rect(12,28,76,14,2),'y'],[S.poly([50,28],[50,88]),''],[S.bez([50,28],[34,8],[22,26],[50,28]),''],[S.bez([50,28],[66,8],[78,26],[50,28]),'']],
  // future and technology
  robot:()=>[[S.rect(22,26,56,46,10),'w'],[S.rect(30,38,40,16,6),'b'],[S.poly([50,26],[50,12]),''],[S.circ(50,9,4,0,TAU,10),'r'],[S.poly([36,64],[64,64]),''],[S.poly([22,48],[12,48]),''],[S.poly([78,48],[88,48]),'']],
  chip:()=>[[S.rect(26,26,48,48,4),'d'],[S.rect(38,38,24,24,2),'b'],...[34,46,54,66].flatMap(v=>[[S.poly([v,26],[v,14]),''],[S.poly([v,74],[v,86]),''],[S.poly([26,v],[14,v]),''],[S.poly([74,v],[86,v]),'']])],
  city:()=>[[S.poly([8,90],[92,90]),''],[S.rect(12,40,18,50,0),'b'],[S.rect(34,18,16,72,0),'t'],[S.rect(54,32,14,58,0),'b'],[S.rect(72,50,16,40,0),'t'],[S.poly([42,18],[42,6]),'']],
  car:()=>[[S.poly([8,64],[14,46],[30,44],[40,30],[66,30],[78,44],[92,48],[92,64],[8,64]),'r'],[S.circ(28,66,9),'d'],[S.circ(74,66,9),'d']],
  drone:()=>[[S.rect(36,42,28,16,4),'d'],[S.poly([36,46],[18,34]),''],[S.poly([64,46],[82,34]),''],[S.ell(18,30,14,4),'b'],[S.ell(82,30,14,4),'b'],[S.poly([50,58],[50,70]),''],[S.rect(42,70,16,12,2),'y']],
  rocket:()=>[[S.bez([50,6],[70,20],[70,50],[64,70]).concat([[36,70]],S.bez([36,70],[30,50],[30,20],[50,6])),'w'],[S.circ(50,36,8),'b'],[S.poly([36,58],[24,78],[38,72]),'r'],[S.poly([64,58],[76,78],[62,72]),'r'],[S.poly([44,72],[50,94],[56,72]),'y']],
  globe:()=>[[S.circ(50,50,40),'b'],[S.ell(50,50,16,40),''],[S.poly([10,50],[90,50]),''],[S.ell(50,30,34,3,0,TAU),''],[S.ell(50,70,34,3,0,TAU),'']],
  gear:()=>{const o=[];for(let i=0;i<=48;i++){const a=i*TAU/48,r=(Math.floor(i/3)%2)?40:30;o.push([50+r*Math.cos(a),50+r*Math.sin(a)])}return[[o,'d'],[S.circ(50,50,12),'w']]},
  battery:()=>[[S.rect(10,30,74,40,6),'w'],[S.rect(84,42,8,16,2),'d'],[S.rect(16,36,40,28,2),'t']],
  dna:()=>[[Array.from({length:31},(_,i)=>[30+20*Math.sin(i/30*TAU*1.5),6+i*88/30]),''],[Array.from({length:31},(_,i)=>[70-20*Math.sin(i/30*TAU*1.5),6+i*88/30]),''],...[18,36,54,72].map(y=>[S.poly([36,y+6],[64,y+6]),''])],
  wifi:()=>[[S.circ(50,78,6,0,TAU,12),'d'],[S.circ(50,78,22,-2.4,-.74,16),''],[S.circ(50,78,40,-2.4,-.74,22),''],[S.circ(50,78,58,-2.3,-.84,26),'']],
  plane:()=>[[S.poly([8,54],[60,46],[78,20],[88,20],[80,46],[94,46]).concat([[94,56],[80,56],[88,82],[78,82],[60,56],[8,54]]),'w']],
  satellite:()=>[[S.rect(40,40,20,20,2),'d'],[S.rect(6,42,30,16,0),'b'],[S.rect(64,42,30,16,0),'b'],[S.poly([50,40],[50,22]),''],[S.circ(50,16,6,0,TAU,12),'y']],
  solar:()=>[[S.poly([10,70],[30,30],[90,30],[70,70],[10,70]),'b'],[S.poly([20,50],[80,50]),''],[S.poly([50,30],[40,70]),''],[S.poly([40,70],[40,90]),'']],
  atom:()=>[[S.circ(50,50,7,0,TAU,12),'r'],[S.ell(50,50,40,14),''],[S.ell(50,50,40,14).map(([x,y])=>[50+(x-50)*.5-(y-50)*.866,50+(x-50)*.866+(y-50)*.5]),''],[S.ell(50,50,40,14).map(([x,y])=>[50+(x-50)*.5+(y-50)*.866,50-(x-50)*.866+(y-50)*.5]),'']],
  vr:()=>[[S.rect(10,32,80,38,14),'d'],[S.ell(32,51,12,9),'b'],[S.ell(68,51,12,9),'b'],[S.poly([10,44],[2,40]),''],[S.poly([90,44],[98,40]),'']],
  arm:()=>[[S.rect(18,80,34,12,2),'d'],[S.poly([34,80],[40,48],[70,30]),''],[S.circ(40,48,6,0,TAU,12),'y'],[S.poly([70,30],[84,22]),''],[S.poly([70,30],[82,40]),'']],
  search:()=>[[S.circ(42,42,26),'w'],[S.poly([60,60],[86,86]),'']],
  warning:()=>[[S.poly([50,10],[92,86],[8,86],[50,10]),'y'],[S.poly([50,36],[50,62]),''],[S.circ(50,74,3,0,TAU,10),'d']],
  leaf:()=>[[S.bez([20,82],[14,40],[50,14],[86,14]).concat(S.bez([86,14],[86,50],[60,86],[20,82])),'t'],[S.poly([20,82],[62,38]),'']],
  water:()=>[[S.bez([50,8],[30,40],[22,56],[30,74]).concat(S.bez([30,74],[40,92],[60,92],[70,74]),S.bez([70,74],[78,56],[70,40],[50,8])),'b']],
  hand:()=>[[S.poly([30,92],[26,54],[16,40],[22,34],[34,46],[34,14],[42,14],[44,40],[46,8],[54,8],[56,40],[58,12],[66,12],[66,42],[70,20],[78,20],[76,60],[66,92]),'s']],
  server:()=>[[S.rect(20,10,60,24,3),'d'],[S.rect(20,38,60,24,3),'d'],[S.rect(20,66,60,24,3),'d'],[S.circ(30,22,3,0,TAU,8),'t'],[S.circ(30,50,3,0,TAU,8),'t'],[S.circ(30,78,3,0,TAU,8),'t']],
  money:()=>[[S.rect(8,26,84,48,4),'t'],[S.circ(50,50,12),''],[S.circ(18,36,3,0,TAU,8),''],[S.circ(82,64,3,0,TAU,8),'']],
  // plastics (CanPolymer search mode, 2026-12-23)
  pellets:()=>[[S.ell(30,62,11,8,0,TAU,18),'y'],[S.ell(52,70,11,8,0,TAU,18),'t'],[S.ell(72,58,11,8,0,TAU,18),'b'],[S.ell(42,44,11,8,0,TAU,18),'w'],[S.ell(64,38,11,8,0,TAU,18),'y'],[S.ell(50,24,10,7,0,TAU,18),'t']],
  bag:()=>[[S.rect(22,12,56,78,6),'w'],[S.poly([22,26],[78,26]),''],[S.rect(32,42,36,26,2),'y'],[S.poly([38,52],[62,52]),''],[S.poly([38,60],[56,60]),'']],
  molder:()=>[[S.poly([12,26],[34,26],[27,44],[19,44],[12,26]),'y'],[S.rect(16,44,54,16,3),'d'],[S.poly([70,52],[78,52]),''],[S.rect(76,30,16,46,2),'b'],[S.poly([8,86],[94,86]),''],[S.poly([22,60],[22,86]),''],[S.poly([66,60],[66,86]),'']],
  bottle:()=>[[S.poly([42,8],[58,8],[58,22]).concat(S.bez([58,22],[72,28],[74,38],[74,46]),[[74,90],[26,90],[26,46]],S.bez([26,46],[26,38],[28,28],[42,22]),[[42,8]]),'b'],[S.rect(30,54,40,20,2),'y']],
  cap:()=>[[S.rect(24,30,52,42,8),'r'],[S.poly([34,38],[34,64]),''],[S.poly([44,38],[44,64]),''],[S.poly([56,38],[56,64]),''],[S.poly([66,38],[66,64]),'']],
  film:()=>[[S.circ(28,40,20),'w'],[S.circ(28,40,6,0,TAU,12),''],[S.poly([28,60],[90,72],[90,90],[20,78]),'b']],
  pipe:()=>[[S.ell(22,50,10,22,0,TAU,24),'w'],[S.poly([22,28],[80,28]),''],[S.poly([22,72],[80,72]),''],[S.ell(80,50,10,22,-Math.PI/2,Math.PI/2,16),'d']],
  truck:()=>[[S.rect(6,30,56,40,3),'w'],[S.poly([62,42],[82,42],[94,56],[94,70],[62,70],[62,42]),'y'],[S.circ(24,76,8),'d'],[S.circ(78,76,8),'d']],
  thermo:()=>[[S.rect(42,8,16,62,8),'w'],[S.circ(50,78,13),'r'],[S.poly([50,70],[50,28]),''],[S.poly([60,24],[68,24]),''],[S.poly([60,38],[68,38]),''],[S.poly([60,52],[68,52]),'']],
  certificate:()=>[[S.rect(20,8,60,84,4),'w'],[S.poly([30,24],[70,24]),''],[S.poly([30,36],[70,36]),''],[S.poly([30,48],[60,48]),''],[S.circ(62,72,11),'y'],[S.poly([56,72],[61,77],[69,67]),'']],
};
const ICONS=Object.keys(ICON);
const icn=n=>ICON[n]?n:ICON[String(n||'').toLowerCase().trim()]?String(n).toLowerCase().trim():'star';
// draw an icon centred at x,y, size px across; k 0..1 = how much is drawn
function icon(n,x,y,size,k,o={}){const parts=ICON[icn(n)](),N=parts.length;hold(()=>{c.translate(x,y);c.scale(size/100,size/100);c.translate(-50,-50);
  parts.forEach(([p,f,w],j)=>{const kj=cl(k*N*1.15-j*1.0);if(kj<=0)return;const q=SK.wob?SK.wob(p,j+(o.seed||0)):p;
    if(f&&kj>.7){c.globalAlpha=(o.a??1)*SK.fillA*cl((kj-.7)/.3);pfill(q);c.fillStyle=SK.col(f);c.fill();c.globalAlpha=o.a??1}
    SK.ink(q,kj,o.line||SK.inkC,(w||1)*SK.lw*100/size*(o.lw||1),o)})})}

// ---------- text
function fit(str,font,max){c.font=font;const w=String(str).split(/\s+/);const out=[];let cur='';for(const x of w){const t=cur?cur+' '+x:x;if(c.measureText(t).width>max&&cur){out.push(cur);cur=x}else cur=t}if(cur)out.push(cur);return out}
function para(str,x,y,size,col,k,o={}){const f=`${o.w||SK.hw} ${size}px ${o.f||SK.head}`,max=o.max||BOX.w*.9,L=fit(SK.caps&&!o.nocaps?String(str).toUpperCase():str,f,max),lh=size*(o.lh||1.12);
  const y0=y-(L.length-1)*lh/2;L.forEach((s,i)=>SK.write(s,x,y0+i*lh,size,col,cl(k*L.length-i),{...o,font:f}));return L.length*lh}
// ---------- per-line helpers
const lt=i=>LINES[i],dur=i=>(i+1<LINES.length?LINES[i+1].s:LINES[i].s+LINES[i].d+1)-LINES[i].s;
const items=l=>(l.items||[]).map(String);
function label(s,x,y,size,max,o={}){const f=`${SK.bw} ${size}px ${SK.body}`,L=fit(s,f,max).slice(0,2);if(fit(s,f,max).length>2)L[1]+='…';const lh=size*1.1;
  L.forEach((q,n)=>SK.write(q,x,y+(n-(L.length-1)/2)*lh,size,o.col||SK.inkC,cl((o.k??1)*L.length-n),{font:f,align:o.align||'center',max}))}
const pair=s=>{const [a,b]=String(s).split('|');return b===undefined?['',a.trim()]:[a.trim(),b.trim()]};
const num=s=>{const m=String(s).match(/-?[\d,.]+/);return m?parseFloat(m[0].replace(/,/g,'')):NaN};
// ---------- views (k = seconds since the line started, l = the line, i = index, D = its length)
const VIEW={
  title(k,l,i,D){const it=items(l),hasI=it[1]&&ICON[icn(it[1])]&&it[1];const y=hasI?BY-BS*.2:BY;para(it[0]||l.text,BX,y,PORT?104:118,SK.inkC,cl(k/.7),{max:BOX.w*.92});
    if(hasI)icon(it[1],BX,BY+BS*.2,BS*.36,cl((k-.35)/1.1));SK.underline&&SK.underline(BX,y+(PORT?120:110),BOX.w*.5,cl((k-.5)/.5))},
  icon(k,l,i,D){const it=items(l),sz=BS*.62;SK.halo&&SK.halo(BX,BY-BS*.06,sz*.7,k);icon(it[0]||'star',BX,BY-BS*.06,sz*(1+.03*Math.sin(k*2)),cl(k/1.2));
    if(it[1])para(it[1],BX,BY+BS*.38,PORT?70:64,SK.accC,cl((k-.6)/.5),{max:BOX.w*.9})},
  question(k,l,i,D){const it=items(l);SK.qmarks&&SK.qmarks(k);para(it[0]||l.text,BX,BY,PORT?92:96,SK.inkC,cl(k/1),{max:BOX.w*.86})},
  person(k,l,i,D){const it=items(l),mood=it[0]||'calm',bub=it[1]||'',ic=it[2]&&ICON[icn(it[2])]?it[2]:'';const x=bub||ic?BX-(PORT?150:330):BX,y=BY+BS*.07,s=BS/(PORT?790:720);
    SK.person(x,y,s,mood,k,i);if(bub||ic){const bx=PORT?BX+150:BX+300,by=BY-BS*.24;SK.bubble(bx,by,PORT?440:620,PORT?300:300,x+60*s,y-170*s,cl(k/.5));
      if(ic)icon(ic,bx,by,PORT?170:180,cl((k-.4)/.9));else para(bub,bx,by,PORT?54:58,SK.inkC,cl((k-.35)/.6),{max:PORT?380:540,w:SK.bw,f:SK.body,nocaps:1})}},
  two(k,l,i,D){const it=items(l),s=BS/(PORT?900:800),gap=PORT?230:420;SK.person(BX-gap,BY+BS*.14,s,it[0]||'calm',k,i,{flip:1});SK.person(BX+gap,BY+BS*.14,s,it[1]||'calm',k,i+5,{flip:-1});
    [[it[2],BX-(PORT?225:gap*.55),-1],[it[3],BX+(PORT?225:gap*.55),1]].forEach(([t,x,d],n)=>{if(!t)return;const kk=cl((k-.3-n*.9)/.45),by=BY-BS*.34+n*(PORT?170:0);SK.bubble(x,by,PORT?420:520,PORT?170:220,x-d*30,BY-BS*.05,kk);para(t,x,by,PORT?44:50,SK.inkC,kk,{max:PORT?370:460,w:SK.bw,f:SK.body,nocaps:1})})},
  versus(k,l,i,D){const it=items(l).slice(0,2).map(pair),vert=PORT&&(SEED+i)%2;it.forEach(([ic,lab],n)=>{const kk=cl((k-n*.45)/.8),x=vert?BX:BX+(n?1:-1)*BOX.w*.25,y=vert?BY+(n?1:-1)*BS*.25:BY-BS*.04,w=vert?BOX.w*.8:BOX.w*.44,h=vert?BS*.42:BS*.72;
      SK.panel(x-w/2,y-h/2,w,h,kk,n);if(ic)icon(ic,vert?x-w*.25:x,vert?y:y-h*.14,Math.min(w,h)*(vert?.5:.42),kk);label(lab,vert?x+w*.18:x,vert?y:y+h*.3,PORT?50:54,vert?w*.5:w*.86,{k:cl(kk*1.4-.3)})});
    SK.vs(BX,BY-(vert?0:BS*.04),cl((k-.6)/.4))},
  list(k,l,i,D){const it=items(l).slice(0,4).map(pair),n=it.length,gap=Math.min(BS*.24,BOX.h*.86/n),y0=BY-gap*(n-1)/2,step=Math.max(.5,D*.6/n);
    it.forEach(([ic,txt],j)=>{const kk=cl((k-.15-j*step)/.5),y=y0+j*gap;if(kk<=0)return;SK.bullet(BOX.x+BOX.w*.1,y,gap*.36,kk,j);if(ic)icon(ic,BOX.x+BOX.w*.1,y,gap*.5,kk,{seed:j});
      label(txt,BOX.x+BOX.w*.22,y,PORT?50:54,BOX.w*.74,{k:kk,align:'left'})})},
  stat(k,l,i,D){const it=items(l),raw=it[0]||'',v=num(raw),kk=io(cl(k/1.4)),pre=raw.match(/^[^\d-]*/)[0],suf=raw.replace(/^[^\d-]*-?[\d,.]+/,''),dec=(String(raw).split('.')[1]||'').replace(/\D/g,'').length;
    const year=/^\D*(1[5-9]|20|21)\d\d(s)?\b/.test(raw)&&v>=1500&&v<=2199,shown=isNaN(v)||year?raw:pre+(v*kk).toLocaleString('en-US',{minimumFractionDigits:dec,maximumFractionDigits:dec})+suf,ring=/%/.test(raw)&&v<=100&&(SEED+i)%2;
    if(ring){SK.ring(BX,BY-BS*.08,BS*.3,v/100*kk,k)}else SK.halo&&SK.halo(BX,BY-BS*.08,BS*.34,k);
    SK.big(shown,BX,BY-BS*.08,ring?(PORT?150:150):(PORT?230:230),cl(k/.3));if(it[1])para(it[1],BX,BY+BS*(ring?.32:.26),PORT?56:58,SK.inkC,cl((k-.8)/.5),{max:BOX.w*.86,w:SK.bw,f:SK.body,nocaps:!SK.caps})},
  chart(k,l,i,D){const it=items(l).slice(0,4).map(s=>{const[a,b]=String(s).split('|');return[a.trim(),num(b),String(b||'').trim()]}),n=it.length,mx=Math.max(...it.map(x=>x[1]||0),1),bw=BOX.w*.7/n,base=BY+BS*.32,hmax=BS*.6;
    SK.ink([[BOX.x+BOX.w*.08,base],[BOX.x+BOX.w*.92,base]],cl(k/.4),SK.inkC,5);
    it.forEach(([lab,v,raw],j)=>{const x=BOX.x+BOX.w*.15+bw*(j+.5),kk=out(cl((k-.3-j*.25)/.9)),h=hmax*(v||0)/mx*kk;SK.bar(x-bw*.32,base-h,bw*.64,h,j);
      if(kk>.6)SK.write(raw.replace(/^[^\d-]+/,'')?raw:String(v),x,base-h-40,PORT?50:52,SK.inkC,cl((kk-.6)/.4),{font:`${SK.hw} ${PORT?50:52}px ${SK.head}`});
      label(lab,x,base+60,PORT?40:42,bw*.95,{k:cl((k-.2-j*.25)/.5)})})},
  steps(k,l,i,D){const it=items(l).slice(0,4).map(pair),n=it.length,vert=PORT,step=Math.max(.45,D*.55/n);
    it.forEach(([ic,lab],j)=>{const f=n>1?j/(n-1):.5,x=vert?BOX.x+BOX.w*.2:BOX.x+BOX.w*(.12+.76*f),y=vert?BOX.y+BOX.h*(.1+.8*f):BY,kk=cl((k-.1-j*step)/.5),r=vert?BS*.11:BS*.15;
      if(j){const pf=n>1?(j-1)/(n-1):0,px=vert?BOX.x+BOX.w*.2:BOX.x+BOX.w*(.12+.76*pf),py=vert?BOX.y+BOX.h*(.1+.8*pf):BY;SK.arrow(vert?[px,py+r*1.15]:[px+r*1.15,py],vert?[x,y-r*1.15]:[x-r*1.15,y],kk)}
      SK.node(x,y,r,kk,j);if(ic)icon(ic,x,y,r*1.2,kk,{seed:j});label(lab,vert?x+r*1.4:x,vert?y:y+r*1.7,PORT?46:46,vert?BOX.w*.62:BOX.w/n*.95,{k:cl(kk*1.3-.2),align:vert?'left':'center'})})},
  scale(k,l,i,D){const it=items(l),heavy=/right/i.test(it[2]||'')?1:/left/i.test(it[2]||'')?-1:0,tilt=.22*heavy*io(cl((k-.6)/1.2)),cx=BX,cy=BY-BS*.18,arm=BOX.w*.34;
    SK.ink([[cx,cy],[cx,BY+BS*.36]],cl(k/.4),SK.inkC,7);SK.ink([[cx-120,BY+BS*.36],[cx+120,BY+BS*.36]],cl(k/.4),SK.inkC,7);
    const ex=Math.cos(tilt)*arm,ey=Math.sin(tilt)*arm;SK.ink([[cx-ex,cy-ey],[cx+ex,cy+ey]],cl((k-.2)/.4),SK.inkC,7);
    [[-1,it[0]],[1,it[1]]].forEach(([d,lab])=>{const px=cx+d*ex,py=cy+d*ey,kk=cl((k-.4)/.5);SK.ink([[px,py],[px-80,py+150]],kk,SK.inkC,4);SK.ink([[px,py],[px+80,py+150]],kk,SK.inkC,4);
      SK.pan(px,py+150,kk,d);para(lab||'',px,py+240,PORT?44:48,SK.inkC,cl((k-.6)/.5),{max:PORT?380:520,w:SK.bw,f:SK.body,nocaps:!SK.caps})})},
  timeline(k,l,i,D){const it=items(l).slice(0,4).map(s=>{let[a,b]=String(s).split('|');a=a.trim();b=(b||'').trim();if(!b||a.length>9){b=b?a+' '+b:a;a=''}return[a,b]}),n=it.length,vert=PORT,step=Math.max(.45,D*.55/n);
    const A=vert?[BX-BOX.w*.25,BOX.y+BOX.h*.06]:[BOX.x+BOX.w*.06,BY],B=vert?[BX-BOX.w*.25,BOX.y+BOX.h*.94]:[BOX.x+BOX.w*.94,BY];SK.ink([A,B],cl(k/.6),SK.inkC,6);
    it.forEach(([yr,lab],j)=>{const f=(j+.5)/n,x=lerp(A[0],B[0],f),y=lerp(A[1],B[1],f),kk=cl((k-.3-j*step)/.5);SK.dot(x,y,kk,j);
      SK.write(yr,vert?x-40:x,vert?y:y-80,PORT?56:60,SK.accC,kk,{font:`${SK.hw} ${PORT?56:60}px ${SK.head}`,align:vert?'right':'center'});
      label(lab,vert?x+50:x,vert?y:y+90,PORT?46:46,vert?BOX.w*.6:BOX.w/n*.95,{k:cl(kk*1.3-.2),align:vert?'left':'center'})})},
  end(k,l,i,D){SK.endcard(k)},
};
// skin views (brain, city, robot, network, globe ...) join the shared ones
Object.assign(VIEW,SK.views||{});
const drawn=(t,i)=>{SK.bg(t,i);const l=LN[i],k=Math.max(0,t-LINES[i].s+.1);(VIEW[l.view]||VIEW.title)(k,l,i,dur(i))};

// ---------- captions (Shorts only): a few words at a time, the spoken word marked
function words(i){const l=LINES[i],w=String(l.say).split(/\s+/),tot=w.reduce((a,x)=>a+x.length+1,0);let a=0;return w.map(x=>{const s=l.s+l.d*a/tot;a+=x.length+1;return{w:x,s,e:l.s+l.d*a/tot}})}
function captions(t){if(!PORT||STORY.captions===false)return;const i=idx(t),l=LINES[i];if(t<l.s-.05||t>l.s+l.d+.3)return;const W_=words(i),n=W_.length,per=n<=7?n:Math.ceil(n/Math.ceil(n/5));
  let j=W_.findIndex(x=>t<x.e);if(j<0)j=n-1;const g=Math.floor(j/per),chunk=W_.slice(g*per,g*per+per);SK.caption(chunk,j-g*per,t,1360)}
// ---------- chapter cards (long videos)
function chapter(t){if(PORT)return;const i=idx(t);let j=i;while(j>0&&!LN[j].chapter)j--;const l=LN[j];if(!l||!l.chapter)return;const k=t-LINES[j].s+.1;if(k<0||k>3.2)return;
  SK.chapter(l.chapter,(LN.slice(0,j+1).filter(x=>x.chapter).length),cl(k/.5)*(1-cl((k-2.7)/.5)))}
// ---------- the frame
function scene(t){const i=idx(t),u=t-(LINES[i].s-.1),pl=CINE.plan(i),tr=pl?pl.tr:'cut',L=CINE.len(tr),draw=(t,j)=>CINE.shoot(t,j,()=>drawn(t,j));
  c.fillStyle=SK.bgC;c.fillRect(0,0,W,H);
  if(i>0&&L&&u<L){const q=u/L,e=q<.5?4*q*q*q:1-Math.pow(2-2*q,3)/2;
    if(tr=='slide'){const s=i%2?1:-1;[[i-1,-s*W*e],[i,s*W*(1-e)]].forEach(([j,o])=>hold(()=>{c.translate(o,0);c.beginPath();c.rect(0,0,W,H);c.clip();draw(t,j)}))}
    else if(tr=='zoom'){const first=q<.5,kk=first?q/.5:(q-.5)/.5,z=first?lerp(1,1.6,kk*kk):lerp(.8,1,out(kk));hold(()=>{c.translate(W/2,H*.42);c.scale(z,z);c.translate(-W/2,-H*.42);draw(t,first?i-1:i)});
      c.globalAlpha=first?kk*kk:Math.pow(1-kk,2);c.fillStyle=SK.bgC;c.fillRect(0,0,W,H);c.globalAlpha=1}
    else CINE.mix(tr,q,()=>draw(t,i-1),()=>draw(t,i),i)}
  else draw(t,i);
  CINE.fx(t,i,u);SK.over&&SK.over(t,i);chapter(t);captions(t);SK.handle(t);CINE.grain(t)}

// Shared drawing kit: everything is a pure function of time t, so every render is identical.
const W=1080,H=1920,cv=document.getElementById('cv'),c=cv.getContext('2d');
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)), lerp=(a,b,k)=>a+(b-a)*k;
const seg=(t,a,d)=>cl((t-a)/d), out=k=>1-Math.pow(1-k,3), back=k=>{const s=1.9;k-=1;return k*k*((s+1)*k+s)+1}, io=k=>k*k*(3-2*k);
const rnd=n=>{const x=Math.sin(n*127.1+311.7)*43758.5453;return x-Math.floor(x)};
const boil=(t,n,a)=>(rnd(Math.floor(t*12)*7+n)-.5)*a;
const hold=(f)=>{c.save();f();c.restore()};
function at(x,y,s,r,f){hold(()=>{c.translate(x,y);c.rotate(r||0);Array.isArray(s)?c.scale(s[0],s[1]):c.scale(s,s);f()})}
function fill(col){c.fillStyle=col;c.fill()}
function line(col,w){c.strokeStyle=col;c.lineWidth=w;c.lineCap=c.lineJoin='round';c.stroke()}
function rr(x,y,w,h,r,col,st,sw){c.beginPath();c.roundRect(x,y,w,h,r);if(col)fill(col);if(st)line(st,sw||8)}
function el(x,y,a,b,col,st,sw){c.beginPath();c.ellipse(x,y,a,b,0,0,7);if(col)fill(col);if(st)line(st,sw||8)}
function path(pts,col,st,sw,close=true){c.beginPath();pts.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));if(close)c.closePath();if(col)fill(col);if(st)line(st,sw||8)}
function curve(pts,st,sw){c.beginPath();c.moveTo(...pts[0]);pts.length==3?c.quadraticCurveTo(...pts[1],...pts[2]):c.bezierCurveTo(...pts[1],...pts[2],...pts[3]);line(st,sw)}
function txt(s,x,y,size,col,o={}){c.font=`${o.w||700} ${size}px ${o.f||'Oswald'}`;c.textAlign=o.a||'center';c.textBaseline='middle';
  if(o.max){const m=c.measureText(s).width;if(m>o.max){size*=o.max/m;c.font=`${o.w||700} ${size}px ${o.f||'Oswald'}`}}
  if(o.st){c.strokeStyle=o.st;c.lineWidth=o.sw||14;c.lineJoin='round';c.strokeText(s,x,y)}
  c.fillStyle=col;c.fillText(s,x,y)}
const idx=t=>{let i=0;LINES.forEach((l,k)=>{if(t>=l.s-.1)i=k});return i};
const said=(t,who)=>LINES.some(l=>l.who==who&&t>=l.s&&t<l.s+l.d);
const mouth=(t,who)=>said(t,who)?.25+.75*Math.abs(Math.sin(t*19)*Math.cos(t*7.3)):0;
const blink=(t,n)=>((t+n*1.37)%3.1)<.11?.08:1;
function eyes(t,n,r,gap,o={}){const b=blink(t,n)*(o.open??1),[lx,ly]=o.look||[0,0],ink=o.ink||'#1b1630',pu=o.pupil||.42;
  for(const s of[-1,1]){el(s*gap,0,r,r*1.15*b,'#fff',ink,7);if(b>.3)el(s*gap+lx*r*.45,ly*r*.45,r*pu,r*pu*Math.min(1,b*1.1),ink)}
  if(o.brow!=null)for(const s of[-1,1])at(s*gap,-r*1.75-(o.raise||0),1,s*o.brow,()=>rr(-r*.9,-8,r*1.8,17,9,ink))}
function lips(m,kind,w,ink='#1b1630'){
  if(m>0){el(0,0,w*(.55+.3*m),w*(.12+.6*m),'#6d1430',ink,7);el(0,w*.3*m,w*.32,w*.18*m,'#ff7d8d')}
  else if(kind=='frown')curve([[-w,w*.35],[0,-w*.5],[w,w*.35]],ink,11);
  else if(kind=='smile')curve([[-w,-w*.15],[0,w*.75],[w,-w*.15]],ink,11);
  else if(kind=='wobble'){c.beginPath();for(let i=0;i<=20;i++)c.lineTo(-w+i*w/10,Math.sin(i*1.25)*w*.13);line(ink,11)}
  else rr(-w*.7,-5,w*1.4,11,6,ink)}
// Word-by-word captions in the speaker's colour, up to 4 words at a time.
function caption(t,cols){const l=LINES[idx(t)];if(!l||t>l.s+l.d+.28||t<l.s-.02)return;
  const ws=l.say.split(' '),tot=ws.reduce((a,w)=>a+w.length+2,0);let a=0,cur=0;
  const st=ws.map(w=>{const s=l.s+l.d*a/tot;a+=w.length+2;return s});st.forEach((s,i)=>{if(t>=s)cur=i});
  const g=[];let b=[];ws.forEach((w,i)=>{b.push(i);if(b.length>=4||/[.?!,]$/.test(w)){g.push(b);b=[]}});if(b.length)g.push(b);
  const k=g.find(x=>x.includes(cur)),size=92;c.font=`800 ${size}px Montserrat`;
  const sp=24,ww=k.map(i=>c.measureText(ws[i].toUpperCase()).width),tw=ww.reduce((p,q)=>p+q,0)+sp*(k.length-1);
  at(540,1235,Math.min(1,920/tw)*lerp(.8,1,back(seg(t,st[k[0]],.14))),0,()=>{let x=-tw/2;k.forEach((i,n)=>{
    txt(ws[i].toUpperCase(),x+ww[n]/2,0,size,i==cur?(cols[l.who]||'#fff'):'#fff',{f:'Montserrat',w:800,st:'#120e22',sw:26});x+=ww[n]+sp})})}
function cam(t,z,x,y,f,shake=0){hold(()=>{c.translate(540+boil(t,1,shake),860+boil(t,2,shake));c.scale(z,z);c.translate(-x,-y);f()})}
function paint(t){c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.clearRect(0,0,W,H);scene(t)}
window.addEventListener('hf-seek',e=>paint(e.detail.time));
window.__hf=window.__hf||{};window.__hf.buildReady=window.__hf.buildReady||{};
window.__hf.buildReady.fonts=Promise.all(['700 80px Oswald','800 80px Montserrat'].map(f=>document.fonts.load(f,'ABC abc 123'))).then(()=>paint(0)).catch(()=>paint(0));
paint(0);

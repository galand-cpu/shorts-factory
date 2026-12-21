// Shared drawing kit: everything is a pure function of time t, so every render is identical.
const W=(typeof STORY!='undefined'&&STORY.size||[1080,1920])[0],H=(typeof STORY!='undefined'&&STORY.size||[1080,1920])[1],cv=document.getElementById('cv');let c=cv.getContext('2d');      // let: CINE draws transition frames off-screen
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
// ---- CINE: the camera, transitions and effects worker/cine.py picked for each line (STORY.cine).
// Adapted from CineCode's quick-mode CAM / retime / TRANSITION (MIT, sarpstar/cinecode), with Every Frame Is Code's
// cost rules (MIT, kiselas/every-frame-is-code): one pre-made grain tile, no per-frame blur, two off-screen frames per
// transition. Every value is a pure function of t. Without STORY.cine nothing changes.
const CINE=(()=>{const P=(typeof STORY!='undefined'&&STORY.cine)||null;
  const noise=x=>{const i=Math.floor(x),f=x-i;return lerp(rnd(i),rnd(i+1),f*f*(3-2*f))},inertia=k=>.35*k+.65*k*k*(3-2*k);
  const TXT=/quiz|title|check|clock|news|cards|split|wild|end|list|test|stat|chart|versus|steps|timeline|question|scale/;      // views that carry words move gently
  const run=i=>{let r=i,e=i;while(r>0&&P[r].tr=='none')r--;while(e+1<P.length&&P[e+1].tr=='none')e++;return[r,e]};
  const endOf=j=>j+1<LINES.length?LINES[j+1].s-.1:LINES[j].s+LINES[j].d+1.2;
  function pose(t,i){if(!P||!P[i])return null;const[r,e]=run(i),a=LINES[r].s-.1,D=Math.max(1,endOf(e)-a),k=cl((t-a)/D),m=P[r].cam,sd=r*13+1,s=sd%2?1:-1;
    let z=1,x=0,y=0,rot=0,px=W/2,py=H*.4;
    switch(m){
      case'dolly_in':z=lerp(1.02,1.14,inertia(k));break;
      case'dolly_out':z=lerp(1.16,1.03,io(k));break;
      case'crash':z=lerp(1.04,1.2,out(cl((t-a)/.32)))+.03*inertia(k);break;
      case'pull_reveal':z=lerp(1.42,1.02,io(cl(k/.7)));py=H*.36;break;
      case'push_detail':z=lerp(1.02,1.24,io(k));py=H*.33;break;
      case'zoom_in':z=lerp(1,1.16,k);break;
      case'truck':x=s*lerp(-38,38,k);z=1.09;break;
      case'pan':x=s*lerp(-50,50,inertia(k));z=1.11;break;
      case'crane_up':y=lerp(40,-40,io(k));z=1.1;break;
      case'crane_down':y=lerp(-60,10,out(k));z=1.12;break;
      case'tilt_up':y=lerp(50,-30,io(k));z=lerp(1.1,1.14,k);break;
      case'orbit':rot=s*lerp(-.022,.022,io(k));x=s*lerp(26,-26,io(k));z=1.12;break;
      case'handheld':z=1.07;break;
      case'drift':z=lerp(1.03,1.07,k);break;
      default:return null}
    if(m=='handheld'||m=='crash'){const n=(f,o)=>2*noise(t*f+sd+o)-1,amt=m=='handheld'?1:.5;      // seeded, low-passed: never per-frame jitter
      x+=amt*(9*n(1.1,0)+7*n(.3,40));y+=amt*(9*n(1,20)+6*n(.27,60));rot+=amt*.006*n(.8,80)}
    if(TXT.test(LN[r].view||'')){const g=.4;z=1+(z-1)*g;x*=g;y*=g;rot*=g;if(z<1.02&&(x||y||rot))z=1.02+Math.abs(x)/540}
    return{z,x,y,rot,px,py}}
  function shoot(t,i,f){const p=pose(t,i);if(!p)return f();hold(()=>{c.translate(p.px+p.x,p.py+p.y);c.rotate(p.rot);c.scale(p.z,p.z);c.translate(-p.px,-p.py);f()})}
  const LEN={zoom:.4,slide:.4,whip:.34,wipe:.45,iris:.5,dissolve:.6};
  let A=null,B=null,G=null;
  const buf=()=>Object.assign(document.createElement('canvas'),{width:W,height:H});
  function into(b,f){const o=c;c=b.getContext('2d');c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.clearRect(0,0,W,H);try{f()}finally{c=o}}
  function mix(tr,q,fa,fb,i){A=A||buf();B=B||buf();into(A,fa);into(B,fb);const e=q<.5?4*q*q*q:1-Math.pow(2-2*q,3)/2,d=i%2?1:-1;
    if(tr=='dissolve'){c.drawImage(A,0,0);c.globalAlpha=io(q);c.drawImage(B,0,0);c.globalAlpha=1}
    else if(tr=='wipe'){const w=e*W,x0=d>0?w:W-w;c.drawImage(A,0,0);hold(()=>{c.beginPath();d>0?c.rect(0,0,w,H):c.rect(W-w,0,w,H);c.clip();c.drawImage(B,0,0)});
      const g=c.createLinearGradient(x0-40,0,x0+40,0);g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(.5,`rgba(255,255,255,${.5*Math.sin(Math.PI*q)})`);g.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=g;c.fillRect(x0-40,0,80,H)}
    else if(tr=='whip'){c.fillStyle=typeof SK!='undefined'?SK.bgC:'#0a0a0e';c.fillRect(0,0,W,H);const st=W*.35*Math.sin(Math.PI*q),N=8;      // running average of offset copies = motion blur
      for(let n=0;n<N;n++){const off=e*W+(n/(N-1)-.5)*st;c.globalAlpha=1/(n+1);c.drawImage(A,-d*off,0);c.drawImage(B,d*(W-off),0)}c.globalAlpha=1}
    else if(tr=='iris'){const r=Math.hypot(W/2,H*.64)*e;c.drawImage(A,0,0);hold(()=>{c.beginPath();c.arc(W/2,H*.36,Math.max(.01,r),0,7);c.clip();c.drawImage(B,0,0)});
      c.beginPath();c.arc(W/2,H*.36,Math.max(.01,r),0,7);c.strokeStyle=`rgba(255,255,255,${.4*(1-q)})`;c.lineWidth=6;c.stroke()}
    else c.drawImage(B,0,0)}
  function fx(t,i,u){if(!P||!P[i])return;const p=P[i],len=(i+1<LINES.length?LINES[i+1].s:LINES[i].s+LINES[i].d+1.2)-LINES[i].s;
    if(p.tr=='smash'&&u<.07){c.fillStyle=`rgba(0,0,0,${1-u/.07})`;c.fillRect(0,0,W,H)}
    if((p.fx||[]).includes('pulse')&&u<.24){c.fillStyle=`rgba(255,255,255,${.55*Math.pow(1-u/.24,2)})`;c.fillRect(0,0,W,H)}
    if((p.fx||[]).includes('leak')){const a=.17*io(seg(u,0,.9)),x=lerp(180,900,io(cl(u/Math.max(1,len)))),g=c.createRadialGradient(x,420,40,x,420,900);
      g.addColorStop(0,`rgba(255,140,190,${a})`);g.addColorStop(.5,`rgba(255,190,150,${a*.45})`);g.addColorStop(1,'rgba(255,190,150,0)');hold(()=>{c.globalCompositeOperation='lighter';c.fillStyle=g;c.fillRect(0,0,W,H)})}
    if((p.fx||[]).includes('bars')&&!(typeof SK!=='undefined'&&SK.bars===false)){const h=96*io(seg(u,0,.45))*(1-io(seg(u,len-.35,.35)));c.fillStyle='#000';c.fillRect(0,0,W,h);c.fillRect(0,H-h,W,h)}}
  function grain(t){if(!P||(typeof SK!='undefined'&&SK.grain===false))return;if(!G){const g=document.createElement('canvas');g.width=g.height=256;const x=g.getContext('2d'),im=x.createImageData(256,256);
      for(let n=0;n<256*256;n++){const v=rnd(n*.731+5)*255;im.data[n*4]=im.data[n*4+1]=im.data[n*4+2]=v;im.data[n*4+3]=255}x.putImageData(im,0,0);G=g}
    const f=Math.floor(t*24);hold(()=>{c.globalAlpha=.055;c.globalCompositeOperation='overlay';c.translate(-rnd(f)*256,-rnd(f+.5)*256);c.fillStyle=c.createPattern(G,'repeat');c.fillRect(0,0,W+256,H+256)})}
  return{plan:i=>P&&P[i],len:tr=>LEN[tr]||0,shoot,mix,fx,grain}})();

window.addEventListener('hf-seek',e=>paint(e.detail.time));
window.__hf=window.__hf||{};window.__hf.buildReady=window.__hf.buildReady||{};
window.__hf.buildReady.fonts=Promise.all(['700 80px Oswald','800 80px Montserrat',...((typeof STORY!='undefined'&&STORY.fonts)||[])].map(f=>document.fonts.load(f,'ABC abc 123'))).then(()=>paint(0)).catch(()=>paint(0));
paint(0);

// Unstoppable Steps, almost wordless films: black, one white figure, one object, a few words, gold at the payoff.
// STORY.film = {scene, ...timeline made by worker/film.py}. Everything is a pure function of t; feet never slide.
const F=STORY.film,TX=STORY.texts||[],LK=F.look||{};
// LOOK (worker/film.py picks one per film, never the same as the last ones): light colour, background, who the figure is
const PALS={gold:['#FFF0C2','#FFC553','#7a4a12','255,185,75','255,230,170'],ember:['#FFE2CF','#FF7A3D','#7a2a0e','255,120,60','255,205,170'],
  teal:['#D8FFF6','#3FE0C5','#0e5a50','70,220,195','200,255,240'],rose:['#FFE3EC','#FF7FA8','#7a2340','255,125,165','255,215,228'],
  ice:['#E6F4FF','#7FC8FF','#1d4a7a','130,195,255','215,238,255'],emerald:['#E4FFD9','#6BE37A','#1f6a2a','110,225,125','215,255,205'],
  violet:['#F0E6FF','#B58CFF','#4a2a8a','180,140,255','230,215,255'],
  mono:['#FFFFFF','#F4F4F4','#4a4a4a','255,255,255','255,255,255']};      // pure white light, no colour (headline look)
const PL=PALS[LK.pal]||PALS.gold,HOT=PL[0],GOLD=PL[1],DEEP=PL[2],ACC=PL[3],ACCH=PL[4],WHITE='#F6F3EB',FAR='#A9A69F',
  BG={black:'#050507',navy:'#04070e',plum:'#0a060d',umber:'#0b0806',forest:'#040a07'}[LK.bg]||'#050507',SHE=LK.fig=='she';
const GRGB=[1,3,5].map(i=>parseInt(GOLD.slice(i,i+2),16));
const rad=a=>a*Math.PI/180,sm=k=>k*k*k*(k*(k*6-15)+10);
// ---- the figure: hips at x,y; feet are exact points and the knees follow (two-bone IK)
const LEG=102;
function limb(a,b,e,w,col){c.beginPath();c.moveTo(...a);c.lineTo(...b);c.lineTo(...e);line(col,w)}
function knee(h,f,s){let dx=f[0]-h[0],dy=f[1]-h[1],d=Math.hypot(dx,dy)||1;if(d>2*LEG-1){const k=(2*LEG-1)/d;f=[h[0]+dx*k,h[1]+dy*k];dx*=k;dy*=k;d=2*LEG-1}
  const q=Math.sqrt(LEG*LEG-d*d/4);return [[h[0]+dx/2+s*dy/d*q,h[1]+dy/2-s*dx/d*q],f]}
function arm(sh,a,s){const u=66,e=[sh[0]+s*Math.sin(rad(a[0]))*u,sh[1]+Math.cos(rad(a[0]))*u];return [sh,e,[e[0]+s*Math.sin(rad(a[1]))*62,e[1]+Math.cos(rad(a[1]))*62]]}
function man(m){const s=m.s||1,h=[m.x,m.y],L=rad(m.lean||0)*s,sh=[h[0]+Math.sin(L)*128,h[1]-Math.cos(L)*128],hd=L+rad(m.nod||0)*s,he=[sh[0]+Math.sin(hd)*66,sh[1]-Math.cos(hd)*66];
  const leg=(f,col)=>{const [k,g]=knee(h,[f[0],f[1]-13],s),a=rad(f[2]||0);limb(h,k,g,35,col);c.beginPath();c.moveTo(g[0]-5*s,g[1]);c.lineTo(g[0]+s*27*Math.cos(a),g[1]+27*Math.sin(a));line(col,26)};
  const ar=(a,col)=>{const p=arm([sh[0],sh[1]+16],a,s);limb(...p,27,col)};
  hold(()=>{c.globalAlpha*=m.a??1;ar(m.A[1],FAR);leg(m.f[1],FAR);
    c.beginPath();c.moveTo(...h);c.lineTo(sh[0],sh[1]+14);line(WHITE,50);leg(m.f[0],WHITE);
    if(m.hair??(SHE&&(m.a??1)>.9)){at(he[0]-s*30,he[1]-6,1,-s*.5,()=>{el(0,0,17,40,WHITE)});el(he[0]-s*26,he[1]-30,20,20,WHITE)}
    el(he[0],he[1],43,45,WHITE);const g=c.createRadialGradient(he[0]+s*14,he[1]-16,6,he[0],he[1],48);g.addColorStop(0,'rgba(255,255,255,.9)');g.addColorStop(1,'rgba(120,112,100,.28)');c.beginPath();c.ellipse(he[0],he[1],43,45,0,0,7);c.fillStyle=g;c.fill();
    ar(m.A[0],WHITE)})}
// ---- light, dust, words
function halo(x,y,r,a,col=ACC){if(a<=0)return;const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(${col},${a})`);g.addColorStop(.35,`rgba(${col},${a*.38})`);g.addColorStop(1,`rgba(${col},0)`);c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}
function dust(t,px,py,a){for(let i=0;i<70;i++){const z=.25+rnd(i)*.75,x=((rnd(i+90)*1300-px*z*.35+t*9*z)%1300+1300)%1300-110,y=((rnd(i+40)*2100-py*z*.35-t*14*z)%2100+2100)%2100-90;
  c.globalAlpha=a*z*(.35+.65*Math.abs(Math.sin(t*.8+i)));el(x,y,1.2+2.4*z,1.2+2.4*z,i%3?'#8f8b80':GOLD)}c.globalAlpha=1}
// HEADLINE LOOK (owner 2026-12-30): a big bold headline at the top for the whole film, one key word huge, and a soft glow
// on everything that is lit. Our own layout and words; the feel the owner asked for.
const HL=STORY.headline||null,GLOW=!!LK.glow;
function bloom(){if(!GLOW)return;hold(()=>{c.globalCompositeOperation='lighter';c.globalAlpha=.42;c.filter='blur(22px)';c.drawImage(c.canvas,0,0);c.globalAlpha=.22;c.filter='blur(60px)';c.drawImage(c.canvas,0,0);c.filter='none'})}
function headline(t){if(!HL)return;const T=Math.min((F.total||99)-3.4,(F.burst||F.top||F.final||99)-.6),k=io(seg(t,.05,.45))*(1-io(seg(t,T,.6)));if(k<=0)return;      // the payoff gets the whole screen
  hold(()=>{c.globalAlpha=k;if(HL.top)txt(String(HL.top).toUpperCase(),540,250,46,'rgba(255,255,255,.88)',{f:'Montserrat',w:800,max:940});
    const big=String(HL.big||'').toUpperCase(),n=big.length,sz=n<=8?170:n<=12?140:n<=18?112:92;
    c.shadowColor='rgba(255,255,255,.75)';c.shadowBlur=38;txt(big,540,250+(HL.top?70:0)+sz*.8,sz,'#FFFFFF',{f:'Montserrat',w:900,max:980});c.shadowBlur=0;
    if(HL.under)txt(String(HL.under).toUpperCase(),540,250+(HL.top?70:0)+sz*1.55,44,'rgba(255,255,255,.88)',{f:'Montserrat',w:800,max:940})})}
function words(t){bloom();headline(t);for(const w of TX){const k=io(seg(t,w.t,.35))*(1-io(seg(t,w.t+w.d-.3,.3)));if(k<=0)continue;
  hold(()=>{c.globalAlpha=k;txt(w.say,540,(w.y||1430)+18*(1-k),w.size||60,w.gold?GOLD:'#FFFFFF',{f:'Montserrat',w:800,max:900,st:'rgba(4,4,7,.85)',sw:16})})}}
function count(n,label,warm,a=1){const y=STORY.headline?1640:262,z=STORY.headline?.6:1;      // under the words when the headline owns the top
  hold(()=>{c.globalAlpha=a;txt(String(n),540,y,124*z,warm>0?blendc(warm):'#F6F3EB');txt(label.split('').join('\u200a\u200a'),540,y+88*z,30,'#8d8a84',{f:'Montserrat',w:800})})}
const blendc=k=>`rgb(${[246,243,235].map((a,i)=>Math.round(lerp(a,GRGB[i],cl(k)))).join(',')})`;
// ---- ONE STEP: no road until somebody walks it
const DX=150,DY=-70,TURN=20;
let PA;const SX=u=>{const g=Math.floor(Math.max(0,u)/TURN),f=u-g*TURN;return DX*(g%2?TURN-f:f)},SY=u=>DY*u,SD=u=>Math.floor(Math.max(0,u-.01)/TURN)%2?-1:1;
PA={x:SX,y:SY,d:SD};
// a walk is a list of footfalls [time, step]; returns hips, feet and arms at time t
function walk(t,W,st={}){let i=0;while(i<W.length-1&&t>=W[i+1][0])i++;const [t0,n]=W[i],nx=W[i+1],pv=i?W[i-1][1]:n,foot=i%2;
  let u=n,sw=[PA.x(n)-16,PA.y(n),0],run=0,air=0;
  if(!nx){const k=sm(seg(t,t0,.4));u=lerp((n+pv)/2,n,k);sw=step(pv,n,k,26);run=1-k}
  else{const gap=nx[0]-t0,m=nx[1];
    if(gap>.85){const a=sm(seg(t,t0,.5)),b=seg(t,nx[0]-.6,.6);u=lerp(lerp((n+pv)/2,n,a),(n+m)/2,sm(b));sw=b>0?step(n,m,b,46):step(pv,n,a,24);run=b*.6}
    else{const k=(t-t0)/gap;u=lerp((pv+n)/2,(n+m)/2,k);sw=step(pv,m,k,40+60*(m-n>1));run=cl(.5/gap*.5,.35,1);air=(m-n>1?95:16)*Math.sin(Math.PI*k)*run}}
  const s=PA.d(u),ph=Math.sin(Math.PI*(u+.5))*(foot?1:1),stance=[PA.x(n)+(i&&nx&&nx[0]-t0<.85?0:8)*s,PA.y(n),0],f=foot?[sw,stance]:[stance,sw];
  const sg=34*ph*run,bend=20+55*run;
  return {x:PA.x(u),y:PA.y(u)-212+64*run-air+3*Math.sin(t*2.1),s,u,f,lean:4+9*run,nod:st.nod||0,A:[[-sg,-sg+bend],[sg,sg+bend]],run}}
function step(a,b,k,h){const e=sm(k);return [lerp(PA.x(a),PA.x(b),e),lerp(PA.y(a),PA.y(b),e)-h*Math.sin(Math.PI*Math.pow(k,.85)),-18*Math.sin(Math.PI*k)]}
function hero(t){const X=F.fall;
  if(t<X.t){const m=walk(t,F.up1),lo=io(seg(t,.3,.45))*(1-io(seg(t,1.4,.4)));m.lean+=13*lo;m.nod+=30*lo;const bal=io(seg(t,1.75,.35))*(1-io(seg(t,2.9,.5)));m.A=m.A.map((a,i)=>[lerp(a[0],i?78:-78,bal),lerp(a[1],i?96:-96,bal)]);
    const aw=io(seg(t,2.85,.3))*(1-io(seg(t,3.4,.3)));m.nod+=28*aw;return m}
  const k=seg(t,X.t,X.d),a=walk(X.t-.001,F.up1),n=X.to;
  if(k<1){const e=k,x=lerp(a.x,SX(n)+6,e),y=lerp(a.y,SY(n)-84,e)-210*e*(1-e)*1.0,w=Math.sin(t*17),sp=Math.sin(Math.PI*Math.min(1,e*1.15));
    const g=(i)=>{const q=sm(seg(e,.62,.38)),fx=x+(i?62:-40)+w*(i?16:-16),fy=y+118+(i?-18:26);return [lerp(lerp(a.f[i][0],fx,cl(e*5)),SX(n)+(i?34:-34),q),lerp(lerp(a.f[i][1],fy,cl(e*5)),SY(n),q),0]};
    return {x,y,s:1,u:lerp(a.u,n,e),f:[g(0),g(1)],lean:lerp(a.lean,26,e)-34*sp,nod:-16*sp,A:[[lerp(-30,-120,sp)+w*14,lerp(-20,-160,sp)],[lerp(30,130,sp)-w*14,lerp(40,165,sp)]],run:1}}
  if(t<F.up2[0][0]){const q=t-X.t-X.d,r=sm(seg(t,X.rise,.75)),sq=Math.exp(-q*7)*26,m=walk(F.up2[0][0]+.0,F.up2),br=Math.sin(t*3.4)*4;
    const lo={x:SX(n)+4,y:SY(n)-84+sq+br*.6,lean:44+br,nod:34,A:[[22,8],[30,2]]};
    return {x:lerp(lo.x,SX(n),r),y:lerp(lo.y,SY(n)-212,r),s:1,u:n,f:[[SX(n)+lerp(36,8,r),SY(n),0],[SX(n)+lerp(-40,-16,r),SY(n),0]],lean:lerp(lo.lean,4,r),nod:lerp(lo.nod,-10*io(seg(t,X.rise+.5,.3)),r),A:lo.A.map((p,i)=>[lerp(p[0],0,r),lerp(p[1],20,r)]),run:0}}
  const m=walk(t,F.up2),e=io(seg(t,F.top+.45,.6));m.A=m.A.map((p,i)=>[lerp(p[0],i?152:-152,e),lerp(p[1],i?172:-172,e)]);m.nod-=12*e;return m}
function litAt(){const L={};for(const W of [F.up1,F.up2])for(const [t,n] of W)if(!(n in L))L[n]=t;L[0]=-9;return L}
function slab(x,y,k,pulse,rot=0,dim=0){at(x,y,1,rot,()=>{c.globalAlpha=k;const g=c.createLinearGradient(0,-2,0,24);g.addColorStop(0,dim?'#dedad0':HOT);g.addColorStop(.25,dim?'#8d8a84':GOLD);g.addColorStop(1,dim?'#2b2a2c':DEEP);rr(-66,0,132,24,7,g);
  c.globalAlpha=k*(.5+.5*pulse);rr(-62,0,124,5,3,dim?'#fff':'#FFF8E4')});c.globalAlpha=1}
const follow=t=>{let x=0,y=0,w=0;for(let i=0;i<14;i++){const q=Math.max(0,t-.5+i*.05),h=hero(q),g=1+i*.15;x+=(SX(h.u)+SD(h.u)*60)*g;y+=SY(h.u)*g;w+=g}return [x/w,y/w-185]};
const FILM={};
FILM.stairs=t=>{const L=litAt(),h=hero(t),X=F.fall,top=F.up2[F.up2.length-1][1],wide=sm(seg(t,F.pull,F.top-F.pull+.5)),[fx,fy]=follow(t);
  const z0=1.4-.26*io(seg(t,4,3))+.2*io(seg(t,X.t,.8))-.16*io(seg(t,F.up2[1][0],1.2)),z=Math.exp(lerp(Math.log(z0),Math.log(.235),wide))*(1+.03*seg(t,F.top+.5,3)),
    cx=lerp(fx,DX*TURN/2,wide),cy=lerp(fy,SY(top)/2+340,wide),shake=14*Math.exp(-Math.max(0,t-X.t-X.d)*9)*(t>X.t+X.d?1:0);
  c.fillStyle=BG;c.fillRect(0,0,W,H);const lit=Object.values(L).filter(q=>q<t).length;
  halo(540,960,1250,.05+.05*seg(t,0,2),'120,122,150');halo(540,lerp(1000,520,wide),1100,.02+.0035*Math.min(lit,60),ACC);
  const en=io(seg(t,F.top-.1,1));if(en>0){hold(()=>{c.globalCompositeOperation='lighter';const tx=540+(SX(top)-cx)*z,ty=880+(SY(top)-cy)*z-30;for(let i=0;i<14;i++){const a=i*.449+t*.045,w=.05+.05*rnd(i);c.beginPath();c.moveTo(tx,ty);c.lineTo(tx+Math.cos(a-w)*1500,ty+Math.sin(a-w)*1500);c.lineTo(tx+Math.cos(a+w)*1500,ty+Math.sin(a+w)*1500);const g=c.createRadialGradient(tx,ty,20,tx,ty,900);g.addColorStop(0,`rgba(${ACC},${.17*en})`);g.addColorStop(1,`rgba(${ACC},0)`);c.fillStyle=g;c.fill()}halo(tx,ty,620,.6*en)})}
  dust(t,cx,cy,.55);
  hold(()=>{c.translate(540+boil(t,1,shake),880+boil(t,2,shake));c.scale(z,z);c.translate(-cx,-cy);
    for(const n in L){const q=t-L[n];if(q<0)continue;const pu=Math.exp(-q*2.6),x=SX(+n),y=SY(+n);
      if(+n==X.n){const b=t-X.t;if(b>1.6)continue;if(b>0){for(const s of[-1,1])hold(()=>{c.beginPath();c.rect(s<0?-9999:x+s*0,-99999,99999,199999);at(x+s*(34+60*b),y+1500*b*b,[.5,1],s*b*2.2,()=>slab(0,0,cl(1-b*.8),0))});continue}}
      c.globalCompositeOperation='lighter';halo(x,y+8,lerp(170,330,pu)*(wide>.5?1.5:1),+n?lerp(.16+.1*wide,.75,pu):.12,+n?ACC:'190,195,220');c.globalCompositeOperation='source-over';
      slab(x,y+7*Math.exp(-q*9)*Math.sin(q*30),cl(q*14),pu,0,+n==0&&wide<.4)
      if(q<.7&&+n){hold(()=>{c.globalAlpha=(1-q/.7)*.8;c.beginPath();c.ellipse(x,y+6,60+260*out(q/.7),10+46*out(q/.7),0,0,7);line(HOT,5*(1-q/.7)+1)})}
      if(q<1.3&&+n)for(let i=0;i<14;i++){const v=rnd(+n*31+i),g=rnd(+n*17+i*3);c.globalAlpha=(1-q/1.3)*.9;el(x+(v-.5)*(110+260*q),y-20*q-(120+230*g)*q+150*q*q,3.5*(1-q/1.6)+1,3.5*(1-q/1.6)+1,g>.5?HOT:GOLD)}c.globalAlpha=1}
    for(let j=0;j<F.others.length;j++){const o=F.others[j],a=io(seg(t,o[0][0],.6));if(a>0){const m=walk(t,o);m.a=a*.95;man(m)}}
    if(wide>.2){c.globalCompositeOperation='lighter';halo(h.x,h.y-40,520,.5*wide);c.globalCompositeOperation='source-over'}
    man(h)});
  if(t>X.t&&t<X.t+.22){c.fillStyle=`rgba(0,0,0,${.35*(1-(t-X.t)/.22)})`;c.fillRect(0,0,W,H)}
  const g=c.createRadialGradient(540,900,620,540,960,1240);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.72)');c.fillStyle=g;c.fillRect(0,0,W,H);
  count(Math.max(0,Math.floor(h.u+.5)),Math.floor(h.u+.5)==1?'STEP':'STEPS',wide,1);words(t);
  const e=io(seg(t,F.top+1.3,.5));if(e)hold(()=>{c.globalAlpha=e*.85;txt('@theunstoppablesteps',540,1530,36,'#b9b3a5',{f:'Montserrat',w:800})})};

// ================= shared by the films below
const FLAT=(x0,dir=1,stride=96)=>({x:u=>x0+dir*u*stride,y:()=>0,d:()=>dir});
function withPath(p,f){const o=PA;PA=p;try{return f()}finally{PA=o}}
function kf(t,K){if(t<=K[0][0])return K[0].slice(1);for(let i=0;i<K.length-1;i++){const a=K[i],b=K[i+1];if(t<b[0]){const k=io((t-a[0])/(b[0]-a[0]));return a.slice(1).map((v,j)=>lerp(v,b[j+1],k))}}return K[K.length-1].slice(1)}
function camAt(t,K){const [lz,x,y]=kf(t,K.map(r=>[r[0],Math.log(r[1]),r[2],r[3]]));return [Math.exp(lz),x,y]}
const mixv=(a,b,k)=>Array.isArray(a)?a.map((v,i)=>mixv(v,b[i],k)):typeof a=='number'?lerp(a,b,k):a,mixm=(a,b,k)=>{const o={};for(const n in a)o[n]=mixv(a[n],b[n],k);return o};
function vig(){const g=c.createRadialGradient(540,900,620,540,960,1240);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.72)');c.fillStyle=g;c.fillRect(0,0,W,H)}
function handle(t,t0,y=1530){const e=io(seg(t,t0,.5));if(e)hold(()=>{c.globalAlpha=e*.85;txt('@theunstoppablesteps',540,y,36,'#b9b3a5',{f:'Montserrat',w:800})})}
function stage(t,o,draw){c.fillStyle=BG;c.fillRect(0,0,W,H);halo(540,960,1250,.1,'120,122,150');
  if(o.warm>0)halo(540,o.wy||760,1300,.5*o.warm,ACC);if(o.flick>0)halo(540,700,1500,o.flick,'110,140,210');dust(t,o.cx,o.cy,.5);
  hold(()=>{c.translate(540+boil(t,1,o.shake||0),880+boil(t,2,o.shake||0));c.scale(o.z,o.z);c.translate(-o.cx,-o.cy);draw()});
  vig();if(o.count)count(...o.count);words(t);if(o.handle)handle(t,o.handle)}
const daysAt=t=>kf(t,F.days)[0],flicker=(t,amp=.07)=>{const D=daysAt(t),r=(daysAt(t+.05)-daysAt(t-.05))*10;return cl(r/60)*amp*Math.max(0,Math.cos(D*Math.PI*2))};
function stand(x,s,o={}){return {x,y:-205+(o.dy||0),s,u:0,f:[[x+8*s,0,0],[x-12*s,0,0]],lean:o.lean??2,nod:o.nod||0,A:o.A||[[-8,6],[8,18]],a:o.a??1}}
function hands(m){const s=m.s||1,L=rad(m.lean||0)*s,sh=[m.x+Math.sin(L)*128,m.y-Math.cos(L)*128+16];return m.A.map(a=>arm(sh,a,s)[2])}
function sparks(x,y,q,n,col=GOLD){if(q<0||q>1.3)return;for(let i=0;i<14;i++){const v=rnd(n*31+i),g=rnd(n*17+i*3);c.globalAlpha=(1-q/1.3)*.9;el(x+(v-.5)*(90+240*q),y-(110+210*g)*q+150*q*q,3.4*(1-q/1.6)+1,3.4*(1-q/1.6)+1,g>.5?HOT:col)}c.globalAlpha=1}
let SPR;function spr(){if(SPR)return SPR;SPR=document.createElement('canvas');SPR.width=SPR.height=128;const x=SPR.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);
  g.addColorStop(0,'rgba(255,244,214,1)');g.addColorStop(.1,`rgba(${ACC},.95)`);g.addColorStop(.35,`rgba(${ACC},.28)`);g.addColorStop(1,`rgba(${ACC},0)`);x.fillStyle=g;x.fillRect(0,0,128,128);return SPR}

// ================= THE SEED: nothing above ground for a long time
let ROOTS,TREE;
function grow(seed,dir,depth,len,spread){const out=[];const br=(x,y,a,l,d,b)=>{const x2=x+Math.sin(a)*l,y2=y+dir*Math.cos(a)*l;out.push({x,y,x2,y2,d,b});if(d>=depth)return;
  const k=rnd(seed+out.length*1.7)>.5?3:2;for(let i=0;i<k;i++){const r=rnd(seed*3.1+out.length*7.3+i*1.9);br(x2,y2,a+(i-(k-1)/2)*spread+(r-.5)*.45,l*(.7+.18*r),d+1,b+.11+.06*r)}};
  br(0,0,0,len,0,0);const m=Math.max(...out.map(o=>o.b))+.12;out.forEach(o=>o.b/=m);return out}
function branches(list,g,col,w0,a){if(a<=0)return;hold(()=>{c.globalCompositeOperation='lighter';for(const o of list){const k=cl((g-o.b)*7);if(k<=0)continue;const x=lerp(o.x,o.x2,k),y=lerp(o.y,o.y2,k),w=Math.max(2.5,w0*Math.pow(.7,o.d));
  c.globalAlpha=a*.22;c.beginPath();c.moveTo(o.x,o.y);c.lineTo(x,y);line(col,w*3.4);c.globalAlpha=a;c.beginPath();c.moveTo(o.x,o.y);c.lineTo(x,y);line(col,w)}})}
FILM.seed=t=>{ROOTS=ROOTS||grow(7,1,7,165,.62);TREE=TREE||grow(11,-1,7,190,.5);
  const D=daysAt(t),[z,cx,cy]=camAt(t,F.cam),b=t>=F.burst,gT=out(seg(t,F.burst,2.2)),gR=Math.pow(cl(D/365),.75),xr=io(seg(t,F.dive,1.0))*(1-.55*io(seg(t,F.up,.8)));
  const X=-250,water=t<F.slump,sl=io(seg(t,F.slump,.7)),up=io(seg(t,F.rise,.8)),ch=io(seg(t,F.cheer,.6)),pr=Math.sin(t*3)*6;
  const kneel={x:X,y:-120,s:1,f:[[X+62,0,0],[X-74,0,0]],lean:24+pr*.3,nod:20,A:[[74+pr,98+pr],[64+pr,94+pr]],a:1};
  const slump={x:X-14,y:-94,s:1,f:[[X+58,0,0],[X-76,0,0]],lean:42,nod:42,A:[[16,6],[10,2]],a:1};
  const st=stand(X,1,{A:[[lerp(-8,-150,ch),lerp(6,-170,ch)],[lerp(8,150,ch),lerp(18,170,ch)]],nod:-16*ch});
  const m=mixm(mixm(kneel,slump,sl),st,up),Dn=Math.round(D);
  stage(t,{z,cx,cy,warm:b?.55*gT:.03*gR,wy:lerp(1100,640,gT),flick:flicker(t),count:[Dn,Dn==1?'DAY':'DAYS',b?1:0,1],handle:F.final},()=>{
    hold(()=>{const g=c.createLinearGradient(0,0,0,2200);g.addColorStop(0,'#17120d');g.addColorStop(1,'#050403');c.fillStyle=g;c.fillRect(-6000,0,12000,4000);c.globalAlpha=.3;
      for(let i=1;i<14;i++){c.beginPath();c.moveTo(-6000,i*170+20*Math.sin(i));c.lineTo(6000,i*170-20*Math.cos(i));line('#2b2119',3)}});
    rr(-6000,-3,12000,6,3,'#5c5852');
    branches(ROOTS,gR,GOLD,30,Math.max(xr,b?.3:0));
    el(0,2,48,15,'#30261c');
    if(water)halo(0,-6,130,.1+.3*Math.exp(-((t*1.4)%1)*3));
    if(b){branches(TREE,gT,GOLD,36,1);for(const o of TREE)if(o.d>=6){const k=cl((gT-o.b)*7-.3);if(k>0){halo(o.x2,o.y2,50*k,.1*k);el(o.x2,o.y2,17*k,17*k,o.d%2?GOLD:HOT)}}
      if(t-F.burst<1.3)sparks(0,-40,t-F.burst,5)}
    for(let j=0;j<2&&F.walkby!=null;j++){const t0=F.walkby+j*.5;if(t<t0||t>t0+4.6)continue;const Wk=[];for(let i=0;i<18;i++)Wk.push([t0+i*.32,i]);
      const p=withPath(FLAT(1100+j*170,-1,135),()=>walk(t,Wk));p.a=.22*(1-seg(t,t0+3.6,1));if(t>t0+1.2&&t<t0+2.2)p.nod=16;man(p)}
    if(water){const h=hands(m)[0];for(let i=0;i<6;i++){const q=(t*1.4+i/6)%1;el(lerp(h[0]+12,4,q),lerp(h[1]+6,-6,q*q),5,7,HOT)}}
    man(m)})};

// ================= ONE LIGHT: sharing a flame does not make it smaller
const CX=i=>i*230;let FIELD;
function field(){if(FIELD)return FIELD;FIELD=[];for(let k=0;k<1700;k++){const a=rnd(k*3.1+.5)*Math.PI*2,r=Math.pow(rnd(k*7.7+.2),.6)*9500,x=1700+Math.cos(a)*r,y=-2600+Math.sin(a)*r*.78;
  if(y>-160)continue;const dx=Math.max(0,Math.max(-x,x-3450));FIELD.push([x,y,Math.hypot(dx,y)])}return FIELD}
function candle(h,k,t,i){rr(h[0]-6,h[1]-32,12,36,4,'#ebe6da');if(k<=0)return;const fl=1+.12*Math.sin(t*13+i*2)+.07*Math.sin(t*23+i);
  hold(()=>{c.globalCompositeOperation='lighter';halo(h[0],h[1]-50,320*k,.42*k);halo(h[0],h[1]-50,90,.6*k,ACCH)});
  at(h[0],h[1]-46,[k*fl*.9,k*fl],Math.sin(t*5+i)*.08,()=>{c.beginPath();c.moveTo(0,-32);c.quadraticCurveTo(14,-4,0,11);c.quadraticCurveTo(-14,-4,0,-32);fill(HOT)})}
FILM.candle=t=>{const L=F.lit,N=L.length,[z,cx,cy]=camAt(t,F.cam),P=field(),tl=d=>F.pull+.5+3.2*Math.pow(d/11000,.8);
  let lit=0;for(const q of L)if(t>=q)lit++;let lf=0;for(const p of P)if(t>=tl(p[2]))lf++;
  const n=lit+lf*6;
  stage(t,{z,cx,cy,warm:.55*io(seg(t,F.pull+1,3)),wy:880,count:[n.toLocaleString('en-US'),n==1?'LIGHT':'LIGHTS',lf>0?1:0,1],handle:F.final},()=>{
    rr(-4000,-2,N*230+8000,4,2,'#26262b');
    if(lf)hold(()=>{c.globalCompositeOperation='lighter';const S=spr();for(const p of P){const q=t-tl(p[2]);if(q<0)continue;const r=300*out(cl(q*2.5))*(1+.15*Math.sin(t*3+p[0]));c.drawImage(S,p[0]-r,p[1]-r,2*r,2*r)}});
    for(let i=0;i<N;i++){const x=CX(i),l=L[i],ln=i+1<N?L[i+1]:99,on=t>=l;
      const s=(i==0||t>=l+.35)?1:-1,give=on?io(seg(t,ln-.55,.4))*(1-io(seg(t,ln+.12,.4))):0,take=!on&&i>0?io(seg(t,l-.55,.4)):(on&&i>0&&t<l+.35?1-io(seg(t,l,.35)):0),r=Math.max(give,take);
      const near=i>0&&!on&&t>=L[i-1]?io(seg(t,L[i-1],.5)):0,m=stand(x,s,{A:[[lerp(22,72,r),lerp(128,88,r)],[10,22]],nod:6*r});
      m.a=on?lerp(.35,1,cl((t-l)*3)):lerp(.1,.35,near);hold(()=>{man(m);c.globalAlpha=m.a;const h=hands(m)[0];candle(h,on?out(cl((t-l)*3)):0,t,i);c.globalAlpha=1;if(on&&i>0)sparks(h[0],h[1]-50,t-l,i)})}})};

// ================= SAME 24 HOURS: two days that look the same, a year that does not
function couch(){rr(-200,-96,330,96,22,'#1f1f25');rr(-214,-200,46,200,20,'#24242b');rr(110,-132,40,132,16,'#24242b')}
function rope(m,th,a,fast){const h=hands(m)[0],x0=m.x,y0=m.y-6,R=226;hold(()=>{c.globalAlpha=a;c.beginPath();
  if(fast){c.ellipse(x0,y0,R*.5,R,0,0,7);line('rgba(220,214,200,.35)',4);return}
  c.moveTo(h[0],h[1]);for(let i=1;i<=24;i++){const q=lerp(th-2.4,th,i/24),w=lerp(.25,.5,i/24);c.lineTo(lerp(h[0],x0+Math.sin(q)*R*w,Math.min(1,i/5)),lerp(h[1],y0+Math.cos(q)*R,Math.min(1,i/5)))}line('#dcd6c8',5)})}
function panel(y0,h,z,cx,cy,f){hold(()=>{c.beginPath();c.rect(0,y0,W,h);c.clip();c.translate(540,y0+h*.56);c.scale(z,z);c.translate(-cx,-cy);f()})}
FILM.split=t=>{const D=daysAt(t),Dn=Math.round(D),pay=io(seg(t,F.payoff,1.2)),mg=io(seg(t,F.merge,1.4)),su=io(seg(t,F.stand,1.0)),fl=flicker(t,.05);
  const rate=(daysAt(t+.05)-daysAt(t-.05))*10,fast=rate>8,ph=640*Math.pow(cl(D/365),2.6),th=t*Math.PI*2*1.7,jump=(1-cl(rate/6))*(1-pay)*28*Math.pow(Math.max(0,Math.cos(th)),2);
  c.fillStyle=BG;c.fillRect(0,0,W,H);dust(t,0,0,.4);
  // top: the one who trains
  halo(540,430,900,.06+.5*pay+fl,ACC);
  const zt=lerp(1.35,.6,pay),cyt=lerp(-ph-250,-ph*.55-200,pay);
  panel(0,900,zt,0,cyt,()=>{rr(-3000,-2,6000,4,2,'#2a2a2f');
    const nb=Math.floor(ph/34);for(let i=0;i<=nb;i++){const y=-Math.min(ph,(i+1)*34),hh=Math.min(34,ph-i*34);if(hh<=1)break;const g=c.createLinearGradient(0,y,0,y+hh);g.addColorStop(0,i==nb?HOT:GOLD);g.addColorStop(1,DEEP);rr(-82,y,164,hh-3,5,g)}
    if(ph>4){c.globalCompositeOperation='lighter';halo(0,-ph,320+400*pay,.25+.4*pay);c.globalCompositeOperation='source-over'}
    const ch=io(seg(t,F.payoff+.4,.6)),m=stand(0,1,{dy:-ph-jump,A:[[lerp(38,-150,ch),lerp(62,-170,ch)],[lerp(30,150,ch),lerp(56,170,ch)]],nod:lerp(4,-14,ch)});
    m.f=m.f.map(f=>[f[0],f[1]-ph-jump,0]);if(pay<.5)rope(m,th,1-pay*2,fast);man(m)});
  // bottom: the one who scrolls
  const zb=1.3;panel(1020,900,zb,10,-150,()=>{rr(-3000,-2,6000,4,2,'#2a2a2f');couch();
    const sag=cl(D/365),sit={x:-40,y:-112+10*sag,s:1,f:[[62,0,0],[42,0,0]],lean:8+20*sag,nod:22+18*sag,A:[[26,150],[34,158]],a:1};
    const up=stand(30,1,{A:[[-6,8],[10,20]],nod:-10}),m=mixm(sit,up,su);m.nod-=30*mg*(1-su);man(m);
    const h=hands(m)[0],pa=1-su;if(pa>0)hold(()=>{c.globalAlpha=pa;at(h[0]+8,h[1]-10,1,-.5,()=>{rr(-18,-30,36,60,8,'#111');rr(-14,-26,28,52,6,'#7fa8ff')});
      c.globalCompositeOperation='lighter';halo(h[0]+6,h[1]-30,260,.28*(1-mg)*pa,'110,150,255')});
    hold(()=>{c.globalAlpha=.45*sag*(1-mg);c.fillStyle='#08080b';c.fillRect(-3000,-1200,6000,1400)})});
  hold(()=>{c.globalCompositeOperation='lighter';const g=c.createLinearGradient(0,900,0,1920);g.addColorStop(0,`rgba(${ACC},${.35*mg})`);g.addColorStop(1,`rgba(${ACC},0)`);c.fillStyle=g;c.fillRect(0,900,W,1020)});
  hold(()=>{c.globalAlpha=1-.7*mg;rr(0,900,W,120,0,BG);c.globalAlpha=(1-.7*mg)*.6;rr(80,900,920,2,1,GOLD);rr(80,1018,920,2,1,GOLD)});
  vig();txt(String(Dn),540,950,92,pay>0?blendc(pay):'#F6F3EB');txt((Dn==1?'DAY':'DAYS').split('').join('\u200a\u200a'),540,1002,26,'#8d8a84',{f:'Montserrat',w:800});words(t);handle(t,F.final,250)};

// ================= eight more films (2026-12-27). Shared: pz fills a pose so poses mix cleanly; chase is a lagging camera.
const pz=o=>({s:1,u:0,lean:0,nod:0,a:1,run:0,...o});
function chase(t,fn,lag=.5){let x=0,y=0,w=0;for(let i=0;i<10;i++){const q=Math.max(0,t-lag+i*lag/10),p=fn(q),g=1+i*.2;x+=p[0]*g;y+=p[1]*g;w+=g}return [x/w,y/w]}
const armsUp=(m,e)=>{m.A=m.A.map((a,i)=>[lerp(a[0],i?150:-150,e),lerp(a[1],i?170:-170,e)]);m.nod-=12*e;return m};
const kneelAt=x=>pz({x,y:-118,f:[[x+62,0,0],[x-74,0,0]],lean:34,nod:30,A:[[70,40],[60,30]]});
const sitAt=x=>pz({x:x-10,y:-96,f:[[x+58,0,0],[x-76,0,0]],lean:40,nod:38,A:[[16,6],[10,2]]});
function glowLine(pts,a,w=9){if(a<=0||pts.length<2)return;hold(()=>{c.globalCompositeOperation='lighter';for(const [ww,aa,col] of [[w*3.4,.16,`rgba(${ACC},1)`],[w,1,GOLD]]){c.globalAlpha=a*aa;c.beginPath();c.moveTo(...pts[0]);for(const p of pts.slice(1))c.lineTo(...p);c.lineJoin='round';line(col,ww)}})}
function partial(pts,k){if(k>=1)return pts;let L=0;const d=[];for(let i=1;i<pts.length;i++){d.push(Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));L+=d[i-1]}
  let T=L*k;const o=[pts[0]];for(let i=1;i<pts.length;i++){if(T>=d[i-1]){o.push(pts[i]);T-=d[i-1]}else{const f=T/d[i-1];o.push([lerp(pts[i-1][0],pts[i][0],f),lerp(pts[i-1][1],pts[i][1],f)]);break}}return o}

// ---- THE BRIDGE: no way across, so he builds one, plank by plank
const PXb=i=>60+i*100;
function plank(x,y,rot,a,pu){if(a<=0)return;at(x,y,1,rot,()=>{c.globalAlpha=a;const g=c.createLinearGradient(0,0,0,20);g.addColorStop(0,HOT);g.addColorStop(.3,GOLD);g.addColorStop(1,DEEP);rr(-46,0,92,20,5,g);c.globalAlpha=a*(.35+.65*pu);rr(-42,0,84,4,2,'#FFF8E4')});c.globalAlpha=1}
function cliffs(L,R){hold(()=>{const g=c.createLinearGradient(0,0,0,2400);g.addColorStop(0,'#17171c');g.addColorStop(1,BG);c.fillStyle=g;
  c.beginPath();c.moveTo(-5000,0);c.lineTo(L,0);for(let k=1;k<=14;k++)c.lineTo(L-28*rnd(k*3.3)-k*9,k*170);c.lineTo(-5000,2600);c.closePath();c.fill();
  c.beginPath();c.moveTo(R,0);c.lineTo(R+5000,0);c.lineTo(R+5000,2600);for(let k=14;k>=1;k--)c.lineTo(R+28*rnd(k*5.1)+k*9,k*170);c.closePath();c.fill()});
  rr(-5000,-3,L+5000,6,3,'#5c5852');rr(R,-3,5000,6,3,'#5c5852')}
FILM.bridge=t=>{const P=F.planks,N=F.n,R=PXb(N-1)+50,path=FLAT(60,1,100);
  const hero=q=>{const m=withPath(path,()=>walk(q,F.W));let b=0;for(const l of F.lays)b=Math.max(b,io(seg(q,l-.5,.35))*(1-io(seg(q,l+.05,.35))));
    m.lean+=28*b;m.nod+=22*b;m.A=m.A.map(a=>[lerp(a[0],64,b),lerp(a[1],34,b)]);return armsUp(m,io(seg(q,F.arrive+.25,.6)))};
  const h=hero(t),wide=sm(seg(t,F.arrive+.5,2.6)),[fx]=chase(t,q=>[hero(q).x+150,0]);
  const z=lerp(1.0,.4,wide),cx=lerp(fx,(60+R)/2,wide),cy=lerp(-250,-60,wide);
  let laid=0;for(const p of P)if(t>=p[0]&&!(p[2]&&t>=p[2]))laid++;
  stage(t,{z,cx,cy,warm:.5*io(seg(t,F.arrive,1.4)),wy:760,count:[laid,laid==1?'PLANK':'PLANKS',io(seg(t,F.arrive,1)),1],handle:F.final},()=>{
    cliffs(10,R);
    hold(()=>{c.globalCompositeOperation='lighter';halo(R+300,-200,700,.25*io(seg(t,F.arrive-1.5,2)))});
    for(const p of P){const q=t-p[0];if(q<0)continue;let x=PXb(p[1]),y=-34*(1-io(cl(q/.22))),rot=0,a=cl(q*7);const gone=p[2]&&t>=p[2];
      if(gone){const f=t-p[2];y+=1100*f*f;rot=f*1.7;a*=cl(1-f/1.5)}
      const pu=Math.exp(-q*2.4);if(!gone){c.globalCompositeOperation='lighter';halo(x,y+10,lerp(110,260,pu)*(1+wide),lerp(.12+.1*wide,.6,pu));c.globalCompositeOperation='source-over';if(q<1.3)sparks(x,y-6,q,p[1]+1)}
      plank(x,y,rot,a,pu)}
    const nx=P.find(p=>p[0]>t);if(nx&&t>.4){const hd=hands(h)[0],k=io(seg(t,nx[0]-.32,.32));plank(lerp(hd[0]+30,PXb(nx[1]),k),lerp(hd[1]-6,-34,k),lerp(-.15,0,k),.95,0)}
    for(const o of F.others){if(t<o[0][0])continue;const m=withPath(path,()=>walk(t,o));m.a=.32*io(seg(t,o[0][0],.6));man(m)}
    man(h)})};

// ---- THE DOORS: knock, nothing, the next one, faster; one opens
FILM.doors=t=>{const path=FLAT(170,1,F.stride),DX=i=>300+i*320,h=withPath(path,()=>walk(t,F.W));
  let k=0,tap=0,kd=-1;F.K.forEach((kt,i)=>{const b=io(seg(t,kt-.3,.25))*(1-io(seg(t,kt+.45,.3)));if(b>k){k=b;kd=i<F.K.length-1?i:F.last;tap=t>=kt&&t<kt+.39?Math.abs(Math.sin((t-kt)*Math.PI/.13)):0}});
  h.A[0]=[lerp(h.A[0][0],62,k)-16*tap*k,lerp(h.A[0][1],-44,k)+34*tap*k];const op=io(seg(t,F.open,.8));h.a=1-.8*io(seg(t,F.open+1.6,.8));
  const [fx]=chase(t,q=>[withPath(path,()=>walk(q,F.W)).x+170,0],.4),wide=sm(seg(t,F.open+.3,2.5)),z=lerp(.8,.62,wide),cy=lerp(-250,-210,wide);
  const knocks=F.K.filter(x=>t>=x).length,cnt=Math.max(knocks,Math.min(F.last+1,Math.floor((h.x-170+40)/320)+1));
  stage(t,{z,cx:fx,cy,warm:.6*op,wy:800,count:[cnt,cnt==1?'DOOR':'DOORS',op,1],handle:F.final},()=>{
    rr(fx-2500,-440,5000,440,0,'#0c0c10');rr(fx-2500,-444,5000,4,2,'#1f1f25');rr(fx-2500,-2,5000,4,2,'#2a2a2f');
    const i0=Math.max(0,Math.floor((fx-1500-300)/320)),i1=Math.min(F.last,i0+11);
    for(let i=i0;i<=i1;i++){const x=DX(i)+(i==kd?3*tap*k:0),o=i==F.last?op:0;rr(x-88,-322,176,322,6,'#202027');
      if(o>0)hold(()=>{c.globalCompositeOperation='lighter';rr(x-80,-314,160,314,4,`rgba(${ACCH},${.9*o})`);halo(x,-160,120+700*o,.6*o);c.beginPath();c.moveTo(x-80,0);c.lineTo(x+80,0);c.lineTo(x+80+700*o,46);c.lineTo(x-80-700*o,46);c.fillStyle=`rgba(${ACC},${.22*o})`;c.fill()});
      const w=160*(1-.86*o);rr(x-80,-314,w,314,4,'#131318');el(x-80+w-26,-152,7,7,'#4a4a52')}
    man(h)})};

// ---- THE RAIN: weeks of it, head down, others turn back, then the light
FILM.rain=t=>{const path=FLAT(-200,1,110),hx=q=>withPath(path,()=>walk(q,F.W)),h=hx(t),r=t<F.clear?1:cl(1-(t-F.clear)/2.6),sun=io(seg(t,F.sun,2.4));
  h.nod+=24*r-14*sun;h.lean+=6*r;const [fx]=chase(t,q=>[hx(q).x+170,0]),z=lerp(.9,.62,sm(seg(t,F.sun,3))),cy=lerp(-300,-420,sun);
  const flick=F.thunder.reduce((a,th)=>Math.max(a,t>=th?.6*Math.exp(-(t-th)*7):0),0),D=Math.round(kf(t,F.days)[0]);
  stage(t,{z,cx:fx,cy,flick,warm:.6*sun,wy:700,count:[D,D==1?'DAY':'DAYS',sun,1],handle:F.final},()=>{
    hold(()=>{c.globalCompositeOperation='lighter';halo(fx+800,-950,1700,.55*sun)});
    rr(fx-2500,-2,5000,4,2,'#2a2a2f');for(let i=-6;i<8;i++){const px=Math.floor(fx/600)*600+i*600+rnd(i+40)*200;el(px,8,110,7,'#16161c');if(sun>0)hold(()=>{c.globalCompositeOperation='lighter';el(px,8,110,7,`rgba(${ACC},${.4*sun})`)})}
    for(const w0 of F.walkers){if(t<w0||t>w0+5.2)continue;const x0=hx(w0).x+1150,W=[[w0,0]];for(let i=1;i<14;i++)W.push([w0+i*.5,i]);
      const m=withPath(FLAT(x0,-1,105),()=>walk(t,W));m.a=.3*(1-seg(t,w0+4,1.1));man(m);const hd=hands(m)[0];
      hold(()=>{c.globalAlpha=m.a*1.6;c.beginPath();c.moveTo(hd[0],hd[1]);c.lineTo(hd[0],hd[1]-200);line('#6a6a72',5);c.beginPath();c.arc(hd[0],hd[1]-196,115,Math.PI,0);c.closePath();fill('#2c2c33')})}
    man(h);
    if(r>0)hold(()=>{c.setTransform(1,0,0,1,0,0);const g=c.createLinearGradient(0,0,0,760);g.addColorStop(0,`rgba(26,27,34,${.95*r})`);g.addColorStop(1,'rgba(26,27,34,0)');c.fillStyle=g;c.fillRect(0,0,W,760);
      c.strokeStyle='#a3abbd';c.lineWidth=2.4;for(let i=0;i<280;i++){const v=1900+rnd(i)*900,x=((rnd(i+11)*1500-t*240)%1500+1500)%1500-200,y=((rnd(i+3)*2300+t*v)%2300)-200;c.globalAlpha=.32*r*(.35+.65*rnd(i+7));c.beginPath();c.moveTo(x,y);c.lineTo(x-26,y+74);c.stroke()}})})};

// ---- THE MOUNTAIN: night, a zigzag path, every step stays lit; at the top, dawn
const DXm=120,DYm=-40,TM=12,MX=u=>{const g=Math.floor(Math.max(0,u)/TM),f=Math.max(0,u)-g*TM;return DXm*(g%2?TM-f:f)},MY=u=>DYm*Math.max(0,u),MD=u=>Math.floor(Math.max(0,u-.01)/TM)%2?-1:1;
FILM.mountain=t=>{const P={x:MX,y:MY,d:MD},hm=q=>withPath(P,()=>walk(q,F.W)),h=hm(t),rest=io(seg(t,F.rest,.3))*(1-io(seg(t,F.rest+1.5,.4)));
  h.lean+=34*rest;h.nod+=24*rest;h.A=h.A.map(a=>[lerp(a[0],36,rest),lerp(a[1],8,rest)]);armsUp(h,io(seg(t,F.top+.25,.6)));
  const S=[MX(F.N),MY(F.N)],wide=sm(seg(t,F.top+.3,2.8)),[fx,fy]=chase(t,q=>{const m=hm(q);return [MX(m.u),MY(m.u)-200]}),dawn=io(seg(t,F.top,2.5));
  const z=Math.exp(lerp(Math.log(.95),Math.log(.2),wide)),cx=lerp(fx,S[0]*.5+250,wide),cy=lerp(fy,S[1]*.55+250,wide);
  stage(t,{z,cx,cy,warm:.45*dawn,wy:420,count:[Math.round(h.u*96).toLocaleString('en-US'),'METERS',dawn,1],handle:F.final},()=>{
    hold(()=>{c.globalCompositeOperation='lighter';halo(S[0]+500,S[1]-700,3300,.55*dawn)});
    hold(()=>{c.beginPath();c.moveTo(-5200,600);c.lineTo(S[0]-2100,S[1]+520);c.lineTo(S[0]-1300,S[1]+900);c.lineTo(S[0]+2300,S[1]+280);c.lineTo(S[0]+5600,600);c.closePath();fill('#0b0b0f')});
    hold(()=>{const g=c.createLinearGradient(0,S[1]-120,0,700);g.addColorStop(0,'#1a1a20');g.addColorStop(1,BG);c.fillStyle=g;c.beginPath();c.moveTo(-3200,600);c.lineTo(S[0]-260,S[1]+30);c.lineTo(S[0],S[1]-110);c.lineTo(S[0]+300,S[1]+60);c.lineTo(S[0]+3400,600);c.closePath();c.fill()});
    hold(()=>{c.globalCompositeOperation='lighter';c.beginPath();c.moveTo(S[0]-700,S[1]+290);c.lineTo(S[0]-260,S[1]+30);c.lineTo(S[0],S[1]-110);c.lineTo(S[0]+300,S[1]+60);c.lineTo(S[0]+900,S[1]+520);line(`rgba(${ACC},${.7*dawn})`,9)});
    const pts=[];for(let u=0;u<=h.u;u+=.25)pts.push([MX(u),MY(u)]);pts.push([MX(h.u),MY(h.u)]);glowLine(pts,1,9+8*wide);
    for(let i=0;i<6;i++){const y=MY(6+i*7)-60,x=((t*35+i*900)%3600)-1500;el(x+S[0]*.2,y,1000,80,'rgba(150,155,170,.045)')}
    man(h)})};

// ---- THE RACE: he falls at the start, gets up; one by one the others stop; he finishes
FILM.run=t=>{const path=FLAT(0,1,130),wk=q=>pz(withPath(path,()=>walk(q,F.W)));let h=wk(t);
  const fall=io(seg(t,F.fall,.18))*(1-io(seg(t,F.up,.5)));if(fall>0)h=mixm(h,kneelAt(path.x(7)+20),fall);armsUp(h,io(seg(t,F.fin+.25,.5)));
  const [fx]=chase(t,q=>[wk(q).x+230,0]),wide=sm(seg(t,F.fin+.4,2.5)),z=lerp(.78,.5,wide),X=path.x(F.Nf)+60,win=io(seg(t,F.fin,.8));
  stage(t,{z,cx:fx,cy:-250,warm:.5*win,wy:760,count:[(Math.min(1,Math.max(0,h.u)/F.Nf)*42.2).toFixed(1),'KM',win,1],handle:F.final},()=>{
    rr(fx-2500,-2,5000,4,2,'#2a2a2f');for(let i=Math.floor((fx-1500)/650);i<Math.floor((fx+1500)/650);i++)rr(i*650,-2,6,16,2,'#3a3a42');
    if(t<F.fin)hold(()=>{c.globalCompositeOperation='lighter';halo(X,-150,400,.35);rr(X-5,-290,10,290,4,GOLD)});
    else{const q=t-F.fin;hold(()=>{c.globalCompositeOperation='lighter';halo(X,-150,400+600*win,.5*win);c.globalAlpha=cl(1-q/1.2);at(X-60*q,-200-260*q,1,-q*2,()=>rr(-5,-80,10,160,4,GOLD));at(X+60*q,-90+180*q,1,q*2,()=>rr(-5,-80,10,160,4,GOLD))});sparks(X,-160,q,7)}
    for(const o of F.others){let m=pz(withPath(path,()=>walk(t,o.W)));if(t>=o.stop){const s0=pz(withPath(path,()=>walk(o.stop,o.W)));m=mixm(s0,sitAt(s0.x),io(seg(t,o.stop,.6)))}m.a=.28;man(m)}
    man(h)})};

// ---- THE STONES: one stone a day; walls, a roof, the light comes on
FILM.stones=t=>{const M=F.B.length,laid=F.T.filter(x=>t>=x).length,c1=FLAT(-700,1,92),inn=FLAT(-380,1,95);
  let h;if(t<3.4){h=pz(withPath(c1,()=>walk(t,F.W)));const b=io(seg(t,2.6,.3))*(1-io(seg(t,3.05,.3)));h.lean+=26*b;h.nod+=18*b;h.A=h.A.map(a=>[lerp(a[0],70,t<3.0?1:1-b),lerp(a[1],40,t<3.0?1:1-b)])}
  else if(t<F.walkin)h=pz(stand(-380,1));else{const W2=[[F.walkin,0],[F.walkin+.4,1],[F.walkin+.8,2],[F.walkin+1.2,3],[F.walkin+1.6,4]];h=pz(withPath(inn,()=>walk(t,W2)));h.a=1-.25*io(seg(t,F.walkin+1.4,.6))}
  const lapse=t>5.6&&t<F.roof,L=io(seg(t,F.light,1)),D=Math.round(365*laid/M),wide=io(seg(t,3.3,2.2));
  stage(t,{z:lerp(1.12,.78,wide),cx:lerp(-560,-170,wide),cy:lerp(-280,-250,wide),warm:.5*L,wy:820,count:[D,D==1?'DAY':'DAYS',L,1],handle:F.final},()=>{
    rr(-3000,-2,6000,4,2,'#2a2a2f');for(let i=0;i<5;i++)rr(-800+(i%3)*62,-34*(1+Math.floor(i/3)),58,30,4,'#2b2b31');
    for(let i=0;i<laid;i++){const q=t-F.T[i],[x,y]=F.B[i],k=out(cl(q/.18));at(x+30,y+17,[1,k],0,()=>{rr(-28,-15,56,30,4,'#34343b');rr(-26,-14,52,4,2,'#4d4d56')});if(q<.5)hold(()=>{c.globalCompositeOperation='lighter';halo(x+30,y+17,90,.5*(1-q/.5))})}
    if(t>=F.roof){const k=out(cl((t-F.roof)/.45));hold(()=>{c.translate(0,-(1-k)*140);c.globalAlpha=k;c.beginPath();c.moveTo(-350,-306);c.lineTo(350,-306);c.lineTo(0,-530);c.closePath();fill('#1a1a20');c.beginPath();c.moveTo(-350,-306);c.lineTo(0,-530);c.lineTo(350,-306);line('#3a3a42',6)})}
    if(L>0)hold(()=>{c.globalCompositeOperation='lighter';for(const [x,y,w,hh] of [[-240,-238,120,102],[120,-238,120,102],[-60,-170,120,170]]){rr(x,y,w,hh,3,`rgba(${ACCH},${.85*L})`);halo(x+w/2,y+hh/2,260,.45*L)}
      c.beginPath();c.moveTo(-60,0);c.lineTo(60,0);c.lineTo(260,40);c.lineTo(-260,40);c.fillStyle=`rgba(${ACC},${.2*L})`;c.fill()});
    if(lapse)for(let k=0;k<5;k++){const ph=t*6.5+k*1.25,x=-700+(Math.sin(ph)*.5+.5)*330,m=stand(x,Math.cos(ph)>0?1:-1,{A:[[70,40],[70,40]],lean:8});m.a=.16;m.hair=false;man(m)}
    else{if(t<3.0){const hd=hands(h)[0];rr(hd[0]-6,hd[1]-26,56,30,4,'#34343b')}man(h)}
    for(const o of F.others){if(t<o)continue;const W=[[o,0]];for(let i=1;i<8;i++)W.push([o+i*.42,i]);const m=withPath(FLAT(-1500,1,110),()=>walk(t,W));m.a=.34*io(seg(t,o,.6));man(m)}})};

// ---- THE KITE: it lifts and crashes, again and again; one time the wind holds it
function kiteShape(gold,a){c.globalAlpha=a;c.beginPath();c.moveTo(0,-72);c.lineTo(50,0);c.lineTo(0,92);c.lineTo(-50,0);c.closePath();
  if(gold){const g=c.createLinearGradient(0,-72,0,92);g.addColorStop(0,HOT);g.addColorStop(.4,GOLD);g.addColorStop(1,DEEP);c.fillStyle=g}else c.fillStyle='#d9d5cb';c.fill();
  c.beginPath();c.moveTo(0,-72);c.lineTo(0,92);c.moveTo(-50,0);c.lineTo(50,0);line(gold?'rgba(255,255,255,.55)':'#a9a69f',3);c.globalAlpha=1}
FILM.kite=t=>{const path=FLAT(0,1,120),hk=q=>withPath(path,()=>walk(q,F.W)),h=hk(t),win=t>=F.win,wk=cl((t-F.win)/3.2);
  let tr=null;for(const p of F.tries)if(t>=p[0])tr=p;const done=F.tries.filter(p=>t>=p[0]).length+(win?1:0);
  const hand=()=>{const x=hands(h);return x[1]};let kx,ky,rot,air;
  if(win){const hx=hk(Math.min(t,F.stop)).x,e=out(wk);kx=hx-280-520*e+40*Math.sin(t*1.3);ky=-140-1450*e+50*Math.sin(t*1.7);rot=.25*Math.sin(t*2.2);air=1}
  else if(tr){const [a,b]=tr,k=cl((t-a)/(b-a)),hx=hk(Math.min(t,b)).x;air=k<1?1:0;kx=hx-280-140*Math.sin(Math.PI*k);ky=-Math.max(0,760*Math.sin(Math.PI*Math.min(1,k))*(1-.25*k))-8;rot=k<1?.35*Math.sin(t*7)+(k>.7?(k-.7)*5:0):1.45}
  else{kx=h.x-300;ky=-8;rot=1.45;air=0}
  h.A[1]=[lerp(h.A[1][0],-50,air||(win?1:0)),lerp(h.A[1][1],-80,air||(win?1:0))];if(win&&t>F.stop){const e=io(seg(t,F.stop,.6));h.A[0]=[lerp(h.A[0][0],-20,e),lerp(h.A[0][1],-60,e)]}
  const [fx]=chase(t,q=>[hk(q).x+60,0]),wide=sm(seg(t,F.win+.6,2.8)),z=lerp(.74,.42,wide),cy=lerp(-330,-980,wide),glow=io(seg(t,F.win+1.2,1.6));
  stage(t,{z,cx:lerp(fx,fx-380,wide),cy,warm:.5*glow,wy:520,count:[done,done==1?'TRY':'TRIES',glow,1],handle:F.final},()=>{
    rr(fx-3000,-2,6000,4,2,'#2a2a2f');for(let i=-8;i<9;i++){const gx=Math.floor(fx/140)*140+i*140;c.beginPath();c.moveTo(gx,0);c.lineTo(gx+8,-26-14*rnd(i+Math.floor(fx/140)));line('#25252b',4)}
    for(const p of F.tries){if(t<p[1]||(tr&&tr[0]>p[0]&&false))continue}
    const hd=hand();if(glow>0){const pts=[];for(let q=Math.max(F.win,t-1.6);q<=t;q+=.08){const e=out(cl((q-F.win)/3.2)),hx=hk(Math.min(q,F.stop)).x;pts.push([hx-280-520*e+40*Math.sin(q*1.3),-140-1450*e+50*Math.sin(q*1.7)+80])}glowLine(pts,glow*.8,7)}
    c.beginPath();c.moveTo(...hd);c.quadraticCurveTo((hd[0]+kx)/2,Math.max(hd[1],ky)+60*(1-air*.6),kx,ky+80);line('rgba(220,214,200,.55)',2.5);
    if(glow>0)hold(()=>{c.globalCompositeOperation='lighter';halo(kx,ky,420,.55*glow)});
    for(let j=0;j<5;j++){const q=j/5;el(kx+12*Math.sin(t*5+j)-20*j*air,ky+92+34*j,9,6,glow>0?GOLD:'#a9a69f')}
    at(kx,ky,1,rot,()=>kiteShape(glow>0,1));
    man(h)})};

// ---- THE PAPER PLANE: it dives into the ground, again and again; the pile grows; the last one flies
const PLAN=(gold,a)=>{c.globalAlpha=a;c.beginPath();c.moveTo(38,0);c.lineTo(-28,-16);c.lineTo(-14,0);c.lineTo(-28,14);c.closePath();fill(gold?GOLD:'#e8e4da');c.beginPath();c.moveTo(38,0);c.lineTo(-14,0);line(gold?HOT:'#b9b3a5',2);c.globalAlpha=1};
FILM.plane=t=>{const T=F.T,L=F.last,thr=[...T,L],tn=thr.filter(x=>t>=x).length,fly=t>=L,fk=io(seg(t,L+.3,1.6));
  let A=[[8,18],[-8,6]];const nx=thr.find(x=>x>t+.0001),pv=[...thr].reverse().find(x=>x<=t);
  if(nx!==undefined){const fold=io(seg(t,nx-.95,.3))*(1-io(seg(t,nx-.42,.12))),back=io(seg(t,nx-.42,.3));A=[[lerp(lerp(8,48,fold),-62,back),lerp(lerp(18,104,fold),-96,back)],[lerp(-8,44,fold),lerp(6,112,fold)]]}
  if(pv!==undefined){const k=1-io(seg(t,pv+.05,.45));A[0]=[lerp(A[0][0],104,k),lerp(A[0][1],84,k)]}
  const h=pz(stand(0,1,{A,lean:6,nod:fly?-8*fk:4}));
  const px=t=>60+680*(t-L),py=t=>-330-140*(t-L)+46*Math.sin((t-L)*2.4),gx=fly?lerp(260,px(t)-80,fk):260;
  stage(t,{z:lerp(.82,.52,fk),cx:gx,cy:lerp(-300,-440,fk),warm:.5*fk,wy:620,count:[tn,tn==1?'TRY':'TRIES',fk,1],handle:F.final},()=>{
    rr(gx-3000,-2,7000,4,2,'#2a2a2f');
    if(fk>0)hold(()=>{c.globalCompositeOperation='lighter';halo(px(t)+900,-1100,1800,.5*fk)});
    T.forEach((x,i)=>{const q=t-x;if(q<0)return;const fl=.55+.02*i,d=240+i*26,e=cl(q/fl);
      if(e<1){const X=60+d*e,Y=-330+330*e*e;at(X,Y,1,Math.atan2(660*e,d),()=>PLAN(false,1))}
      else at(60+d+18*(rnd(i)-.5),-9-4*rnd(i+3),1,.45+.4*(rnd(i+7)-.5),()=>PLAN(false,.8))});
    if(nx!==undefined&&t>nx-.95&&t<nx){const hd=hands(h)[0];at(hd[0]+10,hd[1]-6,.9,-.3,()=>PLAN(nx==L,.95))}
    if(fly){const pts=[];for(let q=L;q<=t;q+=.06)pts.push([px(q),py(q)]);glowLine(pts,1,6);hold(()=>{c.globalCompositeOperation='lighter';halo(px(t),py(t),220,.6)});
      at(px(t),py(t),1.15,-.18+.12*Math.cos((t-L)*2.4),()=>PLAN(true,1))}
    man(h)})};

function scene(t){FILM[F.scene](t)}

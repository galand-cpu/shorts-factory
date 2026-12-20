// Unstoppable Steps, almost wordless films: black, one white figure, one object, a few words, gold at the payoff.
// STORY.film = {scene, ...timeline made by worker/film.py}. Everything is a pure function of t; feet never slide.
const WHITE='#F6F3EB',FAR='#A9A69F',GOLD='#FFC553',HOT='#FFF0C2',F=STORY.film,TX=STORY.texts||[];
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
    el(he[0],he[1],43,45,WHITE);const g=c.createRadialGradient(he[0]+s*14,he[1]-16,6,he[0],he[1],48);g.addColorStop(0,'rgba(255,255,255,.9)');g.addColorStop(1,'rgba(120,112,100,.28)');c.beginPath();c.ellipse(he[0],he[1],43,45,0,0,7);c.fillStyle=g;c.fill();
    ar(m.A[0],WHITE)})}
// ---- light, dust, words
function halo(x,y,r,a,col='255,190,80'){if(a<=0)return;const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(${col},${a})`);g.addColorStop(.35,`rgba(${col},${a*.38})`);g.addColorStop(1,`rgba(${col},0)`);c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)}
function dust(t,px,py,a){for(let i=0;i<70;i++){const z=.25+rnd(i)*.75,x=((rnd(i+90)*1300-px*z*.35+t*9*z)%1300+1300)%1300-110,y=((rnd(i+40)*2100-py*z*.35-t*14*z)%2100+2100)%2100-90;
  c.globalAlpha=a*z*(.35+.65*Math.abs(Math.sin(t*.8+i)));el(x,y,1.2+2.4*z,1.2+2.4*z,i%3?'#8f8b80':GOLD)}c.globalAlpha=1}
function words(t){for(const w of TX){const k=io(seg(t,w.t,.35))*(1-io(seg(t,w.t+w.d-.3,.3)));if(k<=0)continue;
  hold(()=>{c.globalAlpha=k;txt(w.say,540,(w.y||1430)+18*(1-k),w.size||60,w.gold?GOLD:'#FFFFFF',{f:'Montserrat',w:800,max:900,st:'rgba(4,4,7,.85)',sw:16})})}}
function count(n,label,warm,a=1){hold(()=>{c.globalAlpha=a;txt(String(n),540,262,124,warm>0?blendc(warm):'#F6F3EB');txt(label.split('').join('\u200a\u200a'),540,350,30,'#8d8a84',{f:'Montserrat',w:800})})}
const blendc=k=>`rgb(${[[246,255],[243,197],[235,83]].map(([a,b])=>Math.round(lerp(a,b,cl(k)))).join(',')})`;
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
function slab(x,y,k,pulse,rot=0,dim=0){at(x,y,1,rot,()=>{c.globalAlpha=k;const g=c.createLinearGradient(0,-2,0,24);g.addColorStop(0,dim?'#dedad0':HOT);g.addColorStop(.25,dim?'#8d8a84':GOLD);g.addColorStop(1,dim?'#2b2a2c':'#7a4a12');rr(-66,0,132,24,7,g);
  c.globalAlpha=k*(.5+.5*pulse);rr(-62,0,124,5,3,dim?'#fff':'#FFF8E4')});c.globalAlpha=1}
const follow=t=>{let x=0,y=0,w=0;for(let i=0;i<14;i++){const q=Math.max(0,t-.5+i*.05),h=hero(q),g=1+i*.15;x+=(SX(h.u)+SD(h.u)*60)*g;y+=SY(h.u)*g;w+=g}return [x/w,y/w-185]};
const FILM={};
FILM.stairs=t=>{const L=litAt(),h=hero(t),X=F.fall,top=F.up2[F.up2.length-1][1],wide=sm(seg(t,F.pull,F.top-F.pull+.5)),[fx,fy]=follow(t);
  const z0=1.4-.26*io(seg(t,4,3))+.2*io(seg(t,X.t,.8))-.16*io(seg(t,F.up2[1][0],1.2)),z=Math.exp(lerp(Math.log(z0),Math.log(.235),wide))*(1+.03*seg(t,F.top+.5,3)),
    cx=lerp(fx,DX*TURN/2,wide),cy=lerp(fy,SY(top)/2+340,wide),shake=14*Math.exp(-Math.max(0,t-X.t-X.d)*9)*(t>X.t+X.d?1:0);
  c.fillStyle='#050507';c.fillRect(0,0,W,H);const lit=Object.values(L).filter(q=>q<t).length;
  halo(540,960,1250,.05+.05*seg(t,0,2),'120,122,150');halo(540,lerp(1000,520,wide),1100,.02+.0035*Math.min(lit,60),'255,170,60');
  const en=io(seg(t,F.top-.1,1));if(en>0){hold(()=>{c.globalCompositeOperation='lighter';const tx=540+(SX(top)-cx)*z,ty=880+(SY(top)-cy)*z-30;for(let i=0;i<14;i++){const a=i*.449+t*.045,w=.05+.05*rnd(i);c.beginPath();c.moveTo(tx,ty);c.lineTo(tx+Math.cos(a-w)*1500,ty+Math.sin(a-w)*1500);c.lineTo(tx+Math.cos(a+w)*1500,ty+Math.sin(a+w)*1500);const g=c.createRadialGradient(tx,ty,20,tx,ty,900);g.addColorStop(0,`rgba(255,200,100,${.17*en})`);g.addColorStop(1,'rgba(255,190,80,0)');c.fillStyle=g;c.fill()}halo(tx,ty,620,.6*en)})}
  dust(t,cx,cy,.55);
  hold(()=>{c.translate(540+boil(t,1,shake),880+boil(t,2,shake));c.scale(z,z);c.translate(-cx,-cy);
    for(const n in L){const q=t-L[n];if(q<0)continue;const pu=Math.exp(-q*2.6),x=SX(+n),y=SY(+n);
      if(+n==X.n){const b=t-X.t;if(b>1.6)continue;if(b>0){for(const s of[-1,1])hold(()=>{c.beginPath();c.rect(s<0?-9999:x+s*0,-99999,99999,199999);at(x+s*(34+60*b),y+1500*b*b,[.5,1],s*b*2.2,()=>slab(0,0,cl(1-b*.8),0))});continue}}
      c.globalCompositeOperation='lighter';halo(x,y+8,lerp(170,330,pu)*(wide>.5?1.5:1),+n?lerp(.16+.1*wide,.75,pu):.12,+n?'255,185,75':'190,195,220');c.globalCompositeOperation='source-over';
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
function stage(t,o,draw){c.fillStyle='#050507';c.fillRect(0,0,W,H);halo(540,960,1250,.1,'120,122,150');
  if(o.warm>0)halo(540,o.wy||760,1300,.5*o.warm,'255,170,60');if(o.flick>0)halo(540,700,1500,o.flick,'110,140,210');dust(t,o.cx,o.cy,.5);
  hold(()=>{c.translate(540+boil(t,1,o.shake||0),880+boil(t,2,o.shake||0));c.scale(o.z,o.z);c.translate(-o.cx,-o.cy);draw()});
  vig();if(o.count)count(...o.count);words(t);if(o.handle)handle(t,o.handle)}
const daysAt=t=>kf(t,F.days)[0],flicker=(t,amp=.07)=>{const D=daysAt(t),r=(daysAt(t+.05)-daysAt(t-.05))*10;return cl(r/60)*amp*Math.max(0,Math.cos(D*Math.PI*2))};
function stand(x,s,o={}){return {x,y:-205+(o.dy||0),s,u:0,f:[[x+8*s,0,0],[x-12*s,0,0]],lean:o.lean??2,nod:o.nod||0,A:o.A||[[-8,6],[8,18]],a:o.a??1}}
function hands(m){const s=m.s||1,L=rad(m.lean||0)*s,sh=[m.x+Math.sin(L)*128,m.y-Math.cos(L)*128+16];return m.A.map(a=>arm(sh,a,s)[2])}
function sparks(x,y,q,n,col=GOLD){if(q<0||q>1.3)return;for(let i=0;i<14;i++){const v=rnd(n*31+i),g=rnd(n*17+i*3);c.globalAlpha=(1-q/1.3)*.9;el(x+(v-.5)*(90+240*q),y-(110+210*g)*q+150*q*q,3.4*(1-q/1.6)+1,3.4*(1-q/1.6)+1,g>.5?HOT:col)}c.globalAlpha=1}
let SPR;function spr(){if(SPR)return SPR;SPR=document.createElement('canvas');SPR.width=SPR.height=128;const x=SPR.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,64);
  g.addColorStop(0,'rgba(255,244,214,1)');g.addColorStop(.1,'rgba(255,205,110,.95)');g.addColorStop(.35,'rgba(255,170,60,.28)');g.addColorStop(1,'rgba(255,160,60,0)');x.fillStyle=g;x.fillRect(0,0,128,128);return SPR}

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
    for(let j=0;j<2;j++){const t0=F.walkby+j*.5;if(t<t0||t>t0+4.6)continue;const Wk=[];for(let i=0;i<18;i++)Wk.push([t0+i*.32,i]);
      const p=withPath(FLAT(1100+j*170,-1,135),()=>walk(t,Wk));p.a=.22*(1-seg(t,t0+3.6,1));if(t>t0+1.2&&t<t0+2.2)p.nod=16;man(p)}
    if(water){const h=hands(m)[0];for(let i=0;i<6;i++){const q=(t*1.4+i/6)%1;el(lerp(h[0]+12,4,q),lerp(h[1]+6,-6,q*q),5,7,HOT)}}
    man(m)})};

// ================= ONE LIGHT: sharing a flame does not make it smaller
const CX=i=>i*230;let FIELD;
function field(){if(FIELD)return FIELD;FIELD=[];for(let k=0;k<1700;k++){const a=rnd(k*3.1+.5)*Math.PI*2,r=Math.pow(rnd(k*7.7+.2),.6)*9500,x=1700+Math.cos(a)*r,y=-2600+Math.sin(a)*r*.78;
  if(y>-160)continue;const dx=Math.max(0,Math.max(-x,x-3450));FIELD.push([x,y,Math.hypot(dx,y)])}return FIELD}
function candle(h,k,t,i){rr(h[0]-6,h[1]-32,12,36,4,'#ebe6da');if(k<=0)return;const fl=1+.12*Math.sin(t*13+i*2)+.07*Math.sin(t*23+i);
  hold(()=>{c.globalCompositeOperation='lighter';halo(h[0],h[1]-50,320*k,.42*k);halo(h[0],h[1]-50,90,.6*k,'255,230,170')});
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
  c.fillStyle='#050507';c.fillRect(0,0,W,H);dust(t,0,0,.4);
  // top: the one who trains
  halo(540,430,900,.06+.5*pay+fl,'255,170,60');
  const zt=lerp(1.35,.6,pay),cyt=lerp(-ph-250,-ph*.55-200,pay);
  panel(0,900,zt,0,cyt,()=>{rr(-3000,-2,6000,4,2,'#2a2a2f');
    const nb=Math.floor(ph/34);for(let i=0;i<=nb;i++){const y=-Math.min(ph,(i+1)*34),hh=Math.min(34,ph-i*34);if(hh<=1)break;const g=c.createLinearGradient(0,y,0,y+hh);g.addColorStop(0,i==nb?HOT:GOLD);g.addColorStop(1,'#7a4a12');rr(-82,y,164,hh-3,5,g)}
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
  hold(()=>{c.globalCompositeOperation='lighter';const g=c.createLinearGradient(0,900,0,1920);g.addColorStop(0,`rgba(255,170,60,${.35*mg})`);g.addColorStop(1,'rgba(255,170,60,0)');c.fillStyle=g;c.fillRect(0,900,W,1020)});
  hold(()=>{c.globalAlpha=1-.7*mg;rr(0,900,W,120,0,'#050507');c.globalAlpha=(1-.7*mg)*.6;rr(80,900,920,2,1,GOLD);rr(80,1018,920,2,1,GOLD)});
  vig();txt(String(Dn),540,950,92,pay>0?blendc(pay):'#F6F3EB');txt((Dn==1?'DAY':'DAYS').split('').join('\u200a\u200a'),540,1002,26,'#8d8a84',{f:'Montserrat',w:800});words(t);handle(t,F.final,250)};

function scene(t){FILM[F.scene](t)}

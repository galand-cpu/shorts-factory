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
const SX=u=>{const g=Math.floor(Math.max(0,u)/TURN),f=u-g*TURN;return DX*(g%2?TURN-f:f)},SY=u=>DY*u,SD=u=>Math.floor(Math.max(0,u-.01)/TURN)%2?-1:1;
// a walk is a list of footfalls [time, step]; returns hips, feet and arms at time t
function walk(t,W,st={}){let i=0;while(i<W.length-1&&t>=W[i+1][0])i++;const [t0,n]=W[i],nx=W[i+1],pv=i?W[i-1][1]:n,foot=i%2;
  let u=n,sw=[SX(n)-16,SY(n),0],run=0,air=0;
  if(!nx){const k=sm(seg(t,t0,.4));u=lerp((n+pv)/2,n,k);sw=step(pv,n,k,26);run=1-k}
  else{const gap=nx[0]-t0,m=nx[1];
    if(gap>.85){const a=sm(seg(t,t0,.5)),b=seg(t,nx[0]-.6,.6);u=lerp(lerp((n+pv)/2,n,a),(n+m)/2,sm(b));sw=b>0?step(n,m,b,46):step(pv,n,a,24);run=b*.6}
    else{const k=(t-t0)/gap;u=lerp((pv+n)/2,(n+m)/2,k);sw=step(pv,m,k,40+60*(m-n>1));run=cl(.5/gap*.5,.35,1);air=(m-n>1?95:16)*Math.sin(Math.PI*k)*run}}
  const s=SD(u),ph=Math.sin(Math.PI*(u+.5))*(foot?1:1),stance=[SX(n)+(i&&nx&&nx[0]-t0<.85?0:8)*s,SY(n),0],f=foot?[sw,stance]:[stance,sw];
  const sg=34*ph*run,bend=20+55*run;
  return {x:SX(u),y:SY(u)-212+64*run-air+3*Math.sin(t*2.1),s,u,f,lean:4+9*run,nod:st.nod||0,A:[[-sg,-sg+bend],[sg,sg+bend]],run}}
function step(a,b,k,h){const e=sm(k);return [lerp(SX(a),SX(b),e),lerp(SY(a),SY(b),e)-h*Math.sin(Math.PI*Math.pow(k,.85)),-18*Math.sin(Math.PI*k)]}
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
function scene(t){FILM[F.scene](t)}

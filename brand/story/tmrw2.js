// Tomorrow Explained: cinematic motion graphics. Deep night-blue space, neon lines traced with light, HUD panels,
// parallax future cities, robots, AI networks and a turning globe. Loaded before explain.js and kit.js.
const TMC={b:'#3ee8ff',r:'#ff4fd8',y:'#ffb547',t:'#7dff9b',p:'#9d7bff',g:'#2a3a66',w:'#16244a',s:'#f2c7a5',d:'#0b1226',k:'#ff6fa8',ink:'#e9f4ff'};
const glowT=(s,x,y,col,blur=18)=>{c.shadowColor=col;c.shadowBlur=blur;c.fillText(s,x,y);c.shadowBlur=0};
const GLY='01<>/\\#$%&*+=?ABCDEFXYZ';
const SK={
  bgC:'#050915',inkC:TMC.ink,accC:TMC.b,head:'Oswald',hw:700,body:'Montserrat',bw:800,caps:true,lw:4,fillA:.38,
  col:k=>TMC[k]||TMC.g,
  ink(p,k,col,w){if(!ptrace(p,k))return;c.lineCap=c.lineJoin='round';c.strokeStyle=col===TMC.ink?TMC.b:col;c.globalAlpha*=1;
    const a=c.globalAlpha;c.globalAlpha=a*.22;c.lineWidth=w*4.2;c.stroke();c.globalAlpha=a;c.lineWidth=w;c.stroke()},
  bg(t,i){const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,'#050915');g.addColorStop(.55,'#0a1430');g.addColorStop(1,'#060b1c');c.fillStyle=g;c.fillRect(-80,-80,W+160,H+160);
    const hz=H*(PORT?.66:.62);hold(()=>{c.strokeStyle='rgba(62,232,255,.13)';c.lineWidth=2;for(let n=-14;n<=14;n++){c.beginPath();c.moveTo(W/2+n*40,hz);c.lineTo(W/2+n*W*.22,H+60);c.stroke()}
      for(let n=0;n<10;n++){const f=((n+t*.35)%10)/10,y=hz+(H+60-hz)*f*f;c.globalAlpha=.25+f*.5;c.beginPath();c.moveTo(-60,y);c.lineTo(W+60,y);c.stroke()}});
    hold(()=>{for(let n=0;n<70;n++){const x=rnd(n*3.1+1)*W,y=rnd(n*7.3+2)*hz,tw=.35+.65*Math.abs(Math.sin(t*(.6+rnd(n)*1.4)+n));c.globalAlpha=.55*tw;c.fillStyle=n%9?'#cfe8ff':TMC.b;c.fillRect(x,y,2.4,2.4)}});
    const v=c.createRadialGradient(W/2,H*.45,Math.min(W,H)*.35,W/2,H*.45,Math.max(W,H)*.75);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(0,0,8,.55)');c.fillStyle=v;c.fillRect(-80,-80,W+160,H+160)},
  write(s,x,y,size,col,k,o={}){if(k<=0||!s)return;c.font=o.font||`${SK.hw} ${size}px ${SK.head}`;let tw=c.measureText(s).width;const max=o.max||W*.9;
    if(tw>max){const f=max/tw;c.font=c.font.replace(/(\d+(\.\d+)?)px/,(m,a)=>(parseFloat(a)*f).toFixed(1)+'px');tw=max}
    const n=s.length,shown=Math.floor(n*cl(k*4)),str=s.split('').map((ch,j)=>j<shown||ch==' '?ch:GLY[Math.floor(rnd(j*7+Math.floor(k*24))*GLY.length)]).join('');
    hold(()=>{c.fillStyle=col;c.textAlign=o.align||'center';c.textBaseline='middle';c.globalAlpha*=cl(k*3);glowT(str,x,y,col==TMC.ink?'rgba(62,232,255,.55)':col,14)})},
  big(s,x,y,size,k){SK.write(s,x,y,size,TMC.b,k,{font:`700 ${size}px Oswald`})},
  halo(x,y,r,k){hold(()=>{c.translate(x,y);[[1,.4,1],[.82,-.6,.6],[1.12,.25,.35]].forEach(([f,sp,a],n)=>{c.rotate(k*sp);c.globalAlpha=a*cl(k/.8);c.strokeStyle=n==1?TMC.r:TMC.b;c.lineWidth=n?3:5;
      for(let q=0;q<4;q++){c.beginPath();c.arc(0,0,r*f,q*Math.PI/2+.12,q*Math.PI/2+Math.PI/2-.12*(n+1));c.stroke()}})})},
  underline(x,y,w,k){SK.ink([[x-w/2,y],[x+w/2,y]],k,TMC.b,3)},
  qmarks(k){SK.over2(k)},
  over2(k){const a=cl(k/.5),m=36;hold(()=>{c.strokeStyle=TMC.b;c.lineWidth=4;c.globalAlpha=a;[[BOX.x,BOX.y,1,1],[BOX.x+BOX.w,BOX.y,-1,1],[BOX.x,BOX.y+BOX.h,1,-1],[BOX.x+BOX.w,BOX.y+BOX.h,-1,-1]].forEach(([x,y,dx,dy])=>{c.beginPath();c.moveTo(x+dx*m*2,y);c.lineTo(x,y);c.lineTo(x,y+dy*m*2);c.stroke()})})},
  panel(x,y,w,h,k,n){if(k<=0)return;const col=n?TMC.r:TMC.b,cut=36,p=[[x+cut,y],[x+w,y],[x+w,y+h-cut],[x+w-cut,y+h],[x,y+h],[x,y+cut],[x+cut,y]];
    hold(()=>{c.globalAlpha=.55*cl(k*2);pfill(p);const g=c.createLinearGradient(x,y,x,y+h);g.addColorStop(0,'rgba(22,40,84,.85)');g.addColorStop(1,'rgba(8,16,40,.85)');c.fillStyle=g;c.fill()});
    SK.ink(p,k,col,3);const sy=y+h*((k*.6)%1);if(k<1.5)hold(()=>{c.globalAlpha=.25*(1-cl(k-.5));c.fillStyle=col;c.fillRect(x,sy,w,4)})},
  vs(x,y,k){if(k<=0)return;hold(()=>{c.translate(x,y);c.scale(back(k),back(k));const p=Array.from({length:7},(_,n)=>[62*Math.cos(n*TAU/6),62*Math.sin(n*TAU/6)]);pfill(p);c.fillStyle='#0b1226';c.fill();
    SK.ink(p,1,TMC.y,4);c.font='700 54px Oswald';c.fillStyle=TMC.y;c.textAlign='center';c.textBaseline='middle';glowT('VS',0,3,TMC.y)})},
  bullet(x,y,r,k,j){const p=Array.from({length:7},(_,n)=>[x+r*Math.cos(n*TAU/6+Math.PI/6),y+r*Math.sin(n*TAU/6+Math.PI/6)]);hold(()=>{c.globalAlpha=.6*k;pfill(p);c.fillStyle='#0d1a3a';c.fill()});SK.ink(p,k,[TMC.b,TMC.r,TMC.y,TMC.t][j%4],3)},
  bar(x,y,w,h,j){if(h<=0)return;const col=[TMC.b,TMC.r,TMC.y,TMC.t][j%4],g=c.createLinearGradient(0,y,0,y+h);g.addColorStop(0,col);g.addColorStop(1,'rgba(20,30,70,.3)');
    hold(()=>{c.globalAlpha=.75;c.fillStyle=g;c.fillRect(x,y,w,h);c.globalAlpha=.35;c.fillStyle='#050915';for(let q=y+14;q<y+h;q+=18)c.fillRect(x,q,w,4)});SK.ink([[x,y],[x+w,y]],1,col,4)},
  ring(x,y,r,f,k){hold(()=>{c.lineWidth=30;c.strokeStyle='rgba(62,232,255,.12)';c.beginPath();c.arc(x,y,r,0,TAU);c.stroke()});SK.ink(S.circ(x,y,r,-Math.PI/2,-Math.PI/2+TAU*f,90),1,TMC.b,30);
    hold(()=>{c.strokeStyle='rgba(62,232,255,.5)';c.lineWidth=3;for(let q=0;q<60;q++){const a=q*TAU/60;c.beginPath();c.moveTo(x+(r+30)*Math.cos(a),y+(r+30)*Math.sin(a));c.lineTo(x+(r+(q%5?38:48))*Math.cos(a),y+(r+(q%5?38:48))*Math.sin(a));c.stroke()}})},
  arrow(a,b,k){SK.ink([a,b],k,TMC.b,3);if(k>0&&k<1)return;const an=Math.atan2(b[1]-a[1],b[0]-a[0]);SK.ink([[b[0]-22*Math.cos(an-.5),b[1]-22*Math.sin(an-.5)],b,[b[0]-22*Math.cos(an+.5),b[1]-22*Math.sin(an+.5)]],1,TMC.b,3)},
  node(x,y,r,k,j){if(k<=0)return;const rr=r*back(cl(k*1.4)),p=Array.from({length:7},(_,n)=>[x+rr*Math.cos(n*TAU/6),y+rr*Math.sin(n*TAU/6)]);hold(()=>{c.globalAlpha=.7;pfill(p);c.fillStyle='#0d1a3a';c.fill()});SK.ink(p,cl(k*1.5),[TMC.b,TMC.r,TMC.y,TMC.t][j%4],4)},
  dot(x,y,k,j){if(k<=0)return;hold(()=>{c.fillStyle=TMC.b;c.shadowColor=TMC.b;c.shadowBlur=24;c.beginPath();c.arc(x,y,14*back(k),0,TAU);c.fill();c.shadowBlur=0;c.globalAlpha=1-cl(k);c.strokeStyle=TMC.b;c.lineWidth=3;c.beginPath();c.arc(x,y,14+60*cl(k),0,TAU);c.stroke()})},
  pan(x,y,k,d){SK.ink(S.circ(x,y-10,90,.15,Math.PI-.15,24),k,TMC.y,4)},
  bubble(x,y,w,h,tx,ty,k){if(k<=0)return;SK.ink([[tx,ty],[x+(tx<x?-w/2:w/2)*.8,y+h/2]],k,TMC.b,2);SK.panel(x-w/2,y-h/2,w,h,k,0)},
  person(x,y,s,mood,k,i,o={}){const id=(SEED+i*41)%997,skin=['#f2c7a5','#d9a074','#b07a52','#7c5236','#5a3a26'][id%5],hair=['#1a1a26','#4a3020','#c99a5a','#2b2b3a'][(id>>2)%4],
    suit=['#1d2e5c','#3a1d5c','#123a4a','#40281a'][(id>>3)%4],pop=out(cl(k/.4)),bob=Math.sin(k*2+i)*4;
    hold(()=>{c.translate(x,y+bob+(1-pop)*60);c.globalAlpha*=pop;c.scale(s,s);if(o.flip<0)c.scale(-1,1);
      const F=(p,col)=>{pfill(p);c.fillStyle=col;c.fill()};
      F(S.rect(-130,70,260,300,90),suit);hold(()=>{c.globalAlpha*=.9;SK.ink(S.bez([110,120],[132,180],[132,260],[128,360]),1,TMC.b,4)});
      F(S.rect(-28,20,56,60,10),skin);F(S.circ(0,-70,104,0,TAU,48),skin);hold(()=>{c.globalAlpha*=.7;SK.ink(S.circ(0,-70,104,-1.1,.9,30),1,TMC.b,4)});
      F(S.circ(0,-78,110,Math.PI*1.02,Math.PI*1.98,28).concat([[96,-120],[40,-150],[-60,-140],[-104,-104]]),hair);
      const bl=((k+i*.7)%3.6)<.12?.1:1,sh=mood=='shocked'?1.4:mood=='confident'?.6:1;
      [-38,38].forEach(ex=>{c.fillStyle='#fff';c.beginPath();c.ellipse(ex,-72,20,24*sh*bl,0,0,TAU);c.fill();c.fillStyle='#0b1226';c.beginPath();c.ellipse(ex+4,-70,10,12*sh*bl,0,0,TAU);c.fill()});
      c.strokeStyle='#0b1226';c.lineWidth=7;c.lineCap='round';c.beginPath();const m=mood;
      if(m=='happy'||m=='love'){c.arc(0,-30,30,.15*Math.PI,.85*Math.PI)}else if(m=='sad'||m=='worried'){c.arc(0,-4,24,1.2*Math.PI,1.8*Math.PI)}else if(m=='shocked'){c.ellipse(0,-20,14,20,0,0,TAU)}
      else if(m=='angry'){c.moveTo(-24,-18);c.lineTo(24,-18)}else if(m=='confident'){c.moveTo(-22,-26);c.quadraticCurveTo(10,-14,28,-34)}else{c.arc(0,-36,22,.25*Math.PI,.75*Math.PI)}c.stroke();
      if(m=='angry'||m=='worried'||m=='thinking'){const a=m=='angry'?.35:m=='worried'?-.3:0;[-1,1].forEach(d=>{c.beginPath();c.moveTo(d*38-24,-112+24*Math.sin(a)*d);c.lineTo(d*38+24,-112-24*Math.sin(a)*d);c.stroke()})}
      if(m=='thinking')[0,1,2].forEach(n=>{const a=cl((k%2.4)*1.6-n*.5);if(a>0){c.globalAlpha=a;c.fillStyle=TMC.b;c.beginPath();c.arc(130+n*34,-210-n*26,8+n*5,0,TAU);c.fill();c.globalAlpha=1}});
      if(m=='shocked'){c.globalAlpha=.8;c.strokeStyle=TMC.y;c.lineWidth=5;[[-150,-160],[150,-160],[0,-230]].forEach(([qx,qy])=>{c.beginPath();c.moveTo(qx*.8,qy*.8);c.lineTo(qx,qy);c.stroke()});c.globalAlpha=1}})},
  caption(ws,a,t,y){const gb=c.createLinearGradient(0,y-150,0,y+130);gb.addColorStop(0,'rgba(5,9,21,0)');gb.addColorStop(.45,'rgba(5,9,21,.82)');gb.addColorStop(1,'rgba(5,9,21,.82)');c.fillStyle=gb;c.fillRect(0,y-150,W,280);c.font='700 74px Oswald';const sp=c.measureText(' ').width,up=ws.map(w=>w.w.toUpperCase()),wd=up.map(w=>c.measureText(w).width),tot=wd.reduce((p,q)=>p+q,0)+sp*(ws.length-1);
    let sc=Math.min(1,960/tot),x=W/2-tot*sc/2;hold(()=>{c.translate(0,y);c.scale(sc,sc);x/=sc;c.textBaseline='middle';c.textAlign='left';
      up.forEach((w,n)=>{c.fillStyle=n==a?TMC.b:n<a?'#e9f4ff':'rgba(233,244,255,.5)';if(n==a)glowT(w,x,0,TMC.b,22);else c.fillText(w,x,0);x+=wd[n]+sp})})},
  handle(t){hold(()=>{c.globalAlpha=.75;c.fillStyle=TMC.b;c.font=`700 ${PORT?28:24}px "Space Mono"`;c.textAlign=PORT?'center':'left';c.textBaseline='middle';
    c.fillText('◆ TOMORROW EXPLAINED',PORT?W/2:70,PORT?150:56)})},
  chapter(title,n,a){if(a<=0)return;hold(()=>{c.globalAlpha=a;const x=110,y=120;c.fillStyle=TMC.b;c.font='700 30px "Space Mono"';c.textAlign='left';c.textBaseline='middle';
    c.fillText('CHAPTER '+String(n).padStart(2,'0'),x,y);SK.ink([[x,y+30],[x+700*a,y+30]],1,TMC.b,3);c.fillStyle='#e9f4ff';c.font='700 66px Oswald';glowT(String(title).toUpperCase(),x,y+90,'rgba(62,232,255,.5)')})},
  endcard(k){const y0=BY-BS*.18;SK.halo(BX,y0,BS*.2,k);icon('atom',BX,y0,BS*.3,cl(k/1.2),{line:TMC.b});
    SK.write('TOMORROW EXPLAINED',BX,BY+BS*.2,PORT?100:110,'#e9f4ff',cl((k-.5)/.7),{font:`700 ${PORT?100:110}px Oswald`,max:BOX.w*.95});
    SK.write('SUBSCRIBE: THE FUTURE, EXPLAINED',BX,BY+BS*.32,PORT?36:40,TMC.b,cl((k-1)/.6),{font:`700 ${PORT?36:40}px "Space Mono"`,max:BOX.w*.95})},
  over(t,i){const l=LN[i];if(/city|globe|end/.test(l.view))return;hold(()=>{c.globalAlpha=.5;SK.over2(1)})},
  views:{
    dna(k,l,i,D){const it=items(l),mode=String(it[0]||'spin').toLowerCase(),cap=it[1]||'',n=PORT?16:22,len=PORT?BOX.h*.78:BOX.w*.86,amp=PORT?BOX.w*.2:BOX.h*.24,ph=k*1.6,cx=BX,cy=PORT?BY-BS*.02:BY-BS*.04;
      const at=(t,s)=>{const u=-len/2+len*t,a=t*TAU*2.2+ph+s*Math.PI,o=Math.sin(a)*amp;return PORT?[cx+o,cy+u,Math.cos(a)]:[cx+u,cy+o,Math.cos(a)]};
      const cutT=mode=='cut'||mode=='fix'?.5:-1,gap=cutT<0?0:out(cl((k-1)/.8))*(mode=='fix'?1-out(cl((k-2.6)/.9)):1)*len*.05;
      const sh=(p,t)=>{if(cutT<0||!gap)return p;const d=t<cutT?-gap:gap;return PORT?[p[0],p[1]+d,p[2]]:[p[0]+d,p[1],p[2]]};
      const BASE=[TMC.b,TMC.r,TMC.y,TMC.t];
      for(let q=0;q<n;q++){const t=(q+.5)/n,a=sh(at(t,0),t),b=sh(at(t,1),t),dep=(a[2]+1)/2;hold(()=>{c.globalAlpha=.35+.55*dep*cl(k/.4);c.lineWidth=PORT?10:12;c.lineCap='round';
        const m=[(a[0]+b[0])/2,(a[1]+b[1])/2];c.strokeStyle=BASE[(q*7+SEED)%4];c.beginPath();c.moveTo(a[0],a[1]);c.lineTo(m[0],m[1]);c.stroke();c.strokeStyle=BASE[(q*7+SEED+2)%4];c.beginPath();c.moveTo(m[0],m[1]);c.lineTo(b[0],b[1]);c.stroke()})}
      [0,1].forEach(s=>{const pts=[];for(let q=0;q<=80;q++){const t=q/80;if(cutT>=0&&gap>2&&Math.abs(t-cutT)<.004){pts.push(null);continue}pts.push(sh(at(t,s),t))}
        let seg=[];const fl=()=>{if(seg.length>1)SK.ink(seg.map(p=>[p[0],p[1]]),cl(k/.7),s?TMC.r:TMC.b,PORT?9:11);seg=[]};pts.forEach(p=>{if(!p)fl();else seg.push(p)});fl()});
      if(cutT>=0){const cp=PORT?[cx,cy]:[cx,cy],kk=cl((k-.4)/.6);hold(()=>{c.globalAlpha=kk;c.translate(cp[0],cp[1]);c.rotate(PORT?Math.PI/2:0);const sx=(1-out(kk))*-500;
        c.shadowColor=TMC.y;c.shadowBlur=30;c.strokeStyle=TMC.y;c.lineWidth=6;c.beginPath();c.moveTo(sx-40,-amp*1.5);c.lineTo(sx+0,-amp*.3);c.moveTo(sx-40,amp*1.5);c.lineTo(sx,amp*.3);c.stroke();
        c.fillStyle=TMC.y;c.beginPath();c.arc(sx,0,14+6*Math.sin(k*9),0,TAU);c.fill()});
        if(mode=='fix'){const g=cl((k-2.4)/.6);hold(()=>{c.globalAlpha=g*(.6+.4*Math.sin(k*6));c.shadowColor=TMC.t;c.shadowBlur=40;c.fillStyle=TMC.t;c.beginPath();c.arc(cp[0],cp[1],22,0,TAU);c.fill()})}}
      for(let q=0;q<26;q++){const x=BOX.x+rnd(q*3.1)*BOX.w,y=BOX.y+((rnd(q*5.7)*BOX.h+k*(20+rnd(q)*40))%BOX.h);c.globalAlpha=.3*rnd(q+.4);c.fillStyle=TMC.b;c.beginPath();c.arc(x,y,2+rnd(q*2)*3,0,TAU);c.fill()}c.globalAlpha=1;
      if(cap)SK.write(String(cap).toUpperCase(),BX,PORT?BOX.y-25:BOX.y+BOX.h-10,PORT?60:64,'#e9f4ff',cl((k-.5)/.6),{max:BOX.w*.92})},
    cell(k,l,i,D){const it=items(l),cap=it[0]||'',z=1+.35*io(cl(k/Math.max(2,D))),R=BS*.38,cx=BX,cy=BY-BS*.06;hold(()=>{c.translate(cx,cy);c.scale(z,z);
      const blob=(r,w,sd,n=90)=>Array.from({length:n+1},(_,q)=>{const a=q/n*TAU;return[Math.cos(a)*(r+w*Math.sin(a*3+sd+k*.8)+w*.6*Math.sin(a*5-sd-k*.5)),Math.sin(a)*(r*.86+w*Math.cos(a*2+sd+k*.6))]});
      const m=blob(R,R*.05,SEED%5);pfill(m);const g=c.createRadialGradient(0,0,R*.1,0,0,R);g.addColorStop(0,'rgba(62,232,255,.10)');g.addColorStop(1,'rgba(62,232,255,.28)');c.fillStyle=g;c.fill();SK.ink(m,cl(k/.8),TMC.b,6);
      for(let q=0;q<5;q++){const a=q*1.3+SEED%3,d=R*(.5+.2*rnd(q)),x=Math.cos(a)*d,y=Math.sin(a)*d*.8;hold(()=>{c.translate(x,y);c.rotate(a+k*.2);const e=S.ell(0,0,R*.13,R*.06,0,TAU,30);pfill(e);c.fillStyle='rgba(255,79,216,.25)';c.fill();SK.ink(e,cl((k-.3-q*.1)/.5),TMC.r,3);
        SK.ink(Array.from({length:9},(_,j)=>[-R*.1+j*R*.025,(j%2?1:-1)*R*.03]),cl((k-.5-q*.1)/.5),TMC.r,2)})}
      for(let q=0;q<40;q++){const a=rnd(q*2.3)*TAU,d=R*(.45+.45*rnd(q*1.7)),x=Math.cos(a+k*.05)*d,y=Math.sin(a+k*.05)*d*.8;c.globalAlpha=.7*cl((k-.6)/.5);c.fillStyle=TMC.y;c.beginPath();c.arc(x,y,4,0,TAU);c.fill()}c.globalAlpha=1;
      const nu=blob(R*.32,R*.02,SEED%7+2,60);pfill(nu);c.fillStyle='rgba(124,92,255,.35)';c.fill();SK.ink(nu,cl((k-.2)/.6),'#a98cff',5);
      for(let q=0;q<6;q++){const pts=Array.from({length:14},(_,j)=>[-R*.2+j*R*.03,Math.sin(j*.9+q*2+k*1.5)*R*.04+(q-2.5)*R*.07]);SK.ink(pts,cl((k-.6-q*.05)/.6),q%2?TMC.b:TMC.r,2)}});
      if(cap)SK.write(String(cap).toUpperCase(),BX,PORT?BOX.y-25:BOX.y+BOX.h-10,PORT?60:64,'#e9f4ff',cl((k-.5)/.6),{max:BOX.w*.92})},
    lab(k,l,i,D){const it=items(l),cap=it[0]||'',gy=PORT?BY+BS*.28:BY+BS*.3,w=BOX.w;
      c.fillStyle='#0a1430';c.fillRect(BOX.x-60,gy,w+120,PORT?180:140);SK.ink([[BOX.x-60,gy],[BOX.x+w+60,gy]],cl(k/.5),TMC.b,4);
      const fx=PORT?[BOX.x+w*.12,BOX.x+w*.3]:[BOX.x+w*.06,BOX.x+w*.17,BOX.x+w*.28];fx.forEach((x,q)=>{const h=PORT?150:170,col=[TMC.r,TMC.y,TMC.b][q%3],kk=cl((k-.2-q*.15)/.5);
        const fl=[[x-18,gy-h],[x+18,gy-h],[x+18,gy-h*.55],[x+62,gy],[x-62,gy],[x-18,gy-h*.55],[x-18,gy-h]];hold(()=>{c.globalAlpha=kk*.55;c.fillStyle=col;c.beginPath();c.moveTo(x-48,gy-h*.18);c.lineTo(x+48,gy-h*.18);c.lineTo(x+62,gy);c.lineTo(x-62,gy);c.fill()});SK.ink(fl,kk,'#cfe3ff',4);
        for(let b=0;b<5;b++){const p=(k*.6+rnd(b+q*9))%1;c.globalAlpha=kk*(1-p);c.strokeStyle=col;c.lineWidth=2;c.beginPath();c.arc(x+(rnd(b*3+q)-.5)*30,gy-h*.18-p*h*.9,5+b,0,TAU);c.stroke()}c.globalAlpha=1});
      const mx=PORT?BOX.x+w*.55:BOX.x+w*.45,ms=PORT?1:1.15;hold(()=>{c.translate(mx,gy);c.scale(ms,ms);const kk=cl((k-.3)/.6);SK.ink(S.rect(-70,-20,140,20,6),kk,'#cfe3ff',4);SK.ink([[-20,-20],[-20,-120],[40,-210],[70,-190],[10,-100],[10,-20]],kk,'#cfe3ff',4);
        SK.ink(S.rect(-60,-110,120,14,4),kk,TMC.b,3);c.globalAlpha=kk*(.5+.5*Math.sin(k*3));c.fillStyle=TMC.b;c.beginPath();c.arc(-20,-125,8,0,TAU);c.fill();c.globalAlpha=1});
      const sx=PORT?BOX.x+w*.62:BOX.x+w*.6,sy=PORT?BOX.y+BOX.h*.08:BOX.y+BOX.h*.04,sw=PORT?w*.36:w*.36,sh2=PORT?BOX.h*.36:BOX.h*.5;SK.panel(sx,sy,sw,sh2,cl((k-.2)/.5),0);
      c.font=`700 ${PORT?26:28}px "Space Mono"`;c.textAlign='left';const L='ACGTTGCAAGTCCGATTACG';for(let r=0;r<(PORT?6:8);r++){let s='';for(let q=0;q<(PORT?11:14);q++)s+=L[(q*3+r*5+Math.floor(k*4)+SEED)%L.length];
        c.globalAlpha=cl((k-.4-r*.08)/.4);c.fillStyle=(r==3&&Math.floor(k*2)%2)?TMC.y:'#9fd8ff';c.fillText(s,sx+24,sy+50+r*(PORT?38:42))}c.globalAlpha=1;
      if(!PORT||BOX.w>800)SK.person(PORT?BOX.x+w*.84:BOX.x+w*.84,gy-(PORT?250:270),PORT?.62:.7,'thinking',k,i,{flip:-1});
      if(cap)SK.write(String(cap).toUpperCase(),BX,PORT?BOX.y-25:BOX.y+BOX.h-10,PORT?60:64,'#e9f4ff',cl((k-.5)/.6),{max:BOX.w*.92})},
    hospital(k,l,i,D){const it=items(l),cap=it[0]||'',gy=PORT?BY+BS*.2:BY+BS*.22,bx=PORT?BOX.x+BOX.w*.42:BOX.x+BOX.w*.4,bw=PORT?BOX.w*.62:BOX.w*.42,kk=cl(k/.6);
      SK.ink(S.rect(bx-bw/2,gy-40,bw,40,10),kk,'#cfe3ff',4);SK.ink([[bx-bw/2,gy-40],[bx-bw/2,gy-150]],kk,'#cfe3ff',5);SK.ink([[bx-bw/2+10,gy],[bx-bw/2+10,gy+90]],kk,'#cfe3ff',4);SK.ink([[bx+bw/2-10,gy],[bx+bw/2-10,gy+90]],kk,'#cfe3ff',4);
      hold(()=>{c.globalAlpha=kk;c.fillStyle='#1d3a6a';c.beginPath();c.roundRect(bx-bw*.25,gy-95,bw*.72,58,26);c.fill();c.fillStyle='#e9f4ff';c.beginPath();c.roundRect(bx-bw/2+14,gy-80,bw*.2,40,16);c.fill();
        c.fillStyle='#d9a074';c.beginPath();c.arc(bx-bw*.32,gy-95,36,0,TAU);c.fill();c.fillStyle='#1a1a26';c.beginPath();c.arc(bx-bw*.32,gy-104,36,Math.PI,TAU);c.fill();
        const br=1+.03*Math.sin(k*2.2);c.fillStyle='#2a4f8a';c.beginPath();c.ellipse(bx+bw*.1,gy-70,bw*.36,30*br,0,Math.PI,TAU);c.fill()});
      const mx=PORT?BOX.x+BOX.w*.08:BOX.x+BOX.w*.6,my=PORT?BOX.y+BOX.h*.06:BOX.y+BOX.h*.04,mw=PORT?BOX.w*.84:BOX.w*.2,mh=PORT?BOX.h*.24:BOX.h*.36;SK.panel(mx,my,mw,mh,cl((k-.2)/.5),0);
      const pts=[];for(let q=0;q<=90;q++){const u=q/90,ph=(u*3-k*.9)%1,p=ph<0?ph+1:ph,y=p>.42&&p<.46?-1:p>.46&&p<.5?.6:p>.5&&p<.53?-.2:0;pts.push([mx+20+u*(mw-40),my+mh*.55+y*mh*.32])}SK.ink(pts,cl((k-.4)/.5),TMC.t,4);
      c.font=`700 ${PORT?40:44}px "Space Mono"`;c.textAlign='right';c.fillStyle=TMC.t;c.globalAlpha=cl((k-.5)/.4);c.fillText(String(72+Math.round(2*Math.sin(k))),mx+mw-24,my+56);c.globalAlpha=1;
      const ix=bx-bw/2-60;SK.ink([[ix,gy+90],[ix,gy-260]],kk,'#cfe3ff',4);SK.ink(S.rect(ix-26,gy-300,52,70,12),kk,TMC.b,3);const dp=(k*.8)%1;c.globalAlpha=kk*(1-dp);c.fillStyle=TMC.b;c.beginPath();c.arc(ix,gy-220+dp*60,6,0,TAU);c.fill();c.globalAlpha=1;
      SK.person(PORT?BOX.x+BOX.w*.82:BOX.x+BOX.w*.9,gy-(PORT?190:300),PORT?.5:.66,'calm',k,i+1,{flip:-1});
      if(cap)SK.write(String(cap).toUpperCase(),BX,PORT?BOX.y-25:BOX.y+BOX.h-10,PORT?60:64,'#e9f4ff',cl((k-.5)/.6),{max:BOX.w*.92})},
    space(k,l,i,D){const it=items(l),v=String(it[0]||'moon').toLowerCase(),cap=it[1]||'',R=BS*(PORT?.34:.4),px=PORT?BX:BOX.x+BOX.w*.3,py=PORT?BY+BS*.2:BY+BS*.06;
      for(let q=0;q<90;q++){c.globalAlpha=(.3+.7*rnd(q*1.9))*(.6+.4*Math.sin(k*2+q));c.fillStyle='#fff';c.fillRect(rnd(q*3.3)*W,rnd(q*7.1)*H,2,2)}c.globalAlpha=1;
      const col={mars:['#c8542f','#5a1a10'],earth:['#2f7fd1','#0a1f4a'],moon:['#c9cfda','#3a4152']}[v]||['#c9cfda','#3a4152'];
      hold(()=>{const g=c.createRadialGradient(px-R*.4,py-R*.4,R*.1,px,py,R);g.addColorStop(0,col[0]);g.addColorStop(1,col[1]);c.fillStyle=g;c.beginPath();c.arc(px,py,R*out(cl(k/.6)),0,TAU);c.fill();c.save();c.clip();
        for(let q=0;q<14;q++){const a=rnd(q*4.1)*TAU,d=rnd(q*2.9)*R*.85,x=px+Math.cos(a+k*.05)*d,y=py+Math.sin(a)*d*.9,r=R*(.04+.08*rnd(q));c.fillStyle='rgba(0,0,0,.22)';c.beginPath();c.arc(x,y,r,0,TAU);c.fill();c.strokeStyle='rgba(255,255,255,.12)';c.lineWidth=2;c.stroke()}
        if(v=='earth'){c.fillStyle='rgba(80,190,120,.7)';for(let q=0;q<6;q++){c.beginPath();c.ellipse(px+((q*R*.6+k*20)%(R*2.4))-R*1.2,py+(rnd(q)-.5)*R,R*.3,R*.16,rnd(q)*3,0,TAU);c.fill()}}c.restore();
        c.shadowColor=col[0];c.shadowBlur=60;c.strokeStyle=col[0];c.globalAlpha=.5;c.lineWidth=3;c.beginPath();c.arc(px,py,R,0,TAU);c.stroke()});
      const oR=R*1.45,a=-1.2+k*.55;hold(()=>{c.globalAlpha=.35;c.setLineDash([10,14]);c.strokeStyle=TMC.b;c.lineWidth=2;c.beginPath();c.ellipse(px,py,oR,oR*.36,-.25,0,TAU);c.stroke();c.setLineDash([])});
      const rx=px+Math.cos(a)*oR*Math.cos(-.25)-Math.sin(a)*oR*.36*Math.sin(-.25),ry=py+Math.cos(a)*oR*Math.sin(-.25)+Math.sin(a)*oR*.36*Math.cos(-.25),dir=Math.atan2(Math.cos(a)*oR*.36,-Math.sin(a)*oR)+(-.25);
      hold(()=>{c.translate(rx,ry);c.rotate(dir+Math.PI);const f=24+10*Math.sin(k*20);const fg=c.createLinearGradient(-50,0,-50-f*3,0);fg.addColorStop(0,TMC.y);fg.addColorStop(1,'rgba(255,79,216,0)');c.fillStyle=fg;c.beginPath();c.moveTo(-48,-12);c.lineTo(-50-f*3,0);c.lineTo(-48,12);c.fill();
        c.fillStyle='#e3eaf5';c.beginPath();c.moveTo(60,0);c.lineTo(20,-20);c.lineTo(-50,-20);c.lineTo(-50,20);c.lineTo(20,20);c.closePath();c.fill();c.fillStyle=TMC.b;c.beginPath();c.arc(14,0,8,0,TAU);c.fill();c.fillStyle=TMC.r;c.fillRect(-50,-32,22,12);c.fillRect(-50,20,22,12)});
      if(!PORT){const sx=BOX.x+BOX.w*.78,sy=BOX.y+BOX.h*.3;hold(()=>{c.translate(sx,sy+Math.sin(k)*10);c.rotate(.3+Math.sin(k*.5)*.1);c.fillStyle='#cfd9ea';c.fillRect(-18,-18,36,36);[[-1],[1]].forEach(([d])=>{c.fillStyle='#1f3f8f';c.fillRect(d>0?24:-104,-14,80,28);c.strokeStyle=TMC.b;c.lineWidth=2;for(let q=1;q<4;q++){c.beginPath();c.moveTo((d>0?24:-104)+q*20,-14);c.lineTo((d>0?24:-104)+q*20,14);c.stroke()}})})}
      if(cap)SK.write(String(cap).toUpperCase(),PORT?BX:BOX.x+BOX.w*.7,PORT?BOX.y+60:BOX.y+BOX.h*.82,PORT?64:66,'#e9f4ff',cl((k-.5)/.6),{max:PORT?BOX.w*.92:BOX.w*.5})},
    road(k,l,i,D){const it=items(l),v=String(it[0]||'self').toLowerCase(),cap=it[1]||'',hz=PORT?H*.38:H*.36,vx=W/2;
      const g=c.createLinearGradient(0,hz,0,H);g.addColorStop(0,'#0b1430');g.addColorStop(1,'#16224a');c.fillStyle=g;c.beginPath();c.moveTo(vx-40,hz);c.lineTo(vx+40,hz);c.lineTo(W*1.3,H);c.lineTo(-W*.3,H);c.fill();
      [-1,1].forEach(s=>SK.ink([[vx+s*40,hz],[vx+s*W*.8,H]],cl(k/.5),TMC.b,4));for(let q=0;q<12;q++){const p=((q/12+k*.35)%1),z=p*p,y=hz+(H-hz)*z,h=(H-hz)*.04*(.3+z*2);[-1,1].forEach(s=>{c.fillStyle='#cfe3ff';c.globalAlpha=.3+.6*z;c.fillRect(vx+s*z*W*.27-4*(1+z*4),y,8*(1+z*4),h)})}c.globalAlpha=1;
      const car=(x,y,s,col,me)=>hold(()=>{c.translate(x,y);c.scale(s,s);c.fillStyle='rgba(0,0,0,.4)';c.beginPath();c.ellipse(0,40,110,16,0,0,TAU);c.fill();c.fillStyle=col;c.beginPath();c.roundRect(-100,-30,200,70,18);c.fill();c.beginPath();c.roundRect(-70,-80,140,60,20);c.fill();
        c.fillStyle='#0b1226';c.beginPath();c.roundRect(-60,-72,120,40,12);c.fill();c.fillStyle=TMC.r;c.shadowColor=TMC.r;c.shadowBlur=20;c.fillRect(-92,-10,40,14);c.fillRect(52,-10,40,14);c.shadowBlur=0;
        if(me){c.fillStyle=TMC.b;c.beginPath();c.arc(0,-90,10,0,TAU);c.fill()}});
      const others=[[-.16,.48,.55,'#6a4bd6'],[.18,.36,.4,'#d6824b'],[.02,.3,.32,'#3aa0b5']];others.forEach(([dx,z,s,col],q)=>{const y=hz+(H-hz)*z+Math.sin(k*1.3+q)*4,x=vx+dx*W*(.4+z);car(x,y,s*(PORT?1.2:1),col,false);
        if(v=='self'){const kk=cl((k-.8-q*.3)/.4),bw=230*s,bh=150*s;hold(()=>{c.globalAlpha=kk;c.strokeStyle=TMC.y;c.lineWidth=3;c.strokeRect(x-bw/2,y-bh*.75,bw,bh);c.font=`700 ${PORT?24:22}px "Space Mono"`;c.fillStyle=TMC.y;c.textAlign='left';c.fillText(['CAR 98%','CAR 95%','VAN 91%'][q],x-bw/2,y-bh*.75-10)})}});
      const my=H*(PORT?.78:.8);if(v=='self'){const p=(k*.9)%1;hold(()=>{c.globalAlpha=.35*(1-p);c.fillStyle=TMC.b;c.beginPath();c.moveTo(vx,my-80);c.arc(vx,my-80,(H-hz)*(.3+p*.9),-Math.PI*.85,-Math.PI*.15);c.closePath();c.fill()})}
      car(vx,my,PORT?1.6:1.4,'#cfd9ea',v=='self');
      if(cap)SK.write(String(cap).toUpperCase(),BX,PORT?BOX.y+60:BOX.y+40,PORT?68:72,'#e9f4ff',cl((k-.5)/.6),{max:BOX.w*.92})},
    city(k,l,i,D){const it=items(l),v=String(it[0]||'night').toLowerCase(),sky={day:['#0e2a5a','#2f6fae'],green:['#1a1440','#c0673a'],night:['#03061a','#0d1a44'],flying:['#060d2e','#203f7a']}[v]||['#03061a','#0d1a44'];
      const g=c.createLinearGradient(0,0,0,H);g.addColorStop(0,sky[0]);g.addColorStop(.7,sky[1]);g.addColorStop(1,'#050915');c.fillStyle=g;c.fillRect(-80,-80,W+160,H+160);const gy=H*(PORT?.64:.8),pan=k*18;
      if(v!='day')for(let n=0;n<50;n++){c.globalAlpha=.6*rnd(n+.3);c.fillStyle='#fff';c.fillRect(rnd(n*5.1)*W,rnd(n*3.7)*gy*.6,2,2)}c.globalAlpha=1;
      [[.45,.35,'#13254f',.3],[.7,.62,'#0c1838',.6],[1,1,'#070f26',1]].forEach(([hf,sp,col,a],L)=>{const n=Math.ceil((W+400)/90);for(let b=-2;b<n;b++){const sd=b*7.3+L*31+SEED%13,w=60+rnd(sd)*90,h=(.15+rnd(sd+1)*.42)*gy*hf,x=b*110-((pan*sp*(L+1))%110)+((L*37)%60)-100,y=gy-h;
        c.fillStyle=col;c.fillRect(x,y,w,h+4);if(rnd(sd+2)>.6){c.beginPath();c.ellipse(x+w/2,y,w/2,w*.3,0,Math.PI,0);c.fill()}
        if(rnd(sd+3)>.7){c.fillRect(x+w/2-3,y-80*hf,6,80*hf);c.fillStyle=(Math.floor(k*2+b)%2)?TMC.r:'#ff8080';c.beginPath();c.arc(x+w/2,y-80*hf,5,0,TAU);c.fill()}
        if(L==2||L==1){c.globalAlpha=a*.85;for(let r=y+18;r<gy-10;r+=26)for(let q=x+10;q<x+w-12;q+=20)if(rnd(q*.13+r*.07+b)>.55){c.fillStyle=rnd(q+r)>.8?TMC.y:'#9fd8ff';c.fillRect(q,r,9,12)}c.globalAlpha=1}
        if(v=='green'&&L==2&&rnd(sd+4)>.4){c.fillStyle='#2f9e6a';[0,1,2].forEach(q=>{c.beginPath();c.arc(x+12+q*(w-24)/2,y-8,16,0,TAU);c.fill()})}}});
      c.fillStyle='#050915';c.fillRect(-80,gy,W+160,H);hold(()=>{c.strokeStyle=TMC.b;c.globalAlpha=.6;c.lineWidth=3;c.beginPath();c.moveTo(-80,gy+40);c.lineTo(W+80,gy+40);c.stroke();
        const tx=((k*420)%(W+900))-450;c.globalAlpha=1;c.fillStyle='#d9ecff';c.beginPath();c.roundRect(tx,gy+12,420,26,13);c.fill();c.fillStyle=TMC.b;for(let q=0;q<8;q++)c.fillRect(tx+30+q*48,gy+18,30,8)});
      for(let n=0;n<(v=='flying'?9:5);n++){const sp=90+rnd(n*9.1)*160,y=gy*(.18+rnd(n*4.3)*.5),dir=n%2?1:-1,x=dir>0?((k*sp+rnd(n)*W*2)%(W+400))-200:W+200-((k*sp+rnd(n)*W*2)%(W+400)),sz=.6+rnd(n*2)*.8;
        hold(()=>{c.translate(x,y);c.scale(sz*dir,sz);const tg=c.createLinearGradient(-160,0,0,0);tg.addColorStop(0,'rgba(62,232,255,0)');tg.addColorStop(1,'rgba(62,232,255,.6)');c.fillStyle=tg;c.fillRect(-160,-3,150,6);
          c.fillStyle='#cfe3ff';c.beginPath();c.ellipse(0,0,34,12,0,0,TAU);c.fill();c.fillStyle=TMC.b;c.beginPath();c.ellipse(8,-6,12,6,0,Math.PI,0);c.fill();c.fillStyle=n%2?TMC.r:TMC.y;c.beginPath();c.arc(-30,2,4,0,TAU);c.fill()})}
      if(it[1])SK.write(String(it[1]).toUpperCase(),BX,PORT?BOX.y+60:BOX.y+40,PORT?72:76,'#e9f4ff',cl((k-.4)/.6),{max:BOX.w*.92})},
    robot(k,l,i,D){const it=items(l),act=String(it[0]||'wave').toLowerCase(),bub=it[1]||'',x=bub?BX-(PORT?170:330):BX,y=BY+BS*.12,s=BS/(PORT?820:760),pop=out(cl(k/.5));
      hold(()=>{c.translate(x,y+(act=='walk'?Math.abs(Math.sin(k*5))*-14:Math.sin(k*2)*6));c.scale(s*pop,s*pop);const F=(p,col)=>{pfill(p);c.fillStyle=col;c.fill()},tilt=act=='think'?.12*Math.sin(k*1.2):0;
        const hov=c.createRadialGradient(0,330,10,0,330,140);hov.addColorStop(0,'rgba(62,232,255,.55)');hov.addColorStop(1,'rgba(62,232,255,0)');c.fillStyle=hov;c.fillRect(-160,280,320,110);
        F(S.rect(-110,40,220,250,50),'#cfd9ea');F(S.rect(-110,200,220,90,40),'#9fb0cc');const cp=.6+.4*Math.sin(k*4);hold(()=>{c.globalAlpha=cp;F(S.circ(0,140,26,0,TAU,24),TMC.b)});
        const wave=act=='wave'?-1.2+.4*Math.sin(k*7):act=='work'?.5+.35*Math.sin(k*6):.15;[[-1,.15],[1,wave]].forEach(([d,a])=>{hold(()=>{c.translate(d*118,80);c.rotate(d*a);c.lineCap='round';c.lineWidth=34;c.strokeStyle='#9fb0cc';c.beginPath();c.moveTo(0,0);c.lineTo(d*30,150);c.stroke();
          c.fillStyle='#cfd9ea';c.beginPath();c.arc(d*30,165,26,0,TAU);c.fill()})});
        if(act=='work'){F(S.rect(110,150,190,120,12),'#16244a');SK.ink(S.rect(110,150,190,120,12),1,TMC.b,3);for(let q=0;q<4;q++){c.fillStyle=TMC.t;c.fillRect(130,170+q*24,(60+rnd(q+Math.floor(k*3))*90),10)}}
        hold(()=>{c.translate(0,-10);c.rotate(tilt);F(S.rect(-120,-210,240,190,60),'#e3eaf5');F(S.rect(-92,-170,184,90,40),'#0b1226');const bl=((k+.5)%3)<.12?.15:1;
          if(act=='talk')for(let q=0;q<6;q++){const h=10+Math.abs(Math.sin(k*12+q*1.3))*40;c.fillStyle=TMC.b;c.fillRect(-66+q*24,-125-h/2,14,h)}
          else[-40,40].forEach(ex=>{c.fillStyle=TMC.b;c.shadowColor=TMC.b;c.shadowBlur=20;c.beginPath();c.ellipse(ex,-125,18,22*bl,0,0,TAU);c.fill();c.shadowBlur=0});
          c.lineWidth=8;c.strokeStyle='#9fb0cc';c.beginPath();c.moveTo(0,-210);c.lineTo(0,-260);c.stroke();c.fillStyle=(Math.floor(k*2)%2)?TMC.r:'#ff9ad9';c.beginPath();c.arc(0,-268,14,0,TAU);c.fill()});
        if(act=='think')hold(()=>{c.translate(150,-300);c.rotate(k*1.5);icon('gear',0,0,120,1,{line:TMC.y})})});
      if(bub){const bx=PORT?BX+150:BX+300,by=BY-BS*.26;SK.bubble(bx,by,PORT?440:600,PORT?280:280,x+60,y-150,cl((k-.3)/.5));para(bub,bx,by,PORT?46:52,'#e9f4ff',cl((k-.6)/.6),{max:PORT?380:520,f:'Montserrat',w:800,nocaps:1})}},
    network(k,l,i,D){const it=items(l),Ls=PORT?[3,5,5,2]:[4,6,6,3],cols=Ls.length,pos=Ls.map((n,a)=>Array.from({length:n},(_,b)=>PORT?[BOX.x+BOX.w*(b+.5)/n,BOX.y+BOX.h*(.08+.66*a/(cols-1))]:[BOX.x+BOX.w*(.08+.84*a/(cols-1)),BOX.y+BOX.h*(.1+.66*(b+.5)/n)]));
      const wave=(k*1.2)%(cols+1);hold(()=>{for(let a=0;a<cols-1;a++)pos[a].forEach((p,b)=>pos[a+1].forEach((q,d)=>{const kk=cl((k-a*.25)/.6),hot=Math.max(0,1-Math.abs(wave-a-.5)*1.6)*(rnd(a*31+b*7+d)>.4);
        c.globalAlpha=.18+.55*hot;SK.ink([p,q],kk,hot>.3?TMC.r:TMC.b,hot>.3?3:1.5);if(hot>.3){const f=cl(wave-a);c.globalAlpha=1;c.fillStyle='#fff';c.beginPath();c.arc(lerp(p[0],q[0],f),lerp(p[1],q[1],f),5,0,TAU);c.fill()}}))});
      pos.forEach((L,a)=>L.forEach(([x,y],b)=>{const kk=cl((k-a*.25)/.5),hot=Math.max(0,1-Math.abs(wave-a)*1.5);if(kk<=0)return;hold(()=>{c.fillStyle='#0b1226';c.beginPath();c.arc(x,y,22*back(kk),0,TAU);c.fill();
        c.lineWidth=4;c.strokeStyle=hot>.4?TMC.r:TMC.b;c.shadowColor=c.strokeStyle;c.shadowBlur=hot*28;c.stroke();c.shadowBlur=0;c.globalAlpha=hot;c.fillStyle=TMC.r;c.beginPath();c.arc(x,y,10,0,TAU);c.fill()})}));
      if(it[0])para(it[0],BX,PORT?BOX.y+BOX.h*.92:BOX.y+BOX.h*.93,PORT?60:60,'#e9f4ff',cl((k-.8)/.6),{max:BOX.w*.92})},
    globe(k,l,i,D){const it=items(l),R=BS*.36,cx=BX,cy=BY-BS*.06,rot=k*.35+SEED%7;SK.halo(cx,cy,R*1.18,k*.5);
      hold(()=>{const g=c.createRadialGradient(cx-R*.3,cy-R*.3,R*.1,cx,cy,R);g.addColorStop(0,'rgba(40,90,170,.55)');g.addColorStop(1,'rgba(8,16,40,.9)');c.fillStyle=g;c.beginPath();c.arc(cx,cy,R*out(cl(k/.6)),0,TAU);c.fill()});
      const kk=cl(k/1);SK.ink(S.circ(cx,cy,R),kk,TMC.b,3);for(let la=-60;la<=60;la+=30){const y=cy+R*Math.sin(la*Math.PI/180),rx=R*Math.cos(la*Math.PI/180);hold(()=>{c.globalAlpha=.45;SK.ink(S.ell(cx,y,rx,rx*.18,0,Math.PI,24),kk,TMC.b,1.5)})}
      for(let m=0;m<6;m++){const a=rot+m*Math.PI/6,rx=R*Math.sin(a);hold(()=>{c.globalAlpha=.35+.3*Math.abs(Math.cos(a));SK.ink(S.ell(cx,cy,Math.abs(rx),R,-Math.PI/2,Math.PI/2,30).map(([x,y])=>[rx<0?2*cx-x:x,y]),kk,TMC.b,1.5)})}
      const P=[[40,-74],[51,0],[35,139],[-23,-46],[1,103],[19,72],[-33,151],[30,31]].map(([la,lo],n)=>{const L=la*Math.PI/180,O=lo*Math.PI/180+rot,z=Math.cos(L)*Math.cos(O);return{x:cx+R*Math.cos(L)*Math.sin(O),y:cy-R*Math.sin(L),z,n}});
      P.forEach((p,n)=>{if(p.z<0||k<.8)return;hold(()=>{c.fillStyle=n%3?TMC.b:TMC.y;c.shadowColor=c.fillStyle;c.shadowBlur=18;c.beginPath();c.arc(p.x,p.y,7,0,TAU);c.fill();c.shadowBlur=0;
        const q=(k*.8+n*.17)%1;c.globalAlpha=1-q;c.strokeStyle=c.fillStyle;c.lineWidth=2;c.beginPath();c.arc(p.x,p.y,7+30*q,0,TAU);c.stroke()})});
      [[0,1],[1,5],[2,4],[3,0],[5,2]].forEach(([a,b],n)=>{const A=P[a],B=P[b];if(A.z<0||B.z<0||k<1)return;const m=[(A.x+B.x)/2,(A.y+B.y)/2-Math.hypot(A.x-B.x,A.y-B.y)*.35],p=S.bez([A.x,A.y],m,m,[B.x,B.y],24);
        hold(()=>{c.globalAlpha=.7;SK.ink(p,cl((k-1-n*.2)/.8),TMC.r,2)});const f=(k*.5+n*.3)%1;if(k>1.5){const q=p[Math.floor(f*24)];c.fillStyle='#fff';c.beginPath();c.arc(q[0],q[1],5,0,TAU);c.fill()}});
      if(it[0])para(it[0],BX,BY+BS*.42,PORT?60:62,'#e9f4ff',cl((k-.8)/.6),{max:BOX.w*.92})},
  }};

// ---- Makeover 2026-12-31 (owner: "a feel like Kurzgesagt"): our own flat-vector science-storybook look. ----
// Bright saturated shapes on deep indigo-violet skies, soft glow and rim light, rounded friendly forms, layered parallax
// worlds that always drift, a lit planet on the horizon. No neon HUD frames, no glitch text. Nothing taken from any
// other channel: no birds or other characters, no logo, no copied palette or scenes - only the general genre feel.
Object.assign(TMC,{b:'#46d5ff',r:'#ff5f8f',y:'#ffcf4d',t:'#5fe3a1',p:'#9b86ff',g:'#3c3a8c',w:'#2b2a6b',d:'#17123f',k:'#ff8f5a',ink:'#ffffff'});
Object.assign(SK,{bgC:'#140f38',inkC:'#ffffff',accC:'#ffcf4d',head:'Montserrat',hw:900,body:'Montserrat',bw:800,caps:false,lw:5,fillA:.85});
const TK={sky:['#120d36','#2a1f6e','#5b2f86','#c2558a'],hill:['#2a2470','#221c5c','#181345'],glow:'#ffb86b'};
const blob2=(x,y,r,sd,n=40,w=.08)=>Array.from({length:n+1},(_,q)=>{const a=q/n*TAU;const rr=r*(1+w*Math.sin(a*3+sd)+w*.5*Math.sin(a*5+sd*2));return[x+Math.cos(a)*rr,y+Math.sin(a)*rr]});
Object.assign(SK,{
  ink(p,k,col,w){if(!ptrace(p,k))return;c.lineCap=c.lineJoin='round';c.strokeStyle=col===TMC.ink?'#ffffff':col;c.lineWidth=w*1.25;c.stroke()},
  bg(t,i){const g=c.createLinearGradient(0,0,0,H);TK.sky.forEach((s,n)=>g.addColorStop(n/3,s));c.fillStyle=g;c.fillRect(-80,-80,W+160,H+160);
    hold(()=>{for(let n=0;n<90;n++){const x=rnd(n*3.1+1)*W,y=rnd(n*7.3+2)*H*.6,tw=.4+.6*Math.abs(Math.sin(t*(.5+rnd(n)*1.2)+n));c.globalAlpha=.7*tw;c.fillStyle=n%7?'#fff6e6':TMC.y;c.beginPath();c.arc(x+Math.sin(t*.05+n)*6,y,1.2+rnd(n*1.7)*2.2,0,TAU);c.fill()}});
    const px=W*(PORT?.72:.78)+Math.sin(t*.06)*20,py=H*(PORT?.62:.6),pr=Math.min(W,H)*(PORT?.42:.32);
    hold(()=>{const a=c.createRadialGradient(px,py,pr*.9,px,py,pr*1.5);a.addColorStop(0,'rgba(255,160,120,.45)');a.addColorStop(1,'rgba(255,160,120,0)');c.fillStyle=a;c.beginPath();c.arc(px,py,pr*1.5,0,TAU);c.fill();
      const pg=c.createLinearGradient(px-pr,py-pr,px+pr,py+pr);pg.addColorStop(0,'#ff9f7a');pg.addColorStop(.45,'#c4508f');pg.addColorStop(1,'#3a2a80');c.fillStyle=pg;c.beginPath();c.arc(px,py,pr,0,TAU);c.fill();
      c.save();c.beginPath();c.arc(px,py,pr,0,TAU);c.clip();c.globalAlpha=.18;c.fillStyle='#fff';for(let q=0;q<5;q++){c.beginPath();c.ellipse(px+((q*pr*.55+t*14)%(pr*2.6))-pr*1.3,py-pr*.6+q*pr*.3,pr*.5,pr*.06,0,0,TAU);c.fill()}c.restore()});
    TK.hill.forEach((col,L)=>{const base=H*(PORT?.74+L*.07:.72+L*.09),amp=H*(.05+L*.02),sp=(L+1)*9;hold(()=>{c.fillStyle=col;c.beginPath();c.moveTo(-100,H+100);
      for(let x=-100;x<=W+100;x+=40){const u=(x+t*sp)/W;c.lineTo(x,base-amp*(.6+.4*Math.sin(u*TAU*(1.4+L*.6)+L*2))-amp*.3*Math.sin(u*TAU*4+L))}c.lineTo(W+100,H+100);c.closePath();c.fill();
      c.globalAlpha=.25;c.strokeStyle=L?TMC.p:TK.glow;c.lineWidth=3;c.stroke()})});
    hold(()=>{for(let n=0;n<18;n++){const f=((rnd(n*4.4)+t*(.01+rnd(n)*.02))%1),x=rnd(n*9.7)*W,y=H*(1-f);c.globalAlpha=.22*Math.sin(f*Math.PI);c.fillStyle=n%3?TMC.b:TMC.y;c.beginPath();c.arc(x+Math.sin(t+n)*30,y,6+rnd(n)*14,0,TAU);c.fill()}});
    const v=c.createRadialGradient(W/2,H*.45,Math.min(W,H)*.4,W/2,H*.45,Math.max(W,H)*.8);v.addColorStop(0,'rgba(0,0,0,0)');v.addColorStop(1,'rgba(8,4,30,.5)');c.fillStyle=v;c.fillRect(-80,-80,W+160,H+160)},
  write(s,x,y,size,col,k,o={}){if(k<=0||!s)return;c.font=o.font&&!/Oswald|Space Mono/.test(o.font)?o.font:`900 ${size}px Montserrat`;let tw=c.measureText(s).width;const max=o.max||W*.9;
    if(tw>max){const f=max/tw;c.font=c.font.replace(/(\d+(\.\d+)?)px/,(m,a)=>(parseFloat(a)*f).toFixed(1)+'px')}
    const pop=back(cl(k*2.2));hold(()=>{c.translate(x,y);c.scale(pop,pop);c.fillStyle=col===TMC.b?TMC.y:col;c.textAlign=o.align||'center';c.textBaseline='middle';c.globalAlpha*=cl(k*3);
      c.shadowColor='rgba(10,5,40,.55)';c.shadowOffsetY=6;c.shadowBlur=0;c.fillText(s,0,0);c.shadowOffsetY=0})},
  big(s,x,y,size,k){SK.write(s,x,y,size,TMC.y,k,{font:`900 ${size}px Montserrat`})},
  halo(x,y,r,k){hold(()=>{const a=cl(k/.8),g=c.createRadialGradient(x,y,r*.2,x,y,r*1.3);g.addColorStop(0,'rgba(255,207,77,.35)');g.addColorStop(1,'rgba(255,207,77,0)');c.globalAlpha=a;c.fillStyle=g;c.beginPath();c.arc(x,y,r*1.3,0,TAU);c.fill();
    c.fillStyle='rgba(255,255,255,.08)';const b=blob2(x,y,r*(1+.03*Math.sin(k*2)),SEED%5+k*.3);pfill(b);c.fill()})},
  over2(k){},over(t,i){},
  panel(x,y,w,h,k,n){if(k<=0)return;const pop=back(cl(k*2));hold(()=>{c.translate(x+w/2,y+h/2);c.scale(pop,pop);c.globalAlpha*=cl(k*3);
    c.fillStyle='rgba(8,4,30,.35)';c.beginPath();c.roundRect(-w/2+10,-h/2+16,w,h,44);c.fill();
    c.fillStyle=n?'#4b2f86':'#2f2e86';c.beginPath();c.roundRect(-w/2,-h/2,w,h,44);c.fill();
    c.fillStyle='rgba(255,255,255,.08)';c.beginPath();c.roundRect(-w/2,-h/2,w,h*.42,[44,44,12,12]);c.fill();
    c.fillStyle=n?TMC.r:TMC.y;c.beginPath();c.arc(-w/2+42,-h/2+42,11,0,TAU);c.fill()})},
  caption(ws,a,t,y){const up=ws.map(w=>String(w&&w.w!=null?w.w:w)),sp=22;c.font=`900 ${PORT?66:60}px Montserrat`;const wd=up.map(w=>c.measureText(w).width),tot=wd.reduce((s,v)=>s+v,0)+sp*(up.length-1);
    let sc=Math.min(1,960/tot),x=W/2-tot*sc/2;hold(()=>{c.translate(0,y);c.scale(sc,sc);x/=sc;c.textBaseline='middle';c.textAlign='left';
      up.forEach((w,n)=>{if(n==a){c.fillStyle=TMC.y;c.beginPath();c.roundRect(x-12,-44,wd[n]+24,88,22);c.fill();c.fillStyle='#1a1240';c.fillText(w,x,2)}
        else{c.fillStyle=n<a?'#ffffff':'rgba(255,255,255,.62)';c.shadowColor='rgba(10,5,40,.7)';c.shadowOffsetY=5;c.fillText(w,x,0);c.shadowOffsetY=0}x+=wd[n]+sp})})},
  handle(t){hold(()=>{c.globalAlpha=.85;c.fillStyle='#ffffff';c.font=`800 ${PORT?30:26}px Montserrat`;c.textAlign=PORT?'center':'left';c.textBaseline='middle';
    const hx=PORT?W/2:84,hy=PORT?150:56,hw2=c.measureText('Tomorrow Explained').width;c.fillText('Tomorrow Explained',hx,hy);c.fillStyle=TMC.y;c.beginPath();c.arc(PORT?hx-hw2/2-24:hx-22,hy,9,0,TAU);c.fill()})},
});

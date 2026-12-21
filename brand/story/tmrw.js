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
    const n=s.length,shown=Math.floor(n*cl(k*1.25)),str=s.split('').map((ch,j)=>j<shown||ch==' '?ch:GLY[Math.floor(rnd(j*7+Math.floor(k*24))*GLY.length)]).join('');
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

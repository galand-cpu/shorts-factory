// The Mind Lab: a whiteboard explainer look. Warm paper, ink lines that draw themselves on, marker colours,
// expressive illustrated people (not the Notice the Mind stick figures). Loaded before explain.js and kit.js.
const LABC={k:'#ffb8c8',ink:'#22222e',b:'#5b8def',r:'#ff6b6b',y:'#ffd166',t:'#2ec4b6',p:'#b392f0',g:'#c9c9d1',w:'#ffffff',s:'#f4cba8',d:'#22222e'};
const SK={
  bgC:'#faf8f3',inkC:LABC.ink,accC:'#e8505b',head:'Nunito',hw:900,body:'Nunito',bw:800,caps:false,lw:7,fillA:.92,grain:false,bars:false,
  col:k=>LABC[k]||LABC.g,
  wob(p,j){return p.map((q,n)=>[q[0]+(rnd(n*1.7+j*13.1+5)-.5)*1.3,q[1]+(rnd(n*2.3+j*7.7+9)-.5)*1.3])},
  ink(p,k,col,w){if(!ptrace(p,k))return;c.strokeStyle=col;c.lineWidth=w;c.lineCap=c.lineJoin='round';c.stroke()},
  bg(t,i){c.fillStyle=SK.bgC;c.fillRect(-60,-60,W+120,H+120);const g=c.createRadialGradient(W/2,H*.45,Math.min(W,H)*.3,W/2,H*.45,Math.max(W,H)*.8);
    g.addColorStop(0,'rgba(255,255,255,0)');g.addColorStop(1,'rgba(214,204,186,.35)');c.fillStyle=g;c.fillRect(-60,-60,W+120,H+120);
    const v=(hsh(LN[i].view)+i)%4;hold(()=>{c.globalAlpha=.16;[[.08,.1],[.9,.14],[.1,.92],[.88,.88]].forEach(([fx,fy],n)=>{if((n+v)%2)return;const x=fx*W,y=fy*H;
      c.strokeStyle=LABC.ink;c.lineWidth=4;c.lineCap='round';if(n%2){ptrace(S.star(x,y,22),1);c.stroke()}else{ptrace(Array.from({length:30},(_,m)=>[x+m*3,y+10*Math.sin(m*.7)]),1);c.stroke()}})})},
  write(s,x,y,size,col,k,o={}){if(k<=0||!s)return;c.font=o.font||`${SK.hw} ${size}px ${SK.head}`;let tw=c.measureText(s).width;const max=o.max||W*.9;
    if(tw>max){const f=max/tw;c.font=c.font.replace(/(\d+(\.\d+)?)px/,(m,a)=>(parseFloat(a)*f).toFixed(1)+'px');tw=max}
    const al=o.align||'center',left=al=='center'?x-tw/2:al=='left'?x:x-tw;hold(()=>{c.beginPath();c.rect(left-20,y-size,(tw+40)*io(cl(k)),size*2);c.clip();
      c.fillStyle=col;c.textAlign=al;c.textBaseline='middle';c.fillText(s,x,y)})},
  big(s,x,y,size,k){c.font=`900 ${size}px Nunito`;const tw=c.measureText(s).width;hold(()=>{c.globalAlpha=.85*cl(k*2);c.fillStyle=LABC.y;
      c.beginPath();c.roundRect(x-tw/2-30,y+size*.08,(tw+60)*io(cl(k)),size*.42,18);c.fill()});SK.write(s,x,y,size,'#e8505b',k,{font:`900 ${size}px Nunito`})},
  halo(x,y,r,k){hold(()=>{c.globalAlpha=.5;SK.ink(SK.wob(S.circ(x,y,r,-1,-1+TAU*1.08,60),3),cl(k/1.2),LABC.y,26)})},
  underline(x,y,w,k){SK.ink(Array.from({length:40},(_,n)=>[x-w/2+w*n/39,y+8*Math.sin(n*.55)]),k,'#e8505b',8)},
  qmarks(k){[[.15,.2,-.3],[.85,.24,.25],[.2,.8,.2],[.82,.78,-.2]].forEach(([fx,fy,r],n)=>{const kk=cl((k-n*.15)/.5);if(kk>0)hold(()=>{c.translate(BOX.x+BOX.w*fx,BOX.y+BOX.h*fy);c.rotate(r);icon('question',0,0,120,kk,{line:[LABC.b,'#e8505b',LABC.t,LABC.p][n]})})})},
  panel(x,y,w,h,k,n){const p=SK.wob(S.rect(x,y,w,h,28),n);if(k>.3){c.globalAlpha=.55*cl((k-.3)/.4);pfill(p);c.fillStyle=n?'#ffe3e3':'#e3ecff';c.fill();c.globalAlpha=1}SK.ink(p,k,LABC.ink,6)},
  vs(x,y,k){if(k<=0)return;hold(()=>{c.translate(x,y);c.scale(back(k),back(k));c.beginPath();c.arc(0,0,64,0,TAU);c.fillStyle='#e8505b';c.fill();c.lineWidth=6;c.strokeStyle=LABC.ink;c.stroke();
    c.font='900 54px Nunito';c.fillStyle='#fff';c.textAlign='center';c.textBaseline='middle';c.fillText('vs',0,2)})},
  bullet(x,y,r,k,j){hold(()=>{c.globalAlpha=.85*k;c.beginPath();c.arc(x,y,r*back(k),0,TAU);c.fillStyle=[LABC.y,'#ffd3d3','#cde7ff','#c9f2ec'][j%4];c.fill()})},
  bar(x,y,w,h,j){if(h<=0)return;const p=SK.wob(S.rect(x,y,w,h,8),j);pfill(p);c.fillStyle=[LABC.b,LABC.r,LABC.t,LABC.y][j%4];c.fill();SK.ink(p,1,LABC.ink,6);
    hold(()=>{c.beginPath();c.rect(x,y,w,h);c.clip();c.globalAlpha=.25;c.strokeStyle='#fff';c.lineWidth=6;for(let q=-h;q<w;q+=26){c.beginPath();c.moveTo(x+q,y+h);c.lineTo(x+q+h,y);c.stroke()}})},
  ring(x,y,r,f,k){SK.ink(S.circ(x,y,r),1,'#ebe6dc',40);SK.ink(S.circ(x,y,r,-Math.PI/2,-Math.PI/2+TAU*f,80),1,'#e8505b',40)},
  arrow(a,b,k){const m=[(a[0]+b[0])/2+(b[1]-a[1])*.12,(a[1]+b[1])/2-(b[0]-a[0])*.12],p=S.bez(a,m,m,b,20);SK.ink(p,k,LABC.ink,6);if(k>.95){const an=Math.atan2(b[1]-p[18][1],b[0]-p[18][0]);
    SK.ink([[b[0]-28*Math.cos(an-.5),b[1]-28*Math.sin(an-.5)],b,[b[0]-28*Math.cos(an+.5),b[1]-28*Math.sin(an+.5)]],1,LABC.ink,6)}},
  node(x,y,r,k,j){if(k<=0)return;const p=SK.wob(S.circ(x,y,r*back(cl(k*1.4))),j);pfill(p);c.fillStyle=['#fff3c8','#ffdede','#dbe9ff','#d4f5ef'][j%4];c.fill();SK.ink(p,cl(k*1.5),LABC.ink,6)},
  dot(x,y,k,j){if(k<=0)return;c.beginPath();c.arc(x,y,22*back(k),0,TAU);c.fillStyle='#e8505b';c.fill();c.lineWidth=6;c.strokeStyle=LABC.ink;c.stroke()},
  pan(x,y,k,d){SK.ink(S.circ(x,y-10,90,.15,Math.PI-.15,24),k,LABC.ink,7)},
  bubble(x,y,w,h,tx,ty,k){if(k<=0)return;hold(()=>{c.translate(x,y);c.scale(back(k),back(k));c.translate(-x,-y);const p=SK.wob(S.rect(x-w/2,y-h/2,w,h,46),2);
    const ang=Math.atan2(ty-y,tx-x),bx=x+Math.cos(ang)*Math.min(w,h)*.42,by=y+Math.sin(ang)*h*.42;
    [[bx,by,22],[(bx+tx)/2,(by+ty)/2,14]].forEach(([qx,qy,r])=>{c.beginPath();c.arc(qx,qy,r,0,TAU);c.fillStyle='#fff';c.fill();c.lineWidth=5;c.strokeStyle=LABC.ink;c.stroke()});
    pfill(p);c.fillStyle='#fff';c.fill();SK.ink(p,1,LABC.ink,6)})},
  person(x,y,s,mood,k,i,o={}){const id=(SEED+i*37)%997,skin=['#f6d2b4','#e8b48a','#c68a5e','#8d5a3b','#5e3b27'][id%5],hair=['#2b2118','#6b4423','#d9a35f','#22222e','#a0522d'][(id>>2)%5],
    shirt=[LABC.b,LABC.r,LABC.t,'#f4a259',LABC.p][(id>>3)%5],style=(id>>1)%4,pop=back(cl(k/.45)),bob=Math.sin(k*2.4+i)*5,shake=mood=='shocked'&&k<1.2?Math.sin(k*60)*4*(1-k/1.2):0;
    hold(()=>{c.translate(x+shake,y+bob);c.scale(s*pop,s*pop);if(o.flip<0)c.scale(-1,1);c.lineWidth=7;c.strokeStyle=LABC.ink;c.lineJoin=c.lineCap='round';
      const F=(p,col)=>{pfill(p);c.fillStyle=col;c.fill();c.stroke()};
      if(style==1)F(S.bez([-100,-90],[-130,60],[-120,150],[-70,170]).concat(S.bez([-70,170],[0,150],[70,170],[70,170]),S.bez([70,170],[120,150],[130,60],[100,-90]),S.circ(0,-70,100,0,-Math.PI,30)),hair);
      F(S.poly([-30,10],[30,10],[30,70],[-30,70]),skin);
      const arms=mood=='shocked'?[[-120,110,-150,-40],[120,110,150,-40]]:mood=='thinking'?[[-120,110,-150,200],[110,110,20,30]]:mood=='happy'?[[-120,110,-150,230],[120,110,170,-30+20*Math.sin(k*8)]]:mood=='confident'?[[-110,120,60,170],[110,120,-60,190]]:[[-120,110,-140,250],[120,110,140,250]];
      F(S.bez([-150,320],[-150,120],[-120,60],[0,60]).concat(S.bez([0,60],[120,60],[150,120],[150,320])),shirt);
      arms.forEach(([ax,ay,hx,hy])=>{c.lineWidth=40;c.strokeStyle=LABC.ink;c.beginPath();c.moveTo(ax,ay);c.quadraticCurveTo((ax+hx)/2+(hx>ax?-30:30),(ay+hy)/2,hx,hy);c.stroke();
        c.lineWidth=26;c.strokeStyle=shirt;c.stroke();c.lineWidth=7;c.strokeStyle=LABC.ink;F(S.circ(hx,hy,22,0,TAU,16),skin)});
      F(S.circ(0,-70,100,0,TAU,48),skin);
      if(style==0||style==2)F(S.circ(0,-70,104,Math.PI*1.03,Math.PI*1.97,24).concat(S.bez([90,-110],[40,-140],[-30,-120],[-96,-96])),hair);
      if(style==2)F(S.circ(0,-195,40,0,TAU,24),hair);
      if(style==3)for(let a=0;a<9;a++){const an=Math.PI*1.05+a*Math.PI*.9/8;F(S.circ(98*Math.cos(an),-70+98*Math.sin(an),34,0,TAU,16),hair)}
      if(style==1)F(S.circ(0,-70,104,Math.PI*1.03,Math.PI*1.97,24).concat([[60,-130],[-80,-90]]),hair);
      const bl=((k+i*.7)%3.4)<.13?.1:1,E=(ex)=>{if(mood=='love'){hold(()=>{c.translate(ex,-75);c.scale(.36,.36);c.translate(-50,-50);pfill(ICON.heart()[0][0]);c.fillStyle='#e8505b';c.fill()});return}
        if(mood=='happy'){c.lineWidth=8;c.beginPath();c.arc(ex,-66,16,Math.PI*1.15,Math.PI*1.85);c.stroke();return}
        const h=mood=='confident'?.55:mood=='shocked'?1.35:1;c.beginPath();c.ellipse(ex,-72,12,17*h*bl,0,0,TAU);c.fillStyle=LABC.ink;c.fill();
        if(mood=='shocked'){c.beginPath();c.ellipse(ex,-72,22,26*bl,0,0,TAU);c.lineWidth=5;c.stroke()}};
      E(-36);E(36);c.lineWidth=7;
      const br={angry:[.35,-.35],worried:[-.3,.3],sad:[-.25,.25],thinking:[0,-.3],shocked:[0,0],confident:[.1,-.1]}[mood];
      if(br)[-1,1].forEach((d,n)=>{const a=br[n],yy=mood=='shocked'?-120:-104;c.beginPath();c.moveTo(d*36-24,yy+24*Math.sin(a)*d);c.lineTo(d*36+24,yy-24*Math.sin(a)*d);c.stroke()});
      c.beginPath();const m=mood;
      if(m=='happy'||m=='love'){c.arc(0,-34,34,.15*Math.PI,.85*Math.PI);c.closePath();c.fillStyle='#7a2430';c.fill();c.stroke()}
      else if(m=='sad'){c.arc(0,-8,26,1.2*Math.PI,1.8*Math.PI);c.stroke()}
      else if(m=='shocked'){c.ellipse(0,-22,18,26,0,0,TAU);c.fillStyle='#7a2430';c.fill();c.stroke()}
      else if(m=='worried'||m=='embarrassed'){c.moveTo(-30,-24);for(let q=0;q<=6;q++)c.lineTo(-30+q*10,-24+(q%2?-7:7));c.stroke()}
      else if(m=='angry'){c.moveTo(-26,-20);c.lineTo(26,-20);c.stroke()}
      else if(m=='confident'){c.moveTo(-24,-28);c.quadraticCurveTo(10,-18,30,-38);c.stroke()}
      else if(m=='thinking'){c.moveTo(4,-24);c.lineTo(28,-28);c.stroke()}
      else{c.arc(0,-40,24,.2*Math.PI,.8*Math.PI);c.stroke()}
      if(m=='embarrassed'||m=='love'){c.globalAlpha=.45+.2*Math.sin(k*5);c.fillStyle='#ff6b8a';[-58,58].forEach(ex=>{c.beginPath();c.ellipse(ex,-40,20,12,0,0,TAU);c.fill()});c.globalAlpha=1}
      if(m=='worried'||m=='embarrassed'){const dy=(k*40)%60;pfill(S.bez([88,-120+dy],[70,-92+dy],[80,-80+dy],[88,-80+dy]).concat(S.bez([88,-80+dy],[96,-80+dy],[106,-92+dy],[88,-120+dy])));c.fillStyle='#8fd3ff';c.fill();c.lineWidth=4;c.stroke()}
      if(m=='thinking')[0,1,2].forEach(n=>{const a=cl((k%2.4)*1.6-n*.5);if(a>0){c.globalAlpha=a;c.beginPath();c.arc(120+n*34,-200-n*26,8+n*5,0,TAU);c.fillStyle=LABC.ink;c.fill();c.globalAlpha=1}});
      if(m=='angry')[0,1].forEach(n=>{const q=(k*1.3+n*.5)%1;c.globalAlpha=1-q;c.beginPath();c.arc((n?1:-1)*(80+q*40),-200-q*90,18+q*18,0,TAU);c.fillStyle='#d9d9e0';c.fill();c.globalAlpha=1});
      if(m=='love')[0,1,2].forEach(n=>{const q=(k*.6+n*.33)%1;c.globalAlpha=1-q;hold(()=>{c.translate(-120+n*120,-220-q*120);c.scale(.3,.3);c.translate(-50,-50);pfill(ICON.heart()[0][0]);c.fillStyle='#e8505b';c.fill()});c.globalAlpha=1})})},
  caption(ws,a,t,y){c.font='900 64px Nunito';const sp=c.measureText(' ').width,wd=ws.map(w=>c.measureText(w.w).width),tot=wd.reduce((p,q)=>p+q,0)+sp*(ws.length-1);
    let sc=Math.min(1,960/tot),x=W/2-tot*sc/2;hold(()=>{c.translate(0,y);c.scale(sc,sc);x/=sc;c.textBaseline='middle';c.textAlign='left';
      ws.forEach((w,n)=>{if(n==a){c.fillStyle=LABC.y;c.beginPath();c.roundRect(x-10,-40,wd[n]+20,80,14);c.fill()}c.fillStyle=n<=a?LABC.ink:'rgba(34,34,46,.55)';c.fillText(w.w,x,2);x+=wd[n]+sp})})},
  handle(t){hold(()=>{c.globalAlpha=.6;c.fillStyle=LABC.ink;c.font=`900 ${PORT?34:30}px Nunito`;c.textAlign=PORT?'center':'left';c.textBaseline='middle';c.letterSpacing='6px';
    c.fillText('THE MIND LAB',PORT?W/2:70,PORT?150:60);c.letterSpacing='0px'})},
  chapter(title,n,a){if(a<=0)return;hold(()=>{c.globalAlpha=a;c.translate(110,110);c.rotate(-.04);c.fillStyle=LABC.y;c.shadowColor='rgba(0,0,0,.18)';c.shadowBlur=18;c.shadowOffsetY=8;
    c.fillRect(0,0,520,150);c.shadowColor='transparent';c.fillStyle=LABC.ink;c.font='900 30px Nunito';c.textAlign='left';c.textBaseline='middle';c.fillText('PART '+n,30,42);
    c.font='900 44px Nunito';const L=fit(title,'900 44px Nunito',470);c.fillText(L[0]+(L.length>1?'…':''),30,98)})},
  endcard(k){const y0=BY-BS*.2;icon('brain',BX,y0,BS*.42,cl(k/1.2));hold(()=>{c.globalAlpha=.6;SK.ink(SK.wob(S.circ(BX,y0,BS*.3),4),cl(k/1.4),LABC.b,10)});
    SK.write('The Mind Lab',BX,BY+BS*.2,PORT?110:110,LABC.ink,cl((k-.6)/.6),{font:`900 ${PORT?110:110}px Nunito`});
    SK.write('Subscribe to understand yourself a little better.',BX,BY+BS*.34,PORT?42:44,'#e8505b',cl((k-1.1)/.6),{font:`800 ${PORT?42:44}px Nunito`,max:BOX.w*.95})},
  views:{
    brain(k,l,i,D){const it=items(l),R={front:[26,38],amygdala:[50,58],reward:[44,46],memory:[60,60],back:[80,40],whole:[50,40]},rg=R[String(it[0]||'whole').toLowerCase()]||R.whole,sz=BS*.72,x0=BX-sz/2,y0=BY-BS*.1-sz/2;
      icon('brain',BX,BY-BS*.1,sz,cl(k/1.3),{lw:1.2});const px=x0+rg[0]*sz/100,py=y0+rg[1]*sz/100,kk=cl((k-1)/.6);
      if(kk>0){hold(()=>{c.globalAlpha=.55*kk*(.8+.2*Math.sin(k*5));c.beginPath();c.arc(px,py,sz*.11*(1+.08*Math.sin(k*5)),0,TAU);c.fillStyle='#ffd166';c.fill()});SK.ink(SK.wob(S.circ(px,py,sz*.13),7),kk,'#e8505b',7);
        const lx=BX,ly=BY+BS*.36;SK.ink([[px,py+sz*.13],[lx,ly-60]],kk,LABC.ink,5);if(it[1])para(it[1],lx,ly,PORT?56:58,LABC.ink,cl((k-1.3)/.5),{max:BOX.w*.9,w:800,f:'Nunito'})}},
  }};

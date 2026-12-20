// Notice the Mind: calm, almost colourless line world. White and grey stick people; the Brain is the only thing with a colour.
const INK='#0A0A0E',CHALK='#F6F3EC',ASH='#A3A6BA',ACC='#FF8A8F',ACCD='#C9545F',W1='#14151C',W2='#1D1F29',S1='#464959',S2='#70748A',G=1260,WD=25;
const P=STORY.people||{},LN=STORY.lines,COL=id=>id=='a'?CHALK:id=='b'?ASH:'#6E7184';
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),blend=(a,b,k)=>{const x=hex(a),y=hex(b);return `rgb(${x.map((v,i)=>Math.round(v+(y[i]-v)*k)).join(',')})`};
const D=Math.PI/180,dir=(a,n)=>[Math.sin(a*D)*n,Math.cos(a*D)*n],add=(p,q)=>[p[0]+q[0],p[1]+q[1]];
const mixn=(a,b,k)=>Array.isArray(a)?a.map((v,i)=>mixn(v,b[i],k)):lerp(a,b,k),mix=(p,q,k)=>{const o={};for(const n of['tor','nk','la','ra','ll','rl'])o[n]=mixn(p[n],q[n],k);return o};
// ---- bodies. Angles are degrees from straight down, positive = the way the figure faces
const PO=(tor,nk,la,ra,ll,rl)=>({tor,nk,la,ra,ll,rl});
const POSE={stand:PO(0,0,[-14,-8],[14,10],[-10,-8],[10,8]),slump:PO(16,26,[4,0],[10,4],[-6,-10],[8,-2]),hips:PO(-3,0,[-48,42],[48,-42],[-13,-11],[13,11]),
 talk:PO(3,0,[-16,-4],[46,118],[-10,-8],[10,8]),jab:PO(8,0,[-48,42],[92,90],[-14,-10],[16,8]),cheer:PO(-4,-6,[-150,-172],[150,172],[-16,-12],[16,12]),
 think:PO(4,12,[-16,-4],[38,160],[-10,-8],[10,8]),shrug:PO(-3,0,[-42,-140],[42,140],[-10,-8],[10,8]),laugh:PO(-14,-8,[30,110],[88,86],[-12,-8],[14,10]),
 sit:PO(16,28,[52,74],[44,66],[130,14],[120,8]),kneel:PO(24,8,[18,6],[58,-8],[84,-4],[-4,-86]),flat:PO(86,-8,[112,96],[72,96],[-86,-92],[-92,-88]),brace:PO(-18,-10,[-60,-20],[60,110],[-24,-20],[30,8]),
 hold:PO(0,0,[30,88],[26,84],[-11,-9],[11,9]),up:PO(0,-8,[-158,-176],[158,176],[-14,-10],[14,10])};
const runP=(w,lean=16)=>{const a=Math.sin(w),b=-a,a2=Math.sin(w-.35),b2=-a2,L=(s,q)=>[s*44+8,s*44+8-14-72*Math.max(0,q)],A=(s,q)=>[-s*52,-q*50+84+12*q];return PO(lean+Math.sin(2*w+.6)*2.5,-lean*.5-Math.sin(2*w)*2,A(a2,Math.sin(w-.8)),A(b2,-Math.sin(w-.8)),L(a,Math.cos(w)),L(b,-Math.cos(w)))};
const ik=(h,f,n=105,sg=1)=>{const dx=f[0]-h[0],dy=f[1]-h[1],d=Math.min(2*n-1,Math.hypot(dx,dy)),a=Math.atan2(dx,dy),b=sg*Math.acos(d/(2*n));return [add(h,[Math.sin(a+b)*n,Math.cos(a+b)*n]),add(h,[Math.sin(a)*d,Math.cos(a)*d])]};
const FACE={calm:[0,'flat'],happy:[0,'smile'],smug:[-.12,'smile'],worried:[.34,'wobble'],panic:[.36,'o'],angry:[-.38,'flat'],sad:[.34,'frown'],shocked:[.12,'o'],bored:[0,'flat'],thinking:[-.1,'flat'],embarrassed:[.28,'wobble']};
// nothing snaps: poses swing into each other and settle, hands keep time with the voice, nobody ever stands perfectly still
const spring=q=>q<=0?0:1-Math.exp(-6.5*q)*Math.cos(8*q);
const env=(t,id)=>LINES.reduce((m,l)=>l.who==id?Math.max(m,Math.min(seg(t,l.s-.05,.25),1-seg(t,l.s+l.d,.35))):m,0);
function alive(p,t,id){const z=id.charCodeAt(0),e=env(t,id),w=Math.sin(t*1.25+z),v=Math.sin(t*1.25+z-.7),b=Math.sin(t*6.3),b2=Math.sin(t*6.3-.9);
  return PO(p.tor+w*1.3+e*Math.sin(t*3.1)*2.2,p.nk+v*1.6+e*Math.sin(t*4.3)*3,[p.la[0]+v*2,p.la[1]+v*3.2],[p.ra[0]+v*2+e*b*7,p.ra[1]+v*3.2+e*b2*13],p.ll,p.rl)}
function strokes(segs,col,w){c.lineCap=c.lineJoin='round';for(const[cc,ww]of[[INK,w+16],[col,w]]){c.strokeStyle=cc;c.lineWidth=ww;for(const s of segs){c.beginPath();s.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.stroke()}}}
// x,y = the ground under the figure. o.hip fixes the hip height so feet can be planted on targets (o.feet) and hands on o.hands
function man(t,x,y,s,pose,o={}){const id=o.id||'x',col=o.col||COL(id),f=o.f||1,p=typeof pose=='string'||!pose||o.live?alive(typeof pose=='object'&&pose?pose:POSE[pose]||POSE.stand,t,id):pose,br=Math.sin(t*2.1+id.charCodeAt(0))*(o.pant?4:1.4);
  const up=[Math.sin((p.tor+br)*D),-Math.cos((p.tor+br)*D)],top=up.map(v=>v*172),sh=up.map(v=>v*150);let LL,RL,LA,RA;
  const two=(b,q,n,m)=>{const k=add(b,dir(q[0],n));return [b,k,add(k,dir(q[1],m))]};
  if(o.feet){LL=[[0,0],...ik([0,0],o.feet[0])];RL=[[0,0],...ik([0,0],o.feet[1])]}else{LL=two([0,0],p.ll,105,105);RL=two([0,0],p.rl,105,105)}
  if(o.hands){const el2=(h)=>{const r=ik(sh,h,84,o.low?-1:1);return [sh,r[0],r[1]]};LA=el2(o.hands[0]);RA=el2(o.hands[1])}else{LA=two(sh,p.la,84,80);RA=two(sh,p.ra,84,80)}
  const ha=(p.tor+p.nk)*D,hd=[top[0]+Math.sin(ha)*50,top[1]-Math.cos(ha)*50];
  const sm=(a,b)=>.5*(a+b+Math.sqrt((a-b)*(a-b)+90)),low=o.hip!=null?o.hip:Math.max(sm(LL[2][1],RL[2][1]),LL[1][1],RL[1][1],0,hd[1]+50,LA[2][1])+7;
  at(x,y,[s*f,s],0,()=>{if(!o.noshade)el(0,6,96,11,'rgba(0,0,0,.35)');c.translate(0,-low-(o.lift||0));
    const g=[LL,LA];strokes(g,blend2(col),WD);strokes([RL,[[0,0],sh,top]],col,WD);
    at(hd[0],hd[1],1,ha*.6,()=>head(t,id,o.mood,o.talk!==false&&said(t,id)?mouth(t,id):0,o.look??.35,col));
    strokes([RA],col,WD);if(o.item)o.item(RA[2],LA[2])})}
const blend2=col=>col.startsWith('#')?blend(INK,col,.78):col;
// one small mark makes each person themselves: hair, glasses, cap, beard
function hairdo(id,col){const p=P[id]||{},h=p.hair;if(h=='long')path([[-50,-22],[-64,62],[-30,70],[-22,20]],col,INK,6);
  if(h=='bun')el(-6,-72,25,23,col,INK,7);if(h=='curly')for(let i=0;i<6;i++){const a=-2.9+i*.46;el(Math.cos(a)*50,Math.sin(a)*52,18,17,col,INK,6)}}
function extras(id,col,lx){const p=P[id]||{},h=p.hair;
  if(h=='short'||h=='messy')for(let i=0;i<(h=='messy'?6:4);i++){const a=-2.25+i*(h=='messy'?.26:.3),n=h=='messy'?24:13;path([[Math.cos(a)*50,Math.sin(a)*52],[Math.cos(a-.14)*(54+n),Math.sin(a-.14)*(56+n)]],null,col,9,false)}
  if(h=='cap'){c.beginPath();c.arc(0,-16,55,Math.PI*1.02,-.02*Math.PI);c.closePath();fill(S2);line(INK,6);rr(16,-27,66,13,6,S2,INK,5)}
  if(p.glasses)for(const s of[-1,1]){c.beginPath();c.arc(lx+s*19,-3,16,0,7);line(INK,4.5)}
  if(p.beard){c.beginPath();c.arc(lx*.4,8,47,.18*Math.PI,.82*Math.PI);line(INK,9)}}
function lipsS(m,k){if(m>0)el(0,0,9+5*m,3+11*m,INK);else if(k=='o')el(0,2,8,11,INK);else if(k=='smile')curve([[-17,-5],[0,14],[17,-5]],INK,6);else if(k=='frown')curve([[-15,8],[0,-9],[15,8]],INK,6);else if(k=='wobble'){c.beginPath();for(let i=0;i<=10;i++)c.lineTo(-15+i*3,Math.sin(i*1.5)*3.5);line(INK,6)}else path([[-12,0],[12,0]],null,INK,6,false)}
function head(t,id,mood,m,look,col){const F=FACE[mood]||FACE.calm,b=blink(t,id.charCodeAt(0)),lx=look*14,wide=mood=='shocked'||mood=='panic';
  hairdo(id,col);el(0,0,54,56,col,INK,8);extras(id,col,lx);
  for(const s of[-1,1]){if(mood=='bored')path([[lx+s*18-9,-4],[lx+s*18+9,-4]],null,INK,6,false);else el(lx+s*18,-4,wide?9:7.5,(wide?12:10)*b,INK);if(mood&&mood!='calm'&&mood!='happy')at(lx+s*18,-25-(wide?6:0),1,s*F[0],()=>rr(-12,-3,24,6,3,INK))}
  at(lx,24,1,0,()=>lipsS(m,F[1]))}
// feet that stay planted while the body travels: n = strides so far, w/h = size of one stair or stride
const feet=(n,w,h,hip,lift=46)=>[0,1].map(i=>{const u=(n-i)/2,b=Math.floor(u),r=u-b,k=io(cl((r-.5)*2)),q=2*b+i+2*k-n+.5;return [q*w,hip-q*h-Math.sin(k*Math.PI)*lift]});
// ---- the Brain
function brain(t,o={}){const md=o.mood||'calm',F=FACE[md]||FACE.calm,hot=/panic|angry|shocked/.test(md),y=Math.sin(t*(hot?9:2.6))*(hot?9:6),arms=o.arms||[[-190,-70+Math.sin(t*3)*14],[190,-70-Math.sin(t*3.4)*14]],lk=o.look||[0,0];
  const gl=c.createRadialGradient(0,-210,60,0,-210,460);gl.addColorStop(0,'rgba(255,138,143,.20)');gl.addColorStop(1,'rgba(255,138,143,0)');c.fillStyle=gl;c.fillRect(-470,-680,940,940);
  el(0,4,120,12,'rgba(0,0,0,.4)');
  for(const s of[-1,1]){curve([[s*52,-70+y],[s*66,-30],[s*58,0]],ACC,17);path([[s*56,0],[s*82,0]],null,ACC,17,false)}
  at(0,y,[1+Math.sin(t*2.6)*.012,1-Math.sin(t*2.6)*.012],hot?Math.sin(t*13)*.012:Math.sin(t*1.5)*.02,()=>{
    for(const s of[-1,1]){const a=arms[s<0?0:1],p=[[s*118,-170],[s*175,(a[1]-170)/2+20],a];curve(p,INK,32);curve(p,ACC,17);el(a[0],a[1],15,15,ACC)}
    const B=[[-92,-140,64],[92,-140,64],[-108,-215,66],[108,-215,66],[-58,-285,70],[58,-285,70],[0,-190,110]];B.forEach(b=>el(b[0],b[1],b[2]+9,b[2]+9,INK));B.forEach(b=>el(b[0],b[1],b[2],b[2],ACC));
    [[[0,-352],[-14,-322],[8,-306],[0,-280]],[[-150,-205],[-112,-190],[-126,-240]],[[150,-205],[112,-190],[126,-240]],[[-98,-292],[-62,-318],[-42,-280]],[[98,-292],[62,-318],[42,-280]],[[-130,-128],[-98,-150],[-84,-112]],[[130,-128],[98,-150],[84,-112]]].forEach(p=>curve(p,ACCD,8));
    const bl=blink(t,4);for(const s of[-1,1]){if(md=='bored')path([[s*38-13,-206],[s*38+13,-206]],null,INK,9,false);else el(s*38+lk[0]*9,-206+lk[1]*9,hot?15:12,(hot?20:16)*bl,INK);if(md!='calm'&&md!='happy')at(s*38,-242-(hot?6:0),1,s*F[0],()=>rr(-19,-5,38,9,4,INK))}
    at(0,-158,1.5,0,()=>lipsS(mouth(t,'brain'),F[1]));hat(o.hat)})}
function hat(h){const f=W2,s=CHALK;if(h=='helmet'){c.beginPath();c.arc(0,-338,92,Math.PI,0);c.closePath();fill(f);line(s,8);rr(-124,-348,248,22,11,f,s,7)}
  if(h=='crown')path([[-84,-338],[-98,-440],[-42,-392],[0,-462],[42,-392],[98,-440],[84,-338]],f,s,8);if(h=='party'){path([[-58,-342],[58,-342],[0,-482]],f,s,8);el(0,-486,15,15,s)}
  if(h=='detective'){rr(-136,-356,272,22,11,f,s,7);rr(-84,-434,168,80,[42,42,6,6],f,s,8)}if(h=='judge'){for(const q of[-1,1])for(let i=0;i<4;i++)el(q*(112+i*12),-336+i*46,30,28,'#D9D7D0',INK,6);rr(-96,-402,192,76,38,'#D9D7D0',INK,7)}
  if(h=='headset'){c.beginPath();c.arc(0,-232,168,Math.PI*1.06,-.06*Math.PI);line(s,13);for(const q of[-1,1])rr(q*170-20,-246,40,74,16,f,s,7)}}
// ---- quiet rooms in thin lines
const bx=(x,y,w,h,r=8,f=W1,s=S1)=>rr(x,y,w,h,r,f,s,5),ln=(p,s=S1,w=5)=>path(p,null,s,w,false);
const wash=(a='#0B0B10')=>{c.fillStyle=a;c.fillRect(-1500,-1500,4100,5000)},floor=(y=G)=>{c.fillStyle='#0E0F14';c.fillRect(-1500,y,4100,3000);ln([[-1500,y],[2600,y]],S2,6)};
let calm=0;const glow=(x,y,r,a=.16)=>{if(calm)return;const g=c.createRadialGradient(x,y,8,x,y,r);g.addColorStop(0,`rgba(246,243,236,${a})`);g.addColorStop(1,'rgba(246,243,236,0)');c.fillStyle=g;c.fillRect(x-r,y-r,2*r,2*r)};
const hang=(x,y)=>{ln([[x,-400],[x,y-60]],S2,5);path([[x-62,y],[x-30,y-62],[x+30,y-62],[x+62,y]],W2,S2,5);glow(x,y+30,420,.15)};
const win=(x,y,w,h)=>{bx(x,y,w,h,6,'#10121A');ln([[x+w/2,y],[x+w/2,y+h]]);ln([[x,y+h/2],[x+w,y+h/2]])};
const pot=(x,y,t)=>{for(const a of[-.6,-.2,.2,.6])curve([[x,y-60],[x+a*60,y-130],[x+a*150+Math.sin(t*1.2+a*4)*5,y-190+Math.abs(a)*70]],S2,7);path([[x-36,y-62],[x+36,y-62],[x+26,y],[x-26,y]],W2,S2,5)};
const extra=(t,x,i,s,y=G)=>man(t,x,y,s,['stand','hips','talk','cheer','think'][((i%5)+5)%5],{id:String.fromCharCode(104+i),col:'#33353F',live:1,noshade:1,talk:false,mood:'happy',f:i%2?1:-1});
const R={
 office:t=>{win(90,330,330,300);for(let i=0;i<3;i++){bx(640,360+i*105,330,14,4,W2);for(let j=0;j<5;j++)bx(654+j*60,292+i*105+rnd(i*5+j)*20,38,68-rnd(i*5+j)*20,4)}floor();pot(1000,G,t)},
 bedroom:t=>{win(380,300,320,330);el(620,390,36,36,'#D9D7D0');for(let i=0;i<6;i++)el(400+rnd(i)*280,320+rnd(i+9)*280,3,3,S2);floor();bx(-260,980,420,280,20);bx(-240,930,180,90,30,W2);bx(930,1010,210,250,8);hang(1035,900)},
 cafe:t=>{hang(230,380);hang(850,380);bx(330,330,420,230,10,'#101117');for(let i=0;i<4;i++)ln([[370,380+i*42],[560+rnd(i)*140,380+i*42]],S1,6);floor()},
 kitchen:t=>{for(let i=0;i<3;i++){bx(60+i*330,290,300,230,8);el(330+i*330,420,7,7,S2)}bx(-200,930,1500,24,6,W2,S2);bx(-200,954,1500,306,0);for(let i=0;i<5;i++)ln([[60+i*250,960],[60+i*250,G]]);floor();bx(700,830,130,100,20,W2,S2);for(let i=0;i<3;i++){const q=(t*.35+i/3)%1;c.globalAlpha=(1-q)*.5;curve([[765,815-q*120],[785+Math.sin(t+i)*12,780-q*120],[765,750-q*120]],S2,6);c.globalAlpha=1}},
 livingroom:t=>{bx(130,330,230,170,6);ln([[160,470],[220,400],[260,440],[300,390],[335,470]]);win(640,300,330,330);floor();bx(230,960,620,230,50);bx(190,1040,90,190,36,W2);bx(800,1040,90,190,36,W2);hang(1010,420)},
 street:t=>{[[-100,480,230],[160,330,230],[430,560,220],[690,380,260],[980,480,230]].forEach(([x,y,w],n)=>{bx(x,y,w,G-y,4);for(let r=0;r<5;r++)for(let j=0;j<3;j++)bx(x+26+j*(w-40)/3,y+36+r*112,40,56,3,rnd(n%4*31+r*3+j)>.72?'#3B3A38':'#0F1016')});floor();ln([[60,G],[60,520],[150,520]],S2,9);glow(150,540,420,.16);for(let i=0;i<6;i++)rr(-200+i*280,G+110,130,9,4,S1)},
 party:t=>{for(let i=0;i<13;i++){const x=-40+i*96,y=n=>330+Math.sin(n/12*Math.PI)*70;ln([[x,y(i)-18],[x+96,y(i+1)-18]],S1,4);el(x,y(i),11,14,Math.sin(t*3+i*2)>.2?'#E9E4D4':S2)}for(let i=0;i<5;i++)extra(t,40+i*250,i,.95);floor()},
 gym:t=>{bx(70,320,940,460,8,'#0F1016');ln([[300,320],[190,780]]);ln([[760,320],[650,780]]);floor();for(const y of[1010,1120]){ln([[60,y],[1020,y]],S2,9);for(const x of[150,260,820,930])bx(x-17,y-52,34,104,9,W2,S2)}},
 classroom:t=>{bx(120,320,840,400,8,'#0F1117',S2);txt('?',300,520,190,S1);for(let i=0;i<4;i++)ln([[470,410+i*70],[680+rnd(i)*180,410+i*70]],S1,7);floor()},
 park:t=>{el(830,400,60,60,'#D9D7D0');glow(830,400,420,.16);for(const[x,s]of[[90,1],[960,1.2]]){ln([[x,G],[x,G-330*s]],S1,20);el(x,G-430*s,150*s,170*s,W1,S1,5)}c.beginPath();c.moveTo(-900,G);for(let x=-900;x<=2100;x+=50)c.lineTo(x,G-110-60*Math.sin(x/260));c.lineTo(2100,G);fill('#0F1016');floor();for(let i=0;i<30;i++)ln([[i*70-500,G],[i*70-495+Math.sin(t*1.5+i)*4,G-22]],S1,5);bx(400,1080,290,18,6,W2,S2);ln([[430,1098],[430,G]],S2,7);ln([[660,1098],[660,G]],S2,7)},
 elevator:t=>{bx(110,200,860,G-200,6,'#101117',S2);ln([[540,200],[540,G]],S2);bx(430,90,220,84,8,INK,S2);txt(String(9-Math.floor(t/2)%9),540,134,60,CHALK);bx(1000,700,50,130,8);floor()},
 restaurant:t=>{hang(300,390);hang(780,390);for(let i=0;i<3;i++)bx(70+i*350,470,230,170,6);floor()},
 shop:t=>{for(let r=0;r<4;r++){for(let j=0;j<8;j++)bx(-40+j*150,312+r*215+rnd(r*9+j)*40,100,118-rnd(r*9+j)*40,8);bx(-120,430+r*215,1320,14,3,W2)}floor()},
 bus:t=>{for(let i=0;i<3;i++){bx(40+i*350,300,310,390,30,'#0E1017',S2);hold(()=>{c.beginPath();c.roundRect(45+i*350,305,300,380,26);c.clip();for(let j=0;j<3;j++){const x=(((j*400+i*170-t*300)%1200)+1200)%1200-200;rr(40+i*350+x,430+rnd(j)*120,120,400,4,'#1B1D27')}})}ln([[-400,230],[1500,230]],S2,9);for(let i=0;i<5;i++){const x=110+i*215,w=Math.sin(t*2.2+i*.5)*9;ln([[x,230],[x+w,320]],S2,6);el(x+w,342,20,22,null,S2,6)}floor()},
 stage:t=>{path([[540,-300],[80,G],[1000,G]],'rgba(246,243,236,.05)');for(const s of[-1,1])for(let i=0;i<4;i++){const x=540+s*(560-i*46);curve([[x,-300],[x-s*18,500],[x+s*8,G]],S1,6)}floor();el(540,G+8,420,34,'rgba(246,243,236,.10)')},
 // the Brain's control room looks out through two big eyes
 control:t=>{for(const s of[-1,1]){const x=540+s*235,b=Math.max(.06,blink(t,2));glow(x,470,420,.10);el(x,470,190,150*b,'#15171F',S2,8);if(b>.4)hold(()=>{c.beginPath();c.ellipse(x,470,184,144*b,0,0,7);c.clip();ln([[x-190,540],[x+190,540]],S1,5);for(let i=0;i<3;i++)bx(x-180+i*130,440-rnd(i+s)*60,70,160,3);extra(t,x-30,s+3,.42,560)})}floor();
  for(let i=0;i<4;i++){const x=-30+i*360;bx(x,1010,300,250,12);for(let j=0;j<4;j++){const a=Math.sin(t*(1.4+rnd(i*4+j)*2)+i+j)*.6;at(x+50+j*68,1100,1,a,()=>{ln([[0,0],[0,-46]],S2,8);el(0,-50,11,11,S2)})}for(let j=0;j<5;j++)el(x+45+j*54,1190,9,9,rnd(Math.floor(t*2.5)+i*7+j)>.6?CHALK:S1)}}};
const room=(t,n)=>{wash();(R[n]||R.livingroom)(t)};
const isFront={office:1,cafe:1,restaurant:1,classroom:1};
const tableTop=n=>{if(!isFront[n])return;bx(140,1030,800,30,12,W2,S2);ln([[230,1060],[200,G+8]],S2,9);ln([[850,1060],[880,G+8]],S2,9);if(n!='classroom'){bx(500,968,64,62,10,'#22242E',S2);curve([[564,982],[596,996],[564,1014]],S2,7)}else bx(470,1012,150,18,4,'#D9D7D0')};
// ---- words
function glowT(s,x,y,z,col,max=920,b=26){c.save();c.shadowColor=col==ACC?'rgba(255,138,143,.55)':'rgba(246,243,236,.45)';c.shadowBlur=b;txt(s,x,y,z,col,{max});c.restore()}
const pop=(k,a,d=.28)=>back(seg(k,a,d)),big=(s,k,y,z=130,col=CHALK)=>{s=String(s||'').toUpperCase();const q=pop(k,.05);if(s&&q>0)at(540,y,lerp(.86,1,q),0,()=>{c.globalAlpha=cl(q);glowT(s,0,0,z,col);c.globalAlpha=1})};
const panel=(x,y,w,h,r=26,on)=>rr(x,y,w,h,r,'#12131A',on?CHALK:S2,on?8:6);
const lab=(s,x,y,z,col=CHALK,max=800,a='center')=>txt(String(s||''),x,y,z,col,{f:'Montserrat',w:800,max,a});
function note(s,x,y,q,z=54,max=560){if(q<=0)return;at(x,y,q,0,()=>{c.font=`800 ${z}px Montserrat`;const w=Math.min(max,c.measureText(s).width+74);panel(-w/2,-z,w,2*z,z,1);lab(s,0,3,z,CHALK,w-56)})}
function says(t){const l=LINES[idx(t)];if(!l||t>l.s+l.d+.3||t<l.s-.02)return;const ws=l.say.split(' '),tot=ws.reduce((a,w)=>a+w.length+2,0);let a=0,cur=0;const st=ws.map(w=>{const s=l.s+l.d*a/tot;a+=w.length+2;return s});st.forEach((s,i)=>{if(t>=s)cur=i});
  const g=[];let b=[];ws.forEach((w,i)=>{b.push(i);if(b.length>=4||/[.?!,]$/.test(w)){g.push(b);b=[]}});if(b.length)g.push(b);const k=g.find(x=>x.includes(cur)),size=90;c.font=`800 ${size}px Montserrat`;const sp=24,ww=k.map(i=>c.measureText(ws[i].toUpperCase()).width),tw=ww.reduce((p,q)=>p+q,0)+sp*(k.length-1),q=out(seg(t,st[k[0]]-.03,.16));
  at(540,1425+(1-q)*14,Math.min(1,900/tw),0,()=>{let x=-tw/2;c.globalAlpha=q;k.forEach((i,n)=>{txt(ws[i].toUpperCase(),x+ww[n]/2,0,size,i<=cur?(l.who=='brain'?ACC:CHALK):'#8B8D9B',{f:'Montserrat',w:800,st:INK,sw:24});x+=ww[n]+sp});c.globalAlpha=1})}
// ---- acting
const LIS={embarrassed:'slump',sad:'slump',thinking:'think',smug:'hips',panic:'brace',shocked:'brace',angry:'hips',bored:'hips',happy:'stand',worried:'hold'},SPK={angry:'jab',panic:'shrug',shocked:'shrug',sad:'slump',embarrassed:'shrug',thinking:'think',smug:'hips',happy:'talk'};
const ACT={two:1,solo:1,dream:1},pair=l=>!!P.b&&LN.some(x=>x.view=='two'&&x.place==l.place);
const face=(l,id,d='calm')=>(l.faces||{})[id]||d,foc=l=>P[l.focus]?l.focus:P[l.who]?l.who:'a';
const pname=(l,id)=>l.pose&&foc(l)==id?l.pose:l.who==id?SPK[face(l,id)]||'talk':LIS[face(l,id)]||'stand';
const joined=i=>{const a=LN[i-1],b=LN[i];return !!a&&!!b&&!!ACT[a.view]&&!!ACT[b.view]&&a.place==b.place&&(pair(a)||foc(a)==foc(b))};
const px=(l,id)=>pair(l)?(id=='a'?290:790):540;
const aim=l=>l.view=='two'?[540,850,1]:l.view=='dream'?[px(l,foc(l)),800,1.08]:[lerp(px(l,foc(l)),540,.12),752,1.62];
function mark(t,k,x,y,m,s=1){const z=back(seg(k,.12,.25));if(z<=0)return;if(m=='shocked'||m=='panic')for(let i=0;i<3;i++){const a=-.5+i*.5,u=Math.sin(a),v=Math.cos(a);path([[x+u*92*s,y-v*92*s],[x+u*(92+38*z)*s,y-v*(92+38*z)*s]],null,CHALK,8*s,false)}
  if(m=='thinking')at(x+96*s,y-96*s,z*s,.12+Math.sin(t*2)*.06,()=>txt('?',0,0,96,CHALK));if(m=='worried'||m=='embarrassed'){const q=(t*.8)%1;el(x-74*s,y-30*s+q*50*s,7*s,12*s,`rgba(246,243,236,${.8*(1-q)})`)}
  if(m=='angry')for(const a of[0,1.57,3.14,4.71])path([[x+78*s+Math.cos(a)*10,y-80*s+Math.sin(a)*10],[x+78*s+Math.cos(a)*25*z,y-80*s+Math.sin(a)*25*z]],null,CHALK,7*s,false)}
function act(t,k,l,i){const j=joined(i),A=j?aim(LN[i-1]):null,T=aim(l).map((v,n)=>n==1&&i==0&&STORY.hook&&l.view=='solo'?v-85:v),q=io(seg(k,0,.6)),C=A?A.map((v,n)=>lerp(v,T[n],q)):T;
  cam(t,C[2]*(1+.018*Math.sin(t*.5)),C[0]+Math.sin(t*.4)*6,C[1],()=>{room(t,l.place);const ids=pair(l)?['a','b']:[foc(l)];
    for(const id of ids){const x=px(l,id),b=POSE[pname(l,id)]||POSE.stand,a=j?POSE[pname(LN[i-1],id)]||POSE.stand:POSE.stand;glow(x,G-420,430,.055);
      man(t,x,G,1.62,mix(a,b,spring(k-.02)),{live:1,id,f:id=='b'&&pair(l)?-1:1,mood:face(l,id),look:pair(l)?.75:.25});const h=mix(a,b,spring(k-.02)),f=id=='b'&&pair(l)?-1:1,u=h.tor*D,v=(h.tor+h.nk)*D;if(l.view!='dream')mark(t,k,x+f*1.62*(Math.sin(u)*172+Math.sin(v)*50),G-1.62*(208+Math.cos(u)*172+Math.cos(v)*50),face(l,id),1.3)}
    if(pair(l))tableTop(l.place);
    if(l.view=='dream'){const x=px(l,foc(l)),z=back(seg(k,.15,.4));el(x+70,470,15*z,15*z,null,CHALK,6);el(x+104,420,23*z,23*z,null,CHALK,6)}});
  if(l.view=='dream')cloud(t,k,l.items||[])}
function cloud(t,k,it){const z=back(seg(k,.3,.4));if(z<=0)return;at(590,330,z,Math.sin(t*1.1)*.01,()=>{const B=[[-250,10,120],[-120,-70,140],[40,-84,150],[200,-50,135],[280,30,105],[130,80,130],[-40,90,140],[-190,80,115]];for(const[d,col]of[[6,CHALK],[0,'#14151C']])B.forEach(b=>el(b[0],b[1]+Math.sin(t*1.6+b[0])*5,b[2]+d,b[2]*.78+d,col));
  const n=Math.min(1+Math.floor(Math.max(0,k-.55)/.5),it.length),s=String(it[n-1]||'').toUpperCase();if(s)at(10,6,back(seg(k,.5+(n-1)*.5,.25)),0,()=>glowT(s,0,0,118,CHALK,560))})}
// each picture: (time, seconds into the line, line, number)
const drift=(t,f)=>cam(t,1+.012*Math.sin(t*.6),540+Math.sin(t*.45)*7,860,f),floorLine=()=>ln([[-400,G+10],[1500,G+10]]);
const VIEW={two:act,solo:act,dream:act,
 brain:(t,k,l)=>cam(t,1.05+.03*out(seg(k,0,3)),540,850,()=>{room(t,l.place||'control');const m=face(l,'brain','panic'),e=env(t,'brain');at(540,G,1.75,0,()=>brain(t,{mood:m,hat:l.hat,arms:/panic|angry|shocked/.test(m)?[[-176,-300-e*46*Math.sin(t*7)],[176,-300+e*46*Math.sin(t*7)]]:[[-150,-60],[176,-190-e*70*Math.abs(Math.sin(t*3.2))]]}))}),
 // a head seen from the side with the Brain at work in it; items = up to 3 little notes that light up one after another
 head:(t,k,l)=>drift(t,()=>{wash();glow(520,700,760,.07);at(540,700,lerp(1.12,1,out(seg(k,0,.7))),0,()=>{c.beginPath();c.moveTo(-190,560);c.bezierCurveTo(-190,400,-250,330,-330,200);c.bezierCurveTo(-450,-60,-370,-440,20,-450);c.bezierCurveTo(300,-450,390,-250,372,-60);c.lineTo(440,90);c.bezierCurveTo(450,120,420,130,384,134);c.lineTo(384,190);c.bezierCurveTo(404,206,392,226,376,232);c.bezierCurveTo(398,330,330,372,200,352);c.lineTo(186,560);fill('#12131A');line(CHALK,12);
    at(-10,170,1.16,0,()=>brain(t,{mood:face(l,'brain','thinking'),hat:l.hat,arms:[[-176,-240+Math.sin(t*4)*36],[176,-240+Math.sin(t*4+2)*36]]}))});
   (l.items||[]).slice(0,3).forEach((s,n)=>note(s,[270,800,540][n],[210,300,1180][n],pop(k,.35+n*.5)))}),
 // lying awake: items drift up from the pillow as thoughts
 bed:(t,k,l)=>cam(t,1.02+.03*out(seg(k,0,4)),540,860,()=>{wash();win(660,270,300,330);el(890,350,32,32,'#D9D7D0');glow(890,350,360,.13);floor();bx(60,770,40,G-770,12,W2,S2);bx(100,1010,900,190,24,W1,S2);ln([[130,1200],[130,G]],S2,12);ln([[970,1200],[970,G]],S2,12);rr(118,936,250,96,44,'#D9D7D0',INK,6);
   const br=Math.sin(t*1.6)*6;at(286,906+br*.3,1.5,-.22,()=>head(t,'a',face(l,'a','bored'),mouth(t,'a'),.2,CHALK));c.beginPath();c.moveTo(360,1020);c.bezierCurveTo(440,900+br,620,930+br,700,960);c.bezierCurveTo(800,930,900,960,985,1016);c.lineTo(985,1130);c.lineTo(360,1130);c.closePath();fill('#23252F');line(S2,7);curve([[392,1010],[450,960+br],[520,985]],CHALK,24);
   (l.items||[]).slice(0,3).forEach((s,n)=>note(s,[600,430,620][n],[700,560,420][n]+Math.sin(t*1.1+n)*9,pop(k,.25+n*.55),56,780))}),
 // walking along: the world slides by. alone false = both
 walk:(t,k,l)=>cam(t,1.04,540,860,()=>{const n=t*1.75,f=R[l.place]||R.street;wash();for(const u of[0,1])hold(()=>{c.translate(u*1080-((n*100)%1080),0);c.beginPath();c.rect(0,-1500,1080,5000);c.clip();calm=1;f(t);calm=0});
   const go=(x,id,o)=>{const m=(n+o)*Math.PI,hip=198+5*Math.cos(m*2);glow(x,G-420,400,.05);man(t,x,G,1.62,PO(7,0,[0,0],[0,0],[0,0],[0,0]),{id,mood:face(l,id),hip,low:1,look:.6,feet:feet(n+o,62,0,hip,30),hands:[[16-Math.sin(m)*64,-40],[20+Math.sin(m)*64,-40]]});mark(t,k,x,G-712,face(l,id),1.25)};
   if(l.alone===false&&P.b){go(770,'b',.6);go(330,'a',0)}else go(500,'a',0)}),
 cards:(t,k,l)=>drift(t,()=>{wash();panel(50,200,980,820,20);const cs=(l.items||[]).slice(0,4),ps=cs.length<3?[[300,360],[780,360]]:[[290,360],[790,350],[280,850],[800,860]],e=.3+cs.length*.32;cs.forEach((s,n)=>{const q=io(seg(k,e+n*.08,.4)),a=ps[n];if(q>0)ln([a,[lerp(a[0],540,q),lerp(a[1],605,q)]],ACC,6)});
   cs.forEach((s,n)=>{const q=pop(k,.1+n*.32);if(q>0)at(ps[n][0],ps[n][1],q,n%2?.03:-.03,()=>{rr(-200,-72,400,144,12,CHALK,INK,6);lab(s,0,4,54,INK,350);el(0,-72,12,12,S2,INK,4)})});
   const q=pop(k,e+.25);if(l.big&&q>0)at(540,605,q,0,()=>{rr(-310,-86,620,172,18,INK,ACC,8);glowT(String(l.big).toUpperCase(),0,5,110,ACC,560)});at(540,G+10,.62,0,()=>brain(t,{mood:face(l,'brain','smug'),hat:l.hat,arms:[[-190,-290+Math.sin(t*5)*20],[190,-290-Math.sin(t*5)*20]],look:[0,-.8]}));floorLine()}),
 phone:(t,k,l)=>drift(t,()=>{wash();glow(540,700,800,.10);rr(150,160,780,1130,70,'#0F1016',CHALK,10);ln([[150,300],[930,300]]);el(250,230,36,36,ASH);lab(l.big||(P.b||{}).name||'Them',310,232,56,CHALK,520,'left');let y=350;const ms=(l.items||[]).slice(-5);ms.forEach((m,n)=>{const me=/^me:/i.test(m),s=m.replace(/^(me|them):\s*/i,'');c.font='800 50px Montserrat';const rows=[''];s.split(' ').forEach(w=>{const u=(rows[rows.length-1]+' '+w).trim();if(c.measureText(u).width>450)rows.push(w);else rows[rows.length-1]=u});
    const w=Math.max(...rows.map(r=>c.measureText(r).width))+64,h=rows.length*62+40,x=me?890-w:190,q=pop(k,.12+Math.max(0,n-ms.length+2)*.45);if(q>0)at(x+w/2,y+h/2,q,0,()=>{rr(-w/2,-h/2,w,h,36,me?CHALK:'#262833');rows.forEach((r,i)=>lab(r,0,-h/2+52+i*62,50,me?INK:CHALK))});y+=h+22});if(l.typing){rr(190,y,170,84,42,'#262833');for(let i=0;i<3;i++)el(230+i*45,y+42+Math.sin(t*7-i)*8,11,11,ASH)}}),
 title:(t,k,l)=>drift(t,()=>{wash();glow(540,520,760,.09);big(l.big,k,330,170);const q=out(seg(k,.2,.5));ln([[540-330*q,450],[540+330*q,450]],ACC,8);(l.items||[]).slice(0,2).forEach((s,n)=>{const z=pop(k,.5+n*.6);if(z>0)at(540,590+n*190,z,0,()=>{rr(-430,-74,860,148,24,n?'#1C1216':'#12131A',n?ACC:S2,7);lab(s,0,4,66,n?ACC:CHALK,780)})});at(540,G+10,.92,0,()=>brain(t,{mood:face(l,'brain','smug'),hat:l.hat,arms:[[-185,-300+Math.sin(t*4)*18],[170,-70]],look:[0,-.8]}));floorLine()}),
 check:(t,k,l)=>drift(t,()=>{wash();big(l.big||'What do I know?',k,270,120);(l.items||[]).slice(0,4).forEach((s,n)=>{const yes=!/^x:/i.test(s),z=out(seg(k,.2+n*.42,.3)),x=165,y=440+n*150,d=io(seg(k,.42+n*.42,.3));if(z<=0)return;c.globalAlpha=z;at(540+(1-z)*70,y,1,0,()=>{panel(-440,-60,880,120,22,yes);lab(s.replace(/^(x|ok):\s*/i,''),-300,4,56,yes?CHALK:'#8B8D9B',700,'left')});c.globalAlpha=1;
    if(d>0&&yes){const p=[[x-26,y+2],[x-4,y+26],[x+32,y-26]];d<.4?ln([p[0],mixn(p[0],p[1],d/.4)],CHALK,13):ln([p[0],p[1],mixn(p[1],p[2],(d-.4)/.6)],CHALK,13)}else if(d>0){const e=48*cl(d*2),r=48*(d*2-1);ln([[x-24,y-24],[x-24+e,y-24+e]],ACC,13);if(r>0)ln([[x+24,y-24],[x+24-r,y-24+r]],ACC,13)}});floorLine();if((l.items||[]).length<4)man(t,540,G+10,.82,'think',{id:'a',live:1,mood:face(l,'a','happy')})}),
 crowd:(t,k,l)=>cam(t,1+.07*io(seg(k,0,3.5)),540,900,()=>{room(t,l.place);const st=!/ignore/i.test(l.big||'');for(const r of[0,1])for(let i=0;i<(r?6:7);i++){const x=(r?30:-30)+i*(r?205:190),n=r*7+i;if(r&&x>360&&x<720)continue;man(t,x,G-70+r*60,r?1.36:1.15,['stand','hips','think','stand'][n%4],{id:String.fromCharCode(102+n),col:r?'#6E7184':'#42444F',live:1,talk:false,f:(x<540)==st?1:-1,look:st?.9:.3,mood:st?'bored':'happy',noshade:1})}
   glow(540,G-400,480,.10);man(t,540,G+10,1.5,LIS[face(l,'a','embarrassed')]||'stand',{id:'a',live:1,mood:face(l,'a','embarrassed'),look:.1});(l.items||[]).slice(0,3).forEach((s,n)=>note(s,[270,800,540][n],[400,490,250][n],pop(k,.25+n*.35),48,500))}),
 clock:(t,k,l)=>drift(t,()=>{wash();glow(540,650,700,.09);const hm=/(\d{1,2}):(\d\d)/.exec(l.big||''),q=hm?2*((+hm[1]%12+hm[2]/60)/12*6.28319)-2.4*Math.exp(-k*3):k*(l.slow?.9:4.2);el(540,690,310,310,'#12131A',CHALK,12);for(let i=0;i<12;i++)at(540,690,1,i*.5236,()=>rr(-5,-284,10,i%3?26:44,5,i%3?S2:CHALK));at(540,690,1,q*.5,()=>rr(-9,-165,18,182,9,CHALK));at(540,690,1,q*6,()=>rr(-6,-250,12,270,6,ACC));el(540,690,16,16,CHALK);big(l.big,k,255,140);floorLine();man(t,880,G+10,.72,'slump',{id:'a',f:-1,live:1,mood:face(l,'a','bored')})}),
 split:(t,k,l)=>{const it=l.items||[];for(const n of[0,1])hold(()=>{c.beginPath();c.rect(n?543:0,0,537,H);c.clip();cam(t,1.02,n?270:810,860,()=>{room(t,n?l.place2||l.place:l.place);glow(540,G-420,430,.07);const id=n&&l.same===false?'b':'a',m=face(l,n?'b':'a',n?'happy':'worried');man(t,540,G,1.45,(n?SPK:LIS)[m]||'stand',{id,live:1,mood:m})})});rr(537,-20,6,H+40,0,S2);for(const n of[0,1]){const z=pop(k,.15+n*.5);if(z>0)at(270+n*540,290,z,0,()=>{rr(-230,-64,460,128,22,INK,n?ACC:CHALK,7);txt(String(it[n]||'').toUpperCase(),0,4,74,n?ACC:CHALK,{max:400})})}},
 quiz:(t,k,l,i)=>drift(t,()=>{wash();glow(540,600,760,.07);const it=l.items||[],w=+l.pick||0;big(l.big,k,270,120);[0,1].forEach(n=>{const z=pop(k,.1+n*.22),on=w==n+1,off=w&&!on;if(z>0)at(540,520+n*230,z*(on?1+.012*Math.sin(t*5):1),0,()=>{c.globalAlpha=off?.3:1;rr(-450,-92,900,184,30,on?CHALK:'#12131A',on?CHALK:S2,7);el(-360,0,56,56,on?INK:'#23252F');txt('AB'[n],-360,5,76,CHALK);lab(it[n],-270,4,66,on?INK:CHALK,660,'left');c.globalAlpha=1})});
   if(!w){const e=LINES[i+1]?LINES[i+1].s:LINES[i].s+3,q=cl(1-k/Math.max(1.5,e-LINES[i].s));rr(90,905,900,16,8,'#1E2029');rr(90,905,Math.max(16,900*q),16,8,ACC)}at(540,G+10,.78,0,()=>brain(t,{mood:face(l,'brain',w?'smug':'thinking'),hat:l.hat,arms:[[-185,-290+Math.sin(t*5)*18],[185,-290-Math.sin(t*5)*18]],look:[0,-.8]}));floorLine()}),
 news:(t,k,l)=>cam(t,1+.02*out(seg(k,0,4)),540,860,()=>{wash();for(let i=0;i<5;i++)for(let j=0;j<4;j++)bx(-40+i*240,150+j*200,210,170,8,rnd(i*5+j+Math.floor(t*1.2))>.8?'#1A1C25':W1);glow(540,760,600,.10);at(540,1130,1.35,0,()=>brain(t,{mood:face(l,'brain','angry'),hat:l.hat||'headset',arms:[[-150,-40],[176,-210+Math.sin(t*5)*36]]}));bx(-100,1080,1280,220,0,'#14151C',S2);at(lerp(-1100,0,out(seg(k,.1,.4))),0,1,0,()=>{rr(60,190,360,74,8,ACC);txt('BREAKING',240,230,54,INK);rr(60,264,960,150,8,INK,CHALK,7);txt(String(l.big||'').toUpperCase(),540,343,96,CHALK,{max:900})});
   rr(-100,1170,1280,90,0,CHALK);const s=((l.items||[]).join('   •   ')||'MORE AT NEVER').toUpperCase()+'   •   ';c.font='800 50px Montserrat';const w=c.measureText(s).width;for(let i=0;i<6;i++)lab(s,60-(t*150)%w+i*w,1217,50,INK,9999,'left')}),
 wild:(t,k,l)=>{cam(t,1.04+.04*out(seg(k,0,4)),540,860,()=>{room(t,l.place);const two=l.alone===false&&P.b;glow(540,G-420,520,.07);man(t,two?320:540,G,1.5,LIS[face(l,'a','worried')]||'stand',{id:'a',live:1,mood:face(l,'a','worried')});if(two)man(t,780,G,1.5,'hips',{id:'b',live:1,f:-1,mood:face(l,'b')})});
   for(const s of[-1,1])for(let i=0;i<7;i++)at(540+s*(610-i*10),1990-i*270,1,s*(-.55-.1*i+Math.sin(t*.9+i)*.035),()=>{c.beginPath();c.moveTo(0,80);c.quadraticCurveTo(-70,-160,0,-400);c.quadraticCurveTo(70,-160,0,80);fill(i%2?'#0D0E12':'#14151B');line(S1,5);ln([[0,60],[0,-330]],S1,4)});
   if(l.big){const z=out(seg(k,.2,.45)),h=(l.items||[])[0];c.globalAlpha=z;rr(110,190+(1-z)*20,860,h?200:130,14,'rgba(10,10,14,.9)',CHALK,5);txt(String(l.big).toUpperCase(),540,256,88,CHALK,{max:800});if(h)lab(h,540,340,50,ASH,790);c.globalAlpha=1}},
 end:(t,k,l)=>cam(t,1.03+.02*out(seg(k,0,3)),540,860,()=>{wash();glow(540,760,760,.10);floor();at(540,G,1.6,0,()=>brain(t,{mood:face(l,'brain','smug'),hat:l.hat,arms:[[-120,-40],[l.prop?150:180,l.prop?-110:-250+Math.sin(t*5)*30]]}));if(l.prop)at(805,G-196,1,Math.sin(t*2)*.04,()=>prop(t,l.prop));const z=pop(k,.15);if(z>0)at(540,330,z,0,()=>{glowT('NOTICE THE MIND',0,0,108,CHALK);lab('@noticethemind',0,92,50,ASH)})})};
function prop(t,s){if(s=='phone')rr(-34,-60,68,122,14,INK,CHALK,7);else if(s=='cake'){path([[-60,30],[60,30],[60,-30]],W2,CHALK,7);ln([[-44,22],[60,-6]],CHALK,5)}else if(s=='coffee'){rr(-42,-40,76,84,12,W2,CHALK,7);curve([[34,-20],[68,2],[34,24]],CHALK,7);curve([[-8,-56],[6,-80],[-8,-104]],ASH,5)}else if(s=='trophy'){path([[-48,-64],[48,-64],[24,14],[-24,14]],W2,CHALK,7);ln([[0,14],[0,44]],CHALK,9);ln([[-32,46],[32,46]],CHALK,10)}else if(s=='book'){rr(-76,-40,76,84,5,W2,CHALK,7);rr(0,-40,76,84,5,W2,CHALK,7)}else pot(0,50,t)}
// ---- from picture to picture: people scenes glide inside one room; everything else moves through a soft push
const drawn=(t,i)=>(VIEW[LN[i].view]||act)(t,Math.max(0,t-LINES[i].s+.1),LN[i],i),TR=.4;
function wrap(s,z,max){c.font=`700 ${z}px Oswald`;if(c.measureText(s).width<=max)return[s];const w=s.split(' ');let best=[s],d=1e9;for(let i=1;i<w.length;i++){const a=w.slice(0,i).join(' '),b=w.slice(i).join(' '),q=Math.max(c.measureText(a).width,c.measureText(b).width);if(q<d){d=q;best=[a,b]}}return best}
function scene(t){const i=idx(t),u=t-(LINES[i].s-.1),a=LN[i-1],b=LN[i],same=a&&a.view==b.view&&a.place==b.place&&(b.view=='walk'||b.view=='quiz'),IN=/brain|head|dream|bed/,
    pl=CINE.plan(i),tr=pl?pl.tr:i>0&&!joined(i)&&!same?(IN.test(b.view)||IN.test(a.view)?'zoom':'slide'):'none',L=CINE.len(tr),draw=(t,j)=>CINE.shoot(t,j,()=>drawn(t,j));
  if(i>0&&L&&u<L){const q=u/L,e=q<.5?4*q*q*q:1-Math.pow(2-2*q,3)/2,inn=IN.test(b.view);
    if(!/zoom|slide/.test(tr))CINE.mix(tr,q,()=>draw(t,i-1),()=>draw(t,i),i);
    else if(tr=='zoom'){const first=q<.45,k=first?q/.45:(q-.45)/.55,z=first?lerp(1,inn?1.5:.86,k*k):lerp(inn?.84:1.22,1,out(k));hold(()=>{c.translate(540,640);c.scale(z,z);c.translate(-540,-640);draw(t,first?i-1:i)});c.fillStyle=`rgba(10,10,14,${first?k*k:Math.pow(1-k,2)})`;c.fillRect(0,0,W,H)}
    else{const s=i%2?1:-1,put=(o,f)=>hold(()=>{c.translate(o,0);c.beginPath();c.rect(0,0,W,H);c.clip();f()});put(-s*W*e,()=>draw(t,i-1));put(s*W*(1-e),()=>draw(t,i))}}
  else draw(t,i);
  CINE.fx(t,i,u);
  let g=c.createLinearGradient(0,1270,0,1560);g.addColorStop(0,'rgba(10,10,14,0)');g.addColorStop(.45,'rgba(10,10,14,.86)');g.addColorStop(1,'rgba(10,10,14,.96)');c.fillStyle=g;c.fillRect(0,1260,W,H);
  g=c.createRadialGradient(540,800,560,540,860,1150);g.addColorStop(0,'rgba(6,6,9,0)');g.addColorStop(1,'rgba(6,6,9,.6)');c.fillStyle=g;c.fillRect(0,0,W,H);
  if(i==0&&STORY.hook&&!/quiz|title|check|clock|wild|news/.test(b.view))wrap(STORY.hook.toUpperCase(),112,940).forEach((r,n)=>{c.globalAlpha=lerp(.5,1,out(seg(t,0,.25)));glowT(r,540,(/bed|head|dream/.test(b.view)?185:190)+n*124,112,CHALK,940);c.globalAlpha=1});
  says(t);CINE.grain(t)}

// Notice the Mind cartoon world. The art style is fixed; people, places, props and shots come from the story file.
const INK='#1b1630',SK=['#E9A67C','#C98457','#8A5636','#F2C6A0','#A86B45','#5F3A26'],HC=['#3A2352','#1d1a26','#7A3B1E','#D9963A','#8d8aa0','#B5452C'];
const TOP={purple:'#6C5CE7',green:'#2E7D6B',red:'#E0524A',blue:'#2F80ED',yellow:'#F2B233',pink:'#E86AA6',orange:'#F0854A',teal:'#1FA3A3'};
const CAPC={brain:'#FF8FB8',narr:'#FFE98A',a:'#A9F0D1',b:'#FFC23D'};
const P=STORY.people||{},LN=STORY.lines;
const wash=col=>{c.fillStyle=col;c.fillRect(-900,-900,3000,4000)};
const box=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
// mood -> face
const MOOD={calm:{m:'flat',b:.02},happy:{m:'smile',b:.06,r:8},smug:{m:'smile',b:-.1,o:.7},worried:{m:'wobble',b:.28,r:16,s:1},panic:{m:'wobble',b:.32,r:28,p:.22,s:1},angry:{m:'frown',b:-.3},sad:{m:'frown',b:.3},shocked:{m:'frown',b:.12,r:34,p:.2},bored:{m:'flat',b:0,o:.55},thinking:{m:'flat',b:.14,r:6,l:[.5,-.8]},embarrassed:{m:'wobble',b:.22,l:[-.6,.6],s:1}};
const mood=n=>MOOD[n]||MOOD.calm;
function hair(st,col){const f=()=>{fill(col);line(INK,10)};
  if(st=='bald')return;c.beginPath();
  if(st=='long'){c.moveTo(-178,150);c.bezierCurveTo(-240,-280,240,-280,178,150);c.lineTo(128,150);c.bezierCurveTo(160,-40,120,-120,30,-96);c.bezierCurveTo(-60,-70,-150,-70,-128,150);c.closePath();return f()}
  if(st=='curly'){[[-140,-70,62],[-120,-150,66],[-45,-195,70],[45,-195,70],[120,-150,66],[140,-70,62],[0,-160,80]].forEach(b=>el(b[0],b[1],b[2]+8,b[2]+8,INK));[[-140,-70,62],[-120,-150,66],[-45,-195,70],[45,-195,70],[120,-150,66],[140,-70,62],[0,-160,80]].forEach(b=>el(b[0],b[1],b[2],b[2],col));return}
  if(st=='bun'){el(0,-215,66,58,col,INK,10);c.beginPath()}
  if(st=='short'){c.moveTo(-170,-30);c.lineTo(-172,-110);c.bezierCurveTo(-130,-230,130,-230,172,-110);c.lineTo(170,-30);c.bezierCurveTo(140,-120,60,-104,0,-112);c.bezierCurveTo(-70,-104,-140,-120,-170,-30);return f()}
  c.moveTo(-168,-20);c.bezierCurveTo(-200,-250,200,-260,168,-20);c.bezierCurveTo(120,-90,60,-110,10,-70);c.bezierCurveTo(-40,-110,-120,-90,-168,-20);f()}
function person(t,id,o={}){ // origin = chin
  const p=P[id]||{},n=id.charCodeAt(0),M=mood(o.mood),skin=SK[(p.skin??n)%6],top=TOP[p.top]||Object.values(TOP)[n%8],hc=HC[(p.hair_color??n)%6],dy=Math.sin(t*2+n)*4;
  at(0,dy,1,0,()=>{
  rr(-190,60,380,620,120,top,INK,10);
  if(p.outfit=='suit'){path([[-70,62],[70,62],[0,230]],'#fff',INK,9);path([[-22,100],[22,100],[34,300],[0,344],[-34,300]],'#FF6B4A',INK,8)}
  else if(p.outfit=='hoodie'){curve([[-60,90],[0,150],[60,90]],INK,9);curve([[-50,110],[-56,180],[-52,235]],'#fff',9);curve([[50,110],[56,180],[52,235]],'#fff',9)}
  else curve([[-70,78],[0,140],[70,78]],INK,10);
  if(o.arms!==false)for(const s of[-1,1]){const up=o.point&&s==1,q=up?[[165,160],[300,210],[290,20]]:[[s*165,160],[s*260,320],[s*150,430]];curve(q,INK,86);curve(q,top,66);el(q[2][0],q[2][1],42,40,skin,INK,9)}
  rr(-45,20,90,90,30,skin,INK,9);
  at(0,-110,1,(o.tilt||0)+boil(t,n,.008)+(said(t,id)?Math.sin(t*8)*.025:0),()=>{
    if(p.hair=='long')rr(-178,-120,356,330,90,hc,INK,10);
    el(-158,14,30,42,skin,INK,9);el(158,14,30,42,skin,INK,9);el(0,0,160,172,skin,INK,10);hair(p.hair||'messy',hc);
    if(p.hair=='cap'){rr(-172,-200,344,140,[130,130,20,20],top,INK,10);rr(20,-88,210,34,17,top,INK,9)}
    eyes(t,n,40,62,{look:o.look||M.l,pupil:M.p,open:M.o,brow:M.b,raise:M.r||0});
    if(p.glasses){for(const s of[-1,1])rr(s*64-54,-48,108,96,34,'rgba(255,255,255,.22)',INK,9);curve([[-10,-8],[0,-16],[10,-8]],INK,9)}
    if(p.beard){c.beginPath();c.moveTo(-150,40);c.bezierCurveTo(-140,200,140,200,150,40);c.bezierCurveTo(90,72,-90,72,-150,40);fill(hc);line(INK,9)}
    at(0,96,1,0,()=>lips(mouth(t,id),M.m,40));
    if(M.s)for(let i=0;i<3;i++){const k=(t*1.3+i/3)%1;at(142+i*12,-70+k*190,1-k*.3,0,()=>{c.beginPath();c.moveTo(0,-26);c.quadraticCurveTo(26,12,0,20);c.quadraticCurveTo(-26,12,0,-26);fill('#8FE3FF');line(INK,6)})}})})}
function brain(t,o={}){const M=mood(o.mood),j=Math.abs(Math.sin(t*(o.hop||0)))*36; // origin = feet
  at(0,-j,1,boil(t,3,.02),()=>{
    for(const s of[-1,1]){curve([[s*60,-60],[s*66,-25],[s*62,0]],INK,24);el(s*76,2,40,20,'#fff',INK,8);
      const a=o.arms?o.arms[s<0?0:1]:[s*250,-60+Math.sin(t*14+s)*30];curve([[s*170,-200],[s*235,-190],a],INK,24);el(a[0],a[1],30,28,'#FF8FB8',INK,8)}
    const B=[[-130,-170,88],[130,-170,88],[-140,-270,84],[140,-270,84],[-70,-350,88],[70,-350,88],[0,-200,130]];B.forEach(b=>el(b[0],b[1],b[2]+9,b[2]+9,INK));B.forEach(b=>el(b[0],b[1],b[2],b[2],'#FF8FB8'));
    [[[-190,-250],[-120,-220],[-150,-160]],[[190,-250],[120,-220],[150,-160]],[[0,-430],[-24,-390],[20,-370],[0,-335]],[[-120,-330],[-70,-380],[-40,-320]],[[120,-330],[70,-380],[40,-320]]].forEach(p=>curve(p,'#D9578C',11));
    at(0,-250,1,0,()=>eyes(t,4,46,62,{look:o.look||M.l,pupil:M.p||.3,brow:M.b,raise:(M.r||0)*.5+4,open:M.o}));at(0,-145,1,0,()=>lips(mouth(t,'brain'),M.m,50));
    const h=o.hat;
    if(h=='helmet'){c.beginPath();c.arc(0,-405,125,Math.PI,0);c.closePath();fill('#FFC23D');line(INK,10);rr(-165,-418,330,34,17,'#FFC23D',INK,9)}
    if(h=='crown')path([[-120,-400],[-140,-540],[-60,-470],[0,-570],[60,-470],[140,-540],[120,-400]],'#FFC23D',INK,10);
    if(h=='party'){path([[-85,-405],[85,-405],[0,-600]],'#3DBE7B',INK,10);el(0,-605,26,26,'#FFC23D',INK,8)}
    if(h=='detective'){rr(-190,-420,380,34,17,'#8A5A3C',INK,9);rr(-120,-530,240,120,[60,60,10,10],'#A8714C',INK,10);rr(-120,-450,240,30,4,'#5b3a26')}
    if(h=='judge'){for(const s of[-1,1])for(let i=0;i<4;i++)el(s*(120+i*18),-420+i*62,44,40,'#f3f0e8',INK,8);rr(-130,-500,260,110,60,'#f3f0e8',INK,10)}
    if(h=='headset'){c.beginPath();c.arc(0,-330,200,Math.PI*1.08,-.08*Math.PI);line(INK,26);for(const s of[-1,1])rr(s*205-34,-340,68,110,24,'#3DBE7B',INK,9)}})}
function plant(t){path([[-60,0],[60,0],[44,100],[-44,100]],'#E0703F',INK,9);for(const[a,l]of[[-.9,120],[-.4,165],[.05,185],[.5,160],[1,115]])at(0,0,1,a+Math.sin(t*5+a)*.06,()=>{c.beginPath();c.moveTo(0,0);c.quadraticCurveTo(-46,-l*.6,0,-l);c.quadraticCurveTo(46,-l*.6,0,0);fill('#3DBE7B');line(INK,8)})}
// each episode gets its own colour mood; the characters and line style stay the same
const THEME=[{},{'#4636A8':'#0F6E6E','#5344BD':'#14807E','#FF9D6B':'#FFC94A','#FF8B54':'#FFBB2E'},{'#4636A8':'#A3305E','#5344BD':'#B83B6D','#FF9D6B':'#7CD4C4','#FF8B54':'#66C7B5'},{'#4636A8':'#1F5FA8','#5344BD':'#2A6EBB','#FF9D6B':'#FF9CC0','#FF8B54':'#FF8AB3'},{'#4636A8':'#B4532A','#5344BD':'#C36035','#FF9D6B':'#9FB8FF','#FF8B54':'#8CA8FB'}][(STORY.theme||0)%5];
function rays(t,a,b,x=540,y=800){a=THEME[a]||a;b=THEME[b]||b;wash(a);for(let i=0;i<16;i+=2){const q=t*.35+i*Math.PI/8;path([[x,y],[x+2400*Math.cos(q),y+2400*Math.sin(q)],[x+2400*Math.cos(q+.393),y+2400*Math.sin(q+.393)]],b)}}
const win=(x,y,w,h,sky='#9BE1FF')=>{rr(x,y,w,h,16,sky,INK,10);path([[x+w/2,y],[x+w/2,y+h]],null,INK,9);path([[x,y+h/2],[x+w,y+h/2]],null,INK,9)};
const lamp=(x,y)=>{path([[x,-900],[x,y]],null,INK,9);path([[x-80,y+70],[x+80,y+70],[x+40,y],[x-40,y]],'#FFC23D',INK,9);c.fillStyle='rgba(255,240,170,.25)';path([[x-70,y+75],[x+70,y+75],[x+260,y+900],[x-260,y+900]],'rgba(255,240,170,.16)')};
const PLACE={
 office:t=>{wash('#FFD9A0');box(-900,1250,3000,1800,'#F5B971');win(90,250,330,400);rr(640,260,330,230,12,'#fff',INK,9);for(let i=0;i<4;i++)rr(680,300+i*42,[230,180,250,140][i],14,7,['#6C5CE7','#FF6B4A','#3DBE7B','#FFC23D'][i])},
 bedroom:t=>{wash('#2C2A5E');box(-900,1250,3000,1800,'#221F4A');win(640,240,330,400,'#141433');el(760,380,44,44,'#F8F1CF');rr(-60,900,620,500,60,'#8C80DD',INK,10);rr(-30,820,300,150,60,'#fff',INK,10)},
 cafe:t=>{wash('#BFE3D0');box(-900,1250,3000,1800,'#8A5A3C');rr(60,240,960,90,14,'#E0524A',INK,10);for(let i=0;i<5;i++)box(70+i*192,245,96,80,'#fff');lamp(300,380);lamp(790,420);rr(620,640,380,20,6,'#8A5A3C',INK,8);[0,1,2].forEach(i=>rr(660+i*110,570,70,70,12,['#FFC23D','#fff','#FF8FB8'][i],INK,8))},
 kitchen:t=>{wash('#FFE7B8');box(-900,1250,3000,1800,'#D9A066');for(let i=0;i<3;i++){rr(50+i*340,230,310,270,14,'#3DA58A',INK,10);el(320+i*340,370,14,14,'#FFC23D',INK,6)}rr(-100,980,1300,60,10,'#fff',INK,10);rr(640,800,250,180,16,'#E0524A',INK,10)},
 livingroom:t=>{wash('#F7B7A3');box(-900,1250,3000,1800,'#C97B63');rr(120,260,260,200,8,'#fff',INK,10);el(250,360,60,60,'#FFC23D');rr(90,860,900,420,80,'#4B7BE5',INK,12);rr(130,980,400,180,40,'#6C95F0',INK,8);rr(550,980,400,180,40,'#6C95F0',INK,8);lamp(860,300)},
 street:t=>{wash('#8FD3F4');[[0,420,260,'#F0854A'],[270,300,250,'#6C5CE7'],[530,480,240,'#F2B233'],[780,340,300,'#2E7D6B']].forEach(([x,y,w,q])=>{rr(x,y,w,1100,8,q,INK,10);for(let r=0;r<5;r++)for(let k=0;k<2;k++)rr(x+40+k*(w/2-10),y+50+r*130,60,74,6,'#FFF2C7',INK,6)});box(-900,1250,3000,1800,'#5c5a70');box(-900,1240,3000,60,'#b9b6cc')},
 party:t=>{wash('#4B2A7B');box(-900,1300,3000,1800,'#33195a');for(let i=0;i<16;i++)el(60+i*66,250+Math.sin(i*.9)*50,20,24,['#FFC23D','#FF8FB8','#3DBE7B','#8FE3FF'][(i+Math.floor(t*3))%4],INK,6);for(let i=0;i<4;i++){const q=t*.7+i*1.6;path([[540,120],[540+1600*Math.cos(q),120+1600*Math.abs(Math.sin(q))],[540+1600*Math.cos(q+.2),120+1600*Math.abs(Math.sin(q+.2))]],'rgba(255,200,120,.13)')}el(540,150,90,90,'#d8d4ea',INK,9)},
 gym:t=>{wash('#CFE8F5');box(-900,1250,3000,1800,'#4a5568');rr(70,240,940,620,14,'#eaf7ff',INK,10);path([[70,520],[420,240]],null,'#fff',26,false);for(const y of[980,1080]){rr(120,y,840,22,11,'#8d97a5',INK,7);for(const x of[170,300,780,900])rr(x-30,y-50,60,120,14,INK)}},
 classroom:t=>{wash('#F6E2B3');box(-900,1250,3000,1800,'#C98B52');rr(90,240,900,480,16,'#2E7D6B',INK,14);txt('a + b = ?',370,400,110,'rgba(255,255,255,.75)');path([[160,560],[520,560]],null,'rgba(255,255,255,.5)',8,false);path([[160,620],[430,620]],null,'rgba(255,255,255,.5)',8,false)},
 park:t=>{wash('#A7E3FF');el(850,330,90,90,'#FFE27A');for(const[x,y]of[[200,360],[560,280]]){el(x,y,110,44,'#fff');el(x+70,y-30,70,40,'#fff')}el(150,1300,700,330,'#7BCB6B');el(1000,1330,700,300,'#5FB85B');box(-900,1300,3000,1800,'#5FB85B');rr(870,760,60,560,10,'#8A5A3C',INK,9);el(900,700,190,180,'#3DA55B',INK,10)},
 elevator:t=>{wash('#B9B6CC');rr(120,180,840,1300,10,'#8d8aa0',INK,12);path([[540,180],[540,1480]],null,INK,10);rr(400,70,280,90,16,INK);txt(String(9-Math.floor(t/2)%9),540,118,76,'#FF5A6A');box(-900,1440,3000,1500,'#5c5a70')},
 restaurant:t=>{wash('#7A2E3B');box(-900,1250,3000,1800,'#4d1b27');lamp(300,330);lamp(780,330);for(let i=0;i<3;i++){rr(80+i*330,520,230,230,10,'#F8E3C0',INK,9);el(195+i*330,635,62,70,['#3DBE7B','#FFC23D','#8FE3FF'][i])}},
 shop:t=>{wash('#FFE0EC');box(-900,1250,3000,1800,'#E8A9BF');for(let r=0;r<3;r++){rr(60,430+r*230,960,24,6,'#8A5A3C',INK,8);for(let k=0;k<7;k++)rr(90+k*134,320+r*230+rnd(r*9+k)*30,90,110-rnd(r*9+k)*30,12,Object.values(TOP)[(r*3+k)%8],INK,7)}},
 bus:t=>{wash('#F2B233');for(let i=0;i<3;i++){rr(50+i*345,260,300,420,40,'#A7E3FF',INK,12);const x=((t*-420+i*300)%900+900)%900;hold(()=>{c.beginPath();c.roundRect(54+i*345,264,292,412,36);c.clip();rr(x-200+i*200,470,160,300,6,'#7b8ba3')})}box(-900,1250,3000,1800,'#5c5a70');path([[-900,200],[2000,200]],null,INK,14,false);for(let i=0;i<4;i++)curve([[150+i*260,200],[150+i*260+Math.sin(t*3+i)*14,260],[150+i*260+Math.sin(t*3+i)*22,310]],INK,14)},
 stage:t=>{wash('#8C1C2E');for(let i=0;i<14;i++)box(-60+i*90,-900,44,2300,'rgba(0,0,0,.16)');path([[540,-100],[130,1400],[950,1400]],'rgba(255,245,200,.28)');box(-900,1330,3000,1800,'#6b3f24');el(540,1390,420,70,'rgba(255,245,200,.35)')},
 control:t=>{const f=(Math.sin(t*12)+1)/2;wash('#5A1230');wash(`rgba(255,60,70,${.15+.4*f})`);for(let r=0;r<3;r++)for(let k=0;k<4;k++){const x=70+k*245,y=230+r*150,on=rnd(Math.floor(t*6)+r*9+k)>.45,q=on?'#FFC23D':'#FF5A6A';rr(x,y,205,115,16,'#2A0C22',INK,9);if((r+k)%2){c.beginPath();for(let i=0;i<9;i++)c.lineTo(x+20+i*21,y+58+Math.sin(i*2+t*20+k)*30);line(q,8)}else txt(on?'!!':'ALERT',x+102,y+62,50,q)}box(-900,1330,3000,1800,'#3B0B23');path([[-900,1330],[2100,1330]],null,INK,10)}};
const place=(t,n)=>(PLACE[n]||PLACE.livingroom)(t);
const isFront={office:1,cafe:1,restaurant:1,classroom:1};
function table(t,n){if(n=='office'||n=='classroom'){rr(-100,1330,1280,120,26,'#B5673B',INK,10);box(-100,1445,1280,900,'#94502B');if(n=='office'){rr(120,1150,250,180,18,'#4B4668',INK,10);at(930,1225,1,0,()=>plant(t))}}
  else{el(540,1500,620,150,n=='cafe'?'#fff':'#F3E9DA',INK,11);for(const x of[300,780]){rr(x-48,1340,96,90,14,'#fff',INK,9);curve([[x+48,1360],[x+92,1380],[x+48,1412]],INK,10)}}}
const big=(s,y,z,col,o={})=>txt(String(s||'').toUpperCase(),540,y,z,col,{max:930,st:INK,sw:z*.17,...o});
const card=(s,z=62,w=330)=>{rr(-w/2,-85,w,170,10,'#fff',INK,8);txt(String(s).toUpperCase(),0,4,z,INK,{max:w-40});el(0,-85,16,16,'#FF4D5E',INK,5)};
const A=o=>o.a||'a',other=id=>id=='a'?'b':'a';
// each view: (time, seconds into the line, punch-in, line)
const VIEW={
 two:(t,k,p,l)=>cam(t,(1+.07*out(seg(k,0,2)))*p,540,860,()=>{place(t,l.place);const f=l.faces||{};at(770,800,1.12,0,()=>person(t,'b',{mood:f.b,look:[-.7,.2],point:l.point=='b'}));at(300,960,1.12,0,()=>person(t,'a',{mood:f.a,look:[.8,-.2],point:l.point=='a'}));if(isFront[l.place])table(t,l.place)}),
 solo:(t,k,p,l)=>{const id=P[l.focus]?l.focus:P[l.who]?l.who:'a';cam(t,1.28*p*(1+.05*seg(k,0,3)),540,890,()=>{place(t,l.place);at(540,1000,1.35,-.03,()=>person(t,id,{mood:(l.faces||{})[id],point:l.point==id}))})},
 brain:(t,k,p,l)=>cam(t,1.04*p,540,900,()=>{place(t,l.place||'control');at(540,1320,1.4,Math.sin(t*9)*.02,()=>brain(t,{mood:(l.faces||{}).brain||'panic',hat:l.hat,hop:/panic|angry|happy|shocked/.test((l.faces||{}).brain||'panic')?11:4,arms:[[-260,-330+Math.sin(t*16)*28],[240,-235]]}))},/panic|angry/.test((l.faces||{}).brain)?12:3),
 cards:(t,k,p,l)=>cam(t,p,540,860,()=>{const cs=(l.items||[]).slice(0,4);wash('#D9A066');rr(40,190,1000,880,20,'#C4824A',INK,14);const pos=[[290,390,-.07],[790,370,.06],[270,820,.05],[810,830,-.06]],lp=seg(k,.3+cs.length*.3,.6);
   cs.forEach((s,n)=>{const z=back(seg(k,.1+n*.3,.25));if(z>0)at(pos[n][0],pos[n][1],z,pos[n][2],()=>card(s,64,400))});
   if(lp>0)cs.forEach((s,n)=>path([[pos[n][0],pos[n][1]+85],[lerp(pos[n][0],540,lp),lerp(pos[n][1]+85,600,lp)]],null,'#FF4D5E',8,false));
   if(l.big){const z=back(seg(k,.3+cs.length*.3,.3));if(z>0)at(540,605,z,-.03,()=>{rr(-290,-80,580,160,10,'#FFE98A',INK,9);txt(String(l.big).toUpperCase(),0,4,104,'#E0263C',{max:530})})}
   box(-700,1720,2600,1300,'#A8642F');at(540,1810,1.15,0,()=>brain(t,{mood:(l.faces||{}).brain||'shocked',hat:l.hat,hop:7,arms:[[-280,-420],[290,-470+Math.sin(t*15)*20]],look:[0,-.5]}))},4),
 phone:(t,k,p,l)=>cam(t,p*(1+.04*seg(k,0,4)),540,860,()=>{rays(t,'#4636A8','#5344BD');at(540,820,1,-.02+Math.sin(t*1.3)*.008,()=>{rr(-400,-680,800,1500,90,'#15122a',INK,14);rr(-360,-630,720,1400,60,'#F4F1FF');rr(-360,-630,720,150,[60,60,0,0],'#6C5CE7');txt(l.big||(P.b||{}).name||'Them',0,-552,70,'#fff',{f:'Montserrat',w:800,max:600});
   let y=-420;const ms=(l.items||[]).slice(-5),o=k<.2&&ms.length>1?0:1;ms.forEach((m,n)=>{const me=/^me:/i.test(m),s=m.replace(/^(me|them):\s*/i,'');const a=ms.length-1-n,z=a==0?back(seg(k,.12,.25)):1;c.font='800 54px Montserrat';const ws=s.split(' '),rows=[''];ws.forEach(w=>{if(c.measureText(rows[rows.length-1]+' '+w).width>470)rows.push(w);else rows[rows.length-1]=(rows[rows.length-1]+' '+w).trim()});
     const w=Math.max(...rows.map(r=>c.measureText(r).width))+70,h=rows.length*66+44,x=me?330-w:-330;if(z>0)at(x+w/2,y+h/2,z,0,()=>{rr(-w/2,-h/2,w,h,40,me?'#6C5CE7':'#fff',INK,7);rows.forEach((r,i)=>txt(r,0,-h/2+55+i*66,54,me?'#fff':INK,{f:'Montserrat',w:800}))});y+=h+26});
   if(l.typing){rr(-330,y,190,96,46,'#fff',INK,7);for(let i=0;i<3;i++)el(-285+i*50,y+48+Math.sin(t*9-i)*10,14,14,'#8C80DD')}})}),
 dream:(t,k,p,l)=>cam(t,p,540,860,()=>{place(t,l.place);const id=P[l.focus]?l.focus:'a';at(540,1010,1.25,Math.sin(t*3)*.03,()=>person(t,id,{mood:(l.faces||{})[id]||'panic'}));for(let i=0;i<22;i++){const q=i/22*6.283+t*.1;el(540+640*Math.cos(q),860+1010*Math.sin(q),170+18*Math.sin(t*2+i),150,'#fff')}
   (l.items||[]).slice(0,3).forEach((s,n)=>{const z=back(seg(k,.3+n*.45,.25));if(z>0)at([310,780,540][n],[440,560,260][n],z,[-.1,.08,-.03][n],()=>txt(String(s).toUpperCase(),0,0,124,'#FF4D5E',{st:INK,sw:20,max:480}))})}),
 title:(t,k,p,l)=>cam(t,p,540,860,()=>{rays(t,'#4636A8','#5344BD');big(l.big,310,150,'#FFE98A');const it=l.items||[];rr(90,450,900,170,26,'#fff',INK,10);txt(String(it[0]||''),540,538,84,INK,{f:'Montserrat',w:800,max:820});const g=k>1.2;rr(90,670,900,330,26,g?'#2A0C22':'#8C80DD',INK,10);if(!g)txt('?',540,842,270,'#fff');else{const z=back(seg(k,1.2,.25));at(540,838,z,-.03,()=>txt(String(it[1]||'').toUpperCase(),0,0,150,'#FF6B7A',{max:800}))}
   at(800,1750,1.05,0,()=>brain(t,{mood:(l.faces||{}).brain||'smug',hat:l.hat,hop:g?8:0,arms:[[-250,-480+Math.sin(t*9)*20],[260,-120]]}))}),
 check:(t,k,p,l)=>cam(t,p,540,860,()=>{wash('#BFF3DC');box(-700,1400,2600,1500,'#94E2C0');big(l.big||'What do I know?',290,140,'#6C5CE7',{st:'#fff'});at(540,1700,1.05,0,()=>person(t,'a',{mood:(l.faces||{}).a||'happy',look:[0,-1]}));
   (l.items||[]).slice(0,4).forEach((s,n)=>{const yes=!/^x:/i.test(s),z=back(seg(k,.25+n*.4,.25));if(z>0)at(540,470+n*160,z,0,()=>{rr(-440,-66,880,132,24,'#fff',INK,9);txt(s.replace(/^(x|ok):\s*/i,''),-300,4,60,yes?INK:'#8a86a3',{a:'left',f:'Montserrat',w:800,max:700});if(yes)path([[-400,5],[-372,34],[-330,-30]],null,'#19A566',17,false);else{path([[-396,-28],[-340,28]],null,'#FF4D5E',16,false);path([[-340,-28],[-396,28]],null,'#FF4D5E',16,false)}})})}),
 crowd:(t,k,p,l)=>cam(t,p*(1+.06*seg(k,0,3)),540,860,()=>{place(t,l.place);const st=!/ignore/i.test(l.big||'');for(let r=0;r<2;r++)for(let i=0;i<5;i++){const n=r*5+i,x=110+i*215+(r?-60:0),y=560+r*230;at(x,y,.62,0,()=>{el(0,-110,160,172,SK[(n*5+1)%6],INK,10);hair(['short','messy','long','curly','bun'][n%5],HC[(n*7+2)%6]);rr(-180,50,360,500,110,Object.values(TOP)[(n*3)%8],INK,10);at(0,-110,1,0,()=>eyes(t,n,38,60,{look:st?[cl((540-x)/300,-1,1),.9]:[rnd(n+Math.floor(t/1.5))*2-1,-.2],brow:st?-.12:.02}))})}at(540,1110,1.05,0,()=>person(t,'a',{mood:(l.faces||{}).a||'embarrassed'}))}),
 clock:(t,k,p,l)=>cam(t,p,540,860,()=>{rays(t,'#233B7A','#2A4690');const hm=/(\d{1,2}):(\d\d)/.exec(l.big||''),q=hm?2*((+hm[1]%12+hm[2]/60)/12*6.28319)-2.4*Math.exp(-k*3):k*(l.slow?1.2:5.5);el(540,690,390,390,'#fff',INK,18);for(let i=0;i<12;i++)at(540,690,1,i*.5236,()=>rr(-9,-360,18,60,6,INK));at(540,690,1,q*.5,()=>rr(-16,-210,32,230,14,INK));at(540,690,1,q*6,()=>rr(-10,-310,20,340,10,'#FF4D5E'));el(540,690,30,30,INK);big(l.big,210,130,'#FFE98A');at(540,1710,1.05,0,()=>person(t,'a',{mood:(l.faces||{}).a||'bored',look:[0,-1]}))}),
 split:(t,k,p,l)=>{const it=l.items||[],f=l.faces||{};hold(()=>{c.beginPath();c.rect(0,0,536,H);c.clip();cam(t,p,810,860,()=>{place(t,l.place);at(540,1000,.98,0,()=>person(t,'a',{mood:f.a}))})});hold(()=>{c.beginPath();c.rect(544,0,536,H);c.clip();cam(t,p,270,860,()=>{place(t,l.place2||l.place);wash('rgba(255,210,74,.16)');at(540,1000,.98,0,()=>person(t,l.same===false?'b':'a',{mood:f.b}))})});rr(530,-20,20,H+40,0,INK);
   [0,1].forEach(n=>{const z=back(seg(k,.15+n*.35,.25));if(z>0)at(270+n*540,290,z,n?.03:-.03,()=>{rr(-235,-70,470,140,24,n?'#F0854A':'#6C5CE7',INK,10);txt(String(it[n]||'').toUpperCase(),0,5,84,'#fff',{max:420})})})},
 quiz:(t,k,p,l)=>cam(t,p,540,860,()=>{rays(t,'#4636A8','#5344BD');const it=l.items||[],w=+l.pick||0;big(l.big,270,120,'#FFE98A');[0,1].forEach(n=>{const z=back(seg(k,.1+n*.25,.25)),on=w==n+1,off=w&&!on;if(z>0)at(540,560+n*290,z*(on?1+.03*Math.sin(t*8):1),0,()=>{c.globalAlpha=off?.45:1;rr(-460,-115,920,230,36,on?'#3DBE7B':'#fff',INK,12);rr(-425,-80,160,160,30,n?'#F0854A':'#6C5CE7',INK,9);txt('AB'[n],-345,6,120,'#fff');txt(String(it[n]||''),-225,4,74,on?'#fff':INK,{a:'left',f:'Montserrat',w:800,max:650});c.globalAlpha=1})});
   if(!w){const q=cl(1-k/Math.max(1.5,(LINES[idx(t)+1]||{s:LINES[idx(t)].s+3}).s-LINES[idx(t)].s));rr(90,1040,900,40,20,'rgba(0,0,0,.35)');rr(90,1040,Math.max(40,900*q),40,20,'#FF4D5E')}
   at(540,1830,1,0,()=>brain(t,{mood:(l.faces||{}).brain||(w?'smug':'thinking'),hat:l.hat||'party',hop:w?9:3,arms:[[-280,-420],[290,-420+Math.sin(t*9)*20]]}))}),
 news:(t,k,p,l)=>cam(t,p*(1+.03*seg(k,0,4)),540,860,()=>{wash('#12305C');for(let i=0;i<5;i++)for(let j=0;j<4;j++)rr(-40+i*240,120+j*210,220,190,10,`rgba(120,180,255,${.08+.12*rnd(i*5+j+Math.floor(t*2))})`);el(800,420,190,190,'#2F6FC4',INK,10);curve([[620,420],[800,500],[980,420]],'rgba(255,255,255,.5)',8);curve([[800,235],[700,420],[800,605]],'rgba(255,255,255,.5)',8);
   at(480,1150,1.3,0,()=>brain(t,{mood:(l.faces||{}).brain||'angry',hat:l.hat||'headset',hop:4,arms:[[-250,-200],[250,-260+Math.sin(t*7)*30]]}));rr(-100,1090,1280,900,0,'#8C1C2E',INK,12);
   const z=out(seg(k,.1,.3));at(lerp(-1200,0,z),0,1,0,()=>{rr(60,170,470,92,10,'#E0263C',INK,8);txt('BREAKING',295,219,70,'#fff');rr(60,268,960,160,10,'#fff',INK,8);txt(String(l.big||'').toUpperCase(),540,352,104,INK,{max:900})});
   rr(-100,1370,1280,104,0,'#FFE98A',INK,8);const s=((l.items||[]).join('   •   ')||'MORE AT NEVER').toUpperCase()+'   •   ';c.font='800 56px Montserrat';const w=c.measureText(s).width;for(let i=0;i<5;i++)txt(s,60-(t*190)%w+i*w,1424,56,INK,{a:'left',f:'Montserrat',w:800})}),
 wild:(t,k,p,l)=>{cam(t,1.12*p*(1+.05*seg(k,0,4)),540,900,()=>{place(t,l.place);at(l.alone===false?330:540,1030,.9,0,()=>person(t,'a',{mood:(l.faces||{}).a||'worried'}));if(l.alone===false)at(790,1000,.9,0,()=>person(t,'b',{mood:(l.faces||{}).b||'calm'}))},2);
   for(const s of[-1,1])for(let i=0;i<6;i++)at(540+s*((l.alone===false?690:600)-i*14),1980-i*330,1,s*(-.5-.12*i+Math.sin(t*1.2+i)*.04),()=>{el(0,-150,78,250,i%2?'#1F6B45':'#2B8757',INK,9);path([[0,60],[0,-360]],null,'rgba(0,0,0,.28)',7,false)});
   if(l.big){const z=out(seg(k,.2,.3));at(lerp(-1100,0,z),0,1,0,()=>{rr(90,200,900,(l.items||[])[0]?216:140,12,'rgba(15,40,28,.92)','#FFE98A',6);txt(String(l.big).toUpperCase(),540,272,96,'#FFE98A',{max:840});if((l.items||[])[0])txt(l.items[0],540,364,56,'#fff',{f:'Montserrat',w:800,max:840})})}},
 end:(t,k,p,l)=>cam(t,1.08*p,540,900,()=>{rays(t,'#FF9D6B','#FF8B54');at(540,1090,1.35,0,()=>brain(t,{mood:(l.faces||{}).brain||'smug',hat:l.hat,hop:7,arms:[[-215,-40],[215,-40]]}));const s=l.prop;at(540,1430,1.25,0,()=>{
   if(s=='phone'){rr(-80,-110,160,230,26,INK);rr(-66,-92,132,190,12,'#8FE3FF')}else if(s=='cake'){el(0,60,270,42,'#fff',INK,10);path([[-90,45],[110,45],[110,-60]],'#FF8FB8',INK,10);path([[-90,45],[110,-60],[110,-28],[-70,52]],'#fff')}else if(s=='coffee'){rr(-80,-70,150,150,18,'#fff',INK,10);curve([[70,-40],[130,0],[70,44]],INK,12)}else if(s=='trophy'){path([[-90,-110],[90,-110],[50,30],[-50,30]],'#FFC23D',INK,10);rr(-70,30,140,50,8,'#8A5A3C',INK,9)}else if(s=='book'){rr(-150,-60,150,150,8,'#fff',INK,10);rr(0,-60,150,150,8,'#fff',INK,10)}else at(0,0,1,0,()=>plant(t))});
   at(540,240,back(seg(k,.2,.3)),0,()=>{rr(-330,-62,660,124,62,INK);txt('@noticethemind',0,4,72,'#FFE98A',{f:'Montserrat',w:800,max:580})})})};
function scene(t){const i=idx(t),l=i==0&&STORY.hook&&/quiz|title|check|clock|wild|news/.test(LN[0].view)?{...LN[0],big:''}:LN[i],k=Math.max(0,t-LINES[i].s+.1);(VIEW[l.view]||VIEW.solo)(t,k,1+.05*(1-out(seg(k,0,.3))),l);
  if(i==0&&STORY.hook){const z=.94+.06*back(seg(t,0,.25));rr(40,172,1000,160,34,'rgba(27,22,48,.82)');at(0,256,1,0,()=>big(STORY.hook,0,124*z,'#FFE27A',{max:920}))}caption(t,CAPC)}

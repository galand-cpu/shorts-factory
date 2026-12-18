// Unstoppable Steps: a stick man world. Bold white figures act the line out; the night turns into sunrise as the story moves.
const INK='#0B0D1C',CHALK='#F7F4EA',MINT='#79E2CF',GOLD='#FFC94D',CORAL='#FF6F5E',DIM='#6C7296',G=1170;
const P=STORY.people||{},LN=STORY.lines,CAPC={narr:GOLD,a:'#FFFFFF',b:MINT};
const hex=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),blend=(a,b,k)=>{const x=hex(a),y=hex(b);return `rgb(${x.map((v,i)=>Math.round(v+(y[i]-v)*k)).join(',')})`};
const total=()=>LINES[LINES.length-1].s+LINES[LINES.length-1].d, hope=t=>Math.pow(cl(t/total()),2)*(STORY.dawn??1);
const D=Math.PI/180,dir=(a,n)=>[Math.sin(a*D)*n,Math.cos(a*D)*n],add=(p,q)=>[p[0]+q[0],p[1]+q[1]];
const mixn=(a,b,k)=>Array.isArray(a)?a.map((v,i)=>mixn(v,b[i],k)):lerp(a,b,k),mix=(p,q,k)=>{const o={};for(const n of['tor','nk','la','ra','ll','rl'])o[n]=mixn(p[n],q[n],k);return o};
// ---- bodies. Angles are degrees from straight down, positive = the way the figure faces
const PO=(tor,nk,la,ra,ll,rl)=>({tor,nk,la,ra,ll,rl});
const POSE={stand:PO(0,0,[-14,-8],[14,10],[-10,-8],[10,8]),slump:PO(16,26,[4,0],[10,4],[-6,-10],[8,-2]),hips:PO(-3,0,[-48,42],[48,-42],[-13,-11],[13,11]),
 talk:PO(3,0,[-16,-4],[46,118],[-10,-8],[10,8]),jab:PO(8,0,[-48,42],[92,90],[-14,-10],[16,8]),cheer:PO(-4,-6,[-150,-172],[150,172],[-16,-12],[16,12]),
 think:PO(4,12,[-16,-4],[38,160],[-10,-8],[10,8]),shrug:PO(-3,0,[-42,-140],[42,140],[-10,-8],[10,8]),laugh:PO(-14,-8,[30,110],[88,86],[-12,-8],[14,10]),
 sit:PO(16,28,[52,74],[44,66],[130,14],[120,8]),kneel:PO(24,8,[18,6],[58,-8],[84,-4],[-4,-86]),flat:PO(86,-8,[112,96],[72,96],[-86,-92],[-92,-88]),brace:PO(-18,-10,[-60,-20],[60,110],[-24,-20],[30,8]),
 hold:PO(0,0,[30,88],[26,84],[-11,-9],[11,9]),up:PO(0,-8,[-158,-176],[158,176],[-14,-10],[14,10])};
const runP=(w,lean=16)=>{const a=Math.sin(w),b=-a,L=(s,q)=>[s*44+8,s*44+8-14-72*Math.max(0,q)],A=s=>[-s*48,-s*48+84];return PO(lean,-lean*.5,A(a),A(b),L(a,Math.cos(w)),L(b,-Math.cos(w)))};
const ik=(h,f,n=105)=>{const dx=f[0]-h[0],dy=f[1]-h[1],d=Math.min(2*n-1,Math.hypot(dx,dy)),a=Math.atan2(dx,dy),b=Math.acos(d/(2*n));return [add(h,[Math.sin(a+b)*n,Math.cos(a+b)*n]),add(h,[Math.sin(a)*d,Math.cos(a)*d])]};
const FACE={calm:[0,'flat'],happy:[0,'smile'],smug:[-.12,'smile'],worried:[.34,'wobble'],panic:[.36,'o'],angry:[-.38,'flat'],sad:[.34,'frown'],shocked:[.12,'o'],bored:[0,'flat'],thinking:[-.1,'flat'],embarrassed:[.28,'wobble']};
function strokes(segs,col,w){c.lineCap=c.lineJoin='round';for(const[cc,ww]of[[INK,w+16],[col,w]]){c.strokeStyle=cc;c.lineWidth=ww;for(const s of segs){c.beginPath();s.forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.stroke()}}}
// x,y = the ground under the figure. o.hip fixes the hip height so feet can be planted on targets (o.feet) and hands on o.hands
function man(t,x,y,s,pose,o={}){const id=o.id||'x',coach=id=='b',col=o.col||(coach?MINT:CHALK),f=o.f||1,p=typeof pose=='string'||!pose?POSE[pose]||POSE.stand:pose,br=Math.sin(t*2.1+id.charCodeAt(0))*(o.pant?4:1.4);
  const up=[Math.sin((p.tor+br)*D),-Math.cos((p.tor+br)*D)],top=up.map(v=>v*172),sh=up.map(v=>v*150);let LL,RL,LA,RA;
  const two=(b,q,n,m)=>{const k=add(b,dir(q[0],n));return [b,k,add(k,dir(q[1],m))]};
  if(o.feet){LL=[[0,0],...ik([0,0],o.feet[0])];RL=[[0,0],...ik([0,0],o.feet[1])]}else{LL=two([0,0],p.ll,105,105);RL=two([0,0],p.rl,105,105)}
  if(o.hands){const el2=(h)=>{const r=ik(sh,h,84);return [sh,r[0],r[1]]};LA=el2(o.hands[0]);RA=el2(o.hands[1])}else{LA=two(sh,p.la,84,80);RA=two(sh,p.ra,84,80)}
  const ha=(p.tor+p.nk)*D,hd=[top[0]+Math.sin(ha)*50,top[1]-Math.cos(ha)*50];
  const low=o.hip!=null?o.hip:Math.max(LL[2][1],RL[2][1],LL[1][1],RL[1][1],0,hd[1]+50,LA[2][1])+9;
  at(x,y,[s*f,s],0,()=>{if(!o.noshade)el(0,6,96,11,'rgba(0,0,0,.35)');c.translate(0,-low-(o.lift||0));
    const g=[LL,LA];strokes(g,blend2(col),22);strokes([RL,[[0,0],sh,top]],col,22);
    at(hd[0],hd[1],1,ha*.6,()=>head(t,id,o.mood,o.talk!==false&&said(t,id)?mouth(t,id):0,o.look??.35,coach?CHALK:col,coach));
    if(coach){path([[sh[0]-14,sh[1]+4],[sh[0]+16,sh[1]+62],[sh[0]+18,sh[1]+6]],null,GOLD,6,false);rr(sh[0]+2,sh[1]+58,32,20,8,GOLD)}
    strokes([RA],col,22);if(o.item)o.item(RA[2],LA[2])})}
const blend2=col=>col.startsWith('#')?blend(INK,col,.8):col;
function head(t,id,mood,m,look,col,coach){const F=FACE[mood]||FACE.calm,b=blink(t,id.charCodeAt(0)),lx=look*14;
  if(coach)el(-44,-18,26,24,'#B9BECF',INK,7);el(0,0,54,56,col,INK,8);
  for(const s of[-1,1]){el(lx+s*18,-4,mood=='shocked'||mood=='panic'?9:7.5,(mood=='shocked'||mood=='panic'?12:10)*b,INK);at(lx+s*18,-24-(mood=='shocked'?6:0),1,s*F[0],()=>rr(-12,-3.5,24,7,3,INK));if(coach){c.beginPath();c.arc(lx+s*19,-3,17,0,7);line(INK,4.5)}}
  at(lx,24,1,0,()=>{if(m>0)el(0,0,10+4*m,3+11*m,'#7A1F35');else if(F[1]=='o')el(0,2,8,11,'#7A1F35');else if(F[1]=='smile')curve([[-17,-5],[0,14],[17,-5]],INK,6);else if(F[1]=='frown')curve([[-15,8],[0,-9],[15,8]],INK,6);else if(F[1]=='wobble'){c.beginPath();for(let i=0;i<=10;i++)c.lineTo(-15+i*3,Math.sin(i*1.5)*3.5);line(INK,6)}else path([[-12,0],[12,0]],null,INK,6,false)});
  if(coach){c.beginPath();c.arc(0,-20,55,Math.PI*1.02,-.02*Math.PI);c.closePath();fill(CORAL);line(INK,6);rr(18,-30,72,15,7,CORAL,INK,5)}}
// feet that stay planted while the body travels: n = strides so far, w/h = size of one stair or stride
const feet=(n,w,h,hip,lift=46)=>[0,1].map(i=>{const u=(n-i)/2,b=Math.floor(u),r=u-b,k=io(cl((r-.5)*2)),q=2*b+i+2*k-n+.5;return [q*w,hip-q*h-Math.sin(k*Math.PI)*lift]});
const grad=(a,b,d)=>{const g=c.createLinearGradient(0,0,0,1300);g.addColorStop(0,a);g.addColorStop(.6,b);g.addColorStop(1,d);return g};
function sky(t,h=hope(t),sun=true){c.fillStyle=grad(blend('#080A18','#3A2A63',h),blend('#12152E','#B4496A',h),blend('#232850','#FFB25C',h));c.fillRect(-900,-1200,2900,4200);
  for(let i=0;i<50;i++){c.globalAlpha=(1-h)*(.25+.55*rnd(i+Math.floor(t*2)));el(rnd(i)*1500-210,rnd(i+60)*900-60,2.5+rnd(i+9)*3,2.5+rnd(i+9)*3,'#fff')}c.globalAlpha=1;
  if(sun&&h>.04){const y=1250-h*560;for(let i=4;i>0;i--)el(770,y,120+i*75,120+i*75,`rgba(255,214,120,${.09*h})`);el(770,y,120,120,blend('#FF8F5A','#FFE9A8',h))}}
function ground(y=G,col='#0E1126'){c.fillStyle=col;c.fillRect(-900,y,2900,2400);rr(-900,y-5,2900,10,0,'rgba(247,244,234,.85)')}
function dust(t,v){for(let i=0;i<9;i++)rr((((i*190-t*v)%1700)+1700)%1700-300,G+34+rnd(i)*80,60+rnd(i+4)*90,8,4,'rgba(247,244,234,.16)')}
function rain(t,n=70){c.globalAlpha=.4;for(let i=0;i<n;i++){const x=rnd(i)*1500-200,y=((t*1500+rnd(i+40)*1700)%1700)-300;path([[x,y],[x-16,y+62]],null,'#9FB2E8',4,false)}c.globalAlpha=1}
function speed(t,n=14){for(let i=0;i<n;i++){const x=1500-((t*2200+rnd(i)*2100)%2100),y=260+rnd(i+30)*820;path([[x,y],[x+170,y]],null,'rgba(247,244,234,.28)',6,false)}}
const punch=k=>1.1-.1*out(seg(k,0,.28))+.045*seg(k,.28,4);
function big(s,k,y=330,col=CHALK,z=170,d=.12){if(!s)return;s=String(s).toUpperCase();const q=seg(k,d,.22);if(q<=0)return;at(540,y,lerp(1.5,1,out(q)),0,()=>{c.globalAlpha=q;txt(s,0,0,z,col,{max:900,st:INK,sw:24});c.font=`700 ${z}px Oswald`;const w=Math.min(900,c.measureText(s).width)*.5*out(seg(k,d+.15,.35));rr(-w,z*.62,w*2,12,6,col==GOLD?CHALK:GOLD);c.globalAlpha=1})}
const M=(l,id,d)=>(l.faces||{})[id]||d;
const fly=(k,a,d,x0,y0,x1,y1,hgt)=>{const q=seg(k,a,d);return [lerp(x0,x1,q),lerp(y0,y1,q)-Math.sin(q*Math.PI)*hgt,q]};
function rock(x,y,r,rot,s){at(x,y,1,rot,()=>{c.beginPath();for(let i=0;i<11;i++){const a=i/11*6.2832,q=r*(.93+.13*rnd(i+3));c.lineTo(Math.cos(a)*q,Math.sin(a)*q)}c.closePath();fill('#4A5078');line(CHALK,12);path([[-r*.5,-r*.35],[-r*.2,-r*.1],[-r*.35,r*.2]],null,'rgba(247,244,234,.4)',8,false);path([[r*.3,r*.5],[r*.55,r*.2]],null,'rgba(247,244,234,.4)',8,false)});if(s)txt(s.toUpperCase(),x,y,r*.62,GOLD,{max:r*1.55,st:INK,sw:18})}
function bar(t,y,s){rr(-260,y-9,520,18,8,CHALK,INK,6);for(const q of[-1,1]){rr(q*215-22,y-88,44,176,14,CORAL,INK,8);rr(q*262-15,y-62,30,124,10,GOLD,INK,8)}if(s)txt(s,0,y-40,60,GOLD,{st:INK,sw:12})}
const HIDE={ // what the coach comes out of. front() hides her lower half
 box:{w:340,front:()=>{rr(-180,-230,360,232,10,'#B98552',INK,10);path([[-180,-230],[-260,-290]],null,'#B98552',26,false);path([[180,-230],[260,-290]],null,'#B98552',26,false);rr(-34,-230,68,232,0,'rgba(255,255,255,.22)')}},
 bin:{w:300,front:()=>{path([[-160,-250],[160,-250],[130,0],[-130,0]],'#8089A8',INK,10);for(let i=-2;i<3;i++)path([[i*52,-232],[i*43,-18]],null,'rgba(11,13,28,.35)',9,false);rr(-178,-274,356,42,12,'#A9B1CB',INK,9)}},
 bush:{w:380,front:()=>{for(let i=0;i<7;i++)el(-170+i*57,-70-(i%2)*62,86,86,'#2F8F63',INK,9);for(let i=0;i<7;i++)el(-170+i*57,-62-(i%2)*62,78,80,'#3BAA77');for(let i=0;i<8;i++)el(-150+i*42,-50-rnd(i)*90,8,8,CORAL)}},
 laundry:{w:360,front:()=>{path([[-230,0],[-190,-150],[-60,-215],[90,-200],[200,-130],[235,0]],'#5B6FB8',INK,10);rr(-120,-190,120,90,30,CORAL,INK,8);rr(30,-150,130,80,30,GOLD,INK,8);rr(-190,-84,130,70,28,CHALK,INK,8)}},
 hole:{w:340,front:()=>{c.fillStyle='#0E1126';c.fillRect(-260,0,520,700);c.beginPath();c.ellipse(0,0,210,34,0,0,Math.PI);line(CHALK,10)}}};
const VIEW={
 // one man, one endless staircase. l.n = the number shown on the step
 stairs:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);const sw=150,sh=84,n=(l.still?0:k*(l.speed||1.7))+2,bx=450,by=900;
   at(bx,by,1,0,()=>{c.beginPath();c.moveTo(-1400,2200);for(let i=-9;i<14;i++){const b=Math.floor(n)+i,x=(b-n+.5)*sw-sw/2,y=-(b-n+.5)*sh+0;c.lineTo(x,y);c.lineTo(x+sw,y)}c.lineTo(2600,2200);c.closePath();fill('#0E1126');line(CHALK,10);
     if(l.n!=null){const b=Math.floor(n);for(let i=-3;i<6;i++){const q=b+i,v=(+l.n||1)+q-2;if(v>0)txt(v.toLocaleString('en-US'),(q-n+.5)*sw,-(q-n+.5)*sh+46,44,GOLD,{max:120})}}
     const hip=182;if(l.still)man(t,0,-.5*sh+42-0,1.12,l.pose||'slump',{id:'a',mood:M(l,'a','worried'),noshade:1});else man(t,0,0,1.12,PO(12,-4,[0,0],[0,0],[0,0],[0,0]),{id:'a',mood:M(l,'a','calm'),hip,noshade:1,feet:feet(n,sw/1.12,sh/1.12,hip),hands:[[30-Math.sin(n*3.14)*74,-72],[30+Math.sin(n*3.14)*74,-72]]})});
   big(l.big,k)}),
 // pushing the heavy thing uphill. l.big = its name, l.slip = it rolls back, l.win = over the top
 push:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);const sg=l.slip?-1:1,n=40+sg*k*(l.slip?3.6:1.5),r=l.size||205,hip=160;
   at(330,960,1,-.3,()=>{c.fillStyle='#0E1126';c.fillRect(-1400,0,3600,2400);rr(-1400,-5,3600,10,0,CHALK);for(let i=0;i<14;i++)rr((((i*170-n*105)%2300)+2300)%2300-800,40+rnd(i)*120,70,9,4,'rgba(247,244,234,.18)');
     const gap=l.slip?25:0,strain=Math.sin(t*9)*3;man(t,-20-gap,0,1.15,PO(l.slip?-10:40,l.slip?0:-24,[0,0],[0,0],[0,0],[0,0]),{id:'a',mood:M(l,'a',l.slip?'panic':'angry'),hip,feet:feet(n,78,0,hip,34),hands:l.slip?[[150,-150],[158,-110]]:[[232,-162+strain],[236,-112-strain]],noshade:1});
     at(0,0,1,0,()=>{const x=255+r*.86,y=-r;rock(x,y,r,n*105/r,'');at(x,y,1,.3,()=>txt((l.big||'').toUpperCase(),0,0,r*.6,GOLD,{max:r*1.6,st:INK,sw:18}))})});if(l.top)big(l.top,k,215)}),
 run:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);hold(()=>{for(let i=0;i<9;i++){const x=((i*230-t*240)%2070+2070)%2070-400,y=640+rnd(i)*260;rr(x,y,180,900,0,blend('#191D3C','#6B2F57',hope(t)));for(let q=0;q<6;q++)if(rnd(i*7+q)>.4)rr(x+28+(q%2)*76,y+40+Math.floor(q/2)*96,42,52,3,'rgba(255,214,120,.5)')}});ground();dust(t,900);if(l.rain)rain(t);speed(t);
   const w=t*(l.speed||12);if(P.b&&l.with){man(t,790,G,1.2,runP(w+1.4),{id:'b',mood:M(l,'b','smug'),lift:Math.abs(Math.cos(w+1.4))*16,look:-.6});man(t,360,G,1.2,runP(w),{id:'a',mood:M(l,'a','worried'),lift:Math.abs(Math.cos(w))*16,pant:1})}else man(t,520,G,1.4,runP(w),{id:'a',mood:M(l,'a','angry'),lift:Math.abs(Math.cos(w))*16});big(l.big,k)}),
 fall:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);const q=seg(k,.45,.42),hit=seg(k,.87,.4),v=1-out(seg(k,.5,.8));ground();dust(k*v+.3,700);rock(740-Math.min(k,.5)*300,G-18,34,0,'');
   const w=k*13,p=q<=0?runP(w):mix(runP(5.9),POSE.flat,io(q));if(hit>0&&hit<1)for(let i=0;i<8;i++)el(520+(i-3.5)*70*(1+hit),G-20-hit*70*rnd(i),18+30*hit,18+30*hit,`rgba(247,244,234,${.45*(1-hit)})`);man(t,lerp(330,430,seg(k,0,.9)),G,1.35,p,{id:'a',mood:q>0?'panic':'happy',lift:q>0&&q<1?Math.sin(q*3.14)*120:0});big(l.big,k,330,CORAL,170,.95)},hitShake(k,.87)),
 getup:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();if(l.rain)rain(t);const a=io(seg(k,.25,.7)),b=io(seg(k,1.05,.6)),p=b>0?mix(POSE.kneel,POSE[l.pose]||POSE.hips,b):mix(POSE.flat,POSE.kneel,a);man(t,480,G,1.45,p,{id:'a',mood:b>.5?'angry':'sad'});big(l.big,k,330,GOLD,170,1.2)}),
 // everyone has an opinion
 crowd:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();for(let i=0;i<7;i++){const s=i<4?1:-1,x=s>0?-20+i*105:1090-(i-4)*105,y=G-(i%2)*54;man(t+i,x,y,.98-(i%2)*.08,(Math.floor(t*3+i)%2)?'laugh':l.calm?'stand':'jab',{id:String.fromCharCode(112+i),col:i%2?'#4E547A':DIM,f:s,mood:l.calm?'bored':'happy',noshade:1})}
   man(t,550,G,1.35,l.pose||'slump',{id:'a',mood:M(l,'a','sad'),look:0});(l.items||[]).slice(0,3).forEach((s,n)=>{const z=back(seg(k,.15+n*.35,.25));if(z>0)at([270,800,540][n],[330,400,190][n],z,(n-1)*.04,()=>{c.font='700 84px Oswald';const w=Math.min(470,c.measureText(s.toUpperCase()).width)+60;rr(-w/2,-62,w,124,26,CHALK,INK,9);txt(s.toUpperCase(),0,5,84,INK,{max:470})})})}),
 // small figure, huge dark
 alone:(t,k,l)=>cam(t,1.02+.05*seg(k,0,5),540,715,()=>{sky(t,0);ground(G,'#070916');path([[540,-300],[540,-300],[860,G],[220,G]],'rgba(255,233,168,.1)');el(540,G+4,320,34,'rgba(255,233,168,.2)');if(l.rain)rain(t,90);man(t,540,G,l.zoom||.95,l.pose||'sit',{id:'a',mood:M(l,'a','sad'),look:.1});big(l.big,k)}),
 wall:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();const h=l.hits||2,per=wallBeat(l),n=Math.min(h,Math.floor(k/per)),ph=n>=h?1:(k%per)/per,win=l.win&&n>=h,x0=690;
   if(!win){rr(x0,140,620,G-140,0,'#2A2F55',CHALK,10);for(let r=0;r<9;r++){path([[x0,140+r*115],[1310,140+r*115]],null,'rgba(247,244,234,.25)',6,false);for(let i=0;i<3;i++)path([[x0+110+i*190-(r%2)*80,140+r*115],[x0+110+i*190-(r%2)*80,255+r*115]],null,'rgba(247,244,234,.25)',6,false)}
     for(let i=0;i<(+l.cracks||0)+n*2;i++){const a=2.1+i*.62+rnd(i);path([[x0+10,760],[x0+10+Math.abs(Math.cos(a))*90,760+Math.sin(a)*120],[x0+60+Math.abs(Math.cos(a*1.3))*190,760+Math.sin(a*1.2)*(190+i*14)]],null,GOLD,9,false)}
     if(l.big)txt(l.big.toUpperCase(),x0+200,470,130,CHALK,{max:330,st:INK,sw:18})}
   else{const q=k-h*per;for(let i=0;i<22;i++){const vx=120+rnd(i)*620,vy=-500-rnd(i+9)*700;at(x0+rnd(i+3)*330+vx*q,Math.min(G-20,220+rnd(i+20)*860+vy*q+1500*q*q),1,q*(rnd(i)*8-4),()=>rr(-60,-38,120,76,6,'#2A2F55',CHALK,8))}}
   const x=win?480+seg(k,h*per,.9)*130:lerp(330,505,ph<.6?io(ph/.6):1-io((ph-.6)/.4)*(n>=h-1&&l.win?0:1));man(t,x,G,1.35,win?'cheer':ph<.62?runP(ph*9,24):'brace',{id:'a',mood:win?'happy':M(l,'a','angry')});if(win)big(l.top||l.big2,k,330,GOLD,170,h*per+.1)},hitShake(k%wallBeat(l),.6*wallBeat(l))),
 // dragging a weight with a name on it; l.win = the chain opens
 chain:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();const win=l.win?seg(k,.5,.3):0,v=win?1:.35,n=30+k*(win?2.4:1.1),r=l.size||170,bx=win?250-seg(k,.5,1.4)*420:250,by=G-r;dust(n*.12,win?600:500);rock(bx,by,r,0,l.big);
   const fx=660+(win?seg(k,.6,1.4)*140:0),hip=178,fs=feet(n,82,0,hip,30),ax=fx+fs[0][0]*1.35*0-60,ay=G-26;if(win<1)for(let i=0;i<9;i++){const q=i/8,sag=Math.sin(q*3.14)*(34+win*60);at(lerp(bx+r*.9,ax,q)+(win?(i%2?-1:1)*win*70:0),lerp(by+20,ay,q)+sag*(win?1:.3)+win*40,1,i%2?.5:-.3,()=>el(0,0,25,14,null,'#B9BECF',8))}
   man(t,fx,G,1.35,PO(win?10:34,win?-6:-12,win?[-60,20]:[-30,-10],win?[60,150]:[34,60],[0,0],[0,0]),{id:'a',mood:win?'happy':M(l,'a','sad'),hip,feet:fs});if(win)big(l.top||'',k,330,GOLD)},0),
 lift:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();const q=l.fail?Math.sin(seg(k,.2,1)*3.14)*.4:back(seg(k,.45,.5)),sh=(1-Math.min(1,q))*Math.sin(t*40)*3,y=lerp(70,620,q);const deep=mix(PO(34,-18,[40,10],[40,10],[60,-42],[60,-42]),POSE.up,cl(q));man(t,540,G,1.35,deep,{id:'a',mood:q>.8?'happy':M(l,'a','angry'),look:0,hands:[[-80+sh,-lerp(-70,320,cl(q))],[80+sh,-lerp(-70,320,cl(q))]]});at(540+sh,G-lerp(95,700,cl(q)),1.25,0,()=>bar(t,0,''));big(l.big,k,300,q>.8?GOLD:CHALK)}),
 // the bed and the alarm. l.out = the coach is there too (1 = she pops up now)
 bed:(t,k,l)=>cam(t,punch(k),540,675,()=>{c.fillStyle='#12152E';c.fillRect(-900,-900,2900,3800);rr(650,250,300,340,10,'#232850',CHALK,10);el(850,360,44,44,'#FFE9A8');path([[800,250],[800,590]],null,CHALK,8,false);path([[650,420],[950,420]],null,CHALK,8,false);ground();
   if(l.out!=null){const z=l.out?back(seg(k,.1,.32)):1;man(t,720,lerp(1650,G-60,z),1.35,'hips',{id:'b',f:-1,mood:M(l,'b','smug'),noshade:1})}
   rr(120,G-330,30,330,8,CHALK);rr(120,G-150,860,66,14,'#3A4176',CHALK,9);rr(960,G-190,30,190,8,CHALK);rr(160,G-226,220,84,36,CHALK,INK,8);at(300,G-262,1.35,-.35,()=>head(t,'a',M(l,'a','bored'),said(t,'a')?mouth(t,'a'):0,l.out!=null?.8:.2,CHALK,false));
   c.beginPath();c.moveTo(365,G-92);c.bezierCurveTo(390,G-300,620,G-250+Math.sin(t*1.8)*8,965,G-196);c.lineTo(965,G-92);c.closePath();fill('#5B6FB8');line(INK,9);
   if(l.out==null)at(800+Math.sin(t*44)*5,700,1,Math.sin(t*40)*.05,()=>{rr(-120,-80,240,160,24,CORAL,INK,10);txt(l.time||'5:30',0,6,100,CHALK)});big(l.big,k,170)}),
 desk:(t,k,l)=>cam(t,punch(k),540,675,()=>{c.fillStyle='#0D1024';c.fillRect(-900,-900,2900,3800);ground();path([[770,640],[480,G-230],[1050,G-230]],'rgba(255,214,120,.16)');man(t,360,G,1.25,PO(22,14,[40,86],[46,88+Math.sin(t*14)*6],[84,2],[78,-4]),{id:'a',mood:M(l,'a','calm')});rr(300,G-118,60,118,8,DIM);rr(230,G-140,190,26,8,DIM,INK,6);rr(470,G-250,560,30,8,CHALK,INK,7);rr(980,G-222,26,222,6,CHALK);rr(560,G-222,26,222,6,CHALK);for(let i=0;i<4;i++)rr(820+(i%2)*8,G-282-i*30,150,28,5,[CORAL,MINT,GOLD,'#5B6FB8'][i],INK,5);path([[770,G-250],[820,820],[770,680]],null,CHALK,12,false);path([[700,690],[840,690],[805,620],[735,620]],GOLD,INK,8);big(l.big,k)}),
 // the coach turns up where nobody asked her to. l.from: box, bin, bush, laundry, hole. l.out 1 = now, 0 = already out
 pop:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();const H=HIDE[l.from]||HIDE.box,z=l.out===0?1:back(seg(k,.12,.3)),a=l.out===0?0:seg(k,.16,.25);man(t,280-a*14,G,1.3,a>0&&k<1.1?'brace':l.pose||'stand',{id:'a',mood:M(l,'a','shocked'),lift:a>0&&a<1?Math.sin(a*3.14)*60:0,look:.8});
   man(t,770,G+lerp(620,l.from=='hole'?190:-60,z),1.3,'hips',{id:'b',f:-1,mood:M(l,'b','smug'),noshade:1,look:.6});at(770,G,1.15,z<1?Math.sin(t*50)*.02:0,()=>H.front());if(a>0&&a<1)for(let i=0;i<7;i++){const q=-2.6+i*.36;path([[770+Math.cos(q)*(300+a*60),700+Math.sin(q)*(260+a*60)],[770+Math.cos(q)*(360+a*90),700+Math.sin(q)*(320+a*90)]],null,GOLD,12,false)}big(l.big,k,300)}),
 two:(t,k,l)=>cam(t,punch(k),540,675,()=>{const p=l.poses||[];sky(t);ground();const g=(id,d)=>said(t,id)?'talk':d;man(t,310,G,1.4,p[0]||g('a','stand'),{id:'a',mood:M(l,'a','worried'),look:.7});man(t,780,G,1.4,p[1]||g('b','hips'),{id:'b',f:-1,mood:M(l,'b','calm'),look:.7});big(l.big,k,300)}),
 close:(t,k,l)=>cam(t,punch(k),540,675,()=>{const id=l.focus=='b'||l.who=='b'&&!l.focus?'b':'a';sky(t);man(t,500,2080,3.1,l.pose||(id=='b'?'hips':'shrug'),{id,mood:M(l,id,'worried'),noshade:1,look:.25,pant:l.pant})}),
 // she talks straight to the viewer
 coach:(t,k,l)=>cam(t,punch(k),540,675,()=>{const C=[['#B8382F','#C94A3E'],['#11665E','#187A70'],['#8A5A12','#A06B1B'],['#2B3468','#384382']][(l.col||0)%4];c.fillStyle=C[0];c.fillRect(-900,-900,2900,3800);for(let i=0;i<16;i+=2){const q=t*.14+i*Math.PI/8;path([[540,820],[540+2400*Math.cos(q),820+2400*Math.sin(q)],[540+2400*Math.cos(q+.39),820+2400*Math.sin(q+.39)]],C[1])}
   ground(G,INK);man(t,540,G,l.big?1.35:1.6,l.pose||(said(t,'b')?['talk','jab','hips'][Math.floor(t/1.3)%3]:'hips'),{id:'b',mood:M(l,'b','angry'),look:.15});big(l.big,k,330)}),
 // the words themselves are the set
 words:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();(l.items||[]).slice(0,3).forEach((s,n)=>{const z=seg(k,.05+n*.45,.2);if(z>0)at(540,300+n*190,lerp(1.6,1,out(z)),0,()=>{c.globalAlpha=z;txt(s.toUpperCase(),0,0,180,n==(l.items.length-1)?GOLD:CHALK,{max:900,st:INK,sw:22});c.globalAlpha=1})});man(t,540,G,.72,l.pose||'hips',{id:'a',mood:M(l,'a','calm'),look:0})}),
 // a number climbing while he keeps going. from, to, big = what is counted
 count:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t);ground();dust(t,900);const a=+l.from||1,b=+l.to||100,q=io(seg(k,.15,Math.max(.8,(l._d||3)-.8)));big(l.big||'Day',k,260,CHALK,130,0);txt(Math.round(lerp(a,b,q)).toLocaleString('en-US'),540,490,330,GOLD,{max:900,st:INK,sw:26});man(t,lerp(300,700,q),G,1.05,runP(t*12),{id:'a',mood:M(l,'a','angry'),lift:Math.abs(Math.cos(t*12))*14})}),
 summit:(t,k,l)=>cam(t,1.16-.16*out(seg(k,0,1.6)),540,675,()=>{sky(t,Math.max(.75,hope(t)));for(let i=0;i<3;i++)path([[-500+i*500,1700],[-180+i*480,980-i*40],[260+i*480,1700]],['#6B3A6E','#5A3165','#4A2A5C'][i]);path([[-300,1900],[330,1010],[440,950],[640,950],[760,1030],[1400,1900]],INK,CHALK,10);path([[690,952],[690,690]],null,CHALK,12,false);c.beginPath();c.moveTo(690,690);c.quadraticCurveTo(770,670+Math.sin(t*5)*14,850,710+Math.sin(t*5+1)*12);c.lineTo(850,790+Math.sin(t*5+1)*12);c.quadraticCurveTo(770,750+Math.sin(t*5)*14,690,780);c.closePath();fill(CORAL);line(INK,6);man(t,530,952,1.05,l.pose||'cheer',{id:'a',mood:M(l,'a','happy'),look:.3,noshade:1});big(l.big,k,300)}),
 bye:(t,k,l)=>cam(t,punch(k),540,675,()=>{sky(t,Math.max(.8,hope(t)));ground();man(t,540,G,1.35,said(t,'b')?'jab':'hips',{id:'b',mood:M(l,'b','smug'),look:.15});card(k,l)}),
 end:(t,k,l)=>{VIEW.stairs(t,k,{...l,big:'',n:null,faces:{a:'happy'}});card(k,l)}};
function card(k,l){at(540,230,back(seg(k,.1,.3)),-.015,()=>{rr(-440,-108,880,216,18,GOLD,INK,12);txt('UNSTOPPABLE STEPS',0,8,150,INK,{max:790})})}
const wallBeat=l=>l.win?cl(((l._d||3)-1.1)/(l.hits||2),.35,1.2):.62;   // the last hit always lands before the line ends
const hitShake=(k,a)=>k>a&&k<a+.3?26*(1-(k-a)/.3):0;
function says(t){const l=LINES[idx(t)];if(!l||t>l.s+l.d+.25||t<l.s-.02)return;const ws=l.say.split(' '),tot=ws.reduce((a,w)=>a+w.length+2,0),g=[];let a=0,b=[],cur=0;const st=ws.map(w=>{const s=l.s+l.d*a/tot;a+=w.length+2;return s});st.forEach((s,i)=>{if(t>=s)cur=i});
  ws.forEach((w,i)=>{b.push(i);if(b.length>=3||(/[.?!,]$/.test(w)&&b.length>1)){g.push(b);b=[]}});if(b.length)g.push(b);const q=g.find(x=>x.includes(cur)),z=104;c.font=`800 ${z}px Montserrat`;const sp=26,w=q.map(i=>c.measureText(ws[i].toUpperCase()).width),W2=w.reduce((x,y)=>x+y,0)+sp*(q.length-1);
  at(540,1480,Math.min(1,900/W2)*lerp(.86,1,out(seg(t,st[q[0]],.12))),0,()=>{let x=-W2/2;q.forEach((i,n)=>{txt(ws[i].toUpperCase(),x+w[n]/2,0,z,i==cur?(l.who=='a'?GOLD:CAPC[l.who]||GOLD):'#fff',{f:'Montserrat',w:800,st:INK,sw:26});x+=w[n]+sp})})}
function scene(t){const i=idx(t),nx=LINES[i+1],l={...LN[i],_d:(nx?nx.s:LINES[i].s+LINES[i].d)-LINES[i].s},k=Math.max(0,t-LINES[i].s+.1);if(i==0&&STORY.hook)l.big=l.view=='push'||l.view=='chain'?l.big:'';(VIEW[l.view]||VIEW.close)(t,k,l);
  if(i==0&&STORY.hook)at(540,400,lerp(1.25,1,out(seg(t,0,.2))),-.015,()=>{c.font='700 170px Oswald';rr(-470,-115,940,230,16,GOLD,INK,12);txt(STORY.hook.toUpperCase(),0,10,180,INK,{max:850})});says(t)}

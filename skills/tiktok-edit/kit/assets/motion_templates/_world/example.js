// MẪU CÚ PHÁP (bản 20 giây Justin chốt 02/01/2027: người nhịp stop motion, vật lý đúng, có khai prop cho máy soát). Xem cách viết, KHÔNG chép hình sang video khác.
// Một thế giới liền: tiệm Khám phá mở cửa, kệ thư viện ứng dụng, sách dựng hình, robot dây cót
const rb=(x,y,W,H,r=22)=>`M${x+r} ${y+1} C${x+W*.35} ${y-3} ${x+W*.7} ${y+3} ${x+W-r} ${y} Q${x+W+1} ${y} ${x+W} ${y+r} C${x+W+2} ${y+H*.4} ${x+W-3} ${y+H*.7} ${x+W} ${y+H-r} Q${x+W} ${y+H+1} ${x+W-r} ${y+H} C${x+W*.7} ${y+H+3} ${x+W*.3} ${y+H-3} ${x+r} ${y+H} Q${x-1} ${y+H} ${x} ${y+H-r} C${x-3} ${y+H*.7} ${x+2} ${y+H*.3} ${x} ${y+r} Q${x} ${y-1} ${x+r} ${y-2}`;
const RB=(p,x,y,s=1,o={})=>{ const b=G(p,x,y), g0=el("g",{transform:`scale(${s*(o.f||1)} ${s})`},b), g=el("g",{},g0), k=1/s, I=Ink(k), wd=(o.w||13)*k, F=o.fill||K.lime, dk=V.bg==="dark"; const Q={box:b,g,s}; const LG=el("g",{},g0), legs=[-40,40].map(q=>{ const e=I.s(LG,`M${q} -84 C${q-3} -60 ${q+3} -34 ${q} -12`,{w:wd*1.5}), f=el("g",{},LG); I.f(f,"M-26 0 C-28 -24 -6 -30 8 -26 C30 -24 42 -12 38 2 Z",dk?K.w:K.ink,{dx:0,dy:0,st:5,j:.8}); f.setAttribute("transform",`translate(${q} 0)`); return {q,e,f,k:""}; });
  Q.body=(dx,dy,r)=>{ Q.bd=[dx,dy,r]; }; Q.bd=[0,0,0]; Q.feet=F=>legs.forEach((l,i)=>{ const [fx,fy]=F[i], n=[fx,fy,...Q.bd].map(v=>v.toFixed(1)).join(); if(n===l.k) return; l.k=n; const a=Q.bd[2]*RD, hx=Q.bd[0]+l.q*Math.cos(a), hy=-88+Q.bd[1]+l.q*Math.sin(a); l.f.setAttribute("transform",`translate(${fx.toFixed(1)} ${fy.toFixed(1)})`); l.e.set(`M${hx.toFixed(1)} ${hy.toFixed(1)} C${hx.toFixed(1)} ${(hy*.68+fy*.3).toFixed(1)} ${fx.toFixed(1)} ${(hy*.4+fy*.6).toFixed(1)} ${fx.toFixed(1)} ${(fy-12).toFixed(1)}`); }); Q.back=G(g);
  g0.appendChild(g);
  const bk=el("g",{},g); I.s(g,"M-3 -238 L-2 -262 M12 -238 L12 -262",{w:wd}); I.b(g,rb(-84,-242,168,166,34),{f:F,w:wd}); I.s(g,"M-34 -112 L34 -114",{w:wd*.6}); I.b(g,inkO(0,-166,17),{f:K.w,w:wd*.7,fo:{dx:0,dy:0,st:4,j:.4}});
  const hd=el("g",{},g); I.s(hd,"M0 -448 C4 -466 -3 -482 2 -498",{w:wd*.8}); I.b(hd,inkO(2,-512,17),{f:F,w:wd*.8,fo:{dx:0,dy:0,st:4,j:.4}}); I.f(hd,"M-138 -382 C-140 -340 -138 -330 -118 -326 L-118 -386 Z M138 -382 C140 -340 138 -330 118 -326 L118 -386 Z",dk?K.w:K.ink,{dx:0,dy:0,st:5,j:.8}); I.b(hd,rb(-120,-450,240,190,46),{f:null,w:wd}); I.f(hd,rb(-92,-422,184,128,30)+"Z","#12110F",{dx:0,dy:0,j:1.2,st:8});
  const fc=el("g",{},hd), M={}, mk=(n,d,w=1)=>{ M[n]=I.s(fc,d,{w:wd*w,c:"#FFFEFB"}); }; mk("ok","M-34 -386 L-34 -356 M34 -386 L34 -356 M-20 -330 C-8 -320 8 -320 20 -330"); mk("happy","M-50 -360 C-42 -386 -26 -386 -18 -360 M18 -360 C26 -386 42 -386 50 -360 M-24 -334 C-10 -316 10 -316 24 -334"); mk("huh","M-44 -372 L-22 -372 M34 -392 L34 -356 M-16 -326 C-6 -332 6 -320 18 -328"); mk("sad","M-34 -378 L-34 -358 M34 -378 L34 -358 M-20 -320 C-8 -334 8 -334 20 -320");
  Q.mood=n=>{ if(Q.m===n) return; Q.m=n; for(const q in M) M[q].setAttribute("display",q===n?"inline":"none"); }; Q.mood(o.mood||"ok"); Q.look=(a,b=0)=>fc.setAttribute("transform",`translate(${a} ${b})`); Q.tilt=a=>hd.setAttribute("transform",`rotate(${a} 0 -262)`); Q.slot=el("g",{},g);
  const arm=i=>{ const q=i?1:-1, sx=q*82, sy=-206, ag=el("g",{},g), a=I.s(ag,`M${sx} ${sy} L${sx+q*30} ${sy+100}`,{w:wd*1.5}), h=el("g",{},ag); I.b(h,inkO(0,0,21),{f:F,w:wd*.85,fo:{dx:0,dy:0,st:5,j:.5}}); let ky=""; return (x,y,b=26)=>{ const n=f1(x)+f1(y)+b; if(n===ky) return; ky=n; const mx=(sx+x)/2, my=(sy+y)/2, dx=x-sx, dy=y-sy, l=Math.hypot(dx,dy)||1; const cx=mx-q*(dy/l)*-b*(1), cy=my+Math.abs(dx/l)*b; a.set([[sx,sy],[cx,cy],[x,y]]); h.setAttribute("transform",`translate(${x} ${y})`); }; };
  Q.L=arm(0); Q.R=arm(1); Q.L(-122,-104); Q.R(122,-104); const ph=(x%7); tick(t=>{ const u=qz(t); if(o.fn) o.fn(u,Q); g.setAttribute("transform",`translate(${f1(Q.bd[0])} ${f1(Q.bd[1]+Math.sin(u*2.6+ph)*1.6*k)}) rotate(${Q.bd[2].toFixed(2)} 0 -88)`); }); return Q; };
const WN=(p,x,y,W,H,k,lb)=>{ const g=G(p,x,y), I0=Ink(), a=-W/2, b=-H/2, hh=lb?58:Math.max(18,H*.18); ibx(g,a,b,W,H,K.w,{w:cl(W*.05,8,14)}); I0.f(g,`M${a+5} ${b+4} L${-a-5} ${b+3} L${-a-5} ${b+hh} L${a+5} ${b+hh+1} Z`,K.ink,{dx:0,dy:0,j:1,st:8}); if(lb) T(g,0,b+43,lb,35,{b:800,safe:false,f:K.w}); else [0,1,2].forEach(i=>el("circle",{cx:a+16+i*13,cy:b+hh/2+2,r:3.6,fill:K.w},g));
  const cy=(b+hh+H/2)/2, u=Math.min(W*.86/200,(H-hh)*.84/130), c=el("g",{transform:`translate(0 ${cy}) scale(${u})`},g), I=Ink(1/u), w=9/u, r=(X,Y,A,B)=>`M${X} ${Y} L${X+A} ${Y-1} L${X+A+1} ${Y+B} L${X-1} ${Y+B+1} Z`;
  if(k==="web"){ I.b(c,r(-92,-58,184,58),{f:K.lime,w,fo:{dx:0,dy:0}}); I.s(c,"M-90 24 C-30 21 20 27 88 23",{w,c:K.g3}); I.s(c,"M-90 50 C-40 47 0 53 34 49",{w,c:K.g3}); }
  if(k==="game"){ I.b(c,"M-58 -40 C-90 -44 -104 40 -78 54 C-58 60 -46 24 -28 20 L28 20 C46 24 58 60 78 54 C104 40 90 -44 58 -40 C30 -48 -30 -48 -58 -40 Z",{f:K.lime,w:w*1.1,fo:{dx:0,dy:0}}); I.s(c,"M-52 -26 L-52 6 M-68 -10 L-36 -10",{w:w*1.1}); [[44,-22],[62,-4]].forEach(([X,Y])=>I.f(c,inkO(X,Y,9)+"Z",K.ink,{dx:0,dy:0,j:.5,st:4})); }
  if(k==="board") [[-94,[34,26,30]],[-30,[26,44]],[34,[52]]].forEach(([X,h],i)=>{ I.s(c,`M${X} -56 L${X+58} -57`,{w:w*1.1}); let Y=-42; h.forEach((q,j)=>{ I.b(c,r(X+2,Y,54,q-4),{f:(i+j)%3===1?K.lime:K.g1,w:w*.75,fo:{dx:0,dy:0,j:.6}}); Y+=q+6; }); });
  if(k==="tool") [[-40,30],[0,-34],[40,56]].forEach(([Y,X])=>{ I.s(c,`M-90 ${Y} L90 ${Y-1}`,{w,c:K.g3}); I.b(c,inkO(X,Y,15),{f:K.lime,w,fo:{dx:0,dy:0,j:.5}}); });
  if(k==="note") [-42,0,42].forEach((Y,i)=>{ I.b(c,r(-88,Y-14,28,28),{f:i<2?K.lime:null,w:w*.8,fo:{dx:0,dy:0,j:.5}}); I.s(c,`M-42 ${Y} L${[84,50,70][i]} ${Y-1}`,{w,c:K.g3}); });
  if(k==="conv"){ I.b(c,r(-92,-44,62,86),{f:K.g2,w,fo:{dx:0,dy:0}}); I.b(c,r(30,-44,62,86),{f:K.lime,w,fo:{dx:0,dy:0}}); I.s(c,"M-20 0 L18 0 M4 -14 L20 0 L4 14",{w}); }
  return g; };
/* ===== TRẠM A: tiệm Khám phá, cửa mở ra, bên trong là màn hình thật ===== */
const A0=station(0,0,[-900,200,2200,1300]); let DEMO, facF, facB; {
  const I=Ink(), Y=1240, a=1.36, X0=440, X1=990, XC=715;
  facB=el("g",{},A0); I.f(facB,`M${X0+10} 684 L${X1-10} 684 L${X1-10} ${Y} L${X0+10} ${Y} Z`,K.ink,{dx:0,dy:0});
  // màn hình thật nằm trong cửa, nhìn từ xa đã thấy
  DEMO=el("g",{transform:"translate(715 930)"},A0); { const k=1/2.4, J=Ink(k), w=410, h=320; el("rect",{x:-w/2,y:-h/2,width:w,height:h,rx:5,fill:K.w},DEMO); const cp=el("clipPath",{id:"dm"},DEMO); el("rect",{x:-w/2,y:-h/2+24,width:w,height:h-24},cp); const ig=el("g",{"clip-path":"url(#dm)"},DEMO); DEMO.zoom=el("g",{},ig); clip("demo",DEMO.zoom,{x:-w/2,y:-h/2+24-15,w:w,h:w*840/1080});
    J.f(DEMO,`M${-w/2} ${-h/2} L${w/2} ${-h/2} L${w/2} ${-h/2+25} L${-w/2} ${-h/2+25} Z`,K.lime,{dx:0,dy:0,j:.4,st:6}); [0,1,2].forEach(i=>el("circle",{cx:-w/2+13+i*11,cy:-h/2+12.5,r:3.2,fill:K.ink},DEMO)); T(DEMO,8,-h/2+17.6,"Claude Khám phá",14.5,{b:800,safe:false}); T(DEMO,w/2-8,-h/2+16.6,"Nguồn: Anthropic",8.6,{b:600,safe:false,a:"end"});
    J.s(DEMO,`M${-w/2} ${-h/2} L${w/2} ${-h/2+.6} L${w/2} ${h/2} L${-w/2-.6} ${h/2} L${-w/2} ${-h/2-1}`,{w:9*k,c:K.w});
    // gạch chân đúng nút đang bấm
    DEMO.ul=J.s(DEMO.zoom,"M-70 -9 C-40 -11 0 -7.5 42 -10",{w:9*k,c:K.lime}); }
  facF=el("g",{},A0); S=facF;
  const dl=G(S,X0+20,690), dr=G(S,X1-20,690); [[dl,1],[dr,-1]].forEach(([g,f])=>{ ibx(g,f>0?0:-255,0,255,Y-690,K.g1,{w:15}); ibx(g,f>0?36:-219,40,183,250,K.w,{w:11}); I.b(g,inkO(f>0?222:-222,350,15),{f:K.lime,w:10,fo:{dx:0,dy:0}}); });
  I.s(S,`M${X0+6} 640 C${X0+2} 850 ${X0+8} 1050 ${X0+4} ${Y} M${X1-6} 640 C${X1} 850 ${X1-8} 1050 ${X1-4} ${Y}`,{w:22}); const n=6, wd=(X1-X0+60)/n; for(let i=0;i<n;i++){ const x=X0-30+i*wd; I.b(S,`M${x+18} 590 L${x+wd+(i<n-1?0:-18)} 590 L${x+wd} 668 C${x+wd-8} 716 ${x+8} 716 ${x} 668 Z`,{f:i%2?K.w:K.lime,w:12,fo:{dx:0,dy:0}}); }
  itg(S,XC,524,470,108,"Khám phá",72,K.ink);
  I.s(S,`M-900 ${Y+3} L-80 ${Y+6} L300 ${Y} L720 ${Y+4} L1160 ${Y+7} L2200 ${Y+2}`,{w:12});
  const RY=930, cut=600, rl=el("g",{},S), rr=el("g",{},S), rf=(p,d)=>I.b(p,d,{f:K.lime,w:12,fo:{dx:0,dy:0}}); const L1=rf(rl,"M0 0 L10 0 L10 10 Z"), R1=rf(rr,"M0 0 L10 0 L10 10 Z"), bow=G(rr,790,RY+18); rf(bow,"M0 0 C-60 -70 -104 -50 -92 0 C-104 50 -60 64 0 0 Z"); rf(bow,"M0 0 C60 -70 104 -50 92 0 C104 50 60 64 0 0 Z"); rf(bow,inkO(0,0,22));
  const sc=el("g",{},S), s1=el("g",{},sc), s2=el("g",{},sc); [[s1,1],[s2,-1]].forEach(([g,f])=>{ I.b(g,`M-10 ${-12*f} L128 ${-5*f} L-10 ${10*f} Z`,{f:K.w,w:9}); I.s(g,inkO(-52,26*f,27,23),{w:12}); });
  // robot đứng yên, chỉ tay đưa kéo vào, cắt, rồi nhấc kéo lên
  const RX=300, hand=t=>{ const i=mj((t-.9)/.4), o=mj((t-a-.14)/.55); return [RX+mix(110,168,i)-8*o,RY+mix(40,-6,i)-96*o]; }, up_=t=>mj((t-a-.14)/.55);
  RB(S,RX,Y,.98,{fn:(t,Q)=>{ Q.mood(t>a+.1?"happy":"ok"); Q.look(16,4); const h=hand(t), o=up_(t); Q.R((h[0]-RX)/.98,(h[1]-Y)/.98,16); Q.L(mix(-122,-150,o),mix(-104,-330,o)); Q.body(0,0,1.5*mj((t-.9)/.4)-2.5*o); Q.feet([[-40,0],[40,0]]); }}); S.appendChild(sc);
  // ba ứng dụng nhảy qua cửa ra thềm: nhỏ ở trong, to dần khi ra ngoài, rơi theo trọng lực, chạm đất thì đứng lại
  const g3=3300, hop=[["web",590],["game",745],["board",900]].map(([k,x],i)=>({g:WN(S,0,0,190,152,k),x,i,t0:a+.3+.09*i,T:.44}));
  hop.forEach(({g,i,t0,T})=>prop(g.box,"ứng dụng "+(i+1),{size:[95,76],fly:[[t0,t0+T]]})); solid(S,"tường trái",[-400,300,440,Y]); solid(S,"tường phải",[990,300,1500,Y]); solid(S,"sàn tiệm",[-400,Y,1500,Y+400]);
  live(0,D,p=>{ const t=p*D, q=qz(t), s_=t-a, u=s_<=0?0:s_<.3?(s_/.3)**2:1+.07*Math.exp(-5*(s_-.3))*Math.sin(13*(s_-.3)), o=mj((t-a-.08)/.6), h=hand(q), cl_=t<a?1-.8*mj((t-a+.18)/.18):mj((t-a-.1)/.25); sc.setAttribute("transform",`translate(${f1(h[0])} ${f1(h[1])}) rotate(${f1(-52*up_(q))}) translate(34 0)`); s1.setAttribute("transform",`rotate(${f1(-20*cl_)})`); s2.setAttribute("transform",`rotate(${f1(20*cl_)})`);
    L1.set(`M${X0+6} ${RY} C${mix(X0+70,X0+16,u)} ${mix(RY+3,RY+60,u)} ${mix(cut-60,X0+26,u)} ${mix(RY+2,RY+120,u)} ${mix(cut,X0+34,u)} ${mix(RY,RY+190,u)} L${mix(cut,X0-2,u)} ${mix(RY+38,RY+200,u)} C${mix(cut-60,X0-8,u)} ${mix(RY+40,RY+120,u)} ${X0+6} ${RY+60} ${X0+6} ${RY+38} Z`); const x=mix(cut,X1-30,u); R1.set(`M${X1-6} ${RY} C${mix(X1-100,X1-14,u)} ${mix(RY+3,RY+70,u)} ${mix(cut+90,X1-34,u)} ${mix(RY+2,RY+130,u)} ${x} ${mix(RY,RY+200,u)} L${mix(cut,X1+4,u)} ${mix(RY+38,RY+206,u)} C${mix(cut+90,X1+4,u)} ${mix(RY+40,RY+130,u)} ${X1-6} ${RY+60} ${X1-6} ${RY+38} Z`); bow.box.setAttribute("transform",`translate(${f1(mix(790,X1-16,u))} ${f1(mix(RY+18,RY+120,u))}) rotate(${f1(60*u)}) scale(${mix(1,.75,u).toFixed(2)})`);
    dl.box.setAttribute("transform",`translate(${X0+20} 690) scale(${mix(1,.13,o).toFixed(3)} 1)`); dr.box.setAttribute("transform",`translate(${X1-20} 690) scale(${mix(1,.13,o).toFixed(3)} 1)`);
    hop.forEach(({g,x,i,t0,T:T_})=>{ const s=cl((t-t0)/T_), y0=1010, y1=Y-63, v0=(y1-y0-.5*g3*T_*T_)/T_, q=s*T_, sc_=mix(.28,.8,s), y=y0+v0*q+.5*g3*q*q; g.box.setAttribute("display",t<t0?"none":"inline"); g.box.setAttribute("transform",`translate(${f1(mix(XC,x,s))} ${f1(y)}) rotate(${f1((i-1)*7*(1-s)+swing(t,t0+T_,2.2,{w:16,d:6}))} 0 ${f1(76*sc_)}) scale(${sc_.toFixed(3)})`); });
    // đi qua cửa: mặt tiền lao về phía người xem nhanh hơn màn hình bên trong
    const e=mj((t-2.2)/1.15), k=1+2.6*e, m=`translate(${715*(1-k)} ${930*(1-k)}) scale(${k})`; facB.setAttribute("transform",m); facF.setAttribute("transform",m); const off=t>3.3?"none":"inline"; facF.setAttribute("display",off);
    // màn hình thật: đẩy nhẹ vào chỗ đang nói tới
    const z1=0, z2=0; DEMO.zoom.setAttribute("transform",z2>0?`translate(${20*z2} ${8*z2}) scale(${1+.14*z2})`:"scale(1)"); DEMO.ul.pr(t<4.12||t>5.12?0:(x=>x*(2-x))(cl((t-4.12)/.34)));
  });
}
/* ===== CẦM NẮM: vật đi theo đúng đường CT, tay khoá vào mép vật ===== */
const CT=(x,y,r,sx,sy=sx)=>{ const a=r*RD, c=Math.cos(a), s=Math.sin(a); return {x,y,r,sx,sy,tr:`translate(${f1(x)} ${f1(y)}) rotate(${r.toFixed(2)}) scale(${sx.toFixed(3)} ${Math.max(.001,sy).toFixed(3)})`,p:(u,v)=>[x+u*sx*c-v*sy*s,y+u*sx*s+v*sy*c]}; };
const GR=3300;   // trọng lực chung cho mọi vật trong cảnh
/* ===== TRẠM B, C, D đứng chung một mặt phố: thư viện, sách dựng hình, robot dây cót ===== */
const BX=7000, CX0=BX-1130, DX0=CX0-1110;
{ S=station(BX,0,[-3600,1180,2700,1300]); const I=Ink(), Y=1240; I.s(S,`M-3600 ${Y+2} L-3000 ${Y+6} L-2400 ${Y} L-1900 ${Y+5} L-1400 ${Y+1} L-800 ${Y+5} L-200 ${Y+1} L300 ${Y} L720 ${Y+4} L1160 ${Y+7} L2000 ${Y+2} L2700 ${Y+4}`,{w:13,st:14}); }
const B0=station(BX,0,[-60,-400,2700,1300]), T_G=10.4, T_R=12.5, T_L=13.14, SX=915; let pkAt;
{
  S=B0; const I=Ink(), Y=1240, a=8.6, c=11.56; const KN=["web","game","board","note","tool","conv","board","web","game","tool","note","web"], CX=[182,362,542,722,898], SH=[766,972,1178];
  const bc=el("g",{id:"bc"},S), rows=SH.map((y,r)=>{ const g=el("g",{id:"row"+r},bc); CX.forEach((x,i)=>{ if(r===1&&i===3) return; WN(g,x+(i%2?4:-4),y-82,142,138,KN[(r*5+i)%12]); }); I.s(g,`M84 ${y} L996 ${y+2}`,{w:20}); return g; });
  const fr=el("g",{id:"fr"},bc); I.s(fr,`M76 150 C74 500 80 900 76 ${Y} M1004 150 C1008 500 1000 900 1004 ${Y}`,{w:24}); I.s(fr,"M60 150 L1020 148",{w:26});
  const use=(id,x,y,p=S)=>el("use",{href:"#"+id,transform:`translate(${x} ${y})`},p); use("row0",0,-412,bc); use("row2",0,-618,bc);
  const sd=el("g",{},S); use("fr",980,0,sd); use("row2",980,-412,sd); use("row0",980,206,sd); use("row0",980,-412,sd); use("row2",980,-618,sd); use("row2",980,0,sd); S.insertBefore(sd,bc);
  // thang lăn vào từ phải, chậm dần vì ma sát, dừng TRƯỚC món cần lấy nên không lướt qua nó
  const gl=t=>1-Math.pow(1-cl((t-a)/1.5),2.3), X=t=>mix(1500,SX,gl(t)), lad=el("g",{},S); I.s(lad,`M-74 145 L-78 ${Y-24} M74 145 L78 ${Y-24}`,{w:20}); for(let y=230;y<1200;y+=94) I.s(lad,`M-72 ${y} L74 ${y+1}`,{w:16}); [-74,74].forEach(x=>I.f(lad,inkO(x,136,16)+"Z",K.ink,{dx:0,dy:0}));
  const wh=[-78,78].map(x=>{ const g=G(lad,x,Y-18); I.b(g,inkO(0,0,20),{f:K.lime,w:11,fo:{dx:0,dy:0}}); I.s(g,"M0 -11 L0 11",{w:7}); return g; });
  const pk=G(S), tg=G(pk,0,-69), pc=WN(pk,0,0,142,138,"web"); itg(tg,-6,-22,176,54,"Artifacts",32,K.lime);   // nhãn mọc lên từ sau mép trên của thẻ
  const ST=CT(726,890,0,1), v=[(CX0-BX+780-640)/(T_L-T_R),0]; v[1]=(1003-726-.5*GR*(T_L-T_R)**2)/(T_L-T_R); const sw=.15, RR=[640,726], WW=[RR[0]-v[0]*sw/2,RR[1]-v[1]*sw/2], rR=-23, om=(-360-rR)/(T_L-T_R), rW=rR-om*sw/2;
  pkAt=t=>{ if(t<T_G) return ST; if(t<11.6){ const e=mj((t-T_G-.06)/.95), o=mj((t-T_G-.02)/.4); return CT(mix(726,690,e)-14*Math.sin(Math.PI*e),mix(890,752,e),-4*e,mix(1,1.06,o)+.34*e); }   // rút ra rồi nâng lên
    if(t<T_R-sw){ const e=mj((t-11.98)/(T_R-sw-11.98)); return CT(mix(690,WW[0],e),mix(752,WW[1],e),mix(-4,rW,e),1.4); }                 // lấy đà
    if(t<T_R){ const s=(t-T_R+sw)/sw; return CT(WW[0]+v[0]*sw*s*s/2,WW[1]+v[1]*sw*s*s/2,rW+om*sw*s*s/2,1.4); }                       // vung tay, nhanh dần tới lúc buông
    const s=Math.min(t,T_L)-T_R; return CT(RR[0]+v[0]*s,RR[1]+v[1]*s+GR/2*s*s,rR+om*s,1.4); };
  const h=HU(S,{who:"sara",x:1500,y:1158,s:.8,f:-1,turn:1}), POLE=[134,-418], grip=t=>{ const q=pkAt(t); return q.p(62,mix(6,16,mj((t-T_G)/.8))); };
  act(h,[[0,{R:[...POLE,{h:"fist"}],L:[62,-318,{h:"relax"}],lean:-3,look:5}],[a+.35,{R:[...POLE,{h:"fist"}],L:[62,-318,{h:"relax"}],lean:7,look:6},.7],[a+1.15,{R:[...POLE,{h:"fist"}],L:[50,-300,{h:"relax"}],lean:-2,look:8,nod:5},.5],[T_G-.36,{R:[...POLE,{h:"fist"}],L:[150,-345,{h:"open"}],lean:13,hx:8,look:8,nod:7},.42],[T_G-.03,{R:[...POLE,{h:"fist"}],L:[150,-345,{h:"fist"}],lean:13,hx:8,look:8,nod:7},.12],[T_G+.1,{R:[...POLE,{h:"fist"}],L:[150,-480,{h:"fist"}],lean:2,look:8,face:"joy"},.9],[11.95,{R:[...POLE,{h:"fist"}],L:[120,-470,{h:"fist"}],lean:-7,look:8,face:"joy"},.34],[T_R-.15,{R:[...POLE,{h:"fist"}],L:[200,-520,{h:"fist"}],lean:13,hx:6,look:9,face:"joy"},.22],[T_R,{R:[...POLE,{h:"fist"}],L:[212,-500,{h:"open"}],lean:16,hx:8,look:9,nod:3,face:"joy"},.12],[T_R+.35,{R:[...POLE,{h:"fist"}],L:[120,-330,{h:"relax"}],lean:5,look:9,nod:5,face:"joy"},.7]],
    {pre:(t,q)=>{ h.at(X(t),1158); q.Rk=POLE; q.Rw=1; const w=mj((t-T_G+.36)/.34)*(1-mj((t-T_R)/.14)); if(w>0&&t<T_R+.2){ q.Lk=h.u(...grip(Math.min(t,T_R))); q.Lw=w; } }});
  live(0,D,p=>{ const t=p*D, z=qz(t), x=X(z), q=pkAt(t<T_R?z:t), u=mj((t-c)/.34)*(1-mj((t-T_R+.2)/.2)); lad.setAttribute("transform",`translate(${f1(x-30)} 0)`); wh.forEach(g=>g.setAttribute("transform",`rotate(${f1((x-SX)/20/RD)})`)); pk.box.setAttribute("transform",q.tr); tg.setAttribute("transform",`translate(0 ${f1(66*(1-u))})`); tg.setAttribute("display",u<.01?"none":"inline"); pk.box.setAttribute("display",t<T_L?"inline":"none"); });
  prop(pk.box,"thẻ Artifacts",{size:[71,69],hold:[[T_G,T_R,h,"l"]],fly:[[T_R,T_L]]}); rest(bc,"mặt kệ",[84,940,996,972]); solid(S,"sàn phố",[-3600,1240,2700,1700]);
  // thẻ bay sang trạm sách nên lúc tung thì nằm ở lớp trên cùng của cả phố
  B0.pk=pk;
}
/* ===== TRẠM C: sách dựng hình ===== */
const C0=station(CX0,0,[-700,200,1700,1300]); {
  S=C0; const I=Ink(), Y=1240, T4=[13.32,13.94,14.8,16.1], f_=17.72, BK=el("g",{},S);
  I.b(BK,"M540 1214 C420 1176 230 1176 96 1206 L176 1012 C300 990 440 996 540 1030 C640 996 780 990 904 1012 L984 1206 C850 1176 660 1176 540 1214 Z",{f:K.w,w:18}); I.f(BK,"M96 1206 C230 1176 420 1176 540 1214 C660 1176 850 1176 984 1206 L986 1232 C850 1206 660 1206 540 1240 C420 1206 230 1206 94 1232 Z",K.ink,{dx:0,dy:0}); I.s(BK,"M540 1030 L540 1210",{w:10}); [[196,1066,250],[186,1106,280],[640,1066,230],[640,1106,270]].forEach(([x,y,l])=>iln(BK,x,y,l,{w:9}));
  const P4=[["web","Website",780,1040,352,226,598],["game","Trò chơi",300,1040,352,226,598],["board","Quản lý việc",780,1100,352,226,846],["tool","Công cụ",300,1100,352,226,846]], G4=P4.map(([k,l,x,by,W_,H_,cy])=>{ const g=G(BK,x,by); I.s(g,`M-60 0 L-60 ${cy-by} M60 0 L60 ${cy-by}`,{w:13,c:K.g3}); const c=WN(g,0,cy-by,W_,H_,k,l); return {g,x,by,c,p:g.firstChild}; }); [0,1].forEach(i=>BK.insertBefore(G4[i].g.box,G4[2].g.box));
  // trang giấy bật: nhanh lúc đầu, chậm dần rất lâu, lắc nhẹ rồi yên; cuốn sách lún theo mỗi lần
  const pop=u=>u<=0?0:u>=1?1:1-Math.pow(1-u,3.4);
  live(0,D,p=>{ const t=p*D; let d=0; G4.forEach(({g,x,by,c,p},i)=>{ const s=t-T4[i]+.06, u=pop(s/.62); d+=dip(t,T4[i]-.06,-2.4); const y1=P4[i][6]-by, y=mix(i?-24:-37,y1,u), sx=mix(i?.3:.565,1,u), sy=mix(i?.3:.854,1,u); g.box.setAttribute("opacity",(i?s>.01:t>=T_L)?1:0); p.setAttribute("transform",`scale(1 ${(y/y1).toFixed(3)})`); c.box.setAttribute("transform",`translate(0 ${f1(y)}) scale(${sx.toFixed(3)} ${sy.toFixed(3)})`); });
    d+=dip(t,T_L,6); BK.setAttribute("transform",`translate(0 ${f1(d)})`); });
  // Vy và Khoa: đi bộ thong thả, cúi đặt thẻ nằm xuống trang, đẩy nhẹ, thẻ trượt rồi dừng vì ma sát
  rest(BK,"trang sách",[100,1010,980,1200]);
  const mk=(who,s0,x0,x1,kd,e_)=>{ const h=HU(S,{who,x:x0,y:Y,s:.56,turn:1,f:s0}), st=stride(Math.abs(x1-x0)/.56,{L:215}), dr=1.1, g=G(S); I.s(g,"M-36 50 L-36 106 M36 50 L36 106",{w:12,c:K.g3}); WN(g,0,0,150,124,kd); const bob={v:0}, xb=t=>{ const e=cl((t-e_)/dr), v=mj(e)*.55+e*.45; return [mix(x0,x1,v),e,v]; };
    const at=t=>{ const [x]=xb(t), e=mj((t-f_)/.42), up=Math.sin(Math.PI*cl((t-f_)/.3))*12; return CT(x+s0*mix(96,140,e),mix(982+bob.v,1034,e)-up,0,1); }, gp=(t,i)=>at(t).p(-s0*(i?50:68),i?50:10);
    const hd=(a,b)=>({L:[...a,{h:"open"}],R:[...b,{h:"open"}]});
    act(h,[[0,{...hd([64,-440],[100,-390]),look:4}],[f_,{...hd([120,-370],[150,-330]),lean:15,hx:6,look:6,nod:5},.42],[f_+.58,{...hd([78,-440],[126,-490]),lean:-5,look:6,face:"joy"},.4]],{pre:(t,q)=>{ const [x,e,v]=xb(t), r=st(v,e>0&&e<1?1:0); q.fl=r.fl; q.fr=r.fr; q.fal=r.fal; q.far=r.far; q.hy+=r.bob; bob.v=r.bob*.56; h.at(x,Y); const w=1-mj((t-f_-.5)/.16); if(w>0){ const tt=Math.min(t,f_+.5); q.Lk=h.u(...gp(tt,0)); q.Rk=h.u(...gp(tt,1)); q.Lw=q.Rw=w; } },fn:(t,H)=>{ g.box.setAttribute("transform",at(t).tr); const on=t<e_-.05?"none":"inline"; g.box.setAttribute("display",on); H.g.setAttribute("display",on); }});
    prop(g.box,"thẻ của "+who,{size:[75,62],hold:[[e_,f_+.5,h,"l"]]}); };
  mk("vy",1,-190,190,"note",16.5); mk("khoa",-1,1270,890,"conv",16.58);
}
/* ===== TRẠM D: robot dây cót, đi lạch bạch từng bước ===== */
const D0=station(DX0,0,[-400,200,1300,1300]); {
  S=D0; const Y=1240, RS=1.3, RX0=420, K1=18.95, b=19.72, go=b+.08, P=.25, SP=74, TH=95*RD;
  const th=t=>t<b?TH*(mj((t-K1)/.27)-mj((t-K1-.29)/.2)+mj((t-K1-.5)/.25)):TH-(t-b<.15?(t-b)**2/.3*11:(t-b-.075)*11);   // vặn tới, trả về, vặn tới; buông thì chìa tự quay ngược
  const wk=t=>{ const q=Math.max(0,(t-go)/P), n=Math.floor(q), u=q-n, f=[0,0], l=[0,0], m=mj(u); for(let i=0;i<2;i++) f[i]=-SP*(Math.floor((n+1-i)/2)); if(t>go){ const i=n%2; f[i]-=SP*m; l[i]=-20*Math.sin(Math.PI*u); } return {f,l,x:(f[0]+f[1])/2,r:t>go?(n%2?-1:1)*5.5*Math.sin(Math.PI*u):0}; };
  let kw, kp; RB(S,RX0,Y,RS,{fn:(t,Q)=>{ if(!kw){ const kg=G(Q.back,60,-186), I=Ink(1/RS); I.s(kg,"M0 0 L96 0",{w:20}); kw=el("g",{},kg); kw.setAttribute("transform","translate(88 0)"); const k2=el("g",{},kw); I.b(k2,"M0 -6 C14 -74 98 -84 98 -30 C98 -10 76 -4 58 0 C76 4 98 10 98 30 C98 84 14 74 0 6 Z",{f:K.lime,w:13,fo:{dx:0,dy:0}}); I.b(k2,inkO(58,-34,13),{f:null,w:8}); I.b(k2,inkO(58,34,13),{f:null,w:8}); kw=k2; }
    const w=wk(t), on=t>b, sq=5*mj((t-b+.16)/.14)*(1-mj((t-go)/.12)), jig=t<b?1.1*(Math.round(t*12)%2?1:-1)*cl((t-K1)/.05)*(t>K1?1:0):0; Q.body(0,sq-(t>go?5*Math.abs(Math.sin(Math.PI*((t-go)/P))):0),w.r+jig); Q.box.box.setAttribute("transform",`translate(${f1(RX0+w.x)} ${Y})`); Q.feet([[-40+(w.f[0]-w.x)/RS,w.l[0]/RS],[40+(w.f[1]-w.x)/RS,w.l[1]/RS]]); Q.mood(on?"happy":"huh"); Q.look(on?-14:16,0); const s=on?Math.sin(Math.PI*(t-go)/P)*26*cl((t-go)/.1):0; Q.L(-126,-124-s); Q.R(116,-96+s*.5);
    const c=Math.cos(th(t)), m=Math.abs(c)<.14?.14*(c<0?-1:1):c; kw.setAttribute("transform",`scale(1 ${m.toFixed(3)})`); }});
  const key=t=>[RX0+RS*(60+88+60),Y+RS*(-186-62*Math.cos(th(t)))];
  const h=HU(S,{who:"nam",x:858,y:Y,s:1.0,turn:1,f:-1}); act(h,[[0,{L:[140,-300,{h:"fist"}],R:[132,-290,{h:"fist"}],lean:24,hy:-262,look:6,nod:5}],[b,{L:[70,-300,{h:"relax"}],R:[120,-476,{h:"open"}],lean:-3,look:6,face:"joy"},.5]],{pre:(t,q)=>{ const w=1-mj((t-b)/.14); if(w>0){ const k=key(Math.min(t,b)); q.Lk=h.u(...k); q.Rk=h.u(k[0]-16,k[1]+14); q.Lw=q.Rw=w; } if(t<b) q.lean+=3*(1-Math.cos(th(t))); }});
  walker("robot",t=>{ const w=wk(t); return [[DX0+RX0+w.f[0],w.l[0]],[DX0+RX0+w.f[1],w.l[1]]]; });
}
WORLD.appendChild(B0);   // thẻ đang bay qua thì ở trước cuốn sách
/* ===== MÁY QUAY: 4 lần đi rõ, mỗi lần do một hành động kéo đi ===== */
camera([[0,0,600,836,.98],[2.2,1.15,715,926,2.14],[3.5,2.4,715,925,2.28],
  [6.62,0,BX+640,726,.69],[6.9,1.8,BX+620,728,.735],[8.72,1.25,BX+625,862,1.0],[10.1,2.1,BX+625,868,1.05],
  [12.34,1.3,CX0+540,866,.96],[14.2,3.6,CX0+540,852,1.01],[18.42,1.1,DX0+540,846,.97]]);
live(0,D,p=>{ const t=p*D; C0.setAttribute("opacity",t<12.1?0:1); D0.setAttribute("opacity",t<12.1?0:1); });
/* ===== NGƯỜI NÓI ===== */
face([[0,0,{full:1}],[.98,.6,{x:540,y:1402,r:236,z:1.08}],[2.3,1,{x:540,y:1392,r:224,z:1.08}],[5.94,.55,{full:1}],[6.9,.55,{x:540,y:1402,r:236,z:1.08}]]);
headline([["Claude vừa ra mắt",92,0,-1],["Khám phá",168,1,-1]],{from:0,to:1.5,line:.72});
headline([["Không cần",118,0,6.2],["biết code",168,1,6.42]],{from:5.9,to:7.3,line:6.66});
dark(2.5,6.3);

/* ===== TIẾNG: đúng lúc chạm ===== */
sound(1.40,"scissors","cắt băng khai trương",{db:-15,pan:-.3,with:[["impact",-22],["curtain",-21,.22]]});
sound(2.1,"card_deal","ứng dụng nhảy ra thềm",{db:-18,pan:.05,with:[["paper_slide",-24,.1]]});
sound(2.68,"glide","đi qua cửa tiệm",{db:-15,with:[["transition/fs-683096-woosh.ogg",-17,-.1],["impact/kenney-impact-impactsoft-heavy-001.ogg",-18,.18]]});
sound(4.55,"click","bấm dùng ngay",{db:-18,pan:.1});
sound(6.18,"expand","mặt bung kín màn hình",{db:-14});
sound(6.68,"marker_stroke","gạch chân",{db:-18,dur:.4});
sound(8.85,"wheel","thang lăn tới rồi dừng",{db:-18,pan:.8,pan2:.45,dur:1.3});
sound(10.46,"drawer","tay nắm, rút ứng dụng khỏi kệ",{db:-17,pan:.2,with:[["action/drawer/2.ogg",-19],["paper_slide",-22,.14]]});
sound(11.78,"stamp","nhãn Artifacts",{db:-17,pan:.15,with:[["impact/kenney-impact-impactsoft-heavy-000.ogg",-20],["ding",-23,.06]]});
sound(12.6,"fall","tung ứng dụng sang",{db:-16,pan:.2,pan2:-.2});
sound(13.14,"book_drop","ứng dụng rơi xuống trang sách",{db:-16,pan:-.05,with:[["impact/kenney-impact-impactsoft-heavy-001.ogg",-20]]});
sound(13.98,"page_flip","trò chơi bật dậy",{db:-18,pan:-.25});
sound(14.84,"paper_slide","bảng quản lý việc bật dậy",{db:-17,pan:.25,with:[["pop",-22,.1]]});
sound(16.12,"page_flip","công cụ bật dậy",{db:-18,pan:-.25});
sound(18.1,"card_deal","đặt thẻ xuống trang",{db:-18,with:[["paper_slide",-22,.16]]});
sound(18.95,"glide","lướt sang robot",{db:-17,pan:-.6,pan2:.6});
sound(19.08,"wind_up","vặn dây cót",{db:-17,pan:.25,dur:.6,with:[["ratchet",-20]]});
sound(19.82,"robot_motor","robot chạy",{db:-18,pan:0,pan2:-.3,dur:.5,with:[["gears",-24]]});

shot(.6,"Mở đầu bằng mặt, tiêu đề lớn"); shot(1.95,"Robot cắt băng, cửa tiệm Khám phá mở"); shot(4.5,"Đi vào trong, màn hình thật"); shot(6.9,"Mặt bung kín, câu chốt không cần biết code"); shot(8.4,"Kệ thư viện ứng dụng"); shot(11.95,"Sara rút một ứng dụng khỏi kệ"); shot(16.8,"Sách dựng hình, từng món bật dậy"); shot(18.15,"Vy và Khoa đặt thêm món của mình"); shot(20,"Nam vặn dây cót, robot chạy");

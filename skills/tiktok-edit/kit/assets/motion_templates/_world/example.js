// MẪU CÚ PHÁP (bản 20 giây Justin chốt 31/12/2026). Xem cách viết, KHÔNG chép hình sang video khác.
// Một thế giới liền: tiệm Khám phá mở cửa, kệ thư viện ứng dụng, sách dựng hình, robot dây cót
const rb=(x,y,W,H,r=22)=>`M${x+r} ${y+1} C${x+W*.35} ${y-3} ${x+W*.7} ${y+3} ${x+W-r} ${y} Q${x+W+1} ${y} ${x+W} ${y+r} C${x+W+2} ${y+H*.4} ${x+W-3} ${y+H*.7} ${x+W} ${y+H-r} Q${x+W} ${y+H+1} ${x+W-r} ${y+H} C${x+W*.7} ${y+H+3} ${x+W*.3} ${y+H-3} ${x+r} ${y+H} Q${x-1} ${y+H} ${x} ${y+H-r} C${x-3} ${y+H*.7} ${x+2} ${y+H*.3} ${x} ${y+r} Q${x} ${y-1} ${x+r} ${y-2}`;
const RB=(p,x,y,s=1,o={})=>{ const b=G(p,x,y), g0=el("g",{transform:`scale(${s*(o.f||1)} ${s})`},b), g=el("g",{},g0), k=1/s, I=Ink(k), wd=(o.w||13)*k, F=o.fill||K.lime, dk=V.bg==="dark"; const Q={box:b,g,s}; if(o.nolegs!==1) [-40,40].forEach(q=>{ I.s(g0,`M${q} -84 C${q-3} -60 ${q+3} -34 ${q} -12`,{w:wd*1.5}); I.f(g0,`M${q-26} 0 C${q-28} -24 ${q-6} -30 ${q+8} -26 C${q+30} -24 ${q+42} -12 ${q+38} 2 Z`,dk?K.w:K.ink,{dx:0,dy:0,st:5,j:.8}); }); g0.appendChild(g);
  const bk=el("g",{},g); I.s(g,"M-3 -238 L-2 -262 M12 -238 L12 -262",{w:wd}); I.b(g,rb(-84,-242,168,166,34),{f:F,w:wd}); I.s(g,"M-34 -112 L34 -114",{w:wd*.6}); I.b(g,inkO(0,-166,17),{f:K.w,w:wd*.7,fo:{dx:0,dy:0,st:4,j:.4}});
  const hd=el("g",{},g); I.s(hd,"M0 -448 C4 -466 -3 -482 2 -498",{w:wd*.8}); I.b(hd,inkO(2,-512,17),{f:F,w:wd*.8,fo:{dx:0,dy:0,st:4,j:.4}}); I.f(hd,"M-138 -382 C-140 -340 -138 -330 -118 -326 L-118 -386 Z M138 -382 C140 -340 138 -330 118 -326 L118 -386 Z",dk?K.w:K.ink,{dx:0,dy:0,st:5,j:.8}); I.b(hd,rb(-120,-450,240,190,46),{f:null,w:wd}); I.f(hd,rb(-92,-422,184,128,30)+"Z","#12110F",{dx:0,dy:0,j:1.2,st:8});
  const fc=el("g",{},hd), M={}, mk=(n,d,w=1)=>{ M[n]=I.s(fc,d,{w:wd*w,c:"#FFFEFB"}); }; mk("ok","M-34 -386 L-34 -356 M34 -386 L34 -356 M-20 -330 C-8 -320 8 -320 20 -330"); mk("happy","M-50 -360 C-42 -386 -26 -386 -18 -360 M18 -360 C26 -386 42 -386 50 -360 M-24 -334 C-10 -316 10 -316 24 -334"); mk("huh","M-44 -372 L-22 -372 M34 -392 L34 -356 M-16 -326 C-6 -332 6 -320 18 -328"); mk("sad","M-34 -378 L-34 -358 M34 -378 L34 -358 M-20 -320 C-8 -334 8 -334 20 -320");
  Q.mood=n=>{ if(Q.m===n) return; Q.m=n; for(const q in M) M[q].setAttribute("display",q===n?"inline":"none"); }; Q.mood(o.mood||"ok"); Q.look=(a,b=0)=>fc.setAttribute("transform",`translate(${a} ${b})`); Q.tilt=a=>hd.setAttribute("transform",`rotate(${a} 0 -262)`); Q.slot=el("g",{},g);
  const arm=i=>{ const q=i?1:-1, sx=q*82, sy=-206, ag=el("g",{},g), a=I.s(ag,`M${sx} ${sy} L${sx+q*30} ${sy+100}`,{w:wd*1.5}), h=el("g",{},ag); I.b(h,inkO(0,0,21),{f:F,w:wd*.85,fo:{dx:0,dy:0,st:5,j:.5}}); let ky=""; return (x,y,b=26)=>{ const n=f1(x)+f1(y)+b; if(n===ky) return; ky=n; const mx=(sx+x)/2, my=(sy+y)/2, dx=x-sx, dy=y-sy, l=Math.hypot(dx,dy)||1; const cx=mx-q*(dy/l)*-b*(1), cy=my+Math.abs(dx/l)*b; a.set([[sx,sy],[cx,cy],[x,y]]); h.setAttribute("transform",`translate(${x} ${y})`); }; };
  Q.L=arm(0); Q.R=arm(1); Q.L(-122,-104); Q.R(122,-104); const ph=(x%7); tick(t=>{ const u=qz(t); g.setAttribute("transform",`translate(0 ${f1(Math.sin(u*2.6+ph)*2.2*k)})`); if(o.fn) o.fn(u,Q); }); return Q; };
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
  const flyG=el("g",{},A0); facF=el("g",{},A0); S=facF;
  const fly=[["web",-120,-330,-8],["game",30,-450,5],["board",185,-290,9],["note",-215,-120,-12],["tool",240,-60,10]].map(([k,x,y,r],i)=>({g:WN(flyG,XC,1000,190,152,k),x,y,r,i}));
  const dl=G(S,X0+20,690), dr=G(S,X1-20,690); [[dl,1],[dr,-1]].forEach(([g,f])=>{ ibx(g,f>0?0:-255,0,255,Y-690,K.g1,{w:15}); ibx(g,f>0?36:-219,40,183,250,K.w,{w:11}); I.b(g,inkO(f>0?222:-222,350,15),{f:K.lime,w:10,fo:{dx:0,dy:0}}); });
  I.s(S,`M${X0+6} 640 C${X0+2} 850 ${X0+8} 1050 ${X0+4} ${Y} M${X1-6} 640 C${X1} 850 ${X1-8} 1050 ${X1-4} ${Y}`,{w:22}); const n=6, wd=(X1-X0+60)/n; for(let i=0;i<n;i++){ const x=X0-30+i*wd; I.b(S,`M${x+18} 590 L${x+wd+(i<n-1?0:-18)} 590 L${x+wd} 668 C${x+wd-8} 716 ${x+8} 716 ${x} 668 Z`,{f:i%2?K.w:K.lime,w:12,fo:{dx:0,dy:0}}); }
  itg(S,XC,524,470,108,"Khám phá",72,K.ink);
  I.s(S,`M-900 ${Y+3} L-80 ${Y+6} L300 ${Y} L720 ${Y+4} L1160 ${Y+7} L2200 ${Y+2}`,{w:12});
  const RY=930, cut=600, rl=el("g",{},S), rr=el("g",{},S), rf=(p,d)=>I.b(p,d,{f:K.lime,w:12,fo:{dx:0,dy:0}}); const L1=rf(rl,"M0 0 L10 0 L10 10 Z"), R1=rf(rr,"M0 0 L10 0 L10 10 Z"), bow=G(rr,790,RY+18); rf(bow,"M0 0 C-60 -70 -104 -50 -92 0 C-104 50 -60 64 0 0 Z"); rf(bow,"M0 0 C60 -70 104 -50 92 0 C104 50 60 64 0 0 Z"); rf(bow,inkO(0,0,22));
  const sc=el("g",{},S), s1=el("g",{},sc), s2=el("g",{},sc); [[s1,1],[s2,-1]].forEach(([g,f])=>{ I.b(g,`M-10 ${-12*f} L128 ${-5*f} L-10 ${10*f} Z`,{f:K.w,w:9}); I.s(g,inkO(-52,26*f,27,23),{w:12}); });
  const hx=t=>mix(228,300,mj((t-.9)/.42)), hand=t=>[hx(t)+168,RY-6+10*mj((t-a-.15)/.4)];
  RB(S,300,Y,.98,{fn:(t,Q)=>{ Q.box.box.setAttribute("transform",`translate(${f1(hx(t))} ${Y})`); Q.mood(t>a+.1?"happy":"ok"); Q.look(16,4); const h=hand(t); Q.R((h[0]-hx(t))/.98,(h[1]-Y)/.98,16); Q.L(mix(-122,-150,mj((t-a-.15)/.35)),mix(-104,-330,mj((t-a-.15)/.35))); }}); S.appendChild(sc);
  live(0,D,p=>{ const t=p*D, q=qz(t), u=mj((t-a)/.4), o=mj((t-a-.08)/.45), h=hand(q), cl_=t<a?1-.8*mj((t-a+.18)/.18):mj((t-a-.1)/.25); sc.setAttribute("opacity",1-seg(t,2.22,.3)); sc.setAttribute("transform",`translate(${f1(h[0]+34)} ${f1(h[1])})`); s1.setAttribute("transform",`rotate(${f1(-20*cl_)})`); s2.setAttribute("transform",`rotate(${f1(20*cl_)})`);
    L1.set(`M${X0+6} ${RY} C${mix(X0+70,X0+16,u)} ${mix(RY+3,RY+60,u)} ${mix(cut-60,X0+26,u)} ${mix(RY+2,RY+120,u)} ${mix(cut,X0+34,u)} ${mix(RY,RY+190,u)} L${mix(cut,X0-2,u)} ${mix(RY+38,RY+200,u)} C${mix(cut-60,X0-8,u)} ${mix(RY+40,RY+120,u)} ${X0+6} ${RY+60} ${X0+6} ${RY+38} Z`); const x=mix(cut,X1-30,u); R1.set(`M${X1-6} ${RY} C${mix(X1-100,X1-14,u)} ${mix(RY+3,RY+70,u)} ${mix(cut+90,X1-34,u)} ${mix(RY+2,RY+130,u)} ${x} ${mix(RY,RY+200,u)} L${mix(cut,X1+4,u)} ${mix(RY+38,RY+206,u)} C${mix(cut+90,X1+4,u)} ${mix(RY+40,RY+130,u)} ${X1-6} ${RY+60} ${X1-6} ${RY+38} Z`); bow.box.setAttribute("transform",`translate(${f1(mix(790,X1-16,u))} ${f1(mix(RY+18,RY+120,u))}) rotate(${f1(60*u)}) scale(${mix(1,.75,u).toFixed(2)})`);
    dl.box.setAttribute("transform",`translate(${X0+20} 690) scale(${mix(1,.13,o).toFixed(3)} 1)`); dr.box.setAttribute("transform",`translate(${X1-20} 690) scale(${mix(1,.13,o).toFixed(3)} 1)`);
    fly.forEach(q=>{ const v=mj((t-a-.2-q.i*.06)/.5), d=1+.35*Math.max(0,t-1.9); q.g.box.setAttribute("transform",`translate(${f1(XC+q.x*v*d)} ${f1(1000+(q.y+60)*v*d+Math.sin(t*3+q.i*2)*5*v)}) rotate(${f1(q.r*v)}) scale(${mix(.2,1,v).toFixed(3)})`); q.g.box.setAttribute("opacity",t<a+.12?0:1); });
    // đi qua cửa: mặt tiền lao về phía người xem nhanh hơn màn hình bên trong
    const e=mj((t-2.2)/1.15), k=1+2.6*e, m=`translate(${715*(1-k)} ${930*(1-k)}) scale(${k})`; facB.setAttribute("transform",m); facF.setAttribute("transform",m); flyG.setAttribute("transform",`translate(${715*(1-k*1.25+.25)} ${930*(1-k*1.25+.25)}) scale(${k*1.25-.25})`); const off=t>3.3?"none":"inline"; facF.setAttribute("display",off); flyG.setAttribute("display",off);
    // màn hình thật: đẩy nhẹ vào chỗ đang nói tới
    const z1=0, z2=0; DEMO.zoom.setAttribute("transform",z2>0?`translate(${20*z2} ${8*z2}) scale(${1+.14*z2})`:"scale(1)"); DEMO.ul.pr(t<4.12||t>5.12?0:(x=>x*(2-x))(cl((t-4.12)/.34)));
  });
}
/* ===== TRẠM B: thư viện ===== */
const BX=3000, B0=station(BX,0,[-1500,0,2700,1300]); let PKW=[0,0]; {
  S=B0; const I=Ink(), Y=1240, a=8.62, b=10.06, c=11.7; const KN=["web","game","board","note","tool","conv","board","web","game","tool","note","web"], CX=[182,362,542,722,898], SH=[766,972,1178];
  I.s(S,`M-1500 ${Y+3} L-80 ${Y+6} L300 ${Y} L720 ${Y+4} L1160 ${Y+7} L2700 ${Y+2}`,{w:12});
  const bc=el("g",{id:"bc"},S), rows=SH.map((y,r)=>{ const g=el("g",{id:"row"+r},bc); CX.forEach((x,i)=>{ if(r===1&&i===3) return; WN(g,x+(i%2?4:-4),y-82,142,138,KN[(r*5+i)%12]); }); I.s(g,`M84 ${y} L996 ${y+2}`,{w:20}); return g; });
  const fr=el("g",{id:"fr"},bc); I.s(fr,`M76 150 C74 500 80 900 76 ${Y} M1004 150 C1008 500 1000 900 1004 ${Y}`,{w:24}); I.s(fr,"M60 150 L1020 148",{w:26});
  const use=(id,x,y,p=S)=>el("use",{href:"#"+id,transform:`translate(${x} ${y})`},p); use("row0",0,-412,bc); use("row2",0,-618,bc);
  const sd=el("g",{},S); [-980,980].forEach(x=>{ use("fr",x,0,sd); use("row2",x,-412,sd); use("row0",x,206,sd); use("row0",x,-412,sd); use("row2",x,-618,sd); use("row2",x,0,sd); }); S.insertBefore(sd,bc);
  const X=t=>mix(1500,430,heavy(t,a,1.3,{late:.05})), lad=el("g",{},S); I.s(lad,`M-74 145 L-78 ${Y-24} M74 145 L78 ${Y-24}`,{w:20}); for(let y=230;y<1200;y+=94) I.s(lad,`M-72 ${y} L74 ${y+1}`,{w:16}); [-78,78].forEach(x=>I.b(lad,inkO(x,Y-18,20),{f:K.lime,w:11,fo:{dx:0,dy:0}})); [-74,74].forEach(x=>I.f(lad,inkO(x,136,16)+"Z",K.ink,{dx:0,dy:0}));
  const pk=WN(S,726,890,142,138,"web"), FY=1136, h=HU(S,{who:"sara",x:1500,y:FY,s:.8}); const tag=itg(S,607,566,318,88,"Artifacts",56,K.lime); S.appendChild(pk.box);
  act(h,[[0,{L:[-92,-392,{h:"fist"}],R:[88,-330,{h:"fist"}],look:-6}],[b-.35,{L:[-92,-392,{h:"fist"}],R:[150,-330,{h:"open"}],lean:7,look:8,hx:12},.35],[b+.35,{L:[-92,-392,{h:"fist"}],R:[166,-430,{h:"open"}],lean:3,look:8,face:"joy"},.5],[12.34,{L:[-92,-392,{h:"fist"}],R:[190,-300,{h:"open"}],lean:7,look:8,nod:6,face:"joy"},.3]],{pre:(t,q)=>{ h.at(X(t),FY); },fn:(t,H)=>{ const wr=H.w(...H.pr), v=mj((t-b-.02)/.18), g=t<b?0:1; if(t<12.36) PKW=[mix(726,wr[0]+44,v*g)+95*Math.sin(Math.PI*cl((t-b)/.95)),mix(890,wr[1]-58,v*g)]; pk.box.setAttribute("transform",`translate(${f1(PKW[0])} ${f1(PKW[1])}) rotate(${f1(5*v*g)}) scale(${mix(1,1.42,mj((t-b-.1)/.5)).toFixed(3)})`); }});
  live(0,D,p=>{ const t=p*D; lad.setAttribute("transform",`translate(${f1(X(qz(t))-48)} 0)`); pk.box.setAttribute("display",t<12.36?"inline":"none"); const u=mj((t-c)/.32); tag.box.setAttribute("transform",`translate(${f1(607)} ${f1(mix(640,566,u))}) rotate(${f1(mix(0,-4,u))}) scale(${mix(.55,1,u).toFixed(3)})`); tag.box.setAttribute("opacity",t<c?0:cl((t-c)/.1)*(1-cl((t-12.36)/.12))); });
}
/* ===== TRẠM C: sách dựng hình, TRẠM D: robot dây cót, chung một mặt đất ===== */
const CX0=3060, CY0=1100, DX0=CX0+1110; const C0=station(CX0,CY0,[-1500,200,4600,1300]); {
  S=C0; const I=Ink(), Y=1240, T4=[13.06,13.94,14.8,16.1], e_=16.98, f_=17.98;
  I.s(S,`M-1500 ${Y+3} L-80 ${Y+6} L300 ${Y} L720 ${Y+4} L1160 ${Y+7} L2000 ${Y+2} L3000 ${Y+5} L4600 ${Y}`,{w:13});
  I.b(S,"M540 1214 C420 1176 230 1176 96 1206 L176 1012 C300 990 440 996 540 1030 C640 996 780 990 904 1012 L984 1206 C850 1176 660 1176 540 1214 Z",{f:K.w,w:18}); I.f(S,"M96 1206 C230 1176 420 1176 540 1214 C660 1176 850 1176 984 1206 L986 1232 C850 1206 660 1206 540 1240 C420 1206 230 1206 94 1232 Z",K.ink,{dx:0,dy:0}); I.s(S,"M540 1030 L540 1210",{w:10}); [[196,1066,250],[186,1106,280],[640,1066,230],[640,1106,270]].forEach(([x,y,l])=>iln(S,x,y,l,{w:9}));
  const P4=[["web","Website",300,1040,352,226,598],["game","Trò chơi",780,1040,352,226,598],["board","Quản lý việc",300,1100,352,226,846],["tool","Công cụ",780,1100,352,226,846]], G4=P4.map(([k,l,x,by,W_,H_,cy])=>{ const g=G(S,x,by); I.s(g,`M-60 0 L-60 ${cy-by} M60 0 L60 ${cy-by}`,{w:13,c:K.g3}); WN(g,0,cy-by,W_,H_,k,l); return {g,x,by}; }); [0,1].forEach(i=>S.insertBefore(G4[i].g.box,G4[2].g.box));
  live(0,D,p=>{ const t=p*D; G4.forEach(({g,x,by},i)=>{ const u=mj((t-T4[i]+.06)/.38), sk=14*(1-u)*(i%2?-1:1)+swing(t,T4[i]+.24,3.4,{w:11,d:4}); g.box.setAttribute("transform",`translate(${x} ${by}) skewX(${f1(sk)}) scale(1 ${Math.max(.001,u).toFixed(3)})`); g.box.setAttribute("opacity",u<.03?0:1); }); });
  const mk=(who,s0,x0,x1,kd,tx)=>{ const h=HU(S,{who,x:x0,y:Y,s:.56,turn:1,f:s0}), st=stride(Math.abs(x1-x0)/.56,{L:210}), dr=.75, g=WN(S,0,0,150,124,kd); act(h,[[0,{L:[64,-330,{h:"open"}],R:[84,-330,{h:"open"}],look:4}],[f_-.12,{L:[96,-470,{h:"open"}],R:[116,-470,{h:"open"}],lean:7,look:6,face:"joy"},.3]],{pre:(t,q)=>{ const e=cl((t-e_)/dr), v=mj(e)*.4+e*.6, r=st(v,e>0&&e<1?1:0); q.fl=r.fl; q.fr=r.fr; q.fal=r.fal; q.far=r.far; q.hy+=r.bob; h.at(mix(x0,x1,v),Y); },fn:(t,H)=>{ const a_=H.w(...H.pl), b_=H.w(...H.pr), m=[(a_[0]+b_[0])/2+s0*34,(a_[1]+b_[1])/2-40], u=mj((t-f_)/.45), x=mix(m[0],tx,u), y=mix(m[1],1096,u)-120*Math.sin(Math.PI*u); g.box.setAttribute("transform",`translate(${f1(x)} ${f1(y)}) rotate(${f1(s0*-4*u)}) scale(${mix(.95,1.1,u).toFixed(3)})`); const on=t<e_-.05?"none":"inline"; g.box.setAttribute("display",on); H.g.setAttribute("display",on); }}); };
  mk("vy",1,-190,150,"note",450); mk("khoa",-1,1270,930,"conv",630);
}
const D0=station(DX0,CY0,[-400,200,1300,1300]); {
  S=D0; const I=Ink(), Y=1240, a=18.95, b=19.5;
  const KX=628, KY=Y-205, kg=G(S,KX,KY); I.s(kg,"M-110 0 L30 0",{w:26}); const kw=el("g",{},kg); I.b(kw,"M22 -8 C40 -96 150 -110 150 -40 C150 -14 120 -6 96 0 C120 6 150 14 150 40 C150 110 40 96 22 8 Z",{f:K.lime,w:16,fo:{dx:0,dy:0}}); I.b(kw,inkO(98,-46,18),{f:null,w:10}); I.b(kw,inkO(98,46,18),{f:null,w:10});
  const run=t=>{ const s=Math.max(0,t-b); return s<.12?14*s/.12:14-190*mj((s-.1)/.95); }, X=t=>400+run(t); RB(S,400,Y,1.2,{fn:(t,Q)=>{ const on=t>b, r=on?Math.sin(t*26)*3-4*mj((t-b-.1)/.3):0; Q.box.box.setAttribute("transform",`translate(${f1(X(t))} ${Y+(on?-Math.abs(Math.sin(t*15))*12:0)}) rotate(${f1(r)})`); Q.mood(on?"happy":"huh"); Q.look(on?-14:16,0); const k=on?Math.sin(t*15)*46:0; Q.L(-126,-120-k); Q.R(126,-120+k); }});
  const h=HU(S,{who:"nam",x:872,y:Y,s:1.0,turn:1,f:-1}), ph=t=>(Math.min(t,b)-a)*11; act(h,[[0,{L:[128,-300,{h:"fist"}],R:[128,-262,{h:"fist"}],lean:8,look:6}],[b,{L:[70,-300,{h:"fist"}],R:[120,-470,{h:"open"}],lean:-2,look:6,face:"joy"},.35]],{pre:(t,q)=>{ if(t<b&&t>a-.3) q.hy+=6*Math.sin(ph(t)); }});
  live(0,D,p=>{ const t=p*D, s=t<b?Math.cos(ph(t)):Math.cos(ph(b)-(t-b)*18), m=Math.abs(s)<.16?.16*(s<0?-1:1):s; kw.setAttribute("transform",`scale(1 ${m.toFixed(3)})`); kg.box.setAttribute("transform",`translate(${f1(KX+run(t))} ${KY})`); });
}
/* ===== MÁY QUAY: 4 lần đi rõ, xen đẩy chậm, trôi nhẹ ===== */
camera([[0,0,600,836,.98],[2.2,1.15,715,926,2.14],[3.5,2.4,715,925,2.28],
  [6.62,0,BX+625,726,.69],[6.9,1.8,BX+595,728,.735],[8.72,1.2,BX+560,856,1.0],[10.0,2.1,BX+568,868,1.05],
  [12.3,1.3,CX0+540,CY0+866,.96],[14.2,3.6,CX0+540,CY0+852,1.01],[18.42,1.1,DX0+520,CY0+844,.99]]);
live(0,D,p=>{ const t=p*D; C0.setAttribute("opacity",t<12.1?0:1); D0.setAttribute("opacity",t<12.1?0:1); });

/* ===== NGƯỜI NÓI ===== */
face([[0,0,{full:1}],[.98,.6,{x:540,y:1402,r:236,z:1.08}],[2.3,1,{x:540,y:1392,r:224,z:1.08}],[5.94,.55,{full:1}],[6.9,.55,{x:540,y:1402,r:236,z:1.08}]]);
headline([["Claude vừa ra mắt",92,0,-1],["Khám phá",168,1,-1]],{from:0,to:1.5,line:.72});
headline([["Không cần",118,0,6.2],["biết code",168,1,6.42]],{from:5.9,to:7.3,line:6.66});
dark(2.5,6.3);

/* ===== TIẾNG: ít thời điểm, mỗi lúc vài lớp, đặt trái phải theo hình ===== */
sound(1.40,"scissors","cắt băng khai trương",{db:-15,pan:-.3,with:[["impact",-22],["curtain",-21,.22]]});
sound(2.68,"glide","đi qua cửa tiệm",{db:-15,with:[["transition/fs-683096-woosh.ogg",-17,-.1],["impact/kenney-impact-impactsoft-heavy-001.ogg",-18,.18]]});
sound(4.55,"click","bấm dùng ngay",{db:-18,pan:.1});
sound(6.18,"expand","mặt bung kín màn hình",{db:-14});
sound(6.68,"marker_stroke","gạch chân",{db:-18,dur:.4});
sound(8.85,"wheel","thang trượt tới",{db:-18,pan:.7,pan2:-.15,dur:1.3});
sound(10.1,"drawer","rút ứng dụng khỏi kệ",{db:-17,pan:.2,with:[["action/drawer/2.ogg",-19],["paper_slide",-22,.14]]});
sound(11.8,"stamp","nhãn Artifacts",{db:-17,pan:.15,with:[["impact/kenney-impact-impactsoft-heavy-000.ogg",-20],["ding",-23,.06]]});
sound(12.68,"fall","ứng dụng rơi",{db:-16,pan:.2,pan2:-.2});
sound(13.06,"book_drop","ứng dụng rơi xuống trang sách",{db:-16,pan:-.15,with:[["impact/kenney-impact-impactsoft-heavy-001.ogg",-20]]});
sound(13.98,"page_flip","trò chơi bật dậy",{db:-18,pan:.25});
sound(14.84,"paper_slide","bảng quản lý việc bật dậy",{db:-17,pan:-.25,with:[["pop",-22,.1]]});
sound(16.12,"page_flip","công cụ bật dậy",{db:-18,pan:.25});
sound(18.36,"card_deal","đặt thêm ứng dụng",{db:-18,with:[["paper_slide",-24]]});
sound(18.95,"glide","lướt sang robot",{db:-17,pan:.6,pan2:-.6});
sound(19.1,"wind_up","vặn dây cót",{db:-17,pan:.25,dur:.55,with:[["ratchet",-23]]});
sound(19.72,"robot_motor","robot chạy",{db:-18,pan:0,pan2:-.4,dur:.6,with:[["gears",-24]]});

shot(.6,"Mở đầu bằng mặt, tiêu đề lớn"); shot(1.95,"Robot cắt băng, cửa tiệm Khám phá mở"); shot(4.5,"Đi vào trong, màn hình thật"); shot(6.9,"Mặt bung kín, câu chốt không cần biết code"); shot(8.4,"Kệ thư viện ứng dụng"); shot(11.95,"Sara rút một ứng dụng khỏi kệ"); shot(16.8,"Sách dựng hình, từng món bật dậy"); shot(18.3,"Vy và Khoa đặt thêm món của mình"); shot(20,"Nam vặn dây cót, robot chạy");
/* ===== ứng dụng rơi từ tay xuống trang sách, máy quay đuổi theo ===== */
S=WORLD; const FL=WN(WORLD,0,0,142,138,"web"), trail=el("g",{},WORLD); const F0=12.36, F1=13.0, dst=[CX0+300,CY0+1060];
const flyP=t=>{ const u=cl((t-F0)/(F1-F0)), c0=cam(F0), c1=cam(F1), c=cam(t), o0=[BX+PKW[0]-c0.x,PKW[1]-c0.y], o1=[dst[0]-c1.x,dst[1]-c1.y], e=mj(u); return [c.x+mix(o0[0],o1[0],e)+60*Math.sin(Math.PI*u),c.y+mix(o0[1],o1[1],e)+130*Math.sin(2*Math.PI*u)*(1-u)]; };
WORLD.insertBefore(trail,FL.box); const TR=Array.from({length:20},()=>Ink().s(trail,"M-16 0 L16 1",{w:9,c:K.lime}));
live(0,D,p=>{ const t=p*D, u=cl((t-F0)/(F1-F0)), q=flyP(t); FL.box.setAttribute("display",t<F0||t>F1+.06?"none":"inline"); FL.box.setAttribute("transform",`translate(${f1(q[0])} ${f1(q[1])}) rotate(${f1(5+352*mj(u))}) scale(${f1(1.42)} ${mix(1.42,.3,mj((u-.9)/.1)).toFixed(3)})`); trail.setAttribute("display",t<F0||t>13.6?"none":"inline"); if(t>=F0&&t<13.4) TR.forEach((e,i)=>{ const s=F0+(i+.5)/20*(F1-F0); if(s>t-.06){ e.setAttribute("opacity",0); return; } const a=flyP(s), b=flyP(s+.01); e.setAttribute("opacity",1-cl((t-s-.25)/.25)); e.setAttribute("transform",`translate(${f1(a[0])} ${f1(a[1])}) rotate(${f1(Math.atan2(b[1]-a[1],b[0]-a[0])/RD)})`); }); });


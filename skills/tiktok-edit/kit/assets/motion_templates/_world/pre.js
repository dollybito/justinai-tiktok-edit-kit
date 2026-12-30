/* CẢNH LIỀN CÓ MÁY QUAY (Justin 31/12/2026). Cả đoạn là một thế giới, máy quay đi giữa các trạm, khung người nói đổi hình theo cảnh.
   Nằm trên bộ bút của template draw. File cảnh (workspace/draw/<số>_<tên>.js) dùng thêm:
   say_at("cụm từ","#2")     giây trong đoạn lúc nói cụm đó (lần thứ 2)
   station(x,y,[x0,y0,x1,y1]) một trạm; vẽ vào trong đó bằng S=station(...). Khung bao để ẩn khi ra khỏi hình
   camera([[giây,dài,x,y,phóng,xoay],...])  mốc máy quay; dài 0 = nhảy ngay, chỉ được đặt lúc mặt đang kín màn hình; xoay để trống (Justin 31/12/2026: bỏ nghiêng)
   drift(k)  độ trôi nhẹ lúc máy quay nghỉ: 1 mặc định, 0 đứng hẳn, tối đa 1.5
   face([[giây,dài,{circle:1,x,y,r}],...])  khung người nói: circle{x,y,r} phone{x,y,w} window{x,y,w,h} frame{x,y,w,h} full{} off{}
   headline([[chữ,cỡ,lime 0|1,giây hiện hoặc -1],...],{y,from,to,line:giây gạch chân})  tiêu đề nằm trên mặt khi mặt kín màn hình
   clip("tên",cha,{x,y,w,h})  khung hình của clip khai trong plan (segment.clips)
   dark(từ,tới) nền tối: phụ đề và viền đổi màu ; nocap(từ,tới) giấu phụ đề ; capY(y) chỗ đặt phụ đề
   shot(giây,"ai đang làm gì") khung cho bảng hình ; sound(giây,loại,"mô tả",{pan:-1..1,db,with:[[loại,db]],hero:1,pan2,dur}) */
const SV=S, FXG=(el("rect",{x:0,y:0,width:1080,height:1920,fill:K.bg},SV),el("g",{},SV)), WORLD=el("g",{},FXG);
{ const d=el("defs",{},SV); d.innerHTML=`<pattern id="wdot" width="64" height="64" patternUnits="userSpaceOnUse"><circle cx="32" cy="32" r="3.2" fill="${K.g2}"/></pattern><filter id="wmb" filterUnits="userSpaceOnUse" x="-150" y="-150" width="1380" height="2220" color-interpolation-filters="sRGB"><feGaussianBlur id="wmbs" stdDeviation="0 0" edgeMode="duplicate"/></filter><clipPath id="wface"><path id="wfp" d="M0 0"/></clipPath>`; }
el("rect",{x:-6000,y:-6000,width:24000,height:18000,fill:"url(#wdot)"},WORLD);
const WD={cam:[],face:[],st:[],dark:[],nocap:[],capY:1114,drift:1,shots:[],cues:[],heads:[],clips:[],anchor:[540,655]};
const wn=s=>s.toLowerCase().normalize("NFC").replace(/[^\p{L}\p{N}%]+/gu,""), say_at=(q,k="#1")=>{ const t=q.split(/\s+/).map(wn).filter(Boolean), n=+String(k).replace("#","")||1; let c=0; for(let i=0;i<=WORDS.length-t.length;i++) if(t.every((x,j)=>wn(WORDS[i+j][0])===x)&&++c===n) return WORDS[i][1]; throw Error(`Không có "${q}" trong lời nói của đoạn này`); };
const station=(x,y,box)=>{ const g=el("g",{transform:`translate(${x} ${y})`},WORLD); if(box) WD.st.push([g,x+box[0],y+box[1],x+box[2],y+box[3]]); return g; };
const camera=L=>{ WD.cam.push(...L); WD.cam.sort((a,b)=>a[0]-b[0]); }, face=L=>{ WD.face.push(...L); }, dark=(a,b)=>WD.dark.push([a,b]), nocap=(a,b)=>WD.nocap.push([a,b]), capY=y=>{ WD.capY=y; }, drift=k=>{ WD.drift=k; }, shot=(t,d)=>WD.shots.push([t,d||""]);
const cam=t=>{ let i0=0; WD.cam.forEach((c,i)=>{ if(c[1]===0&&t>=c[0]) i0=i; }); let [,,x,y,z,r=0]=WD.cam[i0], lz=Math.log(z), P=[x,y,lz,r]; for(let i=i0+1;i<WD.cam.length;i++){ const c=WD.cam[i]; if(c[1]===0) break; const e=mj((t-c[0])/c[1]); x+=(c[2]-P[0])*e; y+=(c[3]-P[1])*e; lz+=(Math.log(c[4])-P[2])*e; r+=((c[5]||0)-P[3])*e; P=[c[2],c[3],Math.log(c[4]),c[5]||0]; } z=Math.exp(lz); const k=WD.drift; return {x:x+k*9/z*Math.sin(t*.8),y:y+k*7/z*Math.sin(t*1.0+1),z:z*(1+k*.006*Math.sin(t*.85)),r,i0}; };   // vị trí máy quay lúc t, gọi sau camera()
const sound=(t,type,desc="",o={})=>WD.cues.push({t:+Math.max(0,t).toFixed(3),type,desc,...o});
const headline=(rows,o={})=>{ WD.heads.push([rows,o]); if(!o.cap) nocap(o.from??0,o.to??D); };   // chữ lớn đã nói thay phụ đề; o.cap:1 thì vẫn giữ phụ đề
const clip=(name,p,b)=>{ const c=(window.CLIPS||{})[name]; if(!c) throw Error(`Chưa khai clip "${name}" trong plan`); const e=el("image",{x:b.x,y:b.y,width:b.w,height:b.h,preserveAspectRatio:"xMidYMid slice"},p); WD.clips.push([e,c]); return e; };
const between=(t,L)=>L.some(q=>t>=q[0]&&t<q[1]), seg=(t,a,d=.5)=>mj((t-a)/d), tick=f=>live(0,D,p=>f(p*D));

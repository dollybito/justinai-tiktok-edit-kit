/* Bộ công cụ chung cho mọi template. Dữ liệu vào: window.VARS, window.DUR */
(function(){
  const esc=s=>String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
  const K=window.KIT={
    V:window.VARS||{}, D:window.DUR||3, cues:[],
    // *cụm từ* -> tô lime
    rich:s=>esc(s).replace(/\*([^*]+)\*/g,'<em class="hl">$1</em>'),
    // "dòng 1|dòng 2" -> từng dòng có mặt nạ để trượt lên
    lines:s=>String(s??'').split('|').map(x=>`<span class="line"><span>${K.rich(x.trim())}</span></span>`).join(''),
    $:q=>document.querySelector(q), $$:q=>[...document.querySelectorAll(q)],
    // êm kiểu Apple: vào nhẹ, nửa quãng đầu đi trong 1/4 thời gian, rồi chậm dần rất lâu tới khi dừng. Không bao giờ vượt đích
    smooth:x=>{if(x<=0)return 0;if(x>=1)return 1;let a=0,b=1,u=x;for(let i=0;i<30;i++){u=(a+b)/2;(3*(1-u)*(1-u)*u*.25+3*(1-u)*u*u*.08+u*u*u)<x?a=u:b=u}return 3*u*u-2*u*u*u},
    // cách hiện ra chung của mọi thứ: trôi lên một quãng ngắn và rõ dần
    rise:(tl,el,at=0,o={})=>{if(K.V.open&&at<.5)return; /* mở đầu video: chữ rõ ngay từ khung đầu, không hiện dần (Justin 31/12/2026) */ const st=o.stagger||0;tl.from(el,{y:o.y??56,x:o.x||0,duration:o.dur||.9,stagger:st,ease:K.smooth},at);tl.from(el,{opacity:0,duration:o.fade||.42,stagger:st,ease:'sine.inOut'},at)},
    cue:(t,type,desc)=>K.cues.push({t:+t.toFixed(3),type,desc:desc||''}),
    // Ô pixel xếp theo lưới. map: mảng chuỗi, 1 lime, 2 lime sáng, 3 lime nhạt (cả thiết kế chỉ 3 tông này), 5 là ô viền
    pixels(el,map,size){
      const c=['','var(--c-lime)','var(--c-lime_light)','var(--c-lime_pale)','var(--c-lime)'];
      const out=[];
      map.forEach((row,y)=>[...row].forEach((ch,x)=>{
        if(ch==='.')return; const i=document.createElement('i');
        i.style.cssText=`left:${x*size}px;top:${y*size}px;width:${size}px;height:${size}px;`+(ch==='5'?'border:2px solid var(--c-lime)':`background:${c[+ch]}`);
        el.appendChild(i); out.push(i);
      }));
      el.style.width=Math.max(...map.map(r=>r.length))*size+'px'; el.style.height=map.length*size+'px';
      return out;
    },
    CORNER:['512134','..1321','...415','....12','.....3'],
    BAR:['123'],
    full(){ if(K.V.full){ K.$('#root').classList.add('is-full'); const b=document.createElement('div'); b.className='full-bg'; K.$('#root').prepend(b);
      return [b];} return []; },   // nền kín màn hình: không ô vuông (Justin chốt 22/12/2026, chỉ dùng ô vuông khi được bảo)
    run(build){
      const tl=gsap.timeline({paused:true});
      const bg=K.full();
      if(bg.length&&!K.V.open) tl.from(bg,{opacity:0,duration:.45,ease:'sine.inOut',stagger:{each:.014,from:'end'}},0);
      build(tl);
      if(!K.V.full && K.V.exit!==false){
        tl.to('#stage',{y:-20,opacity:0,duration:.4,ease:'sine.inOut'},Math.max(0,K.D-.4));
      }
      tl.set({}, {}, K.D);
      window.__timelines=window.__timelines||{}; window.__timelines.root=tl; window.__cues=K.cues;
    }
  };
})();

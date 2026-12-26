(function(){
  'use strict';
  const base=/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/;
  const pattern=/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec\?photo=[a-f0-9-]{36}\.(jpeg|png|webp)$/;
  const remote=s=>typeof s==='string'&&pattern.test(s);
  const inline=s=>typeof s==='string'&&/^data:image\/(webp|jpeg|png);base64,[A-Za-z0-9+/=]+$/.test(s);
  const cache=new Map(),pending=new Map(),bound=new WeakMap();
  async function request(url,options){
    const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),60000);
    try{
      const r=await fetch(url,{...options,credentials:'omit',referrerPolicy:'no-referrer',signal:ctl.signal});
      const data=await r.json();
      if(!r.ok||!data.ok)throw Error(data.error||'NETWORK');
      return data;
    }finally{clearTimeout(timer);}
  }
  function remember(url,data){
    cache.set(url,data);
    while(cache.size>12)cache.delete(cache.keys().next().value);
    return data;
  }
  function read(url){
    if(!remote(url))return Promise.reject(Error('URL'));
    if(cache.has(url))return Promise.resolve(cache.get(url));
    if(!pending.has(url))pending.set(url,request(url).then(r=>{
      const data='data:image/'+pattern.exec(url)[1]+';base64,'+r.bytes;
      if(!inline(data))throw Error('READ');
      return remember(url,data);
    }).finally(()=>pending.delete(url)));
    return pending.get(url);
  }
  // Keep large data URLs out of CSS custom properties. Preserve the original bytes.
  const backgroundURLs=new WeakMap();
  function renderBackground(el,data){
    const previous=backgroundURLs.get(el);
    if(previous && previous.data===data) return;
    if(previous){
      URL.revokeObjectURL(previous.url);
      backgroundURLs.delete(el);
    }
    el.classList.toggle('has-photo',!!data);
    if(!data){el.style.removeProperty('--main-photo');return;}
    let src=data;
    if(data.length>500000){
      const comma=data.indexOf(','), binary=atob(data.slice(comma+1));
      const bytes=new Uint8Array(binary.length);
      for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
      src=URL.createObjectURL(new Blob([bytes],{type:data.slice(5,data.indexOf(';'))}));
      backgroundURLs.set(el,{url:src,data:data});
    }
    el.style.setProperty('--main-photo','url("'+src+'")');
  }
  function bind(el,url,background){
    bound.set(el,url);
    function paint(data){
      if(bound.get(el)!==url)return;
      if(background){
        renderBackground(el,data);
      }else if(data){el.src=data;el.hidden=false;}
      else{el.removeAttribute('src');el.hidden=true;}
    }
    if(!remote(url)){paint(inline(url)?url:'');return;}
    if(cache.has(url)){paint(cache.get(url));return;}
    if(el.id!=='slide22')paint('');
    read(url).then(paint).catch(()=>paint(''));
  }
  function images(container){
    container.querySelectorAll('img[data-original]').forEach(el=>bind(el,el.dataset.original));
  }
  function logo(d){
    if(!remote(d.logo))return;
    const slot=document.querySelector('.topbar .logo');
    if(!slot)return;
    const img=new Image();img.alt='';img.style.cssText='width:100%;height:100%;object-fit:contain;border-radius:inherit;background:white';
    slot.replaceChildren(img);bind(img,d.logo);
  }
  async function send(endpoint,key,src){
    if(!base.test(endpoint)||!key)throw Error('AUTH');
    const body={action:'check',key};
    if(src){
      if(src instanceof File){
        if(src.size>8388608)throw Error('SIZE');
        src=await new Promise((resolve,reject)=>{
          const reader=new FileReader();
          reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(src);
        });
      }
      if(!inline(src))throw Error('TYPE');
      const img=new Image();img.src=src;await img.decode();
      body.action='upload';body.mime=src.slice(5,src.indexOf(';'));body.bytes=src.split(',')[1];
    }
    const data=await request(endpoint,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(body)});
    if(!src)return true;
    const url=endpoint+'?photo='+data.photo;
    if(!remote(url))throw Error('URL');
    remember(url,src);
    return url;
  }
  /* 서버(메인 Apps Script)가 사진 업로드 키를 보관하는 프록시 모드 — 브라우저에는 키가 없다. */
  async function sendProxy(upload,src){
    if(typeof upload!=='function'||!src)throw Error('AUTH');
    if(src instanceof File){
      if(src.size>8388608)throw Error('SIZE');
      src=await new Promise((resolve,reject)=>{
        const reader=new FileReader();
        reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(src);
      });
    }
    if(!inline(src))throw Error('TYPE');
    const img=new Image();img.src=src;await img.decode();
    const data=await upload({mime:src.slice(5,src.indexOf(';')),bytes:src.split(',')[1]});
    if(!data||!data.ok)throw Error((data&&data.error)||'NETWORK');
    const url=data.url;
    if(!remote(url))throw Error('URL');
    remember(url,src);
    return url;
  }
  window.Photos={bind,images,logo,remote,inline,send,sendProxy,read,valid:s=>inline(s)||remote(s)};
})();

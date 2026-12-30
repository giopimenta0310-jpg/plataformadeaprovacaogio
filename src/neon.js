import {createInternalNeonAuth} from '@neon/auth';
import {SupabaseAuthAdapter} from '@neon/auth/vanilla';
import {PostgrestClient} from '@supabase/postgrest-js';

const neon = createInternalNeonAuth('https://ep-orange-glade-b6pkhmxi.neonauth.c-2.sa-east-1.aws.neon.tech/neondb/auth', {
  adapter: SupabaseAuthAdapter(), allowAnonymous:true
});
const auth=neon.adapter;
const rest=new PostgrestClient('https://ep-orange-glade-b6pkhmxi.apirest.c-2.sa-east-1.aws.neon.tech/neondb/rest/v1',{
  schema:'gio',fetch:async (url,init)=>{
    const headers=new Headers(init.headers);
    const token=await neon.getJWTToken();
    if(!token)throw Error('Sessão indisponível.');
    headers.set('Authorization','Bearer '+token);
    return fetch(url,{...init,headers,cache:'no-store',referrerPolicy:'no-referrer'});
  }
});
const rpc=(name,args={})=>rest.rpc(name,args);
const cache=new Map();
const waiting=new Map();
const placeholder='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300"><rect width="300" height="300" fill="#452f36"/><text fill="white" x="150" y="150" text-anchor="middle" font-size="14">Prévia indisponível</text></svg>');
async function load(path,token){
  const parts=[];
  for(let i=0;i<100;i++){
    const {data,error}=await rpc('ler_midia',{p_token:token||null,p_nome:path,p_parte:i});
    if(error)throw error;
    if(!data)return placeholder;
    parts.push(Uint8Array.from(atob(data.dados),c=>c.charCodeAt(0)));
    if(!data.mais)return URL.createObjectURL(new Blob(parts,{type:data.tipo}));
  }
  throw Error('Arquivo incompleto');
}
async function hydrate(paths,token,render){
  const queue=[...new Set(paths)].filter(p=>p&&!cache.has(p));
  let dirty=false;
  async function work(){
    while(queue.length){
      const path=queue.shift();
      try{
        if(!waiting.has(path))waiting.set(path,load(path,token));
        cache.set(path,await waiting.get(path));
        dirty=true;
      }catch(e){console.warn('Falha ao carregar prévia.')}
      finally{waiting.delete(path)}
    }
  }
  await Promise.all(Array.from({length:4},work));
  if(dirty)render();
}
async function upload(path,file){
  try{
    if(!file.size||file.size>52428800)throw Error('size');
    const step=512*1024;
    for(let offset=0;offset<file.size;offset+=step){
      const bytes=new Uint8Array(await file.slice(offset,offset+step).arrayBuffer());
      let str='';
      for(let k=0;k<bytes.length;k+=8192)str+=String.fromCharCode(...bytes.subarray(k,k+8192));
      const {error}=await rpc('enviar',{p_nome:path,p_parte:offset/step,p_tipo:file.type,p_base64:btoa(str)});
      if(error)throw error;
    }
    cache.set(path,URL.createObjectURL(file));
    return {error:null};
  }catch(error){return {error}}
}
window.gio={
  auth,rpc,from:table=>rest.from(table),hydrate,preview:path=>cache.get(path)||placeholder,
  storage:{from:()=>({upload})}
};

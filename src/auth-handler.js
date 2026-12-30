import {handleAuthProxyRequest} from '@neon/auth/server';
import {randomBytes} from 'node:crypto';
const origin='https://plataformadeaprovacaogio.vercel.app';
const baseUrl='https://ep-orange-glade-b6pkhmxi.neonauth.c-2.sa-east-1.aws.neon.tech/neondb/auth';
const allowed=new Map([['sign-in/social','POST'],['sign-out','POST'],['token/anonymous','GET'],['get-session','GET'],['token','GET']]);
// No shared cookie cache. The Neon session remains authoritative on each request.
const cookieSecret=randomBytes(48).toString('hex');
export default async function handler(req,res){
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('Referrer-Policy','no-referrer');
  const path=req.query.op;
  if(typeof path!=='string'||allowed.get(path)!==req.method)return res.status(404).end();
  if((req.headers.origin && req.headers.origin!==origin) ||
      (req.method==='POST'&&req.headers.origin!==origin) ||
      (req.headers['sec-fetch-site'] && req.headers['sec-fetch-site']!=='same-origin'))return res.status(403).end();
  const url=new URL('/api/auth/'+path,origin);
  // Cached session JSON omits set-auth-jwt, which the Data API adapter needs.
  if(path==='get-session')url.searchParams.set('disableCookieCache','true');
  const verifier=req.query.neon_auth_session_verifier;
  if(typeof verifier==='string'&&path==='get-session')url.searchParams.set('neon_auth_session_verifier',verifier);
  const headers=new Headers({origin,'content-type':'application/json',cookie:req.headers.cookie||''});
  const options={method:req.method,headers};
  if(req.method==='POST'){
    let body={};
    if(path==='sign-in/social'){
      const redirect=new URL(req.body?.callbackURL||origin,origin);
      if(redirect.origin!==origin)return res.status(400).end();
      body={provider:'google',callbackURL:redirect.href};
    }
    options.body=JSON.stringify(body);
  }
  try{
    const response=await handleAuthProxyRequest({request:new Request(url,options),path,baseUrl,cookieSecret,sessionDataTtl:10,sameSite:'lax'});
    for(const h of ['set-auth-jwt','content-type','location']){
      const value=response.headers.get(h);
      if(value)res.setHeader(h,value);
    }
    const cookies=response.headers.getSetCookie();
    if(cookies.length)res.setHeader('Set-Cookie',cookies);
    res.status(response.status).end(Buffer.from(await response.arrayBuffer()));
  }catch{res.status(502).json({message:'Serviço de login indisponível.'});}
}

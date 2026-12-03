import{cookieHeader,hashPassword,json,originAllowed,PASSWORD_KEY,SESSION_TTL,verifyPassword}from"./_shared.js";

export async function onRequestPost({request,env}){
  let stage="request-validation";
  try{
    if(!originAllowed(request))return json({error:"Invalid request origin."},403);
    if(!env.ENGLISH_HUB_AUTH)return json({error:"Authentication storage is not configured."},503);

    stage="rate-limit-read";
    const ip=request.headers.get("CF-Connecting-IP")||"unknown";
    const rk="login-attempts:"+ip;
    const n=Number(await env.ENGLISH_HUB_AUTH.get(rk)||0);
    if(n>=8)return json({error:"Too many attempts. Please wait 15 minutes and try again."},429);

    stage="request-body";
    let body;
    try{body=await request.json()}catch{return json({error:"Invalid request."},400)}
    const p=typeof body.password==="string"?body.password:"";
    if(!p||p.length>256)return json({error:"Incorrect password."},401);

    stage="password-record-read";
    let stored=await env.ENGLISH_HUB_AUTH.get(PASSWORD_KEY),ok=false;
    if(stored){
      stage="password-verification";
      ok=await verifyPassword(p,stored);
    }else if(env.ADMIN_INITIAL_PASSWORD&&p===env.ADMIN_INITIAL_PASSWORD){
      stage="initial-password-hash";
      stored=await hashPassword(p);
      stage="password-record-write";
      await env.ENGLISH_HUB_AUTH.put(PASSWORD_KEY,stored);
      ok=true;
    }

    if(!ok){
      stage="failed-attempt-write";
      await env.ENGLISH_HUB_AUTH.put(rk,String(n+1),{expirationTtl:900});
      return json({error:"Incorrect password."},401);
    }

    stage="rate-limit-clear";
    await env.ENGLISH_HUB_AUTH.delete(rk);
    stage="session-token-create";
    const bytes=crypto.getRandomValues(new Uint8Array(32));
    const token=btoa(String.fromCharCode(...bytes)).replaceAll("+","-").replaceAll("/","_").replaceAll("=","");
    stage="session-write";
    await env.ENGLISH_HUB_AUTH.put("session:"+token,JSON.stringify({createdAt:Date.now()}),{expirationTtl:SESSION_TTL});
    return json({ok:true},200,{"Set-Cookie":cookieHeader(token),"Cache-Control":"no-store"});
  }catch(error){
    const detail=String(error?.message||error||"Unknown error").slice(0,240);
    const errorType=String(error?.name||"Error").slice(0,80);
    console.error("English Hub login failed at",stage,errorType,detail);
    return json({error:"Login service error.",stage,errorType,detail},500);
  }
}
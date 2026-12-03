export const SESSION_COOKIE="eh_admin_session",SESSION_TTL=43200,PASSWORD_KEY="admin:password-hash:v1",PASSWORD_ITERATIONS=100000;
export function json(data,status=200,extra={}){return Response.json(data,{status,headers:{"Cache-Control":"no-store",...extra}})}
export function getCookie(req,name){for(const x of (req.headers.get("Cookie")||"").split(";")){const p=x.trim(),i=p.indexOf("=");if(i>0&&p.slice(0,i)===name)return p.slice(i+1)}return""}
export function cookieHeader(value,age=SESSION_TTL){return SESSION_COOKIE+"="+value+"; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age="+age}
export function originAllowed(req){const o=req.headers.get("Origin");return !o||new URL(o).host===new URL(req.url).host}
export async function hashPassword(p,salt){
  salt=salt||crypto.getRandomValues(new Uint8Array(16));
  const k=await crypto.subtle.importKey("raw",new TextEncoder().encode(p),"PBKDF2",false,["deriveBits"]);
  const bits=await crypto.subtle.deriveBits({name:"PBKDF2",salt,iterations:PASSWORD_ITERATIONS,hash:"SHA-256"},k,256);
  const b64=x=>btoa(String.fromCharCode(...new Uint8Array(x)));
  return "pbkdf2$"+PASSWORD_ITERATIONS+"$"+b64(salt)+"$"+b64(bits);
}
export async function verifyPassword(p,encoded){
  if(!encoded)return false;
  const [scheme,it,salt64,hash64]=encoded.split("$"),iterations=Number(it);
  if(scheme!=="pbkdf2"||!Number.isInteger(iterations)||iterations<1||iterations>PASSWORD_ITERATIONS||!salt64||!hash64)return false;
  const dec=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0)),salt=dec(salt64),expected=dec(hash64);
  const k=await crypto.subtle.importKey("raw",new TextEncoder().encode(p),"PBKDF2",false,["deriveBits"]);
  const actual=new Uint8Array(await crypto.subtle.deriveBits({name:"PBKDF2",salt,iterations,hash:"SHA-256"},k,256));
  if(actual.length!==expected.length)return false;
  let d=0;for(let i=0;i<actual.length;i++)d|=actual[i]^expected[i];
  return d===0;
}
export async function currentSession(req,env){const token=getCookie(req,SESSION_COOKIE);if(!token)return null;const value=await env.ENGLISH_HUB_AUTH.get("session:"+token);return value?{token,value}:null}
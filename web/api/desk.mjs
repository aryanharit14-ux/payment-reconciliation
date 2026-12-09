import {randomBytes,createHmac,timingSafeEqual} from 'node:crypto';
import bundled from '../private/bundled.mjs';

const assets = {workspace:['private/workspace.html','text/html; charset=utf-8'],
  marketplace:['examples/marketplace_records.csv','text/csv'],
  provider:['examples/settlement_batch_001.csv','text/csv']};
const sessionAge = 3600;
const workspace = '/api/desk?action=workspace';
const cookie = (name,value,age) =>
  '__Host-'+name+'='+value+'; Secure; HttpOnly; Path=/; SameSite=Lax; Max-Age='+age;
function signature(payload, secret) {
  return createHmac('sha256',secret).update(payload).digest('base64url');
}
function authenticated(token,secret) {
  const parts = token?.split('.') ?? [];
  if (parts.length !== 2) return false;
  const [payload,mac] = parts;
  const expected = Buffer.from(signature(payload,secret));
  const supplied = Buffer.from(mac);
  if (supplied.length !== expected.length || !timingSafeEqual(supplied,expected)) return false;
  try { return JSON.parse(Buffer.from(payload,'base64url')).exp > Date.now(); }
  catch { return false; }
}
export default async function handler(req,res) {
  res.setHeader('Cache-Control','private, no-store');
  const cookies = Object.fromEntries((req.headers.cookie || '').split(/; */).map(pair => pair.split('=')));
  const {GOOGLE_CLIENT_ID:id,GOOGLE_CLIENT_SECRET:clientSecret,SESSION_SECRET:secret,SITE_ORIGIN:origin} = process.env;
  if (!id || !clientSecret || !secret || secret.length < 32 || !origin)
    return res.status(503).send('Google sign-in is awaiting site configuration.');
  const url = new URL(req.url,origin);
  const action = url.searchParams.get('action');
  const redirect = path => res.redirect(303,path);
  const callback = new URL('/api/desk?action=callback',origin).href;
  if (action === 'logout' && req.method === 'POST') {
    const requestOrigin = req.headers.origin;
    // Some browser form submissions omit the origin or serialize it as "null".
    const sameOrigin = requestOrigin && requestOrigin !== 'null'
      ? requestOrigin === new URL(origin).origin
      : req.headers['sec-fetch-site'] === 'same-origin';
    if (!sameOrigin) return res.status(403).end();
    res.setHeader('Set-Cookie',cookie('session','',0));
    return redirect('/');
  }
  if (req.method !== 'GET') return res.status(405).end();
  if (action === 'login') {
    if (authenticated(cookies['__Host-session'],secret)) return redirect(workspace);
    const state = randomBytes(32).toString('base64url');
    res.setHeader('Set-Cookie',cookie('oauth',state,600));
    const params = new URLSearchParams({client_id:id,redirect_uri:callback,state,
      response_type:'code',scope:'openid email',prompt:'select_account'});
    return redirect('https://accounts.google.com/o/oauth2/v2/auth?'+params);
  }
  if (action === 'callback') {
    const state = cookies['__Host-oauth'];
    res.setHeader('Set-Cookie',cookie('oauth','',0));
    if (!state || state !== url.searchParams.get('state')) return res.status(400).send('Sign-in expired. Return to the home page and try again.');
    const code = url.searchParams.get('code');
    if (!code) return redirect('/');
    try {
      const exchanged = await fetch('https://oauth2.googleapis.com/token',{method:'POST',
        body:new URLSearchParams({code,client_id:id,client_secret:clientSecret,redirect_uri:callback,grant_type:'authorization_code'})});
      if (!exchanged.ok) return res.status(401).send('Google sign-in failed. Please start again.');
      const {access_token} = await exchanged.json();
      const profile = await fetch('https://openidconnect.googleapis.com/v1/userinfo',{
        headers:{Authorization:'Bearer '+access_token}});
      if (!profile.ok) return res.status(401).send('Google could not verify your account.');
      const user = await profile.json();
      if (!user.sub || user.email_verified !== true) return res.status(403).send('A verified Google account is required.');
      const payload = Buffer.from(JSON.stringify({sub:user.sub,exp:Date.now()+sessionAge*1000})).toString('base64url');
      res.setHeader('Set-Cookie',[cookie('oauth','',0),cookie('session',payload+'.'+signature(payload,secret),sessionAge)]);
      return redirect(workspace);
    } catch { return res.status(502).send('Google sign-in is temporarily unavailable.'); }
  }
  if (!Object.hasOwn(assets,action)) return res.status(404).end();
  if (!authenticated(cookies['__Host-session'],secret))
    return action === 'workspace' ? redirect('/signin.html') : res.status(401).end();
  const [file,type] = assets[action];
  res.setHeader('Content-Type',type);
  if (type === 'text/csv') res.setHeader('Content-Disposition','attachment; filename="'+file.split('/').pop()+'"');
  return res.end(bundled[file]);
}

import test from 'node:test';
import assert from 'node:assert/strict';

import desk from '../web/api/desk.mjs';

test('Google callback, protected workspace, case options and sign-out', async t => {

  const origin = 'https://desk.example';
  Object.assign(process.env,{SITE_ORIGIN:origin,GOOGLE_CLIENT_ID:'client',GOOGLE_CLIENT_SECRET:'secret',SESSION_SECRET:'s'.repeat(32)});
  async function request(action, cookie='', method='GET', headers={origin}) {
    const res = {code:200,headers:{},setHeader(k,v){this.headers[k]=v;},
      status(code){this.code=code;return this;},send(body){this.body=body;},
      end(body){this.body=body;},redirect(code,path){this.code=code;this.location=path;}};
    await desk({method,url:'/api/desk?action='+action,headers:{cookie,...headers}},res);
    return res;
  }
  assert.equal((await request('workspace')).location,'/signin.html');
  assert.equal((await request('provider')).code,401);
  assert.equal((await request('workspace','__Host-session=fake.token')).location,'/signin.html');
  assert.equal((await request('callback&state=bad&code=test')).code,400);
  const login=await request('login');
  const state=new URL(login.location).searchParams.get('state');
  t.mock.method(globalThis,'fetch', async url=>Response.json(url.endsWith('/token') ?
    {access_token:'test'} : {sub:'account',email_verified:true}));
  const callback=await request('callback&code=test&state='+state,'__Host-oauth='+state);
  assert.equal(callback.location,'/api/desk?action=workspace');
  const cookie=callback.headers['Set-Cookie'][1];
  assert.match(cookie,/HttpOnly/);
  const session=cookie.split(';')[0];
  const workspace=await request('workspace',session);
  assert.equal(workspace.code,200);
  for(const kind of ['Fee mismatch','Amount mismatch','Missing settlement','Clean settlement'])
    assert.ok(workspace.body.toString().includes(kind));
  assert.equal((await request('marketplace',session)).code,200);
  for (const headers of [{origin}, {origin:'null','sec-fetch-site':'same-origin'}]) {
    const logout = await request('logout',session,'POST',headers);
    assert.equal(logout.code,303);
    assert.equal(logout.location,'/');
    assert.match(logout.headers['Set-Cookie'],/Max-Age=0/);
  }
  assert.equal((await request('logout',session,'POST',{origin:'null','sec-fetch-site':'cross-site'})).code,403);
});

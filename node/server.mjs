// A tiny site with a login, showing how a site signs who its signed-in user is for the
// Assistant. Node 18+, no dependencies: `node node/server.mjs` (reads ../.env).
import { createServer } from 'node:http';
import { createHmac, randomUUID } from 'node:crypto';
import { env, users, page } from './shared.mjs';

const PORT = Number(process.env.PORT || 3001);

// ---------------------------------------------------------------------------------------
// The part that matters: a JWT (HS256) signed with the key from the dashboard.
// Any JWT library does the same, e.g. jwt.sign(claims, secret, { algorithm: 'HS256' }).
// ---------------------------------------------------------------------------------------
const base64url = (data) => Buffer.from(data).toString('base64url');

function signAssistantToken(user, origin) {
  const now = Math.floor(Date.now() / 1000);
  const claims = {
    v: 1,
    iss: origin,             // your site
    aud: env.PROPERTY_ID,    // the property the widget belongs to
    sub: String(user.id),    // your own, stable id for this customer
    email: user.email,       // optional
    platform: 'custom',
    iat: now,
    exp: now + 600,          // 10 minutes; the app refuses more than 1 hour
    jti: randomUUID(),
  };
  const unsigned = `${base64url(JSON.stringify({ alg: 'HS256', typ: 'JWT' }))}.${base64url(JSON.stringify(claims))}`;
  const signature = createHmac('sha256', env.IDENTITY_SECRET).update(unsigned).digest('base64url');

  return `${unsigned}.${signature}`;
}
// ---------------------------------------------------------------------------------------

const sessions = new Map(); // session id -> user

function currentUser(req) {
  const sid = /(?:^|;\s*)sid=([^;]+)/.exec(req.headers.cookie || '')?.[1];
  return sid ? sessions.get(sid) : undefined;
}

createServer((req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);
  const user = currentUser(req);

  // The endpoint the widget calls through verassistConfig.identity.getToken(). Same origin
  // only (no CORS headers), so another site cannot read a token with your user's cookie.
  if (req.method === 'GET' && url.pathname === '/assistant-token') {
    if (!user) {
      res.writeHead(401, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
      return res.end('{"error":"not signed in"}');
    }
    res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store, private' });
    return res.end(JSON.stringify({ token: signAssistantToken(user, url.origin), expires_in: 600 }));
  }

  if (req.method === 'POST' && url.pathname === '/login') {
    const chosen = users.find((u) => u.login === url.searchParams.get('user'));
    const sid = randomUUID();
    if (chosen) sessions.set(sid, chosen);
    res.writeHead(303, { Location: '/', 'Set-Cookie': `sid=${sid}; HttpOnly; SameSite=Lax; Path=/` });
    return res.end();
  }

  if (req.method === 'POST' && url.pathname === '/logout') {
    res.writeHead(303, { Location: '/', 'Set-Cookie': 'sid=; Max-Age=0; Path=/' });
    return res.end();
  }

  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
  res.end(page('Node', user));
}).listen(PORT, () => console.log(`Node demo on http://localhost:${PORT}`));

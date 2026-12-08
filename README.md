# Signed-in customers for the Assistant: how your site signs them

Before the Assistant helps a customer with their own orders or account, the customer has to be known for sure. The customer typing "I am kim@example.com" in the chat is not enough. Your site already knows who is signed in, so your site tells the Assistant, in a token signed with a key that only your server and our app know.

This repo shows that in three small sites with a login: **Node**, **PHP** and **Python**. None needs a dependency. The part that matters is about 20 lines in each. Copy what you need: the code is under the MIT licence.

WordPress and WooCommerce don't need any of this: the plugin `vallonic/dotassist-wordpress-plugin` does it. Shopify and Shopware have their own built-in way.

## How it works

1. You get a **key** in the dashboard. It stays on your server and never goes in a page.
2. For a signed-in user, your page sets `verassistConfig.identity.getToken`, a function that returns a promise of a token (or `null`). See [`shared/identity.html`](shared/identity.html).
3. When the Assistant needs to know who the customer is, the widget calls `getToken()`. The function calls an endpoint on **your own** site (here `/assistant-token`). The user's login cookie goes along, and the endpoint answers with a freshly signed token.
4. Our app checks the token. When it holds, the Assistant may look up that customer's data. When it does not, nothing is looked up.

Fetch the token through an endpoint rather than printing it in the page. A token in the HTML ends up in caches and is stale once the page has been open for 10 minutes.

## The token

A JWT, signed with **HS256** (HMAC-SHA256) and your key:

| Claim | Required | Value |
|---|---|---|
| `aud` | yes | the property ID (Widget → Installation in the dashboard, the ID at the end of the code) |
| `sub` | yes | your own id for this customer, stable for as long as the account exists (not the email address) |
| `iat` | yes | issued at, in seconds |
| `exp` | yes | expires, at most 1 hour after `iat`; 10 minutes is enough |
| `iss` | advised | your site, e.g. `https://shop.example.com/` |
| `email` | no | the account's email address |
| `jti` | advised | a random id per token, so a token is used once |
| `v`, `platform` | no | `1` and `custom` |

The signature is made like this (Node; the PHP and Python versions are in the demos):

```js
const unsigned = base64url(JSON.stringify({ alg: 'HS256', typ: 'JWT' })) + '.' + base64url(JSON.stringify(claims));
const token = unsigned + '.' + createHmac('sha256', key).update(unsigned).digest('base64url');
```

Any JWT library does the same, e.g. `jwt.sign(claims, key, { algorithm: 'HS256' })`.

[`verify.py`](verify.py) checks a token the way our app does. A token is refused when:

- the alg is not HS256;
- the signature does not match;
- `aud` is not the property;
- `sub` is empty;
- it has expired;
- `iat` is in the future;
- it is valid for longer than 1 hour.

## Try it

```bash
cp .env.example .env          # PROPERTY_ID and IDENTITY_SECRET; the example values work for the demo
node node/server.mjs          # http://localhost:3001
php -S localhost:3002 php/index.php
python3 python/app.py         # http://localhost:3003
```

Sign in as Kim or Sam, then in the browser console:

```js
verassistConfig.identity.getToken().then(console.log)
```

and check the token with `python3 verify.py <token>`. `./test.sh` runs all three demos and checks them: no token while signed out, a token `verify.py` accepts once signed in, none again after signing out.

## Rules for your own site

- The key belongs on the server. Never put it in JavaScript, an app bundle or a page.
- The token endpoint answers only for the signed-in user. Use no CORS headers, so another site cannot fetch a token with your user's cookie.
- Send `Cache-Control: no-store` on the token endpoint.
- `sub` is your customer's id, the same one the orders in your shop carry. The Assistant looks orders up by `sub`, never by an email address.
- Key leaked? Make a new one in the dashboard. Tokens signed with the old key stop working at once.

## Status

The widget reads `getToken()` and the app checks the token as described here, from the app's next release. A customer signed in this way then shows in the dashboard with a seal. Looking up orders for a site built by hand is not there yet: for now that works through the WordPress plugin.

Found a security problem? Report it privately under Security → Report a vulnerability, not in an issue.

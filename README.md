# Demo: VERAssist on WordPress + WooCommerce

A local WordPress shop with the plugin from [`vallonic/dotassist-wordpress-plugin`](https://github.com/vallonic/dotassist-wordpress-plugin) mounted, for trying the widget and the token for signed-in customers. Private for now.

## Start

```bash
git clone git@github.com:vallonic/dotassist-wordpress-plugin.git
git clone git@github.com:vallonic/dotassist-wordpress-demo.git
cd dotassist-wordpress-demo
bin/setup.sh            # makes .env from .env.example on the first run
```

Then set `PROPERTY_ID` in `.env`. Take it from Widget → Installation in the dashboard: the ID at the end of the code. Run `bin/setup.sh` again. The site runs at http://localhost:8088. Logins: `admin`/`admin` (admin) and `klant`/`klant` (WooCommerce customer).

By default the widget comes from the local app (`ASSISTANT_APP_URL=https://localhost`). Point it at production with `https://app.verassist.ai`.

## Trying the token for signed-in customers

1. Sign in as `klant` and open the shop.
2. In the browser console:

   ```js
   fetch(verassistConfig.identity.url, { headers: { 'X-WP-Nonce': verassistConfig.identity.nonce } })
     .then(r => r.json()).then(console.log)
   ```

   This returns `{ token, expires_in }`. Signed out, `verassistConfig.identity` does not exist and the route answers 401.
3. `bin/token.sh` prints a token for `klant` from the command line, along with the claims checked against the key from `.env`.

The token format is in the plugin's README.

## Other

- `bin/wp …` runs WP-CLI against the demo, for example `bin/wp option get vallonic_assistant_settings`.
- `docker compose down -v` removes the demo completely.

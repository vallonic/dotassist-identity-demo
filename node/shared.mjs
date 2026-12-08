// Demo scaffolding: .env, the two users and the page. Nothing here is needed in a real site.
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (file) => readFileSync(join(root, 'shared', file), 'utf8');
const envFile = existsSync(join(root, '.env')) ? join(root, '.env') : join(root, '.env.example');

export const env = Object.fromEntries(
  readFileSync(envFile, 'utf8')
    .split('\n')
    .filter((line) => /^[A-Z_]+=/.test(line))
    .map((line) => [line.slice(0, line.indexOf('=')), line.slice(line.indexOf('=') + 1).trim()]),
);

export const users = JSON.parse(read('users.json'));

const escape = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

export function page(implementation, user) {
  const account = user
    ? read('account-in.html').replace('{{NAME}}', escape(user.name)).replace('{{ID}}', escape(user.id))
    : read('account-out.html');

  return read('page.html')
    .replaceAll('{{IMPLEMENTATION}}', implementation)
    .replace('{{IDENTITY}}', user ? read('identity.html') : '')
    .replace('{{WIDGET}}', read('widget.html').replace('{{APP_URL}}', env.ASSISTANT_APP_URL).replace('{{PROPERTY_ID}}', env.PROPERTY_ID))
    .replace('{{ACCOUNT}}', account);
}

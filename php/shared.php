<?php
// Demo scaffolding: .env, the two users and the page. Nothing here is needed in a real site.

function env(string $key): string
{
    static $values = null;

    if ($values === null) {
        $root = dirname(__DIR__);
        $file = file_exists("$root/.env") ? "$root/.env" : "$root/.env.example";
        $values = [];

        foreach (file($file, FILE_IGNORE_NEW_LINES) as $line) {
            if (preg_match('/^([A-Z_]+)=(.*)$/', $line, $m)) {
                $values[$m[1]] = trim($m[2]);
            }
        }
    }

    return $values[$key] ?? '';
}

function shared(string $file): string
{
    return file_get_contents(dirname(__DIR__) . '/shared/' . $file);
}

function findUser(string $login): ?array
{
    foreach (json_decode(shared('users.json'), true) as $user) {
        if ($user['login'] === $login) {
            return $user;
        }
    }

    return null;
}

function page(string $implementation, ?array $user): string
{
    $e = fn ($s) => htmlspecialchars((string) $s, ENT_QUOTES);
    $account = $user
        ? str_replace(['{{NAME}}', '{{ID}}'], [$e($user['name']), $e($user['id'])], shared('account-in.html'))
        : shared('account-out.html');
    $widget = str_replace(['{{APP_URL}}', '{{PROPERTY_ID}}'], [env('ASSISTANT_APP_URL'), env('PROPERTY_ID')], shared('widget.html'));

    return str_replace(
        ['{{IMPLEMENTATION}}', '{{IDENTITY}}', '{{WIDGET}}', '{{ACCOUNT}}'],
        [$implementation, $user ? shared('identity.html') : '', $widget, $account],
        shared('page.html')
    );
}

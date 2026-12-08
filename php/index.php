<?php
// A tiny site with a login, showing how a site signs who its signed-in user is for the
// Assistant. PHP 7.4+, no dependencies: `php -S localhost:3002 php/index.php` (reads ../.env).

require __DIR__ . '/shared.php';

// ---------------------------------------------------------------------------------------
// The part that matters: a JWT (HS256) signed with the key from the dashboard.
// Any JWT library does the same, e.g. Firebase\JWT\JWT::encode($claims, $secret, 'HS256').
// ---------------------------------------------------------------------------------------
function base64url(string $data): string
{
    return rtrim(strtr(base64_encode($data), '+/', '-_'), '=');
}

function signAssistantToken(array $user, string $origin): string
{
    $now = time();
    $claims = [
        'v' => 1,
        'iss' => $origin,                   // your site
        'aud' => env('PROPERTY_ID'),        // the property the widget belongs to
        'sub' => (string) $user['id'],      // your own, stable id for this customer
        'email' => $user['email'],          // optional
        'platform' => 'custom',
        'iat' => $now,
        'exp' => $now + 600,                // 10 minutes; the app refuses more than 1 hour
        'jti' => bin2hex(random_bytes(16)),
    ];
    $unsigned = base64url(json_encode(['alg' => 'HS256', 'typ' => 'JWT'])) . '.' . base64url(json_encode($claims));

    return $unsigned . '.' . base64url(hash_hmac('sha256', $unsigned, env('IDENTITY_SECRET'), true));
}
// ---------------------------------------------------------------------------------------

session_start(['cookie_httponly' => true, 'cookie_samesite' => 'Lax']);

$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$method = $_SERVER['REQUEST_METHOD'];
$user = $_SESSION['user'] ?? null;

// The endpoint the widget calls through verassistConfig.identity.getToken(). Same origin
// only (no CORS headers), so another site cannot read a token with your user's cookie.
if ($method === 'GET' && $path === '/assistant-token') {
    header('Content-Type: application/json');
    header('Cache-Control: no-store, private');

    if (! $user) {
        http_response_code(401);
        exit('{"error":"not signed in"}');
    }

    $origin = 'http://' . $_SERVER['HTTP_HOST'];
    exit(json_encode(['token' => signAssistantToken($user, $origin), 'expires_in' => 600]));
}

if ($method === 'POST' && $path === '/login') {
    session_regenerate_id(true);
    $_SESSION['user'] = findUser($_GET['user'] ?? '');
    header('Location: /', true, 303);
    exit;
}

if ($method === 'POST' && $path === '/logout') {
    $_SESSION = [];
    session_destroy();
    header('Location: /', true, 303);
    exit;
}

echo page('PHP', $user);

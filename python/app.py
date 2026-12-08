"""A tiny site with a login, showing how a site signs who its signed-in user is for the
Assistant. Python 3.8+, standard library only: `python3 python/app.py` (reads ../.env)."""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from shared import env, find_user, page

PORT = int(os.environ.get("PORT", "3003"))


# ---------------------------------------------------------------------------------------
# The part that matters: a JWT (HS256) signed with the key from the dashboard.
# Any JWT library does the same, e.g. jwt.encode(claims, secret, algorithm="HS256") (PyJWT).
# ---------------------------------------------------------------------------------------
def base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def sign_assistant_token(user: dict, origin: str) -> str:
    now = int(time.time())
    claims = {
        "v": 1,
        "iss": origin,                 # your site
        "aud": env("PROPERTY_ID"),     # the property the widget belongs to
        "sub": str(user["id"]),        # your own, stable id for this customer
        "email": user["email"],        # optional
        "platform": "custom",
        "iat": now,
        "exp": now + 600,              # 10 minutes; the app refuses more than 1 hour
        "jti": secrets.token_hex(16),
    }
    unsigned = base64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()) + "." + base64url(json.dumps(claims).encode())
    signature = hmac.new(env("IDENTITY_SECRET").encode(), unsigned.encode(), hashlib.sha256).digest()

    return unsigned + "." + base64url(signature)
# ---------------------------------------------------------------------------------------


sessions = {}  # session id -> user


class Handler(BaseHTTPRequestHandler):
    def current_user(self):
        cookie = SimpleCookie(self.headers.get("Cookie", ""))
        return sessions.get(cookie["sid"].value) if "sid" in cookie else None

    def send(self, status, body=b"", headers=None):
        self.send_response(status)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        user = self.current_user()

        # The endpoint the widget calls through verassistConfig.identity.getToken(). Same origin
        # only (no CORS headers), so another site cannot read a token with your user's cookie.
        if url.path == "/assistant-token":
            headers = {"Content-Type": "application/json", "Cache-Control": "no-store, private"}
            if not user:
                return self.send(401, b'{"error":"not signed in"}', headers)
            token = sign_assistant_token(user, "http://" + self.headers["Host"])
            return self.send(200, json.dumps({"token": token, "expires_in": 600}).encode(), headers)

        self.send(200, page("Python", user).encode(), {"Content-Type": "text/html; charset=utf-8"})

    def do_POST(self):
        url = urlparse(self.path)

        if url.path == "/login":
            sid = secrets.token_urlsafe(24)
            user = find_user(parse_qs(url.query).get("user", [""])[0])
            if user:
                sessions[sid] = user
            return self.send(303, headers={"Location": "/", "Set-Cookie": f"sid={sid}; HttpOnly; SameSite=Lax; Path=/"})

        if url.path == "/logout":
            return self.send(303, headers={"Location": "/", "Set-Cookie": "sid=; Max-Age=0; Path=/"})

        self.send(404)


if __name__ == "__main__":
    print(f"Python demo on http://localhost:{PORT}")
    ThreadingHTTPServer(("localhost", PORT), Handler).serve_forever()

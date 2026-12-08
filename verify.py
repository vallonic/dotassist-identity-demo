"""Checks a token the way the app does before the Assistant trusts it.

    python3 verify.py <token>

Reads PROPERTY_ID and IDENTITY_SECRET from .env (or .env.example). Exits 0 and prints the
claims when the token holds, 1 with the reason when it does not. Standard library only.
"""

import base64
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAX_LIFETIME = 3600  # seconds between iat and exp
CLOCK_SKEW = 60      # seconds a clock may run ahead


def env():
    file = ROOT / ".env" if (ROOT / ".env").exists() else ROOT / ".env.example"
    return dict(line.split("=", 1) for line in file.read_text().splitlines() if "=" in line and not line.startswith("#"))


def unbase64url(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def verify(token: str, secret: str, property_id: str, now: int) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("not a JWT: expected three parts")

    header = json.loads(unbase64url(parts[0]))
    if header.get("alg") != "HS256":
        raise ValueError(f"alg must be HS256, got {header.get('alg')!r}")

    expected = hmac.new(secret.encode(), f"{parts[0]}.{parts[1]}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, unbase64url(parts[2])):
        raise ValueError("signature does not match: wrong key, or the token was changed")

    claims = json.loads(unbase64url(parts[1]))
    for name in ("aud", "sub", "iat", "exp"):
        if name not in claims:
            raise ValueError(f"claim {name!r} is missing")
    if claims["aud"] != property_id:
        raise ValueError("aud is not this property")
    if not str(claims["sub"]).strip():
        raise ValueError("sub is empty")
    if claims["exp"] < now:
        raise ValueError("expired")
    if claims["iat"] > now + CLOCK_SKEW:
        raise ValueError("issued in the future: check the server clock")
    if claims["exp"] - claims["iat"] > MAX_LIFETIME:
        raise ValueError("valid for more than 1 hour")

    return claims


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    values = env()
    try:
        claims = verify(sys.argv[1].strip(), values["IDENTITY_SECRET"].strip(), values["PROPERTY_ID"].strip(), int(time.time()))
    except (ValueError, KeyError, json.JSONDecodeError) as error:
        print(f"Refused: {error}")
        sys.exit(1)
    print("Valid.")
    print(json.dumps(claims, indent=2))

"""Demo scaffolding: .env, the two users and the page. Nothing here is needed in a real site."""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_values = None


def env(key: str) -> str:
    global _values
    if _values is None:
        file = ROOT / ".env" if (ROOT / ".env").exists() else ROOT / ".env.example"
        _values = {}
        for line in file.read_text().splitlines():
            match = re.match(r"^([A-Z_]+)=(.*)$", line)
            if match:
                _values[match[1]] = match[2].strip()
    return _values.get(key, "")


def shared(file: str) -> str:
    return (ROOT / "shared" / file).read_text()


def find_user(login: str):
    return next((u for u in json.loads(shared("users.json")) if u["login"] == login), None)


def page(implementation: str, user) -> str:
    if user:
        account = shared("account-in.html").replace("{{NAME}}", html.escape(user["name"])).replace("{{ID}}", html.escape(str(user["id"])))
    else:
        account = shared("account-out.html")
    widget = shared("widget.html").replace("{{APP_URL}}", env("ASSISTANT_APP_URL")).replace("{{PROPERTY_ID}}", env("PROPERTY_ID"))

    return (
        shared("page.html")
        .replace("{{IMPLEMENTATION}}", implementation)
        .replace("{{IDENTITY}}", shared("identity.html") if user else "")
        .replace("{{WIDGET}}", widget)
        .replace("{{ACCOUNT}}", account)
    )

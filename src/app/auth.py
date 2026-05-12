from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import requests


def build_authorize_url(client_id: str) -> str:
    return (
        "https://www.strava.com/oauth/authorize"
        f"?client_id={client_id}"
        "&response_type=code"
        "&redirect_uri=http://localhost"
        "&scope=activity:write,activity:read_all"
        "&approval_prompt=force"
    )


def extract_code_from_input(text: str) -> str:
    raw = (text or "").strip()
    if not raw:
        return ""
    if "://" not in raw and "code=" not in raw:
        return raw

    parsed = urlparse(raw)
    query = parse_qs(parsed.query)
    code = query.get("code", [""])[0].strip()
    if code:
        return code
    if "code=" in raw:
        return raw.split("code=", 1)[1].split("&", 1)[0].strip()
    return ""


def exchange_code_for_tokens(client_id: str, client_secret: str, code: str, timeout_sec: int = 60) -> dict:
    resp = requests.post(
        "https://www.strava.com/oauth/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
        },
        timeout=timeout_sec,
    )
    payload = resp.json() if resp.content else {}
    if resp.status_code != 200:
        raise RuntimeError(f"token exchange failed: {payload}")
    return payload

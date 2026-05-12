from __future__ import annotations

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

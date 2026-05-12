from __future__ import annotations

import time
from pathlib import Path

import requests

DATA_TYPE_MAP = {
    ".fit": "fit",
    ".gpx": "gpx",
    ".tcx": "tcx",
}


class StravaClient:
    def __init__(
        self,
        access_token: str,
        timeout_sec: int = 60,
        retry_times: int = 3,
        backoff_sec: int = 2,
        poll_interval_sec: int = 2,
        poll_timeout_sec: int = 120,
        client_id: str = "",
        client_secret: str = "",
        refresh_token: str = "",
        expires_at: int = 0,
    ):
        self.access_token = access_token
        self.timeout_sec = timeout_sec
        self.retry_times = retry_times
        self.backoff_sec = backoff_sec
        self.poll_interval_sec = poll_interval_sec
        self.poll_timeout_sec = poll_timeout_sec
        self.client_id = client_id
        self.client_secret = client_secret
        self.refresh_token = refresh_token
        self.expires_at = expires_at

    def _is_expiring(self) -> bool:
        if not self.access_token:
            return True
        if not self.expires_at:
            return False
        return int(time.time()) >= (self.expires_at - 300)

    def _refresh_access_token(self) -> tuple[bool, str]:
        if not (self.client_id and self.client_secret and self.refresh_token):
            return False, "missing refresh-token credentials"

        try:
            resp = requests.post(
                "https://www.strava.com/oauth/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                },
                timeout=self.timeout_sec,
            )
            payload = resp.json()
            if resp.status_code != 200:
                return False, str(payload)
        except requests.RequestException as exc:
            return False, str(exc)

        self.access_token = payload.get("access_token", self.access_token)
        self.refresh_token = payload.get("refresh_token", self.refresh_token)
        self.expires_at = int(payload.get("expires_at", self.expires_at or 0))
        return True, "refreshed"

    def _ensure_token(self) -> tuple[bool, str]:
        if not self._is_expiring():
            return True, "token-ok"
        return self._refresh_access_token()

    def _poll_upload_result(self, upload_id: str) -> tuple[bool, str]:
        deadline = time.time() + self.poll_timeout_sec
        while time.time() < deadline:
            resp = requests.get(
                f"https://www.strava.com/api/v3/uploads/{upload_id}",
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=self.timeout_sec,
            )
            payload = resp.json() if resp.content else {}
            if resp.status_code != 200:
                return False, str(payload)

            status_raw = payload.get("status", "")
            status = str(status_raw).lower()
            error_raw = payload.get("error")
            error = error_raw if isinstance(error_raw, str) else ""
            activity_id = payload.get("activity_id")

            if "ready" in status:
                if activity_id:
                    return True, str(activity_id)
                time.sleep(self.poll_interval_sec)
                continue
            if error:
                if "duplicate" in error.lower():
                    return True, "duplicate"
                return False, error
            time.sleep(self.poll_interval_sec)
        return False, f"poll timeout (last_status={status_raw!r}, upload_id={upload_id})"

    def doctor_check(self) -> tuple[bool, str]:
        ok, msg = self._ensure_token()
        if not ok:
            return False, f"token check failed: {msg}"
        try:
            resp = requests.get(
                "https://www.strava.com/api/v3/athlete",
                headers={"Authorization": f"Bearer {self.access_token}"},
                timeout=self.timeout_sec,
            )
            if resp.status_code == 200:
                return True, "strava api reachable"
            return False, f"strava api error: {resp.status_code} {resp.text}"
        except requests.RequestException as exc:
            return False, f"strava api connection error: {exc}"

    def upload(self, path: Path) -> tuple[bool, str]:
        ext = path.suffix.lower()
        data_type = DATA_TYPE_MAP.get(ext)
        if not data_type:
            return False, f"unsupported file type: {ext}"

        token_ok, token_msg = self._ensure_token()
        if not token_ok:
            return False, f"token refresh failed: {token_msg}"

        for attempt in range(1, self.retry_times + 1):
            try:
                with path.open("rb") as f:
                    resp = requests.post(
                        "https://www.strava.com/api/v3/uploads",
                        headers={"Authorization": f"Bearer {self.access_token}"},
                        files={"file": (path.name, f, "application/octet-stream")},
                        data={"data_type": data_type},
                        timeout=self.timeout_sec,
                    )

                try:
                    payload = resp.json()
                except Exception:
                    payload = {"raw": resp.text}

                if resp.status_code == 201:
                    upload_id = str(payload.get("id") or "")
                    if not upload_id:
                        return True, "created"
                    return self._poll_upload_result(upload_id)

                msg = str(payload)
                if "duplicate" in msg.lower():
                    return True, "duplicate"

                if resp.status_code in {401} and attempt < self.retry_times:
                    refreshed, _ = self._refresh_access_token()
                    if refreshed:
                        continue

                if resp.status_code in {429, 500, 502, 503, 504} and attempt < self.retry_times:
                    time.sleep(self.backoff_sec * attempt)
                    continue

                return False, msg
            except requests.RequestException as exc:
                if attempt >= self.retry_times:
                    return False, str(exc)
                time.sleep(self.backoff_sec * attempt)

        return False, "upload failed"

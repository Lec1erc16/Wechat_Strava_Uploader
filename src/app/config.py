from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


SUPPORTED_EXTENSIONS = (".fit", ".gpx", ".tcx")


@dataclass
class AppConfig:
    wechat_folder: Path
    strava_access_token: str
    strava_client_id: str
    strava_client_secret: str
    strava_refresh_token: str
    strava_expires_at: int
    scan_existing: bool
    log_level: str
    state_db: Path
    upload_timeout_sec: int
    upload_retry_times: int
    upload_retry_backoff_sec: int
    upload_poll_interval_sec: int
    upload_poll_timeout_sec: int
    watch_stable_checks: int
    watch_stable_interval_sec: float


class ConfigError(ValueError):
    pass


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def load_config(env_file: str = ".env") -> AppConfig:
    load_dotenv(env_file, override=True)

    wechat_folder_raw = os.getenv("WECHAT_FOLDER", "").strip()
    strava_access_token = os.getenv("STRAVA_ACCESS_TOKEN", "").strip()
    strava_client_id = os.getenv("STRAVA_CLIENT_ID", "").strip()
    strava_client_secret = os.getenv("STRAVA_CLIENT_SECRET", "").strip()
    strava_refresh_token = os.getenv("STRAVA_REFRESH_TOKEN", "").strip()
    strava_expires_at = int(os.getenv("STRAVA_EXPIRES_AT", "0"))

    if not wechat_folder_raw:
        raise ConfigError("Missing WECHAT_FOLDER in .env")
    if not strava_access_token and not (strava_client_id and strava_client_secret and strava_refresh_token):
        raise ConfigError(
            "Missing Strava auth in .env: provide STRAVA_ACCESS_TOKEN or STRAVA_CLIENT_ID/STRAVA_CLIENT_SECRET/STRAVA_REFRESH_TOKEN"
        )

    wechat_folder = Path(wechat_folder_raw).expanduser()
    if not wechat_folder.exists() or not wechat_folder.is_dir():
        raise ConfigError(f"WECHAT_FOLDER not found or not a directory: {wechat_folder}")

    return AppConfig(
        wechat_folder=wechat_folder,
        strava_access_token=strava_access_token,
        strava_client_id=strava_client_id,
        strava_client_secret=strava_client_secret,
        strava_refresh_token=strava_refresh_token,
        strava_expires_at=strava_expires_at,
        scan_existing=_to_bool(os.getenv("SCAN_EXISTING"), False),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        state_db=Path(os.getenv("STATE_DB", "processed_files.json")).expanduser(),
        upload_timeout_sec=int(os.getenv("UPLOAD_TIMEOUT_SEC", "60")),
        upload_retry_times=int(os.getenv("UPLOAD_RETRY_TIMES", "3")),
        upload_retry_backoff_sec=int(os.getenv("UPLOAD_RETRY_BACKOFF_SEC", "2")),
        upload_poll_interval_sec=int(os.getenv("UPLOAD_POLL_INTERVAL_SEC", "2")),
        upload_poll_timeout_sec=int(os.getenv("UPLOAD_POLL_TIMEOUT_SEC", "120")),
        watch_stable_checks=int(os.getenv("WATCH_STABLE_CHECKS", "3")),
        watch_stable_interval_sec=float(os.getenv("WATCH_STABLE_INTERVAL_SEC", "1")),
    )


def mask_token(token: str) -> str:
    if len(token) <= 8:
        return "*" * len(token)
    return f"{token[:4]}...{token[-4:]}"

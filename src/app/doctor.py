from __future__ import annotations

from pathlib import Path

from .config import AppConfig, mask_token
from .strava_client import StravaClient


def run_doctor(cfg: AppConfig) -> int:
    failures = 0

    print("[DOCTOR] Basic checks")
    if cfg.wechat_folder.exists() and cfg.wechat_folder.is_dir():
        print(f"  OK  wechat folder exists: {cfg.wechat_folder}")
    else:
        print(f"  FAIL wechat folder invalid: {cfg.wechat_folder}")
        failures += 1

    state_parent = cfg.state_db.parent if cfg.state_db.parent != Path("") else Path(".")
    if state_parent.exists():
        print(f"  OK  state db dir exists: {state_parent}")
    else:
        print(f"  FAIL state db dir missing: {state_parent}")
        failures += 1

    print(f"  INFO token: {mask_token(cfg.strava_access_token)}")
    print(f"  INFO refresh token set: {'yes' if bool(cfg.strava_refresh_token) else 'no'}")

    print("[DOCTOR] Strava API")
    client = StravaClient(
        access_token=cfg.strava_access_token,
        timeout_sec=cfg.upload_timeout_sec,
        retry_times=cfg.upload_retry_times,
        backoff_sec=cfg.upload_retry_backoff_sec,
        poll_interval_sec=cfg.upload_poll_interval_sec,
        poll_timeout_sec=cfg.upload_poll_timeout_sec,
        client_id=cfg.strava_client_id,
        client_secret=cfg.strava_client_secret,
        refresh_token=cfg.strava_refresh_token,
        expires_at=cfg.strava_expires_at,
    )
    ok, msg = client.doctor_check()
    if ok:
        print(f"  OK  {msg}")
    else:
        print(f"  FAIL {msg}")
        failures += 1

    print("[DOCTOR] Result")
    if failures == 0:
        print("  PASS all checks")
        return 0
    print(f"  FAIL {failures} check(s) failed")
    return 1

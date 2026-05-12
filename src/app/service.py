from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

from watchdog.observers import Observer

from .config import AppConfig, SUPPORTED_EXTENSIONS
from .dedup import DedupStore
from .strava_client import StravaClient
from .watcher import WeChatFileHandler


class UploadService:
    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg
        self.log = logging.getLogger("UploadService")
        self.auth_blocked = False
        self._observer: Observer | None = None
        self._stop_event = threading.Event()
        self.dedup = DedupStore(cfg.state_db)
        self.client = StravaClient(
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

    def _auth_reauthorize_hint(self) -> str:
        if not self.cfg.strava_client_id:
            return "请重新授权 Strava，并确保 scope 包含 activity:write。"
        return (
            "请重新授权 Strava（必须包含 activity:write）。授权链接示例："
            f"https://www.strava.com/oauth/authorize?client_id={self.cfg.strava_client_id}"
            "&response_type=code&redirect_uri=http://localhost"
            "&scope=activity:write,activity:read_all&approval_prompt=force"
        )

    def scan_existing(self) -> None:
        self.log.info("Scanning existing files in %s", self.cfg.wechat_folder)
        for path in self.cfg.wechat_folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                self._process_file(path)

    def _process_file(self, path: Path) -> None:
        if self.auth_blocked:
            self.log.warning("Upload paused due to missing Strava write permission. Resolve auth and restart service.")
            return
        if not path.exists():
            return
        if self.dedup.is_processed(path):
            self.log.info("Skip processed: %s", path.name)
            return

        ok, message = self.client.upload(path)
        if ok:
            self.dedup.mark(path, "success")
            self.log.info("Uploaded: %s (%s)", path.name, message)
        else:
            self.dedup.mark(path, "failed")
            if "activity:write_permission" in message or "Authorization Error" in message:
                self.auth_blocked = True
                self.log.error("Upload failed: %s (%s)", path.name, message)
                self.log.error(self._auth_reauthorize_hint())
                return
            self.log.error("Upload failed: %s (%s)", path.name, message)

    def start(self) -> None:
        if self.cfg.scan_existing:
            self.scan_existing()

        handler = WeChatFileHandler(
            on_candidate=self._process_file,
            stable_checks=self.cfg.watch_stable_checks,
            stable_interval_sec=self.cfg.watch_stable_interval_sec,
        )
        self._observer = Observer()
        self._observer.schedule(handler, str(self.cfg.wechat_folder), recursive=True)

        self.log.info("Watching: %s", self.cfg.wechat_folder)
        self.log.info("Supported extensions: %s", ", ".join(SUPPORTED_EXTENSIONS))
        self.log.info("Press Ctrl+C to stop")

        self._stop_event.clear()
        self._observer.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._observer is not None:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None

    def run(self) -> None:
        self.start()
        try:
            while not self._stop_event.is_set():
                time.sleep(0.5)
        except KeyboardInterrupt:
            self.log.info("Stopping watcher...")
        finally:
            self.stop()

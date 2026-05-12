from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Callable

from watchdog.events import FileSystemEvent, FileSystemEventHandler

from .config import SUPPORTED_EXTENSIONS


class WeChatFileHandler(FileSystemEventHandler):
    def __init__(
        self,
        on_candidate: Callable[[Path], None],
        stable_checks: int = 3,
        stable_interval_sec: float = 1.0,
    ) -> None:
        super().__init__()
        self.on_candidate = on_candidate
        self.stable_checks = max(1, stable_checks)
        self.stable_interval_sec = max(0.2, stable_interval_sec)
        self.log = logging.getLogger("WeChatWatcher")

    def on_created(self, event: FileSystemEvent) -> None:
        self._handle_path(Path(event.src_path), "created", is_directory=event.is_directory)

    def on_modified(self, event: FileSystemEvent) -> None:
        self._handle_path(Path(event.src_path), "modified", is_directory=event.is_directory)

    def on_moved(self, event: FileSystemEvent) -> None:
        dest_path = Path(getattr(event, "dest_path", event.src_path))
        self._handle_path(dest_path, "moved", is_directory=event.is_directory)

    def _handle_path(self, path: Path, event_type: str, is_directory: bool) -> None:
        if is_directory:
            return

        name = path.name.lower()
        if name.endswith(".tmp") or "tmp" in name:
            return
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return

        if not self._wait_until_stable(path):
            self.log.warning("File is not stable, skipped: %s", path)
            return

        self.log.info("Detected %s file: %s", event_type, path.name)
        self.on_candidate(path)

    def _wait_until_stable(self, path: Path) -> bool:
        last_size = -1
        stable_count = 0
        for _ in range(self.stable_checks * 3):
            if not path.exists():
                return False
            size = path.stat().st_size
            if size == last_size and size > 0:
                stable_count += 1
                if stable_count >= self.stable_checks:
                    return True
            else:
                stable_count = 0
            last_size = size
            time.sleep(self.stable_interval_sec)
        return False

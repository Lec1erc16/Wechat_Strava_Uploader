from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FileState:
    fingerprint: str
    filename: str
    status: str


class DedupStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> dict:
        if not self.db_path.exists():
            return {}
        try:
            return json.loads(self.db_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save(self, data: dict) -> None:
        self.db_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def fingerprint(path: Path) -> str:
        sha = hashlib.sha256()
        with path.open("rb") as f:
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                sha.update(chunk)
        stat = path.stat()
        sha.update(str(stat.st_size).encode("utf-8"))
        sha.update(str(int(stat.st_mtime)).encode("utf-8"))
        return sha.hexdigest()

    def is_processed(self, path: Path) -> bool:
        data = self._load()
        fp = self.fingerprint(path)
        return fp in data and data[fp].get("status") == "success"

    def mark(self, path: Path, status: str) -> None:
        data = self._load()
        fp = self.fingerprint(path)
        data[fp] = {
            "filename": path.name,
            "path": str(path),
            "status": status,
        }
        if len(data) > 2000:
            items = list(data.items())[-1000:]
            data = dict(items)
        self._save(data)

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from dotenv import dotenv_values


def read_env(path: str = ".env") -> dict[str, str]:
    values = dotenv_values(path)
    return {k: (v or "") for k, v in values.items()}


def update_env(path: str, updates: Mapping[str, str]) -> None:
    env_path = Path(path)
    if not env_path.exists():
        env_path.write_text("", encoding="utf-8")

    lines = env_path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    seen: set[str] = set()

    for line in lines:
        raw = line.strip()
        if not raw or raw.startswith("#") or "=" not in line:
            out.append(line)
            continue
        key, _ = line.split("=", 1)
        key = key.strip()
        if key in updates:
            out.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            out.append(line)

    for k, v in updates.items():
        if k not in seen:
            out.append(f"{k}={v}")

    env_path.write_text("\n".join(out) + "\n", encoding="utf-8")

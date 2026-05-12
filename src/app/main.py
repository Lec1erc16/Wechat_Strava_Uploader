from __future__ import annotations

import argparse
import logging

from .config import ConfigError, load_config, mask_token
from .doctor import run_doctor
from .gui import run_gui
from .service import UploadService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="WeChat to Strava auto uploader")
    parser.add_argument(
        "command",
        nargs="?",
        default="run",
        choices=["run", "scan", "doctor", "gui"],
        help="run watcher, scan existing files, run doctor checks, or launch GUI",
    )
    parser.add_argument("--env-file", default=".env", help="Path to .env file")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    if args.command == "gui":
        return run_gui(args.env_file)

    try:
        cfg = load_config(args.env_file)
    except ConfigError as exc:
        print(f"[CONFIG ERROR] {exc}")
        return 1

    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    logging.getLogger("bootstrap").info(
        "Config loaded. folder=%s token=%s state_db=%s",
        cfg.wechat_folder,
        mask_token(cfg.strava_access_token),
        cfg.state_db,
    )

    service = UploadService(cfg)
    if args.command == "doctor":
        return run_doctor(cfg)
    if args.command == "scan":
        service.scan_existing()
        return 0

    service.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

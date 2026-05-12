from pathlib import Path

from src.app.config import SUPPORTED_EXTENSIONS


def test_supported_extensions() -> None:
    assert ".fit" in SUPPORTED_EXTENSIONS
    assert ".gpx" in SUPPORTED_EXTENSIONS
    assert ".tcx" in SUPPORTED_EXTENSIONS


def test_suffix_filter_example() -> None:
    assert Path("demo.fit").suffix.lower() in SUPPORTED_EXTENSIONS
    assert Path("demo.tmp").suffix.lower() not in SUPPORTED_EXTENSIONS

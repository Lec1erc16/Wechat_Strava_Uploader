from pathlib import Path

from src.app.dedup import DedupStore


def test_dedup_mark_and_check(tmp_path: Path) -> None:
    db = tmp_path / "state.json"
    data = tmp_path / "a.fit"
    data.write_bytes(b"abc")

    store = DedupStore(db)
    assert store.is_processed(data) is False
    store.mark(data, "success")
    assert store.is_processed(data) is True

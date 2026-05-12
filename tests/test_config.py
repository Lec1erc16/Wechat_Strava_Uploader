from pathlib import Path

from src.app.config import ConfigError, load_config, mask_token


def test_mask_token() -> None:
    assert mask_token("1234567890") == "1234...7890"


def test_load_config_missing(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("WECHAT_FOLDER=\nSTRAVA_ACCESS_TOKEN=\n", encoding="utf-8")
    try:
        load_config(str(env))
        assert False, "expected ConfigError"
    except ConfigError:
        assert True


def test_load_config_with_access_token(tmp_path: Path) -> None:
    folder = tmp_path / "wechat"
    folder.mkdir()
    env = tmp_path / ".env"
    env.write_text(
        f"WECHAT_FOLDER={folder}\nSTRAVA_ACCESS_TOKEN=test_access\n",
        encoding="utf-8",
    )
    cfg = load_config(str(env))
    assert str(cfg.wechat_folder) == str(folder)
    assert cfg.strava_access_token == "test_access"
